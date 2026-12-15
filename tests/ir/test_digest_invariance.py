"""Digest invariance for every 1.0 and 1.1 document under the 1.2 models — card IR-10.

IR-SPEC §8 rests the 1.2 event's invariance on §6.3's corollary for the new members and, for the
three new tokens, on no earlier document being able to carry one — "IR-10's sweep over every
committed document and golden is the evidence, and until it has run the claim rests on these
terms alone" (part B; part A's bullet and DEC-39 §3.3 say the same). This is that sweep.

**What it walks.** Every IR payload stamped ``"1.0"`` or ``"1.1"`` in a YAML or JSON file under the
five trees that hold IR goldens and fixtures (:data:`TREES`), outside the IR-10 vector directory:
golden vector 001 (its authored and canonical forms), the three surfaces of each round-trip
golden, every extraction conformance and parity golden, the ten documents
``tests/extraction/pre_dec45/`` stores — byte-identical to what ``0.2.0`` writes (PD-086 §2;
EX-21's two were taken from it) — every version-drift golden and every IR block of the vendored
corpus, where the stamp is still one of the two: 130 documents. (The drift golden
``drawable-fidelity`` and two conformance goldens mount a graph, and are 1.2 documents since
EX-21; three more conformance goldens carry a managed value, a barrier and a codomain, 1.2
documents since EX-23, which also added the keyless one, a 1.0 document swept here.) A census of
the checkout's YAML and JSON files at IR-10 found no IR payload outside these trees; Markdown
pages carry IR documents in code blocks (vector 001's two forms among them), which this sweep
does not read. The vector directory is left out because its documents are IR-10's own, pinned file
by file in their triples. A 1.2 payload committed later is outside the sweep by its stamp; a 1.0
or 1.1 payload committed later in these trees needs a manifest row, computed as the others were
(under the released gebra 0.2.0) and reviewed like any test data — the manifest sits outside the
WA-05 golden tree, as IR-07's table constant does.

**What it compares against.** ``invariance-1.0-1.1.tsv`` beside this module: each document's
stamp, canonical byte length and ``graph_version`` as **gebra 0.2.0** computes them — the last
release before the 1.2 models (the vectors' README says how it was taken). Two anchors keep
that record honest: its rows for the corpus and the authored goldens rebuild IR-07's absolute
table, whose fingerprint was pinned before the 1.2 models existed; and where a document has a
committed canonical file or digest of its own, the comparison is made against that file too.

Nothing is extracted or executed (WA-07): committed YAML and JSON are read as data and
canonicalized.
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Final

import pytest
import yaml

from gebra.ir import (
    CanonicalizationError,
    WorkflowIR,
    canonical_bytes,
    graph_version,
    lowest_ir_version,
)
from tests.ir.test_node_id_uniqueness import CANONICAL_FINGERPRINT_BEFORE_IR_10

ROOT: Final = Path(__file__).parents[2]
MANIFEST: Final = Path(__file__).parent / "invariance-1.0-1.1.tsv"

#: The one directory left out: the IR-10 vectors, pinned file by file in their own triples.
EXCLUDED: Final = "tests/ir/golden/ir-1.2/"

#: The stamps the sweep compares: the documents an older release could have written.
OLDER_STAMPS: Final = frozenset({"1.0", "1.1"})

#: Where the sweep looks — every YAML and JSON file under these five trees — with how many
#: 1.0/1.1 documents each holds (the sweep test pins the split).
TREES: Final = {
    "tests/fixtures/properties": 81,
    "tests/ir/golden": 17,
    "tests/extraction/golden": 11,
    "tests/extraction/pre_dec45": 10,
    "tests/version_drift/golden": 11,
}

#: The members that mark a mapping as an IR payload, wherever it sits in a committed file.
PAYLOAD_MEMBERS: Final = frozenset({"ir_version", "entry", "finish", "nodes", "edges"})


@dataclass(frozen=True)
class Row:
    """One manifest row: a document's stamp and what gebra 0.2.0 made of it."""

    stamp: str
    digest: str | None  # ``None`` when canonical form was refused
    length: int | None
    refusal: str | None


def _manifest() -> dict[str, Row]:
    lines = MANIFEST.read_text(encoding="utf-8").splitlines()
    assert lines[0] == "document\tir_version\tgraph_version\tcanonical_bytes"
    rows: dict[str, Row] = {}
    for line in lines[1:]:
        label, stamp, digest, rest = line.split("\t")
        if digest == "refused":
            rows[label] = Row(stamp, None, None, rest)
        else:
            rows[label] = Row(stamp, digest, int(rest), None)
    assert len(rows) == len(lines) - 1, "a label repeats"
    return rows


ROWS: Final = _manifest()


def _payloads_in(value: Any, trail: tuple[str, ...] = ()) -> Iterator[tuple[str, dict[str, Any]]]:
    if isinstance(value, dict):
        if PAYLOAD_MEMBERS <= value.keys():
            yield "/".join(trail), value
            return
        for key, member in value.items():
            yield from _payloads_in(member, (*trail, str(key)))
    elif isinstance(value, list):
        for index, member in enumerate(value):
            yield from _payloads_in(member, (*trail, str(index)))


def _committed_payloads() -> dict[str, dict[str, Any]]:
    """Every committed IR payload stamped ``"1.0"`` or ``"1.1"`` in a YAML or JSON file under
    :data:`TREES`, outside the vector directory, labelled ``path#trail``. A file that does not
    parse holds no document a loader reads, and is passed over; the fixture schema is not a
    payload."""
    payloads: dict[str, dict[str, Any]] = {}
    for tree in TREES:
        for path in sorted((ROOT / tree).rglob("*")):
            relative = path.relative_to(ROOT).as_posix()
            if relative.startswith(EXCLUDED) or not path.is_file() or "__pycache__" in relative:
                continue
            if path.suffix not in {".yaml", ".yml", ".json"} or path.name == "schema.yaml":
                continue
            text = path.read_text(encoding="utf-8")
            try:
                parsed = (
                    [json.loads(text)] if path.suffix == ".json" else list(yaml.safe_load_all(text))
                )
            except (ValueError, yaml.YAMLError):
                continue
            for document in parsed:
                for trail, block in _payloads_in(document):
                    if block.get("ir_version") in OLDER_STAMPS:
                        payloads[f"{relative}#{trail}"] = block
    return payloads


PAYLOADS: Final = _committed_payloads()


def test_the_sweep_walks_exactly_the_documents_the_manifest_records() -> None:
    """No committed 1.0/1.1 document in a YAML or JSON file under the five trees is left
    unswept, and nothing recorded has gone: 130 documents — 81 corpus blocks, 17 in the IR
    golden tree, 11 extraction goldens, 10 pre-DEC-45 documents, 11 drift goldens."""
    assert set(PAYLOADS) == set(ROWS)
    by_tree = {tree: sum(label.startswith(tree + "/") for label in ROWS) for tree in TREES}
    assert by_tree == TREES
    assert sum(TREES.values()) == len(ROWS) == 130


def _committed_sibling(label: str, suffix: str) -> Path | None:
    """The committed ``.canonical.json`` / ``.digest`` file of a payload's own golden, if any."""
    path = label.split("#", 1)[0]
    for source in (".canonical.json", ".authored.yaml"):
        if path.endswith(source):
            sibling = ROOT / (path.removesuffix(source) + suffix)
            return sibling if sibling.is_file() else None
    return None


@pytest.mark.parametrize("label", sorted(ROWS))
def test_every_1_0_and_1_1_document_keeps_its_canonical_bytes_and_graph_version(
    label: str,
) -> None:
    """Under the 1.2 models each document loads at its own stamp, needs nothing newer, and keeps
    the canonical bytes and digest gebra 0.2.0 gave it — byte-equal against its committed
    canonical file where it has one, and through its SHA-256 and byte length everywhere."""
    row = ROWS[label]
    ir = WorkflowIR.model_validate_json(json.dumps(PAYLOADS[label]))

    assert ir.ir_version == row.stamp
    assert row.stamp in {"1.0", "1.1"}
    assert lowest_ir_version(ir) in {"1.0", "1.1"}

    if row.refusal is not None:
        with pytest.raises(CanonicalizationError) as refused:
            canonical_bytes(ir)
        assert refused.value.reason.value == row.refusal
        return

    data = canonical_bytes(ir)
    assert len(data) == row.length
    assert "sha256:" + hashlib.sha256(data).hexdigest() == row.digest
    assert graph_version(ir) == row.digest

    canonical_file = _committed_sibling(label, ".canonical.json")
    if canonical_file is not None:
        assert data == canonical_file.read_bytes()
    digest_file = _committed_sibling(label, ".digest")
    if digest_file is not None:
        assert graph_version(ir) == digest_file.read_text(encoding="ascii").strip()


def test_the_committed_canonical_files_and_digests_are_all_compared() -> None:
    """The sibling comparisons above are not vacuous: 23 committed canonical files and 23
    committed digests stand beside the swept documents (vector 001, ten extraction conformance
    goldens, parity, eleven drift goldens)."""
    canonical_files = {_committed_sibling(label, ".canonical.json") for label in ROWS} - {None}
    digest_files = {_committed_sibling(label, ".digest") for label in ROWS} - {None}

    assert len(canonical_files) == len(digest_files) == 23


def _ir07_rows() -> list[str]:
    """IR-07's ``_canonical_table`` rows, rebuilt from the manifest alone.

    Corpus blocks first, by file and then ``ir``/``ir_before``/``ir_after``, labelled
    ``<path under the corpus>::<member>``; then every authored golden under ``tests/ir/golden``
    (vector 001 and the five round-trip goldens), labelled ``golden/<path>``.
    """
    corpus = "tests/fixtures/properties/"
    order = {"ir": 0, "ir_before": 1, "ir_after": 2}
    blocks = sorted(
        (label.split("#", 1) for label in ROWS if label.startswith(corpus)),
        key=lambda parts: (Path(parts[0]), order[parts[1]]),
    )
    rows: list[str] = []
    for path, member in blocks:
        row = ROWS[f"{path}#{member}"]
        rows.append(f"{path.removeprefix(corpus)}::{member}\t{row.digest}\t{row.length}")
    golden = "tests/ir/golden/"
    authored = sorted(
        Path(label.split("#", 1)[0])
        for label in ROWS
        if label.startswith(golden) and label.split("#", 1)[0].endswith(".authored.yaml")
    )
    for source in authored:
        row = ROWS[f"{source.as_posix()}#"]
        name = f"golden/{source.as_posix().removeprefix(golden)}"
        if row.refusal is not None:
            rows.append(f"{name}\trefused\tCanonicalizationError:{row.refusal}")
        else:
            rows.append(f"{name}\t{row.digest}\t{row.length}")
    return rows


def test_the_manifest_rebuilds_the_table_pinned_before_the_1_2_models() -> None:
    """The manifest's corpus and authored-golden rows are IR-07's 87-row table exactly: their
    rendering hashes to the fingerprint that table carried before the 1.2 models landed —
    captured before IR-07's constraint, last re-captured at VAL-17 (2026-11-13), left there by
    IR-08, IR-09 and IR-12 (``CANONICAL_FINGERPRINT_BEFORE_IR_10`` in
    ``tests/ir/test_node_id_uniqueness.py``)."""
    rows = _ir07_rows()
    rendered = "\n".join(rows) + "\n"

    assert len(rows) == 87
    assert hashlib.sha256(rendered.encode("utf-8")).hexdigest() == (
        CANONICAL_FINGERPRINT_BEFORE_IR_10
    )
