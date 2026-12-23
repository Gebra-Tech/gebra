"""Graph shapes whose annotations record which reader evaluates them (EX-33's second box).

On CPython 3.14 (PEP 649/749) a function's annotations are evaluated when something first reads
them. Every annotation below is a call to :func:`record`, which notes the label, the phase the
test is in (``phase.now``) and the reader on the stack — the first ``gebra`` frame, else the first
``langgraph``/``langchain`` frame — so a test can say whether an extraction path is the first
reader of a deferred annotation or reads one the substrate already evaluated. On 3.10-3.13 every
label records at ``def`` time, during import, before any graph exists.

Each factory builds a fresh graph over functions no other factory uses, because the interpreter
keeps what a read evaluates: a second read of the same function evaluates nothing.

Deliberately **no** ``from __future__ import annotations`` (it would make every annotation a
string). The annotations are calls, which no type checker accepts as types, hence the
``valid-type`` ignores. No graph is invoked or streamed, and every node, router and tool body
raises :class:`~tests.sample_workflows.sentinel_graph.SentinelExecutedError`, which records in
``sentinel_graph.TRIPPED`` before it is raised — so a body run inside a catch still shows.
"""

import sys
from dataclasses import dataclass, field
from types import FrameType
from typing import Any, Literal, TypedDict

from langchain_core.runnables import RunnableLambda
from langchain_core.tools import StructuredTool
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command
from pydantic import BaseModel

from tests.sample_workflows.sentinel_graph import SentinelExecutedError


@dataclass(frozen=True)
class Evaluation:
    """One annotation expression that ran: its label, the test's phase and the reader."""

    label: str
    phase: str
    reader: str | None


@dataclass
class _Ledger:
    """What ran and when — an object, not a module-level list (the census reads those)."""

    entries: list[Evaluation] = field(default_factory=list)
    now: str = "import"


#: The ledger and the phase switch the tests set (``build`` / ``extract``).
ledger = _Ledger()


def record(label: str, value: Any) -> Any:
    """Note that an annotation expression ran, and which reader made it run."""
    frame: FrameType | None = sys._getframe(1)
    first_gebra = first_substrate = None
    while frame is not None:
        module = frame.f_globals.get("__name__", "")
        where = f"{module}:{frame.f_code.co_name}"
        if first_gebra is None and module.startswith("gebra"):
            first_gebra = where
        if first_substrate is None and module.startswith(("langgraph", "langchain")):
            first_substrate = where
        frame = frame.f_back
    ledger.entries.append(Evaluation(label, ledger.now, first_gebra or first_substrate))
    return value


def _refuse(*_: Any) -> Any:
    raise SentinelExecutedError("a node or router body ran")


def _refuse_node(state: "State") -> dict[str, Any]:
    raise SentinelExecutedError("a node body ran")


class State(TypedDict):
    """The graph's state schema."""

    query: str
    plan: str


class Reads(TypedDict):
    """A projection."""

    query: str


def _builder() -> StateGraph[State]:
    return StateGraph(State)


# ── function nodes and routers, which the substrate reads when the graph is built ───────


def node_function(state: record("node.param", Reads)) -> record("node.return", dict):  # type: ignore[valid-type]
    """A node function: LangGraph's ``add_node`` reads its hints for the input schema."""
    return _refuse()


def router_with_map(state: record("router-map.param", State)) -> record("router-map.return", str):  # type: ignore[valid-type]
    """A router given a ``path_map``."""
    return _refuse()


def router_with_literal(state: record("router-literal.param", State)) -> record("router-literal.return", Literal["x", "__end__"]):  # type: ignore[valid-type]  # fmt: skip
    """A router whose ``Literal`` return hint is its only declaration."""
    return _refuse()


def node_with_destinations(state: record("destinations.param", State)) -> record("destinations.return", dict):  # type: ignore[valid-type]  # fmt: skip
    """A function node declaring ``destinations=``."""
    return _refuse()


def node_returning_command(state: record("command.param", State)) -> record("command.return", Command[Literal["x"]]):  # type: ignore[valid-type]  # fmt: skip
    """A function node whose ``Command[Literal[...]]`` hint declares its targets."""
    return _refuse()


def chain_function(x: record("chain.param", Reads)) -> record("chain.return", dict):  # type: ignore[valid-type]
    """A function a ``RunnableLambda`` wraps as a chain step."""
    return _refuse()


def lambda_node_function(state: record("lambda-node.param", Reads)) -> record("lambda-node.return", dict):  # type: ignore[valid-type]  # fmt: skip
    """A function a ``RunnableLambda`` wraps as a graph node."""
    return _refuse()


def lambda_router_function(state: record("lambda-router.param", State)) -> record("lambda-router.return", str):  # type: ignore[valid-type]  # fmt: skip
    """A router function a ``RunnableLambda`` wraps."""
    return _refuse()


class RouterObject:
    """A callable object used as a router."""

    def __call__(self, state: record("router-object.param", State)) -> record("router-object.return", str):  # type: ignore[valid-type]  # fmt: skip
        return _refuse()


# ── a RunnableLambda node declaring destinations=: the substrate does not read its hints ──


def destinations_lambda_builder(state: record("lambda-destinations.param", State)) -> record("lambda-destinations.return", dict):  # type: ignore[valid-type]  # fmt: skip
    """Wrapped by a ``RunnableLambda`` bound to a node that declares ``destinations=`` (builder)."""
    return _refuse()


def destinations_lambda_compiled(state: record("lambda-destinations-compiled.param", State)) -> record("lambda-destinations-compiled.return", dict):  # type: ignore[valid-type]  # fmt: skip
    """The same shape, extracted from the compiled graph alone."""
    return _refuse()


def _nested_destinations() -> Any:
    class Local(TypedDict):
        local_key: int

    def nested(state: record("lambda-destinations-nested.param", Local)) -> record("lambda-destinations-nested.return", dict):  # type: ignore[valid-type]  # fmt: skip
        """Annotated with a name only the enclosing function's scope binds."""
        return _refuse()

    return nested


destinations_lambda_nested = _nested_destinations()


def _nested_destinations_twin() -> Any:
    class Local(TypedDict):
        local_key: int

    def nested(state: record("lambda-destinations-twin.param", Local)) -> record("lambda-destinations-twin.return", dict):  # type: ignore[valid-type]  # fmt: skip
        """The twin of the nested function, for the test of the scope it is evaluated in."""
        return _refuse()

    return nested


destinations_lambda_twin = _nested_destinations_twin()


# ── the factories ────────────────────────────────────────────────────────────────────────


def _linear(node: Any, *, routed: bool = False, **kwargs: Any) -> StateGraph[State]:
    """START → ``n`` → ``x`` → END, or ``n`` routing to ``x`` by itself or by a router."""
    builder = _builder()
    builder.add_node("n", node, **kwargs)
    builder.add_node("x", _refuse_node)
    builder.add_edge(START, "n")
    if not routed:
        builder.add_edge("n", "x")
    builder.add_edge("x", END)
    return builder


def make_node() -> StateGraph[State]:
    """A function node."""
    return _linear(node_function)


def make_router_with_map() -> StateGraph[State]:
    """A router with a ``path_map``."""
    builder = _linear(_refuse, routed=True)
    builder.add_conditional_edges("n", router_with_map, {"a": "x", "b": END})
    return builder


def make_router_with_literal() -> StateGraph[State]:
    """A router declared by its ``Literal`` hint."""
    builder = _linear(_refuse, routed=True)
    builder.add_conditional_edges("n", router_with_literal)
    return builder


def make_node_with_destinations() -> StateGraph[State]:
    """A function node declaring ``destinations=``."""
    return _linear(node_with_destinations, routed=True, destinations=("x",))


def make_node_returning_command() -> StateGraph[State]:
    """A function node declaring its targets by a ``Command[Literal[...]]`` hint."""
    return _linear(node_returning_command, routed=True)


def make_chain() -> object:
    """A chain of a ``RunnableLambda`` over an annotated function and a lambda."""
    return RunnableLambda(chain_function) | RunnableLambda(_refuse)


def make_lambda_node() -> StateGraph[State]:
    """A node bound to a ``RunnableLambda`` over an annotated function."""
    return _linear(RunnableLambda(lambda_node_function))


def make_lambda_router() -> StateGraph[State]:
    """A router that is a ``RunnableLambda`` over an annotated function."""
    builder = _linear(_refuse, routed=True)
    builder.add_conditional_edges("n", RunnableLambda(lambda_router_function), {"a": "x", "b": END})
    return builder


def make_router_object() -> StateGraph[State]:
    """A router that is a callable object with an annotated ``__call__``."""
    builder = _linear(_refuse, routed=True)
    builder.add_conditional_edges("n", RouterObject(), {"a": "x", "b": END})
    return builder


def make_lambda_destinations() -> StateGraph[State]:
    """A ``RunnableLambda`` node declaring ``destinations=``."""
    return _linear(RunnableLambda(destinations_lambda_builder), routed=True, destinations=("x",))


def make_lambda_destinations_compiled() -> StateGraph[State]:
    """The same, over a function no other shape uses, for the compiled path alone."""
    return _linear(RunnableLambda(destinations_lambda_compiled), routed=True, destinations=("x",))


def make_lambda_destinations_nested() -> StateGraph[State]:
    """The same, over a function whose annotation names a local of its enclosing function."""
    return _linear(RunnableLambda(destinations_lambda_nested), routed=True, destinations=("x",))


def make_lambda_destinations_twin() -> StateGraph[State]:
    """The nested shape again, over its own function."""
    return _linear(RunnableLambda(destinations_lambda_twin), routed=True, destinations=("x",))


# ── a state schema and a tool's args_schema, whose class bodies run when the class is made ─


class RecordedState(TypedDict):
    """A state schema whose own class body records when it is evaluated."""

    query: record("recorded-state.field", str)  # type: ignore[valid-type]


class RecordedArgs(BaseModel):
    """A tool's ``args_schema`` whose field annotation records when it is evaluated."""

    query: record("tool-args.field", str)  # type: ignore[valid-type]


def _tool_function(query):  # type: ignore[no-untyped-def]  # unannotated: no hint to read
    """The tool's body, which never runs."""
    raise SentinelExecutedError("a tool ran")


def _refuse_any(state: Any) -> dict[str, Any]:
    raise SentinelExecutedError("a node body ran")


def make_recorded_state() -> StateGraph[Any]:
    """A graph over :class:`RecordedState`, whose hints ``StateGraph`` reads when it is made."""
    builder: StateGraph[Any] = StateGraph(RecordedState)
    builder.add_node("n", _refuse_any)
    builder.add_edge(START, "n")
    builder.add_edge("n", END)
    return builder


def make_tool_args() -> StateGraph[State]:
    """A node bound to a tool whose ``args_schema`` is :class:`RecordedArgs`."""
    tool = StructuredTool.from_function(
        func=_tool_function,
        name="lookup",
        description="Looks a query up.",
        args_schema=RecordedArgs,
    )
    return _linear(tool)


def pregel_function(value: record("pregel.param", str)) -> record("pregel.return", str):  # type: ignore[valid-type]
    """A function a hand-built ``Pregel`` node runs: no builder, so the drawing is the only surface."""
    return _refuse()


def make_compiled_only() -> object:
    """A ``Pregel`` with no builder — the compiled-only path, where the drawing is the only
    surface (INTROSPECTION-SPEC §4.3 rule 4)."""
    from langgraph.channels import EphemeralValue
    from langgraph.pregel import NodeBuilder, Pregel

    node = NodeBuilder().subscribe_only("a").do(pregel_function).write_to("c")
    return Pregel(
        nodes={"node1": node},
        channels={"a": EphemeralValue(str), "c": EphemeralValue(str)},
        input_channels="a",
        output_channels=["c"],
    )
