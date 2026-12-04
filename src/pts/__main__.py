"""Start PTS on the local machine only (AD-12)."""

import uvicorn

from pts.settings import load_settings
from pts.web.app import create_app

HOST = "127.0.0.1"


def main() -> None:
    settings = load_settings()
    uvicorn.run(create_app(settings), host=HOST, port=settings.port)


if __name__ == "__main__":
    main()
