"""Sources for EX-36's tests: names that hold a lone surrogate, in digest input and in hash scope.

Builders only. Nothing here imports gebra and nothing here runs a graph: every node body, lambda,
reducer and retry predicate written here records into :data:`RAN` and raises; every model is
``tests.sample_workflows.sentinel_digests.ArmedChatModel`` — its generation methods, its
properties and its renderings armed — with its pydantic validators armed too while
:func:`validators_armed` holds (the sentinel pattern: record into ``sentinel_digests.TRIPPED``,
then raise); and every value whose class a digest would name is an ``ArmedClient`` under the
``ArmedMeta`` metaclass. None is named ``build_…``: the cross-check census reads every such factory
of ``tests/sample_workflows`` (EX-44), and these are EX-36's own.

A lone surrogate is assigned by hand to a class's ``__qualname__`` or ``__module__`` (CPython
refuses one in a class statement's name, DEC-50 §5 row 10), to a function's ``__qualname__``, or
held by a :class:`RecordingName` — a ``str`` subclass whose methods record — assigned the same way.

The module is imported by the tests and, unchanged, by the scratch script that measured the
documents the development line gave the twins before EX-36 — the values the tests pin.
"""

from __future__ import annotations

from collections.abc import Callable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass, field
from typing import Annotated, Any, Final, Generic, TypeVar

from langchain_core.messages import AIMessageChunk, SystemMessage
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables import RunnableLambda
from langgraph.graph import END, START, StateGraph
from langgraph.types import RetryPolicy
from pydantic import model_validator
from typing_extensions import Self, TypedDict

from tests.sample_workflows import sentinel_digests as sd

#: Everything a source's own code was asked to do — empty after any extraction.
RAN: list[str] = []

#: The three paths DEC-50 §3.10's tests run on (the builder, the builder-primary compiled path, an
#: expanded child level — the card's second box).
PATHS = ("builder", "compiled", "child")


def _ran(what: str) -> AssertionError:
    RAN.append(what)
    return AssertionError(f"{what} ran during extraction")


def node_body(state: Any) -> Any:
    """A node body: records and raises."""
    raise _ran("node body")


def lambda_body(value: Any) -> Any:
    """A ``RunnableLambda``'s body: records and raises."""
    raise _ran("lambda body")


# ── A recording name ───────────────────────────────────────────────────────────────────────

#: Every method of a :class:`RecordingName` that ran, by name, in order.
CALLS: list[str] = []

#: The methods :class:`RecordingName` records — its renderings, hash and comparisons, the
#: container protocol and the ``str`` methods a reader could reach for.
_HOOKS: Final = (
    "__str__",
    "__repr__",
    "__format__",
    "__hash__",
    "__eq__",
    "__ne__",
    "__lt__",
    "__le__",
    "__gt__",
    "__ge__",
    "__len__",
    "__iter__",
    "__getitem__",
    "__contains__",
    "__add__",
    "__mod__",
    "encode",
    "replace",
    "partition",
    "split",
    "startswith",
    "join",
    "lower",
    "strip",
)


class RecordingName(str):
    """A ``str`` subclass each of whose :data:`_HOOKS` records into :data:`CALLS`, then answers
    as ``str`` does — held as a class's or a function's ``__qualname__``."""

    __slots__ = ()


def _recording(hook: str) -> Callable[..., Any]:
    base = getattr(str, hook)

    def method(self: str, *args: Any, **kwargs: Any) -> Any:
        CALLS.append(hook)
        return base(self, *args, **kwargs)

    method.__name__ = hook
    return method


for _hook in _HOOKS:
    setattr(RecordingName, _hook, _recording(_hook))


# ── A metaclass that records the name reads routed through it ──────────────────────────────

#: Every read of ``__qualname__``, ``__name__`` or ``__module__`` routed through
#: :class:`NameReadMeta`, in order.
NAME_READS: list[str] = []

#: Every attribute read routed through :class:`NameReadMeta`, names and all, in order.
HOOK_READS: list[str] = []

_WATCHED: Final = frozenset({"__qualname__", "__name__", "__module__"})


class NameReadMeta(type):
    """A metaclass recording each read that goes through its own attribute access — every one in
    :data:`HOOK_READS`, a class's names also in :data:`NAME_READS` — and answering truthfully, so a
    read through it is counted, never refused."""

    def __getattribute__(cls, name: str) -> Any:
        HOOK_READS.append(name)
        if name in _WATCHED:
            NAME_READS.append(name)
        return type.__getattribute__(cls, name)


class ArmedNameReadMeta(sd.ArmedMeta, NameReadMeta):
    """``sentinel_digests.ArmedMeta`` (a class's ``__repr__``, ``__eq__`` and ``__hash__`` armed)
    that also records the reads routed through it."""


#: The calls a :class:`HashRecordingMeta` class's ``__hash__`` and ``__eq__`` answered, in order.
CLASS_CALLS: list[str] = []


class HashRecordingMeta(type):
    """A metaclass whose ``__hash__`` and ``__eq__`` record, then answer as ``type``'s do."""

    def __hash__(cls) -> int:
        CLASS_CALLS.append("__hash__")
        return type.__hash__(cls)

    def __eq__(cls, other: object) -> bool:
        CLASS_CALLS.append("__eq__")
        return cls is other


# ── A: class identities in digest input (DEC-44 §3.4) ──────────────────────────────────────

#: The models' pydantic validators that are armed — set only while :func:`validators_armed`
#: holds, since building a model runs them.
VALIDATORS_ARMED: set[str] = set()


def _trip(what: str) -> None:
    sd.TRIPPED.append(what)
    raise sd.DigestSentinelError(f"{what} was reached during digest computation")


@contextmanager
def validators_armed(*which: str) -> Iterator[None]:
    """Arm the models' pydantic validators — ``"before"`` and ``"after"``, both by default — for the
    block: an extraction inside it that validated a model again would trip."""
    VALIDATORS_ARMED.update(which or ("before", "after"))
    try:
        yield
    finally:
        VALIDATORS_ARMED.clear()


class ArmedValidatorsModel(sd.ArmedChatModel):
    """``ArmedChatModel`` with two pydantic validators armed while :func:`validators_armed` holds."""

    @model_validator(mode="before")
    @classmethod
    def _never_before(cls, data: Any) -> Any:
        if "before" in VALIDATORS_ARMED:
            _trip("a model validator (mode='before') ran")
        return data

    @model_validator(mode="after")
    def _never_after(self) -> Self:
        if "after" in VALIDATORS_ARMED:
            _trip("a model validator (mode='after') ran")
        return self


class QualnameHoldsASurrogate(ArmedValidatorsModel):
    """A model whose qualified name holds a lone surrogate (PD-085 §2.5)."""


class ModuleHoldsASurrogate(ArmedValidatorsModel):
    """A model whose module holds a lone surrogate in its first dotted segment (PD-085 §2.5)."""


class PlainNamedModel(ArmedValidatorsModel):
    """The twin: the same model with names UTF-8 encodes."""


class NeedyHoldsASurrogate(sd.NeedyChatModel):
    """(e)'s ``model_construct`` model, its qualified name holding a lone surrogate."""


QualnameHoldsASurrogate.__qualname__ = "Qualname\ud800Model"
ModuleHoldsASurrogate.__module__ = "hostile\ud800module"
NeedyHoldsASurrogate.__qualname__ = "Needy\ud800Model"


class SurrogateNamedValue(sd.ArmedClient, metaclass=sd.ArmedMeta):
    """A value (d) rule 12 writes as its class's marker, the class's qualified name holding a lone
    surrogate (PD-085 §2.5 and §2.15)."""


class PlainNamedValue(sd.ArmedClient, metaclass=sd.ArmedMeta):
    """The twin value: names UTF-8 encodes."""


SurrogateNamedValue.__qualname__ = "Value\ud800"


class _Slotted:
    """A hash fixed by the test, so a set's iteration order is the test's to choose."""

    def __init__(self, slot: int) -> None:
        self.slot = slot

    def __hash__(self) -> int:
        return self.slot

    def __eq__(self, other: object) -> bool:
        return self is other


class SlottedQualnameValue(_Slotted, sd.ArmedClient, metaclass=ArmedNameReadMeta):
    """A set member whose class's qualified name holds a lone surrogate."""


class SlottedModuleValue(_Slotted, sd.ArmedClient, metaclass=ArmedNameReadMeta):
    """A set member whose class's module holds a lone surrogate."""


SlottedQualnameValue.__qualname__ = "Slotted\ud800"
SlottedModuleValue.__module__ = "hostile\ud800module"


class OneKey(TypedDict):
    """The state of a one-node graph."""

    question: str


def one_node(bound: object) -> StateGraph[Any]:
    """A builder with one node, ``model``, bound to ``bound``: START → model → END."""
    builder: StateGraph[Any] = StateGraph(OneKey)
    builder.add_node("model", bound)  # type: ignore[call-overload]
    builder.add_edge(START, "model")
    builder.add_edge("model", END)
    return builder


def prompt_holding(value: object) -> ChatPromptTemplate:
    """A chat prompt template whose first item, a static system message, holds ``value`` in its
    content (PD-085 §2.15)."""
    return ChatPromptTemplate.from_messages(
        [
            SystemMessage(content=[{"type": "text", "text": "Answer briefly.", "extra": value}]),
            ("human", "{question}"),
        ]
    )


@dataclass(frozen=True)
class DigestShape:
    """One source whose digest input would carry a class identity holding a lone surrogate.

    Attributes:
        make: The object handed to ``gebra.extract()``, fresh per call.
        twin: The same source with names UTF-8 encodes.
        node: The carrier node's id.
        digest: The slot left absent — ``"config_digest"`` or ``"prompt_digest"``.
        offender: The class the record names.
        where: The place in the input it was met — ``{"member": …}`` in C, ``{"item": …}`` in M.
    """

    make: Callable[[], object]
    twin: Callable[[], object]
    node: str
    digest: str
    offender: type
    where: dict[str, Any] = field(default_factory=dict)


#: PD-085 §2.5's five shapes and §2.15's two prompt-form shapes.
PD_085_SHAPES: dict[str, DigestShape] = {
    "2.5-qualname-builder": DigestShape(
        lambda: one_node(QualnameHoldsASurrogate()),
        lambda: one_node(PlainNamedModel()),
        "model",
        "config_digest",
        QualnameHoldsASurrogate,
        {"member": "provider"},
    ),
    "2.5-qualname-compiled": DigestShape(
        lambda: one_node(QualnameHoldsASurrogate()).compile(),
        lambda: one_node(PlainNamedModel()).compile(),
        "model",
        "config_digest",
        QualnameHoldsASurrogate,
        {"member": "provider"},
    ),
    "2.5-qualname-lcel": DigestShape(
        lambda: RunnableLambda(lambda_body) | QualnameHoldsASurrogate(),
        lambda: RunnableLambda(lambda_body) | PlainNamedModel(),
        "%seq[1]",
        "config_digest",
        QualnameHoldsASurrogate,
        {"member": "provider"},
    ),
    "2.5-module-builder": DigestShape(
        lambda: one_node(ModuleHoldsASurrogate()),
        lambda: one_node(PlainNamedModel()),
        "model",
        "config_digest",
        ModuleHoldsASurrogate,
        {"member": "provider"},
    ),
    "2.5-marker-builder": DigestShape(
        lambda: one_node(PlainNamedModel(plumbing=SurrogateNamedValue())),
        lambda: one_node(PlainNamedModel(plumbing=PlainNamedValue())),
        "model",
        "config_digest",
        SurrogateNamedValue,
        {"member": "params"},
    ),
    "2.15-prompt-lcel": DigestShape(
        lambda: prompt_holding(SurrogateNamedValue()) | PlainNamedModel(),
        lambda: prompt_holding(PlainNamedValue()) | PlainNamedModel(),
        "%seq[0]",
        "prompt_digest",
        SurrogateNamedValue,
        {"item": 0},
    ),
    "2.15-prompt-builder": DigestShape(
        lambda: one_node(prompt_holding(SurrogateNamedValue())),
        lambda: one_node(prompt_holding(PlainNamedValue())),
        "model",
        "prompt_digest",
        SurrogateNamedValue,
        {"item": 0},
    ),
}

#: Further places such an identity sits in C: a set's member (rule 11, which sorts by canonical
#: bytes) and a binding's overlay (``"bound"``).
FURTHER_SHAPES: dict[str, DigestShape] = {
    "set-member": DigestShape(
        lambda: one_node(PlainNamedModel(plumbing=frozenset({SurrogateNamedValue()}))),
        lambda: one_node(PlainNamedModel(plumbing=frozenset({PlainNamedValue()}))),
        "model",
        "config_digest",
        SurrogateNamedValue,
        {"member": "params"},
    ),
    "bound-overlay": DigestShape(
        lambda: RunnableLambda(lambda_body) | PlainNamedModel().bind(extra=SurrogateNamedValue()),
        lambda: RunnableLambda(lambda_body) | PlainNamedModel().bind(extra=PlainNamedValue()),
        "%seq[1]/%bind[0]",
        "config_digest",
        SurrogateNamedValue,
        {"member": "bound"},
    ),
}


def needy_constructed() -> StateGraph[Any]:
    """(e)'s edge beside such a class: a ``model_construct``-built model missing its one required
    field, its qualified name holding a lone surrogate — one node."""
    return one_node(NeedyHoldsASurrogate.model_construct())


def needy_with_a_marker() -> StateGraph[Any]:
    """(e)'s edge met after such a class: the same model, its ``metadata`` — a field read before
    the missing ``model_name`` — holding a value of a class so named — one node."""
    return one_node(NeedyHoldsASurrogate.model_construct(metadata={"k": SurrogateNamedValue()}))


def discarded_mapping(value: object | None = None) -> StateGraph[Any]:
    """A model field holding a mapping whose first member is ``value`` — by default a value of such
    a class — and whose second key has no member name: (d) rule 9 gives the whole mapping the
    ``"mapping:key"`` marker, so the class's identity never reaches the input — one node, whose
    digest is computed. Its twin holds a :class:`PlainNamedValue` there."""
    first = SurrogateNamedValue() if value is None else value
    return one_node(PlainNamedModel(plumbing={"first": first, ("no", "name"): "second"}))


def discarded_in_a_prompt(value: object | None = None) -> StateGraph[Any]:
    """The same in the prompt form: a node bound to a chat prompt template whose static message's
    content holds a mapping with ``value`` — by default a value of such a class — and a key with
    no member name after it, written whole as the ``"mapping:key"`` marker; its twin holds a
    :class:`PlainNamedValue` there."""
    first = SurrogateNamedValue() if value is None else value
    content: list[str | dict[Any, Any]] = [
        {"type": "text", "text": "Answer briefly.", "extra": first, ("no", "name"): 1}
    ]
    return one_node(
        ChatPromptTemplate.from_messages([SystemMessage(content=content), ("human", "{question}")])
    )


def prompt_with_a_gap() -> StateGraph[Any]:
    """(b)'s vocabulary gap beside such a class: item 0 holds the value, item 1 is a message of a
    class outside the closed vocabulary — one node."""
    return one_node(
        ChatPromptTemplate.from_messages(
            [
                SystemMessage(content=[{"type": "text", "text": "hi", "x": SurrogateNamedValue()}]),
                AIMessageChunk(content="outside the closed vocabulary"),
            ]
        )
    )


# ── B: DEC-50 §3.10's first three members ──────────────────────────────────────────────────


class ChannelTypeHoldsASurrogate:
    """A channel's declared type whose qualified name holds a lone surrogate (an exact ``str``)."""


class ChannelTypeNamedByASubclass:
    """A channel's declared type whose qualified name is a ``str`` subclass holding one."""


class ChannelTypeUnderAMetaclass(metaclass=NameReadMeta):
    """Such a type under a metaclass that records name reads routed through it."""


class PlainChannelType:
    """The twin: a channel type with names UTF-8 encodes."""


class PlainChannelTypeUnderAMetaclass(metaclass=NameReadMeta):
    """The twin of :class:`ChannelTypeUnderAMetaclass`: names UTF-8 encodes, the same metaclass."""


_ITEM = TypeVar("_ITEM")


class GenericNamedByASubclass(Generic[_ITEM]):
    """A generic origin whose qualified name is a ``str`` subclass holding a lone surrogate — a
    channel typed ``GenericNamedByASubclass[int]`` reaches the renderer's f-string over it."""


class PlainChannelTypeNamedByASubclass:
    """The twin of :class:`ChannelTypeNamedByASubclass`: a recording name that encodes."""


ChannelTypeHoldsASurrogate.__qualname__ = "Channel\ud800Type"
ChannelTypeNamedByASubclass.__qualname__ = RecordingName("Channel\ud800Type")
ChannelTypeUnderAMetaclass.__qualname__ = "Channel\ud800Type"
GenericNamedByASubclass.__qualname__ = RecordingName("Generic\ud800")
PlainChannelTypeNamedByASubclass.__qualname__ = RecordingName("PlainChannelTypeNamedByASubclass")

#: A type variable — a declared type the renderer has no spelling for, the sentinel's other source.
UNSPELLED = TypeVar("UNSPELLED")


def reducer_holding_a_surrogate(left: Any, right: Any) -> Any:
    """A reducer whose qualified name holds a lone surrogate: records and raises."""
    raise _ran("reducer_holding_a_surrogate")


def reducer_named_by_a_subclass(left: Any, right: Any) -> Any:
    """A reducer whose qualified name is a ``str`` subclass holding one: records and raises."""
    raise _ran("reducer_named_by_a_subclass")


def plain_reducer(left: Any, right: Any) -> Any:
    """The twin reducer: records and raises."""
    raise _ran("plain_reducer")


reducer_holding_a_surrogate.__qualname__ = "reducer\ud800"
reducer_named_by_a_subclass.__qualname__ = RecordingName("reducer\ud800")


class CallableReducer(metaclass=NameReadMeta):
    """A callable instance as reducer, its class's qualified name holding a lone surrogate."""

    def __call__(self, left: Any, right: Any) -> Any:
        raise _ran("CallableReducer.__call__")


class PlainCallableReducer(metaclass=NameReadMeta):
    """The twin of :class:`CallableReducer`: names UTF-8 encodes, the same metaclass."""

    def __call__(self, left: Any, right: Any) -> Any:
        raise _ran("PlainCallableReducer.__call__")


class CallableReducerNamedByASubclass:
    """A callable instance as reducer, its class's qualified name a ``str`` subclass holding one."""

    def __call__(self, left: Any, right: Any) -> Any:
        raise _ran("CallableReducerNamedByASubclass.__call__")


class CallableReducerUnderAHashingMeta(metaclass=HashRecordingMeta):
    """A callable instance as reducer, its class under a metaclass whose ``__hash__`` and ``__eq__``
    record, its qualified name holding a lone surrogate."""

    def __call__(self, left: Any, right: Any) -> Any:
        raise _ran("CallableReducerUnderAHashingMeta.__call__")


CallableReducer.__qualname__ = "Callable\ud800Reducer"
CallableReducerNamedByASubclass.__qualname__ = RecordingName("Callable\ud800Reducer")
CallableReducerUnderAHashingMeta.__qualname__ = "Callable\ud800Reducer"


class BoomHoldsASurrogate(Exception):
    """A ``retry_on`` class whose qualified name holds a lone surrogate (an exact ``str``)."""


class BoomNamedByASubclass(Exception):
    """A ``retry_on`` class whose qualified name is a ``str`` subclass holding one."""


class BoomUnderAMetaclass(Exception, metaclass=NameReadMeta):
    """Such a class under a metaclass that records name reads routed through it."""


class PlainBoomUnderAMetaclass(Exception, metaclass=NameReadMeta):
    """A plain-named class under the same metaclass."""


class PlainBoomNamedByASubclass(Exception):
    """The twin of :class:`BoomNamedByASubclass`: a recording name that encodes."""


class IntNameMeta(type):
    """A metaclass answering a class's ``__qualname__`` with an ``int`` — a name that is no ``str``,
    which only a metaclass's own attribute access can give (the type slot holds a ``str``)."""

    def __getattribute__(cls, name: str) -> Any:
        if name == "__qualname__":
            NAME_READS.append(name)
            return 7
        return type.__getattribute__(cls, name)


class BoomNamedByAnInt(Exception, metaclass=IntNameMeta):
    """A ``retry_on`` class whose name, read through its metaclass, is no ``str``."""


BoomHoldsASurrogate.__qualname__ = "Boom\ud800"
BoomNamedByASubclass.__qualname__ = RecordingName("Boom\ud800")
BoomUnderAMetaclass.__qualname__ = "Boom\ud800"
PlainBoomNamedByASubclass.__qualname__ = RecordingName("PlainBoomNamedByASubclass")


def retry_predicate(error: BaseException) -> bool:
    """A callable ``retry_on`` — the opaque trigger set's other source: records and raises."""
    raise _ran("retry_predicate")


def channel_graph(annotation: object) -> StateGraph[Any]:
    """A builder whose one state key ``v`` is declared ``annotation``: START → n → END."""
    state = TypedDict("state", {"v": annotation})  # type: ignore[valid-type]
    builder: StateGraph[Any] = StateGraph(state)
    builder.add_node("n", node_body)
    builder.add_edge(START, "n")
    builder.add_edge("n", END)
    return builder


def reducer_graph(reducer: object) -> StateGraph[Any]:
    """A builder whose one state key ``v`` is ``Annotated[list, reducer]``."""
    return channel_graph(Annotated[list, reducer])


def retry_graph(retry_on: object, max_attempts: int = 3) -> StateGraph[Any]:
    """A builder whose node ``n`` retries on ``retry_on``: START → n → END."""
    builder: StateGraph[Any] = StateGraph(OneKey)
    builder.add_node(
        "n",
        node_body,
        retry_policy=RetryPolicy(max_attempts=max_attempts, retry_on=retry_on),  # type: ignore[arg-type]
    )
    builder.add_edge(START, "n")
    builder.add_edge("n", END)
    return builder


class ParentState(TypedDict):
    """The parent level of the child path."""

    x: int


def on_path(builder: StateGraph[Any], path: str) -> object:
    """``builder`` as the object a path hands to ``gebra.extract()``: the builder itself; compiled
    (builder-primary, no cross-check asked); or compiled and mounted as node ``sub`` of a parent
    builder, START → sub → END — an expanded child level, whose ids carry ``sub/``."""
    if path == "builder":
        return builder
    compiled = builder.compile()
    if path == "compiled":
        return compiled
    parent: StateGraph[Any] = StateGraph(ParentState)
    parent.add_node("sub", compiled)
    parent.add_edge(START, "sub")
    parent.add_edge("sub", END)
    return parent


#: DEC-50 §3.10's member sources, by name: (the builder, its twin whose document hashes today).
#: Each twin takes the same posture by a route every release has had — a type with no spelling
#: (a ``TypeVar``), a callable trigger set — or names the same thing in UTF-8.
CHANNEL_SOURCES: dict[str, Callable[[], StateGraph[Any]]] = {
    "type-exact": lambda: channel_graph(ChannelTypeHoldsASurrogate),
    "type-subclass": lambda: channel_graph(ChannelTypeNamedByASubclass),
    "type-list-member": lambda: channel_graph(list[ChannelTypeHoldsASurrogate]),
    "type-list-member-subclass": lambda: channel_graph(list[ChannelTypeNamedByASubclass]),
}
REDUCER_SOURCES: dict[str, Callable[[], StateGraph[Any]]] = {
    "function-exact": lambda: reducer_graph(reducer_holding_a_surrogate),
    "callable-instance": lambda: reducer_graph(CallableReducer()),
}
RETRY_SOURCES: dict[str, Callable[[], StateGraph[Any]]] = {
    "single-exact": lambda: retry_graph(BoomHoldsASurrogate),
    "sequence-exact": lambda: retry_graph((ValueError, BoomHoldsASurrogate)),
    "single-subclass": lambda: retry_graph(BoomNamedByASubclass),
    "sequence-subclass": lambda: retry_graph((BoomNamedByASubclass, KeyError)),
}

#: The twins whose documents hash today, by name — pinned to the development line before EX-36.
TWINS: dict[str, Callable[[], StateGraph[Any]]] = {
    "type-plain": lambda: channel_graph(PlainChannelType),
    "type-plain-subclass": lambda: channel_graph(PlainChannelTypeNamedByASubclass),
    "type-unspelled": lambda: channel_graph(UNSPELLED),
    "type-list-unspelled": lambda: channel_graph(list[UNSPELLED]),  # type: ignore[valid-type]
    "reducer-plain": lambda: reducer_graph(plain_reducer),
    "retry-plain": lambda: retry_graph(ValueError),
    "retry-plain-sequence": lambda: retry_graph((ValueError, KeyError)),
    "retry-plain-subclass": lambda: retry_graph(PlainBoomNamedByASubclass),
    "retry-predicate": lambda: retry_graph(retry_predicate),
}
