"""
How update_recipe edits a recipe's ingredients, steps and notes: by the ids get_recipe returned, so a change touches
exactly the entries it names. An entry a call doesn't name keeps everything it has, including what the tools can't
show or send: an ingredient's substitutions and original text, a step's links to ingredients and notes.

Ids are positions ('i1' is the first ingredient) in the version of the recipe get_recipe returned. Spork gives steps
new ids on every save, so positions are the only ids all three lists can share. They stay exact because update_recipe
refuses a call whose version isn't the recipe's current one: the positions it names are the positions it read.

A section heading is stored on the entry that starts the section. Removing that entry moves its heading to the entry
that takes its place, an added one first, so the rest of the section keeps it, unless the entry was nothing but the
heading or that entry already starts the same section. Reordering moves a heading with its entry, and the result warns
when it moves one the entry had before the call.
"""

import hashlib
import json
from collections import defaultdict
from collections.abc import Callable, Sequence
from dataclasses import dataclass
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


class _Ordering(Protocol):
    """What decides a list's order after a change: what it adds where, removes and reorders."""

    @property
    def add(self) -> Sequence[_Add]: ...

    @property
    def remove(self) -> list[str]: ...

    @property
    def order(self) -> list[str] | None: ...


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


@dataclass(frozen=True)
class Headings[E]:
    """How a list's entries carry section headings: each heading starts a section at the entry that carries it."""

    get: Callable[[E], str | None]
    """The heading an entry starts its section with, if any."""
    set: Callable[[E, str], E]
    """A copy of an entry that starts a section with this heading."""
    only: Callable[[E], bool]
    """Whether an entry is nothing but its heading."""


def _keep_removed_headings[E](
    kind: str,
    ids: list[str],
    existing: Sequence[E],
    entries: dict[str, E],
    added: dict[str | None, list[str]],
    removed: set[str],
    headings: Headings[E],
) -> list[str]:
    """
    Moves the heading of each removed entry that starts a section to the entry that now comes first in its place, in
    `entries`: the first one added after the entry before it, when it has no section of its own (or the same one) and
    hasn't taken another removed heading, else the next entry of that section. `added` holds the keys of the added
    entries by the id they follow. Returns a warning for each heading no entry is left to carry.
    """
    warnings = []
    taken: set[str] = set()
    for position, id in enumerate(ids):
        heading = headings.get(existing[position])
        if id not in removed or not heading or headings.only(existing[position]):
            continue
        before = next((kept for kept in reversed(ids[:position]) if kept not in removed), START)
        first_added = next(iter(added[before]), None)
        carrier = None
        if (
            first_added is not None
            and first_added not in taken
            and headings.get(entries[first_added]) in (None, heading)
        ):
            carrier = first_added
            taken.add(first_added)
        else:
            for next_id in ids[position + 1 :]:
                next_heading = headings.get(entries[next_id])
                if next_id not in removed:
                    carrier = next_id if next_heading in (None, heading) else None
                    break
                if next_heading:
                    break
        if carrier is None:
            warnings.append(
                f"The section '{heading}' was removed with {kind} {id}, since no {kind} of it is left to carry the "
                f"heading. To keep it, set its section on the {kind} that should start it."
            )
        else:
            entries[carrier] = headings.set(entries[carrier], heading)
    return warnings


def _moved_heading_warnings[E](
    kind: str,
    remaining: list[str],
    order: list[str],
    existing: dict[str, E],
    entries: dict[str, E],
    headings: Headings[E],
) -> list[str]:
    """
    A warning for each entry that started a section before the call, still starts it, and that `order` put after a
    different set of entries. A heading the call set, on an entry it also moved, is where the call meant it to be.
    """
    warnings = []
    for position, id in enumerate(order):
        heading = headings.get(entries[id])
        if (
            heading
            and headings.get(existing[id]) == heading
            and set(order[:position]) != set(remaining[: remaining.index(id)])
        ):
            warnings.append(
                f"The section '{heading}' moved with {kind} {id}, which starts it. If the section should stay where "
                "it was, set it on the entry that should start it and clear it from this one."
            )
    return warnings


def apply_changes[E, U: _Update, A: _Add](
    kind: str,
    prefix: str,
    existing: Sequence[E],
    changes: _Changes[U, A],
    update: Callable[[E, U], E],
    create: Callable[[A], E],
    headings: Headings[E] | None = None,
) -> tuple[list[E], list[str]]:
    """
    The list after `changes`, and warnings about its section headings: `update` applies an update to a copy of its
    entry, `create` builds an added entry. Entries the changes don't name come through unchanged, in their order,
    except that one may take over the heading of a removed entry (see the module docstring).
    """
    ids = item_ids(prefix, len(existing))
    _check(kind, ids, changes)

    entries = dict(zip(ids, existing, strict=True))
    for change in changes.update:
        entries[change.id] = update(entries[change.id], change)

    # Added entries get keys no id has, so a removed entry's heading can move onto one
    after: dict[str | None, list[str]] = defaultdict(list)
    for number, add in enumerate(changes.add):
        key = added_key(number)
        entries[key] = create(add)
        after[add.after].append(key)

    removed = set(changes.remove)
    remaining = [id for id in ids if id not in removed]
    order = changes.order if changes.order is not None else remaining
    warnings: list[str] = []
    if headings is not None:
        warnings += _keep_removed_headings(kind, ids, existing, entries, after, removed, headings)
        warnings += _moved_heading_warnings(
            kind, remaining, order, dict(zip(ids, existing, strict=True)), entries, headings
        )

    return [entries[key] for key in result_keys(ids, changes)], warnings


def added_key(number: int) -> str:
    """The key `result_keys` gives the entry `changes.add[number]` adds: one no id has."""
    return f"+{number}"


def result_keys(ids: list[str], changes: _Ordering) -> list[str]:
    """
    The list after `changes`, in order: the id each kept entry had before, and `added_key` for each added one. The
    entry at position p of the saved list is the one at position p here.
    """
    after: dict[str | None, list[str]] = defaultdict(list)
    for number, add in enumerate(changes.add):
        after[add.after].append(added_key(number))

    removed = set(changes.remove)
    order = changes.order if changes.order is not None else [id for id in ids if id not in removed]
    keys = list(after[START])
    for id in order:
        keys.append(id)
        keys.extend(after[id])
    keys.extend(after[None])
    return keys
