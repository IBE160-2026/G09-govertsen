# Spine Pair Review — PTS

Reviewed 2026-12-04: `DESIGN.md`, `EXPERIENCE.md`, `mockups/`, `.memlog.md`, against the PRD, the product brief and the addendum, including the changes of 2026-12-04.

## Overall verdict

The direction is clear and the requirement counts hold: 39 requirements, split into 22 Core minimum, 6 rest of Core and 11 Extension. The spine pair is not yet a complete contract: two core journeys have no flow, no flow has a failure path, component and state coverage are thin, and two mockups miss required content. The 2026-12-04 edits left real contradictions in the PRD (group headings, *Ready for inspection*, "overview"), which should be fixed before architecture and stories.

Severity count: 0 critical, 9 high, 16 medium, 10 low.

## 0. PRD, brief and addendum (changes of 2026-12-04)

Not a rubric category; added on request. Counts checked: FR list, §7.1 (3+5+7+4+3 = 22; 6; 11), 14 Core and 4 Extension example files. All correct.

### Findings
- **[high]** The §0.1 row says the dashboard groups by area and room "with counts per stage in each group heading". FR-23 says the heading names area, room and "the number of jobs listed" only. The later `.memlog.md` decision ("group headings show only job count") confirms FR-23 (PRD §0.1; FR-23). *Fix:* correct the §0.1 row.
- **[high]** The Glossary defines *Ready for inspection* as "a job whose active stage is Inspected or Final inspection". FR-24 now adds "and the job is not stopped" (PRD §3 vs FR-24). The brief does not state the stopped rule either. *Fix:* add it to the Glossary and the brief (including its change log).
- **[high]** §7.1 build step 5 is "Dashboard and demo data: overview, flags, seed data (FR-23, FR-24, FR-26)". "Overview" (*Oversikt*) now means FR-33, which is not in the Core minimum. A story writer could pull FR-33 into the minimum (PRD §7.1; §3 *Dashboard*). *Fix:* write "job list, flags, seed data".
- **[medium]** Weight has no normalization or input-format rule. FR-8 only normalizes dates and *Stoppet*. R8 does not say whether a text cell such as "12,5" or "12.5" is a number, while R5 does say which text dates are accepted. `invalid-weight.xlsx` ("Text ... one valid decimal weight") is therefore not testable without a guess. The decimal comma is only stated in `DESIGN.md`. *Fix:* define accepted forms and numeric comparison in FR-8 and FR-13, and name the cell values in FR-27a.
- **[medium]** FR-26 requires seed data for "every active stage and every flag" only. SM-17 and FR-33 to FR-35 also need delivered jobs, several areas, jobs without an area, and weights (PRD FR-26, SM-17). *Fix:* extend FR-26.
- **[medium]** SM-17 ("figures and search results match the seed data") has no stated expected values, and FR-33 does not define rounding of shares, the zero-job case, or whether a delivered job with missing stage dates counts as not welded. *Fix:* define these and require documented expected figures for the seed data.
- **[medium]** UJ-4 lists FR-33 and FR-35 under "Realized by", but its path has no step for the overview, search or report. FR-35 is Extension and is not marked as such in a Core journey. FR-34 is not in the journey (PRD §2.4). *Fix:* add path steps and mark FR-35 "(Extension)".
- **[medium]** §0 "Traceability" lists the support requirements without FR-34, while the list at the end of §2.4 includes it (PRD §0 vs §2.4). *Fix:* add FR-34.
- **[medium]** The brief's scope paragraph lists the Extension as "... supplier management, and theme and text size" and omits the progress report, which the same brief lists under "In v1" (brief, Scope). *Fix:* add it.
- **[low]** PRD §0 still says "Product brief ... (v5)"; the brief is at version 6.
- **[low]** §0.1 says "The first table ... The second ..." but there are now three tables.
- **[low]** The §4.5 description still describes one list ("It lists jobs with their key fields and flags"), not two screens.
- **[low]** SM-17 is listed before SM-13 under "Secondary". FR-32 and FR-35 have no success metric.
- **[low]** FR-35 "shows ... the figures of FR-33" does not say whether action counts and pending imports are included, or whether the area/room limit also applies to the main figures. FR-32 does not say what the three text sizes are in measurable terms.

## 1. Flow coverage — thin

Checked UJ-1 to UJ-6 against Key Flows.

### Findings
- **[high]** UJ-1 and UJ-3 are Core journeys but have no flow, only one sentence ("follow the PRD with the surfaces above"). Generate supplier file and new revision have no specified interaction (EXPERIENCE, Other journeys). *Fix:* add both flows with steps, climax and failure path (no open jobs).
- **[medium]** Neither written flow has a failure path, although UJ-2 has three edge cases (file rejection, R2 row, W12). *Fix:* add them.
- **[medium]** "Morning round (UJ-4)" drops the phone call (Ext.) and *Registrer levert* (Core). Its order (ready, stopped, delayed) differs from UJ-4 (stopped, ready, delayed), and the flows do not use the verbatim journey titles. The climax "knows which rooms are behind" is not supported: FR-33 shows progress per room, not whether a room is behind schedule. *Fix:* align with UJ-4 (or update the PRD order) and reword the climax.

## 2. Token completeness — adequate

All `{path.to.token}` references resolve and all colours have hex values.

### Findings
- **[medium]** FR-32 requires a dark theme, but there are only light values and the deferral is not stated (DESIGN, colors). *Fix:* add dark tokens or say they are defined when FR-32 is built.
- **[medium]** Contrast targets are not stated per load-bearing combination (flag text on `*-surface`, `nav-text` on `nav`, `accent`, rings on `hero`); only an `[ASSUMPTION]` for AA in EXPERIENCE.
- **[low]** The 30px screen title and 26px card figure are in prose but not tokens (`heading` is 20px). Mockups use colours with no token (button and input border, neutral tag, ring track).

## 3. Component coverage — thin

### Findings
- **[high]** The two spines do not share a component list. DESIGN names Progress ring, Progress bar, Action card, Flag label, Table, Primary button (and in YAML nav, card, table-row, group-heading). EXPERIENCE "Component Patterns" is organised by screen, with no behaviour for ring, bar, flag label, buttons, dialogs, forms or navigation (DESIGN, Components; EXPERIENCE, Component Patterns). *Fix:* use one set of names with a visual row and a behaviour row for each, including dialog, form field, file upload and collapsible group heading.

## 4. State coverage — thin

### Findings
- **[high]** Several surfaces have no states: Importer (no pending imports, no file chosen), Importlogg (empty, and which columns FR-21 requires), Leverandører (generate succeeded, last sent date), Ny jobb (missing field and invalid date, FR-1), Ny revisjon (same revision saved, FR-3), Jobb (empty history), job package preview. *Fix:* add them to State Patterns.
- **[medium]** FR-30 requires the change view to say that a stop reason was ignored. Neither Endringsvisning nor State Patterns mentions it.
- **[low]** No general state for a failed save or load outside approval, and none for loading other than reading a file.

## 5. Visual reference coverage — adequate

All four HTML mockups are linked from the IA table, and spines-win is stated. `imports/` is empty. `make_mockups.py` is not mentioned.

### Findings
- **[high]** `jobber.html` has no columns for stopped and reason, due date, expected date or last export date, all required by FR-23 and listed in EXPERIENCE. The *Stoppet* flag has no reason (FR-24), identification columns are not frozen, and *Vis lukkede jobber* and **Nullstill** are missing. These are the mockups the owner approved. *Fix:* update the mockup or list the omissions next to the link.
- **[high]** `jobb.html` history has no user-name column (FR-5, FR-22), but EXPERIENCE states "The history and the mockup columns follow PRD FR-5, including the user name". The statement is false. The page also does not show the active stage. *Fix:* add both to the mockup.
- **[medium]** `endringsvisning.html` lacks the filter and the list of unchanged jobs, although its summary says 2 unchanged. It also shows warnings in a separate block only, while EXPERIENCE says a job with a warning and changes "shows the warning with its changes".
- **[low]** "Spines win" is stated for the mockups in both files in slightly different words; `make_mockups.py` should be named as the generator.

## 6. Bloat & overspecification — strong

Both files are short and mostly point to the PRD. No findings.

## 7. Inheritance discipline — adequate

Source paths resolve.

### Findings
- **[medium]** UX adds product behaviour that the PRD does not have: one flag filter at a time, groups open by default, *Uten område*, ascending group order, confirmation on approve and reject, filters kept on back navigation, zoom 80 to 150 %. They are tagged `[ASSUMPTION]` but not confirmed or indexed. CLAUDE.md requires asking first. *Fix:* confirm with the owner, then move the requirement-level ones into the PRD.
- **[medium]** Screen labels *Importer*, *Leverandører*, *Importlogg*, *Rapport*, *Visningsvalg*, *Ny jobb*, *Klar for kontroll*, *Forsinket*, *Ny revisjon / avvik* are not in PRD §3.1, which NFR-10 names as the label source. *Fix:* add a label table to §3.1 or to EXPERIENCE.
- **[low]** IA FR column omits several FRs (for example FR-7 to FR-10, FR-12 to FR-14, FR-17, FR-22, FR-24 on Jobb, FR-30), so FR-to-surface tracing is incomplete.
- **[low]** `.memlog.md` still records the superseded "stage counts in group headings, added to PRD FR-23" without marking it replaced, and cites "brief v6" while neither spine's `sources` states a version.

## 8. Shape fit — adequate

DESIGN section order is canonical. All required EXPERIENCE sections are present; Responsive is defensibly omitted (desktop only).

### Findings
- **[medium]** No Inspiration & Anti-patterns section, although `.memlog.md` records a reference spreadsheet and an example prototype that shaped the direction. *Fix:* add a short section, with structure only and no names.
- **[medium]** Accessibility Floor does not cover keyboard behaviour of dialogs (focus trap, Esc, initial focus, which matters for SM-C2), collapsible group headings (expanded state), or text alternatives for progress rings.

## Mechanical notes

- Outside the reviewed set, but a risk for grading: `.docs/planning-artifacts/architecture/technology.md` describes a different application and names a real company and product. This conflicts with NFR-8 and CLAUDE.md ("only fictional data") and could be read as the PTS architecture. **[high]** *Fix:* the owner should remove it from this repository (and check git history). The name is deliberately not repeated here.
- Frontmatter: both spines are `status: draft`; set to final after fixes.
- The addendum A3 still shows the old comment flag; it is clearly marked superseded, so no change is needed.
- No Mermaid diagrams.
