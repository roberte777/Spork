from dataclasses import dataclass, field

import pytest
from mcp.server.mcpserver.exceptions import ToolError

from spork.mcp_server.recipe_edits import apply_changes, check_changes, content_version


@dataclass
class Update:
    id: str
    value: str


@dataclass
class Add:
    value: str
    after: str | None = None


@dataclass
class Changes:
    update: list[Update] = field(default_factory=list)
    add: list[Add] = field(default_factory=list)
    remove: list[str] = field(default_factory=list)
    order: list[str] | None = None


EXISTING = ["a", "b", "c"]


def apply(changes: Changes) -> list[str]:
    return apply_changes(
        "step", "s", EXISTING, changes, lambda old, change: f"{old}->{change.value}", lambda add: add.value
    )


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


def test_version_depends_on_content_only():
    assert content_version({"a": [1, 2], "b": "x"}) == content_version({"b": "x", "a": [1, 2]})
    assert content_version({"a": [1, 2]}) != content_version({"a": [2, 1]})
