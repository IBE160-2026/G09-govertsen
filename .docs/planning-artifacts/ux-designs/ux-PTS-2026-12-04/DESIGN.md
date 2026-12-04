---
name: PTS
description: Sober desktop work tool for tracking supplier production jobs
status: draft
updated: 2026-12-04
sources:
  - ../../prds/prd-PTS-2026-11-08/prd.md
  - ../../prds/prd-PTS-2026-11-08/addendum.md
  - ../../briefs/PRODUCT_BRIEF.md
colors:
  background: "#FFFFFF"
  surface: "#F4F5F6"
  border: "#D5D9DD"
  text: "#1C2126"
  text-muted: "#5B646D"
  primary: "#1F4E78"
  on-primary: "#FFFFFF"
  danger: "#9C1C1C"
  danger-surface: "#FBE9E9"
  warning: "#7A4B00"
  warning-surface: "#FFF1D6"
  info: "#1F4E78"
  info-surface: "#E8F0F8"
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
  sm: "4px"
components:
  button-primary:
    backgroundColor: "{colors.primary}"
    textColor: "{colors.on-primary}"
    rounded: "{rounded.sm}"
  table-row:
    height: "32px"
  group-heading:
    backgroundColor: "{colors.surface}"
---

## Brand & Style

A work tool, not a showcase. Light background, dense table, neutral colours. Colour appears only where the production planner has to act or take note. No logo and no company names (PRD NFR-8).

`[ASSUMPTION]` The project owner chose this character. The exact colour values, font sizes and spacing above are proposals.

## Colors

| Token | Used for |
|---|---|
| `danger` | Stopped, rejected row, file rejection |
| `warning` | Delayed, warnings W8–W15, new revision, revision mismatch |
| `info` | Ready for inspection, pending import notice |
| `primary` | The one main action on a screen, links |
| neutrals | Everything else, including stage dates |

Colour never carries meaning alone: every flag also has a Norwegian text label. This also keeps the dark theme (PRD FR-32, Extension) simple, because only these tokens change.

## Typography

System font. Tabular figures for dates, weights and Job IDs, so columns line up.

## Layout & Spacing

Full window width for tables. Compact rows (`{components.table-row.height}`). The layout holds at browser zoom 80–150 % `[ASSUMPTION]`; the table scrolls sideways instead of wrapping.

## Elevation & Depth

Flat. Borders separate areas. A shadow is used only on confirmation dialogs.

## Shapes

Small radius (`{rounded.sm}`) on buttons, inputs and flag labels.

## Components

- **Action filter:** label and count, outlined. The active filter is filled with `primary`.
- **Flag label:** short text on the matching `*-surface` colour.
- **Group heading:** `{components.group-heading.backgroundColor}`, bold area and room, muted counts.
- **Table:** sticky header row and sticky identification columns, thin borders.
- **Primary button:** `{components.button-primary}`. At most one per screen. **Godkjenn import** is never pre-focused (PRD SM-C2).

## Do's and Don'ts

- Do show dates as `dd.mm.yyyy` and decimals with a comma.
- Do show an empty value as `–`.
- Don't colour stage cells just because they are filled.
- Don't use colour alone, and don't collapse warnings by default (PRD SM-C1).
