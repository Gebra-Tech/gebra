"""The extraction disclosures: a closed vocabulary beside the warnings, and the subgraph record.

Normative authority: INTROSPECTION-SPEC §8, "Extraction disclosures" (ratified — DEC-36), for
the record, its vocabulary and its order; §3 row (iv) and §4.1 for the two reads, and for the part
of what they see that the ``subgraph-read-as-one-node`` record is emitted over — the mounts left
unexpanded (DEC-39 §3.4; what is expanded is ``test_child_expansion.py``'s);
DEC-36 §3.8 for the strict-mode consequence; IR-SPEC §6.2 and the ledger's §6 comparator for
what "node-id order" means.

Four claims, one section each. The **vocabulary** is the ratified one and is not the warning
taxonomy. The **record** carries what its row says it carries. The **extraction** discloses each
node either read finds and the document does not carry the subgraph of, on each path, in node-id
order — and the set is a lower bound, which the
fixtures that no read can see pin as plainly as the ones that are seen. And **nothing is
invoked**: the direct-mount read is the ruled ``isinstance``, whose residual — the ``__class__``
read through the object's own attribute access, and the ``abc`` hooks the check can reach outside
the object — is pinned here rather than narrated, and every subgraph shape extracts in a fresh
interpreter whose network, ``compile()``, ``Runnable.invoke`` and ``Pregel.invoke``/``stream``
all raise.
"""

from __future__ import annotations

import gc
import json
import subprocess
import sys
from abc import ABC, ABCMeta
from collections.abc import Callable, Iterator
from itertools import pairwise
from pathlib import Path
from typing import Any

import pytest
from langgraph.graph.state import CompiledStateGraph
from langgraph.pregel import Pregel
from langgraph.pregel.protocol import PregelProtocol
from pydantic import ValidationError

from gebra.extraction import (
    DISCLOSURE_RULES,
    CompiledSurfaces,
    DisclosureRule,
    ExtractedFrom,
    ExtractionDisclosure,
    ExtractionDisclosureCode,
    ExtractionEnvelope,
    ExtractionWarningCode,
    ObjectFamily,
    disclosure_rule,
    extract,
    to_data,
    to_json,
)
from gebra.extraction.builder import _mounts_compiled_graph, _mounts_protocol
from gebra.extraction.disclosures import (
    DIRECT_MOUNT_READ,
    GET_SUBGRAPHS_READ,
    GETTER_UNREADABLE,
    GETTER_WITHHELD,
    INTERIOR_NOT_READ,
    LOWER_BOUND,
    NO_GETTER_ON_A_BUILDER,
    NODE_SUBGRAPHS_READ,
    SUBGRAPH_READS,
    LevelReads,
    UnexpandedMount,
    UnexpandedReason,
    in_disclosure_order,
    node_id_order,
    recursion_limit_binding_disclosure,
    unexpanded_mount_disclosures,
)
from gebra.ir import WorkflowIR, graph_version
from tests.sample_workflows import sentinel_compiled as sc
from tests.sample_workflows import sentinel_graph as sg
from tests.sample_workflows import sentinel_lcel as sl
from tests.sample_workflows import sentinel_subgraphs as ss

REPO_ROOT = str(Path(__file__).resolve().parents[2])
GOLDEN_IR = Path(__file__).resolve().parents[1] / "ir" / "golden" / "vector-001.canonical.json"

SUBGRAPH = ExtractionDisclosureCode.SUBGRAPH_READ_AS_ONE_NODE

#: INTROSPECTION-SPEC §8's disclosure table, row by row, as spelled there: DEC-36's two rows and
#: DEC-40's one. Written out rather than derived, so the vocabulary is compared with the spec.
RATIFIED_DISCLOSURE_ROWS = {
    "subgraph-read-as-one-node",
    "recursion-limit-bound-without-justification",
    "barrier-read-per-edge",
}

#: The ruled wording's load-bearing clauses (INTROSPECTION-SPEC §8), and DEC-36 §3.6's pointer to
#: child expansion, which only 1.0/1.1 output's records carried (DEC-48 §3.4).
CARRIED_AS_ONE_NODE = "mounts or reaches a compiled subgraph that this document carries as one node"
INTERIOR_CLAUSE = "its interior (child nodes, edges, entry, finish and state) was not read"
CHILD_EXPANSION_CLAUSE = "child expansion is the named ir 1.x feature of DEC-19's design register"

BOTH_READS = (DIRECT_MOUNT_READ, GET_SUBGRAPHS_READ)


@pytest.fixture(autouse=True)
def _clear_ledgers() -> Iterator[None]:
    """Every test starts with empty ledgers and ends with no sentinel fired."""
    sg.TRIPPED.clear()
    ss.MOUNT_READS.clear()
    yield
    assert sg.TRIPPED == [], sg.TRIPPED


def _seen(envelope: ExtractionEnvelope) -> dict[str, tuple[str, ...]]:
    """Node id → the reads that saw it, over the envelope's subgraph records."""
    return {
        disclosure.node: disclosure.detail["seen_by"]
        for disclosure in envelope.disclosures_of(SUBGRAPH)
        if disclosure.node is not None
    }


def _nodes(envelope: ExtractionEnvelope) -> list[str]:
    """The disclosed node ids, in the order the envelope holds them."""
    return [disclosure.node for disclosure in envelope.disclosures if disclosure.node]


def _surfaces(envelope: ExtractionEnvelope) -> CompiledSurfaces:
    surfaces = envelope.extracted_from.compiled
    assert surfaces is not None, "a §4 extraction always records its compiled-level surfaces"
    return surfaces


def _record(**overrides: Any) -> ExtractionDisclosure:
    """A valid subgraph record, with per-test overrides applied on top."""
    fields: dict[str, Any] = {
        "code": SUBGRAPH,
        "message": "node `legs` mounts or reaches a compiled subgraph",
        "node": "legs",
        "detail": {
            "seen_by": (DIRECT_MOUNT_READ,),
            "reason": "no-builder",
            "interior_not_read": INTERIOR_NOT_READ,
            "lower_bound": LOWER_BOUND,
        },
    }
    fields.update(overrides)
    return ExtractionDisclosure(**fields)


def _envelope(*disclosures: ExtractionDisclosure) -> ExtractionEnvelope:
    return ExtractionEnvelope(
        ir=WorkflowIR.model_validate_json(GOLDEN_IR.read_bytes()),
        extracted_from=ExtractedFrom(source="langgraph:StateGraph", family=ObjectFamily.BUILDER),
        disclosures=disclosures,
    )


# ── The vocabulary: the ratified rows, beside the warnings and never among them ──────────


def test_the_vocabulary_is_the_ratified_rows_and_this_build_emits_all_three() -> None:
    """§8's disclosure table has three rows; each joins the enum with the change that emits it.

    DEC-36 §4: "Whichever of EX-19 and EX-20 merges first introduces the disclosure carrier; the
    other appends its code" — EX-20 introduced it, EX-19 appended the binding record — and
    DEC-40's row is emitted from the same member by its own card, EX-23, which appended the
    barrier record third. So the enum is the spec's rows, in that order.
    """
    codes = [code.value for code in ExtractionDisclosureCode]

    assert set(codes) == RATIFIED_DISCLOSURE_ROWS
    assert codes == [
        "subgraph-read-as-one-node",
        "recursion-limit-bound-without-justification",
        "barrier-read-per-edge",
    ]


def test_no_disclosure_code_is_a_warning_code() -> None:
    """DEC-36 §3.6: "beside the §8 warning taxonomy, and deliberately outside it"."""
    warnings = {code.value for code in ExtractionWarningCode}

    assert {code.value for code in ExtractionDisclosureCode}.isdisjoint(warnings)
    assert "subgraph-read-as-one-node" not in warnings
    # The interim code DEC-19 retired is not revived under either vocabulary (DEC-36 §3.7).
    assert "subgraph-not-expanded" not in warnings | RATIFIED_DISCLOSURE_ROWS
    assert len(warnings) == 10


def test_every_code_has_a_rule_and_the_subgraph_rule_is_its_rows() -> None:
    """The rule table is what the record validates against; a code without one is unchecked."""
    assert set(DISCLOSURE_RULES) == set(ExtractionDisclosureCode)
    rule = disclosure_rule(SUBGRAPH)

    assert isinstance(rule, DisclosureRule)
    assert rule.node_required
    assert rule.detail_required == {"seen_by", "interior_not_read", "lower_bound"}
    assert "DEC-36" in rule.origin
    assert "lower bound" in rule.carries
    assert "the reason it was left unexpanded" in rule.carries


# ── The record: what its row says it carries ─────────────────────────────────────────────


def test_a_record_carries_code_message_node_and_structured_detail() -> None:
    """§8: "each record carries ``code``, a display-only ``message``, an optional ``node`` and a
    structured ``detail``, never a bare string"."""
    record = _record()

    assert record.code is SUBGRAPH
    assert record.node == "legs"
    assert record.detail["seen_by"] == (DIRECT_MOUNT_READ,)
    assert to_data(record)["detail"]["interior_not_read"] == list(INTERIOR_NOT_READ)


def test_the_subgraph_record_names_its_node() -> None:
    with pytest.raises(ValidationError, match="names a node id"):
        _record(node=None)


@pytest.mark.parametrize("missing", ["seen_by", "interior_not_read", "lower_bound"])
def test_the_subgraph_record_carries_every_member_its_row_names(missing: str) -> None:
    detail = dict(_record().detail)
    del detail[missing]

    with pytest.raises(ValidationError, match=missing):
        _record(detail=detail)


def test_a_record_detail_is_reportable_data_and_says_whose_it_is() -> None:
    """The warnings' reportable-data discipline, naming the record it refused for."""
    detail = {**_record().detail, "where": object()}

    with pytest.raises(ValidationError, match="not JSON data; a disclosure carries"):
        _record(detail=detail)


def test_a_record_message_is_never_empty_and_a_code_never_unratified() -> None:
    with pytest.raises(ValidationError):
        _record(message="")
    with pytest.raises(ValidationError):
        ExtractionDisclosure.model_validate_json(
            json.dumps({"code": "subgraph-not-expanded", "message": "x", "node": "legs"})
        )


# ── The envelope member: after the warnings, in the §8 order, outside hash scope ─────────


def test_the_envelope_carries_no_disclosure_by_default() -> None:
    assert _envelope().disclosures == ()


def test_disclosures_never_perturb_the_graph_version() -> None:
    """IR-SPEC §6.4 EXCLUDE names ``disclosures`` beside ``warnings`` (DEC-39 §3.8)."""
    disclosed = _envelope(_record())
    silent = _envelope()

    assert disclosed.graph_version() == silent.graph_version() == graph_version(silent.ir)


def test_the_envelope_holds_the_section_8_order_strictly() -> None:
    """Node-scoped records in node-id order, one per node and code — refused otherwise."""
    alpha, zeta = _record(node="alpha"), _record(node="zeta")

    assert _envelope(alpha, zeta).disclosures == (alpha, zeta)
    with pytest.raises(ValidationError, match="INTROSPECTION-SPEC §8"):
        _envelope(zeta, alpha)
    with pytest.raises(ValidationError, match="one record per level, node and code"):
        _envelope(alpha, alpha)


def test_the_envelope_holds_the_graph_scoped_records_by_level() -> None:
    """DEC-48 §3.2: "the top level's before each child level's, child levels in the node-id order of
    their carriers" — then the node-scoped ones, wherever their ids would fall among the
    carriers — "one record per level, node and code"."""
    ordered = (
        recursion_limit_binding_disclosure(3),
        recursion_limit_binding_disclosure(5, carrier="beta"),
        recursion_limit_binding_disclosure(5, carrier="beta/deep"),
        recursion_limit_binding_disclosure(5, carrier=ss.BEYOND_BMP_NAME),
        recursion_limit_binding_disclosure(5, carrier=ss.HIGH_BMP_NAME),
        _record(node="alpha"),
    )

    assert _envelope(*ordered).disclosures == ordered
    assert in_disclosure_order(reversed(ordered)) == ordered
    for earlier, later in pairwise(ordered):
        with pytest.raises(ValidationError, match="INTROSPECTION-SPEC §8"):
            _envelope(later, earlier)
    for record in ordered:
        with pytest.raises(ValidationError, match="one record per level, node and code"):
            _envelope(record, record)


@pytest.mark.parametrize(
    ("later", "earlier"),
    [
        ("the top level", "the level node 'sub' mounts"),
        ("the level node 'sub' mounts", "node 'legs'"),
    ],
)
def test_a_misplaced_record_is_refused_by_what_it_is_about(later: str, earlier: str) -> None:
    records = {
        "the top level": recursion_limit_binding_disclosure(3),
        "the level node 'sub' mounts": recursion_limit_binding_disclosure(3, carrier="sub"),
        "node 'legs'": _record(node="legs"),
    }

    with pytest.raises(ValidationError) as raised:
        _envelope(records[earlier], records[later])

    assert f"on {later} follows" in str(raised.value)
    assert f"on {earlier}: disclosures come" in str(raised.value)


@pytest.mark.parametrize("level", [None, 7, ("sub",), "", "sub//leg", "__start__"])
def test_the_level_a_record_names_is_a_node_id(level: Any) -> None:
    """The carrier's, which the order sorts by: a record that names no such level is refused where
    it is made."""
    record = recursion_limit_binding_disclosure(3)

    with pytest.raises(ValidationError):
        ExtractionDisclosure(
            code=record.code, message="a record", detail={**record.detail, "level": level}
        )


def test_node_id_order_is_the_ledger_comparator_not_code_point_order() -> None:
    """IR-SPEC §6.2: ``nodes[]`` are "compared as UTF-16 code units". U+1F600 is a surrogate pair
    there (lead unit 0xD83D) and comes before U+FF21, which comes first by code point."""
    beyond, high = _record(node=ss.BEYOND_BMP_NAME), _record(node=ss.HIGH_BMP_NAME)

    assert sorted([ss.HIGH_BMP_NAME, ss.BEYOND_BMP_NAME]) == [ss.HIGH_BMP_NAME, ss.BEYOND_BMP_NAME]
    assert sorted([ss.HIGH_BMP_NAME, ss.BEYOND_BMP_NAME], key=node_id_order) == [
        ss.BEYOND_BMP_NAME,
        ss.HIGH_BMP_NAME,
    ]
    assert _envelope(beyond, high).disclosures == (beyond, high)
    with pytest.raises(ValidationError, match="INTROSPECTION-SPEC §8"):
        _envelope(high, beyond)


def test_disclosures_read_by_node_and_by_code_and_reload_equal() -> None:
    envelope = _envelope(_record(node="alpha"), _record(node="zeta"))

    assert [d.node for d in envelope.disclosures_for("zeta")] == ["zeta"]
    assert envelope.disclosures_for("missing") == ()
    assert len(envelope.disclosures_of(SUBGRAPH)) == 2
    assert ExtractionEnvelope.model_validate_json(to_json(envelope)) == envelope


# ── The reads, per path and per shape ────────────────────────────────────────────────────

#: Per parent: the nodes whose subgraph the document carries, on either path — so neither path
#: discloses them (DEC-39 §3.4).
EXPANDED: dict[str, list[str]] = {
    "direct": ["legs"],
    "unchecked-direct": ["legs"],
    "builderless": [],
    "unchecked-builderless": [],
    "reached": [],
    "unchecked-reached": [],
    "every-mount": ["gamma_direct"],
    "unicode-names": [],
}

#: Per parent: the nodes the builder path discloses and the reads that saw each. An uncompiled
#: builder has one subgraph read, the direct mount (DEC-36 §3.6; PD-064 §10).
BUILDER_PATH: dict[str, dict[str, tuple[str, ...]]] = {
    "direct": {},
    "unchecked-direct": {},
    "builderless": {"legs": (DIRECT_MOUNT_READ,)},
    "unchecked-builderless": {"legs": (DIRECT_MOUNT_READ,)},
    "reached": {},
    "unchecked-reached": {},
    "every-mount": {
        "alpha_unchecked_builderless": (DIRECT_MOUNT_READ,),
        "zeta_builderless": (DIRECT_MOUNT_READ,),
    },
    "unicode-names": {
        ss.BEYOND_BMP_NAME: (DIRECT_MOUNT_READ,),
        ss.HIGH_BMP_NAME: (DIRECT_MOUNT_READ,),
    },
}

#: Per parent: the same, compiled — the unexpanded part of the two reads' union (DEC-36 §3.6).
COMPILED_PATH: dict[str, dict[str, tuple[str, ...]]] = {
    "direct": {},
    "unchecked-direct": {},
    "builderless": {"legs": BOTH_READS},
    "unchecked-builderless": {"legs": (DIRECT_MOUNT_READ,)},
    "reached": {"legs": (GET_SUBGRAPHS_READ,)},
    "unchecked-reached": {},
    "every-mount": {
        "alpha_unchecked_builderless": (DIRECT_MOUNT_READ,),
        "mid_reached": (GET_SUBGRAPHS_READ,),
        "zeta_builderless": BOTH_READS,
    },
    "unicode-names": {ss.BEYOND_BMP_NAME: BOTH_READS, ss.HIGH_BMP_NAME: BOTH_READS},
}

#: Per parent: what ``get_subgraphs()`` reports, expanded or not.
GETTER: dict[str, set[str]] = {
    "direct": {"legs"},
    "unchecked-direct": set(),
    "builderless": {"legs"},
    "unchecked-builderless": set(),
    "reached": {"legs"},
    "unchecked-reached": set(),
    "every-mount": {"gamma_direct", "mid_reached", "zeta_builderless"},
    "unicode-names": {ss.BEYOND_BMP_NAME, ss.HIGH_BMP_NAME},
}


def _carried(envelope: ExtractionEnvelope) -> list[str]:
    """The nodes whose subgraph the document carries."""
    return [node.id for node in envelope.ir.nodes if node.subgraph is not None]


@pytest.mark.parametrize("name", sorted(ss.PARENTS))
def test_the_builder_path_discloses_what_the_direct_mount_read_sees(name: str) -> None:
    envelope = extract(ss.PARENTS[name]())

    assert envelope.extracted_from.family is ObjectFamily.BUILDER
    assert _carried(envelope) == EXPANDED[name]
    assert _seen(envelope) == BUILDER_PATH[name]
    for disclosure in envelope.disclosures:
        assert disclosure.detail["reads_performed"] == (DIRECT_MOUNT_READ,)


@pytest.mark.parametrize("name", sorted(ss.PARENTS))
def test_the_compiled_path_discloses_the_union_of_both_reads(name: str) -> None:
    envelope = extract(ss.PARENTS[name]().compile())

    assert envelope.extracted_from.family is ObjectFamily.COMPILED
    assert _carried(envelope) == EXPANDED[name]
    assert _seen(envelope) == COMPILED_PATH[name]
    for disclosure in envelope.disclosures:
        assert disclosure.detail["reads_performed"] == BOTH_READS


@pytest.mark.parametrize("name", sorted(ss.PARENTS))
def test_the_getters_record_stays_the_getters_half(name: str) -> None:
    """``CompiledSurfaces.subgraphs`` keeps what ``get_subgraphs()`` reported, as DEC-19 placed it
    and DEC-36 keeps it — the getter's half of the union, never the union, and whether or not the
    document carries the subgraph — in node-id order."""
    envelope = extract(ss.PARENTS[name]().compile())

    getter = GETTER[name]
    assert set(_surfaces(envelope).subgraphs) == getter
    assert list(_surfaces(envelope).subgraphs) == sorted(getter, key=node_id_order)
    seen = {node for node, reads in COMPILED_PATH[name].items() if GET_SUBGRAPHS_READ in reads}
    assert seen == getter - set(EXPANDED[name])


def test_the_union_sees_a_direct_unchecked_mount_the_getter_misses() -> None:
    """A1-D36, measured: the direct-mount read sees a ``checkpointer=False`` child mounted
    directly, which ``get_subgraphs()`` skips — the reason DEC-36 rules the union, and why such
    a child is expanded, or disclosed as left unexpanded, all the same."""
    disclosed = extract(ss.build_unchecked_builderless_mount_parent().compile())
    expanded = extract(ss.build_unchecked_direct_mount_parent().compile())

    assert _surfaces(disclosed).subgraphs == _surfaces(expanded).subgraphs == ()
    assert _seen(disclosed) == {"legs": (DIRECT_MOUNT_READ,)}
    assert _carried(expanded) == ["legs"]


def test_a_reached_unchecked_child_is_seen_by_no_read() -> None:
    """The lower bound's remainder, pinned as what it is: a ``checkpointer=False`` child reached
    only from inside a node body is invisible to both reads, on both paths — so nothing is
    disclosed for it, and every disclosure that *is* made says this case exists."""
    parent = ss.build_unchecked_reached_mount_parent()

    assert extract(parent).disclosures == ()
    compiled = extract(parent.compile())
    assert compiled.disclosures == ()
    assert _surfaces(compiled).subgraphs == ()


@pytest.mark.parametrize(
    ("name", "expected"),
    [("mounted-pregel", {"pregel_step": (GET_SUBGRAPHS_READ,)}), ("unchecked-mounted-pregel", {})],
)
def test_the_compiled_only_path_discloses_the_getters_set(
    name: str, expected: dict[str, tuple[str, ...]]
) -> None:
    """§4.3 rule 4: no builder, so no direct-mount read — and every ``checkpointer=False``
    child is invisible, which the ruled lower-bound sentence says of this path in terms."""
    envelope = extract(ss.PREGELS[name]())

    assert envelope.warnings_of(ExtractionWarningCode.COMPILED_ONLY_EXTRACTION)
    assert _seen(envelope) == expected
    for disclosure in envelope.disclosures:
        assert disclosure.detail["reads_performed"] == (GET_SUBGRAPHS_READ,)


def test_disclosures_come_in_node_id_order_whatever_the_order_nodes_were_added() -> None:
    """§8: "one per node, in node-id order" — the fixture adds its mounts z, m, a, b, g."""
    for envelope in (
        extract(ss.build_every_mount_parent()),
        extract(ss.build_every_mount_parent().compile()),
    ):
        nodes = _nodes(envelope)
        assert len(nodes) == len(envelope.disclosures) >= 2
        assert nodes == sorted(nodes, key=node_id_order)
        assert len(nodes) == len(set(nodes))


def test_node_id_order_holds_for_names_the_two_comparators_disagree_on() -> None:
    """The ledger comparator, not Python's string order, on both paths and on the getter's
    record — the parent adds U+FF21 first, and U+1F600 is disclosed first."""
    parent = ss.build_unicode_mounts_parent()
    expected = [ss.BEYOND_BMP_NAME, ss.HIGH_BMP_NAME]

    assert _nodes(extract(parent)) == expected
    compiled = extract(parent.compile())
    assert _nodes(compiled) == expected
    assert list(_surfaces(compiled).subgraphs) == expected


@pytest.mark.parametrize(
    "factory",
    [
        sg.build_sentinel_graph,
        lambda: sg.build_sentinel_graph().compile(),
        sc.build_gated_pregel,
        sl.build_three_step_sequence,
    ],
    ids=["builder", "compiled", "compiled-only", "lcel"],
)
def test_a_graph_with_no_subgraph_carries_no_disclosure(factory: Callable[[], Any]) -> None:
    """The card's converse: one disclosure per discovered parent, and none without one."""
    assert extract(factory()).disclosures == ()


# ── A getter that cannot be read is not named as a read ──────────────────────────────────


def _unreadable_getter(*args: Any, **kwargs: Any) -> Any:
    raise RuntimeError("subgraph discovery is unreadable here")


@pytest.mark.parametrize("getter", [None, _unreadable_getter], ids=["missing", "raising"])
def test_a_getter_that_could_not_be_read_is_not_recorded_as_a_read(
    getter: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A record names the reads its extraction ran, because the lower bound rests on them; a
    getter that is missing or raised did not run, and the message says what that leaves unseen.

    ``Pregel``'s own getter, replaced for the test's duration: the object is admitted by
    INTROSPECTION-SPEC §1 rule 3's key, so its getter is called (DEC-44 §3.1). Set on the
    instance instead, the getter is never called (the next test).
    """
    compiled = ss.build_builderless_mount_parent().compile()
    monkeypatch.setattr(Pregel, "get_subgraphs", getter)

    envelope = extract(compiled)

    (record,) = envelope.disclosures
    assert record.detail["seen_by"] == (DIRECT_MOUNT_READ,)
    assert record.detail["reads_performed"] == (DIRECT_MOUNT_READ,)
    assert record.detail["lower_bound"] == LOWER_BOUND
    assert record.message.endswith(GETTER_UNREADABLE)
    assert _surfaces(envelope).subgraphs == ()


@pytest.mark.parametrize("getter", [None, _unreadable_getter], ids=["missing", "raising"])
def test_a_getter_set_on_the_instance_is_withheld_and_the_orders_read_discovers(
    getter: Any,
) -> None:
    """A getter set on a stock instance is a method set on the instance, so the object is
    foreign under INTROSPECTION-SPEC §1 rule 3's key (DEC-44 §3.1 (ii)) and the order withholds
    the getter: it is never called. Its type passes (i) and its instance dictionary is an exact
    ``dict``, so §4.1's discovery is the order's own read, named ``node-subgraphs`` — never as
    the getter — beside the direct-mount read; what that read finds needs no ``unseen`` note."""
    compiled = ss.build_builderless_mount_parent().compile()
    compiled.get_subgraphs = getter  # type: ignore[method-assign]

    envelope = extract(compiled)

    (record,) = envelope.disclosures
    assert record.detail["seen_by"] == (DIRECT_MOUNT_READ, NODE_SUBGRAPHS_READ)
    assert record.detail["reads_performed"] == (DIRECT_MOUNT_READ, NODE_SUBGRAPHS_READ)
    assert record.detail["lower_bound"] == LOWER_BOUND
    assert record.message.endswith(LOWER_BOUND)
    assert _surfaces(envelope).subgraphs == ("legs",)


def test_a_foreign_root_runs_no_compiled_level_read_and_says_so() -> None:
    """A root that fails the key's clause (i) — a user subclass, here one defining nothing — has
    neither getter called and no order's read made (DEC-44 §3.1, §3.7): its records keep the
    direct-mount read alone, and the message says what the withheld getter leaves unseen."""

    class Subclass(CompiledStateGraph[Any, Any, Any, Any]):
        pass

    compiled = ss.build_builderless_mount_parent().compile()
    compiled.__class__ = Subclass

    envelope = extract(compiled)

    (record,) = envelope.disclosures
    assert record.detail["seen_by"] == (DIRECT_MOUNT_READ,)
    assert record.detail["reads_performed"] == (DIRECT_MOUNT_READ,)
    assert record.message.endswith(GETTER_WITHHELD)
    assert _surfaces(envelope).subgraphs == ()


# ── What a record says ───────────────────────────────────────────────────────────────────


def _every_disclosure() -> Iterator[ExtractionDisclosure]:
    for factory in ss.PARENTS.values():
        yield from extract(factory()).disclosures
        yield from extract(factory().compile()).disclosures
    for pregel in ss.PREGELS.values():
        yield from extract(pregel()).disclosures


def test_every_record_says_the_set_is_a_lower_bound_in_the_ruled_words() -> None:
    """Acceptance: the lower-bound sentence appears in the disclosure — in its ``detail``, which
    is what a consumer branches on, and in its message, which is what a reader sees."""
    records = list(_every_disclosure())

    assert records, "the fixtures disclose something, or this test checks nothing"
    for record in records:
        assert record.detail["lower_bound"] == LOWER_BOUND
        # Every record says why its mount was left unexpanded (DEC-48 §3.4): a mount the direct-mount
        # read found, for a reason of its own; one only a discovery found, for the discovery's.
        assert "child_expansion" not in record.detail
        if DIRECT_MOUNT_READ in record.detail["seen_by"]:
            assert record.detail["reason"] == "no-builder"
        else:
            assert record.detail["reason"] in {"reached-from-body", "compiled-only"}
        assert LOWER_BOUND in record.message
        assert "lower bound, not a census" in record.message
        assert "complete" not in record.message


def test_the_message_is_the_ruled_wording() -> None:
    """§8's ruled wording, its ``(<reason>)`` clause in the record of every mount left unexpanded —
    a node only the getter saw included, with no pointer to child expansion (DEC-48 §3.4)."""
    (unexpanded,) = extract(ss.build_builderless_mount_parent().compile()).disclosures
    (reached,) = extract(ss.build_reached_mount_parent().compile()).disclosures

    assert unexpanded.message.startswith(
        f"node `legs` {CARRIED_AS_ONE_NODE} (no-builder); it is not expanded under this node — "
        f"{INTERIOR_CLAUSE}. {LOWER_BOUND}"
    )
    assert reached.message.startswith(
        f"node `legs` {CARRIED_AS_ONE_NODE} (reached-from-body); it is not expanded under this "
        f"node — {INTERIOR_CLAUSE}. {LOWER_BOUND}"
    )
    assert CHILD_EXPANSION_CLAUSE not in reached.message
    assert CHILD_EXPANSION_CLAUSE not in unexpanded.message
    for record in (unexpanded, reached):
        assert record.detail["interior_not_read"] == INTERIOR_NOT_READ


def test_only_a_path_without_the_getter_says_what_that_path_cannot_see() -> None:
    """An uncompiled builder has no ``get_subgraphs()``, so a subgraph that is not a node's own
    bound object is invisible there whatever its checkpointer — said in that path's messages,
    and only there; ``detail`` keeps the ruled sentence alone, and ``reads_performed`` is the
    structured fact."""
    (on_builder,) = extract(ss.build_builderless_mount_parent()).disclosures
    (on_compiled,) = extract(ss.build_builderless_mount_parent().compile()).disclosures

    assert on_builder.detail["lower_bound"] == on_compiled.detail["lower_bound"] == LOWER_BOUND
    assert on_builder.message.endswith(NO_GETTER_ON_A_BUILDER)
    assert NO_GETTER_ON_A_BUILDER not in on_compiled.message
    assert GETTER_UNREADABLE not in on_compiled.message


def _reads(
    performed: tuple[str, ...], discovered: tuple[str, ...] = (), by: str | None = None
) -> LevelReads:
    return LevelReads(performed=performed, discovered=frozenset(discovered), discovered_by=by)


def test_the_record_builder_refuses_an_inconsistent_emitter() -> None:
    """A node attributed to a read the extraction did not run is an emitter bug, named."""
    with pytest.raises(ValueError, match="did not run"):
        unexpanded_mount_disclosures(
            (), top=_reads((DIRECT_MOUNT_READ,), ("legs",), GET_SUBGRAPHS_READ)
        )
    with pytest.raises(ValueError, match="did not run"):
        unexpanded_mount_disclosures((), top=_reads(BOTH_READS, ("legs",), NODE_SUBGRAPHS_READ))
    with pytest.raises(ValueError, match="no subgraph read"):
        unexpanded_mount_disclosures((), top=_reads(("xray",)))
    with pytest.raises(ValueError, match="not a compiled-level read"):
        unexpanded_mount_disclosures((), top=_reads(BOTH_READS, (), DIRECT_MOUNT_READ))
    # The read that found the nodes is named by the caller, never assumed (DEC-44 §3.1: the
    # order's read is never recorded as the getter).
    with pytest.raises(ValueError, match="no compiled-level read"):
        unexpanded_mount_disclosures((), top=_reads(BOTH_READS, ("legs",)))
    assert unexpanded_mount_disclosures((), top=_reads(BOTH_READS)) == ()


def test_the_three_reads_are_spelled_as_ruled() -> None:
    """DEC-44 §3.1 rules the order's read's spelling, ``node-subgraphs``, beside the getter's
    ``get-subgraphs`` and the direct-mount read's ``direct-mount`` — the order INTROSPECTION-SPEC
    §8's row names them in — and the record names it, never as the getter. The fourth, the §5
    walk's ``fragment-walk``, is the read §8's row gains from 1.2 (DEC-40 §3.5; EX-25), last."""
    assert SUBGRAPH_READS == ("direct-mount", "get-subgraphs", "node-subgraphs", "fragment-walk")
    (record,) = unexpanded_mount_disclosures(
        (UnexpandedMount("legs", UnexpandedReason.NO_BUILDER),),
        top=_reads((DIRECT_MOUNT_READ, NODE_SUBGRAPHS_READ), ("legs",), NODE_SUBGRAPHS_READ),
    )
    assert record.detail["seen_by"] == ("direct-mount", "node-subgraphs")


# ── What does not move ───────────────────────────────────────────────────────────────────


@pytest.mark.parametrize("name", sorted(ss.PARENTS))
@pytest.mark.drawing_gate_tripwire
def test_a_document_carries_no_warning_for_an_unexpansion(name: str) -> None:
    """A mount left unexpanded is its parent node only — no child id, no ``/`` — and one that is
    expanded adds none at this level (DEC-39 §3.1). DEC-36 §3.8: the disclosure is not a warning,
    so the only warning the parents carry is the D-011 default every contract-free node gets, and
    none marks the IR partial."""
    asked = extract(ss.PARENTS[name]().compile(), cross_check=True)
    surfaces = asked.extracted_from.compiled
    check = None if surfaces is None else surfaces.cross_check
    # DEC-47 §4 item (k): the compiled extraction asked for the cross-check, and says so.
    assert check is not None and check.requested is True, check
    assert check.performed is (check.declined is None), check
    for envelope in (extract(ss.PARENTS[name]()), asked):
        assert not any("/" in node.id for node in envelope.ir.nodes)
        assert {w.code for w in envelope.warnings} <= {ExtractionWarningCode.CONTRACT_DEFAULTED}
        assert all(w.detail.get("ir_partial") is not True for w in envelope.warnings)
        assert _carried(envelope) == EXPANDED[name]
        assert envelope.ir.ir_version == ("1.2" if EXPANDED[name] else "1.0")


def test_the_builder_and_compiled_documents_of_one_parent_agree() -> None:
    """ANNOTATION §6 parity: the compiled path adds ``runtime`` and the getter's half of the
    union, never a byte of the builder's document."""
    builder = ss.build_every_mount_parent()
    from_builder = extract(builder)
    from_compiled = extract(builder.compile())

    assert to_data(from_builder)["ir"] == {
        key: value for key, value in to_data(from_compiled)["ir"].items() if key != "runtime"
    }
    assert set(_seen(from_builder)) < set(_seen(from_compiled))


# ── WA-07: the direct-mount read is the ruled isinstance, and its residual is pinned ──────


def test_the_direct_mount_read_is_the_ruled_isinstance_and_reads_only_class() -> None:
    """DEC-36 §3.6 / A1-D36: ``isinstance(runnable, langgraph.pregel.Pregel)``. On a mounted
    graph — a ``Pregel`` subclass, as every stock compiled graph is — it reads ``__class__``
    through the object's own attribute access and nothing else of the object: no interior
    surface, and no call beyond that one attribute access."""
    armed = ss.build_armed_mount_parent().nodes["legs"].runnable
    ss.MOUNT_READS.clear()

    assert _mounts_compiled_graph(armed) is True
    assert ss.MOUNT_READS == ["__class__"]


def test_a_class_liar_is_read_as_what_its_class_claims() -> None:
    """The residual INTROSPECTION-SPEC §3 row (iv) names for every ``isinstance`` on a bound
    object, measured: the object's ``__getattribute__`` and its ``__class__`` property run for
    the one name, and the check believes the answer — so this object would be disclosed."""
    liar = ss.ClassLiar()
    ss.MOUNT_READS.clear()

    assert _mounts_compiled_graph(liar) is True
    assert ss.MOUNT_READS == ["__class__", "ClassLiar.__class__"]


def test_the_abc_half_of_the_residual_reaches_author_hooks_outside_the_object() -> None:
    """The residual's other half, which §3 row (iv) does not name, measured: ``Pregel`` is an
    ``abc`` class, so a check of a type its caches do not hold runs ``__subclasscheck__`` on the
    metaclass and ``__subclasshook__`` of the classes in ``Pregel``'s subclass tree and registry,
    and hashes the object's type through that type's metaclass. The caches hold the type after
    one check — until an ``ABCMeta.register`` anywhere in the process clears them. The contract
    walk's ``isinstance`` tests against the ``abc`` classes it names carry the same residual.
    Every class here is the test's own, and is collected when it ends."""
    calls: list[str] = []

    class RecordingMeta(ABCMeta):
        def __subclasscheck__(cls, subclass: type) -> bool:
            calls.append(f"__subclasscheck__({subclass.__name__})")
            return super().__subclasscheck__(subclass)

    class AuthorsPregel(Pregel[Any, Any, Any, Any]):
        @classmethod
        def __subclasshook__(cls, subclass: type) -> Any:
            calls.append(f"__subclasshook__({subclass.__name__})")
            return NotImplemented

    class Registered(metaclass=RecordingMeta):
        pass

    class HashingMeta(type):
        def __hash__(cls) -> int:
            calls.append("__hash__")
            return type.__hash__(cls)

    class NeverCheckedBefore:
        pass

    class HashedType(metaclass=HashingMeta):
        pass

    class Elsewhere(ABC):
        pass

    Pregel.register(Registered)
    try:
        hooks = ["__subclasscheck__(NeverCheckedBefore)", "__subclasshook__(NeverCheckedBefore)"]
        calls.clear()
        assert _mounts_compiled_graph(NeverCheckedBefore()) is False
        assert sorted(calls) == sorted(hooks)

        calls.clear()
        assert _mounts_compiled_graph(NeverCheckedBefore()) is False
        assert calls == []

        Elsewhere.register(int)  # any registration, anywhere in the process, clears the caches
        calls.clear()
        assert _mounts_compiled_graph(NeverCheckedBefore()) is False
        assert sorted(calls) == sorted(hooks)

        calls.clear()
        assert _mounts_compiled_graph(HashedType()) is False
        assert "__hash__" in calls
    finally:
        del AuthorsPregel, Registered, RecordingMeta, HashingMeta, HashedType, Elsewhere
        gc.collect()


def test_the_protocol_forms_abc_half_reaches_hooks_of_the_protocols_tree() -> None:
    """``_mounts_protocol``'s residual, measured the way the first form's is: ``PregelProtocol``
    is an ``abc`` class, so a check of a type its caches do not hold runs the ``__subclasshook__``
    of a protocol class outside ``Pregel``'s tree and the metaclass ``__subclasscheck__`` of a
    class registered with ``PregelProtocol.register`` — and neither on the repeat — and hashes the
    type through its metaclass; its ``__eq__``, on the type's next check, is not pinned, as for the
    first form. Every class here is the test's own, and is collected when it ends."""
    calls: list[str] = []

    class RecordingMeta(ABCMeta):
        def __subclasscheck__(cls, subclass: type) -> bool:
            calls.append(f"__subclasscheck__({subclass.__name__})")
            return super().__subclasscheck__(subclass)

    class AuthorsProtocol(PregelProtocol):  # type: ignore[type-arg, misc, unused-ignore]
        @classmethod
        def __subclasshook__(cls, subclass: type) -> Any:
            calls.append(f"__subclasshook__({subclass.__name__})")
            return NotImplemented

    class Registered(metaclass=RecordingMeta):
        pass

    class NeverCheckedBefore:
        pass

    class HashingMeta(type):
        def __hash__(cls) -> int:
            calls.append("__hash__")
            return type.__hash__(cls)

    class HashedType(metaclass=HashingMeta):
        pass

    PregelProtocol.register(Registered)
    try:
        hooks = ["__subclasscheck__(NeverCheckedBefore)", "__subclasshook__(NeverCheckedBefore)"]
        calls.clear()
        assert _mounts_protocol(NeverCheckedBefore()) is False
        assert sorted(calls) == sorted(hooks)

        calls.clear()
        assert _mounts_protocol(NeverCheckedBefore()) is False
        assert calls == []

        calls.clear()
        assert _mounts_protocol(HashedType()) is False
        assert "__hash__" in calls
    finally:
        del AuthorsProtocol, Registered, RecordingMeta, HashingMeta, HashedType
        gc.collect()


def test_extracting_an_armed_mount_reads_none_of_its_interior() -> None:
    """End to end on the builder path: the armed graph holds no builder, so it is left
    unexpanded and disclosed; nothing it would answer about its interior is read — the builder is
    looked for in its instance dictionary, never asked of it — and none of its entry points runs
    (``TRIPPED`` stays empty).

    The armed object does record reads — the direct-mount read's ``__class__``, and the contract
    and digest walks' reads of every node's bound object (``isinstance`` tests and
    wrapper-chain attributes) — which ``tests/never_invokes_audit.md`` names for this card;
    none is an interior surface.
    """
    parent = ss.build_armed_mount_parent()
    ss.MOUNT_READS.clear()

    envelope = extract(parent)

    assert _seen(envelope) == {"legs": (DIRECT_MOUNT_READ,)}
    (record,) = envelope.disclosures
    assert record.detail["reason"] == "no-builder"
    assert set(ss.MOUNT_READS).isdisjoint(ss.INTERIOR_SURFACES), ss.MOUNT_READS


def test_the_mount_ledgers_record() -> None:
    """Armed controls: reading an interior surface of the armed graph records it, and running it
    raises the sentinel — so the empty ledgers above are evidence, not silence."""
    armed: Any = ss.build_armed_mount_parent().nodes["legs"].runnable
    ss.MOUNT_READS.clear()

    assert armed.nodes
    assert "nodes" in ss.MOUNT_READS
    with pytest.raises(sg.SentinelExecutedError):
        armed.invoke({"question": "q"})
    assert sg.TRIPPED
    sg.TRIPPED.clear()


def _compiled_children(bound: Any) -> list[Any]:
    """The compiled graphs a node's bound object holds: itself, or a closure's cell contents."""
    if isinstance(bound, Pregel):
        return [bound]
    function = getattr(bound, "func", None)
    cells = getattr(function, "__closure__", None) or ()
    return [cell.cell_contents for cell in cells if isinstance(cell.cell_contents, Pregel)]


def _bodies_under(graph: Any) -> list[Any]:
    """Every node body of a compiled graph: through its builder, or its own Pregel nodes."""
    builder = getattr(graph, "builder", None)
    if builder is not None:
        return [spec.runnable for spec in builder.nodes.values()]
    return [node.bound for node in graph.nodes.values()]


def test_every_body_in_the_subgraph_fixtures_is_armed() -> None:
    """Every parent node, closure, child node and Pregel step body raises
    ``SentinelExecutedError`` — the children reached through a direct mount, through a closure's
    cell, and through a builderless ``Pregel``'s node, so no body goes unarmed."""
    state: Any = {"query": "q", "plan": "p", "answer": "a"}
    bodies: list[Any] = []
    for factory in (*ss.PARENTS.values(), *ss.BUILDER_ONLY.values()):
        for spec in factory().nodes.values():
            bound: Any = spec.runnable
            if not isinstance(bound, Pregel):
                bodies.append(bound)
            for child in _compiled_children(bound):
                bodies.extend(_bodies_under(child))
    for pregel in ss.PREGELS.values():
        for node in pregel().nodes.values():
            bodies.extend(_bodies_under(node.bound))

    for body in bodies:
        function = getattr(body, "func", body)
        with pytest.raises(sg.SentinelExecutedError):
            function(state)
    sg.TRIPPED.clear()

    assert len(bodies) >= 40, len(bodies)


# ── WA-07: every subgraph shape, extracted in a guarded interpreter ───────────────────────

#: The guarded child — the guard prologue ``test_compiled`` uses, plus ``Pregel.invoke`` and
#: ``Pregel.stream``: a subgraph is a compiled graph, and running one is what extraction must
#: never do. The fixtures are built and compiled before the guard goes up (compiling is the
#: fixture's step); ``ChannelWrite.invoke`` stays allow-listed and counted, because the compiled
#: path's cross-check drawing of a stock graph runs it (route 4, ``test_compiled``).
_TRIPWIRE = """
import socket, sys

attempts = []
built = []


def _record(name):
    def _seen(*a, **k):
        attempts.append(name); print("WA07-TRIP", file=sys.stderr)
        raise AssertionError(name + " was reached")
    return _seen


class _CountSocket(socket.socket):
    def __new__(cls, *a, **k):
        built.append(a)
        return super().__new__(cls, *a, **k)


class _TripSocket(socket.socket):
    def __new__(cls, *a, **k):
        attempts.append("socket"); print("WA07-TRIP", file=sys.stderr)
        raise AssertionError("a socket was created on the disclosure path")


socket.socket = _CountSocket
socket.getaddrinfo = _record("getaddrinfo")
socket.gethostbyname = _record("gethostbyname")
socket.create_connection = _record("create_connection")

import gebra
from langchain_core.runnables.base import Runnable
from langgraph.graph.state import StateGraph
from langgraph.pregel import Pregel
from langgraph.pregel._write import ChannelWrite
from tests.sample_workflows import sentinel_graph as sg
from tests.sample_workflows import sentinel_subgraphs as ss

builders = {name: factory() for name, factory in ss.PARENTS.items()}
compiled = {name: builder.compile() for name, builder in builders.items()}
pregels = {name: factory() for name, factory in ss.PREGELS.items()}
builder_only = {name: factory() for name, factory in ss.BUILDER_ONLY.items()}
sg.TRIPPED.clear()
del ss.MOUNT_READS[:]

assert attempts == [], attempts
socket.socket = _TripSocket
StateGraph.compile = _record("StateGraph.compile")
Pregel.invoke = _record("Pregel.invoke")
Pregel.stream = _record("Pregel.stream")

channelwrite_invokes = []
_invoke_owner = next(cls for cls in ChannelWrite.__mro__ if "invoke" in vars(cls))
_real_invoke = _invoke_owner.invoke


def _guarded_invoke(self, *a, **k):
    if isinstance(self, ChannelWrite):
        channelwrite_invokes.append(type(self).__name__)
        return _real_invoke(self, *a, **k)
    attempts.append("invoke:" + type(self).__name__); print("WA07-TRIP", file=sys.stderr)
    raise AssertionError("Runnable.invoke reached a non-ChannelWrite: " + type(self).__name__)


def _trip_invoke(self, *a, **k):
    attempts.append("invoke:" + type(self).__name__); print("WA07-TRIP", file=sys.stderr)
    raise AssertionError("Runnable.invoke reached: " + type(self).__name__)


_invoke_owner.invoke = _guarded_invoke
Runnable.invoke = _trip_invoke

# DEC-47 §4 item (k): count, for each builder-primary extraction, the gate entries made for
# its cross-check's drawing and the drawings it took. Each wrapper calls the library's own
# function with the same arguments; they record and change nothing.
import gebra.extraction.compiled as _compiled

_entered = [0, 0]                 # builder-primary extractions made; how many are running
_gate_inside = []
_drawings_inside = []
_real_builder_primary = _compiled._extract_builder_primary
_real_gate = _compiled._drawing_hazard
_real_draw = _compiled._draw
_get_graphs_inside = []
from langgraph.pregel import Pregel as _Pregel

_real_get_graph = _Pregel.__dict__["get_graph"]


def _counted_builder_primary(*a, **k):
    _entered[0] += 1
    _entered[1] += 1
    try:
        return _real_builder_primary(*a, **k)
    finally:
        _entered[1] -= 1


def _counted_gate(*a, **k):
    if _entered[1]:
        _gate_inside.append(1)
    return _real_gate(*a, **k)


def _counted_draw(*a, **k):
    if _entered[1]:
        _drawings_inside.append(1)
    return _real_draw(*a, **k)


def _counted_get_graph(self, *a, **k):
    if _entered[1]:
        _get_graphs_inside.append(1)
    return _real_get_graph(self, *a, **k)


_compiled._extract_builder_primary = _counted_builder_primary
_compiled._drawing_hazard = _counted_gate
_compiled._draw = _counted_draw
_Pregel.get_graph = _counted_get_graph


def _builder_primary_record(envelope, before):
    # (gate entries, drawings, get_graph calls, requested, performed, no reason) for one
    # builder-primary extraction.
    check = envelope.extracted_from.compiled.cross_check
    return (
        len(_gate_inside) - before[1],
        len(_drawings_inside) - before[2],
        len(_get_graphs_inside) - before[3],
        check.requested,
        check.performed,
        check.declined is None,
    )

def _arm(asked):
    # One arm over every workflow: the default call, or the cross-check asked for (DEC-47 §3.2).
    disclosed, records = 0, []
    every = (*builders.values(), *compiled.values(), *pregels.values(), *builder_only.values())
    for workflow in every:
        before = (
            _entered[0], len(_gate_inside), len(_drawings_inside), len(_get_graphs_inside)
        )
        envelope = gebra.extract(workflow, cross_check=True) if asked else gebra.extract(workflow)
        assert envelope.ir.nodes
        envelope.graph_version()          # canonicalize and digest, still under the guard
        disclosed += len(envelope.disclosures)
        if _entered[0] > before[0]:
            records.append(_builder_primary_record(envelope, before))
    assert disclosed == %d, (asked, disclosed)
    return records


# Item (k)'s default arm (DEC-47 §3.1, §3.3): no builder-primary extraction enters the gate for
# a drawing or takes a drawing, and each records the cross-check as not requested.
by_default = _arm(asked=False)
assert by_default and set(by_default) == {(0, 0, 0, False, False, True)}, by_default
# Item (k)'s asked arm: every builder-primary extraction entered the gate for its cross-check's
# drawing exactly once and records the cross-check as requested, with a reason exactly when it
# was not performed; every comparison performed took one drawing and called get_graph() — the
# default arm's zero counts' control. Asking stops entering the gate: red here.
asked = _arm(asked=True)
assert asked and {(record[0], record[3]) for record in asked} == {(1, True)}, asked
assert all(record[4] is record[5] for record in asked), asked
assert all(record[1] == 1 and record[2] > 0 for record in asked if record[4]), asked
assert any(record[4] for record in asked), asked


def _claims():
    # The run's end-of-run claims, in one place so the controls can re-run the very assertions
    # the claim rests on rather than copies of them.
    assert channelwrite_invokes, "no ChannelWrite.invoke ran — the cross-check drawing never ran"
    remote = [m for m in sys.modules if m == "langgraph.pregel.remote"]
    assert not remote, "remote module imported: " + repr(remote)
    assert sg.TRIPPED == [], "tripped ledger: " + repr(sg.TRIPPED)
    reads = sorted(set(ss.MOUNT_READS) & ss.INTERIOR_SURFACES)
    assert not reads, "mount ledger: " + repr(reads)


_claims()
"""

_REPORT = "print(attempts)\n"


def _expected_disclosures() -> int:
    """How many records the guarded run must see — the per-path tables, plus the armed mount."""
    return (
        sum(len(seen) for seen in BUILDER_PATH.values())
        + sum(len(seen) for seen in COMPILED_PATH.values())
        + 1  # mounted-pregel; its unchecked twin discloses nothing
        + len(ss.BUILDER_ONLY)
    )


def _run_guarded(probe: str = "") -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-c", _TRIPWIRE % _expected_disclosures() + probe + _REPORT],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=False,
    )


def test_every_subgraph_shape_extracts_without_invoking_anything() -> None:
    """The WA-07 claim for the disclosure path, in a fresh interpreter.

    Every subgraph shape on every path it has — builder, compiled, compiled-only, and the armed
    mount on the builder path — with name resolution, socket construction, ``compile()``,
    ``Runnable.invoke`` (``ChannelWrite`` allow-listed and counted), ``Pregel.invoke`` and
    ``Pregel.stream`` all raising. The child asserts the number of records it saw, so a run that
    stopped disclosing would fail rather than pass with nothing to prove; that no sentinel body
    fired, the armed ones recording before they raise; that the armed mount's interior was never
    read; and that ``langgraph.pregel.remote`` was never imported. The mounts with a builder are
    expanded under that guard, on both paths. Item (k) of DEC-47 §4 adds
    that every builder-primary extraction entered the gate for its drawing exactly once —
    today's default takes that drawing; once it stops, this child fails until it asks for
    the cross-check.
    """
    result = _run_guarded()

    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == "[]", result.stdout
    assert "WA07-TRIP" not in result.stderr, result.stderr


@pytest.mark.parametrize(
    ("probe", "expected"),
    [
        ("ss.build_leg_child().compile()\n", "StateGraph.compile was reached"),
        ("compiled['direct'].invoke({})\n", "Pregel.invoke was reached"),
        ("compiled['direct'].stream({})\n", "Pregel.stream was reached"),
        ("socket.socket()\n", "a socket was created"),
        ("socket.getaddrinfo('example.invalid', 80)\n", "getaddrinfo was reached"),
        ("socket.gethostbyname('example.invalid')\n", "gethostbyname was reached"),
        ("socket.create_connection(('example.invalid', 80))\n", "create_connection was reached"),
        (
            "builders['direct'].nodes['plan_step'].runnable.invoke({})\n",
            "reached a non-ChannelWrite",
        ),
        ("Runnable.invoke(compiled['direct'], {})\n", "Runnable.invoke reached: "),
        ("builder_only['armed-mount'].nodes['legs'].runnable.nodes\n_claims()\n", "mount ledger"),
        ("sg.SentinelExecutedError('a probe sentinel')\n_claims()\n", "tripped ledger"),
        ("sys.modules['langgraph.pregel.remote'] = sys\n_claims()\n", "remote module imported"),
    ],
    ids=[
        "compile",
        "pregel-invoke",
        "pregel-stream",
        "socket",
        "getaddrinfo",
        "gethostbyname",
        "create_connection",
        "runnable-invoke",
        "runnable-invoke-backstop",
        "mount-ledger",
        "tripped-ledger",
        "remote-module",
    ],
)
def test_each_raiser_in_the_guarded_child_is_armed(probe: str, expected: str) -> None:
    """A tripwire nobody trips proves nothing — each raiser of the child gets its own control, run
    after the child's own assertions so it proves the raiser was live at the end of that run; and
    each ledger and module claim gets one that seeds its event and re-runs the child's own
    ``_claims()``, so the control fails if those assertions were ever taken out."""
    result = _run_guarded(probe)

    assert result.returncode != 0
    assert expected in result.stderr
