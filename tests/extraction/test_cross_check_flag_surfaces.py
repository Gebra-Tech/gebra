"""The CLI's and the pytest plugin's cross-check flag (DEC-47 §3.2, §3.4; §4 item (h); EX-43).

DEC-47 gives the CLI's verbs that hand a live object to ``gebra.extract()`` — ``verify``,
``snapshot`` and ``diff`` — the flag ``--cross-check``, and the pytest plugin the flag
``--gebra-cross-check``, both off by default; ``gebra.snapshot.snapshot()`` keeps the library's
default and has none. Without its flag a surface takes the library's default: on a compiled graph
with a builder no ``get_graph()`` and no gate entered for a drawing, the record not requested.
With it, every extraction the surface makes asks for the cross-check, which is taken behind the
gate, and the run shows whether the comparison was performed or declined — on the CLI's stderr
for each extraction whose envelope carries a cross-check record, and in the plugin's closing
report once per target block or item — in one ``cross-check:`` line rendered from the record
alone, never in the run report, and moves no exit code.

Every arm runs inside the compiled path's guarded child (``tests/extraction/test_compiled.py``'s
``_TRIPWIRE``, item (j)): the targets are built in its prelude, before it takes
``StateGraph.compile`` away and arms ``Runnable.invoke`` and the sockets, and
:func:`tests.sample_workflows.cross_check_surfaces.run` then runs each surface without and with
its flag and reports. Item (k) for this module: the surfaces extract in that child, which the
``drawing_gate_tripwire`` marker cannot count, so the child counts the builder-primary extraction
and the gate itself, and each flagged arm here asserts the gate entered once for each
builder-primary extraction and the record its own extraction returned — ``requested`` true and
``performed`` true or ``declined`` the gate's own reason — and its outcome line; each unflagged arm
asserts ``requested`` false and no gate entered for a drawing. The in-process tests of the flags'
own entry points are ``tests/cli/test_cross_check_flag.py`` and
``tests/plugin/test_cross_check_flag.py``.
"""

from __future__ import annotations

import json
from typing import Any

import pytest

from tests.extraction.test_compiled import _run_guarded
from tests.sample_workflows import cross_check_surfaces as xcs

_PRELUDE = "import tests.sample_workflows.cross_check_surfaces as xcs\nxcs.build()\n"
_PROBE = "import json as _json\nprint('XS-REPORT ' + _json.dumps(xcs.run()))\n"
_TAG = "XS-REPORT "

#: Not requested: what an extraction without the flag records (DEC-47 §3.3).
NOT_REQUESTED: dict[str, Any] = {
    "requested": False,
    "performed": False,
    "declined": None,
    "xray": True,
}
#: Asked and compared.
PERFORMED: dict[str, Any] = {"requested": True, "performed": True, "declined": None, "xray": True}
#: Asked and declined by the gate — its own reason's first seven words.
DECLINED: dict[str, Any] = {
    "requested": True,
    "performed": False,
    "declined": "the compiled graph binds the user-defined channel",
    "xray": True,
}
#: The outcome line of a flagged run whose comparison ran (DEC-47 §3.4).
PERFORMED_LINE = (
    "cross-check: requested and performed — LangGraph's drawing was compared with the builder's "
    "reading"
)
#: How a flagged run whose cross-check the gate declined opens its outcome line.
DECLINED_LINE = "cross-check: requested and declined — the compiled graph binds the user-defined"

#: Each target with a cross-check record: the record a flagged extraction returns, its line.
FLAGGED: dict[str, tuple[dict[str, Any], str]] = {
    "PERFORMED": (PERFORMED, PERFORMED_LINE),
    "DECLINED": (DECLINED, DECLINED_LINE),
    "DIVERGENT": (PERFORMED, PERFORMED_LINE),
}

#: The surfaces of item (h), each with the label stem of its arms in the child's report.
SURFACES = (
    "cli verify {name} {tag}",
    "cli verify {name} {tag} strict",
    "cli verify import {name} {tag}",
    "cli snapshot {name} {tag}",
    "cli snapshot import {name} {tag}",
    "plugin verify_target {name} {tag}",
    "plugin verify_target {name} {tag} strict",
    "plugin resolve_ir {name} {tag}",
    "plugin check_freshness {name} {tag}",
)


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
    assert found["tripped"] == [], found["tripped"]
    # The armed-channel graph's and the builderless Pregel's node bodies record into
    # sentinel_graph.TRIPPED as their SentinelExecutedError is constructed: none was.
    assert found["sentinels"] == [], found["sentinels"]
    assert not any(arm.get("tripped") for arm in found["arms"].values())
    return found


def _arm(report: dict[str, Any], label: str) -> dict[str, Any]:
    found: dict[str, Any] = report["arms"][label]
    assert found["error"] is None, (label, found)
    return found


# ── (h): without the flag, no drawing; with it, the gate entered once per extraction ───────────


@pytest.mark.parametrize("name", xcs.WITH_RECORD)
@pytest.mark.parametrize("surface", SURFACES)
def test_a_surface_run_without_its_flag_takes_no_drawing(
    report: dict[str, Any], surface: str, name: str
) -> None:
    """Item (h), unflagged: builder-primary extractions made, no gate entered for a drawing, no
    drawing, no ``get_graph()``; each record says not requested, and no outcome line is shown."""
    found = _arm(report, surface.format(name=name, tag="plain"))
    builder_primary, *rest = found["counts"]

    assert builder_primary == found["extractions"] >= 1, found
    assert rest == [0, 0, 0, 0], found["counts"]
    assert found["asked"] == [False] * found["extractions"], found["asked"]
    assert found["records"] == [NOT_REQUESTED] * found["extractions"], found["records"]
    assert found.get("cross_check_lines", []) == [], found["cross_check_lines"]
    assert found.get("line") is None, found


@pytest.mark.parametrize("name", xcs.WITH_RECORD)
@pytest.mark.parametrize("surface", SURFACES)
def test_a_surface_run_with_its_flag_enters_the_gate_once_per_extraction(
    report: dict[str, Any], surface: str, name: str
) -> None:
    """Item (h), flagged, and item (k) counted in the child: each extraction asked, each a
    builder-primary extraction that entered the gate for its drawing exactly once, each record
    requested and performed or declined with the gate's own reason. Red with the flag removed."""
    found = _arm(report, surface.format(name=name, tag="flag"))
    record, _ = FLAGGED[name]
    builder_primary, inside, outside, drawings, get_graph = found["counts"]

    assert builder_primary == inside == found["extractions"] >= 1, found["counts"]
    assert outside == 0, found["counts"]
    assert found["asked"] == [True] * found["extractions"], found["asked"]
    assert found["records"] == [record] * found["extractions"], found["records"]
    # The gate's control: where it admitted, one drawing per extraction and get_graph() called;
    # where it declined, none.
    if record["performed"]:
        assert drawings == found["extractions"] and get_graph >= 1, found["counts"]
    else:
        assert drawings == get_graph == 0, found["counts"]


@pytest.mark.parametrize("name", xcs.WITH_RECORD)
@pytest.mark.parametrize(
    "surface",
    [
        "cli verify {name} {tag}",
        "cli verify {name} {tag} strict",
        "cli verify import {name} {tag}",
        "cli snapshot {name} {tag}",
        "cli snapshot import {name} {tag}",
        "plugin verify_target {name} {tag}",
        "plugin verify_target {name} {tag} strict",
    ],
)
def test_a_flagged_run_shows_its_outcome_line_on_its_stream(
    report: dict[str, Any], surface: str, name: str
) -> None:
    """DEC-47 §3.4: on the CLI's stderr and in the plugin's closing block, one ``cross-check:``
    line for the extraction — performed, or declined with the record's reason."""
    found = _arm(report, surface.format(name=name, tag="flag"))
    _, line = FLAGGED[name]

    assert len(found["cross_check_lines"]) == 1, found["cross_check_lines"]
    assert found["cross_check_lines"][0].startswith(line), found["cross_check_lines"]


@pytest.mark.parametrize("name", xcs.WITH_RECORD)
def test_gebra_graphs_extraction_records_the_same_line(report: dict[str, Any], name: str) -> None:
    """``gebra_graph`` (and the freshness marker) resolve through ``resolve_ir``; the line the
    plugin records for its closing report is rendered from that extraction's record."""
    _, line = FLAGGED[name]

    assert _arm(report, f"plugin resolve_ir {name} flag")["line"].startswith(line)
    assert _arm(report, f"plugin resolve_ir {name} plain")["line"] is None


def test_a_declined_and_a_compared_silent_flagged_run_differ_on_the_stream(
    report: dict[str, Any],
) -> None:
    """Item (h)'s last clause: a flagged run whose cross-check is declined and a flagged run
    compared and silent — no divergence warned — differ on the stream §3.4 names; unflagged, the
    two runs show nothing of the cross-check."""
    for stem in ("cli verify {name} {tag}", "plugin verify_target {name} {tag}"):
        declined = _arm(report, stem.format(name="DECLINED", tag="flag"))
        compared = _arm(report, stem.format(name="PERFORMED", tag="flag"))

        assert "builder-compiled-divergence" not in compared["warning_codes"], compared
        assert compared["cross_check_lines"] == [PERFORMED_LINE], compared["cross_check_lines"]
        assert declined["cross_check_lines"][0].startswith(DECLINED_LINE), declined
        assert declined["cross_check_lines"] != compared["cross_check_lines"]
        for name in ("DECLINED", "PERFORMED"):
            assert _arm(report, stem.format(name=name, tag="plain"))["cross_check_lines"] == []


def test_a_flagged_comparison_that_diverges_warns_beside_its_line(report: dict[str, Any]) -> None:
    """The divergence is the extraction's warning, shown as before; the outcome line beside it
    says only that the comparison ran."""
    flagged = _arm(report, "cli verify DIVERGENT flag")
    plain = _arm(report, "cli verify DIVERGENT plain")

    assert "builder-compiled-divergence" in flagged["warning_codes"], flagged["warning_codes"]
    assert "builder-compiled-divergence" not in plain["warning_codes"], plain["warning_codes"]
    assert flagged["cross_check_lines"] == [PERFORMED_LINE], flagged["cross_check_lines"]


def test_diff_asks_on_every_import_side_and_names_each(report: dict[str, Any]) -> None:
    """``gebra diff --cross-check``: each import-reference side asks, entering the gate once, and
    its line names the side; a builder side carries no record and gets no line."""
    flagged = _arm(report, "cli diff PERFORMED DECLINED flag")
    plain = _arm(report, "cli diff PERFORMED DECLINED plain")

    assert flagged["counts"][:3] == [2, 2, 0], flagged["counts"]
    assert flagged["records"] == [PERFORMED, DECLINED], flagged["records"]
    assert flagged["cross_check_lines"][0] == PERFORMED_LINE.replace(
        "cross-check:", "cross-check (BEFORE):"
    )
    assert flagged["cross_check_lines"][1].startswith(
        DECLINED_LINE.replace("cross-check:", "cross-check (AFTER):")
    )
    assert plain["counts"] == [2, 0, 0, 0, 0], plain["counts"]
    assert plain["records"] == [NOT_REQUESTED, NOT_REQUESTED]
    assert plain["cross_check_lines"] == []

    one_side = _arm(report, "cli diff BUILDER DIVERGENT flag")
    assert one_side["records"] == [None, PERFORMED], one_side["records"]
    assert one_side["counts"][:3] == [1, 1, 0], one_side["counts"]
    assert one_side["cross_check_lines"] == [
        PERFORMED_LINE.replace("cross-check:", "cross-check (AFTER):")
    ]
    assert _arm(report, "cli diff BUILDER DIVERGENT plain")["cross_check_lines"] == []
    assert flagged["exit"] == plain["exit"] == 0


def test_snapshot_function_takes_the_librarys_default(report: dict[str, Any]) -> None:
    """Item (h): ``gebra.snapshot.snapshot()`` calls no ``get_graph()`` and enters no gate for a
    drawing — it has no flag and keeps the library's default (DEC-47 §3.2)."""
    found = _arm(report, "snapshot() PERFORMED")

    assert found["counts"] == [1, 0, 0, 0, 0], found["counts"]
    assert found["records"] == [NOT_REQUESTED], found["records"]


# ── a flagged run on a target that carries no record shows no line ─────────────────────────────


@pytest.mark.parametrize("name", xcs.WITHOUT_RECORD)
@pytest.mark.parametrize("surface", SURFACES)
def test_a_target_with_no_cross_check_record_shows_no_line_flagged_or_not(
    report: dict[str, Any], surface: str, name: str
) -> None:
    """A builder, a compiled graph with no builder and an LCEL fragment carry no record, so a
    flagged run on one shows no line; the builderless graph's drawing is its only surface and
    enters the gate outside any builder-primary extraction in both arms (DEC-47 §3.2)."""
    for tag in ("plain", "flag"):
        found = _arm(report, surface.format(name=name, tag=tag))

        assert found["records"] == [None] * found["extractions"], found["records"]
        assert found.get("cross_check_lines", []) == [], found["cross_check_lines"]
        assert found.get("line") is None, found
        assert found["counts"][:2] == [0, 0], found["counts"]
        if name == "BUILDERLESS":
            assert found["counts"][2] == found["extractions"] >= 1, found["counts"]
        else:
            assert found["counts"] == [0, 0, 0, 0, 0], found["counts"]


# ── items (i) and (j): the document, the exit code and the report, with and without the flag ──


def test_the_document_is_the_same_with_and_without_the_flag(report: dict[str, Any]) -> None:
    """Item (i) for (h)'s shapes: the IR, ``graph_version`` and the envelope outside the
    cross-check record and its divergence warnings are equal, surface by surface."""
    compared = {label: equal for label, equal in report["equal"].items() if equal is not None}
    flagged = {label for label in report["arms"] if " flag" in label}

    # Every flagged arm, each against its unflagged twin: nine surfaces over six targets, two
    # diffs and the one-store snapshot.
    assert set(compared) == flagged and len(flagged) == 57, sorted(flagged - set(compared))
    assert all(equal == [True, True, True] for equal in compared.values()), compared


@pytest.mark.parametrize("name", (*xcs.WITH_RECORD, *xcs.WITHOUT_RECORD))
@pytest.mark.parametrize("surface", ["cli verify", "plugin verify_target"])
@pytest.mark.parametrize("strict", ["", " strict"])
def test_the_exit_code_and_the_report_are_the_same_with_and_without_the_flag(
    report: dict[str, Any], surface: str, name: str, strict: str
) -> None:
    """DEC-47 §3.4, §5 rows D and D2: the exit code, and the run report outside its
    ``builder-compiled-divergence`` notes, are equal with and without the flag, with and without
    the strict flag or policy."""
    plain = _arm(report, f"{surface} {name} plain{strict}")
    flagged = _arm(report, f"{surface} {name} flag{strict}")

    assert flagged["exit"] == plain["exit"], (plain["exit"], flagged["exit"])
    assert flagged["report"] == plain["report"]


def test_what_snapshot_records_does_not_move_with_the_flag(report: dict[str, Any]) -> None:
    """``gebra snapshot --quiet`` into one store, without the flag and then with it: the first
    run records a version and prints its label, the second records nothing and prints nothing —
    the content is already held — so the flag moved nothing the store holds."""
    first = _arm(report, "cli snapshot PERFORMED into one store plain")
    second = _arm(report, "cli snapshot PERFORMED into one store flag")

    assert (first["exit"], second["exit"]) == (0, 0)
    assert first["stdout"] == "1.0.0.0\n" and second["stdout"] == "", (first, second)
    assert second["records"] == [PERFORMED] and second["cross_check_lines"] == [PERFORMED_LINE]


# ── the outcome line is rendered from the envelope's record alone ──────────────────────────────


def test_nothing_is_recorded_after_an_extraction_has_returned(report: dict[str, Any]) -> None:
    """EX-41's box beside DEC-47 §4's items: on every arm — flagged included, where the gate for a
    drawing is entered once for each extraction — no gate, drawing, ``get_graph()`` or
    ``get_subgraphs()`` happens outside an extraction, and no recorder of the targets fires after
    the last extraction has returned, nor between two extractions of one run (``gebra diff``), so
    the line a flagged run shows is rendered from the record and re-derives nothing from the
    object."""
    arms = report["arms"]
    flagged = [label for label in arms if " flag" in label]

    assert len(flagged) == 57, flagged
    for label, found in arms.items():
        assert found["outside"] == [], (label, found["outside"])
        assert found["ledgers_grew_after_return"] in (False, None), label
        assert found["ledgers_grew_between_extractions"] is False, label


def test_the_after_the_extraction_checks_see_what_they_look_for(report: dict[str, Any]) -> None:
    """Their armed controls, under the same wrappers: the target drawn after ``extract()`` has
    returned is seen outside the extraction, and a target ledger written after one extraction,
    or between two, is seen grown — ``sentinel_graph.TRIPPED`` among them, written by constructing
    a ``SentinelExecutedError`` as a node body would, with nothing raised and nothing run."""
    controls = report["controls"]

    assert "get_graph" in controls["a drawing after extract() returned"], controls
    assert controls["a recorder after extract() returned"] is True, controls
    assert controls["a recorder between two extractions"] is True, controls
    assert controls["a sentinel after extract() returned"] is True, controls
