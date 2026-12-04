"""Routing declarations that are empty or unreadable — DEC-45's shapes at their three sites (EX-37).

A routing declaration reaches extraction at three sites: a ``.branches`` router
(``BranchSpec.ends``), the conditional entry (``branches[START]``, the same member) and a node's
``StateNodeSpec.ends`` (``destinations=``). This module builds every holder DEC-45 §4 and EX-37's
tripwire box name, and places each at every site that can hold it — a router and the conditional
entry through a ``path_map`` whose own ``copy()`` returns the holder (the substrate's ``from_path``
copies a ``dict`` ``path_map`` by its own ``copy()``), a node through ``destinations=``.

Every method of a holder's own, of a member's and of the plain holder's metaclass records into
``sentinel_graph.LABEL_READS`` — the DEC-38 ledger the builder and compiled paths' guarded children
assert empty — so an extraction that runs one is seen. The ledger is written while a graph is built
and compiled (``add_node``, ``from_path``, ``validate()`` and ``_control_static`` run a holder's own
methods), so a test clears it after both. :data:`RECORDER_CONTROLS` fires every recording hook
this module defines once — generated from each recording class's own namespace — so an empty
ledger means "not reached", never "not recording".

There is no zero-argument ``build_*``/``compile_*`` function here (EX-44's census of the sample
factories takes every one): graphs come from :func:`at_site` and :func:`node_graph`, and
``sentinel_graph``'s fixture tables reach them through the registries at the bottom.
"""

from __future__ import annotations

import sys
from collections import OrderedDict, deque
from collections.abc import Callable, Hashable, Iterator, KeysView
from types import FrameType, MappingProxyType
from typing import Any, Literal

from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, Send

#: Every node body of this module that ran, by name — each records here before it raises (and
#: the ``SentinelExecutedError`` it raises records into ``sentinel_graph.TRIPPED``). The routers
#: and the other nodes are ``sentinel_graph.raiser``'s, which record there.
TRIPPED: list[str] = []

#: The dict keys view type, taken from an exact ``dict`` as DEC-45 §3.4 rules.
DICT_KEYS: type[Any] = type({}.keys())


def _record(entry: str) -> None:
    _sentinel_graph.LABEL_READS.append(entry)


#: Whether :class:`RecordingMeta` records: off while this module defines its classes (class
#: creation reads the new class's own attributes), on from the module's last line.
_meta_armed = False


def _record_meta(cls: type, hook: str) -> None:
    if _meta_armed:
        _sentinel_graph.LABEL_READS.append(
            f"{type.__getattribute__(cls, '__qualname__')}<meta>.{hook}"
        )


def _calling_module() -> str:
    """The module whose code made the call being recorded: the first frame outside this module."""
    frame: FrameType | None = sys._getframe(2)
    while frame is not None:
        module = frame.f_globals.get("__name__", "?")
        if module != __name__:
            return str(module)
        frame = frame.f_back
    return "?"


# ── a metaclass that records every hook a test of its classes could reach ───────────────────────


class RecordingMeta(type):
    """Records every attribute read on its classes, unfiltered, and every hook a test could reach.

    ``__getattribute__`` records each call before answering — no name is filtered out — and so do
    ``__eq__``, ``__hash__``, ``__repr__``, ``__str__``, ``__format__``, ``__subclasscheck__`` and
    ``__instancecheck__``. The sort's ``issubclass(type(ends), C)`` asks ``C``'s metaclass (``type``),
    never this one, and :func:`~gebra.naming.type_identity` reads ``type``'s own descriptors. It
    records from the module's last line on (:data:`_meta_armed`): creating a class reads the new
    class's own attributes, which no extraction does.
    """

    def __getattribute__(cls, name: str) -> Any:
        _record_meta(cls, f"__getattribute__:{name}")
        return type.__getattribute__(cls, name)

    def __eq__(cls, other: object) -> bool:
        _record_meta(cls, "__eq__")
        return cls is other

    def __hash__(cls) -> int:
        _record_meta(cls, "__hash__")
        return type.__hash__(cls)

    def __repr__(cls) -> str:
        _record_meta(cls, "__repr__")
        return type.__repr__(cls)

    def __str__(cls) -> str:
        _record_meta(cls, "__str__")
        return type.__repr__(cls)

    def __format__(cls, format_spec: str) -> str:
        _record_meta(cls, "__format__")
        return type.__repr__(cls)

    def __subclasscheck__(cls, subclass: type) -> bool:
        _record_meta(cls, "__subclasscheck__")
        return type.__subclasscheck__(cls, subclass)

    def __instancecheck__(cls, instance: Any) -> bool:
        _record_meta(cls, "__instancecheck__")
        return type.__instancecheck__(cls, instance)


# ── holders ───────────────────────────────────────────────────────────────────────────────────────


class PlainHolder(metaclass=RecordingMeta):
    """A plain class — no built-in base, outside every ``abc`` class's subclass tree and registry.

    It holds names the way a sequence does, so ``compile()`` can validate and draw it at a node,
    and every method of its own records; so does its ``__class__`` property, and so does its
    metaclass (:class:`RecordingMeta`). No type the sort reads admits it, at any site.
    """

    def __init__(self, names: tuple[str, ...]) -> None:
        object.__setattr__(self, "_names", names)

    @property  # type: ignore[misc]
    def __class__(self) -> type:
        _record("PlainHolder.__class__")
        return type(self)

    def __iter__(self) -> Iterator[str]:
        _record("PlainHolder.__iter__")
        return iter(object.__getattribute__(self, "_names"))

    def __len__(self) -> int:
        _record("PlainHolder.__len__")
        return len(object.__getattribute__(self, "_names"))

    def __bool__(self) -> bool:
        _record("PlainHolder.__bool__")
        return bool(object.__getattribute__(self, "_names"))


class RecordingDeque(deque[Any], metaclass=RecordingMeta):
    """A ``deque`` subclass under :class:`RecordingMeta`, recording its own methods and attribute reads.

    Admitted at a node by ``issubclass(type(ends), deque)`` and read through ``deque.__iter__``, so
    none of the methods below runs; at a router and the entry it is no ``dict`` and is refused.
    """

    @property  # type: ignore[misc]
    def __class__(self) -> type:
        _record("RecordingDeque.__class__")
        return type(self)

    def __getattribute__(self, name: str) -> Any:
        _record(f"RecordingDeque.__getattribute__:{name}")
        return deque.__getattribute__(self, name)

    def __iter__(self) -> Iterator[Any]:
        _record("RecordingDeque.__iter__")
        return deque.__iter__(self)

    def __len__(self) -> int:
        _record("RecordingDeque.__len__")
        return deque.__len__(self)

    def __bool__(self) -> bool:
        _record("RecordingDeque.__bool__")
        return deque.__len__(self) > 0

    def __contains__(self, item: object) -> bool:
        _record("RecordingDeque.__contains__")
        return deque.__contains__(self, item)

    def __getitem__(self, index: Any) -> Any:
        _record("RecordingDeque.__getitem__")
        return deque.__getitem__(self, index)


class LyingDeque(deque[Any]):
    """A ``deque`` subclass whose own ``__iter__``, ``__len__`` and ``__bool__`` say it is empty.

    It stores what it was built with; the sort reads it by what it stores (DEC-45 §3.4), so at a
    node it declares those names, while the substrate's own reading follows these methods.
    """

    @property  # type: ignore[misc]
    def __class__(self) -> type:
        _record("LyingDeque.__class__")
        return type(self)

    def __iter__(self) -> Iterator[Any]:
        _record("LyingDeque.__iter__")
        return iter(())

    def __len__(self) -> int:
        _record("LyingDeque.__len__")
        return 0

    def __bool__(self) -> bool:
        _record("LyingDeque.__bool__")
        return False


class RecordingDict(dict[Any, Any]):
    """A ``dict`` subclass whose own methods record; a keys view of one is ``dict.keys()``'s."""

    @property  # type: ignore[misc]
    def __class__(self) -> type:
        _record("RecordingDict.__class__")
        return type(self)

    def keys(self) -> Any:
        _record("RecordingDict.keys")
        return dict.keys(self)

    def items(self) -> Any:
        _record("RecordingDict.items")
        return dict.items(self)

    def values(self) -> Any:
        _record("RecordingDict.values")
        return dict.values(self)

    def __iter__(self) -> Iterator[Any]:
        _record("RecordingDict.__iter__")
        return dict.__iter__(self)

    def __len__(self) -> int:
        _record("RecordingDict.__len__")
        return dict.__len__(self)

    def __bool__(self) -> bool:
        _record("RecordingDict.__bool__")
        return dict.__len__(self) > 0

    def __getitem__(self, key: Hashable) -> Any:
        _record("RecordingDict.__getitem__")
        return dict.__getitem__(self, key)

    def __contains__(self, key: object) -> bool:
        _record("RecordingDict.__contains__")
        return dict.__contains__(self, key)


class RecordingOrderedDict(OrderedDict[Any, Any]):
    """An ``OrderedDict`` subclass whose own methods record; its keys view is an ``odict_keys``."""

    @property  # type: ignore[misc]
    def __class__(self) -> type:
        _record("RecordingOrderedDict.__class__")
        return type(self)

    def keys(self) -> Any:
        _record("RecordingOrderedDict.keys")
        return OrderedDict.keys(self)

    def items(self) -> Any:
        _record("RecordingOrderedDict.items")
        return OrderedDict.items(self)

    def values(self) -> Any:
        _record("RecordingOrderedDict.values")
        return OrderedDict.values(self)

    def __iter__(self) -> Iterator[Any]:
        _record("RecordingOrderedDict.__iter__")
        return OrderedDict.__iter__(self)

    def __len__(self) -> int:
        _record("RecordingOrderedDict.__len__")
        return dict.__len__(self)

    def __bool__(self) -> bool:
        _record("RecordingOrderedDict.__bool__")
        return dict.__len__(self) > 0

    def __getitem__(self, key: Hashable) -> Any:
        _record("RecordingOrderedDict.__getitem__")
        return OrderedDict.__getitem__(self, key)


class LyingFullDict(dict[Any, Any]):
    """A ``dict`` subclass storing entries while its own ``__bool__`` and ``__len__`` say empty.

    Returned by a ``path_map``'s own ``copy()`` (DEC-45 §5 row 17): the extractor reads what it
    stores, through ``dict.items``.
    """

    @property  # type: ignore[misc]
    def __class__(self) -> type:
        _record("LyingFullDict.__class__")
        return type(self)

    def __bool__(self) -> bool:
        _record("LyingFullDict.__bool__")
        return False

    def __len__(self) -> int:
        _record("LyingFullDict.__len__")
        return 0

    def items(self) -> Any:
        _record("LyingFullDict.items")
        return dict.items(self)

    def values(self) -> Any:
        _record("LyingFullDict.values")
        return dict.values(self)

    def __iter__(self) -> Iterator[Any]:
        _record("LyingFullDict.__iter__")
        return dict.__iter__(self)


class LyingEmptyDict(dict[Any, Any]):
    """A ``dict`` subclass storing nothing while its own ``__bool__`` says it holds entries.

    Returned by a ``path_map``'s own ``copy()`` (DEC-45 §5 row 18): the extractor reads no entry,
    so the router is the empty declaration, ``kind: dynamic``.
    """

    @property  # type: ignore[misc]
    def __class__(self) -> type:
        _record("LyingEmptyDict.__class__")
        return type(self)

    def __bool__(self) -> bool:
        _record("LyingEmptyDict.__bool__")
        return True

    def __len__(self) -> int:
        _record("LyingEmptyDict.__len__")
        return 1

    def items(self) -> Any:
        _record("LyingEmptyDict.items")
        return dict.items(self)

    def values(self) -> Any:
        _record("LyingEmptyDict.values")
        return dict.values(self)

    def __iter__(self) -> Iterator[Any]:
        _record("LyingEmptyDict.__iter__")
        return dict.__iter__(self)


class ClaimsDeque:
    """No ``deque`` at all, whose ``__class__`` property answers ``deque`` — the ``isinstance`` route."""

    def __init__(self, names: tuple[str, ...]) -> None:
        self._names = names

    @property  # type: ignore[misc]
    def __class__(self) -> type:
        _record("ClaimsDeque.__class__")
        return deque

    def __iter__(self) -> Iterator[str]:
        _record("ClaimsDeque.__iter__")
        return iter(self._names)

    def __len__(self) -> int:
        _record("ClaimsDeque.__len__")
        return len(self._names)

    def __bool__(self) -> bool:
        _record("ClaimsDeque.__bool__")
        return bool(self._names)


class ClaimsKeysView:
    """No keys view at all, whose ``__class__`` property answers the dict keys view type."""

    def __init__(self, names: tuple[str, ...]) -> None:
        self._names = names

    @property  # type: ignore[misc]
    def __class__(self) -> type:
        _record("ClaimsKeysView.__class__")
        return DICT_KEYS

    def __iter__(self) -> Iterator[str]:
        _record("ClaimsKeysView.__iter__")
        return iter(self._names)

    def __len__(self) -> int:
        _record("ClaimsKeysView.__len__")
        return len(self._names)

    def __bool__(self) -> bool:
        _record("ClaimsKeysView.__bool__")
        return bool(self._names)


class RecordingKeysView(KeysView[Any]):
    """A ``collections.abc.KeysView`` — the holder an ``abc`` test would admit; its methods record."""

    @property  # type: ignore[misc]
    def __class__(self) -> type:
        _record("RecordingKeysView.__class__")
        return type(self)

    def __iter__(self) -> Iterator[Any]:
        _record("RecordingKeysView.__iter__")
        return KeysView.__iter__(self)

    def __len__(self) -> int:
        _record("RecordingKeysView.__len__")
        return KeysView.__len__(self)

    def __contains__(self, key: object) -> bool:
        _record("RecordingKeysView.__contains__")
        return KeysView.__contains__(self, key)


class EndKey(str):
    """A ``str``-subclass key equal to ``END``, recording its hash and comparisons with their caller.

    On the compiled path the substrate keeps a ``destinations=`` key equal to ``END`` as the
    static write's channel object and LangGraph's drawing compares and hashes it — EX-28's residue,
    for every ``destinations=`` (DEC-45 §4). Each record names the module whose code made the call.
    """

    __slots__ = ()

    def __hash__(self) -> int:
        _record(f"EndKey.__hash__ from {_calling_module()}")
        return str.__hash__(self)

    def __eq__(self, other: object) -> bool:
        _record(f"EndKey.__eq__ from {_calling_module()}")
        return str.__eq__(self, other)

    def __ne__(self, other: object) -> bool:
        _record(f"EndKey.__ne__ from {_calling_module()}")
        return str.__ne__(self, other)

    def __lt__(self, other: object) -> bool:
        _record(f"EndKey.__lt__ from {_calling_module()}")
        return str.__lt__(self, other)  # type: ignore[operator]

    def __gt__(self, other: object) -> bool:
        _record(f"EndKey.__gt__ from {_calling_module()}")
        return str.__gt__(self, other)  # type: ignore[operator]

    def __repr__(self) -> str:
        _record(f"EndKey.__repr__ from {_calling_module()}")
        return str.__repr__(self)

    def __str__(self) -> str:
        _record(f"EndKey.__str__ from {_calling_module()}")
        return str.__str__(self)

    def __format__(self, format_spec: str) -> str:
        _record(f"EndKey.__format__ from {_calling_module()}")
        return str.__format__(self, format_spec)


def recording_generator() -> Iterator[str]:
    """A generator whose body records — iterating it would run author code (INTROSPECTION §1 rule 1)."""
    _record("recording_generator.body")
    yield "b"


class _CopyReturns(dict[Any, Any]):
    """A ``path_map`` whose own ``copy()`` hands the substrate ``held`` — a router's ``ends``."""

    def __init__(self, held: object) -> None:
        super().__init__({"go": "b"})
        self._held = held

    def copy(self) -> Any:
        return self._held


# ── node functions, each raising if called; their return hints are set as evaluated objects ─────


def _node(name: str, returns: object) -> Callable[[SentinelState], Any]:
    def body(state: SentinelState) -> Any:
        TRIPPED.append(name)
        raise SentinelExecutedError(f"{name!r} was invoked — extraction must never call it")

    body.__name__ = name
    body.__qualname__ = name
    body.__annotations__ = {"state": SentinelState, "return": returns}
    return body


def command_node(name: str = "a") -> Callable[[SentinelState], Any]:
    """A node hinted ``-> Command`` (no ``Literal``): no target from the hint."""
    return _node(name, Command)


def send_node(name: str = "a") -> Callable[[SentinelState], Any]:
    """A node hinted ``-> list[Send]``: a read declaration's edges are ``kind: send``."""
    return _node(name, list[Send])


def literal_command_node(name: str = "a") -> Callable[[SentinelState], Any]:
    """A node hinted ``-> Command[Literal["b", "c"]]``: the substrate's own ``ends`` from the hint."""
    return _node(name, Command[Literal["b", "c"]])


def evaluation_recorder() -> object:
    """Record, then answer ``Command`` — a string return annotation's evaluation, seen."""
    _record("string-annotation-evaluated")
    return Command


def stringly_node(name: str = "a") -> Callable[[SentinelState], Any]:
    """A node whose return annotation is a string that records when it is evaluated."""
    return _node(name, "evaluation_recorder()")


def route_with_literal_hint() -> Callable[[SentinelState], Any]:
    """A router hinted ``-> Literal["b", "c"]``, raising if called."""
    return _node("route", Literal["b", "c"])


# ── the graphs ─────────────────────────────────────────────────────────────────────────────────


def node_graph(
    destinations: Any,
    *,
    function: Callable[[SentinelState], Any] | None = None,
    name: str = "a",
    extra_z: bool = False,
    extra_router: bool = False,
) -> StateGraph[SentinelState]:
    """Node ``name`` declaring ``destinations``; b and c wired to END; START → ``name``.

    ``destinations=None`` declares nothing (``StateNodeSpec.ends`` is then the default ``()``, or
    the tuple a ``Command[Literal[...]]`` hint makes). ``extra_z`` adds a node z wired to END that
    no declaration reaches (DEC-45 §5 row 22); ``extra_router`` a hintless router elsewhere, which
    puts the document's floor at ``"1.1"`` already (§5 row 35's second floor case).
    """
    builder = StateGraph(SentinelState)
    # Typed `Any`: the substrate's overloads want a node-input type this fixture does not name.
    body: Any = function if function is not None else command_node(name)
    if destinations is None:
        builder.add_node(name, body)
    else:
        builder.add_node(name, body, destinations=destinations)
    builder.add_node("b", raiser("b"))
    builder.add_node("c", raiser("c"))
    builder.add_edge(START, name)
    builder.add_edge("b", END)
    builder.add_edge("c", END)
    if extra_z:
        builder.add_node("z", raiser("z"))
        builder.add_edge("z", END)
    if extra_router:
        builder.add_node("h", raiser("h"))
        builder.add_edge("c", "h")
        builder.add_conditional_edges("h", raiser("route_h"))
    return builder


def router_graph(
    path_map: Any,
    *,
    route: Callable[[SentinelState], Any] | None = None,
    extra_router: bool = False,
) -> StateGraph[SentinelState]:
    """START → a; router ``route`` on a with ``path_map``; b and c wired to END.

    ``path_map=None`` passes no ``path_map``. ``extra_router`` adds a hintless router on another
    node (§5 row 35's second floor case).
    """
    builder = StateGraph(SentinelState)
    builder.add_node("a", raiser("a"))
    builder.add_node("b", raiser("b"))
    builder.add_node("c", raiser("c"))
    builder.add_edge(START, "a")
    builder.add_conditional_edges(
        "a",
        route if route is not None else raiser("route"),
        path_map,
    )
    builder.add_edge("b", END)
    builder.add_edge("c", END)
    if extra_router:
        builder.add_node("h", raiser("h"))
        builder.add_edge("b", "h")
        builder.add_conditional_edges("h", raiser("route_h"))
    return builder


def entry_graph(
    path_map: Any,
    *,
    route: Callable[[SentinelState], Any] | None = None,
    plain_start: bool = False,
) -> StateGraph[SentinelState]:
    """The conditional entry ``route`` with ``path_map``; b and c wired to END.

    ``plain_start`` adds a plain START → b edge beside it (DEC-45 §5 rows 7, 20).
    """
    builder = StateGraph(SentinelState)
    builder.add_node("b", raiser("b"))
    builder.add_node("c", raiser("c"))
    builder.set_conditional_entry_point(
        route if route is not None else raiser("route_entry"),
        path_map,
    )
    if plain_start:
        builder.add_edge(START, "b")
    builder.add_edge("b", END)
    builder.add_edge("c", END)
    return builder


def hand_assigned(builder: StateGraph[SentinelState], source: str, ends: object) -> None:
    """Replace the one ``BranchSpec`` on ``source`` with a copy whose ``ends`` is ``ends``."""
    branches = builder.branches[source]
    (name,) = list(branches)
    branches[name] = branches[name]._replace(ends=ends)  # type: ignore[arg-type]


# ── the holders, by name ─────────────────────────────────────────────────────────────────────────


def _od_keys(*names: str) -> Any:
    held = RecordingOrderedDict((RecordingName(n), "go") for n in reversed(names))
    held.move_to_end(RecordingName(names[-1]))
    return OrderedDict.keys(held)


def holder(kind: str) -> Any:
    """A fresh holder of ``kind`` — every one a new object, so no build or drawing shares one."""
    factories: dict[str, Callable[[], Any]] = {
        "empty-recording-ends": lambda: ClassRecordingEnds({}),
        "lying-full-dict": lambda: LyingFullDict({"b": "b", "c": "c"}),
        "lying-empty-dict": lambda: LyingEmptyDict(),
        "recording-mapping": lambda: ClassRecordingMapping({"b": "b", "c": "c"}),
        "proxy-over-recording-mapping": lambda: MappingProxyType(
            ClassRecordingMapping({"b": "b", "c": "c"})
        ),
        "keys-of-recording-dict": lambda: dict.keys(
            RecordingDict({RecordingName("c"): "go", RecordingName("b"): "go"})
        ),
        "keys-of-recording-ordered-dict": lambda: _od_keys("b", "c"),
        "recording-deque": lambda: RecordingDeque([RecordingName("c"), RecordingName("b")]),
        "empty-recording-deque": lambda: RecordingDeque(),
        "lying-deque": lambda: LyingDeque(["b", "c"]),
        "claims-deque": lambda: ClaimsDeque(("b", "c")),
        "claims-keys-view": lambda: ClaimsKeysView(("b", "c")),
        "abc-keys-view": lambda: RecordingKeysView(ClassRecordingMapping({"b": "b", "c": "c"})),
        "plain-holder": lambda: PlainHolder(("b", "c")),
        "recording-str": lambda: RecordingStr("bc"),
        "empty-recording-tuple": lambda: ClassRecordingTuple(()),
        "generator": recording_generator,
        "enum-keys-view": lambda: {RecordingDecision.TOOL: "go"}.keys(),
        "enum-deque": lambda: deque([RecordingDecision.TOOL]),
        "end-keys-view": lambda: dict.keys({"b": "go", EndKey(END): "done"}),
        "end-deque": lambda: deque(["b", EndKey(END)]),
        "end-tuple": lambda: ("b", EndKey(END)),
    }
    return factories[kind]()


#: The holders a node reads (DEC-45 §3.3 (d), §3.4), with what each declares: the tuple twin.
NODE_READ = {
    "keys-of-recording-dict": ("b", "c"),
    "keys-of-recording-ordered-dict": ("b", "c"),
    "recording-deque": ("b", "c"),
    "lying-deque": ("b", "c"),
    "lying-full-dict": ("b", "c"),
}
#: The holders a node reads as no declaration: an admitted type holding no member.
NODE_EMPTY = (
    "empty-recording-ends",
    "lying-empty-dict",
    "empty-recording-deque",
    "empty-recording-tuple",
)
#: The holders of no type the sort reads, at a node: ``kind: dynamic`` and the warning.
NODE_UNREAD = (
    "recording-mapping",
    "proxy-over-recording-mapping",
    "claims-deque",
    "claims-keys-view",
    "abc-keys-view",
    "plain-holder",
    "recording-str",
    "generator",
)
#: The holders a router and the entry refuse, reached through a ``path_map``'s own ``copy()``.
BRANCH_REFUSED = (
    "recording-mapping",
    "proxy-over-recording-mapping",
    "keys-of-recording-dict",
    "keys-of-recording-ordered-dict",
    "recording-deque",
    "empty-recording-deque",
    "lying-deque",
    "claims-deque",
    "claims-keys-view",
    "abc-keys-view",
    "plain-holder",
)
#: The ``dict`` holders a router and the entry read, returned by a ``path_map``'s own ``copy()``:
#: what each declares (``None`` — the empty declaration).
BRANCH_READ: dict[str, dict[str, str] | None] = {
    "empty-recording-ends": None,
    "lying-full-dict": {"b": "b", "c": "c"},
    "lying-empty-dict": None,
}
#: Holders a node reads, each holding a recording key equal to ``END`` (EX-28's residue, which
#: DEC-45 §4 has the compiled path pin for every ``destinations=``).
NODE_END = ("end-keys-view", "end-deque", "end-tuple")
#: Holders a node refuses as their tuple twin is (DEC-45 §3.3 (d)): a recording plain ``Enum``
#: member as a target.
NODE_REFUSED = ("enum-keys-view", "enum-deque")
#: Holders ``compile()`` cannot take at a node (it iterates a generator, refuses a non-node member).
BUILDER_ONLY_AT_A_NODE = ("generator", "enum-keys-view", "enum-deque")


def at_site(site: str, kind: str) -> StateGraph[SentinelState]:
    """The holder ``kind`` at ``site`` — ``"router"``, ``"entry"`` or ``"node"``."""
    if site == "node":
        return node_graph(holder(kind))
    held = holder(kind)
    path_map = held if type(held) is ClassRecordingEnds else _CopyReturns(held)
    if site == "router":
        return router_graph(path_map)
    if site == "entry":
        return entry_graph(path_map)
    raise ValueError(site)


#: Every (site, holder) shape that extracts, by name — ``sentinel_graph.EXTRACTABLE_BUILDERS``
#: takes each.
EXTRACTABLE_SHAPES: dict[str, tuple[str, str]] = {
    **{f"dec45-node-{k}": ("node", k) for k in (*NODE_READ, *NODE_EMPTY, *NODE_UNREAD, *NODE_END)},
    **{f"dec45-router-{k}": ("router", k) for k in BRANCH_READ},
    **{f"dec45-entry-{k}": ("entry", k) for k in BRANCH_READ},
}
#: Every (site, holder) shape refused at the object boundary, by name — with its reason.
REFUSED_SHAPES: dict[str, tuple[str, str, str]] = {
    **{f"dec45-router-{k}": ("router", k, "construct-not-carried") for k in BRANCH_REFUSED},
    **{f"dec45-entry-{k}": ("entry", k, "construct-not-carried") for k in BRANCH_REFUSED},
    **{f"dec45-node-{k}": ("node", k, "unrepresentable-node-id") for k in NODE_REFUSED},
}


def shape(name: str) -> StateGraph[SentinelState]:
    """The graph a shape table names."""
    site, kind = (
        EXTRACTABLE_SHAPES[name] if name in EXTRACTABLE_SHAPES else REFUSED_SHAPES[name][:2]
    )
    return at_site(site, kind)


# Imported last: `sentinel_graph` imports this module at its own end to register the shapes
# above in its fixture tables, so either module can be imported first (every name below is
# read when a function runs, never while this module is defined).
# The ledger is read through the module, never bound here, so EX-44's census of the samples'
# ledgers finds it under its own module's name.
import tests.sample_workflows.sentinel_graph as _sentinel_graph
from tests.sample_workflows.sentinel_graph import (
    RecordingDecision,
    RecordingEnds,
    RecordingMapping,
    RecordingName,
    RecordingTuple,
    SentinelExecutedError,
    SentinelState,
    raiser,
)

# Subclasses of `sentinel_graph`'s recorders, defined once their bases are imported.


class ClassRecordingEnds(RecordingEnds):
    """``sentinel_graph.RecordingEnds`` whose ``__class__`` property records too.

    Its own ``copy()`` hands the substrate one of these, so a router's ``ends`` is this class.
    """

    @property  # type: ignore[misc]
    def __class__(self) -> type:
        _record("ClassRecordingEnds.__class__")
        return type(self)

    def copy(self) -> ClassRecordingEnds:
        _record("ClassRecordingEnds.copy")
        return ClassRecordingEnds(dict.items(self))


class ClassRecordingMapping(RecordingMapping):
    """``sentinel_graph.RecordingMapping`` (a ``Mapping``, not a ``dict``) whose ``__class__`` records."""

    @property  # type: ignore[misc]
    def __class__(self) -> type:
        _record("ClassRecordingMapping.__class__")
        return type(self)


class ClassRecordingTuple(RecordingTuple):
    """``sentinel_graph.RecordingTuple`` whose ``__class__`` property records too."""

    __slots__ = ()

    @property  # type: ignore[misc]
    def __class__(self) -> type:
        _record("ClassRecordingTuple.__class__")
        return type(self)


class RecordingStr(str):
    """A ``str`` subclass held as ``destinations=``: no type the sort reads; every method records."""

    __slots__ = ()

    @property  # type: ignore[misc]
    def __class__(self) -> type:
        _record("RecordingStr.__class__")
        return type(self)

    def __iter__(self) -> Iterator[str]:
        _record("RecordingStr.__iter__")
        return str.__iter__(self)

    def __len__(self) -> int:
        _record("RecordingStr.__len__")
        return str.__len__(self)

    def __bool__(self) -> bool:
        _record("RecordingStr.__bool__")
        return str.__len__(self) > 0

    def __hash__(self) -> int:
        _record("RecordingStr.__hash__")
        return str.__hash__(self)

    def __eq__(self, other: object) -> bool:
        _record("RecordingStr.__eq__")
        return str.__eq__(self, other)

    def __ne__(self, other: object) -> bool:
        _record("RecordingStr.__ne__")
        return str.__ne__(self, other)

    def __repr__(self) -> str:
        _record("RecordingStr.__repr__")
        return str.__repr__(self)

    def __str__(self) -> str:
        _record("RecordingStr.__str__")
        return str.__str__(self)

    def __format__(self, format_spec: str) -> str:
        _record("RecordingStr.__format__")
        return str.__format__(self, format_spec)


# ── the recorders' armed controls ─────────────────────────────────────────────────────────────────


def _fire_meta(hook: str) -> Callable[[Any], Any]:
    operations: dict[str, Callable[[Any], Any]] = {
        "__getattribute__": lambda held: type(held).__mro__,
        "__eq__": lambda held: type(held) == int,
        "__hash__": lambda held: hash(type(held)),
        "__repr__": lambda held: repr(type(held)),
        "__str__": lambda held: str(type(held)),
        "__format__": lambda held: format(type(held)),
        "__subclasscheck__": lambda held: issubclass(int, type(held)),
        "__instancecheck__": lambda held: isinstance(3, type(held)),
    }
    return operations[hook]


def _item(held: Any) -> Any:
    if type(held) in (RecordingDeque, LyingDeque, ClassRecordingTuple, RecordingStr):
        return held[0]
    return held["b"]


#: What fires each recording hook once, by hook name.
HOOK_OPERATIONS: dict[str, Callable[[Any], Any]] = {
    "__class__": lambda held: held.__class__,
    "__getattribute__": lambda held: held.append,
    "__iter__": lambda held: [*iter(held)],
    "__len__": len,
    "__bool__": bool,
    "__contains__": lambda held: "b" in held,
    "__getitem__": _item,
    "items": lambda held: held.items(),
    "values": lambda held: held.values(),
    "keys": lambda held: held.keys(),
    "copy": lambda held: held.copy(),
    "__hash__": hash,
    "__eq__": lambda held: held == "zz",
    "__ne__": lambda held: held != "zz",
    "__lt__": lambda held: held < "zz",
    "__gt__": lambda held: held > "zz",
    "__repr__": repr,
    "__str__": str,
    "__format__": format,
}

#: One fresh instance of each recording class this module defines, by class — every class but
#: :class:`RecordingMeta` (its hooks are fired on :class:`PlainHolder` and :class:`RecordingDeque`)
#: and ``_CopyReturns``, which records nothing.
CONTROL_FACTORIES: dict[type, Callable[[], Any]] = {
    PlainHolder: lambda: PlainHolder(("b",)),
    RecordingDeque: lambda: RecordingDeque(["b"]),
    LyingDeque: lambda: LyingDeque(["b"]),
    RecordingDict: lambda: RecordingDict({"b": 1}),
    RecordingOrderedDict: lambda: RecordingOrderedDict({"b": 1}),
    LyingFullDict: lambda: LyingFullDict({"b": 1}),
    LyingEmptyDict: lambda: LyingEmptyDict(),
    ClaimsDeque: lambda: ClaimsDeque(("b",)),
    ClaimsKeysView: lambda: ClaimsKeysView(("b",)),
    RecordingKeysView: lambda: RecordingKeysView({"b": 1}),
    EndKey: lambda: EndKey(END),
    ClassRecordingEnds: lambda: ClassRecordingEnds({"b": 1}),
    ClassRecordingMapping: lambda: ClassRecordingMapping({"b": 1}),
    ClassRecordingTuple: lambda: ClassRecordingTuple(("b",)),
    RecordingStr: lambda: RecordingStr("b"),
}


def recording_hooks(cls: type) -> list[str]:
    """Every function and property ``cls`` defines in its own namespace but ``__init__``."""
    return sorted(
        name
        for name, value in vars(cls).items()
        if name != "__init__"
        and (callable(value) or isinstance(value, property))
        and not isinstance(value, type)
    )


#: One operation per recording hook this module defines, with the entry it must write — generated
#: from :data:`CONTROL_FACTORIES` and :func:`recording_hooks`, so a hook added to a recording class
#: has its control from that commit on.
RECORDER_CONTROLS: tuple[tuple[str, Callable[[], Any], Callable[[Any], Any]], ...] = (
    *(
        (f"{cls.__name__}.{hook}", factory, HOOK_OPERATIONS[hook])
        for cls, factory in CONTROL_FACTORIES.items()
        for hook in recording_hooks(cls)
    ),
    *(
        (f"PlainHolder<meta>.{hook}", lambda: PlainHolder(("b",)), _fire_meta(hook))
        for hook in recording_hooks(RecordingMeta)
    ),
    (
        "RecordingDeque<meta>.__getattribute__:__mro__",
        lambda: RecordingDeque(["b"]),
        _fire_meta("__getattribute__"),
    ),
    (
        "RecordingMapping.keys",
        lambda: MappingProxyType(ClassRecordingMapping({"b": "b"})),
        lambda held: held.keys(),
    ),
    ("recording_generator.body", recording_generator, list),
    ("string-annotation-evaluated", lambda: None, lambda held: evaluation_recorder()),
)


_meta_armed = True
