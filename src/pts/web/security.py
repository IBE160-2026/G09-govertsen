"""Refuse foreign Host headers and cross-origin writes (AD-12); forbid framing."""

from urllib.parse import urlsplit

from starlette.requests import Request
from starlette.responses import PlainTextResponse

LOCAL_HOSTS = {"127.0.0.1", "localhost"}
SAFE_METHODS = {"GET", "HEAD", "OPTIONS"}


async def local_only(request: Request, call_next):
    host = request.headers.get("host", "")
    try:
        hostname = urlsplit(f"//{host}").hostname
    except ValueError:  # malformed, e.g. "[::1"
        hostname = None
    if hostname not in LOCAL_HOSTS:
        return PlainTextResponse("Ugyldig vertsnavn.", status_code=400)
    if request.method not in SAFE_METHODS:
        if request.headers.get("origin") != f"{request.url.scheme}://{host}":
            return PlainTextResponse("Forespørselen ble avvist.", status_code=403)
    return await call_next(request)


SECURITY_HEADERS = {
    # No other site may frame PTS (clickjacking); only PTS's own resources load.
    "Content-Security-Policy": "default-src 'self'; frame-ancestors 'none'",
    "X-Frame-Options": "DENY",
}


async def security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers.update(SECURITY_HEADERS)
    return response
