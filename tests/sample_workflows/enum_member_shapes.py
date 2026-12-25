"""``Enum`` members whose own dictionary holds their value, or does not — the shapes of DEC-52 (WA-07).

INTROSPECTION-SPEC §7.4 (d)'s ``Enum`` row, as DEC-52 rules it (card EX-29): Coercion K reads a
member's value from the member's **own instance dictionary** — the value under an exact-``str``
``'_value_'`` key — and from nowhere else; where that read finds none, the member is the marker
naming its own class. :data:`SHAPES` holds one row for each way of coming by such a key, or by none,
that the ruling was measured over: a value kept behind a property, in a slot, by an attribute hook,
under another key, in a dictionary that is no ``dict``, or nowhere at all. Two of the ruling's shapes
stand elsewhere: the hostile plain member (``01``) is ``sentinel_digests.RecordingMember``, and the
member of a class whose name no codec can write (``Z8``) is made in ``test_enum_member_values.py``.

Each row states:

* ``make`` — makes the value: an ``Enum`` member, or an object of an ``Enum`` class the enum
  machinery did not make. Every class is made when it is called, so importing this module makes
  none. Five shapes only some interpreters can make (:data:`BY_CAPABILITY`); there ``make`` raises
  :class:`CannotBeMade`, on what the interpreter answered and not on its version.
* ``gives`` — the JSON K must give, declared here and not computed by the read under test:
  :data:`OWN` is the marker of the row's own class, which every ``make`` names ``E``.
* ``hooks`` — the author's code an ordinary read of the value runs. Each records into
  ``sentinel_digests.TRIPPED`` and raises while ``sentinel_digests.RECORDING`` is on, beside the
  read that fires it: a hook whose read fired nothing would leave "K ran none of it" unchecked.
  A shape with no hook of its own takes a recording ``__getattribute__`` (:func:`_access`), but
  for two rows whose class is the standard library's, or stock.
* ``answers`` — where it differs from what K gives, what ``member._value_`` answers an ordinary read
  while the recorders are off: the answer K does not take.

The recorders see code reached **through the objects read**: no shape sets a profiler, a trace
function, an audit hook or a finalizer, which run whatever K reads.
"""

from __future__ import annotations

import enum
import functools
import http
import sys
import types
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from typing import Any, Final

from langchain_core.messages import HumanMessage
from langchain_core.prompts import ChatPromptTemplate
from pydantic import SecretStr

from tests.sample_workflows.sentinel_digests import RECORDING, ArmedChatModel, _marker, _trip


class CannotBeMade(Exception):
    """This interpreter refuses the shape — raised by a ``make``, on what the interpreter said."""


@dataclass(frozen=True)
class Hook:
    """One piece of the author's code a read of the value could run, and the read that runs it.

    Attributes:
        fires: What the hook records in ``sentinel_digests.TRIPPED`` before it raises.
        read: The ordinary read that reaches it — the control, made on the value itself.
    """

    fires: str
    read: Callable[[Any], Any]


@dataclass(frozen=True)
class Shape:
    """One row: see the module docstring.

    Attributes:
        make: Makes the value, with the recorders off.
        gives: The JSON Coercion K gives it.
        hooks: What must not run, each with the read that runs it.
        hashable: Whether the value can be a member of a set at all.
        answers: ``member._value_`` on an ordinary read, where stated (:data:`UNSTATED` otherwise).
        ref: The shape's name in the ruling's measurements — the table of planning record PD-140
            §6, and for ``Z46`` and ``Z47`` the metaclass probe beside it (``shapes27.py`` of the
            record's artifacts) — or ``-`` for a row of this module's own.
    """

    make: Callable[[], Any]
    gives: Any
    hooks: tuple[Hook, ...]
    hashable: bool
    answers: Any
    ref: str


#: ``gives`` for the marker of the row's own class.
OWN: Final = object()

#: ``answers`` where the row states none.
UNSTATED: Final = object()

SHAPES: dict[str, Shape] = {}

#: The rows whose ``make`` may raise :class:`CannotBeMade`.
BY_CAPABILITY: Final[frozenset[str]] = frozenset(
    {
        "type-mixin",
        "dictionary-that-is-no-dict",
        "strenum-over-a-base-attribute",
        "class-that-lists-bool",
        "object-of-a-class-that-lists-bool",
    }
)

#: The enum machinery of CPython 3.10 makes the members after ``__init_subclass__`` has run; from
#: 3.11 on it makes them before. The rows this decides are pinned on each side.
_MEMBERS_AFTER_INIT_SUBCLASS: Final = sys.version_info < (3, 11)


def own_marker(make: Callable[[], Any], package: str = "tests") -> dict[str, str]:
    """The marker of the class ``make`` names ``E`` — its package and qualified name, spelled out."""
    return _marker(f"{package}:{make.__qualname__}.<locals>.E")


def _shape(
    name: str,
    ref: str,
    *hooks: Hook,
    gives: Any = OWN,
    hashable: bool = True,
    answers: Any = UNSTATED,
) -> Callable[[Callable[[], Any]], Callable[[], Any]]:
    """Register a ``make`` as the row ``name``."""

    def register(make: Callable[[], Any]) -> Callable[[], Any]:
        assert name not in SHAPES, name
        SHAPES[name] = Shape(
            make, own_marker(make) if gives is OWN else gives, hooks, hashable, answers, ref
        )
        return make

    return register


# ── the hooks ────────────────────────────────────────────────────────────────────────────────


def _ran(label: str) -> None:
    """Record ``label`` and raise while the recorders are on; do nothing while they are off."""
    if RECORDING.on:
        _trip(label)


def _property(answer: Any, label: str = "_value_ property") -> Any:
    """A property whose getter is the author's."""

    def getter(self: Any) -> Any:
        _ran(label)
        return answer

    return property(getter)


def _access() -> Any:
    """A ``__getattribute__`` that records the name of every read made through it."""

    def __getattribute__(self: Any, name: str) -> Any:
        _ran(f"access:{name}")
        return object.__getattribute__(self, name)

    return __getattribute__


def dictionary_of(member: Any) -> Any:
    """The value's own instance dictionary, through ``enum.Enum``'s descriptor."""
    return enum.Enum.__dict__["__dict__"].__get__(member)


def _value_of(member: Any) -> Any:
    """The ordinary read of a member's value."""
    return member._value_


def _probed(member: Any) -> Any:
    """``'_value_'`` looked up by hashing in the value's own dictionary."""
    return dict.get(dictionary_of(member), "_value_")


def _base_value(member: Any) -> Any:
    """What the first base's namespace holds under ``'_value_'``, no descriptor asked."""
    return type(member).__mro__[1].__dict__["_value_"]


def _planted_key(member: Any) -> Any:
    """The key of the value's own dictionary that is no exact ``str``."""
    return next(key for key in dict.keys(dictionary_of(member)) if type(key) is not str)


#: A read through the value's own attribute access: the recorder of a shape with no other hook.
ACCESS: Final = Hook("access:_value_", _value_of)
#: The ``_value_`` property a base or the class answers with.
PROPERTY: Final = Hook("_value_ property", _value_of)
#: An author's descriptor that is no property.
DESCRIPTOR: Final = Hook("descriptor __get__", _value_of)
#: A planted key, compared by a lookup and hashed by a direct ``hash()``.
KEY: Final = (
    Hook("planted key __eq__", _probed),
    Hook("planted key __hash__", lambda member: hash(_planted_key(member))),
)


class _Slotted:
    """A base that declares a ``_value_`` slot: the machinery's write lands there."""

    __slots__ = ("_value_",)


class _Key(str):
    """A ``str`` subclass planted as a key, answering comparisons as its text does."""

    def __eq__(self, other: object) -> bool:
        _ran("planted key __eq__")
        return str.__eq__(self, other)

    def __hash__(self) -> int:
        _ran("planted key __hash__")
        return str.__hash__(self)


class _ShyKey(_Key):
    """The same key, answering that it equals nothing — so an exact key can stand beside it."""

    def __eq__(self, other: object) -> bool:
        _ran("planted key __eq__")
        return False

    __hash__ = _Key.__hash__


class _LiarKey(str):
    """A ``str`` subclass of other text that hashes and compares as ``'_value_'``."""

    def __eq__(self, other: object) -> bool:
        _ran("planted key __eq__")
        return type(other) is str and other == "_value_"

    def __hash__(self) -> int:
        _ran("planted key __hash__")
        return hash("_value_")


class _NoStrKey:
    """A key that is no ``str`` at all and hashes and compares as ``'_value_'``."""

    def __eq__(self, other: object) -> bool:
        _ran("planted key __eq__")
        return type(other) is str and other == "_value_"

    def __hash__(self) -> int:
        _ran("planted key __hash__")
        return hash("_value_")


class _PlainKey(str):
    """A ``str`` subclass with nothing overridden."""


class _RecordingDict(dict):  # type: ignore[type-arg]
    """A ``dict`` subclass given to a member as its dictionary, each of its methods recording."""

    def items(self) -> Any:
        _ran("dict items")
        return dict.items(self)

    def keys(self) -> Any:
        _ran("dict keys")
        return dict.keys(self)

    def values(self) -> Any:
        _ran("dict values")
        return dict.values(self)

    def get(self, *args: Any) -> Any:
        _ran("dict get")
        return dict.get(self, *args)

    def __iter__(self) -> Any:
        _ran("dict __iter__")
        return dict.__iter__(self)

    def __getitem__(self, key: Any) -> Any:
        _ran("dict __getitem__")
        return dict.__getitem__(self, key)

    def __len__(self) -> int:
        _ran("dict __len__")
        return dict.__len__(self)

    def __contains__(self, key: object) -> bool:
        _ran("dict __contains__")
        return dict.__contains__(self, key)


#: One control per method, each called on the dictionary object itself.
DICTIONARY: Final = (
    Hook("dict items", lambda member: dictionary_of(member).items()),
    Hook("dict keys", lambda member: dictionary_of(member).keys()),
    Hook("dict values", lambda member: dictionary_of(member).values()),
    Hook("dict get", lambda member: dictionary_of(member).get("_value_")),
    Hook("dict __iter__", lambda member: iter(dictionary_of(member))),
    Hook("dict __getitem__", lambda member: dictionary_of(member)["_value_"]),
    Hook("dict __len__", lambda member: len(dictionary_of(member))),
    Hook("dict __contains__", lambda member: "_value_" in dictionary_of(member)),
)


class _RecordingMeta(enum.EnumMeta):
    """An enum metaclass that records what is asked of the class itself."""

    def __getattribute__(cls, name: str) -> Any:
        _ran(f"metaclass __getattribute__:{name}")
        return super().__getattribute__(name)

    def __instancecheck__(cls, instance: Any) -> bool:
        _ran("metaclass __instancecheck__")
        return super().__instancecheck__(instance)

    def __subclasscheck__(cls, subclass: Any) -> bool:
        _ran("metaclass __subclasscheck__")
        return super().__subclasscheck__(subclass)

    def __eq__(cls, other: object) -> bool:
        _ran("metaclass __eq__")
        return cls is other

    def __hash__(cls) -> int:
        _ran("metaclass __hash__")
        return id(cls) >> 4

    def __repr__(cls) -> str:
        _ran("metaclass __repr__")
        return "<a recording enum>"


METACLASS: Final = (
    Hook("metaclass __getattribute__:__name__", lambda member: type(member).__name__),
    Hook("metaclass __instancecheck__", lambda member: isinstance(object(), type(member))),
    Hook("metaclass __subclasscheck__", lambda member: issubclass(int, type(member))),
    Hook("metaclass __eq__", lambda member: type(member) == object()),
    Hook("metaclass __hash__", lambda member: hash(type(member))),
    Hook("metaclass __repr__", lambda member: repr(type(member))),
)


# ── the dictionary holds the value ───────────────────────────────────────────────────────────


@_shape("stock", "00", gives="a")
def _stock() -> Any:
    class E(enum.Enum):
        A = "a"

    return E.A


@_shape("annotated-and-not-assigned", "Z18", ACCESS, gives="a")
def _annotated() -> Any:
    class E(enum.Enum):
        _value_: str
        __getattribute__ = _access()
        A = "a"

    return E.A


@_shape("set-by-a-custom-new", "Z26", ACCESS, gives="chosen by __new__: a")
def _set_by_new() -> Any:
    class E(enum.Enum):
        __getattribute__ = _access()

        def __new__(cls, value: str) -> Any:
            member = object.__new__(cls)
            member._value_ = f"chosen by __new__: {value}"
            return member

        A = "a"

    return E.A


@_shape("rebound-after-creation", "A9", ACCESS, gives="rebound")
def _rebound() -> Any:
    class E(enum.Enum):
        __getattribute__ = _access()
        A = "a"

    E.A._value_ = "rebound"
    return E.A


@_shape("replaced-in-the-dictionary", "P3", ACCESS, gives="replaced")
def _replaced() -> Any:
    class E(enum.Enum):
        __getattribute__ = _access()
        A = "a"

    dictionary_of(E.A)["_value_"] = "replaced"
    return E.A


@_shape(
    "cached-property-on-a-base",
    "A10",
    ACCESS,
    Hook(
        "cached property body",
        lambda member: _base_value(member).func(member),
    ),
    gives="cached",
)
def _cached_property() -> Any:
    def compute(self: Any) -> Any:
        _ran("cached property body")
        return "cached"

    class Base:
        _value_: Any = functools.cached_property(compute)

    class E(Base, enum.Enum):
        __getattribute__ = _access()
        A = "a"

    return E.A


@_shape(
    "descriptor-that-refused-at-creation",
    "N1b",
    Hook("descriptor __get__", lambda member: type(member)._value_),
    gives="a",
)
def _descriptor_refused() -> Any:
    class Late:
        def __get__(self, instance: Any, owner: Any = None) -> Any:
            _ran("descriptor __get__")
            raise AttributeError("_value_")

    class Base:
        _value_ = Late()

    class E(Base, enum.Enum):
        A = "a"

    return E.A


@_shape(
    "descriptor-that-writes-the-dictionary", "N2c", DESCRIPTOR, gives="a", answers="answered: a"
)
def _descriptor_writes() -> Any:
    class Stores:
        def __get__(self, instance: Any, owner: Any = None) -> Any:
            _ran("descriptor __get__")
            stored = dictionary_of(instance)
            if "_value_" not in stored:
                raise AttributeError("_value_")
            return f"answered: {stored['_value_']}"

        def __set__(self, instance: Any, value: Any) -> None:
            dictionary_of(instance)["_value_"] = value

    class Base:
        _value_ = Stores()

    class E(Base, enum.Enum):
        A = "a"

    return E.A


@_shape("property-set-on-the-class-later", "A12", PROPERTY, gives="a", answers="late")
def _late_class_property() -> Any:
    class E(enum.Enum):
        A = "a"

    type.__setattr__(E, "_value_", _property("late"))
    return E.A


@_shape("property-set-on-a-base-later", "Z38", PROPERTY, gives="a", answers="late")
def _late_base_property() -> Any:
    class Base:
        pass

    class E(Base, enum.Enum):
        A = "a"

    type.__setattr__(Base, "_value_", _property("late"))
    return E.A


@_shape("descriptor-set-on-the-class-later", "Z37", DESCRIPTOR, gives="a", answers="late")
def _late_descriptor() -> Any:
    class Answers:
        def __get__(self, instance: Any, owner: Any = None) -> Any:
            _ran("descriptor __get__")
            return "late"

        def __set__(self, instance: Any, value: Any) -> None:
            raise AttributeError("_value_")

    class E(enum.Enum):
        A = "a"

    type.__setattr__(E, "_value_", Answers())
    return E.A


@_shape("getattribute-that-answers-otherwise", "Z24", ACCESS, gives="a", answers="otherwise")
def _getattribute_otherwise() -> Any:
    made: list[bool] = []

    class E(enum.Enum):
        A = "a"

        def __getattribute__(self, name: str) -> Any:
            _ran(f"access:{name}")
            if name == "_value_" and made:
                return "otherwise"
            return object.__getattribute__(self, name)

    made.append(True)
    return E.A


@_shape(
    "getattr-beside-the-stored-value",
    "-",
    Hook("__getattr__:missing", lambda member: member.missing),
    gives="a",
)
def _getattr_beside() -> Any:
    class E(enum.Enum):
        A = "a"

        def __getattr__(self, name: str) -> Any:
            _ran(f"__getattr__:{name}")
            raise AttributeError(name)

    return E.A


@_shape(
    "dict-property-in-the-body",
    "Z27",
    Hook("__dict__ property", lambda member: member.__dict__),
    gives="a",
)
def _dict_property() -> Any:
    class E(enum.Enum):
        A = "a"
        __dict__ = _property({"_value_": "from the property"}, "__dict__ property")

    return E.A


@_shape(
    "class-property-on-a-base",
    "-",
    Hook("__class__ property", lambda member: member.__class__),
    gives="a",
)
def _class_property() -> Any:
    class Base:
        __class__ = _property(bool, "__class__ property")

    class E(Base, enum.Enum):
        A = "a"

    return E.A


@_shape("recording-metaclass", "C4", *METACLASS, gives="a")
def _metaclass() -> Any:
    class E(enum.Enum, metaclass=_RecordingMeta):
        A = "a"

    return E.A


@_shape("exact-key-beside-a-slot", "Z2", ACCESS, gives="beside the slot", answers="a")
def _exact_key_beside_slot() -> Any:
    class E(_Slotted, enum.Enum):
        __getattribute__ = _access()
        A = "a"

    dictionary_of(E.A)["_value_"] = "beside the slot"
    return E.A


@_shape("planted-key-beside-the-exact-key", "K4", *KEY, gives="a")
def _planted_beside() -> Any:
    class E(enum.Enum):
        def __new__(cls, value: str) -> Any:
            member = object.__new__(cls)
            dictionary_of(member)[_ShyKey("_value_")] = "planted first"
            return member

        A = "a"

    return E.A


@_shape("planted-key-that-answers-later", "Z39", *KEY, gives="a", answers="planted first")
def _planted_answers_later() -> Any:
    made: list[bool] = []

    class LateKey(_Key):
        def __eq__(self, other: object) -> bool:
            _ran("planted key __eq__")
            return bool(made)

        __hash__ = _Key.__hash__

    class E(enum.Enum):
        def __new__(cls, value: str) -> Any:
            member = object.__new__(cls)
            dictionary_of(member)[LateKey("_value_")] = "planted first"
            return member

        A = "a"

    made.append(True)
    return E.A


@_shape("dict-subclass-holding-the-key", "Z16", *DICTIONARY, gives="in a dict subclass")
def _dict_subclass_with() -> Any:
    class E(enum.Enum):
        A = "a"

    member = E.A
    held = _RecordingDict({"_name_": "A", "_value_": "in a dict subclass"})
    object.__setattr__(member, "__dict__", held)
    return member


@_shape(
    "storing-a-member-with-no-stored-value",
    "Z6",
    ACCESS,
    Hook("_value_ property", lambda member: _probed(member)._value_),
)
def _stores_a_valueless_member() -> Any:
    class Base:
        _value_ = _property("shadow")

    class E(Base, enum.Enum):
        A = "a"

    class Outer(enum.Enum):
        __getattribute__ = _access()
        A = E.A

    return Outer.A


@_shape(
    "itself",
    "A16",
    Hook("member __hash__", hash),
    Hook("member __eq__", lambda member: member == 0),
    gives=_marker("cycle"),
)
def _itself() -> Any:
    class E(enum.Enum):
        A = "a"

        def __eq__(self, other: object) -> bool:
            _ran("member __eq__")
            return self is other

        def __hash__(self) -> int:
            _ran("member __hash__")
            return 7

    member: Any = E.A
    member._value_ = member
    return member


@_shape("strenum-over-a-base-attribute", "Z43", ACCESS, gives="a")
def _strenum() -> Any:
    strenum: Any = getattr(enum, "StrEnum", None)
    if strenum is None:
        raise CannotBeMade("this interpreter's enum module has no StrEnum")

    class Base:
        _value_ = "a base's"

    namespace = strenum.__class__.__prepare__("E", (Base, strenum))
    namespace["__module__"] = __name__
    namespace["__qualname__"] = f"{_strenum.__qualname__}.<locals>.E"
    namespace["__getattribute__"] = _access()
    namespace["A"] = "a"
    return strenum.__class__("E", (Base, strenum), namespace).A


# ── the row before ``Enum`` ──────────────────────────────────────────────────────────────────


@_shape("secret-mixin", "Z36", ACCESS, gives=_marker("secret"))
def _secret_mixin() -> Any:
    class E(SecretStr, enum.Enum):
        __getattribute__ = _access()
        A = "never in a digest"

    return E.A


@_shape("secret-mixin-over-a-property", "Z35", PROPERTY, gives=_marker("secret"))
def _secret_mixin_property() -> Any:
    class Base:
        _value_ = _property("shadow")

    class E(Base, SecretStr, enum.Enum):
        A = "never in a digest"

    return E.A


# ── the class or a base answers for the value ────────────────────────────────────────────────


@_shape("property-on-a-base", "R1", PROPERTY)
def _base_property() -> Any:
    class Base:
        _value_ = _property("shadow")

    class E(Base, enum.Enum):
        A = "a"

    return E.A


@_shape("property-on-a-str-mixin", "M1", PROPERTY)
def _str_mixin_property() -> Any:
    class Base(str):
        _value_ = _property("shadow")

    class E(Base, enum.Enum):
        A = "a"

    return E.A


@_shape("property-on-an-int-mixin", "A13", PROPERTY)
def _int_mixin_property() -> Any:
    class Base(int):
        _value_ = _property("shadow")

    class E(Base, enum.Enum):
        A = 1

    return E.A


@_shape("dynamic-class-attribute", "Z1", PROPERTY)
def _dynamic_class_attribute() -> Any:
    def getter(self: Any) -> Any:
        _ran("_value_ property")
        return "shadow"

    class Base:
        _value_ = types.DynamicClassAttribute(getter)

    class E(Base, enum.Enum):
        A = "a"

    return E.A


@_shape("functional-api-over-a-property", "Z19", PROPERTY)
def _functional_api() -> Any:
    class Base:
        _value_ = _property("shadow")

    functional: Any = enum.Enum
    qualname = f"{_functional_api.__qualname__}.<locals>.E"
    return functional("E", {"A": "a"}, module=__name__, qualname=qualname, type=Base).A


@_shape("settable-property-that-keeps-the-write", "A6", PROPERTY)
def _settable_property() -> Any:
    class E(_keeping_base(), enum.Enum):  # type: ignore[misc]
        A = "a"

    return E.A


@_shape("composite-flag-over-a-settable-property", "Z20", PROPERTY)
def _composite_flag_property() -> Any:
    class E(_keeping_base(), enum.Flag):  # type: ignore[misc]
        R = 1
        W = 2

    return E.R | E.W


def _keeping_base() -> Any:
    """A base whose settable ``_value_`` property keeps the machinery's write under its own key."""

    def get(self: Any) -> Any:
        _ran("_value_ property")
        stored = dictionary_of(self)
        if "_kept" not in stored:
            raise AttributeError("_value_")
        return stored["_kept"]

    def put(self: Any, value: Any) -> None:
        dictionary_of(self)["_kept"] = value

    return type("Base", (), {"_value_": property(get, put)})


@_shape("property-written-into-the-body", "C1", PROPERTY)
def _body_property() -> Any:
    class E(enum.Enum):
        dict.__setitem__(locals(), "_value_", _property("shadow"))
        A = "a"

    return E.A


@_shape("property-planted-by-a-metaclass", "C3", PROPERTY)
def _metaclass_property() -> Any:
    class Plants(enum.EnumMeta):
        def __new__(metacls, name: str, bases: Any, namespace: Any, **kwargs: Any) -> Any:
            dict.__setitem__(namespace, "_value_", _property("shadow"))
            return super().__new__(metacls, name, bases, namespace, **kwargs)

    class E(enum.Enum, metaclass=Plants):
        A = "a"

    return E.A


@_shape("property-planted-by-set-name", "C5", PROPERTY)
def _set_name_property() -> Any:
    class Planter:
        def __set_name__(self, owner: Any, name: str) -> None:
            type.__setattr__(owner, "_value_", _property("shadow"))

        def __get__(self, instance: Any, owner: Any = None) -> Any:
            return self

    class E(enum.Enum):
        planter = Planter()
        A = "a"

    return E.A


@_shape("property-on-the-class-and-no-key", "P5", PROPERTY)
def _key_removed_property() -> Any:
    class E(enum.Enum):
        A = "a"

    dict.pop(dictionary_of(E.A), "_value_")
    type.__setattr__(E, "_value_", _property("late"))
    return E.A


@_shape(
    "class-property-and-a-base-property",
    "Z30",
    PROPERTY,
    Hook("__class__ property", lambda member: member.__class__),
)
def _class_and_value_property() -> Any:
    class Base:
        _value_ = _property("shadow")
        __class__ = _property(str, "__class__ property")

    class E(Base, enum.Enum):
        A = "a"

    return E.A


@_shape("descriptor-that-answers", "N1", DESCRIPTOR)
def _descriptor() -> Any:
    class Answers:
        def __get__(self, instance: Any, owner: Any = None) -> Any:
            _ran("descriptor __get__")
            return "shadow"

    class Base:
        _value_ = Answers()

    class E(Base, enum.Enum):
        A = "a"

    return E.A


@_shape("data-descriptor-that-answers", "N2", DESCRIPTOR)
def _data_descriptor() -> Any:
    class Answers:
        def __get__(self, instance: Any, owner: Any = None) -> Any:
            _ran("descriptor __get__")
            return "shadow"

        def __set__(self, instance: Any, value: Any) -> None:
            """Takes the machinery's write and drops it."""

    class Base:
        _value_ = Answers()

    class E(Base, enum.Enum):
        A = "a"

    return E.A


@_shape("data-descriptor-that-keeps-the-write", "N2b", DESCRIPTOR)
def _data_descriptor_keeps() -> Any:
    kept: dict[int, Any] = {}

    class Keeps:
        def __get__(self, instance: Any, owner: Any = None) -> Any:
            _ran("descriptor __get__")
            if id(instance) not in kept:
                raise AttributeError("_value_")
            return kept[id(instance)]

        def __set__(self, instance: Any, value: Any) -> None:
            kept[id(instance)] = value

    class Base:
        _value_ = Keeps()

    class E(Base, enum.Enum):
        A = "a"

    return E.A


@_shape("class-whose-metaclass-has-get", "N3f", DESCRIPTOR)
def _metaclass_get() -> Any:
    class Meta(type):
        def __get__(cls, instance: Any, owner: Any = None) -> Any:
            _ran("descriptor __get__")
            return "shadow"

    class Base:
        _value_ = Meta("Held", (), {})

    class E(Base, enum.Enum):
        A = "a"

    return E.A


@_shape(
    "classmethod-over-a-property",
    "N3e",
    ACCESS,
    Hook(
        "_value_ property",
        lambda member: _base_value(member).__func__.fget(member),
    ),
)
def _classmethod_property() -> Any:
    class Base:
        _value_: Any = classmethod(_property("shadow"))

    class E(Base, enum.Enum):
        __getattribute__ = _access()
        A = "a"

    return E.A


# ── the class or a base holds something that is not the member's ─────────────────────────────


@_shape("attribute-on-a-base", "R2", ACCESS)
def _base_attribute() -> Any:
    class Base:
        _value_ = "a base's"

    class E(Base, enum.Enum):
        __getattribute__ = _access()
        A = "a"

    return E.A


@_shape("attribute-on-an-int-mixin", "M2", ACCESS)
def _int_mixin_attribute() -> Any:
    class Base(int):
        _value_ = 7

    class E(Base, enum.Enum):
        __getattribute__ = _access()
        A = 1

    return E.A


@_shape("attribute-on-an-enum-base", "B1", ACCESS)
def _enum_base_attribute() -> Any:
    class Base(enum.Enum):
        __getattribute__ = _access()

    type.__setattr__(Base, "_value_", "a base's")

    class E(Base):
        A = "a"

    return E.A


@_shape("attribute-written-into-the-body", "C1b", ACCESS)
def _body_attribute() -> Any:
    class E(enum.Enum):
        dict.__setitem__(locals(), "_value_", "the class's")
        __getattribute__ = _access()
        A = "a"

    return E.A


@_shape("attribute-on-the-class-and-no-key", "Z25", ACCESS)
def _key_removed_attribute() -> Any:
    class E(enum.Enum):
        __getattribute__ = _access()
        A = "a"

    dict.pop(dictionary_of(E.A), "_value_")
    type.__setattr__(E, "_value_", "the class's")
    return E.A


@_shape("none-on-a-base", "N3h", ACCESS)
def _base_none() -> Any:
    class Base:
        _value_ = None

    class E(Base, enum.Enum):  # type: ignore[misc]
        __getattribute__ = _access()
        A = "a"

    return E.A


def _called(what: str) -> Any:
    """A body on a base that must not be called."""

    def body(*args: Any) -> Any:
        return _ran(what)

    return body


@_shape(
    "function-on-a-base",
    "N3",
    ACCESS,
    Hook("function body", lambda member: _base_value(member)(member)),
)
def _base_function() -> Any:
    class Base:
        _value_ = _called("function body")

    class E(Base, enum.Enum):
        __getattribute__ = _access()
        A = "a"

    return E.A


@_shape(
    "class-on-a-base",
    "N3b",
    ACCESS,
    Hook("constructor", lambda member: _base_value(member)()),
)
def _base_class_object() -> Any:
    class Held:
        def __init__(self) -> None:
            _ran("constructor")

    class Base:
        _value_ = Held

    class E(Base, enum.Enum):  # type: ignore[misc]
        __getattribute__ = _access()
        A = "a"

    return E.A


@_shape(
    "callable-instance-on-a-base",
    "N3c",
    ACCESS,
    Hook("__call__", lambda member: _base_value(member)()),
)
def _base_callable() -> Any:
    class Held:
        def __call__(self) -> Any:
            return _ran("__call__")

    class Base:
        _value_ = Held()

    class E(Base, enum.Enum):  # type: ignore[misc]
        __getattribute__ = _access()
        A = "a"

    return E.A


@_shape(
    "staticmethod-on-a-base",
    "N3d",
    ACCESS,
    Hook("static body", lambda member: _base_value(member).__func__()),
)
def _base_staticmethod() -> Any:
    class Base:
        _value_ = staticmethod(_called("static body"))

    class E(Base, enum.Enum):  # type: ignore[misc]
        __getattribute__ = _access()
        A = "a"

    return E.A


@_shape(
    "bound-method-on-a-base",
    "N3g",
    ACCESS,
    Hook("method body", lambda member: _base_value(member)()),
)
def _base_bound_method() -> Any:
    class Holder:
        def method(self) -> Any:
            return _ran("method body")

    class Base:
        _value_ = Holder().method

    class E(Base, enum.Enum):  # type: ignore[misc]
        __getattribute__ = _access()
        A = "a"

    return E.A


@_shape(
    "getset-descriptor-of-a-built-in-type",
    "Z22",
    ACCESS,
    gives=_marker(
        ("<unknown>" if _MEMBERS_AFTER_INIT_SUBCLASS else "tests") + ":_built_in_getset.<locals>.E"
    ),
)
def _built_in_getset() -> Any:
    class Base(Exception):
        _value_ = BaseException.__dict__["args"]

    class E(Base, enum.Enum):
        __getattribute__ = _access()
        A = "a"

    return E.A


@_shape(
    "member-descriptor-of-a-built-in-type",
    "Z28",
    ACCESS,
    gives=_marker(
        ("<unknown>" if _MEMBERS_AFTER_INIT_SUBCLASS else "tests") + ":_built_in_member.<locals>.E"
    ),
)
def _built_in_member() -> Any:
    class Base(Exception):
        _value_ = BaseException.__dict__["__suppress_context__"]

    class E(Base, enum.Enum):
        __getattribute__ = _access()
        A = "a"

    return E.A


# ── an attribute hook answers for the value ──────────────────────────────────────────────────


@_shape("getattr-in-the-body", "G1", Hook("__getattr__:_value_", _value_of))
def _body_getattr() -> Any:
    class E(enum.Enum):
        A = "a"

        def __getattr__(self, name: str) -> Any:
            _ran(f"__getattr__:{name}")
            if name == "_value_":
                return "computed"
            raise AttributeError(name)

    return E.A


@_shape("getattr-on-a-base", "G1b", Hook("__getattr__:_value_", _value_of))
def _base_getattr() -> Any:
    class Base:
        def __getattr__(self, name: str) -> Any:
            _ran(f"__getattr__:{name}")
            if name == "_value_":
                return "computed"
            raise AttributeError(name)

    class E(Base, enum.Enum):
        A = "a"

    return E.A


@_shape("getattribute-in-the-body", "G2", ACCESS)
def _body_getattribute() -> Any:
    class E(enum.Enum):
        A = "a"

        def __getattribute__(self, name: str) -> Any:
            _ran(f"access:{name}")
            return "computed" if name == "_value_" else object.__getattribute__(self, name)

    return E.A


@_shape("getattribute-over-a-base-attribute", "X2", ACCESS)
def _getattribute_over_attribute() -> Any:
    class Base:
        _value_ = "a base's"

    class E(Base, enum.Enum):
        A = "a"

        def __getattribute__(self, name: str) -> Any:
            _ran(f"access:{name}")
            return "computed" if name == "_value_" else object.__getattribute__(self, name)

    return E.A


@_shape("setattr-that-keeps-the-write", "G3", Hook("__getattr__:_value_", _value_of))
def _setattr_keeps() -> Any:
    class E(enum.Enum):
        A = "a"

        def __setattr__(self, name: str, value: Any) -> None:
            object.__setattr__(self, "_kept" if name == "_value_" else name, value)

        def __getattr__(self, name: str) -> Any:
            _ran(f"__getattr__:{name}")
            stored = dictionary_of(self)
            if name == "_value_" and "_kept" in stored:
                return stored["_kept"]
            raise AttributeError(name)

    return E.A


# ── a slot holds the value ───────────────────────────────────────────────────────────────────


@_shape("slot-on-a-base", "R3a", ACCESS)
def _base_slot() -> Any:
    class E(_Slotted, enum.Enum):
        __getattribute__ = _access()
        A = "a"

    return E.A


@_shape("slot-in-the-body", "R3b", ACCESS)
def _body_slot() -> Any:
    class E(enum.Enum):
        __slots__ = ("_value_",)
        __getattribute__ = _access()
        A = "a"

    return E.A


@_shape("slot-on-a-str-mixin", "M3", ACCESS)
def _str_mixin_slot() -> Any:
    class Base(str):
        __slots__ = ("_value_",)

    class E(Base, enum.Enum):
        __getattribute__ = _access()
        A = "a"

    return E.A


@_shape("slot-of-a-composite-flag", "A15", ACCESS)
def _composite_flag_slot() -> Any:
    class E(_Slotted, enum.Flag):
        __getattribute__ = _access()
        R = 1
        W = 2

    return E.R | E.W


@_shape("slot-holding-a-list", "A17", ACCESS)
def _slot_list() -> Any:
    held = ["x"]

    class E(_Slotted, enum.Enum):
        __getattribute__ = _access()
        A = held

    return E.A


@_shape("slot-holding-a-secret", "Z3", ACCESS)
def _slot_secret() -> Any:
    class E(_Slotted, enum.Enum):
        __getattribute__ = _access()
        A = SecretStr("never in a digest")

    return E.A


@_shape("slot-holding-none", "Z4", ACCESS)
def _slot_none() -> Any:
    class E(_Slotted, enum.Enum):
        __getattribute__ = _access()
        A = None

    return E.A


@_shape(
    "slot-holding-a-member-with-no-stored-value",
    "Z5",
    ACCESS,
    Hook("_value_ property", lambda member: _slot_of(member)._value_),
)
def _slot_valueless_member() -> Any:
    class Base:
        _value_ = _property("shadow")

    class Inner(Base, enum.Enum):
        A = "a"

    class E(_Slotted, enum.Enum):
        __getattribute__ = _access()
        A = Inner.A

    return E.A


def _slot_of(member: Any) -> Any:
    """What :class:`_Slotted`'s own slot holds, through the slot's descriptor."""
    return _Slotted.__dict__["_value_"].__get__(member)


@_shape("slot-holding-the-member", "Z7", ACCESS)
def _slot_itself() -> Any:
    class E(_Slotted, enum.Enum):
        __getattribute__ = _access()
        A = "a"

    member: Any = E.A
    member._value_ = member
    return member


@_shape("slot-emptied", "P6", ACCESS)
def _slot_emptied() -> Any:
    class E(_Slotted, enum.Enum):
        __getattribute__ = _access()
        A = "a"

    del E.A._value_
    return E.A


@_shape("slot-with-aliases-in-the-class-map", "Z9", ACCESS)
def _slot_aliases() -> Any:
    class E(_Slotted, enum.Enum):
        __getattribute__ = _access()

        def __new__(cls, value: Any, *others: Any) -> Any:
            member = object.__new__(cls)
            member._value_ = value
            for other in others:
                cls._value2member_map_[other] = member
            return member

        A = ("a", "alias")

    return E.A


@_shape("slot-with-the-class-map-rewritten", "Z10", ACCESS)
def _slot_map_rewritten() -> Any:
    class E(_Slotted, enum.Enum):
        __getattribute__ = _access()
        A = "a"

    E._value2member_map_.clear()
    E._value2member_map_["not the value"] = E.A
    return E.A


@_shape("two-slots", "Z12", ACCESS)
def _two_slots() -> Any:
    class E(_Slotted, enum.Enum):
        __slots__ = ("_value_",)
        __getattribute__ = _access()
        A = "a"

    _Slotted.__dict__["_value_"].__set__(E.A, "the base slot's")
    return E.A


@_shape("slot-under-another-name", "Z13", ACCESS)
def _slot_renamed() -> Any:
    class Base:
        __slots__ = ("_kept",)

    type.__setattr__(Base, "_value_", Base.__dict__["_kept"])

    class E(Base, enum.Enum):
        __getattribute__ = _access()
        A = "a"

    return E.A


@_shape("slot-of-another-base", "Z44", ACCESS)
def _slot_of_another_base() -> Any:
    class Other:
        __slots__ = ("stored",)

    class Base:
        _value_ = Other.__dict__["stored"]

    class E(Base, Other, enum.Enum):
        __getattribute__ = _access()
        A = "a"

    return E.A


@_shape("slot-of-an-unrelated-class", "Z14", ACCESS)
def _slot_unrelated() -> Any:
    class Other:
        __slots__ = ("stored",)

    class E(enum.Enum):
        __getattribute__ = _access()
        A = "a"

    dict.pop(dictionary_of(E.A), "_value_")
    type.__setattr__(E, "_value_", Other.__dict__["stored"])
    return E.A


@_shape("slot-behind-a-property", "Z29", PROPERTY)
def _slot_behind_property() -> Any:
    class E(_Slotted, enum.Enum):
        A = "a"

    type.__setattr__(E, "_value_", _property("in front"))
    return E.A


@_shape("slot-beside-a-str-subclass-key", "Z31", ACCESS)
def _slot_beside_key() -> Any:
    class E(_Slotted, enum.Enum):
        __getattribute__ = _access()
        A = "a"

    dictionary_of(E.A)[_PlainKey("_value_")] = "under a str subclass"
    return E.A


@_shape(
    "slot-under-both-attribute-hooks",
    "Z32",
    ACCESS,
    Hook("__getattr__:x", lambda member: type(member).__dict__["__getattr__"](member, "x")),
)
def _slot_hooks() -> Any:
    class E(_Slotted, enum.Enum):
        A = "a"
        __getattribute__ = _access()

        def __getattr__(self, name: str) -> Any:
            _ran(f"__getattr__:{name}")
            raise AttributeError(name)

    return E.A


@_shape("slot-under-a-recording-metaclass", "Z33", *METACLASS)
def _slot_metaclass() -> Any:
    class E(_Slotted, enum.Enum, metaclass=_RecordingMeta):
        A = "a"

    return E.A


@_shape(
    "slot-behind-a-planted-namespace-key",
    "Z34",
    Hook("planted key __eq__", lambda member: type(member).__mro__[1].__dict__.get("_value_")),
    Hook(
        "planted key __hash__",
        lambda member: [hash(key) for key in type(member).__mro__[1].__dict__],
    ),
)
def _slot_behind_namespace_key() -> Any:
    front: Any = type("Front", (), {_ShyKey("_value_"): "planted in a namespace"})

    class E(front, _Slotted, enum.Enum):  # type: ignore[misc]
        A = "a"

    return E.A


# ── another key, or another dictionary, holds the value ──────────────────────────────────────


@_shape("planted-str-subclass-key", "R4", *KEY)
def _planted_key_by_new() -> Any:
    class E(enum.Enum):
        def __new__(cls, value: str) -> Any:
            member = object.__new__(cls)
            dictionary_of(member)[_Key("_value_")] = value
            return member

        A = "a"

    return E.A


@_shape("key-replaced-by-a-str-subclass", "P3b", *KEY)
def _key_replaced() -> Any:
    class E(enum.Enum):
        A = "a"

    stored = dictionary_of(E.A)
    stored[_Key("_value_")] = dict.pop(stored, "_value_")
    return E.A


@_shape("key-replaced-by-a-plain-str-subclass", "A8", ACCESS)
def _rekeyed() -> Any:
    class E(enum.Enum):
        __getattribute__ = _access()
        A = "a"

    stored = dictionary_of(E.A)
    stored[_PlainKey("_value_")] = dict.pop(stored, "_value_")
    return E.A


@_shape("planted-key-that-is-no-str", "K2", *KEY)
def _planted_no_str() -> Any:
    class E(enum.Enum):
        def __new__(cls, value: str) -> Any:
            member = object.__new__(cls)
            dictionary_of(member)[_NoStrKey()] = value
            return member

        A = "a"

    return E.A


@_shape("planted-key-of-other-text", "K3", *KEY)
def _planted_liar() -> Any:
    class E(enum.Enum):
        def __new__(cls, value: str) -> Any:
            member = object.__new__(cls)
            dictionary_of(member)[_LiarKey("something else")] = value
            return member

        A = "a"

    return E.A


@_shape("planted-key-over-a-base-attribute", "X1", *KEY)
def _planted_over_attribute() -> Any:
    class Base:
        _value_ = "a base's"

    class E(Base, enum.Enum):
        def __new__(cls, value: str) -> Any:
            member = object.__new__(cls)
            dictionary_of(member)[_NoStrKey()] = value
            return member

        A = "a"

    return E.A


@_shape("key-renamed", "P2", ACCESS)
def _key_renamed() -> Any:
    class E(enum.Enum):
        __getattribute__ = _access()
        A = "a"

    stored = dictionary_of(E.A)
    stored["_was_value"] = dict.pop(stored, "_value_")
    return E.A


@_shape("key-renamed-by-init", "I1", ACCESS)
def _init_renames() -> Any:
    class E(enum.Enum):
        __getattribute__ = _access()
        A = "a"

        def __init__(self, value: str) -> None:
            stored = dictionary_of(self)
            stored["_was_value"] = dict.pop(stored, "_value_")

    return E.A


@_shape("dict-subclass-without-the-key", "Z15", *DICTIONARY)
def _dict_subclass_without() -> Any:
    class E(enum.Enum):
        A = "a"

    member = E.A
    object.__setattr__(member, "__dict__", _RecordingDict({"_name_": "A"}))
    return member


@_shape(
    "type-mixin",
    "Z40",
    Hook("access:_value_", _value_of),
)
def _type_mixin() -> Any:
    class Base(type):
        def __getattribute__(cls, name: str) -> Any:
            _ran(f"access:{name}")
            return type.__getattribute__(cls, name)

    arguments: Any = ("X", (), {})
    try:

        class E(Base, enum.Enum):
            A = arguments

        member: Any = E.A
    except (AttributeError, TypeError) as error:
        raise CannotBeMade(f"an Enum with type as its mixin: {error}") from error
    if type(dictionary_of(member)) is dict:
        raise CannotBeMade("the member's dictionary read answers a dict here")
    return member


@_shape(
    "dictionary-that-is-no-dict",
    "Z41",
    Hook("foreign __class__", lambda member: dictionary_of(member).__class__),
    Hook("foreign items", lambda member: dictionary_of(member).items()),
    Hook("foreign __iter__", lambda member: iter(dictionary_of(member))),
    hashable=False,
)
def _no_dict() -> Any:
    class Foreign:
        """An object that claims to be a ``dict`` and is none."""

        __class__ = _property(dict, "foreign __class__")

        def items(self) -> Any:
            _ran("foreign items")
            return [("_value_", "from the foreign object")]

        def __iter__(self) -> Iterator[Any]:
            _ran("foreign __iter__")
            return iter(("_value_",))

    class E(functools.partial, enum.Enum):  # type: ignore[type-arg]
        A = (print,)

    member: Any = E.A
    try:
        functools.partial.__setstate__(member, (print, (), {}, Foreign()))  # type: ignore[attr-defined]
    except TypeError as error:
        raise CannotBeMade(f"functools.partial.__setstate__: {error}") from error
    if type(dictionary_of(member)) is not Foreign:
        raise CannotBeMade("functools.partial.__setstate__ kept a dictionary of its own")
    return member


# ── no value at all ──────────────────────────────────────────────────────────────────────────


@_shape("object-the-machinery-did-not-make", "H1", ACCESS, hashable=False)
def _bare_object() -> Any:
    class E(enum.Enum):
        __getattribute__ = _access()
        A = "a"

    return object.__new__(E)


@_shape("int-the-machinery-did-not-make", "H2", ACCESS)
def _bare_int() -> Any:
    class E(int, enum.Enum):
        __getattribute__ = _access()
        A = 1

    return int.__new__(E, 200)


@_shape(
    "int-of-a-standard-library-enum", "H2", gives=_marker("http:HTTPStatus")
)  # no hook: the class is http's own
def _bare_http_status() -> Any:
    return int.__new__(http.HTTPStatus, 200)


@_shape("str-the-machinery-did-not-make", "Z21", ACCESS)
def _bare_str() -> Any:
    class E(str, enum.Enum):
        __getattribute__ = _access()
        A = "a"

    return str.__new__(E, "not a member")


@_shape(
    "object-from-the-missing-hook",
    "H3",
    ACCESS,
    Hook("_missing_", lambda member: type(member)("another")),
    hashable=False,
)
def _missing_object() -> Any:
    class E(enum.Enum):
        __getattribute__ = _access()
        A = "a"

        @classmethod
        def _missing_(cls, value: object) -> Any:
            _ran("_missing_")
            return object.__new__(cls)

    return E("unknown")


@_shape("named-object-from-the-missing-hook", "A14", ACCESS)
def _missing_named_object() -> Any:
    class E(enum.Enum):
        __getattribute__ = _access()
        A = "a"

        @classmethod
        def _missing_(cls, value: object) -> Any:
            made = object.__new__(cls)
            made._name_ = "UNKNOWN"
            return made

    return E("unknown")


@_shape("key-removed", "P1", ACCESS)
def _key_removed() -> Any:
    class E(enum.Enum):
        __getattribute__ = _access()
        A = "a"

    dict.pop(dictionary_of(E.A), "_value_")
    return E.A


@_shape("value-deleted", "A7a", ACCESS)
def _value_deleted() -> Any:
    class E(enum.Enum):
        __getattribute__ = _access()
        A = "a"

    del E.A._value_
    return E.A


@_shape("dictionary-deleted", "A7b", ACCESS, hashable=False)
def _dictionary_deleted() -> Any:
    class E(enum.Enum):
        __getattribute__ = _access()
        A = "a"

    member = E.A
    del member.__dict__
    return member


@_shape("dictionary-replaced-by-an-empty-one", "P4", ACCESS, hashable=False)
def _dictionary_replaced() -> Any:
    class E(enum.Enum):
        __getattribute__ = _access()
        A = "a"

    member = E.A
    object.__setattr__(member, "__dict__", {})
    return member


# ── a hostile class on the way to the marker ─────────────────────────────────────────────────


@_shape("no-value-under-a-recording-metaclass", "Z46", PROPERTY, *METACLASS)
def _valueless_metaclass() -> Any:
    class Base:
        _value_ = _property("shadow")

    class E(Base, enum.Enum, metaclass=_RecordingMeta):
        A = "a"

    return E.A


@_shape("object-under-a-recording-metaclass", "Z47", *METACLASS, hashable=False)
def _bare_object_metaclass() -> Any:
    class E(enum.Enum, metaclass=_RecordingMeta):
        A = "a"

    return object.__new__(E)


@_shape(
    "planted-module-key-in-the-class-namespace",
    "-",
    ACCESS,
    Hook("planted key __eq__", lambda member: type(member).__dict__.get("__module__")),
    Hook(
        "planted key __hash__",
        lambda member: [hash(key) for key in type(member).__dict__ if type(key) is not str],
    ),
)
def _planted_module_key() -> Any:
    """The marker's own read: the class names its module under an exact key, and a planted key that
    hashes as ``'__module__'`` — put in before the class body runs — stands ahead of it."""

    class Plants(enum.EnumMeta):
        @classmethod
        def __prepare__(  # type: ignore[override]
            metacls, cls: str, bases: tuple[type, ...], **kwds: Any
        ) -> Any:
            namespace = super().__prepare__(cls, bases, **kwds)
            dict.__setitem__(namespace, _ShyKey("__module__"), "planted.module")
            return namespace

    class E(_Slotted, enum.Enum, metaclass=Plants):
        __getattribute__ = _access()
        A = "a"

    return E.A


# ── a class that lists bool ──────────────────────────────────────────────────────────────────
#
# K's `bool` row, which comes before the `Enum` row, hands a value on as it is. A member of a class
# whose metaclass's `mro()` lists `bool` is an instance of `bool` to `isinstance`, so before EX-29 it
# took that row, and the serializer rendered it through its own `__str__`. The first row below
# records that rendering alone; the second records every read through its own access as well.


class _ListsBool(enum.EnumMeta):
    """``enum.Enum``'s metaclass, putting ``bool`` ahead of the class's other bases."""

    def mro(cls) -> list[type]:
        own, *rest = type.mro(cls)
        return [own, bool, *rest]


def _rendering() -> Any:
    """A ``__str__`` that records, and answers another number than the value's while it is off."""

    def __str__(self: Any) -> str:
        _ran("member __str__")
        return "7"

    return __str__


#: The rendering of a value of an author's own class.
RENDERING: Final = Hook("member __str__", str)


@_shape("class-that-lists-bool", "-", RENDERING, gives=6)
def _lists_bool() -> Any:
    try:

        class E(int, enum.Enum, metaclass=_ListsBool):
            __str__ = _rendering()
            A = 6

    except TypeError as error:
        raise CannotBeMade(f"an Enum whose mro() lists bool: {error}") from error
    return E.A


@_shape("object-of-a-class-that-lists-bool", "-", ACCESS, RENDERING)
def _object_of_one_that_lists_bool() -> Any:
    try:

        class E(int, enum.Enum, metaclass=_ListsBool):
            __getattribute__ = _access()
            __str__ = _rendering()
            A = 6

    except TypeError as error:
        raise CannotBeMade(f"an Enum whose mro() lists bool: {error}") from error
    return int.__new__(E, 200)


# ── what the interpreter decides ─────────────────────────────────────────────────────────────


def _on(after_init_subclass: Any, before_init_subclass: Any) -> Any:
    """The pin for CPython 3.10, or for 3.11 and later."""
    return after_init_subclass if _MEMBERS_AFTER_INIT_SUBCLASS else before_init_subclass


@_shape("property-set-by-init-subclass", "C2", PROPERTY, gives=_on(OWN, "a"), answers="shadow")
def _init_subclass_property() -> Any:
    class Base:
        def __init_subclass__(cls, **kwargs: Any) -> None:
            super().__init_subclass__(**kwargs)
            type.__setattr__(cls, "_value_", _property("shadow"))

    class E(Base, enum.Enum):
        A = "a"

    return E.A


@_shape("attribute-set-by-init-subclass", "C2b", ACCESS, gives=_on(OWN, "a"))
def _init_subclass_attribute() -> Any:
    class Base:
        def __init_subclass__(cls, **kwargs: Any) -> None:
            super().__init_subclass__(**kwargs)
            type.__setattr__(cls, "_value_", "the class's")

    class E(Base, enum.Enum):
        __getattribute__ = _access()
        A = "a"

    return E.A


@_shape("property-set-by-an-enum-bases-hook", "A11b", PROPERTY, gives=_on(OWN, "a"))
def _enum_init_subclass_property() -> Any:
    class Base(enum.Enum):
        def __init_subclass__(cls, **kwargs: Any) -> None:
            super().__init_subclass__(**kwargs)
            type.__setattr__(cls, "_value_", _property("shadow"))

    class E(Base):
        A = "a"

    return E.A


@_shape("attribute-set-by-an-enum-bases-hook", "A11a", ACCESS, gives=_on(OWN, "a"))
def _enum_init_subclass_attribute() -> Any:
    class Base(enum.Enum):
        __getattribute__ = _access()

        def __init_subclass__(cls, **kwargs: Any) -> None:
            super().__init_subclass__(**kwargs)
            type.__setattr__(cls, "_value_", "the class's")

    class E(Base):
        A = "a"

    return E.A


@_shape("int-flag-made-over-a-base-attribute", "Z42", ACCESS, gives=_on(4, OWN))
def _int_flag() -> Any:
    class Base:
        _value_ = 99

    class E(Base, enum.IntFlag):
        __getattribute__ = _access()
        A = 1

    return E(4)


# ── every shape at once, and a value at every position ───────────────────────────────────────


def make_all() -> tuple[dict[str, Any], dict[str, str]]:
    """Every shape this interpreter makes, by name, and the reason for each it does not."""
    made: dict[str, Any] = {}
    refused: dict[str, str] = {}
    for name, shape in SHAPES.items():
        try:
            made[name] = shape.make()
        except CannotBeMade as error:
            refused[name] = str(error)
    return made, refused


@dataclass(frozen=True)
class Held:
    """One value at every position K is reached from.

    Attributes:
        template: A chat template whose static message's content holds the value.
        model: A model holding it as a field, a mapping's member, a list's item and — where it can
            be hashed — a set's member.
        binding: The binding around the model, whose ``kwargs`` hold it.
        chain: The template piped into the binding.
    """

    template: Any
    model: Any
    binding: Any
    chain: Any


def held_everywhere(value: Any, in_a_set: Any) -> Held:
    """A workflow holding ``value`` at each position, and ``in_a_set`` where a set would stand."""
    template = ChatPromptTemplate.from_messages(
        [HumanMessage(content=[{"type": "text", "text": "x", "held": value}])]
    )
    model = ArmedChatModel(
        mode=value, plumbing={"held": value, "items": [value], "in a set": in_a_set}
    )
    binding = model.bind(held=value)
    return Held(template, model, binding, template | binding)
