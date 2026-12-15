---
name: Agentic Truth Reconciler
description: "A flat, bordered, evidence-first audit ledger: light ground, Source type family, a fixed steel/ochre chart pair, and colour reserved for divergence verdicts."
colors:
  ground: "#ffffff"
  panel: "#f4f5f7"
  rule: "#d5d9e0"
  control-border: "#8b93a1"
  ink: "#1b2330"
  muted: "#566072"
  link: "#1f5b80"
  pipeline-steel: "#2a6f97"
  baseline-ochre: "#c9a227"
  ochre-text: "#7a5f00"
  conflict: "#a4262c"
  conflict-tint: "#fbeaea"
  omission: "#8a4b00"
  omission-tint: "#fdf0dc"
  drift: "#5b3aa6"
  drift-tint: "#efeafa"
  match: "#1c6b3a"
  match-tint: "#e6f4ec"
  unverified: "#475063"
  unverified-tint: "#eceef2"
typography:
  headline-figure:
    fontFamily: "Source Serif 4, Georgia, serif"
    fontSize: "3rem"
    fontWeight: 600
    lineHeight: 1.15
    fontFeature: "'tnum'"
  amount:
    fontFamily: "Source Serif 4, Georgia, serif"
    fontSize: "1.75rem"
    fontWeight: 600
    lineHeight: 1.15
    fontFeature: "'tnum'"
  h1:
    fontFamily: "Source Serif 4, Georgia, serif"
    fontSize: "1.9375rem"
    fontWeight: 600
    lineHeight: 1.15
  h2:
    fontFamily: "Source Serif 4, Georgia, serif"
    fontSize: "1.5625rem"
    fontWeight: 600
    lineHeight: 1.15
  h3:
    fontFamily: "Source Serif 4, Georgia, serif"
    fontSize: "1.25rem"
    fontWeight: 600
    lineHeight: 1.15
  body:
    fontFamily: "Source Sans 3, system-ui, sans-serif"
    fontSize: "1rem"
    fontWeight: 400
    lineHeight: 1.5
  caption:
    fontFamily: "Source Sans 3, system-ui, sans-serif"
    fontSize: "0.8125rem"
    fontWeight: 400
    lineHeight: 1.5
  mono:
    fontFamily: "Source Code Pro, ui-monospace, monospace"
    fontSize: "0.875rem"
    fontWeight: 400
    lineHeight: 1.5
  badge-code:
    fontFamily: "Source Code Pro, ui-monospace, monospace"
    fontSize: "0.6875rem"
    fontWeight: 400
    lineHeight: 1.5
rounded:
  base: "4px"
spacing:
  xs: "4px"
  sm: "8px"
  md: "12px"
  lg: "16px"
  xl: "24px"
  2xl: "48px"
components:
  badge-conflict:
    backgroundColor: "{colors.conflict-tint}"
    textColor: "{colors.conflict}"
    rounded: "{rounded.base}"
    padding: "1px 8px"
  badge-omission:
    backgroundColor: "{colors.omission-tint}"
    textColor: "{colors.omission}"
    rounded: "{rounded.base}"
    padding: "1px 8px"
  badge-drift:
    backgroundColor: "{colors.drift-tint}"
    textColor: "{colors.drift}"
    rounded: "{rounded.base}"
    padding: "1px 8px"
  badge-match:
    backgroundColor: "{colors.match-tint}"
    textColor: "{colors.match}"
    rounded: "{rounded.base}"
    padding: "1px 8px"
  badge-provisional:
    backgroundColor: "{colors.ground}"
    textColor: "{colors.ink}"
    rounded: "{rounded.base}"
    padding: "1px 8px"
  button:
    backgroundColor: "{colors.ground}"
    textColor: "{colors.ink}"
    rounded: "{rounded.base}"
  input:
    backgroundColor: "{colors.ground}"
    textColor: "{colors.ink}"
    rounded: "{rounded.base}"
    padding: "8px 10px"
    height: "44px"
  source-panel:
    backgroundColor: "{colors.ground}"
    textColor: "{colors.ink}"
    rounded: "{rounded.base}"
    padding: "16px"
  evidence-quote:
    backgroundColor: "{colors.panel}"
    textColor: "{colors.ink}"
    typography: "{typography.mono}"
    rounded: "{rounded.base}"
    padding: "8px 12px"
---

# Design System: Agentic Truth Reconciler

## Overview

**Creative North Star: "The Audit Ledger"**

The system reads like a ledger: light, flat, ruled and quiet, with every value set beside the evidence it came from. Nothing is decorative. A figure is shown with its source id, page and verbatim quote, and a benchmark number is shown with its caveat. Colour is spent on verdicts, never on ornament.

One system serves three surfaces: the static results page (`docs/index.html`), the interactive dashboard (`docs/dashboard.html`, also shown inside the Streamlit app) and the Streamlit review queue (`ui/app.py`). The tokens, verdict colours and display words come from `evals/page.py`; `.streamlit/config.toml` repeats the hex values for Streamlit's own controls. The base is light because the viewer is a person at a laptop in daylight, skimming financial results, and because the page should print or save as a PDF cleanly.

The words are plain first. A recruiter with no machine-learning background reads the label; an engineer still finds the exact code name beside it.

**Key Characteristics:**
- Flat: no shadows. Depth comes from borders and ruled rows.
- Evidence beside value: source, page and quote travel with every number.
- Colour means a verdict. Steel and ochre mean Our system and the One-prompt baseline, and only those.
- No colour-only meaning: every verdict, series and state is also named in text.
- One designer's type family in three voices: Source Serif for headings and headline figures, Source Sans for text, Source Code Pro for evidence.

## Colors

A cool-neutral ledger ground with ink text, two fixed chart colours, and four verdict pairs. Hex values live in the frontmatter and are not restated here.

### Primary
- **Ink** (`ink`): body text, headings, the 2px rule above a headline tile, bar outlines, the focus ring and the provisional badge. It is also Streamlit's `primaryColor`, which replaces Streamlit's default red accent because that red collides with the conflict verdict.

### Secondary
- **Pipeline Steel** (`pipeline-steel`): Our system's bars and legend swatches. It is used for nothing else.
- **Baseline Ochre** (`baseline-ochre`): the One-prompt baseline's bars and swatches. It is only 2.42:1 on white, so it never carries text: use **Ochre Text** (`ochre-text`, 6.1:1) when ochre-coloured text is needed.

### Neutral
- **Ground** (`ground`) and **Panel** (`panel`): page ground, and the fill behind evidence quotes.
- **Rule** (`rule`): hairline row dividers. Decorative only.
- **Control Border** (`control-border`, about 3.1:1): the border of inputs and source panels, chart axis lines and the neutral retrieval bars.
- **Muted** (`muted`, 6.3:1): captions and secondary text. **Link** (`link`, 7.3:1): links.

### Verdict colours
Each is a text colour on its own tint, at least 5.7:1. The plain label leads; the code name follows.
- **Conflict (red)**: "Real disagreement", `SOURCE_CONFLICT`. The sources disagree by more than 0.5%. A person decides.
- **Omission (brown-orange)**: "Missing from the ledger", `SILENT_OMISSION`. The ledger is missing a line the filing has.
- **Drift (violet)**: "Same fact, different label", `SCHEMA_DRIFT`. Same fact under another label, period or unit scale.
- **Match (green)**: "Sources agree", `CONFIRMED_MATCH`. Both sources give the same number, within 0.5%.
- **Unverified (gray)**: set in the Streamlit theme but used by no badge today. A line that could not be verified reads "No verdict" in plain text.

### Named Rules
**The Verdict Colour Rule.** Verdict colours mark a divergence verdict and nothing else. They never decorate, emphasise or brand.

**The Fixed Pair Rule.** Steel is always Our system and ochre is always the One-prompt baseline, in every chart and report. A chart that compares nothing uses steel or a neutral.

**The Provisional Ink Rule.** "Provisional" is a state, not a verdict, so it takes no status hue. It is ink text with a dashed ink outline and a hollow hourglass icon. It is the only dashed badge, which is how it stays distinct.

**The Two Surfaces Never Meet Rule.** Verdict colours appear only on badges, and ochre only in chart bars and their swatches. Orange-brown omission sits near ochre in hue, so the two never share a chart or table.

## Typography

**Display Font:** Source Serif 4 (with Georgia, serif)
**Body Font:** Source Sans 3 (with system-ui, sans-serif)
**Label/Mono Font:** Source Code Pro (with ui-monospace, monospace)

**Character:** One designer's family in three voices. The serif speaks in headings and in the big figures, the sans carries text and labels, and the mono is reserved for what was copied from a source or from the code. The results page and dashboard embed the fonts as data URIs, with no CDN. The Streamlit app takes its faces from Streamlit's `serif`, `sans-serif` and `monospace` theme keywords.

### Hierarchy
Heading scale ratio 1.25 on a 16px base.
- **Headline figure** (600, 3rem on the results page, 2.25rem on the dashboard, tabular numerals): the few headline numbers.
- **Amount** (600, 1.75rem in the dashboard and review queue, 1.9375rem on the results page): a source's value.
- **H1** (600, 1.9375rem) / **H2** (600, 1.5625rem) / **H3** (600, 1.25rem): headings, all serif, line height 1.15.
- **Body** (400, 1rem, 1.5): text, in a measure of at most 68ch.
- **Caption** (400, 1.5): caveats, verdict meanings, page and period. 0.8125rem on the results page, 0.875rem in the dashboard and review queue.
- **Mono** (400, 0.875rem, 1.5): verbatim evidence quotes, formulas, ids and line-item keys.
- **Badge code** (400 mono, 0.6875rem): the code name beside a verdict's plain label.

### Named Rules
**The Quote Is Mono Rule.** A verbatim evidence quote and a formula are always shown in mono, so they read as copied from a source and never as the system's own wording.

**The Tabular Figures Rule.** Any column of numbers uses tabular numerals, so digits line up like a ledger. Columns are left-aligned with their headings.

## Layout

A centred reading column: at most 1040px on the results page and 1120px on the dashboard, with 24px side padding (16px on a phone). Prose stops at 68ch; tables on the results page stop at 860px. Spacing steps are 4, 8, 12, 16, 24 and 48px.

- **Results page order:** title, terms line, "Before the numbers", headline tiles, one conflict step by step, the comparison, verdict scores, finding the evidence page, models, limits.
- **Dashboard views:** Overview, Our system vs one prompt, Cases, Retrieval, Limits. Overview tiles are a 2x2 grid with equal row heights.
- **Streamlit app:** wide layout with two tabs, Dashboard and Review queue. The dashboard sits in a 1100px frame.
- **Terms once:** "One-prompt baseline" and "Quote check" are defined in one "Terms" line under each page header.
- **Source order:** Filing (Source A) left or first, Ledger (Source B) right or second. Our system comes before the baseline.
- **Breakpoints:** below 700px the dashboard's tiles become one column. At 600px and below, source pairs stack and table rows become labelled cards, so nothing scrolls sideways.
- Where a figure and its caveat belong together, they sit in the same tile or row.

## Elevation & Depth

Flat. There are no shadows anywhere. Grouping is by a 2px ink rule above a headline tile, 1px `rule` dividers between rows, and a 1px `control-border` box around a source panel. The one note that must be read first is set off with an ink rule (left edge on the results page, top edge on the dashboard).

### Named Rules
**The Flat-By-Default Rule.** Surfaces carry no shadow and no fill of their own. The quiet `panel` tone is used only for code and evidence blocks.

## Shapes

One radius: 4px, on controls, containers, badges, tags and quotes. Chart bars are square and carry a 1px ink outline. The outline keeps steel and ochre apart (they are only 2.27:1 against each other) and gives the ochre bar a 6.5:1 edge against the ground.

## Components

Character: quiet controls, loud verdicts.

### Verdict badge
- **Style:** tinted fill, 1px border in the text colour, 4px radius. The plain label in sans 0.8125rem, then the code name in small mono.
- **Rule:** a one-line meaning goes with it wherever a verdict is explained or judged. Colour alone never carries a verdict.

### Provisional badge
- **Style:** ground fill, ink text, 1px dashed ink outline, hollow hourglass icon, text "Provisional (waiting for a person)".

### Tag
- **Style:** 1px ink outline, 4px radius, sans 0.8125rem. Used once, for "best case, not typical" on the top retrieval method.

### Buttons
- **Style:** outlined buttons with a 4px radius. No filled primary button is used. "Approve the filing (Source A)" and "Approve the ledger (Source B)" are disabled when that source has no value.
- **Link button:** retrieval method names are underlined link-coloured text; the selected one takes ink and a 2px ink outline.

### Inputs
- **Dashboard:** ground fill, `control-border` outline, 4px radius, at least 44px tall.
- **Review queue:** Streamlit's own inputs, themed: `panel` fill, `control-border` outline.
- **Errors:** plain sentences ("Enter a plain number, for example 1950.").

### Headline tile
- **Contents in order:** a muted sans label, the figure for Our system and for the baseline at equal size, the count with its noun, then one caveat under a hairline.

### Source panel
- **Contents in order:** bold title, the value in serif with its unit, source id with page or section, label and period, then the verbatim quote in mono on `panel`. The dashboard adds whether the quote check passed.
- A value or page the record lacks reads "not recorded".

### Review item
- **Contents in order:** divider, the demo note when seeded, heading (line item and case id), verdict and provisional badges, meaning, two source panels, the provisional sentence, then the action row: two approve buttons, custom value, unit, Override. The item itself has no box.

### Charts
- **Style:** horizontal bars with direct labels ("Our system", "One-prompt baseline"), a value such as "88.0% (44 of 50)" after each bar, a `control-border` axis line and a 1px ink outline. No gridlines. The results page draws them in HTML, the dashboard in SVG.
- Retrieval score bars are neutral gray, so steel and ochre keep their meaning.
- `charts.py` (Plotly) draws the notebook's figures only; it keeps the colour pair but not the outline or the plain labels.

### Navigation
- **Dashboard:** text tabs, muted until selected, the selected one in ink with a 3px ink underline, at least 44px tall, arrow keys move between them.
- **App:** Streamlit tabs. No sidebar.

## Do's and Don'ts

### Do:
- **Do** show source id, page or section, and the verbatim quote next to every value a person is asked to judge.
- **Do** lead with the plain label and set the code name small beside it, taking both from `LABELS` in `evals/page.py`.
- **Do** state every number with its noun ("44 of 50 questions answered correctly").
- **Do** keep Our system in Pipeline Steel (`#2a6f97`) and the One-prompt baseline in Baseline Ochre (`#c9a227`) in every chart, with direct labels and an ink outline.
- **Do** put a caveat next to a headline number, in the same tile.
- **Do** show model and dataset text as text, escaped before display.
- **Do** keep the source order fixed: Source A left (or first), Source B right (or second).
- **Do** use ochre-text (`#7a5f00`) for any ochre-coloured text.

### Don't:
- **Don't** use verdict colours for emphasis or decoration.
- **Don't** give "provisional" a hue, and don't use a dashed outline on anything else.
- **Don't** add shadows or fills to signal importance.
- **Don't** invent divergence types for the UI. Only `CONFIRMED_MATCH`, `SOURCE_CONFLICT`, `SILENT_OMISSION` and `SCHEMA_DRIFT` exist, and an unverifiable line has no verdict, not a fifth one.
- **Don't** show a code name as a label on its own.
- **Don't** show a benchmark figure without its context.
- **Don't** present the synthetic ledger as an independent source.
- **Don't** leave Streamlit's default red `primaryColor`. It collides with the conflict verdict.
