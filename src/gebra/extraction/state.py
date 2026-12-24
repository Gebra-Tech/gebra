"""State-schema (Σ) extraction — the INTROSPECTION-SPEC §3 ``state`` row.

Normative authority: INTROSPECTION-SPEC §3 (the ``.channels``/state-schema row), §7.1 (the
knowability entries for ``state`` keys/types/reducers and for ``state.optional``), §7.3 item
4 (managed values: marked Σ entries from ir 1.2 — DEC-40 §3.4) and §8 (the warnings taxonomy);
IR-SPEC §2.2 (the Σ shape), §6.3 (representation-normalization, which this path emits
directly) and §7 (H4: "σ's keys, types, ``Annotated[T, reducer]`` reducers, and optionality
map to Σ verbatim"), all under §1's never-invokes discipline.

**This path resolves no type hint of its own.** §3's row names ``.channels`` first, and that
is why: ``StateGraph(S)`` already ran ``typing.get_type_hints(S, include_extras=True)`` when
it built the channels, so the annotation objects are on the builder before extraction starts.
Reading them costs no evaluation, which keeps the §1 rule 3 caveat ("``get_type_hints()``
*evaluates* string/forward-reference annotations") off this path entirely rather than
managed on it. ``tests/extraction/test_state.py`` arms ``typing.get_type_hints``, ``eval``
and ``exec`` after the builders are built, so that is checked rather than reviewed.

**Four things are read, and each is read at arm's length.**

* A **channel** object. Its ``ValueType`` is an abstract property, so on a user-written
  ``BaseChannel`` subclass it is arbitrary code. Only langgraph's own stock channel classes
  are read, matched by **exact type** (:data:`_STOCK_CHANNELS`) — a subclass of a stock class
  is not one of them, because overriding the property is exactly how it would stop being
  library code.
* A **declared type**. It is rendered by :func:`_type_name`, a closed renderer that never
  calls ``repr()`` or ``str()`` on anything the caller supplied; a class is named through the
  unbound ``type.__qualname__`` accessor, so a hostile metaclass cannot observe the read.
* A **reducer**. Named the same way, from the ``Annotated`` metadata the binop channel
  carries; the object is never called and never rendered.
* A **manager class** (``ir_version`` 1.2): its value parameter ``V``, read off the MRO through
  ``type``'s own descriptors, never by attribute access on the class (DEC-40 §3.4), and
  rendered by :func:`_type_name`.

**Where a value has no ir 1.0 spelling, the key survives with a marker.** Σ membership is
what P-03 and P-04 quantify over, so dropping a key would turn "this type has no spelling"
into "this key does not exist" — a stronger and wrong statement, and one that P-03 would
report against the node that reads it. So an unreadable type is
:data:`UNREPRESENTABLE_TYPE` and an unnameable reducer is :data:`UNREPRESENTABLE_REDUCER`,
each with its own ``unsupported-construct`` warning naming the offender's class. Both
markers carry a ``:``, which nothing :func:`_type_name` *renders* can — one exception,
stated rather than implied: a channel constructed with a **string** type carries that string
verbatim, so an author who writes the marker gets the marker back. Their own bytes, and the
one way the two can meet.

**Three residuals, in the voice the sibling modules use for theirs**, because "executes
nothing" would be too strong for a surface that reads objects the caller built:

* the warning strings name an offender through :func:`~gebra.naming.type_identity`, which reads
  a type through ``type``'s own descriptors and asks Python's UTF-8 codec whether a name it read
  holds a lone surrogate — so in a process that has replaced the ``strict`` error handler, that
  handler runs for a name that holds one (card EX-46). Nothing it produces reaches Σ; it
  reaches a message, outside hash scope.
* ``issubclass(schema, BaseModel)`` runs pydantic's own ``__subclasscheck__``, and asking a
  model for ``model_fields`` runs a metaclass property body. Both are the "pydantic
  model/JSON-schema introspection" §1 rule 3 permits by name; what comes *back* from either
  is type-checked before anything is read out of it.
* a ``builder.channels`` mapping that is no ``dict`` is read as the reading read it before
  EX-40 — the ``Mapping`` test, an ``isinstance`` against an abstract class that reads the
  object's ``__class__`` through its own attribute access, and its own ``items()``; so is
  ``builder.schemas``, whatever its type, a ``dict`` subclass included, and a schema's members
  held as one are read by their own iteration: open, routed as PD-136. Only a
  ``builder.channels`` that is a ``dict``, a subclass included, is read through ``dict.items``
  alone, and every key as its exact ``str`` copy — so a member that a ``dict`` subclass's own
  ``items()``, or a key's or a field name's own methods, kept the reading before EX-40 from
  reading is read now, and the reads of it EX-40 leaves unchanged run its own code as they run a
  member's held in plain sight (PD-135 §3).

**Managed values are marked Σ entries from ir 1.2** (ratified — DEC-40 §3.4; §7.3 item 4
RESOLVED). ``builder.managed`` holds the manager class, not the annotation, and a key it holds that
the builder holds as no channel is written as ``{type: V, managed: true}``, ``V`` the value
parameter of the manager's ``ManagedValue[V]`` base, read off the class's MRO through ``type``'s
own descriptors — so ``int`` for ``RemainingSteps``, ``bool`` for ``IsLastStep``. The flag records
that the substrate computes the key per task, and it is never a termination witness by itself. A
key the builder also holds as a channel stays its channel's plain entry, warned (DEC-46); a level
whose mappings are not ``dict`` instances writes no managed entry, warned (DEC-46 §3.3); and a key
DEC-50 rules has no form — two spellings of one NFC identifier, a lone surrogate, a ``V`` with no
spelling, a key that is no ``str`` — gets no entry, warned (:func:`_read_managed`). The top
level's managed keys stay listed in provenance on
:attr:`~gebra.extraction.envelope.ExtractedFrom.managed_state_keys` (DEC-40 §4: no envelope member
retired). A managed entry is written with no warning: carrying one is ordinary substrate use.

Nothing here invokes a node, a router, a reducer or a channel; nothing opens a connection.
"""

from __future__ import annotations

import dataclasses
import types
import typing
import unicodedata
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any, Final, TypeGuard, TypeVar, cast

from langgraph.channels.any_value import AnyValue
from langgraph.channels.binop import BinaryOperatorAggregate
from langgraph.channels.ephemeral_value import EphemeralValue
from langgraph.channels.last_value import LastValue, LastValueAfterFinish
from langgraph.channels.named_barrier_value import (
    NamedBarrierValue,
    NamedBarrierValueAfterFinish,
)
from langgraph.channels.topic import Topic
from langgraph.channels.untracked_value import UntrackedValue
from langgraph.managed.base import ManagedValue
from pydantic import BaseModel
from pydantic.fields import FieldInfo

from gebra.extraction.base import holds_lone_surrogate, type_identity
from gebra.extraction.warnings import ExtractionWarning, ExtractionWarningCode
from gebra.ir.models import StateField
from gebra.naming import class_identity

if TYPE_CHECKING:
    from langgraph.graph.state import StateGraph

__all__ = [
    "UNREPRESENTABLE_REDUCER",
    "UNREPRESENTABLE_TYPE",
    "StateReading",
    "read_state",
]

#: The ``type`` a state key carries when its declared type has no rendered spelling.
#:
#: A marker rather than a dropped key: Σ membership is what P-03/P-04 quantify over (§2.3
#: "MUST ⊆ keys(``state``)"), so omitting the key would report "no such key" for a key the
#: schema declares. IR-SPEC §2.2 makes types "opaque declared strings in 1.0; no type algebra
#: is normatively imposed on them", so a marker is admitted content rather than a shape
#: violation. The ``:`` is what makes it collision-proof — :func:`_type_name` emits none.
UNREPRESENTABLE_TYPE: Final = "type:unrepresentable"

#: The ``reducer`` a merge channel carries when its declared function has no rendered name.
#:
#: Emitted rather than omitted for the reason the empty ``retry_on`` is emitted rather than
#: omitted (§3, DEC-18): the absent form is a positive claim. "No ``reducer``" is what P-09
#: reads as an unreduced shared write — an ERROR grade for a ``send`` template (IR-SPEC
#: §2.4) — so an unnameable reducer must not be spelled as an absent one.
UNREPRESENTABLE_REDUCER: Final = "reducer:unrepresentable"

#: How deep :func:`_type_name` descends into a parameterized type before giving up.
#:
#: Far above anything a state annotation carries; it exists so a pathologically nested (or
#: self-referential) alias yields the marker rather than a :class:`RecursionError` out of
#: ``gebra.extract()``.
_MAX_TYPE_DEPTH: Final = 12

#: The channel classes this path reads a ``ValueType`` off, by **exact** type.
#:
#: ``BaseChannel.ValueType`` is an abstract property: on a user-written subclass it is
#: arbitrary code, which §1 rule 3's closed operation list does not admit. These are
#: langgraph's own, whose implementations return the stored annotation. Exact type rather
#: than ``isinstance``, because a subclass of ``LastValue`` that overrides the property is
#: precisely the case the closure exists to exclude.
_STOCK_CHANNELS: Final[frozenset[type]] = frozenset(
    {
        LastValue,
        LastValueAfterFinish,
        BinaryOperatorAggregate,
        EphemeralValue,
        UntrackedValue,
        AnyValue,
        Topic,
        NamedBarrierValue,
        NamedBarrierValueAfterFinish,
    }
)

#: The two channel classes whose semantics ir 1.0 carries exactly.
#:
#: ``LastValue`` is "no reducer" and ``BinaryOperatorAggregate`` is "this reducer" — between
#: them they are the whole of what a ``state`` value can say about merging (§2.2). Every
#: other channel means something ir 1.0 has no slot for (topic accumulation, barrier
#: arrival, ephemerality), so it takes an ``unsupported-construct`` naming what was dropped
#: — §8's row covers exactly this ("a supported object contains a construct extraction
#: cannot map", with the beta ``DeltaChannel`` named in terms).
_CARRIED_CHANNELS: Final[frozenset[type]] = frozenset({LastValue, BinaryOperatorAggregate})

#: The value type of a name → value mapping :func:`_by_copy` builds.
_V = TypeVar("_V")

#: ``typing.Union`` and the PEP 604 ``|`` form, which are distinct objects for ``get_origin``.
_UNION_ORIGINS: Final = (typing.Union, types.UnionType)

#: The types an annotation :func:`_type_name` spells can have: a class (whatever its metaclass),
#: a string, or one of the interpreter's and typing's alias classes. Anything else is decided
#: unspellable on its type alone (DEC-40 §4 tripwire (vii)), before any ``isinstance`` — which
#: ``typing.get_origin`` runs, and which reads an object's ``__class__`` through its own
#: attribute access — could ask the object anything.
_RENDERABLE: Final[tuple[type, ...]] = (
    type,
    str,
    types.GenericAlias,
    types.UnionType,
    typing._BaseGenericAlias,  # type: ignore[attr-defined]  # typing's own alias base
    typing.ForwardRef,
)

#: ``type``'s own descriptors for a class's MRO and its own namespace, and the namespace proxy's
#: unbound ``items`` (DEC-40 §3.4, the DEC-38 pattern): applying them runs no hook of the class
#: or of its metaclass.
_MRO: Final = type.__dict__["__mro__"]
_NAMESPACE: Final = type.__dict__["__dict__"]
_PROXY_ITEMS: Final = types.MappingProxyType.items

#: The class of a parameterized alias such as ``ManagedValue[int]``, taken from one typing builds.
_GENERIC_ALIAS: Final[type] = type(typing.List[int])  # noqa: UP006 - typing's own alias class

#: The namespace key a class subscripted from a generic base records its bases under.
_ORIG_BASES: Final = "__orig_bases__"

#: The two function types whose ``__module__``/``__qualname__`` are read unbound, each keyed
#: to the type that carries its own descriptors — ``FunctionType``'s do not work on a builtin.
_FUNCTION_TYPES: Final[Mapping[type, type]] = {
    types.FunctionType: types.FunctionType,
    types.BuiltinFunctionType: types.BuiltinFunctionType,
}

#: The scalar types a ``Literal`` member may be for the literal to be rendered.
#:
#: Exact types only, and rendered through their own ``repr`` — ``str``/``int``/``bool``'s,
#: never a user subclass's. A ``Literal`` over anything else (an enum member, an object) has
#: no spelling this path will invent, so the whole annotation takes the marker.
_LITERAL_SCALARS: Final[tuple[type, ...]] = (bool, int, str)


@dataclass(frozen=True)
class StateReading:
    """One pass over a builder's state schema — Σ, its provenance, and what it could not map.

    Attributes:
        state: The IR ``state`` block in canonical representation (IR-SPEC §6.3: a value
            carrying no ``reducer``, no ``optional`` and no ``managed`` flag is already
            collapsed to its bare type-name string), or ``None`` when it would hold no entry —
            the schema declares no
            key, or every key it declares is one this reading writes in no form (DEC-43 §3.3:
            an empty Σ is written as no ``state`` member). ``None`` rather than ``{}`` because
            canonical form **preserves** an empty object, so ``state: {}`` would be the
            positive claim "Σ is empty" and reach ``graph_version`` as one.
        managed: The managed-value keys of ``builder.managed`` that are ``str`` instances, each
            as its exact ``str`` copy, in declaration order — the provenance record
            ``managed_state_keys`` (DEC-40 §3.4: the top level's list, kept).
        warnings: The ``unsupported-construct`` records for what Σ could not carry.
    """

    state: dict[str, str | StateField] | None
    managed: tuple[str, ...]
    warnings: tuple[ExtractionWarning, ...]


@dataclass
class _Collector:
    """The mutable half of one pass — kept out of :class:`StateReading`, which is a value."""

    state: dict[str, str | StateField] = field(default_factory=dict)
    warnings: list[ExtractionWarning] = field(default_factory=list)

    def warn(self, construct: str, why: str, *, key: str, ir_partial: bool, **more: Any) -> None:
        """Record one ``unsupported-construct`` carrying its §8 row's four facts.

        The location is the state key rather than a node or an edge: §8's row asks for "the
        location (node/edge)" of the construct, and a state key is neither — naming the key
        is the honest answer to the same question.
        """
        self.record(construct, why, location={"state_key": key}, ir_partial=ir_partial, **more)

    def record(
        self,
        construct: str,
        why: str,
        *,
        location: Mapping[str, Any],
        ir_partial: bool,
        **more: Any,
    ) -> None:
        """One ``unsupported-construct`` at any location — a key, or a mapping of the builder."""
        self.warnings.append(
            ExtractionWarning(
                code=ExtractionWarningCode.UNSUPPORTED_CONSTRUCT,
                message=f"{construct}: {why}",
                detail={
                    "construct": construct,
                    "location": dict(location),
                    "why": why,
                    "ir_partial": ir_partial,
                    **more,
                },
            )
        )


def read_state(builder: StateGraph[Any]) -> StateReading:
    """Read Σ off an uncompiled builder — INTROSPECTION-SPEC §3's ``state`` row.

    The row maps ``.channels``/state schema, the resolved type hints and
    ``Annotated[T, reducer]`` onto "key → ``{type, reducer?, optional?}``", with
    ``optional: true`` for graph-input/defaulted keys. All three §7.1 sources are static and
    already on the builder, so nothing is evaluated, called or compiled here.

    Args:
        builder: The ``StateGraph`` §3 applies to.

    Returns:
        The reading: Σ in canonical representation, the managed keys for provenance, and one
        ``unsupported-construct`` per value the block could not carry.
    """
    collector = _Collector()
    optional_keys = _optional_keys(builder)
    # Each mapping read once, here, and handed to every reading of it: the channel reading, the
    # comparison with the managed values and the provenance list.
    channels = getattr(builder, "channels", None)
    managed = getattr(builder, "managed", None)
    seen: dict[str, str] = {}
    for held, channel in _channel_members(channels):
        if not issubclass(type(held), str):
            # DEC-50 §3.9's channel half: no Σ key can name it, so no entry; named by its type.
            _not_a_string(collector, "builder.channels", type_identity(held))
            continue
        # The key's characters as an exact `str` (DEC-46 §3.3's copy): every test, set, mapping
        # and message below holds the copy, so no method of a `str` subclass runs (EX-40).
        declared_key = str.__str__(cast(str, held))
        key = unicodedata.normalize("NFC", declared_key)
        if holds_lone_surrogate(key):
            # A key canonical form cannot serialize is a key no IR can carry: §6.1 step 6
            # emits UTF-8 and a surrogate code point is not a Unicode scalar value, so
            # emitting it would produce a document that exists and raises the moment anyone
            # asks it for a `graph_version` — extraction total in name only. Dropped, warned,
            # and the IR is honestly partial at that key (DEC-50 §3.3: the test reads the
            # copy's code points and asks no codec).
            collector.warn(
                "state-key-unserializable",
                f"the declared key {declared_key!r} holds a code point that is not a Unicode "
                "scalar value, so no canonical serialization of it exists and the key has no "
                "ir 1.0 form",
                key=key,
                ir_partial=True,
            )
            continue
        if key in seen:
            # Two declared keys with one canonical spelling. Overwriting would drop a key
            # from Σ in silence; §6.3 puts state keys in the NFC identifier role, so the
            # spellings *are* one key downstream and no ir 1.0 form distinguishes them.
            collector.warn(
                "state-key-collision",
                f"the declared keys {seen[key]!r} and {declared_key!r} normalize to one NFC "
                f"identifier {key!r}; ir 1.0 has one state entry per key, so the first "
                "declaration is kept and this one is dropped",
                key=key,
                ir_partial=True,
            )
            continue
        seen[key] = declared_key
        collector.state[key] = _value(
            channel, key=key, optional=key in optional_keys, collector=collector
        )
    _read_managed(managed, channels, collector)
    return StateReading(
        state=collector.state or None,
        managed=_managed_keys(managed),
        warnings=tuple(collector.warnings),
    )


# ── The managed values (DEC-40 §3.4; DEC-46; DEC-50 §3.2–§3.4, §3.9) ─────────────────────


@dataclass(frozen=True)
class _Comparison:
    """DEC-46 §3.3's comparison of ``builder.managed`` with ``builder.channels``, complete before
    any manager's ``V`` is read.

    Attributes:
        plain: The channel keys that are ``str`` instances, by NFC identifier: each one's exact
            ``str`` copies, in declaration order.
        managed: The managed keys that are ``str`` instances, by NFC identifier, in declaration
            order: each one's exact copy beside its manager, which the comparison never reads.
        foreign: The managed keys that are no ``str``, each named by its type's identity
            (DEC-50 §3.9) — the key itself is not kept.
    """

    plain: dict[str, list[str]]
    managed: dict[str, list[tuple[str, object]]]
    foreign: tuple[str, ...]


def _read_managed(managed: object, channels: object, collector: _Collector) -> None:
    """``builder.managed`` → the managed Σ entries ``{type: V, managed: true}`` (§3 ``.channels``).

    From ``ir_version`` 1.2 (DEC-40 §3.4) a managed key the builder holds as no channel is the Σ
    entry ``{type: <the manager's value parameter V>, managed: true}`` — no ``optional``, no
    ``reducer``. What comes first is DEC-46 §3.3's comparison of the two mappings
    (:func:`_compare`), complete before any ``V`` is read; then, per NFC identifier:

    * held as a channel too (DEC-46's shape): no managed entry — the channel reading's plain
      entry stands, or none where it wrote none — ``V`` not read, one
      ``state-key-managed-and-channel`` naming the key and its spellings;
    * holding a lone surrogate (DEC-50 §3.3): no entry, its manager unread, one
      ``state-key-unserializable`` — the one warning where two spellings share it, too;
    * two or more spellings (DEC-50 §3.2): no managed entry, no manager read, one
      ``state-managed-key-collision`` naming the identifier and its spellings;
    * otherwise the manager's ``V`` (:func:`_manager_value`), spelled by :func:`_managed_type`;
      with none — no ``ManagedValue[V]`` alias on the MRO, a ``V`` the renderer cannot spell, or
      a rendering holding a lone surrogate (DEC-50 §3.4) — the entry is omitted with
      ``state-type-unrepresentable``.

    A managed key that is no ``str`` gets no entry and one ``state-key-not-a-string`` (DEC-50
    §3.9). At a level whose ``builder.managed`` is no ``dict``, or is a ``dict`` holding a member
    while ``builder.channels`` is no ``dict``, no comparison is made and no managed entry is
    written, warned ``state-managed-not-compared`` (DEC-46 §3.3). The rule reads per level; the
    caller places a child level's records (DEC-48 §3.3). ``managed`` and ``channels`` are the
    builder's two mappings as :func:`read_state` read them, once each.
    """
    if not issubclass(type(managed), dict):
        _not_compared(collector, "`builder.managed` is not a dict instance")
        return
    if not _holds_a_member(cast("dict[object, object]", managed)):
        return
    if not issubclass(type(channels), dict):
        _not_compared(
            collector,
            "`builder.managed` holds a member while `builder.channels` is not a dict instance",
        )
        return
    comparison = _compare(
        cast("dict[object, object]", managed), cast("dict[object, object]", channels)
    )
    for named in comparison.foreign:
        _not_a_string(collector, "builder.managed", named)
    for identifier, held in comparison.managed.items():
        spellings = [text for text, _manager in held]
        shown = _shown(identifier)
        if identifier in comparison.plain:
            _held_both_ways(collector, shown, comparison.plain[identifier], spellings)
        elif holds_lone_surrogate(identifier):
            collector.warn(
                "state-key-unserializable",
                f"the managed key {_spelled_list(spellings)} holds a code point IR-SPEC §6.1 "
                "step 6 cannot encode, a lone surrogate, so no canonical serialization of it "
                "exists: no entry is written for it and its manager is not read",
                key=shown,
                ir_partial=True,
                spellings=[ascii(text) for text in spellings],
            )
        elif len(held) > 1:
            collector.warn(
                "state-managed-key-collision",
                f"the managed keys {_spelled_list(spellings)} normalize to one NFC identifier "
                f"{shown!r} that the builder holds as no channel; a Σ key is one identifier, "
                "so no managed entry is written for it and no manager is read — the identifier "
                "is absent from the state schema, as in ir 1.0/1.1 output",
                key=shown,
                ir_partial=True,
                spellings=[ascii(text) for text in spellings],
            )
        else:
            _write_managed(collector, identifier, held[0][1])


def _not_a_string(collector: _Collector, mapping: str, named: str) -> None:
    """DEC-50 §3.9: a key of ``mapping`` that is no ``str`` has no Σ entry — no Σ key can name it —
    and no provenance list names it; one record names it by its type's identity (``named``, read
    through ``type``'s own descriptors by :func:`~gebra.naming.type_identity`), never by the key."""
    collector.record(
        "state-key-not-a-string",
        f"a key of `{mapping}` is a {named}, which is no `str`, so no Σ key can name "
        "it: no entry is written for it and no provenance list names it",
        location={"mapping": mapping, "key_type": named},
        ir_partial=True,
    )


def _holds_a_member(mapping: dict[object, object]) -> bool:
    """Whether a ``dict`` holds a member, read through the unbound ``dict.items`` — never ``len``
    or a truth test, which a ``dict`` subclass answers with its own code (DEC-46 §3.3)."""
    for _member in dict.items(mapping):
        return True
    return False


def _compare(managed: dict[object, object], channels: dict[object, object]) -> _Comparison:
    """DEC-46 §3.3's comparison: both mappings through the unbound ``dict.items``, a key taken only
    if ``issubclass(type(key), str)``, its characters through ``str.__str__`` — an exact ``str`` —
    and the NFC forms of those copies compared. No bound method, ``len``, truth test or hashing
    probe on either mapping, no method of a key, and nothing of a manager: every set and mapping
    built here hashes exact ``str``s. A channel key that is no ``str`` is passed over; a managed one
    is named by its type's identity alone (DEC-50 §3.9)."""
    plain: dict[str, list[str]] = {}
    for key, _channel in dict.items(channels):
        if issubclass(type(key), str):
            text = str.__str__(cast(str, key))
            plain.setdefault(unicodedata.normalize("NFC", text), []).append(text)
    spelled: dict[str, list[tuple[str, object]]] = {}
    foreign: list[str] = []
    for key, manager in dict.items(managed):
        if issubclass(type(key), str):
            text = str.__str__(cast(str, key))
            spelled.setdefault(unicodedata.normalize("NFC", text), []).append((text, manager))
        else:
            foreign.append(type_identity(key))
    return _Comparison(plain=plain, managed=spelled, foreign=tuple(foreign))


def _shown(identifier: str) -> str:
    """An identifier as a record names it: itself, or — where it holds a lone surrogate, which
    the envelope could not encode — its ``ascii`` rendering, made from the exact copy."""
    return ascii(identifier) if holds_lone_surrogate(identifier) else identifier


def _spelled_list(spellings: list[str]) -> str:
    """Spellings as a message lists them: each exact copy's ``ascii`` rendering, which shows an
    NFC and an NFD spelling apart and encodes whatever the spelling holds."""
    return ", ".join(ascii(text) for text in spellings)


def _held_both_ways(
    collector: _Collector, shown: str, plain: list[str], managed: list[str]
) -> None:
    """DEC-46 §3.2: the key's channel entry stands; one warning names it and its spellings."""
    collector.warn(
        "state-key-managed-and-channel",
        f"the builder holds the key {shown!r} both as a channel ({_spelled_list(plain)}) and "
        f"as a managed value ({_spelled_list(managed)}); it is written as its channel's plain "
        "entry, or not at all where the channel reading writes none, never as a managed entry, "
        "and the manager's value type is not read",
        key=shown,
        ir_partial=True,
        spellings={
            "channel": [ascii(text) for text in plain],
            "managed": [ascii(text) for text in managed],
        },
    )


def _not_compared(collector: _Collector, why: str) -> None:
    """DEC-46 §3.3: the level writes no managed entry, warned ``state-managed-not-compared``."""
    collector.record(
        "state-managed-not-compared",
        f"{why}, so the managed values are not compared with the channels and no managed entry "
        "is written for this level; its state schema is the channel reading's, as in ir "
        "1.0/1.1 output",
        location={"mapping": "builder.managed"},
        ir_partial=True,
    )


def _write_managed(collector: _Collector, identifier: str, manager: object) -> None:
    """One managed key the builder holds as no channel: ``{type: V, managed: true}``, or omitted
    and warned where ``V`` has no spelling (DEC-40 §3.4; DEC-50 §3.4)."""
    found, value = _manager_value(manager)
    rendered = _managed_type(value) if found else None
    if rendered is None:
        named = class_identity(cast(type, manager)) if issubclass(type(manager), type) else None
        collector.warn(
            "state-type-unrepresentable",
            f"the key is a managed value whose manager{f' {named}' if named else ''} carries no "
            "`ManagedValue[V]` alias on its MRO, or whose `V` has no type-name spelling this "
            "build renders; a managed entry without its type can be neither compared nor "
            "canonicalized, so the entry is omitted and the key is absent from the state "
            "schema, as in ir 1.0/1.1 output",
            key=identifier,
            ir_partial=True,
        )
        return
    collector.state[identifier] = StateField(type=rendered, managed=True)


def _manager_value(manager: object) -> tuple[bool, object]:
    """The value parameter ``V`` of the manager's ``ManagedValue[V]`` base, read unbound.

    INTROSPECTION-SPEC §3's read, exactly (DEC-40 §3.4): the MRO through ``type``'s own
    descriptor, each class's own namespace likewise, iterated — never probed by hashing — for an
    exact-``str`` key ``'__orig_bases__'`` holding an exact ``tuple``; an entry counts iff
    ``type(entry) is typing._GenericAlias`` and its ``__origin__``, through
    ``object.__getattribute__``, is ``ManagedValue``; the first class on the MRO whose own
    namespace carries one wins, its ``V`` taken as declared. ``typing.get_origin``/``get_args``,
    attribute access on the class and ``types.get_original_bases`` are never used. ``(False,
    None)`` for a manager that is no class, or carries no such entry (a bare ``ManagedValue``
    subclass).
    """
    if not issubclass(type(manager), type):
        return False, None
    for klass in _MRO.__get__(manager):
        for name, bases in _PROXY_ITEMS(_NAMESPACE.__get__(klass)):
            if type(name) is not str or name != _ORIG_BASES or type(bases) is not tuple:
                continue
            for entry in tuple.__iter__(bases):
                if (
                    type(entry) is _GENERIC_ALIAS
                    and object.__getattribute__(entry, "__origin__") is ManagedValue
                ):
                    arguments = object.__getattribute__(entry, "__args__")
                    if type(arguments) is tuple and tuple.__len__(arguments) > 0:
                        return True, tuple.__getitem__(arguments, 0)
                    return False, None
    return False, None


def _managed_type(value: object) -> str | None:
    """A manager's ``V`` as the entry's ``type``, or ``None`` where it has no spelling.

    Rendered by :func:`_type_name`, the closed renderer a channel's declared type passes through,
    whose reads it makes and no more (DEC-40 §3.4); then, after those reads and with no second
    read of ``V``, tested on ``str.__str__`` of the rendering, taken only where
    ``issubclass(type(rendering), str)``: a rendering holding a lone surrogate — in a class's
    qualified name, or in a member of a parameterized ``V`` — is no spelling in hash scope
    (DEC-50 §3.4). The exact copy is what the entry carries.
    """
    rendered = _type_name(value, depth=0)
    if rendered is None or not issubclass(type(rendered), str):
        return None
    text = str.__str__(rendered)
    return None if holds_lone_surrogate(text) else text


def _channel_members(channels: object) -> Iterable[tuple[object, object]]:
    """``builder.channels`` — its members ``(key, channel)``, in declaration order.

    A ``dict`` instance — ``issubclass(type(channels), dict)``, a subclass included — is read only
    through the unbound ``dict.items``, as DEC-46 §3.3's comparison reads the same mapping: no
    bound method, ``len``, truth test or hashing probe, so no method a ``dict`` subclass defines
    runs, and the channel reading and the comparison read one set of members. Its keys are the
    caller's to test (EX-40). A mapping that is no ``dict`` cannot be read without its own methods:
    it is read as the reading read it before EX-40, by the ``Mapping`` test and its own bound
    ``items()`` — open, routed by EX-40 as PD-136 (DEC-46 §3.3 rules only that such a level writes
    no managed entry); any other object holds no members. Managed keys are absent from this mapping: the
    substrate splits them into ``builder.managed`` (A1 §8), which :func:`_read_managed` reads.
    """
    if issubclass(type(channels), dict):
        return dict.items(cast("dict[object, object]", channels))
    if isinstance(channels, Mapping):
        return cast("Mapping[object, object]", channels).items()
    return ()


def _managed_keys(managed: object) -> tuple[str, ...]:
    """``builder.managed`` — the managed-value keys, for the provenance record.

    Read as the comparison reads it (DEC-46 §3.3): a ``dict`` instance through the unbound
    ``dict.items``, a key taken only if ``issubclass(type(key), str)`` and as its exact
    ``str.__str__`` copy, so neither the test nor the list runs a method of a key (DEC-50 §3.9);
    a mapping that is no ``dict`` is not read, and lists none.
    """
    if not issubclass(type(managed), dict):
        return ()
    return tuple(
        str.__str__(cast(str, key))
        for key, _manager in dict.items(cast("dict[object, object]", managed))
        if issubclass(type(key), str)
    )


def _value(
    channel: Any,
    *,
    key: str,
    optional: bool,
    collector: _Collector,
) -> str | StateField:
    """One Σ entry, already in the §6.3 canonical representation.

    "A ``state`` value collapses to the bare type-name string **iff** it carries no
    ``reducer`` and no ``optional`` flag; the object form is used otherwise …
    ``gebra.extract()`` emits these collapsed forms directly." So the collapse happens here
    rather than being left to canonicalization: an extracted model is compared as a *model*
    against goldens and against other extractions, and only one of the two representations is
    the canonical one.

    ``optional`` is emitted as ``True`` or not at all. An explicit ``optional: false`` is a
    *carried* flag rather than the schema default, so it would block the collapse and change
    canonical bytes while saying exactly what absence says.
    """
    declared = _declared_type(channel, key=key, collector=collector)
    reducer = _reducer(channel, key=key, collector=collector)
    if reducer is None and not optional:
        return declared
    return StateField(type=declared, reducer=reducer, optional=optional or None)


def _declared_type(channel: Any, *, key: str, collector: _Collector) -> str:
    """The channel's declared type as an opaque type-name string (§2.2).

    Two refusals, one marker. A channel outside :data:`_STOCK_CHANNELS` is not read at all —
    its ``ValueType`` is a property a user wrote — and a stock channel whose annotation has
    no rendered spelling takes the same marker. Both are warned with the offender named by
    class identity, which reads two attributes of a *type* and calls nothing on the value
    (:func:`~gebra.naming.type_identity`).
    """
    if type(channel) not in _STOCK_CHANNELS:
        collector.warn(
            "state-channel-not-carried",
            f"the key is bound to a {type_identity(channel)}, which is not one of the channel "
            "classes this build reads a declared type off; the type is behind a property this "
            "build does not run, so it is recorded as unrepresentable",
            key=key,
            ir_partial=True,
        )
        return UNREPRESENTABLE_TYPE
    if type(channel) not in _CARRIED_CHANNELS:
        collector.warn(
            "state-channel-semantics-not-carried",
            f"the key is bound to a {type_identity(channel)}; ir 1.0 states a state value as "
            "a type with an optional declared reducer, and this channel's own merge "
            "semantics has no carrier — the type is projected and no reducer is claimed",
            key=key,
            ir_partial=True,
        )
    # Read once, and only after the class check above: the property is asked for exactly one
    # time per key, so nothing here depends on a second read answering the same way.
    declared = channel.ValueType
    rendered = _type_name(_strip_annotated(declared), depth=0)
    if rendered is None:
        collector.warn(
            "state-type-unrepresentable",
            f"the declared type is a {type_identity(declared)} with no type-name "
            "spelling this build renders; the key stays in the state schema because Σ "
            "membership is what the dataflow properties quantify over",
            key=key,
            ir_partial=True,
        )
        return UNREPRESENTABLE_TYPE
    unencodable = _unencodable_copy(rendered)
    if unencodable is not None:
        # DEC-50 §3.10: a rendering holding a lone surrogate is a type with no spelling — the
        # sentinel an unnameable channel type takes, warned, the key kept in Σ.
        collector.warn(
            "state-type-unrepresentable",
            f"the declared type renders as {unencodable!a}, which holds a code point "
            "IR-SPEC §6.1 step 6 cannot encode, a lone surrogate, so it has no spelling in hash "
            "scope; the key stays in the state schema, under the unrepresentable-type marker, "
            "because Σ membership is what the dataflow properties quantify over",
            key=key,
            ir_partial=True,
        )
        return UNREPRESENTABLE_TYPE
    return rendered


def _unencodable_copy(rendering: object) -> str | None:
    """The exact ``str`` copy of a rendering that holds a lone surrogate, or ``None``.

    DEC-50 §3.10's test for a channel's declared type and a reducer's name (as §3.4's for a
    managed value's ``V``, :func:`_managed_type`): made after the renderer's own reads, with no
    second read of the object, on ``str.__str__`` of the rendering — taken only where
    ``issubclass(type(rendering), str)``, so no method of a ``str`` subclass the rendering may be
    (a ``__qualname__`` holds one) runs — and decided on the copy's code points
    (:func:`~gebra.extraction.base.holds_lone_surrogate`), which asks no codec.
    """
    if not issubclass(type(rendering), str):
        return None
    text = str.__str__(cast(str, rendering))
    return text if holds_lone_surrogate(text) else None


def _reducer(channel: Any, *, key: str, collector: _Collector) -> str | None:
    """The declared channel-merge function (§2.2), or ``None`` when the channel declares none.

    Only ``BinaryOperatorAggregate`` carries one: it is the channel the substrate builds for
    ``Annotated[T, reducer]``, and ``.operator`` is that declared object. Every other channel
    class has no declared function to name — which is why the caller has already warned about
    the ones whose merge semantics is nonetheless not ``LastValue``'s.
    """
    if type(channel) is not BinaryOperatorAggregate:
        return None
    named = _callable_name(channel.operator)
    if named is None:
        collector.warn(
            "state-reducer-unnameable",
            f"the declared reducer is a {type_identity(channel.operator)} with no readable "
            "name; `reducer` records that a merge function is declared, so the marker is "
            "kept rather than the slot omitted — an absent reducer is the claim that the "
            "key merges by last-write",
            key=key,
            ir_partial=True,
        )
        return UNREPRESENTABLE_REDUCER
    unencodable = _unencodable_copy(named)
    if unencodable is not None:
        # DEC-50 §3.10: a rendered name holding a lone surrogate is no readable name — the
        # marker, warned, never the slot omitted.
        collector.warn(
            "state-reducer-unnameable",
            f"the declared reducer's name renders as {unencodable!a}, which holds a code "
            "point IR-SPEC §6.1 step 6 cannot encode, a lone surrogate, so it is no readable "
            "name; `reducer` records that a merge function is declared, so the marker is kept "
            "rather than the slot omitted — an absent reducer is the claim that the key merges "
            "by last-write",
            key=key,
            ir_partial=True,
        )
        return UNREPRESENTABLE_REDUCER
    return named


def _optional_keys(builder: StateGraph[Any]) -> frozenset[str]:
    """The keys §3 marks ``optional: true`` — "graph-input/defaulted keys".

    §7.1 names the builder-level sources in the same two parts as §2.2's sentence names the
    condition: ``builder.input_schema`` for "the key is graph input", and schema-default
    inspection for "or carries a default". This function is that sentence, and the pair is
    read exactly as the union it is written as.

    **What this means for a single-schema builder, stated because it is consequential.**
    ``StateGraph(S)`` leaves ``input_schema`` equal to ``S``, so *every* key of ``S`` is a
    graph input — the caller may supply any of them at invocation — and every key is
    therefore ``optional: true``. P-04 treats an optional key as written at START (§2.2), so
    on such a builder its boundary set is the whole of Σ and it has nothing to report. That
    is the honest reading of a graph whose whole state is caller-suppliable, and it is
    recoverable by the author rather than by the extractor: declaring a narrower
    ``StateGraph(S, input_schema=I)`` makes the distinction, and Σ then carries exactly the
    keys the graph really takes from outside. The alternative readings — "required in the
    input schema", "not required in the input schema" — invent a discriminator §2.2/§3/§7.1
    never mention and turn the mainstream shape into a FATAL false positive with no
    authoring remedy. Recorded as PD-021 D1, because the choice lands in canonical bytes.
    """
    optional: set[str] = set()
    for schema, members in _schemas(builder):
        keys = _member_keys(members)
        if schema is builder.input_schema:
            optional.update(keys)
        optional.update(_defaulted(schema, keys))
    return frozenset(unicodedata.normalize("NFC", key) for key in optional)


def _schemas(builder: StateGraph[Any]) -> Iterable[tuple[object, object]]:
    """``builder.schemas`` — its members, schema class → that schema's members.

    Iterated rather than looked up: a mapping keyed by *classes* is looked up by hashing the
    key, and a metaclass may define ``__hash__``/``__eq__``. The caller compares with ``is``,
    so no user code decides which schema is which. Read as the reading read it before EX-40,
    whatever its type — the ``Mapping`` test, an ``isinstance`` against an abstract class that
    reads the object's ``__class__`` through its own attribute access, and its own bound
    ``items()``, a ``dict`` subclass's included; any other object holds no members. Open: no
    frozen sentence gives ``builder.schemas`` a read form, and by the project owner's selections of
    2026-12-23 this read stays as found, routed with PD-136 (EX-40).
    """
    schemas = getattr(builder, "schemas", None)
    if isinstance(schemas, Mapping):
        return cast("Mapping[object, object]", schemas).items()
    return ()


def _member_keys(members: object) -> tuple[str, ...]:
    """One schema's member keys that are ``str`` instances, each as its exact ``str.__str__`` copy.

    The members are iterated by their own iteration, as the reading iterated them before EX-40,
    whatever their holder's type — a ``dict`` subclass's own ``__iter__`` included — with no test of
    the holder: open, routed with PD-136 (EX-40). A key met there is taken only where
    ``issubclass(type(key), str)`` — never ``isinstance``, which reads a non-``str`` key's
    ``__class__`` through its own attribute access — and as its copy, so the sets and lookups the
    caller makes hash exact ``str``s and no method of a key runs. A key that is no ``str`` is passed
    over: its Σ outcome is the channel reading's or the managed reading's (DEC-50 §3.9), and
    ``optional`` qualifies an entry it does not get.
    """
    held = cast("Iterable[object]", members)
    return tuple(str.__str__(cast(str, key)) for key in held if issubclass(type(key), str))


def _defaulted(schema: object, keys: tuple[str, ...]) -> frozenset[str]:
    """The members of ``schema`` that carry a default — the second half of §7.1's source.

    Three declaration surfaces, in the order they are asked about: a pydantic model (a field
    is defaulted iff it is not required), a dataclass (a ``default`` or a ``default_factory``
    that is not ``MISSING``), and anything else — a ``TypedDict`` among them, which has no
    defaults to carry at all. A model that answers either question by raising is read as
    "declares no defaults" rather than allowed to abort the extraction: that is the same
    posture the inference engine takes for ``model_fields``, and for the same reason —
    ``model_fields`` is a metaclass property, so what a class answers is the class's business.

    **Both mappings are caller-controlled, so nothing in them is used before its type is
    checked.** ``model_fields`` is that metaclass property and ``__dataclass_fields__`` is an
    ordinary class attribute, so what comes back is whatever the class put there — and
    ``is_required()`` is a *method call*, ``default``/``default_factory`` are attribute reads
    that a property makes executable. A member that is not a real :class:`FieldInfo` or
    :class:`dataclasses.Field` is therefore read as "not defaulted" rather than asked
    anything: the ``except`` below would otherwise be the only thing standing between a
    forged member and arbitrary code running inside ``gebra.extract()`` — and it would
    *swallow* a tripwire's own exception, which is the failure mode that would make WA-07
    unobservable here rather than merely violated.
    """
    if isinstance(schema, type) and _is_pydantic_model(schema):
        try:
            declared_fields = schema.model_fields
        except Exception:  # noqa: BLE001 - a metaclass property answers however it likes
            return frozenset()
        if type(declared_fields) is not dict:
            # Not the mapping pydantic builds. Reading a member out of it would run its own
            # `get`/`__getitem__`, and this tier's whole job is to notice a default.
            return frozenset()
        # Iterated, never probed with a key: a field name a model holds as a `str` subclass would
        # answer a lookup of the caller's exact copy with its own `__eq__` (EX-40).
        by_name = _by_copy(dict.items(cast("dict[object, object]", declared_fields)))
        return frozenset(
            key
            for key in keys
            # `isinstance` rather than an exact type, because a model layer that subclasses
            # `FieldInfo` (SQLModel does) would otherwise read as "declares no defaults" and
            # lose every `optional` flag — which lands in canonical bytes. `FieldInfo` carries
            # no custom metaclass, so the check is `type.__instancecheck__` and nothing else;
            # the *call* below stays unbound, so a subclass override cannot answer it.
            if isinstance(by_name.get(key), FieldInfo)
            and not FieldInfo.is_required(cast(FieldInfo, by_name[key]))
        )
    try:
        if not dataclasses.is_dataclass(schema):
            return frozenset()
        declared = _by_copy(
            (entry.name, entry)
            for entry in dataclasses.fields(schema)
            if type(entry) is dataclasses.Field
        )
    except Exception:  # noqa: BLE001 - `fields()` reads a class attribute a class may forge
        return frozenset()
    return frozenset(
        key
        for key in keys
        if key in declared
        and not (
            declared[key].default is dataclasses.MISSING
            and declared[key].default_factory is dataclasses.MISSING
        )
    )


def _by_copy(pairs: Iterable[tuple[object, _V]]) -> dict[str, _V]:
    """``(name, value)`` pairs as a mapping keyed by each ``str`` name's exact ``str.__str__`` copy.

    A name is taken only where ``issubclass(type(name), str)``, so a name that is a ``str``
    subclass has none of its own methods run, and the mapping built here hashes and compares exact
    ``str``s alone (EX-40); a name that is no ``str`` is passed over. Where two names share a copy
    the last pair wins, as a ``dict`` built from the pairs keeps it.
    """
    copies: dict[str, _V] = {}
    for name, value in pairs:
        if issubclass(type(name), str):
            copies[str.__str__(cast(str, name))] = value
    return copies


def _is_pydantic_model(schema: type) -> TypeGuard[type[BaseModel]]:
    """Whether ``schema`` is a pydantic model class.

    ``issubclass`` consults pydantic's own ``__subclasscheck__``, which is library code; the
    ``isinstance(schema, type)`` guard the caller applies first is what keeps a parameterized
    generic (which is not a class, and makes ``issubclass`` raise) out of here.
    """
    try:
        return issubclass(schema, BaseModel)
    except TypeError:  # pragma: no cover - the caller's `isinstance` guard covers this
        return False


def _strip_annotated(annotation: object) -> object:
    """``Annotated[T, …]`` → ``T``; anything else unchanged.

    The metadata is where the reducer lives, and the substrate has already read it into the
    channel — so for the *type* it is noise. ``typing.get_origin`` recognizes the form
    without touching the annotation's own attributes.
    """
    if typing.get_origin(annotation) is typing.Annotated:
        args = typing.get_args(annotation)
        return args[0] if args else annotation
    return annotation


def _type_name(annotation: object, *, depth: int) -> str | None:
    """A declared type as an opaque type-name string, or ``None`` when it has no spelling.

    A closed renderer rather than ``repr()``. Two reasons, and the second is the load-bearing
    one: ``repr()`` on a class runs its metaclass's ``__repr__`` — arbitrary user code, on a
    value that lands in ``graph_version`` — and the default spelling it produces
    (``<class 'pkg.mod.Thing'>``) is not a type name at all. The vocabulary here is the one
    IR-SPEC §2.2 illustrates ("``str``, ``int``, ``list``, …") extended to the parameterized
    forms an ``Annotated`` state schema is written in, and nothing else.

    None of the branches calls anything on the annotation: ``typing.get_origin``/``get_args``
    read ``__origin__``/``__args__`` off typing's own alias classes, a class is named through
    the unbound ``type.__qualname__`` accessor, and a ``Literal`` member is rendered only
    when its type is exactly ``str``/``int``/``bool``. Whether an object is spelled at all is
    decided on ``type(annotation)`` — :data:`_RENDERABLE` — before ``typing.get_origin`` runs its
    ``isinstance``, which would read an object's ``__class__`` through its own attribute access
    (DEC-40 §4 tripwire (vii)).
    """
    if depth > _MAX_TYPE_DEPTH:
        return None
    if annotation is None or annotation is types.NoneType:
        return "None"
    if annotation is typing.Any:
        return "Any"
    if not issubclass(type(annotation), _RENDERABLE):
        return None
    if issubclass(type(annotation), str):
        # An annotation the substrate left as text — a string annotation is already a
        # declared type name, and rendering it as anything else would be inventing one.
        return cast(str, annotation)
    origin = typing.get_origin(annotation)
    if origin is not None:
        return _parameterized_name(origin, typing.get_args(annotation), depth=depth)
    if issubclass(type(annotation), type):
        return _qualname(cast(type, annotation))
    return None


def _parameterized_name(origin: object, args: tuple[Any, ...], *, depth: int) -> str | None:
    """``origin[args]`` — the union, ``Literal`` and generic-alias spellings."""
    if origin in _UNION_ORIGINS:
        members = [_type_name(arg, depth=depth + 1) for arg in args]
        if not members or any(member is None for member in members):
            return None
        return " | ".join(member for member in members if member is not None)
    if origin is typing.Literal:
        members = [_literal_name(arg) for arg in args]
        if not members or any(member is None for member in members):
            return None
        return f"Literal[{', '.join(member for member in members if member is not None)}]"
    base = _type_name(origin, depth=depth + 1)
    if base is None:
        return None
    if not args:
        return base
    rendered = [_argument_name(arg, depth=depth) for arg in args]
    if any(item is None for item in rendered):
        return None
    return f"{base}[{', '.join(item for item in rendered if item is not None)}]"


def _argument_name(argument: object, *, depth: int) -> str | None:
    """One type argument — ``...`` for the ``Ellipsis`` of ``tuple[T, ...]``/``Callable``."""
    if argument is Ellipsis:
        return "..."
    if issubclass(type(argument), list):
        # `Callable[[int], str]`'s parameter list, which is an ordinary list of types — read
        # through `list`'s own iterator, so a subclass's `__iter__` does not answer.
        members = [
            _type_name(item, depth=depth + 1)
            for item in list.__iter__(cast("list[object]", argument))
        ]
        if any(member is None for member in members):
            return None
        return f"[{', '.join(member for member in members if member is not None)}]"
    return _type_name(argument, depth=depth + 1)


def _literal_name(value: object) -> str | None:
    """One ``Literal`` member, rendered through its own exact type's ``repr``.

    ``type(value) in _LITERAL_SCALARS`` rather than ``isinstance``: a ``str`` subclass
    carries its own ``__repr__``, and running it is the thing this module does not do. Every
    other member — an enum member, an object — has no spelling here, and the whole annotation
    falls to the marker rather than being rendered partly: naming an enum member means asking
    the member for its name, and half a rendered ``Literal`` would be a type name nobody
    wrote.
    """
    if value is None:
        return "None"
    if type(value) in _LITERAL_SCALARS:
        return repr(value)
    return None


def _qualname(cls: type) -> str:
    """A class's ``__qualname__``, read through the unbound accessor.

    ``cls.__qualname__`` goes through the metaclass, which may define ``__getattribute__``;
    ``type.__dict__["__qualname__"]`` is the descriptor the interpreter itself uses, so a
    metaclass cannot observe or answer the read. The fallback covers a class whose metaclass
    is not a subclass of ``type`` at all, which the descriptor refuses.
    """
    try:
        name = type.__dict__["__qualname__"].__get__(cls)
    except Exception:  # noqa: BLE001  # pragma: no cover - defensive; see below
        # Unreachable through this module: the caller has already established that the
        # object is a class (``isinstance(x, type)`` or ``type(value)``), and the descriptor
        # answers for every one of those. Kept because the alternative to a caught failure
        # here is an aborted extraction over a *name*, which no reading of §2 licenses.
        return UNREPRESENTABLE_TYPE
    return name if isinstance(name, str) else UNREPRESENTABLE_TYPE


def _module(cls: type) -> str | None:
    """A class's ``__module__``, read through the unbound accessor — the twin of :func:`_qualname`.

    Both halves of a reducer spelling land inside ``graph_version``, so both are read the same
    way: ``cls.__module__`` goes through the metaclass, which may answer or observe it, and
    this value is digest-bearing rather than message-bearing.
    """
    try:
        module = type.__dict__["__module__"].__get__(cls)
    except Exception:  # noqa: BLE001  # pragma: no cover - defensive, as in `_qualname`
        return None
    return module if isinstance(module, str) else None


def _callable_name(value: object) -> str | None:
    """A declared reducer's name as ``module.qualname``, or ``None`` when it has none.

    §2.2 illustrates the slot with ``"operator.add"`` and fixes no spelling, so this is the
    spelling chosen: the dotted path Python itself carries. Two facts about it are recorded
    rather than smoothed over (PD-021 D3): ``operator.add`` names its module ``_operator``,
    because the C accelerator is where the object comes from and nothing on the object
    remembers the alias; and a reducer defined inside a function carries a ``<locals>``
    segment. Both are deterministic and both are what Python says.

    A **function** is read through the unbound accessors of its own exact type, so nothing
    user-defined answers. Anything else callable is named by its class identity instead — an
    instance has no ``__qualname__`` of its own, and asking it for one would run its
    ``__getattr__``.
    """
    carrier = _FUNCTION_TYPES.get(type(value))
    if carrier is not None:
        module = carrier.__dict__["__module__"].__get__(value)
        qualname = carrier.__dict__["__qualname__"].__get__(value)
        if isinstance(qualname, str):
            return f"{module}.{qualname}" if isinstance(module, str) else qualname
        return None  # pragma: no cover - a function always carries a string qualname
    if not callable(value):
        # Not a merge function at all. The substrate types the metadata `Callable`, so this
        # is a declaration outside its own contract; naming it would claim it is a reducer.
        return None
    cls = type(value)
    module = _module(cls)
    qualname = _qualname(cls)
    if qualname == UNREPRESENTABLE_TYPE:  # pragma: no cover - covered by `_qualname`'s own
        return None
    return f"{module}.{qualname}" if isinstance(module, str) else qualname
