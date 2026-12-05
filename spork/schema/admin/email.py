from spork.schema._spork import SporkModel


class EmailReady(SporkModel):
    ready: bool


class EmailSuccess(SporkModel):
    success: bool
    error: str | None = None


class EmailTest(SporkModel):
    email: str
