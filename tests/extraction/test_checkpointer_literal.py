"""The literal ``checkpointer=True`` is the substrate's own value (EX-34; PD-081; DEC-44 §3.3).

INTROSPECTION-SPEC §1 rule 3 (amended by DEC-44, ratified 2026-11-28): "A `checkpointer` is the
substrate's when it is `None`, `False` or `True` (by identity) or a `BaseCheckpointSaver` whose
class LangGraph defines; route 2 governs any other saver" — and DEC-44 §3.3 keeps the three
literals as this card leaves them. Before this card the compiled path's gate
(``compiled._checkpointer_hazard``) let ``None`` and ``False`` through and tested every other
value's provenance, so ``True`` — a ``bool``, whose class names ``builtins`` — was declined as "the
user-defined checkpointer builtins:bool, whose `get_next_version()` the drawing calls once per
write-application": an asked-for cross-check of a graph compiled with it, or of a parent mounting
such a child, was declined, and a builderless ``Pregel`` holding it was refused at the object
boundary. The gate now tests the literal by ``is``, as it tests ``None`` and ``False``; the order of
its tests and what each reads are unchanged, so a graph holding ``True`` reaches the tests after
the checkpointer's — route 14's input-channel test and each node's — which it stopped short of.

What the tests hold, by the card's boxes:

1. Such a graph, at the top level and mounted as a child, has its asked-for cross-check performed
   and keeps its document — the IR's canonical bytes and ``graph_version`` as they were on the tree
   this card starts from (:data:`BEFORE`), equal to its own-saver twin's. The mounting parent's
   ``checkpointer=None`` twin is no oracle since child expansion (EX-21): a ``True`` child carries
   ``runtime.checkpointer`` in its level and a ``None`` child carries none (INTROSPECTION-SPEC
   §4.1). The natural-divergence graph compiled with ``True`` carries the
   ``builder-compiled-divergence`` its ``None`` twin carries.
2. Three values the provenance test declined are each declined as before: the armed-checkpointer
   fixture and a saver whose ``__eq__`` and ``__bool__`` answer ``True`` and record, with route
   2's reason, and the integer ``1``, which ``compile()`` accepts on every pinned line — since
   EX-38 with DEC-44 §3.3's reason, naming a value outside the substrate's domain
   (``test_checkpointer_domain.py`` holds that card's tests).
3. A ``True`` graph that also carries a hazard the gate tests after the checkpointer — an armed
   cache key function, on a hand-built ``Pregel`` an armed write mapper, a ``destinations=`` label
   that is an enum member (EX-28) — is declined, or refused where it has no builder, for that
   hazard, at the root and one ``xray`` level down.
4. What LangGraph's drawing does with the literal, measured rather than read from its source: it
   takes its own ``increment`` as the version function and calls no saver's ``get_next_version``,
   and runs no node body; the own-saver twin is the control that shows the saver recorder records.
5. A builderless ``Pregel`` in ``sc.build_gated_pregel``'s shape holding ``True`` extracts as its
   own-saver twin does, with one ``compiled-only-extraction``.

And one residual, pinned rather than narrated: from this card on a ``True`` graph is drawn as any
admitted graph is, so a read the gate admits and the never-invokes audit records as not closed —
DEC-44 §3.5's module-name trust — reaches it as it reaches its ``None`` twin.

Every node body records and raises. Red before the change: this module run against the library as
found — kept with the card's evidence, ``docs/plan/artifacts/EX-34/`` in the maintainers'
development-process repository. The fixtures live here, not under ``tests/sample_workflows/``, so
the sample factories' census (EX-44) takes none of them.
"""

from __future__ import annotations

import hashlib
import operator
from collections.abc import Callable, Iterator
from dataclasses import dataclass, field
from typing import Any

import langgraph.pregel._draw as langgraph_draw
import pytest
from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import START, StateGraph
from langgraph.pregel import NodeBuilder, Pregel
from langgraph.pregel._write import ChannelWriteEntry
from langgraph.types import CachePolicy

from gebra.extraction import (
    CrossCheck,
    ExtractionEnvelope,
    ExtractionError,
    ExtractionErrorReason,
    ExtractionWarningCode,
    extract,
)
from gebra.ir.canonical import canonical_bytes
from gebra.ir.models import Checkpointer
from tests import substrate
from tests.drawing_gate import GateLedger
from tests.sample_workflows import sentinel_compiled as sc
from tests.sample_workflows import sentinel_gate_tests as gt
from tests.sample_workflows import sentinel_graph as sg

#: The labels a reason opens with, at the root and one ``xray`` level down.
ROOT = "the compiled graph"
CHILD = "the subgraph at 'child'"

#: The document each graph compiled with ``True`` had on the tree this card starts from — the
#: SHA-256 of its canonical bytes, which is its ``graph_version`` — taken on the sixteen
#: environments of the card's session (the fifteen matrix cells over langgraph 1.0.10, 1.1.10,
#: 1.2.22 and 1.3.0, and the project's own), the same value on each.
BEFORE = {
    "root": "sha256:5f5934db90cf625cf3fb135cb34393f7bc958409405f37e8e0fbf8a2cbea3aef",
    "child": "sha256:4775292f9d3869d86b7f4561d2336b18682a2b3b317a2a011bbb16c40a483c06",
}

#: What the recording objects of this module record, in order.
SAVER_CALLS: list[str] = []


@pytest.fixture(autouse=True)
def _ledgers() -> Iterator[None]:
    """Every test starts with empty ledgers and ends with no node body run and nothing recorded."""
    _clear()
    yield
    gt.disarm()
    assert gt.BODIES == [], gt.BODIES
    assert sg.TRIPPED == [], sg.TRIPPED
    assert _tripped() == [], sc.TRIPPED
    assert SAVER_CALLS == [], SAVER_CALLS


def _clear() -> None:
    gt.disarm()
    gt.BODIES.clear()
    gt.RECORDS.clear()
    sg.TRIPPED.clear()
    sg.DRAWN_LABEL_READS.clear()
    sg.LABEL_READS.clear()
    sc.TRIPPED.clear()
    SAVER_CALLS.clear()


def _tripped() -> list[str]:
    """``sc.TRIPPED`` without the ``ValueType`` reads the §3 Σ path is licensed to make."""
    return [call for call in sc.TRIPPED if not call.startswith("ValueType")]


def _check(envelope: ExtractionEnvelope) -> CrossCheck:
    surfaces = envelope.extracted_from.compiled
    assert surfaces is not None and surfaces.cross_check is not None
    return surfaces.cross_check


def _sha(envelope: ExtractionEnvelope) -> str:
    return "sha256:" + hashlib.sha256(canonical_bytes(envelope.ir)).hexdigest()


# ── The graphs ───────────────────────────────────────────────────────────────────────────────


def _top(checkpointer: Any) -> Any:
    """A stock ``StateGraph`` — START → ``a`` → END, its node body recording into ``gt.BODIES``
    and raising — compiled with ``checkpointer``."""
    return gt.linear().compile(checkpointer=checkpointer)


def _placed(placement: str, checkpointer: Any) -> Any:
    """:func:`_top`'s graph handed in itself (``root``), or mounted as the node ``child`` of a stock
    parent (``child``), one ``xray`` level down from the cross-check's drawing."""
    graph = _top(checkpointer)
    return graph if placement == "root" else gt.mounting(graph)


def _child_checkpointer(envelope: ExtractionEnvelope) -> Checkpointer | None:
    """The ``runtime.checkpointer`` of the expanded child level at the node ``child``."""
    (carrier,) = [node for node in envelope.ir.nodes if node.id == "child"]
    assert carrier.subgraph is not None
    runtime = carrier.subgraph.runtime
    return None if runtime is None else runtime.checkpointer


def _divergent(checkpointer: Any) -> Any:
    """``sc.build_natural_divergence``'s graph — a router-only graph with no END wiring, which
    LangGraph's drawing reads as terminating — compiled with ``checkpointer``."""
    builder = StateGraph(sg.SentinelState)
    builder.add_node("plan_step", sg.plan_step)
    builder.add_node("act_step", sg.act_step)
    builder.add_edge(START, "plan_step")
    builder.add_conditional_edges("plan_step", sg.raiser("route"), {"act": "act_step"})
    return builder.compile(checkpointer=checkpointer)


def _gated_pregel(checkpointer: Any) -> Any:
    """``sc.build_gated_pregel``'s hand-built ``Pregel`` — one node, an interrupt gate, no
    builder — holding ``checkpointer``; drawn by LangGraph itself, never by an authored drawing."""
    node = NodeBuilder().subscribe_only("question").do(sc.pregel_step).write_to("answer")
    return Pregel(
        nodes={"pregel_step": node},
        channels={"question": sc.LastValue(str), "answer": sc.LastValue(str)},
        input_channels="question",
        output_channels="answer",
        interrupt_before_nodes=["pregel_step"],
        checkpointer=checkpointer,
    )


class TruthySaver(InMemorySaver):
    """A saver of the author's class whose ``__eq__`` and ``__bool__`` answer ``True``, and whose
    renderings read ``"True"`` — what an admission by comparison (``==``, ``in``), by a truth test
    or by a rendering would let through. Each of its equality (``==``, ``!=``), truth, hash and
    rendering slots, its ``get_next_version`` and every attribute read made through its own
    attribute access — ``__class__``, which ``isinstance`` reads when a type check misses, among
    them — records into :data:`SAVER_CALLS` before it answers."""

    def __getattribute__(self, name: str) -> Any:
        SAVER_CALLS.append(f"TruthySaver.__getattribute__({name})")
        return object.__getattribute__(self, name)

    def __repr__(self) -> str:
        SAVER_CALLS.append("TruthySaver.__repr__")
        return "True"

    def __str__(self) -> str:
        SAVER_CALLS.append("TruthySaver.__str__")
        return "True"

    def __format__(self, spec: str) -> str:
        SAVER_CALLS.append("TruthySaver.__format__")
        return "True"

    def __eq__(self, other: object) -> bool:
        SAVER_CALLS.append("TruthySaver.__eq__")
        return True

    def __ne__(self, other: object) -> bool:
        SAVER_CALLS.append("TruthySaver.__ne__")
        return False

    def __bool__(self) -> bool:
        SAVER_CALLS.append("TruthySaver.__bool__")
        return True

    def __hash__(self) -> int:
        SAVER_CALLS.append("TruthySaver.__hash__")
        return 0

    def get_next_version(self, current: Any, channel: Any) -> Any:
        SAVER_CALLS.append("TruthySaver.get_next_version")
        raise sc.ChannelSentinelError("a checkpointer's get_next_version() ran during extraction")


def _truthy_saver_graph() -> Any:
    """:func:`_top`'s graph with a :class:`TruthySaver`; ``compile()``'s own check compares it,
    which records, so the ledger is emptied once the graph is built."""
    graph = _top(TruthySaver())
    SAVER_CALLS.clear()
    return graph


def _mapper_pregel() -> Any:
    """``sc.build_armed_mapper_pregel``'s hand-built ``Pregel`` — its write entry's ``mapper`` is
    ``sc.armed_mapper`` — holding ``True``."""
    node = (
        NodeBuilder()
        .subscribe_only("question")
        .do(sc.pregel_step)
        .write_to(ChannelWriteEntry("answer", mapper=sc.armed_mapper))
    )
    return Pregel(
        nodes={"pregel_step": node},
        channels={"question": sc.LastValue(str), "answer": sc.LastValue(str)},
        input_channels="question",
        output_channels="answer",
        checkpointer=True,
    )


@dataclass(frozen=True)
class Later:
    """A hazard the gate tests after the checkpointer, on a graph that holds ``True``.

    Attributes:
        make: Builds the graph; ``builderless`` when it is a hand-built ``Pregel``.
        words: What the gate's reason says of the hazard, after the level's label.
        fire: Runs the armed object once, outside any extraction — the control showing that the
            ledger the test asserts empty records it.
        fired: What :attr:`fire` leaves in the ledger.
        builderless: Whether ``make`` gives a ``Pregel`` with no builder, which the compiled-only
            path refuses at the object boundary where it is the root.
    """

    make: Callable[[], Any]
    words: str
    fire: Callable[[], object]
    fired: Callable[[], object]
    builderless: bool = False


def _fire_cache_key() -> object:
    with pytest.raises(sc.ChannelSentinelError):
        sc.armed_cache_key("value")
    return None


def _fire_mapper() -> object:
    with pytest.raises(sc.ChannelSentinelError):
        sc.armed_mapper("value")
    return None


def _fire_label() -> object:
    return hash(sg.DrawnDecision.TOOL)


LATER: dict[str, Later] = {
    "cache-key": Later(
        lambda: gt.linear(cache_policy=CachePolicy(key_func=sc.armed_cache_key)).compile(
            checkpointer=True
        ),
        "binds a cache key function other than LangGraph's `default_cache_key`",
        _fire_cache_key,
        lambda: _tripped() == ["armed_cache_key"],
    ),
    "write-mapper": Later(
        _mapper_pregel,
        "binds the user-defined write mapper",
        _fire_mapper,
        lambda: _tripped() == ["armed_mapper"],
        builderless=True,
    ),
    "destinations-label": Later(
        lambda: sg.build_drawn_enum_label_graph().compile(checkpointer=True),
        "declares the routing label of type tests:DrawnDecision",
        _fire_label,
        lambda: len(sg.DRAWN_LABEL_READS) > 0 and len(sg.LABEL_READS) > 0,
    ),
}


# ── Box 1: the cross-check performed, the document as it was ─────────────────────────────────


@pytest.mark.parametrize("placement", ["root", "child"])
@pytest.mark.drawing_gate_tripwire
def test_a_true_graph_has_its_cross_check_performed_and_keeps_its_document(
    placement: str,
) -> None:
    """Asked for, the cross-check of a graph compiled with ``True`` — and of a parent mounting
    such a child — is performed (it was declined for route 2's reason before this card), with the
    IR's canonical bytes and ``graph_version`` taken on the tree the card starts from
    (:data:`BEFORE`): the cross-check never writes the IR (INTROSPECTION-SPEC §4.3 rule 3). The
    own-saver twin's document is the same, since ``True`` and a saver both read ``present: true``
    — at the top level, and at the child's level. The mounting parent's ``None`` twin is no
    oracle: since EX-21 the child is the carrier's ``subgraph``, whose ``runtime.checkpointer`` is
    ``present: true`` for ``True`` and absent for ``None`` (INTROSPECTION-SPEC §4.1), so the two
    documents differ there. No node body runs; then, in the same test, ``gt.body``, the body every
    function node of both placements binds (the carrier binds the child graph), is called once
    outside any extraction, and it records."""
    envelope = extract(_placed(placement, True), cross_check=True)

    check = _check(envelope)
    assert (check.requested, check.performed, check.declined) == (True, True, None), check
    assert _sha(envelope) == BEFORE[placement]
    assert envelope.graph_version() == BEFORE[placement]

    twin = extract(_placed(placement, InMemorySaver()), cross_check=True)
    assert canonical_bytes(twin.ir) == canonical_bytes(envelope.ir)
    assert twin.graph_version() == envelope.graph_version()

    if placement == "root":
        assert envelope.ir.runtime is not None
        assert envelope.ir.runtime.checkpointer == Checkpointer(present=True)
    else:
        levels = envelope.extracted_from.child_levels
        assert levels is not None and levels["child"].cross_check is not None
        level = levels["child"].cross_check
        assert (level.requested, level.performed, level.declined) == (True, True, None), level
        assert _child_checkpointer(envelope) == Checkpointer(present=True)
        none_twin = extract(_placed(placement, None), cross_check=True)
        assert none_twin.ir.ir_version == envelope.ir.ir_version == "1.2"
        assert _child_checkpointer(none_twin) is None
        assert none_twin.graph_version() != envelope.graph_version()
    assert gt.BODIES == []
    with pytest.raises(RuntimeError, match="a node body ran"):
        gt.body({})
    assert gt.BODIES == ["a node body"]
    gt.BODIES.clear()


@pytest.mark.parametrize("placement", ["root", "child"])
def test_a_true_graph_by_default_enters_no_gate_and_keeps_its_document(
    placement: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The default twin (DEC-47 §4 item (k), second kind): not asked, the builder-primary path
    enters no gate for a drawing, the record says not requested, and the document is the one
    :data:`BEFORE` pins."""
    workflow = _placed(placement, True)

    with monkeypatch.context() as patched:
        ledger = GateLedger.armed(patched)
        envelope = extract(workflow)

    assert (ledger.builder_primary, ledger.gate_inside, ledger.gate_outside) == (1, 0, 0)
    check = _check(envelope)
    assert (check.requested, check.performed, check.declined) == (False, False, None), check
    assert envelope.graph_version() == BEFORE[placement]
    assert gt.BODIES == []


@pytest.mark.drawing_gate_tripwire
def test_a_true_twin_of_the_natural_divergence_carries_the_divergence_its_twin_carries() -> None:
    """A router-only graph with no END wiring: LangGraph's drawing reads it as terminating, the
    builder reading declares no finish, and the comparison warns ``builder-compiled-divergence``
    (``sc.build_natural_divergence``). Compiled with ``True`` the drawing used to be declined, so
    no comparison ran and no warning was written; now the ``True`` twin carries the warning its
    ``None`` twin carries, the same record. The IR is the builder's either way, so the two
    documents differ only in ``runtime.checkpointer``. No node or router body runs; then, in the
    same test, ``sg.plan_step`` is called once outside any extraction, and the ledger shows it."""
    fixture = extract(sc.build_natural_divergence(), cross_check=True)
    twin = extract(_divergent(None), cross_check=True)
    literal = extract(_divergent(True), cross_check=True)

    assert canonical_bytes(twin.ir) == canonical_bytes(fixture.ir)
    assert twin.warnings == fixture.warnings
    code = ExtractionWarningCode.BUILDER_COMPILED_DIVERGENCE
    assert len(twin.warnings_of(code)) == 1
    assert literal.warnings_of(code) == twin.warnings_of(code)
    assert literal.warnings == twin.warnings
    check = _check(literal)
    assert (check.requested, check.performed, check.declined) == (True, True, None), check
    assert literal.ir.runtime is not None and twin.ir.runtime is not None
    assert literal.ir.runtime.checkpointer == Checkpointer(present=True)
    assert twin.ir.runtime.checkpointer == Checkpointer(present=False)
    assert literal.ir.model_copy(update={"runtime": twin.ir.runtime}) == twin.ir
    assert sg.TRIPPED == []
    with pytest.raises(sg.SentinelExecutedError):
        sg.plan_step(sg.SentinelState(query="", plan="", answer=""))
    assert len(sg.TRIPPED) == 1 and "plan_step" in sg.TRIPPED[0], sg.TRIPPED
    sg.TRIPPED.clear()


# ── Box 2: every value the provenance test declined is declined as before ────────────────────


def _route_2(named: str) -> str:
    """Route 2's reason at the top level, word for word as the gate gave it on the tree this card
    starts from, for the checkpointer ``named``."""
    return (
        f"the compiled graph binds the user-defined checkpointer {named}, whose "
        "`get_next_version()` the drawing calls once per write-application"
    )


def _outside_the_domain(named: str) -> str:
    """DEC-44 §3.3's reason at the top level, which EX-38 gives a value outside the domain."""
    return (
        f"the compiled graph binds as its checkpointer {named}, a value outside the substrate's "
        "domain (None, True, False or a BaseCheckpointSaver; DEC-44 §3.3)"
    )


#: Each value the provenance test declined before this card — its graph, and the reason the gate
#: gives it: route 2's, as on the tree this card starts from, for the two savers; for the integer,
#: outside the domain, the reason EX-38 gave it in place of this card's interim pin of route 2's.
DECLINED: dict[str, tuple[Callable[[], Any], str]] = {
    "armed-checkpointer": (sc.build_armed_checkpointer_graph, _route_2("tests:ArmedSaver")),
    "truthy-saver": (_truthy_saver_graph, _route_2("tests:TruthySaver")),
    "integer-one": (lambda: _top(1), _outside_the_domain("1")),
}


@pytest.mark.parametrize("name", sorted(DECLINED))
@pytest.mark.drawing_gate_tripwire
def test_a_value_the_provenance_test_declined_is_declined_as_before(name: str) -> None:
    """The literal is admitted by ``is`` alone: the armed-checkpointer fixture, a saver whose
    ``__eq__`` and ``__bool__`` answer ``True``, and the integer ``1`` — which ``compile()``
    accepts on the four pinned lines (on 1.2.22 its own check compares by equality, read from
    LangGraph's source), and which ``==`` and a truth test take for ``True`` — are each declined,
    the two savers with the reason they had and the integer with the one EX-38 gave a value
    outside the domain, and nothing records. Then, in the same test, the recorders are
    shown armed: each slot the saver defines records — its ``==`` and truth test, the ``__class__``
    read an ``isinstance`` miss makes through its own attribute access, its ``!=``, hash and
    three renderings, and its ``get_next_version``, which raises; the armed saver's
    ``get_next_version`` records and raises; and ``1`` is equal to ``True`` and true, so an
    admission by either would have taken it."""
    make, reason = DECLINED[name]
    try:
        workflow = make()
    except (TypeError, ValueError) as refused:  # pragma: no cover - accepted on every pinned line
        if name != "integer-one":
            raise
        pytest.skip(f"compile() refuses this value on this line: {refused}")

    check = _check(extract(workflow, cross_check=True))

    assert (check.requested, check.performed, check.declined) == (True, False, reason), check
    assert SAVER_CALLS == [] and _tripped() == []
    held = gt.instance_dictionary(workflow)["checkpointer"]
    assert held is not True
    if name == "truthy-saver":
        assert operator.eq(held, True) is True and operator.truth(held) is True
        assert isinstance(held, bool) is False
        assert operator.ne(held, True) is False and hash(held) == 0
        assert (repr(held), str(held), format(held, "")) == ("True", "True", "True")
        with pytest.raises(sc.ChannelSentinelError):
            held.get_next_version(None, None)
        assert SAVER_CALLS == [
            "TruthySaver.__eq__",
            "TruthySaver.__bool__",
            "TruthySaver.__getattribute__(__class__)",
            "TruthySaver.__ne__",
            "TruthySaver.__hash__",
            "TruthySaver.__repr__",
            "TruthySaver.__str__",
            "TruthySaver.__format__",
            "TruthySaver.__getattribute__(get_next_version)",
            "TruthySaver.get_next_version",
        ]
    elif name == "armed-checkpointer":
        with pytest.raises(sc.ChannelSentinelError):
            held.get_next_version(None, None)
        assert _tripped() == ["ArmedSaver.get_next_version"]
    else:
        assert type(held) is int and operator.eq(held, True) and operator.truth(held)
    SAVER_CALLS.clear()
    sc.TRIPPED.clear()


# ── Box 3: a hazard the gate tests after the checkpointer is the one named ───────────────────


@pytest.mark.parametrize("placement", ["root", "child"])
@pytest.mark.parametrize("hazard", sorted(LATER))
@pytest.mark.drawing_gate_tripwire
def test_a_true_graph_with_a_later_hazard_is_declined_for_that_hazard(
    hazard: str, placement: str
) -> None:
    """A graph holding ``True`` now reaches the tests the gate makes after the checkpointer's, so
    its hazard is the one named: declined (builder-primary) or refused (no builder, at the root)
    for an armed cache key function, an armed write mapper on a hand-built ``Pregel``, or an enum
    member as a ``destinations=`` label — never for the checkpointer, which before this card
    stopped the tests first. Nothing records; then, in the same test, the armed object is run
    once outside any extraction and the ledger shows it."""
    later = LATER[hazard]
    graph = later.make()
    workflow = graph if placement == "root" else gt.mounting(graph)
    label = ROOT if placement == "root" else CHILD

    if later.builderless and placement == "root":
        with pytest.raises(ExtractionError) as raised:
            extract(workflow, cross_check=True)
        assert raised.value.reason is ExtractionErrorReason.NO_EXTRACTABLE_SURFACE
        assert f"cannot be called: {label} {later.words}" in str(raised.value), str(raised.value)
        assert "user-defined checkpointer" not in str(raised.value)
    else:
        check = _check(extract(workflow, cross_check=True))
        assert (check.requested, check.performed) == (True, False), check
        assert check.declined is not None, check
        assert check.declined.startswith(f"{label} {later.words}"), check.declined
        assert "checkpointer" not in check.declined, check.declined

    assert _tripped() == [] and sg.TRIPPED == []
    assert sg.DRAWN_LABEL_READS == [] and sg.LABEL_READS == []
    later.fire()
    assert later.fired() is True
    _clear()


# ── Box 4: what the drawing does with the literal, measured ──────────────────────────────────


@dataclass
class VersionCalls:
    """What a drawing used as its version function, counted for one test.

    Attributes:
        increment: Calls of LangGraph's own ``increment``, as ``draw_graph`` reaches it — the
            module attribute of ``langgraph.pregel._draw`` its version line reads.
        saver: Calls of a saver's ``get_next_version`` — ``BaseCheckpointSaver``'s and that of each
            saver class in this process that defines its own, ``InMemorySaver``, this module's
            ``TruthySaver`` and ``sentinel_compiled.ArmedSaver`` among them.
    """

    increment: int = 0
    saver: list[str] = field(default_factory=list)

    @classmethod
    def armed(cls, monkeypatch: pytest.MonkeyPatch) -> VersionCalls:
        calls = cls()
        increment: Callable[..., Any] = vars(langgraph_draw)["increment"]

        def counted(*args: Any, **kwargs: Any) -> Any:
            calls.increment += 1
            return increment(*args, **kwargs)

        monkeypatch.setattr(langgraph_draw, "increment", counted)
        for saver in _saver_classes():
            own = saver.__dict__.get("get_next_version")
            if own is None:
                continue
            monkeypatch.setattr(saver, "get_next_version", _recording(own, saver, calls))
        return calls


def _saver_classes() -> list[type]:
    """``BaseCheckpointSaver`` and every subclass of it defined in this process, depth first."""
    found: list[type] = []
    pending: list[type] = [BaseCheckpointSaver]
    while pending:
        cls = pending.pop()
        if cls not in found:
            found.append(cls)
            pending.extend(cls.__subclasses__())
    return found


def _recording(own: Callable[..., Any], saver: type, calls: VersionCalls) -> Callable[..., Any]:
    def recorded(self: Any, *args: Any, **kwargs: Any) -> Any:
        calls.saver.append(f"{saver.__qualname__}.get_next_version")
        return own(self, *args, **kwargs)

    return recorded


@pytest.mark.parametrize("placement", ["root", "child"])
@pytest.mark.drawing_gate_tripwire
def test_a_drawing_of_a_true_graph_takes_langgraphs_own_version_function(
    placement: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Read in the installed source of every pinned line, not measured: LangGraph's
    ``draw_graph`` takes ``get_next_version`` from the checkpointer only when it is a
    ``BaseCheckpointSaver`` instance, and uses its own ``increment`` otherwise. Measured here, for
    the literal: extracting a graph compiled with ``True``, at the top level and mounted as a
    child, with the cross-check asked for, the drawing is taken, no saver's ``get_next_version``
    runs, no node body runs, and ``increment`` is called more often than for the own-saver twin;
    the excess is the ``True`` graph's own drawing, since a mounting parent draws the same either
    way (read from LangGraph's source, not measured). The control, which runs no node body
    either, is the own-saver twin drawn the same way:
    its saver's ``get_next_version`` is recorded — ``InMemorySaver``'s own — and, at the top
    level, ``increment`` is not called, so the recorders record what they are there for."""
    calls = VersionCalls.armed(monkeypatch)

    check = _check(extract(_placed(placement, True), cross_check=True))

    assert (check.requested, check.performed, check.declined) == (True, True, None), check
    assert calls.saver == []
    assert calls.increment > 0
    literal_increments = calls.increment
    assert gt.BODIES == []

    control = VersionCalls.armed(monkeypatch)
    twin = _check(extract(_placed(placement, InMemorySaver()), cross_check=True))
    assert (twin.requested, twin.performed, twin.declined) == (True, True, None), twin
    assert control.saver != []
    assert set(control.saver) == {"InMemorySaver.get_next_version"}, control.saver
    if placement == "root":
        assert control.increment == 0
    assert literal_increments > control.increment, (literal_increments, control.increment)
    assert gt.BODIES == []


# ── Box 5: a builderless Pregel holding the literal ──────────────────────────────────────────


@pytest.mark.parametrize("asked", [True, False], ids=["asked", "default"])
@pytest.mark.drawing_gate_tripwire
def test_a_builderless_pregel_holding_true_extracts_as_its_own_saver_twin(asked: bool) -> None:
    """A hand-built ``Pregel`` with no builder in ``sc.build_gated_pregel``'s shape: holding
    ``True`` it was refused at the object boundary for route 2's reason, the drawing being its
    only surface (INTROSPECTION-SPEC §4.3 rule 4); now it extracts, asked or not, and its IR is
    its own-saver twin's in canonical bytes and ``graph_version`` — both read ``present: true`` —
    with one ``compiled-only-extraction`` and no node body run. The twin is
    ``sc.build_gated_pregel``'s own document, which ties the shape to that fixture's. Then, in the
    same test, the node body is shown armed: called once outside any extraction, it records."""
    fixture = extract(sc.build_gated_pregel(), cross_check=asked)
    twin = extract(_gated_pregel(InMemorySaver()), cross_check=asked)
    literal = extract(_gated_pregel(True), cross_check=asked)

    assert canonical_bytes(twin.ir) == canonical_bytes(fixture.ir)
    assert canonical_bytes(literal.ir) == canonical_bytes(twin.ir)
    assert literal.graph_version() == twin.graph_version()
    assert len(literal.warnings_of(ExtractionWarningCode.COMPILED_ONLY_EXTRACTION)) == 1
    assert literal.warnings == twin.warnings
    assert literal.extracted_from.compiled is not None
    assert literal.extracted_from.compiled.cross_check is None
    assert sg.TRIPPED == [] and _tripped() == []
    with pytest.raises(sg.SentinelExecutedError):
        sc.pregel_step("value")
    assert sg.TRIPPED != []
    sg.TRIPPED.clear()


# ── The residual: a read the gate admits now reaches a True graph too ────────────────────────


@pytest.mark.drawing_gate_tripwire
def test_the_module_name_residual_reaches_a_true_graph_as_it_reaches_its_none_twin() -> None:
    """DEC-44 §3.5's residual, pinned on the literal: an author ``Runnable`` whose class body
    names a ``langgraph`` module passes the bound-object test, so a drawing of it is taken; on a
    line whose drawing reads ``tools_by_name`` (from langgraph 1.2.19) its property runs there.
    Before this card the decline kept that drawing from a graph compiled with ``True``; now the
    ``True`` graph is drawn as its ``None`` twin is, and the same read is recorded for both —
    one more graph under a read the never-invokes audit records as open, not a new route. No
    node body runs; then, in the same test, the property's recorder is shown live on every line:
    read once outside any extraction, it records."""
    recorded: dict[object, list[tuple[str, str]]] = {}
    for value in (None, True):
        workflow = gt.linear(gt.ForgedToolsRunnable()).compile(checkpointer=value)
        gt.arm()
        check = _check(extract(workflow, cross_check=True))
        gt.disarm()
        assert gt.BODIES == [], gt.BODIES
        assert (check.requested, check.performed, check.declined) == (True, True, None), check
        recorded[value] = [(hook, first) for hook, first, _ in gt.RECORDS]
        gt.RECORDS.clear()

    assert recorded[True] == recorded[None]
    if substrate.LANGGRAPH_VERSION >= (1, 2, 19):
        assert recorded[True] == [
            ("ForgedToolsRunnable.tools_by_name", "langgraph.pregel._draw:draw_graph")
        ]
    else:
        assert recorded[True] == []
    gt.arm()
    assert gt.ForgedToolsRunnable().tools_by_name == {"tool": None}
    gt.disarm()
    assert [hook for hook, _, _ in gt.RECORDS] == ["ForgedToolsRunnable.tools_by_name"]
    gt.RECORDS.clear()
