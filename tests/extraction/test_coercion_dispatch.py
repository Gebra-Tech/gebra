"""Coercion K reads a value by its own type, and an ``Enum`` member by its stored value (EX-29).

INTROSPECTION-SPEC §7.4 (d) makes K "total; first match wins; unbound built-in accessors only",
and (c) reads each model field "through the coercion K", omitting ``None``- and
``SecretStr``-valued members. DEC-38 §3.11 recorded where the build fell short of that and how it
is closed: K's dispatch tested ``isinstance(value, bool)`` and ``isinstance(value, SecretStr)``
ahead of its enum arm, and a failing ``isinstance`` reads ``__class__`` through the value's own
attribute access; its enum arm then read the member through ``enum.Enum``'s ``value`` getter,
whose body evaluates ``self._value_`` through the same access. The fix is the
``issubclass(type(value), …)`` dispatch together with DEC-38 §3.1's instance-dictionary read.
DEC-51 §3.4 adds that K's member test — ``digests._omitted``, called for a model's fields, a
mapping's members and a binding's ``kwargs`` — is K's dispatch too, so the same form reaches it
from each of its three callers, and a value whose ``__class__`` raises is then K's "anything
else": the marker naming its class.

What is under test, each claim with its recorder's control in the same test:

1. DEC-51 §3.4: a stock model whose ``metadata`` holds a value whose ``__class__`` raises —
   directly, inside the mapping, and in a binding's ``kwargs`` — extracts, and its
   ``config_digest`` and ``graph_version`` equal those of a twin holding a plain object of a
   class with the same identity; nothing of the value is read through its own access.
2. A hostile ``Enum`` member (a recording ``__getattribute__``, class-body ``value`` and ``name``
   properties, raising renderings) digests as its stored value — the twin holding that value as
   a plain string or mapping has the same ``config_digest`` and ``graph_version`` — with zero
   reads recorded across ``graph_version()``.
3. Each K arm, at each caller, reads a recording subclass of its class by type, and what it
   gives is of the built-in types themselves; a value that claims a class through ``__class__``,
   or an ``int`` whose class lists ``bool`` among its bases, is read as what it is; and a member's
   value is what its own dictionary stores under an exact-``str`` ``'_value_'`` key — a member with
   none is the marker naming its class (DEC-52 §3.1, §3.2). Four shapes are pinned here; the
   others the ruling was measured over are in ``test_enum_member_values.py``.

The tree before EX-29 fails every test here that runs, but the planted-``dict`` case, which it
already read as stored without running the dictionary's methods, and the recorders' own controls,
which read nothing through K (the card's red half; the planning record PD-142 cites it). The one
skipped, on CPython 3.10 and 3.11, needs a class those interpreters refuse to make.
The recorders — every ``__getattribute__`` recorder, ``ClassRaiser``'s
``__class__``, the recording subclasses' watched hooks and the ``Enum`` shapes' hooks — log into
``sentinel_digests.TRIPPED`` only while armed, so building the fixtures reads through them
freely; ``RecordingMember``'s class-body ``value`` and ``name`` and the renderings of
``RecordingMember`` and ``ClassRaiser`` raise whenever reached, and building reaches none of them.
"""

from __future__ import annotations

import enum
from collections.abc import Callable, Iterator
from typing import Any

import pytest
from langchain_core.language_models.fake_chat_models import FakeListChatModel
from langchain_core.runnables import RunnableLambda
from pydantic import SecretStr

import gebra
from gebra.extraction import ExtractionEnvelope
from gebra.extraction.digests import UNREPRESENTABLE, coerce, config_form, digests_for
from tests.sample_workflows import sentinel_digests as sd
from tests.sample_workflows.sentinel_digests import DigestSentinelError


@pytest.fixture(autouse=True)
def _clean_log() -> Iterator[None]:
    """Every test starts and ends with an empty log and the recorders off."""
    sd.TRIPPED.clear()
    sd.RECORDING.on = False
    yield
    sd.RECORDING.on = False
    sd.TRIPPED.clear()


@pytest.fixture
def _stock_model_armed(monkeypatch: pytest.MonkeyPatch) -> None:
    """The stock chat model's execution entry points raise, after recording, if anything runs them."""
    for name in ("_call", "_stream", "_astream", "invoke", "ainvoke", "stream", "batch"):
        if hasattr(FakeListChatModel, name):
            monkeypatch.setattr(FakeListChatModel, name, _raiser(f"FakeListChatModel.{name}"))


def _raiser(what: str) -> Callable[..., Any]:
    def raiser(*args: Any, **kwargs: Any) -> Any:
        return sd._trip(what)

    return raiser


def _body(value: Any) -> Any:
    """A node body that must never run."""
    return sd._trip("node body")


def _config_digest_of(envelope: ExtractionEnvelope) -> str | None:
    """The one ``config_digest`` the chain's model node carries."""
    found = [
        node.annotations.config_digest
        for node in envelope.ir.nodes
        if node.annotations is not None and node.annotations.config_digest is not None
    ]
    assert len(found) == 1, found
    return found[0]


def _twin_class() -> type:
    """A plain class whose identity is :class:`sentinel_digests.ClassRaiser`'s.

    K's marker names a class by its top-level package and its qualified name, so an ordinary
    object of this class digests exactly as the raiser must — without a ``__class__`` of its own
    or any recording.
    """
    return type("ClassRaiser", (), {"__module__": "tests.twin", "__qualname__": "ClassRaiser"})


_MARKER = {UNREPRESENTABLE: "tests:ClassRaiser"}

# ── 1. DEC-51 §3.4: a value whose `__class__` raises, at each of the member test's callers ────


def _holding(position: str, value: Any) -> tuple[Any, Callable[[], dict[str, Any] | None]]:
    """A chain over a stock chat model holding ``value`` at ``position``, and C's reader."""
    if position == "metadata":
        model = FakeListChatModel(responses=["x"])
        model.__dict__["metadata"] = value  # held directly, as DEC-51 §5 row 17 measured it
        return RunnableLambda(_body) | model, lambda: config_form(model)
    if position == "metadata-mapping":
        model = FakeListChatModel(responses=["x"], metadata={"held": value})
        return RunnableLambda(_body) | model, lambda: config_form(model)
    model = FakeListChatModel(responses=["x"])
    binding = model.bind(held=value)
    return RunnableLambda(_body) | binding, lambda: config_form(model, (binding,))


def _where(position: str, form: dict[str, Any]) -> Any:
    """Where in C the held value lands, by position."""
    if position == "metadata":
        return form["params"]["metadata"]
    if position == "metadata-mapping":
        return form["params"]["metadata"]["held"]
    return form["bound"]["held"]


@pytest.mark.usefixtures("_stock_model_armed")
@pytest.mark.parametrize("position", ["metadata", "metadata-mapping", "binding-kwargs"])
def test_a_value_whose_class_raises_digests_as_its_class_marker_from_each_caller(
    position: str,
) -> None:
    """DEC-51 §3.4's box, at each of ``digests._omitted``'s three callers.

    The tree before EX-29 raised the value's exception out of ``gebra.extract()`` from
    ``digests._omitted`` at all three (DEC-51 §5 row 17 measured the first two). Read by type,
    the value meets no arm before the last and is the marker naming its class; the digest and the
    version equal a same-identity twin's, so nothing else about the document moved either.
    """
    raiser = sd.ClassRaiser()
    chain, form_of = _holding(position, raiser)
    twin_chain, twin_form_of = _holding(position, _twin_class()())

    with sd.recorders_armed():
        envelope = gebra.extract(chain)
        version = envelope.graph_version()
        form = form_of()
    twin = gebra.extract(twin_chain)

    assert sd.TRIPPED == []
    assert form is not None
    assert _where(position, form) == _MARKER
    assert twin_form_of() == form
    assert _config_digest_of(envelope) == _config_digest_of(twin)
    assert version == twin.graph_version()

    # The controls, in the same test: armed, the raiser logs a read through its own access, and
    # its `__class__` raises — the read an `isinstance` test makes when the type check fails; and
    # the stock model's entry points, patched to raise, do raise.
    with sd.recorders_armed():
        assert getattr(raiser, "anything", "absent") == "absent"
        with pytest.raises(DigestSentinelError):
            isinstance(raiser, int)
    with pytest.raises(DigestSentinelError):
        FakeListChatModel(responses=["x"]).invoke("x")
    assert sd.TRIPPED == [
        "ClassRaiser.__getattribute__:anything",
        "ClassRaiser.__getattribute__:__class__",
        "ClassRaiser.__class__",
        "FakeListChatModel.invoke",
    ]


# ── 2. the hostile Enum member, across graph_version() ───────────────────────────────────────


def _model_holding(position: str, value: Any) -> tuple[Any, Any, tuple[Any, ...]]:
    """A chain over an armed model holding ``value`` at ``position``; the model; its bindings."""
    if position == "field":
        model = sd.ArmedChatModel(mode=value)
        return RunnableLambda(_body) | model, model, ()
    if position == "mapping":
        model = sd.ArmedChatModel(mode={"member": value})
        return RunnableLambda(_body) | model, model, ()
    if position == "list":
        model = sd.ArmedChatModel(mode=[value])
        return RunnableLambda(_body) | model, model, ()
    if position == "set":
        model = sd.ArmedChatModel(mode=frozenset({value}))
        return RunnableLambda(_body) | model, model, ()
    model = sd.ArmedChatModel()
    binding = model.bind(member=value)
    return RunnableLambda(_body) | binding, model, (binding,)


#: Each position a model can hold the member at, for each of its two members — but a set: the
#: mapping-valued member's twin, a mapping, is unhashable, so only the string-valued member has
#: a frozenset twin.
_HOSTILE_CASES = [
    pytest.param(position, member, stored, id=f"{label}-{position}")
    for label, member, stored in (
        ("str-valued", sd.RecordingMember.TOOL, "tool"),
        ("mapping-valued", sd.RecordingMember.RICH, {"depth": 3}),
    )
    for position in ("field", "mapping", "list", "set", "binding-kwargs")
    if not (position == "set" and label == "mapping-valued")
]


@pytest.mark.parametrize(("position", "member", "stored"), _HOSTILE_CASES)
def test_a_hostile_member_digests_as_its_stored_value_with_no_read(
    position: str, member: Any, stored: Any
) -> None:
    """The card's first box: zero recorded reads across ``graph_version()``.

    The member records every read through its own access, its class body answers ``value`` and
    ``name`` with properties that raise, and its renderings raise. K reads its stored value off
    its own instance dictionary; the twin holding that value itself — a plain string, or a
    mapping — has the same digest and the same version, so the member digests exactly as its
    value does: (d) rule 4's ``K(value)``.
    """
    chain, model, bindings = _model_holding(position, member)
    twin_chain, twin_model, twin_bindings = _model_holding(position, stored)

    with sd.recorders_armed():
        envelope = gebra.extract(chain)
        version = envelope.graph_version()
        form = config_form(model, bindings)
    twin = gebra.extract(twin_chain)

    assert sd.TRIPPED == []
    assert form == config_form(twin_model, twin_bindings)
    assert _config_digest_of(envelope) == _config_digest_of(twin)
    assert version == twin.graph_version()

    # The control, in the same test: armed, the member logs a read through its own access, its
    # class-body `value` raises, and so does its rendering.
    with sd.recorders_armed():
        assert getattr(member, "anything", "absent") == "absent"
        with pytest.raises(DigestSentinelError):
            member.value  # noqa: B018 - the read is the point
        with pytest.raises(DigestSentinelError):
            str(member)
    assert sd.TRIPPED == [
        "RecordingMember.__getattribute__:anything",
        "RecordingMember.__getattribute__:value",
        "RecordingMember.value",
        "RecordingMember.__str__",
    ]


# ── 3. each arm by type; claimants; the member's stored value ────────────────────────────────

#: A recording subclass of each of K's classes, beside an exact value it must read like. ``bool``
#: admits no subclass; its row here is an ``int`` subclass that lists ``bool`` among its bases,
#: where the interpreter makes one (``sd.LISTS_BOOL``).
_SUBCLASSES: dict[str, tuple[Callable[[], Any], Any]] = {
    "bool": (lambda: sd.RecordingBool(5), 5),
    "secret": (lambda: sd.RecordingSecret("sk"), None),
    "int": (lambda: sd.RecordingInt(42), 42),
    "float": (lambda: sd.RecordingFloat(0.5), 0.5),
    "str": (lambda: sd.RecordingStr("hello"), "hello"),
    "bytes": (lambda: sd.RecordingBytes(b"ab"), b"ab"),
    "bytearray": (lambda: sd.RecordingBytearray(b"ab"), bytearray(b"ab")),
    "dict": (lambda: sd.RecordingDict({"b": 1}), {"b": 1}),
    "list": (lambda: sd.RecordingList(["b"]), ["b"]),
    "tuple": (lambda: sd.RecordingTuple(("b",)), ("b",)),
    "set": (lambda: sd.RecordingSet({"b"}), {"b"}),
    "frozenset": (lambda: sd.RecordingFrozenset({"b"}), frozenset({"b"})),
}


def _at_each_caller(value: Any) -> Callable[[], dict[str, Any]]:
    """The reads of ``value`` held by a model as a field, as a mapping's member and in a
    binding's ``kwargs`` — the three callers of K's member test — plus K of the value itself, and
    the digest over all of them, which serializes what K gave.

    The model and the binding are built here, before any recorder is armed; the returned call
    makes only the reads under test.
    """
    model = sd.ArmedChatModel(mode=value, plumbing={"held": value})
    binding = model.bind(held=value)
    return lambda: {
        "coerce": coerce(value),
        "form": config_form(model, (binding,)),
        "digest": digests_for("n", model, bindings=(binding,)).config,
    }


@pytest.mark.parametrize("kind", sorted(_SUBCLASSES))
def test_each_arm_reads_a_recording_subclass_of_its_class_by_type(kind: str) -> None:
    """Each arm, at each caller, dispatches on ``type(value)`` and reads through unbound accessors.

    Before EX-29 every ``isinstance`` test ahead of a value's own arm read its ``__class__``
    through its access (three for an ``int`` subclass, sixteen for a ``frozenset`` one, in
    ``coerce`` alone), and the container arm's inner tests read it again. A ``SecretStr``
    subclass is omitted at the three callers as the exact class is, and is the ``"secret"``
    marker on its own. What K gives holds no object of the subclass, so nothing of the author's is
    left for the serializer to compare or render.
    """
    build, exact = _SUBCLASSES[kind]
    value = build()
    expected = _at_each_caller(SecretStr("sk") if exact is None else exact)()
    reads = _at_each_caller(value)

    with sd.recorders_armed():
        found = reads()

    assert sd.TRIPPED == []
    assert found == expected
    assert sd.of_the_built_in_types(found)

    # The controls, in the same test: armed, a read through the value's own access is logged,
    # and a protocol call — which reaches a watched hook without passing `__getattribute__` —
    # raises from that hook.
    label = f"Recording{kind.capitalize()}"
    with sd.recorders_armed():
        assert getattr(value, "anything", "absent") == "absent"
        with pytest.raises(DigestSentinelError):
            format(value, "")
    assert sd.TRIPPED == [f"{label}.__getattribute__:anything", f"{label}.__format__"]


#: The hooks a recording subclass watches, by name: one dropped from the fixture's list would be
#: dropped from the control below with it, and nothing else here would say so.
_WATCHED = """
    __str__ __repr__ __format__ __bool__ __len__ __iter__ __index__ __int__ __float__
    __eq__ __ne__ __lt__ __le__ __gt__ __ge__ __hash__ __getitem__ __contains__
    items keys values get encode get_secret_value
"""


@pytest.mark.parametrize("kind", sorted(_SUBCLASSES))
def test_every_hook_of_a_recording_subclass_is_its_own_recorder(kind: str) -> None:
    """The control of the test above, hook by hook: armed, each one planted records and raises.

    Which hooks a subclass carries is its base's to say, so what is asked is that the class body
    holds one for each watched name the base answers — ``None``, as ``bytearray`` gives for
    ``__hash__``, is no answer — and that calling it on the value names it.
    """
    assert list(sd._WATCHED_HOOKS) == _WATCHED.split()
    value = _SUBCLASSES[kind][0]()
    label = f"Recording{kind.capitalize()}"
    body = vars(type(value))
    planted = [hook for hook in sd._WATCHED_HOOKS if body.get(hook) is not None]
    base = type(value).__base__
    assert planted == [hook for hook in sd._WATCHED_HOOKS if getattr(base, hook, None) is not None]
    assert {"__str__", "__repr__", "__format__", "__eq__", "__ge__"} <= set(planted)

    for hook in planted:
        sd.TRIPPED.clear()
        with sd.recorders_armed(), pytest.raises(DigestSentinelError):
            getattr(value, hook)()
        assert sd.TRIPPED == [f"{label}.__getattribute__:{hook}", f"{label}.{hook}"]


def test_a_class_that_lists_bool_among_its_bases_does_not_take_bools_row() -> None:
    """``bool`` → itself is the row that hands a value on, so it takes ``bool`` and nothing else.

    The ``mro()`` of an ``int`` subclass's metaclass can list ``bool``, and ``issubclass`` — like
    the ``isinstance`` of before — then calls the class one. Handed on, the value was rendered by
    the serializer through its own ``__str__``. The arms after that row read it: as the integer it
    holds, or its range's marker; and where the bases it lists leave ``int`` out as well, as its
    class's marker, where the serializer refused it with a ``TypeError``. An ``Enum`` class can list
    ``bool`` so too: two rows of ``enum_member_shapes.py`` are of such a class.
    """
    if not sd.LISTS_BOOL:
        pytest.skip("this interpreter refuses a class whose mro() lists bool")

    class ListsBoolAlone(type):
        def mro(cls) -> list[type]:
            return [cls, bool, object]

    class Alone(int, metaclass=ListsBoolAlone):
        pass

    value = sd.RecordingBool(5)
    assert issubclass(type(value), bool) and isinstance(value, bool)
    assert issubclass(Alone, bool) and not issubclass(Alone, int)

    with sd.recorders_armed():
        found = [coerce(value), coerce(sd.RecordingBool(2**53)), coerce(-1)]

    assert sd.TRIPPED == []
    assert found == [5, {UNREPRESENTABLE: "int:i-json-range"}, -1]
    assert sd.of_the_built_in_types(found)
    assert coerce(Alone(5)) == {UNREPRESENTABLE: f"tests:{Alone.__qualname__}"}
    assert coerce(True) is True and coerce(False) is False

    # The controls: the rendering the serializer made, and the comparisons of the range test.
    controls: list[tuple[str, Callable[[], object]]] = [
        ("RecordingBool.__str__", lambda: str(value)),
        ("RecordingBool.__ge__", lambda: 0 <= value),
        ("RecordingBool.__le__", lambda: 9 >= value),
    ]
    for fires, read in controls:
        sd.TRIPPED.clear()
        with sd.recorders_armed(), pytest.raises(DigestSentinelError):
            read()
        assert sd.TRIPPED == [fires]


@pytest.mark.parametrize(
    ("claimant", "claimed"),
    [
        (sd.ClaimsBool, bool),
        (sd.ClaimsSecret, SecretStr),
        (sd.ClaimsInt, int),
        (sd.ClaimsEnum, sd.Flavour),
    ],
    ids=["bool", "secret", "int", "enum"],
)
def test_a_value_claiming_a_class_is_read_as_its_own_class(claimant: type, claimed: type) -> None:
    """A ``__class__`` that claims one of K's classes decides nothing.

    Before EX-29 K handed a claimant of ``bool`` on as itself, omitted a claimant of
    ``SecretStr`` at the three callers, and raised for a claimant of ``int`` or of an ``Enum``
    class. Read by type, each is the marker naming its own class, at each caller.
    """
    value = claimant()
    marker = {UNREPRESENTABLE: f"tests:{claimant.__qualname__}"}
    reads = _at_each_caller(value)

    with sd.recorders_armed():
        found = reads()

    assert sd.TRIPPED == []
    assert found["coerce"] == marker
    assert found["form"]["params"]["mode"] == marker
    assert found["form"]["params"]["plumbing"] == {"held": marker}
    assert found["form"]["bound"] == {"held": marker}
    assert sd.of_the_built_in_types(found)

    # The control: the claim is live — `isinstance` believes it — and the read it makes is
    # logged through the value's own access.
    with sd.recorders_armed():
        assert isinstance(value, claimed)
    assert sd.TRIPPED == [f"{claimant.__qualname__}.__getattribute__:__class__"]


@pytest.mark.parametrize(
    ("member", "expected", "answer", "control", "fired"),
    [
        (
            sd.MixinShadowed.A,
            {UNREPRESENTABLE: "tests:MixinShadowed"},
            "shadow",
            lambda member: member._value_,
            "_ShadowingValueBase._value_",
        ),
        (
            sd.ClassShadowed.A,
            "stored",
            "shadow",
            lambda member: member._value_,
            "ClassShadowed._value_",
        ),
        (
            sd.KeyPlanted.A,
            {UNREPRESENTABLE: "tests:KeyPlanted"},
            "stored",
            lambda member: vars(member).get("_value_"),
            "PlantedKey.__eq__",
        ),
        (
            sd.DictPlanted.A,
            "stored",
            "stored",
            lambda member: vars(member).items(),
            "PlantedDict.items",
        ),
    ],
    ids=["mixin-shadowed", "class-shadowed", "planted-key", "planted-dict"],
)
def test_a_members_value_is_what_the_machinery_stored(
    member: enum.Enum, expected: Any, answer: Any, control: Callable[[Any], Any], fired: str
) -> None:
    """K reads the value under an exact-``str`` ``'_value_'`` key of the member's own dictionary.

    Where a ``_value_`` property answers the member's ``value`` (a mixin base's, or one set on the
    class after creation) the property is not run: a stored value is read where the machinery
    wrote one. A member with none — the base's property answered the machinery's ``hasattr``
    test, so it wrote none — is the marker naming its class (DEC-52 §3.2). A planted
    ``str``-subclass key is not compared (that would run its ``__eq__``), so what stands under it
    is no value K reads, and that member is its class's marker too; a planted ``dict`` subclass
    is read through ``dict.items`` and its own methods never run. ``answer`` is what the member's
    ``value`` gives an ordinary read, unarmed — the reading K does not take where the two differ.
    """
    reads = _at_each_caller(member)

    with sd.recorders_armed():
        found = coerce(member)
        held = reads()

    assert sd.TRIPPED == []
    assert found == expected
    assert held["form"]["params"]["mode"] == expected
    assert held["form"]["bound"] == {"held": expected}
    assert member.value == answer

    # The control, in the same test: armed, the read K does not make fires this shape's recorder.
    with sd.recorders_armed(), pytest.raises(DigestSentinelError):
        control(member)
    assert sd.TRIPPED == [fired]


@pytest.mark.parametrize("member", [sd.Revisited.A, sd.Revisited.B], ids=["itself", "its-pair"])
def test_a_member_whose_stored_value_leads_back_to_it_is_a_cycle(member: enum.Enum) -> None:
    """(d)'s cycle rule reaches a member: a revisited object coerces to the ``"cycle"`` marker.

    Before EX-29 K followed such a value until the interpreter's recursion limit and the
    extraction ended with ``RecursionError``.
    """
    assert coerce(member) == {UNREPRESENTABLE: "cycle"}
    assert coerce([member, member]) == [{UNREPRESENTABLE: "cycle"}, {UNREPRESENTABLE: "cycle"}]
