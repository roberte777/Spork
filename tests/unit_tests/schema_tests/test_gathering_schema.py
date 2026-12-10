from datetime import UTC, date, datetime
from uuid import uuid4

import pytest
from pydantic import ValidationError

from spork.schema.household.gathering import (
    GatheringCreate,
    GatheringItemCreate,
    GatheringItemUpdate,
    gathering_is_past,
)


@pytest.mark.parametrize("timezone", ["America/Chicago", "UTC", "Europe/Berlin"])
def test_valid_timezone(timezone: str):
    assert GatheringCreate(name="Dinner", date=date(2026, 12, 24), timezone=timezone).timezone == timezone


@pytest.mark.parametrize("timezone", ["", "Not/AZone", "CST6CDT/Nope"])
def test_invalid_timezone(timezone: str):
    with pytest.raises(ValidationError):
        GatheringCreate(name="Dinner", date=date(2026, 12, 24), timezone=timezone)


def test_audience_defaults_to_household():
    assert GatheringCreate(name="Dinner", date=date(2026, 12, 24), timezone="UTC").audience == "household"


@pytest.mark.parametrize("schema", [GatheringItemCreate, GatheringItemUpdate])
def test_item_needs_recipe_or_title(schema):
    with pytest.raises(ValidationError):
        schema(note="just a note")
    with pytest.raises(ValidationError):
        schema(title="   ")

    assert schema(title=" Ice ").title == "Ice"
    assert schema(recipe_id=uuid4()).title is None


def test_is_past_uses_the_gathering_timezone():
    # 03:00 UTC on Dec 25 is still Dec 24 in Chicago, but already Dec 25 in Berlin
    now = datetime(2026, 12, 25, 3, 0, tzinfo=UTC)
    christmas_eve = date(2026, 12, 24)

    assert gathering_is_past(christmas_eve, "America/Chicago", now) is False
    assert gathering_is_past(christmas_eve, "Europe/Berlin", now) is True


def test_is_past_only_after_the_day_ends():
    now = datetime(2026, 12, 24, 23, 59, tzinfo=UTC)
    assert gathering_is_past(date(2026, 12, 24), "UTC", now) is False
    assert gathering_is_past(date(2026, 12, 23), "UTC", now) is True
    assert gathering_is_past(date(2026, 12, 25), "UTC", now) is False
