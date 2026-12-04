---
name: PTS
description: Sober desktop work tool for tracking supplier production jobs
status: final
updated: 2026-12-04
sources:
  - ../../prds/prd-PTS-2026-11-08/prd.md
  - ../../prds/prd-PTS-2026-11-08/addendum.md
  - ../../briefs/PRODUCT_BRIEF.md
colors:
  background: "#F3F5F3"
  surface: "#FFFFFF"
  surface-muted: "#E9F0EB"
  border: "#DDE5E0"
  border-input: "#6F8279"
  focus-on-light: "#10271F"
  focus-on-dark: "#D8F288"
  ring-track: "#3A5448"
  bar-track: "#DDE6E1"
  text: "#14241D"
  text-muted: "#55665E"
  nav: "#10271F"
  nav-text: "#CFE0D8"
  nav-active: "#27463A"
  accent: "#D8F288"
  hero: "#17352A"
  primary: "#10271F"
  on-primary: "#FFFFFF"
  progress: "#1B6B4A"
  ring-welded: "#5BA7E8"
  ring-surface: "#BBA6F5"
  ring-delivered: "#D8F288"
  danger: "#9C1C1C"
  danger-surface: "#FBE9E9"
  warning: "#7A4B00"
  warning-surface: "#FFF1D6"
  ready: "#2F5200"
  ready-surface: "#E8F4D4"
typography:
  body:
    fontFamily: "system-ui, 'Segoe UI', sans-serif"
    fontSize: "14px"
    lineHeight: 1.4
  heading:
    fontFamily: "system-ui, 'Segoe UI', sans-serif"
    fontSize: "20px"
    fontWeight: 600
spacing:
  xs: "4px"
  sm: "8px"
  md: "16px"
  lg: "24px"
rounded:
  sm: "8px"
  md: "12px"
  pill: "999px"
components:
  nav:
    backgroundColor: "{colors.nav}"
    textColor: "{colors.nav-text}"
    width: "210px"
  button-primary:
    backgroundColor: "{colors.primary}"
    textColor: "{colors.on-primary}"
    rounded: "{rounded.sm}"
  card:
    backgroundColor: "{colors.surface}"
    rounded: "{rounded.md}"
  table-row:
    height: "36px"
  group-heading:
    backgroundColor: "{colors.background}"
---

## Brand & Style

A calm work tool with a clear overview: dark green side navigation, light content area, white cards, and progress shown as rings and bars. The wordmark is the text "PTS". No logo and no company names (PRD NFR-8).

The project owner approved this direction on the mockups in `mockups/`. The spines win over the mockups.

## Colors

| Token | Used for |
|---|---|
| `nav`, `nav-active`, `accent` | Side navigation and wordmark |
| `hero` | The progress panel at the top of Oversikt |
| `progress`, `ring-*` | Progress bars and rings |
| `danger` | Stopped, rejected row, file rejection |
| `warning` | Delayed, warnings W8–W15, new revision, revision mismatch |
| `ready` | Ready for inspection |
| `primary` | The one main action on a screen |

Colour never carries meaning alone: flags have text labels, and every ring and bar has its numbers next to it.

## Typography

System font. Screen title 30px semibold, card figure 26px bold, body `{typography.body.fontSize}`. Tabular figures for dates, weights and Job IDs.

## Layout & Spacing

Side navigation (`{components.nav.width}`) and a content area with cards separated by `{spacing.md}`. Tables use the full width and scroll sideways. The layout is usable at 200 % zoom on a 1920 px wide screen, and cards and steps wrap. Font sizes are set in `rem`. The dark theme (PRD FR-32) gets its colours and its own contrast check when it is built.

## Elevation & Depth

Flat. Cards are separated by borders. A shadow is used only on dialogs.

## Shapes

Cards `{rounded.md}`, buttons and inputs `{rounded.sm}`, flag labels `{rounded.pill}`.

## Components

- **Focus:** 2 px outline with 2 px offset, `focus-on-light` on light areas and `focus-on-dark` on `nav` and `hero`. Never removed.
- **Form field:** visible label, `border-input`, error text next to the field.
- **Dialog:** title, short text, **Avbryt** and the action.
- **Navigation:** current item marked by `nav-active`, `accent` text and weight.
- **Group heading:** a button showing open or closed.
- **Progress ring:** percentage in the middle, "n av N" below.
- **Progress bar:** label, bar, count and percentage.
- **Action card:** title, large number, short next step. The whole card is a link.
- **Flag label:** short text on the matching `*-surface` colour.
- **Table:** sticky header row and identification columns, thin row borders.
- **Primary button:** at most one per screen. **Godkjenn import** is never pre-focused (PRD SM-C2).

## Do's and Don'ts

- Do show dates as `dd.mm.yyyy`, decimals with a comma and an empty value as `–`.
- Don't use colour alone, and don't collapse warnings by default (PRD SM-C1).
- Don't add logos, company names or real drawing numbers to the app or the mockups.
