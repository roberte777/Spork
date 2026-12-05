from pydantic import field_validator

from spork.schema._spork.spork_model import SporkModel
from spork.schema._spork.validators import validate_locale


class SeederConfig(SporkModel):
    locale: str

    @field_validator("locale")
    def valid_locale(cls, v):
        if not validate_locale(v):
            raise ValueError("invalid locale")
        return v
