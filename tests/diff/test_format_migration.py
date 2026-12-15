"""Card SD-15 at the diff and the version engine: format migrations and ir 1.2 levels.

IR-SPEC §8 (ratified DEC-39 §3.7, DEC-40 §3.7, DEC-43 §3.1): two documents of one extracted
source whose floors differ — the older's lowest sufficient ``ir_version`` below the newer's — are
a **format-migration pair**, classified by its *residual*: the older document against the newer
one down-projected to the older's floor. An empty residual is a pure format migration (no
V.S.F.E counter moves); a non-empty one is a format migration *and* a workflow change, the
residual classified as any pair is. DEC-39 §4 gives this card the per-level slices: "child
topology → S, child contracts and ``runtime`` → F, child ``state`` → E", so two 1.2 documents
that differ only inside a child are classified — never answered with the coverage-defect
refusal.

The constructed pairs include the two PD-104 §3.2 measured (a 1.0 snapshot of a workflow that
mounts a graph beside its 1.2 re-extraction; two 1.2 documents whose mounted graphs differ by
one node and its edges) and the three PD-115 routed (a managed value, a codomain, a barrier),
each with the outcome this card gives it. The generated migration pairs are here; the generated
1.2 documents that carry a child are held to the version engine's slices where every other
agreement claim lives, ``tests/diff/test_workflow_properties.py``.

Pure data (WA-07): IR models in, diffs out.
"""

from __future__ import annotations

import json
from typing import Any

import pytest
from hypothesis import given, settings

from gebra.diff import LevelDiff, workflow_diff
from gebra.ir import WorkflowIR
from gebra.ir.models import lowest_ir_version
from gebra.versioning import (
    Component,
    FormatMigration,
    Version,
    changed_components,
    format_migration,
    next_version,
)
from tests.diff.documents_1_2 import (
    load,
    migration_pairs,
    mounted,
    restamped_floor,
    same_apart_from_stamp,
)

S, F, E = Component.S, Component.F, Component.E


def _pair_outcome(before: WorkflowIR, after: WorkflowIR) -> tuple[object, frozenset[Component]]:
    diff = workflow_diff(before, after)
    return diff.format_migration, diff.bump_class


# ── PD-104 §3.2's first pair: a 1.0 snapshot of a mounting workflow, its 1.2 re-extraction ──


def test_a_mounted_graphs_re_extraction_is_a_pure_format_migration() -> None:
    """The first pair PD-104 §3.2 measured: before this card the recorder exited 2, the diff
    said no content differs and the freshness check prescribed a re-stamp the loader refuses.
    Now every engine answers one thing: a format migration, 1.0 → 1.2, no counter."""
    newer = mounted()
    older = restamped_floor(newer)
    assert older.ir_version == "1.0"
    assert all(node.subgraph is None for node in older.nodes)

    diff = workflow_diff(older, newer)

    assert diff.format_migration == FormatMigration(from_ir_version="1.0", to_ir_version="1.2")
    assert diff.pure_format_migration
    assert not diff.identical
    assert not diff.has_changes
    assert not diff.stamp_only
    assert diff.bump_class == frozenset()
    assert diff.levels == ()
    assert changed_components(older, newer) == frozenset()
    assert format_migration(older, newer) == diff.format_migration
    assert next_version(Version.parse("1.3.2.0"), older, newer) == Version.parse("1.3.2.0")


def test_the_pair_is_keyed_on_floors_and_is_one_directional() -> None:
    """Swapped, the newer document is the ``before`` side: no migration, and the diff reports
    what it sees — the child level dropped, its topology and contracts and its Σ."""
    newer = mounted()
    older = restamped_floor(newer)

    reverse = workflow_diff(newer, older)

    assert reverse.format_migration is None
    assert format_migration(newer, older) is None
    assert reverse.bump_class == {S, F, E}
    (level,) = reverse.levels
    assert (level.carrier, level.present_before, level.present_after) == ("book", True, False)
    assert set(level.nodes.removed) == {"book/search", "book/confirm"}
    assert changed_components(newer, older) == {S, F, E}


def test_an_over_stamped_older_document_is_still_read_by_its_floor() -> None:
    """The floor, never the stamp (§8): a ``"1.1"``-stamped document carrying nothing of 1.1
    has floor 1.0, and the pair is 1.0 → 1.2."""
    newer = mounted()
    older = restamped_floor(newer).model_copy(update={"ir_version": "1.1"})

    diff = workflow_diff(older, newer)

    assert diff.format_migration == FormatMigration(from_ir_version="1.0", to_ir_version="1.2")
    assert diff.pure_format_migration


def test_the_stamp_only_pair_stays_what_it_was() -> None:
    """Equal floors, different stamps: PD-059 D7b's pair, never a format migration."""
    older = restamped_floor(mounted())
    over = older.model_copy(update={"ir_version": "1.2"})

    diff = workflow_diff(older, over)

    assert diff.format_migration is None
    assert diff.stamp_only
    assert not diff.pure_format_migration


# ── PD-115's three: a managed value, a codomain, a barrier — each alone, then together ───────


@pytest.mark.parametrize(
    "knob", ["managed", "codomain", "barrier", "grandchild", "all"], ids=lambda knob: knob
)
def test_each_part_b_construct_re_extracts_to_a_pure_format_migration(knob: str) -> None:
    """PD-115 measured a managed value recorded as an E move (``+ key remaining_steps: int``),
    a codomain as an S move (``~ routers regrouped``) and a barrier in no slice at all, beside a
    1.0 snapshot of the unchanged source; DEC-40 §3.10 has each pair a format migration."""
    flags: dict[str, Any] = {
        "managed": knob in ("managed", "all"),
        "codomain": knob in ("codomain", "all"),
        "barrier": knob in ("barrier", "all"),
        "grandchild": knob in ("grandchild", "all"),
    }
    newer = mounted(**flags)
    older = restamped_floor(newer)

    diff = workflow_diff(older, newer)

    assert diff.pure_format_migration
    assert diff.bump_class == frozenset()
    assert not diff.regrouped
    assert diff.state.added == ()
    assert changed_components(older, newer) == frozenset()


def test_a_managed_only_state_projects_to_no_state_member() -> None:
    """DEC-43 §3.1's corner: a Σ holding only managed entries is removed with them, so the pair
    against an older document with no ``state`` member is a pure format migration."""
    newer = load(
        {
            "ir_version": "1.2",
            "entry": "agent",
            "finish": "agent",
            "state": {"remaining_steps": {"type": "int", "managed": True}},
            "nodes": [{"id": "agent"}],
            "edges": [],
        }
    )
    older = load(
        {
            "ir_version": "1.0",
            "entry": "agent",
            "finish": "agent",
            "nodes": [{"id": "agent"}],
            "edges": [],
        }
    )

    diff = workflow_diff(older, newer)

    assert diff.pure_format_migration
    assert not diff.state


def test_a_down_projection_that_leaves_no_node_is_refused_by_every_engine() -> None:
    """DEC-43 §3.6, recorded on the card: ``down_project`` refuses a 1.2 document whose every
    node lies beneath a non-root ``assign``/``each`` frame, and every surface that calls it
    answers that refusal — here the diff and the version engine, with the helper's message."""
    newer = load(
        {
            "ir_version": "1.2",
            "entry": "chain/%assign[0]/x",
            "finish": "chain/%assign[0]/x",
            "nodes": [{"id": "chain/%assign[0]/x"}],
            "edges": [],
        }
    )
    older = load(
        {
            "ir_version": "1.0",
            "entry": "chain",
            "finish": "chain",
            "nodes": [{"id": "chain"}],
            "edges": [],
        }
    )
    assert lowest_ir_version(newer) == "1.2"

    with pytest.raises(ValueError, match="removes every node"):
        workflow_diff(older, newer)
    with pytest.raises(ValueError, match="removes every node"):
        changed_components(older, newer)


# ── A migration *and* a real edit: both reported, the edit classified as today ─────────────


@pytest.mark.parametrize(
    ("knobs", "expected"),
    [
        ({"top_edit": True}, {S, F}),
        ({"top_edit": True, "managed": True, "barrier": True, "codomain": True}, {S, F}),
    ],
    ids=["mount-and-a-new-node", "every-construct-and-a-new-node"],
)
def test_a_migration_beside_an_edit_reports_both(
    knobs: dict[str, Any], expected: set[Component]
) -> None:
    """The edit is at a level the older document carried (the top level), so it survives the
    down-projection and is classified as it would be on a 1.0 pair; the migration is named
    beside it."""
    newer = mounted(**knobs)
    older = restamped_floor(mounted())
    edited_1_0 = restamped_floor(newer)

    diff = workflow_diff(older, newer)

    assert diff.format_migration == FormatMigration(from_ir_version="1.0", to_ir_version="1.2")
    assert not diff.pure_format_migration
    assert diff.bump_class == expected
    assert diff.bump_class == workflow_diff(older, edited_1_0).bump_class
    assert diff.topology.nodes.added == ("notify",)
    assert changed_components(older, newer) == expected


def test_an_edit_inside_a_newly_expanded_child_is_part_of_the_migration() -> None:
    """§8's disclosed blind spot: the residual is computed at the older floor's resolution, so a
    node added inside a child the older document carried as one vertex is a format migration,
    never an edit."""
    newer = mounted(child_edit="node")
    older = restamped_floor(mounted())

    diff = workflow_diff(older, newer)

    assert diff.pure_format_migration


# ── PD-104 §3.2's second pair: two 1.2 documents that differ only inside a child ─────────────


@pytest.mark.parametrize(
    ("child_edit", "expected"),
    [
        ("node", {S, F}),
        ("contract", {F}),
        ("state", {E}),
        ("runtime", {F}),
        ("entry", {S}),
        ("barrier", {S, F}),
    ],
)
def test_two_1_2_documents_differing_only_inside_a_child_are_classified(
    child_edit: str, expected: set[Component]
) -> None:
    """Equal floors, so no format-migration pair (DEC-39 §3.7) and outside "never a V.S.F.E
    bump": the S/F/E slices descend into ``subgraph`` per level, and the diff engine reports the
    child's level — never the coverage-defect refusal PD-104 §3.2 measured."""
    before = mounted()
    after = mounted(child_edit=child_edit)

    diff = workflow_diff(before, after)

    assert diff.format_migration is None
    assert diff.has_changes
    assert diff.bump_class == expected
    assert diff.bump_class == changed_components(before, after)
    (level,) = diff.levels
    assert isinstance(level, LevelDiff)
    assert (level.carrier, level.present_before, level.present_after) == ("book", True, True)
    assert level.bump_class == expected
    assert not diff.topology.has_changes  # the top level did not move
    if child_edit == "node":
        assert level.nodes.added == ("book/hold",)
        assert [str(edge.target) for edge in level.edges.added] == ["book/hold"]
    if child_edit == "barrier":
        assert [moved.node for moved in level.barriers] == ["book/confirm"]


def test_an_edit_two_levels_down_is_reported_at_its_level() -> None:
    before = mounted(grandchild=True)
    data = json.loads(json.dumps(before.model_dump(mode="json", by_alias=True, exclude_none=True)))
    data["nodes"][1]["subgraph"]["nodes"][1]["subgraph"]["state"]["amount"] = "float"
    after = load(data)

    diff = workflow_diff(before, after)

    assert diff.bump_class == {E} == changed_components(before, after)
    (level,) = diff.levels
    (inner,) = level.levels
    assert inner.carrier == "book/confirm"
    assert [key.key for key in inner.state.added] == ["amount"]
    assert not level.state


def test_a_barrier_edit_at_the_top_level_moves_s() -> None:
    """DEC-40 §4: ``("nodes", "barriers")`` → S, and the diff carries the member."""
    before = mounted(barrier=True)
    data = json.loads(json.dumps(before.model_dump(mode="json", by_alias=True, exclude_none=True)))
    data["nodes"][3].pop("barriers")
    after = load(data)

    diff = workflow_diff(before, after)

    assert diff.bump_class == {S} == changed_components(before, after)
    (moved,) = diff.barriers
    assert (moved.node, moved.before, moved.after) == ("report", (("audit", "book"),), ())
    assert not diff.topology.has_changes


# ── Generated: the version engine and the diff engine give one answer ────────────────────────


@settings(max_examples=200)
@given(pair=migration_pairs())
def test_a_migration_pair_reports_the_migration_and_classifies_the_edit_as_today(
    pair: tuple[WorkflowIR, WorkflowIR, WorkflowIR],
) -> None:
    """``older → newer`` is a format migration whose residual is ``older → edited``: the diff
    names the migration, reports exactly the deltas a 1.0 pair would, and is pure exactly when
    there was no edit."""
    older, edited, newer = pair

    diff = workflow_diff(older, newer)
    as_today = workflow_diff(older, edited)

    assert diff.format_migration == FormatMigration(from_ir_version="1.0", to_ir_version="1.2")
    assert diff.bump_class == as_today.bump_class
    assert diff.levels == () and diff.barriers == ()
    if as_today.identical:
        # The 1.0 pair short-circuits on one digest and builds no delta; the migration pair's
        # digests differ, so its deltas are built — and every one of them is empty.
        assert not (diff.topology.has_changes or diff.contracts or diff.state or diff.regrouped)
    else:
        assert diff.topology.nodes == as_today.topology.nodes
        assert diff.topology.entry == as_today.topology.entry
        assert diff.topology.finish == as_today.topology.finish
        assert diff.topology.edges == as_today.topology.edges
        assert diff.contracts == as_today.contracts
        assert diff.state == as_today.state
        assert diff.regrouped == as_today.regrouped
    assert changed_components(older, newer) == as_today.bump_class
    assert diff.pure_format_migration == (not as_today.has_changes)
    assert diff.pure_format_migration == same_apart_from_stamp(older, edited)
    assert not diff.stamp_only
