"""EX-40: the Σ reading's own reads of the builder's mappings and keys, under WA-07.

DEC-46 §3.10 named them (PD-089 §2 measured a ``str``-subclass key's and read the rest): a bound
``.items()`` over the mapping held as
``builder.channels``, a ``str``-subclass key hashed and its ``encode`` called and rendered with
``!r``, a non-``str`` key passed to ``unicodedata.normalize``, and ``_optional_keys`` hashing raw
schema keys — with ``builder.schemas`` read through a bound ``.items()`` and each schema's members
iterated by their own ``__iter__`` (in the card's scope by its placement). Each is now made without running
a method of the mapping or of the key wherever a record rules what the method-free read writes
(INTROSPECTION-SPEC §1 rule 3; DEC-46 §3.3's unbound pattern):

* a ``dict`` instance, a subclass included, is read only through the unbound ``dict.items`` where
  it is ``builder.channels`` or a model's ``model_fields``;
* every key is tested ``issubclass(type(key), str)`` first and read as its ``str.__str__`` copy: the
  NFC form, the lone-surrogate test (code points, no codec — DEC-50 §3.3, PD-113 §13), every set,
  lookup and message hold the copy; a channel key that is no ``str`` gets no entry and one
  ``state-key-not-a-string`` naming its type (DEC-50 §3.9).

Read as found here, and pinned so that a change to it is seen (open; the audit entry and PD-136 say
so): a ``builder.channels`` that is no ``dict``, which cannot be read without its own methods; and
``builder.schemas`` and each schema's members whatever their type, a ``dict`` subclass included —
the ``Mapping`` test and the mapping's own ``items()``, the members by their own iteration — which the
project owner's selections of 2026-12-23 leave as found and send to a ruling after 0.3.0. A member
that a
planted object's own method kept the reading from reading before EX-40 is read now; where a read
EX-40 leaves unchanged fails on it, ``gebra.extract()`` raises what the same member raises held in
plain sight, pinned beside that twin (PD-135 §4). Each recorder here records the hook and the frame
that called it, is armed only after the source is built, compiled and mounted, and has its armed
control; every node body and manager ``get`` records and raises (``derived_slot_sources``); every
source is fresh; nothing runs a graph.
"""

from __future__ import annotations

import abc
import collections
import dataclasses
import operator
import os
import sys
import types
import typing
from collections.abc import Callable, Iterator, Mapping
from typing import Annotated, Any

import pytest
from langgraph.channels.binop import BinaryOperatorAggregate
from langgraph.channels.last_value import LastValue
from langgraph.graph import END, START, StateGraph
from pydantic.fields import FieldInfo
from typing_extensions import TypedDict

from gebra.extraction import ExtractionEnvelope, extract
from gebra.extraction import state as state_module
from gebra.extraction.warnings import ExtractionWarningCode
from gebra.ir.canonical import canonical_bytes
from gebra.naming import type_identity
from tests.extraction import derived_slot_sources as src

PATHS = src.PATHS

#: Every hook a recorder here ran while armed, as ``(owner.hook, module:function)``.
RECORDED: list[tuple[str, str]] = []


class _Switch:
    """Whether the recorders record (an object, not a list)."""

    on = False
    #: ``owner.hook`` names that raise :data:`RAISE_WITH` when reached while armed.
    raising: frozenset[str] = frozenset()


ARMED = _Switch()


class AuthorsOwnError(Exception):
    """The test's own exception class — no ``RuntimeError``, so unrelated to the suite's sentinel."""


#: The one instance a raising hook raises (re-made per test by the autouse fixture).
RAISE_WITH: list[AuthorsOwnError] = [AuthorsOwnError("planted")]


def _caller() -> str:
    frame: Any = sys._getframe(2)
    while frame is not None and frame.f_globals.get("__name__") == __name__:
        frame = frame.f_back
    return "?" if frame is None else f"{frame.f_globals.get('__name__')}:{frame.f_code.co_name}"


def _note(owner: str, hook: str) -> None:
    if not ARMED.on:
        return
    name = f"{owner}.{hook}"
    RECORDED.append((name, _caller()))
    if name in ARMED.raising:
        raise RAISE_WITH[0]


@pytest.fixture(autouse=True)
def _clean() -> Iterator[None]:
    src.RAN.clear()
    RECORDED.clear()
    ARMED.on = False
    ARMED.raising = frozenset()
    RAISE_WITH[0] = AuthorsOwnError("planted")
    yield
    ARMED.on = False
    ARMED.raising = frozenset()
    HIDDEN.clear()
    ALIASES.clear()
    assert src.RAN == [], src.RAN


# ── the recorders ─────────────────────────────────────────────────────────────────────────


class Key(str):
    """A ``str``-subclass key whose own methods record: the hooks a hashing probe, a comparison, a
    rendering, an encoding, an iteration or an attribute read of it would run."""

    def __hash__(self) -> int:
        _note("Key", "__hash__")
        return str.__hash__(self)

    def __eq__(self, other: object) -> bool:
        _note("Key", "__eq__")
        return str.__eq__(self, other)

    def __ne__(self, other: object) -> bool:
        _note("Key", "__ne__")
        return str.__ne__(self, other)

    def __lt__(self, other: str) -> bool:
        _note("Key", "__lt__")
        return str.__lt__(self, other)

    def __repr__(self) -> str:
        _note("Key", "__repr__")
        return str.__repr__(self)

    def __str__(self) -> str:
        _note("Key", "__str__")
        return str.__str__(self)

    def __format__(self, spec: str) -> str:
        _note("Key", "__format__")
        return str.__format__(self, spec)

    def encode(self, encoding: str = "utf-8", errors: str = "strict") -> bytes:
        _note("Key", "encode")
        return str.encode(self, encoding, errors)

    def __len__(self) -> int:
        _note("Key", "__len__")
        return str.__len__(self)

    def __iter__(self) -> Iterator[str]:
        _note("Key", "__iter__")
        return str.__iter__(self)

    def __getitem__(self, index: Any) -> str:
        _note("Key", "__getitem__")
        return str.__getitem__(self, index)

    def __getattribute__(self, name: str) -> Any:
        _note("Key", "__getattribute__")
        return object.__getattribute__(self, name)


KEY_HOOKS = (
    "__hash__",
    "__eq__",
    "__ne__",
    "__lt__",
    "__repr__",
    "__str__",
    "__format__",
    "encode",
    "__len__",
    "__iter__",
    "__getitem__",
    "__getattribute__",
)


class RefusingKey(Key):
    """…whose own ``encode`` refuses a spelling UTF-8 encodes."""

    def encode(self, encoding: str = "utf-8", errors: str = "strict") -> bytes:
        _note("RefusingKey", "encode")
        raise UnicodeEncodeError(encoding, str.__str__(self), 0, 1, "refused by the key's encode")


class AcceptingKey(Key):
    """…whose own ``encode`` accepts a spelling that holds a lone surrogate."""

    def encode(self, encoding: str = "utf-8", errors: str = "strict") -> bytes:
        _note("AcceptingKey", "encode")
        return b"accepted"


class Foreign:
    """A key that is no ``str``, whose every hook records — ``__class__`` among them, which an
    ``isinstance`` miss reads through the object's own attribute access."""

    def __hash__(self) -> int:
        _note(type(self).__name__, "__hash__")
        return 7

    def __eq__(self, other: object) -> bool:
        _note(type(self).__name__, "__eq__")
        return self is other

    def __repr__(self) -> str:
        _note(type(self).__name__, "__repr__")
        return "Foreign()"

    def __str__(self) -> str:
        _note(type(self).__name__, "__str__")
        return "Foreign"

    def __format__(self, spec: str) -> str:
        _note(type(self).__name__, "__format__")
        return "Foreign"

    @property  # type: ignore[misc]
    def __class__(self) -> type[Any]:
        _note(type(self).__name__, "__class__")
        return type(self)


FOREIGN_HOOKS = ("__hash__", "__eq__", "__repr__", "__str__", "__format__", "__class__")


class RaisingClass(Foreign):
    """A key that is no ``str`` whose ``__class__``, armed, raises the test's own exception."""

    @property  # type: ignore[misc]
    def __class__(self) -> type[Any]:
        _note("RaisingClass", "__class__")
        return type(self)


class Claimant(Foreign):
    """A key that is no ``str`` whose ``__class__`` claims ``str`` — so ``isinstance(key, str)``,
    which the reading made as found, answers true."""

    @property  # type: ignore[misc]
    def __class__(self) -> type[Any]:
        _note("Claimant", "__class__")
        return str


class RecordingMeta(type):
    """A metaclass whose hooks record: an attribute read of its class, the class's hash, comparison
    and rendering, and the two checks it answers as the second argument of one — the hooks a type
    test or a type's naming made through the class itself would run (EX-40 adds
    ``issubclass(type(x), …)`` and ``naming.type_identity``, neither of which may reach one)."""

    def __getattribute__(cls, name: str) -> Any:
        _note("RecordingMeta", "__getattribute__")
        return type.__getattribute__(cls, name)

    def __hash__(cls) -> int:
        _note("RecordingMeta", "__hash__")
        return type.__hash__(cls)

    def __eq__(cls, other: object) -> bool:
        _note("RecordingMeta", "__eq__")
        return type.__eq__(cls, other)

    def __repr__(cls) -> str:
        _note("RecordingMeta", "__repr__")
        return type.__repr__(cls)

    def __instancecheck__(cls, instance: Any) -> bool:
        _note("RecordingMeta", "__instancecheck__")
        return type.__instancecheck__(cls, instance)

    def __subclasscheck__(cls, subclass: type) -> bool:
        _note("RecordingMeta", "__subclasscheck__")
        return type.__subclasscheck__(cls, subclass)


META_HOOKS = (
    "__getattribute__",
    "__hash__",
    "__eq__",
    "__repr__",
    "__instancecheck__",
    "__subclasscheck__",
)


class MetaKey(metaclass=RecordingMeta):
    """A key that is no ``str``, of a class under :class:`RecordingMeta`."""


class MetaDict(dict[Any, Any], metaclass=RecordingMeta):
    """A ``dict`` subclass under :class:`RecordingMeta`."""


class RecordingDict(dict[Any, Any]):
    """A ``dict`` subclass whose own reads record (DEC-46 §4's list)."""

    def __len__(self) -> int:
        _note("RecordingDict", "__len__")
        return dict.__len__(self)

    def __bool__(self) -> bool:
        _note("RecordingDict", "__bool__")
        return dict.__len__(self) > 0

    def __iter__(self) -> Iterator[Any]:
        _note("RecordingDict", "__iter__")
        return dict.__iter__(self)

    def __contains__(self, key: object) -> bool:
        _note("RecordingDict", "__contains__")
        return dict.__contains__(self, key)

    def __getitem__(self, key: Any) -> Any:
        _note("RecordingDict", "__getitem__")
        return dict.__getitem__(self, key)

    def get(self, *args: Any) -> Any:
        _note("RecordingDict", "get")
        return dict.get(self, *args)

    def items(self) -> Any:
        _note("RecordingDict", "items")
        return dict.items(self)

    def keys(self) -> Any:
        _note("RecordingDict", "keys")
        return dict.keys(self)

    def values(self) -> Any:
        _note("RecordingDict", "values")
        return dict.values(self)

    def __getattribute__(self, name: str) -> Any:
        _note("RecordingDict", "__getattribute__")
        return object.__getattribute__(self, name)


DICT_HOOKS = (
    "__len__",
    "__bool__",
    "__iter__",
    "__contains__",
    "__getitem__",
    "get",
    "items",
    "keys",
    "values",
    "__getattribute__",
)


class RecordingMapping(Mapping[Any, Any]):
    """A mapping that is no ``dict``, whose every method records — and its ``__class__``, which an
    ``isinstance`` against an abstract class (the kept ``Mapping`` test) reads through the object's
    own attribute access on every call (CPython's ``_abc_instancecheck``)."""

    def __init__(self, held: dict[Any, Any]) -> None:
        self._held = held

    @property  # type: ignore[misc]
    def __class__(self) -> type[Any]:
        _note("RecordingMapping", "__class__")
        return type(self)

    def __getitem__(self, key: Any) -> Any:
        _note("RecordingMapping", "__getitem__")
        return self._held[key]

    def __iter__(self) -> Iterator[Any]:
        _note("RecordingMapping", "__iter__")
        return iter(self._held)

    def __len__(self) -> int:
        _note("RecordingMapping", "__len__")
        return len(self._held)

    def items(self) -> Any:
        _note("RecordingMapping", "items")
        return Mapping.items(self)


class HidingDict(dict[Any, Any]):
    """A ``dict`` subclass whose own ``items()`` records and answers otherwise than its storage: it
    hides the member keyed ``'k'`` and any member keyed by an object in :data:`HIDDEN`."""

    def items(self) -> Any:
        _note("HidingDict", "items")
        return [
            (key, value)
            for key, value in dict.items(self)
            if key != "k" and all(key is not hidden for hidden in HIDDEN)
        ]


#: What a :class:`HidingDict` hides beside ``'k'`` (a schema class, for ``builder.schemas``).
HIDDEN: list[object] = []


class SubstitutingDict(dict[Any, Any]):
    """A ``dict`` subclass whose own ``items()`` records and answers a good channel in place of the
    stored ``k``."""

    def items(self) -> Any:
        _note("SubstitutingDict", "items")
        return [(key, LastValue(int) if key == "k" else value) for key, value in dict.items(self)]


class RecordingOrdered(collections.OrderedDict[Any, Any]):
    """An ``OrderedDict`` whose own ``items()`` records and answers as the stock one does: its own
    order, and none of a member set into its storage alone."""

    def items(self) -> Any:
        _note("RecordingOrdered", "items")
        return collections.OrderedDict.items(self)


class RaisingItems(dict[Any, Any]):
    """A ``dict`` subclass whose own ``items()`` records (a test arms it to raise)."""

    def items(self) -> Any:
        _note("RaisingItems", "items")
        return dict.items(self)


class RaisingClassDict(dict[Any, Any]):
    """A ``dict`` subclass whose ``__class__`` records (a test arms it to raise)."""

    @property  # type: ignore[misc]
    def __class__(self) -> type[Any]:
        _note("RaisingClassDict", "__class__")
        return type(self)


class Bare(dict[Any, Any]):
    """A ``dict`` subclass that defines nothing: an ``items`` set on the instance is what a bound
    ``.items()`` finds."""


def _instance_items(held: dict[Any, Any], hidden: str) -> Callable[[], Any]:
    """An ``items`` for an instance's own attribute: it records and hides the member ``hidden``."""

    def items() -> Any:
        _note("instance", "items")
        return [(key, value) for key, value in dict.items(held) if key != hidden]

    return items


class CollidingKey(str):
    """A ``str``-subclass key that, armed (after the build), hashes as ``'value'`` and answers
    ``True`` to every ``==`` — so a duplicate test over raw keys takes it for an earlier key."""

    def __hash__(self) -> int:
        if not ARMED.on:
            return str.__hash__(self)
        _note("CollidingKey", "__hash__")
        return hash("value")

    def __eq__(self, other: object) -> bool:
        if not ARMED.on:
            return str.__eq__(self, other)
        _note("CollidingKey", "__eq__")
        return True


class HidingName(str):
    """A field name whose own ``__hash__`` records and whose own ``__eq__``, armed, answers
    ``False`` — so a lookup by the raw name finds nothing."""

    def __hash__(self) -> int:
        _note("HidingName", "__hash__")
        return str.__hash__(self)

    def __eq__(self, other: object) -> bool:
        if not ARMED.on:
            return str.__eq__(self, other)
        _note("HidingName", "__eq__")
        return False


class HashingMeta(type):
    """A metaclass whose ``__hash__`` and ``__eq__`` record: what a hashing probe of a class under
    it runs."""

    def __hash__(cls) -> int:
        _note("HashingMeta", "__hash__")
        return type.__hash__(cls)

    def __eq__(cls, other: object) -> bool:
        _note("HashingMeta", "__eq__")
        return type.__eq__(cls, other)


class MetaChannel(metaclass=HashingMeta):
    """A channel object of the test's own, of a class under :class:`HashingMeta` (no
    ``BaseChannel``)."""


class ChannelMeta(abc.ABCMeta):
    """``BaseChannel``'s own metaclass, with a ``__hash__`` that records."""

    def __hash__(cls) -> int:
        _note("ChannelMeta", "__hash__")
        return type.__hash__(cls)


class AuthorChannel(LastValue[Any], metaclass=ChannelMeta):
    """An author's own ``LastValue`` subclass, placed by ``Annotated[int, AuthorChannel]`` — a
    functional ``TypedDict`` delivers it, with no edit of the builder."""


class TypObject:
    """A callable annotation object (``typing`` takes it as a type) whose ``__class__`` records;
    calling it records in the node bodies' ledger and raises."""

    def __call__(self, *args: Any, **kwargs: Any) -> Any:
        src.RAN.append("TypObject called")
        raise AssertionError("TypObject called")

    @property  # type: ignore[misc]
    def __class__(self) -> type[Any]:
        _note("TypObject", "__class__")
        return type(self)


class MetaOp(metaclass=HashingMeta):
    """A reducer's operator, of a class under :class:`HashingMeta`; calling it records in the node
    bodies' ledger and raises."""

    def __call__(self, left: Any, right: Any) -> Any:
        src.RAN.append("MetaOp called")
        raise AssertionError("MetaOp called")


class ForgedMember:
    """A ``model_fields`` member that is no ``FieldInfo``, whose ``__class__`` records."""

    @property  # type: ignore[misc]
    def __class__(self) -> type[Any]:
        _note("ForgedMember", "__class__")
        return type(self)


class RecordingFieldInfo(FieldInfo):  # type: ignore[misc]  # final in the stubs; a test's own subclass
    """A ``FieldInfo`` subclass whose attribute access records."""

    def __getattribute__(self, name: str) -> Any:
        _note("RecordingFieldInfo", "__getattribute__")
        return object.__getattribute__(self, name)


class RecordingName(str):
    """A ``str``-subclass name — a class's ``__qualname__`` — whose own methods record."""

    def __format__(self, spec: str) -> str:
        _note("RecordingName", "__format__")
        return str.__format__(self, spec)

    def __str__(self) -> str:
        _note("RecordingName", "__str__")
        return str.__str__(self)

    def __eq__(self, other: object) -> bool:
        _note("RecordingName", "__eq__")
        return str.__eq__(self, other)

    def __hash__(self) -> int:
        _note("RecordingName", "__hash__")
        return str.__hash__(self)

    def __repr__(self) -> str:
        _note("RecordingName", "__repr__")
        return str.__repr__(self)


class ModuleObject:
    """A function's ``__module__`` that is no ``str``, whose ``__class__`` records."""

    @property  # type: ignore[misc]
    def __class__(self) -> type[Any]:
        _note("ModuleObject", "__class__")
        return type(self)


class ArgsObject:
    """An alias's ``__args__`` of the test's own, whose truth test, length and iteration record."""

    def __bool__(self) -> bool:
        _note("ArgsObject", "__bool__")
        return True

    def __len__(self) -> int:
        _note("ArgsObject", "__len__")
        return 1

    def __iter__(self) -> Iterator[Any]:
        _note("ArgsObject", "__iter__")
        return iter((int,))


_T = typing.TypeVar("_T")


class MetaGeneric(typing.Generic[_T], metaclass=HashingMeta):
    """A generic class of the test's own under :class:`HashingMeta`, declared as ``MetaGeneric[int]``."""


class MetaLiteralMember(metaclass=HashingMeta):
    """A class under :class:`HashingMeta`; an instance of it is a ``Literal``'s member."""


class NamedGeneric(typing.Generic[_T]):
    """A generic class of the test's own whose ``__qualname__`` is a :class:`RecordingName`."""


NamedGeneric.__qualname__ = RecordingName("NamedGeneric")


class NamedOperator:
    """A reducer's operator whose class's ``__qualname__`` is a :class:`RecordingName`; calling it
    records in the node bodies' ledger and raises."""

    def __call__(self, left: Any, right: Any) -> Any:
        src.RAN.append("NamedOperator called")
        raise AssertionError("NamedOperator called")


NamedOperator.__qualname__ = RecordingName("NamedOperator")


def _module_reducer(left: Any, right: Any) -> Any:
    """A reducer function; each source gets its own copy, whose ``__module__`` is a
    :class:`ModuleObject`. Calling it records in the node bodies' ledger and raises."""
    src.RAN.append("_module_reducer called")
    raise AssertionError("_module_reducer called")


#: Every hook of the recorders above, as recorded.
ROUTE_HOOKS = frozenset(
    {
        "HidingDict.items",
        "SubstitutingDict.items",
        "RecordingOrdered.items",
        "RaisingItems.items",
        "RaisingClassDict.__class__",
        "instance.items",
        "CollidingKey.__hash__",
        "CollidingKey.__eq__",
        "HidingName.__hash__",
        "HidingName.__eq__",
        "HashingMeta.__hash__",
        "HashingMeta.__eq__",
        "ChannelMeta.__hash__",
        "TypObject.__class__",
        "ForgedMember.__class__",
        "RecordingFieldInfo.__getattribute__",
        "RecordingName.__format__",
        "RecordingName.__str__",
        "RecordingName.__eq__",
        "RecordingName.__hash__",
        "RecordingName.__repr__",
        "ModuleObject.__class__",
        "ArgsObject.__bool__",
        "ArgsObject.__len__",
        "ArgsObject.__iter__",
    }
)


def test_each_recorder_records_every_hook_it_is_relied_on_for() -> None:
    """The armed control: each recorder kind records each hook when the hook is called."""
    ARMED.on = True
    key = Key("k")
    hash(key)
    _ = key == "x"
    _ = key != "x"
    _ = key < "x"
    repr(key)
    str(key)
    format(key, "")
    Key.encode(key)
    len(key)
    iter(key)
    _ = key[0]
    _ = key.upper
    with pytest.raises(UnicodeEncodeError):
        RefusingKey.encode(RefusingKey("k"))
    AcceptingKey.encode(AcceptingKey("k"))
    foreign = Foreign()
    hash(foreign)
    _ = foreign == 1
    repr(foreign)
    str(foreign)
    format(foreign, "")
    assert not isinstance(foreign, str)
    assert isinstance(Claimant(), str)
    held = RecordingDict({"k": 1})
    len(held)
    bool(held)
    iter(held)
    _ = "k" in held
    _ = held["k"]
    RecordingDict.get(held, "k")
    RecordingDict.items(held)
    RecordingDict.keys(held)
    RecordingDict.values(held)
    _ = held.copy
    mapping = RecordingMapping({"k": 1})
    list(mapping.items())
    _ = mapping["k"]
    len(mapping)
    assert isinstance(mapping, Mapping)
    _ = MetaKey.__qualname__
    hash(MetaKey)
    _ = MetaKey == int
    repr(MetaKey)
    isinstance(1, MetaKey)
    issubclass(int, MetaKey)
    HidingDict({"k": 1}).items()
    SubstitutingDict({"k": 1}).items()
    RecordingOrdered({"k": 1}).items()
    RaisingItems({"k": 1}).items()
    _ = RaisingClassDict({"k": 1}).__class__
    _instance_items({"k": 1}, "k")()
    colliding = CollidingKey("k")
    hash(colliding)
    assert colliding == "x"
    hiding = HidingName("k")
    hash(hiding)
    assert (hiding == "k") is False
    hash(MetaChannel)
    _ = MetaChannel == int
    hash(AuthorChannel)
    assert not isinstance(TypObject(), int)
    assert not isinstance(ForgedMember(), int)
    _ = RecordingFieldInfo(annotation=int, default=0).default
    name = RecordingName("n")
    format(name, "")
    str(name)
    assert name == "n"
    hash(name)
    repr(name)
    assert not isinstance(ModuleObject(), int)
    arguments = ArgsObject()
    assert arguments
    len(arguments)
    iter(arguments)
    ARMED.on = False
    fired = {hook for hook, _ in RECORDED}
    assert fired >= ROUTE_HOOKS
    assert {f"Key.{hook}" for hook in KEY_HOOKS} <= fired
    assert {"RefusingKey.encode", "AcceptingKey.encode"} <= fired
    assert {f"Foreign.{hook}" for hook in FOREIGN_HOOKS} <= fired
    assert "Claimant.__class__" in fired
    assert {f"RecordingDict.{hook}" for hook in DICT_HOOKS} <= fired
    assert {
        "RecordingMapping.items",
        "RecordingMapping.__iter__",
        "RecordingMapping.__getitem__",
        "RecordingMapping.__len__",
        "RecordingMapping.__class__",
    } <= fired
    assert {f"RecordingMeta.{hook}" for hook in META_HOOKS} <= fired


# ── sources ───────────────────────────────────────────────────────────────────────────────

MANAGED = Annotated[int, src.ArmedInt]


def _functional(name: str, members: dict[Any, Any]) -> Any:
    return TypedDict(name, members)  # type: ignore[operator]  # the functional form, at runtime


def _wired(schema: Any, **node: Any) -> StateGraph[Any]:
    builder: StateGraph[Any] = StateGraph(schema)
    builder.add_node("n", src.node, **node)
    builder.add_edge(START, "n")
    builder.add_edge("n", END)
    return builder


def _keyed(members: dict[Any, Any], name: str = "S") -> Callable[[], StateGraph[Any]]:
    return lambda: _wired(_functional(name, members))


def _plain() -> StateGraph[Any]:
    return _wired(_functional("S", {"k": int, "value": int}))


def _with_managed() -> StateGraph[Any]:
    return _wired(_functional("S", {"k": int, "steps": MANAGED}))


def _replace(attribute: str, wrap: Callable[[dict[Any, Any]], Any]) -> Callable[[Any], None]:
    def plant(builder: Any) -> None:
        object.__setattr__(builder, attribute, wrap(dict(getattr(builder, attribute))))

    return plant


def _replace_members(wrap: Callable[[dict[Any, Any]], Any]) -> Callable[[Any], None]:
    def plant(builder: Any) -> None:
        schemas = builder.schemas
        for schema in list(dict.keys(schemas)):
            dict.__setitem__(schemas, schema, wrap(dict(dict.__getitem__(schemas, schema))))

    return plant


def _plain_channel_k(builder: Any) -> None:
    """The plain declaration of ``k`` beside a managed ``Key('k')`` — after ``compile()``, which
    refuses the shape built whole (DEC-46 §3.5)."""
    dict.__setitem__(builder.channels, "k", LastValue(int))


def _beside_plain_node_schema() -> StateGraph[Any]:
    """DEC-40 §4 tripwire (v)'s builder: a functional ``TypedDict`` whose ``Key`` key is declared
    managed, beside a node's ``input_schema`` declaring the same name plain (PD-089 §2)."""
    return _wired(
        _functional("S", {Key("k"): MANAGED, "value": int}),
        input_schema=_functional("PlainK", {"k": int}),
    )


def _model_schema() -> StateGraph[Any]:
    import pydantic

    model = pydantic.create_model("M", **{Key("k"): (int, 0), "value": (int, ...)})  # type: ignore[call-overload]
    return _wired(model)


def _exact_model_schema() -> StateGraph[Any]:
    import pydantic

    model = pydantic.create_model("M", k=(int, 0), value=(int, ...))
    return _wired(model)


def _dataclass_schema(name: object) -> Callable[[], StateGraph[Any]]:
    def build() -> StateGraph[Any]:
        import dataclasses

        schema = dataclasses.make_dataclass(
            "D",
            [("value", int), (name, int, dataclasses.field(default=0))],  # type: ignore[list-item]
        )
        return _wired(schema)

    return build


def _source(shape: src.Shape, path: str) -> object:
    return src.source(shape, path)


def _extract_armed(made: object, *, raising: frozenset[str] = frozenset()) -> ExtractionEnvelope:
    ARMED.raising = raising
    ARMED.on = True
    try:
        return extract(made)
    finally:
        ARMED.on = False


def _reading(envelope: ExtractionEnvelope) -> tuple[bytes, list[tuple[str, str, Any]]]:
    """What a twin comparison compares: the canonical document and every warning's code, message
    and detail."""
    return canonical_bytes(envelope.ir), [
        (warning.code.value, warning.message, warning.detail) for warning in envelope.warnings
    ]


def _constructs(envelope: ExtractionEnvelope) -> list[str]:
    return [
        str(warning.detail["construct"])
        for warning in envelope.warnings
        if warning.code is ExtractionWarningCode.UNSUPPORTED_CONSTRUCT
        and str(warning.detail["construct"]).startswith("state-")
    ]


def _level_state(envelope: ExtractionEnvelope, path: str) -> Any:
    if path != "child":
        return envelope.ir.state
    (carrier,) = (node for node in envelope.ir.nodes if node.id == "sub")
    assert carrier.subgraph is not None
    return carrier.subgraph.state


# ── a dict-subclass channels or managed mapping: read through dict.items alone ────────────

DICT_PLANTS: dict[str, tuple[Callable[[], StateGraph[Any]], Callable[[Any], None]]] = {
    "channels": (_plain, _replace("channels", RecordingDict)),
    "channels-metaclassed": (_plain, _replace("channels", MetaDict)),
    "managed": (_with_managed, _replace("managed", RecordingDict)),
    "managed-empty": (_plain, _replace("managed", RecordingDict)),
}


@pytest.mark.parametrize("path", PATHS)
@pytest.mark.parametrize("which", sorted(DICT_PLANTS))
def test_a_dict_subclass_mapping_runs_none_of_its_own_methods(which: str, path: str) -> None:
    """A ``dict`` subclass planted as ``builder.channels`` or ``builder.managed``: no method it
    defines runs (DEC-46 §3.3's read, now the Σ reading's too for ``builder.channels``), and the
    document and warnings are its plain twin's — the subclass's storage is what ``dict.items``
    yields. Red before EX-40 for ``channels`` (its bound ``items`` and the ``Mapping`` test's
    ``__class__`` read); ``managed`` is EX-23's read, a guard here."""
    build, plant = DICT_PLANTS[which]
    planted = _source(src.Shape(build, plant), path)
    twin = _source(src.Shape(build), path)

    envelope = _extract_armed(planted)

    assert RECORDED == []
    assert _reading(envelope) == _reading(extract(twin))


@pytest.mark.parametrize("path", PATHS)
@pytest.mark.parametrize("which", sorted(DICT_PLANTS))
def test_a_raising_method_of_a_dict_subclass_mapping_is_never_reached(
    which: str, path: str
) -> None:
    """Every method the ``dict`` subclass defines armed to raise the test's own exception: the
    extraction returns its plain twin's document — none of them is reached."""
    build, plant = DICT_PLANTS[which]
    planted = _source(src.Shape(build, plant), path)

    envelope = _extract_armed(
        planted,
        raising=frozenset(f"RecordingDict.{hook}" for hook in DICT_HOOKS)
        | frozenset(f"RecordingMeta.{hook}" for hook in META_HOOKS),
    )

    assert RECORDED == []
    assert _reading(envelope) == _reading(extract(_source(src.Shape(build), path)))


@pytest.mark.parametrize("path", PATHS)
def test_a_dict_subclass_whose_items_answers_otherwise_is_read_by_its_storage(path: str) -> None:
    """A ``dict`` subclass held as ``builder.channels`` whose own ``items()`` hides the member
    ``'k'`` is read by its storage, its ``items()`` never called: the plain twin's document. Before
    EX-40 its answer decided (the key dropped from Σ), measured on both trees (EX-40's evidence)."""
    planted = _source(src.Shape(_plain, _replace("channels", HidingDict)), path)

    envelope = _extract_armed(planted)

    assert RECORDED == []
    assert _reading(envelope) == _reading(extract(_source(src.Shape(_plain), path)))


# ── builder.schemas and a schema's members: read as found (open) ───────────────────────────

#: A ``dict`` subclass held as ``builder.schemas`` or as each schema's members: the hooks the
#: reading runs of it, in order, each by the function named — as the reading ran them before
#: EX-40 (open: PD-136) — and the method a raise is armed on.
SCHEMA_READS: dict[str, tuple[Callable[[Any], None], list[tuple[str, str]], str]] = {
    "schemas": (
        _replace("schemas", RecordingDict),
        [
            ("RecordingDict.__getattribute__", "abc:__instancecheck__"),
            ("RecordingDict.__getattribute__", "gebra.extraction.state:_schemas"),
            ("RecordingDict.items", "gebra.extraction.state:_schemas"),
        ],
        "RecordingDict.items",
    ),
    "members": (
        _replace_members(RecordingDict),
        [("RecordingDict.__iter__", "gebra.extraction.state:_member_keys")],
        "RecordingDict.__iter__",
    ),
}


@pytest.mark.parametrize("path", PATHS)
@pytest.mark.parametrize("which", sorted(SCHEMA_READS))
def test_a_dict_subclass_schemas_mapping_or_members_is_read_as_found(which: str, path: str) -> None:
    """Open, pinned as found (PD-136; the project owner's selections of 2026-12-23): a ``dict``
    subclass held as ``builder.schemas`` is read by the ``Mapping`` test — which reads its
    ``__class__`` through its own attribute access — and its own bound ``items()``; one held as a
    schema's members, by its own iteration. Exactly these hooks run, each by the function named;
    the document is the plain twin's."""
    plant, reads, _first = SCHEMA_READS[which]
    planted = _source(src.Shape(_plain, plant), path)

    envelope = _extract_armed(planted)

    assert RECORDED == reads
    assert _reading(envelope) == _reading(extract(_source(src.Shape(_plain), path)))


@pytest.mark.parametrize("path", PATHS)
@pytest.mark.parametrize("which", sorted(SCHEMA_READS))
def test_a_raising_method_of_a_schemas_mapping_or_members_leaves_extract_as_raised(
    which: str, path: str
) -> None:
    """…and where that method raises — no record names an outcome, and no catch DEC-51 §3.12 lists
    takes it — the exception leaves ``gebra.extract()`` as raised (DEC-51 §3.1): the test's own
    instance, by identity; the hooks recorded up to it; nothing ran (the node bodies' ledger read
    here, after the raise)."""
    plant, reads, first = SCHEMA_READS[which]
    planted = _source(src.Shape(_plain, plant), path)
    instance = AuthorsOwnError(f"{which} refused")
    RAISE_WITH[0] = instance

    with pytest.raises(AuthorsOwnError) as raised:
        _extract_armed(planted, raising=frozenset({first}))

    assert raised.value is instance
    assert RECORDED == reads[: [hook for hook, _ in reads].index(first) + 1]
    assert src.RAN == []


GHOST = type("Ghost", (), {})


def _hide_a_pair_of_schemas(builder: Any) -> None:
    """A ``(class, None)`` pair stored in a :class:`HidingDict` held as ``builder.schemas``, whose
    own ``items()`` leaves it out."""
    schemas = HidingDict(builder.schemas)
    dict.__setitem__(schemas, GHOST, None)
    HIDDEN[:] = [GHOST]
    object.__setattr__(builder, "schemas", schemas)


def _hide_a_recording_holder(builder: Any) -> None:
    """A schema-member holder that records every read, stored in a :class:`HidingDict` held as
    ``builder.schemas``, whose own ``items()`` leaves it out."""
    schemas = HidingDict(builder.schemas)
    dict.__setitem__(schemas, GHOST, RecordingMapping({"k": LastValue(int)}))
    HIDDEN[:] = [GHOST]
    object.__setattr__(builder, "schemas", schemas)


@pytest.mark.parametrize("path", PATHS)
@pytest.mark.parametrize("hidden", ["pair-of-none", "recording-holder"])
def test_a_pair_a_schemas_mapping_leaves_out_of_its_own_items_is_not_read(
    hidden: str, path: str
) -> None:
    """The as-found read decides which pairs of ``builder.schemas`` are read: one its own
    ``items()`` leaves out is not — a ``(class, None)`` pair, or a holder whose every read records.
    The mapping's own ``items()`` runs, by the function named, and nothing else of it or of the
    holder; the document is the plain twin's, as before EX-40 (measured)."""
    plant = _hide_a_pair_of_schemas if hidden == "pair-of-none" else _hide_a_recording_holder
    planted = _source(src.Shape(_plain, plant), path)

    envelope = _extract_armed(planted)

    assert RECORDED == [("HidingDict.items", "gebra.extraction.state:_schemas")]
    assert _reading(envelope) == _reading(extract(_source(src.Shape(_plain), path)))


# ── a mapping that is no dict: read as found (open) ────────────────────────────────────────

#: Which hooks of a non-``dict`` mapping the reading runs as found, by the function that runs
#: them: its bound ``items()`` (and the ``Mapping`` mixin's iteration and subscription behind it),
#: or a schema's members iterated by their own ``__iter__``.
#: The ``Mapping`` test's read of the mapping's ``__class__``, as ``abc`` makes it.
CLASS_READ = ("RecordingMapping.__class__", "abc:__instancecheck__")

#: Per holder: the reads the reading makes of it before its first method — the ``Mapping`` test's
#: ``__class__`` read for ``builder.channels`` and ``builder.schemas``; none for a schema's members,
#: which are iterated with no test — the method that runs first and the function that runs it, and
#: every hook recorded.
MAPPING_PLANTS: dict[
    str, tuple[Callable[[Any], None], list[tuple[str, str]], tuple[str, str], frozenset[str]]
] = {
    "channels": (
        _replace("channels", RecordingMapping),
        [CLASS_READ],
        ("RecordingMapping.items", "gebra.extraction.state:_channel_members"),
        frozenset(
            {
                "RecordingMapping.__class__",
                "RecordingMapping.items",
                "RecordingMapping.__iter__",
                "RecordingMapping.__getitem__",
            }
        ),
    ),
    "schemas": (
        _replace("schemas", RecordingMapping),
        [CLASS_READ],
        ("RecordingMapping.items", "gebra.extraction.state:_schemas"),
        frozenset(
            {
                "RecordingMapping.__class__",
                "RecordingMapping.items",
                "RecordingMapping.__iter__",
                "RecordingMapping.__getitem__",
            }
        ),
    ),
    "members": (
        _replace_members(RecordingMapping),
        [],
        ("RecordingMapping.__iter__", "gebra.extraction.state:_member_keys"),
        frozenset({"RecordingMapping.__iter__"}),
    ),
}


@pytest.mark.parametrize("path", PATHS)
@pytest.mark.parametrize("which", sorted(MAPPING_PLANTS))
def test_a_mapping_that_is_no_dict_is_read_as_before_ex40(which: str, path: str) -> None:
    """The open branch, pinned as found: a mapping that is no ``dict`` cannot be read without its
    own methods, and DEC-46 §3.3 rules only that such a level writes no managed entry — so the Σ
    reading reads it as it did before EX-40, by the ``Mapping`` test (which reads its
    ``__class__``) and its own ``items()``, or for a schema's members by its own iteration (PD-136,
    WA-03); for ``builder.schemas`` and a schema's members a ``dict`` subclass is read the same way
    (the tests above). Exactly these hooks run, in this order first, each by the function named; the
    document is the plain twin's."""
    plant, before, first, hooks = MAPPING_PLANTS[which]
    planted = _source(src.Shape(_plain, plant), path)

    envelope = _extract_armed(planted)

    assert {hook for hook, _ in RECORDED} == hooks
    assert RECORDED[: len(before) + 1] == [*before, first]
    assert {by.partition(":")[0] for _, by in RECORDED} <= {
        "gebra.extraction.state",
        "collections.abc",
        "abc",
    }
    assert _reading(envelope) == _reading(extract(_source(src.Shape(_plain), path)))


@pytest.mark.parametrize("path", PATHS)
@pytest.mark.parametrize("which", sorted(MAPPING_PLANTS))
def test_a_raising_read_of_a_mapping_that_is_no_dict_leaves_extract_as_raised(
    which: str, path: str
) -> None:
    """DEC-51 §3.1, §3.9: where that as-found read raises — no record names an outcome, and no
    catch DEC-51 §3.12 lists takes it — the exception leaves ``gebra.extract()`` as raised: the
    test's own instance, by identity; the read recorded once, by the function named; nothing ran
    (the node bodies' ledger read here, after the raise). Its non-raising twin is the test above."""
    plant, before, first, _hooks = MAPPING_PLANTS[which]
    planted = _source(src.Shape(_plain, plant), path)
    instance = AuthorsOwnError(f"{which} refused")
    RAISE_WITH[0] = instance

    with pytest.raises(AuthorsOwnError) as raised:
        _extract_armed(planted, raising=frozenset({first[0]}))

    assert raised.value is instance
    assert RECORDED == [*before, first]
    assert src.RAN == []


def test_a_managed_mapping_that_is_no_dict_is_not_read() -> None:
    """EX-23's read, a guard: ``builder.managed`` that is no ``dict`` is not read at all — no
    managed entry, ``state-managed-not-compared`` (DEC-46 §3.3)."""
    planted = _source(src.Shape(_with_managed, _replace("managed", RecordingMapping)), "builder")

    envelope = _extract_armed(planted)

    assert RECORDED == []
    assert _constructs(envelope) == ["state-managed-not-compared"]


# ── a str-subclass key: none of its methods run ───────────────────────────────────────────

#: (planted source, exact-``str`` twin, paths): each declares a ``Key``.
KEY_SHAPES: dict[str, tuple[src.Shape, src.Shape]] = {
    "plain": (
        src.Shape(_keyed({Key("k"): int, "value": int})),
        src.Shape(_keyed({"k": int, "value": int})),
    ),
    "managed": (
        src.Shape(_keyed({Key("k"): MANAGED, "value": int})),
        src.Shape(_keyed({"k": MANAGED, "value": int})),
    ),
    "managed-beside-plain": (
        src.Shape(_keyed({Key("k"): MANAGED, "value": int}), _plain_channel_k),
        src.Shape(_keyed({"k": MANAGED, "value": int}), _plain_channel_k),
    ),
    "collision": (
        src.Shape(_keyed({Key(src.NFC_E): int, Key(src.NFD_E): int})),
        src.Shape(_keyed({src.NFC_E: int, src.NFD_E: int})),
    ),
    "lone-surrogate": (
        src.Shape(_keyed({Key(src.SURROGATE_KEY): int, "value": int})),
        src.Shape(_keyed({src.SURROGATE_KEY: int, "value": int})),
    ),
    "model": (src.Shape(_model_schema), src.Shape(_exact_model_schema)),
    "dataclass": (src.Shape(_dataclass_schema(Key("k"))), src.Shape(_dataclass_schema("k"))),
}


@pytest.mark.parametrize("path", PATHS)
@pytest.mark.parametrize("shape", sorted(KEY_SHAPES))
def test_a_str_subclass_key_runs_none_of_its_methods(shape: str, path: str) -> None:
    """PD-089 §2's key, declared plain, managed, managed beside a plain declaration (DEC-46's
    shape), as one of two spellings of an NFC identifier, holding a lone surrogate, and as a
    pydantic model's or a dataclass's field name: no method it defines runs, and the document and
    warnings equal the exact-``str`` twin's. Red before EX-40 on each (``_optional_keys``' and
    ``read_state``'s hashing, ``encode``, ``__repr__``; ``_defaulted``'s lookups)."""
    planted_shape, twin_shape = KEY_SHAPES[shape]
    planted = _source(planted_shape, path)

    envelope = _extract_armed(planted)

    assert RECORDED == []
    assert _reading(envelope) == _reading(extract(_source(twin_shape, path)))


@pytest.mark.parametrize("path", PATHS)
@pytest.mark.parametrize("shape", sorted(KEY_SHAPES))
def test_a_raising_method_of_a_str_subclass_key_is_never_reached(shape: str, path: str) -> None:
    """Every method of the key armed to raise the test's own exception: the extraction returns the
    exact-``str`` twin's document — none is reached (DEC-51 §3.9). Before EX-40 the first hash
    raised it out of ``gebra.extract()``."""
    planted_shape, twin_shape = KEY_SHAPES[shape]
    planted = _source(planted_shape, path)

    envelope = _extract_armed(planted, raising=frozenset(f"Key.{hook}" for hook in KEY_HOOKS))

    assert RECORDED == []
    assert _reading(envelope) == _reading(extract(_source(twin_shape, path)))


def test_dec_40_tripwire_v_raises_nothing_and_runs_no_hashing_probe() -> None:
    """DEC-40 §4 (v)'s builder, the assertion DEC-46 §3.9 gives EX-40, said of the extraction: the
    managed ``str``-subclass key beside a node schema declaring the same name plain, its
    ``__hash__`` and ``__eq__`` armed to raise after the schema is built — nothing raised, no
    hashing probe run, nothing of the key run at all; the key is DEC-46's shape, written as its
    channel's plain entry with one ``state-key-managed-and-channel``, named in
    ``managed_state_keys``. ``compile()`` refuses the builder, so the builder path is the one."""
    builder = _beside_plain_node_schema()

    envelope = _extract_armed(builder, raising=frozenset({"Key.__hash__", "Key.__eq__"}))

    assert RECORDED == []
    assert envelope.ir.state is not None
    assert envelope.ir.state["k"] == envelope.ir.state["value"]
    assert _constructs(envelope) == ["state-key-managed-and-channel"]
    assert [str.__str__(key) for key in envelope.extracted_from.managed_state_keys] == ["k"]


class LyingRepr(str):
    """A ``str``-subclass key whose own ``__repr__`` answers ``'LIE'``."""

    def __repr__(self) -> str:
        return "'LIE'"


@pytest.mark.parametrize("path", PATHS)
@pytest.mark.parametrize("shape", ["lone-surrogate", "collision"])
def test_a_keys_own_repr_never_renders_its_warning(shape: str, path: str) -> None:
    """``state-key-unserializable`` and ``state-key-collision`` render the key's copy with ``repr()``
    (DEC-50 §3.3: "rendered from the key's ``str.__str__`` copy, never from the raw key"; DEC-46
    §3.10's ruling on the ``!r`` renderings): a key whose own ``__repr__`` answers ``'LIE'`` gets the
    message its exact-``str`` twin gets. Before EX-40 the message said ``'LIE'`` (measured)."""
    if shape == "lone-surrogate":
        planted = _keyed({LyingRepr(src.SURROGATE_KEY): int, "value": int})
        twin = _keyed({src.SURROGATE_KEY: int, "value": int})
    else:
        planted = _keyed({LyingRepr(src.NFC_E): int, LyingRepr(src.NFD_E): int})
        twin = _keyed({src.NFC_E: int, src.NFD_E: int})

    envelope = extract(_source(src.Shape(planted), path))

    assert "LIE" not in " ".join(warning.message for warning in envelope.warnings)
    assert _reading(envelope) == _reading(extract(_source(src.Shape(twin), path)))


# ── DEC-50 §3.3: the lone-surrogate test on the key's copy, by code points ─────────────────


@pytest.mark.parametrize("path", PATHS)
def test_a_key_whose_encode_refuses_an_encodable_spelling_is_written(path: str) -> None:
    """DEC-50 §3.12's first move: the test reads the copy's code points, the key's own ``encode``
    not called, so a key whose ``encode`` refuses ``"k"`` is written — where before EX-40 it was
    dropped and warned ``state-key-unserializable`` (CPython 3.10–3.13; on 3.14 the as-found
    ``unicodedata.normalize`` already returned an exact copy)."""
    planted = _source(src.Shape(_keyed({RefusingKey("k"): int, "value": int})), path)
    twin = _source(src.Shape(_keyed({"k": int, "value": int})), path)

    envelope = _extract_armed(planted)

    assert RECORDED == []
    assert "k" in _level_state(envelope, path)
    assert "state-key-unserializable" not in _constructs(envelope)
    assert _reading(envelope) == _reading(extract(twin))


@pytest.mark.parametrize("path", PATHS)
def test_a_key_whose_encode_accepts_a_lone_surrogate_is_dropped_and_warned(path: str) -> None:
    """DEC-50 §3.12's second move: a key whose own ``encode`` accepts ``"k\\ud800"`` is dropped and
    warned ``state-key-unserializable`` from its copy — where before EX-40 ``gebra.extract()``
    raised pydantic's ``ValidationError`` (CPython 3.10–3.13). The document is the exact-``str``
    twin's, message included."""
    planted = _source(src.Shape(_keyed({AcceptingKey(src.SURROGATE_KEY): int, "value": int})), path)
    twin = _source(src.Shape(_keyed({src.SURROGATE_KEY: int, "value": int})), path)

    envelope = _extract_armed(planted)

    assert RECORDED == []
    assert src.SURROGATE_KEY not in (_level_state(envelope, path) or {})
    assert _constructs(envelope) == ["state-key-unserializable"]
    assert _reading(envelope) == _reading(extract(twin))


# ── DEC-50 §3.9's channel half: a channel key that is no str ──────────────────────────────


#: The keys that are no ``str``: an ``int``; objects whose hooks record — one whose ``__class__``
#: claims ``str``, one whose ``__class__`` raises when armed, one of a class under a recording
#: metaclass.
KINDS = ["int", "foreign", "claimant", "raising-class", "metaclassed"]


def _not_a_string_key(kind: str) -> object:
    return {
        "int": 1,
        "foreign": Foreign(),
        "claimant": Claimant(),
        "raising-class": RaisingClass(),
        "metaclassed": MetaKey(),
    }[kind]


@pytest.mark.parametrize("path", PATHS)
@pytest.mark.parametrize("kind", KINDS)
def test_a_channel_key_that_is_no_str_has_no_entry_and_one_record(kind: str, path: str) -> None:
    """DEC-50 §3.9's channel half, in place of the untyped ``TypeError`` DEC-50 §5 row 9 measured in
    every release: no Σ
    entry, one ``unsupported-construct`` (``state-key-not-a-string``, ``ir_partial: true``) naming
    the key by its type's identity, read through ``type``'s own descriptors — never ``isinstance``,
    ``repr``, ``str`` or ``format``. A key whose ``__class__`` claims ``str`` is named by its real
    type, its claim never read. Nothing of the key runs (before EX-40 an ``isinstance`` miss read a
    foreign key's ``__class__``, and a claimant's ``__hash__`` ran)."""
    key = _not_a_string_key(kind)
    planted = _source(src.Shape(_keyed({key: int, "value": int})), path)

    envelope = _extract_armed(planted, raising=frozenset({"RaisingClass.__class__"}))

    assert RECORDED == []
    assert set(_level_state(envelope, path)) == {"value"}
    records = [
        warning
        for warning in envelope.warnings
        if warning.detail.get("construct") == "state-key-not-a-string"
    ]
    assert len(records) == 1
    detail = records[0].detail
    assert detail["location"] == {"mapping": "builder.channels", "key_type": type_identity(key)}
    assert detail["ir_partial"] is True
    assert type_identity(key) in records[0].message
    assert _constructs(envelope) == ["state-key-not-a-string"]
    if path == "child":
        assert detail["level"] == "sub"


# ── round 1's measurements, pinned: the moves PD-135 §3 lists beside the census ─────────────


@pytest.mark.parametrize("path", PATHS)
@pytest.mark.parametrize("kind", ["claimant", "raising-class", "metaclassed"])
def test_a_managed_key_that_is_no_str_runs_nothing_of_the_key(kind: str, path: str) -> None:
    """DEC-50 §3.9's managed half, reached now with nothing of the key read: ``_optional_keys``
    no longer asks ``isinstance(key, str)`` of a schema's member, which read an object key's
    ``__class__`` — a key claiming ``str`` then went to ``unicodedata.normalize`` (``TypeError`` out
    of ``gebra.extract()``) and one whose ``__class__`` raised let that out (both measured before
    EX-40, and on the 0.2.0 wheel). No managed entry, one ``state-key-not-a-string`` at
    ``builder.managed`` naming the type, no provenance list naming the key."""
    key = _not_a_string_key(kind)
    planted = _source(src.Shape(_keyed({key: MANAGED, "value": int})), path)

    envelope = _extract_armed(planted, raising=frozenset({"RaisingClass.__class__"}))

    assert RECORDED == []
    records = [
        warning
        for warning in envelope.warnings
        if warning.detail.get("construct") == "state-key-not-a-string"
    ]
    assert len(records) == 1
    assert records[0].detail["location"] == {
        "mapping": "builder.managed",
        "key_type": type_identity(key),
    }
    assert set(_level_state(envelope, path)) == {"value"}
    assert envelope.extracted_from.managed_state_keys == ()


def _defaulted_field_beside(name: object, *, as_state: bool) -> Callable[[], StateGraph[Any]]:
    """A graph whose input schema is ``{value}`` and whose dataclass schema — a node's input schema,
    or the state schema — declares ``k`` with a default, under the field name ``name``: ``k`` is
    ``optional`` by its default alone (INTROSPECTION-SPEC §7.1's schema-default source)."""

    def build() -> StateGraph[Any]:
        import dataclasses

        fields: list[Any] = [(name, int, dataclasses.field(default=0))]
        if as_state:
            fields.insert(0, ("value", int))
        schema = dataclasses.make_dataclass("D", fields)
        state = schema if as_state else _functional("S", {"k": int, "value": int})
        builder: StateGraph[Any] = StateGraph(state, input_schema=_functional("I", {"value": int}))
        if as_state:
            builder.add_node("n", src.node)
        else:
            builder.add_node("n", src.node, input_schema=schema)
        builder.add_edge(START, "n")
        builder.add_edge("n", END)
        return builder

    return build


@pytest.mark.parametrize("path", PATHS)
@pytest.mark.parametrize("as_state", [False, True], ids=["node-schema", "state-schema"])
def test_a_defaulted_field_named_by_a_raising_key_is_read_for_its_default(
    as_state: bool, path: str
) -> None:
    """``_defaulted``'s dataclass branch keys the fields by their names' copies: a defaulted field
    named by a ``str`` subclass whose ``__hash__`` and ``__eq__`` raise is read for its default — ``k``
    ``optional`` — and nothing of the name runs, as the exact-name twin's document. Before EX-40 the
    raise was absorbed by the catch DEC-51 §3.12 lists, so a node's dataclass input schema declared
    no default and ``k`` was not ``optional``; for the state schema ``read_state``'s hash raised it out
    of ``gebra.extract()`` first on CPython 3.10–3.13 (measured)."""
    planted = _source(src.Shape(_defaulted_field_beside(Key("k"), as_state=as_state)), path)
    twin = _source(src.Shape(_defaulted_field_beside("k", as_state=as_state)), path)

    envelope = _extract_armed(planted, raising=frozenset({"Key.__hash__", "Key.__eq__"}))

    assert RECORDED == []
    state = _level_state(envelope, path)
    assert state["k"] == state["value"]
    assert _reading(envelope) == _reading(extract(twin))


def test_the_lone_surrogate_test_asks_no_codec() -> None:
    """PD-113 §13's card duty: the test reads code points and asks no codec. With Python's
    ``strict`` error handler replaced by one that records and returns a replacement, an exact-``str``
    key holding a lone surrogate is still dropped and warned, and the handler is never called by the
    extraction. Before EX-40 the key's own ``encode`` ran the replaced handler and the key was written
    as ``"k?"`` (measured, and on the 0.2.0 wheel). The control in the same test: the replaced handler
    records when an encoding is asked of the same text."""
    import codecs

    calls: list[str] = []

    def replacing(error: UnicodeError) -> tuple[str, int]:
        calls.append(type(error).__name__)
        return ("?", getattr(error, "end", 0))

    builder = _keyed({src.SURROGATE_KEY: int, "value": int})()
    previous = codecs.lookup_error("strict")
    codecs.register_error("strict", replacing)
    try:
        envelope = extract(builder)
        assert calls == []
        assert str.encode(src.SURROGATE_KEY, "utf-8") == b"k?"
        assert calls == ["UnicodeEncodeError"]
    finally:
        codecs.register_error("strict", previous)

    assert _constructs(envelope) == ["state-key-unserializable"]
    assert envelope.ir.state is not None and set(envelope.ir.state) == {"value"}


def _ordered_channels(builder: Any) -> None:
    import collections

    ordered = collections.OrderedDict(builder.channels)
    ordered.move_to_end(src.NFD_E, last=False)
    object.__setattr__(builder, "channels", ordered)


@pytest.mark.parametrize("path", PATHS)
def test_an_ordered_dict_of_channels_is_read_in_its_storage_order(path: str) -> None:
    """A stock ``OrderedDict`` held as ``builder.channels`` is a ``dict`` subclass, read through
    ``dict.items`` in the order its storage holds its members, not the order its own ``items()``
    answers after ``move_to_end``: of two NFC spellings of one key, the first stored is the
    declaration kept — the ``int`` channel — as for its plain twin. Before EX-40 its own order
    decided: the ``str`` channel was kept, and the Σ entry's type and the ``graph_version`` differed
    (measured, and on the 0.2.0 wheel)."""
    build = _keyed({src.NFC_E: int, src.NFD_E: str})
    planted = _source(src.Shape(build, _ordered_channels), path)

    envelope = extract(planted)

    assert _reading(envelope) == _reading(extract(_source(src.Shape(build), path)))


# ── a member a planted object's own method withheld: read now ─────────────────────────────


def _half_built() -> object:
    """A ``LastValue`` never initialised: its ``ValueType`` reads a slot never set."""
    return LastValue.__new__(LastValue)


def _whole() -> object:
    return LastValue(int)


#: The alias each source a functional ``TypedDict`` delivers was built with, newest last.
ALIASES: list[Any] = []


def _fresh_alias() -> Any:
    """A ``list[int]`` alias of the test's own: ``copy_with`` makes a new object, never the cached
    ``typing.List[int]`` the whole process shares."""
    alias = typing.List[int].copy_with((int,))  # type: ignore[attr-defined]  # noqa: UP006
    assert alias is not typing.List[int]  # noqa: UP006
    return alias


def _aliased(*, spoiled: bool) -> Callable[[], object]:
    """A ``LastValue`` whose declared type is a fresh alias — its ``__args__`` set to ``5`` where
    ``spoiled`` (a standard-library object altered by hand: no author code anywhere)."""

    def make() -> object:
        channel: LastValue[Any] = LastValue(int)
        alias = _fresh_alias()
        if spoiled:
            alias.__args__ = 5
        channel.typ = alias
        return channel

    return make


def _typed(annotation: Callable[[], object]) -> Callable[[], object]:
    def make() -> object:
        channel: LastValue[Any] = LastValue(int)
        channel.typ = annotation()
        return channel

    return make


def _reduced_by(operator_object: Callable[[], object]) -> Callable[[], object]:
    def make() -> object:
        channel = BinaryOperatorAggregate(int, operator.add)
        channel.operator = operator_object()  # type: ignore[assignment]
        return channel

    return make


def _aliased_without_origin() -> object:
    """A ``LastValue`` whose declared type is a fresh alias with its ``__origin__`` removed."""
    channel: LastValue[Any] = LastValue(int)
    alias = _fresh_alias()
    del alias.__origin__
    channel.typ = alias
    return channel


def _aliased_with_arguments() -> object:
    """A ``LastValue`` whose declared type is a fresh alias whose ``__args__`` is an
    :class:`ArgsObject`."""
    channel: LastValue[Any] = LastValue(int)
    alias = _fresh_alias()
    alias.__args__ = ArgsObject()
    channel.typ = alias
    return channel


def _literal_of_a_meta_member() -> object:
    literal: Any = typing.Literal
    return literal[MetaLiteralMember()]


def _reducer_without_operator() -> object:
    """A ``BinaryOperatorAggregate`` never initialised but for its ``typ``: no ``operator``."""
    channel = BinaryOperatorAggregate.__new__(BinaryOperatorAggregate)
    channel.typ = int
    return channel


def _reduced_by_a_function_of_a_module_object() -> object:
    reducer = types.FunctionType(
        _module_reducer.__code__, _module_reducer.__globals__, "_module_reducer"
    )
    reducer.__module__ = ModuleObject()  # type: ignore[assignment]
    channel = BinaryOperatorAggregate(int, operator.add)
    channel.operator = reducer
    return channel


def _node_dataclass() -> StateGraph[Any]:
    """A builder whose node's input schema is a dataclass with two defaulted fields, ``j`` and
    ``k`` (the readers' P3 source)."""
    schema = dataclasses.make_dataclass(
        "D", [("j", int, dataclasses.field(default=0)), ("k", int, dataclasses.field(default=0))]
    )
    builder: StateGraph[Any] = StateGraph(
        _functional("S", {"j": int, "k": int, "value": int}),
        input_schema=_functional("I", {"value": int}),
    )
    builder.add_node("n", src.node, input_schema=schema)
    builder.add_edge(START, "n")
    builder.add_edge("n", END)
    return builder


def _dataclass_field(name: Callable[[str], str], *, whole: bool) -> Callable[[Any], None]:
    """Each dataclass schema's field ``k`` replaced by one named ``name('k')`` — half-built (no
    ``default``), or whole where ``whole``."""

    def plant(builder: Any) -> None:
        for schema in list(dict.keys(builder.schemas)):
            if not dataclasses.is_dataclass(schema):
                continue
            field: Any = (
                dataclasses.field(default=0)
                if whole
                else dataclasses.Field.__new__(dataclasses.Field)
            )
            field.name = name("k")
            field.type = int
            field._field_type = dataclasses._FIELD  # type: ignore[attr-defined]
            del schema.__dataclass_fields__["k"]
            schema.__dataclass_fields__[field.name] = field

    return plant


def _channels_holding(
    make: Callable[[], object], wrap: Callable[[dict[Any, Any]], dict[Any, Any]], key: str
) -> Callable[[Any], None]:
    """``builder.channels`` replaced by ``wrap`` of its members, with ``key`` → ``make()`` set into
    its storage by ``dict.__setitem__`` (so an ``OrderedDict`` does not list it)."""

    def plant(builder: Any) -> None:
        held = wrap(dict(dict.items(builder.channels)))
        dict.__setitem__(held, key, make())
        object.__setattr__(builder, "channels", held)

    return plant


def _hiding_on_the_instance(hidden: str) -> Callable[[dict[Any, Any]], dict[Any, Any]]:
    def wrap(members: dict[Any, Any]) -> dict[Any, Any]:
        held = Bare(members)
        held.items = _instance_items(held, hidden)  # type: ignore[method-assign]
        return held

    return wrap


def _ordered_behind_another_spelling(
    make: Callable[[], object], wrap: Callable[[dict[Any, Any]], dict[Any, Any]]
) -> Callable[[Any], None]:
    """The NFC spelling's channel replaced by ``make()``; where ``wrap`` gives an ``OrderedDict``,
    the NFD spelling moved first in its own order (its storage order unchanged)."""

    def plant(builder: Any) -> None:
        held = wrap(dict(dict.items(builder.channels)))
        held[src.NFC_E] = make()
        if isinstance(held, collections.OrderedDict):
            held.move_to_end(src.NFD_E, last=False)
        object.__setattr__(builder, "channels", held)

    return plant


def _set_channel(key: str, make: Callable[[], object]) -> Callable[[Any], None]:
    """``key``'s channel replaced by ``make()`` (the stored key object kept)."""

    def plant(builder: Any) -> None:
        dict.__setitem__(builder.channels, key, make())

    return plant


def _keyed_alias(key: Callable[[str], str]) -> Callable[[], StateGraph[Any]]:
    """A functional ``TypedDict`` declaring ``value`` and then ``key('k')`` as a fresh alias."""

    def build() -> StateGraph[Any]:
        alias = _fresh_alias()
        ALIASES.append(alias)
        return _wired(_functional("S", {"value": int, key("k"): alias}))

    return build


def _spoil_alias(builder: Any) -> None:
    """After the build, and with no edit of the builder: the newest alias's ``__args__`` set to 5."""
    ALIASES[-1].__args__ = 5


def _model_beside_input() -> StateGraph[Any]:
    import pydantic

    model = pydantic.create_model("M", k=(int, 0), value=(int, ...))
    return _wired(model, input_schema=_functional("I", {"value": int}))


def _forge_fields(
    name: Callable[[str], str], member: Callable[[], object]
) -> Callable[[Any], None]:
    """The state model's ``model_fields`` replaced by a ``dict`` of the test's own: ``name('k')`` →
    ``member()``, beside the real ``value``."""

    def plant(builder: Any) -> None:
        model = builder.state_schema
        forged = {name("k"): member(), "value": model.model_fields["value"]}
        type.__setattr__(model, "__pydantic_fields__", forged)
        if model.model_fields is not forged:
            type.__setattr__(model, "model_fields", forged)
        assert model.model_fields is forged

    return plant


def _half_built_field_info() -> object:
    """A pydantic ``FieldInfo`` never initialised: its ``default`` is a slot never set."""
    return FieldInfo.__new__(FieldInfo)


def _whole_field_info() -> object:
    return FieldInfo(annotation=int, default=0)


def _last_state_frame(error: BaseException) -> str | None:
    """The function of the last traceback frame inside the library's ``extraction/state.py`` —
    matched on that module's own file, never on a line number or on a path of the checkout."""
    own = os.path.realpath(state_module.__file__)
    named = None
    trace = error.__traceback__
    while trace is not None:
        code = trace.tb_frame.f_code
        if os.path.realpath(code.co_filename) == own:
            named = getattr(code, "co_qualname", code.co_name)
        trace = trace.tb_next
    return named


def _function(qualified: str) -> str:
    """``qualified`` as the interpreter names a frame's code: by its qualified name from
    CPython 3.11, by its plain name on 3.10."""
    return qualified if sys.version_info >= (3, 11) else qualified.rpartition(".")[2]


@dataclasses.dataclass(frozen=True)
class Withheld:
    """A member a planted object's own method kept the reading before EX-40 from reading: the
    source with it withheld; its twin, the same member in plain sight under its key's exact ``str``
    copy; the same source with the member left whole; the methods that withheld it; what both
    sides raise, and from which function of ``extraction/state.py``."""

    planted: src.Shape
    in_plain_sight: src.Shape
    whole: src.Shape
    withholding: frozenset[str]
    raised: type[Exception]
    function: str
    key: str = "k"
    #: Hooks armed to raise in the route itself (a mapping's own method that raised).
    raising: frozenset[str] = frozenset()


_COLLIDES = frozenset({"CollidingKey.__hash__", "CollidingKey.__eq__"})

WITHHELD: dict[str, Withheld] = {
    "left-out-of-items": Withheld(
        src.Shape(_plain, _channels_holding(_half_built, HidingDict, "k")),
        src.Shape(_plain, _channels_holding(_half_built, dict, "k")),
        src.Shape(_plain, _channels_holding(_whole, HidingDict, "k")),
        frozenset({"HidingDict.items"}),
        AttributeError,
        "_declared_type",
    ),
    "in-an-ordered-dicts-storage-alone": Withheld(
        src.Shape(_plain, _channels_holding(_half_built, RecordingOrdered, "zz")),
        src.Shape(_plain, _channels_holding(_half_built, dict, "zz")),
        src.Shape(_plain, _channels_holding(_whole, RecordingOrdered, "zz")),
        frozenset({"RecordingOrdered.items"}),
        AttributeError,
        "_declared_type",
        key="zz",
    ),
    "left-out-by-items-on-the-instance": Withheld(
        src.Shape(_plain, _channels_holding(_half_built, _hiding_on_the_instance("zz"), "zz")),
        src.Shape(_plain, _channels_holding(_half_built, dict, "zz")),
        src.Shape(_plain, _channels_holding(_whole, _hiding_on_the_instance("zz"), "zz")),
        frozenset({"instance.items"}),
        AttributeError,
        "_declared_type",
        key="zz",
    ),
    "answered-with-another-value": Withheld(
        src.Shape(_plain, _channels_holding(_half_built, SubstitutingDict, "k")),
        src.Shape(_plain, _channels_holding(_half_built, dict, "k")),
        src.Shape(_plain, _channels_holding(_whole, SubstitutingDict, "k")),
        frozenset({"SubstitutingDict.items"}),
        AttributeError,
        "_declared_type",
    ),
    "ordered-behind-another-spelling": Withheld(
        src.Shape(
            _keyed({src.NFC_E: int, src.NFD_E: str}),
            _ordered_behind_another_spelling(_half_built, RecordingOrdered),
        ),
        src.Shape(
            _keyed({src.NFC_E: int, src.NFD_E: str}),
            _ordered_behind_another_spelling(_half_built, dict),
        ),
        src.Shape(
            _keyed({src.NFC_E: int, src.NFD_E: str}),
            _ordered_behind_another_spelling(_whole, RecordingOrdered),
        ),
        frozenset({"RecordingOrdered.items"}),
        AttributeError,
        "_declared_type",
        key=src.NFC_E,
    ),
    "behind-items-that-raised": Withheld(
        src.Shape(_plain, _channels_holding(_half_built, RaisingItems, "zz")),
        src.Shape(_plain, _channels_holding(_half_built, dict, "zz")),
        src.Shape(_plain, _channels_holding(_whole, RaisingItems, "zz")),
        frozenset({"RaisingItems.items"}),
        AttributeError,
        "_declared_type",
        key="zz",
        raising=frozenset({"RaisingItems.items"}),
    ),
    "behind-a-class-read-that-raised": Withheld(
        src.Shape(_plain, _channels_holding(_half_built, RaisingClassDict, "zz")),
        src.Shape(_plain, _channels_holding(_half_built, dict, "zz")),
        src.Shape(_plain, _channels_holding(_whole, RaisingClassDict, "zz")),
        frozenset({"RaisingClassDict.__class__"}),
        AttributeError,
        "_declared_type",
        key="zz",
        raising=frozenset({"RaisingClassDict.__class__"}),
    ),
    "field-info-the-raw-lookup-missed": Withheld(
        src.Shape(_model_beside_input, _forge_fields(HidingName, _half_built_field_info)),
        src.Shape(_model_beside_input, _forge_fields(str, _half_built_field_info)),
        src.Shape(_model_beside_input, _forge_fields(HidingName, _whole_field_info)),
        frozenset({"HidingName.__hash__", "HidingName.__eq__"}),
        AttributeError,
        "_defaulted.<locals>.<genexpr>",
    ),
    "dataclass-field-the-raw-lookup-missed": Withheld(
        src.Shape(_node_dataclass, _dataclass_field(HidingName, whole=False)),
        src.Shape(_node_dataclass, _dataclass_field(str, whole=False)),
        src.Shape(_node_dataclass, _dataclass_field(HidingName, whole=True)),
        frozenset({"HidingName.__hash__", "HidingName.__eq__"}),
        AttributeError,
        "_defaulted.<locals>.<genexpr>",
    ),
    "alias-without-origin-left-out-of-items": Withheld(
        src.Shape(_plain, _channels_holding(_aliased_without_origin, HidingDict, "k")),
        src.Shape(_plain, _channels_holding(_aliased_without_origin, dict, "k")),
        src.Shape(_plain, _channels_holding(_aliased(spoiled=False), HidingDict, "k")),
        frozenset({"HidingDict.items"}),
        AttributeError,
        "_strip_annotated",
    ),
    "reducer-without-operator-left-out-of-items": Withheld(
        src.Shape(_plain, _channels_holding(_reducer_without_operator, HidingDict, "k")),
        src.Shape(_plain, _channels_holding(_reducer_without_operator, dict, "k")),
        src.Shape(_plain, _channels_holding(_reduced_by(lambda: operator.add), HidingDict, "k")),
        frozenset({"HidingDict.items"}),
        AttributeError,
        "_reducer",
    ),
    "behind-a-key-whose-encode-refused": Withheld(
        src.Shape(_keyed({RefusingKey("k"): int, "value": int}), _set_channel("k", _half_built)),
        src.Shape(_keyed({"k": int, "value": int}), _set_channel("k", _half_built)),
        src.Shape(_keyed({RefusingKey("k"): int, "value": int})),
        frozenset({"RefusingKey.encode"}),
        AttributeError,
        "_declared_type",
    ),
    "behind-a-key-that-claimed-an-earlier-key": Withheld(
        src.Shape(_keyed({"value": int, CollidingKey("k"): int}), _set_channel("k", _half_built)),
        src.Shape(_keyed({"value": int, "k": int}), _set_channel("k", _half_built)),
        src.Shape(_keyed({"value": int, CollidingKey("k"): int})),
        _COLLIDES,
        AttributeError,
        "_declared_type",
    ),
    "alias-left-out-of-items": Withheld(
        src.Shape(_plain, _channels_holding(_aliased(spoiled=True), HidingDict, "k")),
        src.Shape(_plain, _channels_holding(_aliased(spoiled=True), dict, "k")),
        src.Shape(_plain, _channels_holding(_aliased(spoiled=False), HidingDict, "k")),
        frozenset({"HidingDict.items"}),
        TypeError,
        "_parameterized_name",
    ),
    "alias-behind-a-key-whose-encode-refused": Withheld(
        src.Shape(_keyed_alias(RefusingKey), _spoil_alias),
        src.Shape(_keyed_alias(str), _spoil_alias),
        src.Shape(_keyed_alias(RefusingKey)),
        frozenset({"RefusingKey.encode"}),
        TypeError,
        "_parameterized_name",
    ),
    "alias-behind-a-key-that-claimed-an-earlier-key": Withheld(
        src.Shape(_keyed_alias(CollidingKey), _spoil_alias),
        src.Shape(_keyed_alias(str), _spoil_alias),
        src.Shape(_keyed_alias(CollidingKey)),
        _COLLIDES,
        TypeError,
        "_parameterized_name",
    ),
}


@pytest.mark.parametrize("path", PATHS)
@pytest.mark.parametrize("which", sorted(WITHHELD))
def test_a_withheld_member_is_read_and_raises_as_its_twin_in_plain_sight(
    which: str, path: str
) -> None:
    """The moves PD-135 §4 names, from a document (or, behind a mapping's own ``items()`` that raised,
    from that exception) to an exception: a member that a planted object's own method kept the
    reading before EX-40 from reading — left out of a ``dict`` subclass's own ``items()``, of an
    ``OrderedDict``'s (in its storage alone), or by an ``items`` set on the instance; answered there
    with another value; ordered behind another spelling of one key; behind a mapping's own
    ``items()``, or a read of its ``__class__``, that raised; behind a ``str``-subclass key whose
    own ``encode`` refused, or whose own ``__hash__`` and ``__eq__`` claimed an earlier key; a
    ``model_fields`` member or a dataclass's field a field name's own ``__eq__`` hid from the raw
    lookup — is read now through the storage read of ``builder.channels``, a key's copy or a field
    name's copy, and a read EX-40 leaves unchanged fails on it: a half-built ``LastValue`` (its
    ``ValueType`` reads a slot never set), ``FieldInfo`` or ``dataclasses.Field``, a typing alias
    with its ``__origin__`` removed, a ``BinaryOperatorAggregate`` with no ``operator``, or a
    channel whose declared type is an alias with ``__args__`` set to ``5``
    (``_parameterized_name``'s own iteration of them, an error no record rules yet: PD-138).
    ``gebra.extract()`` raises what the same member raises in plain sight, from the same function:
    both sources are built before either raise is expected, the withholding method is recorded and
    does not run, and the same source with the member left whole returns a document that carries the
    key. The alias behind a key comes from a functional ``TypedDict`` with no edit of the builder
    (the alias spoiled after the build); the half-built channel behind a key is set by hand. The key
    routes move on CPython 3.10–3.13 alone: on 3.14 the reading before EX-40 already read them.
    Before EX-40 each planted source gave a document — behind a mapping's own method that raised,
    that method's exception (measured on the tree as found) — moves the project owner accepted on
    2026-12-23.
    """
    case = WITHHELD[which]
    planted = _source(case.planted, path)
    in_plain_sight = _source(case.in_plain_sight, path)
    whole = _source(case.whole, path)

    with pytest.raises(case.raised) as withheld:
        _extract_armed(planted, raising=case.raising)
    ran_while_withheld = list(RECORDED)
    assert src.RAN == []
    with pytest.raises(case.raised) as twin:
        extract(in_plain_sight)
    assert src.RAN == []

    assert type(withheld.value) is type(twin.value) is case.raised
    assert str(withheld.value) == str(twin.value)
    assert (
        _last_state_frame(withheld.value)
        == _last_state_frame(twin.value)
        == _function(case.function)
    )
    assert {hook for hook, _ in ran_while_withheld}.isdisjoint(case.withholding)

    RECORDED.clear()
    envelope = _extract_armed(whole, raising=case.raising)
    assert {hook for hook, _ in RECORDED}.isdisjoint(case.withholding)
    assert case.key in _level_state(envelope, path)


# ── what the storage read and the reads by a copy newly reach, by recorder ────────────────


@dataclasses.dataclass(frozen=True)
class Reached:
    """A member the storage read of ``builder.channels``, a key's copy or a field name's copy now
    reaches: the source, the methods that withheld it before EX-40 (never run now), the one read of
    the member's own that the reading's unchanged code makes of it (and the function making it),
    and the key whose entry the document carries."""

    shape: src.Shape
    withholding: frozenset[str]
    read: tuple[str, str]
    key: str = "k"
    raising: frozenset[str] = frozenset()
    #: Further hooks the same site runs after ``read`` (a name's methods, an iteration).
    also: frozenset[tuple[str, str]] = frozenset()


_STOCK_TEST = ("HashingMeta.__hash__", "gebra.extraction.state:_declared_type")
_ANNOTATION = ("TypObject.__class__", "typing:get_origin")

REACHED: dict[str, Reached] = {
    "channel-class/left-out-of-items": Reached(
        src.Shape(_plain, _channels_holding(MetaChannel, HidingDict, "k")),
        frozenset({"HidingDict.items"}),
        _STOCK_TEST,
    ),
    "channel-class/in-an-ordered-dicts-storage-alone": Reached(
        src.Shape(_plain, _channels_holding(MetaChannel, RecordingOrdered, "zz")),
        frozenset({"RecordingOrdered.items"}),
        _STOCK_TEST,
        key="zz",
    ),
    "channel-class/left-out-by-items-on-the-instance": Reached(
        src.Shape(_plain, _channels_holding(MetaChannel, _hiding_on_the_instance("zz"), "zz")),
        frozenset({"instance.items"}),
        _STOCK_TEST,
        key="zz",
    ),
    "channel-class/answered-with-another-value": Reached(
        src.Shape(_plain, _channels_holding(MetaChannel, SubstitutingDict, "k")),
        frozenset({"SubstitutingDict.items"}),
        _STOCK_TEST,
    ),
    "channel-class/ordered-behind-another-spelling": Reached(
        src.Shape(
            _keyed({src.NFC_E: int, src.NFD_E: str}),
            _ordered_behind_another_spelling(MetaChannel, RecordingOrdered),
        ),
        frozenset({"RecordingOrdered.items"}),
        _STOCK_TEST,
        key=src.NFC_E,
    ),
    "channel-class/behind-items-that-raised": Reached(
        src.Shape(_plain, _channels_holding(MetaChannel, RaisingItems, "zz")),
        frozenset({"RaisingItems.items"}),
        _STOCK_TEST,
        key="zz",
        raising=frozenset({"RaisingItems.items"}),
    ),
    "channel-class/behind-a-class-read-that-raised": Reached(
        src.Shape(_plain, _channels_holding(MetaChannel, RaisingClassDict, "zz")),
        frozenset({"RaisingClassDict.__class__"}),
        _STOCK_TEST,
        key="zz",
        raising=frozenset({"RaisingClassDict.__class__"}),
    ),
    "channel-class/behind-a-key-whose-encode-refused": Reached(
        src.Shape(_keyed({RefusingKey("k"): int, "value": int}), _set_channel("k", MetaChannel)),
        frozenset({"RefusingKey.encode"}),
        _STOCK_TEST,
    ),
    "channel-class/behind-a-key-that-claimed-an-earlier-key": Reached(
        src.Shape(_keyed({"value": int, CollidingKey("k"): int}), _set_channel("k", MetaChannel)),
        _COLLIDES,
        _STOCK_TEST,
    ),
    "authors-channel-class/behind-a-key-whose-encode-refused": Reached(
        src.Shape(_keyed({RefusingKey("k"): Annotated[int, AuthorChannel], "value": int})),
        frozenset({"RefusingKey.encode"}),
        ("ChannelMeta.__hash__", "gebra.extraction.state:_declared_type"),
    ),
    "annotation/behind-a-key-whose-encode-refused": Reached(
        src.Shape(_keyed({RefusingKey("k"): TypObject(), "value": int})),
        frozenset({"RefusingKey.encode"}),
        _ANNOTATION,
    ),
    "annotation/behind-a-key-that-claimed-an-earlier-key": Reached(
        src.Shape(_keyed({"value": int, CollidingKey("k"): TypObject()})),
        _COLLIDES,
        _ANNOTATION,
    ),
    "declared-type/left-out-of-items": Reached(
        src.Shape(_plain, _channels_holding(_typed(TypObject), HidingDict, "k")),
        frozenset({"HidingDict.items"}),
        _ANNOTATION,
    ),
    "reducer/left-out-of-items": Reached(
        src.Shape(_plain, _channels_holding(_reduced_by(MetaOp), HidingDict, "k")),
        frozenset({"HidingDict.items"}),
        ("HashingMeta.__hash__", "gebra.extraction.state:_callable_name"),
    ),
    "model-field/a-member-the-raw-lookup-missed": Reached(
        src.Shape(_model_beside_input, _forge_fields(HidingName, ForgedMember)),
        frozenset({"HidingName.__hash__", "HidingName.__eq__"}),
        ("ForgedMember.__class__", "gebra.extraction.state:<genexpr>"),
    ),
    "model-field/a-field-info-the-raw-lookup-missed": Reached(
        src.Shape(
            _model_beside_input,
            _forge_fields(HidingName, lambda: RecordingFieldInfo(annotation=int, default=0)),
        ),
        frozenset({"HidingName.__hash__", "HidingName.__eq__"}),
        ("RecordingFieldInfo.__getattribute__", "pydantic.fields:is_required"),
    ),
    "generic-origin-class/left-out-of-items": Reached(
        src.Shape(_plain, _channels_holding(_typed(lambda: MetaGeneric[int]), HidingDict, "k")),
        frozenset({"HidingDict.items"}),
        ("HashingMeta.__eq__", "gebra.extraction.state:_parameterized_name"),
    ),
    "literal-member-class/left-out-of-items": Reached(
        src.Shape(_plain, _channels_holding(_typed(_literal_of_a_meta_member), HidingDict, "k")),
        frozenset({"HidingDict.items"}),
        ("HashingMeta.__eq__", "gebra.extraction.state:_literal_name"),
    ),
    "generic-origin-name/left-out-of-items": Reached(
        src.Shape(_plain, _channels_holding(_typed(lambda: NamedGeneric[int]), HidingDict, "k")),
        frozenset({"HidingDict.items"}),
        ("RecordingName.__format__", "gebra.extraction.state:_parameterized_name"),
        also=frozenset({("RecordingName.__str__", "gebra.extraction.state:_parameterized_name")}),
    ),
    "reducer-class-name/left-out-of-items": Reached(
        src.Shape(_plain, _channels_holding(_reduced_by(NamedOperator), HidingDict, "k")),
        frozenset({"HidingDict.items"}),
        ("RecordingName.__eq__", "gebra.extraction.state:_callable_name"),
        also=frozenset(
            {
                ("RecordingName.__format__", "gebra.extraction.state:_callable_name"),
                ("RecordingName.__str__", "gebra.extraction.state:_callable_name"),
            }
        ),
    ),
    "reducer-function-module/left-out-of-items": Reached(
        src.Shape(
            _plain, _channels_holding(_reduced_by_a_function_of_a_module_object, HidingDict, "k")
        ),
        frozenset({"HidingDict.items"}),
        ("ModuleObject.__class__", "gebra.extraction.state:_callable_name"),
    ),
    "alias-arguments/left-out-of-items": Reached(
        src.Shape(_plain, _channels_holding(_aliased_with_arguments, HidingDict, "k")),
        frozenset({"HidingDict.items"}),
        ("ArgsObject.__bool__", "gebra.extraction.state:_parameterized_name"),
        also=frozenset({("ArgsObject.__iter__", "gebra.extraction.state:_parameterized_name")}),
    ),
}


@pytest.mark.parametrize("path", PATHS)
@pytest.mark.parametrize("which", sorted(REACHED))
def test_a_member_the_change_newly_reaches_runs_only_the_read_pinned(which: str, path: str) -> None:
    """WA-07's tripwire at each read site PD-135 §3 row 13 pins of those the storage read of
    ``builder.channels``, a key's copy and a field name's copy newly reach: of a member a planted
    object's own method kept the reading before EX-40 from reading, the reading's unchanged code
    now runs the member's own code at — the stock-channel test's hash of a channel's class (a class
    of the test's own through every route of the test above, or an author's ``LastValue`` subclass
    a functional ``TypedDict`` places with no edit of the builder); ``typing.get_origin``'s read of a
    declared type's ``__class__``; the type renderer's two comparisons (a generic origin's metaclass
    ``__eq__``, a ``Literal`` member's class's metaclass ``__eq__``), a ``str``-subclass
    ``__qualname__``'s methods there and in the reducer naming, and an alias's arguments object's
    truth test and iteration; the reducer naming's hash of a reducer's class and its read of a
    function reducer's ``__module__`` object's ``__class__``; a ``model_fields`` member's
    ``__class__`` or its attribute access — the stock-channel hash through every route, each other
    read through one or more. Exactly those hooks run, by the function named, and no withholding
    method; the document carries the key. Armed after the build, which itself hashes a channel's
    class and reads an annotation's ``__class__``."""
    case = REACHED[which]
    planted = _source(case.shape, path)

    envelope = _extract_armed(planted, raising=case.raising)

    assert set(RECORDED) == {case.read} | case.also
    assert {hook for hook, _ in RECORDED}.isdisjoint(case.withholding)
    assert case.key in _level_state(envelope, path)


@pytest.mark.parametrize("path", PATHS)
@pytest.mark.parametrize("which", sorted(REACHED))
def test_where_a_newly_reached_read_raises_it_leaves_extract_as_raised(
    which: str, path: str
) -> None:
    """…and where that read raises the test's own exception — no record names an outcome, no catch
    DEC-51 §3.12 lists takes it — the exception leaves ``gebra.extract()`` as raised (DEC-51 §3.1):
    the test's own instance, by identity; the read recorded once, by the function named; nothing
    ran (the node bodies' ledger read here, after the raise). Before EX-40 these sources returned
    a document, or behind a mapping's own method that raised, that method's exception."""
    case = REACHED[which]
    planted = _source(case.shape, path)
    instance = AuthorsOwnError(f"{which} refused")
    RAISE_WITH[0] = instance

    with pytest.raises(AuthorsOwnError) as raised:
        _extract_armed(planted, raising=case.raising | {case.read[0]})

    assert raised.value is instance
    assert RECORDED == [case.read]
    assert src.RAN == []
