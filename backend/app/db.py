from pathlib import Path

from sqlalchemy import create_engine, event, make_url
from sqlalchemy.orm import Session

from .models import Base, Settings

SCHEMA_VERSION = 1


def casefold(value):
    return value.casefold() if value is not None else None


class Database:
    def __init__(self, config):
        location = make_url(config.database)
        if (
            location.drivername != "sqlite"
            or not location.database
            or location.database == ":memory:"
        ):
            raise ValueError("DATABASE_URL must point to a SQLite file.")
        Path(location.database).parent.mkdir(parents=True, exist_ok=True)
        self.engine = create_engine(location, connect_args={"timeout": 5})
        self.timezone = config.timezone

        @event.listens_for(self.engine, "connect")
        def configure(connection, _):
            connection.execute("PRAGMA foreign_keys=ON")
            connection.create_function("casefold", 1, casefold, deterministic=True)

    def migrate(self):
        with self.engine.begin() as connection:
            connection.exec_driver_sql("BEGIN IMMEDIATE")
            version = connection.exec_driver_sql("PRAGMA user_version").scalar_one()
            if version == 0:
                Base.metadata.create_all(connection)
                connection.exec_driver_sql(f"PRAGMA user_version={SCHEMA_VERSION}")
            elif version != SCHEMA_VERSION:
                raise RuntimeError("Unsupported workspace database version.")
            with Session(connection) as session:
                if session.get(Settings, "workspace") is None:
                    session.add(Settings(id="workspace", timezone=self.timezone))
                    session.flush()

    def read(self):
        return Session(self.engine)

    def write(self):
        session = Session(self.engine, expire_on_commit=False)
        try:
            session.connection().exec_driver_sql("BEGIN IMMEDIATE")
        except Exception:
            session.close()
            raise
        return session
