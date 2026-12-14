# Traceability: brief → success metric → requirement → story → test

Generated 2026-12-04 from the PRD (§8) and the FR coverage map in `epics.md`. SM-1 … SM-12 are success criteria 1–12 of the brief. The test column names the main test files under `tests/` (without `.py`), filled in after all stories were built; more tests cite the same requirements.

| Brief criterion | Metric | Requirements | Stories | Tests |
|---|---|---|---|---|
| 1 | SM-1 | FR-1, FR-23 | 1.2, 5.1 | services/test_job_service, web/test_new_job_page, web/test_jobs_page |
| 2 | SM-2 | FR-6, FR-7 | 2.1, 2.2 | services/test_export_service, domain/test_export_rules, excel/test_supplier_file |
| 3 | SM-3 | FR-13, NFR-6 | 3.5 | domain/test_row_rules, domain/test_change_view, web/test_row_messages |
| 4 | SM-4 | FR-15a | 3.3, 3.4, 7.3 | domain/test_comparison, domain/test_change_view, web/test_change_view_page |
| 5 | SM-5 | FR-17 | 3.3, 3.4 | services/test_imports, web/test_change_view_page |
| 6 | SM-6 | FR-14a | 3.6 | domain/test_warnings |
| 7 | SM-7 | FR-24 | 4.1, 4.2, 5.2 | domain/test_flags, web/test_jobs_page |
| 8 | SM-8 | FR-19, FR-20, FR-14b, FR-15b | 7.2, 7.3, 7.4 | web/test_several_pending, web/test_conflict_choices, domain/test_comparison, domain/test_extension_warnings |
| 9 | SM-9 | FR-25 | 6.3 | domain/test_job_list, web/test_jobs_page, web/test_overview_page |
| 10 | SM-10 | FR-9 | 2.2 | excel/test_template, excel/test_supplier_file |
| 11 | SM-11 | FR-3, FR-10, FR-24 | 1.4, 2.3, 4.1, 4.2, 5.2 | services/test_new_revision, services/test_revision_marks, excel/test_template |
| 12 | SM-12 | FR-12 | 3.1, 3.2, 4.1, 4.2 | domain/test_file_checks, excel/test_reader, web/test_importer_page |
| – | SM-13 | FR-27a, FR-27b, NFR-7 | 6.6, 7.2, 7.4, 8.1, 8.2 | test_testdata, test_rule_coverage |
| – | SM-14 | FR-26, NFR-3 | 5.3 | services/test_seed, test_main; the README run itself is manual |
| – | SM-15 | FR-28, FR-14b, FR-15a, FR-15b, FR-8 | 2.1, 3.3, 3.4, 7.1, 7.2, 7.3, 7.4 | web/test_manual_update, domain/test_comparison, web/test_conflict_choices, domain/test_extension_warnings |
| – | SM-16 | FR-5, FR-21, NFR-2 | 1.3, 4.4, 5.2 | services/test_job_detail, services/test_approval, web/test_import_log_page |
| – | SM-17 | FR-33, FR-34 | 6.4, 6.5 | domain/test_progress, domain/test_job_list, web/test_overview_page |
