from collections.abc import Iterator
from pathlib import Path

from sqlalchemy import event, inspect
from sqlmodel import Session, SQLModel, create_engine

from app.config import settings


def _make_engine():
    url = settings.database_url
    if url.startswith("sqlite:///"):
        Path(url.removeprefix("sqlite:///")).parent.mkdir(parents=True, exist_ok=True)
    # timeout: the background pipeline writes while the API reads
    eng = create_engine(url, connect_args={"check_same_thread": False, "timeout": 30})

    @event.listens_for(eng, "connect")
    def _sqlite_pragmas(conn, _):
        cur = conn.cursor()
        cur.execute("PRAGMA journal_mode=WAL")  # readers do not block the writer
        cur.execute("PRAGMA foreign_keys=ON")
        cur.close()

    return eng


engine = _make_engine()


def create_db() -> None:
    """Create data folders and tables (existing tables are kept)."""
    import app.models  # noqa: F401  (registers the tables)

    for sub in ("uploads", "frames"):
        (settings.data_dir / sub).mkdir(parents=True, exist_ok=True)
    SQLModel.metadata.create_all(engine)
    _check_columns()


def _check_columns() -> None:
    """A database from an older version lacks new columns; say how to fix it instead of failing later."""
    db = inspect(engine)
    for table in SQLModel.metadata.sorted_tables:
        missing = {c.name for c in table.columns} - {c["name"] for c in db.get_columns(table.name)}
        if missing:
            raise RuntimeError(
                f"Baza je iz starije verzije (tabeli '{table.name}' fale kolone: {', '.join(sorted(missing))}). "
                "Pokrenite: python -m tools.seed --reset (briše demo i test podatke i pravi novu bazu)"
            )


def get_session() -> Iterator[Session]:
    with Session(engine) as session:
        yield session
