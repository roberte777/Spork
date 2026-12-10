from collections.abc import Callable, Sequence
from typing import Annotated
from uuid import UUID

from mcp.server.mcpserver.exceptions import ToolError
from mcp_types import ToolAnnotations
from pydantic import BaseModel, Field

from spork.schema.response.pagination import OrderDirection, PaginationBase, PaginationQuery

from ..schemas import Page

READ_ONLY = ToolAnnotations(read_only_hint=True, destructive_hint=False, idempotent_hint=True, open_world_hint=False)
"""Annotations for tools that only read."""

ADDS = ToolAnnotations(read_only_hint=False, destructive_hint=False, idempotent_hint=False, open_world_hint=False)
"""Annotations for tools that add something and change nothing that exists."""

CHANGES = ToolAnnotations(read_only_hint=False, destructive_hint=True, idempotent_hint=False, open_world_hint=False)
"""Annotations for tools that overwrite something that exists."""

DELETES = ToolAnnotations(read_only_hint=False, destructive_hint=True, idempotent_hint=True, open_world_hint=False)
"""Annotations for tools that delete, which need `confirm: true`."""

Confirm = Annotated[
    bool,
    Field(
        description="Must be true for anything to happen. Ask the user to approve this first, in the conversation, "
        "and pass true only once they have."
    ),
]


def require_confirmation(confirm: bool, action: str) -> None:
    """Refuses a destructive call the user hasn't approved. `action` completes "ask the user to approve ..."."""
    if not confirm:
        raise ToolError(
            f"Confirmation required, so nothing was changed. Ask the user to approve {action}, "
            "then call again with confirm: true."
        )


def as_uuid(value: str) -> UUID | None:
    try:
        return UUID(value)
    except ValueError:
        return None


def pagination(
    page: int,
    per_page: int,
    order_by: str | None = None,
    order_direction: OrderDirection = OrderDirection.asc,
    query_filter: str | None = None,
) -> PaginationQuery:
    return PaginationQuery(
        page=page,
        per_page=per_page,
        order_by=order_by,
        order_direction=order_direction,
        query_filter=query_filter,
    )


def to_page[S: BaseModel, T](result: PaginationBase[S], convert: Callable[[S], T]) -> Page[T]:
    """A repository page as a tool result page."""
    return Page[T](
        page=result.page,
        per_page=result.per_page,
        total=result.total,
        items=[convert(item) for item in result.items],
    )


def slice_page[T](items: Sequence[T], page: int, per_page: int) -> Page[T]:
    """One page of results that were ranked in memory."""
    start = (page - 1) * per_page
    return Page[T](page=page, per_page=per_page, total=len(items), items=list(items[start : start + per_page]))
