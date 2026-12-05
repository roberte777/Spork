from uuid import UUID

from pydantic import ConfigDict

from spork.schema._spork import SporkModel
from spork.schema._spork.spork_model import SporkOutModel


class InviteTokenCreate(SporkModel):
    uses: int
    group_id: UUID | None = None
    household_id: UUID | None = None


class InviteTokenSave(SporkModel):
    uses_left: int
    group_id: UUID
    household_id: UUID
    token: str


class InviteTokenOut(SporkOutModel):
    token: str
    uses_left: int
    group_id: UUID
    household_id: UUID
    model_config = ConfigDict(from_attributes=True)


class EmailInvitation(SporkModel):
    email: str
    token: str


class EmailInvitationResponse(SporkModel):
    success: bool
    error: str | None = None
