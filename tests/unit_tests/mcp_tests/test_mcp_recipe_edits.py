from collections.abc import Callable
from dataclasses import dataclass, field, replace
from types import SimpleNamespace
from typing import Any

import pytest
from mcp.server.mcpserver.exceptions import ToolError

from spork.mcp_server.recipe_edits import Headings, apply_changes, check_changes, content_version, result_keys
from spork.mcp_server.tools.recipes import INGREDIENT_HEADINGS, STEP_HEADINGS, _sorted_names
from spork.schema.recipe.recipe_ingredient import RecipeIngredient
from spork.schema.recipe.recipe_step import RecipeStep


@dataclass
class Update:
    id: str
    value: str


@dataclass
class Add:
    value: str
    after: str | None = None
    section: str | None = None


@dataclass
class Changes:
    update: list[Update] = field(default_factory=list)
    add: list[Add] = field(default_factory=list)
    remove: list[str] = field(default_factory=list)
    order: list[str] | None = None


EXISTING = ["a", "b", "c"]


def apply(changes: Changes) -> list[str]:
    result, warnings = apply_changes(
        "step", "s", EXISTING, changes, lambda old, change: f"{old}->{change.value}", lambda add: add.value
    )
    assert warnings == []
    return result


def test_no_changes_keeps_the_list():
    assert apply(Changes()) == ["a", "b", "c"]


def test_update_touches_only_the_named_entry():
    assert apply(Changes(update=[Update("s2", "B")])) == ["a", "b->B", "c"]


def test_remove():
    assert apply(Changes(remove=["s1", "s3"])) == ["b"]


def test_add_at_the_end_start_and_after_an_entry_in_the_order_sent():
    changes = Changes(add=[Add("x"), Add("y", "start"), Add("z", "s1"), Add("w", "s1")])
    assert apply(changes) == ["y", "a", "z", "w", "b", "c", "x"]


def test_reorder_then_add():
    changes = Changes(remove=["s2"], order=["s3", "s1"], add=[Add("x", "s3")])
    assert apply(changes) == ["c", "x", "a"]


@pytest.mark.parametrize(
    ("changes", "message"),
    [
        (Changes(update=[Update("s4", "x")]), "no step with the id 's4'"),
        (Changes(remove=["i1"]), "no step with the id 'i1'"),
        (Changes(add=[Add("x", "s9")]), "no step with the id 's9'"),
        (Changes(update=[Update("s1", "x"), Update("s1", "y")]), "updated more than once"),
        (Changes(update=[Update("s1", "x")], remove=["s1"]), "both updated and removed"),
        (Changes(remove=["s1"], add=[Add("x", "s1")]), "which is removed"),
        (Changes(order=["s1", "s2"]), "leaves out 's3'"),
        (Changes(remove=["s3"], order=["s1", "s2", "s3"]), "lists the removed 's3'"),
        (Changes(order=["s1", "s1", "s2", "s3"]), "repeats 's1'"),
    ],
)
def test_wrong_ids_are_refused_before_anything_changes(changes: Changes, message: str):
    with pytest.raises(ToolError) as error:
        check_changes("step", "s", len(EXISTING), changes)
    assert message in str(error.value)


def test_organizer_names_sort_the_same_whatever_their_load_order():
    names = ["dinner", "Breakfast", "Dinner"]

    orders = {tuple(_sorted_names([SimpleNamespace(name=name) for name in order])) for order in (names, names[::-1])}

    assert orders == {("Breakfast", "Dinner", "dinner")}


def test_version_depends_on_content_only():
    assert content_version({"a": [1, 2], "b": "x"}) == content_version({"b": "x", "a": [1, 2]})
    assert content_version({"a": [1, 2]}) != content_version({"a": [2, 1]})


# ======================================================================================================================
# Section headings


@dataclass(frozen=True)
class Entry:
    value: str
    heading: str | None = None


HEADINGS = Headings[Entry](
    get=lambda entry: entry.heading,
    set=lambda entry, heading: replace(entry, heading=heading),
    only=lambda entry: not entry.value,
)

# 'Sauce' starts at s1 and 'Topping' at s4
SECTIONED = [Entry("butter", "Sauce"), Entry("garlic"), Entry("cream"), Entry("cheese", "Topping"), Entry("basil")]


def apply_sectioned(changes: Changes) -> tuple[list[Entry], list[str]]:
    return apply_changes(
        "step",
        "s",
        SECTIONED,
        changes,
        lambda old, change: replace(old, heading=change.value or None),
        lambda add: Entry(add.value),
        HEADINGS,
    )


def test_removing_the_entry_that_starts_a_section_moves_its_heading_to_the_next():
    result, warnings = apply_sectioned(Changes(remove=["s1"]))

    assert result == [Entry("garlic", "Sauce"), Entry("cream"), Entry("cheese", "Topping"), Entry("basil")]
    assert warnings == []


def test_heading_skips_removed_entries_of_its_section():
    result, warnings = apply_sectioned(Changes(remove=["s1", "s2"]))

    assert result[0] == Entry("cream", "Sauce")
    assert warnings == []


def test_heading_of_a_section_with_nothing_left_is_dropped_with_a_warning():
    result, warnings = apply_sectioned(Changes(remove=["s1", "s2", "s3"]))

    assert result == [Entry("cheese", "Topping"), Entry("basil")]
    assert warnings == [
        "The section 'Sauce' was removed with step s1, since no step of it is left to carry the heading. To keep it, "
        "set its section on the step that should start it."
    ]


def test_heading_is_not_moved_onto_an_entry_with_its_own():
    result, warnings = apply_sectioned(Changes(remove=["s1"], update=[Update("s2", "Base")]))

    assert result[0] == Entry("garlic", "Base")
    assert [entry.heading for entry in result] == ["Base", None, "Topping", None]
    assert len(warnings) == 1
    assert "The section 'Sauce' was removed with step s1" in warnings[0]


def test_removing_an_entry_that_is_only_a_heading_removes_the_heading():
    existing = [Entry("", "Sauce"), Entry("garlic")]

    result, warnings = apply_changes(
        "step", "s", existing, Changes(remove=["s1"]), lambda old, _: old, lambda add: Entry(add.value), HEADINGS
    )

    assert result == [Entry("garlic")]
    assert warnings == []


def test_order_moves_a_heading_with_its_entry_and_warns():
    result, warnings = apply_sectioned(Changes(order=["s2", "s1", "s3", "s4", "s5"]))

    assert [entry.heading for entry in result] == [None, "Sauce", None, "Topping", None]
    assert warnings == [
        "The section 'Sauce' moved with step s1, which starts it. If the section should stay where it was, set it "
        "on the entry that should start it and clear it from this one."
    ]


def test_order_that_keeps_sections_in_place_does_not_warn():
    # Entries move within their sections; each heading still follows the same entries
    _, warnings = apply_sectioned(Changes(order=["s1", "s3", "s2", "s4", "s5"]))

    assert warnings == []


def test_order_does_not_warn_about_headings_the_call_set():
    # 'Cream' is new on s3 and 'Topping' moves from s4 to s5: the call put each heading where it is
    changes = Changes(
        update=[Update("s3", "Cream"), Update("s4", ""), Update("s5", "Topping")], order=["s1", "s3", "s2", "s5", "s4"]
    )
    result, warnings = apply_sectioned(changes)

    assert [entry.heading for entry in result] == ["Sauce", "Cream", None, "Topping", None]
    assert warnings == []


def test_result_keys_line_up_with_the_saved_list():
    changes = Changes(remove=["s2"], order=["s3", "s1"], add=[Add("x", "s3"), Add("y", "start")])

    assert result_keys(["s1", "s2", "s3"], changes) == ["+1", "s3", "+0", "s1"]


def _ingredient(value: str, section: str | None = None) -> RecipeIngredient:
    return RecipeIngredient(note=value, title=section)


def _step(value: str, section: str | None = None) -> RecipeStep:
    return RecipeStep(text=value, title=section or "")


Make = Callable[[str, str | None], Any]

LISTS = pytest.mark.parametrize(
    ("kind", "prefix", "make", "headings"),
    [("ingredient", "i", _ingredient, INGREDIENT_HEADINGS), ("step", "s", _step, STEP_HEADINGS)],
)


@LISTS
def test_entry_added_in_place_of_a_section_start_with_its_section_keeps_one_heading(
    kind: str, prefix: str, make: Make, headings: Headings[Any]
):
    existing = [make("butter"), make("garlic", "Sauce"), make("salt")]
    changes = Changes(remove=[f"{prefix}2"], add=[Add("cream", f"{prefix}1", "Sauce")])

    result, warnings = apply_changes(
        kind, prefix, existing, changes, lambda old, _: old, lambda add: make(add.value, add.section), headings
    )

    assert [headings.get(entry) for entry in result] == [None, "Sauce", None]
    assert warnings == []


@LISTS
def test_entry_added_in_place_of_a_section_start_takes_its_heading(
    kind: str, prefix: str, make: Make, headings: Headings[Any]
):
    existing = [make("butter"), make("garlic", "Sauce"), make("salt")]
    changes = Changes(remove=[f"{prefix}2"], add=[Add("cream", f"{prefix}1")])

    result, warnings = apply_changes(
        kind, prefix, existing, changes, lambda old, _: old, lambda add: make(add.value, add.section), headings
    )

    assert [headings.get(entry) for entry in result] == [None, "Sauce", None]
    assert warnings == []


@LISTS
def test_entry_added_in_place_of_a_section_start_with_another_section_leaves_the_heading_to_the_next(
    kind: str, prefix: str, make: Make, headings: Headings[Any]
):
    existing = [make("butter"), make("garlic", "Sauce"), make("salt")]
    changes = Changes(remove=[f"{prefix}2"], add=[Add("cream", f"{prefix}1", "Other")])

    result, warnings = apply_changes(
        kind, prefix, existing, changes, lambda old, _: old, lambda add: make(add.value, add.section), headings
    )

    assert [headings.get(entry) for entry in result] == [None, "Other", "Sauce"]
    assert warnings == []


@LISTS
def test_entry_added_in_place_of_two_section_starts_takes_only_the_first_heading(
    kind: str, prefix: str, make: Make, headings: Headings[Any]
):
    existing = [make("butter"), make("garlic", "A"), make("cream", "B"), make("salt")]
    changes = Changes(remove=[f"{prefix}2", f"{prefix}3"], add=[Add("pepper", f"{prefix}1")])

    result, warnings = apply_changes(
        kind, prefix, existing, changes, lambda old, _: old, lambda add: make(add.value, add.section), headings
    )

    assert [headings.get(entry) for entry in result] == [None, "A", "B"]
    assert warnings == []
