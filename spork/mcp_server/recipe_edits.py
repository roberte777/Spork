"""
How update_recipe edits a recipe's ingredients, steps and notes: by the ids get_recipe returned, so a change touches
exactly the entries it names. An entry a call doesn't name keeps everything it has, including what the tools can't
show or send: an ingredient's substitutions and original text, a step's links to ingredients and notes.

Ids are positions ('i1' is the first ingredient) in the version of the recipe get_recipe returned. Spork gives steps
new ids on every save, so positions are the only ids all three lists can share. They stay exact because update_recipe
refuses a call whose version isn't the recipe's current one: the positions it names are the positions it read.
"""

import hashlib
import json
from collections import defaultdict
from collections.abc import Callable, Sequence
from typing import Any, Protocol

from mcp.server.mcpserver.exceptions import ToolError

INGREDIENT_PREFIX = "i"
STEP_PREFIX = "s"
NOTE_PREFIX = "n"
START = "start"


def item_ids(prefix: str, count: int) -> list[str]:
    return [f"{prefix}{position}" for position in range(1, count + 1)]


def content_version(content: dict[str, Any]) -> str:
    """A short hash of what get_recipe showed of a recipe's editable content."""
    encoded = json.dumps(content, sort_keys=True, default=str).encode()
    return hashlib.sha256(encoded).hexdigest()[:16]


class _Update(Protocol):
    id: str


class _Add(Protocol):
    after: str | None


class _Changes[U: _Update, A: _Add](Protocol):
    update: list[U]
    add: list[A]
    remove: list[str]
    order: list[str] | None


def _quoted(ids: Sequence[str]) -> str:
    return ", ".join(f"'{id}'" for id in ids)


def _check[U: _Update, A: _Add](kind: str, ids: list[str], changes: _Changes[U, A]) -> None:
    """Raises a ToolError naming every id the changes use wrongly, before anything is applied."""
    known = set(ids)
    added_after = [add.after for add in changes.add if add.after not in (None, START)]
    named = [update.id for update in changes.update] + changes.remove + (changes.order or []) + added_after
    unknown = list(dict.fromkeys(id for id in named if id not in known))
    if unknown:
        raise ToolError(
            f"The recipe has no {kind} with the id {_quoted(unknown)}. Use the ids from your latest get_recipe."
        )

    updated = [update.id for update in changes.update]
    twice = list(dict.fromkeys(id for id in updated if updated.count(id) > 1))
    if twice:
        raise ToolError(f"The {kind} {_quoted(twice)} is updated more than once. Send one update per {kind}.")

    removed = set(changes.remove)
    both = [id for id in dict.fromkeys(updated) if id in removed]
    if both:
        raise ToolError(f"The {kind} {_quoted(both)} is both updated and removed. Do one or the other.")
    after_removed = [id for id in dict.fromkeys(added_after) if id in removed]
    if after_removed:
        raise ToolError(f"Entries are added after the {kind} {_quoted(after_removed)}, which is removed.")

    if changes.order is not None:
        remaining = [id for id in ids if id not in removed]
        if sorted(changes.order) != sorted(remaining):
            missing = [id for id in remaining if id not in changes.order]
            extra = [id for id in changes.order if id in removed]
            repeated = list(dict.fromkeys(id for id in changes.order if changes.order.count(id) > 1))
            problems = []
            if missing:
                problems.append(f"it leaves out {_quoted(missing)}")
            if extra:
                problems.append(f"it lists the removed {_quoted(extra)}")
            if repeated:
                problems.append(f"it repeats {_quoted(repeated)}")
            raise ToolError(
                f"The {kind} order must list every {kind} that isn't removed, each once: {'; '.join(problems)}."
            )


def check_changes[U: _Update, A: _Add](kind: str, prefix: str, count: int, changes: _Changes[U, A]) -> None:
    """Raises a ToolError when `changes` name an id the list doesn't have, or use one inconsistently."""
    _check(kind, item_ids(prefix, count), changes)


def apply_changes[E, U: _Update, A: _Add](
    kind: str,
    prefix: str,
    existing: Sequence[E],
    changes: _Changes[U, A],
    update: Callable[[E, U], E],
    create: Callable[[A], E],
) -> list[E]:
    """
    The list after `changes`: `update` applies an update to a copy of its entry, `create` builds an added entry.
    Entries the changes don't name come through unchanged, in their order.
    """
    ids = item_ids(prefix, len(existing))
    _check(kind, ids, changes)

    entries = dict(zip(ids, existing, strict=True))
    for change in changes.update:
        entries[change.id] = update(entries[change.id], change)

    removed = set(changes.remove)
    order = changes.order if changes.order is not None else [id for id in ids if id not in removed]

    after: dict[str | None, list[A]] = defaultdict(list)
    for add in changes.add:
        after[add.after].append(add)

    result = [create(add) for add in after[START]]
    for id in order:
        result.append(entries[id])
        result.extend(create(add) for add in after[id])
    result.extend(create(add) for add in after[None])
    return result
