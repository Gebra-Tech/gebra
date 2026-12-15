"""Card SD-15 at the CLI and the CI gate: a 1.1 head and a 1.2 source, one wording.

The box: "``@pytest.mark.gebra_freshness``, ``gebra snapshot`` and ``gebra diff`` over a store
holding a 1.1 head and a 1.2 source report the migration in one wording (PD-059 D7b's rule)".
The store's head is an earlier release's document of the source (its floor ``"1.1"``: the
source holds a ``dynamic`` edge); the source extracts today to a 1.2 document (a mounted
graph, a barrier, a managed entry). Each surface prints :meth:`FormatMigration.phrase`'s one
string — ``format migration: ir_version 1.1 -> 1.2`` — and none treats the pair as a workflow
change: ``gebra diff`` exits 0 with and without ``--exit-code``, the gate passes with a
warning, and ``gebra snapshot`` records the migration under the head's counters.

Between two 1.2 documents that differ only inside a mounted child, ``gebra diff`` and ``gebra
snapshot`` classify the child's level (PD-104 §3.2 measured exit 2 and the coverage-defect
message on both); and the pair whose down-projection leaves no node is refused with exit 2.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from gebra.ir import write_ir
from gebra.pytest_plugin import FRESHNESS_MARKER
from gebra.snapshot import record_document
from gebra.store import SnapshotStore
from tests.cli.conftest import RunCli
from tests.diff.documents_1_2 import load, mounted, restamped_floor

pytest_plugins = ["pytester"]

REPO_ROOT = Path(__file__).resolve().parents[2]
PHRASE = "format migration: ir_version 1.1 -> 1.2"
KNOBS: dict[str, Any] = {"dynamic": True, "acyclic": True, "managed": True, "barrier": True}


def _flat(text: str) -> str:
    """Rich wraps long lines at the terminal width; read the words, not the wrapping."""
    return " ".join(text.split())


@pytest.fixture
def project(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A project whose store holds the 1.1 head and whose source is the 1.2 document."""
    monkeypatch.chdir(tmp_path)
    newer = mounted(**KNOBS)
    older = restamped_floor(newer)
    assert older.ir_version == "1.1"
    record_document(older, store=SnapshotStore.for_project(tmp_path), source="earlier-release")
    write_ir(newer, tmp_path / "source.ir.yaml")
    write_ir(mounted(**KNOBS, child_edit="node"), tmp_path / "child.ir.yaml")
    return tmp_path


def test_gebra_diff_names_the_migration_and_exits_0(run_cli: RunCli, project: Path) -> None:
    plain = run_cli("diff", "1.0.0.0", "source.ir.yaml", "--store", ".gebra")
    asked = run_cli("diff", "1.0.0.0", "source.ir.yaml", "--store", ".gebra", "--exit-code")

    for result in (plain, asked):
        assert result.exit_code == 0
        assert PHRASE in _flat(result.stdout)
        assert "no V.S.F.E counter moves" in _flat(result.stdout)
        assert "coverage defect" not in result.stderr
        assert "none — the counters do not move" in _flat(result.stdout)


def test_gebra_snapshot_records_the_migration_under_the_heads_counters(
    run_cli: RunCli, project: Path
) -> None:
    result = run_cli("snapshot", "source.ir.yaml", "--store", ".gebra")

    assert result.exit_code == 0
    printed = _flat(result.stdout)
    assert "recorded 1.0.0.0+ir1.2" in printed
    assert PHRASE in printed
    assert "previous 1.0.0.0" in printed
    meta = SnapshotStore.for_project(project).read_meta()
    assert meta.store_version == "1.1"
    assert meta.history[-1].format_migration is not None

    history = run_cli("history", "--store", ".gebra")
    assert history.exit_code == 0
    assert PHRASE in _flat(history.stdout)


def test_the_migration_label_is_a_stored_side_the_verbs_resolve(
    run_cli: RunCli, project: Path
) -> None:
    """CLI-SPEC §2.2 rule 1 reads a store label with the format-migration suffix as a stored
    version (§7's SD-15 note), so both stored sides compare through ``gebra.lineage.compare``
    and say the same words; the three grammars stay disjoint."""
    from gebra.cli.resolve import detect_mode

    run_cli("snapshot", "source.ir.yaml", "--store", ".gebra")

    assert detect_mode("1.0.0.0+ir1.2") == "snapshot"
    assert detect_mode("1.0.0.0+ir1.2.yaml") == "ir-document"
    stored = run_cli("diff", "1.0.0.0", "1.0.0.0+ir1.2", "--store", ".gebra", "--exit-code")
    assert stored.exit_code == 0
    assert PHRASE in _flat(stored.stdout)
    assert "after 1.0.0.0+ir1.2" in _flat(stored.stdout)
    verified = run_cli("verify", "1.0.0.0+ir1.2", "--store", ".gebra")
    assert verified.exit_code == 0


def test_after_the_migration_a_child_edit_is_diffed_and_recorded(
    run_cli: RunCli, project: Path
) -> None:
    """PD-104 §3.2's second pair at the CLI: two 1.2 documents whose mounted graphs differ by
    one node and its edge. ``gebra diff`` used to exit 2 with the coverage-defect message;
    now the child's level is rendered and ``--exit-code`` signals the change."""
    run_cli("snapshot", "source.ir.yaml", "--store", ".gebra")

    diff = run_cli("diff", "source.ir.yaml", "child.ir.yaml", "--exit-code")
    assert diff.exit_code == 1
    printed = _flat(diff.stdout)
    assert "child level of node book" in printed
    assert "+ node book/hold" in printed
    assert "bump class S F" in printed
    assert "coverage defect" not in diff.stderr

    recorded = run_cli("snapshot", "child.ir.yaml", "--store", ".gebra")
    assert recorded.exit_code == 0
    assert "recorded 1.1.1.0" in _flat(recorded.stdout)


def test_a_pair_with_no_projection_is_refused_with_exit_2(run_cli: RunCli, project: Path) -> None:
    """DEC-43 §3.6: the diff engine's refusal reaches ``gebra diff`` as a refusal (exit 2,
    stderr), never a traceback."""
    hand_built = load(
        {
            "ir_version": "1.2",
            "entry": "plan/%assign[0]/x",
            "finish": "plan/%assign[0]/x",
            "nodes": [{"id": "plan/%assign[0]/x"}],
            "edges": [],
        }
    )
    write_ir(hand_built, project / "frames.ir.yaml")

    result = run_cli("diff", "1.0.0.0", "frames.ir.yaml", "--store", ".gebra")

    assert result.exit_code == 2
    assert "removes every node" in result.stderr


def test_the_freshness_gate_passes_the_migration_with_a_warning_in_the_same_words(
    pytester: pytest.Pytester,
) -> None:
    """PD-059 D7b's rule — one answer on every surface, never a failure without a remedy —
    applied to the format migration: the item passes, the warning carries the phrase and the
    remedy the recorder honours (a re-snapshot), and ``-W error`` can promote it."""
    newer = mounted(**KNOBS)
    record_document(
        restamped_floor(newer),
        store=SnapshotStore.for_project(Path(pytester.path)),
        source="earlier-release",
    )
    pytester.makepyfile(
        f"""
import sys
sys.path.insert(0, {str(REPO_ROOT)!r})
import pytest
from tests.diff.documents_1_2 import mounted

@pytest.mark.{FRESHNESS_MARKER}(name="travel_agent")
def test_snapshot_is_current():
    return mounted(**{KNOBS!r})
"""
    )

    result = pytester.runpytest()

    result.assert_outcomes(passed=1, warnings=1)
    printed = _flat(result.stdout.str())
    assert PHRASE in printed
    assert "GebraFreshnessWarning" in printed
    assert "1.0.0.0+ir1.2" in printed
    assert "changed and was not re-snapshotted" not in printed

    promoted = pytester.runpytest("-W", "error::gebra.pytest_plugin.GebraFreshnessWarning")
    promoted.assert_outcomes(failed=1)


def test_the_gate_fails_a_child_edit_with_a_remedy_the_recorder_takes(
    pytester: pytest.Pytester,
) -> None:
    """The per-level box at the CI gate: between two 1.2 documents that differ only inside a
    mounted graph, the item fails as stale, naming the counters the child moved — never the
    coverage-defect wording, never a remedy the recorder refuses (PD-059 D7b: the gate "never
    fails without a remedy") — and once the recorder takes it, the item passes."""
    store = SnapshotStore.for_project(Path(pytester.path))
    record_document(mounted(**KNOBS), store=store, source="head")
    pytester.makepyfile(
        f"""
import sys
sys.path.insert(0, {str(REPO_ROOT)!r})
import pytest
from tests.diff.documents_1_2 import mounted

@pytest.mark.{FRESHNESS_MARKER}(name="travel_agent")
def test_snapshot_is_current():
    return mounted(**{KNOBS!r}, child_edit="node")
"""
    )

    failed = pytester.runpytest()

    failed.assert_outcomes(failed=1)
    printed = _flat(failed.stdout.str())
    assert "changed and was not re-snapshotted" in printed
    assert "moved S, F" in printed
    assert "coverage defect" not in printed
    assert "gebra.snapshot.snapshot(workflow, store=store)" in printed

    record_document(mounted(**KNOBS, child_edit="node"), store=store, source="head")
    pytester.runpytest().assert_outcomes(passed=1)
