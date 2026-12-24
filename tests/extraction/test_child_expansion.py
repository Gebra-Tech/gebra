"""Subgraph child expansion: a mounted compiled graph carried as its carrier's ``subgraph`` (IR 1.2).

Normative authority: INTROSPECTION-SPEC §2 (the termination rule), §3 row (iv), §4.1's subgraph
bullet and §8; IR-SPEC §3.8, §4.2 and §5.1 — as DEC-39 ratified them — with DEC-48 §3.1 and
§3.3–§3.6 and DEC-49 §3 on what a child's level writes. One section per rule: the subdocument and
its ids; its Σ; its ``runtime``; what an annotation surface says of a child's node; the records a
child's level makes and how they name it; what is left unexpanded, and why; the exceptions that
are not a refusal; and the pairs an unchanged source's re-extraction shows.

The graphs are built and compiled inside the tests, and every body and router in them raises
:class:`NodeRanError` — a ``BaseException``, so no ``except Exception`` can swallow a call — after
recording itself in :data:`RAN`, which every test ends by finding empty. The reads an author's
object can observe are ``tests/extraction/test_child_tripwires.py``'s.
"""

from __future__ import annotations

import json
import operator
import sys
import types
import unicodedata
from collections.abc import Callable, Iterator
from pathlib import Path
from typing import Annotated, Any, Literal, TypedDict

import pytest
from langgraph.channels.last_value import LastValue
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.managed import RemainingSteps
from langgraph.managed.base import ManagedValue
from langgraph.pregel import NodeBuilder, Pregel
from langgraph.types import RetryPolicy, Send

import gebra
from gebra import ExtractionError, extract
from gebra.annotations import CONTRACT_ATTRIBUTE, NodeContract
from gebra.extraction import (
    ExtractionDisclosure,
    ExtractionDisclosureCode,
    ExtractionEnvelope,
    ExtractionErrorReason,
    ExtractionWarning,
    ExtractionWarningCode,
    to_json,
)
from gebra.extraction.disclosures import (
    DIRECT_MOUNT_READ,
    DIRECT_MOUNT_REASONS,
    GET_SUBGRAPHS_READ,
    LOWER_BOUND,
    NO_GETTER_ON_A_BUILDER,
)
from gebra.ir.canonical import canonical_bytes
from gebra.ir.models import (
    Compensation,
    Node,
    StateField,
    Subgraph,
    WorkflowIR,
    down_project,
)
from tests import cross_check_census as sample_census
from tests.extraction.test_cross_check_census import EXCLUDED, NODE_BODY_LEDGERS, OUTCOMES

RAN: list[str] = []


class NodeRanError(BaseException):
    """A node body or a router ran. Extraction reaches none."""


@pytest.fixture(autouse=True)
def _nothing_runs() -> Iterator[None]:
    RAN.clear()
    yield
    assert RAN == []


def _ran(label: str) -> None:
    """Record that ``label``'s body ran, and raise."""
    RAN.append(label)
    raise NodeRanError(label)


def _body(label: str) -> Any:
    """A node body or a router that must never run."""

    def body(state: Any) -> Any:
        _ran(label)

    body.__name__ = label
    return body


class Trip(TypedDict):
    query: str
    answer: str


class Leg(TypedDict):
    query: str
    notes: str


def _leg() -> StateGraph[Any]:
    """The child most tests mount: START → search → write → END."""
    child: StateGraph[Any] = StateGraph(Leg)
    child.add_node("search", _body("search"))
    child.add_node("write", _body("write"))
    child.add_edge(START, "search")
    child.add_edge("search", "write")
    child.add_edge("write", END)
    return child


def _around(bound: Any, name: str = "sub", schema: type[Any] = Trip) -> StateGraph[Any]:
    """A graph that mounts ``bound`` as ``name``: START → plan → name → END."""
    parent: StateGraph[Any] = StateGraph(schema)
    parent.add_node("plan", _body("plan"))
    parent.add_node(name, bound)
    parent.add_edge(START, "plan")
    parent.add_edge("plan", name)
    parent.add_edge(name, END)
    return parent


#: Each rule below is checked on both paths a mount is read on: a builder handed in, and the
#: same builder compiled.
BOTH_PATHS = pytest.mark.parametrize("path", ("builder", "compiled"))


def _extract(parent: StateGraph[Any], path: str, **keywords: Any) -> ExtractionEnvelope:
    return extract(parent.compile() if path == "compiled" else parent, **keywords)


def _node(nodes: tuple[Node, ...], node_id: str) -> Node:
    (found,) = (node for node in nodes if node.id == node_id)
    return found


def _child(envelope: ExtractionEnvelope, *carriers: str) -> Subgraph:
    """The level the last of ``carriers`` mounts, reached through each in turn."""
    nodes = envelope.ir.nodes
    level: Subgraph | None = None
    for carrier in carriers:
        level = _node(nodes, carrier).subgraph
        assert level is not None, f"{carrier} carries no subgraph"
        nodes = level.nodes
    assert level is not None
    return level


def _unexpanded(envelope: ExtractionEnvelope) -> ExtractionDisclosure:
    """The one subgraph record of an envelope that should hold exactly one."""
    (record,) = envelope.disclosures_of(ExtractionDisclosureCode.SUBGRAPH_READ_AS_ONE_NODE)
    return record


def _constructs(envelope: ExtractionEnvelope) -> dict[str, ExtractionWarning]:
    """The ``unsupported-construct`` records by construct — one of each, or this fails."""
    found = envelope.warnings_of(ExtractionWarningCode.UNSUPPORTED_CONSTRUCT)
    named = {str(record.detail["construct"]): record for record in found}
    assert len(named) == len(found)
    return named


def _migrated_back(ir: WorkflowIR) -> bytes:
    """``ir`` without its children, as the document of the minor before them (IR-SPEC §8)."""
    projected = down_project(ir, "1.0")
    return canonical_bytes(projected.model_copy(update={"ir_version": "1.0"}))


# ── The subdocument, and its ids ─────────────────────────────────────────────────────────


@BOTH_PATHS
def test_a_mounted_graph_is_its_carriers_subgraph(path: str) -> None:
    """IR-SPEC §3.8: the child's nodes, edges and wiring, each id a full path under the carrier."""
    level = _child(_extract(_around(_leg().compile()), path), "sub")

    assert [node.id for node in level.nodes] == ["sub/search", "sub/write"]
    assert [(edge.from_, getattr(edge, "to", None)) for edge in level.edges] == [
        ("sub/search", "sub/write")
    ]
    assert (level.entry, level.finish) == ("sub/search", "sub/write")


@pytest.fixture
def samples() -> Iterator[dict[str, Callable[[], object]]]:
    """Every sample factory — with no node body of theirs run meanwhile, and their ledgers left as
    they were found."""
    modules = sample_census.sample_modules()
    books = sample_census.ledgers(modules)
    found = {name: list(book) for name, book in books.items()}
    yield sample_census.factories(modules)
    ran = {name: books[name][len(found[name]) :] for name in NODE_BODY_LEDGERS}
    for name, book in books.items():
        book[:] = found[name]
    assert not any(ran.values()), ran


def _path(held: Any) -> Any:
    """An id, or a list of them, as a level mounted at ``sub`` writes it."""
    if held is None or held == "END":
        return held
    return [_path(one) for one in held] if isinstance(held, list) else f"sub/{held}"


def _as_a_level(document: dict[str, Any]) -> dict[str, Any]:
    """A document's members but its ``runtime``, as the level mounted at ``sub`` writes them."""
    nodes, edges = [], []
    for node in document["nodes"]:
        moved = {**node, "id": _path(node["id"])}
        if node["barriers"] is not None:
            # A group's members are node ids, so a child level writes them by full path (EX-23).
            moved["barriers"] = [[_path(member) for member in group] for group in node["barriers"]]
        declared, mounted = node["annotations"], node["subgraph"]
        if declared is not None and declared["compensation"] is not None:
            hook = _path(declared["compensation"]["hook"])
            moved["annotations"] = {**declared, "compensation": {"hook": hook}}
        if mounted is not None:
            runtime = mounted["runtime"]
            if runtime is not None and runtime["interrupts"] is not None:
                gates = {name: _path(held) for name, held in runtime["interrupts"].items()}
                runtime = {**runtime, "interrupts": gates}
            moved["subgraph"] = {**_as_a_level(mounted), "runtime": runtime}
        nodes.append(moved)
    for edge in document["edges"]:
        moved = {**edge, "from": _path(edge["from"])}
        if "to" in edge:
            moved["to"] = _path(edge["to"])
        if edge.get("path_map") is not None:
            moved["path_map"] = {label: _path(held) for label, held in edge["path_map"].items()}
        edges.append(moved)
    wired = {name: _path(document[name]) for name in ("entry", "finish")}
    return {**wired, "state": document["state"], "nodes": nodes, "edges": edges}


def _says_where(record: ExtractionWarning) -> bool:
    """Whether a record of the graph mounted at ``sub`` says so: by a path, or by its level."""
    detail = record.detail
    level = str(detail.get("level"))
    named = [level, record.node, detail.get("target"), *detail.get("sources", ())]
    named += detail.get("location", {}).values()
    return level == "sub" or any(str(held).startswith("sub/") for held in named)


@pytest.mark.parametrize("name", sorted(set(OUTCOMES) - set(EXCLUDED)))
@BOTH_PATHS
def test_a_childs_level_is_what_the_graph_alone_extracts_to(
    name: str, path: str, samples: dict[str, Callable[[], object]]
) -> None:
    """INTROSPECTION-SPEC §3 row (iv): a child is read by the rules the top level is read by. Over
    the cross-check census's sample graphs: its level's members, ``runtime`` aside, are those of
    its own document, each id under the carrier's path, and its warnings are its own, each saying
    where it stands."""
    made: Any = samples[name]()
    child = made.compile() if isinstance(made, StateGraph) else made
    alone = extract(child.builder)
    mounted = _extract(_around(child), path)

    level = json.loads(_child(mounted, "sub").model_dump_json(by_alias=True))
    expected = _as_a_level(json.loads(alone.ir.model_dump_json(by_alias=True)))
    assert {member: level[member] for member in expected} == expected

    records = [record for record in mounted.warnings if record.node not in {"plan", "sub"}]
    assert [record for record in records if not _says_where(record)] == []
    named = sorted(record.node or "" for record in records)
    assert named == sorted(_path(one.node) or "" for one in alone.warnings)
    found = []
    for record in records:
        words = record.model_dump_json().replace(" (in the graph that node `sub` mounts)", "")
        data = json.loads(words.replace("sub/", ""))
        if data["detail"].get("level") == "sub":
            del data["detail"]["level"]
        found.append(json.dumps(data, sort_keys=True))
    own = [json.dumps(json.loads(w.model_dump_json()), sort_keys=True) for w in alone.warnings]
    assert sorted(found) == sorted(own)


@BOTH_PATHS
def test_a_childs_send_template_loses_only_a_label_that_is_not_its_target(path: str) -> None:
    """§6: a list of targets is its own labels, so a ``send`` template drops none of them — nor
    does one whose target is written under a carrier's path — and a label of its own is dropped
    and named as the source spells it."""

    def fan(state: Any) -> list[Send]:
        _ran("fan")
        return []

    def child(declared: Any) -> Any:
        graph = _leg()
        graph.add_conditional_edges("search", fan, declared)
        return graph.compile()

    plain = _extract(_around(child(["write"])), path)
    assert _constructs(plain) == {}
    (edge,) = (e for e in _child(plain, "sub").edges if e.kind == "send")
    assert (edge.from_, edge.to) == ("sub/search", "sub/write")

    named = _constructs(_extract(_around(child({"then": "write", "write": "write"})), path))
    assert named["send-template-labels-dropped"].detail["location"] == {
        "source": "sub/search",
        "labels": ("then",),
    }


@BOTH_PATHS
def test_the_carrier_is_the_vertex_it_is_without_the_member(path: str) -> None:
    """§3.8: the carrier's incident edges, its wiring and its annotations do not move, and no edge
    joins the levels. The twin is the same graph whose mount cannot be expanded."""
    mounted, opaque = _leg().compile(), _leg().compile()
    del vars(opaque)["builder"]

    expanded = _extract(_around(mounted), path)
    twin = _extract(_around(opaque), path)

    assert twin.ir.ir_version == "1.0"
    assert _migrated_back(expanded.ir) == canonical_bytes(twin.ir)
    assert [(edge.from_, getattr(edge, "to", None)) for edge in expanded.ir.edges] == [
        ("plan", "sub")
    ]
    assert [w.code for w in expanded.warnings if w.node == "sub"] == [
        w.code for w in twin.warnings if w.node == "sub"
    ]


@BOTH_PATHS
def test_a_graph_that_mounts_one_that_mounts_one_nests_every_level(path: str) -> None:
    middle: StateGraph[Any] = StateGraph(Leg)
    middle.add_node("inner", _leg().compile())
    middle.add_node("after", _body("after"))
    middle.add_edge(START, "inner")
    middle.add_conditional_edges("inner", _body("route"), {"on": "after", "stop": END})
    middle.add_edge("after", END)

    envelope = _extract(_around(middle.compile(), "outer"), path)
    outer = _child(envelope, "outer")
    inner = _child(envelope, "outer", "outer/inner")

    assert [node.id for node in outer.nodes] == ["outer/after", "outer/inner"]
    (routed,) = outer.edges
    assert getattr(routed, "path_map", None) == {"on": "outer/after", "stop": "END"}
    assert [node.id for node in inner.nodes] == ["outer/inner/search", "outer/inner/write"]
    assert (inner.entry, inner.finish) == ("outer/inner/search", "outer/inner/write")


@BOTH_PATHS
def test_a_name_the_grammar_escapes_is_one_segment_of_the_path(path: str) -> None:
    """IR-SPEC §5.1: a literal ``/`` in a source name escapes, so a path and a name never meet."""
    child: StateGraph[Any] = StateGraph(Leg)
    child.add_node("a/b", _body("a/b"))
    child.add_edge(START, "a/b")
    child.add_edge("a/b", END)

    level = _child(_extract(_around(child.compile(), "x/y"), path), "x%2Fy")

    assert [node.id for node in level.nodes] == ["x%2Fy/a%2Fb"]
    assert level.entry == level.finish == "x%2Fy/a%2Fb"


@BOTH_PATHS
def test_one_graph_mounted_twice_is_two_subdocuments(path: str) -> None:
    """§2's termination rule: siblings are no re-entry, and each carrier's ids are its own."""
    child = _leg().compile()
    parent = _around(child, "left")
    parent.add_node("right", child)
    parent.add_edge("plan", "right")
    parent.add_edge("right", END)

    envelope = _extract(parent, path)

    assert [n.id for n in _child(envelope, "left").nodes] == ["left/search", "left/write"]
    assert [n.id for n in _child(envelope, "right").nodes] == ["right/search", "right/write"]
    assert envelope.disclosures == ()


@BOTH_PATHS
def test_mounts_are_read_in_the_order_of_their_ids(path: str) -> None:
    """A level's mounts are read by id, whatever order they were added in, and each one's own
    records follow its level's — so an envelope does not depend on how a source is arranged."""
    parent: StateGraph[Any] = StateGraph(Trip)
    parent.add_node("right", _leg().compile())
    parent.add_node("left", _leg().compile())
    parent.add_edge(START, "right")
    parent.add_edge("right", "left")

    records = _extract(parent, path).warnings
    beneath = [record.node for record in records if record.node and "/" in record.node]

    assert sorted(set(beneath)) == ["left/search", "left/write", "right/search", "right/write"]
    assert beneath == sorted(beneath)
    unwired = [record.detail.get("construct") for record in records].index("missing-finish-wiring")
    assert unwired < [record.node for record in records].index("left/search")


@BOTH_PATHS
def test_a_childs_router_codomain_rides_its_edge_at_the_childs_level(path: str) -> None:
    """§6's capture rule at a child's level (DEC-40 §3.1; DEC-50 §3.11): the hint's distinct label
    set is the child edge's ``codomain``, the edge named by its source's full path, and no
    provenance record is written — where before EX-23 the builder path recorded one by full path
    and the compiled path dropped it."""

    def route(state: Any) -> Literal["on", "off"]:
        _ran("route")
        return "off"

    graph = _leg()
    graph.add_conditional_edges("search", route, {"on": "write"})

    envelope = _extract(_around(graph.compile()), path)
    (edge,) = (edge for edge in _child(envelope, "sub").edges if edge.kind == "conditional")

    assert (edge.from_, edge.codomain) == ("sub/search", ("off", "on"))
    assert envelope.ir.ir_version == "1.2"
    assert envelope.extracted_from.router_codomains == ()


def test_the_two_paths_carry_one_child_byte_for_byte() -> None:
    """§4.1: the child object is a compiled object on both paths, so its level is read once."""
    middle = _around(_leg().compile(interrupt_before="*", checkpointer=False), "inner", Leg)
    parent = _around(middle.compile(checkpointer=InMemorySaver()), "outer")

    from_builder = extract(parent).ir
    from_compiled = extract(parent.compile()).ir

    assert from_builder.nodes == from_compiled.nodes
    assert canonical_bytes(from_builder) == canonical_bytes(
        WorkflowIR.model_validate({**dict(from_compiled), "runtime": None})
    )


@BOTH_PATHS
def test_a_child_compiled_with_no_checkpointing_is_expanded_too(path: str) -> None:
    """``checkpointer=False`` hides a child from ``get_subgraphs()``, not from the mount read."""
    envelope = _extract(_around(_leg().compile(checkpointer=False)), path)

    assert len(_child(envelope, "sub").nodes) == 2
    assert envelope.disclosures == ()


@BOTH_PATHS
def test_the_stamp_is_1_2_exactly_when_a_child_is_carried(path: str) -> None:
    """IR-SPEC §8: the lowest minor the document's constructs need — a mount that is not expanded
    needs none — read over every level: the ``dynamic`` edge here is the child's alone."""
    flat = _leg()
    routed: StateGraph[Any] = StateGraph(Leg)
    routed.add_node("a", _body("a"))
    routed.add_edge(START, "a")
    routed.add_conditional_edges("a", _body("route"))
    unexpanded = routed.compile()
    del vars(unexpanded)["builder"]

    assert _extract(flat, path).ir.ir_version == "1.0"
    assert _extract(routed, path).ir.ir_version == "1.1"
    assert _extract(_around(routed.compile()), path).ir.ir_version == "1.2"
    assert _extract(_around(unexpanded), path).ir.ir_version == "1.0"


@BOTH_PATHS
def test_an_asked_for_cross_check_compares_the_level_it_can_draw(path: str) -> None:
    """§4.3 rule 2: the drawing expands the same child, and folds onto its carrier; no difference
    is invented, and the interior is not compared (the MAY is another record's)."""
    envelope = _extract(_around(_leg().compile()), path, cross_check=True)

    if path == "compiled":
        surfaces = envelope.extracted_from.compiled
        assert surfaces is not None and surfaces.cross_check is not None
        assert surfaces.cross_check.performed
    assert envelope.warnings_of(ExtractionWarningCode.BUILDER_COMPILED_DIVERGENCE) == ()


# ── The child's own Σ ────────────────────────────────────────────────────────────────────


@BOTH_PATHS
def test_a_key_of_the_parents_name_is_the_childs_own_key(path: str) -> None:
    """PROPERTY-CATALOG-SPEC §0.3: "two Σ entries of one name at two levels are two keys" — each
    with the type and the reducer its own schema declares, and nothing warned."""

    class Counted(TypedDict):
        query: Annotated[list[str], operator.add]
        own: int

    child: StateGraph[Any] = StateGraph(Counted)
    child.add_node("count", _body("count"))
    child.add_edge(START, "count")
    child.add_edge("count", END)

    envelope = _extract(_around(child.compile()), path)
    top = envelope.ir.state
    level = _child(envelope, "sub").state

    assert top is not None and level is not None
    assert set(top) == {"query", "answer"}
    assert set(level) == {"query", "own"}
    parents, childs = top["query"], level["query"]
    assert getattr(parents, "type", None) == "str"
    assert getattr(parents, "reducer", None) is None
    assert getattr(childs, "type", None) == "list[str]"
    assert getattr(childs, "reducer", None) == "_operator.add"
    assert {w.code for w in envelope.warnings} == {ExtractionWarningCode.CONTRACT_DEFAULTED}


@BOTH_PATHS
def test_a_childs_managed_value_is_a_marked_key_of_its_own_level(path: str) -> None:
    """§3's ``state`` row at the child's level (DEC-40 §3.4): from 1.2 the managed key is the
    child's own Σ entry ``{type: int, managed: true}``, and the list of the top level's managed
    keys stays the top level's — the child's key is in no provenance list (before EX-23 the key
    was outside the child's Σ)."""

    class Budgeted(TypedDict):
        notes: str
        remaining: RemainingSteps

    child: StateGraph[Any] = StateGraph(Budgeted)
    child.add_node("spend", _body("spend"))
    child.add_edge(START, "spend")
    child.add_edge("spend", END)

    envelope = _extract(_around(child.compile()), path)
    level = _child(envelope, "sub").state

    assert level is not None and set(level) == {"notes", "remaining"}
    assert level["remaining"] == StateField(type="int", managed=True)
    assert "remaining" not in (envelope.ir.state or {})
    assert envelope.extracted_from.managed_state_keys == ()


class _Bare(ManagedValue):  # type: ignore[type-arg]  # a manager naming no value parameter
    """A bare user manager; its ``get`` records and raises."""

    @staticmethod
    def get(scratchpad: Any) -> Any:
        _ran("_Bare.get")
        raise AssertionError("a manager ran")


@pytest.mark.parametrize("schema", ["keyless", "bare-managed-only"])
@BOTH_PATHS
def test_a_child_that_declares_no_key_has_no_state_member(schema: str, path: str) -> None:
    """DEC-43 §3.3's MUST at a child's level: an empty Σ is written as absence, never as ``{}`` —
    for a schema with no key, and for one whose only key is managed by a manager naming no value
    parameter, which the 1.2 reading omits, warned (INTROSPECTION-SPEC §3; the card's box: "a Σ
    this card's omissions leave empty … writes no member"). Before EX-23 this test's one schema
    held a ``RemainingSteps`` key, which is now a managed entry of the child's Σ."""

    class Keyless(TypedDict):
        """No key at all."""

    class OnlyBare(TypedDict):
        steps: Annotated[int, _Bare]

    child: StateGraph[Any] = StateGraph(Keyless if schema == "keyless" else OnlyBare)
    child.add_node("spend", _body("spend"))
    child.add_edge(START, "spend")
    child.add_edge("spend", END)

    envelope = _extract(_around(child.compile()), path)

    assert _child(envelope, "sub").state is None
    carrier = next(node for node in _document(envelope)["nodes"] if node["id"] == "sub")
    assert "state" not in carrier["subgraph"]
    constructs = [record.detail.get("construct") for record in envelope.warnings]
    if schema == "bare-managed-only":
        assert constructs.count("state-type-unrepresentable") == 1


def _document(envelope: ExtractionEnvelope) -> dict[str, Any]:
    """The canonical document, parsed."""
    parsed: dict[str, Any] = json.loads(canonical_bytes(envelope.ir))
    return parsed


# ── The child's own runtime ──────────────────────────────────────────────────────────────


@pytest.mark.parametrize(
    ("value", "present"),
    [(None, None), (False, False), (True, True), ("a saver", True)],
    ids=["none", "false", "true", "saver"],
)
@BOTH_PATHS
def test_a_childs_checkpointer_over_its_domain(value: Any, present: bool | None, path: str) -> None:
    """IR-SPEC §3.8: the child's own fact only. ``None`` inherits, so it writes no member — and, a
    ``runtime`` with no member being none (DEC-48 §3.5), no ``runtime`` either."""
    saver = InMemorySaver() if value == "a saver" else value
    envelope = _extract(_around(_leg().compile(checkpointer=saver)), path)
    runtime = _child(envelope, "sub").runtime

    if present is None:
        assert runtime is None
        carrier = next(node for node in _document(envelope)["nodes"] if node["id"] == "sub")
        assert "runtime" not in carrier["subgraph"]
    else:
        assert runtime is not None and runtime.checkpointer is not None
        assert runtime.checkpointer.present is present
    assert _constructs(envelope) == {}


#: A child's ``checkpointer`` outside the domain, and how its record names it. ``compile()``
#: takes the first three (DEC-48 §5 row 1); the others are set on the compiled object.
OUTSIDE: dict[str, tuple[Any, Any]] = {
    "one": (1, 1),
    "zero": (0, 0),
    "float": (1.0, "a builtins:float"),
    "string": ("memory", "memory"),
    "huge-int": (2**60, "an integer outside the I-JSON exact range ±(2**53−1)"),
    "surrogate": ("\udc80", "a string holding a lone surrogate"),
    "object": (object(), "a builtins:object"),
}


@pytest.mark.parametrize("name", sorted(OUTSIDE))
@BOTH_PATHS
def test_a_childs_checkpointer_outside_the_domain_is_warned_and_no_member(
    name: str, path: str
) -> None:
    """DEC-48 §3.1: the child stays expanded, its ``runtime`` carries no ``checkpointer``, and one
    ``unsupported-construct`` at its level says so — the IR not partial there, the value named as
    DEC-49 §3.1 rules, and the absence's reading stated as what it is, a reading of source."""
    value, named = OUTSIDE[name]
    child = _leg().compile()
    child.checkpointer = value

    envelope = _extract(_around(child), path)

    assert _child(envelope, "sub").runtime is None
    record = _constructs(envelope)["checkpointer-outside-domain"]
    assert record.node is None
    assert record.detail["level"] == "sub"
    assert record.detail["location"] == {"attribute": "checkpointer"}
    assert record.detail["ir_partial"] is False
    assert record.detail["value"] == named
    assert "outside the substrate's domain" in record.detail["why"]
    assert (
        "a reading of LangGraph's source on the tested lines, never a run" in record.detail["why"]
    )
    to_json(envelope).encode("utf-8")


@BOTH_PATHS
def test_a_childs_gates_name_its_own_nodes(path: str) -> None:
    """§4.1: the ``All`` sentinel names that object's own level — never its carrier's nodes, nor
    its own children's — and a listed gate is written as the full path."""
    inner = _around(_leg().compile(interrupt_after=["write"]), "deep", Leg)
    envelope = _extract(_around(inner.compile(interrupt_before="*")), path)

    outer = _child(envelope, "sub").runtime
    deep = _child(envelope, "sub", "sub/deep").runtime
    assert outer is not None and outer.interrupts is not None
    assert (outer.interrupts.before, outer.interrupts.after) == (("sub/deep", "sub/plan"), None)
    assert deep is not None and deep.interrupts is not None
    assert (deep.interrupts.before, deep.interrupts.after) == (None, ("sub/deep/write",))


@BOTH_PATHS
def test_a_childs_recursion_limit_is_the_one_declared_on_its_builder(
    path: str, tmp_path: Path
) -> None:
    """IR-SPEC §3.8: a declaration on the child itself. The sidecar's ``[runtime]`` table is the
    top level's, and neither reaches the other's level."""
    sidecar = tmp_path / "gebra.toml"
    sidecar.write_text(
        f'{SCHEMA}[runtime]\nrecursion_limit = {{ value = 9, justification = "the trip" }}\n',
        encoding="utf-8",
    )
    declaring = gebra.recursion_limit(_leg(), 4, justification="two steps, twice")

    envelope = _extract(_around(declaring.compile()), path, sidecar=sidecar)
    silent = _extract(_around(_leg().compile()), path, sidecar=sidecar)

    for found in (envelope, silent):
        assert found.ir.runtime is not None and found.ir.runtime.recursion_limit is not None
        assert found.ir.runtime.recursion_limit.value == 9
    runtime = _child(envelope, "sub").runtime
    assert runtime is not None and runtime.recursion_limit is not None
    assert runtime.recursion_limit.value == 4
    assert _child(silent, "sub").runtime is None


# ── What an annotation surface says of a child's node ────────────────────────────────────

#: The line a ``gebra.toml`` is read for (ANNOTATION-API-SPEC §2).
SCHEMA = 'schema = "gebra-sidecar-v1"\n'


@BOTH_PATHS
def test_a_hook_declared_in_the_childs_code_is_under_the_carrier(path: str) -> None:
    """DEC-39 §3.2: such a hook names a node of that level, so it is written as that level's ids
    are, and resolves alike extracted alone or mounted."""
    book = gebra.compensation(hook="cancel")(_body("book"))
    child: StateGraph[Any] = StateGraph(Leg)
    child.add_node("book", book)
    child.add_node("cancel", _body("cancel"))
    child.add_edge(START, "book")
    child.add_edge("book", "cancel")
    child.add_edge("cancel", END)

    def hook(nodes: tuple[Node, ...], node_id: str) -> str | None:
        declared = _node(nodes, node_id).annotations
        assert declared is not None and declared.compensation is not None
        return declared.compensation.hook

    alone = _extract(child, path)
    mounted = _extract(_around(_around(child.compile(), "leg", Leg).compile()), path)

    assert hook(alone.ir.nodes, "book") == "cancel"
    assert hook(_child(mounted, "sub", "sub/leg").nodes, "sub/leg/book") == "sub/leg/cancel"


@BOTH_PATHS
def test_a_sidecar_names_a_childs_node_and_its_hook_by_full_path(path: str, tmp_path: Path) -> None:
    """ANNOTATION-API-SPEC §2: a sidecar's ids are full paths, its hooks among them — so the same
    hook declared in both places agrees — and a key that names no node of any level is stale."""
    write = gebra.compensation(hook="search")(_body("write"))
    child: StateGraph[Any] = StateGraph(Leg)
    child.add_node("search", _body("search"))
    child.add_node("write", write)
    child.add_edge(START, "search")
    child.add_edge("search", "write")
    child.add_edge("write", END)
    sidecar = tmp_path / "gebra.toml"
    sidecar.write_text(
        f"{SCHEMA}"
        '[nodes."sub/search"]\nreads = ["query"]\ncompensation = { hook = "sub/write" }\n'
        '[nodes."sub/write"]\ncompensation = { hook = "sub/search" }\n'
        '[nodes."search"]\npure = true\n',
        encoding="utf-8",
    )

    envelope = _extract(_around(child.compile()), path, sidecar=sidecar)
    level = _child(envelope, "sub")

    searched = _node(level.nodes, "sub/search").annotations
    written = _node(level.nodes, "sub/write").annotations
    assert searched is not None and written is not None
    assert searched.input == ("query",)
    assert searched.compensation is not None and searched.compensation.hook == "sub/write"
    assert written.compensation is not None and written.compensation.hook == "sub/search"
    assert envelope.warnings_of(ExtractionWarningCode.ANNOTATION_CONFLICT) == ()
    (stale,) = envelope.warnings_of(ExtractionWarningCode.ANNOTATION_UNKNOWN_NODE)
    assert stale.detail["key"] == "search"


@BOTH_PATHS
def test_a_contract_set_past_its_model_reads_in_a_child_as_it_does_alone(path: str) -> None:
    """A hand-set contract may hold its ``compensation`` as a mapping, which extracts alone, or a
    hook that is no string, which does not; mounted, it extracts under the carrier's path, or
    raises what it raised."""

    def child(compensation: Any) -> Any:
        body = _body("hooked")
        declared = NodeContract(pure=False).model_copy(update={"compensation": compensation})
        setattr(body, CONTRACT_ATTRIBUTE, declared)
        graph = _leg()
        graph.add_node("hooked", body)
        graph.add_edge("write", "hooked")
        return graph.compile()

    mapped = {"hook": "write"}
    annotations = _node(_child(_extract(_around(child(mapped)), path), "sub").nodes, "sub/hooked")
    assert annotations.annotations is not None
    assert annotations.annotations.compensation is not None
    assert annotations.annotations.compensation.hook == "sub/write"
    extract(child(mapped).builder)  # raises nothing

    wrong = Compensation(hook="write").model_copy(update={"hook": 7})
    for workflow in (child(wrong).builder, _around(child(wrong))):
        with pytest.raises(ValueError, match="hook"):
            extract(workflow)


@BOTH_PATHS
def test_a_disagreeing_hook_conflicts_as_two_full_paths(path: str, tmp_path: Path) -> None:
    write = gebra.compensation(hook="search")(_body("write"))
    child: StateGraph[Any] = StateGraph(Leg)
    child.add_node("search", _body("search"))
    child.add_node("write", write)
    child.add_edge(START, "search")
    child.add_edge("search", "write")
    child.add_edge("write", END)
    sidecar = tmp_path / "gebra.toml"
    sidecar.write_text(
        f'{SCHEMA}[nodes."sub/write"]\ncompensation = {{ hook = "plan" }}\n', encoding="utf-8"
    )

    envelope = _extract(_around(child.compile()), path, sidecar=sidecar)

    (conflict,) = envelope.warnings_of(ExtractionWarningCode.ANNOTATION_CONFLICT)
    assert conflict.node == "sub/write"
    assert conflict.detail["values"] == {
        "kept": {"hook": "sub/search"},
        "discarded": {"hook": "plan"},
    }


@BOTH_PATHS
def test_a_contract_declared_on_the_mounted_graph_is_its_carriers(path: str) -> None:
    """IR-SPEC §3.8: the carrier's contract is declared, or the D-011 default — never derived from
    the interior — and a hook it names is a node of the carrier's own level."""
    mounted: Any = _leg().compile()
    child = gebra.compensation(hook="plan")(mounted)

    envelope = _extract(_around(child), path)

    declared = _node(envelope.ir.nodes, "sub").annotations
    assert declared is not None and declared.compensation is not None
    assert declared.compensation.hook == "plan"

    middle = _extract(_around(_around(child, "leg", Leg).compile()), path)
    declared = _node(_child(middle, "sub").nodes, "sub/leg").annotations
    assert declared is not None and declared.compensation is not None
    assert declared.compensation.hook == "sub/plan"


# ── A record about a child's level names the level ───────────────────────────────────────

#: The records a child's level makes about itself rather than about a node of it, one for each
#: place such a record is written, by the construct each names: the graph that makes it.
LEVEL_RECORDS: dict[str, Callable[[], Any]] = {}


def _level_record(construct: str) -> Callable[[Callable[[], Any]], Callable[[], Any]]:
    def register(make: Callable[[], Any]) -> Callable[[], Any]:
        LEVEL_RECORDS[construct] = make
        return make

    return register


def _one_node(**wired: bool) -> StateGraph[Any]:
    graph: StateGraph[Any] = StateGraph(Leg)
    graph.add_node("a", _body("a"))
    if wired.get("start", True):
        graph.add_edge(START, "a")
    if wired.get("end", True):
        graph.add_edge("a", END)
    return graph


@_level_record("missing-start-wiring")
def _unwired_start() -> Any:
    graph = _one_node()
    compiled = graph.compile()
    graph.edges.discard((START, "a"))  # LangGraph's own `compile()` refuses it unwired
    return compiled


@_level_record("missing-finish-wiring")
def _unwired_finish() -> Any:
    return _one_node(end=False).compile()


@_level_record("start-to-end-edge")
def _start_to_end() -> Any:
    graph = _one_node()
    graph.add_edge(START, END)
    return graph.compile()


@_level_record("conditional-entry-without-path-map")
def _entry_without_targets() -> Any:
    graph = _one_node(start=False)
    graph.set_conditional_entry_point(_body("route"))
    return graph.compile()


@_level_record("reserved-entry-target")
def _entry_targeting_end() -> Any:
    graph = _one_node(start=False)
    graph.set_conditional_entry_point(_body("route"), {"go": "a", "stop": END})
    return graph.compile()


@_level_record("interrupt-gates-unrecognized")
def _gates_unrecognized() -> Any:
    compiled = _one_node().compile()
    compiled.interrupt_before_nodes = "a"
    return compiled


@_level_record("interrupt-gate-unrepresentable")
def _gate_unrepresentable() -> Any:
    compiled = _one_node().compile()
    compiled.interrupt_after_nodes = [""]
    return compiled


@_level_record("state-key-collision")
def _colliding_keys() -> Any:
    composed = unicodedata.normalize("NFC", "café")
    decomposed = unicodedata.normalize("NFD", "café")
    schema = TypedDict("schema", {composed: str, decomposed: str})  # type: ignore[misc]
    graph: StateGraph[Any] = StateGraph(schema)
    graph.add_node("a", _body("a"))
    graph.add_edge(START, "a")
    graph.add_edge("a", END)
    return graph.compile()


@_level_record("checkpointer-outside-domain")
def _checkpointer_outside() -> Any:
    return _one_node().compile(checkpointer=1)  # type: ignore[arg-type]


#: The same, with the level's graph-scoped declaration record, which carries no construct.
def _bad_declaration() -> Any:
    graph = _one_node()
    graph.__gebra_runtime__ = "forty"  # type: ignore[attr-defined]
    return graph.compile()


@pytest.mark.parametrize("construct", sorted(LEVEL_RECORDS))
@BOTH_PATHS
def test_a_record_about_a_childs_level_names_the_level(construct: str, path: str) -> None:
    """INTROSPECTION-SPEC §8, "A record about a child level" (DEC-48 §3.3): ``level`` in its
    detail, the carrier's full path; its code, scope and ``node`` what the top level's has; and
    the level in words in its message. Two levels down, the level is the one it is about."""
    one = _constructs(_extract(_around(LEVEL_RECORDS[construct]()), path))[construct]
    inner = _around(LEVEL_RECORDS[construct](), "deep", Leg)
    two = _constructs(_extract(_around(inner.compile()), path))[construct]

    assert (one.node, one.detail["level"]) == (None, "sub")
    assert (two.node, two.detail["level"]) == (None, "sub/deep")
    assert one.message.endswith("(in the graph that node `sub` mounts)")
    assert two.message.endswith("(in the graph that node `sub/deep` mounts)")
    assert {**one.detail, "level": None} == {**two.detail, "level": None}


@pytest.mark.parametrize("construct", sorted(set(LEVEL_RECORDS) - {"checkpointer-outside-domain"}))
@BOTH_PATHS
def test_the_top_levels_own_record_is_the_childs_less_the_level(construct: str, path: str) -> None:
    """ "its ``detail``'s other members are written as at the top level, where it carries no
    ``level``" — the child's graph, extracted alone on the path its record belongs to."""
    mounted = _constructs(_extract(_around(LEVEL_RECORDS[construct]()), path))[construct]
    alone = _constructs(extract(LEVEL_RECORDS[construct]()))[construct]

    assert "level" not in alone.detail
    assert mounted.detail == {**alone.detail, "level": "sub"}
    assert mounted.message == f"{alone.message} (in the graph that node `sub` mounts)"
    assert (mounted.code, mounted.node) == (alone.code, alone.node)


@BOTH_PATHS
def test_a_childs_rejected_declaration_names_the_level_at_the_graphs_scope(path: str) -> None:
    """ANNOTATION-API-SPEC §4's ``annotation-invalid`` row: scope ``graph``, no node, plus the
    level — and one graph mounted twice makes two records that differ in it."""
    child = _bad_declaration()
    parent = _around(child, "left")
    parent.add_node("right", child)
    parent.add_edge("plan", "right")
    parent.add_edge("right", END)

    records = _extract(parent, path).warnings_of(ExtractionWarningCode.ANNOTATION_INVALID)

    assert [record.detail["level"] for record in records] == ["left", "right"]
    for record in records:
        assert (record.detail["scope"], record.node, record.slots) == ("graph", None, ())


def _hintless_router() -> Any:
    graph = _one_node(end=False)
    graph.add_conditional_edges("a", _body("route"))
    return graph.compile()


def _opaque_retry() -> Any:
    graph: StateGraph[Any] = StateGraph(Leg)
    graph.add_node("a", _body("a"), retry_policy=RetryPolicy())
    graph.add_edge(START, "a")
    graph.add_edge("a", END)
    return graph.compile()


def _unread_destinations() -> Any:
    graph: StateGraph[Any] = StateGraph(Leg)
    unread: Any = types.MappingProxyType({"a": "again"})
    graph.add_node("a", _body("a"), destinations=unread)
    graph.add_edge(START, "a")
    graph.add_edge("a", END)
    return graph.compile()


def _reserved_target() -> Any:
    graph = _one_node()
    compiled = graph.compile()
    graph.add_conditional_edges("a", _body("route"), {"again": START, "stop": END})
    return compiled


def _sends(state: Any) -> list[Send]:
    _ran("sends")
    return []


def _send_to_end() -> Any:
    graph = _one_node()
    graph.add_conditional_edges("a", _sends, ["a", END])
    return graph.compile()


def _reserved_destination() -> Any:
    graph = _one_node()
    compiled = graph.compile()
    graph.nodes["a"].ends = {START: "again"}
    return compiled


#: The records about a node of the child: the graph, the construct, the record's ``node`` and its
#: ``location``, and the words that name the node where its message does. Each names it by its full
#: path and is placed by that (DEC-48 §3.3), so it carries no ``level``.
NODE_RECORDS: dict[str, tuple[Callable[[], Any], str, str | None, dict[str, str], str]] = {
    "a-router-of-no-targets": (
        _hintless_router,
        "router-without-declared-targets",
        "sub/a",
        {"branch": "route", "source": "sub/a"},
        "",
    ),
    "a-retry-policy": (_opaque_retry, "retry-on-opaque", "sub/a", {"node": "sub/a"}, ""),
    "a-destination-holder": (
        _unread_destinations,
        "routing-declaration-unreadable",
        "sub/a",
        {"node": "sub/a"},
        "",
    ),
    "a-routers-target": (
        _reserved_target,
        "reserved-routing-target",
        None,
        {"branch": "route", "source": "sub/a", "label": "again"},
        "router 'route' on node 'sub/a' targets",
    ),
    "a-destination": (
        _reserved_destination,
        "reserved-routing-target",
        None,
        {"node": "sub/a", "label": "again"},
        "node 'sub/a''s routing declaration targets",
    ),
    "a-send-template": (
        _send_to_end,
        "send-template-targets-end",
        None,
        {"branch": "_sends", "source": "sub/a", "label": END},
        "router '_sends' on node 'sub/a' is classified",
    ),
}


@pytest.mark.parametrize("name", sorted(NODE_RECORDS))
@BOTH_PATHS
def test_a_record_about_a_childs_node_is_placed_by_the_nodes_path(name: str, path: str) -> None:
    make, construct, node, location, words = NODE_RECORDS[name]
    record = _constructs(_extract(_around(make()), path))[construct]

    assert (record.node, record.detail["location"]) == (node, location)
    assert words in record.message
    assert "level" not in record.detail
    assert "mounts)" not in record.message


@pytest.mark.parametrize("target", ["x/y", END], ids=["a-node", "end"])
@BOTH_PATHS
def test_a_childs_barrier_is_carried_by_full_paths(target: str, path: str) -> None:
    """A barrier at a child's level (DEC-40 §3.3; DEC-50 §3.11): the group rides its target node
    by the members' full paths, a name the grammar escapes written escaped, and the one
    ``barrier-read-per-edge`` disclosure names the target by its full path, with no ``level``; a
    group into END is ``finish`` wiring, carried nowhere and disclosed nowhere. Before EX-23 both
    were one ``barrier-flattened`` warning named by full paths (DEC-49 §3.6's second note)."""
    graph: StateGraph[Any] = StateGraph(Leg)
    for name in ("a", "b/c", "x/y"):
        graph.add_node(name, _body(name))
    graph.add_edge(START, "a")
    graph.add_edge(START, "b/c")
    graph.add_edge(["a", "b/c"], target)
    graph.add_edge("x/y", END)

    envelope = _extract(_around(graph.compile()), path)
    level = _child(envelope, "sub")

    assert envelope.warnings_of(ExtractionWarningCode.BARRIER_FLATTENED) == ()
    carried = {node.id: node.barriers for node in level.nodes if node.barriers}
    disclosed = [record for record in envelope.disclosures if record.code.value.startswith("bar")]
    if target == END:
        assert carried == {}
        assert disclosed == []
        assert {"sub/a", "sub/b%2Fc"} <= set(level.finish)
        return
    assert carried == {"sub/x%2Fy": (("sub/a", "sub/b%2Fc"),)}
    (record,) = disclosed
    assert record.node == "sub/x%2Fy"
    assert "level" not in record.detail
    assert record.detail["groups"] == (("sub/a", "sub/b%2Fc"),)
    assert '[["sub/a", "sub/b%2Fc"]]' in record.message


@BOTH_PATHS
def test_an_empty_or_unnamed_group_at_a_childs_level(path: str) -> None:
    """DEC-50 §3.8 and §3.6 at a child's level: ``add_edge([], END)`` is nothing at all,
    ``add_edge([], "a")`` is one ``unsupported-construct`` naming ``sub/a`` by its full path, with
    no ``level``; a group planted by hand whose target has no representable id — ``""``, or ``7``,
    which is no ``str`` — refuses the child at the boundary, disclosed ``child-refused``, as it
    refuses the graph extracted alone. Before EX-23 each of these drew a ``barrier-flattened``
    warning and none refused."""
    graph = _one_node()
    graph.add_edge([], END)
    graph.add_edge([], "a")
    envelope = _extract(_around(graph.compile()), path)
    assert envelope.warnings_of(ExtractionWarningCode.BARRIER_FLATTENED) == ()
    (empty,) = (
        record
        for record in envelope.warnings
        if record.detail.get("construct") == "waiting-edge-group-empty"
    )
    assert (empty.node, empty.detail["location"]) == ("sub/a", {"node": "sub/a"})
    assert "level" not in empty.detail

    for planted, reason in (("", "unrepresentable-node-id"), (7, "unrepresentable-node-id")):
        graph = _one_node()
        child = graph.compile()
        graph.waiting_edges.add(((), planted))  # type: ignore[arg-type]
        with pytest.raises(ExtractionError) as alone:
            extract(graph)
        assert type(alone.value) is ExtractionError
        assert alone.value.reason.value == reason
        refused = _extract(_around(child), path)
        (record,) = refused.disclosures
        assert (record.node, record.detail["reason"]) == ("sub", "child-refused")
        assert record.detail["child_reason"] == reason


# ── What is left unexpanded, and why ─────────────────────────────────────────────────────


def _builderless() -> Any:
    """A hand-built ``Pregel``: a direct mount, and no builder to read."""
    step = NodeBuilder().subscribe_only("query").do(_body("step")).write_to("notes")
    return Pregel(
        nodes={"step": step},
        channels={"query": LastValue(str), "notes": LastValue(str)},
        input_channels="query",
        output_channels="notes",
    )


@BOTH_PATHS
def test_a_mount_with_no_builder_is_left_unexpanded(path: str) -> None:
    envelope = _extract(_around(_builderless()), path)
    record = _unexpanded(envelope)

    assert _node(envelope.ir.nodes, "sub").subgraph is None
    assert envelope.ir.ir_version == "1.0"
    assert (record.node, record.detail["reason"]) == ("sub", "no-builder")
    assert {w.code for w in envelope.warnings} == {ExtractionWarningCode.CONTRACT_DEFAULTED}


@BOTH_PATHS
def test_a_builder_already_being_read_is_not_entered_again(path: str) -> None:
    """§2's termination rule, keyed by the builder: the root's, and one a level down. A
    ``with_config`` copy is a second object over the same builder, and is the same re-entry."""
    root = _around(_leg().compile(), "leg")
    compiled = root.compile()
    root.add_node("again", compiled)
    root.add_node("copied", compiled.with_config(tags=["a copy"]))

    middle = _leg()
    inner = middle.compile()
    middle.add_node("again", inner)

    at_the_root = _extract(root, path)
    records = at_the_root.disclosures_of(ExtractionDisclosureCode.SUBGRAPH_READ_AS_ONE_NODE)
    assert [(r.node, r.detail["reason"], r.detail["enclosing_carrier"]) for r in records] == [
        ("again", "re-entered", None),
        ("copied", "re-entered", None),
    ]
    assert "an enclosing level of this document (the top level) and is read there" in (
        records[0].message
    )

    beneath = _unexpanded(_extract(_around(inner), path))
    assert (beneath.node, beneath.detail["reason"]) == ("sub/again", "re-entered")
    assert beneath.detail["enclosing_carrier"] == "sub"
    assert "(the level of carrier `sub`) and is read there" in beneath.message


def _refusing_label() -> Any:
    graph = _one_node()
    graph.add_conditional_edges("a", _body("route"), {True: "a", False: END})
    return graph.compile()


def _refusing_collision() -> Any:
    graph = _one_node()
    composed = unicodedata.normalize("NFC", "café")
    decomposed = unicodedata.normalize("NFD", "café")
    graph.add_conditional_edges("a", _body("route"), {composed: "a", decomposed: END})
    return graph.compile()


def _refusing_entry_label() -> Any:
    graph = _one_node(start=False)
    graph.set_conditional_entry_point(_body("route"), {True: "a"})
    return graph.compile()


def _refusing_entry_after_a_router() -> Any:
    graph: StateGraph[Any] = StateGraph(Leg)
    graph.add_node("A", _body("A"))  # read before the entry: it sorts ahead of `__start__`
    graph.add_conditional_edges("A", _body("route"), {"on": "A", "stop": END})
    graph.set_conditional_entry_point(_body("enter"), {True: "A"})
    return graph.compile()


def _refusing_name() -> Any:
    graph = _one_node()
    graph.add_node("", _body("nameless"))
    graph.add_edge("a", "")
    return graph.compile()


def _refusing_target() -> Any:
    graph = _one_node()
    compiled = graph.compile()
    graph.add_conditional_edges("a", _body("route"), {"on": ""})
    return compiled


def _refusing_entry_target() -> Any:
    graph = _one_node()
    compiled = graph.compile()
    graph.add_conditional_edges(START, _body("route"), {"on": ""})
    return compiled


def _refusing_set() -> Any:
    graph = _one_node()
    compiled = graph.compile()
    graph.nodes["a"].ends = frozenset({1, 2})  # type: ignore[assignment]
    return compiled


def _refusing_holder() -> Any:
    class Copied(dict[str, str]):
        def copy(self) -> Any:
            return ("a",)

    graph = _one_node()
    compiled = graph.compile()
    declared: Any = Copied(on="a")
    graph.add_conditional_edges("a", _body("route"), declared)
    return compiled


def _refusing_emptiness() -> Any:
    graph = _one_node()
    compiled = graph.compile()
    graph.nodes.clear()
    return compiled


#: Each refusal a child's reading can end in: the graph, its reason, the path it stands at and,
#: for one over a routing target, the node its message must name (DEC-48 §3.6; DEC-49 §3.6).
REFUSALS: dict[str, tuple[Callable[[], Any], str, str, str | None]] = {
    "label": (_refusing_label, "construct-not-carried", "sub/a", None),
    "label-collision": (_refusing_collision, "label-collision", "sub/a", None),
    "holder": (_refusing_holder, "construct-not-carried", "sub/a", None),
    "entry-label": (_refusing_entry_label, "construct-not-carried", "sub", None),
    "entry-after-a-router": (_refusing_entry_after_a_router, "construct-not-carried", "sub", None),
    "node-name": (_refusing_name, "unrepresentable-node-id", "sub", None),
    "target": (_refusing_target, "unrepresentable-node-id", "sub", "sub/a"),
    "entry-target": (_refusing_entry_target, "unrepresentable-node-id", "sub", None),
    "target-set": (_refusing_set, "unrepresentable-node-id", "sub", "sub/a"),
    "empty": (_refusing_emptiness, "empty-node-set", "sub", None),
}


@pytest.mark.parametrize("name", sorted(REFUSALS))
@BOTH_PATHS
def test_a_child_whose_reading_refuses_leaves_its_parent_extracting(name: str, path: str) -> None:
    """DEC-39 §3.4: the mount is left unexpanded and disclosed ``child-refused`` with the child's
    code and message, the construct named by its full path where it has one and by the carrier's
    where it has none — and no other record of the child's reading is written."""
    make, reason, construct, declared_at = REFUSALS[name]
    envelope = _extract(_around(make()), path)
    record = _unexpanded(envelope)

    assert envelope.ir.ir_version == "1.0"
    assert (record.node, record.detail["reason"]) == ("sub", "child-refused")
    assert (record.detail["child_reason"], record.detail["construct"]) == (reason, construct)
    assert (
        "was not read, because the child's own reading refused at "
        f"`{construct}` (`{reason}`)" in record.message
    )
    assert record.detail["child_message"] in record.message
    if declared_at is not None:
        assert f"`{declared_at}`" in record.message
    assert {w.code for w in envelope.warnings} == {ExtractionWarningCode.CONTRACT_DEFAULTED}
    to_json(envelope).encode("utf-8")


@BOTH_PATHS
def test_a_refused_childs_checkpointer_is_warned_by_nothing(path: str) -> None:
    """DEC-48 §3.1: a record of the child's is written only for a level the document carries, so
    one whose ``checkpointer`` is outside the domain and whose reading refuses is disclosed as
    refused, and that is all."""
    child = _refusing_label()
    child.checkpointer = 1

    envelope = _extract(_around(child), path)

    assert _unexpanded(envelope).detail["reason"] == "child-refused"
    assert _constructs(envelope) == {}


@BOTH_PATHS
def test_a_refusal_two_levels_down_is_the_inner_carriers(path: str) -> None:
    """The outer child still expands; the record stands at the mount that refused, at its full
    path, and names the reads made at that level: the direct-mount read, and that level's own
    discovery, its getter, which finds the same mount (DEC-48 §3.6)."""
    middle = _around(_refusing_label(), "leg", Leg)
    envelope = _extract(_around(middle.compile()), path)
    record = _unexpanded(envelope)

    assert [node.id for node in _child(envelope, "sub").nodes] == ["sub/leg", "sub/plan"]
    assert record.node == "sub/leg"
    assert record.detail["construct"] == "sub/leg/a"
    both = (DIRECT_MOUNT_READ, GET_SUBGRAPHS_READ)
    assert record.detail["reads_performed"] == record.detail["seen_by"] == both
    assert record.message.endswith(LOWER_BOUND)


def test_the_record_names_the_reads_that_saw_the_mount() -> None:
    """The direct-mount read, and — compiled — the getter beside it; the lower bound in the ruled
    words on each; and, on a builder, what having no getter leaves unseen."""
    parent = _around(_builderless())
    on_the_builder = _unexpanded(extract(parent))
    compiled = _unexpanded(extract(parent.compile()))

    assert on_the_builder.detail["seen_by"] == (DIRECT_MOUNT_READ,)
    assert on_the_builder.message.endswith(NO_GETTER_ON_A_BUILDER)
    assert compiled.detail["seen_by"] == (DIRECT_MOUNT_READ, GET_SUBGRAPHS_READ)
    assert compiled.message.endswith(LOWER_BOUND)
    for record in (on_the_builder, compiled):
        assert record.detail["lower_bound"] == LOWER_BOUND
        assert "child_expansion" not in record.detail


@BOTH_PATHS
def test_an_expanded_mount_is_disclosed_by_nothing(path: str) -> None:
    """DEC-36 §3.6 narrowed at DEC-39: the record is for a node whose subgraph the document does
    not carry. Both reads see this one; the document carries it."""
    envelope = _extract(_around(_leg().compile()), path)

    assert envelope.disclosures == ()
    if path == "compiled":
        surfaces = envelope.extracted_from.compiled
        assert surfaces is not None and surfaces.subgraphs == ("sub",)


def test_a_graph_reached_from_a_body_is_not_expanded() -> None:
    """A graph a node body holds is no mount: the builder path's reads see nothing, and the
    compiled path's getter finds it and discloses it with its reason (DEC-39 §3.4)."""
    inner = _leg().compile()

    def calls(state: Any) -> Any:
        _ran("calls")
        return inner.invoke(state)

    parent = _around(calls)

    assert extract(parent).disclosures == ()
    envelope = extract(parent.compile())
    assert envelope.ir.ir_version == "1.0"
    record = _unexpanded(envelope)
    assert record.detail["seen_by"] == (GET_SUBGRAPHS_READ,)
    assert record.detail["reason"] == "reached-from-body"
    assert "child_expansion" not in record.detail


def test_the_direct_mounts_reasons_are_four_of_the_six() -> None:
    """INTROSPECTION-SPEC §4.1's list is closed at six; the two others are a discovery's
    (``test_child_discovery.py``)."""
    assert {reason.value for reason in DIRECT_MOUNT_REASONS} == {
        "no-builder",
        "re-entered",
        "checkpointer-unreadable",
        "child-refused",
    }


@pytest.mark.parametrize(
    ("detail", "refused"),
    [
        ({}, "carries neither"),
        ({"reason": "no-builder", "child_expansion": "later"}, "carries both"),
        ({"reason": "because"}, "no reason a mount is left unexpanded for"),
        ({"reason": 4}, "no reason a mount is left unexpanded for"),
        ({"reason": {"no-builder": 1}}, "no reason a mount is left unexpanded for"),
        ({"reason": "re-entered"}, "lacks \\['enclosing_carrier'\\]"),
        (
            {"reason": "child-refused", "child_reason": "", "child_message": ""},
            "lacks \\['construct'\\]",
        ),
    ],
)
def test_a_subgraph_record_has_one_of_its_two_forms(detail: dict[str, Any], refused: str) -> None:
    with pytest.raises(ValueError, match=refused):
        ExtractionDisclosure(
            code=ExtractionDisclosureCode.SUBGRAPH_READ_AS_ONE_NODE,
            message="a record",
            node="sub",
            detail={"seen_by": (), "interior_not_read": (), "lower_bound": "", **detail},
        )


# ── What is not a refusal of the child's ─────────────────────────────────────────────────


class _Raising(StateGraph[Any]):
    """A builder whose ``edges`` read raises what its instance was told to."""

    raises: BaseException

    @property
    def edges(self) -> Any:
        if (raised := vars(self).get("raises")) is not None:
            raise raised
        return vars(self)["_edges"]

    @edges.setter
    def edges(self, held: Any) -> None:
        vars(self)["_edges"] = held


def _raising(raised: BaseException) -> Any:
    graph = _Raising(Leg)
    graph.add_node("a", _body("a"))
    graph.add_edge(START, "a")
    graph.add_edge("a", END)
    compiled = graph.compile()
    vars(graph)["raises"] = raised
    return compiled


def _typed(reason: ExtractionErrorReason) -> ExtractionError:
    return ExtractionError("planted", reason=reason, object_type="tests:planted")


@pytest.mark.parametrize(
    "raised",
    [
        _typed(ExtractionErrorReason.UNSUPPORTED_OBJECT),
        _typed(ExtractionErrorReason.NO_EXTRACTABLE_SURFACE),
        _typed(ExtractionErrorReason.EXTRACTOR_NOT_REGISTERED),
        RuntimeError("planted"),
        TypeError("planted"),
        AttributeError("planted"),
        NodeRanError("planted"),
    ],
    ids=lambda raised: getattr(getattr(raised, "reason", None), "value", type(raised).__name__),
)
@BOTH_PATHS
def test_an_exception_that_is_no_refusal_of_the_childs_propagates(
    raised: BaseException, path: str
) -> None:
    """DEC-39 §3.4: "only a typed §2 boundary refusal is caught at the mount, never a §4.3 hazard
    or an unexpected exception" — a hazard's refusal is ``no-extractable-surface``. One and two
    levels down, and the armed control beside it: the same graph, raising a refusal of the
    child's own, is left unexpanded."""
    for parent in (
        _around(_raising(raised)),
        _around(_around(_raising(raised), "deep", Leg).compile()),
    ):
        with pytest.raises(type(raised)) as caught:
            _extract(parent, path)
        assert caught.value is raised

    refusal = _typed(ExtractionErrorReason.CONSTRUCT_NOT_CARRIED)
    record = _unexpanded(_extract(_around(_raising(refusal)), path))
    assert record.detail["child_message"] == "planted"


def _name_of_no_string() -> Any:
    graph = _leg()
    compiled = graph.compile()
    graph.nodes[7] = graph.nodes["search"]  # type: ignore[index]
    return compiled


def _names_of_one_form() -> Any:
    graph = _leg()
    for form in ("NFC", "NFD"):
        graph.add_node(unicodedata.normalize(form, "café"), _body("café"))
    return graph.compile()


def _edge_end_of_no_string() -> Any:
    graph = _leg()
    compiled = graph.compile()
    graph.edges.add(("search", 7))  # type: ignore[arg-type]
    return compiled


def _branch_name_of_no_string() -> Any:
    graph = _leg()
    graph.add_conditional_edges("search", _body("route"), ["write"])
    compiled = graph.compile()
    ((_, spec),) = graph.branches["search"].items()
    graph.branches["search"][7] = spec  # type: ignore[index]
    return compiled


def _channel_of_no_string() -> Any:
    graph = _leg()
    compiled = graph.compile()
    graph.channels[7] = LastValue(str)  # type: ignore[index]
    return compiled


def _policy_of_half_an_attempt() -> Any:
    graph = _leg()
    graph.add_node("retry", _body("retry"), retry_policy=RetryPolicy(max_attempts=3.5))  # type: ignore[arg-type]
    return graph.compile()


#: A mounted graph no refusal of §2's stops, and what reading it raises, alone or mounted.
UNREADABLE: dict[str, tuple[Callable[[], Any], type[Exception]]] = {
    "a-node-name-of-no-string": (_name_of_no_string, TypeError),
    "two-node-names-of-one-form": (_names_of_one_form, ValueError),
    "an-edge-end-of-no-string": (_edge_end_of_no_string, TypeError),
    "a-branch-name-of-no-string": (_branch_name_of_no_string, TypeError),
    "a-retry-policy-of-half-an-attempt": (_policy_of_half_an_attempt, ValueError),
}


@pytest.mark.parametrize("name", sorted(UNREADABLE))
@BOTH_PATHS
def test_what_reading_a_child_raises_is_raised_for_its_parent(name: str, path: str) -> None:
    """The class the CHANGELOG names: outside the typed refusals, a graph that mounts another
    raises what extracting the other alone raises. Such a parent extracted before its child was
    read."""
    make, raised = UNREADABLE[name]
    child = make()

    with pytest.raises(raised) as alone:
        extract(child.builder)
    with pytest.raises(raised) as mounted:
        _extract(_around(child), path)
    assert type(mounted.value) is type(alone.value)
    assert not isinstance(mounted.value, ExtractionError)


@BOTH_PATHS
def test_a_childs_channel_of_no_string_is_recorded_at_its_level(path: str) -> None:
    """A mounted graph whose builder holds a channel key that is no ``str`` — which raised
    ``TypeError`` out of ``gebra.extract()``, alone and mounted, until EX-40 — extracts: DEC-50
    §3.9's channel half, at the child's level as at the top level. The key has no entry in the
    child's Σ, and one ``state-key-not-a-string`` names its type, placed at the level ``sub``;
    extracted alone the builder gives the same record with no level."""
    child = _channel_of_no_string()

    alone = extract(child.builder)
    mounted = _extract(_around(child), path)

    (top,) = [w for w in alone.warnings if w.detail.get("construct") == "state-key-not-a-string"]
    assert top.detail["location"] == {"mapping": "builder.channels", "key_type": "builtins:int"}
    assert "level" not in top.detail
    (record,) = [
        w for w in mounted.warnings if w.detail.get("construct") == "state-key-not-a-string"
    ]
    assert record.detail["location"] == top.detail["location"]
    assert record.detail["level"] == "sub"
    assert record.message == f"{top.message} (in the graph that node `sub` mounts)"
    (carrier,) = [node for node in mounted.ir.nodes if node.id == "sub"]
    assert carrier.subgraph is not None
    assert alone.ir.state is not None and carrier.subgraph.state == alone.ir.state


@BOTH_PATHS
def test_an_extraction_imports_nothing_of_its_own(
    path: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The expansion runs on the modules its extraction was loaded with. A test run inside another
    drops ``gebra.extraction`` from ``sys.modules`` while ``gebra.extract`` stays bound, and a
    module imported afresh by then is a second copy, whose records the first one's envelope
    refuses."""
    workflow = _around(_leg().compile())
    for name in [name for name in sys.modules if name.startswith("gebra.extraction")]:
        monkeypatch.delitem(sys.modules, name)

    envelope = _extract(workflow, path)

    assert _child(envelope, "sub").nodes
    assert [name for name in sys.modules if name.startswith("gebra.extraction")] == []


# ── An unchanged source, re-extracted ────────────────────────────────────────────────────


@BOTH_PATHS
def test_the_older_documents_bytes_are_the_newer_ones_down_projection(path: str) -> None:
    """DEC-39 §3.7: a re-extraction that only gained children is a pure format migration. The
    older document is what an unexpanded mount still writes."""
    opaque = _leg().compile()
    del vars(opaque)["builder"]
    older = _extract(_around(opaque), path).ir
    newer = _extract(_around(_leg().compile()), path).ir

    assert (older.ir_version, newer.ir_version) == ("1.0", "1.2")
    assert older != newer
    assert _migrated_back(newer) == canonical_bytes(older)
