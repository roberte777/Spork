"""
What an update_recipe call changed, as lines the model can check against what it meant to do and report to the user.

The recipe is compared as get_recipe shows it before and after the write, so a line shows the recipe page's wording:
an ingredient whose note reads oddly next to its new food shows up as it will look. Everything that differs is
reported, including what the call didn't name, such as a heading that moved to the next entry of its section.

An entry is named by the id it had in the version the call was made against, and by its new id too when that differs.
"""

from collections.abc import Callable, Sequence
from dataclasses import dataclass

from .recipe_edits import INGREDIENT_PREFIX, NOTE_PREFIX, STEP_PREFIX, item_ids, result_keys
from .schemas import (
    IngredientChanges,
    IngredientResult,
    InstructionChanges,
    InstructionResult,
    NoteChanges,
    NoteResult,
    RecipeDetail,
)

MAX_TEXT = 80
"""The longest text a line quotes before cutting it short."""

SCALAR_FIELDS = (
    "name",
    "description",
    "servings",
    "yield_quantity",
    "yield_text",
    "prep_minutes",
    "cook_minutes",
    "total_minutes",
    "source_url",
)

ORGANIZER_FIELDS = ("tags", "categories", "tools")


def _value(value: object) -> str:
    """A value as a line quotes it: text in quotes, cut short, and nothing as 'none'."""
    if value is None or value == "":
        return "none"
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    if not isinstance(value, str):
        return str(value)
    text = " ".join(value.split())
    if len(text) > MAX_TEXT:
        text = text[: MAX_TEXT - 1].rstrip() + "…"
    return f'"{text}"'


@dataclass(frozen=True)
class _Kind[E]:
    """How one list's entries are shown: as a whole, and field by field."""

    name: str
    prefix: str
    whole: Callable[[E], str]
    fields: Callable[[E], dict[str, object]]


def _ingredient_text(ingredient: IngredientResult) -> str:
    text = ingredient.display or ingredient.note or ingredient.food or ""
    return f"[{ingredient.section}] {text}".strip() if ingredient.section else text


def _step_text(step: InstructionResult) -> str:
    text = ": ".join(part for part in (step.summary, step.text) if part)
    return f"[{step.section}] {text}".strip() if step.section else text


INGREDIENTS = _Kind[IngredientResult](
    name="ingredient",
    prefix=INGREDIENT_PREFIX,
    whole=_ingredient_text,
    # Compared as the page shows it: the display covers quantity, unit, food and note
    fields=lambda ingredient: {"": _ingredient_text(ingredient)},
)

STEPS = _Kind[InstructionResult](
    name="step",
    prefix=STEP_PREFIX,
    whole=_step_text,
    fields=lambda step: {
        "section": step.section,
        "summary": step.summary,
        "text": step.text,
        "timer_seconds": step.timer_seconds,
    },
)

NOTES = _Kind[NoteResult](
    name="note",
    prefix=NOTE_PREFIX,
    whole=lambda note: ": ".join(part for part in (note.title, note.text) if part),
    fields=lambda note: {"title": note.title, "text": note.text},
)


def _moved(order: list[str], before: list[str]) -> set[str]:
    """
    The fewest entries of `order` that moved: those outside the longest run that kept its order from `before`. So
    moving one entry to the end names that entry, not every entry it passed.
    """
    positions = [before.index(id) for id in order]
    # Longest increasing subsequence, quadratic: recipe lists are short
    best = [1] * len(positions)
    previous = [-1] * len(positions)
    for i in range(len(positions)):
        for j in range(i):
            if positions[j] < positions[i] and best[j] + 1 > best[i]:
                best[i], previous[i] = best[j] + 1, j
    kept: set[str] = set()
    i = max(range(len(best)), key=best.__getitem__, default=-1)
    while i >= 0:
        kept.add(order[i])
        i = previous[i]
    return set(order) - kept


def _keys(prefix: str, count: int, changes: IngredientChanges | InstructionChanges | NoteChanges | None) -> list[str]:
    """How the saved list lines up with the one read: see `result_keys`. A list the call didn't change keeps its ids."""
    ids = item_ids(prefix, count)
    return result_keys(ids, changes) if changes is not None else ids


def _list_changes[E](
    kind: _Kind[E],
    before: Sequence[E],
    after: Sequence[E],
    changes: IngredientChanges | InstructionChanges | NoteChanges | None,
) -> list[str]:
    old_ids = item_ids(kind.prefix, len(before))
    old = dict(zip(old_ids, before, strict=True))
    keys = _keys(kind.prefix, len(before), changes)
    reordered = changes is not None and changes.order is not None
    if len(keys) != len(after):
        # The saved list isn't the one the call built; describe nothing rather than pair the wrong entries
        return []

    kept = [key for key in keys if key in old]
    moved = _moved(kept, [id for id in old_ids if id in set(kept)]) if reordered else set()

    lines = []
    for new_id, key, entry in zip(item_ids(kind.prefix, len(after)), keys, after, strict=True):
        if key not in old:
            lines.append(f"{kind.name} {new_id} added: {_value(kind.whole(entry))}")
            continue

        name, now = f"{kind.name} {key}", f", now {new_id}" if key != new_id else ""
        before_fields, after_fields = kind.fields(old[key]), kind.fields(entry)
        diffs = [
            f"{field} {_value(before_fields[field])} → {_value(value)}".strip()
            for field, value in after_fields.items()
            if before_fields[field] != value
        ]
        if diffs:
            lines.append(f"{name}{now}: {'; '.join(diffs)}")
        elif key in moved:
            lines.append(f"{name} moved{now}: {_value(kind.whole(entry))}")

    lines += [f"{kind.name} {id} removed: {_value(kind.whole(old[id]))}" for id in old_ids if id not in keys]
    return lines


def _organizer_changes(field: str, before: list[str], after: list[str]) -> str | None:
    added = [name for name in after if name.lower() not in {old.lower() for old in before}]
    removed = [name for name in before if name.lower() not in {new.lower() for new in after}]
    parts = []
    if added:
        parts.append("added " + ", ".join(_value(name) for name in added))
    if removed:
        parts.append("removed " + ", ".join(_value(name) for name in removed))
    return f"{field}: {'; '.join(parts)}" if parts else None


def describe_changes(
    before: RecipeDetail,
    after: RecipeDetail,
    ingredients: IngredientChanges | None = None,
    instructions: InstructionChanges | None = None,
    notes: NoteChanges | None = None,
) -> list[str]:
    """
    Every difference between `before` and `after`, one line each. The changes are the call's, which say how the
    entries of each list line up: an entry's position moves when entries are added, removed or reordered before it.
    """
    lines = [
        f"{field}: {_value(getattr(before, field))} → {_value(getattr(after, field))}"
        for field in SCALAR_FIELDS
        if getattr(before, field) != getattr(after, field)
    ]
    for key in sorted(before.nutrition.keys() | after.nutrition.keys()):
        old_value, new_value = before.nutrition.get(key), after.nutrition.get(key)
        if old_value != new_value:
            lines.append(f"nutrition {key}: {_value(old_value)} → {_value(new_value)}")
    for field in ORGANIZER_FIELDS:
        if line := _organizer_changes(field, getattr(before, field), getattr(after, field)):
            lines.append(line)

    lines += _list_changes(INGREDIENTS, before.ingredients, after.ingredients, ingredients)
    lines += _list_changes(STEPS, before.instructions, after.instructions, instructions)
    lines += _list_changes(NOTES, before.notes, after.notes, notes)
    return lines
