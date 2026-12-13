# Accessibility check of the Core screens (Story 6.6, NFR)

## What was checked

| Check | How | Result |
|---|---|---|
| 200 % zoom on 1920 px (960 CSS px) | Screenshots in headless Microsoft Edge, seed data, of Oversikt, Jobber, job detail, Ny jobb, Importer, Endringsvisning, the decision page, Importlogg and Leverandører | Layout holds. Wide tables (Jobber, Importlogg) scroll sideways inside their card, as designed |
| Keyboard and markup | Review of the templates: native links, buttons, form controls and dialogs; labels; visible focus style | See the open issues |

The screenshots were taken from saved HTML, so scripts did not run in them.

## Open issues

| Issue | Owner |
|---|---|
| The browser's accessibility audit (Edge or Chrome: F12, Lighthouse, Accessibility) has not been run on any screen | Radmila |
| No screen has been tried with the keyboard alone in a real browser, including the confirmation dialogs (Tab, Enter, Esc, focus back to the button) | Radmila |
| 200 % zoom has not been checked on the screens with a dialog open | Radmila |
