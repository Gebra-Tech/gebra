"""Objects one of whose reads raises, at each position extraction reads from ``ir_version`` 1.2 on.

DEC-51 §3.1 rules what ``gebra.extract()`` gives when a read of an author's object raises: that
exception, as raised, outside the outcomes and catches the record leaves standing. §3.3 lists the
positions the ``assign``, ``each`` and ``leaf`` admissions (DEC-40 §3.5) newly read. Each row of
:data:`NEWLY_READ` is one of them: a workflow holding one watched object, the member watched, the
functions of the ``gebra`` package that read it, and the document the same workflow gives when the
read answers.

A watched read does one of three things, by :data:`MODE`: nothing while the workflow is built;
recorded and answered (the *twin*); or recorded and answered by raising an instance the test made
before the extraction. The exception classes are of this module alone — related to no class of the
suite's sentinels in either direction, and no ``RuntimeError`` — so that what leaves can only be the
instance that was armed. At a position that holds a tool, or is one, the instance is of a class
that is a ``BaseException`` and no ``Exception``: the tool-carried tier catches ``Exception``
around a schema's own calls, and a tripwire that catch could absorb would show nothing.

Every body raises :class:`~tests.sample_workflows.sentinel_graph.SentinelExecutedError`, whose
construction records in ``sentinel_graph.TRIPPED``. Building a workflow here runs none of them.
"""

from __future__ import annotations

import functools
import os
import sys
import types
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from typing import Any, Final

from langchain_core.language_models.fake_chat_models import FakeListChatModel
from langchain_core.output_parsers import BaseOutputParser, StrOutputParser
from langchain_core.prompts import (
    ChatPromptTemplate,
    HumanMessagePromptTemplate,
    PromptTemplate,
)
from langchain_core.runnables import (
    ConfigurableField,
    Runnable,
    RunnableBranch,
    RunnableLambda,
    RunnableParallel,
    RunnablePassthrough,
)
from langchain_core.runnables.base import RunnableBinding, RunnableEach
from langchain_core.runnables.passthrough import RunnableAssign
from langchain_core.tools import BaseTool, StructuredTool
from pydantic import BaseModel
from pydantic.version import VERSION as PYDANTIC_VERSION

import gebra
from gebra.annotations.contract import NodeContract
from gebra.annotations.slots import AnnotationSlot
from tests.sample_workflows.sentinel_graph import SentinelExecutedError


class AuthorReadError(Exception):
    """What a watched read raises: a class of this module's own, no kin of the sentinels'."""


class AuthorReadInterrupt(BaseException):
    """The same at a position that is, or holds, a tool: no ``Exception``, so no catch takes it."""


class _Mode:
    """What a watched read does: nothing; or it is recorded, and then answered or raised."""

    recording: bool = False
    error: BaseException | None = None


MODE: Final = _Mode()

#: Every watched read made while recording: (the object and member, the reading function).
READS: Final[list[tuple[str, str]]] = []

#: Every read of an object that stands *after* the raising one (:data:`LATER_WORKFLOWS`).
LATER: Final[list[tuple[str, str]]] = []

_PACKAGE: Final = os.path.dirname(gebra.__file__) + os.sep


def asker() -> str:
    """The function of the ``gebra`` package a read was made for, as ``file:function``.

    The nearest calling frame whose code stands in a file under the package: frames of pydantic's,
    ``abc``'s or the interpreter's between the two are passed over, and so is a comprehension's,
    which has a frame of its own on some interpreters. The file is told by its place under the
    installed package, not by a name a path could happen to hold.
    """
    frame: Any = sys._getframe(1)
    while frame is not None:
        code = frame.f_code
        if code.co_filename.startswith(_PACKAGE) and not code.co_name.startswith("<"):
            return f"{code.co_filename[len(_PACKAGE) :].replace(os.sep, '/')}:{code.co_name}"
        frame = frame.f_back
    return "outside gebra"


def watched(what: str) -> None:
    """One watched read: recorded with its asker, and raised if an instance is armed."""
    if not MODE.recording:
        return
    READS.append((what, asker()))
    if MODE.error is not None:
        raise MODE.error


@contextmanager
def _mode(error: BaseException | None) -> Iterator[None]:
    READS.clear()
    LATER.clear()
    MODE.recording, MODE.error = True, error
    try:
        yield
    finally:
        MODE.recording, MODE.error = False, None


def reads_raise(error: BaseException) -> Any:
    """For the block, every watched read is recorded and raises ``error``."""
    return _mode(error)


def reads_answer() -> Any:
    """For the block, every watched read is recorded and answers as if it were not watched."""
    return _mode(None)


def watching(member: str, what: str) -> Any:
    """A mixin through which reads of ``member`` pass :func:`watched`, whichever way they come."""

    class Watching:
        def __getattribute__(self, name: str) -> Any:
            if name == member:
                watched(what)
            return super().__getattribute__(name)

    return Watching


# ── bodies: every one raises, and records in ``sentinel_graph.TRIPPED`` by constructing it ───


def body(value: Any) -> Any:
    raise SentinelExecutedError("a fragment body ran — extraction must never invoke runnables")


def _lambda() -> Any:
    return RunnableLambda(body)


# ── the watched objects ──────────────────────────────────────────────────────────────────


class WatchedEach(watching("bound", "each.bound"), RunnableEach):  # type: ignore[misc,type-arg]
    """An author's ``RunnableEach`` subclass: ``bound`` is what §6's wrapper walk follows."""


class EachOfWatchedNamespace(watching("__dict__", "each.__dict__"), RunnableEach):  # type: ignore[misc,type-arg]
    """The same, watched where the contract surface looks for a declaration."""


class PlainEach(RunnableEach):  # type: ignore[type-arg]
    """An author's ``RunnableEach`` subclass that overrides nothing."""


class WatchedAssign(watching("func", "assign.func"), RunnableAssign):  # type: ignore[misc]
    """An author's ``RunnableAssign`` subclass: ``func`` is a wrapper member the walk asks for."""


class WatchedBinding(watching("bound", "binding.bound"), RunnableBinding):  # type: ignore[misc,type-arg]
    """An author's ``RunnableBinding`` subclass — read so on every release, at the root too."""


class WatchedPrompt(watching("func", "prompt.func"), ChatPromptTemplate):  # type: ignore[misc]
    """An author's prompt-template subclass — a leaf family, found on the type's MRO."""


class WatchedParser(watching("func", "parser.func"), StrOutputParser):  # type: ignore[misc]
    """An author's output-parser subclass — a leaf family."""


class WatchedModel(watching("responses", "model.responses"), FakeListChatModel):  # type: ignore[misc]
    """An author's chat-model subclass, watched at a field its ``config_digest`` reads."""


class ModelOfWatchedClass(watching("__class__", "model.__class__"), FakeListChatModel):  # type: ignore[misc]
    """An author's chat-model subclass whose ``__class__`` is watched."""


class ModelOfWatchedNamespace(watching("__dict__", "model.__dict__"), FakeListChatModel):  # type: ignore[misc]
    """The same, watched where the contract surface looks for a declaration."""


class RunnableOfWatchedNamespace(watching("__dict__", "runnable.__dict__"), Runnable):  # type: ignore[misc,type-arg]
    """An author's own ``Runnable``, no pydantic model, watched there too."""

    def invoke(self, input: Any, config: Any = None, **kwargs: Any) -> Any:
        return body(input)


class WatchedTool(watching("func", "tool.func"), BaseTool):  # type: ignore[misc]
    """An author's tool subclass — a leaf family."""

    name: str = "watched_tool"
    description: str = "Never run."

    def _run(self, *args: Any, **kwargs: Any) -> Any:
        return body(args)


class ToolOfWatchedClass(watching("__class__", "tool.__class__"), BaseTool):  # type: ignore[misc]
    """An author's tool subclass whose ``__class__`` is watched."""

    name: str = "tool_of_watched_class"
    description: str = "Never run."

    def _run(self, *args: Any, **kwargs: Any) -> Any:
        return body(args)


class ToolOfWatchedSchema(watching("args_schema", "tool.args_schema"), BaseTool):  # type: ignore[misc]
    """An author's tool subclass whose ``args_schema`` is watched."""

    name: str = "tool_of_watched_schema"
    description: str = "Never run."

    def _run(self, *args: Any, **kwargs: Any) -> Any:
        return body(args)


class RenderedSchema(BaseModel):
    """An author's schema model, watched where it is asked for its JSON schema."""

    question: str = ""

    @classmethod
    def model_json_schema(cls, *args: Any, **kwargs: Any) -> Any:
        watched("schema.model_json_schema")
        return super().model_json_schema(*args, **kwargs)


class SchemaOfWatchedClass(watching("__class__", "schema.__class__")):  # type: ignore[misc]
    """What a tool's ``args_schema`` answers: an object that is no schema, its ``__class__`` watched."""


class SchemaClaimingAClass:
    """The same, whose ``__class__`` answers ``type`` while reads are recorded, and true before."""

    @property  # type: ignore[misc]
    def __class__(self) -> Any:
        return type if MODE.recording else SchemaClaimingAClass


def tool_over(schema: Any) -> Any:
    """An author's tool whose ``args_schema`` answers ``schema``."""

    class ToolOverSchema(BaseTool):
        name: str = "tool_over_schema"
        description: str = "Never run."
        args_schema: Any = schema

        def _run(self, *args: Any, **kwargs: Any) -> Any:
            return body(args)

    return ToolOverSchema()


class _FieldsMeta(type(FakeListChatModel)):  # type: ignore[misc]
    """A metaclass an author gave a chat-model subclass: the read of ``model_fields`` is watched."""

    def __getattribute__(cls, name: str) -> Any:
        if name == "model_fields":
            watched("type(model).model_fields")
        return super().__getattribute__(name)


class ModelOfWatchedFields(FakeListChatModel, metaclass=_FieldsMeta):
    """An author's chat-model subclass whose *type* answers ``model_fields`` through a hook."""


class _OrderMeta(type(BaseOutputParser)):  # type: ignore[misc]
    """A metaclass an author gave a parser subclass: the read of ``__mro__`` is watched."""

    def __getattribute__(cls, name: str) -> Any:
        if name == "__mro__":
            watched("type(parser).__mro__")
        return super().__getattribute__(name)


class ParserOfWatchedOrder(BaseOutputParser[str], metaclass=_OrderMeta):
    """An author's output-parser subclass whose *type* answers ``__mro__`` through a hook."""

    def parse(self, text: str) -> str:
        return str(body(text))


class CallableOfWatchedClass(watching("__class__", "callable.__class__")):  # type: ignore[misc]
    """A callable object an author gives a passthrough or a tool as its function."""

    def __call__(self, value: Any) -> Any:
        return body(value)


class CallableOfWatchedWrapper(watching("__wrapped__", "callable.__wrapped__")):  # type: ignore[misc]
    """A callable object an author gives a lambda: ``__wrapped__`` is where its source is sought."""

    __name__ = "callable_of_watched_wrapper"

    def __call__(self, value: Any) -> Any:
        return body(value)


class CallableOfWatchedHints(watching("__annotations__", "callable.__annotations__")):  # type: ignore[misc]
    """The same, for a lambda a fallback wraps: ``typing`` asks it for its annotations."""

    __name__ = "callable_of_watched_hints"
    __annotations__ = {"return": object}

    def __call__(self, value: Any) -> Any:
        return body(value)


def _marked(tag: str) -> type:
    """What the call in the annotations of :class:`CallableOfItsOwnGlobals` runs."""
    watched(f"annotation.mark({tag!r})")
    return dict


class CallableOfItsOwnGlobals:
    """A callable object whose annotations are text and whose ``__globals__`` answers a mapping of
    the author's, which alone holds the name ``mark`` that the text calls."""

    __annotations__ = {"x": "mark('ns')", "return": "dict"}

    def __call__(self, x: Any) -> Any:
        return body(x)

    @property
    def __globals__(self) -> dict[str, Any]:
        watched("callable.__globals__")
        return {"mark": _marked, "dict": dict}


def callable_a_library_looks_at(only: str | None = None) -> Any:
    """A callable object of an author's, watched at what a library reads of it for a wrapper.

    A stock wrapper asked for a member it lacks answers from the runnable it holds, and hands a
    callable it finds there to a function of the standard library's (:data:`LIBRARY_WRAPPERS`). What
    that function reads is read for the wrapper walk's own member read, which asks nothing of the
    callable itself. With ``only``, the one of these reads with that name in :data:`READS`.
    """

    def looked_at(member: str) -> None:
        what = f"callable.{member}"
        if MODE.recording and only in (None, what) and asker() == _INWARD:
            watched(what)

    class LookedAt:
        def __call__(self, value: Any) -> Any:
            return body(value)

        def __getattribute__(self, name: str) -> Any:
            looked_at(name)
            return super().__getattribute__(name)

        def __repr__(self) -> str:
            looked_at("__repr__()")
            return "<LookedAt>"

    return LookedAt()


#: The stock wrappers of langchain-core's that answer a member they lack from the runnable they hold,
#: each over a runnable made of a callable: a binding hands the callable to ``inspect.signature``,
#: which goes on through a ``functools.partial`` to what it wraps, a fallback to
#: ``typing.get_type_hints``, and a configurable runnable to ``functools.wraps``.
LIBRARY_WRAPPERS: Final[dict[str, Callable[[Any], Any]]] = {
    "binding": lambda function: RunnableLambda(function).bind(k=1),
    "binding-over-a-partial": lambda function: RunnableLambda(functools.partial(function)).bind(
        k=1
    ),
    "fallback": lambda function: RunnableLambda(function).with_fallbacks([_lambda()]),
    "configurable": lambda function: RunnablePassthrough(function).configurable_fields(
        input_type=ConfigurableField(id="input_type")
    ),
}


class CallableOfAnAskedSignature:
    """A callable object whose ``__signature__`` is a function, which some interpreters call."""

    @staticmethod
    def __signature__() -> str:
        watched("callable.__signature__()")
        return "(value)"

    def __call__(self, value: Any) -> Any:
        return body(value)


class _AskedCall:
    """What answers a class's ``__call__`` with code of its own."""

    def __get__(self, instance: object, owner: type | None = None) -> Any:
        watched("callable.__call__.__get__()")
        return body


class CallableOfADescriptor:
    """A callable object whose ``__call__`` is a descriptor of an author's."""

    __call__ = _AskedCall()


class CapturedOfWatchedClass(watching("__class__", "captured.__class__")):  # type: ignore[misc]
    """A plain object a lambda's body names, and the §5 walk asks whether it is a ``Runnable``."""


CAPTURED: Final = CapturedOfWatchedClass()


def names_captured(value: Any) -> Any:
    """A lambda body with a readable definition that names :data:`CAPTURED`."""
    return body((CAPTURED, value))


class _ModuleMeta(type):
    """A metaclass an author gave a class: the read of the class's ``__module__`` is watched."""

    def __getattribute__(cls, name: str) -> Any:
        if name == "__module__":
            watched("type(captured).__module__")
        return super().__getattribute__(name)


class CapturedType(metaclass=_ModuleMeta):
    """A class a lambda's body names, and the §5 walk asks which package it comes from."""


def names_a_type(value: Any) -> Any:
    """A lambda body with a readable definition that names :class:`CapturedType`."""
    return body((CapturedType, value))


#: What the function of :func:`of_own_globals` names: no ``Runnable``, so it has no child.
NAMED: Final = object()


def names_an_object(value: Any) -> Any:
    """A lambda body with a readable definition that names :data:`NAMED`."""
    return body((NAMED, value))


class OwnGlobals(dict):  # type: ignore[type-arg]
    """A mapping of an author's own that a function has for its globals."""

    def __contains__(self, key: object) -> bool:
        watched("function.__globals__")
        return super().__contains__(key)

    def __getitem__(self, key: Any) -> Any:
        watched("function.__globals__")
        return super().__getitem__(key)


def of_own_globals() -> Any:
    """A lambda over :func:`names_an_object` whose globals are an :class:`OwnGlobals`."""
    code = names_an_object.__code__
    return RunnableLambda(types.FunctionType(code, OwnGlobals(globals()), "names_an_object"))


class ToolOfWatchedMember(watching("member", "tool.member"), BaseTool):  # type: ignore[misc]
    """An author's tool subclass, watched at a member only a lambda's body names."""

    name: str = "tool_of_watched_member"
    description: str = "Never run."

    def _run(self, *args: Any, **kwargs: Any) -> Any:
        return body(args)


#: A stock binding over that tool: asked for a name it lacks, it asks the tool.
BINDING_OF_A_TOOL: Final[Any] = RunnableBinding(bound=ToolOfWatchedMember(), kwargs={"k": 1})


def names_a_tools_member(value: Any) -> Any:
    """A lambda body with a readable definition that reaches through :data:`BINDING_OF_A_TOOL`."""
    return body((BINDING_OF_A_TOOL.member.deeper, value))


class WatchedList(list):  # type: ignore[type-arg]
    """A list of an author's own, set where a stock frame holds its children in one."""

    def __iter__(self) -> Iterator[Any]:
        watched("list.__iter__")
        return super().__iter__()


def over_a_list(frame: Any, member: str) -> Any:
    """``frame``, the list its ``member`` holds made a :class:`WatchedList`."""
    setattr(frame, member, WatchedList(getattr(frame, member)))
    return frame


def over_a_pair(hook: str) -> Any:
    """A ``RunnableBranch`` whose one pair is a tuple of an author's own, watched at ``hook``."""
    branch: Any = RunnableBranch((body, _lambda()), _lambda())
    branch.branches = [_hooked(tuple, "pair", (hook,))(branch.branches[0])]
    return branch


def holding(stock: Any, member: str) -> Any:
    """``stock`` with ``member`` set to an object of an author's class, which no field takes."""
    setattr(stock, member, CapturedOfWatchedClass())
    return stock


def _message_template_over_an_object() -> Any:
    item = holding(HumanMessagePromptTemplate.from_template("{question}"), "prompt")
    prompt = ChatPromptTemplate.from_messages([("human", "{question}")])
    prompt.messages = [item]
    return prompt


class ContractOfWatchedSlots(NodeContract):
    """An author's contract class, watched where the resolution asks which slots it declares."""

    def declared_slots(self) -> Any:
        watched("contract.declared_slots")
        return super().declared_slots()


class ContractOfWatchedValues(NodeContract):
    """An author's contract class, watched where the resolution asks it for a slot's value."""

    def slot_value(self, slot: AnnotationSlot) -> object:
        watched("contract.slot_value")
        return super().slot_value(slot)


class ContractOfWatchedComparison(NodeContract):
    """An author's contract class, watched where a second carrier is compared with the first."""

    def __ne__(self, other: object) -> bool:
        watched("contract.__ne__")
        return super().__ne__(other)


class WatchedTuple(tuple):  # type: ignore[type-arg]
    """A tuple of an author's own, set by hand in a contract's slot."""

    def __iter__(self) -> Iterator[Any]:
        watched("slot.__iter__")
        return super().__iter__()


class DeclarationKey(str):
    """A key an author wrote in a function's namespace under the text a contract is kept under."""

    __hash__ = str.__hash__

    def __eq__(self, other: object) -> bool:
        watched("namespace_key.__eq__")
        return super().__eq__(other)


def _declaring_under_a_key() -> Any:
    """A lambda over a function whose namespace holds a contract under a :class:`DeclarationKey`."""
    declaring = _declaring(NodeContract(input=("question",)))
    namespace = vars(declaring.func)
    namespace[DeclarationKey("__gebra_contract__")] = namespace.pop("__gebra_contract__")
    return declaring


def _declaring(contract: Any, inner: Any = None) -> Any:
    """A lambda over a function that carries ``contract``, and wraps ``inner`` if it is given."""

    def declares(value: Any) -> Any:
        return body(value)

    carrier: Any = declares
    carrier.__gebra_contract__ = contract
    if inner is not None:
        carrier.__wrapped__ = inner
    return RunnableLambda(carrier)


def _of_two_contracts() -> Any:
    """A lambda whose function and the function it wraps carry two contracts."""
    inner = _declaring(NodeContract(input=("question",))).func
    return _declaring(ContractOfWatchedComparison(input=("answer",)), inner)


def _passthrough_over_an_annotated_function() -> Any:
    """A passthrough over a function whose return annotation is an object of an author's class.

    The annotations are set whole: one CPython 3.14 still holds unevaluated is recorded unread.
    """

    def annotated(value: Any) -> Any:
        return body(value)

    annotated.__annotations__ = {"return": CapturedOfWatchedClass()}
    return RunnablePassthrough(annotated)


# ── where the watched object stands ──────────────────────────────────────────────────────


def in_assign(held: Any) -> Any:
    """``held`` as the one branch of an exact ``assign``."""
    return RunnablePassthrough.assign(held=held)


def in_each(held: Any) -> Any:
    """``held`` as what an exact ``each`` maps over."""
    return RunnableEach(bound=held)


def as_a_step(workflow: Any) -> Any:
    """``workflow`` as the second step of a chain."""
    return RunnableLambda(body) | workflow


@dataclass(frozen=True)
class Position:
    """One position: what is built, what is watched, who reads it, what the twin gives.

    Attributes:
        build: Builds the workflow, its watched object new each time.
        what: The watched read, as :data:`READS` names it.
        readers: The functions that make the read, in the order each first does. The first is the
            one the raise leaves from, since nothing is read after it.
        nodes: The node ids of the twin's document.
        reads: How often the twin reads it, or ``None`` where the number is a library line's
            (pydantic 2.11 reads a ``__class__`` once more than later lines for some class checks),
            or is one beneath an each at the root and two beneath one held as a chain's step.
        interrupt: Whether the armed instance is an :class:`AuthorReadInterrupt`.
    """

    build: Callable[[], Any]
    what: str
    readers: tuple[str, ...]
    nodes: tuple[str, ...]
    reads: int | None = 1
    interrupt: bool = False


_INWARD: Final = "extraction/contracts.py:_inward"
_FOLLOWABLE: Final = "extraction/contracts.py:_followable"
_WALK: Final = "extraction/contracts.py:walk"
_CARRIER: Final = "annotations/contract.py:read_contract"
_DIGESTS: Final = "extraction/digests.py:digests_for"
_CONFIG: Final = "extraction/digests.py:_config_input"
_SOURCE: Final = "extraction/lcel.py:_closure_source"
_CONSIDER: Final = "extraction/lcel.py:consider"
_CANDIDATES: Final = "extraction/lcel.py:_closure_candidates"
_TOOL_TIER: Final = "extraction/contracts.py:_tool_contribution"
_STOCK: Final = "extraction/lcel.py:_is_stock"
_FRAME: Final = "extraction/lcel.py:_emit_frame"
_CHILDREN: Final = "extraction/lcel.py:_children"
_ATTRIBUTE: Final = "extraction/lcel.py:_read_attribute"
_STRING: Final = "extraction/digests.py:_string_template_bytes"
_CHAT: Final = "extraction/digests.py:_chat_template_bytes"
_MESSAGE: Final = "extraction/digests.py:_inner_template_form"
_OVERLAY: Final = "extraction/digests.py:_bound_overlay"
_SLOTS: Final = "extraction/contracts.py:_declared_slots"
_ELECTED: Final = "extraction/contracts.py:_elected_carrier"
_NORMALIZED: Final = "annotations/resolve.py:_normalized"
_ELECT: Final = "annotations/resolve.py:_elect"
_ANNOTATION: Final = "annotations/inference.py:_annotation_keys"
_WRITES: Final = "extraction/contracts.py:_declares_writes"

_LEAF: Final = ("%leaf[0]",)
_STEP: Final = ("%seq[0]", "%seq[1]")


def _tool_over_a_callable() -> Any:
    return StructuredTool(
        name="stock_tool",
        description="Never run.",
        args_schema={"type": "object", "properties": {}},
        func=CallableOfWatchedClass(),
    )


def _prompt() -> Any:
    return WatchedPrompt.from_messages([("human", "{question}")])


def _model() -> Any:
    return WatchedModel(responses=["x"])


#: The roots DEC-51 §3.3 names: a ``RunnableEach`` or ``RunnableAssign`` subclass and what its
#: wrapper members hold; an author's subclass of each leaf family; a stock leaf through what its
#: fields hold. Before ``ir_version`` 1.2 each was refused ``construct-not-carried``, the watched
#: member unread.
_ROOTS: Final[dict[str, Position]] = {
    "each-subclass-root": Position(
        lambda: WatchedEach(bound=_lambda()), "each.bound", (_INWARD,), ("%each[0]",)
    ),
    "each-subclass-namespace-root": Position(
        lambda: EachOfWatchedNamespace(bound=_lambda()),
        "each.__dict__",
        (_CARRIER,),
        ("%each[0]",),
    ),
    "each-subclass-holding-a-tool-root": Position(
        lambda: PlainEach(bound=WatchedTool()),
        "tool.func",
        (_INWARD,),
        ("%each[0]",),
        interrupt=True,
    ),
    "assign-subclass-root": Position(
        lambda: WatchedAssign(mapper=RunnableParallel(a=_lambda())),
        "assign.func",
        (_INWARD,),
        ("%assign[0]",),
    ),
    "prompt-subclass-root": Position(_prompt, "prompt.func", (_INWARD,), _LEAF),
    "parser-subclass-root": Position(lambda: WatchedParser(), "parser.func", (_INWARD,), _LEAF),
    "model-subclass-root": Position(_model, "model.responses", (_CONFIG,), _LEAF),
    "model-subclass-type-root": Position(
        lambda: ModelOfWatchedFields(responses=["x"]),
        "type(model).model_fields",
        (_CONFIG,),
        _LEAF,
    ),
    "tool-subclass-root": Position(
        lambda: WatchedTool(), "tool.func", (_INWARD,), _LEAF, interrupt=True
    ),
    "passthrough-over-a-callable-root": Position(
        lambda: RunnablePassthrough(CallableOfWatchedClass()),
        "callable.__class__",
        (_FOLLOWABLE,),
        _LEAF,
        reads=3,
    ),
    "stock-tool-over-a-callable-root": Position(
        _tool_over_a_callable, "callable.__class__", (_FOLLOWABLE,), _LEAF, reads=3, interrupt=True
    ),
    "tool-over-an-object-root": Position(
        lambda: tool_over(SchemaOfWatchedClass()),
        "schema.__class__",
        (_TOOL_TIER,),
        _LEAF,
        interrupt=True,
    ),
    "prompt-over-an-object-root": Position(
        lambda: holding(PromptTemplate.from_template("{question}"), "template"),
        "captured.__class__",
        (_STRING,),
        _LEAF,
    ),
    "chat-prompt-over-an-object-root": Position(
        lambda: holding(ChatPromptTemplate.from_messages([("human", "{question}")]), "messages"),
        "captured.__class__",
        (_CHAT,),
        _LEAF,
    ),
    "message-template-over-an-object-root": Position(
        _message_template_over_an_object, "captured.__class__", (_MESSAGE,), _LEAF
    ),
    "passthrough-over-an-annotated-function-root": Position(
        _passthrough_over_an_annotated_function, "captured.__class__", (_ANNOTATION,), _LEAF
    ),
}


@dataclass(frozen=True)
class _Held:
    """What a frame holds: one watched object, and how its reads go in each frame.

    ``in_assign`` and ``in_each`` are :attr:`Position.reads` beneath each frame, ``of_class`` says
    the watched read is the object's ``__class__``, which every fragment child has read, and
    ``inner`` are the segments of the nodes beneath the object's own.
    """

    build: Callable[[], Any]
    what: str
    readers: tuple[str, ...]
    in_assign: int | None = 1
    in_each: int | None = 1
    interrupt: bool = False
    of_class: bool = False
    inner: tuple[str, ...] = ()


#: What an exact ``assign`` branches to, and an exact ``each`` maps over. An each's bound is read
#: by the contract walk of the each itself as well — of the chain step, or of the root the walk asks
#: whether a contract is declared on — which follows ``bound`` inward; an assign has no such member.
_HELD: Final[dict[str, _Held]] = {
    "tool": _Held(lambda: WatchedTool(), "tool.func", (_INWARD,), in_each=2, interrupt=True),
    "tool-class": _Held(
        lambda: ToolOfWatchedClass(),
        "tool.__class__",
        (),
        None,
        None,
        interrupt=True,
        of_class=True,
    ),
    "prompt": _Held(_prompt, "prompt.func", (_INWARD,), in_each=2),
    "parser": _Held(lambda: WatchedParser(), "parser.func", (_INWARD,), in_each=2),
    "model": _Held(_model, "model.responses", (_CONFIG,)),
    "model-class": _Held(
        lambda: ModelOfWatchedClass(responses=["x"]),
        "model.__class__",
        (),
        None,
        None,
        of_class=True,
    ),
    "model-type": _Held(
        lambda: ModelOfWatchedFields(responses=["x"]), "type(model).model_fields", (_CONFIG,)
    ),
    "lambda-over-a-callable": _Held(
        lambda: RunnableLambda(CallableOfWatchedWrapper()), "callable.__wrapped__", (_SOURCE,)
    ),
    "lambda-naming-an-object": _Held(
        lambda: RunnableLambda(names_captured), "captured.__class__", (_CONSIDER, _STOCK), 3, 3
    ),
    "lambda-of-own-globals": _Held(of_own_globals, "function.__globals__", (_CANDIDATES,), 4, 4),
    "lambda-naming-a-type": _Held(
        lambda: RunnableLambda(names_a_type), "type(captured).__module__", (_STOCK,)
    ),
    "tool-over-an-object": _Held(
        lambda: tool_over(SchemaOfWatchedClass()),
        "schema.__class__",
        (_TOOL_TIER,),
        in_each=None,
        interrupt=True,
    ),
    "passthrough-over-a-callable": _Held(
        lambda: RunnablePassthrough(CallableOfWatchedClass()),
        "callable.__class__",
        (_FOLLOWABLE,),
        3,
        6,
    ),
    # What a stock object's own field holds, where it was set to something no constructor takes.
    "prompt-over-an-object": _Held(
        lambda: holding(PromptTemplate.from_template("{question}"), "template"),
        "captured.__class__",
        (_STRING,),
    ),
    "chat-prompt-over-an-object": _Held(
        lambda: holding(ChatPromptTemplate.from_messages([("human", "{question}")]), "messages"),
        "captured.__class__",
        (_CHAT,),
    ),
    "message-template-over-an-object": _Held(
        _message_template_over_an_object, "captured.__class__", (_MESSAGE,)
    ),
    "binding-over-an-object": _Held(
        lambda: holding(FakeListChatModel(responses=["x"]).bind(k=1), "kwargs"),
        "captured.__class__",
        (_OVERLAY,),
        inner=("%bind[0]",),
    ),
    "fallback-over-a-list": _Held(
        lambda: over_a_list(_lambda().with_fallbacks([_lambda()]), "fallbacks"),
        "list.__iter__",
        (_CHILDREN,),
        inner=("%fallback[0]", "%fallback[1]"),
    ),
    "sequence-over-a-list": _Held(
        lambda: over_a_list(_lambda() | _lambda() | _lambda(), "middle"),
        "list.__iter__",
        (_CHILDREN,),
        inner=("%seq[0]", "%seq[1]", "%seq[2]"),
    ),
    "branch-over-a-list": _Held(
        lambda: over_a_list(RunnableBranch((body, _lambda()), _lambda()), "branches"),
        "list.__iter__",
        (_CHILDREN,),
        inner=("%branch[0]", "%branch[1]"),
    ),
    "branch-over-a-pair": _Held(
        lambda: over_a_pair("__len__"),
        "pair.__len__",
        (_CHILDREN,),
        inner=("%branch[0]", "%branch[1]"),
    ),
    "branch-over-a-pairs-item": _Held(
        lambda: over_a_pair("__getitem__"),
        "pair.__getitem__",
        (_CHILDREN,),
        inner=("%branch[0]", "%branch[1]"),
    ),
    # What langchain-core reads of an author's object to answer a read of its own wrapper: a
    # fallback takes the hints of a callable its runnable holds, a binding its signature, and a
    # configurable runnable asks the runnable it holds. `callable_a_library_looks_at` has the rest.
    "fallback-over-a-callable": _Held(
        lambda: RunnableLambda(CallableOfWatchedHints()).with_fallbacks([_lambda()]),
        "callable.__annotations__",
        (_INWARD,),
        None,
        None,
        inner=("%fallback[0]", "%fallback[1]"),
    ),
    "binding-over-a-callable": _Held(
        lambda: RunnableLambda(CallableOfWatchedWrapper()).bind(k=1),
        "callable.__wrapped__",
        (_INWARD, _SOURCE),
        None,
        None,
        inner=("%bind[0]",),
    ),
    "configurable-over-a-tool": _Held(
        lambda: WatchedTool().configurable_fields(description=ConfigurableField(id="description")),
        "tool.func",
        (_INWARD,),
        in_each=2,
        interrupt=True,
    ),
    "lambda-reaching-a-tool": _Held(
        lambda: RunnableLambda(names_a_tools_member),
        "tool.member",
        (_ATTRIBUTE,),
        2,
        2,
        interrupt=True,
    ),
    # A contract no declaration made: a class of an author's own, or a value set by hand.
    "contract-of-watched-slots": _Held(
        lambda: _declaring(ContractOfWatchedSlots(input=("question",))),
        "contract.declared_slots",
        (_SLOTS,),
        in_each=None,
    ),
    "contract-of-watched-values": _Held(
        lambda: _declaring(ContractOfWatchedValues(input=("question",))),
        "contract.slot_value",
        (_ELECT,),
        None,
        None,
    ),
    # Pydantic 2.11 answers for an object that is no model by itself, and asks it nothing.
    **(
        {}
        if PYDANTIC_VERSION.startswith("2.11.")
        else {
            "contract-that-is-none": _Held(
                lambda: _declaring(CapturedOfWatchedClass()),
                "captured.__class__",
                (_CARRIER,),
                in_each=2,
            )
        }
    ),
    "contract-over-a-tuple": _Held(
        lambda: _declaring(NodeContract().model_copy(update={"input": WatchedTuple(("a",))})),
        "slot.__iter__",
        (_NORMALIZED,),
        in_each=None,
    ),
    "contract-of-a-tested-output": _Held(
        lambda: _declaring(
            NodeContract().model_copy(
                update={"output": _hooked(tuple, "slot", ("__len__",))(("answer",))}
            )
        ),
        "slot.__len__",
        (_WRITES,),
        None,
        None,
    ),
    "contract-under-an-authors-key": _Held(
        _declaring_under_a_key, "namespace_key.__eq__", (_CARRIER,), None, None
    ),
    "two-contracts": _Held(_of_two_contracts, "contract.__ne__", (_ELECTED,), in_each=None),
    "passthrough-over-an-annotated-function": _Held(
        _passthrough_over_an_annotated_function,
        "captured.__class__",
        (_ANNOTATION,),
        in_each=None,
    ),
}

#: The readers of a fragment child's ``__class__``: §6's wrapper walk, the digests' two class
#: checks and the concrete ``Pregel`` check. Beneath an each the walk of the each itself asks
#: whether ``bound`` can be followed as well: before the child's own reads at a chain step, and
#: after them at the root, whose own walk comes last.
_CHILD: Final = (_WALK, _INWARD, _DIGESTS, _FRAME)
_CLASS_READERS: Final[dict[tuple[str, str], tuple[str, ...]]] = {
    ("an-assign", "root"): _CHILD,
    ("an-assign", "step"): _CHILD,
    ("an-each", "root"): (*_CHILD, _FOLLOWABLE),
    ("an-each", "step"): (_FOLLOWABLE, *_CHILD),
}


def _framed(name: str, held: _Held, frame: str, place: str) -> Position:
    """One held object in one frame, the frame at the root or as a chain step."""
    put = in_assign if frame == "an-assign" else in_each
    child = "%assign[held]" if frame == "an-assign" else "%each[0]"
    at_root = place == "root"
    if not at_root:
        child = f"%seq[1]/{child}"
    nodes = (child, *(f"{child}/{segment}" for segment in held.inner))
    return Position(
        build=lambda: put(held.build()) if at_root else as_a_step(put(held.build())),
        what=held.what,
        readers=_CLASS_READERS[frame, place] if held.of_class else held.readers,
        nodes=nodes if at_root else (*_STEP, *nodes),
        reads=held.in_assign if frame == "an-assign" else held.in_each,
        interrupt=held.interrupt,
    )


_IN_FRAMES: Final[dict[str, Position]] = {
    f"{name}-in-{frame}-{place}": _framed(name, held, frame, place)
    for name, held in _HELD.items()
    for frame in ("an-assign", "an-each")
    for place in ("root", "step")
}

#: Of those, what every release already reads: beneath an each held as a chain step, where the
#: contract walk of the step follows ``bound``.
_READ_BEFORE: Final = frozenset(
    f"{held}-in-an-each-step"
    for held in (
        "tool",
        "tool-class",
        "tool-over-an-object",
        "prompt",
        "parser",
        "model-class",
        "passthrough-over-a-callable",
        "passthrough-over-an-annotated-function",
        "fallback-over-a-callable",
        "binding-over-a-callable",
        "configurable-over-a-tool",
        "contract-of-watched-slots",
        "contract-of-watched-values",
        "contract-that-is-none",
        "contract-over-a-tuple",
        "contract-of-a-tested-output",
        "contract-under-an-authors-key",
        "two-contracts",
    )
)

#: Positions the 1.2 admissions newly read (DEC-51 §3.3), each with one watched read. Three kinds
#: are held elsewhere: where a class hook is asked (:mod:`tests.sample_workflows.class_hooks`), an
#: assign mapper's keys and container (:func:`planted_mapper` and what follows it), and what a
#: library reads of a callable object (:func:`callable_a_library_looks_at`).
NEWLY_READ: Final[dict[str, Position]] = {
    **_ROOTS,
    **{name: position for name, position in _IN_FRAMES.items() if name not in _READ_BEFORE},
}

#: The same reads where every release makes them already, so that the outcome is seen to be one:
#: a chain step, what an each held as one maps over, and a ``RunnableBinding`` subclass's root.
ALREADY_READ: Final[dict[str, Position]] = {
    "each-subclass-step": Position(
        lambda: as_a_step(WatchedEach(bound=_lambda())), "each.bound", (_INWARD,), _STEP
    ),
    "assign-subclass-step": Position(
        lambda: as_a_step(WatchedAssign(mapper=RunnableParallel(a=_lambda()))),
        "assign.func",
        (_INWARD,),
        _STEP,
    ),
    "tool-subclass-step": Position(
        lambda: as_a_step(WatchedTool()), "tool.func", (_INWARD,), _STEP, interrupt=True
    ),
    # Twice in the twins: the binding's own `__getattr__` reads `bound` for a name it lacks.
    "binding-subclass-root": Position(
        lambda: WatchedBinding(bound=_lambda()), "binding.bound", (_INWARD,), ("%bind[0]",), 2
    ),
    "binding-subclass-step": Position(
        lambda: as_a_step(WatchedBinding(bound=_lambda())), "binding.bound", (_INWARD,), _STEP, 2
    ),
    "passthrough-over-a-callable-step": Position(
        lambda: as_a_step(RunnablePassthrough(CallableOfWatchedClass())),
        "callable.__class__",
        (_FOLLOWABLE,),
        _STEP,
        3,
    ),
    "lambda-over-a-callable-step": Position(
        lambda: as_a_step(RunnableLambda(CallableOfWatchedWrapper())),
        "callable.__wrapped__",
        (_SOURCE,),
        _STEP,
    ),
    **{name: position for name, position in _IN_FRAMES.items() if name in _READ_BEFORE},
}


# ── a later author's object, and the raise before it ─────────────────────────────────────


class LaterTool(BaseTool):
    """An author's tool that records every attribute read of itself, wherever it stands."""

    name: str = "later_tool"
    description: str = "Never run."

    def _run(self, *args: Any, **kwargs: Any) -> Any:
        return body(args)

    def __getattribute__(self, name: str) -> Any:
        if MODE.recording:
            LATER.append((name, asker()))
        return super().__getattribute__(name)


#: A watched object, and after it — in the order the walk meets them — a recorder; each with the
#: node ids of the twin's document.
LATER_WORKFLOWS: Final[dict[str, tuple[Callable[[], Any], tuple[str, ...]]]] = {
    "chain": (
        lambda: RunnableLambda(body) | WatchedTool() | LaterTool(),
        ("%seq[0]", "%seq[1]", "%seq[2]"),
    ),
    "assign-root": (
        lambda: RunnablePassthrough.assign(first=WatchedTool(), second=LaterTool()),
        ("%assign[first]", "%assign[second]"),
    ),
    "assign-step": (
        lambda: as_a_step(RunnablePassthrough.assign(first=WatchedTool(), second=LaterTool())),
        (*_STEP, "%seq[1]/%assign[first]", "%seq[1]/%assign[second]"),
    ),
    "each-then-a-step": (
        lambda: in_each(_model()) | LaterTool(),
        ("%seq[0]", "%seq[0]/%each[0]", "%seq[1]"),
    ),
}


# ── what an author's `__class__` can answer beside a class ───────────────────────────────


def tool_whose_class(answer: Callable[[], Any]) -> Any:
    """A tool whose ``__class__`` is ``answer()`` while reads are recorded, and true before."""

    class Answering(BaseTool):
        name: str = "answering_tool"
        description: str = "Never run."

        def _run(self, *args: Any, **kwargs: Any) -> Any:
            return body(args)

        @property  # type: ignore[misc]
        def __class__(self) -> Any:
            if not MODE.recording:
                return Answering
            READS.append(("tool.__class__", asker()))
            return answer()

    return Answering()


class PlainOfRaisingClass:
    """A plain object whose ``__class__`` raises ``AttributeError`` while reads are recorded."""

    @property  # type: ignore[misc]
    def __class__(self) -> Any:
        if MODE.recording:
            READS.append(("plain.__class__", asker()))
            raise AttributeError("__class__")
        return PlainOfRaisingClass


PLAIN: Final = PlainOfRaisingClass()


def names_plain(value: Any) -> Any:
    """A lambda body with a readable definition that names :data:`PLAIN`."""
    return body((PLAIN, value))


# ── an assign mapper's keys and container ────────────────────────────────────────────────


def _hooked(base: type, label: str, hooks: tuple[str, ...]) -> Any:
    """A subclass of ``base`` whose named hooks pass :func:`watched` and then answer as ``base``."""

    def hook(name: str) -> Any:
        inherited = getattr(base, name)

        def answered(self: object, *args: Any) -> Any:
            watched(f"{label}.{name}")
            return inherited(self, *args)

        return answered

    return type(label, (base,), {name: hook(name) for name in hooks})


#: Every hook a reading of a mapping's key, or of the mapping, could reach for.
KEY_HOOKS: Final[tuple[str, ...]] = (
    *("__hash__", "__eq__", "__ne__", "__str__", "__repr__", "__format__", "__len__", "__iter__"),
    *("__getitem__", "__contains__", "encode", "replace", "translate", "split", "startswith"),
)
CONTAINER_HOOKS: Final[tuple[str, ...]] = (
    *("__iter__", "__getitem__", "__len__", "__contains__", "keys", "values", "items", "get"),
)
RecordingKey: Final[Any] = _hooked(str, "key", KEY_HOOKS)
RecordingContainer: Final[Any] = _hooked(dict, "container", CONTAINER_HOOKS)


def planted_mapper(only: str | None = None, keys: tuple[str, str] = ("first", "second")) -> Any:
    """An assign whose stock mapper holds an author's mapping under an author's keys.

    The constructor converts a key to ``str`` and copies the mapping; a mapping written into the
    mapper's instance dictionary afterwards is what the ``map`` rule reads (DEC-51 §5 row 21).
    Every hook of either is watched, or, with ``only``, the one of that name in :data:`READS`.
    """
    key, container = RecordingKey, RecordingContainer
    if only is not None:
        key = _hooked(str, "key", tuple(h for h in KEY_HOOKS if only == f"key.{h}"))
        container = _hooked(
            dict, "container", tuple(h for h in CONTAINER_HOOKS if only == f"container.{h}")
        )
    return mapper_over(container({key(text): _lambda() for text in keys}))


def mapper_over(mapping: Any) -> Any:
    """An assign whose stock mapper holds ``mapping``, written into it after it was built."""
    assign = RunnablePassthrough.assign(first=_lambda(), second=_lambda())
    vars(assign.mapper)["steps__"] = mapping
    return assign


class AlikeKey(str):
    """A key of an author's that hashes as every other does, so that a lookup compares the two."""

    def __hash__(self) -> int:
        return 7

    def __eq__(self, other: object) -> bool:
        watched("key.__eq__")
        return super().__eq__(other)


class KeyThatIsNoText(watching("__class__", "key.__class__")):  # type: ignore[misc]
    """A key of an author's that is no ``str``."""


class ContainerThatIsNoDict(watching("__class__", "container.__class__")):  # type: ignore[misc]
    """What a mapper holds in place of its mapping: an object that is no ``dict``."""


#: Mappings a mapper was given afterwards, each new: the read watched, and the node ids of the twin
#: at the root and as a chain step. Of keys that hash apart, and are ``str`` in a ``dict``, none of
#: these is made (:func:`planted_mapper` watches them there).
ODD_MAPPINGS: Final[dict[str, tuple[Callable[[], Any], str, dict[str, tuple[str, ...]]]]] = {
    "keys-that-hash-alike": (
        lambda: {AlikeKey("first"): _lambda(), AlikeKey("second"): _lambda()},
        "key.__eq__",
        {
            "root": ("%assign[first]", "%assign[second]"),
            "step": (*_STEP, "%seq[1]/%assign[first]", "%seq[1]/%assign[second]"),
        },
    ),
    "a-key-that-is-no-text": (
        lambda: {KeyThatIsNoText(): _lambda()},
        "key.__class__",
        {"root": ("%assign[0]",), "step": (*_STEP, "%seq[1]/%assign[0]")},
    ),
    "a-container-that-is-no-dict": (
        lambda: ContainerThatIsNoDict(),
        "container.__class__",
        {"root": ("%assign[0]",), "step": _STEP},
    ),
}


# ── what a look at a callable object runs beside the reads of its members ────────────────


class _AskedMeta(type):
    """A metaclass an author gave a callable object's class: every read of the class is watched."""

    def __getattribute__(cls, name: str) -> Any:
        watched(f"metaclass.__getattribute__({name!r})")
        return super().__getattribute__(name)


class CallableOfWatchedHooks(
    _hooked(object, "callable", ("__eq__", "__hash__", "__repr__", "__str__", "__format__")),  # type: ignore[misc]
    metaclass=_AskedMeta,
):
    """A callable object of which a look can run a hook: one it compares or renders itself with, the
    property that answers for its annotations, which it has none of, and its class's own."""

    @property
    def __annotations__(self) -> Any:  # type: ignore[override]
        watched("callable.__annotations__")
        raise AttributeError("__annotations__")

    def __call__(self, value: Any) -> Any:
        return body(value)


def callable_class(metaclass: type = type) -> Any:
    """An author's callable class; two made by two metaclasses differ in nothing else."""

    class Held(metaclass=metaclass):  # type: ignore[metaclass]
        def __call__(self, value: Any) -> Any:
            return body(value)

    return Held


def compared_class() -> tuple[Any, list[tuple[object, ...]]]:
    """The same whose metaclass has its own ``__eq__`` and ``__hash__``, which answer as ``type``'s,
    and what each call of the two was handed while reads are recorded: both sides of a comparison,
    or the one class hashed."""
    asked: list[tuple[object, ...]] = []

    class Compared(type):
        def __eq__(cls, other: object) -> bool:
            if MODE.recording:
                asked.append((cls, other))
            return cls is other

        def __hash__(cls) -> int:
            if MODE.recording:
                asked.append((cls,))
            return super().__hash__()

    return callable_class(Compared), asked
