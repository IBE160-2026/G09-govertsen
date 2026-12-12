"""The web application shell."""

import hashlib
import logging
from pathlib import Path
from typing import Annotated

from fastapi import FastAPI, Form, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from starlette.exceptions import HTTPException

from pts.clock import Clock
from pts.domain.fields import FIELDS, STAGE_KEYS, FieldType
from pts.domain.jobs import NEW_JOB_FIELDS
from pts.services.errors import AppError
from pts.services.jobs import INVALID_JOB, JobDetail, create_job, get_job_detail
from pts.services.seed import init_database
from pts.services.suppliers import list_suppliers
from pts.settings import Settings
from pts.web.display import field_label, show_date, show_history_value, show_time, show_value
from pts.web.security import SECURITY_HEADERS, local_only, security_headers
from pts.web.texts import (
    ACTIVE_STAGE_LABEL,
    ACTIVE_STAGES,
    DATE_HINT,
    HISTORY_SOURCES,
    JOB_CREATED,
    LAST_EXPORT_LABEL,
    NO_HISTORY,
    field_error,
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
]


# Changes whenever the stylesheet changes, so a browser never keeps an old copy.
CSS_VERSION = hashlib.sha256((WEB_DIR / "static" / "pts.css").read_bytes()).hexdigest()[:12]


def render(request: Request, template: str, status_code: int = 200, **context) -> HTMLResponse:
    return templates.TemplateResponse(
        request,
        template,
        {"pages": PAGES, "css_version": CSS_VERSION, **context},
        status_code=status_code,
    )


# The detail shows the creation confirmation when the query has `opprettet=1`.
CREATED_FLAG = "1"

# Shown in the heading or as stage steps, so not repeated in the field list.
_NOT_IN_FIELD_LIST = {"job_id", "drawing_number", "revision", *STAGE_KEYS}

Text = Annotated[str, Form()]


def _new_job_page(request: Request, values: dict[str, str], errors: dict[str, str]):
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
            "error": field_error(errors[spec.key], spec.label) if spec.key in errors else None,
        }
        for spec in NEW_JOB_FIELDS
    ]
    first_error = next((field["key"] for field in fields if field["error"]), None)
    return render(
        request,
        "job_new.html",
        title="Ny jobb",
        nav_path="/jobber",
        fields=fields,
        suppliers=suppliers,
        first_error=first_error,
    )


def _job_detail_page(request: Request, detail: JobDetail, created: bool) -> HTMLResponse:
    values = detail.values
    steps = [
        {
            "label": field_label(key),
            "date": show_date(values[key]),
            "done": values[key] is not None,
            "active": key == detail.active_stage,
        }
        for key in STAGE_KEYS
    ]
    fields = [
        (ACTIVE_STAGE_LABEL, ACTIVE_STAGES[detail.active_stage]),
        *(
            (spec.label, show_value(spec.key, values[spec.key]))
            for spec in FIELDS
            if spec.key not in _NOT_IN_FIELD_LIST
        ),
        (LAST_EXPORT_LABEL, show_date(detail.last_export_date)),
    ]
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
        created=JOB_CREATED.format(job_id=detail.job_id) if created else None,
        steps=steps,
        fields=fields,
        history=history,
        no_history=NO_HISTORY,
    )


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
        # Jobber is the start page until the overview is built (Story 6.5).
        return RedirectResponse("/jobber")

    for path, title in PAGES:
        if path != "/jobber":
            app.add_api_route(path, _placeholder(title), methods=["GET"])

    @app.get("/jobber")
    def jobs(request: Request) -> HTMLResponse:
        return render(request, "jobs.html", title="Jobber")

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
    def job_detail(request: Request, job_id: str, opprettet: str = "") -> HTMLResponse:
        with request.app.state.sessions() as session:
            detail = get_job_detail(session, job_id)
        if detail is None:
            raise HTTPException(404)
        return _job_detail_page(request, detail, opprettet == CREATED_FLAG)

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
            title="Noe gikk galt",
            message="Ingenting ble endret. Prøv igjen.",
        )
        # Starlette serves this handler outside the user middleware, so set the headers here.
        response.headers.update(SECURITY_HEADERS)
        return response

    return app
