"""The web application shell."""

import hashlib
import logging
from dataclasses import replace
from datetime import date
from pathlib import Path, PureWindowsPath
from typing import Annotated
from urllib.parse import urlencode

from fastapi import FastAPI, Form, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from starlette.concurrency import run_in_threadpool
from starlette.datastructures import UploadFile as StarletteUploadFile
from starlette.exceptions import HTTPException

from pts.clock import Clock
from pts.domain.cells import CellKind
from pts.domain.change_view import ChangeView
from pts.domain.comparison import STOP_CONFLICT, Choice
from pts.domain.fields import (
    CHOICE_LABELS,
    FIELDS,
    FIELDS_BY_KEY,
    STAGE_KEYS,
    YES_NO_LABELS,
    FieldType,
    normalize_text,
)
from pts.domain.file_checks import F1, MAX_FILE_BYTES, TOO_BIG, FileProblem
from pts.domain.flags import Flag, job_flags
from pts.domain.history import MANUAL_UPDATE
from pts.domain.imports import APPROVED, REJECTED
from pts.domain.job_list import (
    ACTION_FILTERS,
    JobFilter,
    action_counts,
    group_jobs,
    matches,
)
from pts.domain.jobs import EDIT_JOB_FIELDS, NEW_JOB_FIELDS, is_open
from pts.domain.manual_update import MANUAL_FIELDS
from pts.domain.progress import Share, progress
from pts.domain.warnings import stage_warnings
from pts.services.errors import (
    AppError,
    FileRejected,
    SupplierHasPendingImport,
    UpdateRefused,
)
from pts.services.exports import (
    EXPORT_FAILED,
    NO_OPEN_JOBS,
    UNKNOWN_SUPPLIER,
    export_file_path,
    generate_supplier_file,
    get_export,
    list_suppliers_with_last_export,
)
from pts.services.import_log import get_log_entry, list_log
from pts.services.imports import (
    IMPORT_CHANGED,
    IMPORT_DECIDED,
    IMPORT_HAS_CONFLICTS,
    UNKNOWN_IMPORT,
    UPLOAD_FAILED,
    ImportChangeView,
    approve_import,
    get_change_view,
    get_decision,
    list_pending_imports,
    receive_upload,
    reject_import,
    save_choices,
)
from pts.services.job_packages import (
    INVALID_PACKAGE,
    PACKAGE_CHANGED,
    UNKNOWN_PACKAGE_SUPPLIER,
    PackagePreview,
    create_package,
    preview_package,
)
from pts.services.jobs import (
    INVALID_DELIVERY,
    INVALID_JOB,
    INVALID_REVISION,
    JOB_CHANGED,
    JOB_CLOSED,
    JOB_OPEN,
    UNKNOWN_JOB,
    JobDetail,
    close_job,
    create_job,
    edit_job,
    get_job_detail,
    latest_change,
    list_jobs,
    register_delivery,
    register_new_revision,
    reopen_job,
    update_by_hand,
)
from pts.services.seed import init_database
from pts.services.suppliers import (
    INVALID_SUPPLIER,
    create_supplier,
    list_suppliers,
    rename_supplier,
)
from pts.services.suppliers import UNKNOWN_SUPPLIER as UNKNOWN_SUPPLIER_NAME
from pts.settings import Settings
from pts.web.display import (
    field_label,
    row_problem,
    show_cell,
    show_date,
    show_file_text,
    show_history_value,
    show_time,
    show_value,
    value_in_sentence,
)
from pts.web.security import SECURITY_HEADERS, local_only, security_headers
from pts.web.texts import (
    ACTION_FILTER,
    ACTION_LABELS,
    ACTIONS_TITLE,
    ACTIVE_STAGE_LABEL,
    ACTIVE_STAGES,
    ADD_SUPPLIER,
    ALL_CHOICES,
    ALREADY_CLOSED,
    APPLY_FILTER,
    APPROVAL_CHANGED,
    APPROVAL_FAILED,
    APPROVAL_REFUSED,
    APPROVE_BUTTON,
    APPROVE_CONFIRM,
    APPROVE_EFFECT,
    APPROVE_QUESTION,
    APPROVE_REMAINING,
    APPROVED_STATUS,
    APPROVED_TITLE,
    AREA_FILTER,
    AREA_TABLE_TITLE,
    BACK_TO_OVERVIEW,
    BACK_TO_SUPPLIERS,
    CANCEL,
    CARD_NEXT,
    CHANGE_VIEW_TITLE,
    CHANGES_TITLE,
    CHOICES_SAVED,
    CHOICES_STALE,
    CHOICES_UNSAVED,
    CHOOSE_FILE_FIRST,
    CHOSEN_KEEP,
    CHOSEN_USE_FILE,
    CLEAR_FILTER,
    CLOSE_BUTTON,
    CLOSE_CONFIRM,
    CLOSE_EFFECT,
    CLOSE_QUESTION,
    CLOSED_BY_HAND,
    CLOSED_NOTE,
    CLOSED_SHOWN,
    CLOSED_TITLE,
    CONFLICT_STOP_LABEL,
    CONFLICT_VALUES,
    CONFLICTS_BLOCK,
    CONFLICTS_NOTE,
    CONFLICTS_TITLE,
    CURRENT_REVISION_LABEL,
    DATE_HINT,
    DATES_OF_TOTAL,
    DECIDED_AT_LABEL,
    DELIVER_BUTTON,
    DELIVER_CONFIRM,
    DELIVER_DATE_LABEL,
    DELIVER_MISSING,
    DELIVER_QUESTION,
    DELIVERED_SHOWN,
    DELIVERED_STATUS,
    DISPLAY_SAVED,
    DISPLAY_TITLE,
    DOWNLOAD_FILE,
    DOWNLOAD_STARTS,
    EDIT_BUTTON,
    EDIT_TITLE,
    ERROR_TITLE,
    EXPORT_DATE_LABEL,
    EXPORT_DONE,
    EXPORT_DONE_TITLE,
    EXPORT_FAILED_MESSAGE,
    EXPORT_FILE_MISSING,
    EXPORT_ID_LABEL,
    EXPORT_NOT_CREATED,
    FIELD_COLUMN,
    FIGURE_COLUMNS,
    FIGURES_TITLE,
    FILE_ACCEPTED,
    FILE_NAME_LABEL,
    FILE_REJECTED_MESSAGE,
    FILE_REJECTED_UNNAMED,
    FILE_VALUE_COLUMN,
    FILTER_LABEL,
    FILTER_LABELS,
    FLAG_LABELS,
    FLAGS_LABEL,
    GROUP_HEADING,
    HISTORY_SOURCES,
    IGNORED_STOP_REASON,
    IMPORT_TITLE,
    JOB_CLOSED_STATUS,
    JOB_COLUMN,
    JOB_COUNT_LABEL,
    JOB_CREATED,
    JOB_REOPENED_STATUS,
    JOB_UPDATED,
    KEEP_PTS_VALUE,
    LAST_EXPORT_LABEL,
    LOG_COLUMNS,
    LOG_ENTRY_TITLE,
    LOG_REJECTED_NOTE,
    LOG_TITLE,
    MAKE_SUPPLIER_FILE,
    MAKE_SUPPLIER_FILE_FOR,
    NEEDS_SCRIPT,
    NEW_JOB,
    NEW_REVISION_LABEL,
    NEW_REVISION_TITLE,
    NEW_SUPPLIER_TITLE,
    NO_AREA,
    NO_CHANGES,
    NO_COMPARED_JOBS,
    NO_FILE_MESSAGE,
    NO_HISTORY,
    NO_JOBS,
    NO_LOG_ENTRIES,
    NO_MATCHING_JOBS,
    NO_OPEN_JOBS_LISTED,
    NO_OPEN_JOBS_MESSAGE,
    NO_PENDING_IMPORTS,
    NO_REJECTED_ROWS,
    NO_REPORT_JOBS,
    NO_UNCHANGED_BESIDE_REJECTED,
    NO_UNCHANGED_JOBS,
    NO_WARNINGS,
    NOT_CHOSEN,
    NOT_CLOSED,
    NOT_DECIDED,
    NOT_DELIVERED,
    NOT_REOPENED,
    NOT_SAVED_FIELDS,
    NOTHING_STORED,
    OF_TOTAL,
    OVERVIEW_TITLE,
    PACKAGE_CELL_VALUE,
    PACKAGE_CHANGED_MESSAGE,
    PACKAGE_CHOOSE_SUPPLIER,
    PACKAGE_CREATE_BUTTON,
    PACKAGE_CREATE_TITLE,
    PACKAGE_CREATED,
    PACKAGE_EXISTS,
    PACKAGE_FILE_LABEL,
    PACKAGE_FORMULA,
    PACKAGE_NO_ROWS,
    PACKAGE_NO_SUPPLIER,
    PACKAGE_NOT_CREATED,
    PACKAGE_NOTHING_YET,
    PACKAGE_PREVIEW_BUTTON,
    PACKAGE_REJECTED,
    PACKAGE_REPEATED,
    PACKAGE_ROW,
    PACKAGE_SEE_JOBS,
    PACKAGE_SKIPPED_TITLE,
    PACKAGE_SUMMARY,
    PACKAGE_SUPPLIER_LABEL,
    PACKAGE_TEMPLATE_HINT,
    PACKAGE_TITLE,
    PACKAGE_WARNING_COLUMN,
    PENDING_CARD,
    PENDING_IMPORTS_TITLE,
    PRINT_REPORT,
    PTS_VALUE_COLUMN,
    READING_FILE,
    REJECT_BUTTON,
    REJECT_CONFIRM,
    REJECT_EFFECT,
    REJECT_QUESTION,
    REJECTED_ROWS_NOTE,
    REJECTED_ROWS_TITLE,
    REJECTED_STATUS,
    REJECTED_TITLE,
    REJECTION_FAILED,
    RENAME_SUPPLIER,
    RENAME_SUPPLIER_FOR,
    RENAME_SUPPLIER_TITLE,
    REOPEN_BUTTON,
    REOPEN_CONFIRM,
    REOPEN_EFFECT,
    REOPEN_EFFECT_DELIVERED,
    REOPEN_QUESTION,
    REPORT_ALL_JOBS,
    REPORT_COLUMNS,
    REPORT_DATE,
    REPORT_LIMITS,
    REPORT_TITLE,
    RESULT_LABEL,
    RESULT_LABELS,
    REVISION_COLUMNS,
    REVISION_NOT_SAVED,
    REVISION_REGISTERED,
    REVISION_UNCHANGED,
    REVISIONS_TITLE,
    RING_LABELS,
    ROOM_FILTER,
    ROOM_NAME,
    ROOM_PROGRESS_TITLE,
    ROOM_TABLE_TITLE,
    ROW_NUMBER,
    ROW_WITHOUT_JOB_ID,
    SAVE_CHANGES,
    SAVE_CHOICES,
    SAVE_JOB,
    SAVE_REVISION,
    SEARCH_LABEL,
    SEE_LOG_ENTRY,
    SEE_PENDING_IMPORT,
    SHOW_CLOSED,
    SHOW_REPORT,
    STAGE_PROGRESS_TITLE,
    STAGE_WARNINGS_HEADING,
    STATUS_LABEL,
    STOPPED_WITH_REASON,
    SUMMARY_TITLE,
    SUPPLIER_COLUMN,
    SUPPLIER_CREATED,
    SUPPLIER_FILE_COLUMN,
    SUPPLIER_FILTER,
    SUPPLIER_HAS_PENDING_IMPORT_MESSAGE,
    SUPPLIER_NAME_ERRORS,
    SUPPLIER_NAME_LABEL,
    SUPPLIER_NOT_SAVED,
    SUPPLIER_RENAMED,
    SUPPLIERS_TITLE,
    TEXT_SIZE_LABEL,
    TEXT_SIZES,
    THEME_LABEL,
    THEMES,
    UNCHANGED_TITLE,
    UPDATE_BUTTON,
    UPDATE_CHANGED,
    UPDATE_CLOSED,
    UPDATE_NOTHING,
    UPDATE_REASON_IGNORED,
    UPDATE_REFUSED_MESSAGE,
    UPDATE_SAVE,
    UPDATE_SAVED,
    UPDATE_TITLE,
    UPLOAD_BUTTON,
    UPLOAD_FAILED_MESSAGE,
    UPLOAD_LABEL,
    UPLOADED_AT_LABEL,
    USE_FILE_VALUE,
    USER_LABEL,
    WARNINGS_TITLE,
    and_list,
    changed_jobs,
    closed_jobs,
    delivery_error,
    field_error,
    file_problem,
    job_count,
    job_row_count,
    rejected_rows,
    rows_text,
    unchanged_jobs,
    unresolved_conflicts,
    warnings,
)

WEB_DIR = Path(__file__).parent
templates = Jinja2Templates(directory=WEB_DIR / "templates")
logger = logging.getLogger("pts")

# (path, Norwegian label)
PAGES = [
    ("/oversikt", "Oversikt"),
    ("/jobber", "Jobber"),
    ("/importer", "Importer"),
    ("/leverandorer", "Leverandører"),
    ("/importlogg", "Importlogg"),
    ("/rapport", REPORT_TITLE),
    ("/visningsvalg", DISPLAY_TITLE),
]


def _static_version(name: str) -> str:
    """Changes whenever the static file changes, so a browser never keeps an old copy."""
    return hashlib.sha256((WEB_DIR / "static" / name).read_bytes()).hexdigest()[:12]


CSS_VERSION = _static_version("pts.css")
IMPORTER_JS_VERSION = _static_version("importer.js")
DECISION_JS_VERSION = _static_version("decision.js")
JOBS_JS_VERSION = _static_version("jobs.js")
ONCE_JS_VERSION = _static_version("once.js")
REPORT_JS_VERSION = _static_version("report.js")


# The display choices are kept in the browser (FR-32): a cookie per choice, never job data.
THEME_COOKIE = "pts_theme"
SIZE_COOKIE = "pts_size"
DEFAULT_THEME = "light"
DEFAULT_SIZE = "normal"
COOKIE_AGE = 400 * 24 * 60 * 60  # the longest Chrome and Edge keep a cookie


def _display_choice(request: Request) -> tuple[str, str]:
    """(theme, text size) from the cookies; anything unknown is the default."""
    theme = request.cookies.get(THEME_COOKIE, "")
    size = request.cookies.get(SIZE_COOKIE, "")
    return (
        theme if theme in THEMES else DEFAULT_THEME,
        size if size in TEXT_SIZES else DEFAULT_SIZE,
    )


def render(request: Request, template: str, status_code: int = 200, **context) -> HTMLResponse:
    theme, text_size = _display_choice(request)
    return templates.TemplateResponse(
        request,
        template,
        {
            "pages": PAGES,
            "css_version": CSS_VERSION,
            "theme": theme,
            "text_size": text_size,
            **context,
        },
        status_code=status_code,
    )


# The detail shows the creation confirmation when the query has `opprettet=1`,
# and the revision confirmation when it has `revisjon=ny` or `revisjon=uendret` and
# `rev` equals the current revision, so a stale reload or bookmark shows nothing.
CREATED_FLAG = "1"
REVISION_CHANGED_FLAG = "ny"
REVISION_UNCHANGED_FLAG = "uendret"

# Shown in the heading or as stage steps, so not repeated in the field list.
_NOT_IN_FIELD_LIST = {"job_id", "drawing_number", "revision", *STAGE_KEYS}

Text = Annotated[str, Form()]


def _job_form(
    request: Request,
    values: dict[str, str],
    errors: dict[str, str],
    specs: tuple,
    **page,
) -> HTMLResponse:
    """The form of «Ny jobb» and «Rediger»; `page` holds title, action and button texts."""
    with request.app.state.sessions() as session:
        suppliers = list_suppliers(session)
    fields = [
        {
            "key": spec.key,
            "label": spec.label,
            "required": spec.required,
            "is_supplier": spec.type is FieldType.SUPPLIER,
            "hint": DATE_HINT if spec.type is FieldType.DATE else None,
            "value": values.get(spec.key, ""),
            "error": field_error(errors[spec.key], spec) if spec.key in errors else None,
        }
        for spec in specs
    ]
    first_error = next((field["key"] for field in fields if field["error"]), None)
    return render(
        request,
        "job_new.html",
        nav_path="/jobber",
        fields=fields,
        suppliers=suppliers,
        first_error=first_error,
        not_saved=NOT_SAVED_FIELDS,
        cancel_label=CANCEL,
        **page,
    )


def _new_job_page(request: Request, values: dict[str, str], errors: dict[str, str]):
    return _job_form(
        request,
        values,
        errors,
        NEW_JOB_FIELDS,
        title="Ny jobb",
        action="/jobber/ny",
        save_label=SAVE_JOB,
        cancel_href="/jobber",
    )


def _edit_job_page(request: Request, job_id: str, values: dict[str, str], errors: dict[str, str]):
    return _job_form(
        request,
        values,
        errors,
        EDIT_JOB_FIELDS,
        title=EDIT_TITLE.format(job_id=job_id),
        action=f"/jobber/{job_id}/rediger",
        save_label=SAVE_CHANGES,
        cancel_href=f"/jobber/{job_id}",
    )


# The area filter value for «Uten område»; no real area is expected to be written so.
NO_AREA_VALUE = "__uten__"

# The list's columns after the three frozen ones, as (registry or computed key, label).
LIST_COLUMNS = (
    "area",
    "room",
    "supplier",
    "active_stage",
    *STAGE_KEYS,
    "weight",
    "comment",
    "stopped",
    "stop_reason",
    "due_date",
    "expected_delivery_date",
    "last_export_date",
)
FROZEN_COLUMNS = ("job_id", "drawing_number", "revision")
# The flags stand after the active stage (UX column order).
FLAGS_AFTER = LIST_COLUMNS.index("active_stage") + 1


def _column_label(key: str) -> str:
    labels = {
        "flags": FLAGS_LABEL,
        "active_stage": ACTIVE_STAGE_LABEL,
        "last_export_date": LAST_EXPORT_LABEL,
    }
    return labels.get(key) or field_label(key)


def _flags(job: dict, today: date) -> list[tuple[str, str]]:
    """The job's flags as (CSS name, label); «Stoppet» names its reason."""
    shown = []
    for flag in job_flags(job, today):
        label = FLAG_LABELS[flag]
        if flag == Flag.STOPPED and job["stop_reason"]:
            reason = show_value("stop_reason", job["stop_reason"])
            label = STOPPED_WITH_REASON.format(reason=reason)
        shown.append((flag.value.replace("_", "-"), label))
    return shown


def _cell(job: dict, key: str) -> str:
    if key == "active_stage":
        if job["delivered_date"] is not None:
            return DELIVERED_SHOWN.format(date=show_date(job["delivered_date"]))
        if job["closed_by_hand"]:
            return CLOSED_SHOWN
        return ACTIVE_STAGES[job[key]]
    if key == "last_export_date":
        return show_date(job[key])
    return show_value(key, job[key])


def _options(values, chosen: str, keep: tuple[str, str] | None) -> list[dict]:
    """A filter's choices from (value, label) pairs, sorted by label ignoring case. `keep`
    is the chosen pair, offered also when no listed job has it."""
    pairs = set(values)
    if keep and all(value != keep[0] for value, _ in pairs):
        pairs.add(keep)
    ordered = sorted(pairs, key=lambda pair: (pair[1].casefold(), pair[1]))
    return [
        {"value": value, "label": label, "selected": value == chosen} for value, label in ordered
    ]


def _jobs_page(
    request: Request,
    supplier: str,
    room: str,
    area: str,
    action: str,
    show_closed: bool,
    search: str,
) -> HTMLResponse:
    search = search.strip()
    with request.app.state.sessions() as session:
        jobs = list_jobs(session)
    wanted = JobFilter(
        supplier or None,
        room or None,
        None if not area else "" if area == NO_AREA_VALUE else area,
        action or None,
        show_closed,
        search,
    )
    today = request.app.state.clock.today()
    groups = group_jobs(job for job in jobs if matches(job, wanted, today))
    counts = action_counts(jobs, wanted, today)
    # A choice that could only give an empty list (all its jobs hidden as closed) is left out.
    offered = [j for j in jobs if matches(j, JobFilter(include_closed=show_closed), today)]
    filters = [
        (
            "leverandor",
            SUPPLIER_FILTER,
            _options(
                ((j["supplier"],) * 2 for j in offered),
                supplier,
                (supplier, supplier) if supplier else None,
            ),
        ),
        (
            "omrade",
            AREA_FILTER,
            _options(
                ((j["area"], j["area"]) if j["area"] else (NO_AREA_VALUE, NO_AREA) for j in jobs),
                area,
                None if not area else (area, NO_AREA if area == NO_AREA_VALUE else area),
            ),
        ),
        (
            "rom",
            ROOM_FILTER,
            _options(((j["room"],) * 2 for j in offered), room, (room, room) if room else None),
        ),
        (
            "flagg",
            ACTION_FILTER,
            [
                {
                    "value": key,
                    "label": f"{ACTION_LABELS[key]} ({counts[key]})",
                    "selected": key == action,
                }
                for key in ACTION_FILTERS
            ],
        ),
    ]
    return render(
        request,
        "jobs.html",
        title="Jobber",
        jobs_js_version=JOBS_JS_VERSION,
        new_job=NEW_JOB,
        job_package=PACKAGE_TITLE,
        filters=filters,
        all_choices=ALL_CHOICES,
        apply_filter=APPLY_FILTER,
        clear_filter=CLEAR_FILTER,
        filtered=bool(supplier or room or area or action or show_closed or search),
        show_closed=show_closed,
        search=search,
        search_label=SEARCH_LABEL,
        show_closed_label=SHOW_CLOSED,
        empty_text=NO_JOBS
        if not jobs
        else NO_MATCHING_JOBS
        if bool(supplier or room or area or action or show_closed or search)
        else NO_OPEN_JOBS_LISTED,
        has_jobs=bool(jobs),
        columns=[
            _column_label(key)
            for key in (*FROZEN_COLUMNS, *LIST_COLUMNS[:FLAGS_AFTER], "flags")
            + LIST_COLUMNS[FLAGS_AFTER:]
        ],
        groups=[
            {
                "heading": GROUP_HEADING.format(
                    area=group.area or NO_AREA, room=group.room, jobs=job_count(len(group.jobs))
                ),
                "jobs": [
                    {
                        "job_id": job["job_id"],
                        "href": f"/jobber/{job['job_id']}",
                        "drawing": job["drawing_number"],
                        "revision": job["revision"],
                        "before_flags": [_cell(job, key) for key in LIST_COLUMNS[:FLAGS_AFTER]],
                        "flags": _flags(job, today),
                        "cells": [_cell(job, key) for key in LIST_COLUMNS[FLAGS_AFTER:]],
                    }
                    for job in group.jobs
                ],
            }
            for group in groups
        ],
    )


# The action cards in the planner's morning order (UX).
CARD_ORDER = ("ready", "stopped", "delayed", "revision")


def _shown_share(label: str, share: Share, text: str = "") -> dict:
    return {
        "label": label,
        "percent": share.percent,
        "count": share.count,
        "total": share.total,
        "text": (text or OF_TOTAL).format(count=share.count, total=share.total),
    }


def _overview_page(request: Request) -> HTMLResponse:
    with request.app.state.sessions() as session:
        jobs = list_jobs(session)
    with request.app.state.sessions() as session:
        pending = len(list_pending_imports(session))
    figures = progress(jobs)
    counts = action_counts(jobs, JobFilter(), request.app.state.clock.today())
    cards = [
        (ACTION_LABELS[key], counts[key], CARD_NEXT[key], f"/jobber?flagg={key}")
        for key in CARD_ORDER
    ]
    cards.append((PENDING_CARD, pending, CARD_NEXT["pending"], "/importer"))
    rings = (figures.welded, figures.surface_treated, figures.delivered)
    return render(
        request,
        "overview.html",
        title=OVERVIEW_TITLE,
        has_jobs=bool(jobs),
        no_jobs=NO_JOBS,
        new_job=NEW_JOB,
        rings=[_shown_share(label, share) for label, share in zip(RING_LABELS, rings, strict=True)],
        actions_title=ACTIONS_TITLE,
        cards=cards,
        stage_title=STAGE_PROGRESS_TITLE,
        stages=[_shown_share(field_label(key), share) for key, share in figures.stages],
        room_title=ROOM_PROGRESS_TITLE,
        rooms=[
            _shown_share(ROOM_NAME.format(room=room), share, DATES_OF_TOTAL)
            for room, share in figures.rooms
        ],
    )


def _area_name(job: dict) -> str:
    return job["area"] or NO_AREA


def _report_rows(jobs: list[dict], name_of) -> list[dict]:
    """One row per name, with job count, jobs per stage, delivered and progress (FR-35)."""
    groups: dict[str, list[dict]] = {}
    for job in jobs:
        groups.setdefault(name_of(job), []).append(job)
    rows = []
    for name in sorted(groups, key=lambda n: (n == NO_AREA, n.casefold(), n)):
        figures = progress(groups[name])
        if figures.total:
            cells = [
                figures.total,
                *(share.count for _, share in figures.stages),
                figures.delivered.count,
                f"{figures.overall.percent} %",
            ]
            rows.append({"name": name, "cells": cells})
    return rows


def _report_page(request: Request, area: str, room: str) -> HTMLResponse:
    with request.app.state.sessions() as session:
        jobs = list_jobs(session)
    wanted_area = None if not area else "" if area == NO_AREA_VALUE else area
    wanted = JobFilter(room=room or None, area=wanted_area, include_closed=True)
    today = request.app.state.clock.today()
    chosen = [job for job in jobs if matches(job, wanted, today)]
    figures = progress(chosen)
    main = (figures.welded, figures.surface_treated, figures.delivered)
    # A choice with no counted job would only give an empty report.
    offered = [job for job in jobs if progress((job,)).total]
    limits = []
    if area:
        limits.append(f"{AREA_FILTER}: {NO_AREA if area == NO_AREA_VALUE else area}")
    if room:
        limits.append(f"{ROOM_FILTER}: {room}")
    filters = [
        (
            "omrade",
            AREA_FILTER,
            _options(
                (
                    (j["area"], j["area"]) if j["area"] else (NO_AREA_VALUE, NO_AREA)
                    for j in offered
                ),
                area,
                None if not area else (area, NO_AREA if area == NO_AREA_VALUE else area),
            ),
        ),
        (
            "rom",
            ROOM_FILTER,
            _options(((j["room"],) * 2 for j in offered), room, (room, room) if room else None),
        ),
    ]
    columns = [REPORT_COLUMNS[0], *(field_label(key) for key in STAGE_KEYS), *REPORT_COLUMNS[1:]]
    return render(
        request,
        "report.html",
        title=REPORT_TITLE,
        report_js_version=REPORT_JS_VERSION,
        filters=filters,
        all_choices=ALL_CHOICES,
        show_label=SHOW_REPORT,
        print_label=PRINT_REPORT,
        report_date=REPORT_DATE.format(date=show_date(today)),
        limits=REPORT_LIMITS.format(limits=", ".join(limits) or REPORT_ALL_JOBS),
        total=figures.total,
        no_jobs=NO_REPORT_JOBS,
        figure_columns=FIGURE_COLUMNS,
        figure_tables=[
            (
                FIGURES_TITLE,
                "figures",
                [_shown_share(a, b) for a, b in zip(RING_LABELS, main, strict=True)],
            ),
            (
                STAGE_PROGRESS_TITLE,
                "stages",
                [_shown_share(field_label(key), share) for key, share in figures.stages],
            ),
        ],
        columns=columns,
        tables=[
            (AREA_TABLE_TITLE, "areas", AREA_FILTER, _report_rows(chosen, _area_name)),
            (ROOM_TABLE_TITLE, "rooms", ROOM_FILTER, _report_rows(chosen, lambda j: j["room"])),
        ],
    )


def _detail_status(detail: JobDetail, created: str, revision: str, rev: str) -> str | None:
    """The status message selected by the query flags, or None."""
    if created == CREATED_FLAG:
        return JOB_CREATED.format(job_id=detail.job_id)
    current = detail.values["revision"]
    if rev != current:
        return None
    if revision == REVISION_CHANGED_FLAG:
        return REVISION_REGISTERED.format(revision=current)
    if revision == REVISION_UNCHANGED_FLAG:
        return REVISION_UNCHANGED.format(revision=current)
    return None


def _delivery(
    request: Request, detail: JobDetail, value: str | None, error: str | None
) -> dict | None:
    """The delivery dialog of an open job, or None when the job is closed."""
    stored = detail.flag_inputs
    if not is_open(stored["delivered_date"], stored["closed_by_hand"]):
        return None
    missing = [field_label(key) for key in STAGE_KEYS if detail.values[key] is None]
    return {
        "action": f"/jobber/{detail.job_id}/levert",
        "button": DELIVER_BUTTON,
        "question": DELIVER_QUESTION.format(job_id=detail.job_id),
        "label": DELIVER_DATE_LABEL,
        "value": show_date(request.app.state.clock.today()) if value is None else value,
        "error": error,
        "hint": DATE_HINT,
        "missing": DELIVER_MISSING.format(stages=and_list(missing)) if missing else None,
        "confirm": DELIVER_CONFIRM,
        "cancel": CANCEL,
        "needs_script": NEEDS_SCRIPT,
    }


def _close_or_reopen(job_id: str, job_is_open: bool, delivered: bool) -> dict:
    """The dialog of «Lukk jobb» for an open job, or of «Gjenåpne jobb» for a closed one."""
    if job_is_open:
        action, texts = "lukk", (CLOSE_BUTTON, CLOSE_QUESTION, CLOSE_EFFECT, CLOSE_CONFIRM)
    else:
        effect_text = REOPEN_EFFECT_DELIVERED if delivered else REOPEN_EFFECT
        action, texts = "gjenapne", (REOPEN_BUTTON, REOPEN_QUESTION, effect_text, REOPEN_CONFIRM)
    button, question, effect, confirm = texts
    return {
        "action": f"/jobber/{job_id}/{action}",
        "button": button,
        "question": question.format(job_id=job_id),
        "effect": effect,
        "confirm": confirm,
        "cancel": CANCEL,
        "needs_script": NEEDS_SCRIPT,
    }


def _update_values(detail: JobDetail) -> dict[str, str]:
    """The job's supplier-reported values as the form shows them."""
    shown = {}
    for spec in MANUAL_FIELDS:
        value = detail.values[spec.key]
        if value is None:
            shown[spec.key] = ""
        elif spec.type is FieldType.CHOICE:
            shown[spec.key] = value
        elif spec.type is FieldType.TEXT:
            shown[spec.key] = value
        else:
            shown[spec.key] = show_value(spec.key, value)
    return shown


def _update_page(
    request: Request,
    detail: JobDetail,
    values: dict[str, str],
    seen: int,
    alert: str | None = None,
    problems: list[str] | None = None,
) -> HTMLResponse:
    fields = []
    for spec in MANUAL_FIELDS:
        choices = None
        if spec.type is FieldType.YES_NO:
            choices = [(label, label) for label in YES_NO_LABELS.values()]
        elif spec.type is FieldType.CHOICE:
            choices = [("", NOT_CHOSEN), *CHOICE_LABELS[spec.key].items()]
        fields.append(
            {
                "key": spec.key,
                "label": spec.label,
                "value": values.get(spec.key, ""),
                "choices": choices,
                "multi_line": spec.multi_line,
                "hint": DATE_HINT if spec.type is FieldType.DATE else None,
            }
        )
    return render(
        request,
        "job_update.html",
        nav_path="/jobber",
        title=UPDATE_TITLE.format(
            job_id=detail.job_id, drawing_number=detail.values["drawing_number"]
        ),
        job_id=detail.job_id,
        fields=fields,
        seen=seen,
        before=detail.values["stop_reason"] or "",
        alert=alert,
        problems=problems or [],
        save_label=UPDATE_SAVE,
        cancel_label=CANCEL,
    )


def _job_detail_page(
    request: Request,
    detail: JobDetail,
    status: str | None,
    alert: str | None = None,
    delivered_value: str | None = None,
) -> HTMLResponse:
    values = detail.values
    delivered = detail.flag_inputs["delivered_date"]
    is_job_open = is_open(delivered, detail.flag_inputs["closed_by_hand"])
    steps = [
        {
            "label": field_label(key),
            "date": show_date(values[key]),
            "done": values[key] is not None,
            "active": is_job_open and key == detail.active_stage,
        }
        for key in STAGE_KEYS
    ]
    fields = [
        *([(ACTIVE_STAGE_LABEL, ACTIVE_STAGES[detail.active_stage])] if is_job_open else []),
        *(
            (spec.label, show_value(spec.key, values[spec.key]))
            for spec in FIELDS
            if spec.key not in _NOT_IN_FIELD_LIST
        ),
        (LAST_EXPORT_LABEL, show_date(detail.last_export_date)),
    ]
    if delivered is not None:
        fields.insert(0, (field_label("delivered_date"), show_date(delivered)))
    elif not is_job_open:
        fields.insert(0, (STATUS_LABEL, CLOSED_BY_HAND))
    history = [
        {
            "time": show_time(item.time),
            "user": item.user,
            "source": HISTORY_SOURCES.get(item.source, item.source),
            "field": field_label(item.field),
            "old": show_history_value(item.field, item.old_value),
            "new": show_history_value(item.field, item.new_value),
        }
        for item in detail.history
    ]
    return render(
        request,
        "job_detail.html",
        title=f"{detail.job_id} · {values['drawing_number']} · Rev. {values['revision']}",
        nav_path="/jobber",
        job_id=detail.job_id,
        status=status,
        alert=alert,
        delivery=_delivery(
            request, detail, delivered_value, None if delivered_value is None else alert
        ),
        decision_js_version=DECISION_JS_VERSION,
        # After a manual update, say what is out of order (W12).
        stage_warnings=(
            [
                f"W12: {row_problem(result)}"
                for result in stage_warnings(
                    {key: detail.values[key] for key in STAGE_KEYS},
                    request.app.state.clock.today(),
                )
            ]
            if request.query_params.get("oppdatert")
            else []
        ),
        stage_warnings_heading=STAGE_WARNINGS_HEADING,
        event=_close_or_reopen(detail.job_id, is_job_open, delivered is not None),
        update_label=UPDATE_BUTTON,
        flags=_flags(values | detail.flag_inputs, request.app.state.clock.today()),
        flags_label=FLAGS_LABEL,
        steps=steps,
        fields=fields,
        history=history,
        no_history=NO_HISTORY,
        new_revision_label=NEW_REVISION_LABEL,
        edit_label=EDIT_BUTTON,
        is_open=is_job_open,
    )


def _revision_page(
    request: Request, detail: JobDetail, value: str, error_code: str | None
) -> HTMLResponse:
    # The error names the job field «Revisjon», not the input label «Ny revisjon».
    spec = FIELDS_BY_KEY["revision"]
    return render(
        request,
        "job_revision.html",
        title=NEW_REVISION_TITLE.format(
            job_id=detail.job_id, drawing_number=detail.values["drawing_number"]
        ),
        nav_path="/jobber",
        job_id=detail.job_id,
        current_label=CURRENT_REVISION_LABEL,
        current_revision=detail.values["revision"],
        field_label=NEW_REVISION_LABEL,
        value=value,
        error=field_error(error_code, spec) if error_code else None,
        not_saved=REVISION_NOT_SAVED,
        save_label=SAVE_REVISION,
        cancel_label=CANCEL,
    )


def _read_detail(request: Request, job_id: str) -> JobDetail:
    """The job, or the 404 page when there is none."""
    with request.app.state.sessions() as session:
        detail = get_job_detail(session, job_id)
    if detail is None:
        raise HTTPException(404)
    return detail


XLSX_MEDIA_TYPE = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


def _export_file_url(export_id: str) -> str:
    return f"/eksporter/{export_id}/fil"


def _rename_supplier_page(
    request: Request, supplier_id: int, value: str | None = None, error: str | None = None
) -> HTMLResponse:
    with request.app.state.sessions() as session:
        names = {supplier.id: supplier.name for supplier in list_suppliers(session)}
    if supplier_id not in names:
        raise HTTPException(404)
    return render(
        request,
        "supplier_name.html",
        nav_path="/leverandorer",
        title=RENAME_SUPPLIER_TITLE.format(supplier=names[supplier_id]),
        supplier_id=supplier_id,
        label=SUPPLIER_NAME_LABEL,
        value=names[supplier_id] if value is None else value,
        error=error,
        not_saved=SUPPLIER_NOT_SAVED,
        save_label=SAVE_CHANGES,
        cancel_label=CANCEL,
    )


def _suppliers_page(
    request: Request,
    alert_for: int | None = None,
    alert: str = "",
    status_code: int = 200,
    status: str | None = None,
    new_name: str = "",
    name_error: str | None = None,
) -> HTMLResponse:
    """Leverandører; `alert` names the supplier `alert_for` through `{supplier}`."""
    with request.app.state.sessions() as session:
        suppliers = list_suppliers_with_last_export(session)
    names = {supplier.id: supplier.name for supplier in suppliers}
    if alert_for is not None and alert_for not in names:
        raise HTTPException(404)
    return render(
        request,
        "suppliers.html",
        status_code,
        title=SUPPLIERS_TITLE,
        alert=alert.format(supplier=names[alert_for]) if alert else None,
        status=status,
        new_supplier={
            "title": NEW_SUPPLIER_TITLE,
            "label": SUPPLIER_NAME_LABEL,
            "button": ADD_SUPPLIER,
            "value": new_name,
            "error": name_error,
            "not_saved": SUPPLIER_NOT_SAVED,
        },
        rename_label=RENAME_SUPPLIER,
        supplier_column=SUPPLIER_COLUMN,
        last_export_column=LAST_EXPORT_LABEL,
        file_column=SUPPLIER_FILE_COLUMN,
        button_label=MAKE_SUPPLIER_FILE,
        suppliers=[
            {
                "id": supplier.id,
                "name": supplier.name,
                "last_sent": show_date(supplier.last_export_date),
                "button_name": MAKE_SUPPLIER_FILE_FOR.format(supplier=supplier.name),
                "rename_name": RENAME_SUPPLIER_FOR.format(supplier=supplier.name),
            }
            for supplier in suppliers
        ],
    )


# The change view shows the upload status when the query has `lastet=1`, the flag the
# upload's redirect sets. The view exists only while the import is pending.
UPLOADED_PARAMETER = "lastet"
UPLOADED_FLAG = "1"

# The change view's filter (AD-11): a query parameter, so back and reload keep it. A
# missing or unknown value is «Alle».
FILTER_PARAMETER = "vis"
ALL = "alle"
WARNED = "advarsler"
# The sections each filter shows. A job's warnings are shown with its changes, and
# «Advarsler» shows the changes of the jobs with warnings only.
FILTER_SECTIONS = {
    ALL: {"rejected", "warnings", "changes", "closed", "unchanged"},
    "endret": {"changes"},
    "avvist": {"rejected"},
    WARNED: {"warnings", "changes"},
}


def _pending_import_anchor(import_id: int) -> str:
    return f"import-{import_id}"


def _change_view_url(import_id: int) -> str:
    return f"/importer/{import_id}"


def _importer_page(
    request: Request,
    alert: str | None = None,
    problems: list[str] | None = None,
    pending_link: int | None = None,
    status_code: int = 200,
) -> HTMLResponse:
    """Importer. `pending_link` is the pending import a refused upload links to."""
    with request.app.state.sessions() as session:
        pending = list_pending_imports(session)
    return render(
        request,
        "importer.html",
        status_code,
        title=IMPORT_TITLE,
        importer_js_version=IMPORTER_JS_VERSION,
        alert=alert,
        problems=problems or [],
        alert_link=(
            {
                "href": _change_view_url(pending_link),
                "label": SEE_PENDING_IMPORT,
            }
            if pending_link is not None
            else None
        ),
        nothing_stored=NOTHING_STORED,
        upload_label=UPLOAD_LABEL,
        upload_button=UPLOAD_BUTTON,
        reading_file=READING_FILE,
        choose_file_first=CHOOSE_FILE_FIRST,
        pending_title=PENDING_IMPORTS_TITLE,
        no_pending=NO_PENDING_IMPORTS,
        columns=(SUPPLIER_COLUMN, EXPORT_ID_LABEL, FILE_NAME_LABEL, UPLOADED_AT_LABEL),
        pending=[
            {
                "anchor": _pending_import_anchor(item.id),
                "href": _change_view_url(item.id),
                "supplier": item.supplier_name,
                "export_id": item.export_id,
                "file_name": item.file_name,
                "uploaded_at": show_time(item.uploaded_at),
            }
            for item in pending
        ],
    )


def _no_unchanged_text(view: ChangeView) -> str:
    """Why «Ingen endring» is empty: rows are rejected, all jobs change, or none at all."""
    if view.closed:  # «all have changes» would not be true
        return NO_UNCHANGED_BESIDE_REJECTED
    if not view.changed:
        return NO_COMPARED_JOBS
    return NO_UNCHANGED_BESIDE_REJECTED if view.rejected else NO_UNCHANGED_JOBS


def _decisions(found: ImportChangeView, base: str) -> list[dict]:
    """The two buttons at the bottom with their dialogs: Avvis, then Godkjenn (UX)."""
    view = found.view
    return [
        {
            "id": "reject",
            "action": f"{base}/avvis",
            "fingerprint": None,
            "blocked": False,  # an older export can still be rejected (AD-4)
            "button": REJECT_BUTTON,
            "question": REJECT_QUESTION,
            "effect": REJECT_EFFECT,
            "confirm": REJECT_CONFIRM,
            "primary": False,
        },
        {
            "id": "approve",
            "action": f"{base}/godkjenn",
            "fingerprint": found.fingerprint,
            "blocked": bool(found.problems) or bool(view.unresolved_count),
            "button": (
                APPROVE_REMAINING.format(button=APPROVE_BUTTON, count=view.unresolved_count)
                if view.unresolved_count
                else APPROVE_BUTTON
            ),
            "question": APPROVE_QUESTION,
            "effect": APPROVE_EFFECT.format(
                jobs=job_count(view.changed_count), rows=rows_text(view.rejected_count)
            ),
            "confirm": APPROVE_CONFIRM,
            "primary": True,
        },
    ]


def _shown_revision(item) -> str:
    """What the file's revision cell held: a cell that is no text shows as in messages."""
    if item.reported is None:
        return "–"
    if item.cell is not None and item.cell.kind is not CellKind.TEXT:
        return show_cell(item.cell)
    return show_file_text(item.reported)


def _change_view_page(
    request: Request,
    found: ImportChangeView,
    shown: str,
    uploaded: str,
    alert: str | None = None,
    status_code: int = 200,
    saved: bool = False,
) -> HTMLResponse:
    """Endringsvisning in the UX order; `shown` is the filter, `uploaded` the `lastet` flag
    and `alert` why an approval was not done."""
    view = found.view
    base = _change_view_url(found.import_id)
    return render(
        request,
        "change_view.html",
        status_code,
        alert=alert,
        decision_js_version=DECISION_JS_VERSION,
        problems=[file_problem(problem) for problem in found.problems]
        + ([CONFLICTS_BLOCK] if found.view.unresolved_count else []),
        decisions=_decisions(found, base),
        conflict_form=f"{base}/valg",
        unsaved_note=CHOICES_UNSAVED,
        cancel_label=CANCEL,
        needs_script=NEEDS_SCRIPT,
        title=CHANGE_VIEW_TITLE,
        nav_path="/importer",
        status=(
            FILE_ACCEPTED.format(
                file_name=found.file_name,
                rows=job_row_count(found.row_count),
                export_id=found.export_id,
                supplier=found.supplier_name,
            )
            if uploaded == UPLOADED_FLAG
            else CHOICES_SAVED
            if saved
            else None
        ),
        header=[
            (FILE_NAME_LABEL, found.file_name),
            (SUPPLIER_COLUMN, found.supplier_name),
            (EXPORT_ID_LABEL, found.export_id),
            (UPLOADED_AT_LABEL, show_time(found.uploaded_at)),
        ],
        **_view_context(view, base, shown),
    )


def _shown_conflict(item) -> dict:
    """One decision as the change view and the import log show it (FR-15b)."""
    conflict = item.conflict
    label = CONFLICT_STOP_LABEL if conflict.key == STOP_CONFLICT else field_label(conflict.key)
    return {
        "name": f"{item.row_number}-{conflict.key}",
        "title": f"{item.job_id} · {label}",
        "values": [
            CONFLICT_VALUES.format(
                label=field_label(value.field),
                current=value_in_sentence(value.field, value.current),
                file=value_in_sentence(value.field, value.file),
            )
            for value in conflict.fields
        ],
        "causes": [f"{w.rule}: {row_problem(w)}" for w in item.causes],
        "seen": conflict.seen,
        "use_file": conflict.use_file,
        "chosen": {True: CHOSEN_USE_FILE, False: CHOSEN_KEEP, None: NOT_DECIDED}[conflict.use_file],
    }


def _view_context(view: ChangeView, base: str, shown: str) -> dict:
    """What `change_view.html` shows of a change view, live or from the log (AD-3)."""
    shown = shown if shown in FILTER_SECTIONS else ALL
    sections = FILTER_SECTIONS[shown]
    changes = view.changed
    if shown == WARNED:
        changes = tuple(job for job in changes if job.warnings)
        if not changes:  # «Ingen endringer» would be wrong: only the warned jobs are meant
            sections = sections - {"changes"}
    return dict(
        summary_title=SUMMARY_TITLE,
        summary=[
            changed_jobs(view.changed_count),
            unchanged_jobs(view.unchanged_count),
            rejected_rows(view.rejected_count),
            warnings(view.warning_count),
            *([closed_jobs(len(view.closed))] if view.closed else []),
            *([unresolved_conflicts(view.unresolved_count)] if view.conflicts else []),
        ],
        filter_label=FILTER_LABEL,
        filters=[
            {
                "href": base if value == ALL else f"{base}?{urlencode({FILTER_PARAMETER: value})}",
                "label": label,
                "current": value == shown,
            }
            for value, label in FILTER_LABELS.items()
        ],
        sections=sections,
        conflicts_title=CONFLICTS_TITLE,
        conflicts_note=CONFLICTS_NOTE,
        conflicts=[_shown_conflict(item) for item in view.conflicts],
        use_file_label=USE_FILE_VALUE,
        keep_label=KEEP_PTS_VALUE,
        save_choices_label=SAVE_CHOICES,
        rejected_title=REJECTED_ROWS_TITLE,
        rejected_note=REJECTED_ROWS_NOTE,
        rejected=[
            {
                "job_id": show_file_text(row.job_id) if row.job_id else ROW_WITHOUT_JOB_ID,
                "row": (ROW_NUMBER.format(number=row.row_number) if row.needs_row_number else None),
                "rules": [(result.rule, row_problem(result)) for result in row.rules],
            }
            for row in view.rejected
        ],
        no_rejected=NO_REJECTED_ROWS,
        warnings_title=WARNINGS_TITLE,
        warnings=[
            (
                item.job_id,
                ROW_NUMBER.format(number=item.row_number) if item.row_number else None,
                item.result.rule,
                row_problem(item.result),
            )
            for item in view.warnings
        ],
        ignored_reasons=view.ignored_stop_reasons,
        ignored_reason_note=IGNORED_STOP_REASON,
        no_warnings=NO_WARNINGS,
        changes_title=CHANGES_TITLE,
        change_columns=(JOB_COLUMN, FIELD_COLUMN, PTS_VALUE_COLUMN, FILE_VALUE_COLUMN),
        changes=[
            {
                "job_id": job.job_id,
                "href": f"/jobber/{job.job_id}",
                "writes": [
                    {
                        "field": field_label(write.field),
                        "old": show_value(write.field, write.old),
                        "new": show_value(write.field, write.new),
                    }
                    for write in job.writes
                ],
                "warnings": [(result.rule, row_problem(result)) for result in job.warnings],
            }
            for job in changes
        ],
        no_changes=NO_CHANGES,
        closed_title=CLOSED_TITLE,
        closed_note=CLOSED_NOTE,
        closed=list(view.closed),
        unchanged_title=UNCHANGED_TITLE,
        unchanged=list(view.unchanged),
        no_unchanged=_no_unchanged_text(view),
    )


# Room for the multipart boundaries and part headers around the file.
MULTIPART_MARGIN = 64 * 1024
MAX_CHOICE_FIELDS = 20_000
MAX_FILE_MB = MAX_FILE_BYTES // (1024 * 1024)


def _content_length(request: Request) -> int:
    """The stated body size, or 0 when it is missing or not a number (then the read cap holds)."""
    try:
        return int(request.headers.get("content-length", "0"))
    except ValueError:
        return 0


def _uploaded_name(file: StarletteUploadFile | None) -> str:
    """The file name without any folder a browser may send, or "" when there is none."""
    if file is None or not file.filename:
        return ""
    return PureWindowsPath(file.filename).name  # also strips «/» folders


def _package_page(
    request: Request,
    supplier: str = "",
    alert: str | None = None,
    problems: list[str] | None = None,
    preview: PackagePreview | None = None,
    file_name: str = "",
    **extra,
) -> HTMLResponse:
    """Importer jobbpakke: the form, and the preview of an uploaded file."""
    with request.app.state.sessions() as session:
        suppliers = list_suppliers(session)
    return render(
        request,
        "job_package.html",
        nav_path="/jobber",
        title=PACKAGE_TITLE,
        once_js_version=ONCE_JS_VERSION,
        alert=alert,
        problems=problems or [],
        nothing_stored=NOTHING_STORED,
        suppliers=suppliers,
        chosen=supplier,
        supplier_label=PACKAGE_SUPPLIER_LABEL,
        choose_supplier=PACKAGE_CHOOSE_SUPPLIER,
        file_label=PACKAGE_FILE_LABEL,
        template_hint=PACKAGE_TEMPLATE_HINT,
        preview_button=PACKAGE_PREVIEW_BUTTON,
        preview=_shown_preview(preview, file_name) if preview else None,
        **extra,
    )


def _package_reason(row, key: str, code: str) -> str:
    """Why a row is skipped; for a bad value it says what the cell held (NFR-6)."""
    spec, cell = FIELDS_BY_KEY[key], row.raw[key]
    if cell.kind is CellKind.FORMULA:
        return PACKAGE_FORMULA.format(label=spec.label)
    reason = field_error(code, spec)
    if cell.kind is CellKind.EMPTY:
        return reason
    return PACKAGE_CELL_VALUE.format(reason=reason, value=show_cell(cell))


def _shown_preview(preview: PackagePreview, file_name: str) -> dict:
    keys = ("room", "area", "drawing_number", "revision", "due_date")
    labels = [FIELDS_BY_KEY[key].label for key in keys]
    created, skipped = [], []
    for row in preview.rows:
        if row.job is None:
            reasons = [_package_reason(row, key, code) for key, code in row.errors.items()]
            skipped.append((row.row_number, " ".join(reasons)))
            continue
        job = row.job
        notes = [PACKAGE_EXISTS] if row.existing else []
        if row.earlier_rows:
            notes.append(PACKAGE_REPEATED.format(rows=and_list([str(n) for n in row.earlier_rows])))
        values = (job.room, job.area, job.drawing_number, job.revision, job.due_date)
        cells = [show_value(key, value) for key, value in zip(keys, values, strict=True)]
        created.append((row.row_number, cells, " ".join(notes)))
    return {
        "summary": PACKAGE_SUMMARY.format(
            file_name=file_name,
            supplier=preview.supplier_name,
            jobs=job_count(len(created)),
            skipped=rows_text(len(skipped)),
        ),
        "create_title": PACKAGE_CREATE_TITLE,
        "columns": [PACKAGE_ROW, *labels, PACKAGE_WARNING_COLUMN],
        "created": created,
        "no_rows": PACKAGE_NO_ROWS,
        "skipped_title": PACKAGE_SKIPPED_TITLE,
        "row_label": PACKAGE_ROW,
        "skipped": skipped,
        "nothing_yet": PACKAGE_NOTHING_YET,
        "confirmation": preview.confirmation,
        "create_button": PACKAGE_CREATE_BUTTON.format(jobs=job_count(len(created))),
    }


def _placeholder(title: str):
    def page(request: Request) -> HTMLResponse:
        return render(request, "placeholder.html", title=title)

    return page


def create_app(settings: Settings) -> FastAPI:
    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
    app.state.settings = settings
    app.state.clock = Clock(settings.demo_today)
    app.state.sessions = init_database(settings)
    app.middleware("http")(local_only)
    app.middleware("http")(security_headers)  # added last, so it also wraps refusals
    app.mount("/static", StaticFiles(directory=WEB_DIR / "static"), name="static")

    @app.get("/")
    def start() -> RedirectResponse:
        return RedirectResponse("/oversikt")

    @app.get("/oversikt")
    def overview(request: Request) -> HTMLResponse:
        return _overview_page(request)

    for path, title in PAGES:
        built = (
            "/oversikt",
            "/jobber",
            "/importer",
            "/leverandorer",
            "/importlogg",
            "/visningsvalg",
            "/rapport",
        )
        if path not in built:
            app.add_api_route(path, _placeholder(title), methods=["GET"])

    @app.get("/jobber")
    def jobs(
        request: Request,
        leverandor: str = "",
        rom: str = "",
        omrade: str = "",
        flagg: str = "",
        lukkede: str = "",
        sok: str = "",
    ) -> HTMLResponse:
        closed = lukkede == CREATED_FLAG
        return _jobs_page(request, leverandor, rom, omrade, flagg, closed, sok)

    @app.get("/jobber/ny")
    def new_job_form(request: Request) -> HTMLResponse:
        return _new_job_page(request, {}, {})

    @app.post("/jobber/ny", response_model=None)
    def new_job(
        request: Request,
        room: Text = "",
        area: Text = "",
        drawing_number: Text = "",
        revision: Text = "",
        supplier: Text = "",
        due_date: Text = "",
    ) -> HTMLResponse | RedirectResponse:
        values = {
            "room": room,
            "area": area,
            "drawing_number": drawing_number,
            "revision": revision,
            "supplier": supplier,
            "due_date": due_date,
        }
        try:
            with request.app.state.sessions() as session:
                job_id = create_job(session, values, settings.user_name)
        except AppError as error:
            if error.code != INVALID_JOB:
                raise
            return _new_job_page(request, values, error.field_errors)
        return RedirectResponse(f"/jobber/{job_id}?opprettet={CREATED_FLAG}", status_code=303)

    # Declared after /jobber/ny, so "ny" is never read as a Job ID.
    @app.get("/jobber/{job_id}")
    def job_detail(
        request: Request,
        job_id: str,
        opprettet: str = "",
        redigert: str = "",
        levert: str = "",
        revisjon: str = "",
        rev: str = "",
        lukket: str = "",
        gjenapnet: str = "",
        oppdatert: str = "",
        arsak: str = "",
    ) -> HTMLResponse:
        detail = _read_detail(request, job_id)
        status = _detail_status(detail, opprettet, revisjon, rev)
        if redigert == CREATED_FLAG:
            status = JOB_UPDATED
        if levert == CREATED_FLAG and detail.flag_inputs["delivered_date"] is not None:
            status = DELIVERED_STATUS.format(job_id=detail.job_id)
        closed = not is_open(
            detail.flag_inputs["delivered_date"], detail.flag_inputs["closed_by_hand"]
        )
        if lukket == CREATED_FLAG and closed:
            status = JOB_CLOSED_STATUS.format(job_id=detail.job_id)
        if gjenapnet == CREATED_FLAG and not closed:
            status = JOB_REOPENED_STATUS.format(job_id=detail.job_id)
        if oppdatert == "0":
            status = UPDATE_NOTHING
        elif oppdatert.isascii() and oppdatert.isdigit() and len(oppdatert) <= 2:
            latest = [h for h in detail.history if h.source == MANUAL_UPDATE][: int(oppdatert)]
            if latest:
                names = and_list([field_label(h.field) for h in reversed(latest)])
                status = UPDATE_SAVED.format(fields=names)
        if arsak == CREATED_FLAG and oppdatert and status:
            status = f"{status} {UPDATE_REASON_IGNORED}"
        return _job_detail_page(request, detail, status)

    def close_or_reopen(
        request: Request, job_id: str, use_case, refused: str, message: str, flag: str
    ) -> HTMLResponse | RedirectResponse:
        try:
            with request.app.state.sessions() as session:
                use_case(session, job_id, request.app.state.clock, settings.user_name)
        except AppError as error:
            if error.code == UNKNOWN_JOB:
                raise HTTPException(404) from None
            if error.code != refused:
                raise
            return _job_detail_page(request, _read_detail(request, job_id), None, message)
        return RedirectResponse(f"/jobber/{job_id}?{flag}={CREATED_FLAG}", status_code=303)

    @app.post("/jobber/{job_id}/lukk", response_model=None)
    def close(request: Request, job_id: str) -> HTMLResponse | RedirectResponse:
        return close_or_reopen(request, job_id, close_job, JOB_CLOSED, NOT_CLOSED, "lukket")

    @app.post("/jobber/{job_id}/gjenapne", response_model=None)
    def reopen(request: Request, job_id: str) -> HTMLResponse | RedirectResponse:
        return close_or_reopen(request, job_id, reopen_job, JOB_OPEN, NOT_REOPENED, "gjenapnet")

    def seen_change(request: Request, job_id: str) -> int:
        with request.app.state.sessions() as session:
            return latest_change(session, job_id)

    @app.get("/jobber/{job_id}/oppdater")
    def update_form(request: Request, job_id: str) -> HTMLResponse:
        seen = seen_change(request, job_id)  # before the values: a change between is refused
        detail = _read_detail(request, job_id)
        stored = detail.flag_inputs
        if not is_open(stored["delivered_date"], stored["closed_by_hand"]):
            return _job_detail_page(request, detail, None, UPDATE_CLOSED)
        return _update_page(request, detail, _update_values(detail), seen)

    @app.post("/jobber/{job_id}/oppdater", response_model=None)
    async def manual_update(request: Request, job_id: str) -> HTMLResponse | RedirectResponse:
        async with request.form() as form:
            sent = {key: value for key, value in form.items() if isinstance(value, str)}
        return await run_in_threadpool(_save_update, request, job_id, sent)

    def _save_update(
        request: Request, job_id: str, sent: dict[str, str]
    ) -> HTMLResponse | RedirectResponse:
        number = sent.get("seen", "")
        seen = int(number) if number.isascii() and number.isdigit() and len(number) <= 18 else -1
        try:
            with request.app.state.sessions() as session:
                clock = request.app.state.clock
                changed = update_by_hand(session, job_id, sent, seen, clock, settings.user_name)
        except UpdateRefused as refusal:
            problems = [f"{p.rule}: {row_problem(p)}" for p in refusal.problems]
            detail = _read_detail(request, job_id)
            return _update_page(request, detail, sent, seen, UPDATE_REFUSED_MESSAGE, problems)
        except AppError as error:
            if error.code == UNKNOWN_JOB:
                raise HTTPException(404) from None
            if error.code == JOB_CLOSED:
                detail = _read_detail(request, job_id)
                return _job_detail_page(request, detail, None, UPDATE_CLOSED)
            if error.code != JOB_CHANGED:
                raise
            fresh = seen_change(request, job_id)
            detail = _read_detail(request, job_id)
            return _update_page(request, detail, _update_values(detail), fresh, UPDATE_CHANGED)
        url = f"/jobber/{job_id}?oppdatert={changed}"
        # A reason newly chosen beside Stoppet Nei is not stored (FR-30): say so.
        reason = sent.get("stop_reason", "")
        if sent.get("stopped") == YES_NO_LABELS[False] and reason not in ("", sent.get("before")):
            url += f"&arsak={CREATED_FLAG}"
        return RedirectResponse(url, status_code=303)

    @app.post("/jobber/{job_id}/levert", response_model=None)
    def deliver(
        request: Request, job_id: str, delivered_date: Text = ""
    ) -> HTMLResponse | RedirectResponse:
        try:
            with request.app.state.sessions() as session:
                clock = request.app.state.clock
                register_delivery(session, job_id, delivered_date, clock, settings.user_name)
        except AppError as error:
            if error.code == UNKNOWN_JOB:
                raise HTTPException(404) from None
            if error.code == JOB_CLOSED:
                detail = _read_detail(request, job_id)
                return _job_detail_page(request, detail, None, ALREADY_CLOSED)
            if error.code != INVALID_DELIVERY:
                raise
            spec = FIELDS_BY_KEY["due_date"]
            code = error.field_errors["delivered_date"]
            message = delivery_error(code, replace(spec, label=DELIVER_DATE_LABEL))
            detail = _read_detail(request, job_id)
            alert = NOT_DELIVERED.format(error=message)
            return _job_detail_page(request, detail, None, alert, delivered_date)
        return RedirectResponse(f"/jobber/{job_id}?levert={CREATED_FLAG}", status_code=303)

    @app.get("/jobber/{job_id}/rediger")
    def edit_job_form(request: Request, job_id: str) -> HTMLResponse:
        current = _read_detail(request, job_id).values
        with request.app.state.sessions() as session:
            ids = {supplier.name: supplier.id for supplier in list_suppliers(session)}
        values = {
            "room": current["room"],
            "area": current["area"] or "",
            "drawing_number": current["drawing_number"],
            "supplier": str(ids[current["supplier"]]),
            "due_date": show_date(current["due_date"]),
        }
        return _edit_job_page(request, job_id, values, {})

    @app.post("/jobber/{job_id}/rediger", response_model=None)
    def save_job(
        request: Request,
        job_id: str,
        room: Text = "",
        area: Text = "",
        drawing_number: Text = "",
        supplier: Text = "",
        due_date: Text = "",
    ) -> HTMLResponse | RedirectResponse:
        values = {
            "room": room,
            "area": area,
            "drawing_number": drawing_number,
            "supplier": supplier,
            "due_date": due_date,
        }
        try:
            with request.app.state.sessions() as session:
                edit_job(session, job_id, values)
        except AppError as error:
            if error.code == UNKNOWN_JOB:
                raise HTTPException(404) from None
            if error.code != INVALID_JOB:
                raise
            return _edit_job_page(request, job_id, values, error.field_errors)
        return RedirectResponse(f"/jobber/{job_id}?redigert={CREATED_FLAG}", status_code=303)

    @app.get("/jobber/{job_id}/ny-revisjon")
    def new_revision_form(request: Request, job_id: str) -> HTMLResponse:
        return _revision_page(request, _read_detail(request, job_id), "", None)

    @app.post("/jobber/{job_id}/ny-revisjon", response_model=None)
    def new_revision(
        request: Request, job_id: str, revision: Text = ""
    ) -> HTMLResponse | RedirectResponse:
        try:
            with request.app.state.sessions() as session:
                changed = register_new_revision(session, job_id, revision, settings.user_name)
        except AppError as error:
            if error.code == UNKNOWN_JOB:
                raise HTTPException(404) from None
            if error.code == JOB_CLOSED:
                detail = _read_detail(request, job_id)
                return _job_detail_page(request, detail, None, ALREADY_CLOSED)
            if error.code != INVALID_REVISION:
                raise
            detail = _read_detail(request, job_id)
            return _revision_page(request, detail, revision, error.field_errors["revision"])
        flag = REVISION_CHANGED_FLAG if changed else REVISION_UNCHANGED_FLAG
        # The saved revision is the trimmed input in both cases.
        query = urlencode({"revisjon": flag, "rev": normalize_text(revision)})
        return RedirectResponse(f"/jobber/{job_id}?{query}", status_code=303)

    @app.get("/importer")
    def importer(request: Request) -> HTMLResponse:
        return _importer_page(request)

    # Only digits match, so any other id is not a route and gets the 404 page.
    @app.get("/importer/{import_id:int}")
    def change_view(
        request: Request,
        import_id: int,
        shown: Annotated[str, Query(alias=FILTER_PARAMETER)] = "",
        uploaded: Annotated[str, Query(alias=UPLOADED_PARAMETER)] = "",
        saved: Annotated[str, Query(alias="valg")] = "",
    ) -> HTMLResponse:
        try:
            with request.app.state.sessions() as session:
                found = get_change_view(session, import_id, request.app.state.clock.today())
        except AppError as error:
            if error.code != UNKNOWN_IMPORT:
                raise
            if redirect := _decision_redirect(request, import_id):
                return redirect
            raise HTTPException(404) from None
        return _change_view_page(request, found, shown, uploaded, saved=saved == CREATED_FLAG)

    def _decision_redirect(request: Request, import_id: int) -> RedirectResponse | None:
        """The way to the stored decision, or None when the import has none."""
        with request.app.state.sessions() as session:
            found = get_decision(session, import_id)
        if found is None:
            return None
        return RedirectResponse(f"{_change_view_url(import_id)}/vedtak", status_code=303)

    def _refused(
        request: Request, import_id: int, alert: str, status_code: int = 200
    ) -> HTMLResponse | RedirectResponse:
        """The current change view with `alert`; nothing was saved by this request. An
        import decided meanwhile shows that decision instead."""
        if redirect := _decision_redirect(request, import_id):
            return redirect
        with request.app.state.sessions() as session:
            found = get_change_view(session, import_id, request.app.state.clock.today())
        return _change_view_page(request, found, "", "", alert, status_code)

    def _decide(
        request: Request, import_id: int, action, failed: str
    ) -> HTMLResponse | RedirectResponse:
        """Run one decision, `action(session)`, and show its outcome (NFR-1)."""
        decided = RedirectResponse(f"{_change_view_url(import_id)}/vedtak", status_code=303)
        try:
            with request.app.state.sessions() as session:
                action(session)
        except FileRejected:
            return _refused(request, import_id, APPROVAL_REFUSED)  # the view shows F5
        except AppError as error:
            if error.code == UNKNOWN_IMPORT:
                raise HTTPException(404) from None
            if error.code == IMPORT_DECIDED:
                return decided
            if error.code == IMPORT_HAS_CONFLICTS:
                return _refused(request, import_id, CONFLICTS_BLOCK)
            if error.code != IMPORT_CHANGED:
                raise
            return _refused(request, import_id, APPROVAL_CHANGED)
        except Exception:  # anything else rolled back; say so
            logger.exception("Import %s could not be decided", import_id)
            try:
                return _refused(request, import_id, failed, 500)
            except Exception:  # e.g. the database itself failed; say so without the view
                logger.exception("The change view could not be shown after the failure")
                return render(request, "error.html", 500, title=ERROR_TITLE, message=failed)
        return decided

    @app.post("/importer/{import_id:int}/valg", response_model=None)
    async def conflict_choices(request: Request, import_id: int) -> HTMLResponse | RedirectResponse:
        # Two fields per decision, and a file may have hundreds of rows with several each.
        async with request.form(max_fields=MAX_CHOICE_FIELDS) as form:
            sent = {key: value for key, value in form.items() if isinstance(value, str)}
        return await run_in_threadpool(_save_choices, request, import_id, sent)

    def _save_choices(
        request: Request, import_id: int, sent: dict[str, str]
    ) -> HTMLResponse | RedirectResponse:
        choices = {}
        for name, answer in sent.items():
            prefix, _, rest = name.partition("-")
            row, _, key = rest.partition("-")
            usable = prefix == "valg" and answer in ("fil", "pts") and len(row) <= 9
            if usable and row.isascii() and row.isdigit():
                seen = sent.get(f"sett-{rest}", "")
                choices[(int(row), key)] = Choice(answer == "fil", seen)
        try:
            with request.app.state.sessions() as session:
                stale = save_choices(session, import_id, choices, request.app.state.clock)
        except AppError as error:
            if error.code == UNKNOWN_IMPORT:
                raise HTTPException(404) from None
            if error.code != IMPORT_DECIDED:
                raise
            return RedirectResponse(f"{_change_view_url(import_id)}/vedtak", status_code=303)
        if stale:
            return _refused(request, import_id, CHOICES_STALE)
        url = f"{_change_view_url(import_id)}?valg={CREATED_FLAG}"
        return RedirectResponse(url, status_code=303)

    @app.post("/importer/{import_id:int}/godkjenn", response_model=None)
    def approve(
        request: Request, import_id: int, fingerprint: Text = ""
    ) -> HTMLResponse | RedirectResponse:
        def action(session):
            clock = request.app.state.clock
            approve_import(session, import_id, fingerprint, clock, settings.user_name)

        return _decide(request, import_id, action, APPROVAL_FAILED)

    @app.post("/importer/{import_id:int}/avvis", response_model=None)
    def reject(request: Request, import_id: int) -> HTMLResponse | RedirectResponse:
        def action(session):
            reject_import(session, import_id, request.app.state.clock, settings.user_name)

        return _decide(request, import_id, action, REJECTION_FAILED)

    @app.get("/importer/{import_id:int}/vedtak")
    def decision(request: Request, import_id: int) -> HTMLResponse:
        with request.app.state.sessions() as session:
            found = get_decision(session, import_id)
        if found is None:
            raise HTTPException(404)
        approved = found.result == APPROVED
        return render(
            request,
            "decision.html",
            title=APPROVED_TITLE if approved else REJECTED_TITLE,
            nav_path="/importer",
            status=(APPROVED_STATUS if approved else REJECTED_STATUS).format(
                file_name=found.file_name,
                supplier=found.supplier_name,
                jobs=job_count(found.changed_count),
                rows=rows_text(found.rejected_count),
            ),
            back_label=BACK_TO_OVERVIEW,
            log_href=f"/importlogg/{import_id}",
            log_label=SEE_LOG_ENTRY,
        )

    @app.post("/importer", response_model=None)
    async def upload(request: Request) -> HTMLResponse | RedirectResponse:
        # F1 before parsing: a body over the cap is refused before it is received.
        if _content_length(request) > MAX_FILE_BYTES + MULTIPART_MARGIN:
            return _importer_page(
                request,
                alert=FILE_REJECTED_UNNAMED,
                problems=[file_problem(FileProblem(F1, TOO_BIG, {"limit_mb": MAX_FILE_MB}))],
            )
        async with request.form() as form:
            fil = form.get("fil")
            file_name = _uploaded_name(fil if isinstance(fil, StarletteUploadFile) else None)
            if not file_name:
                return _importer_page(request, alert=NO_FILE_MESSAGE)
            # One byte over the limit is enough to know the file is too big (F1).
            data = await fil.read(MAX_FILE_BYTES + 1)
        return await run_in_threadpool(_receive, request, file_name, data)

    def _receive(request: Request, file_name: str, data: bytes) -> HTMLResponse | RedirectResponse:
        try:
            with request.app.state.sessions() as session:
                accepted = receive_upload(
                    session, settings, request.app.state.clock, file_name, data, settings.user_name
                )
        except FileRejected as rejection:
            return _importer_page(
                request,
                alert=FILE_REJECTED_MESSAGE.format(file_name=file_name),
                problems=[file_problem(problem) for problem in rejection.problems],
            )
        except SupplierHasPendingImport as refusal:
            return _importer_page(
                request,
                alert=SUPPLIER_HAS_PENDING_IMPORT_MESSAGE.format(supplier=refusal.supplier_name),
                pending_link=refusal.import_id,
            )
        except AppError as error:
            if error.code != UPLOAD_FAILED:
                raise
            logger.error("Upload could not be saved", exc_info=error.__cause__)
            try:
                return _importer_page(
                    request,
                    alert=UPLOAD_FAILED_MESSAGE.format(file_name=file_name),
                    status_code=500,
                )
            except Exception:  # e.g. the database itself failed; say so without the list
                logger.exception("Importer could not be shown after the failure")
                return render(
                    request,
                    "error.html",
                    500,
                    title=ERROR_TITLE,
                    message=UPLOAD_FAILED_MESSAGE.format(file_name=file_name),
                )
        query = urlencode({UPLOADED_PARAMETER: UPLOADED_FLAG})
        return RedirectResponse(f"{_change_view_url(accepted.import_id)}?{query}", status_code=303)

    @app.get("/importlogg")
    def import_log(request: Request) -> HTMLResponse:
        with request.app.state.sessions() as session:
            entries = list_log(session)
        return render(
            request,
            "import_log.html",
            title=LOG_TITLE,
            columns=LOG_COLUMNS,
            no_entries=NO_LOG_ENTRIES,
            entries=[
                {
                    "href": f"/importlogg/{entry.import_id}",
                    "decided_at": show_time(entry.decided_at),
                    "file_name": entry.file_name,
                    "export_id": entry.export_id,
                    "supplier": entry.supplier_name,
                    "user": entry.user,
                    "result": RESULT_LABELS[entry.result],
                    "counts": (entry.changed_count, entry.rejected_count, entry.warning_count),
                }
                for entry in entries
            ],
        )

    @app.get("/importlogg/{import_id:int}")
    def log_entry(
        request: Request,
        import_id: int,
        shown: Annotated[str, Query(alias=FILTER_PARAMETER)] = "",
    ) -> HTMLResponse:
        with request.app.state.sessions() as session:
            found = get_log_entry(session, import_id)
        if found is None:
            raise HTTPException(404)
        entry = found.entry
        return render(
            request,
            "change_view.html",
            title=LOG_ENTRY_TITLE,
            nav_path="/importlogg",
            note=LOG_REJECTED_NOTE if entry.result == REJECTED else None,
            header=[
                (FILE_NAME_LABEL, entry.file_name),
                (SUPPLIER_COLUMN, entry.supplier_name),
                (EXPORT_ID_LABEL, entry.export_id),
                (UPLOADED_AT_LABEL, show_time(entry.uploaded_at)),
                (RESULT_LABEL, RESULT_LABELS[entry.result]),
                (DECIDED_AT_LABEL, show_time(entry.decided_at)),
                (USER_LABEL, entry.user),
            ],
            revisions_title=REVISIONS_TITLE,
            revision_columns=REVISION_COLUMNS,
            revisions=[
                (
                    item.row_number,
                    show_file_text(item.job_id) if item.job_id else ROW_WITHOUT_JOB_ID,
                    _shown_revision(item),
                    item.current or "–",
                )
                for item in found.revisions
            ],
            **_view_context(found.view, f"/importlogg/{import_id}", shown),
        )

    @app.get("/rapport")
    def report(request: Request, omrade: str = "", rom: str = "") -> HTMLResponse:
        return _report_page(request, omrade, rom)

    @app.get("/visningsvalg")
    def display_settings(request: Request, lagret: str = "") -> HTMLResponse:
        theme, text_size = _display_choice(request)
        return render(
            request,
            "display.html",
            title=DISPLAY_TITLE,
            status=DISPLAY_SAVED if lagret == CREATED_FLAG else None,
            save_label=SAVE_CHANGES,
            groups=[
                {"name": "tema", "label": THEME_LABEL, "choices": THEMES.items(), "chosen": theme},
                {
                    "name": "storrelse",
                    "label": TEXT_SIZE_LABEL,
                    "choices": TEXT_SIZES.items(),
                    "chosen": text_size,
                },
            ],
        )

    @app.post("/visningsvalg")
    def save_display_settings(tema: Text = "", storrelse: Text = "") -> RedirectResponse:
        response = RedirectResponse(f"/visningsvalg?lagret={CREATED_FLAG}", status_code=303)
        theme = tema if tema in THEMES else DEFAULT_THEME
        size = storrelse if storrelse in TEXT_SIZES else DEFAULT_SIZE
        for name, value in ((THEME_COOKIE, theme), (SIZE_COOKIE, size)):
            response.set_cookie(name, value, max_age=COOKIE_AGE, httponly=True, samesite="lax")
        return response

    @app.get("/jobbpakke")
    def job_package_form(request: Request, opprettet: str = "", hoppet: str = "") -> HTMLResponse:
        created = None
        if all(n.isascii() and n.isdigit() and len(n) <= 4 for n in (opprettet, hoppet)):
            created = PACKAGE_CREATED.format(
                jobs=job_count(int(opprettet)), skipped=rows_text(int(hoppet))
            )
        return _package_page(request, created=created, see_jobs=PACKAGE_SEE_JOBS)

    @app.post("/jobbpakke/opprett", response_model=None)
    def job_package_create(request: Request, data: Text = "") -> HTMLResponse | RedirectResponse:
        try:
            with request.app.state.sessions() as session:
                created, skipped = create_package(session, data, settings.user_name)
        except AppError as error:
            messages = {
                INVALID_PACKAGE: PACKAGE_NOT_CREATED,
                UNKNOWN_PACKAGE_SUPPLIER: PACKAGE_NOT_CREATED,
                PACKAGE_CHANGED: PACKAGE_CHANGED_MESSAGE,
            }
            if error.code not in messages:
                raise
            return _package_page(request, alert=messages[error.code])
        return RedirectResponse(f"/jobbpakke?opprettet={created}&hoppet={skipped}", status_code=303)

    @app.post("/jobbpakke")
    async def job_package_preview(request: Request) -> HTMLResponse:
        # F1 before parsing: a body over the cap is refused before it is received.
        too_big = file_problem(FileProblem(F1, TOO_BIG, {"limit_mb": MAX_FILE_MB}))
        if _content_length(request) > MAX_FILE_BYTES + MULTIPART_MARGIN:
            return _package_page(request, alert=FILE_REJECTED_UNNAMED, problems=[too_big])
        async with request.form() as form:
            fil = form.get("fil")
            supplier = str(form.get("leverandor", ""))
            file_name = _uploaded_name(fil if isinstance(fil, StarletteUploadFile) else None)
            if not file_name:
                return _package_page(request, supplier, alert=NO_FILE_MESSAGE)
            data = await fil.read(MAX_FILE_BYTES + 1)
        return await run_in_threadpool(_preview, request, supplier, file_name, data)

    def _preview(request: Request, supplier: str, file_name: str, data: bytes) -> HTMLResponse:
        known = supplier.isascii() and supplier.isdigit() and len(supplier) <= 18
        supplier_id = int(supplier) if known else 0
        try:
            with request.app.state.sessions() as session:
                preview = preview_package(session, supplier_id, file_name, data)
        except FileRejected as rejection:
            return _package_page(
                request,
                supplier,
                alert=PACKAGE_REJECTED.format(file_name=file_name),
                problems=[file_problem(problem) for problem in rejection.problems],
            )
        except AppError as error:
            if error.code != UNKNOWN_PACKAGE_SUPPLIER:
                raise
            return _package_page(request, alert=PACKAGE_NO_SUPPLIER)
        return _package_page(request, supplier, preview=preview, file_name=file_name)

    @app.get("/leverandorer")
    def suppliers(request: Request, opprettet: str = "", endret: str = "") -> HTMLResponse:
        status = SUPPLIER_CREATED if opprettet == CREATED_FLAG else None
        if endret == CREATED_FLAG:
            status = SUPPLIER_RENAMED
        return _suppliers_page(request, status=status)

    @app.post("/leverandorer", response_model=None)
    def add_supplier(request: Request, name: Text = "") -> HTMLResponse | RedirectResponse:
        try:
            with request.app.state.sessions() as session:
                create_supplier(session, name)
        except AppError as error:
            if error.code != INVALID_SUPPLIER:
                raise
            message = SUPPLIER_NAME_ERRORS[error.field_errors["name"]]
            return _suppliers_page(request, new_name=name, name_error=message)
        return RedirectResponse(f"/leverandorer?opprettet={CREATED_FLAG}", status_code=303)

    @app.get("/leverandorer/{supplier_id}/navn")
    def rename_form(request: Request, supplier_id: int) -> HTMLResponse:
        return _rename_supplier_page(request, supplier_id)

    @app.post("/leverandorer/{supplier_id}/navn", response_model=None)
    def rename(
        request: Request, supplier_id: int, name: Text = ""
    ) -> HTMLResponse | RedirectResponse:
        try:
            with request.app.state.sessions() as session:
                rename_supplier(session, supplier_id, name)
        except AppError as error:
            if error.code == UNKNOWN_SUPPLIER_NAME:
                raise HTTPException(404) from None
            if error.code != INVALID_SUPPLIER:
                raise
            message = SUPPLIER_NAME_ERRORS[error.field_errors["name"]]
            return _rename_supplier_page(request, supplier_id, name, message)
        return RedirectResponse(f"/leverandorer?endret={CREATED_FLAG}", status_code=303)

    @app.post("/leverandorer/{supplier_id}/leverandorfil", response_model=None)
    def make_supplier_file(request: Request, supplier_id: int) -> HTMLResponse | RedirectResponse:
        try:
            with request.app.state.sessions() as session:
                export = generate_supplier_file(
                    session, supplier_id, settings, request.app.state.clock, settings.user_name
                )
        except AppError as error:
            if error.code == UNKNOWN_SUPPLIER:
                raise HTTPException(404) from None
            if error.code == NO_OPEN_JOBS:
                return _suppliers_page(request, supplier_id, NO_OPEN_JOBS_MESSAGE)
            if error.code != EXPORT_FAILED:
                raise
            logger.error("Supplier file failed", exc_info=error.__cause__)
            try:
                return _suppliers_page(request, supplier_id, EXPORT_FAILED_MESSAGE, 500)
            except HTTPException:
                raise
            except Exception:  # e.g. the database itself failed; say so without it
                logger.exception("Leverandører could not be shown after the failure")
                return render(
                    request, "error.html", 500, title=ERROR_TITLE, message=EXPORT_NOT_CREATED
                )
        return RedirectResponse(f"/eksporter/{export.export_id}", status_code=303)

    @app.get("/eksporter/{export_id}")
    def export_done(request: Request, export_id: str) -> HTMLResponse:
        with request.app.state.sessions() as session:
            export = get_export(session, settings, export_id)
        if export is None:
            raise HTTPException(404)
        return render(
            request,
            "export_done.html",
            title=EXPORT_DONE_TITLE,
            nav_path="/leverandorer",
            status=" ".join(
                [
                    EXPORT_DONE.format(
                        export_id=export.export_id,
                        supplier=export.supplier_name,
                        jobs=job_count(export.job_count),
                    ),
                    *([DOWNLOAD_STARTS] if export.file_available else []),
                ]
            ),
            file_available=export.file_available,
            file_missing=EXPORT_FILE_MISSING.format(file_name=export.file_name),
            fields=[
                (SUPPLIER_COLUMN, export.supplier_name),
                (EXPORT_ID_LABEL, export.export_id),
                (EXPORT_DATE_LABEL, show_date(export.export_date)),
                (JOB_COUNT_LABEL, str(export.job_count)),
            ],
            file_url=_export_file_url(export.export_id),
            download_label=DOWNLOAD_FILE.format(file_name=export.file_name),
            back_label=BACK_TO_SUPPLIERS,
        )

    @app.get("/eksporter/{export_id}/fil")
    def export_file(request: Request, export_id: str) -> FileResponse:
        with request.app.state.sessions() as session:
            path = export_file_path(session, settings, export_id)
        if path is None:
            raise HTTPException(404)
        return FileResponse(path, media_type=XLSX_MEDIA_TYPE, filename=f"{export_id}.xlsx")

    @app.exception_handler(HTTPException)
    def http_error(request: Request, exc: HTTPException) -> HTMLResponse:
        if exc.status_code == 404:
            title = "Siden finnes ikke"
        else:
            title = "Forespørselen kunne ikke behandles"
        response = render(
            request,
            "error.html",
            exc.status_code,
            title=title,
            message="Bruk menyen til venstre for å gå videre.",
        )
        response.headers.update(exc.headers or {})
        return response

    @app.exception_handler(RequestValidationError)
    def invalid_request(request: Request, exc: RequestValidationError) -> HTMLResponse:
        return render(
            request,
            "error.html",
            400,
            title="Forespørselen kunne ikke behandles",
            message="Ingenting ble endret. Bruk menyen til venstre for å gå videre.",
        )

    @app.exception_handler(Exception)
    def unexpected_error(request: Request, exc: Exception) -> HTMLResponse:
        logger.error("Unexpected error on %s", request.url.path, exc_info=exc)
        response = render(
            request,
            "error.html",
            500,
            title=ERROR_TITLE,
            message="Ingenting ble endret. Prøv igjen.",
        )
        # Starlette serves this handler outside the user middleware, so set the headers here.
        response.headers.update(SECURITY_HEADERS)
        return response

    return app
