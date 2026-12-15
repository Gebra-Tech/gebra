"""A top-level ``checkpointer`` outside the substrate's domain (EX-38; DEC-44 §3.3, DEC-48 §3.5,
DEC-49 §3.3).

INTROSPECTION-SPEC §4.1 (as DEC-44 amended it, ratified 2026-11-28): "A known fact either way"
holds for a value in the substrate's domain ``None | bool | BaseCheckpointSaver``; at the top level
a value outside it — ``1`` and ``0``, which ``compile()`` admits on every pinned line — "is a known
field with an unmappable value: ``unsupported-construct``, and no member, never guessed". DEC-44
§3.3 declines its level's drawing, refused where the drawing is the only surface, "with a reason
naming a value outside the substrate's domain"; DEC-48 §3.5 writes no ``runtime`` member that
holds no member, the top level included; DEC-49 §3.3 names the value in the top-level record as
the child level's record names it, by ``describe_declared``, and §3.1 asks that the naming run
nothing the value brings and give what a report can carry.

What the tests hold, by the card's boxes:

1. ``1`` and ``0`` extract with no ``runtime.checkpointer`` member — here no ``runtime`` at all,
   nothing else being in it — and one ``unsupported-construct`` (``checkpointer-outside-domain``,
   the construct EX-21 gives the child level's record), where the tree this card starts from read
   both as ``present: true``; an asked-for cross-check is declined with a reason naming a value
   outside the domain, at the root and one ``xray`` level down, and a builderless ``Pregel`` holding
   such a value is refused at the object boundary with that reason.
2. A recording object that is no ``BaseCheckpointSaver`` — its equality, truth, hash and rendering
   hooks, every attribute read made through it, a ``__class__`` property naming a saver class, and
   its metaclass's hooks all recording — set as the ``checkpointer`` by assignment after
   ``compile()``, whose admission would compare it by equality, running its ``__eq__``, and admit
   it, is classed outside the domain and named with nothing recorded, by the domain test, the §4.1
   read and the gate alike, at the root, one level down and with no builder; so are a class held as
   the value — a saver class among them, whose own MRO holds ``BaseCheckpointSaver`` while its type
   does not — a class whose metaclass's own metaclass records, a plain string, a ``Decimal`` and a
   ``float``.
3. DEC-49's two properties over the values DEC-48 §4's first tripwire group names and those placed
   beside it (PD-103 §9) — ``tests/extraction/test_child_tripwires.py``'s two tables, the same
   values EX-21 pins at a child's level, read here at the top level and, for the gate's reason, one
   ``xray`` level down — each with its armed control in the same test.
4. DEC-48 §3.5 at the top level: a compiled graph whose ``checkpointer`` the read finds no value
   for — a subclass whose property raises ``AttributeError`` — carries no ``runtime`` member, where
   the tree this card starts from wrote ``runtime: {}``; no record accompanies it (DEC-48 §3.9
   leaves that unruled, and none is written, as before).
5. What must not move: the three literals and a saver keep their member and their cross-check,
   and a saver of the author's class keeps route 2's reason.

Each builder-primary test that pins the gate or a decline asks for the cross-check and carries
the ``drawing_gate_tripwire`` marker; its default twin asserts the record not requested and no gate
entered for a drawing (DEC-47 §4 item (k)). Every node body records and raises. Red before the
change: this module run against the library as found — kept with the card's evidence,
``docs/plan/artifacts/EX-38/`` in the maintainers' development-process repository. The as-found
gate records nothing of box 2's object either — route 2's test has read a value's class through
``type``'s own descriptors since EX-35 — so box 2 is red there on the record and the reason. The
fixtures live here, not under ``tests/sample_workflows/``, so the sample factories' census (EX-44)
takes none of them.
"""

from __future__ import annotations

import contextlib
from collections.abc import Callable, Iterator
from decimal import Decimal
from typing import Any

import pytest
from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph.state import CompiledStateGraph

import gebra
from gebra.extraction import (
    CrossCheck,
    ExtractionEnvelope,
    ExtractionError,
    ExtractionErrorReason,
    ExtractionWarning,
    ExtractionWarningCode,
    extract,
    to_json,
)
from gebra.extraction import compiled as compiled_path
from gebra.ir.canonical import canonical_bytes
from gebra.ir.models import Checkpointer, Interrupts, RecursionLimit, Runtime
from tests.drawing_gate import GateLedger
from tests.extraction import test_child_tripwires as tw
from tests.sample_workflows import sentinel_gate_tests as gt

#: The labels a reason opens with, at the root and one ``xray`` level down.
ROOT = "the compiled graph"
CHILD = "the subgraph at 'child'"

#: The construct both levels' records carry (DEC-48 §3.1).
CONSTRUCT = "checkpointer-outside-domain"

#: How the record and the gate name the substrate's domain.
DOMAIN = "None, True, False or a BaseCheckpointSaver"

#: What the recording objects of this module record, in order.
LEDGER: list[str] = []


def _reason(label: str, named: str) -> str:
    """The gate's reason for a level holding a value outside the domain, word for word."""
    return (
        f"{label} binds as its checkpointer {named}, a value outside the substrate's domain "
        f"({DOMAIN}; DEC-44 §3.3)"
    )


def _refusal(named: str) -> str:
    """What a builderless ``Pregel`` holding such a value is refused with, at the reason."""
    return f"cannot be called: {_reason(ROOT, named)}. "


@pytest.fixture(autouse=True)
def _ledgers() -> Iterator[None]:
    """Every test starts with empty ledgers and ends with no node body run."""
    LEDGER.clear()
    gt.disarm()
    gt.BODIES.clear()
    gt.RECORDS.clear()
    tw.CALLS.clear()
    yield
    tw._armed["on"] = False
    gt.disarm()
    assert gt.BODIES == [], gt.BODIES


@contextlib.contextmanager
def _recording() -> Iterator[list[tuple[str, str]]]:
    """The two tables' recorders armed for the block; the list holds what they saw."""
    tw.CALLS.clear()
    seen: list[tuple[str, str]] = []
    tw._armed["on"] = True
    try:
        yield seen
    finally:
        tw._armed["on"] = False
        seen.extend(tw.CALLS)
        tw.CALLS.clear()


def _check(envelope: ExtractionEnvelope) -> CrossCheck:
    surfaces = envelope.extracted_from.compiled
    assert surfaces is not None and surfaces.cross_check is not None
    return surfaces.cross_check


def _records(envelope: ExtractionEnvelope) -> list[ExtractionWarning]:
    """The records of a ``checkpointer`` outside the domain, at any level."""
    return [record for record in envelope.warnings if record.detail.get("construct") == CONSTRUCT]


def _top_record(envelope: ExtractionEnvelope, named: object) -> None:
    """The one top-level record, in the shape DEC-44 §3.3 and DEC-49 §3.3 give it: no ``level``
    (it is the top level's), the IR partial there (absence at the top level states no fact), and
    the value named as ``describe_declared`` names it."""
    (record,) = _records(envelope)
    assert record.code is ExtractionWarningCode.UNSUPPORTED_CONSTRUCT
    assert record.node is None and record.slots == ()
    assert set(record.detail) == {"construct", "location", "why", "ir_partial", "value"}
    assert record.detail["location"] == {"attribute": "checkpointer"}
    assert record.detail["ir_partial"] is True
    assert record.detail["value"] == named
    assert type(record.detail["value"]) is type(named)
    why = record.detail["why"]
    assert isinstance(why, str)
    assert f"outside the substrate's domain ({DOMAIN})" in why
    assert "carries no `checkpointer` member" in why
    assert record.message == f"{CONSTRUCT}: {why}"


# ── The graphs ───────────────────────────────────────────────────────────────────────────────


def _top(checkpointer: Any = None, **compile_kwargs: Any) -> Any:
    """A stock ``StateGraph`` — START → ``a`` → END, its node body recording into ``gt.BODIES``
    and raising — compiled with ``checkpointer``."""
    return gt.linear().compile(checkpointer=checkpointer, **compile_kwargs)


def _plant(level: Any, value: object) -> Any:
    """``value`` set as ``level``'s ``checkpointer`` by assignment into its instance dictionary —
    where ``compile()`` would refuse it, or would run its ``__eq__`` (its admission compares by
    equality on 1.2.22, read from LangGraph's source)."""
    gt.instance_dictionary(level)["checkpointer"] = value
    return level


def _placed(placement: str, value: object) -> Any:
    """``value`` as the ``checkpointer`` of the graph handed in (``root``), of the child a stock
    parent mounts as its node ``child`` (``child``, one ``xray`` level down from the cross-check's
    drawing), or of a hand-built ``Pregel`` with no builder (``builderless``)."""
    if placement == "builderless":
        return _plant(gt.hand(gt.writes_b()), value)
    if placement == "root":
        return _plant(_top(), value)
    child = _top()
    parent = gt.mounting(child)
    _plant(child, value)
    return parent


# ── Box 1: the two measured values ──────────────────────────────────────────────────────────


@pytest.mark.parametrize("value", [1, 0])
def test_a_measured_value_outside_the_domain_is_no_member_and_one_record(
    value: int, monkeypatch: pytest.MonkeyPatch
) -> None:
    """``1`` and ``0``, which ``compile()`` admits, give no ``runtime.checkpointer`` member and one
    ``unsupported-construct`` naming the value itself; nothing else is in the ``runtime``, so the
    document has none (DEC-48 §3.5) — the builder's own document, byte for byte. Before this card
    both read ``present: true``, the document of the graph compiled with ``True``, which keeps it.
    Not asked, no gate for a drawing is entered and the record says not requested (DEC-47)."""
    workflow = _top(value)

    with monkeypatch.context() as patched:
        ledger = GateLedger.armed(patched)
        envelope = extract(workflow)

    assert (ledger.builder_primary, ledger.gate_inside, ledger.gate_outside) == (1, 0, 0)
    check = _check(envelope)
    assert (check.requested, check.performed, check.declined) == (False, False, None), check
    assert envelope.ir.runtime is None
    _top_record(envelope, value)
    builder = extract(workflow.builder)
    assert canonical_bytes(envelope.ir) == canonical_bytes(builder.ir)
    literal = extract(_top(True))
    assert literal.ir.runtime == Runtime(checkpointer=Checkpointer(present=True))
    assert literal.graph_version() != envelope.graph_version()
    assert _records(literal) == []


def _by_default(workflow: Any, monkeypatch: pytest.MonkeyPatch) -> ExtractionEnvelope:
    """A default extraction of a builder-primary ``workflow``, holding DEC-47 §4 item (k)'s second
    kind: one builder-primary extraction, no gate for a drawing entered, the record not
    requested."""
    with monkeypatch.context() as patched:
        ledger = GateLedger.armed(patched)
        envelope = extract(workflow)
    assert (ledger.builder_primary, ledger.gate_inside, ledger.gate_outside) == (1, 0, 0)
    check = _check(envelope)
    assert (check.requested, check.performed, check.declined) == (False, False, None), check
    return envelope


@pytest.mark.parametrize("value", [1, 0])
def test_a_measured_value_beside_an_interrupt_gate_leaves_the_gate_alone(
    value: int, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The same value beside an interrupt gate: the ``runtime`` keeps the gate and carries no
    ``checkpointer`` member — "no member", not "no ``runtime``" — with the one record."""
    envelope = _by_default(_top(value, interrupt_before=["a"]), monkeypatch)

    assert envelope.ir.runtime == Runtime(interrupts=Interrupts(before=("a",)))
    _top_record(envelope, value)


def test_a_declared_limit_beside_a_value_outside_the_domain_keeps_its_runtime(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A declared ``recursion_limit`` is in the ``runtime`` too: beside ``1`` the block is written,
    holding the declaration and no ``checkpointer`` member, with the one record."""
    workflow = gebra.recursion_limit(_top(1), 7, justification="seven steps bound the one node")

    envelope = _by_default(workflow, monkeypatch)

    assert envelope.ir.runtime == Runtime(
        recursion_limit=RecursionLimit(value=7, justification="seven steps bound the one node")
    )
    _top_record(envelope, 1)


@pytest.mark.parametrize("placement", ["root", "child"])
@pytest.mark.parametrize("value", [1, 0])
@pytest.mark.drawing_gate_tripwire
def test_a_measured_value_declines_the_drawing_with_a_reason_naming_it(
    value: int, placement: str
) -> None:
    """Asked for, the cross-check of a graph holding ``1`` or ``0`` — or of a parent mounting such
    a child, the cross-check being drawn with ``xray`` — is declined, the reason naming a value
    outside the substrate's domain where it named "the user-defined checkpointer builtins:int,
    whose `get_next_version()` the drawing calls once per write-application" (route 2's, kept for
    a saver). A declined cross-check writes nothing into the IR: the document is the default
    extraction's. One level down the child's level carries its own record (EX-21) and the top
    level, compiled with no checkpointer, carries ``present: false`` and none."""
    workflow = _top(value) if placement == "root" else gt.mounting(_top(value))

    envelope = extract(workflow, cross_check=True)

    check = _check(envelope)
    label = ROOT if placement == "root" else CHILD
    assert (check.requested, check.performed) == (True, False), check
    assert check.declined == _reason(label, repr(value))
    default = extract(workflow)
    assert canonical_bytes(default.ir) == canonical_bytes(envelope.ir)
    if placement == "root":
        _top_record(envelope, value)
    else:
        (record,) = _records(envelope)
        assert record.detail["level"] == "child" and record.detail["ir_partial"] is False
        assert envelope.ir.runtime == Runtime(checkpointer=Checkpointer(present=False))


@pytest.mark.parametrize("asked", [False, True], ids=["default", "asked"])
@pytest.mark.parametrize("value", [1, 0])
def test_a_builderless_pregel_holding_a_measured_value_is_refused_naming_it(
    value: int, asked: bool
) -> None:
    """A hand-built ``Pregel`` with no builder holding ``1`` or ``0``: its drawing is the only
    surface (INTROSPECTION-SPEC §4.3 rule 4), so the decline is a refusal at the object boundary,
    asked or not, with the reason naming a value outside the domain."""
    with pytest.raises(ExtractionError) as raised:
        extract(_placed("builderless", value), cross_check=asked)

    assert raised.value.reason is ExtractionErrorReason.NO_EXTRACTABLE_SURFACE
    assert _refusal(repr(value)) in str(raised.value), str(raised.value)


# ── Box 2: a recording object that is no saver ──────────────────────────────────────────────


class _Watching(type):
    """The recording object's metaclass: each hook a class test or a class read could run on
    its class records."""

    def __getattribute__(cls, name: str) -> Any:
        LEDGER.append(f"type.__getattribute__({name})")
        return type.__getattribute__(cls, name)

    def __eq__(cls, other: object) -> bool:
        LEDGER.append("type.__eq__")
        return cls is other

    def __ne__(cls, other: object) -> bool:
        LEDGER.append("type.__ne__")
        return cls is not other

    def __hash__(cls) -> int:
        LEDGER.append("type.__hash__")
        return type.__hash__(cls)

    def __instancecheck__(cls, instance: object) -> bool:
        LEDGER.append("type.__instancecheck__")
        return False

    def __subclasscheck__(cls, subclass: type) -> bool:
        LEDGER.append("type.__subclasscheck__")
        return False

    def __repr__(cls) -> str:
        LEDGER.append("type.__repr__")
        return "<class Unsaving>"

    def __bool__(cls) -> bool:
        LEDGER.append("type.__bool__")
        return True


class Unsaving(metaclass=_Watching):
    """No ``BaseCheckpointSaver``: every comparison, truth, hash and rendering hook records and
    answers as ``True`` would — what an admission by ``==``, ``in``, a truth test or a rendering
    would take for the literal — every attribute read made through it records, and its
    ``__class__`` property names LangGraph's ``InMemorySaver``, which an ``isinstance`` test
    would believe."""

    def __getattribute__(self, name: str) -> Any:
        LEDGER.append(f"__getattribute__({name})")
        return object.__getattribute__(self, name)

    def __getattr__(self, name: str) -> Any:
        LEDGER.append(f"__getattr__({name})")
        raise AttributeError(name)

    def __eq__(self, other: object) -> bool:
        LEDGER.append("__eq__")
        return True

    def __ne__(self, other: object) -> bool:
        LEDGER.append("__ne__")
        return False

    def __bool__(self) -> bool:
        LEDGER.append("__bool__")
        return True

    def __hash__(self) -> int:
        LEDGER.append("__hash__")
        return hash(True)

    def __repr__(self) -> str:
        LEDGER.append("__repr__")
        return "True"

    def __str__(self) -> str:
        LEDGER.append("__str__")
        return "True"

    def __format__(self, spec: str) -> str:
        LEDGER.append("__format__")
        return "True"

    @property  # type: ignore[misc]
    def __class__(self) -> type:
        LEDGER.append("__class__")
        return InMemorySaver

    def get_next_version(self, current: Any, channel: Any) -> Any:
        LEDGER.append("get_next_version")
        raise RuntimeError("a checkpointer's get_next_version() ran during extraction")


#: How the record and the gate name :class:`Unsaving` — by its type, read off the type.
UNSAVING = "a tests:Unsaving"


def _fired(value: Unsaving) -> dict[str, Callable[[], object]]:
    """One call per hook :class:`Unsaving` and its metaclass record — each the barred read made
    by the test itself, which the extraction must not make."""
    kind = type(value)
    return {
        "__eq__": lambda: value == True,
        "__ne__": lambda: value != True,
        "__bool__": lambda: bool(value),
        "__hash__": lambda: hash(value),
        "__getattribute__(__module__)": lambda: value.__module__,
        "__getattr__(absent)": lambda: getattr(value, "absent", None),
        "__class__": lambda: isinstance(value, BaseCheckpointSaver),
        "__repr__": lambda: repr(value),
        "__str__": lambda: str(value),
        "__format__": lambda: f"{value}",
        "type.__getattribute__(__qualname__)": lambda: kind.__qualname__,
        "type.__eq__": lambda: BaseCheckpointSaver in type.__dict__["__mro__"].__get__(kind),
        "type.__ne__": lambda: kind != BaseCheckpointSaver,
        "type.__hash__": lambda: kind in {BaseCheckpointSaver},
        "type.__instancecheck__": lambda: isinstance(object(), kind),
        "type.__subclasscheck__": lambda: issubclass(int, kind),
        "type.__repr__": lambda: repr(kind),
        "type.__bool__": lambda: bool(kind),
    }


def _shown_armed(value: Unsaving) -> None:
    """Each hook records when its barred read is made — and the ``isinstance`` test a domain test
    must not make would take the object for a saver."""
    for hook, fire in _fired(value).items():
        LEDGER.clear()
        answer = fire()
        assert hook in LEDGER, (hook, LEDGER)
        if hook == "__class__":
            assert answer is True
    LEDGER.clear()


def test_the_domain_test_and_the_reads_class_the_object_outside_and_record_nothing() -> None:
    """Called alone: the domain test classes the object outside ``None | bool |
    BaseCheckpointSaver``, the §4.1 read gives no member and the record, and the gate's route-2
    test gives the reason — and nothing of the object or its class runs. Then the recorders are
    shown armed in the same test."""
    value = Unsaving()
    workflow = _placed("root", value)
    LEDGER.clear()

    assert compiled_path._in_the_domain(value) is False
    reading = compiled_path._checkpointer(workflow)
    hazard = compiled_path._checkpointer_hazard(value)

    assert LEDGER == []
    assert reading.member is None and len(reading.warnings) == 1
    assert reading.warnings[0].detail["value"] == UNSAVING
    assert hazard == _reason(ROOT, UNSAVING).removeprefix(f"{ROOT} ")
    assert all(compiled_path._in_the_domain(held) for held in (None, False, True, InMemorySaver()))
    _shown_armed(value)


@pytest.mark.parametrize("placement", ["root", "child"])
@pytest.mark.drawing_gate_tripwire
def test_a_recording_object_is_declined_and_recorded_with_nothing_run(placement: str) -> None:
    """Asked for, the cross-check is declined with the new reason — at the root, and one ``xray``
    level down — and the default extraction's document carries the record: the top level's, or at
    a child's level EX-21's, which names the value the same way. Nothing records, the domain test,
    the §4.1 read, the gate and the naming included; then, in the same test, the recorders are
    shown armed."""
    value = Unsaving()
    workflow = _placed(placement, value)
    LEDGER.clear()

    asked = extract(workflow, cross_check=True)
    default = extract(workflow)

    assert LEDGER == []
    check = _check(asked)
    label = ROOT if placement == "root" else CHILD
    assert (check.requested, check.performed) == (True, False), check
    assert check.declined == _reason(label, UNSAVING)
    assert canonical_bytes(default.ir) == canonical_bytes(asked.ir)
    if placement == "root":
        assert default.ir.runtime is None
        _top_record(default, UNSAVING)
    else:
        (record,) = _records(default)
        assert record.detail["level"] == "child" and record.detail["value"] == UNSAVING
    _shown_armed(value)


@pytest.mark.parametrize("placement", ["root", "child"])
def test_a_recording_object_by_default_enters_no_gate_and_records_nothing(
    placement: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The default twin (DEC-47 §4 item (k), second kind): not asked, no gate for a drawing is
    entered, the record says not requested, the document carries the record, and nothing of the
    object runs."""
    value = Unsaving()
    workflow = _placed(placement, value)
    LEDGER.clear()

    with monkeypatch.context() as patched:
        ledger = GateLedger.armed(patched)
        envelope = extract(workflow)

    assert (ledger.builder_primary, ledger.gate_inside, ledger.gate_outside) == (1, 0, 0)
    check = _check(envelope)
    assert (check.requested, check.performed, check.declined) == (False, False, None), check
    assert LEDGER == []
    assert len(_records(envelope)) == 1
    _shown_armed(value)


@pytest.mark.parametrize("asked", [False, True], ids=["default", "asked"])
def test_a_builderless_pregel_holding_a_recording_object_is_refused_with_nothing_run(
    asked: bool,
) -> None:
    """With no builder the drawing is the only surface, so the decline is a refusal at the object
    boundary — asked or not — with the same reason, and nothing of the object runs; then, in the
    same test, the recorders are shown armed."""
    value = Unsaving()
    workflow = _placed("builderless", value)
    LEDGER.clear()

    with pytest.raises(ExtractionError) as raised:
        extract(workflow, cross_check=asked)

    assert LEDGER == []
    assert raised.value.reason is ExtractionErrorReason.NO_EXTRACTABLE_SURFACE
    assert _refusal(UNSAVING) in str(raised.value), str(raised.value)
    _shown_armed(value)


class _WatchingMeta(type):
    """A metaclass's own metaclass: each hook a read of the metaclass could run records."""

    def __getattribute__(cls, name: str) -> Any:
        LEDGER.append(f"meta-meta.__getattribute__({name})")
        return type.__getattribute__(cls, name)

    def __eq__(cls, other: object) -> bool:
        LEDGER.append("meta-meta.__eq__")
        return cls is other

    def __hash__(cls) -> int:
        LEDGER.append("meta-meta.__hash__")
        return type.__hash__(cls)

    def __repr__(cls) -> str:
        LEDGER.append("meta-meta.__repr__")
        return "<metaclass>"


class _Classing(type, metaclass=_WatchingMeta):
    """A metaclass whose own metaclass records."""


class Classed(metaclass=_Classing):
    """A class held as the ``checkpointer`` itself: its type is :class:`_Classing`."""


#: How the record names LangGraph's ``InMemorySaver`` class held as the value: by the class's own
#: type — ``ABCMeta`` on the sixteen environments EX-38 measured, its context-manager bases giving
#: it that metaclass — read here off the stock class by plain attribute access, which runs nothing
#: of an author's.
SAVER_CLASS = (
    f"a {type(InMemorySaver).__module__.partition('.')[0]}:{type(InMemorySaver).__qualname__}"
)

#: Values beside the tables, each held as the ``checkpointer``: how the record names it, how a
#: message renders that name, the read a domain test or a naming must not make of it — made by the
#: test itself as the control — and the hooks that read records. The last three rows arm nothing:
#: a ``str``, a ``Decimal`` and a ``float`` bring no author's code, and are there for their names.
MORE: dict[str, tuple[Callable[[], object], object, str, Callable[[Any], object], set[str]]] = {
    "the-class-unsaving": (
        lambda: Unsaving,
        "a tests:_Watching",
        "a tests:_Watching",
        lambda v: (v == True, bool(v), v.__module__, hash(v)),
        {"type.__eq__", "type.__bool__", "type.__getattribute__(__module__)", "type.__hash__"},
    ),
    "a-saver-class": (
        lambda: InMemorySaver,
        SAVER_CLASS,
        SAVER_CLASS,
        lambda v: issubclass(v, BaseCheckpointSaver),
        set(),
    ),
    "a-class-whose-metaclass-records-through-its-own": (
        lambda: Classed,
        "a tests:_Classing",
        "a tests:_Classing",
        lambda v: (type(v).__qualname__, type(v) == object, hash(type(v)), repr(type(v))),
        {
            "meta-meta.__getattribute__(__qualname__)",
            "meta-meta.__eq__",
            "meta-meta.__hash__",
            "meta-meta.__repr__",
        },
    ),
    "a-plain-string": (lambda: "memory", "memory", "'memory'", str.upper, set()),
    "a-decimal": (lambda: Decimal(0), "a decimal:Decimal", "a decimal:Decimal", bool, set()),
    "a-float": (lambda: 1.0, "a builtins:float", "a builtins:float", bool, set()),
}


@pytest.mark.parametrize("name", sorted(MORE))
@pytest.mark.drawing_gate_tripwire
def test_more_values_outside_the_domain_are_classed_and_named_with_nothing_run(name: str) -> None:
    """Values beside the tables: a class held as the value — the recording object's own class, a
    saver class, whose own MRO holds ``BaseCheckpointSaver`` while its type's does not, and a class
    whose metaclass's own metaclass records — a plain string, a ``Decimal`` and a ``float``. Each is
    classed by its type and named, in the record, in the gate's reason at the root and one ``xray``
    level down, and in a builderless ``Pregel``'s refusal, with nothing recorded by this module's
    recorders or the tables'; a plain string is named as itself, quoted in a message. Then, in the
    same test, each recorder is shown armed, and the saver class answers an ``issubclass`` test of
    the value itself as a saver would."""
    make, named, rendered, barred, hooks = MORE[name]
    value = make()
    workflow = _placed("root", value)
    below = _placed("child", value)
    builderless = _placed("builderless", value)
    LEDGER.clear()

    with _recording() as seen:
        default = extract(workflow)
        asked = extract(workflow, cross_check=True)
        mounted = extract(below, cross_check=True)
        with pytest.raises(ExtractionError) as raised:
            extract(builderless)

    assert LEDGER == [] and seen == []
    assert default.ir.runtime is None
    _top_record(default, named)
    assert _check(asked).declined == _reason(ROOT, rendered)
    assert _check(mounted).declined == _reason(CHILD, rendered)
    assert _refusal(rendered) in str(raised.value), str(raised.value)
    answer = barred(value)
    assert hooks <= set(LEDGER), (hooks, LEDGER)
    if name == "a-saver-class":
        assert answer is True
    LEDGER.clear()


# ── Box 3: DEC-49's two properties over the values EX-21 pins at a child's level ─────────────


@pytest.mark.parametrize("name", sorted(tw.RECORDED))
@pytest.mark.drawing_gate_tripwire
def test_classing_and_naming_a_top_level_value_runs_nothing_of_it(name: str) -> None:
    """DEC-49 §3.1's first property at the top level (DEC-49 §3.3, §4): no code of the value, of
    what it holds, of its class or metaclass, or of a name or namespace key of its class runs when
    a top-level value outside the domain is told apart and named — in the record, in the gate's
    reason and in the refusal of a builderless ``Pregel`` holding it — over DEC-48 §4's first
    group's values and the values PD-103 §9 places beside them, the table EX-21 pins at a child's
    level. Each control makes the barred read itself, in the same test, and records."""
    make, named, barred, hooks = tw.RECORDED[name]
    value = make()
    workflow = _placed("root", value)
    below = _placed("child", value)
    builderless = _placed("builderless", value)

    with _recording() as seen:
        default = extract(workflow)
        asked = extract(workflow, cross_check=True)
        mounted = extract(below, cross_check=True)
        with pytest.raises(ExtractionError) as raised:
            extract(builderless)

    assert seen == []
    assert default.ir.runtime is None
    _top_record(default, named)
    assert _check(asked).declined == _reason(ROOT, named)
    assert _check(mounted).declined == _reason(CHILD, named)
    assert _refusal(named) in str(raised.value), str(raised.value)
    assert hooks <= tw._hooks(lambda: barred(value))


@pytest.mark.parametrize("name", sorted(tw.UNCARRIED))
@pytest.mark.drawing_gate_tripwire
def test_a_report_can_carry_what_names_a_top_level_value(name: str) -> None:
    """DEC-49 §3.1's second property at the top level, over an ``int`` beyond ±(2⁵³−1) and text
    UTF-8 cannot encode — a string, a class's qualified name, its module: the record, the
    envelope, the gate's reason and the refusal all encode as UTF-8, where the raw number or text
    does not go into a report (the control, in the same test)."""
    make, named, raw = tw.UNCARRIED[name]
    value = make()

    default = extract(_placed("root", value))
    asked = extract(_placed("root", value), cross_check=True)
    with pytest.raises(ExtractionError) as raised:
        extract(_placed("builderless", value))

    _top_record(default, named)
    to_json(default).encode("utf-8")
    to_json(asked).encode("utf-8")
    declined = _check(asked).declined
    assert declined == _reason(ROOT, named)
    declined.encode("utf-8")
    str(raised.value).encode("utf-8")
    assert tw._not_carried(raw(value))


# ── Box 4: no empty ``runtime`` at the top level (DEC-48 §3.5) ───────────────────────────────


class Unreadable(CompiledStateGraph[Any, Any, Any, Any]):
    """A compiled graph whose ``checkpointer`` the read finds no value for: its class's own
    property raises ``AttributeError`` — and records that it ran, so the read is counted."""

    @property
    def checkpointer(self) -> Any:  # type: ignore[override]
        LEDGER.append("Unreadable.checkpointer")
        raise AttributeError("checkpointer")


class Answering(CompiledStateGraph[Any, Any, Any, Any]):
    """A compiled graph whose class's own property answers ``1`` for ``checkpointer`` — and
    records each time the read is made."""

    @property
    def checkpointer(self) -> Any:  # type: ignore[override]
        LEDGER.append("Answering.checkpointer")
        return 1


def _reclassed(cls: type, **compile_kwargs: Any) -> Any:
    """:func:`_top`'s graph made an instance of ``cls`` — a subclass whose own code answers the
    §4.1 read, INTROSPECTION-SPEC §1's residual."""
    graph = _top(**compile_kwargs)
    object.__setattr__(graph, "__class__", cls)
    return graph


def test_a_compiled_graph_whose_checkpointer_gives_no_value_carries_no_runtime(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """DEC-48 §3.5 at the top level: no gate, no declaration and no ``checkpointer`` value to read
    leave nothing in the ``runtime``, so the compiled path writes none — the builder's own
    document, byte for byte — where the tree this card starts from wrote ``runtime: {}`` on the
    compiled path alone (DEC-48 §5 row 9). The read is made once, and no record accompanies the
    document (DEC-48 §3.9 leaves that unruled; none is written, as before). Not asked, no gate for
    a drawing is entered."""
    workflow = _reclassed(Unreadable)
    LEDGER.clear()

    with monkeypatch.context() as patched:
        ledger = GateLedger.armed(patched)
        envelope = extract(workflow)

    assert (ledger.builder_primary, ledger.gate_inside, ledger.gate_outside) == (1, 0, 0)
    assert LEDGER == ["Unreadable.checkpointer"]
    assert envelope.ir.runtime is None
    assert b'"runtime"' not in canonical_bytes(envelope.ir)
    assert envelope.warnings_of(ExtractionWarningCode.UNSUPPORTED_CONSTRUCT) == ()
    builder = extract(workflow.builder)
    assert canonical_bytes(envelope.ir) == canonical_bytes(builder.ir)


def test_a_gate_beside_a_checkpointer_that_gives_no_value_keeps_its_runtime(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """No member, and still a ``runtime`` where something else is in it: beside an interrupt gate
    the block is written, holding the gate and no ``checkpointer`` — as before this card."""
    envelope = _by_default(_reclassed(Unreadable, interrupt_before=["a"]), monkeypatch)

    assert envelope.ir.runtime == Runtime(interrupts=Interrupts(before=("a",)))
    assert _records(envelope) == []


def test_the_top_level_read_takes_the_member_once(monkeypatch: pytest.MonkeyPatch) -> None:
    """The §4.1 read takes the member once, as before this card (the card's "add a read of the
    member" bars a second): a subclass's property answering ``1`` runs once per default
    extraction, and the value is classed and named from that one read."""
    workflow = _reclassed(Answering)
    LEDGER.clear()

    envelope = _by_default(workflow, monkeypatch)

    assert LEDGER == ["Answering.checkpointer"]
    assert envelope.ir.runtime is None
    _top_record(envelope, 1)


@pytest.mark.drawing_gate_tripwire
def test_the_top_level_read_takes_the_member_once_when_the_cross_check_is_asked_for() -> None:
    """Asked for the cross-check, the read is still made once: the gate's key declines the
    subclass by its type before it reads any member of it (DEC-44 §3.1), and the §4.1 read takes
    the member once, as in a default extraction."""
    workflow = _reclassed(Answering)
    LEDGER.clear()

    envelope = extract(workflow, cross_check=True)

    assert LEDGER == ["Answering.checkpointer"]
    check = _check(envelope)
    assert (check.requested, check.performed) == (True, False), check
    assert check.declined is not None and "a subclass rather than" in check.declined
    _top_record(envelope, 1)


# ── Box 5: what must not move ─────────────────────────────────────────────────────────────────


class AuthorSaver(InMemorySaver):
    """A saver of the author's class — in the domain, so it keeps its member, and route 2
    declines its drawing with the reason it has always had."""


#: Each value in the domain: the member it keeps, and the reason an asked cross-check is declined
#: with (``None`` where it is performed).
KEPT: dict[str, tuple[Callable[[], object], Checkpointer, str | None]] = {
    "none": (lambda: None, Checkpointer(present=False), None),
    "false": (lambda: False, Checkpointer(present=False), None),
    "true": (lambda: True, Checkpointer(present=True), None),
    "saver": (InMemorySaver, Checkpointer(present=True), None),
    "author-saver": (
        AuthorSaver,
        Checkpointer(present=True),
        (
            f"{ROOT} binds the user-defined checkpointer tests:AuthorSaver, whose "
            "`get_next_version()` the drawing calls once per write-application"
        ),
    ),
}


@pytest.mark.parametrize("name", sorted(KEPT))
@pytest.mark.drawing_gate_tripwire
def test_a_value_in_the_domain_keeps_its_member_and_its_cross_check(name: str) -> None:
    """``None``, ``False``, ``True`` and a saver keep the ``runtime.checkpointer`` they had, with
    no record; their asked cross-check is performed, but for a saver of the author's class, which
    route 2 declines with its own reason, unchanged."""
    make, member, declined = KEPT[name]
    workflow = _top(make())

    default = extract(workflow)
    asked = extract(workflow, cross_check=True)

    assert default.ir.runtime == Runtime(checkpointer=member)
    assert _records(default) == [] and _records(asked) == []
    check = _check(asked)
    assert check.requested is True
    assert (check.performed, check.declined) == (declined is None, declined), check
