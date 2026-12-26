"""A declared ``args_schema`` is carried as JSON data, each value read by its own type (card EX-50).

ANNOTATION-API-SPEC §1 makes the slot "a JSON Schema object", and it has two declared spellings: a
tool's own ``args_schema``, which extraction reads, and ``@gebra.contract(args_schema=…)``. A value
of the schema then passes through three functions — the declaration's check, the hash and the dump
— and each of them handed on, as the object it was given, whatever ``isinstance(value, bool)``
admitted. An object can pass that test without being ``True`` or ``False``
(``tests/sample_workflows/schema_value_shapes.py`` holds the ways, and says which interpreter makes
which), so an author's object reached the IR and the digest was taken over its own rendering.

What is under test:

1. **Each shape through each entry point**: declared, extracted, hashed, and written as JSON and
   YAML, with a recorder on each hook of the value and of its class that a rendering, a truth test,
   a comparison, a conversion or a hash would reach, ``__class__`` and ``__getattribute__``
   included. None records, and what comes out is what the same entry point gives a plain value of
   the shape's own type: the same document, digest and dumps, or the same refusal. Each recorder's
   control is in the same test.
2. **The three functions alone**, and the emitter behind the hash: built-in data, or the function's
   own refusal.
3. **Mapping keys**, and **the schema object itself**.
4. **What JSON data alone gives**: the digest ``gebra 0.2.0`` gave.
5. **A document built by hand** around such a value, and a model an author subclassed.
6. **The slots beside it** that take ``True`` or ``False``, pinned as they were found.
7. **The WA-07 tripwire** for the route, with an armed control per raiser, and ``gebra verify`` and
   ``gebra snapshot`` as processes.
"""

from __future__ import annotations

import subprocess
import sys
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Final

import pytest
from pydantic import VERSION as PYDANTIC_VERSION
from pydantic import BaseModel
from pydantic_core import PydanticSerializationError

import gebra
from gebra import naming
from gebra.annotations import ContractErrorReason, GebraContractError, NodeContract
from gebra.extraction import ExtractionEnvelope, ExtractionWarning, ExtractionWarningCode, to_json
from gebra.ir import canonical, serialization
from gebra.ir.canonical import CanonicalizationError, graph_version
from gebra.ir.models import (
    Annotations,
    DeterministicSpec,
    IdempotentKey,
    Node,
    StateField,
    WorkflowIR,
)
from gebra.ir.serialization import IRSerializationError, dump_json, dump_yaml
from gebra.naming import type_identity
from tests.cli.integration import run_gebra
from tests.sample_workflows import schema_value_shapes as shapes

REPO_ROOT = Path(__file__).resolve().parents[2]

#: The declaration's module. ``gebra.annotations.contract`` names the decorator, so the module is
#: taken from the interpreter's own table.
DECLARATION: Final[Any] = sys.modules["gebra.annotations.contract"]

EVERY_HOOK: Final = {*shapes.VALUE_READS, *shapes.METACLASS_READS}

#: What the recording renderings answer; no refusal, document or digest may hold it.
AUTHORS_TEXT: Final = "the author's text"

#: The types JSON data is read into, and a sequence's two forms.
JSON_TYPES: Final = {dict, list, tuple, str, int, float, bool, type(None)}


def _types_in(data: object) -> set[type]:
    """The type of every value and key in ``data``, read off each object."""
    found = {type(data)}
    if type(data) is dict:
        for key, member in data.items():
            found |= {type(key)} | _types_in(member)
    elif type(data) in (list, tuple):
        for item in data:  # type: ignore[attr-defined]
            found |= _types_in(item)
    return found


def _naming(text: str, shape: shapes.SchemaShape, value: object) -> str:
    """What ``shape.like`` was given, as ``value`` is to be given it: a refusal of the plain
    ``object()`` is renamed to refuse ``value``."""
    if shape.like is not shapes.NO_JSON:
        return text
    return text.replace("builtins:object", type_identity(value)).replace(
        "of type object,", f"of type {type(value).__name__},"
    )


# ── 1. Through the two entry points ──────────────────────────────────────────────────────


@dataclass(frozen=True)
class Given:
    """What an entry point gave one schema, and every hook that ran while it did."""

    refusal: GebraContractError | None
    envelope: ExtractionEnvelope | None
    version: str
    texts: tuple[str, ...]
    ran: tuple[str, ...]


def _declared(entry: str, schema: dict[str, Any]) -> Given:
    """``schema`` declared, extracted, hashed and written, with the recorders on throughout."""
    with shapes.recording() as ran:
        try:
            workflow = shapes.ENTRY_POINTS[entry](schema)
        except GebraContractError as refusal:
            return Given(refusal, None, "", (), tuple(ran))
        envelope = gebra.extract(workflow)
        version = envelope.graph_version()
        texts = (dump_json(envelope.ir), dump_yaml(envelope.ir), to_json(envelope))
        return Given(None, envelope, version, texts, tuple(ran))


def _schema_of(given: Given) -> Any:
    assert given.envelope is not None
    annotations = given.envelope.ir.nodes[0].annotations
    return None if annotations is None else annotations.args_schema


def _unreadable(given: Given) -> list[ExtractionWarning]:
    assert given.envelope is not None
    return [
        warning
        for warning in given.envelope.warnings_of(ExtractionWarningCode.ANNOTATION_INVALID)
        if warning.detail["rule"] == "tool-schema-unreadable"
    ]


@pytest.mark.parametrize("entry", sorted(shapes.ENTRY_POINTS))
@pytest.mark.parametrize("name", list(shapes.SHAPES))
def test_a_value_is_carried_as_its_own_type_is_and_none_of_its_code_runs(
    name: str, entry: str
) -> None:
    """The same outcome as the plain value's, over nothing recorded, and twice alike.

    ``like`` is what the shape is by its own type, so the expectation is what the entry point does
    with *that*, measured beside it: the integer an ``int`` subclass holds, or the refusal of an
    object of no JSON type, renamed. A second value of the shape is given the same digest, which a
    rendering holding the object's address was not.
    """
    shape = shapes.SHAPES[name]
    value = shape.make()

    given = _declared(entry, shapes.schema_holding(value))
    again = _declared(entry, shapes.schema_holding(shape.make()))
    plain = _declared(entry, shapes.schema_holding(shape.like))

    assert given.ran == again.ran == ()
    assert (again.version, again.texts) == (given.version, given.texts)
    if plain.refusal is not None:
        assert given.refusal is not None
        assert str(given.refusal) == _naming(str(plain.refusal), shape, value)
        assert (given.refusal.reason, given.refusal.slot) == (
            ContractErrorReason.SLOT_VALUE_INVALID,
            "args_schema",
        )
    else:
        assert given.refusal is None
        assert given.envelope is not None and plain.envelope is not None
        assert _types_in(_schema_of(given)) <= JSON_TYPES
        assert given.envelope.ir == plain.envelope.ir
        assert given.version == plain.version
        assert given.texts == tuple(_naming(text, shape, value) for text in plain.texts)
    assert AUTHORS_TEXT not in "".join((str(given.refusal), *given.texts))
    if shape.records:
        assert shapes.hooks_that_fire(value) == EVERY_HOOK


def test_what_a_plain_value_of_no_json_type_gives_is_a_refusal_and_a_warning() -> None:
    """The yardstick of the test above, stated: a declaration refuses it where it is written, and
    a tool's schema holding it declares nothing, with one warning in the declaration's words."""
    declared = _declared("decorator", shapes.schema_holding(shapes.NO_JSON))
    carried = _declared("tool", shapes.schema_holding(shapes.NO_JSON))

    assert declared.refusal is not None
    assert "holds a builtins:object, which JSON cannot carry" in str(declared.refusal)
    assert carried.refusal is None and _schema_of(carried) is None
    assert [warning.detail["why"] for warning in _unreadable(carried)] == [str(declared.refusal)]

    outsized = _declared("tool", shapes.schema_holding(2**60))
    assert _schema_of(outsized) is None
    (warning,) = _unreadable(outsized)
    assert "outside the I-JSON exact integer range" in warning.detail["why"]


@pytest.mark.parametrize("name", ["int-that-claims-bool", "str-that-claims-bool", "lists-bool"])
def test_two_tiers_declaring_one_schema_are_compared_and_recorded_as_data(name: str) -> None:
    """A tool and the decorated function behind it both declare the node's schema, and the
    decorator's wins (ANNOTATION-API-SPEC §3). Whether they say the same, and the record of a
    conflict where they do not, are read off the declarations' own copies."""
    if name not in shapes.SHAPES:
        pytest.skip("this interpreter makes no class that lists bool")
    shape = shapes.SHAPES[name]

    def extracted(in_the_tool: object) -> tuple[ExtractionEnvelope, list[str]]:
        workflow = shapes.tool_workflow({"default": in_the_tool})
        tool: Any = workflow.nodes["node"].runnable
        with shapes.recording() as ran:
            tool.func = gebra.contract(args_schema={"default": shape.make()})(tool.func)
            envelope = gebra.extract(workflow)
            to_json(envelope)
            seen = list(ran)
        vars(tool.func).clear()
        return envelope, seen

    alike, ran = extracted(shape.like)
    assert ran == []
    assert alike.warnings_of(ExtractionWarningCode.ANNOTATION_CONFLICT) == ()

    apart, ran = extracted("another")
    assert ran == []
    (conflict,) = apart.warnings_of(ExtractionWarningCode.ANNOTATION_CONFLICT)
    assert conflict.detail["values"] == {
        "kept": {"default": shape.like},
        "discarded": {"default": "another"},
    }
    assert _types_in(conflict.detail["values"]) <= JSON_TYPES


def test_every_shape_passes_for_the_type_its_table_names() -> None:
    """The premise: ``isinstance`` admits each of the first two tables as a ``bool``, and none is
    ``True`` or ``False``. The second table is empty where the interpreter refuses its classes."""
    for name, shape in {**shapes.PASSES_FOR_BOOL, **shapes.LISTING_BOOL}.items():
        value = shape.make()
        assert isinstance(value, bool), name
        assert value is not True and value is not False, name
    assert (len(shapes.LISTING_BOOL) > 0) is shapes.LISTS_BOOL
    assert shapes.LISTS_BOOL is (sys.version_info >= (3, 12))
    for claimed in (int, float, str, dict, list, tuple):
        assert isinstance(shapes.SHAPES[f"claims-{claimed.__name__}"].make(), claimed)


# ── 2. The three functions, and the emitter ──────────────────────────────────────────────

#: Each function that hands a schema's value on, given one alone.
FUNCTIONS: Final[dict[str, Callable[[object], object]]] = {
    "declaration": lambda value: DECLARATION._json_data(value, path="args_schema", depth=1),
    "hash": lambda value: canonical._foreign(value, ("args_schema",)),
    "dump": lambda value: serialization._json_ready(
        value, ("args_schema",), frozenset(), serialization._Budget()
    ),
}
_REFUSALS: Final = (GebraContractError, CanonicalizationError, IRSerializationError)


def _outcome(read: Callable[[object], object], value: object) -> tuple[object, list[str]]:
    """What ``read`` returns, or its refusal's class and text; and what ran."""
    with shapes.recording() as ran:
        try:
            given = read(value)
        except _REFUSALS as refusal:
            given = f"{type(refusal).__name__}: {refusal}"
        seen = list(ran)
    return given, seen


@pytest.mark.parametrize("function", sorted(FUNCTIONS))
@pytest.mark.parametrize("name", list(shapes.SHAPES))
def test_each_function_returns_built_in_data_or_refuses(name: str, function: str) -> None:
    shape = shapes.SHAPES[name]
    value = shape.make()

    given, ran = _outcome(FUNCTIONS[function], value)
    plain, _ = _outcome(FUNCTIONS[function], shape.like)

    assert ran == []
    assert given == (_naming(plain, shape, value) if type(plain) is str else plain)
    assert _types_in(given) <= JSON_TYPES


@pytest.mark.parametrize("function", sorted(FUNCTIONS))
def test_each_function_hands_on_true_and_false_themselves(function: str) -> None:
    """The one identity the three keep, and the value a wrong test would give away: ``True`` is an
    ``int`` by ``issubclass`` too, and a function that read it as one would write ``1``."""
    read = FUNCTIONS[function]

    assert read(True) is True
    assert read(False) is False
    assert read(None) is None


def test_the_emitter_writes_a_values_digits_and_text_itself() -> None:
    """``canonical._emit`` is where a value becomes text. The walk hands it built-in data, so this
    is the second reading and not the first: it runs nothing of an author's either."""
    written = {
        "int-subclass": b"5",
        "float-subclass": b"1.5",
        "str-subclass": b'"text"',
        "dict-subclass": b'{"k":1}',
        "list-subclass": b"[1,2]",
        "int-that-claims-bool": b"5",
        **({"lists-bool": b"5", "lists-bool-with-no-str": b"5"} if shapes.LISTS_BOOL else {}),
    }
    for name, text in written.items():
        value = shapes.SHAPES[name].make()
        with shapes.recording() as ran:
            emitted = canonical._emit(value)
            seen = list(ran)
        assert (name, emitted, seen) == (name, text, [])

    for name in ("claims-bool", "claims-str", "claims-list", "class-raises", "object"):
        value = shapes.SHAPES[name].make()
        with shapes.recording() as ran:
            with pytest.raises(TypeError) as refused:
                canonical._emit(value)
            seen = list(ran)
        assert (name, seen) == (name, [])
        assert str(refused.value) == f"not a canonical-tree value: {type(value).__name__}"


def test_a_duplicate_declaration_shows_data_and_runs_nothing_of_the_authors() -> None:
    """The at-most-once refusal renders both values (ANNOTATION-API-SPEC §1); what it renders is
    the declaration's own copy, never the object an author wrote."""

    def node(state: shapes.SchemaState) -> dict[str, Any]:
        raise shapes.SchemaValueSentinelError("a node body was run")

    names = ["int-that-claims-bool", "str-that-claims-bool", "dict-that-claims-bool"]
    names += ["lists-bool"] if shapes.LISTS_BOOL else []
    for name in names:
        schema = {"default": shapes.SHAPES[name].make()}
        with shapes.recording() as ran:
            with pytest.raises(GebraContractError) as refused:
                gebra.contract(args_schema=schema)(gebra.contract(args_schema=schema)(node))
            seen = list(ran)
        assert refused.value.reason is ContractErrorReason.DUPLICATE_SLOT
        assert (name, seen) == (name, [])
        assert repr({"default": shapes.SHAPES[name].like}) in str(refused.value)
        vars(node).clear()


# ── 3. Keys, and the schema object itself ────────────────────────────────────────────────


@pytest.mark.parametrize("name", sorted(shapes.KEYS))
def test_a_key_that_is_no_string_is_refused_by_its_own_type(name: str) -> None:
    """By every function and both entry points. The hash and the dump describe the exact built-in
    types' keys and name the type of any other, so they ask whether the key's class *is* one of
    three: ``in`` would have asked its metaclass whether it equals one."""
    key = shapes.KEYS[name]()
    held = {key: 1}
    named = type(key).__name__

    for function, read in FUNCTIONS.items():
        given, ran = _outcome(read, held)
        assert (function, ran) == (function, [])
        assert named in str(given) and AUTHORS_TEXT not in str(given)

    declared = _declared("decorator", {"properties": held})
    carried = _declared("tool", {"properties": held})
    assert declared.ran == carried.ran == ()
    assert declared.refusal is not None
    assert str(declared.refusal) == (
        f"args_schema.properties has a {type_identity(key)} key; a JSON object member name is a "
        "string"
    )
    assert _schema_of(carried) is None
    assert [warning.detail["why"] for warning in _unreadable(carried)] == [str(declared.refusal)]
    assert shapes.hooks_that_fire(key) == EVERY_HOOK


@pytest.mark.parametrize("name", sorted(shapes.KEYS))
@pytest.mark.parametrize("slot", ["idempotent", "deterministic"])
def test_an_object_form_refuses_such_a_key_by_the_same_reading(slot: str, name: str) -> None:
    """Two slots beside ``args_schema`` have an object form, and one check reads the keys of all
    three: a key that claims to be a string ended the decorator with a raw ``TypeError`` there."""

    def node(state: shapes.SchemaState) -> dict[str, Any]:
        raise shapes.SchemaValueSentinelError("a node body was run")

    key = shapes.KEYS[name]()
    declaration: Any = {slot: {key: 1}}
    with shapes.recording() as ran:
        with pytest.raises(GebraContractError) as refused:
            gebra.contract(**declaration)(node)
        seen = list(ran)

    assert seen == []
    assert (refused.value.reason, refused.value.slot) == (
        ContractErrorReason.SLOT_VALUE_INVALID,
        slot,
    )
    assert str(refused.value) == (
        f"{slot}= has a {type_identity(key)} key; a JSON object member name is a string"
    )
    assert shapes.hooks_that_fire(key) == EVERY_HOOK


@pytest.mark.parametrize("name", sorted(shapes.TEXT_KEYS))
def test_a_key_of_an_authors_str_class_is_carried_as_its_text(name: str) -> None:
    """As it was: a key that is a string by its own type is copied, and nothing of it is asked."""
    key = shapes.TEXT_KEYS[name]()
    held = {key: 1}

    for function, read in FUNCTIONS.items():
        given, ran = _outcome(read, held)
        assert (function, given, ran) == (function, {"k": 1}, [])
        assert _types_in(given) <= JSON_TYPES
    for entry in shapes.ENTRY_POINTS:
        declared = _declared(entry, {"properties": held})
        plain = _declared(entry, {"properties": {"k": 1}})
        assert declared.ran == ()
        assert _types_in(_schema_of(declared)) <= JSON_TYPES
        assert (declared.version, declared.texts) == (plain.version, plain.texts)
    assert shapes.hooks_that_fire(key) == EVERY_HOOK


@pytest.mark.parametrize(
    ("key", "described"),
    [(True, "True"), (1, "1"), (1.5, "1.5"), (None, "NoneType"), ((1,), "tuple"), (b"k", "bytes")],
)
def test_an_exact_built_in_key_is_described_as_it_always_was(key: object, described: str) -> None:
    for function in ("hash", "dump"):
        given, _ = _outcome(FUNCTIONS[function], {key: 1})
        assert f"non-string key {described}" in str(given)


@pytest.mark.parametrize("name", sorted(shapes.SCHEMA_OBJECTS))
@pytest.mark.parametrize("entry", sorted(shapes.ENTRY_POINTS))
def test_the_schema_object_itself_is_read_by_its_own_type(entry: str, name: str) -> None:
    """A tool's member may be a model class or a schema object, and a ``dict`` is told by its own
    type: one that claims to be a class, or whose ``__class__`` raises, is the ``dict`` it is."""
    held = {"type": "object", "properties": {"x": {"default": True}}}
    schema = shapes.SCHEMA_OBJECTS[name](held)

    given = _declared(entry, schema)
    plain = _declared(entry, held)

    assert given.ran == ()
    assert _types_in(_schema_of(given)) <= JSON_TYPES
    assert (given.envelope, given.version, given.texts) == (
        plain.envelope,
        plain.version,
        plain.texts,
    )
    assert shapes.hooks_that_fire(schema) == EVERY_HOOK


@pytest.mark.parametrize("name", ["claims-dict", "claims-bool", "object"])
def test_a_schema_object_that_is_no_dict_is_refused(name: str) -> None:
    """A tool's is asked one thing before that, whether it is a class: the one ``__class__`` the
    route still reads (INTROSPECTION-SPEC §1 rule 3 permits the check)."""
    schema: Any = shapes.SHAPES[name].make()

    declared = _declared("decorator", schema)
    carried = _declared("tool", schema)

    assert declared.ran == ()
    assert carried.ran == ("__getattribute__", "__class__")
    assert str(declared.refusal) == (
        f"args_schema= is a {type_identity(schema)}; it is a JSON Schema object "
        "(ir-field-ledger §3)"
    )
    assert _schema_of(carried) is None
    assert [warning.detail["why"] for warning in _unreadable(carried)] == [str(declared.refusal)]


def test_what_that_one_read_raises_leaves_extraction_as_raised() -> None:
    """As it did (DEC-51 §3.1, §3.4). A declaration reads no ``__class__`` and refuses the object."""
    schema: Any = shapes.SHAPES["class-raises"].make()

    assert "args_schema= is a " in str(_declared("decorator", schema).refusal)
    with pytest.raises(RuntimeError, match="^__class__ raised$"):
        _declared("tool", schema)


class _Arguments(BaseModel):
    query: str = "text"


class _StandsFor:
    """A proxy: it answers every read, ``__class__`` included, with what the object it holds does,
    and keeps the names it was asked for."""

    def __init__(self, held: object) -> None:
        self.held = held
        self.asked: set[str] = set()

    @property  # type: ignore[misc]
    def __class__(self) -> type:
        self.asked.add("__class__")
        return type(self.held)

    def __getattr__(self, name: str) -> object:
        self.asked.add(name)
        return getattr(self.held, name)


def test_a_proxy_standing_for_a_model_class_is_read_as_the_model() -> None:
    """Why that read stays: a tool may hold a model class behind a proxy, whose own type is no
    class. The model's schema is carried where pydantic's ``issubclass`` follows a proxy, and the
    ``TypeError`` leaves where it does not; both as before. What is asked of the proxy is its
    ``__class__``, the one attribute ``issubclass`` reads, and the model's schema."""
    proxy: Any = _StandsFor(_Arguments)
    model: Any = _Arguments
    another: Any = _StandsFor(_Arguments)  # so that what `proxy` is asked is extraction's alone
    try:
        followed = issubclass(another, BaseModel)
    except TypeError:
        with pytest.raises(TypeError, match="issubclass"):
            _declared("tool", proxy)
        assert proxy.asked == {"__class__", "__pydantic_decorators__"}
        return

    assert followed
    assert _schema_of(_declared("tool", model)) == model.model_json_schema()
    assert _declared("tool", proxy).texts == _declared("tool", model).texts
    assert proxy.asked == {"__class__", "__bases__", "model_json_schema"}


# ── 4. JSON data ─────────────────────────────────────────────────────────────────────────

#: Every JSON type, at every depth, in the spellings Python has for them.
EVERY_JSON_VALUE: Final[dict[str, Any]] = {
    "type": "object",
    "nothing": None,
    "yes": True,
    "no": False,
    "integers": [0, 1, -1, 2**53 - 1, -(2**53) + 1],
    "numbers": [0.5, -0.0, 1e21, 1e-7, 5.0],
    "text": ["", "text", "é", "\U0001f600", '"\\\n'],
    "nested": ({"a": [{"b": (True, None, 1)}]}, [], {}, ()),
}


@pytest.mark.parametrize("entry", sorted(shapes.ENTRY_POINTS))
def test_json_data_keeps_the_digest_the_last_release_gave(entry: str) -> None:
    """The digest is ``gebra 0.2.0``'s, measured on that release: what a value *is* decides what is
    written, and JSON data was written this way before."""
    given = _declared(entry, EVERY_JSON_VALUE)

    assert given.version == (
        "sha256:37e88bb8ac16d9d91a1b3a0cf596f8fe6a933b21d5f5c79e80984bac5f3b92b7"
    )
    assert _types_in(_schema_of(given)) <= JSON_TYPES


# ── 5. Documents and models built by hand ────────────────────────────────────────────────


def _document(annotations: Annotations, **state: StateField | str) -> WorkflowIR:
    return WorkflowIR(
        ir_version="1.0",
        state=state or None,
        nodes=(Node(id="n", annotations=annotations),),
        edges=(),
        entry="n",
        finish="n",
    )


@pytest.mark.parametrize("name", list(shapes.SHAPES))
def test_a_document_built_by_hand_is_hashed_and_dumped_by_the_same_readings(name: str) -> None:
    """The IR model keeps an ``args_schema`` as it is given, so a document built in Python can hold
    an author's object the declaration never saw. The hash and the dump then read it as they read
    any foreign value: by its own type, to data or to their own refusal.

    The hash runs nothing of it. A dump runs pydantic's own ``model_dump`` first, and that asks an
    object it does not know for attributes of its own; no rendering is among what it asks.
    """
    shape = shapes.SHAPES[name]
    value = shape.make()
    document = _document(Annotations(args_schema=shapes.schema_holding(value)))
    plain = _document(Annotations(args_schema=shapes.schema_holding(shape.like)))

    hashed, ran = _outcome(lambda _: graph_version(document), None)
    expected, _ = _outcome(lambda _: graph_version(plain), None)
    assert ran == []
    assert hashed == _naming(str(expected), shape, value)

    for dump in (dump_json, dump_yaml):
        dumped, ran = _outcome(lambda _, dump=dump: dump(document), None)  # type: ignore[misc]
        expected, _ = _outcome(lambda _, dump=dump: dump(plain), None)  # type: ignore[misc]
        assert dumped == _naming(str(expected), shape, value)
        assert not {"__str__", "__repr__", "__format__"} & set(ran)


def _carrying(schema: dict[str, Any]) -> Any:
    """A workflow whose node carries a contract around ``schema`` that no declaration made."""

    def node(state: shapes.SchemaState) -> dict[str, Any]:
        raise shapes.SchemaValueSentinelError("a node body was run")

    carrier: Any = node
    carrier.__gebra_contract__ = NodeContract(args_schema=schema)
    return shapes._wired(carrier)


def _set_by_hand(value: object) -> Any:
    """The same, around a schema that holds ``value``."""
    return _carrying(shapes.schema_holding(value))


@pytest.mark.parametrize("name", ["claims-bool", "claims-int", "class-raises", "object"])
def test_a_contract_set_by_hand_around_such_an_object_ends_in_pydantics_error(name: str) -> None:
    """No declaration made it, so none refused the object, and it is treated as one that claims
    nothing always was: the resolution discards the slot and describes what it discards through
    pydantic's serializer, which raises. What runs of the object there is what that serializer asks:
    attributes of it, and its class for a name. No rendering of the object's own does."""
    workflow = _set_by_hand(shapes.SHAPES[name].make())
    with shapes.recording() as ran:
        with pytest.raises(PydanticSerializationError):
            gebra.extract(workflow)
        seen = set(ran)

    asked = {"__class__", "__getattribute__", "__getattr__", "type.__repr__"}
    assert seen - {"type.__hash__"} == asked  # the class is hashed on some environments only


@pytest.mark.parametrize(
    "name",
    [
        "claims-bool",
        "claims-bool-through-getattribute",
        *(f"claims-{claimed.__name__}" for claimed in (int, float, str, dict, list, tuple)),
    ],
)
def test_a_class_met_again_in_a_contract_set_by_hand_is_compared_by_its_metaclass(
    name: str,
) -> None:
    """What pydantic's serializer runs of such an object turns on whether the process has met its
    class: pydantic 2.14 asks an abstract class about it, and what ``abc`` keeps of the answer is
    kept by the class, hashed the first time and compared the next, through the class's metaclass.
    Both runs are held between what every release asks and that one hook more. No rendering of the
    object's own is among them."""
    value = shapes.SHAPES[name].make()
    met = []
    for holding in (value, type(value)()):
        workflow = _carrying({"default": holding})
        with shapes.recording() as ran:
            with pytest.raises(PydanticSerializationError):
                gebra.extract(workflow)
            met.append(set(ran))
    first, second = met

    asked = {"__class__", "__getattribute__", "__getattr__", "type.__repr__"}
    assert first - {"type.__hash__"} == asked
    assert second - {"type.__eq__"} == asked
    release = tuple(int(part) for part in PYDANTIC_VERSION.split(".")[:2])
    if release <= (2, 14):  # as measured; a later release is held to the bounds alone
        asks = release == (2, 14)
        assert ("type.__hash__" in first, "type.__eq__" in second) == (asks, asks)
    assert shapes.hooks_that_fire(value) == EVERY_HOOK


@pytest.mark.parametrize(
    ("name", "error"),
    [
        ("nan-that-claims-bool", None),
        ("int-that-claims-bool-holding-too-much", None),
        ("surrogate-that-claims-bool", UnicodeEncodeError),
        ("dict-that-claims-bool-around-an-object", PydanticSerializationError),
    ],
)
def test_a_subclass_refused_in_a_contract_set_by_hand_is_asked_for_attributes(
    name: str, error: type[Exception] | None
) -> None:
    """A subclass the hash refuses is discarded and described the same way, and pydantic reads it by
    its attributes. A number then leaves the slot out with its warning; a text with no UTF-8 form
    and a ``dict`` around an object end in the serializer's own errors."""
    workflow = _set_by_hand(shapes.SHAPES[name].make())
    with shapes.recording() as ran:
        if error is None:
            envelope = gebra.extract(workflow)
            annotations = envelope.ir.nodes[0].annotations
            assert annotations is None or annotations.args_schema is None
            assert "slot-not-carriable" in [(w.detail or {}).get("rule") for w in envelope.warnings]
        else:
            with pytest.raises(error):
                gebra.extract(workflow)
        seen = set(ran)

    assert seen == {"__getattribute__", "__getattr__"}


@pytest.mark.parametrize("name", list(shapes.NUMBER_KEYS))
def test_a_number_key_in_a_contract_set_by_hand_is_rendered_into_the_warning(name: str) -> None:
    """A rendering that is left, pinned as it stands. The hash refuses a key that is a number, so
    the slot is discarded, and pydantic's serializer makes a member name of the key for the
    warning's ``detail`` by the key's own ``str()``. A key that claims ``str`` ended in a
    ``TypeError`` before it came to that; one that claims nothing came to it on ``0.2.0`` too."""
    shape = shapes.NUMBER_KEYS[name]
    key = shape.make()
    workflow = _carrying({"properties": {key: {"type": "string"}}})
    with shapes.recording() as ran:
        envelope = gebra.extract(workflow)
        seen = set(ran)

    annotations = envelope.ir.nodes[0].annotations
    assert annotations is None or annotations.args_schema is None
    (dropped,) = [
        warning
        for warning in envelope.warnings
        if (warning.detail or {}).get("rule") == "slot-not-carriable"
    ]
    assert dropped.detail["values"]["discarded"] == {"properties": {shape.text: {"type": "string"}}}
    assert _types_in(dropped.detail["values"]) <= JSON_TYPES
    assert seen == {"__getattribute__", "__getattr__", *shape.renders}
    assert shapes.hooks_that_fire(key) == EVERY_HOOK


class _KeyThatClaimsBool(IdempotentKey):
    @property  # type: ignore[misc]
    def __class__(self) -> type:
        return bool


class _SpecThatClaimsBool(DeterministicSpec):
    @property  # type: ignore[misc]
    def __class__(self) -> type:
        return bool


class _FieldThatClaimsStr(StateField):
    @property  # type: ignore[misc]
    def __class__(self) -> type:
        return str


def test_a_model_an_author_subclassed_is_hashed_as_the_model_it_is() -> None:
    """Validation keeps an instance of a subclass as it is given, and two slots and a state value
    have a scalar form beside their object form: which form a value has is asked of its own type."""
    claiming = _document(
        Annotations(
            idempotent=_KeyThatClaimsBool(key="k"),
            deterministic=_SpecThatClaimsBool(seed=7, temperature=0.5),
        ),
        k=_FieldThatClaimsStr(type="str", reducer="operator.add"),
    )
    honest = _document(
        Annotations(
            idempotent=IdempotentKey(key="k"),
            deterministic=DeterministicSpec(seed=7, temperature=0.5),
        ),
        k=StateField(type="str", reducer="operator.add"),
    )

    assert claiming.state is not None and claiming.nodes[0].annotations is not None
    assert type(claiming.state["k"]) is _FieldThatClaimsStr
    assert type(claiming.nodes[0].annotations.idempotent) is _KeyThatClaimsBool
    assert graph_version(claiming) == graph_version(honest)


def test_such_a_model_in_a_contract_set_by_hand_is_hashed_so_too() -> None:
    """A ``NodeContract`` keeps the model it is given, and extraction carries it into the IR."""

    def version(spec: DeterministicSpec) -> str:
        def node(state: shapes.SchemaState) -> dict[str, Any]:
            raise shapes.SchemaValueSentinelError("a node body was run")

        carrier: Any = node
        carrier.__gebra_contract__ = NodeContract(deterministic=spec)
        return gebra.extract(shapes._wired(carrier)).graph_version()

    assert version(_SpecThatClaimsBool(seed=7, temperature=0.5)) == version(
        DeterministicSpec(seed=7, temperature=0.5)
    )


# ── 6. The boolean slots beside it ───────────────────────────────────────────────────────


@pytest.mark.parametrize("slot", ["pure", "idempotent", "deterministic"])
def test_a_boolean_slot_carries_true_or_false_and_never_the_object(slot: str) -> None:
    """As found, and left so: these three ask ``bool()`` of what passed for one, inside the
    author's own call of the decorator, and carry the ``True`` or ``False`` it answers. What the
    ``args_schema`` handed on was the object itself; nothing here did, so extraction, the hash and
    the dumps meet nothing of the author's."""

    def node(state: shapes.SchemaState) -> dict[str, Any]:
        raise shapes.SchemaValueSentinelError("a node body was run")

    names = ["claims-bool", "int-that-claims-bool", "str-that-claims-bool", "dict-that-claims-bool"]
    names += ["lists-bool", "lists-bool-holding-nought"] if shapes.LISTS_BOOL else []
    for name in names:
        value = shapes.SHAPES[name].make()
        said = bool(value)
        declaration: Any = {slot: value}
        declared: Any = gebra.contract(**declaration)(node)
        contract: NodeContract = declared.__gebra_contract__

        assert contract.slot_value(slot) is said, name  # type: ignore[arg-type]
        with shapes.recording() as ran:
            envelope = gebra.extract(shapes._wired(declared))
            envelope.graph_version()
            dump_json(envelope.ir)
            seen = list(ran)
        assert (name, seen) == (name, [])
        vars(node).clear()


# ── type_name ────────────────────────────────────────────────────────────────────────────


class _TextWithHooks(str):
    """A ``__name__`` assigned by hand: a ``str`` subclass whose renderings record."""

    def __str__(self) -> str:
        shapes.record("__str__")
        return AUTHORS_TEXT

    def __format__(self, spec: str) -> str:
        shapes.record("__format__")
        return AUTHORS_TEXT


def test_a_types_bare_name_is_read_with_nothing_of_it_run() -> None:
    """The name the refusals above hold, off the type's own slot: ``__name__`` through the metaclass
    would have run its ``__getattribute__``, and the name may itself be an author's ``str``."""
    named, renamed = shapes.recording_class("Named")(), shapes.recording_class("Before")()
    type(renamed).__name__ = _TextWithHooks("After")

    with shapes.recording() as ran:
        names = [naming.type_name(value) for value in (named, renamed, 1, None)]
        seen = list(ran)

    assert names == ["Named", "After", "int", "NoneType"]
    assert {type(name) for name in names} == {str}
    assert seen == []
    with shapes.recording() as ran:
        f"{type(renamed).__name__}"
        assert ran == ["type.__getattribute__", "__format__"]
    # Why the reading substitutes nothing: no class has a name UTF-8 cannot encode.
    with pytest.raises(UnicodeEncodeError):
        type(renamed).__name__ = "lone\ud800surrogate"


# ── 7. WA-07 — the tripwire for the route, and the two verbs ─────────────────────────────

#: The guarded child: the name and connection calls raise from the first line, and a socket and
#: ``StateGraph.compile`` once the imports are done and the shapes made; then every shape goes
#: through both entry points with the recorders on.
_TRIPWIRE = """
import socket, sys

attempts = []


def _refuse(name):
    def reached(*args, **kwargs):
        attempts.append(name)
        raise AssertionError(name + " was reached")
    return reached


class _RefusedSocket(socket.socket):
    def __new__(cls, *args, **kwargs):
        attempts.append("socket")
        raise AssertionError("a socket was created")


for name in ("getaddrinfo", "gethostbyname", "create_connection"):
    setattr(socket, name, _refuse(name))

import gebra
from gebra.annotations import GebraContractError
from gebra.ir.serialization import dump_json, dump_yaml
from langgraph.graph.state import StateGraph
from tests.sample_workflows import schema_value_shapes as shapes

value = shapes.SHAPES["claims-bool"].make()


def assert_silent():
    assert shapes.RECORDER.ran == [], f"recorded: {shapes.RECORDER.ran}"


held = [
    (entry, shapes.schema_holding(shape.make()))
    for entry in sorted(shapes.ENTRY_POINTS)
    for shape in shapes.SHAPES.values()
]
socket.socket = _RefusedSocket
StateGraph.compile = _refuse("StateGraph.compile")

carried = refused = 0
workflow = None
with shapes.recording():
    for entry, schema in held:
        try:
            workflow = shapes.ENTRY_POINTS[entry](schema)
        except GebraContractError:
            refused += 1
            continue
        envelope = gebra.extract(workflow)
        envelope.graph_version()
        dump_json(envelope.ir), dump_yaml(envelope.ir)
        carried += 1
    assert_silent()
assert attempts == [], attempts
print("carried", carried, "refused", refused)
"""


def _guarded(probe: str = "") -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-c", _TRIPWIRE + probe],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )


def test_the_route_invokes_nothing_compiles_nothing_and_connects_to_nothing() -> None:
    """Every shape through both entry points in a fresh interpreter, counted: a tool's schema always
    ends in a document, a declaration in a document or in its refusal."""
    plain = [shapes.schema_holding(shape.like) for shape in shapes.SHAPES.values()]
    refused = sum(_declared("decorator", schema).refusal is not None for schema in plain)
    result = _guarded()

    assert result.returncode == 0, result.stderr
    assert result.stdout.split() == [
        *("carried", str(2 * len(shapes.SHAPES) - refused)),
        *("refused", str(refused)),
    ]


@pytest.mark.parametrize(
    ("probe", "reached"),
    [
        ("workflow.compile()\n", "StateGraph.compile was reached"),
        ("socket.socket()\n", "a socket was created"),
        ("socket.getaddrinfo('example.invalid', 80)\n", "getaddrinfo was reached"),
        ("socket.gethostbyname('example.invalid')\n", "gethostbyname was reached"),
        ("socket.create_connection(('example.invalid', 80))\n", "create_connection was reached"),
        ("shapes.tool_workflow({}).nodes['node'].runnable.func()\n", "a tool body was run"),
        ("shapes.decorated_workflow({}).nodes['node'].runnable.func({})\n", "a node body was run"),
        ("shapes.RECORDER.on = True; str(value); assert_silent()\n", "recorded: ['__str__']"),
    ],
    ids=["compile", "socket", "getaddrinfo", "gethostbyname", "create_connection"]
    + ["tool-body", "node-body", "recorder"],
)
def test_each_raiser_of_the_guarded_child_is_armed(probe: str, reached: str) -> None:
    """Run after the child's own assertions, so each was live at the end of the run that claimed."""
    result = _guarded(probe)

    assert result.returncode != 0
    assert reached in result.stderr


#: A workflow file as an author would have one, around one schema: the recorders go on before the
#: schema is declared, and what ran is written at exit.
_WORKFLOW = """
import atexit, sys

from tests.sample_workflows import schema_value_shapes as shapes


@atexit.register
def report():
    shapes.RECORDER.on = False
    print("RAN", *sorted(set(shapes.RECORDER.ran)), file=sys.stderr)


schema = {schema}
shapes.RECORDER.on = True
{first}
graph = shapes.ENTRY_POINTS[{entry!r}](schema)
"""

#: Exit codes of ``verify``, then of ``snapshot`` and ``snapshot`` again, by whether the schema is
#: JSON data by its values' own types. A declaration that refuses its schema is an input error of
#: both verbs.
_EXITS: Final = {
    ("tool", True): (0, 0, 0),
    ("tool", False): (0, 0, 0),
    ("decorator", True): (0, 0, 0),
    ("decorator", False): (2, 2, 2),
}


def _schemas_for_the_verbs() -> dict[str, tuple[str, bool]]:
    """Each as the source that makes it, and whether it is JSON data by its values' own types."""
    names = ["claims-bool", "claims-bool-with-no-str", "int-that-claims-bool", "claims-int"]
    names += ["class-raises"]
    names += ["lists-bool", "lists-bool-with-no-str"] if shapes.LISTS_BOOL else []
    return {
        **{
            name: (
                f"shapes.schema_holding(shapes.SHAPES[{name!r}].make())",
                shapes.SHAPES[name].like is not shapes.NO_JSON,
            )
            for name in names
        },
        "key": ("{'properties': {shapes.KEYS['claims-str'](): 1}}", False),
        "schema-object": ("shapes.SCHEMA_OBJECTS['class-raises']({'type': 'object'})", True),
    }


def test_verify_and_snapshot_run_nothing_of_such_a_value_and_settle(tmp_path: Path) -> None:
    """The two verbs as processes, ``snapshot`` twice: what the first stores, the second finds."""
    schemas = _schemas_for_the_verbs()
    cases = [(entry, name) for entry in sorted(shapes.ENTRY_POINTS) for name in schemas]

    def run(case: tuple[str, str], first: str = "") -> tuple[tuple[int, ...], list[str], list[str]]:
        entry, name = case
        directory = tmp_path / f"{entry}-{name}{'-control' if first else ''}"
        directory.mkdir()
        text = _WORKFLOW.format(schema=schemas[name][0], entry=entry, first=first)
        (directory / "wf.py").write_text(text, encoding="utf-8")
        results = [
            run_gebra("verify", "wf:graph", cwd=directory),
            run_gebra("snapshot", "wf:graph", "--store", ".gebra", cwd=directory),
            run_gebra("snapshot", "wf:graph", "--store", ".gebra", cwd=directory),
        ]
        reports = [line for r in results for line in r.stderr.splitlines() if line[:3] == "RAN"]
        return tuple(r.exit_code for r in results), reports, [r.stdout for r in results]

    with ThreadPoolExecutor(max_workers=6) as pool:
        ran = dict(zip(cases, pool.map(run, cases), strict=True))

    for (entry, name), (exits, reports, said) in ran.items():
        assert (entry, name, exits) == (entry, name, _EXITS[entry, schemas[name][1]])
        assert (entry, name, reports) == (entry, name, ["RAN"] * 3)
        if exits[0] == 0:
            assert "recorded 1.0.0.0" in said[1]
            assert "nothing moved" in said[2]

    # The control: the same workflow, rendering the value itself before it is declared.
    _, reports, _ = run(("tool", "claims-bool"), "str(schema['properties']['x']['default'])")
    assert reports == ["RAN __str__"] * 3
