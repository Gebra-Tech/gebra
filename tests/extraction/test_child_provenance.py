"""A mounted child's ``with_config`` binding, and its level's provenance record (EX-45).

Normative authority: DEC-48 §3.2 and §3.3; INTROSPECTION-SPEC §4.1 (the ``with_config`` bullet, the
subgraph bullet's provenance sentence) and §8 (the order of the disclosures, the binding row, "A
record about a child level"); ANNOTATION-API-SPEC §3 and §4; DEC-36 §3.3. One section per rule: the
binding's outcomes; whose declaration it is compared with; the disclosures by level; what a
level's record holds, and which levels have one.

The graphs and the places they are mounted at are ``test_child_expansion``'s and
``test_child_tripwires``'s. What these reads run of an author's object is
``test_child_provenance_tripwires``'s.
"""

from __future__ import annotations

import json
import re
from collections.abc import Callable, Iterator
from pathlib import Path
from typing import Any

import pytest
from langgraph.graph import END, START, StateGraph
from langgraph.types import RetryPolicy
from pydantic import ValidationError

import gebra
from gebra import extract
from gebra.annotations import RUNTIME_ATTRIBUTE
from gebra.extraction import (
    BindingOutcome,
    CompiledSurfaces,
    CrossCheck,
    ExtractedFrom,
    ExtractionDisclosure,
    ExtractionDisclosureCode,
    ExtractionEnvelope,
    ExtractionWarning,
    ExtractionWarningCode,
    ObjectFamily,
    to_json,
)
from gebra.extraction.disclosures import DECLARATION_SURFACES, NO_WITNESS_FROM_A_BINDING
from gebra.ir.canonical import canonical_bytes
from gebra.ir.models import Node, Subgraph
from gebra.verify.run import extraction_notes_of
from tests import substrate
from tests.extraction.test_child_expansion import (
    BOTH_PATHS,
    SCHEMA,
    Leg,
    Trip,
    _around,
    _body,
    _builderless,
    _extract,
    _leg,
    _nothing_runs,  # noqa: F401 - the autouse fixture, for this module too
    _refusing_label,
    samples,  # noqa: F401 - a fixture
)
from tests.extraction.test_child_tripwires import EVERYWHERE, _carrier, _placed
from tests.extraction.test_child_tripwires import _level as _level_at
from tests.extraction.test_cross_check_census import EXCLUDED, OUTCOMES
from tests.sample_workflows import sentinel_subgraphs as ss

BOUND_ALONE = ExtractionDisclosureCode.RECURSION_LIMIT_BOUND_WITHOUT_JUSTIFICATION
SUBGRAPH = ExtractionDisclosureCode.SUBGRAPH_READ_AS_ONE_NODE


def _bound(limit: Any, *, declared: int | None = None) -> Any:
    """A compiled child bound to ``limit``, over a builder that declares ``declared`` if any."""
    graph = _leg()
    if declared is not None:
        gebra.recursion_limit(graph, declared, justification="two steps, twice")
    return graph.compile().with_config(recursion_limit=limit)


def _records(envelope: ExtractionEnvelope) -> dict[str, CompiledSurfaces]:
    """The provenance records of an envelope's child levels, by carrier."""
    held = envelope.extracted_from.child_levels
    return {} if held is None else held


def _binding(envelope: ExtractionEnvelope, carrier: str) -> tuple[int, BindingOutcome] | None:
    record = _records(envelope)[carrier].recursion_limit_binding
    return None if record is None else (record.value, record.outcome)


def _warned(envelope: ExtractionEnvelope) -> list[ExtractionWarning]:
    """The warnings but the contract floor's, which every bare node of these graphs has."""
    floor = ExtractionWarningCode.CONTRACT_DEFAULTED
    return [warning for warning in envelope.warnings if warning.code is not floor]


def _declared(level: Subgraph | None) -> int | None:
    """The ``recursion_limit`` a level's own ``runtime`` carries."""
    assert level is not None
    if level.runtime is None or level.runtime.recursion_limit is None:
        return None
    return level.runtime.recursion_limit.value


# ── The binding's outcomes (DEC-48 §3.2) ─────────────────────────────────────────────────


@EVERYWHERE
def test_a_binding_equal_to_the_childs_declaration_is_recorded_only(place: str) -> None:
    envelope = extract(_placed(_bound(4, declared=4), place))

    assert _binding(envelope, _carrier(place)[-1]) == (4, BindingOutcome.CORROBORATES)
    assert _warned(envelope) == []
    assert envelope.disclosures == ()
    assert _declared(_level_at(envelope, place)) == 4


@EVERYWHERE
def test_a_binding_that_differs_from_the_childs_declaration_is_warned_and_the_declaration_kept(
    place: str,
) -> None:
    """``annotation-conflict`` at the graph's scope — no node, no slots — with both surfaces, both
    values and the level."""
    envelope = extract(_placed(_bound(7, declared=4), place))

    at = _carrier(place)[-1]
    assert _binding(envelope, at) == (7, BindingOutcome.CONFLICTS)
    (warning,) = _warned(envelope)
    assert warning.code is ExtractionWarningCode.ANNOTATION_CONFLICT
    assert (warning.node, warning.slots) == (None, ())
    assert warning.detail == {
        "scope": "graph",
        "slot": "runtime.recursion_limit",
        "rule": "binding-differs",
        "surfaces": {"declared": "graph-level", "bound": "with_config"},
        "values": {"declared": 4, "bound": 7},
        "kept": "declared",
        "level": at,
    }
    assert warning.message.endswith(f"(in the graph that node `{at}` mounts)")
    assert envelope.disclosures == ()
    assert _declared(_level_at(envelope, place)) == 4


@EVERYWHERE
def test_a_binding_the_child_does_not_declare_is_disclosed_and_fills_nothing(place: str) -> None:
    """INTROSPECTION-SPEC §8's row at a child: the bound value, the one surface that declares a
    child level's slot, the level, and that no witness is read from the binding alone."""
    envelope = extract(_placed(_bound(7), place))

    at = _carrier(place)[-1]
    assert _binding(envelope, at) == (7, BindingOutcome.DISCLOSED)
    (record,) = envelope.disclosures
    assert (record.code, record.node) == (BOUND_ALONE, None)
    assert record.detail == {
        "bound_value": 7,
        "declaration_surfaces": DECLARATION_SURFACES[:1],
        "witness": NO_WITNESS_FROM_A_BINDING,
        "level": at,
    }
    assert f"the compiled graph that node `{at}` mounts binds recursion_limit=7" in record.message
    assert "gebra.recursion_limit(graph, value, justification=...)" in record.message
    assert "that level's `runtime.recursion_limit` is absent" in record.message
    assert "[runtime]" not in record.message
    assert not re.search(r"guarantee|bounded|halts|terminates", record.message, re.IGNORECASE)
    assert _warned(envelope) == []
    level = _level_at(envelope, place)
    assert level is not None and level.runtime is None


@pytest.mark.parametrize("limit", [True, "7", -3, 2**53], ids=["bool", "string", "low", "high"])
@pytest.mark.parametrize("declared", [None, 4], ids=["undeclared", "declared"])
@EVERYWHERE
def test_an_unusable_bound_value_is_warned_and_is_no_binding(
    limit: Any, declared: int | None, place: str
) -> None:
    """Whatever the child declares: ``unsupported-construct``, the level named, the IR whole."""
    envelope = extract(_placed(_bound(limit, declared=declared), place))

    at = _carrier(place)[-1]
    assert _binding(envelope, at) is None
    (warning,) = _warned(envelope)
    assert warning.code is ExtractionWarningCode.UNSUPPORTED_CONSTRUCT
    assert warning.node is None
    assert warning.detail["construct"] == "recursion-limit-binding-unusable"
    assert warning.detail["location"] == {"attribute": "config", "key": "recursion_limit"}
    assert warning.detail["level"] == at
    assert warning.detail["ir_partial"] is False
    assert envelope.disclosures == ()
    assert _declared(_level_at(envelope, place)) == declared


@EVERYWHERE
def test_an_unreadable_config_is_warned_and_is_no_binding(place: str) -> None:
    child: Any = _leg().compile()
    child.config = [("recursion_limit", 7)]

    envelope = extract(_placed(child, place))

    at = _carrier(place)[-1]
    assert _binding(envelope, at) is None
    (warning,) = _warned(envelope)
    assert warning.detail["construct"] == "recursion-limit-binding-unreadable"
    assert (warning.node, warning.detail["level"]) == (None, at)
    assert envelope.disclosures == ()


@EVERYWHERE
def test_an_unbound_child_records_no_binding(place: str) -> None:
    """Never a default: "the provenance record is empty when no binding exists" (DEC-36 §3.4)."""
    configured = _leg().compile().with_config(tags=["a copy"], configurable={"thread_id": "1"})

    for child in (_leg().compile(), configured):
        envelope = extract(_placed(child, place))
        assert _binding(envelope, _carrier(place)[-1]) is None
        assert (_warned(envelope), envelope.disclosures) == ([], ())


# ── Whose declaration it is compared with ────────────────────────────────────────────────


@BOTH_PATHS
def test_a_childs_binding_is_not_compared_with_what_encloses_it(path: str, tmp_path: Path) -> None:
    """DEC-48 §3.2: "that level's own declaration only". The same number, declared on the parent's
    builder and in the sidecar's ``[runtime]`` table, corroborates nothing of the child's."""
    sidecar = tmp_path / "gebra.toml"
    sidecar.write_text(
        f'{SCHEMA}[runtime]\nrecursion_limit = {{ value = 9, justification = "the trip" }}\n',
        encoding="utf-8",
    )
    parent = gebra.recursion_limit(_around(_bound(9)), 9, justification="the trip")

    envelope = _extract(parent, path, sidecar=sidecar)

    assert envelope.ir.runtime is not None and envelope.ir.runtime.recursion_limit is not None
    assert envelope.ir.runtime.recursion_limit.value == 9
    assert _binding(envelope, "sub") == (9, BindingOutcome.DISCLOSED)
    (record,) = envelope.disclosures
    assert record.detail["level"] == "sub"
    assert _warned(envelope) == []


@pytest.mark.parametrize("declaring", ["outer", "inner"])
@BOTH_PATHS
def test_a_level_declares_for_neither_the_level_above_nor_the_one_below(
    declaring: str, path: str
) -> None:
    outer, inner = (5 if declaring == level else None for level in ("outer", "inner"))
    middle = _around(_bound(5, declared=inner), "leg", Leg)
    if outer is not None:
        gebra.recursion_limit(middle, outer, justification="five steps")

    envelope = _extract(_around(middle.compile().with_config(recursion_limit=5)), path)

    silent = "sub/leg" if declaring == "outer" else "sub"
    for carrier in ("sub", "sub/leg"):
        outcome = BindingOutcome.DISCLOSED if carrier == silent else BindingOutcome.CORROBORATES
        assert _binding(envelope, carrier) == (5, outcome)
    assert [record.detail["level"] for record in envelope.disclosures] == [silent]


@BOTH_PATHS
def test_what_the_parent_binds_is_the_parents(path: str) -> None:
    parent = _around(_leg().compile())
    workflow: Any = parent if path == "builder" else parent.compile().with_config(recursion_limit=3)

    envelope = extract(workflow)

    assert _binding(envelope, "sub") is None
    assert [record.detail.get("level") for record in envelope.disclosures] == (
        [] if path == "builder" else [None]
    )


@BOTH_PATHS
def test_a_declaration_that_is_rejected_declares_nothing_for_the_binding(path: str) -> None:
    """A hand-set attribute the call would refuse: the rejection and the binding are two records of
    one level."""
    graph = _leg()
    setattr(graph, RUNTIME_ATTRIBUTE, {"recursion_limit": 7})

    envelope = _extract(_around(graph.compile().with_config(recursion_limit=7)), path)

    (warning,) = _warned(envelope)
    assert warning.code is ExtractionWarningCode.ANNOTATION_INVALID
    (record,) = envelope.disclosures
    assert warning.detail["level"] == record.detail["level"] == "sub"
    assert _binding(envelope, "sub") == (7, BindingOutcome.DISCLOSED)


# ── The disclosures, by level (INTROSPECTION-SPEC §8; DEC-48 §3.2) ───────────────────────


def _mounting(**mounts: Any) -> StateGraph[Any]:
    """A graph that mounts each of ``mounts`` under its name, in a chain after ``plan``."""
    parent: StateGraph[Any] = StateGraph(Trip)
    parent.add_node("plan", _body("plan"))
    parent.add_edge(START, "plan")
    last = "plan"
    for name, mounted in mounts.items():
        parent.add_node(name, mounted)
        parent.add_edge(last, name)
        last = name
    parent.add_edge(last, END)
    return parent


@BOTH_PATHS
def test_the_disclosures_come_by_level_then_by_node(path: str) -> None:
    """The top level's graph-scoped record, then each child level's in the order of their
    carriers' ids, then the node-scoped ones — however the graph was put together, and wherever a
    node's own id would fall among the carriers'."""
    deep = _around(_bound(7), "leg", Leg).compile().with_config(recursion_limit=5)
    parent = _mounting(b=_bound(6), **{"a-node": _builderless()}, a=deep)
    workflow: Any = parent if path == "builder" else parent.compile().with_config(recursion_limit=3)

    envelope = extract(workflow)

    found = [
        (record.code, record.node, record.detail.get("level"), record.detail.get("bound_value"))
        for record in envelope.disclosures
    ]
    top = [] if path == "builder" else [(BOUND_ALONE, None, None, 3)]
    assert found == [
        *top,
        (BOUND_ALONE, None, "a", 5),
        (BOUND_ALONE, None, "a/leg", 7),
        (BOUND_ALONE, None, "b", 6),
        (SUBGRAPH, "a-node", None, None),
    ]
    assert list(_records(envelope)) == ["a", "a/leg", "b"]


@BOTH_PATHS
def test_the_levels_come_in_the_ledgers_order_and_not_pythons(path: str) -> None:
    """The ledger §6 comparator, UTF-16 code units: the name that sorts second as a Python string
    comes first."""
    high, beyond = ss.HIGH_BMP_NAME, ss.BEYOND_BMP_NAME
    assert sorted([high, beyond]) == [high, beyond]

    envelope = _extract(_mounting(**{high: _bound(5), beyond: _bound(6)}), path)

    assert [record.detail["level"] for record in envelope.disclosures] == [beyond, high]
    assert list(_records(envelope)) == [beyond, high]


@BOTH_PATHS
def test_one_graph_mounted_twice_is_two_levels_records(path: str) -> None:
    child = _bound(7)

    envelope = _extract(_mounting(there=child, back=child), path)

    assert [record.detail["level"] for record in envelope.disclosures] == ["back", "there"]
    assert {carrier: _binding(envelope, carrier) for carrier in _records(envelope)} == {
        "back": (7, BindingOutcome.DISCLOSED),
        "there": (7, BindingOutcome.DISCLOSED),
    }


@BOTH_PATHS
def test_a_run_report_carries_each_levels_record(path: str) -> None:
    envelope = _extract(_mounting(a=_bound(5), b=_bound(6)), path)

    notes = [note for note in extraction_notes_of(envelope) if note.is_disclosure]

    assert [(note.code, note.node, note.detail["level"]) for note in notes] == [
        (BOUND_ALONE.value, None, "a"),
        (BOUND_ALONE.value, None, "b"),
    ]


# ── The level's provenance record (reading (P1)) ─────────────────────────────────────────


def _as_a_level(held: CompiledSurfaces) -> dict[str, Any]:
    """What the top level's record holds that a child level's does, under ``sub``'s path."""
    handlers = held.error_handlers.items()
    return {
        "subgraphs": [f"sub/{parent}" for parent in held.subgraphs],
        "error_handlers": {f"sub/{node}": f"sub/{handler}" for node, handler in handlers},
        "folded_defaults": [(f"sub/{entry.node}", entry.member) for entry in held.folded_defaults],
        "binding": held.recursion_limit_binding,
    }


def _facts(held: CompiledSurfaces) -> dict[str, Any]:
    return {
        "subgraphs": list(held.subgraphs),
        "error_handlers": held.error_handlers,
        "folded_defaults": [(entry.node, entry.member) for entry in held.folded_defaults],
        "binding": held.recursion_limit_binding,
    }


@pytest.mark.parametrize("name", sorted(set(OUTCOMES) - set(EXCLUDED)))
@BOTH_PATHS
def test_a_level_records_what_the_same_graph_records_alone(
    name: str,
    path: str,
    samples: dict[str, Callable[[], object]],  # noqa: F811 - the fixture
) -> None:
    """DEC-48 §3.2: "a mounted level records, under full-path ids, what the same child extracted
    alone records" — over the cross-check census's sample graphs, and the levels they mount. Its
    discovered parents are its own discovery's (DEC-48 §3.6), and its cross-check record is the
    compiled path's, not requested here; a builder handed in has none at any level."""
    made: Any = samples[name]()
    child = made.compile() if isinstance(made, StateGraph) else made

    alone, mounted = extract(child), _extract(_around(child), path)

    assert alone.extracted_from.compiled is not None
    own = {"": alone.extracted_from.compiled, **_records(alone)}
    expected = {f"sub/{at}".rstrip("/"): _as_a_level(held) for at, held in own.items()}
    assert {at: _facts(held) for at, held in _records(mounted).items()} == expected
    checks = {held.cross_check for held in _records(mounted).values()}
    assert checks == ({None} if path == "builder" else {alone.extracted_from.compiled.cross_check})

    def said(envelope: ExtractionEnvelope, prefix: str) -> list[tuple[str, str]]:
        """What the envelope says of a binding, and of which level."""
        records: list[ExtractionDisclosure | ExtractionWarning] = [
            *envelope.disclosures_of(BOUND_ALONE),
            *(
                warning
                for warning in envelope.warnings
                if warning.detail.get("rule") == "binding-differs"
                or str(warning.detail.get("construct")).startswith("recursion-limit-binding")
            ),
        ]
        return sorted(
            (record.code.value, f"{prefix}{record.detail.get('level') or ''}".rstrip("/"))
            for record in records
        )

    assert said(mounted, "") == said(alone, "sub/")


def test_the_samples_hold_what_the_parity_test_compares(
    samples: dict[str, Callable[[], object]],  # noqa: F811 - the fixture
) -> None:
    """The test above is not vacuous: some sample binds a limit and, on the lines that have them,
    some holds an error handler and some a folded default."""
    found = {"binding": 0, "handlers": 0, "folded": 0}
    for name in sorted(set(OUTCOMES) - set(EXCLUDED)):
        made: Any = samples[name]()
        child = made.compile() if isinstance(made, StateGraph) else made
        held = extract(child).extracted_from.compiled
        assert held is not None
        found["binding"] += held.recursion_limit_binding is not None
        found["handlers"] += bool(held.error_handlers)
        found["folded"] += bool(held.folded_defaults)

    assert found["binding"] > 0
    assert (found["handlers"] > 0) is substrate.HAS_NODE_ERROR_HANDLER
    assert (found["folded"] > 0) is substrate.HAS_NODE_DEFAULTS


@pytest.mark.skipif(not substrate.HAS_NODE_DEFAULTS, reason=substrate.NODE_DEFAULTS_REASON)
@EVERYWHERE
def test_a_levels_handlers_and_folded_defaults_are_named_by_full_path(place: str) -> None:
    """Every id in the record is a node of that level, under its carrier's path — a name the
    grammar escapes escaped once."""
    graph: Any = StateGraph(Leg)
    graph.set_node_defaults(retry_policy=RetryPolicy(max_attempts=5))
    graph.add_node("search", _body("search"), error_handler=_body("recover"))
    graph.add_node("w/rite", _body("write"), retry_policy=RetryPolicy(max_attempts=2))
    graph.add_edge(START, "search")
    graph.add_edge("search", "w/rite")
    graph.add_edge("w/rite", END)

    envelope = extract(_placed(graph.compile(), place))

    at = _carrier(place)[-1]
    record, level = _records(envelope)[at], _level_at(envelope, place)
    assert level is not None
    ids = {node.id for node in level.nodes}
    assert f"{at}/w%2Frite" in ids
    (handler,) = record.error_handlers.values()
    assert list(record.error_handlers) == [f"{at}/search"]
    assert handler.startswith(f"{at}/__error_handler__") and handler in ids
    folded = [(entry.node, entry.member) for entry in record.folded_defaults]
    assert (f"{at}/search", "retry_policy") in folded
    assert f"{at}/w%2Frite" not in {node for node, _ in folded}
    assert {node for node, _ in folded} <= ids


def _carriers(nodes: tuple[Node, ...]) -> Iterator[str]:
    for node in nodes:
        if node.subgraph is not None:
            yield node.id
            yield from _carriers(node.subgraph.nodes)


@BOTH_PATHS
def test_each_level_carried_has_a_record_and_no_other_mount_has(path: str) -> None:
    """One for every level beneath the top, what the reads found there or not; none for a mount
    left unexpanded, whose binding is in no record either."""
    deep = _around(_bound(7), "leg", Leg).compile()
    opaque, refused = _bound(8), _refusing_label().with_config(recursion_limit=9)
    del vars(opaque)["builder"]
    parent = _mounting(deep=deep, plain=_leg().compile(), opaque=opaque, refused=refused)

    envelope = _extract(parent, path)

    carried = ["deep", "deep/leg", "plain"]
    assert list(_carriers(envelope.ir.nodes)) == carried
    assert list(_records(envelope)) == carried
    # Since EX-22 a compiled graph's level records its cross-check — here, not requested.
    check = None if path == "builder" else CrossCheck(requested=False, performed=False)
    assert _records(envelope)["plain"] == CompiledSurfaces(cross_check=check)
    assert [(record.code, record.node) for record in envelope.disclosures] == [
        (BOUND_ALONE, None),
        (SUBGRAPH, "opaque"),
        (SUBGRAPH, "refused"),
    ]
    assert envelope.disclosures[0].detail["level"] == "deep/leg"


@BOTH_PATHS
def test_a_source_that_mounts_no_graph_says_nothing_of_levels(path: str) -> None:
    """The member is additive: an envelope of no child level is written as it was before it."""
    for parent in (_leg(), _around(_builderless())):
        envelope = _extract(parent, path)
        assert envelope.extracted_from.child_levels is None
        assert "child_levels" not in to_json(envelope)


@BOTH_PATHS
def test_a_childs_record_stands_beside_the_top_levels(path: str) -> None:
    parent = _around(_bound(7))
    workflow: Any = parent if path == "builder" else parent.compile().with_config(recursion_limit=3)

    envelope = extract(workflow)

    own = envelope.extracted_from.compiled
    if path == "builder":
        assert own is None
    else:
        assert own is not None and own.recursion_limit_binding is not None
        assert own.recursion_limit_binding.value == 3
        assert own.subgraphs == ("sub",)
    assert _binding(envelope, "sub") == (7, BindingOutcome.DISCLOSED)


@BOTH_PATHS
def test_an_envelope_with_levels_reloads_equal(path: str) -> None:
    envelope = _extract(_mounting(a=_bound(5), b=_bound(4, declared=4)), path)

    written = to_json(envelope)

    assert ExtractionEnvelope.model_validate_json(written) == envelope
    levels = json.loads(written)["extracted_from"]["child_levels"]
    assert list(levels) == ["a", "b"]
    assert levels["b"]["recursion_limit_binding"] == {"value": 4, "outcome": "corroborates"}


@BOTH_PATHS
def test_what_a_child_binds_moves_no_byte_of_the_document(path: str) -> None:
    """DEC-36 §3.3: the binding never enters the slot. Provenance, outside hash scope."""
    plain, bound = (_extract(_around(child), path) for child in (_leg().compile(), _bound(7)))

    assert canonical_bytes(bound.ir) == canonical_bytes(plain.ir)
    assert bound.graph_version() == plain.graph_version()
    assert bound.extracted_from != plain.extracted_from


def test_a_level_is_keyed_by_a_node_id() -> None:
    for key in ("", "a//b", "__start__"):
        with pytest.raises(ValidationError):
            ExtractedFrom(
                source="t:x", family=ObjectFamily.BUILDER, child_levels={key: CompiledSurfaces()}
            )
