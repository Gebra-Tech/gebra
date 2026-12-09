"""The builder-primary path takes LangGraph's drawing only when asked (DEC-47; EX-41).

The tripwires of DEC-47 §4's items (a) to (e), (g) and (i), the part of item (h) that holds of a
CLI or plugin run without its cross-check flag, and the box beside §4's items — a node whose
runnable is a chain holding no graph, and ``extract_compiled`` handed a dispatch whose request is
unset. Item (f) and the guarded children's two arms of item (k) are in those children
(``tests/extraction/test_compiled.py``, ``test_runtime.py``, ``test_disclosures.py``); item (h)
whole — the surfaces run without and with their flag — is
``tests/extraction/test_cross_check_flag_surfaces.py``'s.

DEC-47 (ratified 2026-12-01) rules that a default ``gebra.extract()`` of a compiled graph with a
builder calls no ``get_graph()`` on the compiled object or on any level a drawing of it would
recurse into, enters no hazard gate for a drawing, and records the cross-check as not requested
(``requested`` false, no ``declined``); ``cross_check=True`` asks for it, behind the gate in
force. Every extraction arm and control here runs inside the compiled path's guarded child
(``tests/extraction/test_compiled.py``'s ``_TRIPWIRE``, item (j)): its shapes are built before
the child takes ``StateGraph.compile`` away and arms ``Runnable.invoke`` and the sockets, the
child's own assertions — both its arms over the compiled fixtures, item (f) among them — run
first, and :func:`tests.sample_workflows.cross_check_shapes.run` then runs this module's arms
and reports; the tests below pin that report, per pinned langgraph line where §5 found the
substrate differ.

Item (k) for the tests this card writes: each asked arm here is a builder-primary extraction in
the child, counted there — the builder-primary extractions, the gate entries inside and outside
one, the drawings taken and the ``Pregel.get_graph`` calls — and each test of an asked arm
asserts its record (``requested`` true and ``performed`` true or ``declined`` the gate's own
reason) and one gate entry inside the extraction, so it is red by itself with the request
removed. Every node body, router, lambda body and ``invoke`` the shapes hold records into the
child's ``BODIES`` and raises; the report carries it, asserted empty.
"""

from __future__ import annotations

import json
from typing import Any

import pytest

from gebra.cli.app import _command
from gebra.pytest_plugin import pytest_addoption
from tests import substrate
from tests.extraction.test_compiled import _run_guarded
from tests.sample_workflows import cross_check_shapes as xs

#: The pinned langgraph line this environment installs (1.0, 1.1, 1.2 or 1.3).
LINE = substrate.LANGGRAPH_VERSION[:2]

_PRELUDE = "import tests.sample_workflows.cross_check_shapes as xs\nxs_built = xs.build()\n"
_PROBE = "import json as _json\nprint('XC-REPORT ' + _json.dumps(xs.run(xs_built)))\n"
_TAG = "XC-REPORT "

#: Not requested: what a default extraction records (DEC-47 §3.3).
#: The outcome of an asked cross-check declined because the document carries ``dynamic``
#: (DEC-45 §3.5): the reason's first seven words, as the report keeps them.
DECLINED_FOR_DYNAMIC = "declined: the document carries a `kind: dynamic` edge"
NOT_REQUESTED = {"requested": False, "performed": False, "declined": None, "xray": True}
#: Asked and compared.
PERFORMED = {"requested": True, "performed": True, "declined": None, "xray": True}

ROW_A = tuple(xs.ROW_A)
ROW_B = tuple(xs.ROW_B)
HOLDERS = tuple(f"S-{name}" for name in xs.HOLDERS)
EVERY_SHAPE = (*ROW_A, *ROW_B, *HOLDERS, "S-none")


@pytest.fixture(scope="module")
def report() -> dict[str, Any]:
    """The guarded child's report: its own assertions held, nothing tripped, no body ran."""
    result = _run_guarded(_PROBE, _PRELUDE)

    assert result.returncode == 0, result.stderr[-6000:]
    assert "WA07-TRIP" not in result.stderr, result.stderr[-6000:]
    lines = result.stdout.splitlines()
    tagged = [line for line in lines if line.startswith(_TAG)]
    assert len(tagged) == 1, result.stdout[-2000:]
    assert lines[-1] == "[]", lines[-1]
    found: dict[str, Any] = json.loads(tagged[0][len(_TAG) :])
    assert found["bodies"] == [], found["bodies"]
    assert found["not_built"] == {}, found["not_built"]
    assert found["remote_module"] is False, "langgraph.pregel.remote was imported"
    return found


def _pairs(*pairs: tuple[str, str]) -> list[list[str]]:
    return sorted([hook, caller] for hook, caller in pairs)


# ── (a), (b): a default extraction takes no drawing and enters no gate ─────────────────────────


@pytest.mark.parametrize("shape", ROW_A)
def test_a_default_extraction_of_each_row_a_shape_takes_no_drawing(
    report: dict[str, Any], shape: str
) -> None:
    """Items (a) and (b): no ``get_graph`` at any level, no gate, no row-A recorder, no
    divergence; the record says not requested."""
    default = report["default"][shape]

    assert default == {
        "error": None,
        "tripwire": [],
        "ledger": [],
        "record": NOT_REQUESTED,
        "divergences": [],
    }


def test_extract_compiled_with_the_dispatch_member_unset_takes_no_drawing(
    report: dict[str, Any],
) -> None:
    """The box beside DEC-47 §4's items: items (a) and (b) for ``extract_compiled`` handed a
    ``Dispatch`` whose ``cross_check`` is unset (DEC-47 §3.2)."""
    assert report["dispatch_unset"] == {
        "error": None,
        "tripwire": [],
        "ledger": [],
        "record": NOT_REQUESTED,
    }


def test_extract_compiled_handed_the_member_set_takes_the_cross_check(
    report: dict[str, Any],
) -> None:
    """DEC-47 §3.2: a direct caller of ``extract_compiled`` asks by handing it a ``Dispatch`` with
    ``cross_check`` set; the record says requested, with one gate entry inside the extraction.

    The shape is row A1's, whose node holds a cache policy of the author's class: since EX-35 the
    gate declines its drawing by DEC-44 §3.2's cache-policy test, so the record says declined, with
    the gate's own reason, and no drawing is taken."""
    found = report["dispatch_set"]

    assert found["error"] is None, found
    record = found["record"]
    assert record["requested"] is True and record["performed"] is False, record
    # The child keeps the reason's first seven words, the same on every pinned line.
    assert record["declined"] == "the compiled graph binds, at the node", record
    assert found["counts"][1:4] == [1, 0, 0], found["counts"]


#: Item (b)'s armed controls: what each tripwire records when it is reached — called from the
#: guarded child's own module, the first frame outside the shapes module.
_CHILD = "__main__:<module>"
_TRIPWIRE_CONTROLS = {
    "root get_graph": [["Pregel.get_graph", _CHILD]],
    "mounted get_graph": [["Pregel.get_graph", _CHILD]],
    "get_subgraphs(recurse=True)": [["Pregel.get_subgraphs(recurse=True)", _CHILD]],
    "gate": [["the gate: _drawing_hazard", _CHILD]],
    "scan": [["the gate's walk: _order_walk", _CHILD]],
    "drawing": [["the drawing: _draw", _CHILD]],
    "lcel get_graph": [["RunnableLambda.get_graph", _CHILD]],
}


@pytest.mark.parametrize("control", sorted(_TRIPWIRE_CONTROLS))
def test_each_item_b_tripwire_records_before_it_raises(
    report: dict[str, Any], control: str
) -> None:
    """Item (b)'s armed controls, under the same guards: each tripwire records, then raises."""
    found = report["tripwire_controls"][control]

    assert found["error"] is not None and found["error"].startswith("DrawingTaken"), found
    assert found["tripwire"] == _TRIPWIRE_CONTROLS[control], found["tripwire"]


def test_the_mounted_childs_own_getter_records_too(report: dict[str, Any]) -> None:
    """Row A10's child is of the author's class: its own ``get_graph`` records, then Pregel's
    raises."""
    found = report["tripwire_controls"]["mounted get_graph"]

    assert found["ledger"] == [["AuthorCompiled.get_graph", _CHILD]]


# ── (c): rows B1-B5 and T record exactly the pairs that hold at landing ────────────────────────


@pytest.mark.parametrize("shape", ROW_B)
def test_rows_b_and_t_record_exactly_the_pairs_that_hold_at_landing(
    report: dict[str, Any], shape: str
) -> None:
    """Item (c): gebra's own reads, through no drawing, pinned per pinned line as exact sets.

    A card that removes a pair (EX-30, EX-31, EX-40) changes :data:`DEFAULT_PAIRS` in the same
    change; a pair that appears is red. EX-31 removed every pair of rows B3 and T: the author's
    ``get_subgraphs`` that §4.1's discovery called on the B3 root, and the ``__bool__`` of T's
    child that the root's getter ran — INTROSPECTION-SPEC §1 rule 3's order withholds both
    getters now (DEC-44 §3.1), the discovery taking the order's own read. So a row's recorder is
    shown to record by its non-empty set here or, for those two rows, by item (d)'s drawn control
    (:data:`DRAWN_PAIRS`), where LangGraph's own drawing fires it.
    """
    default = report["default"][shape]
    found = frozenset((hook, caller) for hook, caller in default["ledger"])

    assert default["error"] is None and default["tripwire"] == [], default
    assert default["record"] == NOT_REQUESTED, default["record"]
    assert default["divergences"] == [], default["divergences"]
    assert found == DEFAULT_PAIRS[LINE][shape], sorted(found)
    if shape in EMPTIED_BY_THE_ORDER:
        assert DRAWN_PAIRS[LINE][shape], "an armed recorder that recorded nothing is no control"
    else:
        assert found, "an armed recorder that recorded nothing is no control"


#: The rows whose every default pair EX-31 removed (DEC-44 §3.1's order withholds the getter
#: that made them): their recorders' control is item (d)'s drawn one.
EMPTIED_BY_THE_ORDER = frozenset({"B3", "T"})


# ── (d): the control draws the shape itself; asked, each shape has one outcome per line ────────


#: The one pair a drawing records under some ``PYTHONHASHSEED`` values and not others: on row B2
#: the drawing compares two ``str``-subclass node names only for some set orders — present under
#: 4 to 7 of 12 seeds on each of seven environments (the three pinned lines on CPython 3.12;
#: line 1.2 on 3.13 and 3.10, line 1.0 on 3.10, line 1.1 on 3.11), and no other pair of rows A, B
#: and T varied (EX-41's seed sweep, archived as
#: ``docs/plan/artifacts/EX-41/landing/out/seed_sweep.txt`` in the maintainers'
#: development-process repository). Item (d)'s comparisons set it aside; every other pair is
#: exact.
HASH_SEEDED = {"B2": frozenset({("RecName.__lt__", "langgraph.pregel._draw:draw_graph")})}


DRAWN = (
    *ROW_A,
    *ROW_B,
    *HOLDERS,
    "S-none",
    *(f"{holder} own" for holder in (*HOLDERS, "S-none")),
)


@pytest.mark.parametrize("shape", DRAWN)
def test_the_shape_drawn_by_get_graph_itself_records_where_section_5_found_the_route(
    report: dict[str, Any], shape: str
) -> None:
    """Item (d)'s control: ``get_graph(xray=True)`` on the shape fires its recorder on each
    pinned line where DEC-47 §5 found the route, and no node body runs (the report's ledger)."""
    drawn = report["drawn"][shape]
    found = frozenset((hook, caller) for hook, caller in drawn["ledger"])
    found -= HASH_SEEDED.get(shape, frozenset())

    assert drawn["error"] is None, drawn
    assert found == DRAWN_PAIRS[LINE][shape], sorted(found)


@pytest.mark.parametrize("shape", EVERY_SHAPE)
def test_asked_each_shape_has_the_one_outcome_that_holds_at_landing(
    report: dict[str, Any], shape: str
) -> None:
    """Item (d)'s asked arm, with item (k) for it: the record, one gate entry inside the
    extraction (counted in the child), and the outcome pinned per line — admitted with its exact
    recorder set, or declined with the gate's own reason and no drawing taken, the recorder then
    holding exactly what the default extraction of the shape records: gebra's own reads, which
    the asked arm makes too (empty on every row but B1 and B2, whose names and keys gebra's
    builder and Σ readings hash and sort — EX-30's and EX-40's routes)."""
    asked = report["asked"][shape]
    outcome, pairs = ASKED[LINE][shape]
    found = frozenset((hook, caller) for hook, caller in asked["ledger"])
    found -= HASH_SEEDED.get(shape, frozenset())
    record = asked["record"]
    builder_primary, gate_inside, gate_outside, drawings, _ = asked["counts"]

    assert asked["error"] is None, asked
    assert record["requested"] is True, record
    assert (builder_primary, gate_inside, gate_outside) == (1, 1, 0), asked["counts"]
    if outcome == "performed":
        assert record == PERFORMED, record
        assert drawings == 1, asked["counts"]
    elif outcome == DECLINED_FOR_DYNAMIC:
        # The document carries `kind: dynamic` (DEC-45 §3.5): the gate admitted the drawing
        # and it was taken, then the comparison declined — the rule decides from the document.
        assert record["performed"] is False, record
        assert f"declined: {record['declined']}" == outcome, record
        assert drawings == 1, asked
    else:
        assert record["performed"] is False, record
        assert f"declined: {record['declined']}" == outcome, record
        default = report["default"][shape]["ledger"]
        assert drawings == 0, asked
        assert pairs == frozenset((hook, caller) for hook, caller in default), asked
    assert found == pairs, sorted(found)


#: The divergences an asked cross-check warns, by their delta keys — the same on every pinned
#: line and interpreter measured; every other shape warns none, and no default extraction does.
#: (Row A15, an empty ``path_map``, warned ``finish_only_in_builder`` and
#: ``finish_only_in_compiled`` until DEC-45 §3.1 (a) gave it the ``dynamic`` edge: its asked
#: comparison is declined since EX-37.)
ASKED_DIVERGENCES = {
    "A16": ["finish_only_in_compiled"],
}


@pytest.mark.parametrize("shape", EVERY_SHAPE)
def test_a_divergence_is_warned_only_when_the_cross_check_was_asked_for(
    report: dict[str, Any], shape: str
) -> None:
    """INTROSPECTION-SPEC §4.3 rule 2 as DEC-47 amends it: a default extraction emits no
    ``builder-compiled-divergence``; asked — the record says so, with one gate entry inside the
    extraction (item (k)) — row A16 warns its own, and no other shape does."""
    asked = report["asked"][shape]

    assert report["default"][shape]["divergences"] == [], report["default"][shape]
    assert asked["record"]["requested"] is True and asked["counts"][1] == 1, asked
    assert asked["divergences"] == ASKED_DIVERGENCES.get(shape, [])


# ── (e): the builder and LCEL paths, with and without the request ───────────────────────────


@pytest.mark.parametrize("name", ("A0", *HOLDERS, "S-none"))
def test_an_uncompiled_builder_extracts_alike_asked_or_not_and_draws_nothing(
    report: dict[str, Any], name: str
) -> None:
    """Item (e) on the builder path: ``StateGraph.compile`` (the child's), every ``get_graph`` and
    the gate armed, nothing recorded, and the two envelopes equal."""
    assert report["paths"][f"builder {name}"] == {"outcome": "equal", "tripwire": [], "ledger": []}


#: The bare holders the LCEL path refuses at its boundary, in both arms alike — an ``assign``,
#: a configurable runnable and an author's own ``Runnable``.
REFUSED_FRAGMENTS = frozenset({"S-assign", "S-author", "S-configurable"})


@pytest.mark.parametrize("name", (*HOLDERS, "S-none"))
def test_an_lcel_fragment_extracts_alike_asked_or_not_and_draws_nothing(
    report: dict[str, Any], name: str
) -> None:
    """Item (e) on the fragment path: every ``get_graph`` and the gate armed, nothing recorded,
    the two envelopes equal — or, for a fragment the path refuses at its boundary, refused
    alike."""
    expected = "refused alike" if name in REFUSED_FRAGMENTS else "equal"

    assert report["paths"][f"fragment {name}"] == {
        "outcome": expected,
        "tripwire": [],
        "ledger": [],
    }


def test_every_get_graph_item_e_arms_records_when_it_is_called(report: dict[str, Any]) -> None:
    """Item (e)'s armed control: the getters, armed as (e) arms them, record when called — a
    ``RunnableLambda``'s and a compiled graph's own."""
    control = report["paths"]["control"]

    assert {"Pregel.get_graph", "Runnable.get_graph", "RunnableSequence.get_graph"} <= set(
        control["armed"]
    ), control["armed"]
    assert control["tripwire"] == [
        ["Pregel.get_graph", "__main__:<module>"],
        ["RunnableLambda.get_graph", "__main__:<module>"],
    ]


# ── (g): a node whose runnable holds a PregelProtocol object ───────────────────────────────


#: The holders whose held graph the root's admitted drawing recurses into (LangGraph's
#: ``find_subgraph_pregel``: a sequence's steps, a lambda's captures).
RECURSED = frozenset({"S-step", "S-capture"})


@pytest.mark.parametrize("shape", HOLDERS)
def test_a_held_graph_is_drawn_only_by_the_one_call_the_roots_admitted_drawing_makes(
    report: dict[str, Any], shape: str
) -> None:
    """Item (g): by default no ``get_graph`` of the node's runnable or of what it holds is called
    — langchain-core's implementations raise if called, the author class's and the held graph's
    own record — and asked, no such call either: the graph the root's drawing would recurse into
    is a ``HeldChild``, a user ``CompiledStateGraph`` subclass, which INTROSPECTION-SPEC §1 rule
    3's order keys from the node's ``subgraphs`` before any drawing and finds foreign (DEC-44
    §3.1 (i)), so that drawing is declined (before EX-31 it was taken, and made the one call on
    the held graph); a holder the drawing does not recurse into is a node bound to a LangChain
    runnable object, which DEC-44 §3.2's bound-object test declines too (before EX-35 that drawing
    was taken and called nothing it holds). The asked arm's record and gate entry (item (k)) as in
    item (d)."""
    default, asked = report["default"][shape], report["asked"][shape]

    assert default["tripwire"] == [] and default["ledger"] == [], default
    assert default["record"] == NOT_REQUESTED and default["divergences"] == [], default
    assert asked["record"]["requested"] is True and asked["counts"][1] == 1, asked
    assert asked["ledger"] == [] and asked["calls"] == 0, asked
    if shape in RECURSED:
        assert asked["record"]["performed"] is False, asked
        assert str(asked["record"]["declined"]).startswith("the subgraph at 'held' is a"), asked
        assert asked["counts"][3] == 0, asked
    else:
        assert asked["record"]["performed"] is False, asked
        assert asked["record"]["declined"] == "the compiled graph binds, at the node", asked
        assert asked["counts"][3] == 0, asked


@pytest.mark.parametrize("shape", HOLDERS)
def test_the_holders_own_get_graph_fires_the_held_graphs_recorder(
    report: dict[str, Any], shape: str
) -> None:
    """Item (g)'s control: the runnable's own ``get_graph()`` calls the held graph's."""
    own = report["drawn"][f"{shape} own"]

    assert own["error"] is None, own
    assert any(hook == "HeldChild.get_graph" for hook, _ in own["ledger"]), own["ledger"]


# ── (i): the document is the same, asked or not ─────────────────────────────────────────────


@pytest.mark.parametrize("shape", EVERY_SHAPE)
def test_the_document_is_the_same_with_and_without_the_request(
    report: dict[str, Any], shape: str
) -> None:
    """Item (i): the IR, ``graph_version`` and the envelope outside the cross-check record and
    its divergence warnings are equal with and without the request — and the asked arm's record
    says it was requested, with one gate entry inside the extraction (item (k): equality alone
    would hold with the request removed)."""
    asked, default = report["asked"][shape], report["default"][shape]
    record = asked["record"]

    assert default["record"] == NOT_REQUESTED, default["record"]
    assert record["requested"] is True, record
    assert (record["declined"] is None) is record["performed"], record
    assert asked["counts"][1] == 1, asked["counts"]
    assert report["equal"][shape] == [True, True, True]


# ── the box beside DEC-47 §4's items: an LCEL chain holding no graph ───────────────────────


def test_a_chain_holding_no_graph_is_drawn_for_no_stitching_asked_or_not(
    report: dict[str, Any],
) -> None:
    """No stitching drawing while EX-D9 is open: a node whose runnable is an LCEL chain holding no
    ``PregelProtocol`` object extracts asked and not, every langchain-core ``get_graph`` armed to
    raise and nothing recorded; asked, the record and one gate entry (item (k)). Since EX-35 the
    asked drawing is declined by DEC-44 §3.2's bound-object test — the chain is a LangChain
    runnable object — so no drawing is taken either (before it, the drawing was taken and called
    no ``get_graph`` of the chain)."""
    default, asked = report["box"]["default"], report["box"]["asked"]

    assert default == {
        "error": None,
        "tripwire": [],
        "record": NOT_REQUESTED,
        "counts": [1, 0, 0, 0, 0],
    }
    assert asked["error"] is None and asked["tripwire"] == [], asked
    assert asked["record"]["requested"] is True and asked["record"]["performed"] is False, asked
    assert asked["record"]["declined"] == "the compiled graph binds, at the node", asked
    assert asked["counts"][:4] == [1, 1, 0, 0], asked["counts"]


# ── item (h), without the flag: the CLI, the plugin and snapshot() take the default ──────────


@pytest.mark.parametrize(
    "surface", ["cli verify", "cli snapshot", "cli diff", "plugin verify_target", "snapshot()"]
)
def test_a_surface_that_hands_a_live_graph_to_extract_takes_no_drawing(
    report: dict[str, Any], surface: str
) -> None:
    """The CLI's verbs that hand a live object to ``gebra.extract()``, the plugin and
    ``gebra.snapshot.snapshot()``, on a compiled graph with a builder: builder-primary
    extractions made, no gate entered for a drawing, no drawing, no ``get_graph()``."""
    found = report["surfaces"][surface]
    builder_primary, *rest = found["counts"]

    assert found["error"] is None, found
    assert found.get("exit", 0) == 0, found
    assert builder_primary >= 1, found["counts"]
    assert rest == [0, 0, 0, 0], found["counts"]


def test_the_surfaces_control_is_an_asked_extraction_of_the_same_target(
    report: dict[str, Any],
) -> None:
    """The control, in the same child with the same counters: asked, the gate is entered once,
    the drawing is taken and ``get_graph()`` is called; the record says so (item (k))."""
    control = report["surfaces"]["asked control"]

    assert control["error"] is None, control
    assert control["record"] == PERFORMED, control["record"]
    assert control["counts"][:4] == [1, 1, 0, 1], control["counts"]
    assert control["counts"][4] >= 1, control["counts"]


#: The CLI verbs' option spellings and the plugin's options: the three verbs that hand a live
#: object to ``gebra.extract()`` carry ``--cross-check`` and the plugin ``--gebra-cross-check``
#: (DEC-47 §3.2; EX-43), and ``display`` and ``history``, which reach no live object, carry none.
CLI_OPTIONS = {
    "diff": [
        "--call", "--color", "--cross-check", "--exit-code", "--no-color", "--output", "--sidecar",
        "--store", "-o",
    ],
    "display": [
        "--color", "--format", "--ir", "--no-color", "--output", "--report", "--snapshot",
        "--store", "-o",
    ],
    "history": [
        "--color", "--format", "--limit", "--no-color", "--output", "--reverse", "--since",
        "--store", "--until", "-o",
    ],
    "snapshot": [
        "--call", "--color", "--cross-check", "--import", "--ir", "--no-color", "--quiet",
        "--sidecar", "--store",
    ],
    "verify": [
        "--call", "--color", "--cross-check", "--format", "--gebra-strict", "--import", "--ir",
        "--no-color", "--output", "--sidecar", "--snapshot", "--store", "--strict", "-o",
    ],
}  # fmt: skip
PLUGIN_OPTIONS = ["--gebra-cross-check", "--gebra-select", "--gebra-skip", "--gebra-strict"]


def test_the_verbs_carry_the_cross_check_flag_and_nothing_else_new() -> None:
    """``--cross-check`` on the three verbs that hand a live object to ``extract()``, and every
    other option as it was."""
    command = _command()
    verbs: dict[str, Any] = getattr(command, "commands", {})
    found = {
        name: sorted(
            spelling
            for parameter in verb.params
            for spelling in (*parameter.opts, *parameter.secondary_opts)
            if spelling.startswith("-")
        )
        for name, verb in verbs.items()
    }

    assert found == CLI_OPTIONS


def test_the_plugin_carries_its_cross_check_flag_beside_the_three_gate_flags() -> None:
    """The plugin's three D-10 gate flags and ``--gebra-cross-check``, and no other."""

    class _Group:
        def __init__(self) -> None:
            self.names: list[str] = []

        def addoption(self, *names: str, **_: Any) -> None:
            self.names.extend(names)

    class _Parser:
        def __init__(self) -> None:
            self.group = _Group()

        def getgroup(self, *_: Any) -> _Group:
            return self.group

    parser = _Parser()
    pytest_addoption(parser)  # type: ignore[arg-type]

    assert sorted(parser.group.names) == PLUGIN_OPTIONS


# ── pins, per pinned langgraph line: generated from the guarded child's reports, then read ────

#: Item (c): what a default extraction records on rows B1-B5 and T — exact sets.
DEFAULT_PAIRS: dict[tuple[int, int], dict[str, frozenset[tuple[str, str]]]] = {
    (1, 0): {
        "B1": frozenset(
            {
                ("RecKey.__hash__", "gebra.extraction.state:_optional_keys"),
                ("RecKey.__hash__", "gebra.extraction.state:read_state"),
                ("RecKey.encode", "gebra.extraction.state:_is_serializable"),
            }
        ),
        "B2": frozenset(
            {
                ("RecName.__lt__", "gebra.extraction.builder:_read_contracts"),
                ("RecName.__lt__", "gebra.extraction.builder:_read_digests"),
                ("RecName.__lt__", "gebra.extraction.builder:_read_edges"),
                ("RecName.replace", "gebra.ir.identity:escape_segment"),
            }
        ),
        "B3": frozenset(),
        "B4": frozenset(
            {
                ("ClassLiar.__class__", "abc:__instancecheck__"),
                ("ClassLiar.__class__", "gebra.extraction.contracts:_followable"),
            }
        ),
        "B5": frozenset({("an annotation expression evaluated", "typing:_evaluate")}),
        "T": frozenset(),
    },
    (1, 1): {
        "B1": frozenset(
            {
                ("RecKey.__hash__", "gebra.extraction.state:_optional_keys"),
                ("RecKey.__hash__", "gebra.extraction.state:read_state"),
                ("RecKey.encode", "gebra.extraction.state:_is_serializable"),
            }
        ),
        "B2": frozenset(
            {
                ("RecName.__lt__", "gebra.extraction.builder:_read_contracts"),
                ("RecName.__lt__", "gebra.extraction.builder:_read_digests"),
                ("RecName.__lt__", "gebra.extraction.builder:_read_edges"),
                ("RecName.replace", "gebra.ir.identity:escape_segment"),
            }
        ),
        "B3": frozenset(),
        "B4": frozenset(
            {
                ("ClassLiar.__class__", "abc:__instancecheck__"),
                ("ClassLiar.__class__", "gebra.extraction.contracts:_followable"),
            }
        ),
        "B5": frozenset({("an annotation expression evaluated", "typing:_evaluate")}),
        "T": frozenset(),
    },
    (1, 2): {
        "B1": frozenset(
            {
                ("RecKey.__hash__", "gebra.extraction.state:_optional_keys"),
                ("RecKey.__hash__", "gebra.extraction.state:read_state"),
                ("RecKey.encode", "gebra.extraction.state:_is_serializable"),
            }
        ),
        "B2": frozenset(
            {
                ("RecName.__lt__", "gebra.extraction.builder:_read_contracts"),
                ("RecName.__lt__", "gebra.extraction.builder:_read_digests"),
                ("RecName.__lt__", "gebra.extraction.builder:_read_edges"),
                ("RecName.__lt__", "gebra.extraction.compiled:_folded_defaults"),
                ("RecName.replace", "gebra.ir.identity:escape_segment"),
            }
        ),
        "B3": frozenset(),
        "B4": frozenset(
            {
                ("ClassLiar.__class__", "abc:__instancecheck__"),
                ("ClassLiar.__class__", "gebra.extraction.contracts:_followable"),
            }
        ),
        "B5": frozenset({("an annotation expression evaluated", "typing:_evaluate")}),
        "T": frozenset(),
    },
    (1, 3): {
        "B1": frozenset(
            {
                ("RecKey.__hash__", "gebra.extraction.state:_optional_keys"),
                ("RecKey.__hash__", "gebra.extraction.state:read_state"),
                ("RecKey.encode", "gebra.extraction.state:_is_serializable"),
            }
        ),
        "B2": frozenset(
            {
                ("RecName.__lt__", "gebra.extraction.builder:_read_contracts"),
                ("RecName.__lt__", "gebra.extraction.builder:_read_digests"),
                ("RecName.__lt__", "gebra.extraction.builder:_read_edges"),
                ("RecName.__lt__", "gebra.extraction.compiled:_folded_defaults"),
                ("RecName.replace", "gebra.ir.identity:escape_segment"),
            }
        ),
        "B3": frozenset(),
        "B4": frozenset(
            {
                ("ClassLiar.__class__", "abc:__instancecheck__"),
                ("ClassLiar.__class__", "gebra.extraction.contracts:_followable"),
            }
        ),
        "B5": frozenset({("an annotation expression evaluated", "typing:_evaluate")}),
        "T": frozenset(),
    },
}

#: Item (d)'s and (g)'s controls: what drawing the shape with ``get_graph`` itself records.
DRAWN_PAIRS: dict[tuple[int, int], dict[str, frozenset[tuple[str, str]]]] = {
    (1, 0): {
        "A0": frozenset(),
        "A1": frozenset(
            {
                ("TwoFacedPolicy.key_func", "langgraph.pregel._algo:prepare_single_task"),
                ("author key function", "langgraph.pregel._algo:prepare_single_task"),
            }
        ),
        "A2": frozenset({("Falsy.__bool__", "langgraph.pregel._algo:prepare_single_task")}),
        "A3": frozenset({("Falsy.__bool__", "langgraph.pregel._algo:prepare_single_task")}),
        "A4": frozenset(),
        "A5": frozenset(
            {("NamedRunnable.get_name", "langchain_core.runnables.graph:node_data_str")}
        ),
        "A6b": frozenset(
            {
                ("RecLabel.__hash__", "langgraph.pregel._draw:draw_graph"),
                ("RecLabel.__ne__", "langgraph.pregel._draw:draw_graph"),
            }
        ),
        "A7": frozenset({("AuthorList.__init__", "langgraph.channels.binop:__init__")}),
        "A8": frozenset(
            {
                ("AuthorMeta.__getitem__", "langgraph.pregel._algo:prepare_single_task"),
                ("AuthorMeta.__getitem__", "langgraph.pregel._draw:draw_graph"),
                ("AuthorMeta.__len__", "langgraph.pregel._algo:prepare_single_task"),
                ("AuthorMeta.__len__", "langgraph.pregel._draw:draw_graph"),
                ("AuthorMeta.keys", "langgraph.pregel._algo:prepare_single_task"),
                ("AuthorMeta.keys", "langgraph.pregel._draw:draw_graph"),
            }
        ),
        "A9a": frozenset(
            {
                ("ArmedList.__iter__", "langgraph._internal._config:merge_configs"),
                ("ArmedList.__len__", "langgraph._internal._config:merge_configs"),
            }
        ),
        "A9b": frozenset({("Armed.__bool__", "langgraph._internal._config:merge_configs")}),
        "A10": frozenset(
            {
                ("AuthorCompiled.get_graph", "langgraph.pregel.main:get_graph"),
                ("AuthorCompiled.get_subgraphs", "langgraph.pregel.main:get_graph"),
            }
        ),
        "A11": frozenset({("author reducer operator", "langgraph.channels.binop:update")}),
        "A12": frozenset(
            {
                ("CallableNode.__getattr__(__name__)", "langgraph.pregel._call:identifier"),
                ("CallableNode.__getattr__(__qualname__)", "langgraph.pregel._call:identifier"),
            }
        ),
        "A13": frozenset(),
        "A14": frozenset(),
        "A15": frozenset(),
        "A16": frozenset(),
        "B1": frozenset(
            {
                ("RecKey.__hash__", "langgraph.pregel._algo:_proc_input"),
                ("RecKey.__hash__", "langgraph.pregel._algo:apply_writes"),
                ("RecKey.__hash__", "langgraph.pregel._checkpoint:channels_from_checkpoint"),
            }
        ),
        "B2": frozenset({("RecName.replace", "uuid:__init__")}),
        "B3": frozenset(
            {
                ("AuthorCompiled.get_graph", "__main__:<module>"),
                ("AuthorCompiled.get_subgraphs", "langgraph.pregel.main:get_graph"),
            }
        ),
        "B4": frozenset(),
        "B5": frozenset(),
        "T": frozenset({("TruthChild.__bool__", "langgraph.pregel.main:get_subgraphs")}),
        "S-step": frozenset({("HeldChild.get_graph", "langgraph.pregel.main:get_graph")}),
        "S-branch": frozenset(),
        "S-assign": frozenset(),
        "S-bound": frozenset(),
        "S-capture": frozenset({("HeldChild.get_graph", "langgraph.pregel.main:get_graph")}),
        "S-configurable": frozenset(),
        "S-author": frozenset(),
        "S-none": frozenset(),
        "S-step own": frozenset(
            {
                ("HeldChild.get_graph", "langchain_core.runnables.base:get_graph"),
                ("Runnable.get_graph", "langchain_core.runnables.base:get_graph"),
                ("RunnableLambda.get_graph", "langchain_core.runnables.base:get_graph"),
                ("RunnableSequence.get_graph", "__main__:<module>"),
            }
        ),
        "S-branch own": frozenset(
            {
                ("HeldChild.get_graph", "langchain_core.runnables.base:get_graph"),
                ("Runnable.get_graph", "langchain_core.runnables.base:get_graph"),
                ("RunnableLambda.get_graph", "langchain_core.runnables.base:get_graph"),
                ("RunnableParallel.get_graph", "__main__:<module>"),
            }
        ),
        "S-assign own": frozenset(
            {
                ("HeldChild.get_graph", "langchain_core.runnables.base:get_graph"),
                ("RunnableAssign.get_graph", "__main__:<module>"),
                ("RunnableParallel.get_graph", "langchain_core.runnables.passthrough:get_graph"),
            }
        ),
        "S-bound own": frozenset(
            {
                ("HeldChild.get_graph", "langchain_core.runnables.base:get_graph"),
                ("RunnableBindingBase.get_graph", "__main__:<module>"),
            }
        ),
        "S-capture own": frozenset(
            {
                ("HeldChild.get_graph", "langchain_core.runnables.base:get_graph"),
                ("RunnableLambda.get_graph", "__main__:<module>"),
            }
        ),
        "S-configurable own": frozenset(
            {
                ("DynamicRunnable.get_graph", "__main__:<module>"),
                ("HeldChild.get_graph", "langchain_core.runnables.base:get_graph"),
                ("Runnable.get_graph", "langchain_core.runnables.base:get_graph"),
                ("RunnableLambda.get_graph", "langchain_core.runnables.base:get_graph"),
                ("RunnableSequence.get_graph", "langchain_core.runnables.configurable:get_graph"),
            }
        ),
        "S-author own": frozenset(
            {
                ("AuthorHolder.get_graph", "__main__:<module>"),
                ("HeldChild.get_graph", "__main__:<module>"),
            }
        ),
        "S-none own": frozenset(
            {
                ("Runnable.get_graph", "langchain_core.runnables.base:get_graph"),
                ("RunnableLambda.get_graph", "langchain_core.runnables.base:get_graph"),
                ("RunnableSequence.get_graph", "__main__:<module>"),
            }
        ),
    },
    (1, 1): {
        "A0": frozenset(),
        "A1": frozenset(
            {
                ("TwoFacedPolicy.key_func", "langgraph.pregel._algo:prepare_single_task"),
                ("author key function", "langgraph.pregel._algo:prepare_single_task"),
            }
        ),
        "A2": frozenset({("Falsy.__bool__", "langgraph.pregel._algo:prepare_single_task")}),
        "A3": frozenset({("Falsy.__bool__", "langgraph.pregel._algo:prepare_single_task")}),
        "A4": frozenset(),
        "A5": frozenset(
            {("NamedRunnable.get_name", "langchain_core.runnables.graph:node_data_str")}
        ),
        "A6b": frozenset(
            {
                ("RecLabel.__hash__", "langgraph.pregel._draw:draw_graph"),
                ("RecLabel.__ne__", "langgraph.pregel._draw:draw_graph"),
            }
        ),
        "A7": frozenset({("AuthorList.__init__", "langgraph.channels.binop:__init__")}),
        "A8": frozenset(
            {
                ("AuthorMeta.__getitem__", "langgraph.pregel._algo:prepare_single_task"),
                ("AuthorMeta.__getitem__", "langgraph.pregel._draw:draw_graph"),
                ("AuthorMeta.__len__", "langgraph.pregel._algo:prepare_single_task"),
                ("AuthorMeta.__len__", "langgraph.pregel._draw:draw_graph"),
                ("AuthorMeta.keys", "langgraph.pregel._algo:prepare_single_task"),
                ("AuthorMeta.keys", "langgraph.pregel._draw:draw_graph"),
            }
        ),
        "A9a": frozenset(
            {
                ("ArmedList.__iter__", "langgraph._internal._config:merge_configs"),
                ("ArmedList.__len__", "langgraph._internal._config:merge_configs"),
            }
        ),
        "A9b": frozenset({("Armed.__bool__", "langgraph._internal._config:merge_configs")}),
        "A10": frozenset(
            {
                ("AuthorCompiled.get_graph", "langgraph.pregel.main:get_graph"),
                ("AuthorCompiled.get_subgraphs", "langgraph.pregel.main:get_graph"),
            }
        ),
        "A11": frozenset({("author reducer operator", "langgraph.channels.binop:update")}),
        "A12": frozenset(
            {
                ("CallableNode.__getattr__(__name__)", "langgraph.pregel._call:identifier"),
                ("CallableNode.__getattr__(__qualname__)", "langgraph.pregel._call:identifier"),
            }
        ),
        "A13": frozenset(),
        "A14": frozenset(),
        "A15": frozenset(),
        "A16": frozenset(),
        "B1": frozenset(
            {
                ("RecKey.__hash__", "langgraph.pregel._algo:_proc_input"),
                ("RecKey.__hash__", "langgraph.pregel._algo:apply_writes"),
                ("RecKey.__hash__", "langgraph.pregel._checkpoint:channels_from_checkpoint"),
            }
        ),
        "B2": frozenset({("RecName.replace", "uuid:__init__")}),
        "B3": frozenset(
            {
                ("AuthorCompiled.get_graph", "__main__:<module>"),
                ("AuthorCompiled.get_subgraphs", "langgraph.pregel.main:get_graph"),
            }
        ),
        "B4": frozenset(),
        "B5": frozenset(),
        "T": frozenset({("TruthChild.__bool__", "langgraph.pregel.main:get_subgraphs")}),
        "S-step": frozenset({("HeldChild.get_graph", "langgraph.pregel.main:get_graph")}),
        "S-branch": frozenset(),
        "S-assign": frozenset(),
        "S-bound": frozenset(),
        "S-capture": frozenset({("HeldChild.get_graph", "langgraph.pregel.main:get_graph")}),
        "S-configurable": frozenset(),
        "S-author": frozenset(),
        "S-none": frozenset(),
        "S-step own": frozenset(
            {
                ("HeldChild.get_graph", "langchain_core.runnables.base:get_graph"),
                ("Runnable.get_graph", "langchain_core.runnables.base:get_graph"),
                ("RunnableLambda.get_graph", "langchain_core.runnables.base:get_graph"),
                ("RunnableSequence.get_graph", "__main__:<module>"),
            }
        ),
        "S-branch own": frozenset(
            {
                ("HeldChild.get_graph", "langchain_core.runnables.base:get_graph"),
                ("Runnable.get_graph", "langchain_core.runnables.base:get_graph"),
                ("RunnableLambda.get_graph", "langchain_core.runnables.base:get_graph"),
                ("RunnableParallel.get_graph", "__main__:<module>"),
            }
        ),
        "S-assign own": frozenset(
            {
                ("HeldChild.get_graph", "langchain_core.runnables.base:get_graph"),
                ("RunnableAssign.get_graph", "__main__:<module>"),
                ("RunnableParallel.get_graph", "langchain_core.runnables.passthrough:get_graph"),
            }
        ),
        "S-bound own": frozenset(
            {
                ("HeldChild.get_graph", "langchain_core.runnables.base:get_graph"),
                ("RunnableBindingBase.get_graph", "__main__:<module>"),
            }
        ),
        "S-capture own": frozenset(
            {
                ("HeldChild.get_graph", "langchain_core.runnables.base:get_graph"),
                ("RunnableLambda.get_graph", "__main__:<module>"),
            }
        ),
        "S-configurable own": frozenset(
            {
                ("DynamicRunnable.get_graph", "__main__:<module>"),
                ("HeldChild.get_graph", "langchain_core.runnables.base:get_graph"),
                ("Runnable.get_graph", "langchain_core.runnables.base:get_graph"),
                ("RunnableLambda.get_graph", "langchain_core.runnables.base:get_graph"),
                ("RunnableSequence.get_graph", "langchain_core.runnables.configurable:get_graph"),
            }
        ),
        "S-author own": frozenset(
            {
                ("AuthorHolder.get_graph", "__main__:<module>"),
                ("HeldChild.get_graph", "__main__:<module>"),
            }
        ),
        "S-none own": frozenset(
            {
                ("Runnable.get_graph", "langchain_core.runnables.base:get_graph"),
                ("RunnableLambda.get_graph", "langchain_core.runnables.base:get_graph"),
                ("RunnableSequence.get_graph", "__main__:<module>"),
            }
        ),
    },
    (1, 2): {
        "A0": frozenset(),
        "A1": frozenset(
            {
                ("TwoFacedPolicy.key_func", "langgraph.pregel._algo:prepare_single_task"),
                ("author key function", "langgraph.pregel._algo:prepare_single_task"),
            }
        ),
        "A2": frozenset({("Falsy.__bool__", "langgraph.pregel._algo:prepare_single_task")}),
        "A3": frozenset({("Falsy.__bool__", "langgraph.pregel._algo:prepare_single_task")}),
        "A4": frozenset({("ToolsRunnable.tools_by_name", "langgraph.pregel._draw:draw_graph")}),
        "A5": frozenset(
            {("NamedRunnable.get_name", "langchain_core.runnables.graph:node_data_str")}
        ),
        "A6b": frozenset(
            {
                ("RecLabel.__hash__", "langgraph.pregel._draw:draw_graph"),
                ("RecLabel.__ne__", "langgraph.pregel._draw:draw_graph"),
            }
        ),
        "A7": frozenset({("AuthorList.__init__", "langgraph.channels.binop:__init__")}),
        "A8": frozenset(
            {
                ("AuthorMeta.__getitem__", "langgraph.pregel._algo:prepare_single_task"),
                ("AuthorMeta.__getitem__", "langgraph.pregel._draw:draw_graph"),
                ("AuthorMeta.__len__", "langgraph.pregel._algo:prepare_single_task"),
                ("AuthorMeta.__len__", "langgraph.pregel._draw:draw_graph"),
                ("AuthorMeta.keys", "langgraph.pregel._algo:prepare_single_task"),
                ("AuthorMeta.keys", "langgraph.pregel._draw:draw_graph"),
            }
        ),
        "A9a": frozenset(
            {
                ("ArmedList.__iter__", "langgraph._internal._config:merge_configs"),
                ("ArmedList.__len__", "langgraph._internal._config:merge_configs"),
            }
        ),
        "A9b": frozenset({("Armed.__bool__", "langgraph._internal._config:merge_configs")}),
        "A10": frozenset(
            {
                ("AuthorCompiled.get_graph", "langgraph.pregel.main:get_graph"),
                ("AuthorCompiled.get_subgraphs", "langgraph.pregel.main:get_graph"),
            }
        ),
        "A11": frozenset({("author reducer operator", "langgraph.channels.binop:update")}),
        "A12": frozenset(
            {
                ("CallableNode.__getattr__(__name__)", "langgraph.pregel._call:identifier"),
                ("CallableNode.__getattr__(__qualname__)", "langgraph.pregel._call:identifier"),
            }
        ),
        "A13": frozenset({("Falsy.__bool__", "langgraph._internal._runnable:__init__")}),
        "A14": frozenset(),
        "A15": frozenset(),
        "A16": frozenset(),
        "B1": frozenset(
            {
                ("RecKey.__hash__", "langgraph.pregel._algo:_proc_input"),
                ("RecKey.__hash__", "langgraph.pregel._algo:apply_writes"),
                ("RecKey.__hash__", "langgraph.pregel._checkpoint:channels_from_checkpoint"),
            }
        ),
        "B2": frozenset({("RecName.replace", "uuid:__init__")}),
        "B3": frozenset(
            {
                ("AuthorCompiled.get_graph", "__main__:<module>"),
                ("AuthorCompiled.get_subgraphs", "langgraph.pregel.main:get_graph"),
            }
        ),
        "B4": frozenset(),
        "B5": frozenset(),
        "T": frozenset({("TruthChild.__bool__", "langgraph.pregel.main:get_subgraphs")}),
        "S-step": frozenset({("HeldChild.get_graph", "langgraph.pregel.main:get_graph")}),
        "S-branch": frozenset(),
        "S-assign": frozenset(),
        "S-bound": frozenset(),
        "S-capture": frozenset({("HeldChild.get_graph", "langgraph.pregel.main:get_graph")}),
        "S-configurable": frozenset(),
        "S-author": frozenset(),
        "S-none": frozenset(),
        "S-step own": frozenset(
            {
                ("HeldChild.get_graph", "langchain_core.runnables.base:get_graph"),
                ("Runnable.get_graph", "langchain_core.runnables.base:get_graph"),
                ("RunnableLambda.get_graph", "langchain_core.runnables.base:get_graph"),
                ("RunnableSequence.get_graph", "__main__:<module>"),
            }
        ),
        "S-branch own": frozenset(
            {
                ("HeldChild.get_graph", "langchain_core.runnables.base:get_graph"),
                ("Runnable.get_graph", "langchain_core.runnables.base:get_graph"),
                ("RunnableLambda.get_graph", "langchain_core.runnables.base:get_graph"),
                ("RunnableParallel.get_graph", "__main__:<module>"),
            }
        ),
        "S-assign own": frozenset(
            {
                ("HeldChild.get_graph", "langchain_core.runnables.base:get_graph"),
                ("RunnableAssign.get_graph", "__main__:<module>"),
                ("RunnableParallel.get_graph", "langchain_core.runnables.passthrough:get_graph"),
            }
        ),
        "S-bound own": frozenset(
            {
                ("HeldChild.get_graph", "langchain_core.runnables.base:get_graph"),
                ("RunnableBindingBase.get_graph", "__main__:<module>"),
            }
        ),
        "S-capture own": frozenset(
            {
                ("HeldChild.get_graph", "langchain_core.runnables.base:get_graph"),
                ("RunnableLambda.get_graph", "__main__:<module>"),
            }
        ),
        "S-configurable own": frozenset(
            {
                ("DynamicRunnable.get_graph", "__main__:<module>"),
                ("HeldChild.get_graph", "langchain_core.runnables.base:get_graph"),
                ("Runnable.get_graph", "langchain_core.runnables.base:get_graph"),
                ("RunnableLambda.get_graph", "langchain_core.runnables.base:get_graph"),
                ("RunnableSequence.get_graph", "langchain_core.runnables.configurable:get_graph"),
            }
        ),
        "S-author own": frozenset(
            {
                ("AuthorHolder.get_graph", "__main__:<module>"),
                ("HeldChild.get_graph", "__main__:<module>"),
            }
        ),
        "S-none own": frozenset(
            {
                ("Runnable.get_graph", "langchain_core.runnables.base:get_graph"),
                ("RunnableLambda.get_graph", "langchain_core.runnables.base:get_graph"),
                ("RunnableSequence.get_graph", "__main__:<module>"),
            }
        ),
    },
    (1, 3): {
        "A0": frozenset(),
        "A1": frozenset(
            {
                ("TwoFacedPolicy.key_func", "langgraph.pregel._algo:prepare_single_task"),
                ("author key function", "langgraph.pregel._algo:prepare_single_task"),
            }
        ),
        "A10": frozenset(
            {
                ("AuthorCompiled.get_graph", "langgraph.pregel.main:get_graph"),
                ("AuthorCompiled.get_subgraphs", "langgraph.pregel.main:get_graph"),
            }
        ),
        "A11": frozenset({("author reducer operator", "langgraph.channels.binop:update")}),
        "A12": frozenset(
            {
                ("CallableNode.__getattr__(__name__)", "langgraph.pregel._call:identifier"),
                ("CallableNode.__getattr__(__qualname__)", "langgraph.pregel._call:identifier"),
            }
        ),
        "A13": frozenset({("Falsy.__bool__", "langgraph._internal._runnable:__init__")}),
        "A14": frozenset(),
        "A15": frozenset(),
        "A16": frozenset(),
        "A2": frozenset({("Falsy.__bool__", "langgraph.pregel._algo:prepare_single_task")}),
        "A3": frozenset({("Falsy.__bool__", "langgraph.pregel._algo:prepare_single_task")}),
        "A4": frozenset({("ToolsRunnable.tools_by_name", "langgraph.pregel._draw:draw_graph")}),
        "A5": frozenset(
            {("NamedRunnable.get_name", "langchain_core.runnables.graph:node_data_str")}
        ),
        "A6b": frozenset(
            {
                ("RecLabel.__hash__", "langgraph.pregel._draw:draw_graph"),
                ("RecLabel.__ne__", "langgraph.pregel._draw:draw_graph"),
            }
        ),
        "A7": frozenset({("AuthorList.__init__", "langgraph.channels.binop:__init__")}),
        "A8": frozenset(
            {
                ("AuthorMeta.__getitem__", "langgraph.pregel._algo:prepare_single_task"),
                ("AuthorMeta.__getitem__", "langgraph.pregel._draw:draw_graph"),
                ("AuthorMeta.__len__", "langgraph.pregel._algo:prepare_single_task"),
                ("AuthorMeta.__len__", "langgraph.pregel._draw:draw_graph"),
                ("AuthorMeta.keys", "langgraph.pregel._algo:prepare_single_task"),
                ("AuthorMeta.keys", "langgraph.pregel._draw:draw_graph"),
            }
        ),
        "A9a": frozenset(
            {
                ("ArmedList.__iter__", "langgraph._internal._config:merge_configs"),
                ("ArmedList.__len__", "langgraph._internal._config:merge_configs"),
            }
        ),
        "A9b": frozenset({("Armed.__bool__", "langgraph._internal._config:merge_configs")}),
        "B1": frozenset(
            {
                ("RecKey.__hash__", "langgraph.pregel._algo:_proc_input"),
                ("RecKey.__hash__", "langgraph.pregel._algo:apply_writes"),
                ("RecKey.__hash__", "langgraph.pregel._checkpoint:channels_from_checkpoint"),
            }
        ),
        "B2": frozenset({("RecName.replace", "uuid:__init__")}),
        "B3": frozenset(
            {
                ("AuthorCompiled.get_graph", "__main__:<module>"),
                ("AuthorCompiled.get_subgraphs", "langgraph.pregel.main:get_graph"),
            }
        ),
        "B4": frozenset(),
        "B5": frozenset(),
        "S-assign": frozenset(),
        "S-assign own": frozenset(
            {
                ("HeldChild.get_graph", "langchain_core.runnables.base:get_graph"),
                ("RunnableAssign.get_graph", "__main__:<module>"),
                ("RunnableParallel.get_graph", "langchain_core.runnables.passthrough:get_graph"),
            }
        ),
        "S-author": frozenset(),
        "S-author own": frozenset(
            {
                ("AuthorHolder.get_graph", "__main__:<module>"),
                ("HeldChild.get_graph", "__main__:<module>"),
            }
        ),
        "S-bound": frozenset(),
        "S-bound own": frozenset(
            {
                ("HeldChild.get_graph", "langchain_core.runnables.base:get_graph"),
                ("RunnableBindingBase.get_graph", "__main__:<module>"),
            }
        ),
        "S-branch": frozenset(),
        "S-branch own": frozenset(
            {
                ("HeldChild.get_graph", "langchain_core.runnables.base:get_graph"),
                ("Runnable.get_graph", "langchain_core.runnables.base:get_graph"),
                ("RunnableLambda.get_graph", "langchain_core.runnables.base:get_graph"),
                ("RunnableParallel.get_graph", "__main__:<module>"),
            }
        ),
        "S-capture": frozenset({("HeldChild.get_graph", "langgraph.pregel.main:get_graph")}),
        "S-capture own": frozenset(
            {
                ("HeldChild.get_graph", "langchain_core.runnables.base:get_graph"),
                ("RunnableLambda.get_graph", "__main__:<module>"),
            }
        ),
        "S-configurable": frozenset(),
        "S-configurable own": frozenset(
            {
                ("DynamicRunnable.get_graph", "__main__:<module>"),
                ("HeldChild.get_graph", "langchain_core.runnables.base:get_graph"),
                ("Runnable.get_graph", "langchain_core.runnables.base:get_graph"),
                ("RunnableLambda.get_graph", "langchain_core.runnables.base:get_graph"),
                ("RunnableSequence.get_graph", "langchain_core.runnables.configurable:get_graph"),
            }
        ),
        "S-none": frozenset(),
        "S-none own": frozenset(
            {
                ("Runnable.get_graph", "langchain_core.runnables.base:get_graph"),
                ("RunnableLambda.get_graph", "langchain_core.runnables.base:get_graph"),
                ("RunnableSequence.get_graph", "__main__:<module>"),
            }
        ),
        "S-step": frozenset({("HeldChild.get_graph", "langgraph.pregel.main:get_graph")}),
        "S-step own": frozenset(
            {
                ("HeldChild.get_graph", "langchain_core.runnables.base:get_graph"),
                ("Runnable.get_graph", "langchain_core.runnables.base:get_graph"),
                ("RunnableLambda.get_graph", "langchain_core.runnables.base:get_graph"),
                ("RunnableSequence.get_graph", "__main__:<module>"),
            }
        ),
        "T": frozenset({("TruthChild.__bool__", "langgraph.pregel.main:get_subgraphs")}),
    },
}

#: Item (d)'s asked arm: the one outcome per shape and the exact recorder set.
ASKED: dict[tuple[int, int], dict[str, tuple[str, frozenset[tuple[str, str]]]]] = {
    (1, 0): {
        "A0": ("performed", frozenset()),
        "A1": ("declined: the compiled graph binds, at the node", frozenset()),
        "A2": ("declined: the compiled graph binds, at the node", frozenset()),
        "A3": ("declined: the compiled graph holds the node 'a'", frozenset()),
        "A4": ("declined: the compiled graph binds, at the node", frozenset()),
        "A5": ("declined: the compiled graph binds, at the node", frozenset()),
        "A6b": ("declined: the compiled graph declares the routing label", frozenset()),
        "A7": ("declined: the compiled graph holds the reducer channel", frozenset()),
        "A8": ("declined: the compiled graph holds the node 'a'", frozenset()),
        "A9a": ("declined: the compiled graph holds `config` content that", frozenset()),
        "A9b": ("declined: the compiled graph holds `config` content that", frozenset()),
        "A10": ("declined: the subgraph at 'sub' is a tests:AuthorCompiled,", frozenset()),
        "A11": ("declined: the subgraph at 'sub' writes, at the", frozenset()),
        "A12": ("declined: the compiled graph holds the node 'a'", frozenset()),
        "A13": ("performed", frozenset()),
        "A14": ("performed", frozenset()),
        "A15": (DECLINED_FOR_DYNAMIC, frozenset()),
        "A16": ("performed", frozenset()),
        "B1": (
            "declined: the compiled graph holds `channels` that are",
            frozenset(
                {
                    ("RecKey.__hash__", "gebra.extraction.state:_optional_keys"),
                    ("RecKey.__hash__", "gebra.extraction.state:read_state"),
                    ("RecKey.encode", "gebra.extraction.state:_is_serializable"),
                }
            ),
        ),
        "B2": (
            "declined: the compiled graph holds `nodes` that are",
            frozenset(
                {
                    ("RecName.__lt__", "gebra.extraction.builder:_read_contracts"),
                    ("RecName.__lt__", "gebra.extraction.builder:_read_digests"),
                    ("RecName.__lt__", "gebra.extraction.builder:_read_edges"),
                    ("RecName.replace", "gebra.ir.identity:escape_segment"),
                }
            ),
        ),
        "B3": ("declined: the compiled graph is a tests:AuthorCompiled, a", frozenset()),
        "B4": (
            "performed",
            frozenset(
                {
                    ("ClassLiar.__class__", "abc:__instancecheck__"),
                    ("ClassLiar.__class__", "gebra.extraction.contracts:_followable"),
                }
            ),
        ),
        "B5": (
            "performed",
            frozenset({("an annotation expression evaluated", "typing:_evaluate")}),
        ),
        "T": ("declined: the subgraph at 'sub' is a tests:TruthChild,", frozenset()),
        "S-step": ("declined: the subgraph at 'held' is a tests:HeldChild,", frozenset()),
        "S-branch": ("declined: the compiled graph binds, at the node", frozenset()),
        "S-assign": ("declined: the compiled graph binds, at the node", frozenset()),
        "S-bound": ("declined: the compiled graph binds, at the node", frozenset()),
        "S-capture": ("declined: the subgraph at 'held' is a tests:HeldChild,", frozenset()),
        "S-configurable": ("declined: the compiled graph binds, at the node", frozenset()),
        "S-author": ("declined: the compiled graph binds, at the node", frozenset()),
        "S-none": ("declined: the compiled graph binds, at the node", frozenset()),
    },
    (1, 1): {
        "A0": ("performed", frozenset()),
        "A1": ("declined: the compiled graph binds, at the node", frozenset()),
        "A2": ("declined: the compiled graph binds, at the node", frozenset()),
        "A3": ("declined: the compiled graph holds the node 'a'", frozenset()),
        "A4": ("declined: the compiled graph binds, at the node", frozenset()),
        "A5": ("declined: the compiled graph binds, at the node", frozenset()),
        "A6b": ("declined: the compiled graph declares the routing label", frozenset()),
        "A7": ("declined: the compiled graph holds the reducer channel", frozenset()),
        "A8": ("declined: the compiled graph holds the node 'a'", frozenset()),
        "A9a": ("declined: the compiled graph holds `config` content that", frozenset()),
        "A9b": ("declined: the compiled graph holds `config` content that", frozenset()),
        "A10": ("declined: the subgraph at 'sub' is a tests:AuthorCompiled,", frozenset()),
        "A11": ("declined: the subgraph at 'sub' writes, at the", frozenset()),
        "A12": ("declined: the compiled graph holds the node 'a'", frozenset()),
        "A13": ("performed", frozenset()),
        "A14": ("performed", frozenset()),
        "A15": (DECLINED_FOR_DYNAMIC, frozenset()),
        "A16": ("performed", frozenset()),
        "B1": (
            "declined: the compiled graph holds `channels` that are",
            frozenset(
                {
                    ("RecKey.__hash__", "gebra.extraction.state:_optional_keys"),
                    ("RecKey.__hash__", "gebra.extraction.state:read_state"),
                    ("RecKey.encode", "gebra.extraction.state:_is_serializable"),
                }
            ),
        ),
        "B2": (
            "declined: the compiled graph holds `nodes` that are",
            frozenset(
                {
                    ("RecName.__lt__", "gebra.extraction.builder:_read_contracts"),
                    ("RecName.__lt__", "gebra.extraction.builder:_read_digests"),
                    ("RecName.__lt__", "gebra.extraction.builder:_read_edges"),
                    ("RecName.replace", "gebra.ir.identity:escape_segment"),
                }
            ),
        ),
        "B3": ("declined: the compiled graph is a tests:AuthorCompiled, a", frozenset()),
        "B4": (
            "performed",
            frozenset(
                {
                    ("ClassLiar.__class__", "abc:__instancecheck__"),
                    ("ClassLiar.__class__", "gebra.extraction.contracts:_followable"),
                }
            ),
        ),
        "B5": (
            "performed",
            frozenset({("an annotation expression evaluated", "typing:_evaluate")}),
        ),
        "T": ("declined: the subgraph at 'sub' is a tests:TruthChild,", frozenset()),
        "S-step": ("declined: the subgraph at 'held' is a tests:HeldChild,", frozenset()),
        "S-branch": ("declined: the compiled graph binds, at the node", frozenset()),
        "S-assign": ("declined: the compiled graph binds, at the node", frozenset()),
        "S-bound": ("declined: the compiled graph binds, at the node", frozenset()),
        "S-capture": ("declined: the subgraph at 'held' is a tests:HeldChild,", frozenset()),
        "S-configurable": ("declined: the compiled graph binds, at the node", frozenset()),
        "S-author": ("declined: the compiled graph binds, at the node", frozenset()),
        "S-none": ("declined: the compiled graph binds, at the node", frozenset()),
    },
    (1, 2): {
        "A0": ("performed", frozenset()),
        "A1": ("declined: the compiled graph binds, at the node", frozenset()),
        "A2": ("declined: the compiled graph binds, at the node", frozenset()),
        "A3": ("declined: the compiled graph holds the node 'a'", frozenset()),
        "A4": ("declined: the compiled graph binds, at the node", frozenset()),
        "A5": ("declined: the compiled graph binds, at the node", frozenset()),
        "A6b": ("declined: the compiled graph declares the routing label", frozenset()),
        "A7": ("declined: the compiled graph holds the reducer channel", frozenset()),
        "A8": ("declined: the compiled graph holds the node 'a'", frozenset()),
        "A9a": ("declined: the compiled graph holds `config` content that", frozenset()),
        "A9b": ("declined: the compiled graph holds `config` content that", frozenset()),
        "A10": ("declined: the subgraph at 'sub' is a tests:AuthorCompiled,", frozenset()),
        "A11": ("declined: the subgraph at 'sub' writes, at the", frozenset()),
        "A12": ("declined: the compiled graph holds the node 'a'", frozenset()),
        "A13": ("declined: the compiled graph holds the node 'a'", frozenset()),
        "A14": ("performed", frozenset()),
        "A15": (DECLINED_FOR_DYNAMIC, frozenset()),
        "A16": ("performed", frozenset()),
        "B1": (
            "declined: the compiled graph holds `channels` that are",
            frozenset(
                {
                    ("RecKey.__hash__", "gebra.extraction.state:_optional_keys"),
                    ("RecKey.__hash__", "gebra.extraction.state:read_state"),
                    ("RecKey.encode", "gebra.extraction.state:_is_serializable"),
                }
            ),
        ),
        "B2": (
            "declined: the compiled graph holds `nodes` that are",
            frozenset(
                {
                    ("RecName.__lt__", "gebra.extraction.builder:_read_contracts"),
                    ("RecName.__lt__", "gebra.extraction.builder:_read_digests"),
                    ("RecName.__lt__", "gebra.extraction.builder:_read_edges"),
                    ("RecName.__lt__", "gebra.extraction.compiled:_folded_defaults"),
                    ("RecName.replace", "gebra.ir.identity:escape_segment"),
                }
            ),
        ),
        "B3": ("declined: the compiled graph is a tests:AuthorCompiled, a", frozenset()),
        "B4": (
            "performed",
            frozenset(
                {
                    ("ClassLiar.__class__", "abc:__instancecheck__"),
                    ("ClassLiar.__class__", "gebra.extraction.contracts:_followable"),
                }
            ),
        ),
        "B5": (
            "performed",
            frozenset({("an annotation expression evaluated", "typing:_evaluate")}),
        ),
        "T": ("declined: the subgraph at 'sub' is a tests:TruthChild,", frozenset()),
        "S-step": ("declined: the subgraph at 'held' is a tests:HeldChild,", frozenset()),
        "S-branch": ("declined: the compiled graph binds, at the node", frozenset()),
        "S-assign": ("declined: the compiled graph binds, at the node", frozenset()),
        "S-bound": ("declined: the compiled graph binds, at the node", frozenset()),
        "S-capture": ("declined: the subgraph at 'held' is a tests:HeldChild,", frozenset()),
        "S-configurable": ("declined: the compiled graph binds, at the node", frozenset()),
        "S-author": ("declined: the compiled graph binds, at the node", frozenset()),
        "S-none": ("declined: the compiled graph binds, at the node", frozenset()),
    },
    (1, 3): {
        "A0": ("performed", frozenset()),
        "A1": ("declined: the compiled graph binds, at the node", frozenset()),
        "A10": ("declined: the subgraph at 'sub' is a tests:AuthorCompiled,", frozenset()),
        "A11": ("declined: the subgraph at 'sub' writes, at the", frozenset()),
        "A12": ("declined: the compiled graph holds the node 'a'", frozenset()),
        "A13": ("declined: the compiled graph holds the node 'a'", frozenset()),
        "A14": ("performed", frozenset()),
        "A15": ("declined: the document carries a `kind: dynamic` edge", frozenset()),
        "A16": ("performed", frozenset()),
        "A2": ("declined: the compiled graph binds, at the node", frozenset()),
        "A3": ("declined: the compiled graph holds the node 'a'", frozenset()),
        "A4": ("declined: the compiled graph binds, at the node", frozenset()),
        "A5": ("declined: the compiled graph binds, at the node", frozenset()),
        "A6b": ("declined: the compiled graph declares the routing label", frozenset()),
        "A7": ("declined: the compiled graph holds the reducer channel", frozenset()),
        "A8": ("declined: the compiled graph holds the node 'a'", frozenset()),
        "A9a": ("declined: the compiled graph holds `config` content that", frozenset()),
        "A9b": ("declined: the compiled graph holds `config` content that", frozenset()),
        "B1": (
            "declined: the compiled graph holds `channels` that are",
            frozenset(
                {
                    ("RecKey.__hash__", "gebra.extraction.state:_optional_keys"),
                    ("RecKey.__hash__", "gebra.extraction.state:read_state"),
                    ("RecKey.encode", "gebra.extraction.state:_is_serializable"),
                }
            ),
        ),
        "B2": (
            "declined: the compiled graph holds `nodes` that are",
            frozenset(
                {
                    ("RecName.__lt__", "gebra.extraction.builder:_read_contracts"),
                    ("RecName.__lt__", "gebra.extraction.builder:_read_digests"),
                    ("RecName.__lt__", "gebra.extraction.builder:_read_edges"),
                    ("RecName.__lt__", "gebra.extraction.compiled:_folded_defaults"),
                    ("RecName.replace", "gebra.ir.identity:escape_segment"),
                }
            ),
        ),
        "B3": ("declined: the compiled graph is a tests:AuthorCompiled, a", frozenset()),
        "B4": (
            "performed",
            frozenset(
                {
                    ("ClassLiar.__class__", "abc:__instancecheck__"),
                    ("ClassLiar.__class__", "gebra.extraction.contracts:_followable"),
                }
            ),
        ),
        "B5": (
            "performed",
            frozenset({("an annotation expression evaluated", "typing:_evaluate")}),
        ),
        "S-assign": ("declined: the compiled graph binds, at the node", frozenset()),
        "S-author": ("declined: the compiled graph binds, at the node", frozenset()),
        "S-bound": ("declined: the compiled graph binds, at the node", frozenset()),
        "S-branch": ("declined: the compiled graph binds, at the node", frozenset()),
        "S-capture": ("declined: the subgraph at 'held' is a tests:HeldChild,", frozenset()),
        "S-configurable": ("declined: the compiled graph binds, at the node", frozenset()),
        "S-none": ("declined: the compiled graph binds, at the node", frozenset()),
        "S-step": ("declined: the subgraph at 'held' is a tests:HeldChild,", frozenset()),
        "T": ("declined: the subgraph at 'sub' is a tests:TruthChild,", frozenset()),
    },
}
