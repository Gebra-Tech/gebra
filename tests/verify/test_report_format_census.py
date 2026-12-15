"""The run report's members since the last release, held to REPORT-FORMAT-SPEC §1.6 (card CLI-25).

DEC-35 §3.3 rules one ``report_format`` MINOR per release, whose amendment-log row "lists every
member, kind, subtype and condition ID the release added". This module holds that row to a
census rather than to memory. ``run_report_schema_v0_2_0.json``, beside it, is the JSON schema of
the run-report model family — :class:`~gebra.verify.RunReport` and every model it reaches, in
pydantic's validation mode with each prose ``description`` removed — as the ``v0.2.0`` release's
sources compute it, written by CLI-25 from the tag's tree. The tests compute the same schema from
this build, list every difference member by member, and require each to be one the release's row
names. A later landing of the release that adds, removes or retypes a member, or widens a
literal, fails here until it appends the member to the row, to :data:`MOVED` and to
:data:`NAMED_AS` — DEC-35 §3.3's route for a landing after the first. The baseline is the last
release's: the landing that opens a later release's row puts the schema of the release before it
in its place, as a file of its own, and starts :data:`MOVED`, :data:`NAMED_AS` and
:data:`RELEASE_ROW` over.

The schema is what a JSON Schema consumer validates against; a consumer built on these models also
runs their validators — IR-SPEC §5's node-id grammar, the present-iff rules — which these models'
JSON schema does not carry and this census does not see. The node-id grammar moved in this release as well, and
:func:`test_the_node_id_grammar_s_move_is_recorded_on_the_row` holds the row to it. Pydantic's
serialization-mode schema of these models says nothing (the run report's own serializer makes it
``{}``), so it is not used. Prose is set aside because a schema carries the models' docstrings as
descriptions, which no report carries.

The baseline was computed with pydantic 2.14.3, and the live schema measured the same under the
matrix's other pins, 2.13.4 and 2.14.4. Should a later pydantic render the schema differently, the
census shows rendering rather than members: regenerate the baseline from the tag under that
pydantic — the tag's ``src/`` extracted beside the checkout (``git archive v0.2.0 src``), and
``RunReport.model_json_schema(mode="validation")`` computed with it first on the path and passed
through :func:`_without_prose`.

Nothing here builds or runs a workflow or opens a socket, and nothing imports langgraph
(``tests/verify/test_base.py`` holds the import closure of ``gebra.verify`` free of it) (WA-07):
the tests read one JSON file, one markdown file and the report goldens, compute ``RunReport``'s
JSON schema, validate the goldens and three notes through the models, and parse §1.2's stub with
``ast`` without running it.
"""

from __future__ import annotations

import ast
import json
from pathlib import Path
from typing import Any, Final, get_args

import pytest
from pydantic import ValidationError

from gebra.ir import IR_VERSIONS, IrVersion
from gebra.ir.identity import SYNTHETIC_KINDS
from gebra.verify import REPORT_FORMAT, ExtractionNote, RunReport

REPO_ROOT: Final = Path(__file__).resolve().parents[2]
SPEC_PATH: Final = REPO_ROOT / "docs" / "specs" / "REPORT-FORMAT-SPEC.md"
BASELINE_PATH: Final = Path(__file__).with_name("run_report_schema_v0_2_0.json")
JSON_GOLDENS: Final = REPO_ROOT / "tests" / "report" / "goldens" / "json"

#: The release the baseline is, and the stamp its reports carry.
BASELINE_RELEASE: Final = "0.2.0"
BASELINE_FORMAT: Final = "1.4"

#: Every difference between the baseline and this build: the schema path, the value at the
#: baseline and the value now. REPORT-FORMAT-SPEC §1.6's ``1.5`` row names each.
MOVED: Final[dict[str, tuple[Any, Any]]] = {
    "/properties/report_format/const": ("1.4", "1.5"),
    "/$defs/Subject/properties/ir_version/enum": (["1.0", "1.1"], ["1.0", "1.1", "1.2"]),
}

#: How the release's row names the member each difference moves.
NAMED_AS: Final[dict[str, str]] = {
    "/properties/report_format/const": "the `report_format` literal itself",
    "/$defs/Subject/properties/ir_version/enum": '`subject.ir_version` admits `"1.2"`',
}

#: The row each landing of the release appends to.
RELEASE_ROW: Final = "1.5"

_ABSENT: Final = object()


def _without_prose(node: Any) -> Any:
    """A JSON schema with every prose ``description`` removed — members, types and defaults kept.

    Only a ``description`` whose value is text goes: a model field of that name would be an
    object under ``properties`` and stays, so the census would see it move.
    """
    if isinstance(node, dict):
        return {
            key: _without_prose(value)
            for key, value in node.items()
            if not (key == "description" and isinstance(value, str))
        }
    if isinstance(node, list):
        return [_without_prose(value) for value in node]
    return node


def _differences(old: Any, new: Any, path: str = "") -> dict[str, tuple[Any, Any]]:
    """Every place the two schemas differ, by path; an absent side is :data:`_ABSENT`.

    Objects are walked key by key and lists of one length item by item; anything else — a
    scalar, or two lists of different lengths (an enumeration that widened) — differs whole.
    """
    if isinstance(old, dict) and isinstance(new, dict):
        found: dict[str, tuple[Any, Any]] = {}
        for key in sorted(set(old) | set(new)):
            found.update(
                _differences(old.get(key, _ABSENT), new.get(key, _ABSENT), f"{path}/{key}")
            )
        return found
    if isinstance(old, list) and isinstance(new, list) and len(old) == len(new):
        found = {}
        for index, (before, after) in enumerate(zip(old, new, strict=True)):
            found.update(_differences(before, after, f"{path}[{index}]"))
        return found
    return {} if old == new else {path: (old, new)}


@pytest.fixture(scope="module")
def baseline() -> dict[str, Any]:
    document: dict[str, Any] = json.loads(BASELINE_PATH.read_text(encoding="utf-8"))
    return document


@pytest.fixture(scope="module")
def spec_text() -> str:
    return SPEC_PATH.read_text(encoding="utf-8")


def _row(spec_text: str, version: str) -> str:
    """One §1.6 amendment-log row, whitespace folded."""
    lines = [line for line in spec_text.splitlines() if line.startswith(f"| `{version}` |")]
    assert len(lines) == 1, f"§1.6 carries {len(lines)} rows for {version}"
    return " ".join(lines[0].split())


# ── The census ───────────────────────────────────────────────────────────────────────────


def test_the_baseline_is_the_last_release_s_schema(baseline: dict[str, Any]) -> None:
    """The stored schema is ``0.2.0``'s, stamped ``1.4``, and shaped as this build's is."""
    assert (baseline["release"], baseline["report_format"]) == (BASELINE_RELEASE, BASELINE_FORMAT)
    assert "v0.2.0" in baseline["about"]
    schema = baseline["schema"]
    assert schema["title"] == "RunReport"
    assert schema["properties"]["report_format"] == {
        "const": BASELINE_FORMAT,
        "title": "Report Format",
        "type": "string",
    }
    assert len(schema["$defs"]) == 44  # the family as 0.2.0 has it: the models RunReport reaches
    assert _differences(schema, _without_prose(schema)) == {}  # stored without its prose


def test_every_member_the_release_moved_is_one_its_row_names(
    baseline: dict[str, Any], spec_text: str
) -> None:
    """DEC-35 §3.3, by census: what differs from ``0.2.0``'s schema is :data:`MOVED`, and the
    release's row names every member in it — nothing added, removed or retyped beside them."""
    assert REPORT_FORMAT == RELEASE_ROW, (
        "this build writes a later report_format than the census's release row: this landing "
        "opens a later release's row, so re-base — the last release's schema as the baseline, "
        "with MOVED, NAMED_AS and RELEASE_ROW started over (see the module docstring)"
    )
    now = _without_prose(RunReport.model_json_schema())
    assert _differences(baseline["schema"], now) == MOVED, (
        "the run report's schema moved where REPORT-FORMAT-SPEC §1.6's release row does not say: "
        "append the member to the row, to MOVED and to NAMED_AS (DEC-35 §3.3) — or, if the "
        "difference is how a newer pydantic renders the schema, regenerate the baseline (see the "
        "module docstring)"
    )
    assert set(NAMED_AS) == set(MOVED)
    row = _row(spec_text, RELEASE_ROW)
    for path, (before, after) in MOVED.items():
        assert NAMED_AS[path] in row, path
        if isinstance(before, list) and isinstance(after, list):  # an enumeration that widened
            for token in (token for token in after if token not in before):
                assert f'`"{token}"`' in row, (path, token)


def test_the_moved_members_are_the_live_models(baseline: dict[str, Any]) -> None:
    """:data:`MOVED` is read off the models, not restated: the stamp is :data:`REPORT_FORMAT`
    and the subject's stamps are the IR models' :data:`~gebra.ir.IR_VERSIONS`."""
    assert MOVED["/properties/report_format/const"] == (BASELINE_FORMAT, REPORT_FORMAT)
    before, after = MOVED["/$defs/Subject/properties/ir_version/enum"]
    assert after == list(IR_VERSIONS) == list(get_args(IrVersion))
    subject = baseline["schema"]["$defs"]["Subject"]["properties"]["ir_version"]
    assert subject["enum"] == before


#: The synthetic ``kind`` tokens IR-SPEC §5.2 gained at the 1.2 event (DEC-40), and the seven it
#: had at ``0.2.0`` — the move in a validator the census above cannot see.
GAINED_KINDS: Final = frozenset({"assign", "each", "leaf"})
KINDS_AT_BASELINE: Final = frozenset(
    {"seq", "map", "branch", "lambda", "retry", "fallback", "bind"}
)


def test_the_node_id_grammar_s_move_is_recorded_on_the_row(spec_text: str) -> None:
    """A report's ``NodeId`` is the IR's ``NodeIdStr``; its grammar admits the three tokens IR-09
    added, at every stamp — measured as a note's ``node``, which ``0.2.0``'s models refuse — and
    the release's row records the move as IR-driven."""
    assert GAINED_KINDS <= SYNTHETIC_KINDS
    assert SYNTHETIC_KINDS - GAINED_KINDS == KINDS_AT_BASELINE
    for node in ("plan/%assign[0]", "plan/%each[0]", "%leaf[0]"):
        assert ExtractionNote(code="contract-defaulted", message="m", node=node).node == node
    row = _row(spec_text, RELEASE_ROW)
    assert "**IR-driven**" in row
    assert "`assign`, `each` and `leaf`" in row


def test_the_census_sees_a_member_that_moves() -> None:
    """The comparison is not vacuous: a member added, one removed, a literal widened and a type
    changed each show as a difference at its own path."""
    before = {"properties": {"a": {"type": "string"}, "b": {"enum": ["x"]}}, "required": ["a"]}
    after = {
        "properties": {
            "a": {"type": "integer"},
            "b": {"enum": ["x", "y"]},
            "c": {"type": "string"},
        },
        "required": ["a"],
    }
    found = _differences(before, after)
    assert found == {
        "/properties/a/type": ("string", "integer"),
        "/properties/b/enum": (["x"], ["x", "y"]),
        "/properties/c": (_ABSENT, {"type": "string"}),
    }
    assert _differences(after, before)["/properties/c"] == ({"type": "string"}, _ABSENT)


# ── The row, and the places the specification states the number or the stamps ───────────


def test_the_release_s_row_says_the_member_moved_at_ir_09_and_is_opened_late(
    spec_text: str,
) -> None:
    """The ``1.5`` row: the member DEC-35 §3.3 names, that it moved at IR-09, which opened no
    row, and that the row is opened late — with ``1.4`` still closed as REL-13 stamped it."""
    row = _row(spec_text, RELEASE_ROW)
    for needle in (
        "**opened late**",
        "The member moved at IR-09, which opened no row",
        "`IrVersion`",
        "VAL-18 asserts rather than assumes that no envelope member does",
        "`reason`",
        "`level`",
        "`child_expansion`",
        "tests/verify/test_report_format_census.py",
        "| MINOR",
        "CLI-25, 2026-12-15",
    ):
        assert needle in row, needle
    assert "the row is closed" in _row(spec_text, "1.4")


def _stub_literal(stub: ast.Module, cls: str, member: str) -> tuple[str, ...]:
    """The tokens of ``Literal[...]`` a §1.2 stub class annotates ``member`` with."""
    (node,) = [n for n in stub.body if isinstance(n, ast.ClassDef) and n.name == cls]
    (annotation,) = [
        statement.annotation
        for statement in node.body
        if isinstance(statement, ast.AnnAssign)
        and isinstance(statement.target, ast.Name)
        and statement.target.id == member
    ]
    assert isinstance(annotation, ast.Subscript) and isinstance(annotation.value, ast.Name)
    assert annotation.value.id == "Literal"
    elements = (
        annotation.slice.elts if isinstance(annotation.slice, ast.Tuple) else [annotation.slice]
    )
    tokens = tuple(e.value for e in elements if isinstance(e, ast.Constant))
    assert len(tokens) == len(elements) and all(isinstance(token, str) for token in tokens)
    return tuple(str(token) for token in tokens)


def test_the_stubs_type_both_members_as_the_models_do(spec_text: str) -> None:
    """§1.2's stubs and the code agree on the two members the row moves."""
    section = spec_text.split("### 1.2 Normative model stubs", 1)[1].split("### 1.3", 1)[0]
    block = section.split("```python\n", 1)[1].split("```", 1)[0]
    stub = ast.parse(block)
    assert _stub_literal(stub, "RunReport", "report_format") == (REPORT_FORMAT,)
    assert _stub_literal(stub, "Subject", "ir_version") == get_args(IrVersion)


def test_the_specification_states_the_number_and_the_stamps_where_it_states_them(
    spec_text: str,
) -> None:
    """The status block, §1.1's example and §1.6's text read ``1.5``; §1.3's field note and §2.4's
    ``ir-validation`` row name every stamp the member admits."""
    head = " ".join("\n".join(spec_text.splitlines()[:30]).split())
    assert f"**`report_format` is `{REPORT_FORMAT}`.**" in head
    assert "The five MINOR amendments" in head
    assert f'"report_format": "{REPORT_FORMAT}",' in spec_text
    versioning = " ".join(spec_text.split("### 1.6", 1)[1].split("**Amendment log.**")[0].split())
    assert "and `1.5` the fourth (CLI-25)" in versioning
    note = " ".join(spec_text.split("- **`subject.ir_version`**", 1)[1].split("\n- **")[0].split())
    for stamp in IR_VERSIONS:
        assert f'`"{stamp}"`' in note, stamp
    assert "**Amended at `1.5` (CLI-25).**" in note
    (row,) = [line for line in spec_text.splitlines() if line.startswith("| `ir-validation` |")]
    assert f"(`ir_version` {', '.join(IR_VERSIONS[:-1])} or {IR_VERSIONS[-1]})" in row


# ── What a reader of the last release's reports meets ────────────────────────────────────


def _goldens() -> list[Path]:
    return sorted(JSON_GOLDENS.glob("*.json"))


def test_the_report_goldens_carry_this_build_s_stamp() -> None:
    """The JSON report goldens were re-stamped with the row, and every one carries it."""
    stamps = {json.loads(path.read_text(encoding="utf-8"))["report_format"] for path in _goldens()}
    assert stamps == {REPORT_FORMAT}
    assert len(_goldens()) >= 21


@pytest.mark.parametrize("golden", _goldens(), ids=lambda path: path.stem)
def test_a_report_stamped_1_4_is_refused_by_its_stamp_alone(golden: Path) -> None:
    """§1.6: every ``1.4`` document is still readable, and its stamp is all a strict reader of
    this build refuses — not §1.6's MAY, which is a consumer's for a higher MINOR: this build's
    strict models read one stamp exactly, as ``gebra display --report`` says when it refuses one."""
    data = json.loads(golden.read_text(encoding="utf-8"))
    with pytest.raises(ValidationError) as refused:
        RunReport.model_validate_json(json.dumps({**data, "report_format": BASELINE_FORMAT}))
    assert {error["loc"] for error in refused.value.errors()} == {("report_format",)}
    assert RunReport.model_validate_json(golden.read_text(encoding="utf-8")).report_format == (
        REPORT_FORMAT
    )
