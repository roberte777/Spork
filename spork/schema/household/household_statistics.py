from spork.schema._spork.spork_model import SporkModel


class HouseholdStatistics(SporkModel):
    total_recipes: int
    total_users: int
    total_categories: int
    total_tags: int
    total_tools: int
