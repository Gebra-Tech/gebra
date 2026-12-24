"""Reading a mounted child runs nothing of its author's: the tripwires (WA-07; EX-21).

What :mod:`gebra.extraction.children` reads of a mounted graph, armed with recorders and extracted
at every place such a graph can stand — mounted one and two levels down, under a builder handed in
and under a compiled one (:data:`PLACES`). DEC-48 §4's four groups for this path, in its order:

1. the domain test of a child's ``checkpointer`` and the naming of a value outside it — with
   DEC-49 §3.1's two properties, that naming runs nothing the value brings and gives what a
   report can carry;
2. a subclass that shadows the member, the one read that may run the author's code;
3. the whole ledger of a child whose every attribute read records;
4. a child whose instance dictionary is a recording ``dict``.

Then the other reads the expansion makes for the first time: the interrupt lists and their
entries, an instance-dictionary key that only hashes as a member's name, the child's builder, a
routing declaration held in a type of the author's, and members a drawing or a channel read would
run. Each recorder has an armed control, the barred read made by the test itself: in the same
test, but for the routing declarations and the guarded interpreter, whose controls are tests
beside them. What a fixture *does* record is pinned exactly, so a read that appears or goes
turns a test red. The last section runs every shape in a guarded interpreter.

The three reads behind a level's provenance record — the child's ``with_config`` binding, its
``node_error_handler_map`` and its builder's folded defaults (DEC-48 §3.2) — are in the ledgers
here too; what they reach is armed in ``test_child_provenance_tripwires.py``.
"""

from __future__ import annotations

import contextlib
import subprocess
import sys
import types
import warnings
from collections import Counter
from collections.abc import Callable, Iterator
from pathlib import Path
from typing import Any

import pytest
from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph

from gebra import ExtractionError, extract
from gebra.annotations import CONTRACT_ATTRIBUTE, RUNTIME_ATTRIBUTE, NodeContract
from gebra.extraction import (
    ExtractionDisclosureCode,
    ExtractionEnvelope,
    ExtractionErrorReason,
    ExtractionWarningCode,
    to_json,
)
from gebra.ir.canonical import CanonicalizationError, canonical_foreign_bytes
from gebra.ir.models import Compensation, Subgraph
from tests import substrate
from tests.extraction.test_child_discovery import ForeignProtocol
from tests.extraction.test_child_expansion import RAN, Leg, _around, _body, _leg
from tests.sample_workflows import sentinel_declarations as sd
from tests.sample_workflows import sentinel_graph as sg

REPO_ROOT = str(Path(__file__).resolve().parents[2])

#: The function that reads a builder's folded node defaults.
FOLDED_DEFAULTS = "gebra.extraction.compiled:_folded_defaults"

# ── The recorder ─────────────────────────────────────────────────────────────────────────

#: (hook, the gebra function it was reached from), while armed.
CALLS: list[tuple[str, str]] = []
_armed = {"on": False}


def _record(hook: str) -> None:
    if not _armed["on"]:
        return
    frame: types.FrameType | None = sys._getframe(1)
    while frame is not None:
        module = str(frame.f_globals.get("__name__"))
        if module.startswith("gebra."):
            CALLS.append((hook, f"{module}:{_function(frame)}"))
            return
        frame = frame.f_back
    CALLS.append((hook, "the test"))


def _function(frame: types.FrameType) -> str:
    """The function a frame runs — its caller's, for the frame a comprehension keeps on 3.10/3.11."""
    while frame.f_code.co_name in {"<listcomp>", "<setcomp>", "<dictcomp>", "<genexpr>"}:
        assert frame.f_back is not None
        frame = frame.f_back
    return frame.f_code.co_name


@pytest.fixture(autouse=True)
def _ledgers() -> Iterator[None]:
    """Each test starts disarmed with empty ledgers, and ends with no body run."""
    for ledger in (RAN, CALLS, sg.TRIPPED, sg.LABEL_READS):
        ledger.clear()
    yield
    _armed["on"] = False
    assert (RAN, sg.TRIPPED) == ([], [])


def _during(read: Callable[[], Any]) -> list[tuple[str, str]]:
    """What ``read`` makes the recorders see, whatever it answers or raises."""
    CALLS.clear()
    _armed["on"] = True
    try:
        with contextlib.suppress(Exception):  # a control's record is the point, not its outcome
            read()
    finally:
        _armed["on"] = False
    seen = list(CALLS)
    CALLS.clear()
    return seen


def _hooks(read: Callable[[], Any]) -> set[str]:
    """The hooks ``read`` reached — how an armed control shows its recorder is live."""
    return {hook for hook, _ in _during(read)}


# ── The places ───────────────────────────────────────────────────────────────────────────

#: Where a child is mounted: how deep, and under a builder or a compiled graph.
PLACES: dict[str, tuple[int, str]] = {
    "one-down-builder": (1, "builder"),
    "one-down-compiled": (1, "compiled"),
    "two-down-builder": (2, "builder"),
    "two-down-compiled": (2, "compiled"),
}
EVERYWHERE = pytest.mark.parametrize("place", sorted(PLACES))


def _placed(child: Any, place: str) -> Any:
    """The graph to extract: ``child`` mounted where ``place`` says."""
    depth, path = PLACES[place]
    parent = _around(child)
    if depth == 2:
        parent = _around(_around(child, "leg", Leg).compile())
    return parent.compile() if path == "compiled" else parent


def _carrier(place: str) -> tuple[str, ...]:
    """The ids from the top to the node ``child`` is mounted as."""
    return ("sub",) if PLACES[place][0] == 1 else ("sub", "sub/leg")


def _extracted(
    workflow: Any, plant: Callable[[], None] | None = None
) -> tuple[ExtractionEnvelope, list[tuple[str, str]]]:
    """``workflow`` extracted with the recorders armed, and what they saw.

    ``plant`` runs first, disarmed: for an object ``compile()`` itself would read or refuse, put
    in place once the graphs around it are compiled.
    """
    if plant is not None:
        plant()
    found: list[ExtractionEnvelope] = []
    CALLS.clear()
    _armed["on"] = True
    try:
        found.append(extract(workflow))
    finally:
        _armed["on"] = False
    seen = list(CALLS)
    CALLS.clear()
    (envelope,) = found
    return envelope, seen


def _level(envelope: ExtractionEnvelope, place: str) -> Subgraph | None:
    """The level mounted at ``place``'s carrier, or ``None`` when it was left unexpanded."""
    nodes = envelope.ir.nodes
    level: Subgraph | None = None
    for carrier in _carrier(place):
        (level,) = (node.subgraph for node in nodes if node.id == carrier)
        if level is None:
            return None
        nodes = level.nodes
    return level


def _reason(envelope: ExtractionEnvelope, place: str) -> str:
    """Why the mount at ``place`` was left unexpanded."""
    (record,) = envelope.disclosures_of(ExtractionDisclosureCode.SUBGRAPH_READ_AS_ONE_NODE)
    assert record.node == _carrier(place)[-1]
    return str(record.detail["reason"])


# ── Recording objects ────────────────────────────────────────────────────────────────────


class Recording:
    """An object whose every comparison, truth, hash and rendering hook records."""

    def __eq__(self, other: object) -> bool:
        _record("__eq__")
        return False

    def __ne__(self, other: object) -> bool:
        _record("__ne__")
        return True

    def __hash__(self) -> int:
        _record("__hash__")
        return 7

    def __bool__(self) -> bool:
        _record("__bool__")
        return False

    def __repr__(self) -> str:
        _record("__repr__")
        return "recording"

    def __str__(self) -> str:
        _record("__str__")
        return "recording"

    def __format__(self, spec: str) -> str:
        _record("__format__")
        return "recording"


class Sized:
    """Records its ``__len__`` — what a truth test asks of a class that defines no ``__bool__``."""

    def __len__(self) -> int:
        _record("__len__")
        return 0


def _claiming(claimed: type) -> Any:
    """An object whose ``__class__`` property answers ``claimed``, and records that it was asked."""

    class Claiming:
        @property  # type: ignore[misc]
        def __class__(self) -> type:
            _record("__class__")
            return claimed

    return Claiming()


class _ReadMeta(type):
    """A metaclass that records every attribute read of its classes, ``__module__`` among them."""

    def __getattribute__(cls, name: str) -> Any:
        _record(f"type.{name}")
        return type.__getattribute__(cls, name)

    @property
    def __module__(cls) -> str:  # type: ignore[override]
        _record("type.__module__")
        return "elsewhere"


class ReadByMeta(metaclass=_ReadMeta):
    pass


class _ComparedMeta(type):
    """A metaclass whose classes record being compared and hashed."""

    def __eq__(cls, other: object) -> bool:
        _record("type.__eq__")
        return cls is other

    def __hash__(cls) -> int:
        _record("type.__hash__")
        return type.__hash__(cls)


class ComparedByMeta(metaclass=_ComparedMeta):
    pass


class Text(str):
    """A ``str`` subclass whose methods record."""

    __slots__ = ()

    def __eq__(self, other: object) -> bool:
        _record("text.__eq__")
        return str.__eq__(self, other)

    def __ne__(self, other: object) -> bool:
        _record("text.__ne__")
        return str.__ne__(self, other)

    def __hash__(self) -> int:
        _record("text.__hash__")
        return str.__hash__(self)

    def __lt__(self, other: str) -> bool:
        _record("text.__lt__")
        return str.__lt__(self, other)

    def __len__(self) -> int:
        _record("text.__len__")
        return str.__len__(self)

    def __bool__(self) -> bool:
        _record("text.__bool__")
        return str.__len__(self) > 0

    def __repr__(self) -> str:
        _record("text.__repr__")
        return str.__repr__(self)

    def __str__(self) -> str:
        _record("text.__str__")
        return str.__str__(self)

    def __format__(self, spec: str) -> str:
        _record("text.__format__")
        return str.__format__(self, spec)

    def partition(self, separator: str) -> tuple[str, str, str]:
        _record("text.partition")
        return str.partition(self, separator)

    def replace(self, *args: Any, **kwargs: Any) -> str:
        _record("text.replace")
        return str.replace(self, *args, **kwargs)

    def encode(self, *args: Any, **kwargs: Any) -> bytes:
        _record("text.encode")
        return str.encode(self, *args, **kwargs)


class Number(int):
    """An ``int`` subclass whose comparison, truth and rendering record."""

    def __eq__(self, other: object) -> bool:
        _record("number.__eq__")
        return int.__eq__(self, other)

    def __hash__(self) -> int:
        _record("number.__hash__")
        return int.__hash__(self)

    def __bool__(self) -> bool:
        _record("number.__bool__")
        return int.__bool__(self)

    def __le__(self, other: int) -> bool:
        _record("number.__le__")
        return int.__le__(self, other)

    def __ge__(self, other: int) -> bool:
        _record("number.__ge__")
        return int.__ge__(self, other)

    def __repr__(self) -> str:
        _record("number.__repr__")
        return int.__repr__(self)


class HashesAs:
    """A key that is no string and hashes as ``name``, so a hashing lookup of it compares."""

    def __init__(self, name: str) -> None:
        self._name = name

    def __hash__(self) -> int:
        return hash(self._name)

    def __eq__(self, other: object) -> bool:
        _record(f"key[{self._name}].__eq__")
        return False


def _renamed(qualname: object = None, module: object = None) -> Any:
    """An instance of a fresh class given these names."""

    class Renamed:
        pass

    if qualname is not None:
        Renamed.__qualname__ = qualname  # type: ignore[assignment]
    if module is not None:
        Renamed.__module__ = module  # type: ignore[assignment]
    return Renamed()


def _namespaced(*keys: Any) -> Any:
    """An instance of a class whose namespace holds ``keys`` before its own ``__module__``."""
    with warnings.catch_warnings():  # CPython 3.13 warns of a key that is no string
        warnings.simplefilter("ignore", RuntimeWarning)
        return type("Namespaced", (), {key: "elsewhere" for key in keys})()


def _module_of(value: object) -> Any:
    return type.__dict__["__module__"].__get__(type(value))


# ── Group 1: the domain test and the value's naming ──────────────────────────────────────

#: Each value a child's ``checkpointer`` may hold outside the domain: the value, how its record
#: names it, the read its recorders bar — made by the test as the control — and the hooks that
#: control must record. DEC-48 §4's first group, then DEC-49 §3.1's first property over the
#: values that group does not reach.
RECORDED: dict[str, tuple[Callable[[], Any], str, Callable[[Any], Any], set[str]]] = {
    "compared": (
        Recording,
        "a tests:Recording",
        lambda v: (v in (None, True, False), v != 1, hash(v)),
        {"__eq__", "__ne__", "__hash__"},
    ),
    "tested-for-truth": (Recording, "a tests:Recording", bool, {"__bool__"}),
    "rendered": (
        Recording,
        "a tests:Recording",
        lambda v: (repr(v), str(v), f"{v}"),
        {"__repr__", "__str__", "__format__"},
    ),
    "sized": (Sized, "a tests:Sized", bool, {"__len__"}),
    "claims-a-saver": (
        lambda: _claiming(InMemorySaver),
        "a tests:_claiming.<locals>.Claiming",
        lambda v: isinstance(v, BaseCheckpointSaver),
        {"__class__"},
    ),
    "claims-a-bool": (
        lambda: _claiming(bool),
        "a tests:_claiming.<locals>.Claiming",
        lambda v: isinstance(v, bool),
        {"__class__"},
    ),
    "claims-a-string": (
        lambda: _claiming(str),
        "a tests:_claiming.<locals>.Claiming",
        lambda v: isinstance(v, str),
        {"__class__"},
    ),
    "read-by-its-metaclass": (
        ReadByMeta,
        "a tests:ReadByMeta",
        lambda v: (type(v).__module__, type(v).__qualname__),
        {"type.__module__", "type.__qualname__"},
    ),
    "compared-by-its-metaclass": (
        ComparedByMeta,
        "a tests:ComparedByMeta",
        lambda v: BaseCheckpointSaver in type.__dict__["__mro__"].__get__(type(v)),
        {"type.__eq__"},
    ),
    "hashed-by-its-metaclass": (
        ComparedByMeta,
        "a tests:ComparedByMeta",
        lambda v: type(v) in {BaseCheckpointSaver},
        {"type.__hash__"},
    ),
    "qualname-a-text": (
        lambda: _renamed(qualname=Text("Named")),
        "a tests:Named",
        lambda v: f"{type.__dict__['__qualname__'].__get__(type(v))}",
        {"text.__format__"},
    ),
    "module-a-text": (
        lambda: _renamed(qualname="Named", module=Text("named.module")),
        "a named:Named",
        lambda v: _module_of(v).partition("."),
        {"text.partition"},
    ),
    "a-text": (
        lambda: Text("memory"),
        "a tests:Text",
        lambda v: (v == "memory", f"{v}", v.encode()),
        {"text.__eq__", "text.__format__", "text.encode"},
    ),
    "a-number": (
        lambda: Number(7),
        "a tests:Number",
        lambda v: (v == 1, bool(v), -1 <= v <= 9, f"{v!r}"),
        {"number.__eq__", "number.__bool__", "number.__ge__", "number.__le__", "number.__repr__"},
    ),
    "module-no-string": (
        lambda: _renamed(qualname="Named", module=_claiming(str)),
        "a :Named",
        lambda v: isinstance(_module_of(v), str),
        {"__class__"},
    ),
    "namespace-key-spelled-module": (
        lambda: _namespaced(Text("__module__")),
        "a :Namespaced",
        lambda v: type.__dict__["__dict__"].__get__(type(v)).get("__module__"),
        {"text.__eq__"},
    ),
    "namespace-key-hashing-as-module": (
        lambda: _namespaced(HashesAs("__module__")),
        "a tests:Namespaced",
        lambda v: type.__dict__["__dict__"].__get__(type(v)).get("__module__"),
        {"key[__module__].__eq__"},
    ),
    "a-list-of-one": (lambda: [Recording()], "a builtins:list", repr, {"__repr__"}),
}


@pytest.mark.parametrize("name", sorted(RECORDED))
@EVERYWHERE
def test_classing_and_naming_a_childs_checkpointer_runs_nothing_of_it(
    name: str, place: str
) -> None:
    """DEC-48 §3.1's domain test and DEC-49 §3.1's first property: no code of the value, of what
    it holds, of its class or metaclass, or of a name or namespace key of its class runs when a
    value outside the domain is told apart and named. The value that claims a saver's class is
    outside the domain: the test reads its type."""
    make, named, barred, hooks = RECORDED[name]
    value = make()
    child = _leg().compile()

    envelope, seen = _extracted(
        _placed(child, place), lambda: setattr(child, "checkpointer", value)
    )

    assert seen == []
    (record,) = envelope.warnings_of(ExtractionWarningCode.UNSUPPORTED_CONSTRUCT)
    assert record.detail["construct"] == "checkpointer-outside-domain"
    assert record.detail["value"] == named
    assert record.detail["level"] == _carrier(place)[-1]
    level = _level(envelope, place)
    assert level is not None and level.runtime is None
    assert hooks <= _hooks(lambda: barred(value))


def _not_carried(value: object) -> bool:
    """Whether a report could not carry ``value`` as it stands."""
    try:
        canonical_foreign_bytes({"value": value})
    except (CanonicalizationError, UnicodeEncodeError):
        return True
    return False


#: Each value whose plain rendering no report could carry, how its record names it, and the raw
#: thing the control shows is not carried — DEC-49 §3.1's second property.
UNCARRIED: dict[str, tuple[Callable[[], Any], str, Callable[[Any], object]]] = {
    "a-number-past-the-range": (
        lambda: 2**53,
        "an integer outside the I-JSON exact range ±(2**53−1)",
        lambda v: v,
    ),
    "a-string-no-utf-8-encodes": (
        lambda: "lone \udc80",
        "a string holding a lone surrogate",
        lambda v: v,
    ),
    "a-class-name-no-utf-8-encodes": (
        lambda: _renamed(qualname="lone \udc80"),
        "a tests:<unnamed>",
        lambda v: type(v).__qualname__,
    ),
    "a-module-no-utf-8-encodes": (
        lambda: _renamed(qualname="Named", module="lone \udc80"),
        "a :Named",
        lambda v: type(v).__module__,
    ),
}


@pytest.mark.parametrize("name", sorted(UNCARRIED))
@EVERYWHERE
def test_a_report_can_carry_what_names_a_childs_checkpointer(name: str, place: str) -> None:
    """DEC-49 §3.1's second property, over an ``int`` beyond ±(2⁵³−1) and text UTF-8 cannot
    encode: the record serializes, where the raw text or number does not."""
    make, named, raw = UNCARRIED[name]
    value = make()
    child = _leg().compile()

    envelope, _ = _extracted(_placed(child, place), lambda: setattr(child, "checkpointer", value))

    (record,) = envelope.warnings_of(ExtractionWarningCode.UNSUPPORTED_CONSTRUCT)
    assert record.detail["value"] == named
    to_json(envelope).encode("utf-8")
    assert _not_carried(raw(value))


# ── Group 2: a subclass that shadows the member ──────────────────────────────────────────


def _refusing() -> Any:
    """A child whose own reading refuses: a routing label that is no string."""
    graph = _leg()
    graph.add_conditional_edges("search", _body("route"), {True: "write", False: END})
    return graph.compile()


class Unreadable(CompiledStateGraph[Any, Any, Any, Any]):
    """A compiled graph whose ``checkpointer`` is a property with no value to give."""

    @property
    def checkpointer(self) -> Any:  # type: ignore[override]
        _record("checkpointer")
        raise AttributeError("no checkpointer")


def _failing(member: str, error: Exception) -> type:
    """A compiled graph's class whose ``member`` is a property that fails some other way."""

    def read(self: Any) -> Any:
        raise error

    return type("Failing", (CompiledStateGraph,), {member: property(read)})


def _reclass(child: Any, cls: type) -> Callable[[], None]:
    return lambda: setattr(child, "__class__", cls)


@EVERYWHERE
def test_a_child_whose_checkpointer_gives_no_value_is_read_no_further(place: str) -> None:
    """DEC-48 §3.1: the property is read once and nothing else of the child's is, its builder — whose
    every read records — included: the mount is left unexpanded for that reason, so the refusal
    waiting inside it is never reached and no record of its interior is written. The same child
    without the property refuses."""
    child, control = _refusing(), _refusing()

    def arm() -> None:
        _reclass(child, Unreadable)()
        _reclass(vars(child)["builder"], ObservedBuilder)()

    envelope, seen = _extracted(_placed(child, place), arm)

    assert seen == [("checkpointer", "gebra.extraction.children:_read_checkpointer")]
    assert _hooks(lambda: vars(child)["builder"].nodes) == {"nodes"}
    assert _reason(envelope, place) == "checkpointer-unreadable"
    assert {w.code for w in envelope.warnings} == {ExtractionWarningCode.CONTRACT_DEFAULTED}
    assert _reason(_extracted(_placed(control, place))[0], place) == "child-refused"


@pytest.mark.parametrize("typed", [False, True], ids=["untyped", "typed"])
@pytest.mark.parametrize(
    "member", ["checkpointer", "interrupt_before_nodes", "interrupt_after_nodes"]
)
@EVERYWHERE
def test_a_read_of_the_mounted_object_that_raises_otherwise_propagates(
    member: str, typed: bool, place: str
) -> None:
    """The reads pass ``AttributeError`` alone; the author's own failure is the extraction's, as
    it is of the same object extracted at the top level — however deep the object stands, and
    though it raise a typed refusal, which is none of a child's reading."""
    error: Exception = RuntimeError("the author's own failure")
    if typed:
        reason = ExtractionErrorReason.CONSTRUCT_NOT_CARRIED
        error = ExtractionError("the author's own failure", reason=reason, object_type="tests:x")
    child = _leg().compile()
    workflow = _placed(child, place)
    _reclass(child, _failing(member, error))()

    for handed in (workflow, child):
        with pytest.raises(type(error)) as raised:
            extract(handed)
        assert raised.value is error


# ── Group 3: every attribute read of the mounted object ──────────────────────────────────


class Observed(CompiledStateGraph[Any, Any, Any, Any]):
    """A compiled graph whose every attribute read records."""

    def __getattribute__(self, name: str) -> Any:
        _record(name)
        return object.__getattribute__(self, name)


#: What the expansion reads of the mounted object through its own attribute access.
EXPANSION_READS = Counter(
    {
        ("checkpointer", "gebra.extraction.children:_read_checkpointer"): 1,
        ("interrupt_before_nodes", "gebra.extraction.compiled:_gate_ids"): 1,
        ("interrupt_after_nodes", "gebra.extraction.compiled:_gate_ids"): 1,
        ("node_error_handler_map", "gebra.extraction.compiled:_error_handlers"): 1,
    }
)

#: What every node's bound object is read for, a mounted graph's included: the contract walk's
#: wrapper members and its class checks, the digests', and the mount check's own.
BOUND_OBJECT_READS = {
    ("__class__", "gebra.extraction.contracts:walk"),
    ("__class__", "gebra.extraction.contracts:_inward"),
    ("__class__", "gebra.extraction.builder:_mounts_compiled_graph"),
    ("__class__", "gebra.extraction.digests:digests_for"),
    ("__dict__", "gebra.annotations.contract:read_contract"),
    ("__wrapped__", "gebra.extraction.contracts:_inward"),
    ("func", "gebra.extraction.contracts:_inward"),
    ("afunc", "gebra.extraction.contracts:_inward"),
    ("coroutine", "gebra.extraction.contracts:_inward"),
    ("bound", "gebra.extraction.contracts:_inward"),
}


@EVERYWHERE
def test_the_expansion_reads_four_names_of_the_mounted_object(place: str) -> None:
    """The whole ledger: what the same child records left unexpanded — its ``builder`` taken out
    of its instance dictionary, so the mount is ``no-builder`` — and, over it, its
    ``checkpointer``, its two interrupt lists and its ``node_error_handler_map``, each once. The
    unexpanded ledger is not empty, so the recorder is live, and holds none of the four."""
    child, opaque = _leg().compile(), _leg().compile()

    expanded, seen = _extracted(_placed(child, place), _reclass(child, Observed))
    del vars(opaque)["builder"]
    unexpanded, baseline = _extracted(_placed(opaque, place), _reclass(opaque, Observed))

    assert _level(expanded, place) is not None
    assert _reason(unexpanded, place) == "no-builder"
    assert set(baseline) == BOUND_OBJECT_READS
    assert Counter(seen) - Counter(baseline) == EXPANSION_READS
    assert Counter(baseline) - Counter(seen) == Counter()


class ObservedProtocol(ForeignProtocol):  # type: ignore[misc, valid-type, unused-ignore]
    """A ``PregelProtocol`` implementation that is no ``Pregel``, whose every attribute read
    records — a property's included, since attribute access reaches ``__getattribute__`` first."""

    def __getattribute__(self, name: str) -> Any:
        _record(name)
        return object.__getattribute__(self, name)


#: What a protocol mount is read for: what every node's bound object is, and the direct-mount
#: read's protocol form — no ``builder``, ``checkpointer``, getter or interior member (EX-22).
PROTOCOL_MOUNT_READS = BOUND_OBJECT_READS | {
    ("__class__", "gebra.extraction.builder:_mounts_protocol"),
}


@EVERYWHERE
def test_a_protocol_mount_is_read_as_every_bound_object_is(place: str) -> None:
    """DEC-39 §3.4: ``no-builder``, and of it only what every bound object is read for, the
    protocol form's own class check added — the whole ledger, asked for the cross-check or not.
    Armed control: a read the test makes records."""
    mount = ObservedProtocol()
    workflow = _placed(mount, place)

    envelope, seen = _extracted(workflow)
    asked = set(seen)
    if PLACES[place][1] == "compiled":
        CALLS.clear()
        _armed["on"] = True
        try:
            extract(workflow, cross_check=True)
        finally:
            _armed["on"] = False
        asked = set(CALLS)
        CALLS.clear()

    assert _reason(envelope, place) == "no-builder"
    assert set(seen) == asked == PROTOCOL_MOUNT_READS
    assert _hooks(lambda: getattr(mount, "checkpointer", None)) == {"checkpointer"}


class Compared(CompiledStateGraph[Any, Any, Any, Any]):
    """A compiled graph whose truth, length, comparison and hash record."""

    def __bool__(self) -> bool:
        _record("__bool__")
        return False

    def __len__(self) -> int:
        _record("__len__")
        return 0

    def __eq__(self, other: object) -> bool:
        _record("__eq__")
        return True

    def __hash__(self) -> int:
        _record("__hash__")
        return 0


@EVERYWHERE
def test_a_mounted_object_is_neither_compared_nor_tested_for_truth(place: str) -> None:
    """The hooks no attribute read shows: a mounted graph that is false, empty and equal to every
    object is expanded like any other, and asked none of it."""
    child: Any = _leg().compile()

    envelope, seen = _extracted(_placed(child, place), _reclass(child, Compared))

    assert seen == []
    assert _level(envelope, place) is not None
    assert _hooks(lambda: (bool(child), len(child), child == 1, hash(child))) == {
        "__bool__",
        "__len__",
        "__eq__",
        "__hash__",
    }


# ── Group 4: the instance dictionary ─────────────────────────────────────────────────────


class RecordingDict(dict[Any, Any]):
    """A dictionary whose own reads record."""

    def get(self, *args: Any) -> Any:
        _record("dict.get")
        return dict.get(self, *args)

    def __getitem__(self, key: Any) -> Any:
        _record("dict.__getitem__")
        return dict.__getitem__(self, key)

    def __contains__(self, key: object) -> bool:
        _record("dict.__contains__")
        return dict.__contains__(self, key)

    def __iter__(self) -> Iterator[Any]:
        _record("dict.__iter__")
        return dict.__iter__(self)

    def __len__(self) -> int:
        _record("dict.__len__")
        return dict.__len__(self)

    def keys(self) -> Any:
        _record("dict.keys")
        return dict.keys(self)

    def items(self) -> Any:
        _record("dict.items")
        return dict.items(self)

    def values(self) -> Any:
        _record("dict.values")
        return dict.values(self)


def _with_dictionary(child: Any, made: Callable[[dict[Any, Any]], dict[Any, Any]]) -> None:
    child.__dict__ = made(dict(vars(child)))


@EVERYWHERE
def test_a_childs_own_dictionary_answers_for_nothing(place: str) -> None:
    """The ``builder``, ``checkpointer``, interrupt-list, ``config`` and ``node_error_handler_map``
    reads pass over a ``dict`` subclass's own methods — and find what it holds, so the recorder's
    silence is over reads that were made."""
    child: Any = _leg().compile(checkpointer=False, interrupt_before=["write"])
    child = child.with_config(recursion_limit=7)
    child.node_error_handler_map = {"search": "write"}

    envelope, seen = _extracted(
        _placed(child, place), lambda: _with_dictionary(child, RecordingDict)
    )

    assert seen == []
    level = _level(envelope, place)
    assert level is not None and level.runtime is not None
    assert level.runtime.checkpointer is not None and not level.runtime.checkpointer.present
    assert level.runtime.interrupts is not None and level.runtime.interrupts.before is not None
    at = _carrier(place)[-1]
    levels = envelope.extracted_from.child_levels
    assert levels is not None
    binding = levels[at].recursion_limit_binding
    assert binding is not None and binding.value == 7
    assert levels[at].error_handlers == {f"{at}/search": f"{at}/write"}
    held = child.__dict__
    assert type(held) is RecordingDict
    assert _hooks(lambda: (held.get("builder"), "builder" in held, list(held.items()))) == {
        "dict.get",
        "dict.__contains__",
        "dict.items",
    }


# ── A key of that dictionary that only hashes as a member's name ─────────────────────────

#: Each member the expansion reads by attribute access, and the function that reads it.
BY_ATTRIBUTE = {
    "checkpointer": "gebra.extraction.children:_read_checkpointer",
    "interrupt_before_nodes": "gebra.extraction.compiled:_gate_ids",
    "interrupt_after_nodes": "gebra.extraction.compiled:_gate_ids",
    "node_error_handler_map": "gebra.extraction.compiled:_error_handlers",
}


@pytest.mark.parametrize("absent", [False, True], ids=["ahead-of-it", "with-it-absent"])
@pytest.mark.parametrize("member", sorted(BY_ATTRIBUTE))
@EVERYWHERE
def test_a_key_hashing_as_a_childs_member_is_compared_by_that_read_alone(
    member: str, absent: bool, place: str
) -> None:
    """The one call an attribute read makes of an instance dictionary's own keys: the lookup meets
    a key of the same hash first and asks it (DEC-48 §3.9's residual, as at the top level). Pinned
    where it happens and nowhere else — the ``builder`` read, which iterates instead, makes none —
    and not by count: a lookup's probing can meet one key twice, by the process's hash seed."""
    planted, also = HashesAs(member), HashesAs("builder")

    def made(held: dict[Any, Any]) -> dict[Any, Any]:
        rest = {name: value for name, value in held.items() if not (absent and name == member)}
        return {planted: None, also: None, **rest}

    child = _leg().compile()
    envelope, seen = _extracted(_placed(child, place), lambda: _with_dictionary(child, made))

    assert set(seen) == {(f"key[{member}].__eq__", BY_ATTRIBUTE[member])}
    assert _level(envelope, place) is not None
    assert _hooks(lambda: getattr(child, member, None)) == {f"key[{member}].__eq__"}
    assert _hooks(lambda: child.__dict__.get("builder")) == {"key[builder].__eq__"}


# ── The interrupt lists and their entries ────────────────────────────────────────────────


class RecordingList(list[Any]):
    """A list whose own iterator, length and truth record."""

    def __iter__(self) -> Iterator[Any]:
        _record("list.__iter__")
        return list.__iter__(self)

    def __len__(self) -> int:
        _record("list.__len__")
        return list.__len__(self)

    def __bool__(self) -> bool:
        _record("list.__bool__")
        return list.__len__(self) > 0


class ClaimingList(list[Any]):
    """A list whose class read records."""

    @property  # type: ignore[misc]
    def __class__(self) -> Any:
        _record("list.__class__")
        return list


class Yields:
    """An iterator of its own, in no list."""

    def __init__(self, *held: str) -> None:
        self._held = list(held)

    def __iter__(self) -> Iterator[str]:
        return self

    def __next__(self) -> str:
        _record("iterator.__next__")
        if not self._held:
            raise StopIteration
        return self._held.pop()


#: A child's ``interrupt_before_nodes``, what reading it runs at a child as at the top level, and
#: the gates read: DEC-48 §3.9's residual for the list and for each kind of entry — with, last,
#: the two entries that run nothing.
GATES: dict[str, tuple[Callable[[], Any], list[str], int, Callable[[Any], Any], set[str]]] = {
    "a-list-subclass": (
        lambda: RecordingList(["write"]),
        ["list.__iter__"],
        1,
        lambda v: (list(v), bool(v), len(v)),
        {"list.__iter__", "list.__bool__", "list.__len__"},
    ),
    "a-list-that-claims-its-class": (
        lambda: ClaimingList(["write"]),
        ["list.__class__", "list.__class__"],
        1,
        lambda v: isinstance(v, str),
        {"list.__class__"},
    ),
    "an-iterator": (
        lambda: Yields("write"),
        ["iterator.__next__", "iterator.__next__"],
        1,
        next,
        {"iterator.__next__"},
    ),
    "a-text-for-the-sentinel": (
        lambda: Text("*"),
        ["text.__eq__"],
        2,
        lambda v: v == "*",
        {"text.__eq__"},
    ),
    "a-text-for-the-list": (
        lambda: Text("write"),
        ["text.__eq__", "text.__repr__"],
        0,
        lambda v: (v == "*", f"{v!r}"),
        {"text.__eq__", "text.__repr__"},
    ),
    "an-entry-with-no-id": (
        lambda: [Text("")],
        ["text.__repr__"],
        0,
        lambda v: f"{v[0]!r}",
        {"text.__repr__"},
    ),
    "an-entry-of-no-string": (
        lambda: [_claiming(int)],
        ["__class__"],
        0,
        lambda v: isinstance(v[0], str),
        {"__class__"},
    ),
    "a-text-entry": (
        lambda: [Text("write")],
        [],
        1,
        lambda v: (v[0] == "write", v[0].replace("w", "w"), bool(v[0])),
        {"text.__eq__", "text.replace", "text.__bool__"},
    ),
    "a-plain-entry": (lambda: ["write"], [], 1, lambda v: _record("plain"), {"plain"}),
}


@pytest.mark.parametrize("member", ["before", "after"])
@pytest.mark.parametrize("name", sorted(GATES))
@EVERYWHERE
def test_reading_a_childs_interrupt_list_runs_what_it_runs_at_the_top(
    name: str, member: str, place: str
) -> None:
    """A child's gates are read by the top level's own read, so what that runs of a list or an
    entry it runs here too, and no more: pinned, and compared with the same child extracted alone."""
    make, hooks, gates, barred, control = GATES[name]
    attribute = f"interrupt_{member}_nodes"
    child = _leg().compile()

    envelope, seen = _extracted(_placed(child, place), lambda: setattr(child, attribute, make()))
    _, alone = _extracted(child, lambda: setattr(child, attribute, make()))

    reader = "gebra.extraction.compiled:_gate_ids"
    assert seen == alone == [(hook, reader) for hook in hooks]
    level = _level(envelope, place)
    assert level is not None
    read = None if level.runtime is None else level.runtime.interrupts
    found = None if read is None else getattr(read, member)
    assert len(found or ()) == gates
    assert control <= _hooks(lambda: barred(make()))


# ── The child's builder ──────────────────────────────────────────────────────────────────


class ObservedBuilder(StateGraph[Any]):
    """A builder whose every attribute read records."""

    def __getattribute__(self, name: str) -> Any:
        _record(name)
        return object.__getattribute__(self, name)


#: What the expansion reads of a level's builder, and the function that reads each: the §3
#: reading's, and the folded-defaults read's two.
BUILDER_READS = Counter(
    {
        ("_node_defaults", FOLDED_DEFAULTS): 1,
        ("nodes", FOLDED_DEFAULTS): 1,
        ("nodes", "gebra.extraction.builder:_read_nodes"): 1,
        ("edges", "gebra.extraction.builder:_read_edges"): 1,
        ("waiting_edges", "gebra.extraction.builder:_read_waiting_edges"): 1,
        ("branches", "gebra.extraction.builder:_read_branches"): 1,
        # Each read once by the Σ reading, which hands both to the channel reading, the comparison
        # with the managed values and the provenance list (EX-23; DEC-46 §3.3).
        ("channels", "gebra.extraction.state:read_state"): 1,
        ("managed", "gebra.extraction.state:read_state"): 1,
        ("schemas", "gebra.extraction.state:_schemas"): 1,
        ("input_schema", "gebra.extraction.state:_optional_keys"): 1,
        ("state_schema", "gebra.extraction.contracts:state_schema_of"): 1,
        ("input_schema", "gebra.extraction.contracts:state_schema_of"): 1,
        ("output_schema", "gebra.extraction.contracts:state_schema_of"): 1,
    }
)


@EVERYWHERE
def test_a_childs_builder_is_read_for_what_the_top_levels_is(place: str) -> None:
    """The whole ledger of a child's builder: the §3 reading's and, after it, the folded-defaults
    read's (``_node_defaults`` and ``nodes``), each once — every one of them made of the same
    compiled graph extracted alone."""
    graph = _leg()
    child = graph.compile()

    envelope, seen = _extracted(_placed(child, place), _reclass(graph, ObservedBuilder))
    _, alone = _extracted(child)

    assert _level(envelope, place) is not None
    assert Counter(seen) == BUILDER_READS
    assert seen.index(("_node_defaults", FOLDED_DEFAULTS)) > seen.index(
        ("output_schema", "gebra.extraction.contracts:state_schema_of")
    )
    assert Counter(seen) - Counter(alone) == Counter()
    assert _hooks(lambda: getattr(graph, "_node_defaults", None)) == {"_node_defaults"}


class RecordingSet(set[Any]):
    """A set whose own iterator records."""

    def __iter__(self) -> Iterator[Any]:
        _record("set.__iter__")
        return set.__iter__(self)


#: The containers a builder holds, and the method of its own that reading each runs — §1's
#: residual, at a child as at the top level — or ``None`` where no method of the holder runs:
#: ``builder.managed`` is read only through the unbound ``dict.items`` (EX-23; DEC-46 §3.3,
#: DEC-50 §3.9), where the reading before it iterated the holder by its own ``__iter__``; and so,
#: from EX-40, is ``builder.channels`` (DEC-46 §3.10), where the Σ reading before it called the
#: holder's own bound ``items``. ``builder.schemas`` is still read by its own bound ``items``, as
#: found (open, PD-136; EX-40), by the helper that now makes that read.
HELD: dict[str, tuple[str, str] | None] = {
    "nodes": ("dict.items", "gebra.extraction.builder:_read_nodes"),
    "edges": ("set.__iter__", "gebra.extraction.builder:_read_edges"),
    "waiting_edges": ("set.__iter__", "gebra.extraction.builder:_read_waiting_edges"),
    "branches": ("dict.items", "gebra.extraction.builder:_read_branches"),
    "channels": None,
    "managed": None,
    "schemas": ("dict.items", "gebra.extraction.state:_schemas"),
}

#: What the folded-defaults read runs of the nodes beside that: its sort of their names, on the
#: lines whose builder holds node defaults.
SORTED = [("dict.__iter__", FOLDED_DEFAULTS), ("dict.__len__", FOLDED_DEFAULTS)]


@pytest.mark.parametrize("member", sorted(HELD))
@EVERYWHERE
def test_a_container_a_childs_builder_holds_runs_the_methods_read(member: str, place: str) -> None:
    graph = _leg()
    child = graph.compile()
    plain = getattr(graph, member)
    held: Any = RecordingSet(plain) if isinstance(plain, set) else RecordingDict(plain)

    envelope, seen = _extracted(
        _placed(child, place), lambda: vars(graph).__setitem__(member, held)
    )

    again = SORTED if member == "nodes" and substrate.HAS_NODE_DEFAULTS else []
    ran = HELD[member]
    assert seen == [*([] if ran is None else [ran]), *again]
    assert _level(envelope, place) is not None
    if ran is None:
        # Armed: the holder's own iteration and `items` record when something calls them.
        assert {"dict.__iter__", "dict.items"} <= _hooks(lambda: (iter(held), held.items()))
        return
    hook = ran[0]
    assert hook in _hooks(lambda: held.items() if hook == "dict.items" else iter(held))


class Declaring(StateGraph[Any]):
    """A builder whose ``__gebra_runtime__`` is a property."""

    @property
    def __gebra_runtime__(self) -> Any:
        _record("property")
        return None


@EVERYWHERE
def test_a_childs_declaration_is_read_past_every_hook(place: str) -> None:
    """The ``gebra.recursion_limit`` read of a child's builder, out of its instance dictionary:
    neither a property of the name, nor a key that hashes as it, nor the value held runs — and
    the value is found, so the silence is over a read that was made."""
    graph: Any = _leg()
    child = graph.compile()
    planted, value = HashesAs(RUNTIME_ATTRIBUTE), Recording()

    def declare() -> None:
        _with_dictionary(graph, lambda held: {planted: None, **held, RUNTIME_ATTRIBUTE: value})
        graph.__class__ = Declaring

    envelope, seen = _extracted(_placed(child, place), declare)

    assert seen == []
    (record,) = envelope.warnings_of(ExtractionWarningCode.ANNOTATION_INVALID)
    assert record.detail["level"] == _carrier(place)[-1]
    assert _hooks(
        lambda: (
            getattr(graph, RUNTIME_ATTRIBUTE),
            graph.__dict__.get(RUNTIME_ATTRIBUTE),
            bool(value),
        )
    ) == {"property", f"key[{RUNTIME_ATTRIBUTE}].__eq__", "__bool__"}


class Declared(NodeContract):
    """A contract of the author's own class, whose copying records."""

    def __copy__(self) -> Any:
        _record("contract.__copy__")
        return super().__copy__()

    def model_copy(self, **kwargs: Any) -> Any:
        _record("contract.model_copy")
        return super().model_copy(**kwargs)


class Undone(Compensation):
    """A compensation of the author's own class, whose ``hook`` read records."""

    def __getattribute__(self, name: str) -> Any:
        if name == "hook":
            _record("compensation.hook")
        return super().__getattribute__(name)


@EVERYWHERE
def test_a_contract_of_the_authors_class_is_neither_copied_nor_asked(place: str) -> None:
    """The hook a child's contract declares, put under its path with nothing of the author's run:
    no copy made of a contract of their class, and no read of a compensation of theirs but out of
    its instance dictionary."""
    declared = Undone(hook="write")
    object.__setattr__(declared, "__dict__", RecordingDict(vars(declared)))
    held, body = Declared(compensation=declared), _body("hooked")
    setattr(body, CONTRACT_ATTRIBUTE, held)
    graph = _leg()
    graph.add_node("hooked", body)
    graph.add_edge("write", "hooked")

    envelope, seen = _extracted(_placed(graph.compile(), place))

    assert seen == []
    level = _level(envelope, place)
    assert level is not None
    hooks = [
        node.annotations.compensation.hook
        for node in level.nodes
        if node.annotations is not None and node.annotations.compensation is not None
    ]
    assert hooks == [f"{_carrier(place)[-1]}/write"]
    assert _hooks(lambda: (held.model_copy(), declared.hook, bool(vars(declared)))) == {
        "contract.model_copy",
        "contract.__copy__",
        "compensation.hook",
        "dict.__len__",
    }


class Claimed:
    """An object that only claims to be a compensation, whose hook records."""

    hook = Text("write")

    @property  # type: ignore[misc]
    def __class__(self) -> Any:
        return Compensation


@EVERYWHERE
def test_a_hook_of_an_object_that_claims_to_be_a_compensation_is_put_under_its_path_unrun(
    place: str,
) -> None:
    body = _body("hooked")
    stock = NodeContract(compensation=Compensation(hook="write"))
    setattr(body, CONTRACT_ATTRIBUTE, stock.model_copy(update={"compensation": Claimed()}))
    graph = _leg()
    graph.add_node("hooked", body)
    graph.add_edge("write", "hooked")

    envelope, seen = _extracted(_placed(graph.compile(), place))

    assert seen == []
    assert f'"{_carrier(place)[-1]}/write"' in to_json(envelope)
    assert {"text.__format__"} <= _hooks(lambda: f"{Claimed.hook}")


class Refusal(ExtractionError):
    """A typed refusal of the author's own class, whose rendering records."""

    def __str__(self) -> str:
        _record("refusal.__str__")
        return "mine"


_PLANTED: Any = ExtractionErrorReason.CONSTRUCT_NOT_CARRIED
_THEIRS: Any = Recording()
_COMPARED: Any = ComparedByMeta()
_KEYED: Any = ExtractionError("planted", reason=_PLANTED, object_type="tests:x")
_with_dictionary(_KEYED, lambda held: {HashesAs("reason"): None, **held})

#: A typed refusal an author's property raises by hand, each holding something of the author's
#: own: the error, and what reading it as a refusal of gebra's would run.
BY_HAND: dict[str, tuple[ExtractionError, Callable[[Any], Any], set[str]]] = {
    "class": (
        Refusal("planted", reason=_PLANTED, object_type="tests:x"),
        str,
        {"refusal.__str__"},
    ),
    "message": (
        ExtractionError(Text("planted"), reason=_PLANTED, object_type="tests:x"),
        lambda error: f"{error.args[0]}",
        {"text.__format__"},
    ),
    "message-class": (
        ExtractionError(_COMPARED, reason=_PLANTED, object_type="tests:x"),
        lambda error: [type(held) for held in error.args] == [str],
        {"type.__eq__"},
    ),
    "key": (
        _KEYED,
        lambda error: error.reason,
        {"key[reason].__eq__"},
    ),
    "reason": (
        ExtractionError("planted", reason=_THEIRS, object_type="tests:x"),
        lambda error: error.reason in {_PLANTED, error.reason},
        {"__hash__"},
    ),
}


@pytest.mark.parametrize("name", sorted(BY_HAND))
@EVERYWHERE
def test_a_refusal_made_of_the_authors_objects_is_not_the_childs(name: str, place: str) -> None:
    """Only a refusal in gebra's own class, code and words is one of the child's: one raised by an
    author's property and holding something of the author's propagates, with none of it run, as
    it does of the same graph extracted alone."""
    error, read, hooks = BY_HAND[name]

    def edges(self: Any) -> Any:
        raise error

    refusing = type("Refusing", (StateGraph,), {"edges": property(edges, lambda self, held: None)})
    graph = _leg()
    child = graph.compile()
    workflow = _placed(child, place)

    for handed in (workflow, child):
        with pytest.raises(ExtractionError) as raised:
            _extracted(handed, _reclass(graph, refusing))
        assert raised.value is error
        assert CALLS == []
    assert hooks <= _hooks(lambda: read(error))


@EVERYWHERE
def test_a_hook_declared_in_a_child_is_put_under_its_path_unrun(place: str) -> None:
    """A ``compensation`` hook held as a ``str`` subclass, by a contract set past its model, on a
    child's node: written under the carrier's path with no method of its own run."""
    hook, body = Text("write"), _body("hooked")
    declared = NodeContract(compensation=Compensation(hook="write"))
    held = declared.model_copy(
        update={"compensation": Compensation(hook="write").model_copy(update={"hook": hook})}
    )
    setattr(body, CONTRACT_ATTRIBUTE, held)
    graph = _leg()
    graph.add_node("hooked", body)
    graph.add_edge("write", "hooked")

    envelope, seen = _extracted(_placed(graph.compile(), place))

    assert seen == []
    level = _level(envelope, place)
    assert level is not None
    (written,) = (
        node.annotations.compensation.hook
        for node in level.nodes
        if node.annotations is not None and node.annotations.compensation is not None
    )
    assert type(written) is str and written == f"{_carrier(place)[-1]}/write"
    assert {"text.__format__"} <= _hooks(lambda: f"{hook}")


#: The members of a builder the reading looks up by ``getattr``, whose lookup CPython makes afresh
#: each time, and those :mod:`gebra.extraction.builder` names in an attribute expression, which
#: CPython 3.13 can answer from a position its interpreter cached at an earlier extraction — so it
#: may compare no key at all. ``nodes`` is read both ways, by the §3 reading and by the
#: folded-defaults read.
LOOKED_UP = ("channels", "managed", "schemas", "_node_defaults")
NAMED = ("nodes", "edges", "waiting_edges", "branches")


@pytest.mark.parametrize("member", [*LOOKED_UP, *NAMED])
@EVERYWHERE
def test_a_key_hashing_as_a_builders_member_is_compared_by_its_reader_alone(
    member: str, place: str
) -> None:
    """The same residual on the builder's own attribute reads: compared by each function that
    reads the member, or not by one the interpreter remembers the position for."""
    graph = _leg()
    child = graph.compile()
    planted = HashesAs(member)

    envelope, seen = _extracted(
        _placed(child, place),
        lambda: _with_dictionary(graph, lambda held: {planted: None, **held}),
    )

    readers = {reader for name, reader in BUILDER_READS if name == member}
    remembering = {name for name in readers if name.startswith("gebra.extraction.builder:")}
    compared = {reader for hook, reader in seen if hook == f"key[{member}].__eq__"}
    assert len(remembering) == (member in NAMED)
    assert readers - remembering <= compared <= readers
    assert {hook for hook, _ in seen} <= {f"key[{member}].__eq__"}
    assert _level(envelope, place) is not None
    assert _hooks(lambda: getattr(graph, member)) == {f"key[{member}].__eq__"}


@EVERYWHERE
def test_a_childs_text_names_run_nothing_but_a_sort(place: str) -> None:
    """A ``str``-subclass node name, branch name and edge end inside a child: each is read through
    its built-in reading at the child's level too, and the carrier's prefix with it. The one call
    is the folded-defaults read's, which sorts the node names on the lines whose builder holds node
    defaults — none of them set here, so it looks none up — as it does at the top level (PD-099)."""
    route = _body("route")
    route.__name__ = Text("route")
    graph: StateGraph[Any] = StateGraph(Leg)
    graph.add_node(Text("a"), _body("a"))
    graph.add_node(Text("b"), _body("b"))
    graph.add_edge(START, Text("a"))
    graph.add_conditional_edges(Text("a"), route, {"on": Text("b"), "stop": END})
    graph.add_edge([Text("a"), Text("b")], END)
    assert [type(name) for held in graph.branches.values() for name in held] == [Text]

    envelope, seen = _extracted(_placed(graph.compile(), place))

    assert seen == ([("text.__lt__", FOLDED_DEFAULTS)] if substrate.HAS_NODE_DEFAULTS else [])
    level = _level(envelope, place)
    assert level is not None
    at = _carrier(place)[-1]
    assert [node.id for node in level.nodes] == [f"{at}/a", f"{at}/b"]
    for node_id in (level.nodes[0].id, *(level.finish if level.finish else ())):
        assert type(node_id) is str
    name = next(iter(graph.nodes))
    assert {"text.__lt__", "text.replace", "text.__format__"} <= _hooks(
        lambda: (name < "b", name.replace("a", "a"), f"{name}")
    )


class EqualBuilder(StateGraph[Any]):
    """A builder equal to every object, whose comparison and hash record."""

    def __eq__(self, other: object) -> bool:
        _record("builder.__eq__")
        return True

    def __hash__(self) -> int:
        _record("builder.__hash__")
        return 0


@EVERYWHERE
def test_a_re_entry_is_told_by_identity_alone(place: str) -> None:
    """INTROSPECTION-SPEC §2's visited set holds builders, and a ``StateGraph`` subclass may
    define equality of its own: one equal to every other is not the one being read."""
    graph: Any = _leg()
    child = graph.compile()

    envelope, seen = _extracted(_placed(child, place), _reclass(graph, EqualBuilder))

    assert seen == []
    assert _level(envelope, place) is not None
    assert _hooks(lambda: (graph == 1, hash(graph))) == {"builder.__eq__", "builder.__hash__"}


@EVERYWHERE
def test_an_object_that_claims_to_be_a_builder_is_none(place: str) -> None:
    """§3 row (iv)'s ``builder`` counts by its type, so an object whose ``__class__`` answers
    ``StateGraph`` is asked nothing, and the mount is left unexpanded."""
    child, claim = _leg().compile(), _claiming(StateGraph)

    envelope, seen = _extracted(
        _placed(child, place), lambda: vars(child).__setitem__("builder", claim)
    )

    assert seen == []
    assert _reason(envelope, place) == "no-builder"
    assert _hooks(lambda: isinstance(claim, StateGraph)) == {"__class__"}


# ── Routing declarations of the author's own types, inside a child ───────────────────────


def _handled(child: Any) -> Any:
    """``child`` with a handler map and node defaults its first node reads as inheriting — on
    every line, though only langgraph 1.2 and 1.3 build either."""
    builder = vars(child)["builder"]
    first, *_, last = builder.nodes
    vars(child)["node_error_handler_map"] = {first: last}
    policy = builder.nodes[first].cache_policy = object()
    held = {"retry_policy": None, "cache_policy": policy, "timeout": None}
    vars(builder)["_node_defaults"] = types.SimpleNamespace(**held)
    return child


def _holding(builder: StateGraph[Any]) -> Any:
    """A compiled graph whose builder is ``builder`` — some hold what ``compile()`` refuses."""
    carrier = _leg().compile()
    vars(carrier)["builder"] = builder
    return carrier


@pytest.mark.parametrize("name", sorted(sd.REFUSED_SHAPES))
@EVERYWHERE
def test_a_childs_refused_routing_declaration_runs_nothing(name: str, place: str) -> None:
    """DEC-45 §3.2 inside a child: a router's or the entry's holder of a type this build does not
    read is refused by its type alone, and the child left unexpanded — with no method of the
    holder's, its metaclass's or a member's recorded across ``extract()``."""
    workflow = _placed(_holding(sd.shape(name)), place)
    sg.LABEL_READS.clear()

    envelope = extract(workflow)

    assert sg.LABEL_READS == []
    assert _reason(envelope, place) == "child-refused"
    (record,) = envelope.disclosures_of(ExtractionDisclosureCode.SUBGRAPH_READ_AS_ONE_NODE)
    site, _, reason = sd.REFUSED_SHAPES[name]
    at = _carrier(place)[-1]
    assert record.detail["child_reason"] == reason
    assert record.detail["construct"] == (f"{at}/a" if site == "router" else at)


@pytest.mark.parametrize("name", sorted(sd.EXTRACTABLE_SHAPES))
@EVERYWHERE
def test_a_childs_read_or_unread_routing_declaration_runs_nothing(name: str, place: str) -> None:
    """DEC-45 §3.1 and §3.3 inside a child: the declaration is read, or carried unread as a
    ``dynamic`` edge, as it is at the top level — the child's edges are the same graph's extracted
    alone, under the carrier's path — and nothing of the holder's is recorded."""
    workflow = _placed(_holding(sd.shape(name)), place)
    sg.LABEL_READS.clear()

    envelope = extract(workflow)

    assert sg.LABEL_READS == []
    level = _level(envelope, place)
    assert level is not None
    alone = extract(sd.shape(name)).ir
    at = _carrier(place)[-1]
    assert [(edge.kind, edge.from_) for edge in level.edges] == [
        (edge.kind, f"{at}/{edge.from_}") for edge in alone.edges
    ]


def test_the_declaration_recorders_are_armed() -> None:
    """The two tests above rest on ``sentinel_graph.LABEL_READS``: every hook that records into it
    does, when it is reached (``sentinel_declarations.RECORDER_CONTROLS``)."""
    for hook, make, reach in sd.RECORDER_CONTROLS:
        held = make()
        sg.LABEL_READS.clear()
        reach(held)
        assert sg.LABEL_READS, hook
    sg.LABEL_READS.clear()


# ── Members a drawing or a channel read would run ────────────────────────────────────────


def _armed_children() -> dict[str, Any]:
    from tests.sample_workflows import sentinel_compiled as sc

    return {
        name: sc.EXTRACTABLE_COMPILED[name]
        for name in ("armed-channel", "armed-checkpointer", "armed-cache-policy")
    }


@pytest.mark.parametrize("name", sorted(_armed_children()))
@EVERYWHERE
def test_a_child_a_drawing_would_run_is_read_without_one(name: str, place: str) -> None:
    """A child holding a channel class, a saver or a cache key function of the author's — each
    raising if a drawing, a channel read or a checkpoint reaches it — expands, and no body of its
    own runs: its Σ is read off the channel's class, and nothing is drawn. Asked for the
    cross-check, the drawing of the whole is declined for the child's sake (the gate's test of
    every level a drawing would reach), and the child is carried all the same. The control is
    LangGraph's own drawing of the child, which reaches the armed member."""
    from tests.sample_workflows import sentinel_compiled as sc

    child = _armed_children()[name]()
    workflow = _placed(child, place)
    sc.TRIPPED.clear()

    envelope = extract(workflow)
    asked = extract(workflow, cross_check=True)

    assert sc.TRIPPED == []
    for found in (envelope, asked):
        assert _level(found, place) is not None
    if PLACES[place][1] == "compiled":
        surfaces = asked.extracted_from.compiled
        assert surfaces is not None and surfaces.cross_check is not None
        assert (surfaces.cross_check.declined or "").startswith("the subgraph at 'sub")
    with pytest.raises(sc.ChannelSentinelError):
        child.get_graph(xray=True)
    assert len(sc.TRIPPED) == 1
    sc.TRIPPED.clear()


# ── Every shape, in a guarded interpreter ────────────────────────────────────────────────

#: The guarded child: the subgraph fixtures and the shapes above, built and compiled before the
#: guard goes up, then extracted with name resolution, sockets, ``compile()``, ``Pregel``'s and
#: every other runnable's execution, and the drawing all raising. A default extraction draws
#: nothing, so nothing is allow-listed.
_GUARDED = """
import socket, sys

attempts = []


def _trip(name):
    def _tripped(*args, **kwargs):
        attempts.append(name)
        print("WA07-TRIP", file=sys.stderr)
        raise AssertionError(name + " was reached")
    return _tripped


import gebra
from langchain_core.runnables.base import Runnable
from langgraph.graph.state import StateGraph
from langgraph.pregel import Pregel
from tests.extraction import test_child_tripwires as tripwires
from tests.sample_workflows import sentinel_declarations as sd
from tests.sample_workflows import sentinel_graph as sg
from tests.sample_workflows import sentinel_subgraphs as ss

children = {name: tripwires._holding(sd.shape(name))
            for name in (*sd.EXTRACTABLE_SHAPES, *sd.REFUSED_SHAPES)}
children.update({"leg": ss.compiled_leg_child(), "unchecked": ss.compiled_leg_child(
    checkpointer=False)})
children["bound"] = ss.compiled_leg_child().with_config(recursion_limit=7)
children["handled"] = tripwires._handled(ss.compiled_leg_child())
workflows = [tripwires._placed(child, place)
             for child in children.values() for place in tripwires.PLACES]
for ledger in (sg.TRIPPED, sg.LABEL_READS, tripwires.RAN):
    ledger.clear()

socket.socket = _trip("socket")
for name in ("getaddrinfo", "gethostbyname", "create_connection"):
    setattr(socket, name, _trip(name))
StateGraph.compile = _trip("StateGraph.compile")
for name in ("invoke", "stream", "get_graph", "with_config"):
    setattr(Pregel, name, _trip("Pregel." + name))
Runnable.invoke = _trip("Runnable.invoke")


def _carried(nodes):
    return sum(1 + _carried(node.subgraph.nodes) for node in nodes if node.subgraph)


levels = refused = recorded = bound = handled = folded = 0
for workflow in workflows:
    envelope = gebra.extract(workflow)
    envelope.graph_version()
    levels += _carried(envelope.ir.nodes)
    refused += sum(record.detail.get("reason") == "child-refused"
                   for record in envelope.disclosures)
    for record in (envelope.extracted_from.child_levels or {}).values():
        recorded += 1
        bound += record.recursion_limit_binding is not None
        handled += bool(record.error_handlers)
        folded += bool(record.folded_defaults)


def _claims():
    assert attempts == [], attempts
    assert sg.TRIPPED == [] and tripwires.RAN == [], (sg.TRIPPED, tripwires.RAN)
    assert sg.LABEL_READS == [], sg.LABEL_READS


_claims()
"""


def _guarded(probe: str = "") -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [
            sys.executable,
            "-c",
            f"{_GUARDED}{probe}print(levels, refused, recorded, bound, handled, folded)\n",
        ],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=False,
    )


def test_every_mounted_shape_extracts_without_invoking_anything() -> None:
    """The WA-07 claim for the expansion, in a fresh interpreter: every DEC-45 shape and the
    subgraph fixtures' own child, mounted at every place, the document canonicalized under the
    guard too. The counts are what those shapes come to, so a run that stopped expanding, or
    stopped refusing, fails rather than passing with nothing to prove: a shape that extracts is
    carried at all four places, the two deeper ones carrying a level above it as well, which a
    refusing shape leaves. Each level carried has a provenance record, and the two children made
    for it, one bound and one with handlers and folded defaults, are found at all four places."""
    result = _guarded()

    assert result.returncode == 0, result.stderr
    assert "WA07-TRIP" not in result.stderr, result.stderr
    extracting, refusing = len(sd.EXTRACTABLE_SHAPES) + 4, len(sd.REFUSED_SHAPES)
    carried = extracting * (1 + 1 + 2 + 2) + refusing * (0 + 0 + 1 + 1)
    counts = [carried, refusing * len(PLACES), carried, *[len(PLACES)] * 3]
    assert result.stdout.split() == [str(count) for count in counts]


#: A fresh interpreter in which compiling raises, importing sample modules that mount a graph.
_IMPORTED = """
from langgraph.graph.state import StateGraph


def _compile(*args, **kwargs):
    raise AssertionError("a graph was compiled")


StateGraph.compile = _compile
import tests.sample_workflows.conformance
import tests.version_drift.workflows
from tests.sample_workflows import sentinel_compiled, sentinel_gate_tests, sentinel_subgraphs
"""


@pytest.mark.parametrize("called", [False, True], ids=["imported", "the-control"])
def test_the_fixtures_compile_their_children_behind_factories(called: bool) -> None:
    """Importing sample modules that mount a graph compiles none: a factory does, when it is
    called, which in that interpreter raises."""
    probe = "sentinel_subgraphs.compiled_leg_child()\n" if called else ""
    result = subprocess.run(
        [sys.executable, "-c", f"{_IMPORTED}{probe}"],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=False,
    )

    assert (result.returncode != 0) is called, result.stderr
    assert ("a graph was compiled" in result.stderr) is called


@pytest.mark.parametrize(
    ("probe", "expected"),
    [
        ("ss.build_leg_child().compile()\n", "StateGraph.compile was reached"),
        ("children['leg'].invoke({})\n", "Pregel.invoke was reached"),
        ("children['leg'].stream({})\n", "Pregel.stream was reached"),
        ("children['leg'].get_graph()\n", "Pregel.get_graph was reached"),
        ("children['leg'].with_config({})\n", "Pregel.with_config was reached"),
        ("Runnable.invoke(children['leg'], {})\n", "Runnable.invoke was reached"),
        ("socket.socket()\n", "socket was reached"),
        ("socket.getaddrinfo('example.invalid', 80)\n", "getaddrinfo was reached"),
        ("sg.SentinelExecutedError('a probe')\n_claims()\n", "AssertionError"),
        ("sg.LABEL_READS.append('a probe')\n_claims()\n", "AssertionError"),
        ("tripwires.RAN.append('a probe')\n_claims()\n", "AssertionError"),
    ],
    ids=[
        "compile",
        "invoke",
        "stream",
        "get-graph",
        "with-config",
        "runnable-invoke",
        "socket",
        "getaddrinfo",
        "tripped-ledger",
        "label-ledger",
        "ran-ledger",
    ],
)
def test_each_raiser_and_ledger_of_the_guarded_child_is_armed(probe: str, expected: str) -> None:
    result = _guarded(probe)

    assert result.returncode != 0
    assert expected in result.stderr
