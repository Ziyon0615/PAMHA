"""Initialize or update the configured database schema."""

from app.models.database import init_db


if __name__ == "__main__":
    init_db()
