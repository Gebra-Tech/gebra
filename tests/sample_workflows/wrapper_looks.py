"""What a stock wrapper has run, or never ends, for §6's wrapper walk: one case to a process.

Asked for a wrapper member it lacks, a fallback or a binding of langchain-core's looks at the
callable the runnable it holds is made of. Two of the outcomes are worth something in an interpreter
of their own alone, which is why this module is run as well as imported::

    python -m tests.sample_workflows.wrapper_looks CASE

* **A deferred annotation**, from CPython 3.14 on: the interpreter evaluates it once, in the scope it
  was written in, and keeps what that gave, so only the first look in a process runs a call written
  there. This module has no ``from __future__ import annotations``, under which the annotation would
  be text.
* **A wrapper made to hold itself**: a walk of it that does not end would hold the suite. The parent
  gives each child a time to end in.

A case prints one JSON object on one line. Every body raises, and records in
``sentinel_graph.TRIPPED``.
"""

import functools
import json
import sys
from collections.abc import Callable, Iterator
from typing import Any, Final

from langchain_core.runnables import ConfigurableField, RunnableLambda
from langgraph.graph import END, START, StateGraph
from typing_extensions import TypedDict

import gebra
from tests.sample_workflows import sentinel_graph
from tests.sample_workflows.sentinel_reads import (
    READS,
    as_a_step,
    body,
    in_assign,
    reads_answer,
    watched,
)

# ── where a wrapper stands ───────────────────────────────────────────────────────────────


class _State(TypedDict):
    question: str


def _as_a_graphs_node(held: Any) -> Any:
    """``held`` as the one node of a compiled graph."""
    graph: Any = StateGraph(_State)
    graph.add_node("holds", held)
    graph.add_edge(START, "holds")
    graph.add_edge("holds", END)
    return graph.compile()


#: Where a wrapper is walked, and the node ids there: an assign's branch, which ``ir_version`` 1.2
#: makes a node, and a chain's step and a graph's node, where one was walked before.
WRAPPED_AT: Final[dict[str, tuple[Callable[[Any], Any], tuple[str, ...]]]] = {
    "assign-root": (in_assign, ("%assign[held]",)),
    "assign-step": (
        lambda held: as_a_step(in_assign(held)),
        ("%seq[0]", "%seq[1]", "%seq[1]/%assign[held]"),
    ),
    "chain-step": (as_a_step, ("%seq[0]", "%seq[1]")),
    "graph-node": (_as_a_graphs_node, ("holds",)),
}


def nodes_at(place: str, *children: str) -> tuple[str, ...]:
    """The node ids of the document with a wrapper of these ``children`` at ``place``; a graph's node
    is one node, whatever is bound to it."""
    _, nodes = WRAPPED_AT[place]
    if place == "graph-node":
        return nodes
    return (*nodes, *(f"{nodes[-1]}/{child}" for child in children))


# ── an annotation evaluated in its own scope ─────────────────────────────────────────────


def annotated_in_its_own_scope() -> Any:
    """A function whose annotation calls one local to it, whose name this module does not hold."""

    def local(tag: str) -> type:
        watched(f"annotation.local({tag!r})")
        return dict

    def annotated(value: local("own scope")) -> Any:  # type: ignore[valid-type]
        return body(value)

    return annotated


#: How that function is wrapped, and the segments of the wrapper's own children.
WRAPPERS: Final[dict[str, tuple[Callable[[Any], Any], tuple[str, ...]]]] = {
    "fallback": (
        lambda function: RunnableLambda(function).with_fallbacks([RunnableLambda(body)]),
        ("%fallback[0]", "%fallback[1]"),
    ),
    "configuration": (
        lambda function: RunnableLambda(function).with_config(run_name="held"),
        ("%bind[0]",),
    ),
    "none": (RunnableLambda, ()),
}


def _in_its_own_scope(wrapper: str, place: str) -> dict[str, Any]:
    """What the annotation ran in one extraction, and, the control, when it is read by hand after."""
    function = annotated_in_its_own_scope()
    wrap, _ = WRAPPERS[wrapper]
    put, _ = WRAPPED_AT[place]
    workflow = put(wrap(function))
    with reads_answer():
        envelope = gebra.extract(workflow)
    out: dict[str, Any] = {
        "nodes": [node.id for node in envelope.ir.nodes],
        "evaluated": [list(read) for read in READS],
    }
    with reads_answer():
        assert set(function.__annotations__) == {"value", "return"}
    return out | {"by_hand": [what for what, _ in READS]}


# ── a wrapper made to hold itself ────────────────────────────────────────────────────────


def _a_binding() -> Iterator[Any]:
    one: Any = RunnableLambda(body).bind(k=1)
    yield one
    vars(one)["bound"] = one
    yield one


def _a_configurable_runnable() -> Iterator[Any]:
    one: Any = RunnableLambda(body).bind(k=1)
    one = one.configurable_fields(kwargs=ConfigurableField(id="kwargs"))
    yield one
    vars(one)["default"] = one
    yield one


def _a_fallback() -> Iterator[Any]:
    one: Any = RunnableLambda(body).with_fallbacks([RunnableLambda(body)])
    yield one
    vars(one)["runnable"] = one
    yield one


def _two_bindings() -> Iterator[Any]:
    one: Any = RunnableLambda(body).bind(k=1)
    other: Any = RunnableLambda(body).bind(k=2)
    yield one
    vars(one)["bound"], vars(other)["bound"] = other, one
    yield one


def _a_fallback_and_a_binding() -> Iterator[Any]:
    one: Any = RunnableLambda(body).with_fallbacks([RunnableLambda(body)])
    yield one
    other = one.bind(k=1)
    vars(one)["runnable"], vars(one)["fallbacks"] = other, [other]
    yield one


#: Stock wrappers, each given first as it was built and then holding itself, or another that holds it.
HOLDING_THEMSELVES: Final[dict[str, Callable[[], Iterator[Any]]]] = {
    "a-binding": _a_binding,
    "a-configurable-runnable": _a_configurable_runnable,
    "a-fallback": _a_fallback,
    "two-bindings": _two_bindings,
    "a-fallback-and-a-binding": _a_fallback_and_a_binding,
}


def _holding_itself(shape: str) -> dict[str, Any]:
    """What an extraction gives of the wrapper as an assign's branch, as it was built and after."""
    put, _ = WRAPPED_AT["assign-step"]
    given = HOLDING_THEMSELVES[shape]()
    out: dict[str, Any] = {}
    for moment in ("as_built", "holding_itself"):
        workflow = put(next(given))
        try:
            envelope = gebra.extract(workflow)
        except RecursionError as error:
            out[moment] = type(error).__name__
        else:
            out[moment] = [node.id for node in envelope.ir.nodes]
    return out


# ── the cases ────────────────────────────────────────────────────────────────────────────

CASES: Final[dict[str, Callable[[], dict[str, Any]]]] = {
    **{
        f"own-scope-{wrapper}-{place}": functools.partial(_in_its_own_scope, wrapper, place)
        for wrapper in WRAPPERS
        for place in WRAPPED_AT
    },
    **{
        f"holds-itself-{shape}": functools.partial(_holding_itself, shape)
        for shape in HOLDING_THEMSELVES
    },
}


if __name__ == "__main__":
    name = sys.argv[1]
    print(json.dumps({"case": name, **CASES[name](), "ran": sentinel_graph.TRIPPED}))
