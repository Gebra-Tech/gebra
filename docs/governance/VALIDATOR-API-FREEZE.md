# Validator-result API freeze (F3 — VAL-12)

> **What this is.** The freeze record for card VAL-12 (tracked in the maintainers' development-process repository).
> Master plan §3 names freeze event **F3**: "IR-models + validator-result API freezes
> (IR-06, VAL-12, at G5) — jointly the D-12 promotion trigger (CLI-08)." F3 has two
> halves owned by two different tracks. This document is the VAL half — the
> validator-result API (the `gebra.verify` public surface). The IR-models half is IR-06's
> to record, in its own note, once that card lands; this document does not speak for it
> and is not amended when it does.

**Status: FROZEN**, recorded 2026-08-08.

## 1. What is frozen

The public surface of `src/gebra/verify` as landed by VAL-01 through VAL-11 (162 flat
exports re-exported from `gebra.verify.__init__`), specifically:

- **The result envelope** (PROPERTY-CATALOG-SPEC §0.3) — `PropertyReport`, `Failure`,
  `CoFailure`, `Advisory`, the five wedge witness models, the six structural `Location`
  subtypes, and the PC-4 serialization profile (`to_data`, `to_json`, `to_display`,
  `json_text`, `models_equivalent`).
- **The condition-ID / property registry** (§0.4) — `ConditionId`, `Severity`,
  `ClaimClass`, `PropertySlug`, `emittable_condition`, `is_emittable`,
  `property_for_condition`, `condition`, and the thirteen-slug property table
  (`register_validator`, `unregister_validator`, `run_property`, `validator_for`,
  `is_registered`, `is_implemented`, `not_implemented`).
- **The emission constructors** — `emit_failure`, `emit_co_failure`, `emit_advisory`.
- **The five wedge validator entry points** — `check_graph_well_formed`,
  `check_termination_witness`, `check_dataflow_completeness`, `check_effect_safety`,
  `check_determinism_replay`, each `validate(ir) -> PropertyReport`, plus P-02's strict
  surface `strict_promotions`.
- **The run-level aggregation** (REPORT-FORMAT-SPEC §1.2, built by VAL-11) —
  `verify(ir, policy=None) -> RunReport`, `RunPolicy`, `SubjectRef`, `anchor_location`,
  and the `RunReport` model family: `RunReport`, `Tool`, `Subject`, `StrictPolicy`,
  `Promotion`, `SeverityCounts`, `ToolError`, `GateOutcome`, `PropertyOutcome`.

This is the **Python callable/model surface** — signatures, field sets, and the registry
contract ("slug → callable → claim class → severity" per brief D-09's Deliverable 2) —
not the wire-format document version. `report_format` (currently `1.5`, REPORT-FORMAT-SPEC
§1.6) is that document's own governance and is explicit that it is "stamped final at the
D-12 promotion" (REPORT-FORMAT-SPEC front matter, Appendix B OI-4) — that stamping is
CLI-08's event, not this one. Freezing the validator-result API here does not itself
stamp `report_format` final; it fixes the code surface that document describes.

The eight non-wedge properties (P-03, P-05, P-07, P-09…P-13) are out of the Phase-0 wedge
(SOW §8) and answer through the same registry with a structured `DeferredToPhase1`
not-implemented marker — that dispatch contract is part of the frozen surface; the
properties themselves are not built and this freeze makes no claim about their shape.

## 2. Harness-consumer sign-off

Brief D-09's Definition of Done names this exact sign-off: "D-10 sign-off: 'Validators
are callable and produce structured outputs our golden harness can assert on.'" VAL-12's
own objective condenses it to **"callable, structured, assertable."** That sign-off is
recorded here as met, on the evidence the TE track's own cards produced against the
surface in §1 rather than as an unevidenced opinion:

- **Callable** — TE-02/TE-03 wired the fixture-loader and golden harness against
  `run_property`/`validate(ir)` from card VAL-04 onward, and every wedge validator has
  run under it since VAL-06 through VAL-10 landed.
- **Structured** — the harness compares validator output and fixture `expected:` blocks
  as the *same* pydantic models (`models_equivalent`, never string or raw-dict
  equality) — PROPERTY-CATALOG-SPEC §0.3's "one model, two duties" (PC-6), exercised on
  every fixture the corpus carries.
- **Assertable** — card **TE-04** ("Golden corpus green", `done`, 2026-08-06) is the
  observable proof: `python tools/golden_harness.py` and `python tools/corpus_green.py`
  run the full envelope + registry + `verify()` aggregation over the 60-fixture corpus
  and assert structurally on the result, with `pytest -q` green (6581 passed, 36 skipped
  on TE-04's final tree) exercising the same surface unit-test-side. TE-04's residual
  gap (`FM-009`, routed to `MANUAL-STEPS` M13 per WA-04 — a vendored-fixture question)
  is a corpus-completeness matter, not a surface-shape one: it does not touch whether the
  validators are callable, structured, or assertable, and this freeze note makes no claim
  about it either way.

No separate live meeting produced this sign-off; TE-04 already exercised the surface
end-to-end, and this record is that evidence read against D-09's sign-off wording.

## 3. CLI render sign-off — deliberately deferred

D-09's DoD also names "D-12 sign-off: 'Every witness/failure variant renders cleanly.'"
Per VAL-12's own objective, that sign-off is **not** captured here. It is CLI-07's
("CLI integration test suite") to record — CLI-07's objective already names the
obligation: "records the 'every variant renders cleanly' sign-off owed to the VAL track
(referenced by VAL-12's freeze note)." This is that reference. CLI-07 is `status: todo`
as of this record.

## 4. Post-freeze change policy

As of this freeze, the surface in §1 is no longer ordinary repo-authored iteration. Any
future change to its shape — a field added, removed, or retyped on an envelope or
run-level model; a condition ID added, renamed, or reclassified; a registered validator's
signature changed; a property moved off `DeferredToPhase1` — requires an
**R-05-routed decision**: a proposal, an R-05 vault sign-off recorded as a DEC or addendum,
then a re-vendored commit citing the new vault hash, mirroring the WA-03/WA-04 discipline that
already governs the frozen specs (PROPERTY-CATALOG-SPEC, TERMINATION-WITNESS-SPEC) this
surface implements — never a quiet local edit, even though the Python code itself is
repo-authored rather than vendored. R-05 is the ratified authority for this domain per
master plan §2: "Property semantics, witness/failure shapes, claim classes |
PROPERTY-CATALOG-SPEC + TERMINATION-WITNESS-SPEC (R-05 lineage; DEC-05/DEC-11)."

Additive, non-shape-changing work is unaffected by this freeze — e.g., a new wedge
validator is not in scope (all five already landed), and internal refactors that do not
move the surface in §1 need no R-05 routing, exactly as before.

**Amendments landed under this policy.**

- **VAL-14 (2026-09-04) — DEC-28's two optional diagnostics.** The R-05-routed decision is
  DEC-28 itself (ratified 2026-08-09 by the product owner acting as R-05/R-06 authority,
  vendored in the development-process repository's `docs/decisions/`), whose ruling text
  mandates in terms that "the P-01 witness gains an optional `dynamic_dependent` diagnostic"
  and "P-04's report gains an optional `outside_static_coverage` diagnostic", each "emitted
  only when non-empty — DEC-11 optional-diagnostic discipline, never verdict-bearing", and
  assigns their implementation to "a paired validator regression card" — VAL-14. Fields added
  on the frozen surface: `WellFormednessWitness.dynamic_dependent`,
  `DataflowWitness.outside_static_coverage`, `P04Failure.outside_static_coverage` (all
  optional, default absent); `Subject.ir_version` widened from `Literal["1.0"]` to the IR
  models' `IrVersion` (`"1.0" | "1.1"`). DEC-28's text names the first two by name; the
  carrier of the third (the primary `P04Failure`, the one carrier a failing report has) and the
  `Subject.ir_version` retyping — entailed by DEC-28 (a `verify()` that reads a 1.1 document
  reports its stamp verbatim, REPORT-FORMAT-SPEC §1.3) but not named in it — are recorded as
  VAL-14's implementer latitude in PD-057 (development-process repository,
  `docs/plan/decisions/`), which also states that typing the field as the IR alias couples this
  surface to every future IR minor, by design. No condition ID was added, renamed or
  reclassified; no validator signature changed; no property moved off `DeferredToPhase1`. The
  wire-format consequence is REPORT-FORMAT-SPEC §1.6's `1.2` row.
- **VAL-15 (2026-09-07) — DEC-33's containment convention, witness partition and
  `contained_readers`.** The R-05-routed decision is DEC-33 itself (ratified 2026-09-06 by the
  product owner acting as R-05 authority, vendored in the development-process repository's
  `docs/decisions/`; PROPERTY-CATALOG-SPEC re-vendored at vault `39e44b6` in the same commit),
  whose ruling text names every field added on the frozen surface and every value rule
  restated, so no PD-057-style latitude record is owed. Fields added:
  `WellFormednessWitness.contained_nodes` (§3.1 — "gains an optional member
  `contained_nodes: tuple[NodeId, ...] | None = None`"), `DataflowWitness.contained_readers` and
  `P04Failure.contained_readers` (§3.4 clause 2 — "carried on the pass `DataflowWitness` and, on
  a fail, on the primary `P04Failure`"), all optional, default absent, present iff non-empty,
  never verdict-bearing. Value rules restated by the same record: `reachable_from_start` is the
  static `START`-closure ∩ $V_{top}$ (§3.2; PD-056 option 1 in its third reading),
  `dynamic_dependent` is $V_{top} ∖ \text{reachable}$ (§3.3 hunk 7, DEC-33 (F)), and
  `outside_static_coverage` is restricted to $V_{top}$ (§3.4 clause 3) — on every P-01 pass the
  three witness lists partition the node set. P-01's conditions (i)–(iii) quantify over
  $V_{top}$; condition (iv), the graph and Step 1 are unchanged. No condition ID was added,
  removed, renamed or reclassified (the three node-condition IDs keep their strings, severity
  and claim class with their domain narrowed); no validator signature changed; no run-level
  model retyped; no property moved off `DeferredToPhase1`. The containment split itself lives in
  the shared graph model (`GraphModel.contained_nodes` / `top_level_nodes`), an additive
  derived property outside §1's frozen surface. The wire-format consequence is REPORT-FORMAT-SPEC
  §1.6's `1.3` row.
- **VAL-16 (2026-11-11) — DEC-35's catalog charter: the registry mechanics.** The R-05-routed
  decision is DEC-35 itself (ratified 2026-10-28 by the product owner acting as R-05 authority,
  vendored in the development-process repository's `docs/decisions/`; PROPERTY-CATALOG-SPEC
  re-vendored at vault `7664a17` in the same commit, its §0.6 the normative text), whose §4
  names the run-level amendments this entry records, so no PD-057-style latitude record is
  owed. On the frozen surface: `PropertyScope` gains the token `catalog` (§3.1 — a property
  whose section is ratified and whose validator ships); `register_validator` accepts a row in
  either shipped scope (`phase-0-wedge`, `catalog`) and refuses a `deferred-to-phase-1` row, and
  a two-snapshot row through the one-snapshot `Validator` path whatever its scope (§3.6 — that
  registration shape is P-12's landing's); `verify()`'s dispatch rule reads over both shipped
  scopes — a shipped row with no registered validator is a `dispatch` tool error, never a
  thinner gate (§3.1; REPORT-FORMAT-SPEC §1.4 rule 2); and the `deferred-to-phase-1` marker's
  `detail` carries the charter's words, `DEFERRED_READING` and `NO_VERDICT` (§3.1; display-only
  prose, §4.6 rule 7), with the SOW §8 citation moved into the registry's docstring and this
  record: SOW §8 is the reason the `deferred-to-phase-1` token exists. Since this landing the
  acceptance checklist's C2 clause (3), "citing SOW §8", is read against that citation here,
  in the registry's docstring, in FIDELITY-MATRIX's status table and in the R3.3 line the
  corpus-green gate prints (PD-072 §1, in the development-process repository's
  `docs/plan/decisions/`; ratified, and the clause re-signed with its wording unchanged, by the
  product owner on 2026-11-11). `MARKER_REASONS` keys the reason each wire status states on
  every marker surface —
  the human report, `gebra diff`, `gebra snapshot`, the plugin's refusal, the harness — held in
  lockstep with `NotImplementedStatus` by test, so a status a later landing admits cannot
  reach a surface without its entry — words PROPERTY-CATALOG-SPEC §0.6 items 6 and 7 already
  fix (§3.7). Additive names, each derived from the table and never stated (§3.5 (c)):
  `SHIPPED_SCOPES`, `deferred_slugs`, `shipped_slugs`, `RegistryCounts` and `registry_counts`,
  plus the read-only `PropertyEntry.deferred`, `.shipped` and `.reports_on_one_snapshot`.
  Unchanged, and asserted rather than assumed: `NotImplementedStatus` keeps exactly the two
  Phase-0 tokens — the charter's `not-enabled` and `two-snapshot-only` join it "by their own
  sections' landings" (§4) on G13's and G14's `report_format` rows (§3.3); no condition ID is
  added, renamed or reclassified; no witness shape, location subtype or validator signature
  changes; `RunReport` and `RunPolicy` are untouched (the `extraction_notes` member is CLI-12's);
  `report_format` stays `1.3`; and no property moved off `DeferredToPhase1` — no real row
  carries `catalog`, the mechanism being exercised on synthetic registrations only (§4). A
  property that registers gates from its landing release through the unchanged §2 derivation
  (§3.2): nothing was built for it, and nothing reads the installed version. The wire-format
  consequence is none of its own: the dispatch reading is a value rule made precise and the
  `detail` change is prose, both on REPORT-FORMAT-SPEC §1.6's "none" rows.
- **VAL-29 (2026-11-12) — DEC-42's restatement of the deferred marker's copy and the deferred
  scope.** The R-05-routed decision is DEC-42 itself (ratified 2026-11-12 by the product owner
  acting as R-05 authority, vendored in the development-process repository's `docs/decisions/`;
  PROPERTY-CATALOG-SPEC re-vendored at vault `e334fb0` in the same commit, its §0.6 item 1 the
  normative text), whose §3.4 and §4 name what this landing moves, so no PD-057-style latitude
  record is owed. Values moved, and no name, signature or shape: `DEFERRED_READING` is the first
  clause of the charter's copy alone, "has no validator in this release" (§3.1) — a fact of the
  build that produced the marker, where the dropped second clause stated a catalog section's
  standing, which turns untrue of a property once its section is ratified; the eight
  `deferred-to-phase-1` rows' `spec_ref` values lose the note "(stub; Verification-Properties §2
  authoritative)" (§3.4), so a deferred marker's `detail` and the harness's deferral name the
  property's catalog section and state no standing, while a shipped row's "Its contract is …"
  sentence is byte-unchanged; and the registry's docstrings define `deferred-to-phase-1` as a
  property for which no validator ships, whether or not its section is ratified (§3.2), and read
  the token as "no validator in this release", its name kept on the wire as brief D-09's
  historical word with no schedule read from it (§3.3). `PropertyScope`,
  `NotImplementedStatus`, the keys of `MARKER_REASONS`, `PropertyEntry`'s fields,
  `not_implemented`'s signature and every other name on §1's surface are unchanged; no condition
  ID, verdict, exit code, witness shape, location subtype or validator signature moves; no
  property moved off `DeferredToPhase1`; and `report_format` stays `1.3` — the copy is
  display-only prose (REPORT-FORMAT-SPEC §4.6 rule 7) and the reading says less than the one it
  replaces, both on §1.6's "none" rows (DEC-42 §3.3). The SOW §8 citation stays where VAL-16's
  entry put it (PD-072 §1).
- **VAL-17 (2026-11-13) — DEC-37's payload arm and `payload_readers`.** The R-05-routed decision is
  DEC-37 itself (ratified 2026-10-28 by the product owner acting as R-05 authority, vendored in the
  development-process repository's `docs/decisions/`; PROPERTY-CATALOG-SPEC re-vendored at vault
  `7b6995d` in the same commit, its §4.3 stubs and §4.4 Steps 2 and 4 the normative text), whose
  §3.2 names the field and both carriers and whose §4 assigns the landing to this card, so no
  PD-057-style latitude record is owed. Fields added on the frozen surface:
  `DataflowWitness.payload_readers` and `P04Failure.payload_readers` (§3.2 — "`DataflowWitness` and
  `P04Failure` gain `payload_readers: tuple[NodeId, ...] | None = None`", carried on the pass
  witness and, on a fail, on the primary `P04Failure`), both optional, default absent, present iff
  non-empty, never verdict-bearing. Value rules restated by the same record (§3.1–§3.3): a reachable
  reader entered through a `send` edge is decided over its state arm alone — a send-only target
  raises no obligation, so `coverage` holds one entry per *decided* (reader, Σ key); on such a
  reader `DataflowCoverage.satisfied_by` and `P04Failure.writers_on_other_paths` name only the
  writers upstream of it through the state arm, and `satisfied_by` can be empty on a covered entry
  (the reader covered by its own earlier visit, which §4.4 never lists); and the offending `path` of
  a state-arm finding ends on a state-arm edge and, on a loop re-entering the reader through that
  arm, visits it twice. No condition ID was added, removed, renamed or reclassified
  (`read-key-never-written-on-path` keeps FATAL / DEFENSIBLE-A); no validator signature changed
  (`check_dataflow_completeness(ir, *, model=None)`); no run-level model was retyped beyond the
  `report_format` literal; no property moved off `DeferredToPhase1`. The arm split lives in the P-04
  module, read off the shared model's multigraph view (`GraphModel.in_edges`); nothing was added to
  the shared graph model. The wire-format consequence is REPORT-FORMAT-SPEC §1.6's `1.4` row, which
  this landing opens for the `0.2.0` release.
- **CLI-12 (2026-11-13) — DEC-35's extraction-notes member.** The R-05-routed decision is DEC-35
  itself (ratified 2026-10-28 by the product owner acting as R-05 authority, vendored in the
  development-process repository's `docs/decisions/`; PROPERTY-CATALOG-SPEC re-vendored at vault
  `7664a17` in the same commit, its §0.6 item 8 the normative text), whose §3.8 names the member
  and its record's fields and whose §4 names this amendment ("`RunReport` gains
  `extraction_notes`") and assigns it to this card; DEC-36 §4 admits its two disclosure codes as
  notes and assigns their carriage here, and DEC-40 (ratified 2026-11-10) adds a third,
  `barrier-read-per-edge`, to INTROSPECTION-SPEC §8's table, whose disclosures reach the run
  report through this member — so no PD-057-style latitude record is owed. Field added on
  the frozen surface: `RunReport.extraction_notes: tuple[ExtractionNote, ...] = ()` — an
  extraction's warnings, then the disclosures admitted as notes, in emission order; present only
  when the run extracted and a note was emitted (a model validator refuses notes on a subject whose
  `input_mode` is not `extracted`), and omitted from the serialized report when empty. Model added
  to the run-level family: `ExtractionNote` — `code`, display-only `message`, optional `node` and
  `slots`, and a JSON `detail` — whose `code` is the closed `ExtractionNoteCode`: the ten warning
  codes and §8's three disclosure codes, DEC-36's two, which this build emits, and DEC-40's
  `barrier-read-per-edge`, admitted with them ahead of its emitter (IR 1.2's), held to the
  extractor's warning enumeration and to §8's disclosure table by test.
  Additive names: `extraction_notes_of`, which reads an extraction envelope's warnings and then its
  disclosures through the record fields they declare (`gebra.verify` imports no extractor), and
  `with_extraction_notes`, which returns a run report carrying the notes, revalidated, and refuses a
  second set. That pair is the carrier, not `verify()`: `verify(ir, policy=None)`, `RunPolicy` and
  `SubjectRef` are unchanged — DEC-35 §4 keeps `RunPolicy` at its two fields, and PD-063 §8 left
  the carrier to this card. Unlike the per-property envelope models (PC-1), a note's `detail` is
  `dict`-typed, as the extraction record's own is, so a run report that carries a note is
  neither hashable nor deeply immutable — a frozen model does not freeze a `dict`; nothing in
  the library hashes one or alters a note. Every value a note holds is an exact built-in,
  converted on the way in by type and through unbound accessors (WA-07). No condition ID is added, renamed or reclassified;
  no witness shape, location subtype, validator signature or exit-code rule changes; no property
  moved off `DeferredToPhase1`; and `report_format` stays `1.4` — the member is appended to the
  row VAL-17 opened (DEC-35 §3.3).
- **VAL-18 (2026-12-12) — DEC-39's subgraph-levels convention and DEC-40's managed reading, with
  no member moved.** The R-05-routed decisions are DEC-39 (IR-D4, ratified 2026-11-03) and DEC-40
  (IR-D5, ratified 2026-11-10) — R-06 records whose catalog amendments were ratified under the
  product owner's R-05 authority as well, vendored in the development-process repository's
  `docs/decisions/`, PROPERTY-CATALOG-SPEC re-vendored in their commits. The normative text is
  the catalog's §0.3 conventions "Subgraph levels", "Barriers", `codomain` and "Managed values",
  P-01 §1.2, P-02 §2.3, P-04 §4.2–§4.4 and TERMINATION-WITNESS-SPEC §2.1–§2.2. DEC-39 §4 assigns
  this card the levels convention and "no `report_format` row (asserted, not assumed)"; DEC-40
  §4 assigns it the managed $I_0$ reading, nothing read for a barrier, and "no `report_format`
  row" — so no PD-057-style latitude record is owed. What moved is what the five validators read
  of an ir 1.2 document. Every `subgraph` level is evaluated as a document of its own and
  composed into one report per property: findings merged and ordered once, the node-quantified
  witness and diagnostic lists the union over levels, P-02's certificate and census composed by
  rule, and a level declaring no `runtime.recursion_limit` reading the nearest enclosing level's
  as its form-(b) witness. A `managed` key is in P-04's START-written set. `barriers`,
  `codomain`, `projection` and `join_key` are read by none of the five. Every 1.0 and 1.1
  document is read as before — every 1.0 and 1.1 corpus document and committed golden keeps
  its reports byte for byte — and a 1.2 document's reports move only where it carries a
  `subgraph` level or a `managed` key (conformance vector 16's P-04 read of a managed key
  failed before this card and passes now). Nothing on the frozen surface moved. No field was
  added, removed or retyped on an envelope or run-level model: the JSON schemas of `RunReport`
  and `PropertyReport`, with every prose `description` set aside, are pinned unchanged by test
  — the only schema text that moved is the docstrings of five witness models,
  `WellFormednessWitness`, `TerminationWitness`, `CycleCensus`, `DataflowWitness` and
  `RecursionLimitDecl`, which a schema carries as descriptions. No condition ID was added,
  renamed or
  reclassified; no registered validator's signature changed (`check_graph_well_formed(ir, *,
  model=None)` and its three topology siblings, whose `model` is the top level's; P-08's
  `check_determinism_replay(ir)`); no property moved off `DeferredToPhase1`; and
  `report_format` stays `1.4`. The release's row, for `Subject.ir_version` admitting `"1.2"`
  (DEC-35 §3.3 — the member moved at IR-09), is CLI-25's. Additive only: `build_graph_model`
  accepts any level's document (`WorkflowIR | Subgraph`), and `gebra.verify.graph` gains `Level`,
  `LevelDocument` and `document_levels` — the one enumeration of a document's levels in
  evaluation order. At VAL-18's landing no extraction wrote `managed`, `barriers` or `codomain`, so
  those readings were of a document that carries the member; EX-23 (2026-12-15) landed
  extraction of all three, and no validator moved with it.
- **CLI-25 (2026-12-15) — the `report_format` literal, and `Subject.ir_version` admitting
  `"1.2"`.** Two moves on the frozen run-level surface, recorded together. *The literal.*
  `RunReport.report_format` is `Literal["1.5"]` and `REPORT_FORMAT` is `"1.5"`, where both
  read `"1.4"`: the `0.3.0` release's one MINOR under DEC-35 §3.3 (DEC-35 ratified 2026-10-28
  by the product owner acting as R-05 authority, vendored in the development-process
  repository's `docs/decisions/`), which has the release bump `report_format` only if a member
  moves and names `Subject.ir_version` admitting `"1.2"` as one. *The admission.*
  `Subject.ir_version` has been typed as the IR models' `IrVersion` alias since VAL-14 (its
  entry above), and it admitted `"1.2"` from IR-09, which gave the alias the token under
  DEC-39 §4's IR-09 bullet ("`IrVersion` and `IR_VERSIONS` gain `"1.2"`") — a retype on the
  frozen surface that no entry here recorded until this one. Neither DEC-35 §4 nor DEC-39 §4
  names `Subject.ir_version` among what it amends: the admission is the coupling PD-057 accepted
  by design when VAL-14 typed the member as the alias (the development-process repository's
  `docs/plan/decisions/`), under which "When a future IR minor widens `IrVersion`, the VAL-side
  consequence is one REPORT-FORMAT-SPEC §1.6 MINOR row (a closed vocabulary gaining a token)
  recorded by the card that lands the minor, and no VAL-track code change" (PD-057 D4) — the
  card that landed the minor, IR-09, recorded none, so this landing opens the row late; and
  DEC-35 §3.3 is the record that counts the admission as a member that moves. Nothing
  else moved in the run-report model family's JSON schema, shown by census rather than
  assumed: the schema at tag `v0.2.0` and at this landing, every prose `description` set aside,
  differs in those two places only (REPORT-FORMAT-SPEC §1.6's `1.5` row;
  `tests/verify/test_report_format_census.py` holds the comparison). The census cannot see a
  validator, and one more value rule widened through an IR type the same way: the family's
  `NodeId` is the IR's `NodeIdStr`, whose grammar admits the `assign`, `each` and `leaf`
  synthetic segments from IR-09 (IR-SPEC §5.2; DEC-40), where `0.2.0`'s refuses them; the
  `1.5` row records it as IR-driven, and where the 1.2 event's absorption record carries it is
  routed to IR-11 (PD-117). No field was added or
  removed; no condition ID added, renamed or reclassified; no witness shape, location subtype,
  validator signature or exit-code rule changed; `verify(ir, policy=None)`, `RunPolicy` and
  `SubjectRef` are unchanged; and no property moved off `DeferredToPhase1`. The wire-format
  consequence is REPORT-FORMAT-SPEC §1.6's `1.5` row.

## 5. D-12 promotion eligibility

F3 is a joint trigger: master plan §3 names it "IR-models + validator-result API
freezes (**IR-06, VAL-12**, at G5) — jointly the D-12 promotion trigger (CLI-08)," and
CLI-08's own `prereqs` list both `IR-06` and `VAL-12` by name (plus `CLI-02`). This
record discharges **VAL-12's half only**. As of this writing, **IR-06 ("IR freeze +
consumer sign-offs") is `status: todo`, unclaimed** on `boards/ir-core.md` — its half of
F3 has not landed. D-12 promotion (CLI-08) is therefore not yet fully eligible: it
becomes READY the moment IR-06 also reaches `done`, by the board's own derived-readiness
rule (§6: "a freeze event lands or slips (F3 → CLI promotion becomes READY...)") — no
board edit is needed to arm it, since CLI-08's `prereqs` already name both cards. This
note is what the VAL side of that trigger points at.

## 6. What this freeze does not claim

This record states witness/structure presence and API stability only. It does not claim
that the frozen surface is complete for Phase-1 scope (the eight non-wedge properties
remain stubs), that `report_format` is stamped final (CLI-08's event), or that G5 is
signed (G5's status line requires every G5 exit card `done`, not only this one).
