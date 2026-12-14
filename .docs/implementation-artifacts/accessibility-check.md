# Accessibility check of the Core screens (Story 6.6, NFR)

## What was checked

| Check | How | Result |
|---|---|---|
| 200 % zoom on 1920 px (960 CSS px) | Screenshots in headless Microsoft Edge, seed data, of Oversikt, Jobber, job detail, Ny jobb, Importer, Endringsvisning, the decision page, Importlogg and Leverandører | Layout holds. Wide tables (Jobber, Importlogg) scroll sideways inside their card, as designed |
| Keyboard and markup | Review of the templates: native links, buttons, form controls and dialogs; labels; visible focus style | See the open issues |
| Automated audit with axe-core 4.14 (WCAG 2.0 to 2.2 A and AA, best practice), all stories built | Claude, headless Chromium, 15 screens, light and dark theme, dialogs closed | No findings |
| Keyboard reach and visible focus | Claude, Tab through the same 15 screens; initial focus, Esc and focus return tried on the approval and delivery dialogs | Passed |
| 200 % zoom (683 CSS px wide) | Claude, the same 15 screens | No sideways scrolling of a whole page |

The screenshots in the first row were taken from saved HTML, so scripts did not run in them. The last three rows ran against the running app.

## Open issues

| Issue | Owner |
|---|---|
| The browser's own audit (Lighthouse) has not been run; axe-core was used instead | Radmila |
| The keyboard has not been tried by hand | Radmila |
| 200 % zoom and the audit have not been run with a dialog open | Radmila |
| No screen reader has been tried | Radmila |
