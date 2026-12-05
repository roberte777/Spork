from pydantic import ConfigDict

from spork.schema._spork import SporkModel


class RecipeSettings(SporkModel):
    public: bool = False
    show_nutrition: bool = False
    show_assets: bool = False
    landscape_view: bool = False
    disable_comments: bool = True
    locked: bool = False
    model_config = ConfigDict(from_attributes=True)
