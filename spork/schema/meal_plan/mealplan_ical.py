from pydantic import UUID4, ConfigDict

from spork.schema._spork.spork_model import SporkOutModel


class MealPlanICalTokenOut(SporkOutModel):
    household_id: UUID4
    mealplan_ical_token: str | None = None
    model_config = ConfigDict(from_attributes=True)
