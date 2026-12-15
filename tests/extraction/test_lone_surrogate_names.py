"""EX-36 — names that hold a lone surrogate: absent digests, and DEC-50 §3.10's first three members.

**The digest path** (INTROSPECTION-SPEC §7.4 (d)'s last rule; ratified — DEC-44 §3.4). Where a class
identity §7.4 writes into digest input — (c)'s ``"provider"``, or (d)'s marker for an
unrepresentable object anywhere in C or in (b)'s prompt form — holds a lone surrogate, that node's
``config_digest`` or ``prompt_digest`` is absent with one ``unsupported-construct``
(``class-identity-unencodable``) naming the node and naming the class by EX-30's reading
(:func:`gebra.naming.class_identity`): never a re-spelled identity, never a partial digest, never an
exception. Every such source made ``gebra.extract()`` raise ``CanonicalizationError`` on the tree
the card started from.

**DEC-50 §3.10's first three members**, each on the builder path, the builder-primary compiled
path and an expanded child level: a channel's declared type whose rendering holds a lone surrogate
stays under the ``type:unrepresentable`` sentinel, warned ``state-type-unrepresentable``, the key
in Σ; a reducer whose rendered name holds one is the marker ``reducer:unrepresentable``, warned
``state-reducer-unnameable``; a ``retry_on`` name that holds one makes the whole trigger set opaque,
``retry_on: []`` with ``retry-on-opaque``, the warning a callable ``retry_on`` takes. Before the
change a name that is an exact ``str`` gave a document whose ``graph_version`` raised, and a channel
type's or a ``retry_on`` class's ``__qualname__`` that is a ``str`` subclass made ``gebra.extract()``
raise pydantic's ``ValidationError`` (DEC-50 §5 rows 10 and 12).

**What does not move.** Each twin — the same source with names UTF-8 encodes, and the sources that
reach the same posture by a route every release has had — keeps the ``graph_version`` the
development line gave it before the card (``lone_surrogate_dev_line.json``, measured by that tree's
library in the five langgraph and langchain-core pairs the tested matrix pins; a document carrying a
``config_digest`` moves with the substrate's model fields, so its pin is asserted where the running
pair was measured and skipped, with that reason, elsewhere, while its document is compared with its
twin's on every line); each new
channel-type and ``retry_on`` document is, byte for byte, the one that older route gives (a
``TypeVar``'s sentinel, a callable's opaque set).

**The tests' own reads** (the card's second box; PD-113 §13). Each is made after the renderer's or
the projection's reads, with no second read of the object, on ``str.__str__`` of the rendering where
``issubclass(type(rendering), str)``, and decided on code points
(:func:`gebra.extraction.base.holds_lone_surrogate`), which asks no codec. The tripwires below show
it: a ``str``-subclass name records no call; a metaclass sees the projection's one read of a
``retry_on`` class's name and no second; and with Python's ``strict`` error handler replaced by one
that answers with a replacement, every decision stands and the handler runs at no site this card
adds — each with its armed control in the same test.

Nothing here runs a node body, a lambda, a reducer or a retry predicate (``RAN``), or a model's
generation methods, properties, renderings or pydantic validators (``sentinel_digests.TRIPPED``):
the autouse fixture asserts both empty after every test.
"""

from __future__ import annotations

import codecs
import json
import sys
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from importlib.metadata import version
from pathlib import Path
from typing import Any

import pytest
from pydantic import ValidationError

from gebra.extraction import ExtractionEnvelope, extract, to_json
from gebra.extraction.digests import (
    UNREPRESENTABLE,
    PromptGap,
    coerce,
    config_form,
    digests_for,
    prompt_form,
)
from gebra.extraction.state import UNREPRESENTABLE_REDUCER, UNREPRESENTABLE_TYPE
from gebra.extraction.warnings import ExtractionWarning, ExtractionWarningCode
from gebra.ir.canonical import canonical_bytes
from gebra.ir.models import Node, StateField, Subgraph, WorkflowIR
from gebra.ir.models import RetryPolicy as ProjectedRetryPolicy
from gebra.naming import class_identity, digest_type_identity
from tests.extraction import lone_surrogate_sources as src
from tests.sample_workflows import sentinel_digests as sd

#: What the development line gave each twin before EX-36 (module docstring).
PINS: dict[str, Any] = json.loads(
    (Path(__file__).parent / "lone_surrogate_dev_line.json").read_text(encoding="utf-8")
)

#: The running substrate, in the form the pins are keyed by.
SUBSTRATE = f"langgraph {version('langgraph')} / langchain-core {version('langchain-core')}"


def _pinned(key: str) -> str:
    """A twin's ``graph_version`` before EX-36 — one every measured substrate gave alike."""
    value: str = PINS["graph_versions"][key]
    return value


def _pinned_if_general(key: str) -> str | None:
    """A ``graph_version`` before EX-36 that every measured substrate gave alike, or ``None`` for a
    document whose ``config_digest`` moves with the substrate — those are pinned per substrate in
    :func:`test_a_document_carrying_a_config_digest_is_the_one_it_was_on_this_substrate`."""
    value: str | None = PINS["graph_versions"].get(key)
    return value


#: The construct of (d)'s last rule's record (DEC-44 §3.4).
IDENTITY_UNENCODABLE = "class-identity-unencodable"

#: The sources DEC-50 §3.10's tests build, with the paths a ``str``-subclass name is read on.
SUBCLASS_NAMED = ("type-subclass", "type-list-member-subclass")
RETRY_SUBCLASS_NAMED = ("single-subclass", "sequence-subclass")


@pytest.fixture(autouse=True)
def _nothing_ran() -> Iterator[None]:
    src.RAN.clear()
    sd.TRIPPED.clear()
    src.CALLS.clear()
    src.NAME_READS.clear()
    yield
    assert src.RAN == [], src.RAN
    assert sd.TRIPPED == [], sd.TRIPPED


# ── Helpers ────────────────────────────────────────────────────────────────────────────────


def _armed_extract(workflow: object) -> ExtractionEnvelope:
    """``gebra.extract()`` with every model's pydantic validators armed (the sentinel pattern)."""
    with src.validators_armed():
        return extract(workflow)


def _records(envelope: ExtractionEnvelope, construct: str) -> list[ExtractionWarning]:
    return [
        warning
        for warning in envelope.warnings
        if warning.code is ExtractionWarningCode.UNSUPPORTED_CONSTRUCT
        and warning.detail["construct"] == construct
    ]


def _encodes_and_reloads(envelope: ExtractionEnvelope) -> None:
    """The envelope renders through ``to_json``, the text encodes as UTF-8, and it reloads equal."""
    rendered = to_json(envelope)
    rendered.encode("utf-8")
    assert ExtractionEnvelope.model_validate_json(rendered) == envelope


def _node(envelope: ExtractionEnvelope, node_id: str) -> Node:
    (node,) = (node for node in envelope.ir.nodes if node.id == node_id)
    return node


def _level(envelope: ExtractionEnvelope, path: str) -> WorkflowIR | Subgraph:
    """The level a member's source is read at: the document, or the child ``sub`` carries."""
    if path != "child":
        return envelope.ir
    carrier = _node(envelope, "sub")
    assert carrier.subgraph is not None
    return carrier.subgraph


def _id(path: str, name: str) -> str:
    return f"sub/{name}" if path == "child" else name


def _canonical(envelope: ExtractionEnvelope) -> Any:
    return json.loads(canonical_bytes(envelope.ir))


def _without_digest(document: Any, node_id: str, digest: str) -> Any:
    """``document`` (canonical JSON) with ``digest`` taken off node ``node_id``'s annotations."""
    for node in document["nodes"]:
        if node["id"] == node_id:
            annotations = node["annotations"]
            del annotations[digest]
            if not annotations:
                del node["annotations"]
            return document
    raise AssertionError(f"no node {node_id!r}")


def _state_of(document: Any, path: str) -> Any:
    """The canonical ``state`` object of the level ``path`` reads."""
    if path != "child":
        return document["state"]
    (carrier,) = (node for node in document["nodes"] if node["id"] == "sub")
    return carrier["subgraph"]["state"]


def _assert_absent_and_recorded(shape: src.DigestShape, envelope: ExtractionEnvelope) -> None:
    """The node's digest absent, one record naming the node and the class, the envelope whole."""
    node = _node(envelope, shape.node)
    assert node.annotations is None or getattr(node.annotations, shape.digest) is None
    (record,) = _records(envelope, IDENTITY_UNENCODABLE)
    assert record.node == shape.node
    assert record.detail["location"] == {
        "node": shape.node,
        "offender": class_identity(shape.offender),
        **shape.where,
    }
    assert record.detail["ir_partial"] is True
    assert shape.digest in record.message
    envelope.graph_version()
    _encodes_and_reloads(envelope)


def _assert_the_validators_record() -> None:
    """The armed control for the models' validators: each, armed on its own, records and raises
    when a model is validated — so ``TRIPPED`` staying empty across an extraction says something."""
    for which in ("before", "after"):
        with src.validators_armed(which), pytest.raises(sd.DigestSentinelError):
            src.PlainNamedModel()
        assert sd.TRIPPED == [f"a model validator (mode='{which}') ran"]
        sd.TRIPPED.clear()


@contextmanager
def _strict_replaced() -> Iterator[list[str]]:
    """Python's ``strict`` error handler replaced, for the block, by one that records which
    function asked and answers with a replacement — the handler DEC-49 §5 row N5 and DEC-50 §5 row
    12 measured — and put back in a ``finally``. A codec asked whether a text holding a lone
    surrogate encodes answers "yes" under it, and the record names the asker."""
    original = codecs.lookup_error("strict")
    asked: list[str] = []

    def replacing(error: UnicodeError) -> tuple[str, int]:
        frame = sys._getframe(1)
        asked.append(f"{frame.f_globals.get('__name__')}:{frame.f_code.co_name}")
        end: int = error.end  # type: ignore[attr-defined]
        return ("?", end)

    codecs.register_error("strict", replacing)
    try:
        yield asked
    finally:
        codecs.register_error("strict", original)


# ── A: a class identity holding a lone surrogate, as digest input (DEC-44 §3.4) ─────────────


@pytest.mark.parametrize("name", sorted(src.PD_085_SHAPES))
def test_pd_085s_shapes_extract_with_the_digest_absent_and_one_record(name: str) -> None:
    """PD-085 §2.5's five shapes (a model class whose qualified name holds a lone surrogate, as a
    node on the builder and builder-primary compiled paths and in a chain on the LCEL path; one
    whose module does, in its first dotted segment; a model field holding a value of a class so
    named) and §2.15's two (a static message holding such a value, in ``prompt | model`` on the
    LCEL path and as a node of its own): each extracts, the carrier's digest absent, one
    ``class-identity-unencodable`` naming the node and the class by its message reading, and the
    envelope renders through ``to_json`` — with every model's validators armed."""
    shape = src.PD_085_SHAPES[name]

    envelope = _armed_extract(shape.make())

    _assert_absent_and_recorded(shape, envelope)
    _assert_the_validators_record()


@pytest.mark.parametrize("name", sorted(src.FURTHER_SHAPES))
def test_a_set_member_and_a_bound_overlay_leave_the_digest_absent_the_same_way(name: str) -> None:
    """The marker as a set's member — rule 11 sorts a set by canonical bytes, which such a marker
    has none of — and in a binding's overlay (``"bound"``): the same outcome, the place named."""
    shape = src.FURTHER_SHAPES[name]

    envelope = _armed_extract(shape.make())

    _assert_absent_and_recorded(shape, envelope)


@pytest.mark.parametrize("name", sorted({**src.PD_085_SHAPES, **src.FURTHER_SHAPES}))
def test_the_document_is_its_twins_with_that_one_digest_gone(name: str) -> None:
    """No other digest moves: the document is its twin's — the same source with names UTF-8
    encodes, whose ``graph_version`` is the development line's before the card — with that one
    node's digest taken off; and its warnings are the twin's and the one record."""
    shape = {**src.PD_085_SHAPES, **src.FURTHER_SHAPES}[name]

    twin = _armed_extract(shape.twin())
    envelope = _armed_extract(shape.make())

    pinned = _pinned_if_general(f"digest-twin {name}")
    if pinned is not None:
        assert twin.graph_version() == pinned
    assert _canonical(envelope) == _without_digest(_canonical(twin), shape.node, shape.digest)
    (record,) = _records(envelope, IDENTITY_UNENCODABLE)
    assert [w for w in envelope.warnings if w is not record] == list(twin.warnings)


def test_two_classes_met_in_one_set_name_the_same_one_whatever_its_order() -> None:
    """Two such classes in one set: the record names the one whose identity as written sorts first
    — the exact spelling the walk holds, compared by code point — whichever order the set is
    iterated in; the control shows the two sets are met in opposite orders, so it is the ordering of
    the spellings that decides, not the set's own order. Nothing of either class is read through
    its metaclass, which records every read routed through it — the control reads a name through
    it and is recorded."""
    orders: list[tuple[str, ...]] = []
    named: list[object] = []
    for slots in ((1, 2), (2, 1)):
        members = frozenset({src.SlottedQualnameValue(slots[0]), src.SlottedModuleValue(slots[1])})
        orders.append(tuple(class_identity(type(m)) for m in frozenset.__iter__(members)))
        workflow = src.one_node(src.PlainNamedModel(plumbing=members))
        src.NAME_READS.clear()
        src.HOOK_READS.clear()

        envelope = _armed_extract(workflow)

        assert src.HOOK_READS == []
        assert src.NAME_READS == []
        (record,) = _records(envelope, IDENTITY_UNENCODABLE)
        named.append(record.detail["location"]["offender"])
    first = min((src.SlottedQualnameValue(0), src.SlottedModuleValue(0)), key=digest_type_identity)
    assert orders[0] == tuple(reversed(orders[1]))
    assert named == [class_identity(type(first))] * 2
    assert "\ud800" in src.SlottedQualnameValue.__qualname__
    assert src.NAME_READS == ["__qualname__"]
    assert src.HOOK_READS == ["__qualname__"]


def test_a_sets_classes_are_ordered_without_asking_a_codec() -> None:
    """With ``strict`` replaced by a handler that answers with a replacement, the only ask from
    ``gebra`` in extracting a set of two such classes is the record's naming of the one it names
    (``gebra.naming._encodes``, EX-30's reading, EX-46's census): the set's ordering reads the
    spellings the walk holds and asks no codec. The control: the handler records a codec's ask."""
    members = frozenset({src.SlottedQualnameValue(1), src.SlottedModuleValue(2)})
    workflow = src.one_node(src.PlainNamedModel(plumbing=members))

    with _strict_replaced() as asked, src.validators_armed():
        envelope = extract(workflow)

    assert len(_records(envelope, IDENTITY_UNENCODABLE)) == 1
    assert [where for where in asked if where.startswith("gebra.")] == ["gebra.naming:_encodes"]
    with _strict_replaced() as control:
        assert "k\ud800".encode() == b"k?"
    assert control == [f"{__name__}:test_a_sets_classes_are_ordered_without_asking_a_codec"]


@pytest.mark.parametrize(
    ("make", "pin", "construct"),
    [
        (src.needy_constructed, "needy", "model-field-unreadable"),
        (src.needy_with_a_marker, "needy-marker", "model-field-unreadable"),
        (src.prompt_with_a_gap, "gap", "prompt-template-not-carried"),
    ],
)
def test_an_earlier_rule_still_decides_where_it_decided_before(
    make: Callable[[], object], pin: str, construct: str
) -> None:
    """Three sources holding such a class extracted before the change, because an earlier rule
    stopped the input first — (e)'s ``model_construct`` edge, met before the class or after a field
    holding a value of it, and a gap of (b)'s closed vocabulary later in the template. Each keeps
    its document and its record, and gains no new one."""
    envelope = _armed_extract(make())

    assert envelope.graph_version() == _pinned(pin)
    constructs = [w.detail["construct"] for w in envelope.warnings if "construct" in w.detail]
    assert construct in constructs
    assert IDENTITY_UNENCODABLE not in constructs
    _encodes_and_reloads(envelope)


@pytest.mark.parametrize(
    ("make", "pin", "digest"),
    [
        (src.discarded_mapping, "discarded", "config_digest"),
        (src.discarded_in_a_prompt, "discarded-prompt", "prompt_digest"),
    ],
    ids=["config-surface", "prompt-form"],
)
def test_a_class_whose_identity_never_reaches_the_input_decides_nothing(
    make: Callable[..., Any], pin: str, digest: str
) -> None:
    """(d) rule 9 gives a whole mapping the ``"mapping:key"`` marker when one of its keys has no
    member name — after the members before that key were coerced. A value of such a class among
    those members never reaches the input, in C or in M: the node keeps its digest, the document is
    its twin's (a plain-named value there) and the one the development line gave it, and no record
    is written."""
    envelope = _armed_extract(make())

    twin = _armed_extract(make(src.PlainNamedValue()))
    assert envelope.graph_version() == twin.graph_version()
    pinned = _pinned_if_general(pin)
    if pinned is not None:
        assert envelope.graph_version() == pinned
    annotations = _node(envelope, "model").annotations
    assert annotations is not None and getattr(annotations, digest) is not None
    assert _records(envelope, IDENTITY_UNENCODABLE) == []


def test_the_public_helpers_write_the_identity_as_the_classs_names_hold_it() -> None:
    """``coerce`` and ``config_form`` write what they wrote before — the class identity as the
    class's names hold it, nothing re-spelled (DEC-44 §3.4: no substitute spelling); ``prompt_form``,
    which serializes, answers with a gap naming the class where it raised before; and
    ``digests_for`` gives the node no digest and the one record."""
    value = src.SurrogateNamedValue()
    model = src.QualnameHoldsASurrogate()

    assert digest_type_identity(value) == "tests:Value\ud800"
    assert coerce(value) == {UNREPRESENTABLE: "tests:Value\ud800"}
    form = config_form(model)
    assert form is not None and form["provider"] == "tests:Qualname\ud800Model"
    assert prompt_form(src.prompt_holding(value)) == PromptGap(
        class_identity(src.SurrogateNamedValue),
        {"item": 0, "why": "class-identity-lone-surrogate"},
    )
    with src.validators_armed():
        digests = digests_for("n", model)
    assert (digests.config, digests.prompt) == (None, None)
    (record,) = digests.warnings
    assert record.detail["location"] == {
        "node": "n",
        "offender": "tests:<unnamed>",
        "member": "provider",
    }


def test_the_digest_decision_asks_no_codec_under_a_replacing_strict_handler() -> None:
    """With ``strict`` replaced by a handler that answers with a replacement, the node's digest is
    still absent with one record — the decision reads code points, so the handler's "it encodes"
    never reaches it, and the handler runs at no frame in ``gebra.extraction`` or ``gebra.ir``
    (whose own codec tests, EX-46's, are asked only about texts that encode here). The handler
    runs first where the record's message reading names the class (``gebra.naming._encodes``,
    EX-30's reading — one of the codec tests card EX-46 owns), whose "it encodes" leaves the name
    unsubstituted, and then wherever pydantic converts that record's text: EX-46's limit, never a
    site this card adds. The armed control: the same handler, asked by a codec, runs and records."""
    shape = src.PD_085_SHAPES["2.5-qualname-builder"]
    workflow = shape.make()

    with _strict_replaced() as asked, src.validators_armed():
        envelope = extract(workflow)

    node = _node(envelope, shape.node)
    assert node.annotations is None or node.annotations.config_digest is None
    assert len(_records(envelope, IDENTITY_UNENCODABLE)) == 1
    assert asked[0] == "gebra.naming:_encodes"
    assert [where for where in asked if where.startswith(("gebra.extraction.", "gebra.ir."))] == []
    with _strict_replaced() as control:
        assert "k\ud800".encode() == b"k?"
    assert control == [
        f"{__name__}:test_the_digest_decision_asks_no_codec_under_a_replacing_strict_handler"
    ]


# ── B: DEC-50 §3.10's first three members ──────────────────────────────────────────────────


@pytest.mark.parametrize("path", src.PATHS)
@pytest.mark.parametrize("name", sorted(src.CHANNEL_SOURCES))
def test_a_channel_type_whose_rendering_holds_a_lone_surrogate_stays_under_the_sentinel(
    name: str, path: str
) -> None:
    """A channel's declared type whose rendering holds a lone surrogate — a class's qualified name,
    an exact ``str`` or a ``str`` subclass, alone or as a member of ``list[...]`` — is a type with
    no spelling: the key stays in Σ under ``type:unrepresentable``, warned
    ``state-type-unrepresentable`` (with ``level`` at a child level), and the document is the one a
    type with no spelling has always given (a ``TypeVar``'s), byte for byte."""
    envelope = extract(src.on_path(src.CHANNEL_SOURCES[name](), path))

    state = _level(envelope, path).state
    assert state is not None
    assert state["v"] == StateField(type=UNREPRESENTABLE_TYPE, optional=True)
    (record,) = _records(envelope, "state-type-unrepresentable")
    assert record.detail["location"] == {"state_key": "v"}
    assert record.detail.get("level") == ("sub" if path == "child" else None)
    assert record.detail["ir_partial"] is True
    assert "Channel\\ud800Type" in record.message
    assert envelope.graph_version() == _pinned(f"twin type-unspelled {path}")
    _encodes_and_reloads(envelope)


@pytest.mark.parametrize("path", src.PATHS)
@pytest.mark.parametrize("name", sorted(src.REDUCER_SOURCES))
def test_a_reducer_whose_rendered_name_holds_a_lone_surrogate_is_the_marker(
    name: str, path: str
) -> None:
    """A reducer whose rendered name holds a lone surrogate — a function's qualified name, or a
    callable instance's class's — is a reducer with no readable name: its ``reducer`` member is
    ``reducer:unrepresentable``, warned ``state-reducer-unnameable``, never omitted; the document
    is its plain twin's with that one member the marker."""
    twin = extract(src.on_path(src.TWINS["reducer-plain"](), path))
    envelope = extract(src.on_path(src.REDUCER_SOURCES[name](), path))

    state = _level(envelope, path).state
    assert state is not None
    assert state["v"] == StateField(type="list", reducer=UNREPRESENTABLE_REDUCER, optional=True)
    (record,) = _records(envelope, "state-reducer-unnameable")
    assert record.detail["location"] == {"state_key": "v"}
    assert record.detail.get("level") == ("sub" if path == "child" else None)
    assert "\\ud800" in record.message
    assert twin.graph_version() == _pinned(f"twin reducer-plain {path}")
    expected = _canonical(twin)
    _state_of(expected, path)["v"]["reducer"] = UNREPRESENTABLE_REDUCER
    assert _canonical(envelope) == expected
    _encodes_and_reloads(envelope)


@pytest.mark.parametrize("path", src.PATHS)
@pytest.mark.parametrize("name", sorted(src.RETRY_SOURCES))
def test_a_retry_on_name_holding_a_lone_surrogate_makes_the_whole_set_opaque(
    name: str, path: str
) -> None:
    """A ``retry_on`` class whose name holds a lone surrogate — alone or beside a plain one, its
    ``__qualname__`` an exact ``str`` or a ``str`` subclass — makes the trigger set opaque:
    ``retry_on: []`` with ``max_attempts`` kept and one ``retry-on-opaque``, never a partial set;
    the document is the one a callable ``retry_on`` has always given, byte for byte."""
    envelope = extract(src.on_path(src.RETRY_SOURCES[name](), path))

    (node,) = (node for node in _level(envelope, path).nodes if node.id == _id(path, "n"))
    assert node.annotations is not None
    assert node.annotations.retry_policy == ProjectedRetryPolicy(max_attempts=3, retry_on=())
    (record,) = _records(envelope, "retry-on-opaque")
    assert record.node == _id(path, "n")
    assert "lone surrogate" in record.message and "\\ud800" in record.message
    assert envelope.graph_version() == _pinned(f"twin retry-predicate {path}")
    _encodes_and_reloads(envelope)


@pytest.mark.parametrize("path", src.PATHS)
@pytest.mark.parametrize("twin", sorted(src.TWINS))
def test_every_twin_keeps_the_document_it_had(twin: str, path: str) -> None:
    """The twins — plain names, a ``str``-subclass name that encodes, a ``TypeVar``, a callable
    ``retry_on`` — extract to the documents the development line gave them before the card."""
    envelope = extract(src.on_path(src.TWINS[twin](), path))

    assert envelope.graph_version() == _pinned(f"twin {twin} {path}")
    assert src.CALLS == []


#: The sources of the pins whose value moves with the substrate, by pin.
_SUBSTRATE_PINNED: dict[str, Callable[[], object]] = {
    **{
        f"digest-twin {name}": shape.twin
        for name, shape in {**src.PD_085_SHAPES, **src.FURTHER_SHAPES}.items()
    },
    "discarded": src.discarded_mapping,
    "discarded-prompt": src.discarded_in_a_prompt,
}


@pytest.mark.parametrize(
    "key", sorted({key for pins in PINS["by_substrate"].values() for key in pins})
)
def test_a_document_carrying_a_config_digest_is_the_one_it_was_on_this_substrate(key: str) -> None:
    """A twin carrying a ``config_digest``, and the discarded mapping's source, keep the
    ``graph_version`` the development line gave them before the card — measured in each of the five
    langgraph and langchain-core pairs the tested matrix pins, since a ``config_digest`` moves with
    the substrate's model fields. On a pair not measured the test is skipped, with that reason."""
    pins = PINS["by_substrate"].get(SUBSTRATE)
    if pins is None:
        pytest.skip(f"no measurement of the development line before EX-36 on {SUBSTRATE}")

    envelope = _armed_extract(_SUBSTRATE_PINNED[key]())

    assert envelope.graph_version() == pins[key]


# ── The tests' own reads: tripwires, each with its armed control ───────────────────────────


@pytest.mark.parametrize("path", src.PATHS)
@pytest.mark.parametrize("name", [*SUBCLASS_NAMED, *RETRY_SUBCLASS_NAMED])
def test_a_str_subclass_name_has_none_of_its_methods_run(name: str, path: str) -> None:
    """A channel type's or a ``retry_on`` class's ``__qualname__`` that is a ``str`` subclass holding a
    lone surrogate: the test reads it through ``str.__str__`` where ``issubclass(type(name), str)``,
    and nothing else of it runs. (Before the change pydantic's ``ValidationError`` left
    ``gebra.extract()`` holding the name, nothing of it having run inside the extraction, and
    rendering that error ran the name's ``__repr__``.) The control: the name's own methods record
    when called."""
    sources = {**src.CHANNEL_SOURCES, **src.RETRY_SOURCES}
    workflow = src.on_path(sources[name](), path)
    src.CALLS.clear()

    extract(workflow)

    assert src.CALLS == []
    held = (
        src.ChannelTypeNamedByASubclass.__qualname__
        if name in SUBCLASS_NAMED
        else src.BoomNamedByASubclass.__qualname__
    )
    assert str(held) == str.__str__(held)
    assert src.CALLS == ["__str__"]


@pytest.mark.parametrize("path", src.PATHS)
def test_the_projection_reads_each_retry_on_name_once_and_no_second_time(path: str) -> None:
    """``retry_on`` names are read by the projection through each class's own attribute access, once
    per class — the read DEC-50 §3.10 names and leaves as found — and the test reads none again:
    a metaclass recording name reads sees one ``__qualname__`` per class. The control: a read
    through the class's attribute access records."""
    builder = src.retry_graph((src.PlainBoomUnderAMetaclass, src.BoomUnderAMetaclass))
    workflow = src.on_path(builder, path)
    src.NAME_READS.clear()

    envelope = extract(workflow)

    assert src.NAME_READS == ["__qualname__", "__qualname__"]
    assert len(_records(envelope, "retry-on-opaque")) == 1
    src.NAME_READS.clear()
    assert src.BoomUnderAMetaclass.__qualname__ == "Boom\ud800"
    assert src.NAME_READS == ["__qualname__"]


@pytest.mark.parametrize("path", src.PATHS)
@pytest.mark.parametrize(
    ("make", "twin", "held", "entry"),
    [
        (
            lambda: src.channel_graph(src.ChannelTypeUnderAMetaclass),
            lambda: src.channel_graph(src.PlainChannelTypeUnderAMetaclass),
            src.ChannelTypeUnderAMetaclass,
            StateField(type=UNREPRESENTABLE_TYPE, optional=True),
        ),
        (
            lambda: src.reducer_graph(src.CallableReducer()),
            lambda: src.reducer_graph(src.PlainCallableReducer()),
            src.CallableReducer,
            StateField(type="list", reducer=UNREPRESENTABLE_REDUCER, optional=True),
        ),
    ],
    ids=["channel-type", "callable-reducer"],
)
def test_the_rule_reads_nothing_through_the_metaclass_beyond_its_plain_twin(
    make: Callable[[], Any], twin: Callable[[], Any], held: type, entry: StateField, path: str
) -> None:
    """A channel's declared type and a callable reducer's class under a metaclass that records every
    read routed through it, each named with a lone surrogate, against a twin of plain names under
    the same metaclass: the extraction makes the reads its twin's makes and no more — for the
    channel type, the renderer's own ``__class__`` reads (``typing.get_origin``'s ``isinstance``, the
    residue EX-23's entry names), for the reducer none — and no name is read through it; the
    sentinel or the marker is written. The control: a read through the class's attribute access
    records."""
    reads: list[list[str]] = []
    names: list[list[str]] = []
    envelopes: list[ExtractionEnvelope] = []
    for build in (make, twin):
        workflow = src.on_path(build(), path)
        src.HOOK_READS.clear()
        src.NAME_READS.clear()
        envelopes.append(extract(workflow))
        reads.append(list(src.HOOK_READS))
        names.append(list(src.NAME_READS))

    assert reads[0] == reads[1]
    assert names == [[], []]
    state = _level(envelopes[0], path).state
    assert state is not None
    assert state["v"] == entry
    src.HOOK_READS.clear()
    assert "\ud800" in held.__qualname__
    assert src.HOOK_READS == ["__qualname__"]


@pytest.mark.parametrize("path", src.PATHS)
@pytest.mark.parametrize(
    ("make", "calls", "entry", "construct"),
    [
        (
            lambda: src.reducer_graph(src.reducer_named_by_a_subclass),
            ["__format__", "__str__"],
            StateField(type="list", reducer=UNREPRESENTABLE_REDUCER, optional=True),
            "state-reducer-unnameable",
        ),
        (
            lambda: src.reducer_graph(src.CallableReducerNamedByASubclass()),
            ["__eq__", "__format__", "__str__"],
            StateField(type="list", reducer=UNREPRESENTABLE_REDUCER, optional=True),
            "state-reducer-unnameable",
        ),
        (
            lambda: src.channel_graph(src.GenericNamedByASubclass[int]),
            ["__format__", "__str__"],
            StateField(type=UNREPRESENTABLE_TYPE, optional=True),
            "state-type-unrepresentable",
        ),
    ],
    ids=["reducer-function", "callable-reducer-class", "generic-origin"],
)
def test_the_renderers_residues_on_a_str_subclass_name_are_as_found(
    make: Callable[[], Any], calls: list[str], entry: StateField, construct: str, path: str
) -> None:
    """DEC-50 §3.10 names a residue and leaves it: the renderers' f-strings call a ``str``-subclass
    name's ``__format__``, and the ``str.__format__`` such a name inherits calls its ``__str__`` —
    DEC-50 §5 row 12: "the name's ``__format__`` and ``__str__`` having run" — at both sites, a
    reducer function's names (``state._callable_name``) and a generic origin's (``state._parameterized_
    name``); and a callable reducer's class name first meets ``_callable_name``'s comparison with the
    marker (its ``__eq__``). Pinned as found — the same calls on the tree the card started from —
    with the outcome the rule gives the rendering they return: the marker or the sentinel, warned."""
    workflow = src.on_path(make(), path)
    src.CALLS.clear()

    envelope = extract(workflow)

    assert src.CALLS == calls
    state = _level(envelope, path).state
    assert state is not None
    assert state["v"] == entry
    assert len(_records(envelope, construct)) == 1


@pytest.mark.parametrize("path", src.PATHS)
def test_a_callable_reducers_class_is_hashed_by_its_metaclass_as_found(path: str) -> None:
    """One more residue on the reducer path, left as found: ``state._callable_name`` looks the
    reducer's type up in a ``dict`` of the two function types, which runs the ``__hash__`` of that
    class's metaclass — once, the same on the tree the card started from. The marker is written.
    The control: the metaclass records a hash taken directly."""
    workflow = src.on_path(src.reducer_graph(src.CallableReducerUnderAHashingMeta()), path)
    src.CLASS_CALLS.clear()

    envelope = extract(workflow)

    assert src.CLASS_CALLS == ["__hash__"]
    state = _level(envelope, path).state
    assert state is not None
    assert state["v"] == StateField(type="list", reducer=UNREPRESENTABLE_REDUCER, optional=True)
    src.CLASS_CALLS.clear()
    hash(src.CallableReducerUnderAHashingMeta)
    assert src.CLASS_CALLS == ["__hash__"]


@pytest.mark.parametrize("path", src.PATHS)
def test_a_retry_on_name_that_is_no_str_is_not_tested_and_reaches_the_model_as_before(
    path: str,
) -> None:
    """The test is taken only where ``issubclass(type(name), str)`` (DEC-50 §3.10): a ``retry_on``
    class whose metaclass answers ``__qualname__`` with an ``int`` is not tested, and the name
    reaches the projected model as before, which refuses it with pydantic's ``ValidationError`` —
    pinned as found on the tree the card started from; a name that is no ``str`` is not this
    card's to rule (PD-119). The name was read once, the projection's read."""
    workflow = src.on_path(src.retry_graph(src.BoomNamedByAnInt), path)
    src.NAME_READS.clear()

    with pytest.raises(ValidationError):
        extract(workflow)

    assert src.NAME_READS == ["__qualname__"]


@pytest.mark.parametrize("path", src.PATHS)
@pytest.mark.parametrize(
    ("make", "construct"),
    [
        (lambda: src.channel_graph(src.ChannelTypeHoldsASurrogate), "state-type-unrepresentable"),
        (lambda: src.reducer_graph(src.reducer_holding_a_surrogate), "state-reducer-unnameable"),
        (lambda: src.retry_graph(src.BoomHoldsASurrogate), "retry-on-opaque"),
    ],
    ids=["channel-type", "reducer", "retry-on"],
)
def test_the_members_are_decided_by_code_points_under_a_replacing_strict_handler(
    make: Callable[[], Any], construct: str, path: str
) -> None:
    """With ``strict`` replaced by a handler that answers with a replacement, each member's outcome
    is the one Python's own handler gives — the same document and the record — and the handler
    runs nowhere: no codec is asked about the name. A test asking a codec would hear "it
    encodes" and write the name. The control: the same handler, asked by a codec, runs."""
    stock = extract(src.on_path(make(), path))
    workflow = src.on_path(make(), path)

    with _strict_replaced() as asked:
        envelope = extract(workflow)

    assert asked == []
    assert envelope.graph_version() == stock.graph_version()
    assert len(_records(envelope, construct)) == 1
    with _strict_replaced() as control:
        assert "k\ud800".encode() == b"k?"
    assert control == [
        f"{__name__}:test_the_members_are_decided_by_code_points_under_a_replacing_strict_handler"
    ]
