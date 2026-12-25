"""An ``Enum`` member's value is what its own dictionary stores, else its class's marker (EX-29).

INTROSPECTION-SPEC §7.4 (d), "The ``Enum`` row's value", as DEC-52 rules it: Coercion K reads a
member's value from the member's **own instance dictionary** and from nowhere else, and where that
read finds none the member is K's last row's marker naming its own class — at every place K is
reached from. ``tests/sample_workflows/enum_member_shapes.py`` holds the ways of coming by such a
value, or by none, that the ruling was measured over; each row declares the JSON K must give.

What is under test:

1. **Each shape, at every position**: alone, and held by a model's field, a mapping, a list, a set,
   a binding's ``kwargs`` and a static message of a chat template — through ``coerce()``,
   ``config_form()``, ``prompt_form()``, ``digests_for()``, and ``gebra.extract()`` with
   ``graph_version()``. The outcome is the declared one and equals that of a twin holding the
   declared JSON itself, no warning is given, and none of the author's code reached through the
   value runs. Each recorder's control is in the same test.
   The scalar places of a prompt K also reads — a message's role, say — and a tuple are read on
   two shapes, one with a stored value and one with none.
2. **The same, for all of them at once**, on the builder and the compiled path.
3. **What the dictionary read refuses**, and what leaves it: an ``AttributeError`` or a
   ``TypeError`` is "no stored value" (DEC-52 §3.4); an exception of any other class leaves.
4. **A class identity no codec can write**: the node's digest is absent, with one record (DEC-44
   §3.4), where such a member stands at any position.
5. **What is left as it was found**: a member that stores ``None`` or a ``SecretStr`` (open note
   PD-141), and a member of a stock class.
6. **What an exception out of an author's own field read does**: it leaves.
"""

from __future__ import annotations

import enum
import functools
import http
import inspect
import json
import re
import signal
import socket
import ssl
import uuid
import warnings
from collections import Counter
from collections.abc import Callable, Iterator
from typing import Any, TypedDict

import pytest
from langchain_core.language_models.fake_chat_models import FakeListChatModel
from langchain_core.messages import ChatMessage, HumanMessage, ToolMessage
from langchain_core.prompts import (
    ChatMessagePromptTemplate,
    ChatPromptTemplate,
    HumanMessagePromptTemplate,
    MessagesPlaceholder,
)
from langgraph.graph import END, START, StateGraph
from pydantic import SecretStr

import gebra
from gebra.extraction import (
    ExtractionEnvelope,
    ExtractionWarning,
    ExtractionWarningCode,
    digests,
)
from gebra.extraction.digests import (
    UNREPRESENTABLE,
    coerce,
    config_form,
    digests_for,
    prompt_form,
)
from gebra.ir.canonical import CanonicalizationError
from tests.sample_workflows import enum_member_shapes as shapes
from tests.sample_workflows import sentinel_digests as sd
from tests.sample_workflows.enum_member_shapes import SHAPES, Held, held_everywhere
from tests.sample_workflows.sentinel_digests import DigestSentinelError

#: Rule 3's marker: what a ``SecretStr`` is outside member position.
SECRET = {UNREPRESENTABLE: "secret"}


@pytest.fixture(autouse=True)
def _clean_log() -> Iterator[None]:
    """Every test starts and ends with an empty log and the recorders off."""
    sd.TRIPPED.clear()
    sd.RECORDING.on = False
    yield
    sd.RECORDING.on = False
    sd.TRIPPED.clear()


def _made(name: str) -> Any:
    """The row's value — or a skip, for the five rows some interpreters refuse to make."""
    try:
        return SHAPES[name].make()
    except shapes.CannotBeMade as refused:
        assert name in shapes.BY_CAPABILITY, (name, refused)
        pytest.skip(f"this interpreter does not make it: {refused}")


def _as_data(gives: Any) -> Any:
    """A plain value K gives ``gives`` for: the JSON itself, or a secret for a secret's marker."""
    return SecretStr("a secret of its own") if gives == SECRET else gives


def _held(value: Any, *, hashable: bool = True) -> Held:
    return held_everywhere(value, {value} if hashable else [value])


def _digests(held: Held) -> tuple[str | None, str | None]:
    """The prompt and config digests of the pair, computed off the objects themselves."""
    prompt = digests_for("prompt", held.template)
    config = digests_for("model", held.model, bindings=(held.binding,))
    assert prompt.warnings == () and config.warnings == ()
    return prompt.prompt, config.config


def _unsupported(envelope: ExtractionEnvelope) -> tuple[ExtractionWarning, ...]:
    """The records an absent digest leaves; a chain's other warnings are about its contracts."""
    return envelope.warnings_of(ExtractionWarningCode.UNSUPPORTED_CONSTRUCT)


def _carried(envelope: ExtractionEnvelope) -> tuple[list[str], list[str]]:
    """Every ``prompt_digest`` and every ``config_digest`` the IR carries, in node order."""
    held = [node.annotations for node in envelope.ir.nodes if node.annotations is not None]
    return (
        [one.prompt_digest for one in held if one.prompt_digest is not None],
        [one.config_digest for one in held if one.config_digest is not None],
    )


# ── 1. each shape, at every position ─────────────────────────────────────────────────────────


@pytest.mark.parametrize("name", list(SHAPES))
def test_a_shape_is_what_its_row_declares_at_every_position_and_runs_nothing(name: str) -> None:
    """DEC-52 §3.1–§3.7 over one shape: the declared value, everywhere, and no read of the object.

    The twin holds the declared JSON as plain data, so equal digests and equal versions say the
    member is written as exactly that value and nothing beside it. A member of a ``SecretStr``
    mixin meets the row before ``Enum``'s and is omitted in member position, as its twin — a
    secret — is.
    """
    shape = SHAPES[name]
    value = _made(name)
    held = _held(value, hashable=shape.hashable)
    data = _as_data(shape.gives)
    twin = _held(data, hashable=False)

    with sd.recorders_armed():
        alone = coerce(value)
        form = config_form(held.model, (held.binding,))
        prompt = prompt_form(held.template)
        carried = _digests(held)
        envelope = gebra.extract(held.chain)
        version = envelope.graph_version()

    assert sd.TRIPPED == []
    assert alone == shape.gives
    assert form is not None
    assert sd.of_the_built_in_types([alone, form])
    omitted = shape.gives == SECRET
    member: dict[str, Any] = {} if omitted else {"held": shape.gives}
    assert form["params"].get("mode", None) == (None if omitted else shape.gives)  # type: ignore[union-attr]
    assert form["params"]["plumbing"] == {  # type: ignore[index, call-overload]
        **member,
        "items": [shape.gives],
        "in a set": [shape.gives],
    }
    assert form.get("bound", {}) == member
    assert isinstance(prompt, bytes)
    assert json.loads(prompt) == [
        {"content": [{"type": "text", "text": "x", **member}], "role": "human"}
    ]
    assert carried == _digests(twin)
    declared = gebra.extract(twin.chain)
    assert _unsupported(envelope) == ()
    assert envelope.warnings == declared.warnings
    assert _carried(envelope) == ([carried[0]], [carried[1]])
    assert version == declared.graph_version()

    # What the class answers an ordinary read, where the row states it: the value K did not take.
    if shape.answers is not shapes.UNSTATED:
        assert value._value_ == shape.answers != shape.gives

    # The controls, in the same test and on the same object: armed, the ordinary read each hook
    # stands for records it, and raises.
    for hook in shape.hooks:
        sd.TRIPPED.clear()
        with sd.recorders_armed(), pytest.raises(DigestSentinelError):
            hook.read(value)
        assert sd.TRIPPED == [hook.fires]


#: The shapes of planning record PD-140 §6, by name: every one an interpreter could make (four of
#: its rows none could), but the two that stand elsewhere (``enum_member_shapes``' docstring) — and
#: ``Z46`` and ``Z47``, of the metaclass probe beside that table.
_RULED = """
    00 A6 A7a A7b A8 A9 A10 A11a A11b A12 A13 A14 A15 A16 A17 B1 C1 C1b C2 C2b C3 C4 C5 G1 G1b G2 G3
    H1 H2 H3 I1 K2 K3 K4 M1 M2 M3 N1 N1b N2 N2b N2c N3 N3b N3c N3d N3e N3f N3g N3h P1 P2 P3 P3b P4 P5
    P6 R1 R2 R3a R3b R4 X1 X2 Z1 Z2 Z3 Z4 Z5 Z6 Z7 Z9 Z10 Z12 Z13 Z14 Z15 Z16 Z18 Z19 Z20 Z21 Z22 Z24
    Z25 Z26 Z27 Z28 Z29 Z30 Z31 Z32 Z33 Z34 Z35 Z36 Z37 Z38 Z39 Z40 Z41 Z42 Z43 Z44 Z46 Z47
"""


def test_the_table_holds_every_shape_the_ruling_was_measured_over() -> None:
    """A row dropped from the table is a claim dropped with it, and nothing else here would say so.

    One row for each name, but ``H2``'s two; and the five rows of no name there, by their own.
    """
    refs = Counter(shape.ref for shape in SHAPES.values())
    assert refs == Counter([*_RULED.split(), "H2", *["-"] * 5])
    assert {name for name, shape in SHAPES.items() if shape.ref == "-"} == {
        "getattr-beside-the-stored-value",
        "class-property-on-a-base",
        "planted-module-key-in-the-class-namespace",
        "class-that-lists-bool",
        "object-of-a-class-that-lists-bool",
    }


def _scalar_places(value: Any) -> Any:
    """A template holding ``value`` at each scalar place of (b)'s rows that K reads.

    Planted in the instance dictionaries: the classes' own validation admits only a string, or a
    whole number for ``n_messages``. A static message's ``type`` is read as its role.
    """
    role, kind = ChatMessage(content="x", role="r"), HumanMessage(content="x")
    call = ToolMessage(content="x", tool_call_id="c")
    named, limited = MessagesPlaceholder("h"), MessagesPlaceholder("h")
    text: Any = HumanMessagePromptTemplate.from_template("x")
    parts: Any = HumanMessagePromptTemplate.from_template([{"text": "x"}])
    chat: Any = ChatMessagePromptTemplate.from_template("x", role="r")
    for holder, member in (
        (role, "role"),
        (kind, "type"),
        (call, "tool_call_id"),
        (named, "variable_name"),
        (limited, "n_messages"),
        (text.prompt, "template"),
        (parts.prompt[0], "template"),
        (chat, "role"),
    ):
        holder.__dict__[member] = value
    return ChatPromptTemplate.model_construct(
        messages=[role, kind, call, named, limited, text, parts, chat]
    )


@pytest.mark.parametrize("name", ["set-by-a-custom-new", "slot-on-a-base"])
def test_a_member_at_the_scalar_places_of_a_prompt_and_in_a_tuple(name: str) -> None:
    """K is one function, so each place that hands it a value gives what the others give."""
    value = _made(name)
    gives = SHAPES[name].gives
    template = _scalar_places(value)

    with sd.recorders_armed():
        prompt = prompt_form(template)
        digest = digests_for("n", template)
        in_a_tuple = coerce((value, [(value,)]))

    assert sd.TRIPPED == []
    assert isinstance(prompt, bytes)
    assert json.loads(prompt) == [
        {"role": gives, "content": "x"},
        {"role": gives, "content": "x"},
        {"role": "tool", "tool_call_id": gives, "content": "x"},
        {"placeholder": gives},
        {"placeholder": "h", "n_messages": gives},
        {"role": "human", "template": gives},
        {"role": "human", "template": [gives]},
        {"role": gives, "template": "x"},
    ]
    assert digest.prompt is not None and digest.warnings == ()
    assert in_a_tuple == [gives, [[gives]]]

    with sd.recorders_armed(), pytest.raises(DigestSentinelError):
        value._value_  # noqa: B018 - the read is the point
    assert sd.TRIPPED == ["access:_value_"]


def test_every_shape_but_two_has_a_recorder() -> None:
    """A row with no hook claims nothing about what ran, so the rows without one are named."""
    assert {name for name, shape in SHAPES.items() if not shape.hooks} == {
        "stock",
        "int-of-a-standard-library-enum",
    }
    assert set(SHAPES) >= shapes.BY_CAPABILITY


def test_every_method_of_a_planted_dictionary_is_its_own_recorder() -> None:
    """One hook per method, so a read through any one of them is named rather than counted."""
    recorders = {name for name in vars(shapes._RecordingDict) if callable(dict.__dict__.get(name))}
    named = {hook.fires.removeprefix("dict ") for hook in shapes.DICTIONARY}

    assert recorders == named
    assert named == {
        "items",
        "keys",
        "values",
        "get",
        "__iter__",
        "__getitem__",
        "__len__",
        "__contains__",
    }


def test_all_the_shapes_at_once_on_the_builder_and_compiled_paths() -> None:
    """Every shape this interpreter makes, in one workflow whose nodes are the carriers.

    A builder node bound to the template, and one bound to the model: the same digests as the twin
    that holds the declared JSON, before and after ``compile()``, with nothing of any of them run.
    """
    made, refused = shapes.make_all()
    assert set(refused) <= shapes.BY_CAPABILITY
    # A class that lists `bool` can be made where a `bool` is laid out as an `int` is, so on such
    # an interpreter its two rows are read here, and nowhere may they go missing unnoticed.
    listers = {"class-that-lists-bool", "object-of-a-class-that-lists-bool"}
    alike = (bool.__basicsize__, bool.__itemsize__) == (int.__basicsize__, int.__itemsize__)
    assert listers & set(made) == (listers if alike else set())
    values = list(made.values())
    given = [_as_data(SHAPES[name].gives) for name in made]
    hashable = [value for name, value in made.items() if SHAPES[name].hashable]
    given_hashable = [_as_data(SHAPES[name].gives) for name in made if SHAPES[name].hashable]
    workflow = _graph(held_everywhere(values, [{value} for value in hashable]))
    twin = _graph(held_everywhere(given, [[value] for value in given_hashable]))
    compiled, compiled_twin = workflow.compile(), twin.compile()

    with sd.recorders_armed():
        found = [gebra.extract(workflow), gebra.extract(compiled)]
        versions = [envelope.graph_version() for envelope in found]

    assert sd.TRIPPED == []
    expected = [gebra.extract(twin), gebra.extract(compiled_twin)]
    for envelope, declared in zip(found, expected, strict=True):
        prompts, configs = _carried(envelope)
        assert (len(prompts), len(configs)) == (1, 1)
        assert (prompts, configs) == _carried(declared)
        assert envelope.warnings == declared.warnings
    assert versions == [envelope.graph_version() for envelope in expected]


class _State(TypedDict):
    q: str


def _graph(held: Held) -> Any:
    """The template and the model as two nodes of a ``StateGraph``."""
    graph: Any = StateGraph(_State)
    graph.add_node("prompt", held.template)
    graph.add_node("model", held.model)
    graph.add_edge(START, "prompt")
    graph.add_edge("prompt", "model")
    graph.add_edge("model", END)
    return graph


def test_two_members_with_no_stored_value_of_one_class_digest_alike() -> None:
    """The cost the ruling accepts (DEC-52 §3.2): the marker names the class and not the value.

    The class's slot holds a different value for each member, which an ordinary read answers;
    neither is in the member's own dictionary, so an edit from one member to the other moves
    nothing. Two members of a class that stores its values are told apart.
    """

    class Slotted(shapes._Slotted, enum.Enum):
        A = "a"
        B = "b"

    class Stock(enum.Enum):
        A = "a"
        B = "b"

    assert (Slotted.A._value_, Slotted.B._value_) == ("a", "b")
    marker = _own(Slotted)
    assert (coerce(Slotted.A), coerce(Slotted.B)) == (marker, marker)
    assert _digests(_held(Slotted.A)) == _digests(_held(Slotted.B))

    assert (coerce(Stock.A), coerce(Stock.B)) == ("a", "b")
    of_a, of_b = _digests(_held(Stock.A)), _digests(_held(Stock.B))
    assert of_a[0] != of_b[0] and of_a[1] != of_b[1]


def _own(cls: type) -> dict[str, str]:
    """The marker of a class of this module."""
    return {UNREPRESENTABLE: f"tests:{cls.__qualname__}"}


@pytest.mark.parametrize("container", ["list", "mapping", "frozenset"])
def test_a_member_whose_stored_container_holds_it_is_a_cycle_where_it_returns(
    container: str,
) -> None:
    """The marker stands where the walk meets the member again, as before EX-29.

    A member that led back to itself through members alone ran into the interpreter's recursion
    limit before (``test_coercion_dispatch.py`` pins two); a container on the way was on the walk's
    path already, and gives what it gave.
    """

    class Holds(enum.Enum):
        A = "a"

    member: Any = Holds.A
    cycle = {UNREPRESENTABLE: "cycle"}
    held, expected = {
        "list": ([member], [cycle]),
        "mapping": ({"m": member}, {"m": cycle}),
        "frozenset": (frozenset({member}), [cycle]),
    }[container]
    shapes.dictionary_of(member)["_value_"] = held

    assert coerce(member) == expected
    assert coerce(held) == expected


def test_a_member_as_a_mappings_key_is_neither_hashed_nor_compared() -> None:
    """(d) rule 9 tells a key by its exact type, so a member key makes the whole mapping's marker."""

    class Keyed(enum.Enum):
        A = "a"

        def __hash__(self) -> int:
            if sd.RECORDING.on:
                sd._trip("member __hash__")
            return 7

        def __eq__(self, other: object) -> bool:
            if sd.RECORDING.on:
                sd._trip("member __eq__")
            return self is other

    held = {Keyed.A: 1}

    with sd.recorders_armed():
        found = coerce(held)

    assert sd.TRIPPED == []
    assert found == {UNREPRESENTABLE: "mapping:key"}

    controls: list[tuple[str, Callable[[], object]]] = [
        ("member __hash__", lambda: held.get(Keyed.A)),
        ("member __eq__", lambda: Keyed.A == 0),
    ]
    for fires, read in controls:
        sd.TRIPPED.clear()
        with sd.recorders_armed(), pytest.raises(DigestSentinelError):
            read()
        assert sd.TRIPPED == [fires]


def test_the_classes_k_tests_against_ask_no_hook_of_an_authors() -> None:
    """``issubclass(type(value), C)`` runs ``C``'s metaclass's ``__subclasscheck__`` — ``type``'s here.

    For each class K names there, the first class on its metaclass's own MRO that defines the hook
    is ``type`` itself. ``pydantic.SecretStr`` is the one that is neither a built-in nor the enum
    module's, so an ABC there would be a changed substrate and is caught here. (``bool`` is told by
    identity, which asks nothing.)
    """
    named: tuple[Any, ...] = (
        SecretStr,
        enum.Enum,
        int,
        float,
        str,
        bytes,
        bytearray,
        dict,
        list,
        tuple,
        set,
        frozenset,
    )
    for cls in named:
        definers = [one for one in type(cls).__mro__ if "__subclasscheck__" in vars(one)]
        assert definers[0] is type, cls


# ── 3. what the dictionary read refuses, and what leaves it ──────────────────────────────────


class _Refuses:
    """Stands in for ``enum.Enum``'s dictionary descriptor, and raises what it was built with.

    No shape of the table makes the interpreter's own descriptor raise — two of them make it answer
    with an object that is no ``dict`` — so the rest of DEC-52 §3.4 is pinned on a stand-in.
    """

    def __init__(self, error: BaseException) -> None:
        self.error = error

    def __get__(self, instance: object, owner: type | None = None) -> Any:
        raise self.error


class Stock(enum.Enum):
    """A stock class, whose member the stand-in refuses."""

    A = "a"


@pytest.mark.parametrize("refusal", [AttributeError, TypeError])
def test_a_dictionary_the_interpreter_refuses_to_read_stores_no_value(
    refusal: type[Exception], monkeypatch: pytest.MonkeyPatch
) -> None:
    """DEC-52 §3.4: refused with either class, the member is the marker naming its class."""
    held, twin = _held(Stock.A), _held(_own(Stock), hashable=False)
    monkeypatch.setattr(digests, "_MEMBER_DICT", _Refuses(refusal("refused")))

    assert coerce(Stock.A) == _own(Stock)
    assert _digests(held) == _digests(twin)
    envelope = gebra.extract(held.chain)
    assert _unsupported(envelope) == ()
    assert envelope.graph_version() == gebra.extract(twin.chain).graph_version()


@pytest.mark.parametrize("other", [RuntimeError, ValueError, KeyError, KeyboardInterrupt])
def test_an_exception_of_any_other_class_leaves_the_dictionary_read(
    other: type[BaseException], monkeypatch: pytest.MonkeyPatch
) -> None:
    """DEC-52 §3.4 keeps DEC-51 §3.1 for the rest: the same exception object reaches the caller."""
    held = _held(Stock.A)
    error = other("not a refusal")
    monkeypatch.setattr(digests, "_MEMBER_DICT", _Refuses(error))
    reads: list[Callable[[], object]] = [
        lambda: coerce(Stock.A),
        lambda: config_form(held.model, (held.binding,)),
        lambda: prompt_form(held.template),
        lambda: digests_for("n", held.model),
        lambda: gebra.extract(held.chain),
    ]

    for read in reads:
        with pytest.raises(other) as caught:
            read()
        assert caught.value is error


# ── 4. a class identity no codec can write ───────────────────────────────────────────────────


def _unencodable() -> Any:
    """A member with no stored value whose class's qualified name holds a lone surrogate."""

    class Named(shapes._Slotted, enum.Enum):
        A = "a"

    Named.__qualname__ = "Named\ud800"
    return Named.A


def _model(**fields: Any) -> Any:
    return FakeListChatModel(responses=["x"], **fields)


_POSITIONS: dict[str, tuple[Callable[[Any], Any], dict[str, Any]]] = {
    "field": (lambda member: sd.ArmedChatModel(mode=member), {"member": "params"}),
    "mapping": (lambda member: _model(metadata={"held": member}), {"member": "params"}),
    "list": (lambda member: _model(metadata={"held": [member]}), {"member": "params"}),
    "set": (lambda member: _model(metadata={"held": {member, "other"}}), {"member": "params"}),
    "binding-kwargs": (lambda member: _model().bind(held=member), {"member": "bound"}),
}


@pytest.mark.parametrize("position", sorted(_POSITIONS))
def test_a_class_name_with_a_lone_surrogate_leaves_the_config_digest_absent(position: str) -> None:
    """DEC-44 §3.4 at the marker DEC-52 §3.2 gives: digest absent, one record, nothing raised.

    The record names the class by the substituted spelling and the place it was met; the prompt
    beside it keeps its digest.
    """
    build, where = _POSITIONS[position]
    template = held_everywhere("x", ["x"]).template

    envelope = gebra.extract(template | build(_unencodable()))

    prompts, configs = _carried(envelope)
    assert len(prompts) == 1 and configs == []
    (record,) = _unsupported(envelope)
    assert record.detail["construct"] == "class-identity-unencodable"
    location = {k: v for k, v in record.detail["location"].items() if k != "node"}
    assert location == {"offender": "tests:<unnamed>", **where}
    assert envelope.graph_version().startswith("sha256:")


def test_a_class_name_with_a_lone_surrogate_leaves_the_prompt_digest_absent() -> None:
    """The same at the prompt position, where the record names the message's index."""
    held = _held(_unencodable())

    envelope = gebra.extract(held.template | _model())

    prompts, configs = _carried(envelope)
    assert prompts == [] and len(configs) == 1
    (record,) = _unsupported(envelope)
    assert record.detail["construct"] == "class-identity-unencodable"
    location = {k: v for k, v in record.detail["location"].items() if k != "node"}
    assert location == {"offender": "tests:<unnamed>", "item": 0}


def test_a_set_holding_such_a_member_has_no_order_outside_an_extraction() -> None:
    """The documented edge of the two public forms that carry no walk (DEC-44 §3.4).

    ``coerce()`` writes the marker as the class's names hold it; ordering a set by canonical bytes
    then raises, as it does for any value whose class's name has no UTF-8 form.
    """
    member = _unencodable()
    held = _held(member)

    assert coerce(member) == {UNREPRESENTABLE: "tests:Named\ud800"}
    with pytest.raises(CanonicalizationError):
        coerce({member})
    with pytest.raises(CanonicalizationError):
        config_form(held.model)


# ── 5. what is left as it was found ──────────────────────────────────────────────────────────


class StoresNone(enum.Enum):
    """A member whose own dictionary stores ``None``."""

    A = None


class StoresSecret(enum.Enum):
    """A member whose own dictionary stores a ``SecretStr``."""

    A = SecretStr("never in a digest")


def _config(model: Any, *bindings: Any) -> str:
    digest = digests_for("model", model, bindings=bindings).config
    assert digest is not None
    return digest


def test_a_member_that_stores_none_is_null_and_not_omitted() -> None:
    """Pinned **as found**: which reading a member storing ``None`` takes is open note PD-141.

    (c) omits a member whose *raw value* is ``None``; the raw value here is a member, so it is
    coerced, and its stored value is ``null``. The digest pipeline drops a null member, so a
    field or a mapping's member of this kind digests as the omitted one does — and an overlay
    whose only members left are of this kind keeps an empty ``"bound"``, which moves the digest.
    """
    model = _model()
    assert coerce(StoresNone.A) is None
    form = config_form(sd.ArmedChatModel(mode=StoresNone.A, plumbing={"held": StoresNone.A}))
    assert form is not None
    assert form["params"]["mode"] is None  # type: ignore[index, call-overload]
    assert form["params"]["plumbing"] == {"held": None}  # type: ignore[index, call-overload]
    bare = config_form(sd.ArmedChatModel(mode=None, plumbing={"held": None}))
    assert bare is not None
    assert "mode" not in bare["params"] and bare["params"]["plumbing"] == {}  # type: ignore[index, call-overload, operator]
    assert _config(sd.ArmedChatModel(mode=StoresNone.A)) == _config(sd.ArmedChatModel())

    only = model.bind(held=StoresNone.A)
    beside_none = model.bind(held=StoresNone.A, other=None)
    beside_value = model.bind(held=StoresNone.A, other=1)
    assert (config_form(model, (only,)) or {})["bound"] == {"held": None}
    assert _config(model, only) == _config(model, beside_none) != _config(model)
    assert _config(model, model.bind(held=None)) == _config(model)
    assert _config(model, beside_value) == _config(model, model.bind(other=1))


def test_a_member_that_stores_a_secret_is_the_secrets_marker_and_not_omitted() -> None:
    """Pinned **as found**: the second half of open note PD-141.

    A ``SecretStr`` in member position is omitted; a member that stores one is no ``SecretStr``,
    so it is coerced and its stored value is the ``"secret"`` marker. The secret itself is in
    neither form.
    """
    form = config_form(sd.ArmedChatModel(mode=StoresSecret.A, plumbing={"held": StoresSecret.A}))
    bare = config_form(
        sd.ArmedChatModel(mode=SecretStr("bare"), plumbing={"held": SecretStr("bare")})
    )
    assert form is not None and bare is not None
    assert coerce(StoresSecret.A) == SECRET
    assert form["params"]["mode"] == SECRET  # type: ignore[index, call-overload]
    assert form["params"]["plumbing"] == {"held": SECRET}  # type: ignore[index, call-overload]
    assert "mode" not in bare["params"] and bare["params"]["plumbing"] == {}  # type: ignore[index, call-overload, operator]
    model = _model()
    binding = model.bind(held=StoresSecret.A)
    assert (config_form(model, (binding,)) or {})["bound"] == {"held": SECRET}
    assert _config(model, binding) != _config(model, model.bind(held=SecretStr("bare")))
    assert "never in a digest" not in json.dumps(form)


def _stock_members() -> dict[str, Any]:
    """Members of stock classes: each base the enum module offers, and some of the library's own."""

    class Text(str, enum.Enum):
        A = "a"

    class Numbered(enum.IntEnum):
        A = 1

    class Chosen(enum.Flag):
        R = enum.auto()
        W = enum.auto()

    class ChosenInt(enum.IntFlag):
        R = enum.auto()
        W = enum.auto()

    class Aliased(enum.Enum):
        A = "a"
        ALSO_A = "a"  # noqa: PIE796 - the alias is the point

    class Mapped(enum.Enum):
        A = {"b": [1, 2.5], "a": None}  # noqa: RUF012 - the member's value is the point

    class Nested(enum.Enum):
        A = Text.A

    class Initialised(enum.Enum):
        A = ("a", 1)

        def __init__(self, text: str, number: int) -> None:
            self.text = text
            self.number = number

    class Cached(enum.Enum):
        A = "a"

        @functools.cached_property
        def label(self) -> str:
            return "a label"

    functional: Any = enum.Enum
    return {
        "enum": Stock.A,
        "str-mixin": Text.A,
        "int-enum": Numbered.A,
        "flag": Chosen.R,
        "flag-composite": Chosen.R | Chosen.W,
        "int-flag-composite": ChosenInt.R | ChosenInt.W,
        "alias": Aliased.ALSO_A,
        "mapping": Mapped.A,
        "nested": Nested.A,
        "tuple-with-init": Initialised.A,
        "cached-property": Cached.A,
        "functional": functional("Made", "A B").B,
        "http": http.HTTPStatus.NOT_FOUND,
        "signal": signal.Signals.SIGINT,
        "socket": socket.AddressFamily.AF_INET,
        "ssl": ssl.TLSVersion.TLSv1_2,
        "regex": re.IGNORECASE | re.MULTILINE,
        "uuid": uuid.SafeUUID.safe,
        "inspect": inspect.Parameter.KEYWORD_ONLY,
    }


@pytest.mark.parametrize("name", list(_stock_members()))
def test_a_member_of_a_stock_class_is_what_its_value_answers(name: str) -> None:
    """The machinery stores the value in the member's own dictionary, so nothing here moves.

    For a stock class the dictionary read and the class's own ``value`` are the same answer, on
    each interpreter this runs on — a composite flag and a library's own classes included.
    """
    member = _stock_members()[name]

    assert coerce(member) == coerce(member.value)
    assert _digests(_held(member)) == _digests(held_everywhere(member.value, [member.value]))


# ── 6. an exception out of the author's own field read ───────────────────────────────────────


@pytest.mark.parametrize("raised", [ValueError, KeyError, RuntimeError])
def test_an_exception_a_models_own_property_raises_leaves_the_extraction(
    raised: type[Exception],
) -> None:
    """(c)'s field read can reach a base's property (PD-029), and what that raises is the author's.

    K's dispatch reads nothing of a value; the read of the model's own field is ``getattr``, as
    (c) prescribes, and an exception out of it is neither caught nor re-worded (DEC-51 §3.1).
    """
    error = raised("the author's own")

    class Base(FakeListChatModel):
        @property
        def shadowed(self) -> str:
            raise error

    with warnings.catch_warnings():
        warnings.simplefilter("ignore")

        class Shadowing(Base):
            shadowed: str = "declared"

    model = Shadowing(responses=["x"])

    for read in (
        lambda: config_form(model),
        lambda: digests_for("n", model),
        lambda: gebra.extract(held_everywhere("x", ["x"]).template | model),
    ):
        with pytest.raises(raised) as caught:
            read()
        assert caught.value is error
