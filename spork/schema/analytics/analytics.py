from pydantic import UUID4

from .._spork import SporkModel


class SporkAnalytics(SporkModel):
    installation_id: UUID4
    version: str
    database_type: str

    using_email: bool
    using_ldap: bool

    api_tokens: int
    users: int
    groups: int
    recipes: int
    shopping_lists: int
    cookbooks: int
