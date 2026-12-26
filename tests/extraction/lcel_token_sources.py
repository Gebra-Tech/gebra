"""The sources of EX-25's format-migration pairs — read alike by the released 0.2.0 and this line.

DEC-40 §3.7 and IR-SPEC §5.3: a source whose chain holds a ``RunnableAssign`` or a
``RunnableEach`` as a child re-extracts under ``ir_version`` 1.2 with new ids beneath the frame's
child — a format migration, the frame's child keeping its id; a whole object the 1.0/1.1 emitter
refused at the root — a ``leaf``, an ``assign`` or ``each`` root — gets a first document, never a
pair. ``tests/extraction/lcel_tokens_0_2_0.json`` holds what the released ``gebra`` 0.2.0 (from
PyPI) wrote for each source here, taken in a scratch environment that loads this very file by its
path, so both sides read the same function objects' sources; ``test_lcel_tokens.py`` extracts
them again and asserts the pairs.

Self-contained on purpose: it imports nothing of the repository, so the released wheel can load
it. Model-free, so every document is the same on every cell of the tested matrix (a prompt's
digest reads its template text; no ``config_digest`` is written). Every body raises; building a
source runs nothing (compiling the one ``StateGraph`` constructs it, never runs it).
"""

from collections.abc import Callable
from typing import Any

from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables import Runnable, RunnableLambda, RunnablePassthrough
from langgraph.graph import END, START, StateGraph
from typing_extensions import TypedDict


class PairSourceError(RuntimeError):
    """Raised by every body here, should anything ever run one."""


def gather(value: Any) -> Any:
    raise PairSourceError("gather ran — extraction must never invoke a runnable")


def enrich(value: Any) -> Any:
    raise PairSourceError("enrich ran — extraction must never invoke a runnable")


def render(value: Any) -> Any:
    raise PairSourceError("render ran — extraction must never invoke a runnable")


def finish(value: Any) -> Any:
    raise PairSourceError("finish ran — extraction must never invoke a runnable")


class Probe(TypedDict, total=False):
    question: str


def answer_node(state: Probe) -> Probe:
    raise PairSourceError("answer_node ran — extraction must never call a node")


def prompt() -> Runnable[Any, Any]:
    return ChatPromptTemplate.from_messages(
        [("system", "Answer from the context."), ("human", "{question}")]
    )


def compiled_graph() -> Any:
    builder = StateGraph(Probe)
    builder.add_node("answer_node", answer_node)
    builder.add_edge(START, "answer_node")
    builder.add_edge("answer_node", END)
    return builder.compile()


def assign_child() -> Runnable[Any, Any]:
    """The RAG idiom: an assign whose branch is a prompt and a parser, as a chain's middle step."""
    return (
        RunnableLambda(gather)
        | RunnablePassthrough.assign(answer=prompt() | StrOutputParser())
        | RunnableLambda(finish)
    )


def runnable_assign_child() -> Runnable[Any, Any]:
    """``Runnable.assign()``: a sequence whose last step is the assign."""
    return RunnableLambda(gather).assign(extra=RunnableLambda(enrich))


def each_child() -> Runnable[Any, Any]:
    """A ``RunnableEach`` as a chain's last step, its bound a lambda."""
    return RunnableLambda(gather) | RunnableLambda(render).map()


def each_binding_child() -> Runnable[Any, Any]:
    """A ``RunnableEach`` whose ``.bind()`` sits inside its child — a binding over a lambda."""
    return RunnableLambda(gather) | RunnableLambda(render).map().bind(stop=["\n"])


def graph_child() -> Runnable[Any, Any]:
    """A compiled graph as a chain step: one node in both documents, disclosed from 1.2."""
    graph: Runnable[Any, Any] = compiled_graph()
    return RunnableLambda(gather) | graph


def passthrough_root() -> Runnable[Any, Any]:
    """A bare passthrough: refused by 0.2.0 at the root, ``%leaf[0]`` from 1.2."""
    return RunnablePassthrough()


def prompt_root() -> Runnable[Any, Any]:
    """A bare prompt template: refused by 0.2.0 at the root, ``%leaf[0]`` with its digest."""
    return prompt()


def assign_root() -> Runnable[Any, Any]:
    """A bare assign: refused by 0.2.0 at the root, the ``assign`` frame from 1.2."""
    return RunnablePassthrough.assign(answer=prompt() | StrOutputParser())


def each_root() -> Runnable[Any, Any]:
    """A bare each: refused by 0.2.0 at the root, the ``each`` frame from 1.2."""
    return RunnableLambda(render).map()


#: name → the source. The first five are pairs; the last four 0.2.0 refused at the root.
SOURCES: dict[str, Callable[[], Runnable[Any, Any]]] = {
    "assign-child": assign_child,
    "runnable-assign-child": runnable_assign_child,
    "each-child": each_child,
    "each-binding-child": each_binding_child,
    "graph-child": graph_child,
    "passthrough-root": passthrough_root,
    "prompt-root": prompt_root,
    "assign-root": assign_root,
    "each-root": each_root,
}
