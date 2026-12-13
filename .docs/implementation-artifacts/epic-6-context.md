# Epic 6 Context: Complete Core

<!-- Compiled from planning artifacts. -->

## Goal

Editing, delivery, action filters, search, the progress overview and all Core example files.

## Stories

- 6.1 Edit a job
- 6.2 Register delivery
- 6.3 Filter by what needs action
- 6.4 Search the job list
- 6.5 See the progress overview
- 6.6 Complete the Core example files and README

## Requirements & Constraints

- Editing changes room, area, drawing number, supplier and due date only; no history entry.
- Delivery closes a job; a future date is refused; history records user and time; missing stage dates are named in the confirmation; a closed job is left out of supplier files and its rows are not applied.
- Flag filters: one at a time, with counts; closed jobs hidden unless chosen.
- Search: part of Job ID, drawing number, room or comment, ignoring case.
- Overview: open and delivered jobs; shares rounded half up; it becomes the start page.

## Technical Decisions

- Only services write; a delivery writes the job and its history entry in one transaction.
- Filters, search, counts and progress are pure domain functions, the same everywhere.
