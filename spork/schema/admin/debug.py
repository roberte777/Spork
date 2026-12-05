from spork.schema._spork import SporkModel


class DebugResponse(SporkModel):
    success: bool
    response: str | None = None
