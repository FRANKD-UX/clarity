import os
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, make_url


@pytest.fixture
def pg_database():
    url = os.getenv("CLARITY_TEST_POSTGRES")
    if not url:
        pytest.skip("Set CLARITY_TEST_POSTGRES to a disposable PostgreSQL server.")
    parsed = make_url(url).set(drivername="postgresql+psycopg")
    db_name = f"clarity_test_{uuid4().hex}"
    admin = create_engine(parsed, isolation_level="AUTOCOMMIT", hide_parameters=True)
    try:
        with admin.connect() as connection:
            connection.exec_driver_sql(f"CREATE DATABASE {db_name}")
        yield parsed.set(database=db_name).render_as_string(hide_password=False)
    finally:
        with admin.connect() as connection:
            connection.exec_driver_sql(f"DROP DATABASE IF EXISTS {db_name} WITH (FORCE)")
        admin.dispose()
