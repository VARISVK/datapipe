import pytest

from database.connection import db_connection
from database.models import DatabaseInitializer


@pytest.fixture
def database(tmp_path, monkeypatch):
    """Point the shared connection manager at an empty temporary database."""
    db_connection.close_connection()
    monkeypatch.setattr(db_connection, "db_path", str(tmp_path / "test.db"))
    connection = db_connection.get_connection()
    DatabaseInitializer.initialize_database(connection)
    yield connection
    db_connection.close_connection()
