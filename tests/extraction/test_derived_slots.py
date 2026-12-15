"""EX-23 — the three derived ir 1.2 slots, and what DEC-50 rules beside them, on three paths.

DEC-40 rules three facts extraction already read into the core IR from ``ir_version`` 1.2: a
managed value the builder holds as no channel is a Σ entry ``{type: V, managed: true}`` (§3.4);
a ``waiting_edges`` all-of group is carried on its target node's ``barriers`` beside the target's
ordinary in-edges, disclosed ``barrier-read-per-edge``, and ``barrier-flattened`` is never emitted
(§3.3); a router's ``Literal`` return hint whose label set differs from its ``path_map``'s keys is
the edge's ``codomain`` (§3.1). DEC-46 rules a key held both as a channel and as a managed value,
and DEC-50 what the 1.2 emitter writes where those reads meet a shape no earlier text settled —
§3.2–§3.10, each tested here on the builder path, the builder-primary compiled path and an
expanded child level (``derived_slot_sources.source``), asserting the document, the warning under
the construct name DEC-50 gives where it gives one, and ``managed_state_keys``.

**"Byte-identical in hash scope to the development line's extraction before the card."** Where a
ruled outcome writes what 1.0/1.1 output wrote (DEC-50 §3.12), the document's ``graph_version`` is
compared with the one the development line gave the same source before EX-23, measured and kept
in ``derived_slots_dev_line.json`` beside this module.

Nothing here runs a node, a router, a reducer or a manager: every one the sources write records
into ``derived_slot_sources.RAN`` and raises, and the autouse fixture asserts the ledger empty
after every test. The reads' own tripwires are ``test_derived_slots_tripwires.py``.
"""

from __future__ import annotations

import json
from collections.abc import Iterator
from pathlib import Path
from types import MappingProxyType
from typing import Any

import pytest
from langgraph.graph import END, START, StateGraph

from gebra.diff import workflow_diff
from gebra.extraction import ExtractionEnvelope, ExtractionError, extract, to_json
from gebra.extraction.disclosures import ExtractionDisclosureCode
from gebra.extraction.warnings import ExtractionWarning, ExtractionWarningCode
from gebra.ir.canonical import canonical_bytes, graph_version
from gebra.ir.models import (
    ConditionalEdge,
    DynamicEdge,
    StateField,
    Subgraph,
    WorkflowIR,
    down_project,
    lowest_ir_version,
)
from gebra.versioning import Component
from tests.extraction import derived_slot_sources as src

PATHS = src.PATHS

#: The development line's documents before EX-23, by ``(shape, path)`` (module docstring).
_MEASURED = json.loads(
    (Path(__file__).parent / "derived_slots_dev_line.json").read_text(encoding="utf-8")
)
DEV_LINE: dict[tuple[str, str], str] = {
    (key.split(" ")[0], key.split(" ")[1]): digest for key, digest in _MEASURED["digests"].items()
}

#: What the released ``0.2.0`` wrote for each pair source (``src.pair_source``), by name.
RELEASED_0_2_0: dict[str, str] = _MEASURED["released_0_2_0"]["documents"]

#: §8's ruled wording for ``barrier-read-per-edge`` (INTROSPECTION-SPEC §8, DEC-40), verbatim, with
#: its ``<id>`` and ``<groups>`` slots.
RULED_WORDING = (
    "node `{node}` carries a barrier: the builder declares each group of `{groups}` as an all-of "
    "wait into this node, and this document carries each group beside the node's ordinary "
    "in-edges, one per member — it does not say whether the node is wired to wait on a group "
    "alone (a plain edge from a member is the same edge) — and the validators read its in-edges "
    "one by one: a key written by only some members of a group may be reported as never written "
    "on a path into this node (P-04), and whether a group's members are concurrent branches is "
    "P-09's section's; the all-of reading is a later record's."
)


@pytest.fixture(autouse=True)
def _nothing_ran() -> Iterator[None]:
    src.RAN.clear()
    yield
    assert src.RAN == [], src.RAN


def _extract(shape: str, path: str) -> ExtractionEnvelope:
    return extract(src.source(src.SHAPES[shape], path))


def _level(envelope: ExtractionEnvelope, path: str) -> WorkflowIR | Subgraph:
    """The level the source is read at: the document itself, or the child ``sub`` carries."""
    if path != "child":
        return envelope.ir
    (carrier,) = (node for node in envelope.ir.nodes if node.id == "sub")
    assert carrier.subgraph is not None
    return carrier.subgraph


def _id(path: str, name: str) -> str:
    return f"sub/{name}" if path == "child" else name


def _constructs(envelope: ExtractionEnvelope) -> list[str]:
    return [
        warning.detail["construct"]
        for warning in envelope.warnings
        if warning.code is ExtractionWarningCode.UNSUPPORTED_CONSTRUCT
    ]


def _the(envelope: ExtractionEnvelope, construct: str) -> ExtractionWarning:
    (found,) = (
        warning
        for warning in envelope.warnings
        if warning.code is ExtractionWarningCode.UNSUPPORTED_CONSTRUCT
        and warning.detail["construct"] == construct
    )
    return found


def _as_the_development_line(envelope: ExtractionEnvelope, shape: str, path: str) -> None:
    assert graph_version(envelope.ir) == DEV_LINE[(shape, path)], (shape, path)


def _top_level_keys(path: str, *keys: str) -> tuple[str, ...]:
    """``managed_state_keys`` is the top level's list: a child level's keys are in none."""
    return () if path == "child" else keys


def _refused(shape: str, path: str, reason: str) -> None:
    """A boundary refusal: typed at the top level, ``child-refused`` inside a child."""
    if path != "child":
        with pytest.raises(ExtractionError) as refusal:
            _extract(shape, path)
        assert type(refusal.value) is ExtractionError
        assert refusal.value.reason.value == reason
        return
    envelope = _extract(shape, path)
    (record,) = envelope.disclosures
    assert (record.node, record.detail["reason"]) == ("sub", "child-refused")
    assert record.detail["child_reason"] == reason


# ── nodes[].barriers (DEC-40 §3.3) ───────────────────────────────────────────────────────


@pytest.mark.parametrize("path", PATHS)
def test_a_group_rides_its_target_beside_its_edges_and_is_disclosed_once(path: str) -> None:
    """One group per distinct member set of two or more, on its target, in node-id order: the
    permuted duplicate is the same group, the one-member group and the group into END add none, a
    member's plain edge beside its group is one edge, and the target is disclosed once in §8's
    ruled wording — with no ``barrier-flattened`` anywhere, END-targeted and one-member groups
    included."""
    envelope = _extract("barriers", path)
    level = _level(envelope, path)
    a, b, c, d = (_id(path, name) for name in "abcd")

    assert envelope.ir.ir_version == "1.2"
    assert {node.id: node.barriers for node in level.nodes if node.barriers} == {c: ((a, b),)}
    normal = sorted((edge.from_, edge.to) for edge in level.edges if edge.kind == "normal")
    assert normal == [(a, c), (a, d), (b, c)]
    assert set(level.finish) == {c, d}
    assert envelope.warnings_of(ExtractionWarningCode.BARRIER_FLATTENED) == ()
    (record,) = envelope.disclosures_of(ExtractionDisclosureCode.BARRIER_READ_PER_EDGE)
    assert record.node == c
    assert record.message == RULED_WORDING.format(node=c, groups=json.dumps([[a, b]]))
    assert record.detail["groups"] == ((a, b),)
    assert "level" not in record.detail
    assert envelope.extracted_from.managed_state_keys == ()


@pytest.mark.parametrize("path", PATHS)
def test_members_and_groups_are_in_canonical_order_whatever_the_declaration(path: str) -> None:
    """IR-SPEC §6.2 (the card's ruled ordering): a group's members as an identifier set, the
    groups by their own canonical serializations — a group extending another sorts before it —
    and the disclosures in node-id order; the model order is the canonical one, so the document
    reloads to the same model."""
    envelope = _extract("barrier-order", path)
    level = _level(envelope, path)
    a, b, s, t, z = (_id(path, name) for name in "abstz")

    assert {node.id: node.barriers for node in level.nodes if node.barriers} == {
        s: ((b, z),),
        t: ((a, b, z), (a, b), (b, z)),
    }
    assert [record.node for record in envelope.disclosures] == [s, t]
    reloaded = WorkflowIR.model_validate_json(canonical_bytes(envelope.ir))
    assert reloaded == envelope.ir


@pytest.mark.parametrize("path", PATHS)
def test_end_targeted_and_one_member_groups_add_nothing_and_warn_nowhere(path: str) -> None:
    """DEC-40 §4: "END-targeted and one-member groups contributing no group and **no warning**
    (both warn today)" — the document the development line wrote, with no ``barrier-flattened``."""
    envelope = _extract("end-and-one-member-groups", path)

    assert all(node.barriers is None for node in _level(envelope, path).nodes)
    assert envelope.disclosures == ()
    assert envelope.warnings_of(ExtractionWarningCode.BARRIER_FLATTENED) == ()
    assert _constructs(envelope) == []
    _as_the_development_line(envelope, "end-and-one-member-groups", path)


@pytest.mark.parametrize("path", PATHS)
def test_an_empty_group_into_end_is_nothing_and_into_a_node_is_warned(path: str) -> None:
    """DEC-50 §3.8: ``add_edge([], END)`` contributes no ``finish`` member, carries no group and
    is warned nowhere; ``add_edge([], "c")`` compiles a channel available at birth with no
    carrier — one ``unsupported-construct`` naming the node. Neither moves the document."""
    into_end = _extract("empty-group-into-end", path)
    assert _constructs(into_end) == []
    assert into_end.warnings_of(ExtractionWarningCode.BARRIER_FLATTENED) == ()
    _as_the_development_line(into_end, "empty-group-into-end", path)

    into_a_node = _extract("empty-group-into-a-node", path)
    record = _the(into_a_node, "waiting-edge-group-empty")
    assert (record.node, record.detail["location"]) == (_id(path, "c"), {"node": _id(path, "c")})
    assert record.detail["ir_partial"] is True
    assert into_a_node.disclosures == ()
    _as_the_development_line(into_a_node, "empty-group-into-a-node", path)


@pytest.mark.parametrize(
    ("shape", "unplaced"),
    [("group-member-names-no-node", "ghost"), ("group-target-names-no-node", "ghost")],
)
@pytest.mark.parametrize("path", PATHS)
def test_a_planted_group_naming_no_node_is_its_edges_and_a_warning(
    shape: str, unplaced: str, path: str
) -> None:
    """DEC-50 §3.6: a group placed by hand whose member or target names no node is written as its
    edges, a dangling endpoint among them, with no group and no disclosure, and one
    ``waiting-edge-group-names-no-node`` naming it by its ids — the development line's document."""
    envelope = _extract(shape, path)
    record = _the(envelope, "waiting-edge-group-names-no-node")

    assert all(node.barriers is None for node in _level(envelope, path).nodes)
    assert envelope.disclosures == ()
    assert _id(path, unplaced) in record.message
    group = record.detail["location"]["group"]
    assert _id(path, unplaced) in (*group["members"], group["target"])
    assert "level" not in record.detail
    _as_the_development_line(envelope, shape, path)


@pytest.mark.parametrize("path", PATHS)
def test_an_empty_group_into_a_target_naming_no_node_is_one_warning(path: str) -> None:
    """DEC-50 §3.6 and §3.8 meet: an empty group placed by hand into a target that names no node
    draws ``waiting-edge-group-names-no-node`` alone — §3.8's empty-group warning is for a group
    into a node — and no edge, group or disclosure: the development line's document."""
    envelope = _extract("empty-group-into-no-node", path)

    record = _the(envelope, "waiting-edge-group-names-no-node")
    assert _constructs(envelope) == ["waiting-edge-group-names-no-node"]
    assert record.detail["location"] == {"group": {"members": (), "target": _id(path, "ghost")}}
    assert all(node.barriers is None for node in _level(envelope, path).nodes)
    assert envelope.disclosures == ()
    _as_the_development_line(envelope, "empty-group-into-no-node", path)


@pytest.mark.parametrize("path", PATHS)
def test_an_end_targeted_group_naming_no_node_keeps_the_end_rule(path: str) -> None:
    """DEC-50 §3.6: a group into END keeps the END rule — its members are ``finish`` members, a
    planted ``ghost`` among them, and nothing is warned, as a planted plain ``(ghost, END)`` is."""
    envelope = _extract("end-group-member-names-no-node", path)

    assert _id(path, "ghost") in _level(envelope, path).finish
    assert _constructs(envelope) == []
    _as_the_development_line(envelope, "end-group-member-names-no-node", path)


@pytest.mark.parametrize(
    ("shape", "reason"),
    [
        ("group-start-member", "unrepresentable-node-id"),
        ("group-end-member", "unrepresentable-node-id"),
        ("group-start-target", "unrepresentable-node-id"),
        ("group-int-member", "unrepresentable-node-id"),
        ("group-int-target", "unrepresentable-node-id"),
        ("group-no-utf8-member", "unrepresentable-node-id"),
        ("group-frozenset-members", "construct-not-carried"),
        ("group-list", "construct-not-carried"),
    ],
)
@pytest.mark.parametrize("path", PATHS)
def test_a_name_with_no_id_or_a_holder_that_is_no_tuple_refuses_the_object(
    shape: str, reason: str, path: str
) -> None:
    """DEC-50 §3.6: a member or target with no representable id — ``START`` or ``END`` as a
    member, ``START`` as a target, a name that is no ``str``, a lone surrogate — and a group or a
    member holder that is no ``tuple`` refuse the object at the boundary, typed; inside an
    expanded child, the child is disclosed ``child-refused``. A name that is no ``str`` raised an
    untyped ``TypeError`` on the development line, and a ``frozenset`` member holder or a ``list``
    group extracted there (DEC-50 §3.12's named exception)."""
    _refused(shape, path, reason)


@pytest.mark.parametrize("shape", ["group-of-one-item", "group-of-three-items"])
@pytest.mark.parametrize("path", PATHS)
def test_a_group_of_another_length_raises_the_untyped_value_error_as_found(
    shape: str, path: str
) -> None:
    """Pinned as found, not ruled (DEC-50 §3.11; PD-114): a ``waiting_edges`` member that is a
    ``tuple`` of a length other than two raises the untyped ``ValueError`` every release raises
    — from the items the unbound ``tuple.__iter__`` yields, the group never unpacked or measured
    by ``len`` — on every path, a child's included (no shape a frozen sentence rules)."""
    with pytest.raises(ValueError, match="values to unpack") as raised:
        _extract(shape, path)
    assert type(raised.value) is ValueError


def test_a_deferred_target_is_a_group_like_any_other() -> None:
    """INTROSPECTION-SPEC §3: a group whose target was added with ``defer=True`` is a group like
    any other — the flag is not consulted, and ``barriers`` carries no ``defer`` fact."""
    builder: StateGraph[Any] = StateGraph(src.ParentState)
    builder.add_node("a", src.node)
    builder.add_node("b", src.node)
    builder.add_node("c", src.node, defer=True)
    builder.add_edge(START, "a")
    builder.add_edge(START, "b")
    builder.add_edge(["a", "b"], "c")
    builder.add_edge("c", END)

    envelope = extract(builder)

    assert {node.id: node.barriers for node in envelope.ir.nodes if node.barriers} == {
        "c": (("a", "b"),)
    }


def test_the_compiled_only_path_carries_no_group_and_no_codomain() -> None:
    """INTROSPECTION-SPEC §3 and §6: with no builder to read, the compiled-only path recovers no
    group and no codomain — the drawing carries neither — and writes no Σ: nothing is guessed."""
    for shape in ("barriers", "codomain-distinct", "prebuilt-agent-steps"):
        compiled: Any = src.SHAPES[shape].build().compile()
        del vars(compiled)["builder"]

        envelope = extract(compiled)

        assert all(node.barriers is None for node in envelope.ir.nodes)
        assert all(
            not isinstance(edge, ConditionalEdge) or edge.codomain is None
            for edge in envelope.ir.edges
        )
        assert envelope.ir.state is None
        assert envelope.disclosures_of(ExtractionDisclosureCode.BARRIER_READ_PER_EDGE) == ()


# ── the codomain (DEC-40 §3.1; DEC-50 §3.5, §3.11) ───────────────────────────────────────


@pytest.mark.parametrize(
    ("form", "hint", "labels", "codomain"),
    src.CODOMAIN_HINTS,
    ids=[row[0] for row in src.CODOMAIN_HINTS],
)
@pytest.mark.parametrize("path", PATHS)
def test_a_hints_label_set_is_the_codomain_where_it_differs(
    form: str, hint: object, labels: tuple[str, ...], codomain: tuple[str, ...] | None, path: str
) -> None:
    """§6's walk by exact alias type over each admitted position — a top-level ``Literal``, the
    ``Literal`` members of a union (``typing``'s and ``|``'s), an ``Annotated`` wrapper, an enum
    member spelled by its stored value — NFC on both sides (EX-27's, pinned here): the set where it
    differs from the ``path_map``'s keys, in identifier-set order; nothing where it agrees or where
    the hint is no ``Literal`` hint (a plain ``str``, a ``Literal`` nested deeper); never merged
    into the ``path_map``, never warned, and never a ``router_codomains`` record (DEC-50 §3.11)."""
    path_map = {label: target for label, target in zip(labels, ("a", "b"), strict=True)}
    envelope = extract(src.source(src.Shape(src.routed(hint, path_map)), path))
    (edge,) = (edge for edge in _level(envelope, path).edges if isinstance(edge, ConditionalEdge))

    assert edge.codomain == codomain
    assert set(edge.path_map) == set(labels)
    assert envelope.ir.ir_version == ("1.2" if codomain is not None or path == "child" else "1.0")
    assert _constructs(envelope) == []
    assert envelope.extracted_from.router_codomains == ()


@pytest.mark.parametrize(
    ("form", "shape"),
    [
        ("int-member", "member-int"),
        ("lone-surrogate-member", "member-no-utf8"),
        ("mixed-union", "member-mixed-union"),
    ],
)
@pytest.mark.parametrize("path", PATHS)
def test_a_hint_that_declares_no_codomain_is_warned_and_carries_none(
    form: str, shape: str, path: str
) -> None:
    """DEC-40 §3.1's all-or-nothing rule — a member the dispatch cannot spell (an ``int``; a
    member whose spelling holds a lone surrogate, DEC-50 §3.5) or a union mixing a ``Literal``
    with another member declares no codomain, never a partial set: one ``unsupported-construct``
    naming the router, and no ``router_codomains`` record (DEC-50 §3.11, where the development
    line recorded a partial or a raw set on the builder path). The document is the development
    line's."""
    envelope = _extract(shape, path)
    (edge,) = (edge for edge in _level(envelope, path).edges if isinstance(edge, ConditionalEdge))
    record = _the(envelope, "router-codomain-unspellable")

    assert edge.codomain is None
    assert record.node == _id(path, "s")
    assert record.detail["location"] == {"branch": "route", "source": _id(path, "s")}
    assert record.detail["ir_partial"] is True
    assert envelope.extracted_from.router_codomains == ()
    assert to_json(envelope).encode("utf-8")
    _as_the_development_line(envelope, shape, path)


@pytest.mark.parametrize("path", PATHS)
def test_beside_an_empty_path_map_the_codomain_rule_does_not_run(path: str) -> None:
    """DEC-50 §3.11 (DEC-45 §3.1): beside an empty ``path_map`` the edge is ``dynamic`` and has no
    ``codomain``, so no warning of the codomain rule is written — even for a member with no UTF-8
    form; the development line's document."""
    envelope = _extract("member-no-utf8-empty-path-map", path)

    (edge,) = (edge for edge in _level(envelope, path).edges if isinstance(edge, DynamicEdge))
    assert edge.condition == "route"
    assert "router-codomain-unspellable" not in _constructs(envelope)
    assert _constructs(envelope) == ["router-without-declared-targets"]
    _as_the_development_line(envelope, "member-no-utf8-empty-path-map", path)


@pytest.mark.parametrize("shape", ["label-no-utf8-router", "label-no-utf8-destinations"])
@pytest.mark.parametrize("path", PATHS)
def test_a_carried_label_with_no_utf8_form_refuses_the_object(shape: str, path: str) -> None:
    """DEC-50 §3.5: a ``path_map`` label the document carries — a ``conditional`` edge's key, a
    ``.branches`` router's or a ``destinations=`` declaration's — whose NFC form holds a lone
    surrogate has no carrier: refused at the boundary (inside a child, ``child-refused``), where the
    development line wrote a document with no ``graph_version``."""
    _refused(shape, path, "construct-not-carried")


@pytest.mark.parametrize(
    ("shape", "control"),
    [("label-no-utf8-entry", "label-entry-control"), ("label-no-utf8-send", "label-send-control")],
)
@pytest.mark.parametrize("path", PATHS)
def test_a_label_no_member_carries_is_not_refused_for_it(
    shape: str, control: str, path: str
) -> None:
    """DEC-50 §3.5: the rule reads where the document carries the key — a conditional entry's
    label (``entry`` takes the targets) and a ``send``-classified declaration's (the template
    carries the target) are not refused for it: each document is the development line's, and its
    control's."""
    envelope = _extract(shape, path)

    _as_the_development_line(envelope, shape, path)
    assert graph_version(envelope.ir) == DEV_LINE[(control, path)]


@pytest.mark.parametrize(
    ("shape", "kinds", "constructs"),
    [
        ("annotated-send-metadata", ["send", "send"], []),
        ("annotated-send-alias-metadata", ["send", "send"], []),
        ("annotated-string-metadata-send", ["conditional"], ["router-hint-unevaluable"]),
        ("annotated-string-metadata-literal", ["conditional"], ["router-hint-unevaluable"]),
        ("annotated-callable-send-metadata", ["send", "send"], []),
        ("annotated-abc-callable-send-metadata", ["send", "send"], []),
        ("annotated-callable-parameter-send-metadata", ["conditional"], []),
        (
            "annotated-callable-string-metadata-literal",
            ["conditional"],
            ["router-hint-unevaluable"],
        ),
    ],
)
@pytest.mark.parametrize("path", PATHS)
def test_annotated_metadata_still_counts_in_the_classification(
    shape: str, kinds: list[str], constructs: list[str], path: str
) -> None:
    """§6's classification walk still reads ``Annotated`` metadata, on its type alone (DEC-40 §4
    tripwire (vi) bars its hooks, nothing else): ``Send`` as metadata — bare, in ``list[...]`` or
    as a ``Callable[...]``'s return type, typing's alias or ``collections.abc``'s — licenses
    ``send``, and in a ``Callable[...]``'s parameter list, which ``get_args`` hands back as one
    list, it does not; a string as metadata, or a forward reference as a ``Callable[...]``'s
    return type there, asks for the evaluation, which a parameter annotation naming nothing
    degrades — ``conditional``, one ``router-hint-unevaluable``, an agreeing ``Literal`` hint
    unread. Each document, and each warning, is the development line's."""
    envelope = _extract(shape, path)

    routed = [edge for edge in _level(envelope, path).edges if edge.from_ == _id(path, "s")]
    assert [edge.kind for edge in routed] == kinds
    assert _constructs(envelope) == constructs
    _as_the_development_line(envelope, shape, path)


# ── managed values (DEC-40 §3.4) ─────────────────────────────────────────────────────────


@pytest.mark.parametrize("path", PATHS)
def test_managed_values_are_marked_state_entries_of_their_own_level(path: str) -> None:
    """``{type: V, managed: true}``, ``V`` the manager's value parameter — ``int`` for
    ``RemainingSteps``, ``bool`` for ``IsLastStep``, ``int`` for a user ``ManagedValue[int]`` —
    never ``optional`` (though a single-schema builder lists every key as a graph input) and never
    ``reducer``; the document stamped 1.2; the top level's keys still listed in
    ``managed_state_keys``, a child level's in no list."""
    envelope = _extract("stock-and-user-managers", path)
    state = _level(envelope, path).state

    assert state is not None
    assert state["remaining_steps"] == StateField(type="int", managed=True)
    assert state["is_last_step"] == StateField(type="bool", managed=True)
    assert state["budget"] == StateField(type="int", managed=True)
    assert state["x"] == StateField(type="int", optional=True)
    assert envelope.ir.ir_version == "1.2"
    assert envelope.extracted_from.managed_state_keys == _top_level_keys(
        path, "remaining_steps", "is_last_step", "budget"
    )
    assert _constructs(envelope) == []


@pytest.mark.parametrize("path", PATHS)
def test_the_prebuilt_agents_key_is_a_managed_entry_and_a_plain_channel_of_its_name_is_not(
    path: str,
) -> None:
    """DEC-40 §4's fixture on the prebuilt agent's shape — every ``create_react_agent`` graph's
    ``remaining_steps: NotRequired[RemainingSteps]`` — and its negative vector: the flag is read
    from the manager type, never from the key's name, so a plain ``remaining_steps`` channel is a
    plain entry, its document the development line's."""
    managed = _level(_extract("prebuilt-agent-steps", path), path).state
    plain = _extract("plain-steps-channel", path)

    assert managed is not None
    assert managed["remaining_steps"] == StateField(type="int", managed=True)
    plain_state = _level(plain, path).state
    assert plain_state is not None
    assert plain_state["remaining_steps"] == StateField(type="int", optional=True)
    _as_the_development_line(plain, "plain-steps-channel", path)


@pytest.mark.parametrize("path", PATHS)
def test_a_subclass_of_a_user_manager_takes_its_bases_value_parameter(path: str) -> None:
    """INTROSPECTION-SPEC §3: the first class on the MRO whose own namespace names
    ``ManagedValue[V]`` wins — ``int`` for a subclass of a ``ManagedValue[int]`` manager."""
    state = _level(_extract("managed-subclass", path), path).state

    assert state is not None and state["m"] == StateField(type="int", managed=True)


@pytest.mark.parametrize(
    "shape", ["bare-manager", "value-parameter-no-utf8", "value-parameter-member-no-utf8"]
)
@pytest.mark.parametrize("path", PATHS)
def test_a_managed_key_with_no_spellable_value_parameter_is_omitted_and_warned(
    shape: str, path: str
) -> None:
    """DEC-40 §3.4's ruled posture: a bare ``ManagedValue`` subclass names no ``V``, and a ``V``
    whose rendering holds a lone surrogate — in a class's qualified name, or in a member of a
    parameterized ``V`` (DEC-50 §3.4) — is no spelling: the entry is omitted with
    ``state-type-unrepresentable``, the key absent from Σ as in 1.0/1.1 output — the development
    line's document."""
    envelope = _extract(shape, path)
    record = _the(envelope, "state-type-unrepresentable")

    assert "m" not in (_level(envelope, path).state or {})
    assert record.detail["location"] == {"state_key": "m"}
    assert record.detail.get("level") == ("sub" if path == "child" else None)
    assert envelope.extracted_from.managed_state_keys == _top_level_keys(path, "m")
    _as_the_development_line(envelope, shape, path)


@pytest.mark.parametrize("path", PATHS)
def test_an_empty_state_is_no_state_member(path: str) -> None:
    """DEC-43 §3.3's MUST: an empty Σ is written as no ``state`` member — a schema with no key, at
    every release; and a schema whose only key is managed by a manager with no spellable value
    parameter, a Σ the 1.2 reading's omission leaves empty (the card's box)."""
    for shape in ("keyless", "bare-only"):
        envelope = _extract(shape, path)

        assert _level(envelope, path).state is None
        document = json.loads(canonical_bytes(envelope.ir))
        level = (
            document
            if path != "child"
            else next(node["subgraph"] for node in document["nodes"] if node["id"] == "sub")
        )
        assert "state" not in level
        _as_the_development_line(envelope, shape, path)


# ── DEC-50 §3.2, §3.3, §3.9 — the managed keys that get no entry ─────────────────────────


@pytest.mark.parametrize("shape", ["collision-one-manager", "collision-two-managers"])
@pytest.mark.parametrize("path", PATHS)
def test_two_managed_keys_of_one_nfc_form_get_no_entry_and_one_warning(
    shape: str, path: str
) -> None:
    """DEC-50 §3.2: two raw keys of ``builder.managed`` that normalize to one identifier, none held
    as a channel — of one manager, or of two with two value parameters — get no managed entry, no
    manager read, and one ``state-managed-key-collision`` naming the identifier and its spellings
    from their exact copies; each spelling stays in ``managed_state_keys`` at the top level, and a
    child level records them in the warning alone, which carries its level."""
    envelope = _extract(shape, path)
    record = _the(envelope, "state-managed-key-collision")

    assert src.NFC_E not in (_level(envelope, path).state or {})
    assert record.detail["location"] == {"state_key": src.NFC_E}
    assert record.detail["spellings"] == (ascii(src.NFC_E), ascii(src.NFD_E))
    assert record.detail["ir_partial"] is True
    assert record.detail.get("level") == ("sub" if path == "child" else None)
    assert envelope.extracted_from.managed_state_keys == _top_level_keys(path, src.NFC_E, src.NFD_E)
    _as_the_development_line(envelope, shape, path)


@pytest.mark.parametrize("path", PATHS)
def test_two_managed_spellings_with_no_utf8_form_draw_one_warning(path: str) -> None:
    """DEC-50 §3.2's last sentence: where the shared identifier has no UTF-8 form it is §3.3's as
    well, and one warning is written for it — here ``state-key-unserializable``, which names both
    spellings and encodes."""
    envelope = _extract("collision-no-utf8", path)

    assert _constructs(envelope) == ["state-key-unserializable"]
    record = _the(envelope, "state-key-unserializable")
    assert len(record.detail["spellings"]) == 2
    assert to_json(record).encode("utf-8")
    _as_the_development_line(envelope, "collision-no-utf8", path)


@pytest.mark.parametrize("path", PATHS)
def test_a_managed_key_with_no_utf8_form_gets_no_entry_and_a_warning(path: str) -> None:
    """DEC-50 §3.3: a managed key whose NFC form holds a lone surrogate gets no entry, its manager
    unread, and one ``state-key-unserializable`` rendered from its exact copy — a record that
    encodes; at the top level the spelling stays in ``managed_state_keys`` (how the envelope then
    carries it is not ruled, §3.14)."""
    envelope = _extract("managed-no-utf8", path)
    record = _the(envelope, "state-key-unserializable")

    assert all("\ud800" not in key for key in _level(envelope, path).state or {})
    assert record.detail["location"] == {"state_key": ascii(src.SURROGATE_KEY)}
    assert to_json(record).encode("utf-8")
    assert envelope.extracted_from.managed_state_keys == _top_level_keys(path, src.SURROGATE_KEY)
    _as_the_development_line(envelope, "managed-no-utf8", path)


@pytest.mark.parametrize("path", PATHS)
def test_a_managed_key_that_is_no_str_gets_no_entry_and_names_its_type(path: str) -> None:
    """DEC-50 §3.9: a key of ``builder.managed`` that is no ``str`` — a functional ``TypedDict``
    puts an ``int`` there with no edit of the builder — has no Σ entry, is in no provenance list,
    and is named by its type's name in one ``state-key-not-a-string``; silently passed over on
    the development line, whose document this is."""
    envelope = _extract("managed-int-key", path)
    record = _the(envelope, "state-key-not-a-string")

    assert record.detail["location"] == {"mapping": "builder.managed", "key_type": "builtins:int"}
    assert envelope.extracted_from.managed_state_keys == ()
    _as_the_development_line(envelope, "managed-int-key", path)


# ── DEC-46: a key held both as a channel and as a managed value ──────────────────────────

#: DEC-46's instances: one raw key both ways (a builder ``compile()`` refuses — the builder path),
#: a declaration added after ``compile()``, and two raw keys of one NFC form (every path).
HELD_BOTH_WAYS = {
    shape: (src.SHAPES[shape].paths, spellings)
    for shape, spellings in {
        "held-node-schema-managed-in-state": (("k",), ("k",)),
        "held-node-schema-plain-in-state": (("k",), ("k",)),
        "held-annotation-managed-in-state": (("k",), ("k",)),
        "held-annotation-plain-in-state": (("k",), ("k",)),
        "held-two-nodes-managed-first": (("k",), ("k",)),
        "held-two-nodes-plain-first": (("k",), ("k",)),
        "held-graph-input-schema": (("k",), ("k",)),
        "held-graph-output-schema": (("k",), ("k",)),
        "held-bare": (("k",), ("k",)),
        "held-reducer": (("k",), ("k",)),
        "late-plain": (("k",), ("k",)),
        "late-managed": (("k",), ("k",)),
        "late-bare": (("k",), ("k",)),
        "late-reducer": (("k",), ("k",)),
        "two-keys-across-managed-nfd": ((src.NFC_E,), (src.NFD_E,)),
        "two-keys-across-managed-nfc": ((src.NFD_E,), (src.NFC_E,)),
        "two-keys-one-schema": ((src.NFC_E,), (src.NFD_E,)),
        "two-keys-one-schema-managed-first": ((src.NFC_E,), (src.NFD_E,)),
    }.items()
}


@pytest.mark.parametrize(
    ("shape", "path"),
    [(shape, path) for shape, (paths, _) in HELD_BOTH_WAYS.items() for path in paths],
)
def test_a_key_held_both_ways_is_its_channels_plain_entry_warned(shape: str, path: str) -> None:
    """DEC-46 §3.2: the key is written as the plain Σ entry its channel gives it — the
    development line's document, byte for byte — never a managed entry, with one
    ``state-key-managed-and-channel`` naming it and its spellings in either mapping from their
    exact copies; at the top level the managed spelling stays in ``managed_state_keys``, and at a
    child level the warning, which carries ``level`` (DEC-48 §3.3), records it alone. A bare
    manager's key draws no ``state-type-unrepresentable`` (DEC-46 §3.4)."""
    _, (channel, managed) = HELD_BOTH_WAYS[shape]
    envelope = _extract(shape, path)
    record = _the(envelope, "state-key-managed-and-channel")

    assert record.detail["spellings"] == {
        "channel": tuple(ascii(text) for text in channel),
        "managed": tuple(ascii(text) for text in managed),
    }
    assert record.detail["ir_partial"] is True
    assert record.detail.get("level") == ("sub" if path == "child" else None)
    assert "state-type-unrepresentable" not in _constructs(envelope)
    state = _level(envelope, path).state or {}
    assert all(
        not isinstance(value, StateField) or value.managed is None for value in state.values()
    )
    assert envelope.extracted_from.managed_state_keys == _top_level_keys(path, *managed)
    _as_the_development_line(envelope, shape, path)


def test_a_key_held_both_ways_with_no_utf8_form_has_no_entry_and_a_warning_that_encodes() -> None:
    """DEC-46 §3.2 with a key whose NFC form holds a lone surrogate: the channel reading writes no
    entry for it (dropped and warned, as every release drops it), so the key has none — and the
    shape's warning still encodes, its spellings rendered from their exact copies (the second half
    asked at PD-088 §14's adversarial read, stated by no DEC sentence)."""
    envelope = _extract("held-no-utf8", "builder")
    record = _the(envelope, "state-key-managed-and-channel")

    assert all("\ud800" not in key for key in envelope.ir.state or {})
    assert to_json(record).encode("utf-8")
    assert record.detail["location"] == {"state_key": ascii(src.SURROGATE_KEY)}
    _as_the_development_line(envelope, "held-no-utf8", "builder")


def _not_compared(builder: StateGraph[Any], *, managed: object, channels: object | None) -> None:
    vars(builder)["managed"] = managed
    if channels is not None:
        vars(builder)["channels"] = channels


@pytest.mark.parametrize("case", ["managed-is-no-dict", "channels-are-no-dict"])
@pytest.mark.parametrize("path", PATHS)
def test_a_level_whose_mappings_are_not_dicts_writes_no_managed_entry(case: str, path: str) -> None:
    """DEC-46 §3.3: where ``builder.managed`` is not a ``dict`` instance, or is a ``dict`` holding a
    member while ``builder.channels`` is not one, the comparison is not made and no managed entry
    is written for that level — its Σ the channel reading's — with one
    ``state-managed-not-compared``, carrying ``level`` at a child (DEC-48 §3.3)."""

    def plant(builder: StateGraph[Any]) -> None:
        managed = dict(builder.managed)
        channels = dict(builder.channels)
        if case == "managed-is-no-dict":
            _not_compared(builder, managed=MappingProxyType(managed), channels=None)
        else:
            _not_compared(builder, managed=managed, channels=MappingProxyType(channels))

    shape = src.Shape(src.SHAPES["stock-and-user-managers"].build, plant)
    envelope = extract(src.source(shape, path))
    record = _the(envelope, "state-managed-not-compared")

    state = _level(envelope, path).state or {}
    assert all(
        not isinstance(value, StateField) or value.managed is None for value in state.values()
    )
    assert record.detail["ir_partial"] is True
    assert record.detail.get("level") == ("sub" if path == "child" else None)


# ── DEC-50 §3.10: a branch name with no UTF-8 form ───────────────────────────────────────


@pytest.mark.parametrize(
    "shape", ["branch-no-utf8", "branch-no-utf8-targetless", "branch-no-utf8-send"]
)
@pytest.mark.parametrize("path", PATHS)
def test_a_branch_name_with_no_utf8_form_refuses_the_object_where_condition_is_written(
    shape: str, path: str
) -> None:
    """DEC-50 §3.10: ``condition`` names the edge group with its source, so a branch name holding
    a lone surrogate has no carrier — refused at the boundary wherever an edge writes it (a
    ``conditional``, a ``dynamic`` and a ``send`` edge), inside a child ``child-refused``; the
    development line wrote a document with no ``graph_version``."""
    _refused(shape, path, "construct-not-carried")


@pytest.mark.parametrize("path", PATHS)
def test_an_entry_routers_name_is_not_reached(path: str) -> None:
    """DEC-50 §3.10: the rule reads where ``condition`` is written, and an entry router's name is
    written by no member — its document is the development line's, and its control's."""
    envelope = _extract("branch-no-utf8-entry", path)

    _as_the_development_line(envelope, "branch-no-utf8-entry", path)
    assert graph_version(envelope.ir) == DEV_LINE[("branch-entry-control", path)]


# ── the format-migration pair, on a re-extraction (DEC-45 §3.7's routed duty; IR-SPEC §5.3) ─


@pytest.mark.parametrize("slot", src.PAIR_SLOTS)
@pytest.mark.parametrize("empty_router", [False, True], ids=["alone", "beside-an-empty-router"])
def test_re_extracting_a_slot_bearing_source_is_a_format_migration(
    slot: str, empty_router: bool
) -> None:
    """IR-SPEC §5.3 as DEC-45 §3.7 reads it, on two extractions of one unchanged source: the
    released ``0.2.0``'s and this build's (the card's routed bullet: "a managed value, a barrier, a
    disagreeing codomain: EX-23"). The floors differ — the newer document carries the slot at 1.2
    — so the pair is a format migration; the slot leaves no residual, the down-projection being
    the older document's bytes but for the stamp. Where the source also holds DEC-45's empty router
    the residual is that router's ``dynamic`` edge alone — a workflow change too, an S move."""
    name = f"{slot}{'-and-an-empty-router' if empty_router else ''}"
    older = WorkflowIR.model_validate_json(RELEASED_0_2_0[name])
    newer = extract(src.pair_source(slot, empty_router=empty_router)).ir

    floor = lowest_ir_version(older)
    assert (floor, lowest_ir_version(newer)) == ("1.0", "1.2")
    projected = down_project(newer, floor)
    diff = workflow_diff(older, projected)
    if empty_router:
        assert diff.bump_class == frozenset({Component.S})
        gained = [edge for edge in projected.edges if edge not in older.edges]
        assert [(edge.kind, edge.from_) for edge in gained] == [("dynamic", "a")]
        rest = projected.model_copy(
            update={"edges": tuple(edge for edge in projected.edges if edge not in gained)}
        )
    else:
        assert diff.bump_class == frozenset()
        rest = projected
    assert canonical_bytes(rest.model_copy(update={"ir_version": older.ir_version})) == (
        canonical_bytes(older)
    )
