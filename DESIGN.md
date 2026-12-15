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
    fontFeature: "'tnum', 'lnum'"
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
    fontFamily: "Source Sans 3, Segoe UI, system-ui, sans-serif"
    fontSize: "1rem"
    fontWeight: 400
    lineHeight: 1.5
  caption:
    fontFamily: "Source Sans 3, Segoe UI, system-ui, sans-serif"
    fontSize: "0.8125rem"
    fontWeight: 400
    lineHeight: 1.5
  mono:
    fontFamily: "Source Code Pro, Consolas, monospace"
    fontSize: "0.875rem"
    fontWeight: 400
    lineHeight: 1.5
rounded:
  base: "4px"
components:
  badge-conflict:
    backgroundColor: "{colors.conflict-tint}"
    textColor: "{colors.conflict}"
    rounded: "{rounded.base}"
    padding: "2px 8px"
  badge-omission:
    backgroundColor: "{colors.omission-tint}"
    textColor: "{colors.omission}"
    rounded: "{rounded.base}"
    padding: "2px 8px"
  badge-drift:
    backgroundColor: "{colors.drift-tint}"
    textColor: "{colors.drift}"
    rounded: "{rounded.base}"
    padding: "2px 8px"
  badge-match:
    backgroundColor: "{colors.match-tint}"
    textColor: "{colors.match}"
    rounded: "{rounded.base}"
    padding: "2px 8px"
  badge-unverified:
    backgroundColor: "{colors.unverified-tint}"
    textColor: "{colors.unverified}"
    rounded: "{rounded.base}"
    padding: "2px 8px"
  badge-provisional:
    backgroundColor: "{colors.ground}"
    textColor: "{colors.ink}"
    rounded: "{rounded.base}"
    padding: "2px 8px"
  button-primary:
    backgroundColor: "{colors.ink}"
    textColor: "{colors.ground}"
    rounded: "{rounded.base}"
    padding: "8px 16px"
---

<!-- STATUS: the tokens above were decided in the 2026-12-15 shape pass and are NOT YET BUILT. Today's dashboard is still stock Streamlit with only Pipeline Steel and Baseline Ochre set (in charts.py). Re-run /impeccable document after .streamlit/config.toml and the static results page are built, to record what shipped. -->

# Design System: Agentic Truth Reconciler

## Overview

**Creative North Star: "The Audit Ledger"**

The system reads like a ledger: light, flat, ruled and quiet, with every value set beside the evidence it came from. Nothing is decorative. A figure is shown with its source id, page and verbatim quote, and a benchmark number is shown with its caveat. Colour is spent on verdicts, never on ornament.

One system serves two surfaces: the Streamlit dashboard and a static results page. They share one palette, one type family and one set of rules, so the two cannot drift apart. The base is light because the viewer is a person at a laptop in daylight, skimming financial results, and because the page should print or save as a PDF cleanly.

**Key Characteristics:**
- Flat: no shadows. Depth comes from borders, ruled rows and expanders.
- Evidence beside value: source, page and quote travel with every number.
- Colour means a verdict. Steel and ochre mean pipeline and baseline, and only those.
- No colour-only meaning: every verdict, series and state is also named in text.
- One designer's type family in three voices: Source Serif for headings and headline figures, Source Sans for text, Source Code Pro for evidence.

## Colors

A cool-neutral ledger ground with ink text, two fixed chart colours, and a closed set of five verdict pairs. Neutrals are tinted slightly toward the steel hue. Hex values live in the frontmatter and are not restated here.

### Primary
- **Ink** (`ink`): body text, headings, the primary button fill and the provisional badge. White on ink is 15.8:1. It is also Streamlit's `primaryColor`. This deliberately replaces Streamlit's default red accent, which collides with the red conflict verdict.

### Secondary
- **Pipeline Steel** (`pipeline-steel`): the pipeline's bars in every chart. It always means "our pipeline" and is used for nothing else.
- **Baseline Ochre** (`baseline-ochre`): the baseline's bars. It always means "the baseline". It is only 2.42:1 on white, so it never carries text: use **Ochre Text** (`ochre-text`, 6.1:1) when ochre-coloured text is needed.

### Neutral
- **Ground** (`ground`) and **Panel** (`panel`): page ground and quiet panels or code blocks.
- **Rule** (`rule`): hairline row dividers. Decorative only.
- **Control Border** (`control-border`, about 3.1:1): the border of inputs, buttons and containers, dark enough to be seen as a boundary.
- **Muted** (`muted`, 6.3:1): captions and secondary text. **Link** (`link`, 7.3:1): links.

### Verdict colours
Each is a text colour on its own tint, at least 5.7:1.
- **Conflict (red)**: `SOURCE_CONFLICT`. The sources disagree beyond 0.5%. A person decides.
- **Omission (brown-orange)**: `SILENT_OMISSION`. The ledger lacks a line the filing has.
- **Drift (violet)**: `SCHEMA_DRIFT`. Same fact under another label, period or unit scale.
- **Match (green)**: `CONFIRMED_MATCH`. The sources agree.
- **Unverified (gray)**: a claim failed verification, so the line has no verdict.

### Named Rules
**The Verdict Colour Rule.** Verdict colours mark a divergence verdict and nothing else. They never decorate, emphasise or brand.

**The Fixed Pair Rule.** Steel is always the pipeline and ochre is always the baseline, in every chart and report. A chart that compares nothing uses steel alone.

**The Provisional Ink Rule.** "Provisional" is a state, not a verdict, so it takes no status hue. It is ink text on the ground with a dashed ink outline and a hollow hourglass icon. It is the only dashed badge, which is how it stays distinct.

**The Two Surfaces Never Meet Rule.** Verdict colours appear only on badges and ochre only in chart bars. Orange-brown omission sits near ochre in hue, so they must not share a view.

## Typography

**Display Font:** Source Serif 4 (with Georgia, serif)
**Body Font:** Source Sans 3 (with Segoe UI, system-ui, sans-serif)
**Label/Mono Font:** Source Code Pro (with Consolas, monospace)

**Character:** One designer's family in three voices. The serif speaks in headings and in the big figures, the sans carries text, and the mono is reserved for what was copied from a source. Streamlit's `serif`, `sans-serif` and `monospace` keywords are expected to resolve to these faces and still need checking in a render. The static page embeds the same open-licence fonts, with no CDN.

### Hierarchy
Scale ratio 1.25 on a 16px base.
- **Headline figure** (600, 3rem, 1.15, tabular lining numerals): the few headline numbers on the results page.
- **H1** (600, 1.9375rem) / **H2** (600, 1.5625rem) / **H3** (600, 1.25rem): headings, all serif, line height 1.15.
- **Body** (400, 1rem, 1.5): text, in a measure of at most 68ch.
- **Caption** (400, 0.8125rem, 1.5): the meaning of a verdict, normalized value, fiscal period, page or section.
- **Mono** (400, 0.875rem, 1.5): verbatim evidence quotes and formulas.

### Named Rules
**The Quote Is Mono Rule.** A verbatim evidence quote and a formula are always shown in mono, so they read as copied from a source and never as the system's own wording.

**The Tabular Figures Rule.** Any column of numbers uses tabular lining numerals and right alignment, so digits line up like a ledger.

## Layout

A single reading column on the results page, with a wide measure and ruled rows. The dashboard keeps Streamlit's wide layout, three tabs and the fixed order Source A (SEC filing) left and Source B (internal ledger) right. Spacing is Streamlit's own in the dashboard. A project spacing scale has not been decided.

- Where a figure and its caveat belong together, they sit in the same row.
- On narrow screens, side-by-side comparisons stack in a fixed order: Pipeline before Baseline, Source A before Source B.

## Elevation & Depth

Flat. There are no shadows anywhere. Grouping is by a 1px border in `control-border`, by ruled rows in `rule`, and by expanders. A border or a verdict badge signals importance, never elevation.

### Named Rules
**The Flat-By-Default Rule.** Surfaces carry no shadow and no fill of their own. Panels use the quiet `panel` tone only for code and evidence blocks.

## Shapes

One radius: 4px, on controls, containers and badges. Chart bars are square and carry a 1px ink outline. The outline keeps steel and ochre apart (they are only 2.27:1 against each other) and gives the ochre bar a 6.5:1 edge against the ground.

## Components

Character: quiet controls, loud verdicts.

### Verdict badge
- **Style:** tinted fill and text pair from the verdict list, 4px radius, name in text.
- **Rule:** always paired with its plain-language meaning in a caption. Colour alone never carries a verdict.

### Provisional badge
- **Style:** ground fill, ink text, 1.5px dashed ink outline, hollow hourglass icon, text "provisional answer".

### Buttons
- **Primary:** ink fill, ground text, 4px radius. **Secondary:** ground fill, ink text, `control-border` outline. Approve actions are disabled when that source has no value.

### Inputs
- **Style:** ground fill, `control-border` outline, 4px radius. Errors are plain sentences ("Enter a plain number, for example 1950.").

### Review card
- **Container:** a bordered container with no shadow. Contents in order: heading, verdict badge (plus provisional badge when needed), meaning caption, two source panels, action row.

### Source panel
- **Contents in order:** bold title and source id, label and value with unit, a caption (normalized value, period, page or section), then the verbatim quote in a mono block on `panel`.

### Charts
- **Template:** white ground, `rule` gridlines, ink text, Source Sans labels. Grouped bars, direct labels on every bar ("Pipeline", "Baseline"), a 1px ink outline on each bar, and a fixed left-to-right order.

### Navigation
- **Style:** Streamlit tabs. No sidebar.

## Do's and Don'ts

### Do:
- **Do** show source id, page or section, and the verbatim quote next to every value a person is asked to judge.
- **Do** pair every verdict colour with its name and a one-line meaning.
- **Do** keep the pipeline in Pipeline Steel (`#2a6f97`) and the baseline in Baseline Ochre (`#c9a227`) in every chart, with direct labels and an ink outline.
- **Do** put a caveat next to a headline number, in the same row.
- **Do** show model and dataset text as text, escaped before display.
- **Do** keep the source order fixed: Source A left (or first), Source B right (or second).
- **Do** use ochre-text (`#7a5f00`) for any ochre-coloured text.

### Don't:
- **Don't** use verdict colours for emphasis or decoration.
- **Don't** give "provisional" a hue, and don't use a dashed outline on anything else.
- **Don't** add shadows or fills to signal importance.
- **Don't** invent divergence types for the UI. Only `CONFIRMED_MATCH`, `SOURCE_CONFLICT`, `SILENT_OMISSION` and `SCHEMA_DRIFT` exist, and an unverifiable line is gray, not a fifth verdict.
- **Don't** show a benchmark figure without its context.
- **Don't** present the synthetic ledger as an independent source.
- **Don't** leave Streamlit's default red `primaryColor`. It collides with the conflict verdict.
