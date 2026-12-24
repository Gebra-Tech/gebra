"""CLI-26 — an exception the workflow's own code raises during extraction goes to the crash report,
not to an exit code (CLI-SPEC §3.4; DEC-51 §3.10, §3.12, §4).

**What was found.** typer's own ``main``, in the non-standalone mode the shell runs it in,
returns the code of any ``typer.Exit`` it meets and turns a ``KeyboardInterrupt`` into
``Exit(130)`` (typer 0.27.0's ``core._main``, read from source). An ``Exit`` the workflow's own
code raised inside a read extraction makes therefore reached the shell as that exit's own
code: on the tree as found ``gebra verify``, ``--strict``, ``--format json``, ``gebra snapshot``
and ``gebra diff --exit-code`` on either side exited ``0`` for ``Exit(0)`` with nothing on
either stream and nothing stored, and ``3`` for ``Exit(3)`` — at a chain step's tool ``func``
read and at a hook asked during the dispatch's check of the root's type (this module run
against the tree as found is red on those cells, on the crash cells whose report lacked the
resolver's line and on the crash signal's own test; the card's landing record lists them).

**What the mend does.** ``gebra.cli.resolve`` re-raises, around its two calls that hand the
author's object to extraction — the dispatch's ``classify`` (made without ``--call``) and
``extract()`` — every exception
but an ``ExtractionError`` and the classes it leaves as found as an ``ExtractionCrash``, which no
typer, click or verb handler takes, so it reaches the shell's crash branch: exit ``2``, the
traceback and the invitation to report it. The shell's ``main`` is not touched, so typer's own
``Exit(0)`` for ``--help`` keeps its meaning.

**How a case is run.** One child process per case (``tests.cli.integration.run_gebra``: the
module runner, hermetic terminal variables, the banned-phrase sweep), launched together by the
module-scoped :func:`runs` fixture, each in its own copy of a directory holding an IR document
and a store seeded with one snapshot. The target is
:mod:`tests.sample_workflows.sentinel_author_exit`: reading a case attribute arms one read with
one exception after the chains are built, the armed read writes a ledger line naming the
function that made it, and every body records and raises a ``BaseException`` if run. The
assertions read that ledger, the exit code, both streams and the store's bytes.

**What CLI-SPEC does not settle** — an interrupt or an exception of the usage-error family or of
gebra's own raised by the author's code, pinned here as found, and what the crash report runs of
an author's exception (DEC-51 §3.12), pinned as found for an ordinary exception and, for an
author's ``typer.Exit``, as the change makes it — is listed in the card's landing record; the
pytest plugin's side of it is ``tests/plugin/test_outcome_exceptions.py``.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import traceback
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path
from typing import Final

import pytest

from gebra.ir import write_ir
from tests.cli.conftest import PASSING_FIXTURE, fixture_ir
from tests.cli.integration import REPO_ROOT, ProcessResult, run_gebra

MODULE: Final = "tests.sample_workflows.sentinel_author_exit"
PREFIX: Final = "[sentinel_author_exit] "
ISSUES: Final = "https://github.com/Gebra-Tech/gebra/issues"
CRASH_LINE: Final = (
    "gebra: the traceback above is a crash, not a verification result (exit 2, CLI-SPEC §3.4). "
    f"Please report it: {ISSUES}"
)
AUTHOR_TEXT: Final = "raised by the workflow's own code"

#: Where each armed read is made, as the fixture's ledger line names it (measured).
READ_BY: Final = {
    "func": "read=func by=extraction/contracts.py:_inward extract=yes classify=no after-import=yes",
    "hook": "read=hook by=extraction/dispatch.py:classify extract=no classify=yes after-import=yes",
}
#: With ``--call`` the CLI's resolver makes no ``classify`` of its own: the check is extract()'s.
READ_BY_CALL: Final = {
    "func": READ_BY["func"],
    "hook": "read=hook by=extraction/dispatch.py:classify extract=yes classify=yes after-import=yes",
}

#: The files a traceback's rendering functions may be held in, as the fixture prints a file: the
#: standard library's ``traceback.py``, by its whole path (a child runs this interpreter), and, on
#: Python 3.10 alone, the ``exceptiongroup`` backport's: imported there — as importing langgraph
#: does, through anyio — it puts its own functions in the place of
#: ``traceback.TracebackException``'s. On CPython 3.11.15, 3.12.13, 3.13.3 and 3.13.18 importing it
#: replaces none (measured, version 1.3.1).
RENDERING_FILES: Final = {Path(traceback.__file__).resolve().as_posix()} | (
    {"exceptiongroup/_formatting.py"} if sys.version_info < (3, 11) else set()
)

VERBS: Final = ("verify", "verify-strict", "verify-json", "snapshot", "diff-before", "diff-after")


def _verb(verb: str, target: str) -> tuple[str, ...]:
    return {
        "verify": ("verify", target),
        "verify-strict": ("verify", target, "--strict"),
        "verify-json": ("verify", target, "--format", "json"),
        "snapshot": ("snapshot", target, "--store", ".gebra"),
        "diff-before": ("diff", target, "pass.ir.yaml", "--exit-code"),
        "diff-after": ("diff", "pass.ir.yaml", target, "--exit-code"),
    }[verb]


EXIT_CELLS: Final = [
    (position, factory, verb)
    for position in ("func", "hook")
    for factory in ("exit0", "exit3")
    for verb in VERBS
]
CONTROL_CELLS: Final = [(position, verb) for position in ("func", "hook") for verb in VERBS]
CALL_CELLS: Final = [
    (position, factory) for position in ("func", "hook") for factory in ("exit0", "exit3")
]
INTERRUPT_CELLS: Final = [
    (position, verb)
    for position in ("func", "hook")
    for verb in ("verify", "snapshot", "diff-after")
]
CRASH_CLASS_CELLS: Final = [
    (position, factory)
    for position in ("func", "hook")
    for factory in ("runtime", "system_exit", "recording_str", "store_error")
]

#: What CLI-SPEC does not settle, raised by the author's code — each class's report as found.
#: ``{verb}`` is the verb the case runs; ``{target}`` its import reference.
UNSETTLED: Final[dict[str, dict[str, str]]] = {
    "bad_parameter": {
        "verify": "gebra verify: usage error: Invalid value: " + AUTHOR_TEXT,
        "snapshot": "gebra snapshot: usage error: Invalid value: " + AUTHOR_TEXT,
        "diff-after": "gebra diff: usage error: Invalid value: " + AUTHOR_TEXT,
    },
    "usage_failure": {
        # The author's UsageFailure names its own verb ("verify"), and the shell prints it.
        "verify": "gebra verify: usage error: " + AUTHOR_TEXT,
        "snapshot": "gebra verify: usage error: " + AUTHOR_TEXT,
        "diff-after": "gebra verify: usage error: " + AUTHOR_TEXT,
    },
    "output_error": {
        "verify": "gebra: error: " + AUTHOR_TEXT,
        "snapshot": "gebra: error: " + AUTHOR_TEXT,
        "diff-after": "gebra: error: " + AUTHOR_TEXT,
    },
    "refusal": {
        "verify": "gebra verify: no verdict was reached (stage: input): " + AUTHOR_TEXT,
        "snapshot": "gebra snapshot: nothing was recorded — no verdict was reached (stage: input): "
        + AUTHOR_TEXT,
        "diff-after": "gebra diff: no comparison was made (stage: input): AFTER '{target}': "
        + AUTHOR_TEXT,
    },
}
#: An author's ``ExtractionError``: inside ``extract()`` the extraction stage's refusal; at the
#: CLI's own ``classify``, whose ``unsupported-object`` reason the resolver reads as "not a
#: workflow object", the input stage's — naming the stock chain the author handed in.
EXTRACTION_ERROR: Final = {
    "func": "gebra verify: no verdict was reached (stage: extraction): " + AUTHOR_TEXT,
    "hook": "gebra verify: no verdict was reached (stage: input): {target} is "
    "langchain_core:RunnableSequence, not a workflow object",
}


def _all_cases() -> dict[str, tuple[str, ...]]:
    cases: dict[str, tuple[str, ...]] = {}
    for position, factory, verb in EXIT_CELLS:
        cases[f"{position}_{factory}:{verb}"] = _verb(verb, f"{MODULE}:{position}_{factory}")
    for position, verb in CONTROL_CELLS:
        cases[f"{position}_disarmed:{verb}"] = _verb(verb, f"{MODULE}:{position}_disarmed")
    for position, factory in CALL_CELLS:
        name = f"factory_{position}_{factory}"
        cases[f"{name}:verify-call"] = ("verify", "--call", f"{MODULE}:{name}")
    for position, verb in INTERRUPT_CELLS:
        cases[f"{position}_interrupt:{verb}"] = _verb(verb, f"{MODULE}:{position}_interrupt")
    cases["factory_hook_interrupt:verify-call"] = (
        "verify",
        "--call",
        f"{MODULE}:factory_hook_interrupt",
    )
    for position, factory in CRASH_CLASS_CELLS:
        cases[f"{position}_{factory}:verify"] = _verb("verify", f"{MODULE}:{position}_{factory}")
    for factory, by_verb in UNSETTLED.items():
        for position in ("func", "hook"):
            for verb in by_verb:
                cases[f"{position}_{factory}:{verb}"] = _verb(
                    verb, f"{MODULE}:{position}_{factory}"
                )
    for position in ("func", "hook"):
        cases[f"{position}_extraction_error:verify"] = _verb(
            "verify", f"{MODULE}:{position}_extraction_error"
        )
    for position in ("func", "hook"):
        name = f"factory_{position}_disarmed"
        cases[f"{name}:verify-call"] = ("verify", "--call", f"{MODULE}:{name}")
        cases[f"{position}_recording_exit:verify"] = (
            "verify",
            f"{MODULE}:{position}_recording_exit",
        )
    cases["fired_body_control:verify"] = ("verify", f"{MODULE}:fired_body_control")
    cases["exit_at_attribute:verify"] = ("verify", f"{MODULE}:exit_at_attribute")
    cases["exit_under_call:verify-call"] = ("verify", "--call", f"{MODULE}:exit_under_call")
    cases["exit_at_import:verify"] = ("verify", "author_exit_at_import:graph")
    cases["help"] = ("--help",)
    cases["verify-help"] = ("verify", "--help")
    cases["usage-error"] = ("verify", "--frmat", "json", "pass.ir.yaml")
    cases["typed-refusal"] = ("verify", "--call", "tests.cli.targets:build_empty_graph")
    return cases


CASES: Final = _all_cases()


@dataclass(frozen=True)
class Run:
    """One child-process run, with the store's bytes before and after it."""

    result: ProcessResult
    store_before: dict[str, bytes]
    store_after: dict[str, bytes]

    @property
    def ledger(self) -> list[str]:
        return [
            line[len(PREFIX) :]
            for line in self.result.stderr.splitlines()
            if line.startswith(PREFIX)
        ]

    @property
    def reads(self) -> list[str]:
        return [line for line in self.ledger if line.startswith("armed read: ")]

    @property
    def summary(self) -> list[str]:
        return [line for line in self.ledger if line.startswith("summary: ")]


def _store_bytes(directory: Path) -> dict[str, bytes]:
    store = directory / ".gebra"
    if not store.exists():
        return {}
    return {
        path.relative_to(store).as_posix(): path.read_bytes()
        for path in sorted(store.rglob("*"))
        if path.is_file()
    }


@pytest.fixture(scope="module")
def runs(tmp_path_factory: pytest.TempPathFactory) -> dict[str, Run]:
    """Every case of :data:`CASES`, each in its own child process and its own directory."""
    template = tmp_path_factory.mktemp("author-exit-template")
    write_ir(fixture_ir(PASSING_FIXTURE), template / "pass.ir.yaml")
    (template / "author_exit_at_import.py").write_text(
        f"from {MODULE} import AuthorExit\n\nraise AuthorExit(0)\n", encoding="utf-8"
    )
    seeded = run_gebra("snapshot", "pass.ir.yaml", "--store", ".gebra", "--quiet", cwd=template)
    assert seeded.exit_code == 0, seeded.stderr
    before = _store_bytes(template)
    assert before, "the seeded store holds its first snapshot, so a write would show"
    root = tmp_path_factory.mktemp("author-exit-cases")

    def one(item: tuple[str, tuple[str, ...]]) -> tuple[str, Run]:
        case_id, argv = item
        cwd = root / case_id.replace(":", "__")
        shutil.copytree(template, cwd)
        result = run_gebra(*argv, cwd=cwd)
        return case_id, Run(result=result, store_before=before, store_after=_store_bytes(cwd))

    with ThreadPoolExecutor(max_workers=min(8, os.cpu_count() or 2)) as pool:
        return dict(pool.map(one, CASES.items()))


def _assert_ledger(run: Run, case: str, read: str | None) -> None:
    """The fixture's ledger for a case that resolved the module: the one armed read where one is
    armed (``read`` is its "read=… by=…" tail), none otherwise, and no body run."""
    position = case.split("_", 1)[0]
    expected = [] if read is None else [f"armed read: case={case} position={position} {read}"]
    assert run.reads == expected
    assert run.summary == [f"summary: case={case} reads={len(expected)} bodies=[]"]


def _assert_crash_report(run: Run, reference: str, identity: str, qualified: str) -> None:
    """§3.4's report of an unhandled exception, naming the exception's class, and nothing else."""
    stderr = run.result.stderr
    assert run.result.exit_code == 2, stderr
    assert "Traceback (most recent call last)" in stderr
    assert f"\n{qualified}" in stderr, f"the traceback does not name {qualified}"
    assert (
        f"gebra.cli.resolve.ExtractionCrash: the extraction of {reference!r} ended with "
        f"{identity}, which is no typed refusal: no verdict was reached (CLI-SPEC §3.4)"
    ) in stderr
    assert CRASH_LINE in stderr
    assert run.result.stdout == "", "a crash writes no report, with or without a verdict"
    assert run.store_after == run.store_before


# ── Box 2: after the change, every Exit cell is exit 2 and reported as a crash ───────────────


@pytest.mark.parametrize(("position", "factory", "verb"), EXIT_CELLS)
def test_an_authors_exit_inside_a_read_is_exit_2_reported_as_a_crash(
    runs: dict[str, Run], position: str, factory: str, verb: str
) -> None:
    run = runs[f"{position}_{factory}:{verb}"]
    reference = f"{MODULE}:{position}_{factory}"
    code = factory.removeprefix("exit")
    _assert_crash_report(run, reference, "tests:AuthorExit", f"{MODULE}.AuthorExit: {code}")
    _assert_ledger(run, f"{position}_{factory}", READ_BY[position])


@pytest.mark.parametrize(("position", "factory"), CALL_CELLS)
def test_with_call_the_check_extract_makes_is_mended_too(
    runs: dict[str, Run], position: str, factory: str
) -> None:
    """``--call``: the resolver calls the factory and makes no ``classify`` of its own, so the
    hook is asked by the one ``gebra.extract()`` makes — inside the other mended call."""
    run = runs[f"factory_{position}_{factory}:verify-call"]
    code = factory.removeprefix("exit")
    _assert_crash_report(
        run,
        f"{MODULE}:factory_{position}_{factory}",
        "tests:AuthorExit",
        f"{MODULE}.AuthorExit: {code}",
    )
    _assert_ledger(run, f"{position}_{factory}", READ_BY_CALL[position])


@pytest.mark.parametrize("position", ["func", "hook"])
def test_with_call_the_same_module_disarmed_exits_as_its_document_gives(
    runs: dict[str, Run], position: str
) -> None:
    """The ``--call`` cells' control: the factory arms nothing, and the run passes with a report."""
    run = runs[f"factory_{position}_disarmed:verify-call"]
    assert run.result.exit_code == 0, run.result.stderr
    assert run.result.stdout.startswith("gebra "), run.result.stdout[:200]
    assert "Traceback" not in run.result.stderr
    _assert_ledger(run, f"{position}_disarmed", None)


#: The control's exit, as the extracted document gives it: verify passes; snapshot records the
#: chain as a new version; diff --exit-code signals that the chain differs from the document.
CONTROL_EXIT: Final = {
    "verify": 0,
    "verify-strict": 0,
    "verify-json": 0,
    "snapshot": 0,
    "diff-before": 1,
    "diff-after": 1,
}


@pytest.mark.parametrize(("position", "verb"), CONTROL_CELLS)
def test_the_same_module_disarmed_exits_as_its_document_gives(
    runs: dict[str, Run], position: str, verb: str
) -> None:
    run = runs[f"{position}_disarmed:{verb}"]
    stdout = run.result.stdout
    assert run.result.exit_code == CONTROL_EXIT[verb], run.result.stderr
    _assert_ledger(run, f"{position}_disarmed", None)
    assert "Traceback" not in run.result.stderr
    if verb == "verify-json":
        report = json.loads(stdout)
        assert report["gate"]["exit_code"] == 0
        assert report["subject"]["source"] == f"{MODULE}:{position}_disarmed"
    elif verb.startswith("verify"):
        assert stdout.startswith("gebra "), stdout[:200]
    elif verb == "snapshot":
        assert stdout.startswith("recorded "), stdout[:200]
        assert set(run.store_after) > set(run.store_before), "the control records a version"
    else:
        assert stdout.startswith("workflow diff"), stdout[:200]
    if verb != "snapshot":
        assert run.store_after == run.store_before


# ── Box 3: --help, a usage error, a typed refusal and an interrupt — as before ───────────────


@pytest.mark.parametrize("case_id", ["help", "verify-help"])
def test_help_is_typers_own_exit_0_as_before(runs: dict[str, Run], case_id: str) -> None:
    run = runs[case_id]
    assert run.result.exit_code == 0
    assert run.result.stdout.startswith("Usage: gebra")
    assert run.result.stderr == ""


def test_a_usage_error_is_exit_2_with_its_diagnostic_as_before(runs: dict[str, Run]) -> None:
    run = runs["usage-error"]
    assert run.result.exit_code == 2
    assert run.result.stdout == ""
    assert "gebra verify: usage error: unknown option '--frmat'" in run.result.stderr
    assert "Traceback" not in run.result.stderr


def test_a_typed_refusal_is_no_verdict_was_reached_as_before(runs: dict[str, Run]) -> None:
    run = runs["typed-refusal"]
    assert run.result.exit_code == 2
    assert "gebra verify: no verdict was reached (stage: extraction): this graph has no nodes" in (
        run.result.stderr
    )
    assert "Traceback" not in run.result.stderr


@pytest.mark.parametrize(
    ("case_id", "detail"),
    [
        ("exit_at_import:verify", "importing 'author_exit_at_import' raised AuthorExit: 0"),
        (
            "exit_at_attribute:verify",
            f"reading 'exit_at_attribute' from '{MODULE}' raised AuthorExit: 0",
        ),
        (
            "exit_under_call:verify-call",
            (
                f"calling '{MODULE}:exit_under_call' raised AuthorExit: 0. --call makes exactly "
                "one call, with no arguments"
            ),
        ),
    ],
)
def test_an_authors_exit_before_extraction_stays_a_typed_refusal(
    runs: dict[str, Run], case_id: str, detail: str
) -> None:
    """The import, the attribute read and ``--call`` already refused ``Exception`` and
    ``SystemExit`` typed (``typer.Exit`` is a ``RuntimeError``), outside the mended calls."""
    run = runs[case_id]
    assert run.result.exit_code == 2
    assert f"gebra verify: no verdict was reached (stage: input): {detail}" in run.result.stderr
    assert "Traceback" not in run.result.stderr
    if case_id == "exit_at_import:verify":
        assert run.ledger == [], "the module that raised at import resolved no case"
    else:
        _assert_ledger(run, case_id.split(":", 1)[0], None)


@pytest.mark.parametrize(("position", "verb"), INTERRUPT_CELLS)
def test_an_interrupt_surfacing_inside_classify_or_extract_is_exit_130(
    runs: dict[str, Run], position: str, verb: str
) -> None:
    """§3.4's 130, pinned where the mend sits: the ledger shows the interrupt raised inside the
    dispatch's ``classify`` or inside ``gebra.extract()`` — ``test_app.py``'s pin raises it
    outside those calls, and would pass with the boundary swallowing it."""
    run = runs[f"{position}_interrupt:{verb}"]
    assert run.result.exit_code == 130
    assert run.result.stdout == ""
    assert "Traceback" not in run.result.stderr
    _assert_ledger(run, f"{position}_interrupt", READ_BY[position])
    assert run.store_after == run.store_before


def test_an_interrupt_from_the_check_extract_makes_is_exit_130(runs: dict[str, Run]) -> None:
    run = runs["factory_hook_interrupt:verify-call"]
    assert run.result.exit_code == 130
    assert "Traceback" not in run.result.stderr
    _assert_ledger(run, "hook_interrupt", READ_BY_CALL["hook"])


# ── Box 4: what CLI-SPEC does not settle — pinned as found ───────────────────────────────────


@pytest.mark.parametrize(
    ("position", "factory", "verb"),
    [
        (position, factory, verb)
        for factory, by_verb in UNSETTLED.items()
        for position in ("func", "hook")
        for verb in by_verb
    ],
)
def test_an_authors_exception_of_a_typed_class_keeps_its_report_as_found(
    runs: dict[str, Run], position: str, factory: str, verb: str
) -> None:
    """typer's usage-error family and gebra's own ``UsageFailure``, ``OutputError`` and
    ``Refusal``, raised by the author's code at either position: the shell's or the verb's typed
    report for that class, exit ``2``, no traceback — as on the tree as found."""
    run = runs[f"{position}_{factory}:{verb}"]
    target = f"{MODULE}:{position}_{factory}"
    assert run.result.exit_code == 2
    assert UNSETTLED[factory][verb].format(target=target) in run.result.stderr
    assert "Traceback" not in run.result.stderr
    _assert_ledger(run, f"{position}_{factory}", READ_BY[position])
    assert run.store_after == run.store_before


@pytest.mark.parametrize("position", ["func", "hook"])
def test_an_authors_extraction_error_keeps_its_refusal_as_found(
    runs: dict[str, Run], position: str
) -> None:
    run = runs[f"{position}_extraction_error:verify"]
    target = f"{MODULE}:{position}_extraction_error"
    assert run.result.exit_code == 2
    assert EXTRACTION_ERROR[position].format(target=target) in run.result.stderr
    assert "Traceback" not in run.result.stderr
    _assert_ledger(run, f"{position}_extraction_error", READ_BY[position])
    assert run.store_after == run.store_before


@pytest.mark.parametrize(("position", "factory"), CRASH_CLASS_CELLS)
def test_an_ordinary_exception_stays_a_crash(
    runs: dict[str, Run], position: str, factory: str
) -> None:
    """A ``RuntimeError``, a ``SystemExit`` and one of gebra's own classes with no typed report at
    these calls (``StoreError``) were crash reports on the tree as found; they still are, through
    the same branch, now with the resolver's line naming the class."""
    run = runs[f"{position}_{factory}:verify"]
    reference = f"{MODULE}:{position}_{factory}"
    identity, qualified = {
        "runtime": ("tests:AuthorRuntimeError", f"{MODULE}.AuthorRuntimeError: {AUTHOR_TEXT}"),
        "system_exit": ("builtins:SystemExit", "SystemExit: 0"),
        "recording_str": (
            "tests:RecordingStrError",
            f"{MODULE}.RecordingStrError: rendered by the exception's own __str__",
        ),
        "store_error": ("gebra:StoreError", f"gebra.store.store.StoreError: {AUTHOR_TEXT}"),
    }[factory]
    _assert_crash_report(run, reference, identity, qualified)
    _assert_ledger(run, f"{position}_{factory}", READ_BY[position])


@pytest.mark.parametrize("position", ["func", "hook"])
def test_the_crash_report_runs_the_authors_exception_str_once_as_found(
    runs: dict[str, Run], position: str
) -> None:
    """For an ordinary exception, as on the tree as found: the crash report runs the exception's
    own ``__str__`` once and not its ``__repr__``."""
    run = runs[f"{position}_recording_str:verify"]
    assert run.ledger.count("exception method ran: __str__") == 1
    assert "exception method ran: __repr__" not in run.ledger


def _exception_lines(run: Run) -> list[str]:
    return [line for line in run.ledger if line.startswith("exception ")]


def _rendering_functions(run: Run) -> dict[str, str]:
    """The child's own record: the file that held each of ``traceback.TracebackException.__init__``
    and ``format_exception_only`` when the armed read created the exception."""
    prefix = "rendering function: "
    records = [line.removeprefix(prefix) for line in run.ledger if line.startswith(prefix)]
    return {name: file for name, _, file in (record.partition(" in ") for record in records)}


@pytest.mark.parametrize("position", ["func", "hook"])
def test_what_the_crash_report_runs_of_an_authors_exit_is_the_tracebacks_rendering(
    runs: dict[str, Run], position: str
) -> None:
    """DEC-51 §3.12 leaves to a CLI card what the crash path runs of an author's exception. Of a
    ``typer.Exit`` that records every read made through its own attribute access and through its
    metaclass, and every call of its own ``__str__``, ``__repr__``, ``__bool__`` and ``__len__``:
    every record is made while the crash report renders it, by the file the child names as holding
    the functions its interpreter renders a traceback with — ``__str__`` once, ``__repr__`` never —
    and none by gebra's own code or by typer. The CLI calls ``traceback.print_exc()``; which
    package renders behind it, and with which reads, is the environment's: the standard library's
    ``traceback`` on CPython 3.11.15, 3.12.13, 3.13.3 and 3.13.18, the ``exceptiongroup`` backport
    on 3.10.20 (measured; the card's landing record has each sequence, and the one read typer's
    ``main`` made on the tree as found, of the ``exit_code`` it returned). So the reader is taken
    from the child, and no more of the sequence is pinned than that each kind of recorder
    recorded."""
    run = runs[f"{position}_recording_exit:verify"]
    reference = f"{MODULE}:{position}_recording_exit"
    _assert_crash_report(
        run, reference, "tests:RecordingExit", f"{MODULE}.RecordingExit: rendered by the "
    )
    _assert_ledger(run, f"{position}_recording_exit", READ_BY[position])
    lines = _exception_lines(run)
    # The method recorders record unconditionally; the attribute and class recorders only once
    # the armed read has turned recording on. Each kind recorded here, so a read made by a file
    # other than the record's would show among the readers.
    kinds = {line.split(": ", 1)[0] for line in lines}
    assert {"exception read", "exception class read", "exception method ran"} <= kinds, kinds
    rendering = _rendering_functions(run)
    assert set(rendering) == {"__init__", "format_exception_only"}, rendering
    # Apart from who read what: another package's functions in their place would show here.
    assert set(rendering.values()) <= RENDERING_FILES, rendering
    readers = {line.rsplit(" by ", 1)[1].rsplit(":", 1)[0] for line in lines}
    assert readers == set(rendering.values()), (readers, rendering)
    methods = [line.split(" by ", 1)[0] for line in lines if line.startswith("exception method")]
    assert methods.count("exception method ran: __str__") == 1
    assert "exception method ran: __repr__" not in methods


# ── The fixture's own controls ───────────────────────────────────────────────────────────────


def test_the_body_sentinel_records_before_raising() -> None:
    from tests.sample_workflows import sentinel_author_exit as fixture

    body = fixture._body("control_body")
    try:
        with pytest.raises(fixture.BodySentinelError):
            body(None)
        assert fixture._STATE.bodies == ["control_body"]
    finally:
        fixture._STATE.bodies.clear()
    assert not issubclass(fixture.BodySentinelError, Exception)


def test_no_case_but_the_disarmed_snapshot_controls_changes_the_store(
    runs: dict[str, Run],
) -> None:
    """Every case runs over its own copy of a store seeded with one snapshot; compared byte for
    byte, only the two disarmed ``snapshot`` controls — which record a version — moved it."""
    writers = sorted(case for case, run in runs.items() if run.store_after != run.store_before)
    assert writers == ["func_disarmed:snapshot", "hook_disarmed:snapshot"]


def test_no_case_but_the_fired_control_runs_a_body(runs: dict[str, Run]) -> None:
    """Across every case: no body ran, by the line each body writes before it raises — except
    the control that runs one on purpose (the next test)."""
    ran = sorted(
        case
        for case, run in runs.items()
        if any(line.startswith("BODY RAN: ") for line in run.ledger)
    )
    assert ran == ["fired_body_control:verify"]


def test_a_body_run_in_a_child_shows_in_its_ledger_even_with_its_sentinel_swallowed(
    runs: dict[str, Run],
) -> None:
    """The child-side control for every ``bodies=[]`` above: the fixture runs a body while the
    case is read and swallows its sentinel; the line written before the raise and the summary
    at exit name it, and the run itself is undisturbed."""
    run = runs["fired_body_control:verify"]
    assert run.result.exit_code == 0, run.result.stderr
    assert "BODY RAN: control_fired" in run.ledger
    assert run.summary == ["summary: case=fired_body_control reads=0 bodies=['control_fired']"]


def test_importing_the_fixture_arms_nothing_and_makes_no_pregel_subclass() -> None:
    """A process that only imports the module — the cross-check census imports every sample
    module — gains no hooking class and arms no read; reading a case attribute does both."""
    script = (
        "import gc\n"
        "from langgraph.pregel import Pregel\n"
        f"import {MODULE} as m\n"
        "def names():\n"
        "    gc.collect()\n"
        "    return sorted(c.__name__ for c in Pregel.__subclasses__())\n"
        "assert 'AuthorHookedPregel' not in names(), names()\n"
        "assert m._STATE.position is None and m._STATE.make is None and m._STATE.held == []\n"
        "m.hook_exit0\n"
        "assert 'AuthorHookedPregel' in names(), names()\n"
        "assert m._STATE.position == 'hook' and len(m._STATE.held) == 1\n"
        "print('ok')\n"
    )
    finished = subprocess.run(
        [sys.executable, "-c", script],
        cwd=REPO_ROOT,
        env={**os.environ, "PYTHONOPTIMIZE": "0"},
        capture_output=True,
        text=True,
        check=False,
    )
    assert finished.returncode == 0, finished.stderr
    assert finished.stdout.strip().splitlines()[0] == "ok"


def test_the_crash_signal_names_the_class_and_reads_nothing_of_the_exception() -> None:
    """``ExtractionCrash``'s message names the class by ``type_identity``: nothing is read of the
    exception through its own attribute access, nothing of its class through its metaclass, and
    none of its own methods runs (the traceback that follows does render it — the CLI tests
    above). Every recorder is fired afterwards, in the same test, as its control."""
    from gebra.cli.resolve import ExtractionCrash

    ran: list[str] = []
    recording = [False]

    class LoudMeta(type):
        def __getattribute__(cls, name: str) -> object:
            if recording[0]:
                ran.append(f"class:{name}")
            return super().__getattribute__(name)

    class Loud(RuntimeError, metaclass=LoudMeta):
        def __getattribute__(self, name: str) -> object:
            if recording[0]:
                ran.append(f"read:{name}")
            return super().__getattribute__(name)

        def __str__(self) -> str:
            ran.append("__str__")
            return "loud"

        def __repr__(self) -> str:
            ran.append("__repr__")
            return "Loud()"

        def __bool__(self) -> bool:
            ran.append("__bool__")
            return True

    loud = Loud()
    recording[0] = True
    crash = ExtractionCrash("pkg.mod:graph", loud)
    recording[0] = False
    assert BaseException.__str__(crash) == (
        "the extraction of 'pkg.mod:graph' ended with tests:"
        "test_the_crash_signal_names_the_class_and_reads_nothing_of_the_exception.<locals>.Loud, "
        "which is no typed refusal: no verdict was reached (CLI-SPEC §3.4)"
    )
    assert crash.raised_type is Loud
    assert ran == []
    assert not issubclass(ExtractionCrash, Exception)
    # The controls: each recorder records when it is reached.
    recording[0] = True
    str(loud)
    repr(loud)
    bool(loud)
    _ = loud.args
    _ = Loud.__qualname__
    _ = loud.__class__
    recording[0] = False
    assert ran == [
        "__str__",
        "__repr__",
        "__bool__",
        "read:args",
        "class:__qualname__",
        "read:__class__",
    ]


def test_the_fixtures_recording_exceptions_record_when_reached(
    capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    """The controls for the fixture's two recording exceptions: each recorder the CLI cases rely
    on writes its ledger line when it is reached (and ``RecordingExit``'s attribute recorders only
    once recording is on, as the armed read turns it on); and the record of the files a traceback
    is rendered from follows the interpreter — a function put in the place of
    ``traceback.TracebackException``'s is named by the file holding it, one the test above does not
    admit."""
    from tests.sample_workflows import sentinel_author_exit as fixture

    capsys.readouterr()
    plain = fixture.RecordingStrError("x")
    str(plain)
    repr(plain)
    first = capsys.readouterr().err.splitlines()
    assert first == [
        "[sentinel_author_exit] exception method ran: __str__",
        "[sentinel_author_exit] exception method ran: __repr__",
    ]
    exit_ = fixture.RecordingExit(0)
    _ = exit_.exit_code
    assert capsys.readouterr().err == "", "attribute reads record only once recording is on"
    fixture._STATE.exception_recording = True
    try:
        _ = exit_.exit_code
        _ = getattr(exit_, "__notes__", None)
        _ = fixture.RecordingExit.__qualname__
        str(exit_)
        repr(exit_)
        bool(exit_)
        len(exit_)
    finally:
        fixture._STATE.exception_recording = False
    second = [line.split(" by ", 1)[0] for line in capsys.readouterr().err.splitlines()]
    assert second == [
        "[sentinel_author_exit] exception read: exit_code",
        "[sentinel_author_exit] exception read: __notes__",
        "[sentinel_author_exit] exception __getattr__: __notes__",
        "[sentinel_author_exit] exception class read: __qualname__",
        "[sentinel_author_exit] exception method ran: __str__",
        "[sentinel_author_exit] exception method ran: __repr__",
        "[sentinel_author_exit] exception method ran: __bool__",
        "[sentinel_author_exit] exception method ran: __len__",
    ]

    def stand_in(self: traceback.TracebackException) -> Iterator[str]:
        yield "rendered by this module"

    here = Path(__file__).resolve().as_posix()
    with monkeypatch.context() as patch:
        patch.setattr(traceback.TracebackException, "format_exception_only", stand_in)
        try:
            made = fixture._recording_exit()
            assert fixture._STATE.exception_recording, "the armed read turns recording on"
        finally:
            fixture._STATE.exception_recording = False
    assert type(made) is fixture.RecordingExit
    init, only = capsys.readouterr().err.splitlines()
    assert init.removeprefix(f"{PREFIX}rendering function: __init__ in ") in RENDERING_FILES
    assert only == f"{PREFIX}rendering function: format_exception_only in {here}"
    assert here not in RENDERING_FILES
