"""The web application shell."""

import logging
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from starlette.exceptions import HTTPException

from pts.clock import Clock
from pts.settings import Settings
from pts.web.security import local_only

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


def render(request: Request, template: str, status_code: int = 200, **context) -> HTMLResponse:
    return templates.TemplateResponse(
        request, template, {"pages": PAGES, **context}, status_code=status_code
    )


def _placeholder(title: str):
    def page(request: Request) -> HTMLResponse:
        return render(request, "placeholder.html", title=title)

    return page


def create_app(settings: Settings) -> FastAPI:
    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
    app.state.settings = settings
    app.state.clock = Clock(settings.demo_today)
    app.middleware("http")(local_only)
    app.mount("/static", StaticFiles(directory=WEB_DIR / "static"), name="static")

    @app.get("/")
    def start() -> RedirectResponse:
        # Jobber is the start page until the overview is built (Story 6.5).
        return RedirectResponse("/jobber")

    for path, title in PAGES:
        app.add_api_route(path, _placeholder(title), methods=["GET"])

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

    @app.exception_handler(Exception)
    def unexpected_error(request: Request, exc: Exception) -> HTMLResponse:
        logger.error("Unexpected error on %s", request.url.path, exc_info=exc)
        return render(
            request,
            "error.html",
            500,
            title="Noe gikk galt",
            message="Ingenting ble endret. Prøv igjen.",
        )

    return app
