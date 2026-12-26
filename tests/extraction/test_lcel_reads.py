"""What ``gebra.extract()`` reads of an author's objects where the 1.2 tokens reach (DEC-51).

The ``assign``, ``each`` and ``leaf`` tokens (DEC-40 §3.5) bring objects to the contract walk, the
digests and the §5 walk that every earlier release refused at the root, or left unread inside an
assign or an each. This module pins three things about those positions.

1. **A read that raises** (DEC-51 §3.1): the exception leaves ``gebra.extract()`` as it was raised —
   the instance itself — after one read, made by the function the position names, with nothing of a
   later object read after it. Each position has a twin whose read answers, and the document it
   gives. The positions every release reads already are held to the same outcome.
2. **What another sentence, or no exception of the author's, answers**: a tool's schema and a
   model's field that cannot be read; a ``__dict__`` or a type's ``model_fields`` that raises
   ``AttributeError``, and so an annotation evaluated for a fallback; a ``__class__`` that is no
   class, or raises ``AttributeError``; the hooks of an assign mapper's keys and of the mapping that
   holds them; what langchain-core's look at a wrapped callable evaluates and runs, and a wrapper
   made to hold itself; a contract set by hand around a value the resolution refuses.
3. **A value whose class is the author's, brought to a digest there**: an ``Enum`` member, a member
   that stores nothing, a value whose ``__class__`` raises — in a model's field and in a static
   message's content, at five positions — is written as at the positions the digests always read,
   and none of its code runs over ``gebra.extract()`` and ``graph_version()``.

The workflows stand in :mod:`tests.sample_workflows.sentinel_reads`; those that need an interpreter
of their own — an annotation it evaluates once, a wrapper that holds itself — in
:mod:`tests.sample_workflows.wrapper_looks`; the class hooks a type check asks, which only a process
of their own can hold apart, in ``test_class_hooks.py``.
"""

from __future__ import annotations

import enum
import functools
import inspect
import json
import operator
import subprocess
import sys
import unicodedata
from abc import ABC
from collections.abc import Callable, Iterator, Mapping
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Any, Final, get_type_hints

import pytest
from langchain_core.messages import HumanMessage
from langchain_core.output_parsers import BaseOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables import Runnable, RunnableLambda, RunnablePassthrough
from langgraph.graph import END, START, StateGraph
from pydantic import SecretStr, ValidationError
from pydantic.version import VERSION as PYDANTIC_VERSION
from pydantic_core import PydanticSerializationError
from typing_extensions import TypedDict

import gebra
from gebra.annotations.contract import NodeContract
from gebra.extraction import ExtractionEnvelope
from gebra.extraction.digests import UNREPRESENTABLE
from tests.sample_workflows import schema_value_shapes as schema_shapes
from tests.sample_workflows import sentinel_digests as sd
from tests.sample_workflows import sentinel_graph as sg
from tests.sample_workflows import sentinel_lcel as sl
from tests.sample_workflows import sentinel_reads as sr
from tests.sample_workflows import wrapper_looks as wl
from tests.sample_workflows.conformance import ConformanceSentinelError

if TYPE_CHECKING:
    from decimal import Decimal

#: The function that asks an object for §6's wrapper members, as a watched read names it.
_WALKS_READ: Final = "extraction/contracts.py:_inward"

#: The ledgers a body, or a sentinel of the digest path, records in before it raises.
LEDGERS: Final[tuple[list[str], ...]] = (sg.TRIPPED, sd.TRIPPED, sl.TRIPPED)


@pytest.fixture(autouse=True)
def _ledgers() -> Iterator[None]:
    """Every test starts with empty ledgers, and none is left with a record."""
    for ledger in LEDGERS:
        ledger.clear()
    sr.READS.clear()
    sr.LATER.clear()
    yield
    assert [list(ledger) for ledger in LEDGERS] == [[], [], []]


def ids(envelope: ExtractionEnvelope) -> tuple[str, ...]:
    return tuple(node.id for node in envelope.ir.nodes)


ROOT: Final = Path(__file__).resolve().parents[2]

#: How long a case in an interpreter of its own is given, many times what one takes.
SECONDS: Final = 120


def _in_its_own_interpreter(name: str) -> dict[str, Any]:
    """One case of :mod:`tests.sample_workflows.wrapper_looks`, or why there is no outcome."""
    try:
        done = subprocess.run(
            [sys.executable, "-m", "tests.sample_workflows.wrapper_looks", name],
            cwd=ROOT,
            capture_output=True,
            text=True,
            check=False,
            timeout=SECONDS,
        )
    except subprocess.TimeoutExpired:
        return {"failed": f"{name} did not end in {SECONDS} seconds"}
    if done.returncode != 0:
        return {"failed": f"{name} ended with {done.returncode}: {done.stderr}"}
    printed: dict[str, Any] = json.loads(done.stdout)
    return printed


@pytest.fixture(scope="module")
def outcomes() -> Mapping[str, dict[str, Any]]:
    """Every case this interpreter has an outcome for: it defers an annotation from 3.14 on."""
    names = [name for name in wl.CASES if sys.version_info >= (3, 14) or "own-scope" not in name]
    with ThreadPoolExecutor(max_workers=8) as pool:
        return dict(zip(names, pool.map(_in_its_own_interpreter, names), strict=True))


# ── 1. a read that raises ────────────────────────────────────────────────────────────────

POSITIONS: Final[dict[str, sr.Position]] = {**sr.NEWLY_READ, **sr.ALREADY_READ}


def test_what_a_watched_read_raises_is_no_kin_of_a_sentinel() -> None:
    """What leaves can only be the armed instance: neither class is a sentinel's base or subclass,
    neither is a ``RuntimeError``, and the one raised where a tool stands is no ``Exception``."""
    sentinels = (
        sg.SentinelExecutedError,
        sd.DigestSentinelError,
        schema_shapes.SchemaValueSentinelError,
        ConformanceSentinelError,
    )
    for raised in (sr.AuthorReadError, sr.AuthorReadInterrupt):
        assert not issubclass(raised, RuntimeError)
        for sentinel in sentinels:
            assert not issubclass(raised, sentinel)
            assert not issubclass(sentinel, raised)
    assert not issubclass(sr.AuthorReadInterrupt, Exception)


def test_every_position_that_holds_a_tool_raises_what_no_catch_takes() -> None:
    """The tool-carried tier catches ``Exception`` around a schema's own calls, so an ``Exception``
    raised where a tool stands could be absorbed by it and show nothing."""
    holding = {name for name in POSITIONS if "tool" in name}
    assert holding == {name for name, position in POSITIONS.items() if position.interrupt}
    assert len(holding) == 25


@pytest.mark.parametrize("name", list(POSITIONS))
def test_what_a_read_raises_leaves_the_extraction_as_it_was_raised(name: str) -> None:
    """DEC-51 §3.1 and §3.3: the instance made before the extraction is the one that leaves it,
    after one read, made by the function named; no body ran, and the ledgers are read after it."""
    position = POSITIONS[name]
    workflow = position.build()
    raised = sr.AuthorReadInterrupt if position.interrupt else sr.AuthorReadError
    armed = raised("a read of an author's object")

    with pytest.raises(raised) as caught, sr.reads_raise(armed):
        gebra.extract(workflow)

    assert caught.value is armed
    assert sr.READS == [(position.what, position.readers[0])]
    assert [list(ledger) for ledger in LEDGERS] == [[], [], []]


@pytest.mark.parametrize("name", list(POSITIONS))
def test_the_same_read_answering_gives_the_document(name: str) -> None:
    """The non-raising twin of each position: the read is made, by the functions named in their
    order, and the document is the one the position states."""
    position = POSITIONS[name]
    workflow = position.build()

    with sr.reads_answer():
        envelope = gebra.extract(workflow)

    assert ids(envelope) == position.nodes
    assert {what for what, _ in sr.READS} == {position.what}
    assert tuple(dict.fromkeys(reader for _, reader in sr.READS)) == position.readers
    if position.reads is not None:
        assert len(sr.READS) == position.reads


@pytest.mark.parametrize("name", list(sr.LATER_WORKFLOWS))
def test_nothing_of_a_later_object_is_read_after_the_raise(name: str) -> None:
    """DEC-51 §5 row 27 (e): the raise ends the extraction, so a tool that stands after the raising
    object is not read at all — and, the control, is read in the twin that answers."""
    build, nodes = sr.LATER_WORKFLOWS[name]
    armed = sr.AuthorReadInterrupt("a read of an author's object")
    raising, twin = build(), build()

    with pytest.raises(sr.AuthorReadInterrupt) as caught, sr.reads_raise(armed):
        gebra.extract(raising)
    assert caught.value is armed
    assert len(sr.READS) == 1
    assert sr.LATER == []
    assert [list(ledger) for ledger in LEDGERS] == [[], [], []]

    with sr.reads_answer():
        envelope = gebra.extract(twin)
    assert ids(envelope) == nodes
    assert ("func", "extraction/contracts.py:_inward") in sr.LATER


class _State(TypedDict):
    question: str


def _bound_to_a_node(chain: Any) -> Any:
    """``chain`` as the one node of a graph's builder."""
    graph: Any = StateGraph(_State)
    graph.add_node("holds", chain)
    graph.add_edge(START, "holds")
    graph.add_edge("holds", END)
    return graph


#: Where a graph holds the chain, and the node ids of its document.
IN_A_GRAPH: Final[dict[str, tuple[Callable[[Any], Any], tuple[str, ...]]]] = {
    "builder": (_bound_to_a_node, ("holds",)),
    "compiled": (lambda chain: _bound_to_a_node(chain).compile(), ("holds",)),
    "mounted": (lambda chain: _bound_to_a_node(_bound_to_a_node(chain).compile()), ("holds",)),
}


@pytest.mark.parametrize("held", list(IN_A_GRAPH))
@pytest.mark.parametrize("name", [name for name in sr.NEWLY_READ if name.endswith("-step")])
def test_the_same_chain_bound_to_a_graphs_node_is_one_node_unread(name: str, held: str) -> None:
    """DEC-51 §3.3, §5 row 16: §5's walk starts from a chain handed over itself. Bound to a graph's
    node — of the graph handed over, compiled or not, or of one mounted in it — the chain is one
    node, and what stands in its frames is not read: nothing raises. The control is the chain."""
    position = sr.NEWLY_READ[name]
    put, nodes = IN_A_GRAPH[held]
    raised = sr.AuthorReadInterrupt if position.interrupt else sr.AuthorReadError
    armed = raised("a read of an author's object")
    chain = position.build()
    workflow = put(chain)

    with sr.reads_raise(armed):
        envelope = gebra.extract(workflow)
    assert ids(envelope) == nodes
    if held == "mounted":
        child = envelope.ir.nodes[0].subgraph
        assert child is not None
        assert tuple(node.id for node in child.nodes) == ("holds/holds",)
    assert sr.READS == []

    with pytest.raises(raised), sr.reads_raise(armed):
        gebra.extract(chain)


@pytest.mark.parametrize("place", ["root", "step"])
def test_a_passthroughs_callable_object_is_asked_for_no_wrapped_member(place: str) -> None:
    """A callable object that is neither a function nor a ``Runnable`` ends §6's walk where it
    stands, so ``__wrapped__`` is not asked of one a passthrough holds. The control is a lambda over
    the same object, whose source is sought through ``__wrapped__``."""
    passthrough = RunnablePassthrough(sr.CallableOfWatchedWrapper())
    workflow = passthrough if place == "root" else sr.as_a_step(passthrough)
    control = RunnableLambda(sr.CallableOfWatchedWrapper())
    with sr.reads_answer():
        gebra.extract(workflow)
    assert sr.READS == []

    with sr.reads_answer():
        gebra.extract(control)
    assert sr.READS == [("callable.__wrapped__", "extraction/lcel.py:_closure_source")]


@pytest.mark.parametrize("place", ["leaf-root", "assign-root", "assign-step"])
def test_a_types_order_of_bases_is_read_past_its_metaclass(place: str) -> None:
    """INTROSPECTION-SPEC §2 row 3: an object is a leaf by the order of its type's bases, read off
    the type itself. An author's metaclass that answers ``__mro__`` through a hook is not asked for
    it over the extraction. The control asks it by hand."""
    put, nodes = READ_AT[place]
    parser = sr.ParserOfWatchedOrder()
    workflow = put(parser)
    with sr.reads_answer():
        envelope = gebra.extract(workflow)
    assert sr.READS == []
    assert ids(envelope)[-1] == nodes[-1]

    with sr.reads_answer():
        assert BaseOutputParser in type(parser).__mro__
    assert sr.READS == [("type(parser).__mro__", "outside gebra")]


# ── 2. the outcomes another sentence gives ───────────────────────────────────────────────

#: The five positions an object is newly read at, how it comes to stand there, and the nodes its
#: contract is read for: an each held as a chain step has it read for the step as well, whose walk
#: follows ``bound``, as on every release.
READ_AT: Final[dict[str, tuple[Callable[[Any], Any], tuple[str, ...]]]] = {
    "leaf-root": (lambda held: held, ("%leaf[0]",)),
    "each-root": (sr.in_each, ("%each[0]",)),
    "each-step": (
        lambda held: sr.as_a_step(sr.in_each(held)),
        ("%seq[1]", "%seq[1]/%each[0]"),
    ),
    "assign-root": (sr.in_assign, ("%assign[held]",)),
    "assign-step": (lambda held: sr.as_a_step(sr.in_assign(held)), ("%seq[1]/%assign[held]",)),
}

#: The two calls on a tool's schema the tool-carried tier makes under a catch of ``Exception``: the
#: member's read (DEC-40 §4) and the model's rendering, which DEC-51 §3.1 leaves as found.
SCHEMA_READS: Final[dict[str, tuple[Callable[[], Any], str]]] = {
    "args-schema": (lambda: sr.ToolOfWatchedSchema(), "tool.args_schema"),
    "rendering": (lambda: sr.tool_over(sr.RenderedSchema), "schema.model_json_schema"),
}


@pytest.mark.parametrize("read", list(SCHEMA_READS))
@pytest.mark.parametrize("place", list(READ_AT))
def test_a_tools_schema_that_raises_an_exception_is_warned(place: str, read: str) -> None:
    """DEC-40 §4 and DEC-51 §3.1: ``tool-schema-unreadable`` at each node the tool's contract is
    read for, after one read for it, and the document is given."""
    put, nodes = READ_AT[place]
    make, what = SCHEMA_READS[read]
    workflow = put(make())

    with sr.reads_raise(sr.AuthorReadError("a tool's schema")):
        envelope = gebra.extract(workflow)

    assert sr.READS == [(what, "extraction/contracts.py:_tool_contribution")] * len(nodes)
    warned = [
        warning.node
        for warning in envelope.warnings
        if (warning.detail or {}).get("rule") == "tool-schema-unreadable"
    ]
    assert warned == list(nodes)
    assert set(nodes) <= set(ids(envelope))


@pytest.mark.parametrize("read", list(SCHEMA_READS))
@pytest.mark.parametrize("place", list(READ_AT))
def test_a_tools_schema_that_answers_is_not_warned(place: str, read: str) -> None:
    """The non-raising twin of the test above and the one below: the same reads, made by the
    same function, and no ``tool-schema-unreadable`` — with a slot where the schema has one."""
    put, nodes = READ_AT[place]
    make, what = SCHEMA_READS[read]

    with sr.reads_answer():
        envelope = gebra.extract(put(make()))

    assert set(sr.READS) == {(what, "extraction/contracts.py:_tool_contribution")}
    said = {(warning.detail or {}).get("rule") for warning in envelope.warnings}
    assert "tool-schema-unreadable" not in said
    held = {node.id: node.annotations for node in envelope.ir.nodes}
    for node in nodes:
        annotations = held[node]
        slot = None if annotations is None else annotations.args_schema
        assert (slot is not None) is (read == "rendering")


@pytest.mark.parametrize("read", list(SCHEMA_READS))
@pytest.mark.parametrize("place", list(READ_AT))
def test_a_tools_schema_that_raises_no_exception_leaves(place: str, read: str) -> None:
    """The tripwire at the same two calls: a ``BaseException`` that is no ``Exception`` is past the
    catch, and leaves as it was raised, after one read (DEC-51 §4)."""
    put, _ = READ_AT[place]
    make, what = SCHEMA_READS[read]
    workflow = put(make())
    armed = sr.AuthorReadInterrupt("a tool's schema")

    with pytest.raises(sr.AuthorReadInterrupt) as caught, sr.reads_raise(armed):
        gebra.extract(workflow)

    assert caught.value is armed
    assert sr.READS == [(what, "extraction/contracts.py:_tool_contribution")]
    assert [list(ledger) for ledger in LEDGERS] == [[], [], []]


@pytest.mark.parametrize("place", list(READ_AT))
def test_a_model_field_that_raises_attribute_error_is_the_absent_digest(place: str) -> None:
    """INTROSPECTION-SPEC §7.4 (e), which DEC-51 §3.1 leaves standing: a field read has no default,
    and its ``AttributeError`` is a field that cannot be read — no ``config_digest``, warned. Any
    other exception there leaves (the ``model`` rows above)."""
    put, nodes = READ_AT[place]
    node = nodes[-1]
    workflow = put(sr.WatchedModel(responses=["x"]))

    with sr.reads_raise(AttributeError("responses")):
        envelope = gebra.extract(workflow)

    assert sr.READS == [("model.responses", "extraction/digests.py:_config_input")]
    warned = [
        warning.node
        for warning in envelope.warnings
        if (warning.detail or {}).get("construct") == "model-field-unreadable"
    ]
    assert warned == [node]
    held = {one.id: one.annotations for one in envelope.ir.nodes}[node]
    assert held is None or held.config_digest is None
    twin = {one.id: one.annotations for one in gebra.extract(workflow).ir.nodes}[node]
    assert twin is not None and twin.config_digest is not None


@pytest.mark.parametrize("place", list(READ_AT))
def test_a_types_model_fields_that_raise_attribute_error_are_no_field(place: str) -> None:
    """``model_fields`` is asked of the type with a default, so an ``AttributeError`` there is a
    type of no field, as wherever a digest was read before: two models whose fields differ then have
    one ``config_digest``, and nothing is warned. Answering, the same two have two."""
    put, nodes = READ_AT[place]
    node = nodes[-1]
    models = [put(sr.ModelOfWatchedFields(responses=[text])) for text in ("x", "y")]

    with sr.reads_raise(AttributeError("model_fields")):
        raised = [gebra.extract(model) for model in models]
    assert set(sr.READS) == {("type(model).model_fields", "extraction/digests.py:_config_input")}
    answered = [gebra.extract(model) for model in models]

    fieldless = {_digest(envelope, node, "config_digest") for envelope in raised}
    whole = {_digest(envelope, node, "config_digest") for envelope in answered}
    assert (len(fieldless), len(whole)) == (1, 2)
    assert None not in fieldless | whole
    for envelope in raised:
        told = [(warning.detail or {}).get("construct") for warning in envelope.warnings]
        assert "model-field-unreadable" not in told


#: An object that carries a contract in its own dictionary, the name its ``__dict__`` read goes by,
#: and whether the contract is still found where that read raises ``AttributeError``.
CARRIERS: Final[dict[str, tuple[Callable[[], Any], str, bool]]] = {
    "model": (lambda: sr.ModelOfWatchedNamespace(responses=["x"]), "model.__dict__", True),
    "runnable": (lambda: sr.RunnableOfWatchedNamespace(), "runnable.__dict__", False),
}


@pytest.mark.parametrize(
    ("carrier", "place"),
    [
        *(("model", place) for place in READ_AT),
        *(("runnable", place) for place in list(READ_AT)[1:]),
    ],
)
def test_a_dictionary_that_raises_attribute_error_holds_no_contract(
    place: str, carrier: str
) -> None:
    """A contract is looked for in an object's ``__dict__``, asked for with a default, so an
    ``AttributeError`` there is no attached contract, as wherever one was read before. Of a pydantic
    model Python then asks pydantic's own ``__getattr__``, which answers with the model's
    dictionary, and the contract is found. An author's own ``Runnable`` is refused at the root, so
    it has no row there."""
    put, nodes = READ_AT[place]
    make, what, stands = CARRIERS[carrier]
    held = make()
    vars(held)["__gebra_contract__"] = NodeContract(input=("question",))
    workflow = put(held)

    with sr.reads_raise(AttributeError("__dict__")):
        raised = gebra.extract(workflow)
    assert set(sr.READS) == {(what, "annotations/contract.py:read_contract")}
    answered = gebra.extract(workflow)

    assert _digest(answered, nodes[-1], "input") == ("question",)
    assert _digest(raised, nodes[-1], "input") == (("question",) if stands else None)


# ── the annotations of a function a fallback wraps ───────────────────────────────────────

#: Every annotation of this module that is a call, when it is evaluated.
EVALUATED: Final[list[str]] = []


def _evaluated(what: str) -> type:
    EVALUATED.append(what)
    return object


def _annotated_with_a_typing_import(value: Decimal) -> Any:
    return sr.body(value)


def _annotated_with_a_call(value: _evaluated("a call")) -> Any:  # type: ignore[valid-type]
    return sr.body(value)


#: Where a fallback stands: beneath the two new frames, and as a chain's step, which every release
#: reads; and how often §6's walk asks it there — an each held as a step is walked for the step too.
FALLBACK_AT: Final[dict[str, tuple[Callable[[Any], Any], int]]] = {
    "chain-step": (sr.as_a_step, 1),
    "assign-root": (sr.in_assign, 1),
    "assign-step": (lambda held: sr.as_a_step(sr.in_assign(held)), 1),
    "each-root": (sr.in_each, 2),
    "each-step": (lambda held: sr.as_a_step(sr.in_each(held)), 2),
}


@pytest.mark.parametrize("place", list(FALLBACK_AT))
def test_a_function_a_fallback_wraps_has_its_annotations_evaluated(place: str) -> None:
    """Pinned as the tree gives it, where every release walks a fallback and here alike. §6's walk
    asks each node for its wrapper members. langchain-core answers one a ``RunnableWithFallbacks``
    lacks from the runnable it wraps, and evaluates the annotations of a function it finds so, to see
    whether it returns a ``Runnable``: an annotation that is a call runs, and one that names an
    import made for typing alone ends the extraction in ``NameError``. No body runs. The control
    is the same function under no fallback, whose annotations nothing evaluates."""
    put, times = FALLBACK_AT[place]

    EVALUATED.clear()
    called = put(_fallback(_annotated_with_a_call))
    assert EVALUATED == []
    gebra.extract(called)
    assert EVALUATED == ["a call"] * times
    with pytest.raises(NameError, match="Decimal"):
        gebra.extract(put(_fallback(_annotated_with_a_typing_import)))

    EVALUATED.clear()
    gebra.extract(put(RunnableLambda(_annotated_with_a_call)))
    gebra.extract(put(RunnableLambda(_annotated_with_a_typing_import)))
    assert EVALUATED == []


#: Quoted annotations that no evaluation takes, and what evaluating each raises.
UNEVALUATED: Final[dict[str, tuple[str, type[Exception]]]] = {
    "imported-for-typing-alone": ("Decimal", NameError),
    "no-expression": ("the question text", SyntaxError),
    "union-with-a-quoted-name": ("int | 'Decimal'", TypeError),
}


def _annotated_with(text: str) -> Any:
    """A function whose one annotation is quoted, which it holds as the text that was quoted."""

    def annotated(value: Any) -> Any:
        return sr.body(value)

    annotated.__annotations__ = {"value": text}
    return annotated


@pytest.mark.parametrize("annotation", list(UNEVALUATED))
@pytest.mark.parametrize("place", list(FALLBACK_AT))
def test_what_an_annotations_evaluation_raises_leaves_the_extraction_under_a_fallback(
    place: str, annotation: str
) -> None:
    """The test above over the annotations that cannot be evaluated: whichever error evaluating one
    raises leaves as it was raised, an ``AttributeError`` apart (the test below). The controls are
    the same function under a binding and under no wrapper: neither evaluates quoted text."""
    put, _ = FALLBACK_AT[place]
    text, error = UNEVALUATED[annotation]

    with pytest.raises(error):
        gebra.extract(put(_fallback(_annotated_with(text))))
    gebra.extract(put(RunnableLambda(_annotated_with(text)).bind(k=1)))
    gebra.extract(put(RunnableLambda(_annotated_with(text))))


def _returning(annotation: Any) -> Any:
    """A function whose return annotation is ``annotation``."""

    def returning(value: Any) -> Any:
        return sr.body(value)

    returning.__annotations__ = {"return": annotation}
    return returning


@pytest.mark.parametrize("annotation", [dict[str, Any], "dict[str, Any]"], ids=["object", "text"])
@pytest.mark.parametrize("place", list(wl.WRAPPED_AT))
def test_a_subscripted_built_in_as_a_return_annotation_ends_the_extraction_on_3_10(
    place: str, annotation: Any
) -> None:
    """Pinned as the tree gives it (open note PD-151). The annotation evaluates, and langchain-core
    then asks whether it names a ``Runnable`` class: CPython 3.10 takes a subscripted built-in for a
    class, which its own ``issubclass`` refuses, and a later one takes it for none. The control is
    the built-in itself, whose document is given on each."""
    put, _ = wl.WRAPPED_AT[place]
    nodes = wl.nodes_at(place, "%fallback[0]", "%fallback[1]")
    workflow = put(_fallback(_returning(annotation)))

    if sys.version_info < (3, 11):
        with pytest.raises(TypeError, match="arg 1 must be a class"):
            gebra.extract(workflow)
    else:
        assert ids(gebra.extract(workflow)) == nodes
    assert ids(gebra.extract(put(_fallback(_returning(dict))))) == nodes


@gebra.contract(reads=["question"], writes=["answer"])
def _declared_and_annotated(value: functools.partial[Any]) -> Any:
    return sr.body(value)


@gebra.contract(reads=["question"], writes=["answer"])
def _declared_and_annotated_with_a_missing_name(value: functools.missing) -> Any:  # type: ignore[name-defined]
    return sr.body(value)


@pytest.mark.parametrize("place", list(FALLBACK_AT))
def test_an_annotation_that_names_a_missing_attribute_hides_the_contract_at_the_fallback(
    place: str,
) -> None:
    """Pinned as the tree gives it, where every release walks a fallback and here alike. An
    ``AttributeError`` out of the look above reads as a member the fallback lacks: §6's walk ends at
    it, and the contract of the function it wraps is not found for the fallback's node, nor for one
    whose walk passes through it. The function's own node keeps it. The twin is a function whose
    annotation can be evaluated."""
    put, _ = FALLBACK_AT[place]

    def declared(function: Any) -> list[str]:
        envelope = gebra.extract(put(_fallback(function)))
        return [
            node.id
            for node in envelope.ir.nodes
            if node.annotations is not None and node.annotations.input == ("question",)
        ]

    found = declared(_declared_and_annotated)
    assert len(found) > 1 and found[-1].endswith("%fallback[0]")
    assert declared(_declared_and_annotated_with_a_missing_name) == found[-1:]


def _annotated_and_unevaluated() -> Any:
    """A function whose annotation names an import made for typing alone, written where this
    module's own ``from __future__ import annotations`` does not reach: CPython 3.14 holds the
    annotation unevaluated, and an earlier interpreter would evaluate it at the definition."""
    space: dict[str, Any] = {"body": sr.body}
    source = "def typed(value: Decimal):\n    return body(value)\n"
    exec(compile(source, __file__, "exec", dont_inherit=True), space)  # noqa: S102
    return space["typed"]


@pytest.mark.skipif(sys.version_info < (3, 14), reason="annotations are deferred from 3.14 on")
@pytest.mark.parametrize("place", list(FALLBACK_AT))
def test_a_deferred_annotation_that_cannot_be_evaluated_ends_a_bindings_look_on_some_lines(
    place: str,
) -> None:
    """The same of a binding, on CPython 3.14 and the langchain-core lines whose
    ``RunnableBinding`` lets out the ``NameError`` that evaluating a deferred annotation raises when
    it takes the signature of a callable its runnable holds. Whether this line does is asked of
    langchain-core, not of gebra."""
    put, _ = FALLBACK_AT[place]
    bound: Any = RunnableLambda(_annotated_and_unevaluated()).bind(k=1)
    try:
        bound.func  # noqa: B018 - the read is what is asked about
        raises = False
    except NameError:
        raises = True

    if raises:
        with pytest.raises(NameError, match="Decimal"):
            gebra.extract(put(bound))
    else:
        assert ids(gebra.extract(put(bound)))[-1].endswith("%bind[0]")
    gebra.extract(put(RunnableLambda(_annotated_and_unevaluated())))


@pytest.mark.skipif(sys.version_info < (3, 14), reason="annotations are deferred from 3.14 on")
@pytest.mark.parametrize("wrapper", ["fallback", "configuration"])
@pytest.mark.parametrize("place", list(wl.WRAPPED_AT))
def test_a_deferred_annotation_is_evaluated_in_its_own_scope_under_a_wrapper(
    place: str, wrapper: str, outcomes: Mapping[str, dict[str, Any]]
) -> None:
    """Pinned as the tree gives it, on each langchain-core line tested, and not as conforming:
    DEC-51 §3.7 says an evaluation in that scope does not conform (open note PD-151). The annotation
    calls a function local to the one it is written in, whose name its module does not hold. One
    interpreter to a case, since it keeps what the first evaluation gave. The control is the same
    function under no wrapper: nothing runs until the annotation is read by hand."""
    outcome, control = (outcomes[f"own-scope-{name}-{place}"] for name in (wrapper, "none"))
    assert "failed" not in outcome, outcome["failed"]
    assert "failed" not in control, control["failed"]
    ran = "annotation.local('own scope')"

    assert outcome["evaluated"] == [[ran, _WALKS_READ]]
    _, children = wl.WRAPPERS[wrapper]
    assert tuple(outcome["nodes"]) == wl.nodes_at(place, *children)
    assert outcome["ran"] == control["ran"] == []

    assert control["evaluated"] == []
    assert control["by_hand"] == [ran]


def _fallback(function: Any) -> Any:
    return RunnableLambda(function).with_fallbacks([RunnableLambda(sr.body)])


#: A callable langchain-core cannot look at as it does at a function, in a stock wrapper it then
#: answers a wrapper member for, and what that ends in — ``None`` where the interpreter's own
#: library takes the callable.
NO_FUNCTION: Final[dict[str, tuple[Callable[[], Any], type[Exception] | None]]] = {
    "fallback-over-a-partial": (
        lambda: _fallback(functools.partial(sr.body)),
        TypeError if sys.version_info < (3, 14) else None,
    ),
    "fallback-over-an-itemgetter": (
        lambda: _fallback(operator.itemgetter("question")),
        TypeError if sys.version_info < (3, 14) else None,
    ),
    "binding-over-a-built-in-type": (lambda: RunnableLambda(dict).bind(k=1), ValueError),
    "configuration-over-a-built-in-type": (
        lambda: RunnableLambda(dict).with_config(tags=["t"]),
        ValueError,
    ),
    "binding-over-an-itemgetter": (
        lambda: RunnableLambda(operator.itemgetter("question")).bind(k=1),
        ValueError if sys.version_info < (3, 11) else None,
    ),
}


@pytest.mark.parametrize("place", list(FALLBACK_AT))
@pytest.mark.parametrize("shape", list(NO_FUNCTION))
def test_a_callable_that_is_no_function_can_end_the_extraction_under_a_stock_wrapper(
    shape: str, place: str
) -> None:
    """The same route with no annotation in it, pinned as the tree gives it wherever a wrapper is
    walked. To answer a member it lacks, a fallback asks ``typing.get_type_hints`` about the
    callable its runnable holds, and a ``RunnableBinding`` asks ``inspect.signature``. What either
    raises over a callable it cannot take leaves the extraction, with no class of an author's in the
    chain. The controls are the same callable under no wrapper, and a fallback over the built-ins,
    which ``typing`` takes for functions and classes though they answer no ``__annotations__``."""
    put, _ = FALLBACK_AT[place]
    build, error = NO_FUNCTION[shape]

    if error is None:
        gebra.extract(put(build()))
    else:
        with pytest.raises(error):
            gebra.extract(put(build()))
    for held in (functools.partial(sr.body), operator.itemgetter("question"), dict):
        gebra.extract(put(RunnableLambda(held)))
    for built_in in (dict, len, str.upper):
        assert not hasattr(built_in, "__annotations__")
        assert ids(gebra.extract(put(_fallback(built_in))))[-1].endswith("%fallback[1]")


class _AnnotatedCallable:
    """A callable object whose class annotates a field."""

    field: int

    def __call__(self, value: Any) -> Any:
        return sr.body(value)


class _AnnotatedForTypingAlone:
    """The same, by a name imported for typing alone."""

    field: Decimal

    def __call__(self, value: Any) -> Any:
        return sr.body(value)


class _AnnotatedWithAnImport:
    """The same, by a name this module does import."""

    field: functools.partial[Any]

    def __call__(self, value: Any) -> Any:
        return sr.body(value)


def _annotated_beyond_the_import(annotation: str) -> Any:
    """An object whose class annotates a field with ``annotation``, written where this module's own
    ``from __future__ import annotations`` does not reach: up to CPython 3.13 the class holds what
    the annotation evaluates to, a text where it is quoted; from 3.14 on the class answers for its
    annotations, and its objects do not."""
    space: dict[str, Any] = {"body": sr.body, "functools": functools}
    source = (
        "class Annotated:\n"
        f"    field: {annotation}\n"
        "    def __call__(self, value):\n"
        "        return body(value)\n"
    )
    exec(compile(source, __file__, "exec", dont_inherit=True), space)  # noqa: S102
    return space["Annotated"]()


#: Callables that are no function and whose class annotates a field, and the name in the annotation
#: that ``typing`` finds nowhere: of an object that answers no ``__globals__`` and no
#: ``__wrapped__`` it asks the built-ins, of a class its module too.
ANNOTATED_CALLABLES: Final[dict[str, tuple[Callable[[], Any], str | None]]] = {
    "object": (_AnnotatedCallable, None),
    "object-annotated-with-an-import": (_AnnotatedWithAnImport, "functools"),
    "object-annotated-for-typing": (_AnnotatedForTypingAlone, "Decimal"),
    "object-of-a-quoted-annotation": (
        lambda: _annotated_beyond_the_import("'functools.partial'"),
        "functools",
    ),
    "object-of-an-unquoted-annotation": (
        lambda: _annotated_beyond_the_import("functools.partial"),
        None,
    ),
    "class": (lambda: _AnnotatedCallable, None),
    "class-annotated-with-an-import": (lambda: _AnnotatedWithAnImport, None),
    "class-annotated-for-typing": (lambda: _AnnotatedForTypingAlone, "Decimal"),
}


@pytest.mark.parametrize("shape", list(ANNOTATED_CALLABLES))
@pytest.mark.parametrize("place", list(FALLBACK_AT))
def test_a_callable_that_answers_annotations_has_them_evaluated_under_a_fallback(
    place: str, shape: str
) -> None:
    """The bound of the test above: ``typing`` takes a callable that is no function where it answers
    ``__annotations__``, and evaluates those. The document is given where they can be evaluated, and
    ``NameError`` leaves where one holds a name ``typing`` does not find. Whether a callable answers
    is asked of the callable, not of gebra; one that does not is taken from CPython 3.14 on."""
    put, _ = FALLBACK_AT[place]
    make, missing = ANNOTATED_CALLABLES[shape]
    held = make()
    answers = hasattr(held, "__annotations__")
    assert answers or sys.version_info >= (3, 14)

    if answers and missing is not None:
        with pytest.raises(NameError, match=missing):
            gebra.extract(put(_fallback(held)))
    else:
        assert ids(gebra.extract(put(_fallback(held))))[-1].endswith("%fallback[1]")


@pytest.mark.parametrize("place", list(wl.WRAPPED_AT))
def test_an_objects_annotations_are_evaluated_in_the_mapping_its_globals_answers(
    place: str,
) -> None:
    """Pinned as the tree gives it, and not as conforming (open note PD-151): ``typing`` evaluates
    the annotations of an object that answers ``__globals__`` in what it answers, a mapping of the
    author's, and a call written in one runs. The controls are an object of the same class under no
    wrapper, whose ``__globals__`` nothing reads and whose annotations nothing evaluates, and
    ``typing`` asked about one by hand."""
    put, _ = wl.WRAPPED_AT[place]
    read = {"callable.__globals__", "annotation.mark('ns')"}

    workflow = put(_fallback(sr.CallableOfItsOwnGlobals()))
    with sr.reads_answer():
        envelope = gebra.extract(workflow)
    assert set(sr.READS) == {(what, _WALKS_READ) for what in read}
    assert ids(envelope) == wl.nodes_at(place, "%fallback[0]", "%fallback[1]")

    unwrapped = put(RunnableLambda(sr.CallableOfItsOwnGlobals()))
    with sr.reads_answer():
        gebra.extract(unwrapped)
    assert sr.READS == []

    with sr.reads_answer():
        get_type_hints(sr.CallableOfItsOwnGlobals())
    assert set(sr.READS) == {(what, "outside gebra") for what in read}


@pytest.mark.parametrize("holder", [functools.partial, operator.itemgetter])
@pytest.mark.parametrize("place", list(FALLBACK_AT))
def test_the_text_of_a_refused_callable_runs_the_repr_of_what_it_holds(
    place: str, holder: Callable[[Any], Any]
) -> None:
    """``typing`` refuses a ``functools.partial`` and an ``operator.itemgetter`` before CPython 3.14,
    and the text of its ``TypeError`` is made of the ``repr()`` of what they hold: an author's
    ``__repr__`` runs, and what it raises leaves as it was raised. From 3.14 on nothing is refused,
    and none runs."""
    put, _ = FALLBACK_AT[place]
    what = "callable.__repr__()"
    workflow = put(_fallback(holder(sr.callable_a_library_looks_at(what))))
    armed = sr.AuthorReadError(what)

    if sys.version_info < (3, 14):
        with pytest.raises(sr.AuthorReadError) as caught, sr.reads_raise(armed):
            gebra.extract(workflow)
        assert caught.value is armed
        assert sr.READS == [(what, _WALKS_READ)]
    else:
        with sr.reads_raise(armed):
            gebra.extract(workflow)
        assert sr.READS == []


# ── what a library reads of a callable object, to answer for a stock wrapper ─────────────

#: Of a callable object under each stock wrapper, what is read on every interpreter tested. Which
#: function of the standard library's reads it is langchain-core's to say, and each interpreter's
#: reads more beside these.
LOOKED_AT: Final[dict[str, set[str]]] = {
    "binding": {
        *("callable.__class__", "callable.__code__", "callable.__defaults__"),
        *("callable.__kwdefaults__", "callable.__name__", "callable.__signature__"),
        "callable.__wrapped__",
    },
    "binding-over-a-partial": {
        *("callable.__class__", "callable.__code__", "callable.__defaults__"),
        *("callable.__kwdefaults__", "callable.__name__", "callable.__signature__"),
        "callable.__wrapped__",
    },
    "fallback": {
        *("callable.__annotations__", "callable.__class__", "callable.__globals__"),
        *("callable.__no_type_check__", "callable.__wrapped__"),
    },
    "configurable": {
        *("callable.__dict__", "callable.__doc__", "callable.__module__"),
        *("callable.__name__", "callable.__qualname__"),
    },
}


@pytest.mark.parametrize("wrapper", list(sr.LIBRARY_WRAPPERS))
@pytest.mark.parametrize("place", list(FALLBACK_AT))
def test_what_a_library_reads_of_a_callable_object_leaves_as_it_was_raised(
    place: str, wrapper: str
) -> None:
    """DEC-51 §3.1 and §3.3 where langchain-core answers §6's walk from a callable object of an
    author's: every member the interpreter's library reads of it there is read for that walk, and
    each, armed alone, leaves as the instance it raised after one read. Before CPython 3.14 the look
    a fallback takes ends in ``typing``'s ``TypeError`` over such an object, and its text runs the
    object's own ``__repr__()``. Every release reads the same under a wrapper that is a chain's
    step. The control is the same object under no wrapper, of which that walk reads nothing."""
    put, _ = FALLBACK_AT[place]
    wrap = sr.LIBRARY_WRAPPERS[wrapper]
    ends = wrapper == "fallback" and sys.version_info < (3, 14)

    with sr.reads_answer():
        if ends:
            with pytest.raises(TypeError, match="<LookedAt> is not a module, class, method"):
                gebra.extract(put(wrap(sr.callable_a_library_looks_at())))
        else:
            gebra.extract(put(wrap(sr.callable_a_library_looks_at())))
    assert {reader for _, reader in sr.READS} == {_WALKS_READ}
    looked_at = {what for what, _ in sr.READS}
    assert looked_at >= LOOKED_AT[wrapper]
    assert ("callable.__repr__()" in looked_at) is ends

    for what in sorted(looked_at):
        armed = sr.AuthorReadError(what)
        with pytest.raises(sr.AuthorReadError) as caught, sr.reads_raise(armed):
            gebra.extract(put(wrap(sr.callable_a_library_looks_at(what))))
        assert caught.value is armed
        assert sr.READS == [(what, _WALKS_READ)]
        assert [list(ledger) for ledger in LEDGERS] == [[], [], []]

    with sr.reads_answer():
        gebra.extract(put(RunnableLambda(sr.callable_a_library_looks_at())))
    assert sr.READS == []


#: Code of an author's that ``inspect.signature`` can run, and how it is recorded.
RUN_FOR_A_SIGNATURE: Final[dict[str, tuple[Callable[[], Any], str]]] = {
    "signature-function": (sr.CallableOfAnAskedSignature, "callable.__signature__()"),
    "call-descriptor": (sr.CallableOfADescriptor, "callable.__call__.__get__()"),
}


@pytest.mark.parametrize("hook", list(RUN_FOR_A_SIGNATURE))
@pytest.mark.parametrize("place", list(FALLBACK_AT))
def test_what_inspect_runs_of_a_callable_object_is_run_beneath_a_binding(
    place: str, hook: str
) -> None:
    """The same route where the library calls what it reads: a ``__signature__`` that is a function,
    which some interpreters call and the others refuse, and the ``__get__`` of a descriptor that
    stands as the class's ``__call__``. Which of these this interpreter does is asked of ``inspect``,
    not of gebra. What the code raises leaves as it was raised; under no binding nothing runs."""
    put, _ = FALLBACK_AT[place]
    make, what = RUN_FOR_A_SIGNATURE[hook]
    with sr.reads_answer():
        try:
            inspect.signature(make())
            refused = False
        except TypeError:
            refused = True
    runs = [read for read, _ in sr.READS]
    assert set(runs) == (set() if refused else {what})

    twin, raising = (put(RunnableLambda(make()).bind(k=1)) for _ in range(2))
    with sr.reads_answer():
        if refused:
            with pytest.raises(TypeError, match="unexpected object"):
                gebra.extract(twin)
        else:
            gebra.extract(twin)
    assert set(sr.READS) == {(ran, _WALKS_READ) for ran in runs}

    if not refused:
        armed = sr.AuthorReadError(what)
        with pytest.raises(sr.AuthorReadError) as caught, sr.reads_raise(armed):
            gebra.extract(raising)
        assert caught.value is armed
        assert sr.READS == [(what, _WALKS_READ)]
        assert [list(ledger) for ledger in LEDGERS] == [[], [], []]

    control = put(RunnableLambda(make()))
    with sr.reads_answer():
        gebra.extract(control)
    assert sr.READS == []


#: What ``tests/never_invokes_audit.md`` names for some interpreters alone of a callable object's
#: hooks under a binding, beside the members read of it: each pinned before this version, and no
#: later one is said to run none.
RUN_BEFORE: Final[dict[str, tuple[int, int]]] = {
    "callable.__annotations__": (3, 14),
    "callable.__eq__": (3, 12),
    "metaclass.__getattribute__('__call__')": (3, 11),
}

#: The one member each interpreter tested asks the object's class for, through the metaclass.
ASKED_ON_EACH: Final = "metaclass.__getattribute__('__get__')"

#: Every hook that look may run, with the function it runs for: those above, and the metaclass's
#: for one member more.
HOOKS: Final = {
    *((what, _WALKS_READ) for what in (*RUN_BEFORE, ASKED_ON_EACH)),
    ("metaclass.__getattribute__('__dict__')", _WALKS_READ),
}

#: What gebra's own check of the object's class asks that class for on pydantic 2.11 alone.
ASKED_ON_2_11: Final = (
    "metaclass.__getattribute__('__pydantic_decorators__')",
    "extraction/contracts.py:_followable",
)


@pytest.mark.parametrize("place", list(wl.WRAPPED_AT))
def test_every_hook_a_bindings_look_runs_of_a_callable_object_is_one_the_audit_names(
    place: str,
) -> None:
    """Pinned as the tree gives it (open note PD-151). ``inspect.signature()`` compares a callable
    object, asks it for its annotations and asks its class for members through the metaclass, on
    some interpreters or on each. Every hook that runs is one the audit names: the metaclass's it
    names for one member, and it is asked for others here. Those it names for some interpreters are
    pinned on these alone. What the look calls of an object — a ``__signature__``, the ``__get__``
    of a ``__call__`` — is the test above's. The control runs each hook by hand."""
    put, _ = wl.WRAPPED_AT[place]
    held = sr.CallableOfWatchedHooks()
    workflow = put(RunnableLambda(held).with_config(run_name="held"))

    with sr.reads_answer():
        envelope = gebra.extract(workflow)
    ran = set(sr.READS)
    assert ran <= (HOOKS | {ASKED_ON_2_11} if PYDANTIC_VERSION.startswith("2.11.") else HOOKS)
    assert (ASKED_ON_EACH, _WALKS_READ) in ran
    for what, later in RUN_BEFORE.items():
        if sys.version_info < later:
            assert (what, _WALKS_READ) in ran
    assert ids(envelope) == wl.nodes_at(place, "%bind[0]")
    assert [list(ledger) for ledger in LEDGERS] == [[], [], []]

    with sr.reads_answer():
        operator.eq(held, held)
        assert not hasattr(held, "__annotations__")
        operator.attrgetter("__call__")(type(held))
        for ask in (hash, repr, str, format):
            ask(held)
    never = {f"callable.{hook}" for hook in ("__hash__", "__repr__", "__str__", "__format__")}
    assert {what for what, _ in sr.READS} >= {*RUN_BEFORE, *never}


#: How a class of an author's comes to be asked about: a callable object's own class, and one a
#: function under a fallback names as its return annotation, which langchain-core hands to
#: ``issubclass``.
ASKED_ABOUT: Final[dict[str, Callable[[Any], Any]]] = {
    "callable-object": lambda held: RunnableLambda(held()),
    "return-annotation": lambda held: _fallback(_returning(held)),
}


@pytest.mark.parametrize("shape", list(ASKED_ABOUT))
@pytest.mark.parametrize("place", ["assign-root", "assign-step"])
def test_a_metaclass_that_compares_or_hashes_is_asked_of_its_own_class_alone(
    place: str, shape: str
) -> None:
    """``abc`` keeps the classes it was asked about, and compares and hashes one to look it up, so
    the ``__eq__`` or ``__hash__`` of an author's metaclass can run. Any call receives the class
    itself, on both sides of a comparison, and the document is the one of the same class made by
    ``type``. ``abc`` was asked about the class before the extraction, which then has it compared or
    hashed at least once; what is run of a class it was never asked about is not stated here. The
    control runs both by hand."""
    put, _ = wl.WRAPPED_AT[place]
    held, asked = sr.compared_class()
    assert not isinstance(held(), Runnable)
    workflow = put(ASKED_ABOUT[shape](held))

    with sr.reads_answer():
        envelope = gebra.extract(workflow)
    assert asked
    assert all(one is held for call in asked for one in call)
    assert envelope == gebra.extract(put(ASKED_ABOUT[shape](sr.callable_class())))
    assert wl.nodes_at(place)[-1] in ids(envelope)

    asked.clear()
    with sr.reads_answer():
        assert operator.eq(held, held)
        assert hash(held) == type.__hash__(held)
    assert asked == [(held, held), (held,)]


# ── what a `__class__` can answer beside a class ─────────────────────────────────────────

#: Where a tool stands, and the function whose type check first reads its ``__class__`` there.
CLASS_PLACES: Final[dict[str, tuple[Callable[[Any], Any], str]]] = {
    "assign-root": (sr.in_assign, "extraction/contracts.py:walk"),
    "assign-step": (lambda held: sr.as_a_step(sr.in_assign(held)), "extraction/contracts.py:walk"),
    "each-root": (sr.in_each, "extraction/contracts.py:walk"),
    "each-step": (
        lambda held: sr.as_a_step(sr.in_each(held)),
        "extraction/contracts.py:_followable",
    ),
}


@pytest.mark.parametrize("place", list(CLASS_PLACES))
def test_a_class_that_is_no_class_ends_in_the_type_checks_own_error(place: str) -> None:
    """DEC-51 §5 row 12: nothing of the author's raises here. ``abc`` hands what ``__class__``
    answered to ``issubclass``, and the interpreter refuses it."""
    put, reader = CLASS_PLACES[place]
    workflow = put(sr.tool_whose_class(lambda: 42))

    with pytest.raises(TypeError, match="arg 1 must be a class"), sr.reads_answer():
        gebra.extract(workflow)

    assert {asked for _, asked in sr.READS if asked == reader} == {reader}
    assert sr.READS[-1] == ("tool.__class__", reader)


@pytest.mark.parametrize("place", list(CLASS_PLACES))
def test_a_tools_class_that_raises_attribute_error_ends_in_a_recursion_error(place: str) -> None:
    """DEC-51 §5 row 13: a pydantic object answers the ``AttributeError`` of one of its reads
    through its own ``__getattr__``, which reads ``__class__`` again to say what was missing, until
    the interpreter's limit. The ``RecursionError`` leaves from the check that asked."""
    put, reader = CLASS_PLACES[place]

    def raises() -> Any:
        raise AttributeError("__class__")

    workflow = put(sr.tool_whose_class(raises))

    with pytest.raises(RecursionError), sr.reads_answer():
        gebra.extract(workflow)

    assert set(sr.READS) == {("tool.__class__", reader)}


@pytest.mark.parametrize("place", list(READ_AT))
def test_a_schema_that_claims_to_be_a_class_ends_in_the_type_checks_own_error(place: str) -> None:
    """Pinned as the tree gives it, where every release reads a tool's schema and here alike: what
    an ``args_schema`` answers is asked whether it is a class, and one that claims to be is handed to
    ``issubclass``, which the interpreter refuses. Pydantic 2.11 answers that question itself for an
    object that is no model, and the tier then finds no schema."""
    put, nodes = READ_AT[place]
    workflow = put(sr.tool_over(sr.SchemaClaimingAClass()))

    if PYDANTIC_VERSION.startswith("2.11."):
        with sr.reads_answer():
            envelope = gebra.extract(workflow)
        warned = [
            warning.node
            for warning in envelope.warnings
            if (warning.detail or {}).get("rule") == "tool-schema-unreadable"
        ]
        assert warned == list(nodes)
    else:
        with pytest.raises(TypeError, match="arg 1 must be a class"), sr.reads_answer():
            gebra.extract(workflow)


class _Probe(ABC):
    """An abstract class of no library's, for asking what the interpreter's own check does."""


def _the_interpreter_absorbs_it() -> bool:
    """Whether ``isinstance`` against an abstract class takes an ``AttributeError`` from
    ``__class__`` as "no such class" — asked of the standard library alone."""
    with sr.reads_answer():
        try:
            answer = isinstance(sr.PLAIN, _Probe)
        except AttributeError:
            return False
    assert answer is False
    return True


@pytest.mark.parametrize("place", list(CLASS_PLACES))
def test_a_plain_objects_class_that_raises_attribute_error_is_the_interpreters_to_answer(
    place: str,
) -> None:
    """DEC-51 §4: per interpreter. An object a lambda's body names is asked whether it is a
    ``Runnable``; where ``abc``'s check absorbs the ``AttributeError`` the object is none, and where
    it does not the error leaves from the walk of the lambda's names. Which of the two this
    interpreter does is asked of the standard library, not of gebra."""
    absorbs = _the_interpreter_absorbs_it()
    put, _ = CLASS_PLACES[place]
    workflow = put(RunnableLambda(sr.names_plain))
    child = "%assign[held]" if place.startswith("assign") else "%each[0]"

    if absorbs:
        with sr.reads_answer():
            envelope = gebra.extract(workflow)
        assert ids(envelope)[-1] == (child if place.endswith("root") else f"%seq[1]/{child}")
    else:
        with pytest.raises(AttributeError, match="__class__"), sr.reads_answer():
            gebra.extract(workflow)
        assert len(sr.READS) == 1
    assert sr.READS[0] == ("plain.__class__", "extraction/lcel.py:consider")


# ── an assign mapper's keys, and the mapping that holds them ─────────────────────────────

_MAP_RULE: Final = "extraction/lcel.py:_map_children"

#: What the ``map`` rule runs of a mapping and its keys on every interpreter tested. CPython asks
#: the mapping for its length too when it makes a tuple of it, up to 3.13.
ASKED_OF_A_MAPPER: Final = {"container.__iter__", "container.__getitem__", "key.__hash__"}


@pytest.mark.parametrize("place", ["root", "step"])
def test_the_map_rule_runs_the_hooks_of_a_mappers_keys_and_container(place: str) -> None:
    """DEC-51 §5 row 21: an assign's mapper is read as a ``RunnableParallel``'s mapping is, so a
    mapping written into a stock mapper answers its own iteration and lookups, and its keys their
    own hashing. While the keys can name the branches and hash apart nothing else of either is
    asked, though every hook a reading could reach for is watched. The constructor makes neither:
    it copies the mapping and converts its keys."""
    planted = sr.planted_mapper()
    workflow = planted if place == "root" else sr.as_a_step(planted)
    with sr.reads_answer():
        envelope = gebra.extract(workflow)

    prefix = "" if place == "root" else "%seq[1]/"
    assert ids(envelope)[-2:] == (f"{prefix}%assign[first]", f"{prefix}%assign[second]")
    assert {reader for _, reader in sr.READS} == {_MAP_RULE}
    assert {what for what, _ in sr.READS} - {"container.__len__"} == ASKED_OF_A_MAPPER


@pytest.mark.parametrize("hook", sorted(ASKED_OF_A_MAPPER))
@pytest.mark.parametrize("place", ["root", "step"])
def test_what_such_a_hook_raises_leaves_as_it_was_raised(place: str, hook: str) -> None:
    """DEC-51 §3.1 and §3.3, for each of the three hooks: the armed instance leaves after one call,
    and the other hooks answer as the built-in ``dict`` and ``str`` do."""
    planted = sr.planted_mapper(only=hook)
    workflow = planted if place == "root" else sr.as_a_step(planted)
    armed = sr.AuthorReadError("a hook of an author's mapping")

    with pytest.raises(sr.AuthorReadError) as caught, sr.reads_raise(armed):
        gebra.extract(workflow)

    assert caught.value is armed
    assert sr.READS == [(hook, _MAP_RULE)]
    assert [list(ledger) for ledger in LEDGERS] == [[], [], []]


@pytest.mark.parametrize("place", ["root", "step"])
def test_two_keys_that_are_one_in_nfc_are_compared_and_the_branches_taken_by_position(
    place: str,
) -> None:
    """The keys of the test above name the branches, and hash apart. Two that are one text once
    normalized cannot both name one: the rule compares the normalized texts, and takes the branches
    by position from the mapping's ``values``, not by lookup. A text in NFC already is handed back by
    ``unicodedata`` as the author's key up to CPython 3.13, whose own hash and equality then run, and
    as a plain copy from 3.14 on. Which this interpreter does is asked of ``unicodedata``."""
    planted = sr.planted_mapper(keys=("\u00e9", "e\u0301"))
    handed_back = type(unicodedata.normalize("NFC", sr.RecordingKey("\u00e9"))) is not str
    workflow = planted if place == "root" else sr.as_a_step(planted)
    with sr.reads_answer():
        envelope = gebra.extract(workflow)

    prefix = "" if place == "root" else "%seq[1]/"
    assert ids(envelope)[-2:] == (f"{prefix}%assign[0]", f"{prefix}%assign[1]")
    assert {reader for _, reader in sr.READS} == {_MAP_RULE}
    of_the_key = {"key.__hash__", "key.__eq__"} if handed_back else set()
    assert {what for what, _ in sr.READS} - {"container.__len__"} == {
        *("container.__iter__", "container.values"),
        *of_the_key,
    }


@pytest.mark.parametrize("mapping", list(sr.ODD_MAPPINGS))
@pytest.mark.parametrize("place", ["root", "step"])
def test_a_mapping_of_another_shape_is_asked_one_thing_more(place: str, mapping: str) -> None:
    """Keys that hash alike are compared, a key that is no ``str`` and a container that is no
    ``dict`` are asked for their class; each read, armed, leaves as it was raised. An assign whose
    mapping is no ``dict`` gives no branch, as a ``RunnableParallel``'s gives none."""
    make, what, nodes = sr.ODD_MAPPINGS[mapping]
    twin, raising = sr.mapper_over(make()), sr.mapper_over(make())
    if place == "step":
        twin, raising = sr.as_a_step(twin), sr.as_a_step(raising)

    with sr.reads_answer():
        envelope = gebra.extract(twin)
    assert ids(envelope) == nodes[place]
    assert set(sr.READS) == {(what, _MAP_RULE)}

    armed = sr.AuthorReadError(what)
    with pytest.raises(sr.AuthorReadError) as caught, sr.reads_raise(armed):
        gebra.extract(raising)
    assert caught.value is armed
    assert sr.READS == [(what, _MAP_RULE)]
    assert [list(ledger) for ledger in LEDGERS] == [[], [], []]


def test_every_watched_hook_of_a_key_and_a_container_records() -> None:
    """The control of the two tests above: each hook, asked by this test, is recorded."""
    key, container = sr.RecordingKey("k"), sr.RecordingContainer({"k": 1})
    asks: dict[str, Callable[[], object]] = {
        "key.__hash__": lambda: hash(key),
        "key.__eq__": lambda: key == "k",
        "key.__ne__": lambda: key != "k",
        "key.__str__": lambda: str(key),
        "key.__repr__": lambda: repr(key),
        "key.__format__": lambda: format(key, ""),
        "key.__len__": lambda: len(key),
        "key.__iter__": lambda: iter(key),
        "key.__getitem__": lambda: key[0],
        "key.__contains__": lambda: "k" in key,
        "key.encode": lambda: key.encode("utf-8"),
        "key.replace": lambda: key.replace("k", "j"),
        "key.translate": lambda: key.translate({}),
        "key.split": lambda: key.split(),
        "key.startswith": lambda: key.startswith("k"),
        "container.__iter__": lambda: iter(container),
        "container.__getitem__": lambda: container["k"],
        "container.__len__": lambda: len(container),
        "container.__contains__": lambda: "k" in container,
        "container.keys": lambda: container.keys(),
        "container.values": lambda: container.values(),
        "container.items": lambda: container.items(),
        "container.get": lambda: container.get("k"),
    }
    assert set(asks) == {f"key.{hook}" for hook in sr.KEY_HOOKS} | {
        f"container.{hook}" for hook in sr.CONTAINER_HOOKS
    }
    for what, ask in asks.items():
        with sr.reads_answer():
            ask()
        assert what in {asked for asked, _ in sr.READS}, what


# ── a contract set by hand ───────────────────────────────────────────────────────────────


def _carrying(contract: NodeContract) -> Any:
    """A function whose contract no declaration made: it was set on it."""

    def node(value: Any) -> Any:
        return sr.body(value)

    carrier: Any = node
    carrier.__gebra_contract__ = contract
    return carrier


#: Each place a contract is newly read at, how a function comes to stand there, and the node ids
#: the resolution names. An each held as a chain step is named too: §6's walk of the step reaches
#: the function through ``bound``, as it does on every release.
HAND_SET: Final[dict[str, tuple[Callable[[Any], Any], tuple[str, ...]]]] = {
    "leaf-root": (RunnablePassthrough, ("%leaf[0]",)),
    "each-root": (lambda node: sr.in_each(RunnableLambda(node)), ("%each[0]",)),
    "each-step": (
        lambda node: sr.as_a_step(sr.in_each(RunnableLambda(node))),
        ("%seq[1]", "%seq[1]/%each[0]"),
    ),
    "assign-root": (lambda node: sr.in_assign(RunnableLambda(node)), ("%assign[held]",)),
    "assign-step": (
        lambda node: sr.as_a_step(sr.in_assign(RunnableLambda(node))),
        ("%seq[1]/%assign[held]",),
    ),
}


@pytest.mark.parametrize("shape", ["object", "claims-bool"])
@pytest.mark.parametrize("place", list(HAND_SET))
def test_a_contract_set_by_hand_around_an_object_ends_in_pydantics_error(
    place: str, shape: str
) -> None:
    """Pinned as the tree gives it, where every release reads a contract and here alike: no
    declaration checked the schema, the resolution drops the slot, and the serializer it describes
    the dropped value through raises (open note PD-147). It asks the object for its attributes and
    its class for a name, and none of the object's renderings."""
    put, _ = HAND_SET[place]
    value = schema_shapes.SHAPES[shape].make()
    workflow = put(_carrying(NodeContract(args_schema=schema_shapes.schema_holding(value))))

    with schema_shapes.recording() as ran:
        with pytest.raises(PydanticSerializationError):
            gebra.extract(workflow)
        asked = set(ran)

    # Pydantic 2.14 also asks an abstract class about the object, which hashes its class.
    assert asked - {"type.__hash__"} == {
        "__class__",
        "__getattribute__",
        "__getattr__",
        "type.__repr__",
    }


@pytest.mark.parametrize("key", list(schema_shapes.NUMBER_KEYS))
@pytest.mark.parametrize("place", list(HAND_SET))
def test_a_number_key_in_a_contract_set_by_hand_is_rendered_into_the_warning(
    place: str, key: str
) -> None:
    """Pinned as the tree gives it (open note PD-147): the slot is dropped, with a warning at each
    node the contract is read for, and the warning's ``detail`` names the member by the key's own
    ``str()``."""
    put, nodes = HAND_SET[place]
    shape = schema_shapes.NUMBER_KEYS[key]
    schema = {"properties": {shape.make(): {"type": "string"}}}
    workflow = put(_carrying(NodeContract(args_schema=schema)))

    with schema_shapes.recording() as ran:
        envelope = gebra.extract(workflow)
        asked = set(ran)

    dropped = {
        str(warning.node): warning.detail["values"]["discarded"]
        for warning in envelope.warnings
        if (warning.detail or {}).get("rule") == "slot-not-carriable"
    }
    assert dropped == {node: {"properties": {shape.text: {"type": "string"}}} for node in nodes}
    assert asked == {"__getattribute__", "__getattr__", *shape.renders}


class _AuthorsText(str):
    """An author's own string class, with nothing of its own."""


def _schema_that_holds_itself() -> dict[str, Any]:
    schema: dict[str, Any] = {"title": "t"}
    schema["properties"] = schema
    return schema


#: Contracts set by hand that the resolution cannot take, and what each ends in: three values of
#: another shape than the slot's, in a copy pydantic did not validate, a text with no UTF-8 form
#: held by an author's string class, bytes that are no UTF-8, and a schema that holds itself.
REFUSED: Final[dict[str, tuple[Callable[[], NodeContract], type[Exception]]]] = {
    "join-key-of-numbers": (
        lambda: NodeContract().model_copy(update={"join_key": (1, 2)}),
        ValidationError,
    ),
    "projection-of-a-dict": (
        lambda: NodeContract().model_copy(update={"projection": {"in": {}}}),
        ValidationError,
    ),
    "input-of-numbers": (
        lambda: NodeContract().model_copy(update={"input": (1, 2)}),
        ValidationError,
    ),
    "text-with-no-utf-8-form": (
        lambda: NodeContract(args_schema={"title": _AuthorsText("\ud800")}),
        UnicodeEncodeError,
    ),
    "bytes-that-are-no-utf-8": (
        lambda: NodeContract(args_schema={"title": b"\xff\xfe"}),
        UnicodeDecodeError,
    ),
    "schema-that-holds-itself": (
        lambda: NodeContract(args_schema=_schema_that_holds_itself()),
        RecursionError,
    ),
}


@pytest.mark.parametrize("shape", list(REFUSED))
@pytest.mark.parametrize("place", list(HAND_SET))
def test_a_contract_the_resolution_cannot_take_ends_in_its_error(place: str, shape: str) -> None:
    """Pinned as the tree gives it, where every release reads a contract and here alike. For the
    first two ANNOTATION-API-SPEC §3 has a warning and the build an error, and its list does not
    name the third (card EX-49's, all three); for the fourth a plain ``str`` of the same text is
    dropped with a warning (card EX-51's). The last two are recorded in PD-149."""
    put, _ = HAND_SET[place]
    make, error = REFUSED[shape]

    with pytest.raises(error):
        gebra.extract(put(_carrying(make())))


def _nested(levels: int) -> dict[str, Any]:
    """A schema with ``levels`` objects beneath it, each the ``properties`` of the one above."""
    schema: dict[str, Any] = {"title": "t"}
    innermost = schema
    for _ in range(levels):
        innermost["properties"] = {}
        innermost = innermost["properties"]
    return schema


@pytest.mark.parametrize("place", ["assign-root", "assign-step"])
def test_a_deeply_nested_schema_in_a_contract_set_by_hand_ends_in_a_recursion_error(
    place: str,
) -> None:
    """Pinned as the tree gives it, as wherever a contract was read before: no frozen text states
    the outcome (PD-152 §5). The control is a schema nested 50 levels, which the document keeps; at
    which depth between the two the outcome turns is not stated here."""
    put, nodes = HAND_SET[place]
    deep, control = (
        put(_carrying(NodeContract(args_schema=_nested(levels)))) for levels in (5_000, 50)
    )
    with pytest.raises(RecursionError):
        gebra.extract(deep)
    assert _digest(gebra.extract(control), nodes[-1], "args_schema") == _nested(50)


# ── a wrapper made to hold itself ────────────────────────────────────────────────────────


@pytest.mark.parametrize("shape", list(wl.HOLDING_THEMSELVES))
def test_a_wrapper_made_to_hold_itself_ends_in_a_recursion_error(
    shape: str, outcomes: Mapping[str, dict[str, Any]]
) -> None:
    """Pinned as the tree gives it in an assign's branch, as at a chain's step before (open note
    PD-151): langchain-core answers a member such a wrapper lacks from the one it holds, without
    end, and the interpreter's limit ends it. Each case has an interpreter of its own and a time to
    end in, so a walk of it that does not end fails here. The control is the same wrapper as it was
    built, whose document is given."""
    outcome = outcomes[f"holds-itself-{shape}"]
    assert "failed" not in outcome, outcome["failed"]
    assert wl.nodes_at("assign-step")[-1] in outcome["as_built"]
    assert outcome["holding_itself"] == "RecursionError"
    assert outcome["ran"] == []


# ── 3. a value whose class is the author's, brought to a digest ──────────────────────────


def _recorded(label: str, stored: Any) -> Any:
    """The one member, storing ``stored``, of an ``Enum`` whose every read is recorded."""

    def read(self: Any, name: str) -> Any:
        sd._record_read(label, name)
        return object.__getattribute__(self, name)

    class Stores(enum.Enum):
        A = stored
        __getattribute__ = read

    Stores.__qualname__ = label
    return Stores.A


@dataclass(frozen=True)
class Value:
    """One value of an author's class: how it is made, and the JSON the digests write for it.

    ``control`` is an ordinary read of it that its recorder logs.
    """

    make: Callable[[], Any]
    gives: Any
    control: Callable[[Any], object]


def _marker(what: str) -> dict[str, str]:
    return {UNREPRESENTABLE: what}


#: The value under test, in a model's field and in a static message's content. The first two are the
#: members INTROSPECTION-SPEC §7.4 (d)'s ``Enum`` row reads by what they store; the rest pin what is
#: written, at these positions as at every other, for a member that stores nothing (DEC-52), one
#: that stores ``None`` or a ``SecretStr`` (open note PD-141), a value whose class lists ``bool``
#: (open note PD-144), and a value whose ``__class__`` raises (DEC-51 §5 rows 10 and 17).
VALUES: Final[dict[str, Value]] = {
    "member-storing-text": Value(
        lambda: sd.RecordingMember.TOOL, "tool", lambda member: member.__doc__
    ),
    "member-storing-a-mapping": Value(
        lambda: sd.RecordingMember.RICH, {"depth": 3}, lambda member: member.__doc__
    ),
    "member-storing-nothing": Value(
        lambda: sd.MixinShadowed.A, _marker("tests:MixinShadowed"), lambda member: member._value_
    ),
    "member-storing-none": Value(
        lambda: _recorded("StoresNone", None), None, lambda member: member.__doc__
    ),
    "member-storing-a-secret": Value(
        lambda: _recorded("StoresSecret", SecretStr("never in a digest")),
        _marker("secret"),
        lambda member: member.__doc__,
    ),
    "lists-bool": Value(lambda: sd.RecordingBool(5), 5, lambda value: value.__doc__),
    "lists-bool-out-of-range": Value(
        lambda: sd.RecordingBool(2**53), _marker("int:i-json-range"), lambda value: value.__doc__
    ),
    "class-raises": Value(
        lambda: sd.ClassRaiser(), _marker("tests:ClassRaiser"), lambda value: value.__doc__
    ),
}


def _in_a_field(value: Any) -> Any:
    return sd.ArmedChatModel(mode=value)


def _in_a_message(value: Any) -> Any:
    part = {"type": "text", "text": "x", "member": value}
    return ChatPromptTemplate.from_messages([HumanMessage(content=[part])])


#: The five positions a digest carrier is newly read at, and the id it is read under.
CARRIED_AT: Final[dict[str, tuple[Callable[[Any], Any], str]]] = {
    "leaf-root": (lambda held: held, "%leaf[0]"),
    "each-root": (sr.in_each, "%each[0]"),
    "each-step": (lambda held: sr.as_a_step(sr.in_each(held)), "%seq[1]/%each[0]"),
    "assign-root": (sr.in_assign, "%assign[held]"),
    "assign-step": (lambda held: sr.as_a_step(sr.in_assign(held)), "%seq[1]/%assign[held]"),
}


def _digest(envelope: ExtractionEnvelope, node: str, member: str) -> Any:
    (held,) = [one.annotations for one in envelope.ir.nodes if one.id == node]
    return getattr(held, member)


@pytest.mark.parametrize("value", list(VALUES))
@pytest.mark.parametrize("held", ["field", "message"])
@pytest.mark.parametrize("place", list(CARRIED_AT))
def test_a_value_of_an_authors_class_is_written_there_as_everywhere(
    place: str, held: str, value: str
) -> None:
    """INTROSPECTION-SPEC §7.4 (d), at each position the 1.2 tokens bring to the digests: the value
    is written as the JSON the row states — the digest and the version equal those of a twin that
    holds that JSON as plain data — and none of its code runs over ``gebra.extract()`` and
    ``graph_version()``. The same recorder, still armed, logs an ordinary read: the control."""
    row = VALUES[value]
    if value.startswith("lists-bool") and not sd.LISTS_BOOL:
        pytest.skip("this interpreter makes no int subclass that lists bool")
    put, node = CARRIED_AT[place]
    carry = _in_a_field if held == "field" else _in_a_message
    member = row.make()
    workflow = put(carry(member))

    with sd.recorders_armed():
        envelope = gebra.extract(workflow)
        version = envelope.graph_version()
        assert sd.TRIPPED == []
        try:
            row.control(member)
        except sd.DigestSentinelError:
            pass
        assert sd.TRIPPED != []
        sd.TRIPPED.clear()

    twin = gebra.extract(put(carry(row.gives)))
    slot = "config_digest" if held == "field" else "prompt_digest"
    assert _digest(envelope, node, slot) is not None
    assert _digest(envelope, node, slot) == _digest(twin, node, slot)
    assert version == twin.graph_version()
    other = gebra.extract(put(carry("another value")))
    assert _digest(other, node, slot) != _digest(twin, node, slot)
