from pydantic import ConfigDict

from spork.schema._spork import SporkModel


class RecipeAsset(SporkModel):
    name: str
    icon: str
    file_name: str | None = None
    model_config = ConfigDict(from_attributes=True)
