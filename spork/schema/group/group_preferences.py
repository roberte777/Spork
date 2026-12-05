from uuid import UUID

from pydantic import UUID4, ConfigDict

from spork.schema._spork import SporkModel
from spork.schema._spork.spork_model import SporkOutModel


class GroupPreferencesUpdate(SporkModel):
    private_group: bool = True
    show_announcements: bool = True


class GroupPreferencesCreate(GroupPreferencesUpdate):
    group_id: UUID


class GroupPreferencesOut(GroupPreferencesCreate, SporkOutModel):
    id: UUID4
    model_config = ConfigDict(from_attributes=True)
