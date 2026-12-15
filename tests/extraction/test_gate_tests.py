"""What the drawing gate tests of an admitted level (EX-35; DEC-44 §3.2).

INTROSPECTION-SPEC §1 rule 3 (ratified — DEC-19, amended by DEC-44, 2026-11-28): admission by the
key (EX-31's, DEC-44 §3.1) does not end the gate's work, because a stock level holds the author's
objects and LangGraph's drawing reads them. The gate tests the positions the A1-D19 and A1-D44
routes name, at every level the drawing would reach — every instance dictionary it reads exact,
no method set on a level, node, bound object, writer or saver, a node's bound object of a class
LangGraph defines (route 9), its ``metadata`` plain (route 8), the managed values by identity
(route 15), a reducer channel's value type (route 13), no reducer channel the drawing writes and
a ``Topic`` tasks channel (route 14), writers and entries by identity in exact containers, written
channels and labels by their type's five ``str`` slots and held by the level, ``Send`` targets
exact and held, write values, flags and payloads plain (routes 10-11), the values LangGraph caches
on a node against what they are computed from, every provenance test through unbound descriptors,
and a node's own members — its cache policy and key function by identity, the identifier behind a
cache policy, its retry policy and tags in exact shapes, and, each on a line that has its member,
its trace policy and timeout and a ``Send``'s timeout (PD-089 §1, PD-092).

Each fixture of ``tests/sample_workflows/sentinel_gate_tests.py`` plants one author object at one
such position, and is extracted here at the root and one ``xray`` level down — a stock
``StateGraph`` parent mounting it — asked for the cross-check and by default. Green: a drawing of
it is declined (or, for a builderless root, refused at the object boundary) with the gate's own
reason, and nothing records — no hook of the fixtures from anywhere, the gate, a drawing and the
extractor's own reads included, and no node body. Red before the change: this module run against
the library as found at ``7711b35``, and the fixtures extracted there with their records — kept
with the card's evidence, ``docs/plan/artifacts/EX-35/`` in the maintainers'
development-process repository.

DEC-47 §4 item (k): each builder-primary test that pins the gate or a decline asks for the
cross-check and carries the ``drawing_gate_tripwire`` marker; its default twin asserts the record
not requested and no gate entered for a drawing.
"""

from __future__ import annotations

import ast
import functools
import re
from collections.abc import Callable, Iterator
from pathlib import Path
from typing import Any, cast

import pytest

from gebra.extraction import (
    CrossCheck,
    ExtractionEnvelope,
    ExtractionError,
    ExtractionErrorReason,
    extract,
)
from gebra.extraction import compiled as compiled_path
from gebra.ir.models import Checkpointer
from tests import substrate
from tests.drawing_gate import GateLedger
from tests.sample_workflows import sentinel_gate_tests as gt

#: The shapes whose member exists on this line, and those that bind on another line only.
PRESENT = sorted(name for name, shape in gt.SHAPES.items() if shape.present)
ABSENT = sorted(name for name, shape in gt.SHAPES.items() if not shape.present)

#: The child's label in a reason, one ``xray`` level down.
CHILD = "the subgraph at 'child'"
ROOT = "the compiled graph"


@pytest.fixture(autouse=True)
def _ledgers() -> Iterator[None]:
    """Every test starts disarmed and empty, and ends with no node body run."""
    gt.disarm()
    gt.RECORDS.clear()
    gt.BODIES.clear()
    yield
    gt.disarm()
    assert gt.BODIES == [], gt.BODIES


def _check(envelope: ExtractionEnvelope) -> CrossCheck:
    surfaces = envelope.extracted_from.compiled
    assert surfaces is not None and surfaces.cross_check is not None
    return surfaces.cross_check


def _build(name: str, placement: str) -> Any:
    return gt.at_root(name) if placement == "root" else gt.one_level_down(name)


def _refused(workflow: Any, words: str, *, asked: bool) -> None:
    with pytest.raises(ExtractionError) as raised:
        extract(workflow, cross_check=asked)
    assert raised.value.reason is ExtractionErrorReason.NO_EXTRACTABLE_SURFACE
    assert f"{ROOT} " in str(raised.value) and words in str(raised.value), str(raised.value)


#: The shapes whose graph binds a saver of its own, and the one whose ``checkpointer`` is none.
SAVERS = {"saver-attribute-access", "saver-dict-subclass", "saver-method-set"}
OUTSIDE_THE_DOMAIN = "not-a-saver"


def _read_one_level_down(name: str, envelope: ExtractionEnvelope) -> None:
    """The mounted graph as the extraction reads it (EX-21): expanded where it has a builder, its
    ``checkpointer`` the level's own fact — the forged one, which is neither a saver nor a literal
    LangGraph takes, warned and given no member (DEC-48 §3.1) — and, where it has no builder, the
    one node it is, disclosed."""
    carrier = next(node for node in envelope.ir.nodes if node.id == "child")
    levels = [
        record.detail["level"]
        for record in envelope.warnings
        if record.detail.get("construct") == "checkpointer-outside-domain"
    ]
    assert levels == (["child"] if name == OUTSIDE_THE_DOMAIN else [])
    if gt.SHAPES[name].builderless:
        assert carrier.subgraph is None
        assert [(d.node, d.detail["reason"]) for d in envelope.disclosures] == [
            ("child", "no-builder")
        ]
        return
    assert carrier.subgraph is not None and envelope.disclosures == ()
    runtime = carrier.subgraph.runtime
    held = None if runtime is None else runtime.checkpointer
    assert held == (Checkpointer(present=True) if name in SAVERS else None)


# ── Boxes 1 and 2: each fixture declined, or refused, with nothing recorded ─────────────────────


@pytest.mark.parametrize("placement", ["root", "child"])
@pytest.mark.parametrize("name", PRESENT)
@pytest.mark.drawing_gate_tripwire
def test_each_planted_object_is_declined_with_nothing_recorded(name: str, placement: str) -> None:
    """Asked for the cross-check: the gate declines the drawing with its own reason — at the
    root, or at the mounted child's level — and nothing records, the gate's own tests and the
    extractor's own reads included; a builderless root is refused at the object boundary, the
    drawing being the only surface there. A declined cross-check writes nothing into the IR: the
    document's IR and ``graph_version`` are the default extraction's (DEC-44 §3.7; DEC-47 §3.1).
    One parametrization is green before this card as well as after: ``node-dict-subclass`` one
    level down, which EX-31's order already declines — its walk reads each node's instance
    dictionary at every level an ``xray`` drawing reaches."""
    shape = gt.SHAPES[name]
    workflow = _build(name, placement)

    if shape.builderless and placement == "root":
        _refused(workflow, shape.words, asked=True)
        assert gt.RECORDS == []
        return
    envelope = extract(workflow, cross_check=True)
    check = _check(envelope)
    assert check.requested is True and check.performed is False, check
    label = ROOT if placement == "root" else CHILD
    assert check.declined is not None, check
    assert check.declined.startswith(f"{label} "), check.declined
    assert shape.words in check.declined, check.declined
    if placement == "child":
        _read_one_level_down(name, envelope)
    assert gt.RECORDS == []
    assert gt.BODIES == []
    default = extract(_build(name, placement))
    assert default.ir == envelope.ir
    assert default.graph_version() == envelope.graph_version()
    assert gt.RECORDS == []


@pytest.mark.parametrize("placement", ["root", "child"])
@pytest.mark.parametrize("name", PRESENT)
def test_each_planted_object_by_default_enters_no_gate_and_records_nothing(
    name: str, placement: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    """By default (DEC-47): no gate for a drawing is entered on the builder-primary path, the
    record says not requested, and nothing records; a builderless root takes the compiled-only
    path, whose drawing is gated asked or not, and is refused the same way."""
    shape = gt.SHAPES[name]
    workflow = _build(name, placement)

    if shape.builderless and placement == "root":
        _refused(workflow, shape.words, asked=False)
    else:
        with monkeypatch.context() as patched:
            ledger = GateLedger.armed(patched)
            envelope = extract(workflow)
        assert (ledger.builder_primary, ledger.gate_inside, ledger.gate_outside) == (1, 0, 0)
        check = _check(envelope)
        assert (check.requested, check.performed, check.declined) == (False, False, None), check
        if placement == "child":
            _read_one_level_down(name, envelope)

    assert gt.RECORDS == []


@pytest.mark.parametrize("placement", ["root", "child"])
@pytest.mark.parametrize("name", sorted(gt.KEPT))
@pytest.mark.drawing_gate_tripwire
def test_an_async_node_with_a_cache_policy_is_kept_drawn_with_nothing_recorded(
    name: str, placement: str
) -> None:
    """DEC-44 §4: an ``async`` node with a cache policy, its function's ``__module__`` and
    ``__qualname__`` held by recording ``str`` subclasses, is bound to LangGraph's
    ``RunnableCallable`` with ``func`` ``None``, of which the identifier reads nothing of the
    author's — so the identifier test keeps it drawn, and nothing records."""
    workflow = _build(name, placement)

    check = _check(extract(workflow, cross_check=True))

    assert (check.requested, check.performed, check.declined) == (True, True, None), check
    assert gt.RECORDS == []


@pytest.mark.parametrize("placement", ["root", "child"])
@pytest.mark.parametrize("name", sorted(gt.KEPT))
def test_the_kept_async_node_by_default_enters_no_gate_and_records_nothing(
    name: str, placement: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The kept shape's default twin (DEC-47 §4 item (k), second kind): not requested, no gate
    entered for a drawing, nothing recorded."""
    workflow = _build(name, placement)

    with monkeypatch.context() as patched:
        ledger = GateLedger.armed(patched)
        envelope = extract(workflow)

    assert (ledger.builder_primary, ledger.gate_inside, ledger.gate_outside) == (1, 0, 0)
    check = _check(envelope)
    assert (check.requested, check.performed, check.declined) == (False, False, None), check
    assert gt.RECORDS == []


@pytest.mark.drawing_gate_tripwire
def test_a_managed_value_class_with_a_lone_surrogate_is_named_by_an_encodable_reading() -> None:
    """A class member of ``channels`` is named in the reason by its own package and qualified
    name, read as ``type_identity`` reads a type — so a lone surrogate in its ``__qualname__`` is
    named ``<unnamed>`` and the record encodes as UTF-8 (EX-30's encodable reading; DEC-44 §3.4)."""
    workflow = gt.surrogate_managed_graph()

    check = _check(extract(workflow, cross_check=True))

    assert check.requested is True and check.performed is False, check
    assert check.declined is not None and "the class tests:<unnamed>" in check.declined
    check.declined.encode("utf-8")
    assert gt.RECORDS == []


@pytest.mark.drawing_gate_tripwire
def test_the_module_name_trust_still_admits_a_class_naming_langgraph() -> None:
    """DEC-44 §3.5's residual, pinned rather than narrated: an author ``Runnable`` whose class body
    names a ``langgraph`` module passes the bound-object test — which reads the module its
    class's own namespace names and trusts it — so its drawing is taken; the gate records
    nothing, and on a line whose drawing reads ``tools_by_name`` (from langgraph 1.2.19) the
    author's property runs there, from LangGraph's drawing (measured on 1.2.22 and 1.3.0; on
    1.0.10 and 1.1.10 nothing runs)."""
    workflow = gt.at_root("forged-module-runnable")

    assert compiled_path._drawing_hazard(workflow, xray=True) is None
    assert gt.RECORDS == []
    check = _check(extract(workflow, cross_check=True))

    assert (check.requested, check.performed, check.declined) == (True, True, None), check
    drawn = [(hook, first) for hook, first, _ in gt.RECORDS]
    if substrate.LANGGRAPH_VERSION >= (1, 2, 19):
        assert drawn == [("ForgedToolsRunnable.tools_by_name", "langgraph.pregel._draw:draw_graph")]
    else:
        assert drawn == []


def test_each_node_member_test_binds_on_a_line_that_has_its_member() -> None:
    """DEC-44 §3.2, as corrected at ratification (PD-085 §19): the trace-policy test binds where
    ``PregelNode`` has ``trace_policy``, the node-timeout test where it has ``timeout``, and the
    ``Send``-timeout test where ``Send`` has its ``timeout`` slot — each keyed on its own member
    alone, never as a group, so that a line holding a member whose class is not found declines
    every value but ``None`` there. On a line without a member its fixtures are not built, and
    the test is not run. On every pinned line member and class arrive together (DEC-44 §5 row
    19), which the last assertions hold; ``DeltaChannel`` is the class on a 1.2 line and absent
    on 1.0 and 1.1 (DEC-44 §5 row 11)."""
    import inspect

    from langgraph.pregel._read import PregelNode
    from langgraph.types import Send

    parameters = inspect.signature(PregelNode.__init__).parameters
    has_trace = "trace_policy" in parameters
    has_timeout = "timeout" in parameters
    send_timeout = "timeout" in getattr(Send, "__slots__", ())

    assert compiled_path._NODE_TRACE is has_trace
    assert compiled_path._NODE_TIMEOUT is has_timeout
    assert compiled_path._SEND_TIMEOUT is send_timeout
    assert (compiled_path._TRACE_POLICY is not None) is has_trace
    assert (compiled_path._TIMEOUT_POLICY is not None) is (has_timeout or send_timeout)
    assert compiled_path._DELTA_CHANNEL is gt.DELTA_CHANNEL
    assert (gt.DELTA_CHANNEL is not None) is substrate.HAS_DELTA_CHANNEL
    expected_absent = sorted(
        name
        for name, present in (
            ("trace-policy-falsy", has_trace),
            ("timeout-subclass", has_timeout),
            ("timeout-refresh-on", has_timeout),
            ("send-timeout-registered-subclass", send_timeout),
            ("send-timeout-invoked-subclass", send_timeout),
            ("send-timeout-registered-refresh-on", send_timeout),
            ("send-timeout-invoked-refresh-on", send_timeout),
            ("reducer-delta-written", substrate.HAS_DELTA_CHANNEL),
        )
        if not present
    )
    assert expected_absent == ABSENT


def test_every_test_of_dec_44_section_3_2_has_a_fixture() -> None:
    """The positions the fixtures plant, against DEC-44 §3.2's tests (and the node-member
    tests' fixtures DEC-44 §4 lists): each test has at least one fixture here."""
    planted = set(gt.SHAPES)
    for required in (
        "managed-instance",
        "managed-forged-class",
        "tasks-not-a-topic",
        "reducer-input-channel",
        "reducer-written-entry",
        "reducer-registered",
        "tuple-entry-value",
        "cached-flat-writers",
        "static-channel-reducer",
        "reducer-delta-written",
        "value-type",
        "node-dict-subclass",
        "node-method-set",
        "node-metadata",
        "node-triggers",
        "node-channels",
        "bound-tools-property",
        "bound-uuid-name",
        "bound-forged-dict",
        "bound-subclass",
        "bound-tools-in-dictionary",
        "bound-name",
        "bound-dict-subclass",
        "writer-forged-dict",
        "writer-dict-subclass",
        "writer-method-set",
        "writers-container",
        "writes-container",
        "writes-not-iterable",
        "entry-forged-subclass",
        "mapper-forged-slot",
        "channel-own-hash",
        "label-own-hash",
        "channel-not-held",
        "static-channel-not-held",
        "registered-channel-not-held",
        "registered-tuple-entry",
        "invoked-send-target",
        "invoked-send-payload",
        "send-target-not-held",
        "send-target-subclass",
        "write-value",
        "skip-none-flag",
        "send-payload",
        "static-write-value",
        "channel-attribute-access",
        "saver-attribute-access",
        "saver-method-set",
        "saver-dict-subclass",
        "not-a-saver",
        "cached-node",
        "cached-input-cache-key",
        "cache-policy-falsy",
        "cache-policy-two-faced",
        "cache-policy-key-property",
        "cache-key-forged-module",
        "retry-policy-author",
        "tags-list-subclass",
        "tag-str-subclass",
        "identifier-callable-instance",
        "identifier-module-slot",
        "identifier-partial-qualname",
        "trace-policy-falsy",
        "timeout-subclass",
        "timeout-refresh-on",
        "send-timeout-registered-subclass",
        "send-timeout-invoked-subclass",
        "send-timeout-registered-refresh-on",
        "send-timeout-invoked-refresh-on",
    ):
        assert required in planted, required
    assert set(gt.KEPT) == {"async-cache-policy-recording-names"}


# ── The gate's own reads: no hook of the fixtures runs while it decides ────────────────────────


@pytest.mark.parametrize("name", PRESENT)
def test_the_gate_alone_runs_nothing_of_the_planted_object(name: str) -> None:
    """The gate called alone on the shape's own graph, at the depth its drawing reaches: it
    declines, and nothing records — each object is tested by its type, read by ``type`` and its
    own descriptors, before anything of it is read; the members of a level, a node, a bound
    object, a writer and a saver come from an instance dictionary read through the owner-checked
    descriptor, and those of an entry or a policy admitted by identity through its own class
    (DEC-44 §3.1)."""
    workflow = gt.at_root(name)

    hazard = compiled_path._drawing_hazard(workflow, xray=not gt.SHAPES[name].builderless)

    assert hazard is not None and gt.SHAPES[name].words in hazard, hazard
    assert gt.RECORDS == []


# ── Armed controls: each recorder records when its hook runs ───────────────────────────────────


def _controls() -> dict[str, Callable[[], Any]]:
    """One call per hook the fixtures record — each fires the recorder directly."""
    rec_dict = gt.RecDict({"k": 1})
    rec_list = gt.RecList([1])
    value = gt.RecValue()
    fmt = gt.FmtStr("name")
    hashed = gt.HashStr("name")
    bound = gt.ForgedDictBound()
    writer = gt.ForgedDictWriter()
    saver = gt.RecAttrSaver()
    channel = gt.RecAttrChannel(str)
    not_a_saver = gt.ForgedNotASaver()
    callable_node = gt.CallableNode()
    meta = gt.AuthorMeta()
    controls: dict[str, Callable[[], Any]] = {
        "author reducer operator": lambda: gt.author_operator(1, 2),
        "author write mapper": lambda: gt.author_mapper(1),
        "author delta reducer": lambda: gt.author_delta(1, 2),
        "Unnamed.get": lambda: cast(Any, gt.unnamed_managed_class()).get(None),
        "RecIterableMeta.__subclasscheck__": lambda: issubclass(type(gt.opaque()), gt.RecIterable),
        "RecDict.keys": rec_dict.keys,
        "RecDict.__getitem__": lambda: rec_dict["k"],
        "RecDict.get": lambda: rec_dict.get("k"),
        "RecDict.__setitem__": lambda: rec_dict.__setitem__("k", 2),
        "RecDict.items": rec_dict.items,
        "RecDict.__iter__": lambda: list(iter(rec_dict)),
        "RecDict.__len__": lambda: len(rec_dict),
        "RecList.__iter__": lambda: list(iter(rec_list)),
        "RecList.__len__": lambda: len(rec_list),
        "RecList.__bool__": lambda: bool(rec_list),
        "RecList.copy": rec_list.copy,
        "RecValue.__bool__": lambda: bool(value),
        "RecValue.__hash__": lambda: hash(value),
        "RecValue.__eq__": lambda: value == object(),
        "RecValue.__repr__": lambda: repr(value),
        "FmtStr.__format__": lambda: format(fmt, ""),
        "FmtStr.__str__": lambda: str(fmt),
        "FmtStr.__repr__": lambda: repr(fmt),
        "FmtStr.encode": fmt.encode,
        "FmtStr.partition": lambda: fmt.partition("."),
        "HashStr.__hash__": lambda: hash(hashed),
        "HashStr.__eq__": lambda: hashed == "name",
        "HashStr.__ne__": lambda: hashed != "name",
        "HashStr.__lt__": lambda: hashed < "z",
        "ForgedManaged.__class__": lambda: gt.ForgedManaged().__class__,
        "ForgedManaged.get": lambda: gt.ForgedManaged().get(None),
        "ForgedManagedValue.get": lambda: gt.ForgedManagedValue.get(None),
        "AuthorList.__init__": gt.AuthorList,
        "AuthorMeta.__getitem__": lambda: meta["owner"],
        "AuthorMeta.__iter__": lambda: list(iter(meta)),
        "AuthorMeta.__len__": lambda: len(meta),
        "AuthorMeta.keys": meta.keys,
        "ToolsRunnable.tools_by_name": lambda: gt.ToolsRunnable().tools_by_name,
        "ForgedToolsRunnable.tools_by_name": lambda: gt.ForgedToolsRunnable().tools_by_name,
        "NamedRunnable.get_name": lambda: gt.NamedRunnable().get_name(),
        "ForgedDictBound.__dict__": lambda: bound.__dict__,
        "ForgedDictBound.tools_by_name": lambda: bound.tools_by_name,
        "ForgedDictBound.get_name": bound.get_name,
        "ForgedDictBound.__getattr__(": lambda: getattr(bound, "absent", None),
        "ForgedDictWriter.__dict__": lambda: writer.__dict__,
        "ForgedDictWriter.writes": lambda: writer.writes,
        "ForgedDictWriter.invoke": lambda: writer.invoke(None),
        "ForgedDictWriter.__getattr__(": lambda: getattr(writer, "absent", None),
        "ForgedEntry.mapper": lambda: gt.ForgedEntry("b").mapper,
        "RecAttrChannel.__getattribute__(": lambda: channel.typ,
        "RecAttrSaver.__getattribute__(": lambda: saver.serde,
        "ForgedNotASaver.__class__": lambda: not_a_saver.__class__,
        "ForgedNotASaver.get_next_version": lambda: not_a_saver.get_next_version(None, None),
        "forged-slot mapper": lambda: gt.forged_slot_mapper()(1),
        "author key function": gt.author_key,
        "forged key function": gt.forged_key,
        "FalsyPolicy.__bool__": lambda: bool(gt.FalsyPolicy()),
        "TwoFacedPolicy.key_func": lambda: gt.TwoFacedPolicy().key_func,
        "KeyPropertyPolicy.key_func": lambda: gt.KeyPropertyPolicy().key_func,
        "FalsyRetry.__bool__": lambda: bool(gt.FalsyRetry()),
        "FalsyTrace.__bool__": lambda: bool(gt.FalsyTrace()),
        "CallableNode.__getattr__(": lambda: getattr(callable_node, "absent", None),
        "node copy set on the instance": lambda: _planted_function(
            gt.SHAPES["node-method-set"].make, "a", "copy", on="node"
        ),
        "BoundSubclass.tools_by_name": lambda: _bound_subclass_tools(),
        "get_name set on the bound object": lambda: _planted_function(
            gt.SHAPES["bound-method-set"].make, gt.uuid_name(), "get_name", on="bound"
        ),
        "invoke set on the writer": lambda: _planted_function(
            gt.SHAPES["writer-method-set"].make, "node1", "invoke", on="writer"
        ),
        "get_next_version set on the saver": lambda: _planted_saver(),
    }
    if gt.TIMEOUT_POLICY is not None:
        timeout = gt.recording_timeout_class()(run_timeout=1.0)
        controls["RecTimeout.__getattribute__("] = lambda: timeout.run_timeout
        controls["RecTimeout.__hash__"] = lambda: hash(timeout)
        controls["RecTimeout.__eq__"] = lambda: timeout == object()
    return controls


def _planted_function(make: Callable[[], Any], node: str, member: str, *, on: str) -> Any:
    """Call a function a shape set on an instance — the node, its bound object or its first
    writer — through the instance's own attribute access."""
    held = gt.node_of(make(), node)
    if on == "bound":
        return getattr(held.bound, member)()
    if on == "writer":
        return getattr(held.writers[0], member)()
    with pytest.raises(RuntimeError):
        getattr(held, member)()
    return None


def _bound_subclass_tools() -> Any:
    graph = gt.SHAPES["bound-subclass"].make()
    return gt.node_of(graph, "a").bound.tools_by_name


def _planted_saver() -> Any:
    graph = gt.SHAPES["saver-method-set"].make()
    return gt.instance_dictionary(graph)["checkpointer"].get_next_version(None, None)


CONTROLS = sorted(_controls())


@pytest.mark.parametrize("hook", CONTROLS)
def test_each_recorder_records_when_its_hook_runs(hook: str) -> None:
    """Each hook the fixtures record, fired directly while armed: its recorder records it —
    so an empty ledger above is a recorder that was not reached, not one that cannot record."""
    fire = _controls()[hook]
    gt.arm()

    fire()

    gt.disarm()
    assert any(found.startswith(hook) for found, _, _ in gt.RECORDS), (hook, gt.RECORDS)


def _recorded_literals() -> set[str]:
    """Every hook name the fixture module records — a ``record("…")`` literal, or the literal
    head of a ``record(f"…{…}…")`` before its first field."""
    source = Path(gt.__file__).read_text(encoding="utf-8")
    found: set[str] = set()
    for node in ast.walk(ast.parse(source)):
        if not (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Name)
            and node.func.id == "record"
            and node.args
        ):
            continue
        argument = node.args[0]
        if isinstance(argument, ast.Constant) and isinstance(argument.value, str):
            found.add(argument.value)
        elif isinstance(argument, ast.JoinedStr):
            head = ""
            for part in argument.values:
                if isinstance(part, ast.Constant) and isinstance(part.value, str):
                    head += part.value
                    continue
                break
            found.add(head or "<f-string>")
    return found


def test_every_hook_the_fixtures_record_has_a_control() -> None:
    """A census of the fixture module's ``record`` calls: each hook — the ``__dict__`` property
    by its owner — has an armed control above, or binds on a line this one does not have."""
    controlled = set(CONTROLS) | {"ForgedDictBound.__dict__", "ForgedDictWriter.__dict__"}
    literals = _recorded_literals()
    # The `__dict__` property's f-string opens with its owner's name, a field: its two owners'
    # controls above fire it.
    literals.discard("<f-string>")
    if gt.TIMEOUT_POLICY is None:
        literals -= {"RecTimeout.__getattribute__(", "RecTimeout.__hash__", "RecTimeout.__eq__"}
    missing = sorted(literal for literal in literals if literal not in controlled)
    assert missing == []


# ── The internal tests the shapes rest on ──────────────────────────────────────────────────────


def test_the_five_slot_test_keeps_a_string_mixin_enum_member_and_declines_its_own_hash() -> None:
    """DEC-44 §3.2: a ``str`` subclass passes when the first class on its MRO to define each of
    ``__hash__``, ``__eq__``, ``__ne__``, ``__lt__`` and ``__gt__`` is ``str`` — a stock
    string-mixin enum member does; a subclass defining one of them itself does not; nothing of
    either runs while the test reads them."""
    import enum

    class Mixin(str, enum.Enum):
        GO = "go"

    gt.arm()

    assert compiled_path._str_by_slots("plain") is True
    assert compiled_path._str_by_slots(Mixin.GO) is True
    assert compiled_path._str_by_slots(gt.FmtStr("kept")) is True
    assert compiled_path._str_by_slots(gt.HashStr("own")) is False
    assert compiled_path._str_by_slots(7) is False
    assert gt.RECORDS == []


@pytest.mark.parametrize(
    ("value_type", "admitted"),
    [
        ("Annotated[list, add]", True),
        ("Annotated[Sequence[str], add]", True),
        ("Annotated[list[str], add]", True),
        ("Annotated[dict, or_]", True),
        ("Annotated[int, add]", True),
        ("Annotated[typing.List[str], add]", True),
        ("Annotated[Required[list[str]], add]", True),
        ("Annotated[NotRequired[list[str]], add]", True),
        ("Annotated[MutableSequence[str], add]", True),
        ("Annotated[Set[str], or_]", True),
        ("Annotated[MutableSet[str], or_]", True),
        ("Annotated[Mapping[str, int], or_]", True),
        ("Annotated[MutableMapping[str, int], or_]", True),
        ("Annotated[AuthorList, add]", False),
        ("Annotated[Optional[list], add]", False),
        ("Annotated[typing.List, add]", False),
    ],
)
def test_the_value_type_strip_follows_three_alias_forms(value_type: str, admitted: bool) -> None:
    """Route 13: an ``Annotated``, ``typing`` or built-in generic alias is replaced by its origin,
    or by its argument where the origin is ``Required`` or ``NotRequired``; the six abstract
    collections are mapped to ``list``, ``set`` and ``dict``; and what remains is one of the
    twelve built-ins by identity or a class LangGraph defines — each alias form and each mapping
    has a row. An alias form the strip does not follow — a bare ``typing.List``, an
    ``Optional[…]`` — is declined (the safe direction)."""
    import operator
    import typing
    from collections.abc import Mapping, MutableMapping, MutableSequence, MutableSet, Sequence
    from collections.abc import Set as AbstractSet

    import typing_extensions
    from langgraph.channels import BinaryOperatorAggregate

    annotations = {
        "Annotated[list, add]": typing.Annotated[list, operator.add],
        "Annotated[Sequence[str], add]": typing.Annotated[Sequence[str], operator.add],
        "Annotated[list[str], add]": typing.Annotated[list[str], operator.add],
        "Annotated[dict, or_]": typing.Annotated[dict, operator.or_],
        "Annotated[int, add]": typing.Annotated[int, operator.add],
        "Annotated[typing.List[str], add]": typing.Annotated[typing.List[str], operator.add],  # noqa: UP006
        "Annotated[Required[list[str]], add]": typing.Annotated[
            typing_extensions.Required[list[str]], operator.add
        ],
        "Annotated[NotRequired[list[str]], add]": typing.Annotated[
            typing_extensions.NotRequired[list[str]], operator.add
        ],
        "Annotated[MutableSequence[str], add]": typing.Annotated[
            MutableSequence[str], operator.add
        ],
        "Annotated[Set[str], or_]": typing.Annotated[AbstractSet[str], operator.or_],
        "Annotated[MutableSet[str], or_]": typing.Annotated[MutableSet[str], operator.or_],
        "Annotated[Mapping[str, int], or_]": typing.Annotated[Mapping[str, int], operator.or_],
        "Annotated[MutableMapping[str, int], or_]": typing.Annotated[
            MutableMapping[str, int], operator.or_
        ],
        "Annotated[AuthorList, add]": typing.Annotated[gt.AuthorList, operator.add],
        "Annotated[Optional[list], add]": typing.Annotated[typing.Optional[list], operator.add],  # noqa: UP045
        "Annotated[typing.List, add]": typing.Annotated[typing.List, operator.add],  # noqa: UP006
    }
    channel = BinaryOperatorAggregate(cast(Any, annotations[value_type]), operator.add)
    gt.arm()

    stripped = compiled_path._stripped_value_type(channel)

    assert compiled_path._value_type_admitted(stripped) is admitted
    assert gt.RECORDS == []


def test_the_instance_dictionary_test_finds_no_descriptor_where_a_class_body_binds_it() -> None:
    """DEC-44 §3.1's accessor, read for a bound object or a writer: a class whose body binds
    ``__dict__`` and which inherits no owner-checked descriptor has its instance dictionary read
    by no descriptor, so the test fails — and the bound property never runs."""
    gt.arm()

    members, shape = compiled_path._instance_members(gt.ForgedDictBound())

    assert members == {} and shape is not None and "no owner-checked descriptor" in shape
    assert gt.RECORDS == []


def test_a_stock_function_node_passes_the_identifier_test_and_a_partial_does_not() -> None:
    """The identifier test's price, stated by DEC-44 §3.2: a node with a cache policy bound
    otherwise than as a function node — a ``functools.partial`` here — has no drawing taken."""
    from langgraph.types import CachePolicy

    def two(state: Any, extra: Any) -> Any:
        raise RuntimeError("invoked")

    plain = gt.linear(cache_policy=CachePolicy()).compile()
    partial = gt.linear(functools.partial(two, extra=1), cache_policy=CachePolicy()).compile()

    assert compiled_path._drawing_hazard(plain, xray=True) is None
    hazard = compiled_path._drawing_hazard(partial, xray=True)
    assert hazard is not None and "with a cache policy" in hazard, hazard


# ── The reasons: composed without an author object's own rendering ──────────────────────────────


def test_the_reasons_never_run_an_author_objects_rendering() -> None:
    """Every reason above was composed with nothing of the author's run (the ledgers are empty);
    the type names in them come from ``type``'s own descriptors (``type_identity``), never from an
    object's ``__repr__`` or ``__format__``."""
    workflow = gt.at_root("channel-not-held")

    with pytest.raises(ExtractionError) as raised:
        extract(workflow)

    assert "ghost" not in str(raised.value)
    assert not re.search(r"FmtStr\.__(format|str|repr)__", repr(gt.RECORDS))
    assert gt.RECORDS == []


# ── Box 3: every stock shape still drawn; PD-085 §2.3's bound objects decided by (b) ───────────

from tests.sample_workflows import stock_drawn_shapes as sd

STOCK = sd.built_here()


def _cached_values(graph: Any) -> int:
    """How many values LangGraph has cached on the root level's nodes."""
    count = 0
    for node in gt.instance_dictionary(graph)["nodes"].values():
        held = gt.instance_dictionary(node)
        count += sum(1 for key in ("flat_writers", "node", "input_cache_key") if key in held)
    return count


@pytest.mark.parametrize("label", STOCK)
@pytest.mark.drawing_gate_tripwire
def test_each_stock_shape_is_drawn_before_and_after_a_first_extraction(label: str) -> None:
    """PD-085 §2.14 and §16 N4's stock shapes (DEC-44 §5 rows 5 and 19): the gate admits each
    at every depth before a first extraction, the extraction takes the drawing — which caches
    ``flat_writers``, ``node`` and ``input_cache_key`` on the nodes it draws — the gate admits it
    again with those values cached, and a second extraction gives the identical
    ``graph_version``; no body runs."""
    graph = sd.stock(label)
    builder = gt.instance_dictionary(graph).get("builder")

    assert compiled_path._drawing_hazard(graph, xray=True) is None
    assert compiled_path._drawing_hazard(graph, xray=False) is None
    first = extract(graph, cross_check=True)
    if builder is not None:
        check = _check(first)
        assert (check.requested, check.performed, check.declined) == (True, True, None), check
    assert _cached_values(graph) > 0
    assert compiled_path._drawing_hazard(graph, xray=True) is None
    assert compiled_path._drawing_hazard(graph, xray=False) is None
    second = extract(graph, cross_check=True)
    assert first.graph_version() == second.graph_version()
    assert sd.BODIES == []


@pytest.mark.parametrize("label", STOCK)
def test_each_stock_shape_by_default_enters_no_gate_and_keeps_its_ir(
    label: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Each stock shape's default twin (DEC-47 §4 item (k), second kind): on the builder-primary
    path not requested and no gate entered for a drawing; the IR and ``graph_version`` those of an
    extraction that asked; no body runs."""
    asked = extract(sd.stock(label), cross_check=True)
    graph = sd.stock(label)
    builder = gt.instance_dictionary(graph).get("builder")

    with monkeypatch.context() as patched:
        ledger = GateLedger.armed(patched)
        default = extract(graph)

    if builder is not None:
        assert (ledger.builder_primary, ledger.gate_inside, ledger.gate_outside) == (1, 0, 0)
        check = _check(default)
        assert (check.requested, check.performed, check.declined) == (False, False, None), check
    assert default.ir == asked.ir
    assert default.graph_version() == asked.graph_version()
    assert sd.BODIES == []


def test_the_stock_census_builds_on_each_line_what_the_record_measured() -> None:
    """A stock shape is built where the line builds it, so one whose builder broke would leave the
    census without a failure: the labels each pinned line does not build are pinned instead — on
    a 1.2 or 1.3 line the string ``error_handler=``, which both refuse; on 1.0 and 1.1
    ``set_node_defaults``, absent there, and, where langgraph-prebuilt does not import beside the
    line, its four agent shapes — so the census holds forty-three shapes on 1.3.0, 1.2.22 and
    1.1.10 and thirty-nine on the 1.0.10 cell, as DEC-44 §5 row 19 counts them (1.3.0 measured
    at GOV-19)."""
    missing = set(sd.STOCK) - set(sd.built_here())
    prebuilt = {
        "create_react_agent",
        "ToolNode node",
        "create_react_agent v2 with pre/post model hooks",
        "a create_react_agent graph mounted as a node",
    }

    if substrate.LANGGRAPH_VERSION >= (1, 2, 0):
        assert missing == {"node with error_handler=<a node name>"}
    else:
        expected = {"set_node_defaults(retry_policy, cache_policy)"}
        assert missing == (expected if sd.has_prebuilt() else expected | prebuilt)


@pytest.mark.parametrize("label", sorted(sd.DECLINED_AS_BEFORE))
@pytest.mark.drawing_gate_tripwire
def test_the_stock_shape_declined_before_is_declined_as_before(label: str) -> None:
    """A root schema with a reducer keeps route 5's reason, declined before this card with the
    same reason. (The other shape declined before this card, a mounted child compiled with
    ``checkpointer=True``, is drawn since EX-34 — the test below.)"""
    make, opening = sd.DECLINED_AS_BEFORE[label]

    check = _check(extract(make(), cross_check=True))

    assert check.requested is True, check
    assert check.performed is False and check.declined is not None, check
    assert check.declined.startswith(opening), check.declined
    assert sd.BODIES == []


@pytest.mark.parametrize("label", sorted(sd.DRAWN_SINCE_EX_34))
@pytest.mark.drawing_gate_tripwire
def test_the_stock_shape_ex_34_admits_is_drawn_before_and_after_a_first_extraction(
    label: str,
) -> None:
    """A mounted child compiled with ``checkpointer=True``, declined before EX-34 with route 2's
    reason ("the subgraph at 'sub' binds the user-defined checkpointer builtins:bool"): EX-34
    admits the literal by identity (INTROSPECTION-SPEC §1 rule 3; DEC-44 §3.3), so the stock
    shapes' test holds of it — the gate admits it at every depth before and after a first
    extraction has filled LangGraph's cached node values, the cross-check is performed, a second
    extraction gives the identical ``graph_version``, and no body runs; then, in the same test,
    ``sd.body`` is called once outside any extraction, and it records."""
    graph = sd.DRAWN_SINCE_EX_34[label]()

    assert compiled_path._drawing_hazard(graph, xray=True) is None
    assert compiled_path._drawing_hazard(graph, xray=False) is None
    first = extract(graph, cross_check=True)
    check = _check(first)
    assert (check.requested, check.performed, check.declined) == (True, True, None), check
    assert _cached_values(graph) > 0
    assert compiled_path._drawing_hazard(graph, xray=True) is None
    second = extract(graph, cross_check=True)
    assert first.graph_version() == second.graph_version()
    assert sd.BODIES == []
    with pytest.raises(RuntimeError, match="a node body ran"):
        sd.body({})
    assert sd.BODIES == ["a node body"]
    sd.BODIES.clear()


@pytest.mark.parametrize(
    "row", [row for row, (_make, _admitted, where) in sd.BOUND_OBJECTS.items() if where()]
)
def test_pd_085_section_2_3s_bound_objects_are_decided_by_its_b_langgraph_column(row: str) -> None:
    """Route 9, option (b) with LangGraph's line (DEC-44 §3.2): a node bound to a function, an
    ``async`` function, a ``functools.partial``, a ``ToolNode`` or a compiled child keeps its
    drawing; a node bound to any LangChain runnable object, or to an author runnable whose class
    the module-name test does not read as LangGraph's, does not — the bound-object price DEC-44
    §3.2 states (DEC-44 §3.7's qualifier: a class naming a ``langgraph`` module is the residual
    :func:`test_the_module_name_trust_still_admits_a_class_naming_langgraph` pins)."""
    _make, admitted, _where = sd.BOUND_OBJECTS[row]

    hazard = compiled_path._drawing_hazard(sd.bound_graph(row), xray=True)

    if admitted:
        assert hazard is None, hazard
    else:
        assert hazard is not None and hazard.startswith("the compiled graph binds, at the node 'n'")
    assert sd.BODIES == []
