import enum

from spork.schema._spork import SporkModel


class SupportedMigrations(enum.StrEnum):
    nextcloud = "nextcloud"
    chowdown = "chowdown"
    copymethat = "copymethat"
    paprika = "paprika"
    mealie_alpha = "mealie_alpha"
    tandoor = "tandoor"
    plantoeat = "plantoeat"
    myrecipebox = "myrecipebox"
    recipekeeper = "recipekeeper"
    cookn = "cookn"


class DataMigrationCreate(SporkModel):
    source_type: SupportedMigrations
