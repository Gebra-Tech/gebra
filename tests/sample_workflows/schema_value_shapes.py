"""Values that pass for a JSON type inside a declared ``args_schema``, their hooks on recorders.

Card EX-50. A declared ``args_schema`` — a tool's own, or ``@gebra.contract(args_schema=…)`` — is a
tree of values an author wrote, and three functions carry it: the declaration's check, the hash
and the dump. Each asked ``isinstance(value, bool)`` and handed on what passed as the object it was
given. Two kinds of object pass without being ``True`` or ``False``: one whose ``__class__`` answers
``bool``, on every tested Python, and one of an ``int`` subclass whose metaclass's ``mro()`` lists
``bool``, which CPython makes from 3.12 on. This module holds both kinds, the claimants of the other
JSON types, and a value whose ``__class__`` raises.

**A shape** (:class:`SchemaShape`) says how its value is made and what it is *by its own type*,
written plainly: the integer an ``int`` subclass holds, say, or :data:`NO_JSON` for an object of no
JSON type. What a function gives that plain value is what the shape is held to, so a test compares
the two rather than stating an outcome of its own.

**A recorder** sits on every hook that rendering, testing for truth, converting, comparing, hashing
or iterating a value would reach, on ``__class__`` and on ``__getattribute__``, and on four hooks of
the value's metaclass. Inside :func:`recording` each writes its name to the log and then answers,
so a read that was made shows without ending anything.
:func:`hooks_that_fire` performs the ordinary read each recorder watches: the control a silent log
is worth nothing without.

Every node and tool body here raises a :class:`BaseException`: nothing under extraction may run.
"""

from __future__ import annotations

import enum
import operator
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from typing import Any, Final, TypedDict

from langchain_core.tools import StructuredTool
from langgraph.graph import END, START, StateGraph

import gebra


class SchemaValueSentinelError(BaseException):
    """Raised by a body here that is run — no :class:`Exception`, so no guard can swallow it."""


class _Recorder:
    """What the recorders below write to. Off while a shape is made, which is the author's own act;
    on around the reads under test.

    An object and not a module-level ``list``: the cross-check census takes every such ``list`` of a
    sample module for a sentinel ledger and pins it.
    """

    def __init__(self) -> None:
        self.on = False
        #: The hooks that ran since :func:`recording` was last entered, in order.
        self.ran: list[str] = []


RECORDER: Final = _Recorder()


@contextmanager
def recording() -> Iterator[list[str]]:
    """Record for the block, into an emptied log."""
    del RECORDER.ran[:]
    RECORDER.on = True
    try:
        yield RECORDER.ran
    finally:
        RECORDER.on = False


def record(hook: str) -> None:
    """Note that ``hook`` ran, where the recorders are on."""
    if RECORDER.on:
        RECORDER.ran.append(hook)


# ── The recorders ────────────────────────────────────────────────────────────────────────

#: The ordinary read each recorder on a value watches.
VALUE_READS: Final[dict[str, Callable[[Any], object]]] = {
    "__str__": str,
    "__repr__": repr,
    "__format__": lambda value: format(value, ""),
    "__bool__": bool,
    # `operator.index` answers an `int` subclass with the object itself, so the hook is asked.
    "__index__": lambda value: value.__index__(),
    "__int__": int,
    "__float__": float,
    "__eq__": lambda value: value == 0,
    "__hash__": hash,
    "__iter__": iter,
    "__len__": len,
    "__getattr__": lambda value: value.no_such_member,
    "__class__": lambda value: value.__class__,
    "__getattribute__": lambda value: value.__doc__,
}

#: The same for the four recorders on the value's metaclass, read off its class.
METACLASS_READS: Final[dict[str, Callable[[Any], object]]] = {
    "type.__getattribute__": operator.attrgetter("__name__"),
    "type.__eq__": lambda cls: cls == int,
    "type.__hash__": hash,
    "type.__repr__": repr,
}

#: What each hook answers on a class that inherits none — enough for the read to go on.
_ANSWERS: Final[dict[str, Callable[..., object]]] = {
    "__str__": lambda value: "the author's text",
    "__repr__": lambda value: "the author's text",
    "__format__": lambda value, spec: "the author's text",
    "__bool__": lambda value: True,
    "__index__": lambda value: 1,
    "__int__": lambda value: 1,
    "__float__": lambda value: 1.0,
    "__hash__": lambda value: 0,
    "__iter__": lambda value: iter(()),
    "__len__": lambda value: 0,
}


def _recorder(hook: str, base: type) -> Callable[..., object]:
    """``hook`` of ``base`` — or its plain answer, where ``base`` is ``object`` — recorded."""
    inherited = _ANSWERS.get(hook) if base is object else None
    answer = inherited or getattr(base, hook, None) or _ANSWERS[hook]

    def recorded(self: object, *args: object) -> object:
        record(hook)
        return answer(self, *args)

    return recorded


def _namespace(base: type, claims: object, through: str) -> dict[str, object]:
    """A class body of ``base`` with a recorder on every hook of :data:`VALUE_READS`."""

    def claimed(self: object) -> object:
        record("__class__")
        if isinstance(claims, Exception):
            raise claims
        return type(self) if claims is None else claims

    def read(self: object, name: str) -> object:
        record("__getattribute__")
        if name == "__class__" and through == "__getattribute__":
            return claimed(self)
        return object.__getattribute__(self, name)

    def missing(self: object, name: str) -> object:
        record("__getattr__")
        raise AttributeError(name)

    namespace: dict[str, object] = {"__getattribute__": read, "__getattr__": missing}
    if through == "property":
        namespace["__class__"] = property(claimed)
    for hook in VALUE_READS:
        if hook not in ("__getattribute__", "__getattr__", "__class__"):
            namespace[hook] = _recorder(hook, base)
    return namespace


def _metaclass(mro: Callable[[type], list[type]] | None) -> type:
    """A metaclass with a recorder on each hook of :data:`METACLASS_READS`."""

    def recorded(hook: str) -> Callable[..., object]:
        answer = getattr(type, hook)

        def hooked(cls: type, *args: object) -> object:
            record(f"type.{hook}")
            return answer(cls, *args)

        return hooked

    namespace: dict[str, object] = {
        hook: recorded(hook) for hook in ("__getattribute__", "__eq__", "__hash__", "__repr__")
    }
    if mro is not None:
        namespace["mro"] = mro
    return type("RecordingMeta", (type,), namespace)


def recording_class(
    name: str,
    base: type = object,
    *,
    claims: object = None,
    through: str = "property",
    mro: Callable[[type], list[type]] | None = None,
) -> type:
    """A subclass of ``base`` that records every hook and answers ``claims`` for ``__class__`` —
    itself when ``claims`` is ``None``, by raising it when it is an exception."""
    made: type = _metaclass(mro)(name, (base,), _namespace(base, claims, through))
    return made


def hooks_that_fire(value: object) -> set[str]:
    """The recorders that record when the ordinary read each watches is made of ``value``."""
    fired: set[str] = set()
    for reads, target in ((VALUE_READS, value), (METACLASS_READS, type(value))):
        for hook, read in reads.items():
            with recording() as ran:
                try:
                    read(target)
                except (AttributeError, TypeError, ValueError, RuntimeError):
                    pass  # what the read came to does not matter: whether it was recorded does
                if hook in ran:
                    fired.add(hook)
    return fired


# ── Classes that list bool ───────────────────────────────────────────────────────────────


def _bool_first(cls: type) -> list[type]:
    own, *rest = type.mro(cls)
    return [own, bool, *rest]


def _bool_after_int(cls: type) -> list[type]:
    own, *rest = type.mro(cls)
    at = rest.index(int) + 1
    return [own, *rest[:at], bool, *rest[at:]]


def _bool_without_int(cls: type) -> list[type]:
    own, *rest = type.mro(cls)
    return [own, bool, *(base for base in rest if base is not int)]


def _makes_a_class_that_lists_bool() -> bool:
    try:
        type("Meta", (type,), {"mro": _bool_first})("ListsBool", (int,), {})
    except TypeError:
        return False
    return True


#: Whether this interpreter makes an ``int`` subclass whose metaclass's ``mro()`` lists ``bool``,
#: asked by making one and not by version: CPython takes only bases of a fitting layout from an
#: ``mro()``, and ``bool``'s fits ``int``'s from 3.12 on.
LISTS_BOOL: Final[bool] = _makes_a_class_that_lists_bool()


def _enum_member() -> object:
    """A member of an ``int`` ``Enum`` whose class lists ``bool``, with renderings of its own."""

    class ListingEnumMeta(enum.EnumMeta):
        def mro(cls) -> list[type]:
            own, *rest = type.mro(cls)
            return [own, bool, *rest] if int in rest else [own, *rest]

    class Listed(int, enum.Enum, metaclass=ListingEnumMeta):
        FIVE = 5

        def __str__(self) -> str:
            record("__str__")
            return "the author's text"

        def __repr__(self) -> str:
            record("__repr__")
            return "the author's text"

    return Listed.FIVE


# ── The shapes ───────────────────────────────────────────────────────────────────────────


#: An object of no JSON type that claims nothing: what such a shape is by its own type.
NO_JSON: Final = object()


@dataclass(frozen=True)
class SchemaShape:
    """One way a value passes for a JSON type.

    Attributes:
        make: Makes the value.
        like: What the value is by its own type, written plainly: the JSON data it holds, or
            :data:`NO_JSON`.
        records: Whether every hook of :data:`VALUE_READS` and :data:`METACLASS_READS` is on a
            recorder; the plain shapes are the ones an author would write.
    """

    make: Callable[[], object]
    like: object
    records: bool = True


def _claims(name: str, claimed: object, **options: Any) -> Callable[[], object]:
    return lambda: recording_class(name, claims=claimed, **options)()


def _plain_claimant(**namespace: object) -> Callable[[], object]:
    body = {"__class__": property(lambda self: bool), **namespace}
    return lambda: type("PlainClaimant", (), body)()


def _lists(name: str, mro: Callable[[type], list[type]], held: int) -> Callable[[], object]:
    return lambda: recording_class(name, int, mro=mro)(held)


def _plain_lister(held: int) -> Callable[[], object]:
    return lambda: type("Meta", (type,), {"mro": _bool_first})("PlainLister", (int,), {})(held)


#: Values that pass for a ``bool`` — an ``isinstance(value, bool)`` answers ``True`` for each —
#: and are neither ``True`` nor ``False``.
PASSES_FOR_BOOL: Final[dict[str, SchemaShape]] = {
    "claims-bool": SchemaShape(_claims("ClaimsBool", bool), NO_JSON),
    "claims-bool-through-getattribute": SchemaShape(
        _claims("AnswersBool", bool, through="__getattribute__"), NO_JSON
    ),
    # Rendered by `object.__repr__`, whose text holds the object's address.
    "claims-bool-with-no-str": SchemaShape(_plain_claimant(), NO_JSON, records=False),
    "claims-bool-and-says-true": SchemaShape(
        _plain_claimant(__str__=lambda self: "true"), NO_JSON, records=False
    ),
    "int-that-claims-bool": SchemaShape(
        lambda: recording_class("ClaimingInt", int, claims=bool)(5), 5
    ),
    "float-that-claims-bool": SchemaShape(
        lambda: recording_class("ClaimingFloat", float, claims=bool)(1.5), 1.5
    ),
    # A number that passed for a `bool` missed a number's own steps (IR-SPEC §6.1 steps 5-6, §6.3):
    # the spelling JSON gives it, and the refusal of one JSON has no exact form for.
    "whole-float-that-claims-bool": SchemaShape(
        lambda: recording_class("ClaimingWholeFloat", float, claims=bool)(5.0), 5.0
    ),
    "nan-that-claims-bool": SchemaShape(
        lambda: recording_class("ClaimingNan", float, claims=bool)("nan"), float("nan")
    ),
    "int-that-claims-bool-holding-too-much": SchemaShape(
        lambda: recording_class("ClaimingBigInt", int, claims=bool)(2**60), 2**60
    ),
    "str-that-claims-bool": SchemaShape(
        lambda: recording_class("ClaimingStr", str, claims=bool)("text"), "text"
    ),
    # Text that has no UTF-8 form, which the hash refuses in a string.
    "surrogate-that-claims-bool": SchemaShape(
        lambda: recording_class("ClaimingSurrogate", str, claims=bool)("\ud800"), "\ud800"
    ),
    "dict-that-claims-bool": SchemaShape(
        lambda: recording_class("ClaimingDict", dict, claims=bool)({"k": 1}), {"k": 1}
    ),
    # What it holds is read once it is read as a `dict`, and refused where JSON cannot carry it.
    "dict-that-claims-bool-around-an-object": SchemaShape(
        lambda: recording_class("ClaimingHolder", dict, claims=bool)({"k": NO_JSON}),
        {"k": NO_JSON},
    ),
    "list-that-claims-bool": SchemaShape(
        lambda: recording_class("ClaimingList", list, claims=bool)([1, 2]), [1, 2]
    ),
    "tuple-that-claims-bool": SchemaShape(
        lambda: recording_class("ClaimingTuple", tuple, claims=bool)((1, 2)), [1, 2]
    ),
}

#: The same, by a class that lists ``bool``. Empty where the interpreter refuses such a class.
LISTING_BOOL: Final[dict[str, SchemaShape]] = (
    {
        "lists-bool": SchemaShape(_lists("ListsBool", _bool_first, 5), 5),
        # With no rendering of its own, one is written as `bool` writes what is not `True`: the
        # text `False`, for five as for nought.
        "lists-bool-with-no-str": SchemaShape(_plain_lister(5), 5, records=False),
        "lists-bool-holding-nought": SchemaShape(_plain_lister(0), 0, records=False),
        "lists-bool-after-int": SchemaShape(_lists("ListsBoolAfter", _bool_after_int, 5), 5),
        "lists-bool-as-an-enum-member": SchemaShape(_enum_member, 5, records=False),
        # Past the I-JSON exact range (IR-SPEC §6.3), which its passing for a `bool` hid.
        "lists-bool-holding-too-much": SchemaShape(
            _lists("ListsBoolBig", _bool_first, 2**60), 2**60
        ),
        # `int` left out of the bases it lists: by its own type it is no integer.
        "lists-bool-and-not-int": SchemaShape(
            _lists("ListsBoolOnly", _bool_without_int, 5), NO_JSON
        ),
    }
    if LISTS_BOOL
    else {}
)

#: Objects of no JSON type that claim one, and one whose ``__class__`` raises (DEC-51 §3.4; PD-127).
CLAIMS_ANOTHER: Final[dict[str, SchemaShape]] = {
    **{
        f"claims-{claimed.__name__}": SchemaShape(
            _claims(f"Claims{claimed.__name__.title()}", claimed), NO_JSON
        )
        for claimed in (int, float, str, dict, list, tuple)
    },
    "class-raises": SchemaShape(_claims("ClassRaises", RuntimeError("__class__ raised")), NO_JSON),
}

#: Values of a JSON type's own subclass that claim a type asked for before their own, or whose
#: ``__class__`` raises: each ended the read at a test that came before its own type's.
CLAIMS_OVER_ITS_OWN: Final[dict[str, SchemaShape]] = {
    "str-that-claims-int": SchemaShape(
        lambda: recording_class("StrClaimsInt", str, claims=int)("text"), "text"
    ),
    "list-that-claims-dict": SchemaShape(
        lambda: recording_class("ListClaimsDict", list, claims=dict)([1, 2]), [1, 2]
    ),
    "str-whose-class-raises": SchemaShape(
        lambda: recording_class("RaisingStr", str, claims=RuntimeError("__class__ raised"))("text"),
        "text",
    ),
    "dict-whose-class-raises": SchemaShape(
        lambda: recording_class("RaisingDict", dict, claims=RuntimeError("__class__ raised"))(
            {"k": 1}
        ),
        {"k": 1},
    ),
}

#: Values that claim nothing: what each function gives them is what the shapes above are held to.
CLAIMS_NOTHING: Final[dict[str, SchemaShape]] = {
    "object": SchemaShape(_claims("Plain", None), NO_JSON),
    "int-subclass": SchemaShape(lambda: recording_class("PlainInt", int)(5), 5),
    "float-subclass": SchemaShape(lambda: recording_class("PlainFloat", float)(1.5), 1.5),
    "str-subclass": SchemaShape(lambda: recording_class("PlainStr", str)("text"), "text"),
    "dict-subclass": SchemaShape(lambda: recording_class("PlainDict", dict)({"k": 1}), {"k": 1}),
    "list-subclass": SchemaShape(lambda: recording_class("PlainList", list)([1, 2]), [1, 2]),
    "tuple-subclass": SchemaShape(lambda: recording_class("PlainTuple", tuple)((1, 2)), [1, 2]),
}

#: Every shape this interpreter makes.
SHAPES: Final[dict[str, SchemaShape]] = {
    **PASSES_FOR_BOOL,
    **LISTING_BOOL,
    **CLAIMS_ANOTHER,
    **CLAIMS_OVER_ITS_OWN,
    **CLAIMS_NOTHING,
}


def _key(name: str, claims: object) -> Callable[[], object]:
    """A recording object a mapping can hold as a key. Building the mapping hashes it."""
    return _claims(name, claims)


#: Mapping keys that are no strings, by what they claim.
KEYS: Final[dict[str, Callable[[], object]]] = {
    "claims-str": _key("ClaimsStrKey", str),
    "claims-bool": _key("ClaimsBoolKey", bool),
    "claims-nothing": _key("PlainKey", None),
    "class-raises": _key("RaisingKey", RuntimeError("__class__ raised")),
}

#: Mapping keys that are strings by their own type, by what they claim. Each holds ``k``.
TEXT_KEYS: Final[dict[str, Callable[[], object]]] = {
    "claims-nothing": lambda: recording_class("PlainTextKey", str)("k"),
    "claims-bool": lambda: recording_class("ClaimingTextKey", str, claims=bool)("k"),
    "class-raises": lambda: recording_class(
        "RaisingTextKey", str, claims=RuntimeError("__class__ raised")
    )("k"),
}


@dataclass(frozen=True)
class NumberKey:
    """A mapping key that is a number by its own type, of an ``int`` or ``float`` subclass.

    Attributes:
        make: Makes the key.
        text: What ``str()`` of the key answers.
        renders: The recorders that ``str()`` sets off.
    """

    make: Callable[[], object]
    text: str
    renders: frozenset[str]


def _number_key(base: type, held: float, claims: object, *, own_text: bool) -> NumberKey:
    """A recording key of ``base`` that holds ``held`` — rendered as the number is, or, with
    ``own_text``, by a ``__str__`` that answers a text of its own."""

    def rendered(self: object) -> str:
        record("__str__")
        return "the author's text"

    def make() -> object:
        made = recording_class(f"Recording{base.__name__.title()}Key", base, claims=claims)
        if own_text:
            made = type(made)(made.__name__, (made,), {"__str__": rendered})
        return made(held)

    if own_text:
        return NumberKey(make, "the author's text", frozenset({"__str__"}))
    # What a number inherits for its `__str__` is `object`'s, which asks for the `__repr__`.
    return NumberKey(make, str(held), frozenset({"__str__", "__repr__"}))


#: Mapping keys that are numbers by their own type, by what they claim and by whose text they have.
NUMBER_KEYS: Final[dict[str, NumberKey]] = {
    f"{base.__name__}-that-claims-{claimed}{text}": _number_key(
        base, held, claims, own_text=text != ""
    )
    for base, held in ((int, 7), (float, 1.5))
    for claimed, claims in (("str", str), ("nothing", None))
    for text in ("", "-with-a-text-of-its-own")
}


#: The schema object itself, as a ``dict`` subclass by what it answers for its ``__class__``. Each
#: holds the plain schema it is made from.
SCHEMA_OBJECTS: Final[dict[str, Callable[[dict[str, Any]], dict[str, Any]]]] = {
    "claims-nothing": lambda held: recording_class("PlainSchema", dict)(held),
    "claims-bool": lambda held: recording_class("ClaimingSchema", dict, claims=bool)(held),
    "claims-to-be-a-class": lambda held: recording_class("ClassSchema", dict, claims=type)(held),
    "class-raises": lambda held: recording_class(
        "RaisingSchema", dict, claims=RuntimeError("__class__ raised")
    )(held),
}


# ── Declarations and workflows ───────────────────────────────────────────────────────────


class SchemaState(TypedDict):
    """The one-key state the workflows below declare."""

    query: str


def schema_holding(value: object) -> dict[str, Any]:
    """An ``args_schema`` with ``value`` as a member, as an array's item and inside a tuple."""
    return {
        "type": "object",
        "properties": {"x": {"default": value, "enum": [value, "b"], "examples": ({"y": value},)}},
    }


def _tool_body(**arguments: object) -> object:
    raise SchemaValueSentinelError("a tool body was run")


def _wired(node: Any) -> StateGraph[SchemaState]:
    builder: StateGraph[SchemaState] = StateGraph(SchemaState)
    builder.add_node("node", node)
    builder.add_edge(START, "node")
    builder.add_edge("node", END)
    return builder


def tool_workflow(schema: dict[str, Any]) -> StateGraph[SchemaState]:
    """A tool as a node, ``schema`` its own ``args_schema``.

    Assigned to the tool once it is built: LangChain's constructor asks a schema object questions
    of its own, whether it is a class for one, and refuses some of the objects here.
    """
    tool = StructuredTool(name="t", description="Never run.", args_schema={}, func=_tool_body)
    tool.args_schema = schema
    return _wired(tool)


def decorated_workflow(schema: dict[str, Any]) -> StateGraph[SchemaState]:
    """A node declared with ``@gebra.contract(args_schema=schema)``: the declaration is made here."""

    def node(state: SchemaState) -> dict[str, Any]:
        raise SchemaValueSentinelError("a node body was run")

    return _wired(gebra.contract(args_schema=schema)(node))


#: The two ways a workflow declares an ``args_schema``.
ENTRY_POINTS: Final[dict[str, Callable[[dict[str, Any]], StateGraph[SchemaState]]]] = {
    "tool": tool_workflow,
    "decorator": decorated_workflow,
}
