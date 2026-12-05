from __future__ import annotations

from typing import ClassVar

from pydantic import UUID4, ConfigDict

from spork.schema._spork import SporkModel
from spork.schema._spork.spork_model import SporkOutModel
from spork.schema.response.pagination import PaginationBase


class MultiPurposeLabelCreate(SporkModel):
    name: str
    color: str = "#959595"


class MultiPurposeLabelSave(MultiPurposeLabelCreate):
    group_id: UUID4


class MultiPurposeLabelUpdate(MultiPurposeLabelSave):
    id: UUID4


class MultiPurposeLabelSummary(MultiPurposeLabelUpdate, SporkOutModel):
    _searchable_properties: ClassVar[list[str]] = ["name"]
    model_config = ConfigDict(from_attributes=True)


class MultiPurposeLabelPagination(PaginationBase):
    items: list[MultiPurposeLabelSummary]


class MultiPurposeLabelOut(MultiPurposeLabelUpdate, SporkOutModel):
    model_config = ConfigDict(from_attributes=True)


class MultiPurposeLabelMerge(SporkModel):
    from_id: UUID4
    to_id: UUID4
