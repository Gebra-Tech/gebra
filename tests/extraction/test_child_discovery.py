"""Child expansion on the compiled path, and subgraph discovery at every level (IR 1.2).

Normative authority: INTROSPECTION-SPEC §3 row (iv), §4.1's subgraph bullet, §4.3 rule 2 and §8, as
DEC-39 §3.4 ruled them, with DEC-48 §3.3, §3.4 and §3.6. One section per rule: the compiled path's
child is the builder path's, and an asked-for cross-check compares each expanded level with the
part of its drawing that shows it; what discovery can and cannot see — the lower bound; a mount
that is a ``PregelProtocol`` and no ``Pregel``; the drawing gate at a child level, over the routes
EX-13 arms at the top; and a child level's own discovery, on the builder path and the compiled one.

The graphs are built and compiled inside the tests, and every node body and router in them raises
after recording itself (``test_child_expansion``'s :data:`RAN`, which every test ends by finding
empty) — a body that holds a graph raises before the line that reaches it. Every object whose calls
a test counts records into :data:`CALLED` only while armed — around ``gebra.extract()`` — and each
such test shows its recorder armed in the same test, by calling it. EX-13's route objects record
into ``sentinel_compiled.TRIPPED`` before they act, and their test makes the drawing that reaches
them itself, as the control. What a protocol mount is read for through its own attribute access is
``test_child_tripwires.py``'s ledger.
"""

from __future__ import annotations

import functools
import json
from collections.abc import Callable, Iterator
from typing import Any, cast

import pytest
from langgraph.channels.last_value import LastValue
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.pregel import NodeBuilder, Pregel
from langgraph.pregel._read import PregelNode
from langgraph.pregel.protocol import PregelProtocol

from gebra import extract
from gebra.extraction import (
    ExtractionDisclosure,
    ExtractionDisclosureCode,
    ExtractionEnvelope,
    ExtractionWarningCode,
)
from gebra.extraction.disclosures import (
    DIRECT_MOUNT_READ,
    GET_SUBGRAPHS_READ,
    LOWER_BOUND,
    NO_GETTER_ON_A_BUILDER,
    NODE_SUBGRAPHS_READ,
    LevelReads,
    UnexpandedMount,
    UnexpandedReason,
    getter_unreadable,
    getter_withheld,
    unexpanded_mount_disclosures,
)
from gebra.extraction.envelope import CompiledSurfaces, CrossCheck
from gebra.ir.canonical import canonical_bytes
from gebra.ir.models import Subgraph, WorkflowIR
from tests.extraction.test_child_expansion import (
    RAN,
    Leg,
    _around,
    _body,
    _leg,
    _ran,
    samples,  # noqa: F401 - the census fixture, used by name
)
from tests.extraction.test_cross_check_census import EXCLUDED, OUTCOMES
from tests.sample_workflows import conformance
from tests.sample_workflows import sentinel_compiled as sc

#: What an object a test counts the reads of has recorded while armed.
CALLED: list[str] = []
_armed = {"on": False}


@pytest.fixture(autouse=True)
def _nothing_runs() -> Iterator[None]:
    RAN.clear()
    CALLED.clear()
    sc.TRIPPED.clear()
    yield
    assert RAN == []
    assert sc.TRIPPED == []


def _called(name: str) -> None:
    if _armed["on"]:
        CALLED.append(name)


def _counted(workflow: Any, **keywords: Any) -> tuple[ExtractionEnvelope, list[str]]:
    """``workflow`` extracted with every recorder armed, and what they recorded."""
    CALLED.clear()
    _armed["on"] = True
    try:
        envelope = extract(workflow, **keywords)
    finally:
        _armed["on"] = False
    seen = list(CALLED)
    CALLED.clear()
    return envelope, seen


def _armed_call(call: Callable[[], object]) -> list[str]:
    """What ``call`` records with the recorders armed — the control a ledger needs beside it."""
    CALLED.clear()
    _armed["on"] = True
    try:
        call()
    except _ForeignCalled:
        pass
    finally:
        _armed["on"] = False
    seen = list(CALLED)
    CALLED.clear()
    return seen


# ── Where a graph is mounted ─────────────────────────────────────────────────────────────

#: How deep a mount stands, and whether the graph handed in is a builder or compiled.
PLACES: dict[str, tuple[int, str]] = {
    "one-down-builder": (1, "builder"),
    "one-down-compiled": (1, "compiled"),
    "two-down-builder": (2, "builder"),
    "two-down-compiled": (2, "compiled"),
}
EVERYWHERE = pytest.mark.parametrize("place", sorted(PLACES))
BOTH_PATHS = pytest.mark.parametrize("path", ("builder", "compiled"))


def _placed(bound: Any, place: str) -> Any:
    """The graph to extract: ``bound`` as the node ``sub``, or as ``sub``'s node ``leg``."""
    depth, path = PLACES[place]
    parent = _around(bound) if depth == 1 else _around(_around(bound, "leg", Leg).compile())
    return parent.compile() if path == "compiled" else parent


def _carrier(place: str) -> str:
    """The full path of the node ``bound`` is mounted as."""
    return "sub" if PLACES[place][0] == 1 else "sub/leg"


def _within(place: str) -> str | None:
    """The carrier of the level the mount stands at, ``None`` for the top level."""
    return None if PLACES[place][0] == 1 else "sub"


def _subgraph_records(envelope: ExtractionEnvelope) -> dict[str, ExtractionDisclosure]:
    found = envelope.disclosures_of(ExtractionDisclosureCode.SUBGRAPH_READ_AS_ONE_NODE)
    records = {str(record.node): record for record in found}
    assert len(records) == len(found)
    return records


def _levels(envelope: ExtractionEnvelope) -> dict[str, CompiledSurfaces]:
    levels = envelope.extracted_from.child_levels
    assert levels is not None
    return levels


def _level_check(envelope: ExtractionEnvelope, carrier: str) -> CrossCheck:
    check = _levels(envelope)[carrier].cross_check
    assert check is not None
    return check


def _top_check(envelope: ExtractionEnvelope) -> CrossCheck:
    compiled = envelope.extracted_from.compiled
    assert compiled is not None and compiled.cross_check is not None
    return compiled.cross_check


def _divergences(envelope: ExtractionEnvelope) -> list[Any]:
    return list(envelope.warnings_of(ExtractionWarningCode.BUILDER_COMPILED_DIVERGENCE))


def _without_top_runtime(ir: WorkflowIR) -> bytes:
    return canonical_bytes(WorkflowIR.model_validate({**dict(ir), "runtime": None}))


# ── The compiled path's child is the builder path's ──────────────────────────────────────


@pytest.mark.parametrize(
    "build", [conformance.build_subgraph, conformance.build_subgraph_nested], ids=["one", "two"]
)
def test_the_compiled_document_of_a_subgraph_golden_is_the_builders(
    build: Callable[[], StateGraph[Any]],
) -> None:
    """INTROSPECTION-SPEC §4.1: the child is a compiled object on both paths, so the two
    documents of one source carry it byte for byte — and an asked-for cross-check finds every
    level the same, or names the level it does not."""
    builder = build()
    from_builder = extract(builder).ir
    asked = extract(builder.compile(), cross_check=True)

    assert from_builder.nodes == asked.ir.nodes
    assert canonical_bytes(from_builder) == _without_top_runtime(asked.ir)
    assert _top_check(asked).performed
    for record in _divergences(asked):
        assert record.detail.get("level") in _levels(asked)
    for carrier in _levels(asked):
        check = _level_check(asked, carrier)
        assert check.requested and (check.performed or check.declined is not None)


@pytest.mark.parametrize("name", sorted(set(OUTCOMES) - set(EXCLUDED)))
def test_every_sample_graph_mounted_is_one_child_on_both_paths(
    name: str,
    samples: dict[str, Callable[[], object]],  # noqa: F811 - the fixture
) -> None:
    """Over the cross-check census's sample graphs, each mounted as a child: the builder path's
    document and the compiled path's are one, but for the top level's own ``runtime``; and, asked
    for, a comparison of the child's level finds no difference the graph extracted alone does
    not find of itself — the drawing shows that level as it shows the graph alone."""
    made: Any = samples[name]()
    child = made.compile() if isinstance(made, StateGraph) else made
    parent = _around(child)
    compiled = parent.compile()
    sc.TRIPPED.clear()  # building and compiling may record; what the extractions record is read below

    from_builder = extract(parent).ir
    asked = extract(compiled, cross_check=True)
    alone = extract(child, cross_check=True)
    # Read here, not by the autouse fixture: the census fixture restores every sample ledger,
    # this one included, before that fixture runs.
    assert [call for call in sc.TRIPPED if not call.startswith("ValueType")] == [], sc.TRIPPED

    assert canonical_bytes(from_builder) == _without_top_runtime(asked.ir)
    if "sub" not in (asked.extracted_from.child_levels or {}):
        return
    level = [r for r in _divergences(asked) if r.detail.get("level") == "sub"]
    own = _divergences(alone)
    assert len(level) <= len(own) <= 1
    for record in level:
        theirs = json.loads(json.dumps(own[0].detail["delta"]))
        found = json.loads(json.dumps(record.detail["delta"]))
        assert found, record
        for member, ids in found.items():
            assert ids == _under_sub(theirs[member]), (member, ids, theirs)


def _under_sub(held: Any) -> Any:
    """Ids — or lists of them — as a level mounted at ``sub`` writes them."""
    return [_under_sub(one) for one in held] if isinstance(held, list) else f"sub/{held}"


def _moved_after_compile() -> Any:
    """A child whose builder gained a node and an edge after it was compiled (``sc``'s seeded
    divergence, one level down): the builder reading carries both, the drawing neither."""
    child = _leg().compile()
    child.builder.add_node("late", _body("late"))
    child.builder.add_edge("search", "late")
    return child


@pytest.mark.parametrize("depth", [1, 2])
def test_a_child_level_that_moved_after_compile_diverges_naming_its_level(depth: int) -> None:
    """§4.3 rule 2's MAY, taken: the drawn interior of an expanded child is compared with that
    child's level, and a difference is one ``builder-compiled-divergence`` naming the level
    (DEC-48 §3.3), its ids full paths; the top level agrees with its drawing, and the IR keeps the
    builder reading."""
    child = _moved_after_compile()
    parent = _around(child) if depth == 1 else _around(_around(child, "leg", Leg).compile())
    carrier = "sub" if depth == 1 else "sub/leg"

    envelope = extract(parent.compile(), cross_check=True)

    (record,) = _divergences(envelope)
    assert record.detail["level"] == carrier
    assert record.message.endswith(f"(in the graph that node `{carrier}` mounts)")
    assert record.detail["delta"] == {
        "nodes_only_in_builder": (f"{carrier}/late",),
        "edges_only_in_builder": ((f"{carrier}/search", f"{carrier}/late"),),
    }
    # The drawing trims this level's two sentinels, so its entry and finish were not compared, and
    # neither reading writes them.
    assert record.detail["compared"] == ("edges", "nodes")
    assert set(record.detail["builder"]) == set(record.detail["compiled"]) == {"edges", "nodes"}
    assert _top_check(envelope).performed
    assert _level_check(envelope, carrier).performed
    assert f"{carrier}/late" in {node.id for node in _carried(envelope, carrier).nodes}
    assert _divergences(extract(parent.compile())) == []


def _carried(envelope: ExtractionEnvelope, carrier: str) -> Subgraph:
    nodes = envelope.ir.nodes
    level: Subgraph | None = None
    path = carrier.split("/")
    for depth in range(len(path)):
        (level,) = (node.subgraph for node in nodes if node.id == "/".join(path[: depth + 1]))
        assert level is not None
        nodes = level.nodes
    assert level is not None
    return level


def _entered_late() -> Any:
    """A child whose builder gained a second START edge after it was compiled: its one START edge
    when compiled is one the drawing trims when it splices the level in."""
    child = _leg().compile()
    child.builder.add_edge(START, "write")
    return child


def _narrowed_late() -> Any:
    """A child entered by a router, whose declared targets were narrowed after it was compiled:
    its drawing keeps the level's ``__start__``, with an edge to each target it was compiled
    with."""
    graph: StateGraph[Any] = StateGraph(Leg)
    graph.add_node("search", _body("search"))
    graph.add_node("write", _body("write"))
    graph.add_conditional_edges(START, _body("entry"), {"s": "search", "w": "write"})
    graph.add_edge("search", END)
    graph.add_edge("write", END)
    child = graph.compile()
    branches = child.builder.branches[START]
    (name,) = branches
    branches[name] = branches[name]._replace(ends={"s": "search"})
    return child


def test_a_sentinel_the_drawing_trims_is_not_compared() -> None:
    """§8's row: a trimmed sentinel is an expected delta. LangGraph trims a spliced level's
    ``__start__`` where it has one edge, so a plain child's ``entry`` is not compared — its added
    entry diverges nowhere — while a router's entry keeps it, and is compared."""
    plain = extract(_around(_entered_late()).compile(), cross_check=True)
    kept = extract(_around(_narrowed_late()).compile(), cross_check=True)

    assert _carried(plain, "sub").entry == ("sub/search", "sub/write")
    assert _level_check(plain, "sub").performed
    assert _divergences(plain) == []
    assert _carried(kept, "sub").entry == "sub/search"
    assert _level_check(kept, "sub").performed
    (record,) = _divergences(kept)
    assert record.detail["delta"] == {"entry_only_in_compiled": ("sub/write",)}
    assert record.detail["level"] == "sub"
    # Both of this level's sentinels are kept (two edges enter its END), so all four members were
    # compared, and the readings are written whole, as at the top level.
    assert "compared" not in record.detail
    assert record.detail["compiled"]["entry"] == ("sub/search", "sub/write")


def test_a_level_the_drawing_does_not_show_is_declined_and_says_why() -> None:
    """A child compiled with ``checkpointer=False`` is expanded by the direct-mount read, but the
    getter skips it, so the drawing does not splice it in: its level's record is declined with
    that reason and nothing is compared — the top level still is."""
    envelope = extract(_around(_leg().compile(checkpointer=False)).compile(), cross_check=True)

    check = _level_check(envelope, "sub")
    assert not check.performed and check.requested
    assert check.declined is not None and "does not show this level's interior" in check.declined
    assert _top_check(envelope).performed


@pytest.mark.drawing_gate_tripwire
def test_a_drawing_not_taken_declines_every_level_with_its_reason() -> None:
    """The gate declines the one drawing at the level holding a hazard; every level's record says
    the drawing it would be compared with was not taken, and why."""
    child = _leg().compile(checkpointer=sc.ArmedSaver())
    envelope = extract(_around(child).compile(), cross_check=True)

    top = _top_check(envelope)
    assert top.requested and not top.performed and top.declined is not None
    assert "the subgraph at 'sub'" in top.declined
    check = _level_check(envelope, "sub")
    assert not check.performed and check.declined is not None
    assert check.declined.endswith(top.declined)
    assert sc.TRIPPED == []
    # The barred read, made by the test: the drawing the gate declined reaches the saver here.
    with pytest.raises(sc.ChannelSentinelError):
        _around(child).compile().get_graph(xray=True)
    assert "ArmedSaver.get_next_version" in sc.TRIPPED, sc.TRIPPED
    sc.TRIPPED.clear()


def test_a_level_with_a_dynamic_edge_declines_its_own_comparison() -> None:
    """As the top level does: a ``dynamic`` edge declares no target for the drawn edges to be
    compared with, so the level that carries it is declined, naming it."""
    child: StateGraph[Any] = StateGraph(Leg)
    child.add_node("search", _body("search"))
    child.add_node("write", _body("write"))
    child.add_edge(START, "search")
    child.add_conditional_edges("search", _body("route"))
    child.add_edge("write", END)

    envelope = extract(_around(child.compile()).compile(), cross_check=True)

    check = _level_check(envelope, "sub")
    assert not check.performed and check.declined is not None
    assert check.declined.startswith("the level of carrier `sub` carries a `kind: dynamic` edge")
    assert _top_check(envelope).performed


def test_a_cross_check_not_asked_for_is_recorded_so_at_every_level() -> None:
    """DEC-47: not asked, no drawing and no comparison at any level, and each level's record says
    so; the builder path, which has no compiled object at its top, writes none."""
    parent = _around(_around(_leg().compile(), "leg", Leg).compile())
    compiled = extract(parent.compile())
    builder = extract(parent)

    for carrier in ("sub", "sub/leg"):
        check = _level_check(compiled, carrier)
        assert (check.requested, check.performed, check.declined) == (False, False, None)
        assert _levels(builder)[carrier].cross_check is None


# ── What discovery sees, and the lower bound ─────────────────────────────────────────────


@EVERYWHERE
def test_a_child_compiled_with_no_checkpointing_is_expanded_and_no_getter_finds_it(
    place: str,
) -> None:
    """A1-D36: ``checkpointer=False`` hides a child from ``get_subgraphs()`` and not from the
    direct-mount read, which expands it on both paths; no discovery records it, and no record is
    written for it."""
    envelope = extract(_placed(_leg().compile(checkpointer=False), place))
    carrier = _carrier(place)

    assert [node.id for node in _carried(envelope, carrier).nodes] == [
        f"{carrier}/search",
        f"{carrier}/write",
    ]
    assert envelope.disclosures == ()
    within = _within(place)
    if within is not None:
        assert _levels(envelope)[within].subgraphs == ()
    elif PLACES[place][1] == "compiled":
        compiled = envelope.extracted_from.compiled
        assert compiled is not None and compiled.subgraphs == ()


def _builderless_parent(*bound: tuple[str, Any]) -> Pregel[Any, Any, Any, Any]:
    """A hand-built ``Pregel`` — no builder — whose nodes are bound to compiled graphs."""
    nodes: dict[str, PregelNode | NodeBuilder] = {
        name: NodeBuilder().subscribe_only("query").do(graph).write_to(f"out_{name}")
        for name, graph in bound
    }
    channels: dict[str, Any] = {"query": LastValue(str)}
    channels.update({f"out_{name}": LastValue(str) for name, _ in bound})
    return Pregel(
        nodes=nodes, channels=channels, input_channels="query", output_channels="out_shown"
    )


def test_under_a_builderless_parent_an_unchecked_child_is_seen_by_no_read() -> None:
    """§4.3 rule 4: no builder, so no direct-mount read, and nothing expanded — the getter's
    parents are each ``compiled-only``. A child compiled with ``checkpointer=False`` is visible
    to no read there: no provenance names it and no record is written for it, which the
    lower-bound sentence every record carries states of this path in terms (DEC-39 §3.4)."""
    workflow = _builderless_parent(
        ("hidden", _leg().compile(checkpointer=False)), ("shown", _leg().compile())
    )
    envelope = extract(workflow)

    compiled = envelope.extracted_from.compiled
    assert compiled is not None and compiled.subgraphs == ("shown",)
    (record,) = envelope.disclosures
    assert record.node == "shown"
    assert record.detail["reason"] == "compiled-only"
    assert record.detail["seen_by"] == record.detail["reads_performed"] == (GET_SUBGRAPHS_READ,)
    assert record.detail["lower_bound"] == LOWER_BOUND
    assert "every `checkpointer=False` child is" in LOWER_BOUND
    assert "on the compiled-only path" in LOWER_BOUND
    assert record.message.endswith(LOWER_BOUND)
    assert "(compiled-only)" in record.message
    assert all(node.subgraph is None for node in envelope.ir.nodes)


# ── A mount that is a PregelProtocol and no Pregel ───────────────────────────────────────


class _ForeignCalled(BaseException):
    """A method of the foreign protocol implementation ran — so no ``except Exception`` hides it."""


def _foreign_method(name: str, default: Any) -> Callable[..., Any]:
    def method(self: Any, *args: Any, **kwargs: Any) -> Any:
        if _armed["on"]:
            CALLED.append(name)
            raise _ForeignCalled(name)
        return default

    method.__name__ = name
    return method


#: The machinery of attribute access and construction, which ``isinstance`` and the class itself
#: use; every other method the protocol's classes define is the fixture's own.
_NOT_METHODS = frozenset(
    {
        "__init__", "__new__", "__init_subclass__", "__class_getitem__", "__subclasshook__",
        "__getattribute__", "__getattr__", "__setattr__", "__delattr__", "__dir__",
        "__reduce__", "__reduce_ex__", "__sizeof__", "__getstate__", "__setstate__",
    }
)  # fmt: skip

#: The hooks a reader could reach without naming a method: truth, length, iteration, comparison,
#: hashing, rendering, calling and indexing — each records and raises too, with a harmless
#: answer while disarmed so the graph around it can be built and compiled.
_HOOKS: dict[str, Any] = {
    "__bool__": True,
    "__len__": 1,
    "__iter__": iter(()),
    "__contains__": False,
    "__getitem__": None,
    "__call__": None,
    "__eq__": NotImplemented,
    "__ne__": NotImplemented,
    "__hash__": 0,
    "__repr__": "<Foreign>",
    "__str__": "Foreign",
    "__format__": "Foreign",
}


def _foreign_class() -> type:
    names = {
        name
        for klass in PregelProtocol.__mro__
        if klass is not object
        for name, value in vars(klass).items()
        if callable(value) and name not in _NOT_METHODS
    }
    namespace: dict[str, Any] = {name: _foreign_method(name, None) for name in sorted(names)}
    namespace.update({name: _foreign_method(name, value) for name, value in _HOOKS.items()})
    namespace["get_subgraphs"] = _foreign_method("get_subgraphs", ())
    foreign: Any = type("ForeignProtocol", (PregelProtocol,), namespace)
    foreign.__abstractmethods__ = frozenset()
    return cast("type", foreign)


#: A builderless ``PregelProtocol`` implementation that is no ``Pregel`` — the ``RemoteGraph``
#: shape (INTROSPECTION-SPEC §1 rule 4): every method its classes define records and raises.
ForeignProtocol = _foreign_class()

#: Every method of the fixture, each of which an armed control calls.
FOREIGN_METHODS = tuple(
    sorted(
        name
        for name, value in vars(ForeignProtocol).items()
        if callable(value) and name not in _NOT_METHODS
    )
)


@EVERYWHERE
def test_a_foreign_protocol_mount_is_no_builder_and_none_of_its_methods_runs(place: str) -> None:
    """DEC-39 §3.4: the direct-mount read's protocol form finds it, and it is left unexpanded as
    ``no-builder`` on both paths, never expanded and never extracted compiled-only; through the
    whole extraction, asked for the cross-check or not, none of its methods runs. Armed control:
    each of them records when the test calls it."""
    foreign = ForeignProtocol()
    workflow = _placed(foreign, place)
    carrier = _carrier(place)

    envelope, seen = _counted(workflow)
    asked = _counted(workflow, cross_check=True)[1] if PLACES[place][1] == "compiled" else []

    assert seen == asked == []
    record = _subgraph_records(envelope)[carrier]
    assert record.detail["reason"] == "no-builder"
    assert DIRECT_MOUNT_READ in record.detail["seen_by"]
    assert envelope.ir.ir_version == ("1.0" if PLACES[place][0] == 1 else "1.2")
    for name in FOREIGN_METHODS:
        method: Callable[..., object] = getattr(type(foreign), name)
        assert _armed_call(functools.partial(method, foreign)) == [name]


@pytest.mark.drawing_gate_tripwire
def test_a_foreign_protocol_mount_declines_the_drawing() -> None:
    """Route 6 of EX-13 at a child: the gate's key refuses a level that is no ``Pregel`` by its
    type before anything of it is called, so the asked-for drawing is declined, and the getter it
    would have asked is withheld — the discovery reads the parent's nodes instead."""
    foreign = ForeignProtocol()
    envelope, seen = _counted(_around(foreign).compile(), cross_check=True)

    assert seen == []
    top = _top_check(envelope)
    assert top.requested and not top.performed and top.declined is not None
    assert "the subgraph at 'sub' is not a `langgraph" in top.declined
    record = _subgraph_records(envelope)["sub"]
    assert record.detail["seen_by"] == (DIRECT_MOUNT_READ, NODE_SUBGRAPHS_READ)
    for name in FOREIGN_METHODS:
        method: Callable[..., object] = getattr(ForeignProtocol, name)
        assert _armed_call(functools.partial(method, foreign)) == [name]


def test_the_reasons_are_the_six_of_introspection_spec_4_1() -> None:
    """§4.1's closed list, in its order: the direct mount's four and the discovery's two."""
    assert [reason.value for reason in UnexpandedReason] == [
        "no-builder",
        "reached-from-body",
        "re-entered",
        "compiled-only",
        "child-refused",
        "checkpointer-unreadable",
    ]


def test_every_record_this_build_writes_carries_its_reason(
    samples: dict[str, Callable[[], object]],  # noqa: F811 - the fixture
) -> None:
    """DEC-48 §3.4: a 1.2 emitter's record carries its ``reason`` and never the pointer to child
    expansion, whatever the document's stamp — over every sample graph, mounted and alone, on both
    paths. The record model keeps §8's other form, the pointer of 1.0/1.1 output, so a record in
    the shape ``gebra`` 0.2.0 wrote still validates; it refuses a record in both forms or in
    neither, and a reason that is none of the six."""
    from pydantic import ValidationError

    seen = 0
    for name in sorted(set(OUTCOMES) - set(EXCLUDED)):
        made: Any = samples[name]()
        child = made.compile() if isinstance(made, StateGraph) else made
        for workflow in (child, _around(child), _around(child).compile()):
            for record in _subgraph_records(extract(workflow)).values():
                assert record.detail["reason"] in {reason.value for reason in UnexpandedReason}
                assert "child_expansion" not in record.detail
                seen += 1
    assert seen > 0

    detail = {
        "seen_by": (GET_SUBGRAPHS_READ,),
        "reads_performed": (DIRECT_MOUNT_READ, GET_SUBGRAPHS_READ),
        "interior_not_read": ("nodes", "edges", "entry", "finish", "state"),
        "lower_bound": LOWER_BOUND,
    }
    code = ExtractionDisclosureCode.SUBGRAPH_READ_AS_ONE_NODE
    older = {**detail, "child_expansion": "the named ir 1.x feature of DEC-19's design register"}
    assert (
        "reason" not in ExtractionDisclosure(code=code, message="m", node="a", detail=older).detail
    )
    with pytest.raises(ValidationError, match="carries neither"):
        ExtractionDisclosure(code=code, message="m", node="a", detail=detail)
    with pytest.raises(ValidationError, match="carries both"):
        ExtractionDisclosure(
            code=code,
            message="m",
            node="a",
            detail={**older, "reason": "reached-from-body"},
        )
    with pytest.raises(ValidationError, match="the six codes"):
        ExtractionDisclosure(
            code=code, message="m", node="a", detail={**detail, "reason": "child-expansion"}
        )
    carries: dict[UnexpandedReason, dict[str, Any]] = {
        UnexpandedReason.RE_ENTERED: {"enclosing_carrier": None},
        UnexpandedReason.CHILD_REFUSED: {
            "child_reason": "c",
            "child_message": "m",
            "construct": "a",
        },
    }
    for reason in UnexpandedReason:
        extra = carries.get(reason, {})
        ExtractionDisclosure(
            code=code, message="m", node="a", detail={**detail, "reason": reason.value, **extra}
        )


def test_a_mount_only_a_discovery_finds_must_be_among_what_it_found() -> None:
    """An emitter's inconsistency, never a workflow's: ``reached-from-body`` or ``compiled-only``
    for a node the level's discovery did not report, or a discovery named that did not run."""
    found = LevelReads(
        performed=(DIRECT_MOUNT_READ, GET_SUBGRAPHS_READ),
        discovered=frozenset({"a"}),
        discovered_by=GET_SUBGRAPHS_READ,
    )
    for reason in (UnexpandedReason.REACHED_FROM_BODY, UnexpandedReason.COMPILED_ONLY):
        with pytest.raises(ValueError, match="did not find it"):
            unexpanded_mount_disclosures([UnexpandedMount("b", reason)], top=found)
        (record,) = unexpanded_mount_disclosures([UnexpandedMount("a", reason)], top=found)
        assert record.detail["seen_by"] == (GET_SUBGRAPHS_READ,)
    with pytest.raises(ValueError, match="did not run"):
        unexpanded_mount_disclosures(
            [], top=LevelReads(performed=(DIRECT_MOUNT_READ,), discovered_by=GET_SUBGRAPHS_READ)
        )


# ── The drawing gate at a child level: EX-13's routes ────────────────────────────────────


def _armed_cache_child() -> Any:
    return sc.build_armed_cache_policy_graph()


#: EX-13's routes 1–6 (A1-D19), each armed on a graph mounted as a child, and the words the
#: gate's reason gives it. Routes 1–3 hold a builder, so their level is expanded; 4 and 5 are
#: hand-built ``Pregel`` objects and 6 a protocol implementation, left unexpanded.
#: What each route's armed object records first when a drawing reaches it (``sentinel_compiled``).
ROUTE_RECORDS = {
    "1-channel": "ArmedChannel.from_checkpoint",
    "2-checkpointer": "ArmedSaver.get_next_version",
    "3-cache-key": "armed_cache_key",
    "4-write-mapper": "armed_mapper",
    "5-root-constructor": "ArmedRootValueType.__init__",
}

ROUTES: dict[str, tuple[Callable[[], Any], str]] = {
    "1-channel": (sc.build_armed_channel_graph, "channel class"),
    "2-checkpointer": (sc.build_armed_checkpointer_graph, "checkpointer"),
    "3-cache-key": (_armed_cache_child, "cache key function"),
    "4-write-mapper": (sc.build_armed_mapper_pregel, "write mapper"),
    "5-root-constructor": (sc.build_armed_root_pregel, "constructor"),
    "6-network": (ForeignProtocol, "is not a `langgraph.pregel.Pregel`"),
}


@pytest.mark.parametrize("route", sorted(ROUTES))
@pytest.mark.parametrize("depth", [1, 2])
@pytest.mark.drawing_gate_tripwire
def test_every_route_a_childs_drawing_could_take_is_gated(route: str, depth: int) -> None:
    """DEC-19 Ruling 3 at every recursion level: with the route armed one or two levels down, an
    asked-for cross-check is declined, naming the level, before anything is drawn — and each
    child level's record says the drawing was not taken; a default extraction, on either path,
    reaches none of it either. Every armed object records before it acts (``sc.TRIPPED``, which
    the fixture finds empty). Armed control, in the same test: the drawing the gate declined, made
    by the test itself, reaches the route's object at that depth — for the protocol implementation,
    each of its methods called by the test."""
    factory, words = ROUTES[route]
    child = factory()
    parent = _around(child) if depth == 1 else _around(_around(child, "leg", Leg).compile())
    carrier = "sub" if depth == 1 else "sub/leg"

    asked, seen = _counted(parent.compile(), cross_check=True)
    default = extract(parent.compile())
    on_the_builder = extract(parent)

    assert seen == []
    top = _top_check(asked)
    assert top.requested and not top.performed and top.declined is not None
    assert f"the subgraph at '{carrier.replace('/', '|')}'" in top.declined
    assert words in top.declined
    for level in (asked.extracted_from.child_levels or {}).values():
        assert level.cross_check is not None and not level.cross_check.performed
    for envelope in (asked, default, on_the_builder):
        assert _divergences(envelope) == []
    assert sc.TRIPPED == []

    if route == "6-network":
        for name in FOREIGN_METHODS:
            method: Callable[..., object] = getattr(ForeignProtocol, name)
            assert _armed_call(functools.partial(method, child)) == [name]
        return
    # The barred read, made by the test: the drawing the gate declined reaches the route here.
    with pytest.raises(sc.ChannelSentinelError):
        parent.compile().get_graph(xray=True)
    assert ROUTE_RECORDS[route] in sc.TRIPPED, sc.TRIPPED
    sc.TRIPPED.clear()


# ── A child level's own discovery ────────────────────────────────────────────────────────


def _holding() -> Any:
    """A compiled graph one of whose nodes holds another graph in its body — no mount."""
    held = _leg().compile()

    def hold(state: Any) -> Any:
        _ran("hold")
        return held.invoke(state)

    return _around(hold, "hold", Leg).compile()


@EVERYWHERE
def test_a_child_levels_discovery_finds_a_graph_held_in_a_node_body(place: str) -> None:
    """DEC-48 §3.6: every expanded child is a compiled object, so its level has a discovery of its
    own, on the builder path as on the compiled one. A graph a node of that level holds in its
    body is no mount: the getter finds it, the record is ``reached-from-body`` at its full path,
    naming the reads made at that level, and the level's provenance record lists the parent."""
    envelope = extract(_placed(_holding(), place))
    carrier = _carrier(place)
    parent = f"{carrier}/hold"

    record = _subgraph_records(envelope)[parent]
    assert record.detail["reason"] == "reached-from-body"
    assert record.detail["seen_by"] == (GET_SUBGRAPHS_READ,)
    assert record.detail["reads_performed"] == (DIRECT_MOUNT_READ, GET_SUBGRAPHS_READ)
    assert record.message.endswith(LOWER_BOUND)
    assert _levels(envelope)[carrier].subgraphs == (parent,)
    assert _carried(envelope, carrier) is not None


def test_a_graph_held_in_a_body_at_the_top_is_reached_from_body() -> None:
    """At the top of the compiled path the getter's parents are reasoned the same way; a builder
    handed in has no getter at its top, so there nothing sees it, and its record says so of
    every other mount."""
    compiled = extract(_holding())
    builder = extract(_holding().builder)

    record = _subgraph_records(compiled)["hold"]
    assert record.detail["reason"] == "reached-from-body"
    assert record.detail["seen_by"] == (GET_SUBGRAPHS_READ,)
    assert builder.disclosures == ()
    assert NO_GETTER_ON_A_BUILDER.startswith("On an uncompiled builder")


class _ForeignLevel(CompiledStateGraph[Any, Any, Any, Any]):
    """A user subclass — a foreign level to INTROSPECTION-SPEC §1 rule 3's key — whose two getters
    and truth hook record: each stub records and does nothing else."""

    def get_subgraphs(self, *args: Any, **kwargs: Any) -> Any:
        _called("get_subgraphs")
        return iter(())

    def get_graph(self, *args: Any, **kwargs: Any) -> Any:
        _called("get_graph")

    def __bool__(self) -> bool:
        _called("__bool__")
        return True


class _ForeignLength(CompiledStateGraph[Any, Any, Any, Any]):
    """As :class:`_ForeignLevel`, its truth read through ``__len__``: it defines no ``__bool__``."""

    def get_subgraphs(self, *args: Any, **kwargs: Any) -> Any:
        _called("get_subgraphs")
        return iter(())

    def get_graph(self, *args: Any, **kwargs: Any) -> Any:
        _called("get_graph")

    def __len__(self) -> int:
        _called("__len__")
        return 1


@pytest.mark.parametrize("cls", [_ForeignLevel, _ForeignLength], ids=["bool", "len"])
@EVERYWHERE
def test_a_foreign_child_level_is_discovered_with_no_call(cls: type, place: str) -> None:
    """DEC-48 §4: a foreign child level whose ``get_subgraphs``, ``get_graph``, ``__bool__`` and
    ``__len__`` record is discovered with zero calls — the key refuses it by its type, so its
    getter is withheld and the order's read cannot be made there; it is still expanded (the
    direct-mount read admits a subclass), and a mount inside it says what its discovery left
    unseen. Each recorder is shown armed in the same test: the truth hook through ``bool()``,
    each getter through the test's own direct call of the recording stub."""
    child = _leg()
    child.add_node("inner", _builderless_leg())
    child.add_edge("write", "inner")
    compiled = child.compile()
    compiled.__class__ = cls
    workflow = _placed(compiled, place)
    carrier = _carrier(place)

    envelope, seen = _counted(workflow)

    assert seen == []
    assert _levels(envelope)[carrier].subgraphs == ()
    record = _subgraph_records(envelope)[f"{carrier}/inner"]
    assert record.detail["reason"] == "no-builder"
    assert record.detail["reads_performed"] == (DIRECT_MOUNT_READ,)
    assert record.message.endswith(getter_withheld(carrier))
    truth = "__bool__" if cls is _ForeignLevel else "__len__"
    assert _armed_call(lambda: bool(compiled)) == [truth]
    assert _armed_call(compiled.get_subgraphs) == ["get_subgraphs"]
    assert _armed_call(compiled.get_graph) == ["get_graph"]


@pytest.mark.parametrize("cls", [_ForeignLevel, _ForeignLength], ids=["bool", "len"])
@pytest.mark.parametrize("place", ["one-down-compiled", "two-down-compiled"])
@pytest.mark.drawing_gate_tripwire
def test_a_foreign_child_level_declines_the_asked_drawing_with_no_call(
    cls: type, place: str
) -> None:
    """DEC-48 §4: "any per-level drawing gated at that level and every level below it" — asked
    for, the one drawing's gate refuses the foreign level by its type, so the drawing is declined
    and no other is taken: nothing of the level's records. Armed control: each recorder fires when
    the test calls it."""
    child = _leg()
    child.add_node("inner", _builderless_leg())
    child.add_edge("write", "inner")
    compiled = child.compile()
    compiled.__class__ = cls
    workflow = _placed(compiled, place)
    carrier = _carrier(place)

    asked, seen = _counted(workflow, cross_check=True)

    assert seen == []
    declined = _top_check(asked).declined
    assert declined is not None and "a subclass rather than `Pregel`" in declined
    assert not _level_check(asked, carrier).performed
    truth = "__bool__" if cls is _ForeignLevel else "__len__"
    assert _armed_call(lambda: bool(compiled)) == [truth]
    assert _armed_call(compiled.get_subgraphs) == ["get_subgraphs"]
    assert _armed_call(compiled.get_graph) == ["get_graph"]


def _builderless_leg() -> Pregel[Any, Any, Any, Any]:
    step = NodeBuilder().subscribe_only("query").do(_body("step")).write_to("notes")
    return Pregel(
        nodes={"step": step},
        channels={"query": LastValue(str), "notes": LastValue(str)},
        input_channels="query",
        output_channels="notes",
    )


def test_a_child_level_holding_a_foreign_graph_is_read_by_the_order() -> None:
    """Where the order withholds a child level's getter — a graph that level reaches is foreign —
    its discovery is the order's own read of each node's ``subgraphs`` (``node-subgraphs``), as at
    the top level (DEC-44 §3.1), on both paths."""
    held = _leg().compile()
    held.__class__ = _ForeignLevel

    def hold(state: Any) -> Any:
        _ran("hold")
        return held.invoke(state)

    middle = _around(hold, "hold", Leg).compile()
    for workflow in (_around(middle), _around(middle).compile()):
        envelope, seen = _counted(workflow)
        assert seen == []
        record = _subgraph_records(envelope)["sub/hold"]
        assert record.detail["reason"] == "reached-from-body"
        assert record.detail["seen_by"] == (NODE_SUBGRAPHS_READ,)
        assert record.detail["reads_performed"] == (DIRECT_MOUNT_READ, NODE_SUBGRAPHS_READ)
        assert _levels(envelope)["sub"].subgraphs == ("sub/hold",)
    assert _armed_call(lambda: bool(held)) == ["__bool__"]
    assert _armed_call(held.get_subgraphs) == ["get_subgraphs"]
    assert _armed_call(held.get_graph) == ["get_graph"]


def test_a_child_levels_getter_that_raises_is_recorded_unreadable(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """DEC-48 §3.6: as at the top level, the getter's own exceptions are caught inside the read
    and recorded as an unreadable getter — a catch in the read's own form, not at the mount. On a
    builder handed in, the top has no getter, so the child's is the one that ran."""
    child = _leg()
    child.add_node("inner", _builderless_leg())
    child.add_edge("write", "inner")
    parent = _around(child.compile())

    def failing(self: Any, *args: Any, **kwargs: Any) -> Any:
        raise RuntimeError("the substrate's own getter failed")

    monkeypatch.setattr(Pregel, "get_subgraphs", failing)
    envelope = extract(parent)

    assert _levels(envelope)["sub"].subgraphs == ()
    record = _subgraph_records(envelope)["sub/inner"]
    assert record.detail["reads_performed"] == (DIRECT_MOUNT_READ,)
    assert record.message.endswith(getter_unreadable("sub"))


def test_a_direct_mount_a_child_levels_getter_also_finds_names_both_reads() -> None:
    """A builderless ``Pregel`` mounted directly inside a child: the direct-mount read finds it
    and so does the child level's getter, and its one record names both."""
    child = _leg()
    child.add_node("inner", _builderless_leg())
    child.add_edge("write", "inner")
    for workflow in (_around(child.compile()), _around(child.compile()).compile()):
        record = _subgraph_records(extract(workflow))["sub/inner"]
        assert record.detail["reason"] == "no-builder"
        assert record.detail["seen_by"] == (DIRECT_MOUNT_READ, GET_SUBGRAPHS_READ)
