"""Recording fixtures for the drawing gate's key and the order (EX-31; DEC-44 §3.1).

INTROSPECTION-SPEC §1 rule 3 requires a hazard gate "admitting only stock-substrate objects at
every recursion level", a declined cross-check "rather than draw a foreign object", and a refusal
at the object boundary where the drawing is the only surface; DEC-44 §3.1 defines both terms
(ratified 2026-11-28). A **stock-substrate object** is one (i) whose type, by the built-in
one-argument ``type``, is ``Pregel`` or ``CompiledStateGraph`` itself, and (ii) whose instance
dictionary is an exact ``dict`` holding no method set on the instance and the members the gate and
the drawing read in the shapes LangGraph writes. Every other object is **foreign**, and the
**order** keys every level a getter or a drawing would reach before either is called.

The fixtures here are the objects ``tests/extraction/test_gate_key.py`` hands that key: user
subclasses (one that defines the three members EX-31's card measured, one that defines nothing,
one whose body writes a ``langgraph`` module name, one whose metaclass records its hooks, one that
records its truth hooks, one whose class body binds ``__dict__``), an object whose ``__class__``
lies, stock objects carrying a method set on the instance, a ``dict``-subclass instance dictionary
or a member in another shape, a cyclic mount, and the discovery tripwire's foreign child beside a
body-reached stock child. Each recorder writes into :data:`RECORDS` only while armed
(:func:`arm`) — armed by each builder after it built, compiled and mounted what it needs — and records
the hook with **two attributions**: the first frame outside this module, and the nearest frame
of a ``gebra`` module on the stack, so a test can tell the extractor's own reads (DEC-44 §3.5's
residual) from the key's test, the order's walk and a drawing. Every node body records into
:data:`BODIES` and raises.

Import safety: importing this module builds nothing; each builder builds when it is called, and
the ``compile()`` and ``with_config()`` it calls is the fixture's step, never extraction's.
"""

from __future__ import annotations

import sys
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from types import FrameType
from typing import Any

from langgraph.channels import LastValue
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.pregel import NodeBuilder, Pregel
from langgraph.pregel._read import PregelNode
from typing_extensions import TypedDict

#: ``(hook, first frame outside this module, nearest gebra frame or "")`` — recorded while armed.
RECORDS: list[tuple[str, str, str]] = []
#: Node bodies that ran — asserted empty.
BODIES: list[str] = []
#: Whether the recorders record. Each builder arms them after its own construction steps. Not
#: an upper-case list: EX-44's census reads every such module list as a sentinel ledger and
#: empties it.
_switch: dict[str, bool] = {"armed": False}

#: Frames a comprehension or a generator expression runs in; CPython 3.12 inlines the first
#: three (PEP 709) and 3.10-3.11 do not, so the attribution reads past all four.
_COMPREHENSIONS = frozenset({"<listcomp>", "<setcomp>", "<dictcomp>", "<genexpr>"})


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


class KeyState(TypedDict, total=False):
    """The fixtures' state (``typing_extensions.TypedDict``, which pydantic accepts on 3.10)."""

    x: int


def two_node() -> StateGraph[KeyState]:
    """``plan`` → ``act``, each an armed body."""
    builder = StateGraph(KeyState)
    builder.add_node("plan", body)
    builder.add_node("act", body)
    builder.add_edge(START, "plan")
    builder.add_edge("plan", "act")
    builder.add_edge("act", END)
    return builder


def stock_compiled() -> CompiledStateGraph[Any, Any, Any, Any]:
    """A stock compiled two-node graph — the stock twin of the compiled fixtures."""
    return two_node().compile()


def hand_built() -> Pregel[Any, Any, Any, Any]:
    """A stock builderless ``Pregel`` — the stock twin of the builderless fixtures."""
    node = NodeBuilder().subscribe_only("question").do(body).write_to("answer")
    return Pregel(
        nodes={"step": node},
        channels={"question": LastValue(str), "answer": LastValue(str)},
        input_channels="question",
        output_channels="answer",
    )


def mounting(child: object, *, name: str = "child") -> CompiledStateGraph[Any, Any, Any, Any]:
    """A stock parent: ``plan`` → ``name`` (``child``, mounted directly) → END."""
    builder = StateGraph(KeyState)
    builder.add_node("plan", body)
    builder.add_node(name, child)  # type: ignore[call-overload]
    builder.add_edge(START, "plan")
    builder.add_edge("plan", name)
    builder.add_edge(name, END)
    return builder.compile()


# ── Recording classes ─────────────────────────────────────────────────────────────────────


def _instance_dictionary(obj: object) -> dict[str, Any]:
    """``obj``'s own dictionary through ``Pregel``'s owner-checked descriptor — no hook runs."""
    for klass in type.__dict__["__mro__"].__get__(Pregel):
        entry = type.__dict__["__dict__"].__get__(klass).get("__dict__")
        if entry is not None and type(entry).__name__ == "getset_descriptor":
            held: dict[str, Any] = entry.__get__(obj)
            return held
    raise TypeError("no instance dictionary")  # pragma: no cover


def _config_property() -> property:
    """A ``config`` that records each read and answers from the instance dictionary."""

    def get(self: object) -> Any:
        record("config")
        return _instance_dictionary(self).get("config")

    def put(self: object, value: Any) -> None:
        _instance_dictionary(self)["config"] = value

    return property(get, put)


class MeasuredCompiled(CompiledStateGraph[Any, Any, Any, Any]):
    """The three members EX-31's card measured (PD-076 item 1): its own ``get_graph`` and
    ``get_subgraphs``, which record and then answer as LangGraph's do, and a ``config`` property."""

    config = _config_property()

    def get_graph(self, *args: Any, **kwargs: Any) -> Any:
        record("MeasuredCompiled.get_graph")
        return CompiledStateGraph.get_graph(self, *args, **kwargs)

    def get_subgraphs(self, *args: Any, **kwargs: Any) -> Any:
        record("MeasuredCompiled.get_subgraphs")
        return CompiledStateGraph.get_subgraphs(self, *args, **kwargs)


class MeasuredPregel(Pregel[Any, Any, Any, Any]):
    """:class:`MeasuredCompiled`'s builderless twin."""

    config = _config_property()

    def get_graph(self, *args: Any, **kwargs: Any) -> Any:
        record("MeasuredPregel.get_graph")
        return Pregel.get_graph(self, *args, **kwargs)

    def get_subgraphs(self, *args: Any, **kwargs: Any) -> Any:
        record("MeasuredPregel.get_subgraphs")
        return Pregel.get_subgraphs(self, *args, **kwargs)


class BareCompiled(CompiledStateGraph[Any, Any, Any, Any]):
    """A subclass whose body defines nothing."""


class BarePregel(Pregel[Any, Any, Any, Any]):
    """A builderless subclass whose body defines nothing."""


class ForgedCompiled(CompiledStateGraph[Any, Any, Any, Any]):
    """A subclass whose body writes a ``langgraph`` module name — the forge a module-name key
    trusts (DEC-44 §5 row 10); its own getters record."""

    __module__ = "langgraph.graph.state"

    def get_graph(self, *args: Any, **kwargs: Any) -> Any:
        record("ForgedCompiled.get_graph")
        return CompiledStateGraph.get_graph(self, *args, **kwargs)

    def get_subgraphs(self, *args: Any, **kwargs: Any) -> Any:
        record("ForgedCompiled.get_subgraphs")
        return CompiledStateGraph.get_subgraphs(self, *args, **kwargs)


class HookMeta(type(CompiledStateGraph)):  # type: ignore[misc]
    """A metaclass recording its hooks — equality, hashing, the two checks and attribute access."""

    def __eq__(cls, other: object) -> bool:
        record("HookMeta.__eq__")
        return type.__eq__(cls, other)

    def __hash__(cls) -> int:
        record("HookMeta.__hash__")
        return type.__hash__(cls)

    def __instancecheck__(cls, instance: object) -> bool:
        record("HookMeta.__instancecheck__")
        return bool(super().__instancecheck__(instance))

    def __subclasscheck__(cls, subclass: type) -> bool:
        record("HookMeta.__subclasscheck__")
        return bool(super().__subclasscheck__(subclass))

    def __getattribute__(cls, name: str) -> Any:
        record(f"HookMeta.__getattribute__({name})")
        return super().__getattribute__(name)


class HookedCompiled(CompiledStateGraph[Any, Any, Any, Any], metaclass=HookMeta):
    """A subclass under :class:`HookMeta`; its own getters record too."""

    def get_graph(self, *args: Any, **kwargs: Any) -> Any:
        record("HookedCompiled.get_graph")
        return CompiledStateGraph.get_graph(self, *args, **kwargs)

    def get_subgraphs(self, *args: Any, **kwargs: Any) -> Any:
        record("HookedCompiled.get_subgraphs")
        return CompiledStateGraph.get_subgraphs(self, *args, **kwargs)


class TruthCompiled(CompiledStateGraph[Any, Any, Any, Any]):
    """A foreign child recording its truth hooks — what ``get_subgraphs()`` asks of a child."""

    def __bool__(self) -> bool:
        record("TruthCompiled.__bool__")
        return True

    def __len__(self) -> int:
        record("TruthCompiled.__len__")
        return 1


class DictBoundCompiled(CompiledStateGraph[Any, Any, Any, Any]):
    """A class body binding ``__dict__`` itself, as a recording property over the real one — the
    MRO-first lookup runs it (DEC-44 §5 row 17); the owner-checked descriptor passes it over."""

    @property
    def __dict__(self) -> dict[str, Any]:  # type: ignore[override]
        record("DictBoundCompiled.__dict__")
        return _instance_dictionary(self)

    def get_graph(self, *args: Any, **kwargs: Any) -> Any:
        record("DictBoundCompiled.get_graph")
        return CompiledStateGraph.get_graph(self, *args, **kwargs)


class ClassLiar:
    """No ``Pregel`` at all, whose ``__class__`` claims ``CompiledStateGraph`` — so an
    ``isinstance`` reads it as one — holding a stock graph's builder and members, with getters of
    its own that record and then answer as the stock graph's do."""

    def __init__(self, stock: CompiledStateGraph[Any, Any, Any, Any], *, builder: bool) -> None:
        self._stock = stock
        for name, value in _instance_dictionary(stock).items():
            if name != "builder" or builder:
                self.__dict__[name] = value

    @property  # type: ignore[misc]
    def __class__(self) -> type:
        record("ClassLiar.__class__")
        return CompiledStateGraph

    def get_graph(self, *args: Any, **kwargs: Any) -> Any:
        record("ClassLiar.get_graph")
        return self._stock.get_graph(*args, **kwargs)

    def get_subgraphs(self, *args: Any, **kwargs: Any) -> Any:
        record("ClassLiar.get_subgraphs")
        return self._stock.get_subgraphs(*args, **kwargs)


def _recording_function(hook: str) -> Callable[..., Any]:
    """A function to set on a stock instance: records, then answers nothing."""

    def method(*args: Any, **kwargs: Any) -> Any:
        record(hook)
        return None

    return method


class RecDict(dict[Any, Any]):
    """A ``dict`` subclass recording every read and write it overrides, answering as a ``dict``."""

    def __getitem__(self, key: Any) -> Any:
        record("RecDict.__getitem__")
        return dict.__getitem__(self, key)

    def get(self, key: Any, default: Any = None) -> Any:
        record("RecDict.get")
        return dict.get(self, key, default)

    def __contains__(self, key: object) -> bool:
        record("RecDict.__contains__")
        return dict.__contains__(self, key)

    def __iter__(self) -> Iterator[Any]:
        record("RecDict.__iter__")
        return dict.__iter__(self)

    def __len__(self) -> int:
        record("RecDict.__len__")
        return dict.__len__(self)

    def keys(self) -> Any:
        record("RecDict.keys")
        return dict.keys(self)

    def items(self) -> Any:
        record("RecDict.items")
        return dict.items(self)

    def values(self) -> Any:
        record("RecDict.values")
        return dict.values(self)

    def __setitem__(self, key: Any, value: Any) -> None:
        record("RecDict.__setitem__")
        dict.__setitem__(self, key, value)

    def copy(self) -> dict[Any, Any]:
        record("RecDict.copy")
        return dict(dict.items(self))


class RecList(list[Any]):
    """A ``list`` subclass recording its iteration, length, indexing and containment."""

    def __iter__(self) -> Iterator[Any]:
        record("RecList.__iter__")
        return list.__iter__(self)

    def __len__(self) -> int:
        record("RecList.__len__")
        return list.__len__(self)

    def __getitem__(self, index: Any) -> Any:
        record("RecList.__getitem__")
        return list.__getitem__(self, index)

    def __contains__(self, value: object) -> bool:
        record("RecList.__contains__")
        return list.__contains__(self, value)


class RecStr(str):
    """A ``str`` subclass recording its hash, comparisons and renderings, answering as a ``str``."""

    def __hash__(self) -> int:
        record("RecStr.__hash__")
        return str.__hash__(self)

    def __eq__(self, other: object) -> bool:
        record("RecStr.__eq__")
        return str.__eq__(self, other)

    def __ne__(self, other: object) -> bool:
        record("RecStr.__ne__")
        return str.__ne__(self, other)

    def __lt__(self, other: str) -> bool:
        record("RecStr.__lt__")
        return str.__lt__(self, other)

    def __format__(self, spec: str) -> str:
        record("RecStr.__format__")
        return str.__format__(self, spec)

    def __str__(self) -> str:
        record("RecStr.__str__")
        return str.__str__(self)

    def __repr__(self) -> str:
        record("RecStr.__repr__")
        return str.__repr__(self)


class RecValue:
    """An object held as ``config`` content: records its hooks and every attribute read."""

    def __getattribute__(self, name: str) -> Any:
        record(f"RecValue.__getattribute__({name})")
        return object.__getattribute__(self, name)

    def __eq__(self, other: object) -> bool:
        record("RecValue.__eq__")
        return self is other

    def __hash__(self) -> int:
        record("RecValue.__hash__")
        return id(self)

    def __bool__(self) -> bool:
        record("RecValue.__bool__")
        return True

    def __repr__(self) -> str:
        record("RecValue.__repr__")
        return "RecValue()"


class RecNode(PregelNode):
    """A ``PregelNode`` subclass recording the members the drawing reads of a node."""

    def __getattribute__(self, name: str) -> Any:
        if not name.startswith("__"):
            record(f"RecNode.__getattribute__({name})")
        return super().__getattribute__(name)

    def copy(self, update: dict[str, Any]) -> PregelNode:
        record("RecNode.copy")
        return PregelNode.copy(self, update)


# ── Box 1: the three measured members ─────────────────────────────────────────────────────


@dataclass(frozen=True)
class Measured:
    """Box 1's three objects, each built before :func:`arm`."""

    compiled: CompiledStateGraph[Any, Any, Any, Any]
    twin: CompiledStateGraph[Any, Any, Any, Any]
    pregel: Pregel[Any, Any, Any, Any]
    parent: CompiledStateGraph[Any, Any, Any, Any]


def build_measured() -> Measured:
    """The recording subclass with a builder, its stock twin, its builderless twin, and a stock
    parent mounting another of it — classes swapped after compiling, then armed."""
    compiled = stock_compiled()
    compiled.__class__ = MeasuredCompiled
    pregel = hand_built()
    pregel.__class__ = MeasuredPregel
    child = stock_compiled()
    parent = mounting(child)
    child.__class__ = MeasuredCompiled
    built = Measured(compiled=compiled, twin=stock_compiled(), pregel=pregel, parent=parent)
    arm()
    return built


# ── Box 5: foreign objects at the root and on a mounted child ─────────────────────────────


def _swap(cls: type) -> Callable[[Any], None]:
    def apply(graph: Any) -> None:
        graph.__class__ = cls

    return apply


def _set_on_instance(name: str) -> Callable[[Any], None]:
    def apply(graph: Any) -> None:
        setattr(graph, name, _recording_function(f"instance.{name}"))

    return apply


def _planted_dictionary(graph: Any) -> None:
    object.__setattr__(graph, "__dict__", RecDict(_instance_dictionary(graph)))


def _config_content(graph: Any) -> None:
    # At a top-level key, which LangGraph's merge of `config` tests for truth while it draws.
    held = _instance_dictionary(graph)
    held["config"] = {"thread": RecValue(), "recursion_limit": 25}


def _node_type(graph: Any) -> None:
    _instance_dictionary(graph)["nodes"]["plan"].__class__ = RecNode


def _node_name(graph: Any) -> None:
    held = _instance_dictionary(graph)
    held["nodes"] = {(RecStr(k) if k == "plan" else k): v for k, v in held["nodes"].items()}


def _channel_name(graph: Any) -> None:
    held = _instance_dictionary(graph)
    held["channels"] = {(RecStr(k) if k == "x" else k): v for k, v in held["channels"].items()}


def _interrupt_list(graph: Any) -> None:
    _instance_dictionary(graph)["interrupt_before_nodes"] = RecList(["plan"])


def _input_channels(graph: Any) -> None:
    held = _instance_dictionary(graph)
    held["input_channels"] = RecStr(held["input_channels"])


def _trigger_to_nodes(graph: Any) -> None:
    held = _instance_dictionary(graph)
    held["trigger_to_nodes"] = RecDict(held["trigger_to_nodes"])


@dataclass(frozen=True)
class Shape:
    """One foreign shape: how it is made from a stock compiled graph, and the clause declining it.

    Attributes:
        apply: Turns a stock compiled two-node graph into the shape, in place.
        clause: The clause of DEC-44 §3.1 that declines it.
        words: Words the decline's reason carries.
    """

    apply: Callable[[Any], None]
    clause: str
    words: str


_SUBCLASS = "a subclass rather than `Pregel` or `CompiledStateGraph` itself"

#: Box 5's shapes, each made at the root and on a mounted child.
SHAPES: dict[str, Shape] = {
    "subclass-defining-nothing": Shape(_swap(BareCompiled), "(i)", _SUBCLASS),
    "subclass-writing-a-langgraph-module": Shape(_swap(ForgedCompiled), "(i)", _SUBCLASS),
    "subclass-with-recording-metaclass-hooks": Shape(_swap(HookedCompiled), "(i)", _SUBCLASS),
    "class-body-binding-dict": Shape(_swap(DictBoundCompiled), "(i)", _SUBCLASS),
    "three-measured-members": Shape(_swap(MeasuredCompiled), "(i)", _SUBCLASS),
    "method-set-on-the-level": Shape(
        _set_on_instance("get_graph"), "(ii)", "carries a method set on the instance (`get_graph`)"
    ),
    "getter-set-on-the-level": Shape(
        _set_on_instance("get_subgraphs"),
        "(ii)",
        "carries a method set on the instance (`get_subgraphs`)",
    ),
    "dict-subclass-instance-dictionary": Shape(
        _planted_dictionary, "(ii)", "an instance dictionary that is not an exact `dict`"
    ),
    "config-content-not-plain": Shape(
        _config_content, "(ii)", "holds `config` content that is not plain data"
    ),
    "node-not-a-pregelnode": Shape(
        _node_type, "(ii)", "which is not LangGraph's `PregelNode` itself"
    ),
    "str-subclass-node-name": Shape(
        _node_name, "(ii)", "holds `nodes` that are not an exact `dict` keyed by exact `str`s"
    ),
    "str-subclass-channel-name": Shape(
        _channel_name, "(ii)", "holds `channels` that are not an exact `dict` keyed by exact `str`s"
    ),
    "interrupt-list-subclass": Shape(
        _interrupt_list, "(ii)", "holds `interrupt_before_nodes` content that is not plain data"
    ),
    "input-channels-not-plain": Shape(
        _input_channels, "(ii)", "holds `input_channels` content that is not plain data"
    ),
    "trigger-to-nodes-not-plain": Shape(
        _trigger_to_nodes, "(ii)", "holds `trigger_to_nodes` content that is not plain data"
    ),
}


def build_at_root(shape: str) -> CompiledStateGraph[Any, Any, Any, Any]:
    """A stock compiled two-node graph made into ``shape``, then armed."""
    graph = stock_compiled()
    SHAPES[shape].apply(graph)
    arm()
    return graph


def build_on_a_child(shape: str) -> CompiledStateGraph[Any, Any, Any, Any]:
    """A stock parent mounting a stock child at ``child``, the child made into ``shape`` after the
    parent compiled, then armed."""
    child = stock_compiled()
    parent = mounting(child)
    SHAPES[shape].apply(child)
    arm()
    return parent


def build_truth_child(*, depth: int) -> CompiledStateGraph[Any, Any, Any, Any]:
    """A :class:`TruthCompiled` child at depth one (``child``) or two (``child`` → ``grand``)."""
    if depth == 1:
        child = stock_compiled()
        parent = mounting(child)
        child.__class__ = TruthCompiled
    else:
        grand = stock_compiled()
        middle = mounting(grand, name="grand")
        parent = mounting(middle)
        grand.__class__ = TruthCompiled
    arm()
    return parent


def build_with_config_copy(*, mounted: bool) -> CompiledStateGraph[Any, Any, Any, Any]:
    """A stock ``with_config()`` copy holding a :class:`RecValue` at a top-level key, which a
    stock ``with_config()`` stores in ``config`` as passed — handed in itself, or mounted under a
    stock parent at ``child`` — then armed."""
    copy = stock_compiled().with_config(thread=RecValue())
    workflow = mounting(copy) if mounted else copy
    arm()
    return workflow


def build_depth_two() -> tuple[Any, Any, Any]:
    """A stock root → a stock child → a stock grandchild, unarmed (the keying census's shape)."""
    grand = stock_compiled()
    middle = mounting(grand, name="grand")
    root = mounting(middle)
    return root, middle, grand


def build_class_liar(*, builder: bool) -> ClassLiar:
    """A :class:`ClassLiar` over a stock compiled graph, with its builder or without, armed."""
    liar = ClassLiar(stock_compiled(), builder=builder)
    arm()
    return liar


def build_cyclic(*, cyclic: bool = True) -> CompiledStateGraph[Any, Any, Any, Any]:
    """A stock compiled graph whose ``plan`` node's ``subgraphs`` holds the graph itself — a cycle
    LangGraph's ``get_subgraphs(recurse=True)`` does not end on — or, with ``cyclic`` off, the
    same graph untouched (its acyclic twin). Unarmed: the test arms its own class-level
    recorders."""
    graph = stock_compiled()
    if cyclic:
        _instance_dictionary(graph)["nodes"]["plan"].subgraphs = [graph]
    return graph


# ── The discovery's tripwire ─────────────────────────────────────────────────────────────


class ForeignMeta(type(CompiledStateGraph)):  # type: ignore[misc]
    """The discovery tripwire child's metaclass: its hooks record."""

    def __eq__(cls, other: object) -> bool:
        record("ForeignMeta.__eq__")
        return type.__eq__(cls, other)

    def __hash__(cls) -> int:
        record("ForeignMeta.__hash__")
        return type.__hash__(cls)

    def __instancecheck__(cls, instance: object) -> bool:
        record("ForeignMeta.__instancecheck__")
        return bool(super().__instancecheck__(instance))

    def __subclasscheck__(cls, subclass: type) -> bool:
        record("ForeignMeta.__subclasscheck__")
        return bool(super().__subclasscheck__(subclass))

    def __getattribute__(cls, name: str) -> Any:
        record(f"ForeignMeta.__getattribute__({name})")
        return super().__getattribute__(name)


class ForeignChild(CompiledStateGraph[Any, Any, Any, Any], metaclass=ForeignMeta):
    """The discovery's tripwire (DEC-44 §4's EX-31 bullet): a foreign child recording
    ``__bool__``, ``__len__``, ``__eq__``, ``__hash__``, ``__getattribute__``, both getters and its
    metaclass's hooks."""

    def __bool__(self) -> bool:
        record("ForeignChild.__bool__")
        return True

    def __len__(self) -> int:
        record("ForeignChild.__len__")
        return 1

    def __eq__(self, other: object) -> bool:
        record("ForeignChild.__eq__")
        return self is other

    def __hash__(self) -> int:
        record("ForeignChild.__hash__")
        return id(self)

    def __getattribute__(self, name: str) -> Any:
        record(f"ForeignChild.__getattribute__({name})")
        return super().__getattribute__(name)

    def get_graph(self, *args: Any, **kwargs: Any) -> Any:
        record("ForeignChild.get_graph")
        return CompiledStateGraph.get_graph(self, *args, **kwargs)

    def get_subgraphs(self, *args: Any, **kwargs: Any) -> Any:
        record("ForeignChild.get_subgraphs")
        return CompiledStateGraph.get_subgraphs(self, *args, **kwargs)


def build_discovery_tripwire() -> CompiledStateGraph[Any, Any, Any, Any]:
    """DEC-44 §5 row 14's graph: ``reaches``, a node whose body holds a stock compiled child
    LangGraph finds through the body's closure, and ``mounts``, a node bound to a
    :class:`ForeignChild` — the class swapped after the parent compiled, then armed."""
    reached = stock_compiled()

    def reaches(state: Any) -> Any:
        # `reached` is named bare: LangGraph's scan of a body's free names (`get_function_nonlocals`)
        # reads a name inside a call's arguments on no line before 1.2, and one in an f-string on all.
        BODIES.append("a node body")
        raise RuntimeError(f"a node body ran beside {reached!r}")

    mounted = stock_compiled()
    builder = StateGraph(KeyState)
    builder.add_node("reaches", reaches)
    builder.add_node("mounts", mounted)
    builder.add_edge(START, "reaches")
    builder.add_edge("reaches", "mounts")
    builder.add_edge("mounts", END)
    parent = builder.compile()
    mounted.__class__ = ForeignChild
    arm()
    return parent


def build_foreign_root() -> CompiledStateGraph[Any, Any, Any, Any]:
    """A :class:`ForeignChild` handed in as the root, with its builder, mounting a stock child."""
    root = mounting(stock_compiled())
    root.__class__ = ForeignChild
    arm()
    return root


__all__ = [
    "BODIES",
    "RECORDS",
    "SHAPES",
    "BareCompiled",
    "BarePregel",
    "ClassLiar",
    "DictBoundCompiled",
    "ForeignChild",
    "ForeignMeta",
    "ForgedCompiled",
    "HookMeta",
    "HookedCompiled",
    "KeyState",
    "Measured",
    "MeasuredCompiled",
    "MeasuredPregel",
    "RecDict",
    "RecList",
    "RecNode",
    "RecStr",
    "RecValue",
    "Shape",
    "TruthCompiled",
    "arm",
    "body",
    "build_at_root",
    "build_class_liar",
    "build_cyclic",
    "build_depth_two",
    "build_discovery_tripwire",
    "build_foreign_root",
    "build_measured",
    "build_on_a_child",
    "build_truth_child",
    "build_with_config_copy",
    "disarm",
    "hand_built",
    "mounting",
    "record",
    "stock_compiled",
    "two_node",
]
