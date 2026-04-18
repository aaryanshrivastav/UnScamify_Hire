from sqlmodel import SQLModel

from app.db.session import engine
from app import models  # noqa: F401


def init_db() -> None:
    SQLModel.metadata.create_all(engine)


if __name__ == "__main__":
    init_db()
