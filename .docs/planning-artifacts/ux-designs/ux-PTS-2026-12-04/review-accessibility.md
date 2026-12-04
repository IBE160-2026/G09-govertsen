# Accessibility review: PTS UX (2026-12-04)

**Scope:** `DESIGN.md`, `EXPERIENCE.md`, `mockups/*.html` and `make_mockups.py`, read together with the relevant PRD requirements. Desktop Chrome/Edge, one production planner, student project.

**Method:** Static reading of the sources. Contrast ratios are computed from the hex values with the WCAG 2.x relative luminance formula. Nothing was rendered or tested in a browser or with a screen reader, so layout and zoom points are estimates.

**Verdict:** The foundation is good. All checked text pairs pass AA, flags and rules have text, and the interaction model is simple (no drag and drop, no inline editing). No finding is critical. The gaps are mostly things the spines do not yet say: focus appearance, dialog focus, input borders, and table and form semantics. Because the spines win over the mockups, fix them there.

## High

### H1. Focus appearance is not specified
`EXPERIENCE.md` asks for "visible focus", but `DESIGN.md` has no focus token and the surfaces are both very dark and very light. One colour will not work on both: a typical blue `#005FCC` is 2.63:1 on `nav`, `progress` is 2.44:1 on `nav`, and `accent` is only about 1.2:1 on white.

**Recommendation:** In `DESIGN.md`, define a 2 px outline with 2 px offset, using `primary` `#10271F` on light areas (15.77:1 on white) and `accent` `#D8F288` on `nav` and `hero` (12.74:1 on `nav`). Use `:focus-visible` and never remove the outline.

### H2. Confirmation dialogs can pre-focus the approving button
SM-C2 and `EXPERIENCE.md` say approval is never default or pre-focused. Both actions open a confirmation, and a dialog moves focus to its first focusable element unless told otherwise. If that is the confirm button, a double press of Enter approves the import.

**Recommendation:** State that in every confirmation dialog the initial focus is on **Avbryt** or the dialog heading. Use native `<dialog>` with `showModal()`, close on Esc, and return focus to the button that opened it. Also state that Enter or Space on a deliberately focused button counts as the "deliberate click" in SM-C2, so approval stays possible by keyboard.

### H3. Input and select borders are almost invisible
The mockup border `#CBD6D0` on white is **1.49:1**. WCAG 1.4.11 requires 3:1 for the boundary that identifies a form control. The white search field on a white card is found only by this border.

**Recommendation:** Add a `border-input` token, for example `#6F8279` (4.08:1 on white, 3.73:1 on `background`). Keep `border` `#DDE5E0` for decorative card edges.

### H4. Dense job table: semantics, frozen columns and scrolling need rules
The spines ask for header cells, sticky header and frozen columns. The mockup has none of the sticky behaviour, and details that decide usability are missing:

- **Semantics:** use `<thead>`/`<tbody>`, `<th scope="col">`, Job ID as `<th scope="row">`, and a `<caption>` (may be visually hidden). The same applies to the change view and history tables.
- **Group headings:** the mockup uses a plain `<td colspan>` with a "▾" character. Use one `<tbody>` per group, with a heading cell containing a real `<button aria-expanded>`.
- **Sticky:** with a horizontal scroll wrapper, a sticky header only works if the same wrapper also scrolls vertically (for example a `max-height` tied to the window). This also keeps the horizontal scrollbar on screen, not below 63 rows.
- **Focus not hidden:** set `scroll-padding` for the sticky header and columns so a focused Job ID link is not covered.
- **Frozen width:** at 150 % zoom on a 1366 px screen the window is about 910 CSS px. After the 210 px navigation and padding, about 600 px remain, and three frozen columns may take more than half. Cap their width, or freeze only Job ID when the window is narrow.
- **Tracking a row:** with about 19 columns, add row highlight on `:hover` and `:focus-within`, with opaque backgrounds on frozen cells.
- **Row height:** `DESIGN.md` says 36 px, but the mockup stacks two lines per cell (drawing/revision, area/room), about 55 px. `EXPERIENCE.md` lists *Revisjon* as its own column. Follow the spine.

**Recommendation:** Add these as short rules under "Table" in `DESIGN.md` and under "Jobber" in `EXPERIENCE.md`.

## Medium

### M1. Form labels and errors
The mockup search field and four selects have no labels, only a placeholder or the first option. The spine already requires labels; make clear that this includes filters.

**Recommendation:** Visible `<label>` for every control. Errors as text linked with `aria-describedby` and `aria-invalid`; after a failed submit, focus the first invalid field. Mark required fields in text. Group radio choices (the Extension conflict fields) in `<fieldset>` with `<legend>`.

### M2. Date input format
`DESIGN.md` requires `dd.mm.yyyy`. A native `<input type="date">` shows the browser's locale format, which may differ on the planner's or examiner's machine.

**Recommendation:** Decide once: accept the native picker's locale format as an exception, or use a text field with a visible `dd.mm.åååå` hint and validation. The native input is simpler and has good keyboard support.

### M3. Status changes and focus after actions are not announced or placed
The state table covers what is shown, not where focus goes.

**Recommendation:** `role="alert"` for file rejection and failed approval; `role="status"` for "Reading a file", the filtered job count and confirmations. After approval or rejection, move focus to the confirmation heading. Next to a disabled **Godkjenn import**, keep the F5 message as visible text (a disabled button cannot be focused, so a tooltip would never be reached).

### M4. Keyboard efficiency on long pages
Every job link is a tab stop, and the approval buttons sit after all change view content.

**Recommendation:** Add a "Hopp til innhold" skip link and a sensible heading structure (one `h1`, `h2` per section, including job groups if easy). Keep the Job ID link as the only keyboard target per row; do not also make the row focusable. Row click should not fire while the user selects text. With "back keeps filters", also keep scroll position if cheap.

### M5. Zoom claim is an untested assumption
"80-150 %" is marked `[ASSUMPTION]`. WCAG AA expects text resize to 200 %. Full mobile reflow is reasonably out of scope (NFR-9). In the mockups, `.steps` (six fixed columns, with long words such as "Sluttkontroll"), `.two` (two fixed columns) and `.line` (150 px label) are likely to crowd or overflow first.

**Recommendation:** Keep the project proportionate: target usable at 200 % on 1920 px width (about 960 CSS px), let `.two` and `.steps` wrap, and check each screen manually once. Define font sizes in `rem` (14 px = 0.875rem) so the browser text size setting works and FR-32 becomes cheap later.

## Low

### L1. Ring and bar tracks
The ring fills against the mockup track `#4A665A` are 2.44:1 (*Sveiset*) and 2.96:1 (*Overflatebehandlet*); *Levert* is 5.08:1. The bar track `#DDE6E1` on white is 1.27:1, while the fill against the track is 5.07:1. Percentages and counts are written beside every graphic, so no information is lost. **Optional:** darken the ring track to about `#3A5448` and re-check, and add the track colours as tokens.

### L2. Small text in flags
Flags are 12 px. Contrast is good, but 13 px would read better in a dense table. The pale flag backgrounds (1.12-1.17:1 on white) are fine because the text carries the meaning. The neutral *active stage* tag looks like a flag; consider plain text for the stage.

### L3. Mockup details not to copy into the app
- `lang="no"`: prefer `lang="nb"`.
- Same title pattern is fine, but each route needs its own `<title>`.
- Hide the "↑", "↓", "+" and "▾" glyphs from screen readers (`aria-hidden`).
- Mark the current navigation item with `aria-current="page"` (the `nav-active` background alone is 1.52:1 against `nav`; text colour and weight also differ).
- Rings need their label, percentage and count readable as text; the gradient `div` itself needs no name.
- Actions that change data should be `<button>`, navigation should be `<a>`.

### L4. Tokens used in mockups but missing in DESIGN.md
`#CBD6D0`, `#E4EAE6`, `#EAF0EC`, `#DDE6E1`, `#4A665A`. Add or map them so contrast can be checked in one place. The dark theme (FR-32, Extension) has no colours yet and needs its own contrast check when built.

### L5. State the accessibility target
"Text contrast meets WCAG AA `[ASSUMPTION]`" covers text only. **Suggested wording:** "Text contrast 4.5:1 (3:1 for large text); form control borders and focus indicators 3:1. Checked with keyboard only, 200 % zoom and the browser's built-in accessibility audit." No full WCAG conformance claim is needed.

## Contrast results

| Pair | Colours | Ratio | Result |
|---|---|---|---|
| `text` on `surface` / `background` / `surface-muted` | `#14241D` on `#FFFFFF` / `#F3F5F3` / `#E9F0EB` | 16.16 / 14.75 / 13.95 | Pass |
| `text-muted` on the same three | `#55665E` | 6.09 / 5.56 / 5.26 | Pass |
| `nav-text` on `nav` | `#CFE0D8` / `#10271F` | 11.49 | Pass |
| `accent` on `nav-active` | `#D8F288` / `#27463A` | 8.39 | Pass |
| Wordmark `nav` on `accent` | `#10271F` / `#D8F288` | 12.74 | Pass |
| White on `hero` | `#FFFFFF` / `#17352A` | 13.30 | Pass |
| `on-primary` on `primary` | `#FFFFFF` / `#10271F` | 15.77 | Pass |
| `danger` on `danger-surface` / white | `#9C1C1C` | 6.91 / 8.09 | Pass |
| `warning` on `warning-surface` | `#7A4B00` / `#FFF1D6` | 6.64 | Pass |
| `ready` on `ready-surface` | `#2F5200` / `#E8F4D4` | 7.87 | Pass |
| Neutral tag | `#14241D` / `#EAF0EC` | 13.98 | Pass |
| `progress` on white / bar track | `#1B6B4A` | 6.46 / 5.07 | Pass (3:1) |
| Bar track on white | `#DDE6E1` | 1.27 | Low, see L1 |
| `ring-welded` on `hero` / track | `#5BA7E8` | 5.15 / 2.44 | Track fails 3:1, see L1 |
| `ring-surface` on `hero` / track | `#BBA6F5` | 6.26 / 2.96 | Track marginally fails |
| `ring-delivered` on `hero` / track | `#D8F288` | 10.75 / 5.08 | Pass |
| Ring track on `hero` | `#4A665A` / `#17352A` | 2.11 | Low, see L1 |
| Input border on white | `#CBD6D0` | 1.49 | **Fail**, see H3 |
| Card border on white / `background` | `#DDE5E0` | 1.28 / 1.17 | Decorative, acceptable |
| Table row line on white | `#E4EAE6` | 1.22 | Decorative, acceptable |

## Reliance on colour

No blocking issue. Flags and rule results have text, rings and bars have numbers, and completed stage steps show a date while others show "–". Keep this when building: rejected rows and conflict fields need a heading or text label, not only a red or yellow surface.
