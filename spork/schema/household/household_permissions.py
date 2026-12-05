from pydantic import UUID4

from spork.schema._spork import SporkModel


class SetPermissions(SporkModel):
    user_id: UUID4
    can_manage_household: bool = False
    can_manage: bool = False
    can_invite: bool = False
    can_organize: bool = False
