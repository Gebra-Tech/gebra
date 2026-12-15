"""Property tests for the composed diff — the claims the constructed table illustrates.

The load-bearing one is **agreement with the version engine**: for any pair of IRs,
:attr:`WorkflowDiff.bump_class` equals :func:`~gebra.versioning.changed_components`. That is
not true by construction — the diff derives its class from its own categories, and the version
engine derives its from the canonical component slices — so the equality is a real claim about
two independent computations, and it is the one that has to hold: PD-012 makes a V.S.F.E label
a snapshot's file name, so a component the diff failed to report would put a second workflow
content under a label that already names one.

The three per-component bridges are asserted separately from their conjunction, because a
failure in one of them says which delta is incomplete and the conjunction does not.

The regrouping case gets its own generator rather than waiting for two independent draws to
collide: :func:`split_routers` turns any IR into one whose ``edges[]`` array differs and whose
expanded routes do not, which is exactly the shape the ``regrouped`` category exists for.

**The generator's domain is the engine's domain, stated rather than assumed.**
:func:`diff_irs` draws node ids ``unique=True``, which is what IR-SPEC §2.1 requires of a
conforming document (ratified DEC-22). The restriction is load-bearing: a document repeating
a node id has no total canonical node order (§6.2's sort key ties) and would break the
agreement claim. It is not quietly excluded — :func:`duplicated_id_irs` generates exactly that
class and asserts the engine *refuses* it, so the boundary is tested rather than avoided. That
class is what SD-05's pre-review used to falsify the first cut of the agreement claim; it is
recorded in PD-032, ruled non-conforming by DEC-22, and refused at model validation since card
IR-07 — so the generator now has to reach past validation to build one at all.

Everything here is pure data (WA-07): strategies build IR models, and a diff is a function of
two of them.
"""

from __future__ import annotations

import json
from typing import Any

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from gebra.diff import (
    ContractsDelta,
    NodeContractChanged,
    NodeContractRef,
    SlotChange,
    StateDelta,
    StateKeyChanged,
    StateKeyRef,
    WorkflowDiff,
    workflow_diff,
)
from gebra.diff.state import KeyDeclaration, state_diff
from gebra.ir import dump_json, load_json
from gebra.ir.canonical import graph_version
from gebra.ir.models import (
    Annotations,
    Checkpointer,
    ConditionalEdge,
    Edge,
    Node,
    Runtime,
    StateField,
    WorkflowIR,
)
from gebra.versioning import Component, Version, changed_components
from tests.diff.documents_1_2 import documents_1_2, load
from tests.diff.strategies import diff_irs
from tests.versioning.test_classify_properties import node_contracts


@st.composite
def duplicated_id_irs(draw: st.DrawFn) -> WorkflowIR:
    """An IR that declares one node id twice — the class this engine refuses.

    Non-conforming by IR-SPEC §2.1's uniqueness MUST (ratified DEC-22), and no longer
    *loadable*: ``WorkflowIR`` refuses it at validation since card IR-07. It is still
    *constructible*, which is why the engine's own refusal is still load-bearing —
    ``model_copy(update=...)`` skips validation by design, and the model it returns
    canonicalizes, so the document does have a ``graph_version``. What it does not have is a
    total canonical node order, since §6.2's sort key ties on the repeated id — the whole
    defect.
    """
    ir = draw(diff_irs())
    twin = draw(st.sampled_from(ir.nodes))
    return ir.model_copy(
        update={
            "nodes": (
                *ir.nodes,
                Node(id=twin.id, annotations=draw(st.none() | node_contracts())),
            )
        }
    )


def split_routers(ir: WorkflowIR) -> WorkflowIR:
    """``ir`` with every router split into one router per ``path_map`` label.

    IR-SPEC §2.4 label-expands routers before any graph algorithm runs, so this rewrite
    preserves every logical edge exactly while changing the authored ``edges[]`` array — and
    a router with no labels disappears, which changes the array and expands to nothing either
    way. It is the rewrite the ``regrouped`` category exists for: within the ``edges`` member,
    it is the only way ir 1.0 moves ``graph_version`` without moving the expanded routing
    graph. (Elsewhere in the S slice there is one more, and it is not covered but *refused* —
    repeating a node id, which IR-SPEC §2.1's uniqueness MUST forbids and
    :func:`~gebra.diff.topology.resolve_subject` rejects; see
    :func:`test_a_repeated_node_id_is_refused_by_the_whole_engine`.)
    """
    edges: list[Edge] = []
    for edge in ir.edges:
        if isinstance(edge, ConditionalEdge):
            edges.extend(
                ConditionalEdge(
                    kind="conditional",
                    **{"from": edge.from_},
                    codomain=None,
                    condition=edge.condition,
                    path_map={label: target},
                )
                for label, target in edge.path_map.items()
            )
        else:
            edges.append(edge)
    return ir.model_copy(update={"edges": tuple(edges)})


# ── The claim that keeps a label naming one content ──────────────────────────────────────


@given(before=diff_irs(), after=diff_irs())
def test_the_bump_class_is_the_version_engines_answer(
    before: WorkflowIR, after: WorkflowIR
) -> None:
    """Derived from diff categories on one side, from canonical component slices on the
    other, and equal — in both directions, so neither over- nor under-reports."""
    assert workflow_diff(before, after).bump_class == changed_components(before, after)


@given(doubled=duplicated_id_irs(), other=diff_irs())
def test_a_repeated_node_id_is_refused_by_the_whole_engine(
    doubled: WorkflowIR, other: WorkflowIR
) -> None:
    """The boundary of the claim above, tested rather than assumed away.

    A document repeating a node id is non-conforming (IR-SPEC §2.1's MUST, DEC-22) and is
    refused at model validation since card IR-07 — but it is still constructible past
    validation, and it does have a ``graph_version``. Every delta this engine reports is keyed
    by node id, so reporting one
    would collapse the two entries and could leave S and F standing while the digest moved — a
    second workflow content under a label that already names one (PD-012 makes the label a
    file name). The engine refuses instead, from either side and in either order, including
    when both sides are the same document, where the digest short-circuit would otherwise
    answer before the check ran.
    """
    assert graph_version(doubled)  # built past validation, so it still canonicalizes

    for pair in ((doubled, other), (other, doubled), (doubled, doubled)):
        with pytest.raises(ValueError, match="declared twice"):
            workflow_diff(*pair)


@given(before=diff_irs(), after=diff_irs())
def test_each_delta_is_non_empty_exactly_when_its_component_moved(
    before: WorkflowIR, after: WorkflowIR
) -> None:
    """The three bridges the conjunction above is made of, asserted one at a time so a
    failure names the incomplete delta."""
    diff = workflow_diff(before, after)
    moved = changed_components(before, after)

    assert (diff.topology.has_changes or diff.regrouped) == (Component.S in moved)
    assert bool(diff.contracts) == (Component.F in moved)
    assert bool(diff.state) == (Component.E in moved)


@given(ir=diff_irs())
def test_splitting_routers_moves_s_and_nothing_the_graph_can_see(ir: WorkflowIR) -> None:
    """The regrouping case, generated rather than waited for: same routes, different
    ``edges[]``. Either the rewrite was a no-op on the canonical form — in which case the
    diff is empty — or S moved with the expanded-edge delta still empty."""
    split = split_routers(ir)
    diff = workflow_diff(ir, split)

    assert diff.bump_class == changed_components(ir, split)
    assert not diff.topology.edges
    if diff.identical:
        assert not diff.regrouped and diff.bump_class == frozenset()
    else:
        assert diff.regrouped
        assert diff.bump_class == frozenset({Component.S})
        assert not diff.topology.has_changes


@given(before=diff_irs(), after=diff_irs())
def test_regrouped_implies_the_expanded_edges_agree(before: WorkflowIR, after: WorkflowIR) -> None:
    """``regrouped`` is about the authored array only: it never fires beside a reported edge
    change, so the two categories never describe the same difference twice."""
    diff = workflow_diff(before, after)

    if diff.regrouped:
        assert not diff.topology.edges
        assert Component.S in diff.bump_class


# ── Equal content, empty diff ────────────────────────────────────────────────────────────


@given(ir=diff_irs())
def test_a_workflow_never_differs_from_itself(ir: WorkflowIR) -> None:
    diff = workflow_diff(ir, ir)

    assert diff.identical and not diff.has_changes
    assert diff.bump_class == frozenset()
    assert diff.contracts == ContractsDelta() and diff.state == StateDelta()
    assert not diff.regrouped


@given(ir=diff_irs())
def test_a_workflow_never_differs_from_its_serialized_self(ir: WorkflowIR) -> None:
    """Round-tripping through the serialized form is not an edit — the same claim SD-01's
    round-trip goldens make, read at the diff."""
    reloaded = load_json(WorkflowIR, dump_json(ir))

    assert graph_version(reloaded) == graph_version(ir)
    assert not workflow_diff(ir, reloaded).has_changes


@given(before=diff_irs(), after=diff_irs())
def test_anything_changed_is_anything_at_all(before: WorkflowIR, after: WorkflowIR) -> None:
    """S, F and E cover the whole hash scope except ``ir_version`` (IR-SPEC §8 puts format
    migrations in the other regime), so "some counter bumps" and "the digests differ" are one
    fact. Checked rather than assumed: it is the diff-level face of the version engine's
    covering property."""
    diff = workflow_diff(before, after)

    assert diff.has_changes == (not diff.identical)
    assert diff.identical == (graph_version(before) == graph_version(after))


# ── Direction, order, determinism ────────────────────────────────────────────────────────


@given(before=diff_irs(), after=diff_irs())
def test_the_reverse_diff_mirrors(before: WorkflowIR, after: WorkflowIR) -> None:
    """Swapping the sides swaps added with removed and both halves of every change, and
    leaves the bump class alone — a class names domains, not a direction."""
    forward = workflow_diff(before, after)
    reverse = workflow_diff(after, before)

    assert reverse.bump_class == forward.bump_class
    assert reverse.regrouped == forward.regrouped
    assert reverse.before == forward.after and reverse.after == forward.before
    assert reverse.contracts == ContractsDelta.of(
        added=forward.contracts.removed,
        removed=forward.contracts.added,
        changed=[
            NodeContractChanged(
                node=change.node,
                present_before=change.present_after,
                present_after=change.present_before,
                slots=tuple(
                    sorted(
                        (
                            SlotChange(slot=slot.slot, before=slot.after, after=slot.before)
                            for slot in change.slots
                        ),
                        key=SlotChange.sort_key,
                    )
                ),
            )
            for change in forward.contracts.changed
        ],
        runtime=type(forward.contracts.runtime)(
            present_before=forward.contracts.runtime.present_after,
            present_after=forward.contracts.runtime.present_before,
            slots=tuple(
                sorted(
                    (
                        SlotChange(slot=slot.slot, before=slot.after, after=slot.before)
                        for slot in forward.contracts.runtime.slots
                    ),
                    key=SlotChange.sort_key,
                )
            ),
        ),
    )
    assert reverse.state == StateDelta.of(
        added=forward.state.removed,
        removed=forward.state.added,
        changed=[
            StateKeyChanged(key=change.key, before=change.after, after=change.before)
            for change in forward.state.changed
        ],
        present_before=forward.state.present_after,
        present_after=forward.state.present_before,
    )


@given(before=diff_irs(), after=diff_irs())
def test_every_reported_tuple_is_already_sorted(before: WorkflowIR, after: WorkflowIR) -> None:
    """Nothing in the output depends on set or dict iteration order: every tuple comes back
    in the ledger §6 order its own sort key defines."""
    diff = workflow_diff(before, after)

    _assert_sorted(diff.contracts.added, key=NodeContractRef.sort_key)
    _assert_sorted(diff.contracts.removed, key=NodeContractRef.sort_key)
    _assert_sorted(diff.contracts.changed, key=NodeContractChanged.sort_key)
    _assert_sorted(diff.contracts.runtime.slots, key=SlotChange.sort_key)
    for change in diff.contracts.changed:
        _assert_sorted(change.slots, key=SlotChange.sort_key)
    _assert_sorted(diff.state.added, key=StateKeyRef.sort_key)
    _assert_sorted(diff.state.removed, key=StateKeyRef.sort_key)
    _assert_sorted(diff.state.changed, key=StateKeyChanged.sort_key)


def _assert_sorted(values: tuple[Any, ...], *, key: Any) -> None:
    assert list(values) == sorted(values, key=key)


@given(before=diff_irs(), after=diff_irs())
def test_a_reported_change_always_moved(before: WorkflowIR, after: WorkflowIR) -> None:
    """Nothing is reported whose two sides are equal — a delta never pads itself with
    unchanged members it happened to walk past."""
    diff = workflow_diff(before, after)

    for change in diff.contracts.changed:
        assert change.slots or change.present_before != change.present_after
        for slot in change.slots:
            assert slot.before != slot.after
    for slot in diff.contracts.runtime.slots:
        assert slot.before != slot.after
    for key_change in diff.state.changed:
        assert key_change.before != key_change.after
    assert {ref.key for ref in diff.state.added} & {ref.key for ref in diff.state.removed} == set()
    assert set(diff.contracts.added) & set(diff.contracts.removed) == set()


@given(
    before=diff_irs(),
    after=diff_irs(),
    current=st.builds(
        Version, v=st.just(1), s=st.integers(0, 9), f=st.integers(0, 9), e=st.integers(0, 9)
    ),
)
def test_the_bump_moves_exactly_the_named_counters(
    before: WorkflowIR, after: WorkflowIR, current: Version
) -> None:
    """Applying a bump class: V is carried through, each named counter moves by one, nothing
    resets, and an identical pair leaves the label alone."""
    diff = workflow_diff(before, after)
    bumped = diff.bump(current)

    assert bumped.v == current.v
    assert bumped.s == current.s + (Component.S in diff.bump_class)
    assert bumped.f == current.f + (Component.F in diff.bump_class)
    assert bumped.e == current.e + (Component.E in diff.bump_class)
    assert (bumped == current) == (not diff.has_changes)
    assert bumped >= current


# ── The vocabulary the deltas hard-code, held to the live models ─────────────────────────


def test_the_state_facets_are_the_whole_state_field_model() -> None:
    """:class:`~gebra.diff.state.KeyDeclaration` names ``type``/``reducer``/``optional``/
    ``managed`` by hand — the one place in these deltas where a field vocabulary is written
    out rather than read off the canonical view. A field added to ``StateField`` without a
    facet here would be silently dropped from the E delta's reading, so it fails here instead.

    ``managed`` (``ir_version`` 1.2 — DEC-40) was this test's one stated exception until the
    diff's 1.2 card named it (SD-15): the E delta always compared the flag through the
    canonical bytes, and a key whose flag moves is in ``changed`` (asserted below) with the
    facet now named for a reader.
    """
    assert set(StateField.model_fields) == {"type", "reducer", "optional", "managed"}
    assert set(KeyDeclaration.__dataclass_fields__) == set(StateField.model_fields)

    def document(steps: dict[str, Any] | str) -> WorkflowIR:
        return WorkflowIR.model_validate_json(
            json.dumps(
                {
                    "ir_version": "1.2",
                    "entry": "a",
                    "finish": "a",
                    "state": {"remaining_steps": steps},
                    "nodes": [{"id": "a"}],
                    "edges": [],
                }
            )
        )

    delta = state_diff(document("int"), document({"type": "int", "managed": True}))
    assert [change.key for change in delta.changed] == ["remaining_steps"]
    (change,) = delta.changed
    assert change.managed_changed
    assert (change.before.managed, change.after.managed) == (None, True)
    assert not (change.retyped or change.reducer_changed or change.optional_changed)


def test_the_contract_and_runtime_slots_are_read_not_listed() -> None:
    """The complement of the claim above: the contract and runtime deltas name no slot at
    all, so every member of ``Annotations`` and ``Runtime`` classifies without an edit — the
    check is that a slot of each is reported by name, not that a list of them exists."""
    before = WorkflowIR(
        ir_version="1.0",
        entry="a",
        finish="a",
        nodes=(Node(id="a", annotations=Annotations(pure=True)),),
        edges=(),
        runtime=Runtime(checkpointer=Checkpointer(present=True)),
    )
    after = before.model_copy(
        update={
            "nodes": (Node(id="a", annotations=Annotations(pure=False)),),
            "runtime": Runtime(checkpointer=Checkpointer(present=False)),
        }
    )
    diff = workflow_diff(before, after)

    assert [slot.slot for change in diff.contracts.changed for slot in change.slots] == ["pure"]
    assert [slot.slot for slot in diff.contracts.runtime.slots] == ["checkpointer"]
    assert set(Annotations.model_fields) | set(Runtime.model_fields) >= {"pure", "checkpointer"}


@given(before=diff_irs(), after=diff_irs())
def test_the_deferred_marker_rides_every_diff(before: WorkflowIR, after: WorkflowIR) -> None:
    """P-12 is deferred for every pair, identical ones included — the marker is a statement
    about this release, not about the change in front of it."""
    diff: WorkflowDiff = workflow_diff(before, after)

    assert diff.evolution_safety.property_id == "P-12"
    assert diff.evolution_safety.status == "deferred-to-phase-1"


# ── ir 1.2: documents that carry a child (card SD-15) ────────────────────────────────────
#
# DEC-39 §4: "the S/F/E slices descend into ``subgraph`` per level (child topology → S, child
# contracts and ``runtime`` → F, child ``state`` → E)"; DEC-40 §4: ``barriers`` → S, with a
# delta carrier. The snapshot guide's agreement claim — the diff's bump class is the version
# engine's — is held here over generated 1.2 documents too: a ``diff_irs()`` draw for the top
# level, one or two of its nodes mounting a child (one maybe a grandchild), maybe a barrier, a
# codomain and a managed entry (:func:`tests.diff.documents_1_2.documents_1_2`). Both sides
# are at floor 1.2, so no pair here is a format migration; those are
# ``tests/diff/test_format_migration.py``'s.


@settings(max_examples=150)
@given(before=documents_1_2(), after=documents_1_2())
def test_over_1_2_documents_the_bump_class_is_the_version_engines_answer(
    before: WorkflowIR, after: WorkflowIR
) -> None:
    """Derived from deltas on one side, from the per-level canonical slices on the other, and
    equal; and two differing digests always move a counter or the stamp — never the coverage
    defect the recorder and ``gebra diff`` refuse."""
    diff = workflow_diff(before, after)

    assert diff.format_migration is None
    assert diff.bump_class == changed_components(before, after)
    assert diff.identical or diff.has_changes or diff.stamp_only


@settings(max_examples=150)
@given(before=documents_1_2(), after=documents_1_2())
def test_over_1_2_documents_each_delta_is_non_empty_exactly_when_its_component_moved(
    before: WorkflowIR, after: WorkflowIR
) -> None:
    """The three bridges, per carrier: S from the top level's topology, regrouping and
    ``barriers`` or a level's; F from the contracts or a level's; E from Σ or a level's."""
    diff = workflow_diff(before, after)
    moved = changed_components(before, after)
    levels = [level.bump_class for level in diff.levels]

    s_moved = diff.topology.has_changes or diff.regrouped or bool(diff.barriers)
    assert (s_moved or any(Component.S in level for level in levels)) == (Component.S in moved)
    assert (bool(diff.contracts) or any(Component.F in level for level in levels)) == (
        Component.F in moved
    )
    assert (bool(diff.state) or any(Component.E in level for level in levels)) == (
        Component.E in moved
    )


@settings(max_examples=150)
@given(document=documents_1_2(), data=st.data())
def test_a_change_confined_to_one_child_is_classified_at_its_level(
    document: WorkflowIR, data: st.DataObject
) -> None:
    """Two 1.2 documents that differ only inside one child (another draw's child re-homed
    under the same carrier): equal floors, so no migration; the carrier's level is the one
    diffed; the bump class is the version engine's; and nothing is a coverage defect."""
    other = data.draw(documents_1_2())
    raw = json.loads(json.dumps(document.model_dump(mode="json", by_alias=True, exclude_none=True)))
    carriers = [node for node in raw["nodes"] if "subgraph" in node]
    donor = json.loads(json.dumps(other.model_dump(mode="json", by_alias=True, exclude_none=True)))
    donor_carrier = data.draw(st.sampled_from([n for n in donor["nodes"] if "subgraph" in n]))
    target = data.draw(st.sampled_from(carriers))
    target["subgraph"] = json.loads(
        json.dumps(donor_carrier["subgraph"]).replace(
            f'"{donor_carrier["id"]}/', f'"{target["id"]}/'
        )
    )
    try:
        after = load(raw)
    except ValueError:
        # A donor's ids re-homed under another prefix can collide with the top level's or
        # break a wiring MUST; such a draw is not a document, and the claim is about documents.
        return

    diff = workflow_diff(document, after)

    assert diff.format_migration is None
    assert diff.bump_class == changed_components(document, after)
    if not diff.identical:
        assert diff.has_changes
        assert not diff.topology.has_changes
        assert not (diff.contracts or diff.state or diff.barriers or diff.regrouped)
        assert {level.carrier for level in diff.levels} == {target["id"]}
