"""EX-23's tripwires: every new read of the derived 1.2 slots, armed (WA-07; INTROSPECTION-SPEC §1).

Three families, each vector with its armed control in the same test — the recorder, hook or
instrument shown to record or fail when the thing it guards *is* called:

* **DEC-40 §4's tripwires (i)–(ix)** — the value parameter's read off a manager's MRO (i)–(iv),
  (vii), (viii); the comparison's ``str``-subclass key, as DEC-46 §3.9 re-reads (v): the comparison
  runs no method of the key; the router hint's ``Annotated`` metadata and an armed enum member,
  as DEC-50 §3.7 reads (vi) on the evaluated path; a barrier member whose name is a ``str``
  subclass (ix).
* **DEC-46 §3.3's reads** — the comparison, the shape warning's rendering of its spellings and the
  non-``dict`` level's member test — run against recording mappings and keys and asserted across
  them alone: a window opens on each read (:func:`_windows`), noting where the recorders stand as
  it is entered and reading what they gained as it returns, because the Σ reading's own reads of
  the same objects are EX-40's to assert (DEC-46 §3.10; ``tests/extraction/test_state_reads.py``,
  where none of the methods of a ``str``-subclass key or of a ``dict``-subclass
  ``builder.channels`` runs, and a ``builder.channels`` that is no ``dict``, ``builder.schemas``
  of any type and a schema's members are pinned as found — the ``Mapping`` test's read of the
  mapping's ``__class__``, and its own ``items()`` or iteration, run); and two
  instruments that can fail — the module's ``unicodedata.normalize`` reference and the library's
  own value-parameter reader.
* **DEC-50's prescribed reads** — a ``str``-subclass managed key, node name, branch name and
  ``path_map`` label read through their exact copies, and a ``tuple``-subclass group and member
  holder read only through the unbound ``tuple.__iter__``; and the pin DEC-50 §4 gives this card
  (a group of another length, as found).

Every manager here is a user ``ManagedValue`` subclass whose ``get`` records and raises (or
LangGraph's own stock one, never called); every node body and router records and raises; every
builder is fresh; and nothing runs a graph.
"""

from __future__ import annotations

import enum
import types
import typing
import unicodedata
from abc import ABCMeta
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from typing import Annotated, Any, Literal, cast

import pytest
from langgraph.graph import END, START, StateGraph
from langgraph.managed.base import ManagedValue
from langgraph.managed.is_last_step import RemainingStepsManager
from typing_extensions import TypedDict

from gebra.extraction import ExtractionEnvelope, ExtractionError, extract
from gebra.extraction import builder as builder_module
from gebra.extraction import children as children_module
from gebra.extraction import compiled as compiled_module
from gebra.extraction import routing as routing_module
from gebra.extraction import state as state_module
from gebra.extraction.state import _Collector
from gebra.extraction.warnings import ExtractionWarningCode
from gebra.ir.models import ConditionalEdge, StateField, Subgraph, WorkflowIR
from tests.extraction import derived_slot_sources as src

PATHS = src.PATHS

#: Every hook a recorder here records, as ``(owner, hook)``.
RECORDED: list[tuple[str, str]] = []

#: Where the folded-defaults read — which sorts a level's raw node names, PD-099's residue, outside
#: this card — is looked up on the two paths that make it: the compiled module's own global on the
#: compiled path, the children module's import at an expanded child level.
FOLDED_READ: dict[str, Any] = {"compiled": compiled_module, "child": children_module}


@pytest.fixture(autouse=True)
def _nothing_ran() -> Iterator[None]:
    src.RAN.clear()
    RECORDED.clear()
    yield
    assert src.RAN == [], src.RAN


def _record(owner: str, hook: str) -> None:
    RECORDED.append((owner, hook))


def _level(envelope: ExtractionEnvelope, path: str) -> WorkflowIR | Subgraph:
    if path != "child":
        return envelope.ir
    (carrier,) = (node for node in envelope.ir.nodes if node.id == "sub")
    assert carrier.subgraph is not None
    return carrier.subgraph


def _constructs(envelope: ExtractionEnvelope) -> list[str]:
    return [
        warning.detail["construct"]
        for warning in envelope.warnings
        if warning.code is ExtractionWarningCode.UNSUPPORTED_CONSTRUCT
    ]


def _armed_after(build: Callable[[], StateGraph[Any]], path: str, arm: Callable[[], None]) -> Any:
    """The source for ``path``, with ``arm`` run after everything the substrate does to build,
    compile and mount it — so what is armed can only be reached by the extraction."""
    shape = src.Shape(build)
    made = src.source(shape, path)
    arm()
    return made


@contextmanager
def _windows(monkeypatch: pytest.MonkeyPatch, module: Any, *names: str) -> Iterator[list[Any]]:
    """Open a window on each named function of ``module``: where :data:`RECORDED` stands is noted
    as the function is entered, and what it gained is read as it returns — a slice, never a
    clearing, so a window opened inside another erases nothing of the outer one's. The yielded list
    holds one entry per call, in the order the calls returned: its name and the records made inside
    it alone."""
    seen: list[Any] = []
    for name in names:
        real = getattr(module, name)

        def spy(*args: Any, __real: Any = real, __name: str = name, **kwargs: Any) -> Any:
            start = len(RECORDED)
            try:
                return __real(*args, **kwargs)
            finally:
                seen.append((__name, RECORDED[start:]))

        monkeypatch.setattr(module, name, spy)
    yield seen


# ── the recorders ────────────────────────────────────────────────────────────────────────


class Key(str):
    """A ``str`` subclass whose own methods record (DEC-46 §4; DEC-50 §4): the hooks a hashing
    probe, a comparison, a rendering or an encoding of it would run."""

    def __hash__(self) -> int:
        _record(str.__str__(self), "__hash__")
        return str.__hash__(self)

    def __eq__(self, other: object) -> bool:
        _record(str.__str__(self), "__eq__")
        return str.__eq__(self, other)

    def __lt__(self, other: str) -> bool:
        _record(str.__str__(self), "__lt__")
        return str.__lt__(self, other)

    def __repr__(self) -> str:
        _record(str.__str__(self), "__repr__")
        return str.__repr__(self)

    def __str__(self) -> str:
        _record(str.__str__(self), "__str__")
        return str.__str__(self)

    def __format__(self, spec: str) -> str:
        _record(str.__str__(self), "__format__")
        return str.__format__(self, spec)

    def encode(self, *args: Any, **kwargs: Any) -> bytes:
        _record(str.__str__(self), "encode")
        return str.encode(self, *args, **kwargs)


KEY_HOOKS = ("__hash__", "__eq__", "__lt__", "__repr__", "__str__", "__format__", "encode")


def _key_control(key: Key) -> None:
    """The armed control: each recorded hook records when it is called."""
    RECORDED.clear()
    hash(key)
    _ = key == "x"
    _ = key < "x"
    repr(key)
    str(key)
    format(key, "")
    key.encode("utf-8")
    assert {hook for _, hook in RECORDED} >= set(KEY_HOOKS)
    RECORDED.clear()


class Foreign:
    """A key that is no ``str``, whose every rendering and comparison records."""

    def __hash__(self) -> int:
        _record("Foreign", "__hash__")
        return 7

    def __eq__(self, other: object) -> bool:
        _record("Foreign", "__eq__")
        return self is other

    def __repr__(self) -> str:
        _record("Foreign", "__repr__")
        return "Foreign()"

    def __str__(self) -> str:
        _record("Foreign", "__str__")
        return "Foreign"

    def __format__(self, spec: str) -> str:
        _record("Foreign", "__format__")
        return "Foreign"


class RecordingDict(dict[Any, Any]):
    """A ``dict`` whose own reads record (DEC-46 §4's list)."""

    def __len__(self) -> int:
        _record("dict", "__len__")
        return dict.__len__(self)

    def __bool__(self) -> bool:
        _record("dict", "__bool__")
        return dict.__len__(self) > 0

    def __iter__(self) -> Iterator[Any]:
        _record("dict", "__iter__")
        return dict.__iter__(self)

    def __contains__(self, key: object) -> bool:
        _record("dict", "__contains__")
        return dict.__contains__(self, key)

    def __getitem__(self, key: Any) -> Any:
        _record("dict", "__getitem__")
        return dict.__getitem__(self, key)

    def get(self, *args: Any) -> Any:
        _record("dict", "get")
        return dict.get(self, *args)

    def items(self) -> Any:
        _record("dict", "items")
        return dict.items(self)

    def keys(self) -> Any:
        _record("dict", "keys")
        return dict.keys(self)

    def values(self) -> Any:
        _record("dict", "values")
        return dict.values(self)

    def __getattribute__(self, name: str) -> Any:
        _record("dict", f"getattr {name}")
        return object.__getattribute__(self, name)


class RecordingMapping(typing.Mapping[Any, Any]):
    """A mapping that is no ``dict``, whose every method records."""

    def __init__(self, held: dict[Any, Any]) -> None:
        self._held = held

    def __getitem__(self, key: Any) -> Any:
        _record("mapping", "__getitem__")
        return self._held[key]

    def __iter__(self) -> Iterator[Any]:
        _record("mapping", "__iter__")
        return iter(self._held)

    def __len__(self) -> int:
        _record("mapping", "__len__")
        return len(self._held)

    def __bool__(self) -> bool:
        _record("mapping", "__bool__")
        return bool(self._held)


def _mapping_control(held: Any) -> None:
    RECORDED.clear()
    len(held)
    iter(held)
    assert {hook for _, hook in RECORDED} >= {"__len__", "__iter__"}
    RECORDED.clear()


class RecordingTuple(tuple[Any, ...]):
    """A ``tuple`` subclass whose own iteration, length and indexing record (DEC-50 §4)."""

    def __iter__(self) -> Iterator[Any]:
        _record("tuple", "__iter__")
        return tuple.__iter__(self)

    def __len__(self) -> int:
        _record("tuple", "__len__")
        return tuple.__len__(self)

    def __getitem__(self, index: Any) -> Any:
        _record("tuple", "__getitem__")
        return tuple.__getitem__(self, index)


def _tuple_control(held: RecordingTuple) -> None:
    RECORDED.clear()
    iter(held)
    len(held)
    held[0]
    assert [hook for _, hook in RECORDED] == ["__iter__", "__len__", "__getitem__"]
    RECORDED.clear()


# ── DEC-40 §4 (i)–(iv), (vii), (viii): the value parameter's read ─────────────────────────


class Watchful(ABCMeta):
    """A metaclass that raises on the four names DEC-40 §4 (i) lists, once armed."""

    armed = False

    def __getattribute__(cls, name: str) -> Any:
        if Watchful.armed and name in {"__orig_bases__", "__mro__", "__dict__", "__bases__"}:
            _record("Watchful", name)
            raise AssertionError(f"the metaclass's {name} was read")
        return super().__getattribute__(name)


class Guarded(ManagedValue[int], metaclass=Watchful):
    """A manager under a metaclass that raises on the class reads (i)."""

    @staticmethod
    def get(scratchpad: Any) -> int:
        raise src._ran("Guarded.get")


class Budget2(RemainingStepsManager):
    """A subclass of a stock manager (iii): its own namespace names no ``ManagedValue[V]``, and its
    ``get``, its own, records and raises."""

    @staticmethod
    def get(scratchpad: Any) -> int:
        raise src._ran("Budget2.get")


T = typing.TypeVar("T")


class Mid(ManagedValue[T]):
    """A generic intermediate (viii): its own namespace names ``ManagedValue[T]``."""

    @staticmethod
    def get(scratchpad: Any) -> Any:
        raise src._ran("Mid.get")


class Concrete(Mid[int]):
    """Statically ``int`` — the walk reads the ``TypeVar`` off ``Mid``, honest and unresolved."""


class Hostile:
    """An object whose ``__class__``, ``__origin__`` and ``__args__`` raise once armed (ii), (vii)
    — armed only after typing has built what holds it, which reads its ``__class__``."""

    armed = False

    def __call__(self) -> None:  # callable, so typing admits it as a type argument
        raise src._ran("Hostile()")

    @property  # type: ignore[misc]
    def __class__(self) -> type:
        if Hostile.armed:
            _record("Hostile", "__class__")
            raise AssertionError("the hostile object's __class__ was read")
        return Hostile

    @property
    def __origin__(self) -> Any:
        _record("Hostile", "__origin__")
        raise AssertionError("the hostile object's __origin__ was read")

    @property
    def __args__(self) -> Any:
        _record("Hostile", "__args__")
        raise AssertionError("the hostile object's __args__ was read")


@pytest.fixture
def _disarmed() -> Iterator[None]:
    yield
    Hostile.armed = False


def _managed_source(manager: type) -> Callable[[], StateGraph[Any]]:
    return src.managed_graph({"x": int, "m": Annotated[int, manager]}, name="Managing")


def test_tripwire_i_a_metaclass_raising_on_the_class_reads_runs_nothing() -> None:
    """(i): the MRO and each namespace are read through ``type``'s own descriptors, never the
    metaclass — ``{type: int, managed: true}``, nothing raised, no hook run; armed after the class
    and the builder are built (typing reads ``cls.__dict__`` while the class is built)."""
    for path in PATHS:
        Watchful.armed = False
        made = _armed_after(
            _managed_source(Guarded), path, lambda: setattr(Watchful, "armed", True)
        )
        try:
            envelope = extract(made)
            state = _level(envelope, path).state
            assert RECORDED == [], (path, RECORDED)
            assert state is not None and state["m"] == StateField(type="int", managed=True)
            # The armed control: the metaclass does raise on a read through it.
            with pytest.raises(AssertionError, match="__orig_bases__"):
                getattr(Guarded, "__orig_bases__")  # noqa: B009
        finally:
            Watchful.armed = False
        RECORDED.clear()


@pytest.mark.parametrize("path", PATHS)
@pytest.mark.usefixtures("_disarmed")
def test_tripwire_ii_a_planted_base_entry_is_never_asked_anything(path: str) -> None:
    """(ii): an ``__orig_bases__`` entry whose ``__class__``, ``__origin__`` and ``__args__``
    raise, planted after the class is created, is told apart by its exact type alone — the entry
    is omitted with ``state-type-unrepresentable``, nothing raised, no hook run."""

    class Planted(ManagedValue[int]):
        @staticmethod
        def get(scratchpad: Any) -> int:
            raise src._ran("Planted.get")

    entry = Hostile()

    def plant() -> None:
        setattr(Planted, "__orig_bases__", (entry,))  # noqa: B010 - planted by hand
        Hostile.armed = True

    made = _armed_after(_managed_source(Planted), path, plant)

    envelope = extract(made)

    assert RECORDED == []
    assert "m" not in (_level(envelope, path).state or {})
    assert "state-type-unrepresentable" in _constructs(envelope)
    with pytest.raises(AssertionError, match="__class__"):  # the armed control
        typing.get_origin(entry)


@pytest.mark.parametrize(
    ("manager", "written"),
    [(Budget2, StateField(type="int", managed=True)), (src.ArmedBare, None), (Concrete, None)],
    ids=["iii-stock-subclass", "iv-bare", "viii-generic-intermediate"],
)
@pytest.mark.parametrize("path", PATHS)
def test_tripwires_iii_iv_viii_the_first_class_naming_the_base_wins(
    manager: type, written: StateField | None, path: str
) -> None:
    """(iii) ``Budget2(RemainingStepsManager)`` → ``int``, read off its base's own namespace,
    never ``types.get_original_bases``; (iv) a bare ``ManagedValue`` subclass → omitted and warned;
    (viii) ``Concrete(Mid[int])`` over ``Mid(ManagedValue[T])`` → omitted and warned: the walk
    reads the ``TypeVar`` off ``Mid``, honest though statically ``int``."""
    envelope = extract(src.source(src.Shape(_managed_source(manager)), path))
    state = _level(envelope, path).state or {}

    if written is None:
        assert "m" not in state
        assert _constructs(envelope) == ["state-type-unrepresentable"]
    else:
        assert state["m"] == written
        assert _constructs(envelope) == []
    original_bases = getattr(types, "get_original_bases", None)  # Python 3.12 and later
    if manager is Budget2 and original_bases is not None:
        # The control: the reading the walk never takes answers otherwise.
        assert original_bases(Budget2) == (RemainingStepsManager,)


@pytest.mark.parametrize("path", PATHS)
@pytest.mark.usefixtures("_disarmed")
def test_tripwire_vii_whether_v_is_spelled_is_decided_on_its_type(path: str) -> None:
    """(vii): an exact ``ManagedValue[V]`` alias planted after the class is created, ``V`` an
    object whose ``__class__`` raises — omitted with ``state-type-unrepresentable``, nothing
    raised: the renderer decides on ``type(V)``, never on ``V.__class__``."""

    class Planted(ManagedValue[int]):
        @staticmethod
        def get(scratchpad: Any) -> int:
            raise src._ran("Planted.get")

    value = Hostile()
    alias = ManagedValue[value]  # type: ignore[valid-type]
    exact: object = type(typing.List[int])  # noqa: UP006 - typing's own alias class
    assert type(alias) is exact

    def plant() -> None:
        setattr(Planted, "__orig_bases__", (alias,))  # noqa: B010 - planted by hand
        Hostile.armed = True

    made = _armed_after(_managed_source(Planted), path, plant)

    envelope = extract(made)

    assert RECORDED == []
    assert "m" not in (_level(envelope, path).state or {})
    assert _constructs(envelope) == ["state-type-unrepresentable"]
    with pytest.raises(AssertionError, match="__class__"):  # the armed control
        isinstance(value, str)


# ── DEC-40 §4 (v) as DEC-46 §3.9 re-reads it, and DEC-46 §3.3's reads ─────────────────────

#: The functions that hold every read EX-23 added to the Σ reading: the comparison, the shape
#: warning's rendering, the member test and the value parameter's read are inside the first, the
#: provenance list is the second.
STATE_READS = ("_read_managed", "_managed_keys")


def _held_both_ways_with_a_key(key: str) -> StateGraph[Any]:
    """(v)'s builder: a functional ``TypedDict`` declaring ``key`` managed, beside a node schema
    declaring the same name as a channel — the shape, which ``compile()`` refuses built whole."""
    builder = StateGraph(TypedDict("Keyed", {"x": int, key: Annotated[int, src.ArmedInt]}))  # type: ignore[operator]
    builder.add_node("n", src.node, input_schema=TypedDict("Plain", {"k": int}))  # type: ignore[operator]
    builder.add_edge(START, "n")
    builder.add_edge("n", END)
    return builder


def test_tripwire_v_the_comparison_runs_no_method_of_a_str_subclass_key(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """(v), as DEC-46 §3.9 re-reads it: a ``str``-subclass key is compared through its
    ``str.__str__`` copy and is a key of the shape — the plain entry, one
    ``state-key-managed-and-channel``, its spelling in ``managed_state_keys`` — and no method of
    the key runs in the comparison or the provenance list; the Σ reading's own reads of it are
    EX-40's to assert (DEC-46 §3.10; ``tests/extraction/test_state_reads.py``), so the windows
    exclude them. Directly,
    with a key whose ``__hash__`` raises, the comparison raises nothing."""
    key = Key("k")
    builder = _held_both_ways_with_a_key(key)
    assert any(type(held) is Key for held in dict.keys(builder.managed))

    with _windows(monkeypatch, state_module, *STATE_READS) as seen:
        envelope = extract(builder)

    assert [name for name, _ in seen] == ["_read_managed", "_managed_keys"]
    assert all(records == [] for _, records in seen), seen
    assert envelope.ir.state is not None
    assert envelope.ir.state["k"] == StateField(type="int", optional=True)
    assert _constructs(envelope) == ["state-key-managed-and-channel"]
    assert envelope.extracted_from.managed_state_keys == ("k",)
    assert type(envelope.extracted_from.managed_state_keys[0]) is str
    _key_control(key)

    class Raising(str):
        armed = False

        def __hash__(self) -> int:
            if Raising.armed:
                raise AssertionError("hashed")
            return str.__hash__(self)

    managed: dict[object, object] = {Raising("k"): src.ArmedInt}  # inserted unarmed: hashed
    Raising.armed = True
    try:
        compared = state_module._compare(managed, {"k": object()})
        assert list(compared.managed) == ["k"] and list(compared.plain) == ["k"]
        # The whole read too — the comparison, the shape warning and its rendering of the spelling.
        collector = _Collector()
        state_module._read_managed(managed, {"k": object()}, collector)
        assert [record.detail["construct"] for record in collector.warnings] == [
            "state-key-managed-and-channel"
        ]
        assert collector.state == {}
        with pytest.raises(AssertionError, match="hashed"):  # the armed control
            hash(Raising("k"))
    finally:
        Raising.armed = False


@pytest.mark.parametrize("path", PATHS)
def test_a_str_subclass_managed_key_is_read_through_its_copy_on_every_path(
    path: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    """DEC-50 §4: a ``str``-subclass key of ``builder.managed`` — a managed entry here, no channel
    of it — is read through its ``str.__str__`` copy by every read EX-23 adds (the comparison, the
    value parameter's read, the provenance list), on the builder path, the compiled path and a
    child level: no hook of it runs inside them."""
    key = Key("steps")
    source = src.managed_graph({"x": int, key: Annotated[int, src.ArmedInt]}, name="KeyedManaged")

    with _windows(monkeypatch, state_module, *STATE_READS) as seen:
        envelope = extract(src.source(src.Shape(source), path))

    # One pair of reads per level read: the level carrying the key, and on the child path its
    # parent before it.
    assert [name for name, _ in seen] == [*STATE_READS] * (2 if path == "child" else 1), seen
    assert all(records == [] for _, records in seen), seen
    state = _level(envelope, path).state
    assert state is not None and state["steps"] == StateField(type="int", managed=True)
    _key_control(key)


def test_the_comparison_runs_no_method_of_either_mapping() -> None:
    """DEC-46 §3.3: each mapping admitted by ``issubclass(type(m), dict)`` and read only through
    the unbound ``dict.items`` — no bound method, ``len``, truth test or hashing probe on either —
    so a recording ``dict`` subclass planted as both mappings records nothing across the
    comparison, the shape warning's rendering and the member test; and a recording mapping that is
    no ``dict``, planted as both, is read for nothing but its type, the level warned
    ``state-managed-not-compared``."""
    as_dicts = _Collector()
    managed = RecordingDict({"k": src.ArmedInt, "steps": src.ArmedInt})
    channels = RecordingDict({"k": object(), "x": object()})
    RECORDED.clear()
    state_module._read_managed(managed, channels, as_dicts)
    assert RECORDED == []
    assert [record.detail["construct"] for record in as_dicts.warnings] == [
        "state-key-managed-and-channel"
    ]
    assert as_dicts.state == {"steps": StateField(type="int", managed=True)}
    assert state_module._managed_keys(managed) == ("k", "steps")
    assert RECORDED == []
    RECORDED.clear()
    managed.items()
    len(channels)
    assert RECORDED == [("dict", "getattr items"), ("dict", "items"), ("dict", "__len__")]

    for planted in (
        (RecordingMapping({"k": src.ArmedInt}), RecordingMapping({"k": object()})),
        ({"k": src.ArmedInt}, RecordingMapping({"k": object()})),
    ):
        not_dicts = _Collector()
        RECORDED.clear()
        state_module._read_managed(planted[0], planted[1], not_dicts)
        assert state_module._managed_keys(planted[0]) == (
            ("k",) if type(planted[0]) is dict else ()
        )
        assert RECORDED == []
        assert [record.detail["construct"] for record in not_dicts.warnings] == [
            "state-managed-not-compared"
        ]
        assert not_dicts.state == {}
        _mapping_control(planted[1])


def test_the_comparison_passes_over_a_key_that_is_no_str_and_names_a_managed_one_by_type(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """DEC-46 §3.3 and DEC-50 §3.9: a channel key that is no ``str`` is passed over by the
    comparison, run directly (the Σ reading writes no entry for one and records it — DEC-50
    §3.9's channel half, EX-40's, ``tests/extraction/test_state_reads.py``); a managed
    key that is no ``str``, planted in ``builder.managed`` and read through ``gebra.extract()``,
    gets no entry and one ``state-key-not-a-string`` naming its type through ``type``'s own
    descriptors — no method of it runs in the test, the list or the warning."""
    foreign = Foreign()
    channels: dict[object, object] = {foreign: object(), "k": object()}
    RECORDED.clear()
    compared = state_module._compare({"k": src.ArmedInt}, channels)
    assert list(compared.plain) == ["k"]
    assert RECORDED == []
    # A `str`-subclass key in `builder.channels`, against the comparison directly: read through
    # its copy, no method of it run.
    keyed: dict[object, object] = {Key("k"): object()}
    RECORDED.clear()
    compared = state_module._compare({"k": src.ArmedInt}, keyed)
    assert compared.plain == {"k": ["k"]}
    assert all(type(text) is str for texts in compared.plain.values() for text in texts)
    assert RECORDED == []
    _key_control(Key("k"))

    builder = src.managed_graph({"x": int}, name="Foreigner")()
    builder.managed[foreign] = src.ArmedInt  # type: ignore[index]
    with _windows(monkeypatch, state_module, *STATE_READS) as seen:
        envelope = extract(builder)

    assert [name for name, _ in seen] == ["_read_managed", "_managed_keys"]
    assert all(records == [] for _, records in seen), seen
    assert _constructs(envelope) == ["state-key-not-a-string"]
    assert envelope.extracted_from.managed_state_keys == ()
    RECORDED.clear()
    repr(foreign)
    str(foreign)
    format(foreign, "")
    assert [hook for _, hook in RECORDED] == ["__repr__", "__str__", "__format__"]


def test_the_comparison_normalizes_exact_strs_and_never_reads_the_shapes_value_parameter(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Two instruments that can fail (DEC-46 §4): the module's ``unicodedata.normalize``
    reference, which records each argument's type and fails on anything but an exact ``str``; and
    the library's own value-parameter reader, armed to fail — a key of the shape extracts with no
    call of it (its ``V`` is not read), and the control, a managed key the builder holds as no
    channel, reaches it."""
    calls: list[type] = []
    inside = [False]

    def normalize(form: Any, text: str) -> str:
        if inside[0]:
            calls.append(type(text))
            assert type(text) is str, type(text)
        return unicodedata.normalize(form, text)

    monkeypatch.setattr(state_module, "unicodedata", types.SimpleNamespace(normalize=normalize))
    compare = state_module._compare

    def comparing(*args: Any) -> Any:
        inside[0] = True
        try:
            return compare(*args)
        finally:
            inside[0] = False

    monkeypatch.setattr(state_module, "_compare", comparing)

    def armed(manager: object) -> tuple[bool, object]:
        raise AssertionError("the value parameter was read")

    monkeypatch.setattr(state_module, "_manager_value", armed)
    with _windows(monkeypatch, state_module, "_read_managed") as seen:
        envelope = extract(_held_both_ways_with_a_key(Key("k")))

    assert seen and seen[0][1] == []
    assert calls and set(calls) == {str}
    assert _constructs(envelope) == ["state-key-managed-and-channel"]
    inside[0] = True
    with pytest.raises(AssertionError):  # the armed control: a subclass fails the instrument
        getattr(state_module, "unicodedata").normalize("NFC", Key("k"))  # noqa: B009
    inside[0] = False
    with pytest.raises(AssertionError, match="value parameter was read"):  # the armed control
        extract(src.SHAPES["stock-and-user-managers"].build())


# ── DEC-40 §4 (vi), as DEC-50 §3.7 reads it ──────────────────────────────────────────────


class Meta:
    """``Annotated`` metadata whose ``__class__`` raises."""

    @property  # type: ignore[misc]
    def __class__(self) -> type:
        _record("Meta", "__class__")
        raise AssertionError("the metadata's __class__ was read")


class E(enum.Enum):
    """A plain enum, its member's stored value ``'a'``; its ``__getattribute__`` armed later."""

    A = "a"


class _ArmEnum:
    on = False


def _enum_getattribute(self: Any, name: str) -> Any:
    if _ArmEnum.on:
        _record("E", name)
        raise AssertionError(f"the enum member's {name} was read")
    return object.__getattribute__(self, name)


def _routed_on(hint: object) -> Callable[[], StateGraph[Any]]:
    return src.routed(hint, {"a": "a", "c": "c"})


@pytest.mark.parametrize("path", PATHS)
def test_tripwire_vi_annotated_metadata_is_never_read(path: str) -> None:
    """(vi), first half: ``Annotated[Literal['a'], Meta()]`` with a raising ``__class__`` on
    ``Meta`` — read as ``Literal['a']`` with no hook run: ``codomain ('a',)`` beside the
    ``path_map``'s ``{a, c}``, no warning."""
    meta = Meta()
    envelope = extract(src.source(src.Shape(_routed_on(Annotated[Literal["a"], meta])), path))
    (edge,) = (edge for edge in _level(envelope, path).edges if isinstance(edge, ConditionalEdge))

    assert RECORDED == []
    assert edge.codomain == ("a",)
    assert _constructs(envelope) == []
    with pytest.raises(AssertionError, match="__class__"):  # the armed control
        typing.get_origin(meta)


@pytest.mark.parametrize("path", PATHS)
def test_tripwire_vi_an_armed_enum_member_on_the_raw_and_the_evaluated_path(
    path: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    """(vi), second half: ``Literal['a', E.A]`` with ``E.__getattribute__`` armed after the hint is
    built. On the raw ``__annotations__`` path the member is spelled ``'a'`` with no hook run. Where
    the hint must be evaluated, the raised hook degrades it to the no-hint case (DEC-50 §3.7): no
    codomain, none of the codomain rule's warnings, nothing raised, and one
    ``router-hint-unevaluable`` — typing's own ``Literal`` construction reads the member there, the
    residue DEC-40 §3.1 names."""
    monkeypatch.setattr(E, "__getattribute__", _enum_getattribute)
    # The routers are written in the sources module, whose namespace the evaluation reads.
    monkeypatch.setitem(vars(src), "E", E)
    raw = src.source(src.Shape(_routed_on(Literal["a", E.A])), path)
    evaluated = src.source(src.Shape(_routed_on("Literal['a', E.A]")), path)
    assert _evaluation_globals(evaluated, path) is vars(src)
    _ArmEnum.on = True
    try:
        raw_envelope = extract(raw)
        raw_records = list(RECORDED)
        RECORDED.clear()
        evaluated_envelope = extract(evaluated)
        with pytest.raises(AssertionError, match="was read"):  # the armed control
            _ = E.A.value
    finally:
        _ArmEnum.on = False

    (edge,) = (
        edge for edge in _level(raw_envelope, path).edges if isinstance(edge, ConditionalEdge)
    )
    assert raw_records == []
    assert edge.codomain == ("a",)
    assert _constructs(raw_envelope) == []
    (edge,) = (
        edge for edge in _level(evaluated_envelope, path).edges if isinstance(edge, ConditionalEdge)
    )
    assert edge.codomain is None
    assert _constructs(evaluated_envelope) == ["router-hint-unevaluable"]


def _evaluation_globals(made: Any, path: str) -> dict[str, Any]:
    """The routing callable's module namespace — where §1 rule 3's evaluation looks names up —
    found on the builder the source carries, at whichever level it is."""
    builder: Any = made if isinstance(made, StateGraph) else made.builder
    if path == "child":
        builder = builder.nodes["sub"].runnable.builder
    (spec,) = builder.branches["s"].values()
    function: Any = spec.path.func
    globals_: dict[str, Any] = function.__globals__
    return globals_


class Comparing(type):
    """A metaclass whose ``__eq__`` records once armed — what a membership test of its class in a
    tuple of classes would run, ``in`` comparing by ``==`` after identity."""

    armed = False

    def __eq__(cls, other: object) -> bool:
        if Comparing.armed:
            _record("Comparing", "__eq__")
        return cls is other

    __hash__ = type.__hash__


class Answer(metaclass=Comparing):
    """A return hint's class: the hint is an instance of it."""


@pytest.mark.parametrize("path", PATHS)
def test_the_hints_type_is_told_apart_from_the_alias_classes_by_identity(path: str) -> None:
    """DEC-40 §3.1's walk dispatches on the hint's exact type by identity (INTROSPECTION-SPEC §1):
    a router whose return hint is an instance of a class under a metaclass whose ``__eq__`` records
    is no ``Literal`` hint — no codomain, no warning — and the metaclass's ``__eq__`` never runs;
    armed after the builder is built. The armed control: membership in the walk's own tuple of
    union alias classes runs it once per class compared."""
    hint = Answer()
    made = _armed_after(_routed_on(hint), path, lambda: setattr(Comparing, "armed", True))
    try:
        envelope = extract(made)
        recorded = list(RECORDED)
        assert type(hint) not in routing_module._UNION_ALIASES
        control = RECORDED[len(recorded) :]
    finally:
        Comparing.armed = False

    assert recorded == []
    assert control == [("Comparing", "__eq__")] * 2
    (edge,) = (edge for edge in _level(envelope, path).edges if isinstance(edge, ConditionalEdge))
    assert edge.codomain is None
    assert _constructs(envelope) == []


# ── DEC-40 §4 (ix), and DEC-50's names, labels and holders ────────────────────────────────


class Named(str):
    """A node or branch name whose hashing, comparison and ordering raise once armed (ix)."""

    armed = False

    def __hash__(self) -> int:
        if Named.armed:
            _record(str.__str__(self), "__hash__")
            raise AssertionError("a name was hashed")
        return str.__hash__(self)

    def __eq__(self, other: object) -> bool:
        if Named.armed:
            _record(str.__str__(self), "__eq__")
            raise AssertionError("a name was compared")
        return str.__eq__(self, other)

    def __lt__(self, other: str) -> bool:
        if Named.armed:
            _record(str.__str__(self), "__lt__")
            raise AssertionError("a name was ordered")
        return str.__lt__(self, other)


def _named_barrier(name: Callable[[str], str] = Named) -> StateGraph[Any]:
    builder: StateGraph[Any] = StateGraph(src.ParentState)
    for each in ("a", "b", "c"):
        builder.add_node(name(each), src.node)
    builder.add_edge(START, name("a"))
    builder.add_edge(START, name("b"))
    builder.add_edge([name("b"), name("a")], name("c"))
    builder.add_edge(name("c"), END)
    return builder


#: The barrier read's three functions (``_read_waiting_edges`` calls the other two).
BARRIER_READS = ("_read_waiting_edges", "_waiting_group", "_waiting_name")


def test_tripwire_ix_a_barrier_of_str_subclass_names_runs_none_of_their_hooks() -> None:
    """(ix), on the builder path: barrier member names that are ``str`` subclasses whose
    ``__hash__``, ``__eq__`` and ``__lt__`` raise, armed after the builder is built — nothing is
    raised and no hook runs, the group deduplicated and sorted over the members' ids."""
    made = _armed_after(_named_barrier, "builder", lambda: setattr(Named, "armed", True))
    try:
        envelope = extract(made)
    finally:
        Named.armed = False
    assert RECORDED == []
    (node,) = (node for node in envelope.ir.nodes if node.barriers)
    assert (node.id, node.barriers) == ("c", (("a", "b"),))
    with pytest.raises(AssertionError, match="hashed"):  # the armed control
        Named.armed = True
        try:
            hash(Named("a"))
        finally:
            Named.armed = False


def _sorts_raw_names(made: Any, path: str) -> bool:
    """Whether the folded-defaults read sorts the level's raw node names on this line: only where
    the substrate keeps node defaults on the builder (``_node_defaults``, langgraph 1.2 and
    later) — on an earlier line that read returns before any sort."""
    compiled: Any = made if path == "compiled" else made.nodes["sub"].runnable
    return getattr(compiled.builder, "_node_defaults", None) is not None


def _only_the_folded_defaults_read(folded: list[Any], sorts: bool) -> None:
    """What the compiled path and a child level may record of a ``Key`` name: the folded-defaults
    read's sort, ``__lt__`` alone, where that read sorts (the armed control in the same
    extraction), nothing where it does not — and nothing outside that read, ever."""
    ordered = [record for _, records in folded for record in records]
    assert {hook for _, hook in ordered} == ({"__lt__"} if sorts else set()), folded
    assert bool(ordered) is sorts, folded
    assert ordered == RECORDED, RECORDED


@pytest.mark.parametrize("path", ["compiled", "child"])
def test_tripwire_ix_on_the_compiled_path_and_a_child_level(
    path: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    """(ix), where the folded-defaults read sorts the raw node names (PD-099's residue, outside
    this card): the names are :class:`Key`'s, whose hooks record and never raise. Inside the
    barrier read's three functions none records, and nothing outside the folded-defaults read
    records anything. The armed controls: on a line whose substrate keeps node defaults, the same
    extraction's — that read's sort records ``__lt__`` — and on every line the name's own hooks,
    each shown recording when called."""
    made = src.source(src.Shape(lambda: _named_barrier(Key)), path)
    sorts = _sorts_raw_names(made, path)
    RECORDED.clear()

    with (
        _windows(monkeypatch, builder_module, *BARRIER_READS) as seen,
        _windows(monkeypatch, FOLDED_READ[path], "_folded_defaults") as folded,
    ):
        envelope = extract(made)

    assert {name for name, _ in seen} == set(BARRIER_READS), seen
    assert all(records == [] for _, records in seen), seen
    _only_the_folded_defaults_read(folded, sorts)
    assert [record.node for record in envelope.disclosures] == [_id(path, "c")]
    _key_control(Key("a"))


def _id(path: str, name: str) -> str:
    return f"sub/{name}" if path == "child" else name


def _keyed_routes(
    label: str, names: tuple[str, str], group_names: tuple[str, str, str]
) -> StateGraph[Any]:
    """Two routers on one node, named ``names``, the first with a ``path_map`` label ``label``, and
    a group of ``str``-subclass names into a node — every DEC-50 read of a name or a label on one
    graph, the two branch names ordered by the read as every source's routers are."""
    a, b, c = group_names
    builder: StateGraph[Any] = StateGraph(src.ParentState)
    for each in (a, b, c):
        builder.add_node(each, src.node)
    builder.add_edge(START, a)
    builder.add_edge(START, b)
    builder.add_edge([a, b], c)
    builder.add_conditional_edges(c, src.raising_router(names[0], None), {label: a, "stop": END})
    builder.add_conditional_edges(c, src.raising_router(names[1], None), {"back": b})
    return builder


@pytest.mark.parametrize("path", PATHS)
def test_str_subclass_names_and_labels_are_read_through_their_copies(
    path: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    """DEC-50 §4's ``str``-subclass key, name and label: two branch names on one node, a
    ``path_map`` label and the members and target of a group, each a recording ``str`` subclass,
    are read by the ``str.__str__``-equal exact copies (``issubclass(type(x), str)``) — the branch
    names ordered over their copies — on the builder path no hook runs at all, and on the compiled
    path and at a child level none but the folded-defaults read's sort of the raw node names
    (PD-099's residue): ``__lt__``, inside that read alone, where the substrate keeps node
    defaults — the armed control in the same extraction — and nothing on a line where it does not.
    On every line the names' own hooks are shown recording when called."""
    names = (Key("a"), Key("b"), Key("c"))
    routers = (Key("route"), Key("other"))
    made = src.source(src.Shape(lambda: _keyed_routes(Key("go"), routers, names)), path)
    sorts = path != "builder" and _sorts_raw_names(made, path)
    RECORDED.clear()

    if path == "builder":
        envelope = extract(made)
        assert RECORDED == []
    else:
        with _windows(monkeypatch, FOLDED_READ[path], "_folded_defaults") as folded:
            envelope = extract(made)
        _only_the_folded_defaults_read(folded, sorts)
    level = _level(envelope, path)
    edges = [edge for edge in level.edges if isinstance(edge, ConditionalEdge)]
    assert {edge.condition for edge in edges} == {"other", "route"}
    assert all(type(edge.condition) is str for edge in edges)
    assert all(type(label) is str for edge in edges for label in edge.path_map)
    (node,) = (node for node in level.nodes if node.barriers)
    assert all(type(member) is str for group in node.barriers or () for member in group)
    _key_control(Key("go"))


@pytest.mark.parametrize("path", PATHS)
def test_a_tuple_subclass_group_and_member_holder_run_none_of_their_methods(path: str) -> None:
    """DEC-50 §3.6 and §4: a group and its member holder are read only where
    ``issubclass(type(x), tuple)``, through the unbound ``tuple.__iter__`` — a recording ``tuple``
    subclass as either runs none of its own ``__iter__``, ``__len__`` or ``__getitem__``; and a
    recording group of three items raises the untyped ``ValueError`` as found (PD-114) with none of
    them run either."""
    members = RecordingTuple(("a", "b"))
    group = RecordingTuple((members, "c"))
    made = src.source(src.Shape(src.SHAPES["plain-join"].build, src.plant_group(group)), path)
    RECORDED.clear()

    envelope = extract(made)

    assert [owner for owner, _ in RECORDED if owner == "tuple"] == []
    (node,) = (node for node in _level(envelope, path).nodes if node.barriers)
    assert node.barriers is not None and len(node.barriers) == 1
    _tuple_control(group)

    longer = RecordingTuple((RecordingTuple(("a", "b")), "c", "x"))
    made = src.source(src.Shape(src.SHAPES["plain-join"].build, src.plant_group(longer)), path)
    RECORDED.clear()
    with pytest.raises(ValueError, match="values to unpack") as raised:
        extract(made)
    assert type(raised.value) is ValueError
    assert [owner for owner, _ in RECORDED if owner == "tuple"] == []
    _tuple_control(longer)


# ── the refusals' and the metadata walk's subjects, recording (the second never-invokes round) ─


class RecordingFrozenset(frozenset[Any]):
    """A ``frozenset`` subclass whose own reads and renderings record — a group, or a group's
    member holder, that is no ``tuple``."""

    def __iter__(self) -> Iterator[Any]:
        _record("frozenset", "__iter__")
        return frozenset.__iter__(self)

    def __len__(self) -> int:
        _record("frozenset", "__len__")
        return frozenset.__len__(self)

    def __contains__(self, item: object) -> bool:
        _record("frozenset", "__contains__")
        return frozenset.__contains__(self, item)

    def __repr__(self) -> str:
        _record("frozenset", "__repr__")
        return frozenset.__repr__(self)

    def __format__(self, spec: str) -> str:
        _record("frozenset", "__format__")
        return frozenset.__format__(self, spec)


class Unnamed:
    """A member or target that is no ``str``, whose renderings, comparisons and ``__class__``
    record once armed — armed after it is planted, since planting hashes it."""

    armed = False

    def __repr__(self) -> str:
        if Unnamed.armed:
            _record("Unnamed", "__repr__")
        return "Unnamed()"

    def __str__(self) -> str:
        if Unnamed.armed:
            _record("Unnamed", "__str__")
        return "Unnamed"

    def __format__(self, spec: str) -> str:
        if Unnamed.armed:
            _record("Unnamed", "__format__")
        return "Unnamed"

    def __eq__(self, other: object) -> bool:
        if Unnamed.armed:
            _record("Unnamed", "__eq__")
        return self is other

    def __lt__(self, other: object) -> bool:
        if Unnamed.armed:
            _record("Unnamed", "__lt__")
        return False

    def __hash__(self) -> int:
        if Unnamed.armed:
            _record("Unnamed", "__hash__")
        return object.__hash__(self)

    @property  # type: ignore[misc]
    def __class__(self) -> type:
        if Unnamed.armed:
            _record("Unnamed", "__class__")
        return Unnamed


@pytest.fixture
def _unnamed_disarmed() -> Iterator[None]:
    yield
    Unnamed.armed = False


def _refused_on(made: Any, path: str, reason: str) -> None:
    """A boundary refusal: typed at the top level; inside a child, the child left as one node and
    disclosed ``child-refused`` with the refusal's reason."""
    if path != "child":
        with pytest.raises(ExtractionError) as refusal:
            extract(made)
        assert type(refusal.value) is ExtractionError
        assert refusal.value.reason.value == reason
        return
    envelope = extract(made)
    (record,) = envelope.disclosures
    assert (record.node, record.detail["reason"]) == ("sub", "child-refused")


@pytest.mark.parametrize("role", ["group", "member holder"])
@pytest.mark.parametrize("path", PATHS)
def test_a_holder_that_is_no_tuple_is_refused_by_its_type_alone(role: str, path: str) -> None:
    """DEC-50 §3.6: a group, or a group's member holder, that is no ``tuple`` — here a recording
    ``frozenset`` subclass — is refused, its type named through ``type``'s own descriptors: none
    of its ``__iter__``, ``__len__``, ``__contains__``, ``__repr__`` or ``__format__`` runs, on
    the builder path, the compiled path or a child level (§3.11: never ``repr()`` of a key)."""
    holder = RecordingFrozenset({"a", "b"})
    group = holder if role == "group" else (holder, "c")
    made = src.source(src.Shape(src.SHAPES["plain-join"].build, src.plant_group(group)), path)
    RECORDED.clear()

    _refused_on(made, path, "construct-not-carried")

    assert RECORDED == []
    iter(holder)  # the armed control: each recorded method records when called
    len(holder)
    _ = "a" in holder
    repr(holder)
    format(holder, "")
    assert {hook for _, hook in RECORDED} == {
        "__iter__",
        "__len__",
        "__contains__",
        "__repr__",
        "__format__",
    }


@pytest.mark.parametrize("role", ["member", "target"])
@pytest.mark.parametrize("path", PATHS)
@pytest.mark.usefixtures("_unnamed_disarmed")
def test_a_name_that_is_no_str_is_refused_by_its_type_alone(role: str, path: str) -> None:
    """DEC-50 §3.6: a group's member or target that is no ``str`` is refused, its type named
    through ``type``'s own descriptors: none of its ``__repr__``, ``__str__``, ``__format__``,
    ``__eq__``, ``__lt__``, ``__hash__`` or ``__class__`` runs, on the builder path, the compiled
    path or a child level — armed after it is planted, which hashes it."""
    name = Unnamed()
    group = (("a", name), "c") if role == "member" else (("a", "b"), name)
    made = src.source(src.Shape(src.SHAPES["plain-join"].build, src.plant_group(group)), path)
    Unnamed.armed = True
    RECORDED.clear()

    _refused_on(made, path, "unrepresentable-node-id")

    assert RECORDED == []
    repr(name)  # the armed control: each recorded hook records when it is called
    str(name)
    format(name, "")
    _ = name == "a"
    _ = name < "a"
    hash(name)
    _ = name.__class__
    assert [hook for _, hook in RECORDED] == [
        "__repr__",
        "__str__",
        "__format__",
        "__eq__",
        "__lt__",
        "__hash__",
        "__class__",
    ]


@pytest.mark.parametrize("path", PATHS)
@pytest.mark.usefixtures("_disarmed")
def test_the_children_of_descended_metadata_are_asked_nothing_but_their_type(path: str) -> None:
    """DEC-40 §4 (vi), the descent: an object whose ``__class__``, ``__origin__`` and ``__args__``
    raise once armed, inside the metadata aliases the walk descends — ``list[...]``,
    ``typing.List[...]``, a union, both ``Callable[...]`` aliases' return types and parameters
    (where the parameter test asks its type alone) and ``Concatenate[...]`` — is asked nothing but
    its type and identity: ``codomain ('a',)``, no warning, no hook run on three paths; armed after
    the hint and the source are built (typing's own constructions read it)."""
    hostile = Hostile()
    spec = typing.ParamSpec("spec")
    hint = Annotated[
        Literal["a"],
        list[hostile],  # type: ignore[valid-type]
        typing.List[hostile],  # type: ignore[valid-type]  # noqa: UP006
        typing.Union[int, hostile],  # noqa: UP007
        typing.Callable[[], hostile],
        Callable[[], hostile],
        typing.Callable[[hostile], int],
        Callable[[hostile], int],
        typing.Concatenate[hostile, spec],
        typing.Callable[typing.Concatenate[hostile, spec], int],
    ]
    made = _armed_after(_routed_on(hint), path, lambda: setattr(Hostile, "armed", True))

    envelope = extract(made)

    assert RECORDED == []
    (edge,) = (edge for edge in _level(envelope, path).edges if isinstance(edge, ConditionalEdge))
    assert edge.codomain == ("a",)
    assert _constructs(envelope) == []
    with pytest.raises(AssertionError, match="__class__"):  # the armed control
        typing.get_origin(hostile)


class Noting(type):
    """A metaclass whose ``__eq__``, ``__repr__``, ``__format__``, ``__subclasscheck__`` and
    ``__instancecheck__`` record once armed (its ``__getattribute__`` is not watched: the landed
    classification walk reads a member's ``__class__`` through it, as every release has)."""

    armed = False

    def __eq__(cls, other: object) -> bool:
        if Noting.armed:
            _record("Noting", "__eq__")
        return cls is other

    __hash__ = type.__hash__

    def __repr__(cls) -> str:
        if Noting.armed:
            _record("Noting", "__repr__")
        return type.__repr__(cls)

    def __format__(cls, spec: str) -> str:
        if Noting.armed:
            _record("Noting", "__format__")
        return type.__format__(cls, spec)

    def __subclasscheck__(cls, subclass: type) -> bool:
        if Noting.armed:
            _record("Noting", "__subclasscheck__")
        return type.__subclasscheck__(cls, subclass)

    def __instancecheck__(cls, instance: object) -> bool:
        if Noting.armed:
            _record("Noting", "__instancecheck__")
        return type.__instancecheck__(cls, instance)


class Mixed(metaclass=Noting):
    """The non-``Literal`` member of a mixed union."""


@pytest.fixture
def _noting_disarmed() -> Iterator[None]:
    yield
    Noting.armed = False


@pytest.mark.parametrize("path", PATHS)
@pytest.mark.usefixtures("_noting_disarmed")
def test_a_mixed_unions_member_is_named_by_its_class_identity_alone(path: str) -> None:
    """DEC-50 §3.11: the reason a mixed union declares no codomain names its offending member
    through ``class_identity`` — none of the member's metaclass's ``__eq__``, ``__repr__``,
    ``__format__``, ``__subclasscheck__`` or ``__instancecheck__`` runs; no codomain and one
    ``router-codomain-unspellable`` on three paths; armed after the hint is built."""
    hint = typing.Union[Literal["a", "b"], Mixed]  # noqa: UP007 - typing's own union class
    made = _armed_after(_routed_on(hint), path, lambda: setattr(Noting, "armed", True))

    envelope = extract(made)

    assert RECORDED == []
    (edge,) = (edge for edge in _level(envelope, path).edges if isinstance(edge, ConditionalEdge))
    assert edge.codomain is None
    assert _constructs(envelope) == ["router-codomain-unspellable"]
    repr(Mixed)  # the armed control: each recorded hook records when it is called
    format(Mixed, "")
    _ = Mixed == int
    isinstance(1, Mixed)
    issubclass(int, Mixed)
    assert {hook for _, hook in RECORDED} == {
        "__repr__",
        "__format__",
        "__eq__",
        "__instancecheck__",
        "__subclasscheck__",
    }


class RecordingList(list[Any]):
    """A ``list`` subclass whose own reads record once armed — a ``Callable``'s parameter list,
    as only a hand-built alias holds one (``typing`` builds the list itself)."""

    armed = False

    def __iter__(self) -> Iterator[Any]:
        if RecordingList.armed:
            _record("list", "__iter__")
        return list.__iter__(self)

    def __len__(self) -> int:
        if RecordingList.armed:
            _record("list", "__len__")
        return list.__len__(self)

    def __getitem__(self, index: Any) -> Any:
        if RecordingList.armed:
            _record("list", "__getitem__")
        return list.__getitem__(self, index)

    def __repr__(self) -> str:
        if RecordingList.armed:
            _record("list", "__repr__")
        return list.__repr__(self)


@pytest.fixture
def _list_disarmed() -> Iterator[None]:
    yield
    RecordingList.armed = False


@pytest.mark.parametrize("path", PATHS)
@pytest.mark.usefixtures("_list_disarmed")
def test_a_callables_parameter_list_is_read_through_lists_own_iterator(path: str) -> None:
    """The shared renderer reads a ``Callable``'s parameter list only where
    ``issubclass(type(x), list)``, through the unbound ``list.__iter__``: a planted exact
    ``ManagedValue[V]`` alias whose ``V`` is ``Callable[[int], str]`` built by hand around a
    recording ``list`` subclass is written ``{type: 'Callable[[int], str]', managed: true}`` with
    none of the list's ``__iter__``, ``__len__``, ``__getitem__`` or ``__repr__`` run, on three
    paths; armed after the class, the alias and the source are built."""

    class Planted(ManagedValue[int]):
        @staticmethod
        def get(scratchpad: Any) -> int:
            raise src._ran("Planted.get")

    parameters = RecordingList([int])
    value: Any = types.GenericAlias(cast(type, Callable), (parameters, str))
    alias = ManagedValue[value]

    def plant() -> None:
        setattr(Planted, "__orig_bases__", (alias,))  # noqa: B010 - planted by hand
        RecordingList.armed = True

    made = _armed_after(_managed_source(Planted), path, plant)

    envelope = extract(made)

    assert RECORDED == []
    state = _level(envelope, path).state
    assert state is not None
    assert state["m"] == StateField(type="Callable[[int], str]", managed=True)
    iter(parameters)  # the armed control: each recorded method records when called
    len(parameters)
    _ = parameters[0]
    repr(parameters)
    assert {hook for _, hook in RECORDED} == {"__iter__", "__len__", "__getitem__", "__repr__"}
