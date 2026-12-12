"""Start PTS on the local machine only (AD-12), and reset its database to the seed."""

import uvicorn

from pts.services.seed import reset_database
from pts.settings import load_settings
from pts.web.app import create_app

HOST = "127.0.0.1"


def main() -> None:
    settings = load_settings()
    uvicorn.run(create_app(settings), host=HOST, port=settings.port)


def reset() -> None:
    """`pts-reset`: recreate the database with the demo data. Stop the app first."""
    settings = load_settings()
    reset_database(settings)
    print(f"Databasen er laget på nytt med demodata: {settings.database_path}")


if __name__ == "__main__":
    main()
