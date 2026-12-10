import datetime
import json

import pytest
import sqlalchemy as sa

from spork.core.config import get_app_settings
from spork.db.models._model_base import SqlAlchemyBase
from spork.db.models._model_utils.datetime import NaiveDateTime
from spork.services.backups_v2.alchemy_exporter import AlchemyExporter
from tests.utils.alembic_reader import alembic_versions


def test_alchemy_exporter():
    settings = get_app_settings()
    exporter = AlchemyExporter(settings.DB_URL)
    data = exporter.dump()

    assert data["alembic_version"] == alembic_versions()
    assert json.dumps(data, indent=4)  # Make sure data is json-serializable

    exporter.engine.dispose()


def test_every_datetime_column_survives_a_backup():
    """Restores rebuild datetimes by column name, so an unregistered one comes back as a string.

    The failure is silent at backup time and only shows up on restore, so this asserts the two stay
    in step rather than waiting for someone to notice a broken restore.
    """
    datetime_columns = {
        column.name
        for table in SqlAlchemyBase.metadata.tables.values()
        for column in table.columns
        if isinstance(column.type, NaiveDateTime)
    }

    unregistered = datetime_columns - AlchemyExporter.look_for_datetime
    assert not unregistered, (
        f"datetime columns missing from AlchemyExporter.look_for_datetime: {sorted(unregistered)}. "
        "Add them, or they will restore as strings."
    )


@pytest.mark.parametrize(
    ("column_type", "registered", "name"),
    [
        (sa.Date, AlchemyExporter.look_for_date, "look_for_date"),
        (sa.Time, AlchemyExporter.look_for_time, "look_for_time"),
    ],
)
def test_every_date_and_time_column_survives_a_backup(column_type: type, registered: set[str], name: str):
    """As with datetimes, a date or time column the exporter doesn't know comes back as a string, and SQLite then
    refuses the whole restore."""
    columns = {
        column.name
        for table in SqlAlchemyBase.metadata.tables.values()
        for column in table.columns
        if isinstance(column.type, column_type) and not isinstance(column.type, NaiveDateTime)
    }

    unregistered = columns - registered
    assert not unregistered, f"columns missing from AlchemyExporter.{name}: {sorted(unregistered)}"


@pytest.mark.parametrize(
    ("column_type", "registered", "name"),
    [
        (NaiveDateTime, AlchemyExporter.look_for_datetime, "look_for_datetime"),
        (sa.Date, AlchemyExporter.look_for_date, "look_for_date"),
        (sa.Time, AlchemyExporter.look_for_time, "look_for_time"),
    ],
)
def test_registered_names_only_match_their_type(column_type: type, registered: set[str], name: str):
    """Restores convert by column name across every table, so a column of another type sharing a registered name
    would be parsed as the wrong type and abort the restore."""
    mismatched = {
        f"{table.name}.{column.name} ({type(column.type).__name__})"
        for table in SqlAlchemyBase.metadata.tables.values()
        for column in table.columns
        if column.name in registered and not isinstance(column.type, column_type)
    }

    assert not mismatched, f"columns named in AlchemyExporter.{name} with another type: {sorted(mismatched)}"


@pytest.mark.parametrize("value", ["18:30:00", "18:30:00.123456"])
def test_convert_types_restores_start_time(value: str):
    exporter = AlchemyExporter(get_app_settings().DB_URL)

    converted = exporter.convert_types({"start_time": value})

    assert converted["start_time"] == datetime.time.fromisoformat(value)
    exporter.engine.dispose()
