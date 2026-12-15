# IR 1.2 conformance and nesting vectors — WA-05 lifecycle surface

These files are the `ir_version` 1.2 half of the **document-conformance** vectors IR-SPEC §1.3
requires to ship with the format ("Golden test vectors (input → canonical bytes → digest)"),
beside golden vector 001 one directory up. They are the conformance evidence the 1.2 event's
records name — DEC-19's design register items 3 and 5 (the DEC-18 vector obligation extended to
the expanded form; nesting vectors for H3), DEC-39 §3.2 for part A, DEC-40 §3.3–§3.5 and §3.8 for
part B, read for the managed vector as DEC-43 §3.5 reads it — and they are card IR-10's.

Every vector is **hand-authored IR**: nothing here was extracted, and nothing is executed to
check it. Extraction goldens for the same constructs are the extractor track's
(`tests/extraction/golden/conformance/`, EX-21…EX-25).

## What a vector is

- An accepted vector is a triple: `<name>.authored.yaml` (the authored surface form, with a
  header comment saying what it pins), `<name>.canonical.json` (its IR-SPEC §6 canonical bytes,
  no trailing newline) and `<name>.digest` (its `graph_version`, one line).
  `tests/ir/test_canonical.py` re-derives every triple byte for byte.
- A refused vector is one file, `<name>.refused.yaml`: a document a loader MUST reject. It has no
  canonical form, so it has no canonical file and no digest; `tests/ir/test_ir_1_2_vectors.py`
  asserts the refusal, with the ruled error, through every ingestion path the package ships.
- Two **companion** triples, `<name>.older.*`, are not vectors: each is the older document of the
  format-migration pair its vector names (IR-SPEC §8), committed so that "down-projects to the
  1.1 bytes" is checked against bytes, not against a document built in the test.

How the canonical bytes were derived: by a reference canonicalizer written from IR-SPEC §6 that
imports nothing from gebra (it first reproduced vector 001, every committed extraction and drift
golden and every corpus payload — 104 documents — byte for byte); the library's
`canonical_bytes` and `graph_version` then produced the same bytes and digests for all twenty
triples. The derivation is archived with card IR-10's evidence in the delivery records.

## The count: 21 ruled constructs, 21 vectors

One vector per construct the card lists from the 1.2 records — DEC-39 §3.2, DEC-40 §3.3–§3.5
and §3.8, and the comparator vector PD-069 §14 routes here — in the card's order.
"Stamp" is the vector's `ir_version`; "removed" is the minor a document requires once its 1.2
construct is removed (the stamping box; `test_ir_1_2_vectors.py` pins both).

| # | vector | ruled construct (source) | stamp | removed |
|---|---|---|---|---|
| 01 | `01-subgraph-own-wiring` | a subgraph with its own wiring and no boundary edge — H3, one level (DEC-39 §3.2) | 1.2 | 1.0 |
| 02 | `02-two-level-nesting` | a two-level nesting — H3, two levels (DEC-39 §3.2) | 1.2 | 1.0 |
| 03 | `03-sibling-subgraphs` | sibling subgraphs sharing a child segment — H3, two prefixes (DEC-39 §3.2) | 1.2 | 1.0 |
| 04 | `04-projection` | a `projection`, on its carrier (DEC-39 §3.2, §3.5) | 1.2 | 1.0 |
| 05 | `05-dynamic-edge-in-child` | a `dynamic` edge inside a child (DEC-39 §3.2) | 1.2 | 1.0 |
| 06 | `06-containment-breach` | a containment-breaking document that loaders reject (DEC-39 §3.2) | refused | — |
| 07 | `07-barriers-two-groups` | two `barriers` groups into one target (DEC-40 §3.3) | 1.2 | 1.0 |
| 08 | `08-barrier-beside-plain-edge` | a group beside a plain edge from one of its members — one edge, one group, the group-only source's document (DEC-40 §3.3) | 1.2 | 1.0 |
| 09 | `09-one-member-list-no-entry` | a one-member `add_edge` list yielding no entry (DEC-40 §3.3) | 1.0 | — |
| 10 | `10-one-member-group` | a document carrying a one-member group, refused at load (DEC-40 §3.3) | refused | — |
| 11 | `11-empty-group` | a document carrying an empty group, refused at load (DEC-40 §3.3) | refused | — |
| 12 | `12-barriers-down-project` | a `barriers` entry that down-projects away to the 1.1 bytes (DEC-40 §3.3) | 1.2 | 1.1 |
| 13 | `13-barrier-comparators` | the two comparators: a non-BMP member beside a U+E000–U+FFFF member, in two groups (PD-069 §14, routed to IR-10) | 1.2 | 1.0 |
| 14 | `14-codomain-distinct` | a `codomain` beside a `path_map` (DEC-40 §3.1, §3.8) | 1.2 | 1.0 |
| 15 | `15-codomain-agreeing` | an agreeing `codomain`, canonicalizing to the document without it (DEC-40 §3.1, §3.8) | 1.0 | — |
| 16 | `16-managed-entry` | a `managed` Σ entry, its down-projection the 1.1 document (DEC-40 §3.4; DEC-43 §3.5) | 1.2 | 1.0 |
| 17 | `17-join-key-scalar` | a scalar `join_key` (DEC-40 §3.2, §3.8) | 1.2 | 1.0 |
| 18 | `18-join-key-list` | a list `join_key` (DEC-40 §3.2, §3.8) | 1.2 | 1.0 |
| 19 | `19-assign-frame` | ids carrying `assign` — an `assign` frame with digest carriers beneath it (DEC-40 §3.5) | 1.2 | 1.0 |
| 20 | `20-each-frame` | ids carrying `each` — an `each` frame holding a binding (DEC-40 §3.5) | 1.2 | 1.0 |
| 21 | `21-leaf-root` | ids carrying `leaf` — a one-node `%leaf[0]` document (DEC-40 §3.5) | 1.2 | 1.0 |

Two ruled lines are split in two here because the ruled text names two forms: "a one-member or
empty group" (10, 11) and "a scalar and a list `join_key`" (17, 18); "a `codomain` beside a
`path_map`, and an agreeing one" is two vectors in the ruled text itself (14, 15).

**Accepted, refused, companions.** Eighteen vectors are accepted triples — sixteen stamped `"1.2"`
and two, 09 and 15, stamped `"1.0"` because the form they pin carries no 1.2 construct — and three
are refused (06, 10, 11). The companions are `12-barriers-down-project.older` (the 1.1 document
vector 12 down-projects to; stamped `"1.1"` by its `dynamic` edge) and `16-managed-entry.older`
(the document with no `state` that vector 16 down-projects to, restamped at its floor `"1.0"`).

**What "removed" means per vector.** For an extraction-populated construct — `subgraph`,
`barriers`, `codomain`, a `managed` entry, the nodes beneath an `assign` or `each` frame — it is
the IR-SPEC §8 down-projection, and the test checks the hand removal against `down_project`. For
the declared `projection` (04) and `join_key` (17, 18) it is deleting the member, which the
down-projection never does. For 16 it is the whole entry and the `state` member it empties with
it, never the flag stripped (DEC-43 §3.5). For 21 it is writing the node as `%25leaf[0]` — the
same text as a user name, whose `%` escapes, so it carries no token (IR-SPEC §5.1–§5.2) — the
stamp's reading only: such a root has no older document (§5.3), and the down-projection removes
nothing from it.

**What the vectors do not pin.** The extraction of any source (the extractor's goldens); a
validator's reading of a 1.2 construct (`projection`, `join_key` and `codomain` are carried, not
read, today); the two leftovers IR-SPEC §8 names and does not take (a barrier whose target is
END; a conditional entry's distinct codomain).

## H3 — the containment check

`tests/ir/test_ir_1_2_vectors.py` reads the subgraph nesting of vectors 01–05 off the documents'
own structure and checks IR-SPEC §7's activated (H3) in both directions: a node lies beneath a
carrier at some depth iff the carrier's id is a proper segment-prefix of the node's id. Vector 06
breaks it and is refused with the ruled error (DEC-39 §3.2: the carrier-prefix MUST); its child id
`booking/confirm` begins with the carrier's name `book` but not with its segment-prefix `book/`,
so a reading of the MUST as a string prefix would admit it. The same document with that one id
written under its carrier's prefix loads and passes the check.

## The invariance manifest, beside these vectors

The 1.2 event's digest-invariance sweep is not in this directory: its record,
`tests/ir/invariance-1.0-1.1.tsv`, sits outside the WA-05 golden tree and changes under ordinary
review, as IR-07's table constant does. It lists every IR document stamped 1.0 or 1.1 in a YAML
or JSON file under the five trees that hold IR goldens and fixtures — `tests/ir/golden/` (less
this directory), `tests/extraction/golden/`, `tests/extraction/pre_dec45/`,
`tests/version_drift/golden/` and the vendored corpus — 130 documents: golden vector 001 (its
authored and canonical forms), the three surfaces of each round-trip golden, every
extraction-conformance and parity golden, the ten documents `pre_dec45/` stores (byte-identical
to what `0.2.0` writes, PD-086 §2; EX-21's two were taken from it), every version-drift golden
and every IR payload of the corpus. (The goldens whose source mounts a graph — two conformance
goldens and the drift golden `drawable-fidelity` — are stamped 1.2 since EX-21, and the three
conformance goldens EX-23 added for a managed value, a barrier and a codomain are stamped 1.2
too; none of them is among the rows. EX-23's keyless golden, a 1.0 document, is: its row was
computed under the released `0.2.0` as the others were.) Each row is the document's stamp, canonical byte length and `graph_version` as
**gebra 0.2.0** computes them (the last release before the 1.2 models; installed from PyPI into a
scratch environment); golden 05's three surfaces are recorded as refused, the out-of-range
integer PD-004 pins. `tests/ir/test_digest_invariance.py` checks every row against the 1.2
models, checks that the five trees' YAML and JSON files hold no other such document, and checks
the corpus and authored-golden rows against the absolute table IR-07 pinned before the 1.2 models
existed (its SHA-256 `d50d74fc…`). A 1.0 or 1.1 document committed in those trees later needs a
row there, computed the same way.

## Lifecycle (WA-05 — binding)

A file here changes **only** in a commit carrying its justification (WA-05; the `golden-guard` CI
job enforces the trailer). This README is documentation and changes under ordinary review.
