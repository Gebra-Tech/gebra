"""The two declared ``ir_version`` 1.2 slots on both declaration surfaces — card EX-24.

``projection`` (IR-SPEC §3.9; ratified — DEC-39 §3.5) and ``join_key`` (IR-SPEC §3.10; ratified —
DEC-40 §3.2) join ANNOTATION-API-SPEC §1's closed annotatable-slot set, eleven from 1.2. Both are
declared-only, never inferred (§4), resolved through §3's chain, validated with structured
``annotation-invalid`` records, and declared-grade (§5). What this module asserts:

1. **The shape rules, per surface.** Each form §1 refuses raises ``GebraContractError`` at
   decoration time, naming the broken rule in ``detail``; each form §2 rejects leaves the slot
   absent with an ``annotation-invalid`` naming the node, the slot, the value found and the rule.
2. **One declaration, one document.** The decorator and the sidecar spellings of one value give
   byte-identical IR, per slot; the decorator wins a disagreement (DEC-07), and two spellings of
   one value — ``"k"`` and ``["k"]`` — are no disagreement (§3's value identity).
3. **§3's carrier condition.** A ``projection`` survives only on a node whose IR entry carries a
   ``subgraph``: on any other node — at the top, inside a child level, on a mount left
   unexpanded, on the compiled-only and fragment paths — it is rejected, warned
   ``projection-without-subgraph``. ``join_key`` has no carrier condition: any node may carry it.
4. **The stamp.** A document carrying either slot is stamped ``"1.2"``, on every path — the
   fragment path included, whose stamp is read off the built document (IR-SPEC §8; the hand-over
   EX-25's readings draft gave this card).
5. **The NFC role, and the posture for a value with no canonical form.** Members are carried
   in NFC; a value holding a lone surrogate is dropped with ``slot-not-carriable`` (DEC-50 §3.10),
   and so is a value whose normalization would make two keys one — the landed resolver's posture
   for a value the canonical form refuses (EX-11), never a merge.
6. **Never-invokes.** Every author object a declaration holds is read through unbound built-in
   accessors and copied, so no method of a ``dict``, ``list`` or ``str`` subclass runs — at
   decoration or at extraction — each recorder with its armed control in the same test.

Every node body here raises if it is run; nothing is invoked (WA-07).
"""

from __future__ import annotations

import contextlib
import json
import sys
import unicodedata
from pathlib import Path
from typing import Any, Final, TypedDict

import pytest
from langchain_core.runnables import RunnableLambda
from langgraph.graph import END, START, StateGraph
from langgraph.pregel import Pregel

import gebra
from gebra.annotations import GebraContractError, read_contract
from gebra.annotations.contract import NodeContract, SlotShapeRule
from gebra.annotations.errors import ContractErrorReason
from gebra.annotations.runtime import own_namespace
from gebra.annotations.sidecar import SidecarRule, read_sidecar
from gebra.extraction import (
    ExtractionEnvelope,
    ExtractionWarningCode,
    SlotGrade,
    extract,
    slot_grade,
)
from gebra.ir.canonical import canonical_bytes
from gebra.ir.models import Projection
from tests.sample_workflows.sentinel_subgraphs import builderless_leg

if sys.version_info >= (3, 11):
    import tomllib
else:  # pragma: no cover - the 3.10 matrix cells, which read TOML as the sidecar loader does
    import tomli as tomllib

#: ``gebra`` with its types erased, for the refusals that hand the decorator a value of the wrong
#: kind on purpose — and for §6's call on a compiled graph, which ANNOTATION-API-SPEC §1's
#: ``Callable``-bound signature does not admit to a type checker (PD-125).
untyped: Any = gebra

SCHEMA: Final = 'schema = "gebra-sidecar-v1"\n'

#: What every armed body appends to when it runs; no test may leave an entry.
RAN: list[str] = []


class State(TypedDict):
    query: str
    plan: str
    answer: str


class ChildState(TypedDict):
    query: str
    choice: str


def armed(label: str) -> Any:
    """A node body that records and raises if it is ever run."""

    def body(state: Any) -> Any:
        RAN.append(label)
        raise AssertionError(f"{label} ran")

    body.__name__ = label
    body.__qualname__ = label
    return body


@pytest.fixture(autouse=True)
def _nothing_ran() -> Any:
    """No body ran in the test, whatever it asserted."""
    del RAN[:]
    yield
    assert RAN == []


def single(node: Any = None) -> StateGraph[State]:
    """START → ``n`` → END, ``n`` bound to ``node`` (a fresh armed body by default)."""
    builder: StateGraph[State] = StateGraph(State)
    builder.add_node("n", node if node is not None else armed("n"))
    builder.add_edge(START, "n")
    builder.add_edge("n", END)
    return builder


def child_graph(inner: Any = None) -> Any:
    """A compiled child, START → ``c`` → END, ``c`` bound to ``inner``."""
    child: StateGraph[ChildState] = StateGraph(ChildState)
    child.add_node("c", inner if inner is not None else armed("c"))
    child.add_edge(START, "c")
    child.add_edge("c", END)
    return child.compile()


def parent_of(mounted: Any, plain: Any = None) -> StateGraph[State]:
    """START → ``plan`` → ``mount`` → END, ``mount`` bound to ``mounted``."""
    parent: StateGraph[State] = StateGraph(State)
    parent.add_node("plan", plain if plain is not None else armed("plan"))
    parent.add_node("mount", mounted)
    parent.add_edge(START, "plan")
    parent.add_edge("plan", "mount")
    parent.add_edge("mount", END)
    return parent


def sidecar(tmp_path: Path, body: str, name: str = "gebra.toml") -> Path:
    path = tmp_path / name
    path.write_text(SCHEMA + body, encoding="utf-8")
    return path


def node_of(envelope: ExtractionEnvelope, node_id: str) -> Any:
    """The IR node ``node_id`` at any level of the document."""
    pending = list(envelope.ir.nodes)
    while pending:
        node = pending.pop()
        if node.id == node_id:
            return node
        if node.subgraph is not None:
            pending.extend(node.subgraph.nodes)
    raise AssertionError(f"no node {node_id!r}")


def slot_of(envelope: ExtractionEnvelope, node_id: str, slot: str) -> Any:
    annotations = node_of(envelope, node_id).annotations
    return None if annotations is None else getattr(annotations, slot)


def data(value: Any) -> Any:
    """``value`` as plain JSON data — a warning's ``detail`` holds its arrays as tuples."""
    return json.loads(json.dumps(value))


def invalid(envelope: ExtractionEnvelope, rule: str) -> list[Any]:
    """The envelope's ``annotation-invalid`` records whose ``detail.rule`` is ``rule``."""
    return [
        warning
        for warning in envelope.warnings_of(ExtractionWarningCode.ANNOTATION_INVALID)
        if warning.detail.get("rule") == rule
    ]


# ── 1. The shape rules on the decorator surface (§1) ─────────────────────────────────────

#: (case, keyword arguments, slot, the rule's code, what the record locates).
DECORATOR_REFUSALS: Final[list[tuple[str, dict[str, Any], str, str, dict[str, Any]]]] = [
    (
        "projection not a mapping",
        {"projection": ["in", "out"]},
        "projection",
        "projection-not-a-mapping",
        {"found": "builtins:list"},
    ),
    (
        "projection without out",
        {"projection": {"in": {}}},
        "projection",
        "projection-member-missing",
        {"member": "out"},
    ),
    (
        "projection without in",
        {"projection": {"out": {}}},
        "projection",
        "projection-member-missing",
        {"member": "in"},
    ),
    (
        "projection with an extra member",
        {"projection": {"in": {}, "out": {}, "both": {}}},
        "projection",
        "projection-member-unknown",
        {"member": "both"},
    ),
    (
        "projection member named by a non-string",
        {"projection": {1: {}, "in": {}, "out": {}}},
        "projection",
        "projection-member-unknown",
        {"found": "builtins:int"},
    ),
    (
        "projection member not a mapping",
        {"projection": {"in": [], "out": {}}},
        "projection",
        "projection-member-not-a-mapping",
        {"member": "in", "found": "builtins:list"},
    ),
    (
        "projection key not a string",
        {"projection": {"in": {}, "out": {2: "plan"}}},
        "projection",
        "projection-key-not-a-string",
        {"member": "out", "found": "builtins:int"},
    ),
    (
        "projection value not a string",
        {"projection": {"in": {"query": None}, "out": {}}},
        "projection",
        "projection-value-not-a-string",
        {"member": "in", "entry": "query", "found": "builtins:NoneType"},
    ),
    (
        "projection key empty",
        {"projection": {"in": {"": "query"}, "out": {}}},
        "projection",
        "projection-key-empty",
        {"member": "in"},
    ),
    (
        "projection value empty",
        {"projection": {"in": {}, "out": {"plan": ""}}},
        "projection",
        "projection-value-empty",
        {"member": "out", "entry": "plan"},
    ),
    (
        "join_key non-string scalar",
        {"join_key": 7},
        "join_key",
        "join-key-not-a-string-or-list",
        {"found": "builtins:int"},
    ),
    (
        "join_key a set",
        {"join_key": {"query"}},
        "join_key",
        "join-key-not-a-string-or-list",
        {"found": "builtins:set"},
    ),
    (
        "join_key a tuple",
        {"join_key": ("query",)},
        "join_key",
        "join-key-not-a-string-or-list",
        {"found": "builtins:tuple"},
    ),
    ("join_key empty string", {"join_key": ""}, "join_key", "join-key-empty-string", {}),
    ("join_key empty list", {"join_key": []}, "join_key", "join-key-empty-list", {}),
    (
        "join_key non-string member",
        {"join_key": ["query", 3]},
        "join_key",
        "join-key-member-not-a-string",
        {"index": 1, "found": "builtins:int"},
    ),
    (
        "join_key empty member",
        {"join_key": ["", "query"]},
        "join_key",
        "join-key-member-empty",
        {"index": 0},
    ),
    (
        "join_key repeated member",
        {"join_key": ["query", "plan", "query"]},
        "join_key",
        "join-key-member-repeated",
        {"index": 2, "earlier": 0, "entry": "query"},
    ),
]


@pytest.mark.parametrize(
    ("kwargs", "slot", "violation", "located"),
    [case[1:] for case in DECORATOR_REFUSALS],
    ids=[case[0] for case in DECORATOR_REFUSALS],
)
def test_the_decorator_refuses_each_form_section_1_names(
    kwargs: dict[str, Any], slot: str, violation: str, located: dict[str, Any]
) -> None:
    """§1: each refused form "raises at decoration time", here with its rule as a field."""
    target = armed("refused")

    with pytest.raises(GebraContractError) as caught:
        untyped.contract(**kwargs)(target)

    error = caught.value
    assert error.reason is ContractErrorReason.SLOT_VALUE_INVALID
    assert error.slot == slot
    assert dict(error.detail) == {"violation": violation, **located}
    assert SlotShapeRule(violation)
    assert ("DEC-39" if slot == "projection" else "DEC-40") in str(error)
    assert read_contract(target) is None


def test_every_shape_rule_is_exercised_on_the_decorator_surface() -> None:
    """The table above covers the closed rule set — but the one rule only a ``str`` subclass can
    break, which the never-invokes section below reaches."""
    covered = {case[3] for case in DECORATOR_REFUSALS}
    assert covered | {SlotShapeRule.PROJECTION_KEY_REPEATED.value} == {
        rule.value for rule in SlotShapeRule
    }


@pytest.mark.parametrize(
    ("authored", "carried"),
    [
        ("booking_ref", "booking_ref"),
        (["booking_ref"], "booking_ref"),
        (["city_code", "destination_city"], ("city_code", "destination_city")),
    ],
)
def test_join_key_is_carried_as_a_string_iff_one_key(authored: Any, carried: Any) -> None:
    """IR-SPEC §6.3: "a scalar string iff the declared key set is a singleton", and
    ``gebra.extract()`` "emits these collapsed forms directly" — so one key is carried as the
    string however it was written, and a list as written (canonicalization sorts it)."""
    target = untyped.contract(join_key=authored)(armed("keyed"))

    contract = read_contract(target)
    assert contract is not None
    assert contract.join_key == carried


def test_a_projection_is_carried_as_the_ir_shape_with_both_maps() -> None:
    """§1's shape: both members required, either may be ``{}``."""
    target = gebra.contract(projection={"in": {}, "out": {"choice": "plan"}})(armed("carrier"))

    contract = read_contract(target)
    assert contract is not None
    assert contract.projection == Projection.model_validate({"in": {}, "out": {"choice": "plan"}})


@pytest.mark.parametrize("slot", ["projection", "join_key"])
def test_neither_slot_has_a_shorthand(slot: str) -> None:
    """DEC-40 §3.2: "no shorthand — ``projection``'s precedent"."""
    assert not hasattr(gebra, slot)


def test_a_contract_built_directly_holds_no_form_neither_surface_attaches() -> None:
    """The carrier refuses what both surfaces refuse, so §3's pass never meets a malformed one."""
    with pytest.raises(ValueError, match="join_key"):
        NodeContract(join_key=("a", "a"))
    with pytest.raises(ValueError, match="join_key"):
        NodeContract(join_key="")
    with pytest.raises(ValueError, match="projection"):
        NodeContract(projection=Projection.model_validate({"in": {"": "a"}, "out": {}}))


# ── 2. The shape rules on the sidecar surface (§2) ───────────────────────────────────────

#: (case, the TOML value, slot, the rule's code, what the record locates, the value found).
SIDECAR_REFUSALS: Final[list[tuple[str, str, str, str, dict[str, Any], Any]]] = [
    (
        "projection not a table",
        'projection = "query"',
        "projection",
        "projection-not-a-mapping",
        {"found": "builtins:str"},
        "query",
    ),
    (
        "projection without out",
        'projection = { in = { query = "query" } }',
        "projection",
        "projection-member-missing",
        {"member": "out"},
        {"in": {"query": "query"}},
    ),
    (
        "projection with an extra member",
        "projection = { in = {}, out = {}, back = {} }",
        "projection",
        "projection-member-unknown",
        {"member": "back"},
        {"in": {}, "out": {}, "back": {}},
    ),
    (
        "projection member an array",
        'projection = { in = ["query"], out = {} }',
        "projection",
        "projection-member-not-a-mapping",
        {"member": "in", "found": "builtins:list"},
        {"in": ["query"], "out": {}},
    ),
    (
        "projection value not a string",
        "projection = { in = { query = 1 }, out = {} }",
        "projection",
        "projection-value-not-a-string",
        {"member": "in", "entry": "query", "found": "builtins:int"},
        {"in": {"query": 1}, "out": {}},
    ),
    (
        "projection key empty",
        'projection = { in = { "" = "query" }, out = {} }',
        "projection",
        "projection-key-empty",
        {"member": "in"},
        {"in": {"": "query"}, "out": {}},
    ),
    (
        "projection value empty",
        'projection = { in = {}, out = { plan = "" } }',
        "projection",
        "projection-value-empty",
        {"member": "out", "entry": "plan"},
        {"in": {}, "out": {"plan": ""}},
    ),
    (
        "join_key a number",
        "join_key = 7",
        "join_key",
        "join-key-not-a-string-or-list",
        {"found": "builtins:int"},
        7,
    ),
    (
        "join_key a table",
        'join_key = { key = "query" }',
        "join_key",
        "join-key-not-a-string-or-list",
        {"found": "builtins:dict"},
        {"key": "query"},
    ),
    ("join_key empty string", 'join_key = ""', "join_key", "join-key-empty-string", {}, ""),
    ("join_key empty array", "join_key = []", "join_key", "join-key-empty-list", {}, []),
    (
        "join_key non-string member",
        'join_key = ["query", true]',
        "join_key",
        "join-key-member-not-a-string",
        {"index": 1, "found": "builtins:bool"},
        ["query", True],
    ),
    (
        "join_key empty member",
        'join_key = ["query", ""]',
        "join_key",
        "join-key-member-empty",
        {"index": 1},
        ["query", ""],
    ),
    (
        "join_key repeated member",
        'join_key = ["query", "query"]',
        "join_key",
        "join-key-member-repeated",
        {"index": 1, "earlier": 0, "entry": "query"},
        ["query", "query"],
    ),
]


@pytest.mark.parametrize(
    ("line", "slot", "violation", "located", "found"),
    [case[1:] for case in SIDECAR_REFUSALS],
    ids=[case[0] for case in SIDECAR_REFUSALS],
)
def test_the_sidecar_rejects_each_form_section_2_names(
    tmp_path: Path,
    line: str,
    slot: str,
    violation: str,
    located: dict[str, Any],
    found: Any,
) -> None:
    """§2: the slot is rejected and stays absent, with an ``annotation-invalid`` "naming node
    id, slot …, the offending member, key or value [the value found] and the violated rule" —
    on the loader's record and on the envelope's."""
    path = sidecar(tmp_path, f"[nodes.n]\n{line}\n")

    reading = read_sidecar(path)
    (issue,) = reading.issues
    assert (issue.rule, issue.node, issue.slots) == (SidecarRule.SLOT_VALUE_INVALID, "n", (slot,))
    assert issue.detail["violation"] == violation
    assert data(issue.detail["value"]) == found

    envelope = extract(single(), sidecar=path)

    (record,) = [
        warning
        for warning in envelope.warnings_of(ExtractionWarningCode.ANNOTATION_INVALID)
        if warning.detail.get("surface") == "sidecar"
    ]
    assert record.node == "n"
    assert record.slots == (slot,)
    assert record.detail["rule"] == "slot-value-invalid"
    assert record.detail["violation"] == violation
    assert data(record.detail["value"]) == found
    assert {key: data(record.detail[key]) for key in located} == located
    assert slot_of(envelope, "n", slot) is None
    assert envelope.ir.ir_version == "1.0"


def test_the_sidecar_names_eleven_slots_when_it_refuses_a_key(tmp_path: Path) -> None:
    """§2 bullet 2's message, which said "nine" before the two 1.2 slots joined (DEC-40 §4)."""
    reading = read_sidecar(sidecar(tmp_path, '[nodes.n]\ncodomain = ["a"]\n'))

    (issue,) = reading.issues
    assert issue.rule is SidecarRule.SLOT_KEY_UNKNOWN
    assert "the eleven annotatable slots" in issue.message
    assert "projection" in issue.detail["slot_keywords"]
    assert "join_key" in issue.detail["slot_keywords"]


# ── 3. One declaration, one document; the precedence chain (§3) ──────────────────────────


def _decorated(**declared: Any) -> Any:
    return untyped.contract(**declared)(armed("n"))


@pytest.mark.parametrize(
    ("decorator", "toml"),
    [
        ({"join_key": "booking_ref"}, 'join_key = "booking_ref"'),
        ({"join_key": ["booking_ref"]}, 'join_key = "booking_ref"'),
        ({"join_key": "booking_ref"}, 'join_key = ["booking_ref"]'),
        (
            {"join_key": ["city_code", "destination_city"]},
            'join_key = ["destination_city", "city_code"]',
        ),
    ],
)
def test_decorator_and_sidecar_give_byte_identical_ir_for_join_key(
    tmp_path: Path, decorator: dict[str, Any], toml: str
) -> None:
    """ANNOTATION §1/§2: one declaration, either surface, one document — the acceptance's
    parity test for ``join_key``, the scalar and the list form."""
    by_decorator = extract(single(_decorated(**decorator)))
    by_sidecar = extract(single(), sidecar=sidecar(tmp_path, f"[nodes.n]\n{toml}\n"))

    assert canonical_bytes(by_decorator.ir) == canonical_bytes(by_sidecar.ir)
    assert by_decorator.ir.ir_version == "1.2"
    assert slot_of(by_decorator, "n", "join_key") is not None


def test_decorator_and_sidecar_give_byte_identical_ir_for_projection(tmp_path: Path) -> None:
    """§6's code route — ``gebra.contract(projection=…)`` called on the mounted compiled graph —
    and the sidecar's ``[nodes.<carrier id>]`` entry "produce identical IR for one
    declaration"."""
    declared = {"in": {"query": "query"}, "out": {"choice": "answer"}}
    mounted = child_graph()
    untyped.contract(projection=declared)(mounted)
    by_call = extract(parent_of(mounted))
    by_sidecar = extract(
        parent_of(child_graph()),
        sidecar=sidecar(
            tmp_path,
            '[nodes.mount]\nprojection = { in = { query = "query" }, out = { choice = "answer" } }\n',
        ),
    )

    assert canonical_bytes(by_call.ir) == canonical_bytes(by_sidecar.ir)
    assert slot_of(by_call, "mount", "projection") == Projection.model_validate(declared)
    assert invalid(by_call, "projection-without-subgraph") == []


@pytest.mark.parametrize(
    ("decorator", "toml", "kept", "discarded"),
    [
        ({"join_key": "booking_ref"}, 'join_key = "city_code"', "booking_ref", "city_code"),
        (
            {"join_key": ["a", "b"]},
            'join_key = ["a", "c"]',
            ["a", "b"],
            ["a", "c"],
        ),
    ],
)
def test_the_decorator_wins_a_join_key_the_sidecar_declares_differently(
    tmp_path: Path, decorator: dict[str, Any], toml: str, kept: Any, discarded: Any
) -> None:
    """DEC-07: "the decorator wins; the sidecar fills gaps only" — warned ``annotation-conflict``
    naming the node, the slot, both surfaces and both values."""
    envelope = extract(
        single(_decorated(**decorator)), sidecar=sidecar(tmp_path, f"[nodes.n]\n{toml}\n")
    )

    (conflict,) = envelope.warnings_of(ExtractionWarningCode.ANNOTATION_CONFLICT)
    assert conflict.node == "n"
    assert conflict.slots == ("join_key",)
    assert conflict.detail["surfaces"] == {"kept": "decorator", "discarded": "sidecar"}
    assert data(conflict.detail["values"]) == {"kept": kept, "discarded": discarded}
    assert slot_of(envelope, "n", "join_key") == (kept if isinstance(kept, str) else tuple(kept))


def test_the_decorator_wins_a_projection_the_sidecar_declares_differently(tmp_path: Path) -> None:
    """The same rule for ``projection``, on a carrier — the §6 call against the sidecar."""
    mounted = child_graph()
    untyped.contract(projection={"in": {"query": "query"}, "out": {}})(mounted)
    envelope = extract(
        parent_of(mounted),
        sidecar=sidecar(tmp_path, "[nodes.mount]\nprojection = { in = {}, out = {} }\n"),
    )

    (conflict,) = envelope.warnings_of(ExtractionWarningCode.ANNOTATION_CONFLICT)
    assert (conflict.node, conflict.slots) == ("mount", ("projection",))
    assert data(conflict.detail["values"]) == {
        "kept": {"in": {"query": "query"}, "out": {}},
        "discarded": {"in": {}, "out": {}},
    }
    assert slot_of(envelope, "mount", "projection") == Projection.model_validate(
        {"in": {"query": "query"}, "out": {}}
    )


@pytest.mark.parametrize(
    ("decorator", "toml"),
    [
        ({"join_key": "k"}, 'join_key = ["k"]'),
        ({"join_key": ["b", "a"]}, 'join_key = ["a", "b"]'),
        ({"join_key": "café"}, 'join_key = "cafe\\u0301"'),
    ],
)
def test_two_spellings_of_one_join_key_are_no_conflict(
    tmp_path: Path, decorator: dict[str, Any], toml: str
) -> None:
    """§3's value identity is byte-equality of the canonical forms — "``join_key``, whose
    one-key list and scalar spellings are one value" (DEC-40); a key set's order and a key's
    normal form are not the declaration either."""
    envelope = extract(
        single(_decorated(**decorator)), sidecar=sidecar(tmp_path, f"[nodes.n]\n{toml}\n")
    )

    assert envelope.warnings_of(ExtractionWarningCode.ANNOTATION_CONFLICT) == ()


def test_the_sidecar_fills_a_join_key_the_decorator_left_open(tmp_path: Path) -> None:
    """§3: the sidecar "fills slots the higher tiers left unset"."""
    envelope = extract(
        single(_decorated(reads=["query"])),
        sidecar=sidecar(tmp_path, '[nodes.n]\njoin_key = "query"\n'),
    )

    assert slot_of(envelope, "n", "join_key") == "query"
    assert slot_of(envelope, "n", "input") == ("query",)


@pytest.mark.parametrize("slot", ["join_key", "projection"])
def test_both_slots_are_declared_grade(tmp_path: Path, slot: str) -> None:
    """§5: "``projection`` and ``join_key`` likewise have no heuristic grade" — no
    ``contract-inferred``/``contract-defaulted`` record names them, even beside inferred and
    defaulted slots on the same node."""
    mounted = child_graph()
    body = sidecar(
        tmp_path,
        '[nodes.mount]\njoin_key = "query"\nprojection = { in = {}, out = {} }\n',
    )
    envelope = extract(parent_of(mounted), sidecar=body)

    assert slot_of(envelope, "mount", slot) is not None
    grade = slot_grade(
        envelope.warnings, "mount", "join_key" if slot == "join_key" else "projection"
    )
    assert grade is SlotGrade.DECLARED
    assert slot_grade(envelope.warnings, "mount", "effect") is SlotGrade.DEFAULTED


# ── 4. §3's carrier condition, on every path ─────────────────────────────────────────────


def _rejected_projection(envelope: ExtractionEnvelope, node_id: str, surface: str) -> None:
    """``node_id`` carries no ``projection``, and one record says why, naming the node, the
    slot, its surface, its value and the rule (§3's repair record)."""
    (record,) = [
        warning
        for warning in invalid(envelope, "projection-without-subgraph")
        if warning.node == node_id
    ]
    assert record.slots == ("projection",)
    assert data(record.detail["slots"]) == ["projection"]
    assert data(record.detail["surfaces"]) == {"projection": surface}
    assert data(record.detail["values"]) == {"projection": {"in": {}, "out": {"query": "plan"}}}
    assert slot_of(envelope, node_id, "projection") is None


PROJECTION: Final = {"in": {}, "out": {"query": "plan"}}
PROJECTION_TOML: Final = 'projection = { in = {}, out = { query = "plan" } }'


def test_a_projection_on_a_node_with_no_subgraph_is_rejected_by_decorator(tmp_path: Path) -> None:
    """§3: "a resolved ``projection`` on a node whose IR entry carries no ``subgraph``
    subdocument names a boundary that does not exist and is rejected, the slot staying absent"
    (DEC-39 §3.5) — a function node, declared through the decorator."""
    envelope = extract(single(_decorated(projection=PROJECTION)))

    _rejected_projection(envelope, "n", "decorator")
    assert envelope.ir.ir_version == "1.0"


def test_a_projection_on_a_node_with_no_subgraph_is_rejected_by_sidecar(tmp_path: Path) -> None:
    """The same node, the same rule, declared through the sidecar."""
    envelope = extract(single(), sidecar=sidecar(tmp_path, f"[nodes.n]\n{PROJECTION_TOML}\n"))

    _rejected_projection(envelope, "n", "sidecar")
    assert envelope.ir.ir_version == "1.0"


def test_a_projection_inside_a_child_level_is_rejected_at_its_full_path(tmp_path: Path) -> None:
    """A child level's node is a node like any other: its ``projection`` is rejected unless its
    own entry carries a ``subgraph``, and the record names it by its full path."""
    mounted = child_graph(_decorated(projection=PROJECTION))
    envelope = extract(parent_of(mounted))

    _rejected_projection(envelope, "mount/c", "decorator")
    assert node_of(envelope, "mount").subgraph is not None


def test_a_projection_on_a_carrier_inside_a_child_level_is_kept(tmp_path: Path) -> None:
    """A grandchild mount is a carrier of the child's level: its ``projection`` stays."""
    grandchild = child_graph()
    untyped.contract(projection=PROJECTION)(grandchild)
    middle: StateGraph[ChildState] = StateGraph(ChildState)
    middle.add_node("deeper", grandchild)
    middle.add_edge(START, "deeper")
    middle.add_edge("deeper", END)
    envelope = extract(parent_of(middle.compile()))

    assert slot_of(envelope, "mount/deeper", "projection") == Projection.model_validate(PROJECTION)
    assert invalid(envelope, "projection-without-subgraph") == []


def test_a_projection_on_a_mount_left_unexpanded_is_rejected(tmp_path: Path) -> None:
    """A mount extraction leaves unexpanded carries no ``subgraph`` — here a builderless
    ``Pregel``, disclosed ``no-builder`` (DEC-39 §3.4) — so its ``projection`` names no boundary
    the document carries."""
    envelope = extract(
        parent_of(builderless_leg()),
        sidecar=sidecar(tmp_path, f"[nodes.mount]\n{PROJECTION_TOML}\n"),
    )

    assert node_of(envelope, "mount").subgraph is None
    _rejected_projection(envelope, "mount", "sidecar")


def test_a_projection_on_the_compiled_only_path_is_rejected(tmp_path: Path) -> None:
    """The compiled-only path expands no mount (DEC-39 §3.4), so no node of it carries a
    ``subgraph`` and every ``projection`` is rejected there."""
    leg: Pregel[Any, Any, Any, Any] = builderless_leg()
    envelope = extract(leg, sidecar=sidecar(tmp_path, f"[nodes.step]\n{PROJECTION_TOML}\n"))

    assert envelope.extracted_from.compiled is not None
    _rejected_projection(envelope, "step", "sidecar")


def test_a_projection_on_a_fragment_child_is_rejected(tmp_path: Path) -> None:
    """No fragment child carries a ``subgraph`` (INTROSPECTION-SPEC §5), so a ``projection``
    is rejected on the family-3 path too, and the document keeps its 1.0 stamp."""
    fragment = RunnableLambda(_decorated(projection=PROJECTION)) | RunnableLambda(armed("next"))
    envelope = extract(fragment)

    (record,) = invalid(envelope, "projection-without-subgraph")
    assert record.slots == ("projection",)
    assert record.detail["surfaces"] == {"projection": "decorator"}
    assert all(
        node.annotations is None or node.annotations.projection is None
        for node in envelope.ir.nodes
    )
    assert envelope.ir.ir_version == "1.0"


def test_builder_and_compiled_documents_agree_on_both_slots(tmp_path: Path) -> None:
    """ANNOTATION §6's builder/compiled parity — "identical resolved contracts" — for the two 1.2
    slots and the rejection: every node, child levels included, and the stamp. (The compiled
    document adds its top level's ``runtime``, a compiled-level fact the builder path never
    carries, so the two documents are compared node by node.)"""
    mounted = child_graph(_decorated(join_key=["choice", "query"], projection=PROJECTION))
    untyped.contract(projection={"in": {"query": "query"}, "out": {}})(mounted)
    builder = parent_of(mounted, _decorated(join_key="query"))
    path = sidecar(tmp_path, "[nodes.plan]\nprojection = { in = {}, out = {} }\n")

    from_builder = extract(builder, sidecar=path)
    from_compiled = extract(builder.compile(), sidecar=path)

    assert from_builder.ir.nodes == from_compiled.ir.nodes
    assert from_builder.ir.ir_version == from_compiled.ir.ir_version == "1.2"
    assert [w.node for w in invalid(from_builder, "projection-without-subgraph")] == [
        w.node for w in invalid(from_compiled, "projection-without-subgraph")
    ]
    assert slot_of(from_builder, "mount/c", "join_key") == ("choice", "query")


# ── 5. join_key on any node, and the stamp ───────────────────────────────────────────────


def test_join_key_needs_no_carrier_and_floors_the_builder_document_at_1_2() -> None:
    """DEC-40 §3.2: "any node MAY carry it", and "``"1.2"`` when present" — a function node at
    the top level, with no other 1.2 construct in the document."""
    with_key = extract(single(_decorated(join_key="query")))
    without = extract(single())

    assert slot_of(with_key, "n", "join_key") == "query"
    assert with_key.ir.ir_version == "1.2"
    assert without.ir.ir_version == "1.0"
    assert with_key.graph_version().startswith("sha256:")


def test_join_key_inside_a_child_level_is_carried(tmp_path: Path) -> None:
    """A child level's node keyed in the sidecar by its full path (INTROSPECTION-SPEC §4.1)."""
    envelope = extract(
        parent_of(child_graph()),
        sidecar=sidecar(tmp_path, '[nodes."mount/c"]\njoin_key = ["choice", "query"]\n'),
    )

    assert slot_of(envelope, "mount/c", "join_key") == ("choice", "query")


def test_join_key_on_the_compiled_only_path_floors_its_document(tmp_path: Path) -> None:
    """The compiled-only path's contracts come from the sidecar (§4.3 rule 4), and a ``join_key``
    there floors the document at ``"1.2"`` as anywhere."""
    leg: Pregel[Any, Any, Any, Any] = builderless_leg()
    envelope = extract(leg, sidecar=sidecar(tmp_path, '[nodes.step]\njoin_key = "question"\n'))

    assert slot_of(envelope, "step", "join_key") == "question"
    assert envelope.ir.ir_version == "1.2"


@pytest.mark.parametrize("surface", ["decorator", "sidecar"])
def test_a_fragment_child_declaring_join_key_is_stamped_1_2(tmp_path: Path, surface: str) -> None:
    """The hand-over EX-25's readings draft gave this card (PD-123 §7): a fragment's stamp
    follows IR-SPEC §8 over the built document, so a decorated fragment child carrying a
    declared 1.2 slot is not stamped below its floor. Measured before the change: with both
    surfaces landed and the fragment stamped from its edges alone, ``gebra.extract()`` ended
    with the document model's ``ValidationError`` for exactly this child."""
    first = _decorated(join_key="query") if surface == "decorator" else armed("first")
    fragment = RunnableLambda(first) | RunnableLambda(armed("second"))
    path = sidecar(tmp_path, '[nodes."%seq[0]"]\njoin_key = "query"\n')

    envelope = extract(fragment, sidecar=path if surface == "sidecar" else None)

    assert slot_of(envelope, "%seq[0]", "join_key") == "query"
    assert envelope.ir.ir_version == "1.2"
    assert envelope.graph_version().startswith("sha256:")


def test_the_stamp_is_the_documents_own_minimum_with_the_slots_taken_away(tmp_path: Path) -> None:
    """IR-SPEC §8's minimal stamp: the same fragment without the declaration stays ``"1.0"``."""
    fragment = RunnableLambda(armed("first")) | RunnableLambda(armed("second"))

    assert extract(fragment).ir.ir_version == "1.0"


# ── 6. The NFC role, and DEC-50 §3.10's posture for a value with no canonical form ───────

NFD: Final = "café"
NFC: Final = unicodedata.normalize("NFC", NFD)


def test_join_key_and_projection_are_carried_in_nfc() -> None:
    """IR-SPEC §6.3 puts both slots' strings in the NFC identifier role, and the resolution
    normalizes them as it does ``input``'s (PD-069: the members "join … the library's
    identifier slots")."""
    mounted = child_graph()
    untyped.contract(projection={"in": {NFD: NFD}, "out": {}})(mounted)
    envelope = extract(parent_of(mounted, _decorated(join_key=[NFD, "plan"])))

    assert slot_of(envelope, "plan", "join_key") == (NFC, "plan")
    assert slot_of(envelope, "mount", "projection") == Projection.model_validate(
        {"in": {NFC: NFC}, "out": {}}
    )
    assert invalid(envelope, "slot-not-carriable") == []


@pytest.mark.parametrize(
    ("declared", "slot"),
    [
        ({"join_key": [NFC, NFD]}, "join_key"),
        ({"projection": {"in": {NFC: "a", NFD: "b"}, "out": {}}}, "projection"),
    ],
)
def test_two_spellings_one_nfc_key_are_never_merged(declared: dict[str, Any], slot: str) -> None:
    """Two keys that are one key in NFC: normalizing would merge two declared keys, which no
    rule licenses, so the value is left as written, has no canonical form, and is dropped with
    ``slot-not-carriable`` — the landed resolver's posture for a value the canonical form refuses
    (EX-11), which DEC-50 §3.10 confirms for a lone surrogate (PD-124) — its record naming the
    repetition as the shape rule's own code."""
    if slot == "projection":
        mounted = child_graph()
        untyped.contract(**declared)(mounted)
        envelope, node = extract(parent_of(mounted)), "mount"
    else:
        envelope, node = extract(single(_decorated(**declared))), "n"

    (record,) = invalid(envelope, "slot-not-carriable")
    assert (record.node, record.slots) == (node, (slot,))
    assert slot_of(envelope, node, slot) is None
    assert envelope.graph_version().startswith("sha256:")
    if slot == "join_key":
        assert {key: record.detail[key] for key in ("violation", "index", "earlier", "entry")} == {
            "violation": "join-key-member-repeated",
            "index": 1,
            "earlier": 0,
            "entry": NFC,
        }
    else:
        assert {key: record.detail[key] for key in ("violation", "member", "entry")} == {
            "violation": "projection-key-repeated",
            "member": "in",
            "entry": NFC,
        }


@pytest.mark.parametrize(
    ("declared", "slot"),
    [
        ({"join_key": "k\ud800"}, "join_key"),
        ({"join_key": ["plan", "k\ud800"]}, "join_key"),
        ({"projection": {"in": {"k\ud800": "query"}, "out": {}}}, "projection"),
        ({"projection": {"in": {}, "out": {"query": "k\ud800"}}}, "projection"),
    ],
)
def test_a_declared_value_with_no_canonical_form_is_dropped_by_decorator(
    declared: dict[str, Any], slot: str
) -> None:
    """DEC-50 §3.10, its fourth bullet, the statement of record for this posture: "a declared
    annotation slot whose value has no canonical form is dropped with ``annotation-invalid``
    (``slot-not-carriable``) … so that EX-24's ``join_key`` and ``projection`` take it as they
    join the set" — one test per slot through the decorator, the document hashing."""
    if slot == "projection":
        mounted = child_graph()
        untyped.contract(**declared)(mounted)
        envelope, node = extract(parent_of(mounted)), "mount"
    else:
        envelope, node = extract(single(_decorated(**declared))), "n"

    (record,) = invalid(envelope, "slot-not-carriable")
    assert (record.node, record.slots) == (node, (slot,))
    assert record.detail["surfaces"] == {"discarded": "decorator"}
    assert slot_of(envelope, node, slot) is None
    assert envelope.graph_version().startswith("sha256:")


def test_toml_cannot_spell_a_lone_surrogate() -> None:
    """The card's sidecar question, measured: ``tomllib`` refuses a ``\\ud800`` escape, and a
    file's bytes are UTF-8, which holds no surrogate — so no sidecar value reaches the
    resolution holding one."""
    with pytest.raises(tomllib.TOMLDecodeError):
        tomllib.loads('join_key = "k\\ud800"')
    with pytest.raises(UnicodeDecodeError):
        (b"k" + b"\xed\xa0\x80").decode("utf-8")


@pytest.mark.parametrize(
    ("toml", "slot", "node"),
    [
        (f'[nodes.n]\njoin_key = ["{NFC}", "cafe\\u0301"]\n', "join_key", "n"),
        (
            (
                f'[nodes.mount]\nprojection = {{ in = {{ "{NFC}" = "a", "cafe\\u0301" = "b" }}, '
                "out = {} }\n"
            ),
            "projection",
            "mount",
        ),
    ],
)
def test_a_sidecar_value_with_no_canonical_form_is_dropped(
    tmp_path: Path, toml: str, slot: str, node: str
) -> None:
    """The one sidecar value with no canonical form that TOML can spell: two spellings of one
    key in NFC. The posture holds there too — dropped, ``slot-not-carriable``, the document
    hashing."""
    workflow = single() if node == "n" else parent_of(child_graph())
    envelope = extract(workflow, sidecar=sidecar(tmp_path, toml))

    (record,) = invalid(envelope, "slot-not-carriable")
    assert (record.node, record.slots) == (node, (slot,))
    assert record.detail["surfaces"] == {"discarded": "sidecar"}
    assert slot_of(envelope, node, slot) is None
    assert envelope.graph_version().startswith("sha256:")


# ── 7. Never-invokes: the declaration's own objects are read through unbound accessors ───

#: What a recording object appends to when one of its own hooks, or its metaclass's, runs.
RECORDED: list[str] = []


def _record(label: str) -> None:
    list.append(RECORDED, label)


class RecordingMeta(type):
    """A metaclass whose own hooks record — what a check made through a recorder's class runs."""

    def __getattribute__(cls, name: str) -> Any:
        _record(f"meta.__getattribute__:{name}")
        return type.__getattribute__(cls, name)

    def __instancecheck__(cls, instance: object) -> bool:
        _record("meta.__instancecheck__")
        return type.__instancecheck__(cls, instance)

    def __subclasscheck__(cls, subclass: type) -> bool:
        _record("meta.__subclasscheck__")
        return type.__subclasscheck__(cls, subclass)

    def __eq__(cls, other: object) -> bool:
        _record("meta.__eq__")
        return type.__eq__(cls, other)

    def __ne__(cls, other: object) -> bool:
        _record("meta.__ne__")
        return type.__ne__(cls, other)

    def __hash__(cls) -> int:
        _record("meta.__hash__")
        return type.__hash__(cls)

    def __repr__(cls) -> str:
        _record("meta.__repr__")
        return type.__repr__(cls)


class RecordingStr(str, metaclass=RecordingMeta):
    """A ``str`` subclass recording every hook of its own a reader could run."""

    @property  # type: ignore[misc]
    def __class__(self) -> type:
        _record("str.__class__")
        return type(self)

    def __getattribute__(self, name: str) -> Any:
        _record(f"str.__getattribute__:{name}")
        return str.__getattribute__(self, name)

    def __hash__(self) -> int:
        _record("str.__hash__")
        return str.__hash__(self)

    def __eq__(self, other: object) -> bool:
        _record("str.__eq__")
        return str.__eq__(self, other)

    def __ne__(self, other: object) -> bool:
        _record("str.__ne__")
        return str.__ne__(self, other)

    def __lt__(self, other: str) -> bool:
        _record("str.__lt__")
        return str.__lt__(self, other)

    def __le__(self, other: str) -> bool:
        _record("str.__le__")
        return str.__le__(self, other)

    def __gt__(self, other: str) -> bool:
        _record("str.__gt__")
        return str.__gt__(self, other)

    def __ge__(self, other: str) -> bool:
        _record("str.__ge__")
        return str.__ge__(self, other)

    def __bool__(self) -> bool:
        _record("str.__bool__")
        return str.__len__(self) > 0

    def __str__(self) -> str:
        _record("str.__str__")
        return str.__str__(self)

    def __repr__(self) -> str:
        _record("str.__repr__")
        return str.__repr__(self)

    def __format__(self, spec: str) -> str:
        _record("str.__format__")
        return str.__format__(self, spec)

    def __len__(self) -> int:
        _record("str.__len__")
        return str.__len__(self)

    def encode(self, encoding: str = "utf-8", errors: str = "strict") -> bytes:
        _record("str.encode")
        return str.encode(self, encoding, errors)


class RecordingDict(dict[Any, Any], metaclass=RecordingMeta):
    """A ``dict`` subclass recording every accessor of its own a reader could run."""

    @property  # type: ignore[misc]
    def __class__(self) -> type:
        _record("dict.__class__")
        return type(self)

    def __getattribute__(self, name: str) -> Any:
        _record(f"dict.__getattribute__:{name}")
        return dict.__getattribute__(self, name)

    def items(self) -> Any:
        _record("dict.items")
        return dict.items(self)

    def keys(self) -> Any:
        _record("dict.keys")
        return dict.keys(self)

    def values(self) -> Any:
        _record("dict.values")
        return dict.values(self)

    def get(self, key: Any, default: Any = None) -> Any:
        _record("dict.get")
        return dict.get(self, key, default)

    def __getitem__(self, key: Any) -> Any:
        _record("dict.__getitem__")
        return dict.__getitem__(self, key)

    def __missing__(self, key: Any) -> Any:
        _record("dict.__missing__")
        raise KeyError(key)

    def __iter__(self) -> Any:
        _record("dict.__iter__")
        return dict.__iter__(self)

    def __len__(self) -> int:
        _record("dict.__len__")
        return dict.__len__(self)

    def __contains__(self, key: object) -> bool:
        _record("dict.__contains__")
        return dict.__contains__(self, key)

    def __bool__(self) -> bool:
        _record("dict.__bool__")
        return dict.__len__(self) > 0

    def __eq__(self, other: object) -> bool:
        _record("dict.__eq__")
        return dict.__eq__(self, other)

    def __ne__(self, other: object) -> bool:
        _record("dict.__ne__")
        return dict.__ne__(self, other)


class RecordingList(list[Any], metaclass=RecordingMeta):
    """A ``list`` subclass recording every accessor of its own a reader could run."""

    @property  # type: ignore[misc]
    def __class__(self) -> type:
        _record("list.__class__")
        return type(self)

    def __getattribute__(self, name: str) -> Any:
        _record(f"list.__getattribute__:{name}")
        return list.__getattribute__(self, name)

    def __iter__(self) -> Any:
        _record("list.__iter__")
        return list.__iter__(self)

    def __len__(self) -> int:
        _record("list.__len__")
        return list.__len__(self)

    def __getitem__(self, index: Any) -> Any:
        _record("list.__getitem__")
        return list.__getitem__(self, index)

    def __contains__(self, value: object) -> bool:
        _record("list.__contains__")
        return list.__contains__(self, value)

    def __bool__(self) -> bool:
        _record("list.__bool__")
        return list.__len__(self) > 0

    def __eq__(self, other: object) -> bool:
        _record("list.__eq__")
        return list.__eq__(self, other)

    def __ne__(self, other: object) -> bool:
        _record("list.__ne__")
        return list.__ne__(self, other)


class RecordingTuple(tuple[Any, ...], metaclass=RecordingMeta):
    """A ``tuple`` subclass recording every accessor of its own a reader could run."""

    @property  # type: ignore[misc]
    def __class__(self) -> type:
        _record("tuple.__class__")
        return type(self)

    def __getattribute__(self, name: str) -> Any:
        _record(f"tuple.__getattribute__:{name}")
        return tuple.__getattribute__(self, name)

    def __iter__(self) -> Any:
        _record("tuple.__iter__")
        return tuple.__iter__(self)

    def __len__(self) -> int:
        _record("tuple.__len__")
        return tuple.__len__(self)

    def __getitem__(self, index: Any) -> Any:
        _record("tuple.__getitem__")
        return tuple.__getitem__(self, index)

    def __contains__(self, value: object) -> bool:
        _record("tuple.__contains__")
        return tuple.__contains__(self, value)

    def __bool__(self) -> bool:
        _record("tuple.__bool__")
        return tuple.__len__(self) > 0

    def __hash__(self) -> int:
        _record("tuple.__hash__")
        return tuple.__hash__(self)

    def __eq__(self, other: object) -> bool:
        _record("tuple.__eq__")
        return tuple.__eq__(self, other)

    def __ne__(self, other: object) -> bool:
        _record("tuple.__ne__")
        return tuple.__ne__(self, other)


class TwinStr(str):
    """A ``str`` subclass whose instances are each their own dict key, whatever their text —
    so two of one spelling can sit in one map, or in one list as distinct members."""

    def __hash__(self) -> int:
        return object.__hash__(self)

    def __eq__(self, other: object) -> bool:
        return self is other


def _recording_map(*pairs: tuple[str, str]) -> RecordingDict:
    """A recording map of recording keys and values, built without running a hook of its own."""
    built = RecordingDict()
    for key, value in pairs:
        dict.__setitem__(built, RecordingStr(key), RecordingStr(value))
    return built


def _recording_declaration(container: type) -> dict[str, Any]:
    """Both 1.2 slots, every container, key and member a recorder (built without recording)."""
    projection = RecordingDict()
    dict.__setitem__(projection, RecordingStr("in"), _recording_map(("query", "plan")))
    dict.__setitem__(projection, RecordingStr("out"), RecordingDict())
    members = (RecordingStr("plan"), RecordingStr("query"))
    if container is RecordingTuple:
        join_key: Any = RecordingTuple(members)
    else:
        join_key = RecordingList()
        list.extend(join_key, members)
    return {"projection": projection, "join_key": join_key}


#: Every label the recorders and the metaclass can write, each fired by :func:`_fire_every_hook`.
EVERY_HOOK: Final = frozenset(
    {
        "str.__class__",
        "str.__getattribute__:upper",
        "str.__hash__",
        "str.__eq__",
        "str.__ne__",
        "str.__lt__",
        "str.__le__",
        "str.__gt__",
        "str.__ge__",
        "str.__bool__",
        "str.__str__",
        "str.__repr__",
        "str.__format__",
        "str.__len__",
        "str.encode",
        "dict.__class__",
        "dict.__getattribute__:copy",
        "dict.items",
        "dict.keys",
        "dict.values",
        "dict.get",
        "dict.__getitem__",
        "dict.__missing__",
        "dict.__iter__",
        "dict.__len__",
        "dict.__contains__",
        "dict.__bool__",
        "dict.__eq__",
        "dict.__ne__",
        "list.__class__",
        "list.__getattribute__:copy",
        "list.__iter__",
        "list.__len__",
        "list.__getitem__",
        "list.__contains__",
        "list.__bool__",
        "list.__eq__",
        "list.__ne__",
        "tuple.__class__",
        "tuple.__getattribute__:count",
        "tuple.__iter__",
        "tuple.__len__",
        "tuple.__getitem__",
        "tuple.__contains__",
        "tuple.__bool__",
        "tuple.__hash__",
        "tuple.__eq__",
        "tuple.__ne__",
        "meta.__getattribute__:mro",
        "meta.__instancecheck__",
        "meta.__subclasscheck__",
        "meta.__eq__",
        "meta.__ne__",
        "meta.__hash__",
        "meta.__repr__",
    }
)


def _fire_every_hook() -> set[str]:
    """The armed control: reach each recorded hook once, and return what was recorded."""
    del RECORDED[:]
    word, other = RecordingStr("k"), RecordingStr("j")
    _ = (word.__class__, word.upper, hash(word), word == other, word != other)
    _ = (word < other, word <= other, word > other, word >= other, bool(word))
    _ = (str(word), repr(word), format(word, ""), len(word), word.encode())
    mapping = _recording_map(("k", "v"))
    _ = (mapping.__class__, mapping.copy, mapping.items(), mapping.keys(), mapping.values())
    _ = (mapping.get("k"), mapping["k"], list(iter(mapping)), len(mapping), "k" in mapping)
    _ = (bool(mapping), mapping == {}, mapping != {})
    with pytest.raises(KeyError):
        mapping["absent"]
    sequence = RecordingList()
    list.append(sequence, "k")
    _ = (sequence.__class__, sequence.copy, list(iter(sequence)), len(sequence), sequence[0])
    _ = ("k" in sequence, bool(sequence), sequence == [], sequence != [])
    keyed = RecordingTuple(("k",))
    _ = (keyed.__class__, keyed.count, list(iter(keyed)), len(keyed), keyed[0], "k" in keyed)
    _ = (bool(keyed), hash(keyed), keyed == (), keyed != ())
    meta = type(word)
    _ = (meta.mro, isinstance("k", meta), issubclass(meta, meta), meta == str, meta != str)
    _ = (hash(meta), repr(meta))
    return set(RECORDED)


def assert_every_hook_fires() -> None:
    """The armed control's assertion: every hook :data:`EVERY_HOOK` lists records, and what
    records beyond them is only further attribute reads of the same recorders."""
    fired = _fire_every_hook()
    assert EVERY_HOOK <= fired, sorted(EVERY_HOOK - fired)
    family = {label.split(":")[0] for label in EVERY_HOOK}
    assert {label.split(":")[0] for label in fired} == family


@pytest.mark.parametrize("container", [RecordingList], ids=["list"])
def test_no_hook_of_a_declarations_own_objects_runs_at_decoration_or_extraction(
    container: type,
) -> None:
    """The decorator asks each object's type with ``issubclass(type(x), …)`` and reads each
    container, key and member through ``dict``'s, ``list``'s, ``tuple``'s and ``str``'s unbound
    methods, keeping exact copies — so neither decoration, nor an extraction of the decorated
    node, nor the document's digest runs a hook of the author's subclasses or of their metaclass.
    The armed control in the same test reaches every hook the recorders define, and each
    records."""
    declared = _recording_declaration(container)
    del RECORDED[:]

    target = untyped.contract(**declared)(armed("n"))
    at_decoration = list(RECORDED)
    envelope = extract(single(target))
    envelope.graph_version()
    at_extraction = list(RECORDED)

    assert at_decoration == []
    assert at_extraction == []
    contract = read_contract(target)
    assert contract is not None
    assert type(contract.join_key) is tuple
    assert contract.join_key == ("plan", "query")
    assert all(type(member) is str for member in contract.join_key)
    assert contract.projection is not None
    assert type(contract.projection.in_) is dict
    assert all(
        type(key) is str and type(value) is str for key, value in contract.projection.in_.items()
    )
    assert slot_of(envelope, "n", "join_key") == ("plan", "query")
    (rejected,) = invalid(envelope, "projection-without-subgraph")
    assert rejected.node == "n"

    assert_every_hook_fires()


def test_a_carried_contract_holding_an_authors_objects_is_read_by_type_and_copied() -> None:
    """A contract built past validation — pydantic's ``model_copy(update=…)`` — can hold an
    author's own objects, and a mounted compiled graph carries it as §6's call would. The
    resolution reads both slots' values by type and through unbound accessors and keeps exact
    copies, so an extraction and the document's digest run none of their hooks, and the document
    holds exact ``dict``, ``tuple`` and ``str`` objects; the armed control is in the same test."""
    projection = Projection.model_validate({"in": {}, "out": {}}).model_copy(
        update={"in_": _recording_map(("query", "query"))}
    )
    carried = NodeContract().model_copy(
        update={
            "projection": projection,
            "join_key": RecordingTuple((RecordingStr("query"), RecordingStr("choice"))),
        }
    )
    mounted = child_graph()
    mounted.__gebra_contract__ = carried
    del RECORDED[:]

    envelope = extract(parent_of(mounted))
    envelope.graph_version()

    assert RECORDED == []
    held = node_of(envelope, "mount").annotations
    assert held.projection == Projection.model_validate({"in": {"query": "query"}, "out": {}})
    assert type(held.projection.in_) is dict
    assert all(type(key) is str for key in held.projection.in_)
    assert held.join_key == ("query", "choice")
    assert type(held.join_key) is tuple
    assert all(type(member) is str for member in held.join_key)

    assert_every_hook_fires()


def test_a_contract_built_directly_keeps_the_checks_own_copy() -> None:
    """The constructor's ``projection`` check reads the model's own dictionary and keeps the
    new model of exact copies it builds, never the object handed in."""
    handed = Projection.model_validate({"in": {}, "out": {}}).model_copy(
        update={"in_": _recording_map(("query", "plan"))}
    )
    del RECORDED[:]

    contract = NodeContract(projection=handed)

    assert RECORDED == []
    assert contract.projection is not None
    assert contract.projection is not handed
    assert type(contract.projection.in_) is dict
    assert contract.projection.in_ == {"query": "plan"}
    assert_every_hook_fires()


def test_the_constructors_check_finds_a_member_by_iteration_not_hashing() -> None:
    """The constructor's ``projection`` check reads a handed model's own dictionary by
    iteration (``runtime.own_member``), so a planted ``str``-subclass twin key's ``__eq__``
    never runs; the armed control is in the same test."""
    handed = _planted_twin_projection()
    del RECORDED[:]

    contract = NodeContract(projection=handed)

    assert RECORDED == []
    assert contract.projection == Projection.model_validate({"in": {"query": "query"}, "out": {}})
    assert_every_hook_fires()


@pytest.mark.parametrize("slot", ["projection", "join_key", "join_key_tuple"])
def test_a_refused_recording_value_is_named_by_type_and_nothing_of_it_runs(slot: str) -> None:
    """A refusal names what it refused by its type, and runs none of the refused object's
    hooks — the ``found`` member a ``GebraContractError`` carries is a type name. A ``tuple`` is
    refused as ``join_key`` (§1 types the keyword ``str | list[str]``) without being iterated."""
    options: dict[str, dict[str, Any]] = {
        "projection": {"projection": {"in": RecordingList(), "out": {}}},
        "join_key": {"join_key": RecordingDict()},
        "join_key_tuple": {
            "join_key": RecordingTuple((RecordingStr("plan"), RecordingStr("query")))
        },
    }
    refused = options[slot]
    del RECORDED[:]

    with pytest.raises(GebraContractError) as caught:
        untyped.contract(**refused)(armed("refused"))

    assert RECORDED == []
    expected = {
        "projection": "RecordingList",
        "join_key": "RecordingDict",
        "join_key_tuple": "RecordingTuple",
    }[slot]
    assert caught.value.detail["found"].endswith(expected)
    assert_every_hook_fires()


def test_two_keys_of_one_spelling_in_one_map_are_refused_not_merged() -> None:
    """Two ``str``-subclass keys that a map holds apart are one key once copied: the copy would
    keep one crossing and lose the other unseen, so the declaration is refused
    (``projection-key-repeated``); the list twin is §1's duplicate member."""
    first, second = TwinStr("query"), TwinStr("query")
    member = {first: "plan", second: "answer"}
    assert len(member) == 2

    with pytest.raises(GebraContractError) as caught:
        untyped.contract(projection={"in": member, "out": {}})(armed("twins"))
    assert dict(caught.value.detail) == {
        "violation": "projection-key-repeated",
        "member": "in",
        "entry": "query",
    }

    with pytest.raises(GebraContractError) as listed:
        untyped.contract(join_key=[first, second])(armed("twins"))
    assert dict(listed.value.detail) == {
        "violation": "join-key-member-repeated",
        "index": 1,
        "earlier": 0,
        "entry": "query",
    }


def test_the_armed_bodies_record_when_run() -> None:
    """The control for every test's closing ``RAN == []``: a body of this module records and
    raises when it is run."""
    control = armed("control")

    with pytest.raises(AssertionError):
        control({})

    assert RAN == ["control"]
    del RAN[:]


def test_a_carried_one_key_join_key_tuple_is_written_as_its_string() -> None:
    """IR-SPEC §6.3: ``gebra.extract()`` "emits these collapsed forms directly" — a contract built
    past validation that carries a one-member tuple is written as the key's string, as the
    surfaces' own one-item list is."""
    carried = NodeContract().model_copy(update={"join_key": ("query",)})
    target = armed("n")
    target.__gebra_contract__ = carried

    envelope = extract(single(target))

    assert slot_of(envelope, "n", "join_key") == "query"
    assert envelope.ir.ir_version == "1.2"


def _planted_twin_projection() -> Projection:
    """A ``Projection`` whose own dictionary holds its ``in_`` member under a recording ``str``
    subclass key — a hashing lookup of ``"in_"`` would run that key's ``__eq__``."""
    planted = Projection.model_validate({"in": {}, "out": {}})
    held = own_namespace(planted)
    assert held is not None
    dict.pop(held, "in_")
    dict.__setitem__(held, RecordingStr("in_"), {"query": "query"})
    return planted


def _uncopiable(case: str) -> dict[str, Any]:
    """A carried contract's update whose value the NFC step cannot copy, or one it reads by type."""
    if case == "join-key-recording-scalar":
        return {"join_key": RecordingStr("query")}
    if case == "join-key-recording-list":
        listed = RecordingList()
        list.append(listed, RecordingStr("query"))
        return {"join_key": listed}
    if case == "projection-member-a-list":
        return {
            "projection": Projection.model_validate({"in": {}, "out": {}}).model_copy(
                update={"in_": RecordingList()}
            )
        }
    if case == "projection-value-a-tuple":
        member = RecordingDict()
        dict.__setitem__(member, RecordingStr("query"), RecordingTuple((RecordingStr("a"),)))
        return {
            "projection": Projection.model_validate({"in": {}, "out": {}}).model_copy(
                update={"in_": member}
            )
        }
    if case == "projection-planted-twin-key":
        return {"projection": _planted_twin_projection()}
    if case == "join-key-tuple-non-str-member":
        return {"join_key": (RecordingStr("query"), RecordingDict())}
    if case == "projection-key-a-tuple":
        member = RecordingDict()
        dict.__setitem__(member, RecordingTuple((RecordingStr("a"),)), RecordingStr("query"))
        return {
            "projection": Projection.model_validate({"in": {}, "out": {}}).model_copy(
                update={"in_": member}
            )
        }
    assert case == "projection-not-a-model"
    return {"projection": _recording_map(("in", "query"))}


@pytest.mark.parametrize(
    "case",
    [
        "join-key-recording-scalar",
        "join-key-recording-list",
        "projection-member-a-list",
        "projection-value-a-tuple",
        "projection-planted-twin-key",
        "projection-not-a-model",
        "join-key-tuple-non-str-member",
        "projection-key-a-tuple",
    ],
)
def test_a_carried_value_no_branch_can_copy_runs_none_of_its_hooks(case: str) -> None:
    """A contract built past validation can carry a value of any kind. The NFC step asks each
    object's type with ``issubclass(type(x), …)``, iterates the model's own dictionary rather
    than probing it by hashing, and hands on an exact stand-in the model refuses without reading
    it for anything it cannot copy — never the carried object. What ``gebra.extract()`` then
    gives is decision card EX-D14's to rule (PD-124), so it is left unpinned here; that no hook
    of the carried objects runs is pinned, with the armed control in the same test."""
    carried = NodeContract().model_copy(update=_uncopiable(case))
    mounted = child_graph()
    mounted.__gebra_contract__ = carried
    del RECORDED[:]

    with contextlib.suppress(Exception):
        extract(parent_of(mounted)).graph_version()

    assert RECORDED == []
    assert_every_hook_fires()
