// Body for `playwright-cli run-code`. run_e2e.py fills in __BASE__ and __OUT__ and reads the returned JSON.
async (page) => {
  const BASE = "__BASE__", OUT = "__OUT__";
  const results = [], errors = [], failed = [];
  page.on("console", (m) => { if (m.type() === "error") errors.push(m.text()); });
  page.on("pageerror", (e) => errors.push(String(e)));
  page.on("requestfailed", (r) => failed.push(`${r.url()} ${r.failure() ? r.failure().errorText : ""}`));
  page.on("response", (r) => { if (r.status() >= 400) failed.push(`${r.status()} ${r.url()}`); });

  const check = async (name, fn) => {
    try { const detail = await fn(); results.push([name, true, detail === undefined ? "" : String(detail)]); }
    catch (e) { results.push([name, false, String(e && e.message ? e.message : e).split("\n")[0]]); }
  };
  const need = (text, part) => { if (!text.includes(part)) throw new Error(`missing "${part}" in "${text.slice(0, 160)}"`); };
  const lack = (text, part) => { if (text.includes(part)) throw new Error(`unexpected "${part}"`); };
  const same = (got, want, what) => { if (got !== want) throw new Error(`${what}: expected ${want}, got ${got}`); };
  const settle = () => page.waitForTimeout(150);
  const dash = () => page.frameLocator("iframe").first();
  const shot = (name) => page.screenshot({ path: `${OUT}/${name}.png` });
  const rows = () => dash().locator("#panel-cases tbody tr").count();
  // Every quote in the review queue must fit inside its card: wrapped, not scrolled and not cut off.
  const clippedQuotes = () => page.evaluate(() => {
    const problems = [], quotes = [...document.querySelectorAll(".rq-quote")];
    if (!quotes.length) return ["no .rq-quote on the page"];
    for (const q of quotes) {
      const r = q.getBoundingClientRect(), s = getComputedStyle(q);
      let card = q.parentElement;
      while (card && parseFloat(getComputedStyle(card).borderLeftWidth) === 0) card = card.parentElement;
      const c = card ? card.getBoundingClientRect() : { left: 0, right: innerWidth };
      if (s.whiteSpace !== "pre-wrap" || s.overflowWrap !== "anywhere") problems.push(`wrap style ${s.whiteSpace}/${s.overflowWrap}`);
      if (q.scrollWidth > q.clientWidth + 1) problems.push(`scrolls: ${q.scrollWidth} > ${q.clientWidth}`);
      if (r.left < c.left - 0.5 || r.right > c.right + 0.5) problems.push(`outside its card: ${Math.round(r.left)}-${Math.round(r.right)} vs ${Math.round(c.left)}-${Math.round(c.right)}`);
      if (r.right > innerWidth + 0.5) problems.push(`past the viewport: ${Math.round(r.right)} > ${innerWidth}`);
    }
    return problems.length ? problems : [`${quotes.length} quotes fit`];
  });
  const tab = async (name) => { await dash().getByRole("tab", { name, exact: true }).click(); await settle(); };

  await page.setViewportSize({ width: 1280, height: 1300 });
  await page.goto(BASE);
  await dash().locator("[role=tablist]").waitFor({ timeout: 30000 });

  await check("the Streamlit app has exactly two tabs: Dashboard and Review queue", async () => {
    const names = await page.getByRole("tab").allInnerTexts();
    same(names.filter((n) => ["Dashboard", "Review queue"].includes(n)).join("|"), "Dashboard|Review queue", "tabs");
    same(await page.getByRole("tab").count(), 2, "tab count");
  });
  await check("the dashboard iframe is 1100px tall", async () => same((await page.locator("iframe").first().boundingBox()).height, 1100, "height"));

  await check("Overview shows 44/50 and 36/50 and the all-cases caveat", async () => {
    const text = await dash().locator("#panel-overview").innerText();
    need(text, "44 of 50 questions answered correctly"); need(text, "36 of 50 questions answered correctly"); need(text, "a perfect run answers 48 of 50 questions correctly");
    await shot("overview");
  });
  await check("the same-model toggle shows 35 vs 27 of 40 questions and changes the caveat", async () => {
    await dash().getByLabel("Same-model 40 questions").check(); await settle();
    const text = await dash().locator("#panel-overview .tile").first().innerText();
    need(text, "35 of 40 questions answered correctly"); need(text, "27 of 40 questions answered correctly");
    need(text, "recorded for all 50 questions only"); lack(text, "even the exact value fails the match");
    await dash().getByLabel("All 50 questions").check(); await settle();
    need(await dash().locator("#panel-overview .tile").first().innerText(), "44 of 50 questions answered correctly");
  });

  await check("the comparison filter changes the counts", async () => {
    await tab("Our system vs one prompt");
    const before = await dash().locator("#panel-pipeline figure").first().innerText();
    await dash().locator("#panel-pipeline").getByLabel("Show").selectOption("planted"); await settle();
    const after = await dash().locator("#panel-pipeline figure").first().innerText();
    need(before, "50 questions"); need(after, "25 questions");
    await dash().locator("#panel-pipeline").getByLabel("Show").selectOption("all");
    await shot("pipeline");
  });

  await check("the case search and a filter change how many cases are listed", async () => {
    await tab("Cases");
    same(await rows(), 50, "all cases");
    await dash().locator("#panel-cases").getByLabel("Verdict").selectOption("SOURCE_CONFLICT"); await settle();
    const filtered = await rows();
    if (!(filtered > 0 && filtered < 50)) throw new Error(`verdict filter left ${filtered}`);
    await dash().locator("#panel-cases").getByLabel("Verdict").selectOption("all");
    await dash().locator("#panel-cases").getByLabel("Search").fill("04412"); await settle();
    same(await rows(), 1, "search");
    return `verdict filter ${filtered}, search 1`;
  });

  await check("financebench_id_04412 shows both values, Real disagreement and the provisional value", async () => {
    await dash().getByRole("link", { name: "financebench_id_04412" }).click(); await settle();
    const text = await dash().locator("#panel-cases article").first().innerText();
    need(text, "65,398"); need(text, "62,789"); need(text, "Real disagreement"); need(text, "SOURCE_CONFLICT");
    need(text, "Provisional value (Filing, Source A): 65,398 USD millions"); lack(text, "Reconciled value: 65,398");
    await shot("case-conflict");
  });

  await check("Retrieval lists a method's misses and keeps the STAIR caveat", async () => {
    await tab("Retrieval");
    await dash().getByRole("button", { name: /STAIR/ }).click(); await settle();
    const text = await dash().locator("#panel-retrieval").innerText();
    need(text, "missed 1 of 50 questions"); need(text, "no holdout"); need(text, "not in the top 5");
    await shot("retrieval");
  });

  await check("the Review queue tab renders with no Streamlit exception", async () => {
    await page.getByRole("tab", { name: "Review queue", exact: true }).click(); await settle();
    await page.getByText("Reviews waiting").waitFor({ timeout: 15000 });
    same(await page.locator("[data-testid=stException]").count(), 0, "exceptions");
    need(await page.locator("body").innerText(), "financebench_id_04412");
    await page.setViewportSize({ width: 1280, height: 1250 });
    await settle();
    await page.getByRole("button", { name: "Approve the filing (Source A)" }).scrollIntoViewIfNeeded();
    await page.evaluate(() => document.querySelector("[data-testid=stMain]").scrollTo(0, 0));
    await shot("review-queue");
  });

  await check("the demo queue shows 1 seeded review with its label and both Approve buttons", async () => {
    same((await page.locator("[data-testid=stMetricValue]").innerText()).trim(), "1", "reviews waiting");
    const body = await page.locator("body").innerText();
    need(body, "Replayed example from the recorded run. In the demo, changes reset when the app restarts.");
    need(body, "65,398"); need(body, "62,789");
    for (const name of ["Approve the filing (Source A)", "Approve the ledger (Source B)"]) {
      await page.getByRole("button", { name }).waitFor({ timeout: 5000 });
      same(await page.getByRole("button", { name }).isEnabled(), true, `${name} enabled`);
    }
  });

  await check("1280px: the queue uses our verdict spans, the Provisional Ink span and two cards", async () => {
    const badge = await page.locator(".rq-badge").first().evaluate((e) => [getComputedStyle(e).color, getComputedStyle(e).backgroundColor]);
    same(badge.join(" | "), "rgb(164, 38, 44) | rgb(251, 234, 234)", "SOURCE_CONFLICT colours");
    same(await page.locator(".rq-provisional svg").count(), 1, "hourglass");
    same(await page.locator(".rq-provisional").evaluate((e) => getComputedStyle(e).borderTopStyle), "dashed", "provisional outline");
    same(await page.locator(".rq-amount").count(), 2, "source cards");
    same(await page.locator("[data-testid=stAlert]").count(), 0, "streamlit alerts");
    const problems = await clippedQuotes();
    if (problems.some((p) => !p.endsWith("quotes fit"))) throw new Error(problems.join("; "));
    return problems[0];
  });

  await check("390px: the page and the dashboard do not scroll sideways", async () => {
    await page.setViewportSize({ width: 390, height: 900 });
    await page.goto(BASE);
    await dash().locator("[role=tablist]").waitFor({ timeout: 30000 });
    const outer = await page.evaluate(() => [document.documentElement.scrollWidth, innerWidth]);
    same(outer[0] <= outer[1], true, `page ${outer}`);
    const views = [];
    for (const name of ["Overview", "Our system vs one prompt", "Cases", "Retrieval", "Limits"]) {
      await tab(name);
      const frame = await (await page.locator("iframe").first().elementHandle()).contentFrame();
      const [sw, w] = await frame.evaluate(() => [document.documentElement.scrollWidth, innerWidth]);
      if (sw > w) throw new Error(`${name} is ${sw}px wide in a ${w}px frame`);
      views.push(`${name} ${sw}/${w}`);
    }
    await tab("Cases");
    await dash().locator("#panel-cases").getByLabel("Search").fill("04412"); await settle();
    await dash().getByRole("link", { name: "financebench_id_04412" }).click(); await settle();
    need(await dash().locator("#panel-cases article").first().innerText(), "Provisional value (Filing, Source A)");
    await page.setViewportSize({ width: 390, height: 1250 });
    await page.evaluate(() => document.querySelector("[data-testid=stMain]").scrollTo(0, 0));
    await shot("mobile-case-conflict");
    return views.join(", ");
  });

  await check("390px: the review queue shows no clipped quote and does not scroll sideways", async () => {
    await page.setViewportSize({ width: 390, height: 900 });
    await page.goto(BASE);
    await page.getByRole("tab", { name: "Review queue", exact: true }).click();
    await page.getByText("Reviews waiting").waitFor({ timeout: 15000 });
    await settle();
    const problems = await clippedQuotes();
    if (problems.some((p) => !p.endsWith("quotes fit"))) throw new Error(problems.join("; "));
    const [sw, w] = await page.evaluate(() => [document.documentElement.scrollWidth, innerWidth]);
    if (sw > w) throw new Error(`page is ${sw}px wide in a ${w}px window`);
    const main = await page.evaluate(() => { const m = document.querySelector("[data-testid=stMain]"); return [m.scrollWidth, m.clientWidth]; });
    if (main[0] > main[1]) throw new Error(`main area is ${main[0]}px wide in ${main[1]}px`);
    return `${problems[0]}, page ${sw}/${w}`;
  });

  await check("zero console errors", async () => same(errors.length, 0, `console errors ${JSON.stringify(errors.slice(0, 3))}`));
  await check("no failed requests", async () => same(failed.length, 0, `failed requests ${JSON.stringify(failed.slice(0, 3))}`));
  return JSON.stringify({ results });
}
