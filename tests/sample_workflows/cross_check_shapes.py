"""Shapes and the guarded child's arms for DEC-47 §4's tripwires on the cross-check on request.

DEC-47 (ratified 2026-12-01) changes the builder-primary path's default: a ``gebra.extract()`` of
a compiled graph with a builder takes LangGraph's ``get_graph(xray=True)`` drawing only when the
caller asks for the cross-check (``cross_check=True``). This module holds the shapes DEC-47 §5
measured — rows A (positions at which the drawing reaches an author's code), B and T (gebra's own
reads, through no drawing), S (a node whose runnable holds a ``PregelProtocol`` object) — and
:func:`run`, which ``tests/extraction/test_cross_check_on_request.py`` calls inside the compiled
path's guarded child (``tests/extraction/test_compiled.py``'s ``_TRIPWIRE``) and whose report it
pins per pinned langgraph line.

Every recorder here appends ``(hook, the calling function as module:function)`` to
:data:`LEDGER` and then delegates or returns a benign value; every node body, router, lambda body
and ``invoke`` appends to :data:`BODIES` and raises, so a body that ran is recorded even where an
``except`` swallowed its raise. The tripwires of item (b) — ``get_graph`` on the root and on every
mounted level, ``get_subgraphs(recurse=True)``, and the gate's entry for a drawing — record into
:data:`TRIPWIRE` and raise :class:`DrawingTaken`, a ``BaseException`` no ``except Exception`` in
the library swallows.

Import safety: importing this module builds nothing and compiles nothing; :func:`build` does,
and the guarded child calls it before it takes ``StateGraph.compile`` away.
"""

from __future__ import annotations

import contextlib
import io
import operator
import sys
import tempfile
import uuid
from collections.abc import Callable, Iterator, Mapping
from dataclasses import dataclass, field
from types import FrameType
from typing import Annotated, Any

from langchain_core.runnables import (
    ConfigurableField,
    Runnable,
    RunnableLambda,
    RunnableParallel,
    RunnablePassthrough,
)
from langgraph.channels import BinaryOperatorAggregate, EphemeralValue
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.pregel import NodeBuilder, Pregel
from langgraph.types import CachePolicy
from typing_extensions import TypedDict

#: ``(hook, calling function)`` pairs recorded by the shapes' own recorders.
LEDGER: list[tuple[str, str]] = []
#: ``(hook, calling function)`` pairs recorded by item (b)'s tripwires, each before it raises.
TRIPWIRE: list[tuple[str, str]] = []
#: Node bodies, routers, lambda bodies and ``invoke`` calls that ran — asserted empty.
BODIES: list[str] = []

#: A compiled graph with a builder, set by :func:`build` for the CLI's import reference.
SURFACE_TARGET: object = None
#: The CLI's import reference to :data:`SURFACE_TARGET`.
SURFACE_REFERENCE = f"{__name__}:SURFACE_TARGET"


class DrawingTaken(BaseException):
    """Raised by an item (b) tripwire after it records; no ``except Exception`` swallows it."""


#: Frames a comprehension or a generator expression runs in. CPython 3.12 inlines the first
#: three (PEP 709) and 3.10-3.11 do not, so the recorders read past all four to the function
#: that holds them — the same calling function on every interpreter the suite runs on.
_COMPREHENSIONS = frozenset({"<listcomp>", "<setcomp>", "<dictcomp>", "<genexpr>"})


def _caller() -> str:
    """The first frame outside this module and outside a comprehension, as ``module:function``."""
    frame: FrameType | None = sys._getframe(2)
    while frame is not None and (
        frame.f_globals.get("__name__") == __name__ or frame.f_code.co_name in _COMPREHENSIONS
    ):
        frame = frame.f_back
    if frame is None:  # pragma: no cover - a recorder is always called from somewhere
        return "<none>"
    return f"{frame.f_globals.get('__name__', '?')}:{frame.f_code.co_name}"


def _record(hook: str) -> None:
    LEDGER.append((hook, _caller()))


def body(state: Any) -> Any:
    """A node body: records and raises."""
    BODIES.append("a node body")
    raise RuntimeError("a node body ran")


def router(state: Any) -> Any:
    """A router: records and raises."""
    BODIES.append("a router")
    raise RuntimeError("a router ran")


def step(value: Any) -> Any:
    """A lambda body: records and raises."""
    BODIES.append("a lambda body")
    raise RuntimeError("a lambda body ran")


class State(TypedDict):
    """The shapes' state (``typing_extensions.TypedDict``, which pydantic accepts on 3.10)."""

    x: int


def _base(**node_kw: Any) -> StateGraph[State]:
    builder: StateGraph[State] = StateGraph(State)
    builder.add_node("a", body, **node_kw)
    builder.add_node("b", body)
    builder.add_edge(START, "a")
    builder.add_conditional_edges("a", router, {"go": "b", "stop": END})
    builder.add_edge("b", END)
    return builder


def _one_node(name: str, runnable: Any) -> StateGraph[State]:
    builder: StateGraph[State] = StateGraph(State)
    builder.add_node(name, runnable)
    builder.add_edge(START, name)
    builder.add_edge(name, END)
    return builder


# ── row A: positions at which LangGraph's drawing reaches an author's code (DEC-47 §5) ────────


def _author_key(*args: Any, **kwargs: Any) -> str:
    _record("author key function")
    return "k"


_STOCK_KEY: Any = CachePolicy().key_func


class TwoFacedPolicy:
    """A1: a cache policy answering gebra's read with LangGraph's key function and LangGraph's
    with its own."""

    ttl = None

    @property
    def key_func(self) -> Any:
        reader = str(sys._getframe(1).f_globals.get("__name__", "?"))
        _record("TwoFacedPolicy.key_func")
        return _author_key if reader.startswith("langgraph") else _STOCK_KEY


class Falsy:
    """A2, A3, A13: a falsy author object."""

    def __bool__(self) -> bool:
        _record("Falsy.__bool__")
        return False

    def __len__(self) -> int:
        _record("Falsy.__len__")
        return 0


class ToolsRunnable(Runnable[Any, Any]):
    """A4: an author ``Runnable`` node with a ``tools_by_name`` property."""

    def invoke(self, input: Any, config: Any = None, **kwargs: Any) -> Any:
        BODIES.append("ToolsRunnable.invoke")
        raise RuntimeError("invoked")

    @property
    def tools_by_name(self) -> Any:
        _record("ToolsRunnable.tools_by_name")
        return {"tool": None}


class NamedRunnable(Runnable[Any, Any]):
    """A5: an author ``Runnable`` node whose ``get_name`` records."""

    def invoke(self, input: Any, config: Any = None, **kwargs: Any) -> Any:
        BODIES.append("NamedRunnable.invoke")
        raise RuntimeError("invoked")

    def get_name(self, suffix: str | None = None, *, name: str | None = None) -> str:
        _record("NamedRunnable.get_name")
        return "named"


class RecLabel(str):
    """A6b: a ``str``-subclass label."""

    __slots__ = ()

    def __hash__(self) -> int:
        _record("RecLabel.__hash__")
        return str.__hash__(self)

    def __eq__(self, other: object) -> bool:
        _record("RecLabel.__eq__")
        return str.__eq__(self, other)

    def __ne__(self, other: object) -> bool:
        _record("RecLabel.__ne__")
        return str.__ne__(self, other)


class AuthorList(list[Any]):
    """A7: a reducer's value type of the author's class."""

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        _record("AuthorList.__init__")
        super().__init__(*args, **kwargs)


class ListState(TypedDict):
    """A7's state: ``Annotated[AuthorList, operator.add]``."""

    items: Annotated[AuthorList, operator.add]


class AuthorMeta(Mapping[str, str]):
    """A8: node metadata held in an author ``Mapping``."""

    def __init__(self) -> None:
        self._data = {"owner": "team"}

    def __getitem__(self, key: str) -> str:
        _record("AuthorMeta.__getitem__")
        return self._data[key]

    def __iter__(self) -> Iterator[str]:
        _record("AuthorMeta.__iter__")
        return iter(self._data)

    def __len__(self) -> int:
        _record("AuthorMeta.__len__")
        return len(self._data)

    def keys(self) -> Any:
        _record("AuthorMeta.keys")
        return self._data.keys()


class ArmedList(list[Any]):
    """A9a: a ``list`` subclass bound as ``tags``."""

    def __iter__(self) -> Iterator[Any]:
        _record("ArmedList.__iter__")
        return list.__iter__(self)

    def __len__(self) -> int:
        _record("ArmedList.__len__")
        return list.__len__(self)


class Armed:
    """A9b: an author object bound under a non-standard config key."""

    def __bool__(self) -> bool:
        _record("Armed.__bool__")
        return True


class AuthorCompiled(CompiledStateGraph[Any, Any, Any, Any]):
    """A10, B3: a compiled graph of the author's own class (made by ``__class__`` assignment)."""

    def get_subgraphs(self, *args: Any, **kwargs: Any) -> Any:
        _record("AuthorCompiled.get_subgraphs")
        return CompiledStateGraph.get_subgraphs(self, *args, **kwargs)

    def get_graph(self, *args: Any, **kwargs: Any) -> Any:
        _record("AuthorCompiled.get_graph")
        return CompiledStateGraph.get_graph(self, *args, **kwargs)


def _child() -> CompiledStateGraph[State, Any, State, State]:
    return _one_node("inner", body).compile()


def _mounted(child: object) -> CompiledStateGraph[State, Any, State, State]:
    return _one_node("sub", child).compile()


def _author_compiled_child() -> object:
    child = _child()
    child.__class__ = AuthorCompiled
    return child


def _author_operator(current: Any, update: Any) -> Any:
    _record("author reducer operator")
    return current


def _hand_built_child() -> Pregel[Any, Any, Any, Any]:
    node = NodeBuilder().subscribe_only("a").do(body).write_to("c")
    return Pregel(
        nodes={"node1": node},
        channels={
            "a": EphemeralValue(str),
            "b": EphemeralValue(str),
            "c": BinaryOperatorAggregate(str, operator=_author_operator),
        },
        input_channels="a",
        output_channels=["c"],
    )


class CallableNode:
    """A12: a callable-instance node whose ``__getattr__`` records."""

    def __call__(self, state: Any) -> Any:
        BODIES.append("CallableNode.__call__")
        raise RuntimeError("invoked")

    def __getattr__(self, name: str) -> Any:
        _record(f"CallableNode.__getattr__({name})")
        raise AttributeError(name)


def _labelled_destinations() -> StateGraph[State]:
    builder: StateGraph[State] = StateGraph(State)
    builder.add_node("a", body, destinations={"b": RecLabel("go to b")})
    builder.add_node("b", body)
    builder.add_edge(START, "a")
    builder.add_edge("b", END)
    return builder


def _destinations() -> StateGraph[State]:
    builder: StateGraph[State] = StateGraph(State)
    builder.add_node("a", body, destinations={"b": "go to b"})
    builder.add_node("b", body)
    builder.add_edge(START, "a")
    builder.add_edge("b", END)
    return builder


def _empty_path_map() -> StateGraph[State]:
    builder: StateGraph[State] = StateGraph(State)
    builder.add_node("a", body)
    builder.add_node("b", body)
    builder.add_edge(START, "a")
    builder.add_conditional_edges("a", router, {})
    builder.add_edge("b", END)
    return builder


def _router_only() -> StateGraph[State]:
    builder: StateGraph[State] = StateGraph(State)
    builder.add_node("a", body)
    builder.add_node("b", body)
    builder.add_edge(START, "a")
    builder.add_conditional_edges("a", router, {"go": "b"})
    return builder


def _list_state_graph() -> StateGraph[ListState]:
    builder: StateGraph[ListState] = StateGraph(ListState)
    builder.add_node("a", body)
    builder.add_edge(START, "a")
    builder.add_edge("a", END)
    return builder


#: DEC-47 §5's row-A shapes (A6 is a ``path_map`` label the drawing never reads; A14-A16 are its
#: divergence shapes), each a factory of a compiled graph with a builder.
ROW_A: dict[str, Callable[[], object]] = {
    "A0": lambda: _base().compile(),
    "A1": lambda: _base(cache_policy=TwoFacedPolicy()).compile(),
    "A2": lambda: _base(cache_policy=Falsy()).compile(),
    "A3": lambda: _base(retry_policy=Falsy()).compile(),
    "A4": lambda: _one_node("a", ToolsRunnable()).compile(),
    "A5": lambda: _one_node(str(uuid.UUID(int=0x1234)), NamedRunnable()).compile(),
    "A6b": lambda: _labelled_destinations().compile(),
    "A7": lambda: _list_state_graph().compile(),
    "A8": lambda: _base(metadata=AuthorMeta()).compile(),
    "A9a": lambda: _base().compile().with_config(tags=ArmedList(["t"])),
    "A9b": lambda: _base().compile().with_config(foo=Armed()),
    "A10": lambda: _mounted(_author_compiled_child()),
    "A11": lambda: _mounted(_hand_built_child()),
    "A12": lambda: _cached_callable_node(),
    "A13": lambda: _base(trace_policy=Falsy()).compile(),
    "A14": lambda: _destinations().compile(),
    "A15": lambda: _empty_path_map().compile(),
    "A16": lambda: _router_only().compile(),
}


def _cached_callable_node() -> object:
    builder: StateGraph[State] = StateGraph(State)
    builder.add_node("a", CallableNode(), cache_policy=CachePolicy())
    builder.add_edge(START, "a")
    builder.add_edge("a", END)
    return builder.compile()


# ── rows B and T: gebra's own reads, through no drawing ──────────────────────────────────────


class RecKey(str):
    """B1: a ``str``-subclass state key."""

    __slots__ = ()

    def __hash__(self) -> int:
        _record("RecKey.__hash__")
        return str.__hash__(self)

    def __eq__(self, other: object) -> bool:
        _record("RecKey.__eq__")
        return str.__eq__(self, other)

    def encode(self, encoding: str = "utf-8", errors: str = "strict") -> bytes:
        _record("RecKey.encode")
        return str.encode(self, encoding, errors)


class RecName(str):
    """B2: ``str``-subclass node names."""

    __slots__ = ()

    def __repr__(self) -> str:
        _record("RecName.__repr__")
        return str.__repr__(self)

    def __lt__(self, other: str) -> bool:
        _record("RecName.__lt__")
        return str.__lt__(self, other)

    def replace(self, *args: Any, **kwargs: Any) -> str:
        _record("RecName.replace")
        return str.replace(self, *args, **kwargs)


class ClassLiar:
    """B4: a node's bound object with a ``__class__`` property."""

    def __call__(self, state: Any) -> Any:
        BODIES.append("ClassLiar.__call__")
        raise RuntimeError("invoked")

    @property  # type: ignore[misc]
    def __class__(self) -> type[Any]:
        _record("ClassLiar.__class__")
        return type(self)


def hint_probe() -> type[str]:
    """B5: an annotation expression's call."""
    _record("an annotation expression evaluated")
    return str


def hinted_router(state: Any) -> Any:
    """B5: a router whose return hint is a string expression (set below)."""
    BODIES.append("hinted_router")
    raise RuntimeError("a router ran")


hinted_router.__annotations__ = {"state": "Any", "return": "hint_probe()"}


class TruthChild(CompiledStateGraph[Any, Any, Any, Any]):
    """T: a mounted child of the author's ``CompiledStateGraph`` subclass defining ``__bool__``."""

    def __bool__(self) -> bool:
        _record("TruthChild.__bool__")
        return True


def _b1() -> object:
    keyed = TypedDict("keyed", {RecKey("x"): int})  # type: ignore[misc]
    builder: StateGraph[Any] = StateGraph(keyed)
    builder.add_node("a", body)
    builder.add_edge(START, "a")
    builder.add_edge("a", END)
    return builder.compile()


def _b2() -> object:
    builder: StateGraph[State] = StateGraph(State)
    builder.add_node(RecName("a"), body)
    builder.add_node(RecName("b"), body)
    builder.add_edge(START, RecName("a"))
    builder.add_edge(RecName("a"), RecName("b"))
    builder.add_edge(RecName("b"), END)
    return builder.compile()


def _b3() -> object:
    root = _base().compile()
    root.__class__ = AuthorCompiled
    return root


def _b5() -> object:
    builder: StateGraph[State] = StateGraph(State)
    builder.add_node("a", body)
    builder.add_node("b", body)
    builder.add_edge(START, "a")
    builder.add_conditional_edges("a", hinted_router, {"go": "b", "stop": END})
    builder.add_edge("b", END)
    return builder.compile()


def _t() -> object:
    child = _child()
    child.__class__ = TruthChild
    return _mounted(child)


#: DEC-47 §5's rows B1-B5 and T, each a factory of a compiled graph with a builder.
ROW_B: dict[str, Callable[[], object]] = {
    "B1": _b1,
    "B2": _b2,
    "B3": _b3,
    "B4": lambda: _one_node("a", ClassLiar()).compile(),
    "B5": _b5,
    "T": _t,
}


# ── row S: a node whose runnable holds a ``PregelProtocol`` object (item (g)) ───────────────


class HeldChild(CompiledStateGraph[Any, Any, Any, Any]):
    """The held compiled graph: its own ``get_graph`` records, then draws."""

    def get_graph(self, *args: Any, **kwargs: Any) -> Any:
        _record("HeldChild.get_graph")
        return CompiledStateGraph.get_graph(self, *args, **kwargs)


def _held() -> object:
    child = _child()
    child.__class__ = HeldChild
    return child


class AuthorHolder(Runnable[Any, Any]):
    """An author's own ``Runnable`` that holds a graph and draws it from its own ``get_graph``."""

    def __init__(self, held: object) -> None:
        self.held = held

    def invoke(self, input: Any, config: Any = None, **kwargs: Any) -> Any:
        BODIES.append("AuthorHolder.invoke")
        raise RuntimeError("invoked")

    def get_graph(self, config: Any = None) -> Any:
        _record("AuthorHolder.get_graph")
        return self.held.get_graph(config)  # type: ignore[attr-defined]


def _lambda_capture() -> Runnable[Any, Any]:
    held = _held()

    def names_the_held_graph(value: Any) -> Any:
        BODIES.append("a lambda body")
        raise RuntimeError(held)

    return RunnableLambda(names_the_held_graph)


#: Item (g)'s holders, each a factory of a node runnable that holds a compiled graph; the root's
#: drawing recurses into the held graph of a sequence step and a lambda's capture
#: (``find_subgraph_pregel``) and of no binding, parallel, ``assign`` or configurable runnable.
HOLDERS: dict[str, Callable[[], Runnable[Any, Any]]] = {
    "step": lambda: RunnableLambda(step) | _held(),  # type: ignore[operator]
    "branch": lambda: RunnableParallel(held=_held(), other=RunnableLambda(step)),  # type: ignore[arg-type]
    "assign": lambda: RunnablePassthrough.assign(held=_held()),  # type: ignore[arg-type]
    "bound": lambda: _held().with_retry(),  # type: ignore[attr-defined]
    "capture": _lambda_capture,
    "configurable": lambda: (RunnableLambda(step) | _held()).configurable_alternatives(  # type: ignore[operator]
        ConfigurableField(id="which"), default_key="a", b=RunnableLambda(step)
    ),
    "author": lambda: AuthorHolder(_held()),
}


#: The box beside DEC-47 §4's items: an LCEL chain holding no ``PregelProtocol`` object.
def _plain_chain() -> Runnable[Any, Any]:
    return RunnableLambda(step) | RunnableLambda(step)


@dataclass
class Built:
    """Everything the child extracts, built while ``StateGraph.compile`` still exists."""

    compiled: dict[str, object] = field(default_factory=dict)
    drawn: dict[str, object] = field(default_factory=dict)
    """Second instances of :attr:`compiled` for the drawing controls: LangGraph caches what a
    drawing builds on the object (row A13's runnable among it), so a control drawn first would
    hide a read from the extraction drawn after it."""
    builders: dict[str, object] = field(default_factory=dict)
    fragments: dict[str, object] = field(default_factory=dict)
    not_built: dict[str, str] = field(default_factory=dict)


def build() -> Built:
    """Build and compile every shape (the fixture's own step, before the guard arms)."""
    global SURFACE_TARGET
    built = Built()
    for name, factory in {**ROW_A, **ROW_B}.items():
        try:
            built.compiled[name] = factory()
            built.drawn[name] = factory()
        except TypeError as error:  # a member this langgraph line does not take
            built.not_built[name] = f"{type(error).__name__}: {error}"
    for name, factory in HOLDERS.items():
        built.compiled[f"S-{name}"] = _one_node("held", factory()).compile()
        built.drawn[f"S-{name}"] = _one_node("held", factory()).compile()
        built.builders[f"S-{name}"] = _one_node("held", factory())
        built.fragments[f"S-{name}"] = factory()
    built.compiled["S-none"] = _one_node("held", _plain_chain()).compile()
    built.drawn["S-none"] = _one_node("held", _plain_chain()).compile()
    built.builders["S-none"] = _one_node("held", _plain_chain())
    built.fragments["S-none"] = _plain_chain()
    built.builders["A0"] = _base()
    SURFACE_TARGET = _base().compile()
    LEDGER.clear()
    return built


# ── the arms, run inside the guarded child ───────────────────────────────────────────────────


@contextlib.contextmanager
def _patched(owner: Any, name: str, value: Any) -> Iterator[None]:
    original = owner.__dict__[name] if isinstance(owner, type) else getattr(owner, name)
    setattr(owner, name, value)
    try:
        yield
    finally:
        setattr(owner, name, original)


@dataclass
class Counts:
    """Gate entries, drawings and ``Pregel.get_graph`` calls, counted through wrappers."""

    running: int = 0
    builder_primary: int = 0
    gate_inside: int = 0
    gate_outside: int = 0
    drawings: int = 0
    get_graph: int = 0

    def snapshot(self) -> tuple[int, int, int, int, int]:
        return (
            self.builder_primary,
            self.gate_inside,
            self.gate_outside,
            self.drawings,
            self.get_graph,
        )


@contextlib.contextmanager
def counted(path: Any) -> Iterator[Counts]:
    """Count through ``path``'s builder-primary extraction, gate, drawing and ``Pregel.get_graph``.

    Each wrapper counts and then calls what it replaced with the same arguments.
    """
    counts = Counts()
    extraction, gate, draw = path._extract_builder_primary, path._drawing_hazard, path._draw
    get_graph = Pregel.__dict__["get_graph"]

    def counted_extraction(*args: Any, **kwargs: Any) -> Any:
        counts.builder_primary += 1
        counts.running += 1
        try:
            return extraction(*args, **kwargs)
        finally:
            counts.running -= 1

    def counted_gate(*args: Any, **kwargs: Any) -> Any:
        if counts.running:
            counts.gate_inside += 1
        else:
            counts.gate_outside += 1
        return gate(*args, **kwargs)

    def counted_draw(*args: Any, **kwargs: Any) -> Any:
        counts.drawings += 1
        return draw(*args, **kwargs)

    def counted_get_graph(self: Any, *args: Any, **kwargs: Any) -> Any:
        counts.get_graph += 1
        return get_graph(self, *args, **kwargs)

    with (
        _patched(path, "_extract_builder_primary", counted_extraction),
        _patched(path, "_drawing_hazard", counted_gate),
        _patched(path, "_draw", counted_draw),
        _patched(Pregel, "get_graph", counted_get_graph),
    ):
        yield counts


def _tripwire(hook: str) -> Callable[..., Any]:
    def raise_after_recording(*args: Any, **kwargs: Any) -> Any:
        TRIPWIRE.append((hook, _caller()))
        raise DrawingTaken(hook)

    return raise_after_recording


@contextlib.contextmanager
def tripwires(path: Any) -> Iterator[None]:
    """Item (b): ``get_graph`` at every level and the gate's entry for a drawing, armed to raise.

    ``get_subgraphs()`` without ``recurse`` — §4.1's discovery, made asked or not — passes
    through; with ``recurse=True`` it was the gate's scan for a drawing's scope before EX-31 and
    stays armed. Since EX-31 the gate's walk of the drawing's scope is DEC-44's order
    (``_order_walk``), armed here; the keying §4.1's discovery makes before its own getter
    (``_key_level`` and the walk's read of each node's ``subgraphs``) is not this tripwire's
    (DEC-47 §4 item (b)) and passes through.
    """
    get_subgraphs = Pregel.__dict__["get_subgraphs"]

    def armed_get_subgraphs(self: Any, *args: Any, **kwargs: Any) -> Any:
        if kwargs.get("recurse"):
            TRIPWIRE.append(("Pregel.get_subgraphs(recurse=True)", _caller()))
            raise DrawingTaken("get_subgraphs(recurse=True)")
        return get_subgraphs(self, *args, **kwargs)

    with (
        _patched(Pregel, "get_graph", _tripwire("Pregel.get_graph")),
        _patched(Pregel, "get_subgraphs", armed_get_subgraphs),
        _patched(path, "_drawing_hazard", _tripwire("the gate: _drawing_hazard")),
        _patched(path, "_order_walk", _tripwire("the gate's walk: _order_walk")),
        _patched(path, "_draw", _tripwire("the drawing: _draw")),
    ):
        yield


def lcel_getter_classes() -> list[type[Any]]:
    """Every loaded class of langchain-core and langgraph whose namespace defines ``get_graph``."""
    found: dict[int, type[Any]] = {}
    for name, module in sorted(sys.modules.items()):
        namespace = getattr(module, "__dict__", None)
        if not name.startswith(("langchain_core", "langgraph")) or not isinstance(namespace, dict):
            continue
        for value in list(namespace.values()):
            if (
                isinstance(value, type)
                and "get_graph" in vars(value)
                and str(vars(value).get("__module__", "")).startswith(
                    ("langchain_core", "langgraph")
                )
            ):
                found.setdefault(id(value), value)
    return sorted(found.values(), key=lambda cls: f"{cls.__module__}.{cls.__qualname__}")


def _recording(label: str, original: Callable[..., Any]) -> Callable[..., Any]:
    def record_then_delegate(*args: Any, **kwargs: Any) -> Any:
        LEDGER.append((label, _caller()))
        return original(*args, **kwargs)

    return record_then_delegate


@contextlib.contextmanager
def getters_armed(*, include_pregel: bool, raising: bool) -> Iterator[list[str]]:
    """Every langchain-core / langgraph ``get_graph`` armed: recording into :data:`TRIPWIRE` and
    raising, or recording into :data:`LEDGER` and delegating (items (e) and (g), the box)."""
    armed: list[str] = []
    with contextlib.ExitStack() as stack:
        for cls in lcel_getter_classes():
            if not include_pregel and issubclass(cls, Pregel):
                continue
            label = f"{cls.__qualname__}.get_graph"
            original = cls.__dict__["get_graph"]
            value = _tripwire(label) if raising else _recording(label, original)
            stack.enter_context(_patched(cls, "get_graph", value))
            armed.append(label)
        yield armed


def record_of(envelope: Any) -> dict[str, Any] | None:
    """The cross-check record as JSON: ``requested``, ``performed``, a decline's opening words."""
    surfaces = envelope.extracted_from.compiled
    check = None if surfaces is None else surfaces.cross_check
    if check is None:
        return None
    declined = None if check.declined is None else " ".join(check.declined.split()[:7])
    return {
        "requested": check.requested,
        "performed": check.performed,
        "declined": declined,
        "xray": check.xray,
    }


def comparable(envelope: Any) -> Any:
    """The envelope outside the cross-check records — the top level's, and since EX-22 each
    expanded child level's (DEC-48 §3.2) — and its divergence warnings (item (i))."""
    data = envelope.model_dump(mode="json")
    provenance = data.get("extracted_from") or {}
    surfaces = provenance.get("compiled")
    if surfaces is not None:
        surfaces.pop("cross_check", None)
    for level in (provenance.get("child_levels") or {}).values():
        level.pop("cross_check", None)
    data["warnings"] = [
        warning
        for warning in data.get("warnings", [])
        if warning.get("code") != "builder-compiled-divergence"
    ]
    return data


def _divergences(envelope: Any) -> list[str]:
    return sorted(
        ",".join(sorted(warning.detail.get("delta", {})))
        for warning in envelope.warnings
        if str(getattr(warning.code, "value", warning.code)) == "builder-compiled-divergence"
    )


def _pairs(ledger: list[tuple[str, str]]) -> list[list[str]]:
    return sorted([hook, caller] for hook, caller in set(ledger))


def _attempt(call: Callable[[], Any]) -> tuple[Any, str | None]:
    try:
        return call(), None
    except BaseException as error:
        if isinstance(error, (KeyboardInterrupt, SystemExit)):
            raise
        return None, f"{type(error).__name__}: {str(error)[:80]}"


def run(built: Built) -> dict[str, Any]:
    """Every arm and control, in the order the report keys them; the parent pins the report."""
    import gebra
    from gebra.extraction import compiled as path
    from gebra.extraction.dispatch import Dispatch, classify

    report: dict[str, Any] = {"not_built": built.not_built}

    # (a), (b), (c), (g): the default extraction of every shape, item (b)'s tripwires and every
    # langchain-core get_graph armed to raise.
    defaults: dict[str, Any] = {}
    default_envelopes: dict[str, Any] = {}
    for name, workflow in built.compiled.items():
        LEDGER.clear()
        TRIPWIRE.clear()
        with tripwires(path), getters_armed(include_pregel=False, raising=True):
            envelope, error = _attempt(lambda w=workflow: gebra.extract(w))  # type: ignore[misc]
        defaults[name] = {
            "error": error,
            "tripwire": _pairs(TRIPWIRE),
            "ledger": _pairs(LEDGER),
            "record": None if envelope is None else record_of(envelope),
            "divergences": [] if envelope is None else _divergences(envelope),
        }
        if envelope is not None:
            default_envelopes[name] = envelope
    report["default"] = defaults

    # The box beside DEC-47 §4's items: extract_compiled handed a Dispatch whose cross_check is
    # unset, items (a) and (b) armed.
    LEDGER.clear()
    TRIPWIRE.clear()
    dispatch = classify(built.compiled["A1"])
    unset = Dispatch(family=dispatch.family, workflow=dispatch.workflow, builder=dispatch.builder)
    with tripwires(path), getters_armed(include_pregel=False, raising=True):
        envelope, error = _attempt(lambda: path.extract_compiled(unset))
    report["dispatch_unset"] = {
        "error": error,
        "tripwire": _pairs(TRIPWIRE),
        "ledger": _pairs(LEDGER),
        "record": None if envelope is None else record_of(envelope),
    }

    # Item (b)'s armed controls: each tripwire records (and raises) when it is reached.
    controls: dict[str, Any] = {}
    root, mounted = built.compiled["A0"], built.compiled["A10"]
    mounted_child = next(iter(dict(mounted.get_subgraphs()).values()))  # type: ignore[attr-defined]
    probes: dict[str, Callable[[], Any]] = {
        "root get_graph": lambda: root.get_graph(xray=True),  # type: ignore[attr-defined]
        "mounted get_graph": lambda: mounted_child.get_graph(),
        "get_subgraphs(recurse=True)": lambda: root.get_subgraphs(recurse=True),  # type: ignore[attr-defined]
        "gate": lambda: path._drawing_hazard(root, xray=True),
        "scan": lambda: path._order_walk(root, every_depth=True),
        "drawing": lambda: path._draw(root, xray=True),
        "lcel get_graph": lambda: RunnableLambda(step).get_graph(),
    }
    for label, call in probes.items():
        TRIPWIRE.clear()
        LEDGER.clear()
        with tripwires(path), getters_armed(include_pregel=False, raising=True):
            _, error = _attempt(call)
        controls[label] = {"error": error, "tripwire": _pairs(TRIPWIRE), "ledger": _pairs(LEDGER)}
    report["tripwire_controls"] = controls

    # (d)'s and (g)'s controls: each shape drawn by get_graph(xray=True) itself, and each
    # holder's own get_graph() — every langchain-core get_graph recording, none raising.
    drawn: dict[str, Any] = {}
    with getters_armed(include_pregel=False, raising=False):
        for name, workflow in built.drawn.items():
            LEDGER.clear()
            _, error = _attempt(lambda w=workflow: w.get_graph(xray=True))  # type: ignore[misc]
            drawn[name] = {"error": error, "ledger": _pairs(LEDGER)}
        for name, fragment in built.fragments.items():
            LEDGER.clear()
            _, error = _attempt(lambda f=fragment: f.get_graph())  # type: ignore[misc]
            drawn[f"{name} own"] = {"error": error, "ledger": _pairs(LEDGER)}
    report["drawn"] = drawn

    # (d)'s and (g)'s asked arm, and item (k) for them: each shape asked, counted in this child,
    # every langchain-core get_graph recording.
    asked: dict[str, Any] = {}
    equal: dict[str, Any] = {}
    for name, workflow in built.compiled.items():
        LEDGER.clear()
        with counted(path) as counts, getters_armed(include_pregel=False, raising=False):
            envelope, error = _attempt(
                lambda w=workflow: gebra.extract(w, cross_check=True)  # type: ignore[misc]
            )
        asked[name] = {
            "error": error,
            "ledger": _pairs(LEDGER),
            "calls": len(LEDGER),
            "record": None if envelope is None else record_of(envelope),
            "counts": list(counts.snapshot()),
            "divergences": [] if envelope is None else _divergences(envelope),
        }
        before = default_envelopes.get(name)
        if envelope is not None and before is not None:
            equal[name] = [
                envelope.ir == before.ir,
                envelope.graph_version() == before.graph_version(),
                comparable(envelope) == comparable(before),
            ]
    report["asked"] = asked
    report["equal"] = equal

    # The box's asked twin: a direct caller asks by handing extract_compiled the member set
    # (§3.2). Run after the asked loop, so no drawing of A1 precedes that loop's (LangGraph
    # caches what a drawing builds on the object).
    LEDGER.clear()
    asking = Dispatch(
        family=dispatch.family,
        workflow=dispatch.workflow,
        builder=dispatch.builder,
        cross_check=True,
    )
    with counted(path) as counts:
        envelope, error = _attempt(lambda: path.extract_compiled(asking))
    report["dispatch_set"] = {
        "error": error,
        "record": None if envelope is None else record_of(envelope),
        "counts": list(counts.snapshot()),
    }

    # (e): the builder and LCEL paths, with and without the request; StateGraph.compile (the
    # guarded child's) and every get_graph armed to raise.
    paths: dict[str, Any] = {}
    for family, subjects in (("builder", built.builders), ("fragment", built.fragments)):
        for name, subject in subjects.items():
            LEDGER.clear()
            TRIPWIRE.clear()
            with tripwires(path), getters_armed(include_pregel=True, raising=True):
                plain, plain_error = _attempt(lambda s=subject: gebra.extract(s))  # type: ignore[misc]
                asked_for, asked_error = _attempt(
                    lambda s=subject: gebra.extract(s, cross_check=True)  # type: ignore[misc]
                )
            if plain is not None and asked_for is not None:
                outcome = "equal" if plain == asked_for else "different envelopes"
            elif plain_error is not None and plain_error == asked_error:
                outcome = "refused alike"
            else:
                outcome = f"differ: {plain_error} / {asked_error}"
            paths[f"{family} {name}"] = {
                "outcome": outcome,
                "tripwire": _pairs(TRIPWIRE),
                "ledger": _pairs(LEDGER),
            }
    with getters_armed(include_pregel=True, raising=True) as armed:
        TRIPWIRE.clear()
        _attempt(lambda: RunnableLambda(step).get_graph())
        _attempt(lambda: root.get_graph())  # type: ignore[attr-defined]
        paths["control"] = {"armed": sorted(armed), "tripwire": _pairs(TRIPWIRE)}
    report["paths"] = paths

    # The box beside DEC-47 §4's items: a node whose runnable is an LCEL chain holding no
    # PregelProtocol object, asked and not, every langchain-core get_graph armed to raise.
    box: dict[str, Any] = {}
    for label, request in (("default", False), ("asked", True)):
        LEDGER.clear()
        TRIPWIRE.clear()
        with counted(path) as counts, getters_armed(include_pregel=False, raising=True):
            envelope, error = _attempt(
                lambda r=request: gebra.extract(built.compiled["S-none"], cross_check=r)  # type: ignore[misc]
            )
        box[label] = {
            "error": error,
            "tripwire": _pairs(TRIPWIRE),
            "record": None if envelope is None else record_of(envelope),
            "counts": list(counts.snapshot()),
        }
    report["box"] = box

    report["surfaces"] = _surfaces(path)
    report["bodies"] = list(BODIES)
    # Route 6's backstop, after every arm: RemoteGraph's module was never imported.
    report["remote_module"] = "langgraph.pregel.remote" in sys.modules
    return report


def _surfaces(path: Any) -> dict[str, Any]:
    """Item (h) for a surface run without its flag, and its asked control (the surfaces run with
    their flag are ``tests/sample_workflows/cross_check_surfaces.py``'s)."""
    import gebra
    from gebra.cli.app import main
    from gebra.pytest_plugin import verify_target
    from gebra.snapshot import snapshot
    from gebra.store import SnapshotStore

    with tempfile.TemporaryDirectory(prefix="gebra-ex41-") as store:
        return _surfaces_in(path, store, main, verify_target, snapshot, SnapshotStore, gebra)


def _surfaces_in(
    path: Any,
    store: str,
    main: Callable[..., Any],
    verify_target: Callable[..., Any],
    snapshot: Callable[..., Any],
    store_type: Any,
    gebra: Any,
) -> dict[str, Any]:
    target = SURFACE_TARGET
    surfaces: dict[str, Any] = {}
    verbs = {
        "cli verify": ["verify", SURFACE_REFERENCE, "--format", "json"],
        "cli snapshot": ["snapshot", SURFACE_REFERENCE, "--store", store],
        "cli diff": ["diff", SURFACE_REFERENCE, SURFACE_REFERENCE],
    }
    for label, argv in verbs.items():
        with counted(path) as counts, contextlib.redirect_stdout(io.StringIO()):
            code, error = _attempt(lambda a=argv: main(a))  # type: ignore[misc]
        surfaces[label] = {"exit": code, "error": error, "counts": list(counts.snapshot())}
    with counted(path) as counts:
        _, error = _attempt(lambda: verify_target(target, name="ex41", source="ex41"))
    surfaces["plugin verify_target"] = {"error": error, "counts": list(counts.snapshot())}
    with counted(path) as counts:
        _, error = _attempt(lambda: snapshot(target, store=store_type.for_project(f"{store}/api")))
    surfaces["snapshot()"] = {"error": error, "counts": list(counts.snapshot())}
    with counted(path) as counts:
        envelope, error = _attempt(lambda: gebra.extract(target, cross_check=True))
    surfaces["asked control"] = {
        "error": error,
        "counts": list(counts.snapshot()),
        "record": None if envelope is None else record_of(envelope),
    }
    return surfaces
