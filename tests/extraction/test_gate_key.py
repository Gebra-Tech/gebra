"""The drawing gate's key, the order and the getter-free discovery (EX-31; DEC-44 §3.1).

INTROSPECTION-SPEC §1 rule 3 (ratified — DEC-19, amended by DEC-44, 2026-11-28) requires a
hazard gate "admitting only stock-substrate objects at every recursion level", a declined
cross-check "rather than draw a foreign object", and a refusal at the object boundary where the
drawing is the only surface. DEC-44 §3.1 defines the two terms. A **stock-substrate object** is
one (i) whose type, by the built-in one-argument ``type`` and never ``__class__``, is
``langgraph.pregel.Pregel`` or ``CompiledStateGraph`` itself, compared by identity, and (ii) whose
instance dictionary, read through the owner-checked descriptor, is an exact ``dict`` holding no
method set on the instance, its ``nodes`` and ``channels`` exact ``dict``s keyed by exact ``str``s,
each node a ``PregelNode`` by identity, and its ``config``, ``input_channels``, interrupt lists and
``trigger_to_nodes`` plain data. Every other object is **foreign** — every user subclass, whatever
its body defines. **The order**: neither getter is called on a foreign object; a level's children
are found from each node's ``subgraphs`` without a getter, and each is keyed before any getter or
drawing that would reach it; a level met again on the walk's path is a cycle no recursive getter
or drawing is taken through. Where the order withholds §4.1's getter, the discovery is the
order's own read, named ``node-subgraphs`` in the record.

EX-31's card measured three members of a user subclass that gebra's own extraction ran — its own
``get_graph`` and ``get_subgraphs`` and a ``config`` property (PD-076 item 1); each is an instance
of the key now. Each recording fixture is shown red before the change — its asked arm by this
module run against the library as found at ``53e725b``, and its records by the fixtures extracted
there (both kept with the card's evidence, ``docs/plan/artifacts/EX-31/`` in the maintainers'
development-process repository) — and its green half is a decline or a refusal with nothing
recorded by the key's test, the order's walk or a drawing. What the extractor's own reads record of a foreign
object — the §2 dispatch's class checks and ``builder`` read, the §4.1 reads, the contract and
digest walks and the ``abc`` hooks every class check can reach — is DEC-44 §3.5's named residual,
which this card does not harden: the tests attribute each such record to the gebra function that
made it and assert none comes from the key, the walk, the discovery, the gate, a drawing or a
``langgraph`` module.

The fixtures are ``tests/sample_workflows/sentinel_gate_key.py``'s. DEC-47 §4 item (k): each
builder-primary test that pins the gate or a decline asks for the cross-check and carries the
``drawing_gate_tripwire`` marker; its default twin asserts the record not requested and no gate
entered for a drawing; item (l) is :func:`test_a_default_extraction_keys_only_the_levels_the_getter_reaches`.
"""

from __future__ import annotations

import functools
import re
from collections.abc import Callable, Iterator
from pathlib import Path
from typing import Any

import pytest
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.pregel import Pregel

from gebra.extraction import (
    CrossCheck,
    ExtractionEnvelope,
    ExtractionError,
    ExtractionErrorReason,
    extract,
)
from gebra.extraction import compiled as compiled_path
from gebra.ir.models import Node
from tests.drawing_gate import GateLedger
from tests.sample_workflows import cross_check_shapes as xs
from tests.sample_workflows import sentinel_gate_key as gk
from tests.sample_workflows import sentinel_runtime as sr

#: The order's own read, as the record names it (DEC-44 §3.1) — spelled here, not imported, so
#: this module runs against the tree as found for the red half.
NODE_SUBGRAPHS = "node-subgraphs"

#: What every key failure's reason says of a user subclass (DEC-44 §3.1 (i)).
SUBCLASS = "a subclass rather than `Pregel` or `CompiledStateGraph` itself"
#: What it says of an object that is no ``Pregel`` at all — route 6's guard, kept.
NOT_A_PREGEL = "is not a `langgraph.pregel.Pregel`"

#: The functions of ``gebra.extraction.compiled`` that make the key's test, the order's walk, the
#: discovery, the gate and the drawing. No record may name one as its nearest gebra frame.
FORBIDDEN = frozenset(
    f"gebra.extraction.compiled:{name}"
    for name in (
        "_key_level",
        "_exact_dictionary",
        "_method_names",
        "_namespace_items",
        "_plain",
        "_node_shape",
        "_exact_string_keys",
        "_first_children",
        "_order_walk",
        "_walk_below",
        "_discover_subgraphs",
        "_children_admitted",
        "_getter_parents",
        "_drawing_scope",
        "_cross_check",
        "_level_cross_checks",
        "_compare",
        "_drawn_level_topology",
        "_drawn_path",
        "_drawing_hazard",
        "_level_hazard",
        "_node_hazard",
        "_writer_hazard",
        "_entry_hazard",
        "_declaration_hazard",
        "_draw",
    )
)

#: The extractor's own reads DEC-44 §3.5 names — the §2 dispatch's class checks and ``builder``
#: read, the §4.1 reads of ``checkpointer``, the interrupt lists and ``node_error_handler_map``
#: (a mounted child's too — EX-21, EX-45),
#: the direct-mount read's class check, and the contract and digest walks' reads of a bound object
#: and their class checks — each a gebra function a record's nearest gebra frame may name.
OWN_READS = frozenset(
    {
        "gebra.extraction.dispatch:classify",
        "gebra.extraction.dispatch:_builder_backreference",
        "gebra.extraction.compiled:_checkpointer",
        "gebra.extraction.compiled:_gate_ids",
        "gebra.extraction.compiled:_error_handlers",
        "gebra.extraction.builder:_mounts_compiled_graph",
        "gebra.extraction.children:_read_checkpointer",
        "gebra.extraction.stock:_resolve",
        "gebra.extraction.contracts:walk",
        "gebra.extraction.contracts:_inward",
        "gebra.annotations.contract:read_contract",
        "gebra.extraction.digests:digests_for",
    }
)


@pytest.fixture(autouse=True)
def _ledgers() -> Iterator[None]:
    """Every test starts disarmed and empty, and ends with no node body run."""
    gk.disarm()
    gk.RECORDS.clear()
    gk.BODIES.clear()
    yield
    gk.disarm()
    assert gk.BODIES == [], gk.BODIES


def _check(envelope: ExtractionEnvelope) -> CrossCheck:
    surfaces = envelope.extracted_from.compiled
    assert surfaces is not None and surfaces.cross_check is not None
    return surfaces.cross_check


def _foreign_records() -> list[tuple[str, str, str]]:
    """Records the key's test, the order's walk, the discovery, the gate, a drawing or a
    ``langgraph`` module made — every one a failure."""
    return [
        entry
        for entry in gk.RECORDS
        if entry[2] in FORBIDDEN or entry[1].startswith("langgraph") or not entry[2]
    ]


#: The three members EX-31's card measured, as :class:`gk.MeasuredCompiled` and its builderless
#: twin record them.
MEASURED_MEMBERS = frozenset(
    {
        "MeasuredCompiled.get_graph",
        "MeasuredCompiled.get_subgraphs",
        "MeasuredPregel.get_graph",
        "MeasuredPregel.get_subgraphs",
        "config",
    }
)


def _carried(envelope: ExtractionEnvelope) -> list[str]:
    """The nodes whose mounted graph the document carries as their ``subgraph``, by full path."""

    def walk(nodes: tuple[Node, ...]) -> Iterator[str]:
        for node in nodes:
            if node.subgraph is not None:
                yield node.id
                yield from walk(node.subgraph.nodes)

    return list(walk(envelope.ir.nodes))


def _discovered(envelope: ExtractionEnvelope) -> tuple[str, ...]:
    """What §4.1's discovery recorded: the top level's nodes carrying a subgraph."""
    surfaces = envelope.extracted_from.compiled
    assert surfaces is not None
    return surfaces.subgraphs


def _read_of_a_default(
    workflow: Any, monkeypatch: pytest.MonkeyPatch
) -> tuple[ExtractionEnvelope, str | None]:
    """A default extraction (:func:`_default_not_requested`) and the read its discovery made.

    Caught where it is made: an expanded mount is disclosed by nothing (DEC-39 §3.4), so no
    record of the envelope names the read that found it.
    """
    made: list[Any] = []
    discover = compiled_path._discover_subgraphs

    def caught(compiled: object) -> Any:
        made.append(discover(compiled))
        return made[-1]

    with monkeypatch.context() as patched:
        patched.setattr(compiled_path, "_discover_subgraphs", caught)
        envelope = _default_not_requested(workflow, monkeypatch)
    (discovery,) = made
    return envelope, discovery.read


def _member_records() -> list[tuple[str, str, str]]:
    """Records of the three measured members, from anywhere — box 1's "zero recorded calls".

    Other recorders in the process may record the extractor's own class checks while ``abc``'s
    caches meet a new type (DEC-44 §3.5's residual), which :func:`_foreign_records` attributes.
    """
    return [entry for entry in gk.RECORDS if entry[0] in MEASURED_MEMBERS]


def _getter_records() -> list[tuple[str, str, str]]:
    """Records of a foreign object's own getters, a getter set on an instance, or a ``config``
    property — from anywhere: the card's "nothing from a getter" holds per hook, whichever frame
    would make the call."""
    return [
        entry
        for entry in gk.RECORDS
        if entry[0].endswith((".get_graph", ".get_subgraphs"))
        or entry[0].startswith("instance.")
        or entry[0] == "config"
    ]


def _unattributed() -> list[tuple[str, str, str]]:
    """Records whose nearest gebra frame is none of the extractor's own reads §3.5 names."""
    return [entry for entry in gk.RECORDS if entry[2] not in OWN_READS]


def _asked_declined(workflow: Any, words: str) -> ExtractionEnvelope:
    envelope = extract(workflow, cross_check=True)
    check = _check(envelope)
    assert check.requested is True, check
    assert check.performed is False, check
    assert check.declined is not None and words in check.declined, check.declined
    return envelope


def _default_not_requested(workflow: Any, monkeypatch: pytest.MonkeyPatch) -> ExtractionEnvelope:
    """A default extraction: not requested, and no gate entered for a drawing (DEC-47 item (k))."""
    with monkeypatch.context() as patched:
        ledger = GateLedger.armed(patched)
        envelope = extract(workflow)
    assert (ledger.builder_primary, ledger.gate_inside, ledger.gate_outside) == (1, 0, 0), ledger
    check = _check(envelope)
    assert (check.requested, check.performed, check.declined) == (False, False, None), check
    return envelope


# ── Box 1: the three members the card measured ──────────────────────────────────────────────


@pytest.mark.drawing_gate_tripwire
def test_the_measured_subclass_is_declined_runs_none_of_its_members_and_keeps_its_twins_ir() -> (
    None
):
    """A ``CompiledStateGraph`` subclass defining ``get_graph``, ``get_subgraphs`` and a ``config``
    property, handed in with its builder: the cross-check asked for is declined by the key's
    clause (i), none of the three runs, and the IR and ``graph_version`` are its stock twin's."""
    measured = gk.build_measured()

    envelope = _asked_declined(measured.compiled, SUBCLASS)

    assert _member_records() == []
    assert _foreign_records() == [], gk.RECORDS
    assert _unattributed() == [], gk.RECORDS
    twin = extract(measured.twin)
    assert envelope.ir == twin.ir
    assert envelope.graph_version() == twin.graph_version()


def test_the_measured_subclass_by_default_runs_none_of_its_members(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Its default extraction: not requested, no gate, none of the three members run — §4.1's
    discovery withholds the getter from a foreign object and makes no read of its own there."""
    measured = gk.build_measured()

    envelope = _default_not_requested(measured.compiled, monkeypatch)

    assert _member_records() == []
    assert _foreign_records() == [], gk.RECORDS
    assert _unattributed() == [], gk.RECORDS
    assert envelope.ir == extract(measured.twin).ir


@pytest.mark.parametrize("asked", [False, True], ids=["default", "asked"])
@pytest.mark.drawing_gate_tripwire
def test_the_measured_builderless_twin_is_refused_with_nothing_run(asked: bool) -> None:
    """Its builderless ``Pregel`` twin: the drawing is the only surface, so the key refuses it at
    the object boundary, asked or not, before any of the three members runs."""
    measured = gk.build_measured()

    with pytest.raises(ExtractionError) as raised:
        extract(measured.pregel, cross_check=asked)

    assert raised.value.reason is ExtractionErrorReason.NO_EXTRACTABLE_SURFACE
    assert SUBCLASS in str(raised.value)
    assert _member_records() == []
    assert _foreign_records() == [], gk.RECORDS
    assert _unattributed() == [], gk.RECORDS


@pytest.mark.drawing_gate_tripwire
def test_a_stock_parent_mounting_the_measured_subclass_runs_none_of_its_members() -> None:
    """A stock parent mounting such a subclass: the order's walk keys the child before any getter —
    the gate's own scope scan was ``get_subgraphs(recurse=True)``, which ran the child's own
    getter — and the cross-check is declined, nothing recorded."""
    measured = gk.build_measured()

    _asked_declined(
        measured.parent, f"the subgraph at 'child' is a tests:MeasuredCompiled, {SUBCLASS}"
    )

    assert _member_records() == []
    assert _foreign_records() == [], gk.RECORDS
    assert _unattributed() == [], gk.RECORDS


def test_a_stock_parent_mounting_the_measured_subclass_by_default_discovers_by_the_orders_read(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """By default the parent's ``get_subgraphs()`` would test the foreign child for truth, so the
    order withholds it and the discovery is the order's own read. A foreign child is expanded all
    the same — the expansion calls nothing on it — so no record is made of the mount."""
    measured = gk.build_measured()

    envelope, read = _read_of_a_default(measured.parent, monkeypatch)

    assert _member_records() == []
    assert _foreign_records() == [], gk.RECORDS
    assert _unattributed() == [], gk.RECORDS
    assert read == NODE_SUBGRAPHS
    assert (_carried(envelope), _discovered(envelope)) == (["child"], ("child",))
    assert envelope.disclosures == ()


# ── Box 2: unbound reads, and what still draws ──────────────────────────────────────────────


def test_the_key_reads_nothing_through_the_object_or_its_metaclass() -> None:
    """The key's own test, called alone: a foreign child recording ``__getattribute__``, its truth
    and equality hooks, both getters and its metaclass's hooks records nothing, and neither does
    a ``dict``-subclass instance dictionary or a ``__class__`` liar — the type is read by the
    built-in ``type``, the namespaces and the dictionary through unbound accessors."""
    tripwire = gk.build_discovery_tripwire()
    child = tripwire.nodes["mounts"].bound
    planted = gk.build_at_root("dict-subclass-instance-dictionary")
    liar = gk.build_class_liar(builder=True)
    gk.arm()

    reasons = [compiled_path._key_level(level).reason for level in (child, planted, liar)]

    assert gk.RECORDS == []
    assert reasons[0] is not None and SUBCLASS in reasons[0]
    assert reasons[1] is not None and "not an exact `dict`" in reasons[1]
    assert reasons[2] is not None and NOT_A_PREGEL in reasons[2]


def test_the_owner_checked_descriptor_passes_over_a_class_body_binding_dict() -> None:
    """DEC-44 §5 row 17: the MRO-first lookup of ``__dict__`` runs a property a class body binds
    there (the control below); the owner-checked descriptor the key reads through is the
    interpreter's own getset, owned by the class that holds it, so it runs nothing."""
    graph = gk.build_at_root("class-body-binding-dict")
    descriptor = compiled_path._owned_dictionary(gk.DictBoundCompiled)

    held = descriptor.__get__(graph)

    assert gk.RECORDS == []
    assert type(held) is dict and "nodes" in held
    graph.__dict__  # noqa: B018 - the control: the class body's property records
    assert [hook for hook, _, _ in gk.RECORDS] == ["DictBoundCompiled.__dict__"]


@pytest.mark.parametrize(
    "make",
    [
        pytest.param(gk.stock_compiled, id="stock-compiled"),
        pytest.param(
            lambda: gk.stock_compiled().with_config(
                recursion_limit=7,
                configurable={"thread_id": "t-1"},
                tags=["key"],
                metadata={"m": 1},
                run_name="run",
                max_concurrency=2,
            ),
            id="plain-with-config-copy",
        ),
        pytest.param(lambda: gk.mounting(gk.stock_compiled()), id="stock-parent-of-a-stock-child"),
    ],
)
@pytest.mark.drawing_gate_tripwire
def test_a_stock_graph_and_a_plain_with_config_copy_draw_as_before(make: Callable[[], Any]) -> None:
    """The key admits what LangGraph builds: a stock compiled graph, a stock ``with_config()`` copy
    holding plain values (the six DEC-44 §3.2 measured), and a stock parent of a stock child are
    drawn and compared (EX-44's census pins every sample factory's outcome)."""
    envelope = extract(make(), cross_check=True)

    check = _check(envelope)
    assert check.requested is True and check.performed is True, check
    assert check.declined is None


@pytest.mark.drawing_gate_tripwire
def test_a_with_config_copy_holding_a_callback_object_is_declined() -> None:
    """A stock ``with_config()`` copy is admitted with plain values only: ``callbacks=[…]``
    holding an object stores it in ``config`` as passed, which is not plain data, so the copy's
    cross-check is declined (DEC-44 §3.1 (ii), §3.7). Outcome only: LangGraph's merge passes a
    callbacks list on without reading what it holds (read from its source), so the recorder here
    is no evidence either way — the next test's is."""
    copy = gk.stock_compiled().with_config(callbacks=[gk.RecValue()])
    gk.arm()

    _asked_declined(copy, "the compiled graph holds `config` content that is not plain data")

    assert _foreign_records() == [], gk.RECORDS


@pytest.mark.parametrize("mounted", [False, True], ids=["root", "mounted-child"])
@pytest.mark.drawing_gate_tripwire
def test_a_with_config_copy_holding_a_recording_object_is_declined_with_nothing_run(
    mounted: bool,
) -> None:
    """A stock ``with_config()`` copy holding a recording object at a top-level key — which
    LangGraph's merge of ``config`` tests for truth while it draws, at the root and, with ``xray``,
    at a mounted child — handed in itself or mounted under a stock parent: declined by the key's
    plain-data clause before any drawing (DEC-44 §3.1 (ii)), and the object's hooks run nowhere."""
    workflow = gk.build_with_config_copy(mounted=mounted)
    level = "the subgraph at 'child'" if mounted else "the compiled graph"

    _asked_declined(workflow, f"{level} holds `config` content that is not plain data")

    assert [hook for hook, _, _ in gk.RECORDS if hook.startswith("RecValue")] == [], gk.RECORDS
    assert _foreign_records() == [], gk.RECORDS


def test_a_stock_builderless_pregel_extracts_compiled_only() -> None:
    """The compiled-only path's stock twin: admitted, drawn one level deep, extracted."""
    envelope = extract(gk.hand_built())

    assert [node.id for node in envelope.ir.nodes] == ["step"]


#: Every existing fixture INTROSPECTION-SPEC §1 rule 3's key newly declines (EX-31), with the
#: clause of DEC-44 §3.1 that declines it and the words its reason carries — builder-primary
#: fixtures by the cross-check asked for (``every_depth``), builderless ones at the boundary.
#: The sample factories are pinned with these outcomes by ``tests/extraction/test_cross_check_census.py``,
#: EX-41's shapes by ``tests/extraction/test_cross_check_on_request.py``'s ``ASKED`` table.
NEWLY_DECLINED: dict[str, tuple[str, str]] = {
    "sentinel_runtime.build_armed_config_compiled": ("(i)", SUBCLASS),
    "sentinel_runtime.build_planted_config_compiled": (
        "(ii)",
        "holds `config` content that is not plain data",
    ),
    "sentinel_runtime.build_planted_config_key_compiled": (
        "(ii)",
        "holds `config` content that is not plain data",
    ),
    "sentinel_runtime.build_planted_config_attribute_key_compiled": (
        "(ii)",
        "holds an instance-dictionary key that is not an exact `str`",
    ),
    "sentinel_runtime.PREGELS[armed-config]": ("(i)", SUBCLASS),
    "sentinel_runtime.PREGELS[armed-runtime]": ("(i)", SUBCLASS),
    "sentinel_runtime.PREGELS[planted-dict]": (
        "(ii)",
        "keeps its members in an instance dictionary that is not an exact `dict`",
    ),
    "sentinel_runtime.PREGELS[planted-key]": (
        "(ii)",
        "holds an instance-dictionary key that is not an exact `str`",
    ),
    "cross_check_shapes A9a": ("(ii)", "holds `config` content that is not plain data"),
    "cross_check_shapes A9b": ("(ii)", "holds `config` content that is not plain data"),
    "cross_check_shapes A10": (
        "(i)",
        f"the subgraph at 'sub' is a tests:AuthorCompiled, {SUBCLASS}",
    ),
    "cross_check_shapes B1": (
        "(ii)",
        "holds `channels` that are not an exact `dict` keyed by exact `str`s",
    ),
    "cross_check_shapes B2": (
        "(ii)",
        "holds `nodes` that are not an exact `dict` keyed by exact `str`s",
    ),
    "cross_check_shapes B3": ("(i)", f"the compiled graph is a tests:AuthorCompiled, {SUBCLASS}"),
    "cross_check_shapes T": ("(i)", f"the subgraph at 'sub' is a tests:TruthChild, {SUBCLASS}"),
    "cross_check_shapes S-step": (
        "(i)",
        f"the subgraph at 'held' is a tests:HeldChild, {SUBCLASS}",
    ),
    "cross_check_shapes S-capture": (
        "(i)",
        f"the subgraph at 'held' is a tests:HeldChild, {SUBCLASS}",
    ),
}


def _newly_declined_fixtures() -> dict[str, tuple[Any, bool]]:
    """Each fixture of :data:`NEWLY_DECLINED`, built, with whether the drawing would recurse."""
    built: dict[str, tuple[Any, bool]] = {}
    for name in NEWLY_DECLINED:
        module, _, rest = name.partition(".")
        if module == "sentinel_runtime" and rest.startswith("PREGELS["):
            built[name] = (sr.PREGELS[rest[len("PREGELS[") : -1]](), False)
        elif module == "sentinel_runtime":
            built[name] = (getattr(sr, rest)(), True)
    shapes = xs.build().compiled
    for name in NEWLY_DECLINED:
        if name.startswith("cross_check_shapes "):
            built[name] = (shapes[name.split(" ", 1)[1]], True)
    return built


def test_each_existing_fixture_the_key_newly_declines_is_named_with_its_clause() -> None:
    """Box 2: every existing compiled fixture the key newly declines, named with the clause that
    declines it — by the order's walk over the levels the drawing would reach."""
    for name, (workflow, every_depth) in _newly_declined_fixtures().items():
        clause, words = NEWLY_DECLINED[name]
        _levels, declined = compiled_path._order_walk(workflow, every_depth=every_depth)
        assert clause in ("(i)", "(ii)")
        assert declined is not None and words in declined, (name, declined)


# ── Box 5: DEC-44 §3.1's recording fixtures, at the root and on a mounted child ─────────────


@pytest.mark.parametrize("placement", ["root", "child"])
@pytest.mark.parametrize("shape", sorted(gk.SHAPES))
@pytest.mark.drawing_gate_tripwire
def test_each_foreign_shape_is_declined_with_nothing_run_by_the_key_the_walk_or_a_drawing(
    shape: str, placement: str
) -> None:
    """Each foreign shape, at the root and on a mounted child, asked for the cross-check: declined
    with the reason of the clause that declines it; the shape's recorders record nothing from the
    key's test, the order's walk, the discovery, the gate, a drawing or a ``langgraph`` module —
    a record any recorder makes comes from one of the extractor's own reads (DEC-44 §3.5)."""
    workflow = gk.build_at_root(shape) if placement == "root" else gk.build_on_a_child(shape)
    level = "the compiled graph" if placement == "root" else "the subgraph at 'child'"

    declined = _check(_asked_declined(workflow, gk.SHAPES[shape].words)).declined

    assert declined is not None and declined.startswith(level), declined
    assert _foreign_records() == [], gk.RECORDS
    assert _unattributed() == [], gk.RECORDS
    assert _getter_records() == [], gk.RECORDS


@pytest.mark.parametrize("placement", ["root", "child"])
@pytest.mark.parametrize("shape", sorted(gk.SHAPES))
def test_each_foreign_shape_by_default_enters_no_gate_and_runs_nothing(
    shape: str, placement: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The same shapes by default: not requested, no gate entered for a drawing, and §4.1's
    discovery keys before it calls — nothing recorded from the key, the walk, the discovery or a
    ``langgraph`` module."""
    workflow = gk.build_at_root(shape) if placement == "root" else gk.build_on_a_child(shape)

    _default_not_requested(workflow, monkeypatch)

    assert _foreign_records() == [], gk.RECORDS
    assert _unattributed() == [], gk.RECORDS
    assert _getter_records() == [], gk.RECORDS


@pytest.mark.parametrize("asked", [False, True], ids=["default", "asked"])
@pytest.mark.parametrize("make", [gk.BarePregel, gk.MeasuredPregel], ids=lambda cls: cls.__name__)
@pytest.mark.drawing_gate_tripwire
def test_a_builderless_user_subclass_is_refused_whatever_it_defines(
    make: type[Pregel[Any, Any, Any, Any]], asked: bool
) -> None:
    """A builderless user ``Pregel`` subclass — one that defines nothing, or the three members —
    is refused at the object boundary (DEC-44 §3.7), asked or not, nothing of it run."""
    pregel = gk.hand_built()
    pregel.__class__ = make
    gk.arm()

    with pytest.raises(ExtractionError) as raised:
        extract(pregel, cross_check=asked)

    assert raised.value.reason is ExtractionErrorReason.NO_EXTRACTABLE_SURFACE
    assert SUBCLASS in str(raised.value)
    assert _foreign_records() == [], gk.RECORDS
    assert _unattributed() == [], gk.RECORDS
    assert _getter_records() == [], gk.RECORDS


@pytest.mark.parametrize("depth", [1, 2])
@pytest.mark.drawing_gate_tripwire
def test_a_foreign_child_recording_its_truth_hooks_is_declined_at_depth_one_and_two(
    depth: int,
) -> None:
    """A foreign child recording ``__bool__`` and ``__len__``, mounted at depth one or two: the
    order's walk takes only its type, so neither hook runs; the cross-check is declined. Before
    EX-31 ``get_subgraphs(recurse=True)`` tested it for truth."""
    workflow = gk.build_truth_child(depth=depth)
    where = "the subgraph at 'child'" if depth == 1 else "the subgraph at 'child|grand'"

    _asked_declined(workflow, f"{where} is a tests:TruthCompiled, {SUBCLASS}")

    assert [hook for hook, _, _ in gk.RECORDS if hook.startswith("TruthCompiled")] == []
    assert _foreign_records() == [], gk.RECORDS
    assert _unattributed() == [], gk.RECORDS


@pytest.mark.parametrize("depth", [1, 2])
def test_a_foreign_child_recording_its_truth_hooks_by_default_records_nothing(
    depth: int, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The same by default: at depth one the root's getter would test the child for truth, so it
    is withheld and the order's read discovers the mount; at depth two the root's getter reaches
    only the stock child, so it is called — and the grandchild is reached by no getter."""
    workflow = gk.build_truth_child(depth=depth)

    envelope, read = _read_of_a_default(workflow, monkeypatch)

    assert [hook for hook, _, _ in gk.RECORDS if hook.startswith("TruthCompiled")] == []
    assert _foreign_records() == [], gk.RECORDS
    assert _unattributed() == [], gk.RECORDS
    assert read == (NODE_SUBGRAPHS if depth == 1 else "get-subgraphs")
    # Both levels are carried: the expansion tests no mounted object for truth either.
    assert _carried(envelope) == ["child", "child/grand"][:depth]
    assert _discovered(envelope) == ("child",)
    assert envelope.disclosures == ()


@pytest.mark.parametrize("builder", [True, False], ids=["with-builder", "builderless"])
@pytest.mark.drawing_gate_tripwire
def test_an_object_whose_class_lies_is_keyed_by_its_type(builder: bool) -> None:
    """An object that is no ``Pregel``, whose ``__class__`` claims ``CompiledStateGraph``: the
    key takes ``type(obj)``, never ``__class__``, so it is foreign — declined with a builder,
    refused without one — and its own getters never run. The one record is the §2 dispatch's
    ``isinstance`` reading ``__class__`` (DEC-44 §3.5's residual)."""
    liar = gk.build_class_liar(builder=builder)

    if builder:
        _asked_declined(liar, NOT_A_PREGEL)
    else:
        with pytest.raises(ExtractionError) as raised:
            extract(liar, cross_check=True)
        assert NOT_A_PREGEL in str(raised.value)

    assert {hook for hook, _, _ in gk.RECORDS} == {"ClassLiar.__class__"}
    assert {gebra for _, _, gebra in gk.RECORDS} == {"gebra.extraction.dispatch:classify"}


@pytest.mark.drawing_gate_tripwire
def test_a_cyclic_mount_terminates_hashes_no_level_and_gains_no_warning(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A node whose ``subgraphs`` holds its own level: LangGraph's ``get_subgraphs(recurse=True)``
    recurses on it without end (DEC-44 §5 row 14). The order's walk keys levels by ``id()``, meets
    the level again on its path and declines the ``xray`` drawing — no recursive getter is called
    and no level is hashed or compared — while §4.1's discovery, one level deep, calls the root's
    getter once. The document and its warnings are the acyclic twin's: the walk writes nothing."""
    calls: list[str] = []
    getter = Pregel.__dict__["get_subgraphs"]

    def counted(self: Any, *args: Any, **kwargs: Any) -> Any:
        calls.append(f"get_subgraphs(recurse={bool(kwargs.get('recurse'))})")
        return getter(self, *args, **kwargs)

    def hashed(self: Any) -> int:
        gk.record("CompiledStateGraph.__hash__")
        return object.__hash__(self)

    def compared(self: Any, other: object) -> bool:
        gk.record("CompiledStateGraph.__eq__")
        return self is other

    cyclic, twin = gk.build_cyclic(), gk.build_cyclic(cyclic=False)
    with monkeypatch.context() as patched:
        patched.setattr(Pregel, "get_subgraphs", counted)
        patched.setattr(CompiledStateGraph, "__hash__", hashed)
        patched.setattr(CompiledStateGraph, "__eq__", compared)
        gk.arm()
        envelope = _asked_declined(cyclic, "a level the order's walk has already met on its path")
        gk.disarm()

        assert "get_subgraphs(recurse=True)" not in calls, calls
        assert calls == ["get_subgraphs(recurse=False)"], calls
        assert _foreign_records() == [], gk.RECORDS
        assert _unattributed() == [], gk.RECORDS
        # The patched hooks' own control: hashing and comparing a level record, here.
        gk.arm()
        hash(cyclic)
        assert cyclic == cyclic  # noqa: PLR0124 - the control
        gk.disarm()
        assert [hook for hook, _, _ in gk.RECORDS[-2:]] == [
            "CompiledStateGraph.__hash__",
            "CompiledStateGraph.__eq__",
        ], gk.RECORDS
    plain = extract(twin, cross_check=True)
    assert envelope.ir == plain.ir
    assert envelope.warnings == plain.warnings
    (record,) = envelope.disclosures
    assert record.node == "plan"


# ── The discovery's tripwire ─────────────────────────────────────────────────────────────────


def test_the_discovery_reads_nothing_of_a_foreign_child_on_the_read_alone() -> None:
    """DEC-44 §3.1's discovery tripwire, on the read alone: beside a foreign child recording
    ``__bool__``, ``__len__``, ``__eq__``, ``__hash__``, ``__getattribute__``, both getters and its
    metaclass's hooks, the order's walk and its read record nothing and name both nodes — the
    body-reached stock child's parent and the mount. Before EX-31 the getter ran the child's
    ``__bool__``."""
    workflow = gk.build_discovery_tripwire()
    gk.RECORDS.clear()

    found = compiled_path._discover_subgraphs(workflow)

    assert gk.RECORDS == []
    assert found.parents == ("mounts", "reaches")
    assert found.read == NODE_SUBGRAPHS


@pytest.mark.parametrize("first", [None, 0], ids=["none", "zero"])
def test_the_orders_read_counts_a_node_whose_subgraphs_is_non_empty_whatever_its_first_entry(
    first: object,
) -> None:
    """The order's read names a node a parent when its ``subgraphs`` is non-empty, the first entry
    being the child (INTROSPECTION-SPEC §1 rule 3, Order) — whatever that entry is, so a falsy
    first entry, which ``get_subgraphs()`` would omit, is counted, ``None`` as much as ``0``. The
    getter is withheld here by the foreign child mounted beside it."""
    workflow = gk.build_on_a_child("subclass-defining-nothing")
    gk.disarm()
    node: Any = workflow.nodes["plan"]
    node.subgraphs = [first]

    found = compiled_path._discover_subgraphs(workflow)

    assert found.read == NODE_SUBGRAPHS
    assert found.parents == ("child", "plan")


@pytest.mark.parametrize(
    "asked",
    [
        pytest.param(False, id="default"),
        pytest.param(True, id="asked", marks=pytest.mark.drawing_gate_tripwire),
    ],
)
def test_a_whole_extraction_attributes_every_record_on_the_child_to_the_extractors_own_reads(
    asked: bool, monkeypatch: pytest.MonkeyPatch
) -> None:
    """In a whole ``gebra.extract()``, default and asked: the mount expanded, the body-reached
    parent disclosed by ``node-subgraphs`` — and every record on the child attributed to one of
    the extractor's own reads DEC-44 §3.5 names (the direct-mount read's ``isinstance``, the
    contract and digest walks, and the §4.1 reads of an expanded child), none to a getter, the
    order's walk, its read or a drawing."""
    workflow = gk.build_discovery_tripwire()

    if asked:
        envelope = _asked_declined(
            workflow, f"the subgraph at 'mounts' is a tests:ForeignChild, {SUBCLASS}"
        )
    else:
        envelope = _default_not_requested(workflow, monkeypatch)

    assert {record.node: record.detail["seen_by"] for record in envelope.disclosures} == {
        "reaches": (NODE_SUBGRAPHS,),
    }
    assert (_carried(envelope), _discovered(envelope)) == (["mounts"], ("mounts", "reaches"))
    assert gk.RECORDS, "the child's recorders record the extractor's own reads"
    assert _foreign_records() == [], gk.RECORDS
    assert _unattributed() == [], gk.RECORDS
    assert _getter_records() == [], gk.RECORDS
    hooks = {hook for hook, _, _ in gk.RECORDS}
    assert hooks.isdisjoint(
        {
            "ForeignChild.__bool__",
            "ForeignChild.__len__",
            "ForeignChild.get_graph",
            "ForeignChild.get_subgraphs",
        }
    ), hooks


@pytest.mark.parametrize(
    "asked",
    [
        pytest.param(False, id="default"),
        pytest.param(True, id="asked", marks=pytest.mark.drawing_gate_tripwire),
    ],
)
def test_a_foreign_root_records_nothing_from_a_getter_the_walk_or_its_read(
    asked: bool, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The same foreign class handed in as the root, with its builder: no getter is called on it,
    no walk below it and no order's read at it — its type fails (i) — so its mount is seen by the
    direct-mount read alone, which expands it, and the root's records are the dispatch's and
    §4.1's."""
    workflow = gk.build_foreign_root()

    if asked:
        envelope = _asked_declined(
            workflow, f"the compiled graph is a tests:ForeignChild, {SUBCLASS}"
        )
    else:
        envelope = _default_not_requested(workflow, monkeypatch)

    assert (_carried(envelope), _discovered(envelope)) == (["child"], ())
    assert envelope.disclosures == ()
    assert _foreign_records() == [], gk.RECORDS
    assert _unattributed() == [], gk.RECORDS
    assert _getter_records() == [], gk.RECORDS


# ── DEC-47 §4 item (l): a default extraction keys only what §4.1's getter would reach ───────


def _keyed_during(workflow: Any, monkeypatch: pytest.MonkeyPatch, *, asked: bool) -> list[int]:
    keyed: list[int] = []
    key_level = compiled_path._key_level

    def counted(level: object) -> Any:
        keyed.append(id(level))
        return key_level(level)

    with monkeypatch.context() as patched:
        patched.setattr(compiled_path, "_key_level", counted)
        extract(workflow, cross_check=asked)
    return keyed


def _held_in_a_body(graph: Any) -> CompiledStateGraph[Any, Any, Any, Any]:
    """A stock graph whose ``plan`` node holds ``graph`` in its body — reached, never mounted."""

    def plan(state: Any) -> Any:
        gk.body(state)
        return graph.invoke(state)

    builder = StateGraph(gk.KeyState)
    builder.add_node("plan", plan)
    builder.add_edge(START, "plan")
    builder.add_edge("plan", END)
    return builder.compile()


@pytest.mark.drawing_gate_tripwire
def test_a_default_extraction_keys_only_the_levels_the_getter_reaches(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """DEC-47 §4 item (l), EX-31's to assert: a default extraction keys no level but those §4.1's
    getters are called on and those each call would reach — at the root and, since EX-22, at each
    expanded child level, whose own discovery DEC-48 §3.6 rules on both paths. A stock root
    mounting a stock child mounting a stock grandchild: each level is the root or an expanded
    one, so each is keyed by default. A graph held in a node's body is no level of the document,
    so nothing discovers below it by default: its own mount is keyed only by the cross-check asked
    for, which keys every level its drawing would reach."""
    root, middle, grand = gk.build_depth_two()

    by_default = set(_keyed_during(root, monkeypatch, asked=False))
    asked = set(_keyed_during(root, monkeypatch, asked=True))

    assert by_default == asked == {id(root), id(middle), id(grand)}

    below = gk.stock_compiled()
    held = gk.mounting(below, name="below")
    top = _held_in_a_body(held)
    by_default = set(_keyed_during(top, monkeypatch, asked=False))
    asked = set(_keyed_during(top, monkeypatch, asked=True))

    assert by_default == {id(top), id(held)}
    assert asked == {id(top), id(held), id(below)}


def test_a_default_extraction_keys_nothing_below_a_foreign_root(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A foreign root's getter is never called, so nothing below it is keyed by its discovery; the
    child it mounts is an expanded level, whose own discovery keys that level (DEC-48 §3.6) — and
    is made, with the level's other reads, before the root's own."""
    root = gk.build_foreign_root()
    gk.disarm()
    child = root.builder.nodes["child"].runnable

    assert _keyed_during(root, monkeypatch, asked=False) == [id(child), id(root)]


# ── The recorders' own controls ──────────────────────────────────────────────────────────────


@functools.cache
def _control_objects() -> dict[str, Any]:
    """One of each recording object, built once — the controls fire their hooks directly."""
    measured = gk.build_measured()
    node: Any = gk.stock_compiled().nodes["plan"]
    node.__class__ = gk.RecNode
    objects: dict[str, Any] = {
        "measured": measured.compiled,
        "measured pregel": measured.pregel,
        "foreign": gk.build_discovery_tripwire().nodes["mounts"].bound,
        "truth": gk.build_truth_child(depth=1).nodes["child"].bound,
        "liar": gk.build_class_liar(builder=False),
        "node": node,
        "method set": gk.build_at_root("method-set-on-the-level"),
        "getter set": gk.build_at_root("getter-set-on-the-level"),
    }
    for shape, name in (
        ("subclass-writing-a-langgraph-module", "forged"),
        ("subclass-with-recording-metaclass-hooks", "hooked"),
        ("class-body-binding-dict", "dict bound"),
    ):
        objects[name] = gk.build_at_root(shape)
    gk.disarm()
    return objects


def _controls() -> dict[str, tuple[Callable[[], Any], str]]:
    """Each recorded hook of ``sentinel_gate_key`` and the one operation that fires it."""
    o = _control_objects()
    s, d, items, v = gk.RecStr("a"), gk.RecDict(a=1), gk.RecList([1]), gk.RecValue()
    return {
        "RecStr.__hash__": (lambda: hash(s), "RecStr.__hash__"),
        "RecStr.__eq__": (lambda: s == "a", "RecStr.__eq__"),
        "RecStr.__ne__": (lambda: s != "b", "RecStr.__ne__"),
        "RecStr.__lt__": (lambda: s < "b", "RecStr.__lt__"),
        "RecStr.__format__": (lambda: format(s, ""), "RecStr.__format__"),
        "RecStr.__str__": (lambda: str(s), "RecStr.__str__"),
        "RecStr.__repr__": (lambda: repr(s), "RecStr.__repr__"),
        "RecDict.__getitem__": (lambda: d["a"], "RecDict.__getitem__"),
        "RecDict.get": (lambda: d.get("a"), "RecDict.get"),
        "RecDict.__contains__": (lambda: "a" in d, "RecDict.__contains__"),
        "RecDict.__iter__": (lambda: list(iter(d)), "RecDict.__iter__"),
        "RecDict.__len__": (lambda: len(d), "RecDict.__len__"),
        "RecDict.keys": (lambda: d.keys(), "RecDict.keys"),
        "RecDict.items": (lambda: d.items(), "RecDict.items"),
        "RecDict.values": (lambda: d.values(), "RecDict.values"),
        "RecDict.__setitem__": (lambda: d.__setitem__("b", 2), "RecDict.__setitem__"),
        "RecDict.copy": (lambda: d.copy(), "RecDict.copy"),
        "RecList.__iter__": (lambda: list(iter(items)), "RecList.__iter__"),
        "RecList.__len__": (lambda: len(items), "RecList.__len__"),
        "RecList.__getitem__": (lambda: items[0], "RecList.__getitem__"),
        "RecList.__contains__": (lambda: 1 in items, "RecList.__contains__"),
        "RecValue.__getattribute__": (lambda: v.__class__, "RecValue.__getattribute__(__class__)"),
        "RecValue.__eq__": (lambda: v == 1, "RecValue.__eq__"),
        "RecValue.__hash__": (lambda: hash(v), "RecValue.__hash__"),
        "RecValue.__bool__": (lambda: bool(v), "RecValue.__bool__"),
        "RecValue.__repr__": (lambda: repr(v), "RecValue.__repr__"),
        "RecNode.__getattribute__": (
            lambda: o["node"].triggers,
            "RecNode.__getattribute__(triggers)",
        ),
        "RecNode.copy": (lambda: o["node"].copy({}), "RecNode.copy"),
        "HookMeta.__eq__": (lambda: gk.HookedCompiled == object, "HookMeta.__eq__"),
        "HookMeta.__hash__": (lambda: hash(gk.HookedCompiled), "HookMeta.__hash__"),
        "HookMeta.__instancecheck__": (
            lambda: isinstance(1, gk.HookedCompiled),
            "HookMeta.__instancecheck__",
        ),
        "HookMeta.__subclasscheck__": (
            lambda: issubclass(int, gk.HookedCompiled),
            "HookMeta.__subclasscheck__",
        ),
        "HookMeta.__getattribute__": (
            lambda: gk.HookedCompiled.__name__,
            "HookMeta.__getattribute__(__name__)",
        ),
        "ForeignMeta.__eq__": (lambda: gk.ForeignChild == object, "ForeignMeta.__eq__"),
        "ForeignMeta.__hash__": (lambda: hash(gk.ForeignChild), "ForeignMeta.__hash__"),
        "ForeignMeta.__instancecheck__": (
            lambda: isinstance(1, gk.ForeignChild),
            "ForeignMeta.__instancecheck__",
        ),
        "ForeignMeta.__subclasscheck__": (
            lambda: issubclass(int, gk.ForeignChild),
            "ForeignMeta.__subclasscheck__",
        ),
        "ForeignMeta.__getattribute__": (
            lambda: gk.ForeignChild.__name__,
            "ForeignMeta.__getattribute__(__name__)",
        ),
        "ForeignChild.__bool__": (lambda: bool(o["foreign"]), "ForeignChild.__bool__"),
        "ForeignChild.__len__": (lambda: len(o["foreign"]), "ForeignChild.__len__"),
        "ForeignChild.__eq__": (lambda: o["foreign"] == object(), "ForeignChild.__eq__"),
        "ForeignChild.__hash__": (lambda: hash(o["foreign"]), "ForeignChild.__hash__"),
        "ForeignChild.__getattribute__": (
            lambda: o["foreign"].nodes,
            "ForeignChild.__getattribute__(nodes)",
        ),
        "ForeignChild.get_graph": (lambda: o["foreign"].get_graph(), "ForeignChild.get_graph"),
        "ForeignChild.get_subgraphs": (
            lambda: list(o["foreign"].get_subgraphs()),
            "ForeignChild.get_subgraphs",
        ),
        "TruthCompiled.__bool__": (lambda: bool(o["truth"]), "TruthCompiled.__bool__"),
        "TruthCompiled.__len__": (lambda: len(o["truth"]), "TruthCompiled.__len__"),
        "MeasuredCompiled.get_graph": (
            lambda: o["measured"].get_graph(),
            "MeasuredCompiled.get_graph",
        ),
        "MeasuredCompiled.get_subgraphs": (
            lambda: list(o["measured"].get_subgraphs()),
            "MeasuredCompiled.get_subgraphs",
        ),
        "config": (lambda: o["measured"].config, "config"),
        "MeasuredPregel.get_graph": (
            lambda: o["measured pregel"].get_graph(),
            "MeasuredPregel.get_graph",
        ),
        "MeasuredPregel.get_subgraphs": (
            lambda: list(o["measured pregel"].get_subgraphs()),
            "MeasuredPregel.get_subgraphs",
        ),
        "ForgedCompiled.get_graph": (lambda: o["forged"].get_graph(), "ForgedCompiled.get_graph"),
        "ForgedCompiled.get_subgraphs": (
            lambda: list(o["forged"].get_subgraphs()),
            "ForgedCompiled.get_subgraphs",
        ),
        "HookedCompiled.get_graph": (lambda: o["hooked"].get_graph(), "HookedCompiled.get_graph"),
        "HookedCompiled.get_subgraphs": (
            lambda: list(o["hooked"].get_subgraphs()),
            "HookedCompiled.get_subgraphs",
        ),
        "DictBoundCompiled.__dict__": (
            lambda: o["dict bound"].__dict__,
            "DictBoundCompiled.__dict__",
        ),
        "DictBoundCompiled.get_graph": (
            lambda: o["dict bound"].get_graph(),
            "DictBoundCompiled.get_graph",
        ),
        "ClassLiar.__class__": (lambda: o["liar"].__class__, "ClassLiar.__class__"),
        "ClassLiar.get_graph": (lambda: o["liar"].get_graph(), "ClassLiar.get_graph"),
        "ClassLiar.get_subgraphs": (
            lambda: list(o["liar"].get_subgraphs()),
            "ClassLiar.get_subgraphs",
        ),
        "instance.": (lambda: o["method set"].get_graph(), "instance.get_graph"),
        "instance.get_subgraphs": (
            lambda: o["getter set"].get_subgraphs(),
            "instance.get_subgraphs",
        ),
    }


#: The recorders :func:`_controls` fires, one by one — every hook family ``sentinel_gate_key``
#: records (:func:`test_every_hook_the_fixtures_record_has_a_control`).
CONTROLS = (
    "ClassLiar.__class__",
    "ClassLiar.get_graph",
    "ClassLiar.get_subgraphs",
    "DictBoundCompiled.__dict__",
    "DictBoundCompiled.get_graph",
    "ForeignChild.__bool__",
    "ForeignChild.__eq__",
    "ForeignChild.__getattribute__",
    "ForeignChild.__hash__",
    "ForeignChild.__len__",
    "ForeignChild.get_graph",
    "ForeignChild.get_subgraphs",
    "ForeignMeta.__eq__",
    "ForeignMeta.__getattribute__",
    "ForeignMeta.__hash__",
    "ForeignMeta.__instancecheck__",
    "ForeignMeta.__subclasscheck__",
    "ForgedCompiled.get_graph",
    "ForgedCompiled.get_subgraphs",
    "HookMeta.__eq__",
    "HookMeta.__getattribute__",
    "HookMeta.__hash__",
    "HookMeta.__instancecheck__",
    "HookMeta.__subclasscheck__",
    "HookedCompiled.get_graph",
    "HookedCompiled.get_subgraphs",
    "MeasuredCompiled.get_graph",
    "MeasuredCompiled.get_subgraphs",
    "MeasuredPregel.get_graph",
    "MeasuredPregel.get_subgraphs",
    "RecDict.__contains__",
    "RecDict.__getitem__",
    "RecDict.__iter__",
    "RecDict.__len__",
    "RecDict.__setitem__",
    "RecDict.copy",
    "RecDict.get",
    "RecDict.items",
    "RecDict.keys",
    "RecDict.values",
    "RecList.__contains__",
    "RecList.__getitem__",
    "RecList.__iter__",
    "RecList.__len__",
    "RecNode.__getattribute__",
    "RecNode.copy",
    "RecStr.__eq__",
    "RecStr.__format__",
    "RecStr.__hash__",
    "RecStr.__lt__",
    "RecStr.__ne__",
    "RecStr.__repr__",
    "RecStr.__str__",
    "RecValue.__bool__",
    "RecValue.__eq__",
    "RecValue.__getattribute__",
    "RecValue.__hash__",
    "RecValue.__repr__",
    "TruthCompiled.__bool__",
    "TruthCompiled.__len__",
    "config",
    "instance.",
    "instance.get_subgraphs",
)


def test_the_controls_name_every_recorder_they_fire() -> None:
    """The parametrization below and the controls cannot drift apart."""
    assert sorted(_controls()) == sorted(CONTROLS)


def test_every_hook_the_fixtures_record_has_a_control() -> None:
    """Each ``record(...)`` call in ``sentinel_gate_key`` — its hook's literal, up to the first
    interpolated part — is a family :data:`CONTROLS` fires, so no recorder of the fixtures goes
    uncontrolled."""
    source = Path(gk.__file__).read_text(encoding="utf-8")
    families = {
        re.split(r"[({]", literal, maxsplit=1)[0]
        for literal in re.findall(r'(?:record|_recording_function)\(f?"([^"]+)"\)', source)
    }
    families.discard("")
    assert families, "the fixtures record something, or this test checks nothing"
    controlled = {name.split("(")[0] for name in CONTROLS}
    assert families <= controlled, sorted(families - controlled)


@pytest.mark.parametrize("name", CONTROLS)
def test_each_recorder_records_when_its_hook_runs(name: str) -> None:
    """A recorder nobody shows recording proves nothing: each hook, fired directly, records."""
    call, hook = _controls()[name]
    gk.arm()

    call()

    assert hook in {recorded for recorded, _, _ in gk.RECORDS}, gk.RECORDS
