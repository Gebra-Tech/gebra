"""The stock shapes DEC-44 §3.2's tests keep drawn (EX-35; PD-085 §2.14 and §16 N4).

DEC-44 measured its tests over these shapes before it ruled — PD-085 §2.14's twenty-one and the
second revision's census (§16 N4), forty-three on a langgraph 1.2.22 environment (DEC-44 §5 rows
5 and 19) — each passing before and after a first extraction, a second extraction giving the
identical ``graph_version``. They are rebuilt here, from the builders the record's probes used,
so that the suite holds the claim on every pinned line: a shape that needs a substrate the line
does not have — langgraph-prebuilt, ``set_node_defaults``, a function ``error_handler=`` — is
built where the line has it. Two shapes the gate declined before this card were declined as
before: a root schema with a reducer (route 5, and route 14 since DEC-44), which still is
(:data:`DECLINED_AS_BEFORE`), and a mounted child compiled with ``checkpointer=True`` (route 2's
reason), which is drawn since EX-34 (:data:`DRAWN_SINCE_EX_34`). And PD-085 §2.3's bound objects
are here, each with the verdict its (b) ``langgraph`` column gives (:data:`BOUND_OBJECTS`).

Every node, router, hook and tool body records into :data:`BODIES` and raises. Import safety:
importing this module builds nothing; no builder is a zero-argument ``build_*``/``compile_*``
factory, so the sample factories' census (EX-44) takes none of them.
"""

from __future__ import annotations

import functools
import operator
from collections.abc import Callable
from typing import Annotated, Any, Literal

from langchain_core.language_models.fake_chat_models import FakeListChatModel
from langchain_core.runnables import Runnable, RunnableLambda, RunnableParallel
from langchain_core.runnables.base import RunnableBinding
from langgraph.channels import LastValue
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.managed import IsLastStep, RemainingSteps
from langgraph.pregel import NodeBuilder, Pregel
from langgraph.types import CachePolicy, RetryPolicy, Send
from pydantic import BaseModel
from typing_extensions import TypedDict

#: Bodies that ran — asserted empty.
BODIES: list[str] = []


def body(state: Any) -> Any:
    """A node body: records and raises."""
    BODIES.append("a node body")
    raise RuntimeError("a node body ran")


async def async_body(state: Any) -> Any:
    """An ``async`` node body: records and raises."""
    BODIES.append("an async node body")
    raise RuntimeError("an async node body ran")


def router(state: Any) -> Literal["b", "__end__"]:
    """A router: records and raises."""
    BODIES.append("a router")
    raise RuntimeError("a router ran")


def sender(state: Any) -> list[Send]:
    """A ``Send`` router: records and raises."""
    BODIES.append("a Send router")
    raise RuntimeError("a Send router ran")


class State(TypedDict, total=False):
    """The shapes' state: a plain key and a reducer key over ``list``."""

    x: int
    items: Annotated[list[Any], operator.add]


def _base(**node: Any) -> StateGraph[State]:
    builder: StateGraph[State] = StateGraph(State)
    builder.add_node("a", body, **node)
    builder.add_node("b", body)
    builder.add_edge(START, "a")
    return builder


def _linear(**node: Any) -> StateGraph[State]:
    builder = _base(**node)
    builder.add_edge("a", "b")
    builder.add_edge("b", END)
    return builder


def _one(runnable: Any, *, name: str = "n", state: Any = State, **node: Any) -> Any:
    builder = StateGraph(state)
    builder.add_node(name, runnable, **node)
    builder.add_edge(START, name)
    builder.add_edge(name, END)
    return builder


class _Model(FakeListChatModel):
    """A fake chat model whose tool binding calls nothing; every generation path records into
    :data:`BODIES` and raises, so a model the drawing ran would be seen."""

    def bind_tools(self, tools: Any, **kwargs: Any) -> Any:
        return self.bind(tools=[tool.name for tool in tools])

    def _generate(self, *args: Any, **kwargs: Any) -> Any:
        BODIES.append("a chat model")
        raise RuntimeError("a chat model ran")

    async def _agenerate(self, *args: Any, **kwargs: Any) -> Any:
        BODIES.append("a chat model")
        raise RuntimeError("a chat model ran")

    def _stream(self, *args: Any, **kwargs: Any) -> Any:
        BODIES.append("a chat model")
        raise RuntimeError("a chat model ran")

    def _astream(self, *args: Any, **kwargs: Any) -> Any:
        BODIES.append("a chat model")
        raise RuntimeError("a chat model ran")


def _lookup() -> Any:
    from langchain_core.tools import tool

    @tool
    def lookup(q: str) -> str:
        """Look up."""
        BODIES.append("a tool")
        raise RuntimeError("a tool ran")

    return lookup


def _react(**kwargs: Any) -> Any:
    from langgraph.prebuilt import create_react_agent

    return create_react_agent(_Model(responses=["x"]), [_lookup()], **kwargs)


def _branch(*, path_map: bool) -> Any:
    builder = _base()
    if path_map:
        builder.add_conditional_edges("a", router, {"b": "b", "__end__": END})
    else:
        builder.add_conditional_edges("a", router)
    builder.add_edge("b", END)
    return builder.compile()


def _destinations() -> Any:
    builder: StateGraph[State] = StateGraph(State)
    builder.add_node("a", body, destinations={"b": "go"})
    builder.add_node("b", body)
    builder.add_edge(START, "a")
    builder.add_edge("b", END)
    return builder.compile()


def _send_router() -> Any:
    builder = _base()
    builder.add_conditional_edges("a", sender, ["b"])
    builder.add_edge("b", END)
    return builder.compile()


def _metadata() -> Any:
    builder = _base(metadata={"k": "v"})
    builder.add_edge("a", "b")
    builder.add_edge("b", END)
    return builder.compile()


def _mounting(child: Any, *, name: str = "sub", state: Any = State) -> Any:
    return _one(child, name=name, state=state).compile()


def _hand_built() -> Pregel[Any, Any, Any, Any]:
    node = NodeBuilder().subscribe_only("question").do(body).write_to("answer")
    return Pregel(
        nodes={"step": node},
        channels={"question": LastValue(str), "answer": LastValue(str)},
        input_channels="question",
        output_channels="answer",
        interrupt_before_nodes=["step"],
        checkpointer=InMemorySaver(),
    )


def _two_steps() -> Pregel[Any, Any, Any, Any]:
    node = NodeBuilder().subscribe_only("question").do(body).do(body).write_to("answer")
    return Pregel(
        nodes={"chained": node},
        channels={"question": LastValue(str), "answer": LastValue(str)},
        input_channels="question",
        output_channels="answer",
    )


def _meta_pregel(*tags: str, **metadata: Any) -> Pregel[Any, Any, Any, Any]:
    node = (
        NodeBuilder().subscribe_only("question").do(body).write_to("answer").meta(*tags, **metadata)
    )
    return Pregel(
        nodes={"n": node},
        channels={"question": LastValue(str), "answer": LastValue(str)},
        input_channels="question",
        output_channels="answer",
    )


def _entrypoint(*, saver: bool = False, task: bool = False) -> Any:
    from langgraph.func import entrypoint
    from langgraph.func import task as task_decorator

    if task:

        def step(x: int) -> int:
            BODIES.append("a task")
            raise RuntimeError("a task ran")

        decorate: Any = task_decorator
        decorate(retry_policy=RetryPolicy(max_attempts=2), cache_policy=CachePolicy())(step)

    @entrypoint(checkpointer=InMemorySaver() if saver else None)
    def workflow(x: int) -> int:
        BODIES.append("an entrypoint")
        raise RuntimeError("an entrypoint ran")

    return workflow


class _Model2(BaseModel):
    """A pydantic state: its nodes carry input mappers."""

    y: int = 0


def _sequence() -> Any:
    builder: StateGraph[State] = StateGraph(State)
    builder.add_sequence([("a", body), ("b", body), ("c", body)])
    builder.add_edge(START, "a")
    builder.add_edge("c", END)
    return builder.compile()


def _deferred_join() -> Any:
    builder: StateGraph[State] = StateGraph(State)
    builder.add_node("a", body)
    builder.add_node("b", body)
    builder.add_node("c", body, defer=True)
    builder.add_edge(START, "a")
    builder.add_edge(START, "b")
    builder.add_edge(["a", "b"], "c")
    builder.add_edge("c", END)
    return builder.compile()


class _In(TypedDict):
    x: int


class _Out(TypedDict):
    items: Annotated[list[Any], operator.add]


class _Private(TypedDict):
    p: int


class _Context(TypedDict):
    user: str


def _schemas() -> Any:
    def private_body(state: _Private) -> Any:
        BODIES.append("a private-state body")
        raise RuntimeError("a private-state body ran")

    builder = StateGraph(State, context_schema=_Context, input_schema=_In, output_schema=_Out)
    builder.add_node("a", body)
    builder.add_node("p", private_body)
    builder.add_edge(START, "a")
    builder.add_edge("a", "p")
    builder.add_edge("p", END)
    return builder.compile()


def _store_and_cache() -> Any:
    from langgraph.cache.memory import InMemoryCache
    from langgraph.store.memory import InMemoryStore

    builder = _linear(cache_policy=CachePolicy(), retry_policy=RetryPolicy(max_attempts=2))
    return builder.compile(store=InMemoryStore(), cache=InMemoryCache())


def _command_destinations() -> Any:
    from langgraph.types import Command

    def command_router(state: Any) -> Command[Any]:
        BODIES.append("a Command node")
        raise RuntimeError("a Command node ran")

    builder: StateGraph[State] = StateGraph(State)
    builder.add_node("a", command_router, destinations=("b", END))
    builder.add_node("b", body)
    builder.add_edge(START, "a")
    builder.add_edge("b", END)
    return builder.compile()


def _two_deep() -> Any:
    child = _mounting(_linear().compile(), name="grand")
    return _mounting(child, name="child")


def _node_defaults() -> Any:
    builder = _linear()
    set_node_defaults: Any = getattr(builder, "set_node_defaults")  # noqa: B009 - a 1.2 API
    set_node_defaults(retry_policy=RetryPolicy(max_attempts=4), cache_policy=CachePolicy())
    return builder.compile()


def _managed() -> Any:
    return _one(body, name="a", state=_ManagedState).compile()


class _ManagedState(TypedDict, total=False):
    """A state holding LangGraph's two managed values."""

    x: int
    last: IsLastStep
    left: RemainingSteps


def _named_after_compile() -> Any:
    graph = _linear().compile()
    graph.name = "My Graph"
    return graph


def _reducers() -> Any:
    class Reducers(TypedDict, total=False):
        a: Annotated[list[str], operator.add]
        b: Annotated[dict[str, Any], operator.or_]
        c: Annotated[int, operator.add]

    return _one(body, state=Reducers).compile()


def _string_error_handler() -> Any:
    builder: StateGraph[State] = StateGraph(State)
    builder.add_node("h", body)
    add_node: Any = builder.add_node
    add_node("a", body, error_handler="h")
    builder.add_edge(START, "a")
    builder.add_edge("a", END)
    builder.add_edge("h", END)
    return builder.compile()


def _builds(make: Callable[[], Any]) -> Callable[[], bool]:
    """Whether the line builds the shape — the census's own test (PD-085 §16 N4: the counts differ
    by line as shapes build or do not)."""

    def where() -> bool:
        try:
            make()
        except Exception:  # noqa: BLE001 - a shape the line does not build is not built here
            return False
        return True

    return where


def _error_handler() -> Any:
    def handler(state: Any, error: Any = None) -> Any:
        BODIES.append("an error handler")
        raise RuntimeError("an error handler ran")

    return _one(body, name="a", error_handler=handler).compile()


def _react_hooks() -> Any:
    def hook(state: Any) -> Any:
        BODIES.append("a model hook")
        raise RuntimeError("a model hook ran")

    return _react(pre_model_hook=hook, post_model_hook=hook, version="v2")


def _react_mounted() -> Any:
    return _mounting(_react(name="worker"), name="worker", state=MessagesState)


def _tool_node() -> Any:
    from langgraph.prebuilt import ToolNode

    return _one(ToolNode([_lookup()]), name="tools").compile()


def has_prebuilt() -> bool:
    try:
        import langgraph.prebuilt  # noqa: F401
    except ImportError:
        return False
    return True


#: The stock shapes, by the record's label: a builder each, and whether the line builds it.
STOCK: dict[str, tuple[Callable[[], Any], Callable[[], bool]]] = {}


def _always() -> bool:
    return True


def _stock(label: str, make: Callable[[], Any], where: Callable[[], bool] = _always) -> None:
    STOCK[label] = (make, where)


_stock("stock compile (with a reducer channel)", lambda: _linear().compile())
_stock("with_config(recursion_limit=9)", lambda: _linear().compile().with_config(recursion_limit=9))
_stock(
    "with_config(tags, metadata, run_name, configurable)",
    lambda: (
        _linear()
        .compile()
        .with_config(tags=["t"], metadata={"k": 1}, run_name="r", configurable={"thread_id": "1"})
    ),
)
_stock(
    "interrupt_before=['a'], interrupt_after='*'",
    lambda: _linear().compile(interrupt_before=["a"], interrupt_after="*"),
)
_stock("branch with path_map", lambda: _branch(path_map=True))
_stock("branch with a Literal hint", lambda: _branch(path_map=False))
_stock("destinations= dict", _destinations)
_stock("Send router", _send_router)
_stock("node metadata (plain)", _metadata)
_stock("parent, child checkpointer=None", lambda: _mounting(_linear().compile(checkpointer=None)))
_stock("parent, child checkpointer=False", lambda: _mounting(_linear().compile(checkpointer=False)))
_stock("hand-built Pregel with interrupt gates and a saver", _hand_built)
_stock("@entrypoint", lambda: _entrypoint())
_stock("create_react_agent", lambda: _react(), has_prebuilt)
_stock("ToolNode node", _tool_node, has_prebuilt)
_stock("hand-built Pregel, node chaining two .do() steps", _two_steps)
_stock("stock compile with InMemorySaver", lambda: _linear().compile(checkpointer=InMemorySaver()))
_stock("@entrypoint with InMemorySaver", lambda: _entrypoint(saver=True))
_stock("pydantic state (node mappers)", lambda: _one(body, state=_Model2).compile())
_stock("MessagesState (add_messages key)", lambda: _one(body, state=MessagesState).compile())
_stock("async node with timeout=", lambda: _one(async_body, name="a", timeout=1.5).compile())
_stock("add_sequence", _sequence)
_stock("join into a deferred node", _deferred_join)
_stock("input/output/context schemas and a private-state node", _schemas)
_stock("store, cache, CachePolicy(), RetryPolicy()", _store_and_cache)
_stock(
    "a list of two RetryPolicy",
    lambda: _linear(
        retry_policy=[RetryPolicy(max_attempts=2), RetryPolicy(max_attempts=3)]
    ).compile(),
)
_stock("Command node, destinations=('b', END)", _command_destinations)
_stock("stock mounts, two levels deep", _two_deep)
_stock(
    "interrupt_before='*'", lambda: _linear().compile(interrupt_before="*", interrupt_after=["a"])
)
_stock("set_node_defaults(retry_policy, cache_policy)", _node_defaults, _builds(_node_defaults))
_stock("IsLastStep and RemainingSteps keys", _managed)
_stock("graph.name set after compile()", _named_after_compile)
_stock("reducers over list[str], dict and int", _reducers)
_stock("create_react_agent v2 with pre/post model hooks", _react_hooks, has_prebuilt)
_stock("a create_react_agent graph mounted as a node", _react_mounted, has_prebuilt)
_stock("@entrypoint beside a @task with policies", lambda: _entrypoint(task=True))
_stock("node with error_handler=<function>", _error_handler, _builds(_error_handler))
_stock(
    "node with error_handler=<a node name>", _string_error_handler, _builds(_string_error_handler)
)
_stock("hand-built Pregel, NodeBuilder.meta tags", lambda: _meta_pregel("t1", "t2"))
_stock("hand-built Pregel, NodeBuilder.meta tags and metadata", lambda: _meta_pregel("t", k="v"))
_stock(
    "StateGraph node with CachePolicy() and RetryPolicy()",
    lambda: _linear(cache_policy=CachePolicy(), retry_policy=RetryPolicy()).compile(),
)
_stock(
    "StateGraph node with CachePolicy(ttl=60) and a list of two RetryPolicy",
    lambda: _linear(
        cache_policy=CachePolicy(ttl=60), retry_policy=[RetryPolicy(), RetryPolicy(max_attempts=2)]
    ).compile(),
)

#: The stock shape the gate declined before this card and declines as before, with the opening of
#: its reason: a root schema with a reducer (route 5).
DECLINED_AS_BEFORE: dict[str, tuple[Callable[[], Any], str]] = {
    "root reducer Annotated[list, operator.add]": (
        lambda: _one(body, state=Annotated[list[Any], operator.add]).compile(),
        "the compiled graph declares a '__root__' channel",
    ),
}

#: The stock shape the gate declined before and after this card with route 2's reason — "the
#: subgraph at 'sub' binds the user-defined checkpointer builtins:bool" — and admits since EX-34,
#: which admits the literal ``True`` by identity, as INTROSPECTION-SPEC §1 rule 3 names it one of
#: the substrate's own values (DEC-44 §3.3): a mounted child compiled with ``checkpointer=True``.
DRAWN_SINCE_EX_34: dict[str, Callable[[], Any]] = {
    "parent, child checkpointer=True": lambda: _mounting(_linear().compile(checkpointer=True)),
}


# ── PD-085 §2.3: bound objects, decided by the (b) ``langgraph`` column ────────────────────────


def _two(state: Any, extra: Any) -> Any:
    BODIES.append("a partial body")
    raise RuntimeError("a partial body ran")


class _AuthorRunnable(Runnable[Any, Any]):
    """An author ``Runnable`` with no extra members."""

    def invoke(self, input: Any, config: Any = None, **kwargs: Any) -> Any:
        BODIES.append("an author runnable")
        raise RuntimeError("an author runnable ran")


class _GetattrRunnable(_AuthorRunnable):
    """An author ``Runnable`` whose ``__getattr__`` answers every missing name."""

    def __getattr__(self, name: str) -> Any:
        raise AttributeError(name)


class _ToolsRunnable(_AuthorRunnable):
    """An author ``Runnable`` with a ``tools_by_name`` property."""

    @property
    def tools_by_name(self) -> Any:
        return {}


def _prompt() -> Any:
    from langchain_core.prompts import ChatPromptTemplate

    return ChatPromptTemplate.from_messages([("user", "{x}")])


def _lambda() -> Any:
    def step(x: Any) -> Any:
        BODIES.append("a lambda")
        raise RuntimeError("a lambda ran")

    return RunnableLambda(step)


#: Each row of PD-085 §2.3's table — what the node is bound to — and whether the (b)
#: ``langgraph`` column admits it: a function, an ``async`` function, a ``functools.partial``,
#: a ``ToolNode`` and a compiled child are admitted; every LangChain runnable object, and every
#: author runnable whose class the module-name test does not read as LangGraph's (DEC-44 §3.7),
#: is declined, on every line.
BOUND_OBJECTS: dict[str, tuple[Callable[[], Any], bool, Callable[[], bool]]] = {
    "a function": (lambda: body, True, _always),
    "an async function": (lambda: async_body, True, _always),
    "a functools.partial": (lambda: functools.partial(_two, extra=1), True, _always),
    "a ToolNode": (
        lambda: __import__("langgraph.prebuilt", fromlist=["ToolNode"]).ToolNode([_lookup()]),
        True,
        has_prebuilt,
    ),
    "a compiled child": (lambda: _linear().compile(), True, _always),
    "RunnableLambda(fn)": (_lambda, False, _always),
    "RunnableLambda | RunnableLambda": (lambda: _lambda() | _lambda(), False, _always),
    "RunnableParallel": (lambda: RunnableParallel(left=_lambda(), right=_lambda()), False, _always),
    "a chat model": (lambda: _Model(responses=["x"]), False, _always),
    "prompt | model": (lambda: _prompt() | _Model(responses=["x"]), False, _always),
    "model.bind(...)": (lambda: _Model(responses=["x"]).bind(stop=["x"]), False, _always),
    "an author Runnable": (_AuthorRunnable, False, _always),
    "an author Runnable with a tools_by_name property": (_ToolsRunnable, False, _always),
    "an author Runnable with __getattr__": (_GetattrRunnable, False, _always),
    "RunnableBinding(bound=<author with the property>)": (
        lambda: RunnableBinding(bound=_ToolsRunnable(), kwargs={}),
        False,
        _always,
    ),
}


def bound_graph(row: str) -> Any:
    """A one-node ``StateGraph`` whose node is bound to the row's object (an ``async`` row's
    node too)."""
    make, _admitted, _where = BOUND_OBJECTS[row]
    return _one(make(), name="n").compile()


def stock(label: str) -> Any:
    """The stock shape ``label``, freshly built."""
    make, _where = STOCK[label]
    return make()


def built_here() -> list[str]:
    """The stock shapes this line builds."""
    return [label for label, (_make, where) in STOCK.items() if where()]
