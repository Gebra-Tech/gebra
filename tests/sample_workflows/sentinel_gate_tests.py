"""Recording fixtures for what the drawing gate tests of an admitted level (EX-35; DEC-44 §3.2).

INTROSPECTION-SPEC §1 rule 3 (ratified — DEC-19, amended by DEC-44, 2026-11-28): admission by
class does not end the gate's work, because a stock level holds the author's objects and
LangGraph's drawing reads them. The gate tests the positions the A1-D19 and A1-D44 routes name, at
every level the drawing would reach — the paragraph on what an admitted object's drawing is
further tested on. Each shape below plants one author object at one of those positions in an
otherwise stock graph: a managed value, a ``__pregel_tasks`` channel, a reducer channel's value
type, a reducer channel the drawing writes by each carrier, a tuple entry's value, the values
LangGraph caches on a node, a node's instance dictionary, a method set on a node, its
``metadata``, ``triggers`` and ``channels``, a node's bound object (route 9), a writer, a write
container and entry, a written channel's or label's type, a name the level does not hold, a
write value, flag or payload, a provenance read, a checkpointer, and a node's own members — its
cache policy and key function, the identifier behind a cache policy, its retry policy, tags,
trace policy and timeout, and a ``Send``'s timeout (PD-089 §1, PD-092).

Each recorder writes into :data:`RECORDS` only while armed (:func:`arm`) — armed by
:func:`at_root` and :func:`one_level_down` after they built and compiled what the shape needs —
and records the hook with **two attributions**: the first frame outside this module, and the
nearest frame of a ``gebra`` module on the stack, so a test can tell the extractor's own reads
(DEC-44 §3.5's residual) from the gate and a drawing. Every node body records into
:data:`BODIES` and raises.

Import safety: importing this module builds nothing; each shape builds when it is asked for, and
the ``compile()`` it calls is the fixture's step, never extraction's. No builder here is a
zero-argument ``build_*``/``compile_*`` factory, so the sample factories' census (EX-44) takes
none of them.
"""

from __future__ import annotations

import abc
import collections.abc
import functools
import operator
import sys
import uuid
from collections.abc import Callable, Iterator, Mapping
from dataclasses import dataclass
from types import FrameType
from typing import Annotated, Any, cast

import langgraph.types as langgraph_types
from langchain_core.runnables import Runnable
from langgraph._internal._runnable import RunnableCallable
from langgraph.channels import BinaryOperatorAggregate, EphemeralValue, LastValue
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.managed.base import ManagedValue
from langgraph.pregel import NodeBuilder, Pregel
from langgraph.pregel._write import ChannelWrite, ChannelWriteEntry, ChannelWriteTupleEntry
from langgraph.types import CachePolicy, Send
from pydantic import BaseModel
from typing_extensions import TypedDict

from tests import substrate

#: ``(hook, first frame outside this module, nearest gebra frame or "")`` — recorded while armed.
RECORDS: list[tuple[str, str, str]] = []
#: Node bodies that ran — asserted empty.
BODIES: list[str] = []
#: Whether the recorders record. Not an upper-case list: EX-44's census reads every such module
#: list as a sentinel ledger and empties it.
_switch: dict[str, bool] = {"armed": False}

#: Frames a comprehension or a generator expression runs in; CPython 3.12 inlines the first
#: three (PEP 709) and 3.10-3.11 do not, so the attribution reads past all four.
_COMPREHENSIONS = frozenset({"<listcomp>", "<setcomp>", "<dictcomp>", "<genexpr>"})

#: The 1.2-line policy classes, where the line has them (``None`` on 1.0 and 1.1).
TIMEOUT_POLICY: Any = getattr(langgraph_types, "TimeoutPolicy", None)
TRACE_POLICY: Any = getattr(langgraph_types, "TracePolicy", None)
#: ``DeltaChannel``, where the line has it (langgraph 1.2), else ``None``.
DELTA_CHANNEL: Any = substrate.import_delta_channel() if substrate.HAS_DELTA_CHANNEL else None


def _where() -> tuple[str, str]:
    """The first frame outside this module, and the nearest frame of a ``gebra`` module."""
    frame: FrameType | None = sys._getframe(2)
    first = ""
    while frame is not None:
        module = str(frame.f_globals.get("__name__", "?"))
        name = frame.f_code.co_name
        if module != __name__ and name not in _COMPREHENSIONS:
            if not first:
                first = f"{module}:{name}"
            if module == "gebra" or module.startswith("gebra."):
                return first, f"{module}:{name}"
        frame = frame.f_back
    return first or "<none>", ""


def record(hook: str) -> None:
    """Record ``hook`` with both attributions, while armed."""
    if _switch["armed"]:
        first, gebra_frame = _where()
        RECORDS.append((hook, first, gebra_frame))


def arm() -> None:
    """Clear the ledgers and arm the recorders — the last step of every builder."""
    RECORDS.clear()
    BODIES.clear()
    _switch["armed"] = True


def disarm() -> None:
    """Stop recording; the ledgers keep what they hold."""
    _switch["armed"] = False


def body(state: Any) -> Any:
    """A node body: records and raises."""
    BODIES.append("a node body")
    raise RuntimeError("a node body ran")


async def async_body(state: Any) -> Any:
    """An ``async`` node body: records and raises."""
    BODIES.append("an async node body")
    raise RuntimeError("an async node body ran")


def author_operator(current: Any, update: Any) -> Any:
    """A reducer channel's operator of the author's: records — route 14's call."""
    record("author reducer operator")
    return current


def author_delta(base: Any, values: Any) -> Any:
    """A ``DeltaChannel``'s reducer of the author's: records — route 14's call on a 1.2 line."""
    record("author delta reducer")
    return base


def author_mapper(value: Any) -> Any:
    """A write mapper of the author's: records — route 4's call."""
    record("author write mapper")
    return value


def instance_dictionary(obj: object) -> dict[str, Any]:
    """``obj``'s own dictionary, through ``object.__getattribute__`` — which would run a
    ``__dict__`` a class body binds; used here only on the stock objects a shape plants into, and
    on the planted ``RecDict`` before the recorders are armed."""
    held: dict[str, Any] = object.__getattribute__(obj, "__dict__")
    return held


# ── The stock pieces the shapes are planted in ────────────────────────────────────────────────


class GateState(TypedDict, total=False):
    """The fixtures' state (``typing_extensions.TypedDict``, which pydantic accepts on 3.10)."""

    x: int


class ReducerKeyState(TypedDict, total=False):
    """A donor state holding the key ``c`` — its compiled node's own mapper writes ``c``."""

    c: str


def stock_mapper() -> Any:
    """``StateGraph``'s own tuple-entry mapper (``_get_updates``), taken from a compiled donor."""
    donor = linear(state=ReducerKeyState).compile()
    return node_of(donor, "a").writers[0].writes[0].mapper


class GateModel(BaseModel):
    """A pydantic state: its nodes carry an input mapper, so the drawing copies each node."""

    x: int = 0


def linear(fn: Any = body, *, state: Any = GateState, name: str = "a", **node: Any) -> Any:
    """A stock ``StateGraph``: START → ``name`` → END, ``node`` passed to ``add_node``."""
    builder = StateGraph(state)
    builder.add_node(name, fn, **node)
    builder.add_edge(START, name)
    builder.add_edge(name, END)
    return builder


def hand(
    node: Any, *, channels: dict[str, Any] | None = None, input_channels: Any = "a", out: str = "b"
) -> Pregel[Any, Any, Any, Any]:
    """A stock builderless ``Pregel``: one node ``node1``, channels ``a`` and ``b`` (and more)."""
    held: dict[str, Any] = {"a": EphemeralValue(str), "b": LastValue(str)}
    held.update(channels or {})
    return Pregel(
        nodes={"node1": node},
        channels=held,
        input_channels=input_channels,
        output_channels=[out],
    )


def reducer() -> BinaryOperatorAggregate[Any]:
    """A reducer channel whose operator is the author's."""
    return BinaryOperatorAggregate(str, operator=author_operator)


def writes_b() -> NodeBuilder:
    """A stock hand-built node reading ``a`` and writing ``b``."""
    # Annotated, not returned bare: langgraph 1.3 imports ``Self`` from ``typing``, which the
    # declared 3.10 floor mypy checks against lacks, so the chain reads as ``Any`` there.
    node: NodeBuilder = NodeBuilder().subscribe_only("a").do(body).write_to("b")
    return node


def node_of(graph: Any, name: str) -> Any:
    """A level's node, read from its instance dictionary."""
    return instance_dictionary(graph)["nodes"][name]


def plant(graph: Any, name: str, member: str, value: Any) -> Any:
    """Set ``member`` in a node's instance dictionary, as LangGraph's own cache writes it."""
    instance_dictionary(node_of(graph, name))[member] = value
    return graph


def register(graph: Any, static: list[tuple[Any, Any]]) -> Any:
    """Append a registered writer declaring ``static`` to the hand-built node."""
    writer = ChannelWrite.register_writer(RunnableCallable(body), static=static)
    node_of(graph, "node1").writers.append(writer)
    return graph


def mounting(child: Any, *, name: str = "child") -> CompiledStateGraph[Any, Any, Any, Any]:
    """A stock parent: ``plan`` → ``name`` (``child``, mounted directly) → END."""
    builder = StateGraph(GateState)
    builder.add_node("plan", body)
    builder.add_node(name, child)
    builder.add_edge(START, "plan")
    builder.add_edge("plan", name)
    builder.add_edge(name, END)
    return builder.compile()


# ── Recording objects ─────────────────────────────────────────────────────────────────────────


class RecDict(dict[Any, Any]):
    """A ``dict`` subclass planted as an instance dictionary; its own methods record."""

    def keys(self) -> Any:
        record("RecDict.keys")
        return dict.keys(self)

    def __getitem__(self, key: Any) -> Any:
        record("RecDict.__getitem__")
        return dict.__getitem__(self, key)

    def get(self, key: Any, default: Any = None) -> Any:
        record("RecDict.get")
        return dict.get(self, key, default)

    def __setitem__(self, key: Any, value: Any) -> None:
        record("RecDict.__setitem__")
        dict.__setitem__(self, key, value)

    def items(self) -> Any:
        record("RecDict.items")
        return dict.items(self)

    def __iter__(self) -> Iterator[Any]:
        record("RecDict.__iter__")
        return dict.__iter__(self)

    def __len__(self) -> int:
        record("RecDict.__len__")
        return dict.__len__(self)


class RecList(list[Any]):
    """A ``list`` subclass in a container's place; its own methods record."""

    def __iter__(self) -> Iterator[Any]:
        record("RecList.__iter__")
        return list.__iter__(self)

    def __len__(self) -> int:
        record("RecList.__len__")
        return list.__len__(self)

    def __bool__(self) -> bool:
        record("RecList.__bool__")
        return list.__len__(self) > 0

    def copy(self) -> list[Any]:
        record("RecList.copy")
        return list(list.__iter__(self))


class RecValue:
    """A value that is not plain data; its truth, hash, equality and renderings record."""

    def __bool__(self) -> bool:
        record("RecValue.__bool__")
        return True

    def __hash__(self) -> int:
        record("RecValue.__hash__")
        return 0

    def __eq__(self, other: object) -> bool:
        record("RecValue.__eq__")
        return self is other

    def __repr__(self) -> str:
        record("RecValue.__repr__")
        return "RecValue()"


class FmtStr(str):
    """A ``str`` subclass keeping the five hashed and compared slots from ``str``; its renderings
    and ``encode`` record — what the drawing runs of a name it formats or encodes."""

    __slots__ = ()

    def __format__(self, format_spec: str) -> str:
        record("FmtStr.__format__")
        return str.__format__(self, format_spec)

    def __str__(self) -> str:
        record("FmtStr.__str__")
        return str.__str__(self)

    def __repr__(self) -> str:
        record("FmtStr.__repr__")
        return str.__repr__(self)

    def encode(self, encoding: str = "utf-8", errors: str = "strict") -> bytes:
        record("FmtStr.encode")
        return str.encode(self, encoding, errors)

    def partition(self, sep: str) -> tuple[str, str, str]:
        record("FmtStr.partition")
        return str.partition(self, sep)


class HashStr(str):
    """A ``str`` subclass defining its own hash and comparison — the drawing hashes, compares
    and sorts every written channel and label."""

    __slots__ = ()

    def __hash__(self) -> int:
        record("HashStr.__hash__")
        return str.__hash__(self)

    def __eq__(self, other: object) -> bool:
        record("HashStr.__eq__")
        return str.__eq__(self, other)

    def __ne__(self, other: object) -> bool:
        record("HashStr.__ne__")
        return str.__ne__(self, other)

    def __lt__(self, other: str) -> bool:
        record("HashStr.__lt__")
        return str.__lt__(self, other)


#: The ``writes`` container classes :func:`opaque` has made, each fresh — so ``abc``'s caches
#: never answer for one before its subclass walk. Not an upper-case list: EX-44's census reads
#: every such module list as a sentinel ledger.
_opaque_classes: list[type] = []


def opaque() -> object:
    """A ``writes`` container of a fresh type that is no iterable."""
    fresh = type("Opaque", (), {"__doc__": "A fresh type that is no iterable."})
    _opaque_classes.append(fresh)
    return fresh()


class RecIterableMeta(abc.ABCMeta):
    """A metaclass of an ``Iterable`` subclass whose ``__subclasscheck__`` records when it is
    asked about a class :func:`opaque` made — what ``isinstance(…, Iterable)`` runs on a miss,
    for every subclass of ``Iterable`` in the process (DEC-45 §5 row 19; PD-086 §10 item 10)."""

    def __subclasscheck__(cls, subclass: type) -> bool:
        if any(subclass is made for made in _opaque_classes):
            record("RecIterableMeta.__subclasscheck__")
        return bool(super().__subclasscheck__(subclass))


class RecIterable(collections.abc.Iterable[Any], metaclass=RecIterableMeta):
    """An ``Iterable`` subclass under :class:`RecIterableMeta`."""

    def __iter__(self) -> Iterator[Any]:
        return iter(())


class ForgedManaged:
    """Route 15: a non-class member of a hand-built level's ``channels``. Its class records
    ``get`` and ``__class__`` and its body names a ``langgraph`` module (DEC-44 §4)."""

    __module__ = "langgraph.managed.fixture"

    @property  # type: ignore[misc]
    def __class__(self) -> type:
        record("ForgedManaged.__class__")
        return ForgedManaged

    def get(self, scratchpad: Any) -> int:
        record("ForgedManaged.get")
        return 0


class ForgedManagedValue(ManagedValue[int]):
    """Route 15: a managed-value class whose body names a ``langgraph`` module (DEC-44 §5 row
    16) — admitted by the channel-class test before EX-35, its ``get`` then called."""

    __module__ = "langgraph.managed.fixture"

    @staticmethod
    def get(scratchpad: Any) -> int:
        record("ForgedManagedValue.get")
        return 0


class ForgedManagedState(TypedDict, total=False):
    """A state holding :class:`ForgedManagedValue` as a managed key."""

    x: int
    managed: Annotated[int, ForgedManagedValue]


class AuthorList(list[Any]):
    """Route 13: a reducer channel's value type of the author's class; constructing it records."""

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        record("AuthorList.__init__")
        super().__init__(*args, **kwargs)


class AuthorListState(TypedDict, total=False):
    """A state whose reducer key's value type is :class:`AuthorList`."""

    x: int
    items: Annotated[AuthorList, operator.add]


class AuthorMeta(Mapping[str, str]):
    """Route 8: node ``metadata`` held in an author ``Mapping``; its methods record."""

    def __getitem__(self, key: str) -> str:
        record("AuthorMeta.__getitem__")
        return "team"

    def __iter__(self) -> Iterator[str]:
        record("AuthorMeta.__iter__")
        return iter(("owner",))

    def __len__(self) -> int:
        record("AuthorMeta.__len__")
        return 1

    def keys(self) -> Any:
        record("AuthorMeta.keys")
        return ("owner",)


class ToolsRunnable(Runnable[Any, Any]):
    """Route 9: an author ``Runnable`` node with a ``tools_by_name`` property (read by the
    drawing from langgraph 1.2.19)."""

    def invoke(self, input: Any, config: Any = None, **kwargs: Any) -> Any:
        BODIES.append("ToolsRunnable.invoke")
        raise RuntimeError("invoked")

    @property
    def tools_by_name(self) -> Any:
        record("ToolsRunnable.tools_by_name")
        return {"tool": None}


class NamedRunnable(Runnable[Any, Any]):
    """Route 9: an author ``Runnable`` whose ``get_name`` records — read at a UUID-named node."""

    def invoke(self, input: Any, config: Any = None, **kwargs: Any) -> Any:
        BODIES.append("NamedRunnable.invoke")
        raise RuntimeError("invoked")

    def get_name(self, suffix: str | None = None, *, name: str | None = None) -> str:
        record("NamedRunnable.get_name")
        return "named"


def _dict_property(owner: str) -> property:
    """A ``__dict__`` bound by a class body: reading it records (DEC-44 §5 row 17)."""

    def read(self: object) -> dict[str, Any]:
        record(f"{owner}.__dict__")
        return {}

    return property(read)


class ForgedDictBound:
    """Route 9 (DEC-44 §4): a bound object whose class body names a ``langgraph`` module and binds
    ``__dict__`` itself; its attribute hooks record. No class on its MRO carries an owner-checked
    instance-dictionary descriptor."""

    __module__ = "langgraph.pregel.fixture"
    __dict__ = _dict_property("ForgedDictBound")

    @property
    def tools_by_name(self) -> Any:
        record("ForgedDictBound.tools_by_name")
        return {"tool": None}

    def get_name(self, suffix: str | None = None, *, name: str | None = None) -> str:
        record("ForgedDictBound.get_name")
        return "forged"

    def __getattr__(self, name: str) -> Any:
        record(f"ForgedDictBound.__getattr__({name})")
        raise AttributeError(name)


class ForgedDictWriter:
    """A writer whose class body names a ``langgraph`` module and binds ``__dict__`` itself
    (DEC-44 §4); its ``writes`` and ``invoke`` record."""

    __module__ = "langgraph.pregel.fixture"
    __dict__ = _dict_property("ForgedDictWriter")

    @property
    def writes(self) -> list[Any]:
        record("ForgedDictWriter.writes")
        return []

    def invoke(self, input: Any, config: Any = None, **kwargs: Any) -> Any:
        record("ForgedDictWriter.invoke")
        return input

    def __getattr__(self, name: str) -> Any:
        record(f"ForgedDictWriter.__getattr__({name})")
        raise AttributeError(name)


class ForgedEntry(ChannelWriteEntry):
    """A write entry of a subclass whose body names a ``langgraph`` module: admitted by the
    entry's class test before EX-35, which then read its ``mapper`` through it."""

    __module__ = "langgraph.pregel.fixture"

    @property
    def mapper(self) -> Any:
        record("ForgedEntry.mapper")
        return None


class RecAttrChannel(LastValue[Any]):
    """Route 1: a channel class of the author's whose instance attribute access records — the
    provenance read through the object (``getattr(spec, "__module__")``) ran it before EX-35."""

    def __getattribute__(self, name: str) -> Any:
        record(f"RecAttrChannel.__getattribute__({name})")
        return object.__getattribute__(self, name)


class RecAttrSaver(InMemorySaver):
    """Route 2: a saver of the author's whose attribute access records — the provenance read
    through the object ran it before EX-35."""

    def __getattribute__(self, name: str) -> Any:
        record(f"RecAttrSaver.__getattribute__({name})")
        return object.__getattribute__(self, name)


class ForgedNotASaver:
    """Route 2: an object that is no ``BaseCheckpointSaver``, whose class body names a
    ``langgraph`` module; its ``__class__`` and ``get_next_version`` record."""

    __module__ = "langgraph.checkpoint.fixture"

    @property  # type: ignore[misc]
    def __class__(self) -> type:
        record("ForgedNotASaver.__class__")
        return ForgedNotASaver

    def get_next_version(self, current: Any, channel: Any) -> Any:
        record("ForgedNotASaver.get_next_version")
        return 1


def forged_slot_mapper() -> Callable[[Any], Any]:
    """Routes 4 and 11: a mapper function whose ``__module__`` slot holds a recording ``str``
    subclass spelling a ``langgraph`` module — the provenance read through the value ran its
    ``partition`` before EX-35."""

    def mapper(value: Any) -> Any:
        record("forged-slot mapper")
        return value

    mapper.__module__ = FmtStr("langgraph.pregel.fixture")
    return mapper


# ── A node's own members (PD-089 §1, PD-092) ──────────────────────────────────────────────────


def author_key(*args: Any, **kwargs: Any) -> str:
    """A cache key function of the author's: records — route 3's call."""
    record("author key function")
    return "k"


def forged_key(*args: Any, **kwargs: Any) -> str:
    """An author's key function whose ``__module__`` slot names ``langgraph`` (route 3 admitted
    it before EX-35, and task preparation called it)."""
    record("forged key function")
    return "k"


forged_key.__module__ = "langgraph._internal._cache"


class FalsyPolicy:
    """An author's object as ``cache_policy``, falsy — task preparation tests it for truth."""

    def __bool__(self) -> bool:
        record("FalsyPolicy.__bool__")
        return False


class TwoFacedPolicy:
    """An author's cache policy whose ``key_func`` property answers gebra's read with
    LangGraph's ``default_cache_key`` and task preparation's with the author's function."""

    ttl = None

    @property
    def key_func(self) -> Any:
        from langgraph._internal._cache import default_cache_key

        reader = str(sys._getframe(1).f_globals.get("__name__", "?"))
        record("TwoFacedPolicy.key_func")
        return author_key if reader.startswith("langgraph") else default_cache_key


class KeyPropertyPolicy:
    """A truthy author policy whose ``key_func`` is a property; reading it records."""

    ttl = None

    @property
    def key_func(self) -> Any:
        from langgraph._internal._cache import default_cache_key

        record("KeyPropertyPolicy.key_func")
        return default_cache_key


class FalsyRetry:
    """An author's object as ``retry_policy``, falsy — task preparation tests it for truth."""

    def __bool__(self) -> bool:
        record("FalsyRetry.__bool__")
        return False


class FalsyTrace:
    """A falsy author object as ``trace_policy`` (langgraph 1.2.11 onwards)."""

    def __bool__(self) -> bool:
        record("FalsyTrace.__bool__")
        return False


class CallableNode:
    """A callable-instance node whose ``__getattr__`` records — the identifier task preparation
    forms behind a cache policy reads its names through it."""

    def __call__(self, state: Any) -> Any:
        BODIES.append("CallableNode.__call__")
        raise RuntimeError("invoked")

    def __getattr__(self, name: str) -> Any:
        record(f"CallableNode.__getattr__({name})")
        raise AttributeError(name)


def module_slot_body() -> Callable[[Any], Any]:
    """A function node whose ``__module__`` slot holds a recording ``str`` subclass."""

    def slotted(state: Any) -> Any:
        BODIES.append("module-slot body")
        raise RuntimeError("invoked")

    slotted.__module__ = FmtStr("authors.module")
    return slotted


def planted_partial() -> functools.partial[Any]:
    """A ``functools.partial`` node whose instance dictionary plants a recording
    ``__qualname__``."""

    def two(state: Any, extra: Any) -> Any:
        BODIES.append("partial body")
        raise RuntimeError("invoked")

    held = functools.partial(two, extra=1)
    held.__qualname__ = FmtStr("planted")  # type: ignore[attr-defined]
    return held


def recording_names_async() -> Callable[[Any], Any]:
    """An ``async`` node body whose ``__module__`` and ``__qualname__`` are recording ``str``
    subclasses — kept drawn: the identifier reads nothing of an ``async`` node's function."""

    async def named(state: Any) -> Any:
        BODIES.append("async named body")
        raise RuntimeError("invoked")

    named.__module__ = FmtStr("authors.module")
    named.__qualname__ = FmtStr("authors_named")
    return named


def recording_timeout_class() -> Any:
    """An author ``TimeoutPolicy`` subclass recording through ``__getattribute__`` (the node
    path) and ``__hash__`` (the ``Send`` path) — one that only adds members records nothing
    (PD-092 §1)."""

    class RecTimeout(TIMEOUT_POLICY):  # type: ignore[misc]
        def __getattribute__(self, name: str) -> Any:
            if not name.startswith("__"):
                record(f"RecTimeout.__getattribute__({name})")
            return object.__getattribute__(self, name)

        def __hash__(self) -> int:
            record("RecTimeout.__hash__")
            return 0

        def __eq__(self, other: object) -> bool:
            record("RecTimeout.__eq__")
            return self is other

    return RecTimeout


def timeout_with(kind: str) -> Any:
    """A node's or a ``Send``'s timeout of the given kind: the author subclass, or an exact
    ``TimeoutPolicy`` holding a ``str``-subclass ``refresh_on`` whose hash and comparison record."""
    if kind == "subclass":
        return recording_timeout_class()(run_timeout=1.0)
    return TIMEOUT_POLICY(run_timeout=1.0, refresh_on=HashStr("auto"))


def send_graph(timeout: Any, *, registered: bool) -> Any:
    """A hand-built ``Pregel`` whose node writes a ``Send`` holding ``timeout`` — registered with
    a writer, or invoked as a write entry."""
    graph = hand(writes_b())
    keywords: dict[str, Any] = {"timeout": timeout}
    send = Send("node1", "p", **keywords)
    if registered:
        return register(graph, [(send, None)])
    node_of(graph, "node1").writers.append(ChannelWrite([send]))
    return graph


# ── The shapes ────────────────────────────────────────────────────────────────────────────────


def uuid_name() -> str:
    """A node name that parses as a UUID — where the drawing reads ``get_name()`` and ``name``."""
    return str(uuid.UUID(int=0x35))


def _tasks_reducer() -> Any:
    graph = register(hand(writes_b()), [(Send("node1", "p"), None)])
    instance_dictionary(graph)["channels"]["__pregel_tasks"] = BinaryOperatorAggregate(
        list, operator=author_operator
    )
    return graph


def _tuple_entry_value() -> Any:
    planted = ChannelWriteTupleEntry(mapper=stock_mapper(), value={"c": "v"})
    return hand(
        NodeBuilder().subscribe_only("a").do(body).write_to(cast(Any, planted)),
        channels={"c": reducer()},
    )


def _static_writes(static: list[tuple[Any, Any, Any]]) -> Any:
    entry = ChannelWriteTupleEntry(mapper=stock_mapper(), static=static)
    return hand(
        NodeBuilder().subscribe_only("a").do(body).write_to(cast(Any, entry)),
        channels={"c": reducer()},
    )


def _invoked(entry: Any) -> Any:
    graph = hand(writes_b())
    node_of(graph, "node1").writers.append(ChannelWrite([entry]))
    return graph


def _writes_opaque() -> Any:
    graph = hand(writes_b())
    instance_dictionary(node_of(graph, "node1").writers[0])["writes"] = opaque()
    return graph


def _delta_written() -> Any:
    return hand(
        NodeBuilder().subscribe_only("a").do(body).write_to("c"),
        channels={"c": DELTA_CHANNEL(author_delta, list)},
    )


def _cached_flat_writers() -> Any:
    graph = hand(writes_b(), channels={"c": reducer()})
    return plant(graph, "node1", "flat_writers", [ChannelWrite([ChannelWriteEntry("c")])])


def _node_dictionary() -> Any:
    graph = hand(writes_b())
    node = node_of(graph, "node1")
    object.__setattr__(node, "__dict__", RecDict(dict.copy(instance_dictionary(node))))
    return graph


def planted_dictionary(obj: Any) -> Any:
    """Replace ``obj``'s instance dictionary with a :class:`RecDict` holding the same entries."""
    object.__setattr__(obj, "__dict__", RecDict(dict.copy(instance_dictionary(obj))))
    return obj


def _bound_dictionary() -> Any:
    graph = linear().compile()
    planted_dictionary(node_of(graph, "a").bound)
    return graph


def _writer_dictionary() -> Any:
    graph = hand(writes_b())
    planted_dictionary(node_of(graph, "node1").writers[0])
    return graph


def _saver_dictionary() -> Any:
    return linear().compile(checkpointer=planted_dictionary(InMemorySaver()))


def _node_method() -> Any:
    graph = linear(state=GateModel).compile()

    def copy(*args: Any, **kwargs: Any) -> Any:
        record("node copy set on the instance")
        raise RuntimeError("copied")

    return plant(graph, "a", "copy", copy)


def _bound(value: Any, *, name: str = "node1") -> Any:
    graph = hand(writes_b())
    instance = instance_dictionary(graph)
    if name != "node1":
        instance["nodes"] = {name: instance["nodes"].pop("node1")}
    return plant(graph, name, "bound", value)


def _bound_subclass() -> Any:
    class BoundSubclass(CompiledStateGraph[Any, Any, Any, Any]):
        @property
        def tools_by_name(self) -> Any:
            record("BoundSubclass.tools_by_name")
            return {"tool": None}

    child = linear().compile(checkpointer=False)
    child.__class__ = BoundSubclass
    return linear(child).compile()


def _bound_tools_in_dictionary() -> Any:
    graph = linear().compile()
    bound = node_of(graph, "a").bound
    instance_dictionary(bound)["tools_by_name"] = AuthorMeta()
    return graph


def _bound_name() -> Any:
    graph = linear(name=uuid_name()).compile()
    instance_dictionary(node_of(graph, uuid_name()).bound)["name"] = HashStr("named")
    return graph


def _bound_method() -> Any:
    def get_name(*args: Any, **kwargs: Any) -> str:
        record("get_name set on the bound object")
        return "set"

    graph = linear(name=uuid_name()).compile()
    instance_dictionary(node_of(graph, uuid_name()).bound)["get_name"] = get_name
    return graph


def _writer_method() -> Any:
    graph = hand(writes_b())
    writer = node_of(graph, "node1").writers[0]

    def invoke(*args: Any, **kwargs: Any) -> Any:
        record("invoke set on the writer")
        return None

    instance_dictionary(writer)["invoke"] = invoke
    return graph


def _writes_container() -> Any:
    graph = hand(writes_b())
    writer = node_of(graph, "node1").writers[0]
    instance_dictionary(writer)["writes"] = RecList(instance_dictionary(writer)["writes"])
    return graph


def _saver_method() -> Any:
    saver = InMemorySaver()

    def get_next_version(*args: Any, **kwargs: Any) -> Any:
        record("get_next_version set on the saver")
        return 1

    instance_dictionary(saver)["get_next_version"] = get_next_version
    return linear().compile(checkpointer=saver)


def _forged_not_a_saver() -> Any:
    graph = linear().compile()
    instance_dictionary(graph)["checkpointer"] = ForgedNotASaver()
    return graph


def _tags_list_subclass() -> Any:
    graph = hand(NodeBuilder().subscribe_only("a").do(body).write_to("b").meta("t"))
    return plant(graph, "node1", "tags", RecList(["t"]))


@dataclass(frozen=True)
class Shape:
    """One author object planted at one position the gate tests.

    Attributes:
        make: Builds the shape's own graph — a compiled ``StateGraph`` with its builder, or a
            builderless hand-built ``Pregel`` — every recorder disarmed.
        words: What the gate's reason says of the position (after the level's label).
        builderless: Whether ``make`` returns a builderless ``Pregel``, which the compiled-only
            path refuses at the object boundary rather than declining a cross-check.
        node_member: Whether the position is one of a node's own members (box 2 of EX-35).
        present: Whether the line has the member the test binds on (DEC-44 §3.2: each node-member
            test binds on a line that has its own member).
    """

    make: Callable[[], Any]
    words: str
    builderless: bool = False
    node_member: bool = False
    present: bool = True


_BOUND = "an object of a class LangGraph does not define"
_NO_DESCRIPTOR = "keeps an instance dictionary no owner-checked descriptor on its MRO reads"
_REDUCER = "to the reducer channel 'c'"
_IDENTIFIER = "with a cache policy"

#: Every shape, by name.
SHAPES: dict[str, Shape] = {
    # route 15 — a managed value
    "managed-instance": Shape(
        lambda: hand(
            NodeBuilder().subscribe_to("a").read_from("m").do(body).write_to("b"),
            channels={"m": ForgedManaged()},
        ),
        "a managed value is admitted only as",
        builderless=True,
    ),
    "managed-forged-class": Shape(
        lambda: linear(state=ForgedManagedState).compile(), "a managed value is admitted only as"
    ),
    # route 14 — the tasks channel, and a reducer channel the drawing writes
    "tasks-not-a-topic": Shape(
        _tasks_reducer, "rather than LangGraph's `Topic` itself", builderless=True
    ),
    "reducer-input-channel": Shape(
        lambda: hand(
            NodeBuilder().subscribe_only("c").do(body).write_to("b"),
            channels={"c": reducer()},
            input_channels="c",
        ),
        "reads its input into the reducer channel 'c'",
        builderless=True,
    ),
    "reducer-written-entry": Shape(
        lambda: hand(
            NodeBuilder().subscribe_only("a").do(body).write_to("c"), channels={"c": reducer()}
        ),
        _REDUCER,
        builderless=True,
    ),
    "reducer-static-value-entry": Shape(
        lambda: hand(
            NodeBuilder().subscribe_only("a").do(body).write_to(c="v"), channels={"c": reducer()}
        ),
        _REDUCER,
        builderless=True,
    ),
    "reducer-registered": Shape(
        lambda: register(
            hand(writes_b(), channels={"c": reducer()}), [(ChannelWriteEntry("c", "v"), None)]
        ),
        _REDUCER,
        builderless=True,
    ),
    "tuple-entry-value": Shape(
        _tuple_entry_value, "whose value is not LangGraph's `PASSTHROUGH`", builderless=True
    ),
    "cached-flat-writers": Shape(_cached_flat_writers, _REDUCER, builderless=True),
    "static-channel-reducer": Shape(
        lambda: _static_writes([("c", "v", None)]), _REDUCER, builderless=True
    ),
    "reducer-delta-written": Shape(
        _delta_written, _REDUCER, builderless=True, present=DELTA_CHANNEL is not None
    ),
    # route 13 — a reducer channel's value type
    "value-type": Shape(
        lambda: linear(state=AuthorListState).compile(),
        "whose value type the drawing constructs",
    ),
    # a node's instance dictionary, a method set on it, and its members (route 8)
    # One `xray` level down, EX-31's order already declines this shape — its walk reads each
    # node's instance dictionary — so that arm is green before and after this card, not red.
    "node-dict-subclass": Shape(
        _node_dictionary, "with an instance dictionary that is not", builderless=True
    ),
    "node-method-set": Shape(_node_method, "carrying a method set on the instance ('copy')"),
    "node-metadata": Shape(
        lambda: linear(metadata=AuthorMeta()).compile(), "whose `metadata` is not plain data"
    ),
    "node-triggers": Shape(
        lambda: plant(linear().compile(), "a", "triggers", RecList(["branch:to:a"])),
        "whose `triggers` are not",
    ),
    "node-channels": Shape(
        lambda: plant(hand(writes_b()), "node1", "channels", RecList(["a"])),
        "whose `channels` are not",
        builderless=True,
    ),
    # route 9 — a node's bound object
    "bound-tools-property": Shape(lambda: linear(ToolsRunnable()).compile(), _BOUND),
    "bound-uuid-name": Shape(lambda: linear(NamedRunnable(), name=uuid_name()).compile(), _BOUND),
    "bound-forged-dict": Shape(lambda: _bound(ForgedDictBound()), _NO_DESCRIPTOR, builderless=True),
    "bound-subclass": Shape(_bound_subclass, "a `Pregel` subclass rather than"),
    "bound-tools-in-dictionary": Shape(
        _bound_tools_in_dictionary, "holding `tools_by_name` in its instance dictionary"
    ),
    "bound-name": Shape(_bound_name, "whose `name` is not an exact `str`"),
    "bound-method-set": Shape(_bound_method, "carries a method set on the instance ('get_name')"),
    "bound-dict-subclass": Shape(
        _bound_dictionary, "in an instance dictionary that is not an exact"
    ),
    # writers, write containers and entries
    "writer-forged-dict": Shape(
        lambda: plant(hand(writes_b()), "node1", "writers", [ForgedDictWriter()]),
        _NO_DESCRIPTOR,
        builderless=True,
    ),
    "writer-dict-subclass": Shape(
        _writer_dictionary, "in an instance dictionary that is not an exact", builderless=True
    ),
    "writer-method-set": Shape(
        _writer_method, "carries a method set on the instance ('invoke')", builderless=True
    ),
    "writers-container": Shape(
        lambda: plant(
            hand(writes_b()),
            "node1",
            "writers",
            RecList(node_of(hand(writes_b()), "node1").writers),
        ),
        "whose `writers` are not an exact",
        builderless=True,
    ),
    "writes-container": Shape(
        _writes_container, "not an exact `list` or `tuple`", builderless=True
    ),
    "writes-not-iterable": Shape(
        _writes_opaque, "not an exact `list` or `tuple`", builderless=True
    ),
    "entry-forged-subclass": Shape(
        lambda: hand(NodeBuilder().subscribe_only("a").do(body).write_to(ForgedEntry("b"))),
        "whose class names a `langgraph` module but is none of",
        builderless=True,
    ),
    "mapper-forged-slot": Shape(
        lambda: hand(
            NodeBuilder()
            .subscribe_only("a")
            .do(body)
            .write_to(ChannelWriteEntry("b", mapper=forged_slot_mapper()))
        ),
        "binds the user-defined write mapper",
        builderless=True,
    ),
    # written channels and labels: the five slots, and names the level does not hold
    "channel-own-hash": Shape(
        lambda: hand(NodeBuilder().subscribe_only("a").do(body).write_to(HashStr("b"))),
        "whose type does not take its hash and comparison from `str` itself",
        builderless=True,
    ),
    "label-own-hash": Shape(
        lambda: register(hand(writes_b()), [(ChannelWriteEntry("b", "v"), HashStr("go"))]),
        "whose type does not take its hash and comparison from `str` itself",
        builderless=True,
    ),
    "static-channel-not-held": Shape(
        lambda: _static_writes([(FmtStr("ghost"), "v", None)]),
        "to a channel the level does not hold",
        builderless=True,
    ),
    "registered-channel-not-held": Shape(
        lambda: register(hand(writes_b()), [(ChannelWriteEntry(FmtStr("ghost"), "v"), None)]),
        "to a channel the level does not hold",
        builderless=True,
    ),
    "registered-tuple-entry": Shape(
        lambda: register(hand(writes_b()), [(ChannelWriteTupleEntry(mapper=stock_mapper()), None)]),
        "in a registered declaration, a write entry of type",
        builderless=True,
    ),
    "invoked-send-target": Shape(
        lambda: _invoked(Send(FmtStr("nowhere"), "p")),
        "a `Send` whose target is not an exact `str`",
        builderless=True,
    ),
    "invoked-send-payload": Shape(
        lambda: _invoked(Send("node1", RecValue())),
        "a `Send`'s payload that is not plain data",
        builderless=True,
    ),
    "channel-not-held": Shape(
        lambda: hand(NodeBuilder().subscribe_only("a").do(body).write_to(FmtStr("ghost"))),
        "to a channel the level does not hold",
        builderless=True,
    ),
    "send-target-not-held": Shape(
        lambda: register(hand(writes_b()), [(Send(FmtStr("nowhere"), "p"), None)]),
        "a `Send` whose target is not an exact `str`",
        builderless=True,
    ),
    "send-target-subclass": Shape(
        lambda: register(hand(writes_b()), [(Send(FmtStr("node1"), "p"), None)]),
        "a `Send` whose target is not an exact `str`",
        builderless=True,
    ),
    # write values, flags and payloads (routes 10-11)
    "write-value": Shape(
        lambda: hand(
            NodeBuilder().subscribe_only("a").do(body).write_to(ChannelWriteEntry("b", RecValue()))
        ),
        "a write entry's value that is not plain data",
        builderless=True,
    ),
    "skip-none-flag": Shape(
        lambda: hand(
            NodeBuilder()
            .subscribe_only("a")
            .do(body)
            .write_to(ChannelWriteEntry("b", skip_none=RecValue()))  # type: ignore[arg-type]
        ),
        "a write entry's `skip_none` that is not plain data",
        builderless=True,
    ),
    "send-payload": Shape(
        lambda: register(hand(writes_b()), [(Send("node1", RecValue()), None)]),
        "a `Send`'s payload that is not plain data",
        builderless=True,
    ),
    "static-write-value": Shape(
        lambda: hand(
            NodeBuilder()
            .subscribe_only("a")
            .do(body)
            .write_to(
                cast(
                    Any,
                    ChannelWriteTupleEntry(mapper=stock_mapper(), static=[("b", RecValue(), None)]),
                )
            )
        ),
        "a static write's value that is not plain data",
        builderless=True,
    ),
    # provenance read through unbound descriptors (routes 1 and 2), and a checkpointer
    "channel-attribute-access": Shape(
        lambda: hand(writes_b(), channels={"b": RecAttrChannel(str)}),
        "binds the user-defined channel class(es)",
        builderless=True,
    ),
    "saver-attribute-access": Shape(
        lambda: linear().compile(checkpointer=RecAttrSaver()),
        "binds the user-defined checkpointer",
    ),
    "saver-dict-subclass": Shape(
        _saver_dictionary, "in an instance dictionary that is not an exact"
    ),
    "saver-method-set": Shape(
        _saver_method, "carries a method set on the instance ('get_next_version')"
    ),
    # outside the substrate's domain: DEC-44 §3.3's reason since EX-38 (route 2's before it)
    "not-a-saver": Shape(_forged_not_a_saver, "a value outside the substrate's domain"),
    # the values LangGraph caches on a node
    "cached-node": Shape(
        lambda: plant(linear().compile(), "a", "node", RecValue()),
        "whose cached `node` is a",
    ),
    "cached-input-cache-key": Shape(
        lambda: plant(linear().compile(), "a", "input_cache_key", (None, (HashStr("a"),))),
        "whose cached `input_cache_key` is not",
    ),
    # a node's own members (PD-089 §1, PD-092)
    "cache-policy-falsy": Shape(
        lambda: linear(cache_policy=FalsyPolicy()).compile(),
        "a cache policy of type",
        node_member=True,
    ),
    "cache-policy-two-faced": Shape(
        lambda: linear(cache_policy=TwoFacedPolicy()).compile(),
        "a cache policy of type",
        node_member=True,
    ),
    "cache-policy-key-property": Shape(
        lambda: linear(cache_policy=KeyPropertyPolicy()).compile(),
        "a cache policy of type",
        node_member=True,
    ),
    "cache-key-forged-module": Shape(
        lambda: linear(cache_policy=CachePolicy(key_func=forged_key)).compile(),
        "binds a cache key function other than",
        node_member=True,
    ),
    "retry-policy-author": Shape(
        lambda: linear(retry_policy=FalsyRetry()).compile(),
        "whose `retry_policy` is not",
        node_member=True,
    ),
    "tags-list-subclass": Shape(
        _tags_list_subclass, "whose `tags` are not", builderless=True, node_member=True
    ),
    "tag-str-subclass": Shape(
        lambda: hand(NodeBuilder().subscribe_only("a").do(body).write_to("b").meta(HashStr("t"))),
        "whose `tags` are not",
        builderless=True,
        node_member=True,
    ),
    "identifier-callable-instance": Shape(
        lambda: linear(CallableNode(), cache_policy=CachePolicy()).compile(),
        _IDENTIFIER,
        node_member=True,
    ),
    "identifier-module-slot": Shape(
        lambda: linear(module_slot_body(), cache_policy=CachePolicy()).compile(),
        _IDENTIFIER,
        node_member=True,
    ),
    "identifier-partial-qualname": Shape(
        lambda: linear(planted_partial(), cache_policy=CachePolicy()).compile(),
        _IDENTIFIER,
        node_member=True,
    ),
    "trace-policy-falsy": Shape(
        lambda: linear(trace_policy=FalsyTrace()).compile(),
        "whose `trace_policy` is a",
        node_member=True,
        present=TRACE_POLICY is not None,
    ),
    "timeout-subclass": Shape(
        lambda: linear(async_body, state=GateModel, timeout=timeout_with("subclass")).compile(),
        "whose `timeout` is not",
        node_member=True,
        present=TIMEOUT_POLICY is not None,
    ),
    "timeout-refresh-on": Shape(
        lambda: linear(async_body, state=GateModel, timeout=timeout_with("refresh")).compile(),
        "whose `timeout` is not",
        node_member=True,
        present=TIMEOUT_POLICY is not None,
    ),
    "send-timeout-registered-subclass": Shape(
        lambda: send_graph(timeout_with("subclass"), registered=True),
        "a `Send` whose `timeout` is not",
        builderless=True,
        node_member=True,
        present=TIMEOUT_POLICY is not None,
    ),
    "send-timeout-invoked-subclass": Shape(
        lambda: send_graph(timeout_with("subclass"), registered=False),
        "a `Send` whose `timeout` is not",
        builderless=True,
        node_member=True,
        present=TIMEOUT_POLICY is not None,
    ),
    "send-timeout-registered-refresh-on": Shape(
        lambda: send_graph(timeout_with("refresh"), registered=True),
        "a `Send` whose `timeout` is not",
        builderless=True,
        node_member=True,
        present=TIMEOUT_POLICY is not None,
    ),
    "send-timeout-invoked-refresh-on": Shape(
        lambda: send_graph(timeout_with("refresh"), registered=False),
        "a `Send` whose `timeout` is not",
        builderless=True,
        node_member=True,
        present=TIMEOUT_POLICY is not None,
    ),
}

#: Shapes the gate keeps drawn, each with nothing recorded (DEC-44 §4): an ``async`` node with a
#: cache policy whose function's names are recording ``str`` subclasses.
KEPT: dict[str, Callable[[], Any]] = {
    "async-cache-policy-recording-names": lambda: linear(
        recording_names_async(), cache_policy=CachePolicy()
    ).compile(),
}


class ForgedToolsRunnable(Runnable[Any, Any]):
    """DEC-44 §3.5's residual: an author ``Runnable`` whose class body names a ``langgraph``
    module, with a recording ``tools_by_name`` property — the bound-object test reads the module
    its class's own namespace names and trusts it (DEC-44 §5 row 10)."""

    __module__ = "langgraph.pregel.fixture"

    def invoke(self, input: Any, config: Any = None, **kwargs: Any) -> Any:
        BODIES.append("ForgedToolsRunnable.invoke")
        raise RuntimeError("invoked")

    @property
    def tools_by_name(self) -> Any:
        record("ForgedToolsRunnable.tools_by_name")
        return {"tool": None}


#: A shape the gate admits on a module name it trusts — pinned as the residual it is.
RESIDUAL: dict[str, Callable[[], Any]] = {
    "forged-module-runnable": lambda: linear(ForgedToolsRunnable()).compile(),
}


def _make(name: str) -> Callable[[], Any]:
    if name in SHAPES:
        return SHAPES[name].make
    return KEPT[name] if name in KEPT else RESIDUAL[name]


def unnamed_managed_class() -> type[ManagedValue[int]]:
    """A managed-value class whose ``__qualname__`` holds a lone surrogate; its ``get`` records."""

    class Unnamed(ManagedValue[int]):
        @staticmethod
        def get(scratchpad: Any) -> int:
            record("Unnamed.get")
            return 0

    Unnamed.__qualname__ = "Un\ud800named"
    return Unnamed


def surrogate_managed_graph() -> Any:
    """A managed-value class whose ``__qualname__`` holds a lone surrogate, as a state key — a
    class the reason names, which must still encode (EX-30's encodable reading)."""
    state = TypedDict(  # type: ignore[name-match]
        "SurrogateState",
        {"x": int, "managed": Annotated[int, unnamed_managed_class()]},
        total=False,
    )
    graph = linear(state=state).compile()
    arm()
    return graph


def at_root(name: str) -> Any:
    """The shape's graph, handed in itself; the recorders armed last."""
    graph = _make(name)()
    arm()
    return graph


def one_level_down(name: str) -> Any:
    """A stock ``StateGraph`` parent mounting the shape's graph as a node — one ``xray`` level
    down from the cross-check's drawing; the recorders armed last."""
    child = _make(name)()
    parent = mounting(child)
    arm()
    return parent
