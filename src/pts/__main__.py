"""Start PTS on the local machine only (AD-12), and reset its database to the seed."""

import sys

import uvicorn

from pts.services.errors import AppError
from pts.services.seed import NOT_A_DATABASE, OLD_SCHEMA, reset_database
from pts.settings import load_settings
from pts.web.app import create_app
from pts.web.texts import NOT_A_DATABASE_MESSAGE, OLD_SCHEMA_MESSAGE, RESET_FAILED_MESSAGE

# Startup refusals that the planner fixes with `pts-reset`.
STARTUP_MESSAGES = {OLD_SCHEMA: OLD_SCHEMA_MESSAGE, NOT_A_DATABASE: NOT_A_DATABASE_MESSAGE}

HOST = "127.0.0.1"


def main() -> None:
    settings = load_settings()
    try:
        app = create_app(settings)
    except AppError as error:
        if error.code not in STARTUP_MESSAGES:
            raise
        print(STARTUP_MESSAGES[error.code].format(path=settings.database_path), file=sys.stderr)
        sys.exit(1)
    uvicorn.run(app, host=HOST, port=settings.port)


def reset() -> None:
    """`pts-reset`: recreate the database with the demo data, and empty the export and
    upload folders. Stop the app first."""
    settings = load_settings()
    try:
        reset_database(settings)
    except Exception:
        print(RESET_FAILED_MESSAGE.format(path=settings.database_path), file=sys.stderr)
        sys.exit(1)
    print(f"Databasen er laget på nytt med demodata: {settings.database_path}")


if __name__ == "__main__":
    main()
