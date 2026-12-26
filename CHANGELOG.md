# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added

- **`gebra display` draws an `ir_version` 1.2 document's subgraph levels and barrier targets**
  (card CLI-13; DIAGRAM-STYLE-GUIDE §2.5, §3.5, §3.6 and §4.4, ruled in PD-126 under DEC-39 and
  DEC-40). Every level of the document is drawn in the order the validators evaluate them: a
  node that carries a `subgraph` stays one box of its own level, and the child level is drawn
  inside a Mermaid cluster titled with that node's id — its own START and END, its nodes, its
  unresolved references and its edges — with deeper levels nested inside, no connector between
  a node and its cluster and no edge between two levels, because the document states none. A
  reference from one level to a node of another is drawn as a dashed unresolved reference of its
  own level. A node's `barriers` groups ride a `[B1]` marker and a rendered note naming each
  group, which also says the document does not state whether the node waits on a group alone;
  the edges into the node are the same `normal` arrows as before, and no hyperedge or extra
  vertex is drawn. With `--report`, a finding the run report names inside a child level is
  painted on that level's own box or arrow inside its cluster instead of being listed "not
  drawn in this diagram"; a P-01 finding for an unresolved `from` or `finish` member is still
  listed not drawn, at every level, as before CLI-13 — measured over IR-10's 20 canonical documents (18 vectors and
  their two `.older` companions, all drawn; their own `verify()` reports hold two findings) and
  nested fixtures whose own reports hold findings inside a child, among them a top-level
  `entry` naming a child's id and a child's `entry` naming a top-level node, each painted as an
  unresolved reference of its own level. `--format html` carries the same text. A document with one level
  and no `barriers` — every 1.0 and 1.1 document — draws the bytes it drew before (the committed
  display goldens and the corpus sweep are unchanged). `tools/mermaid_check.py` admits a level
  cluster nested in a level cluster and still refuses any other nesting.

- **The two declared `ir_version` 1.2 slots have their declaration surfaces: `projection` and
  `join_key`** (card EX-24; ratified DEC-39 §3.5, DEC-40 §3.2 and DEC-50 §3.10;
  ANNOTATION-API-SPEC §1–§6). The closed annotatable-slot set is eleven: `@gebra.contract` takes
  `projection={"in": {…}, "out": {…}}` (parent key to child key, child key to parent key; either
  map may be `{}`) and `join_key=` (a string, or a list of distinct strings for a composite key;
  one key written as a one-item list is the same declaration as the string, and is written as
  the string), and the `gebra.toml` sidecar takes the same two keys under `[nodes.<id>]` as two
  inline tables and as a string or an array. A sidecar that already held either key was warned
  `annotation-invalid` (`slot-key-unknown`) and the key ignored, as measured on the development
  line before this change; it now fills the slot — a `projection` kept only on a node that
  carries a `subgraph`, as below — so such a workflow's next document can carry it, and a
  `join_key` it carries stamps it `"1.2"`; beside a snapshot whose own constructs need less than
  `"1.2"`, that pair is a format migration and a workflow change, a declared slot being never
  down-projected (IR-SPEC §8; read, not measured with `gebra diff`).
  Neither slot has a shorthand, and inference never fills either. Each form ANNOTATION-API-SPEC
  §1 refuses raises `GebraContractError` (`slot-value-invalid`) at decoration time — a `tuple`
  or a `set` as `join_key` among them, §1 typing the keyword `str | list[str]` — and the sidecar
  rejects the same forms with an `annotation-invalid` warning, the slot left unset; both name the
  broken rule in `detail["violation"]` (for example `projection-member-missing` or
  `join-key-member-repeated`) beside the member, entry, index or type they found, and the
  sidecar's record carries the value it found. Nothing is checked against the state schema. A
  `projection` is kept only on a node whose IR entry carries a `subgraph` — a compiled graph
  mounted directly as the node and expanded; on any other node, on the compiled-only path and on
  a fragment's children it is dropped with an `annotation-invalid` warning whose rule is
  `projection-without-subgraph` (§3's carrier condition). In code it is declared by calling
  `gebra.contract(projection=…)` on the compiled graph before mounting it (§6); mypy in strict
  mode reports that call (`type-var`), the decorator's signature typing its argument as a
  callable. `join_key` may sit on any node. The decorator and the sidecar give byte-identical
  documents for one declaration, the decorator wins a disagreement (`annotation-conflict`), and
  both slots are carried in NFC; a value holding a lone surrogate has no canonical form and is
  dropped with `annotation-invalid` (`slot-not-carriable`), as every annotatable slot's is
  (DEC-50 §3.10), and a `projection` map or `join_key` list in which two keys are one key in NFC
  is dropped the same way rather than merged, its record naming the repeated key. A document that
  carries either slot is stamped `"1.2"`; no property reads either in this release. A new
  conformance golden, `builder-subgraph-declared`, declares both on `builder-subgraph`'s
  workflow: `projection` on the carrier `book`, by the call on its compiled graph, and `join_key`
  as a string on `plan`, from its decorator, and as a list on the child node `book/search`, from
  the sidecar.

- **The `ir_version` 1.2 models** (card IR-09; ratified DEC-39 and DEC-40 — one minor under
  IR-SPEC §8, the literal's only move in this cycle). `gebra.ir` loads, canonicalizes and digests
  a document stamped `"1.2"`: `Node.subgraph` carries the compiled graph a node mounts as a level
  of its own — the new `Subgraph` model, with `entry`, `finish`, `state`, `nodes`, `edges` and
  `runtime` and full-path child ids — `Node.barriers` the all-of groups whose target is the node,
  `ConditionalEdge.codomain` a router's declared return-label set where it differs from its
  `path_map` keys, `StateField.managed` a key the substrate computes for each task, and
  `Annotations.projection` (the new `Projection` model) and `Annotations.join_key` the two
  declared catalog slots; `SYNTHETIC_KINDS` gains `assign`, `each` and `leaf`. Every member is
  OPTIONAL and omit-normalized. IR-SPEC §8 rests the invariance of every 1.0 and 1.1 document's
  canonical bytes and `graph_version` on §6.3's corollary for the members and, for the tokens, on
  no earlier document being able to carry one; it is measured here over the vendored corpus and
  every committed golden, each pinned unchanged. What this release does with the members:
  `gebra.extract()` writes six, `subgraph` (card EX-21) and `managed`, `barriers` and `codomain`
  (card EX-23), both under Changed, and `projection` and `join_key` where an author declares
  them (card EX-24, above), with the three tokens for an LCEL runnable handed to it itself (card
  EX-25, under Changed); the validators read two — every `subgraph` level, and a
  `managed` key (card VAL-18, under Changed) — and carry `barriers`, `codomain`, `projection` and
  `join_key` unread.
- **`gebra.ir.down_project`**, the format-migration down-projection IR-SPEC §8 defines: the
  document with every extraction-populated construct above a given minor removed — `subgraph`,
  `barriers`, `codomain`, `managed` entries (the key with them) and the nodes beneath an
  `assign` or `each` frame that is not the root, with their edges — while the declared
  `projection` and `join_key` stay. A `state` whose entries, one or more, all carry `managed` is
  removed with them (card IR-12; ratified DEC-43), so the projection of a document whose Σ holds
  managed keys alone carries no `state` member, the form `gebra.extract()` writes for a Σ with no
  entry; any other `state` stays, less its managed entries, and an authored `state: {}` is kept
  as written. The stamp is left as it is. A 1.2 document whose every node lies beneath such a
  frame has no projection — a document needs a node — and is refused with `ValueError`.
- **The `ir_version` 1.2 conformance and nesting vectors** (card IR-10; DEC-39 §3.2, DEC-40
  §3.8, DEC-43 §3.5). `tests/ir/golden/ir-1.2/` holds 21 hand-authored vectors, one for each
  construct the card lists from the 1.2 records, the comparator vector PD-069 §14 routed to it
  included — eighteen authored → canonical → digest
  triples (sixteen stamped `"1.2"`, two forms that carry no 1.2 construct stamped `"1.0"`) and
  three documents a loader refuses — beside two companion documents, the older side of a
  format-migration pair. Its README states the count and what each vector pins. The tests
  re-derive every triple byte for byte; check the subgraph nesting (H3) in both directions on
  the nesting vectors, and the refusals, with their ruled errors, through every ingestion path;
  pin the stamp of each 1.2 vector and the lower minor it needs once its 1.2 construct is
  removed; and pin the two comparators of IR-SPEC §6.2 where they order a non-BMP id and a
  U+E000–U+FFFF id differently. Beside them, `tests/ir/test_digest_invariance.py` checks every
  1.0 and 1.1 document in a YAML or JSON file under the trees that hold IR goldens and
  fixtures, outside the vector directory — golden vector 001, the round-trip,
  extraction-conformance, parity and drift goldens, the stored pre-DEC-45 documents and every
  corpus IR block, 130 documents — against the stamp, canonical byte length and
  `graph_version` the released `gebra 0.2.0` computes for each, recorded in
  `tests/ir/invariance-1.0-1.1.tsv`: under the 1.2 models each of the 127 with a
  canonical form keeps its canonical bytes and digest, and round-trip golden 05's three surfaces
  keep the refusal PD-004 pins. No existing golden file changed; the absolute digest table of
  the IR tests grew by the twenty new authored documents, its 87 earlier rows unchanged.
- **The suite's gate and drawing tripwires fail when no gate for a drawing was entered** (card
  EX-42; DEC-47 §4 item (k)). A test that pins the drawing gate or LangGraph's drawing on the
  builder-primary path and extracts in its own process carries the `drawing_gate_tripwire` marker,
  registered in `tests/conftest.py`, and the check in `tests/drawing_gate.py` fails such a test,
  after its body has passed, when it made a builder-primary extraction and none of them entered
  the gate for a drawing — or, having made none, when it entered no gate at all — so the test
  fails, rather than passes, when neither the gate nor the drawing ran during it. For the marked
  test's duration the check wraps the builder-primary extraction and the gate; each wrapper counts,
  then calls the library's own function with the same arguments. Item (k)'s census lists every
  test in which a default extraction entered the builder-primary cross-check before this
  release's change of default (under Changed) and assigns each a kind; in the five test modules
  that hold its first-kind tests, the marker is on 32 test functions and one parameter, which
  between them hold every test it assigns the first kind alone, and four of the check's armed
  controls, in `tests/extraction/test_drawing_gate.py`, carry it too. The compiled path's, the
  runtime's and the disclosures' guarded children, which the census assigns the first two kinds
  at once, extract in a child process, which the marker cannot count, so they count the same two
  functions in the child and asserted that each builder-primary extraction entered the gate
  exactly once — since that change of default, in the arm that asks for the cross-check; the
  compiled path's child also pins which of its fixtures take that path, the seven whose drawing
  the gate declines, and a non-zero `ChannelWrite` count over those extractions. That change altered no existing test's extractions, moved no
  golden or fixture, and changed nothing in the installed package.
- **One flag each on the CLI and the pytest plugin asks for the cross-check, and a run that passes
  it shows the outcome** (card EX-43; ratified DEC-47). `gebra verify`, `gebra snapshot` and
  `gebra diff` take `--cross-check`, and the pytest plugin `--gebra-cross-check`, both off by
  default. Each hands `gebra.extract()` `cross_check=True` for every extraction the run makes — on
  the CLI every import-reference subject (on `diff`, every import-reference side), the flag a usage
  error where nothing is extracted; on the plugin the marker's items, `gebra_graph`,
  `gebra_verification` and the freshness marker — and the drawing is taken behind the gate, which
  may decline it. A run that passes the flag shows whether the comparison was performed or
  declined, and a decline's reason as the record gives it, in one line —
  `cross-check: requested and performed — LangGraph's drawing was compared with the builder's
  reading`, or `cross-check: requested and declined — ` and the reason — under a label of its own,
  neither a warning's nor a disclosure's, rendered from the record alone: on the CLI's stderr, for
  each extraction whose envelope carries a cross-check record, after its notes, `gebra diff`
  naming the side; in the plugin's closing `gebra` section, once per target block where the
  target's notes are, and once per item for `gebra_graph`, beside its notes, and for the freshness
  marker, which shows no other extraction note, beside any `builder-compiled-divergence` warning an
  asked-for comparison raised.
  The line is no extraction note, no finding and no run-report member: the exit code, and the run
  report outside the `builder-compiled-divergence` notes an asked-for comparison may add, are the
  same with and without the flag, with and without `--strict` or a strict policy, and what
  `gebra snapshot` records does not change. A builder, an LCEL fragment and a compiled graph with
  no builder carry no record, so a flagged run on one shows no line. `gebra.snapshot.snapshot()`
  keeps the library's default and takes no flag. The plugin gains `CROSS_CHECK_OPTION`,
  `CrossCheckRecord` and a `cross_check` keyword on `resolve_ir`, `verify_target` and
  `check_freshness`, the record carried on `Resolution.cross_check` and
  `TargetVerification.cross_check`. The CI-gate action has no input for the flag and refuses
  `--gebra-*` tokens in `pytest-args`, as it did; a `--gebra-cross-check` in the project's own
  pytest configuration or in `PYTEST_ADDOPTS` still reaches the run it starts. In the suite,
  `tests/extraction/test_cross_check_flag_surfaces.py` runs `gebra verify`, `gebra snapshot` and
  `gebra diff` without and with `--cross-check` — the first two also by `--import` — and the
  plugin's `verify_target`, `resolve_ir` and `check_freshness` without and with
  `cross_check=True`, inside the compiled path's guarded child, the gate counted there;
  `tests/cli/test_cross_check_flag.py` and `tests/plugin/test_cross_check_flag.py` run the flags'
  own entry points — `gebra.cli.main`, and inner pytest sessions over the marker, `gebra_graph`,
  `gebra_verification` and the freshness marker — in the test's process, the flagged tests under
  the `drawing_gate_tripwire` check; and `tests/report/test_cross_check_line.py` renders each
  shape of the record.
- **The cross-check asked for over the sample workflows, pinned per factory** (card EX-44; DEC-47
  §4 item (m)). `tests/extraction/test_cross_check_census.py` asks for the cross-check
  (`cross_check=True`) over every module-level `build_*` or `compile_*` factory of
  `tests/sample_workflows/` that can be called with no argument, less an exclusion list in the
  test naming each factory left out with its reason — the one fixture built for the builder path
  only, builders LangGraph's `compile()` turns down, builders the builder reading refuses at the
  boundary before the cross-check (each extracted to check that refusal and its reason), compiled
  graphs with no builder, LangChain runnables, and, on langgraph 1.0 and 1.1, two factories that
  need a 1.2 API: 113 factories on langgraph 1.2.22, 111 on 1.0.10 and 1.1.10. Every extraction
  runs inside the compiled path's guarded child, and the test pins per factory the record's
  outcome — performed, or declined with the opening words of its reason —, the delta keys of a
  divergence where one is warned, and what the extraction adds to each of the samples' 26
  ledgers, as exact sets; every armed node, router, tool and model body of the set records into
  at least one of seven ledgers before it raises, and those seven are asserted empty, for every
  factory and once the set is built. A different outcome, delta keys or ledger record, a factory
  or a ledger added to the samples or removed from them, turns it red. The child counts the
  builder-primary extraction and the gate and asserts that each extraction took that path once
  and entered the gate once inside it; the armed control beside the test, in the same child,
  shows each of the 26 ledgers recording. This changed nothing in the installed package and moved
  no golden or fixture.
- **Drift test 13, the drawing's reachable surface** (card EX-39; ratified DEC-44 §3.6).
  `tests/version_drift/` gains a thirteenth drift test beside VERSION-COMPAT §3's twelve, run on
  every matrix cell. Its fixtures place a recording object at each position the A1-D19 and A1-D44
  routes and DEC-44 §3.2's tests name — 192 fixtures on langgraph 1.2, 172 on 1.0 and 1.1. Its hard
  half extracts each through `gebra.extract()`, asked for the cross-check and by default, and fails
  the cell on a read outside the extractor's own reads — INTROSPECTION-SPEC §1 rule 3 permits
  them; DEC-44 §3.5 names the dispatch's, §4.1's and the contract walk's among them — each by the
  `gebra` function that makes it, on a node body, router, reducer or tool run, or on a socket
  tried. Its soft half takes LangGraph's drawing of the same fixtures directly, with the gate set
  aside, sockets refused and the two fixtures holding a `RemoteGraph` never drawn, and compares the
  reads per fixture with an inventory recorded per langgraph line
  (`tests/version_drift/reachable_inventory.json`, measured on local environments built to CI's
  twelve cell pins and on the project environment): a difference is a soft divergence on that
  fixture's own surface, and the cell stays green. Beside it, a soft census of the facts the gate's
  key and tests rest on. No library code changes and no golden moves
  (`tests/never_invokes_audit.md`, EX-39's entry).

### Changed

- **A member a planted object's own method kept the state reading from reading is read now, and
  where it cannot be read `gebra.extract()` raises** (card EX-40; PD-135; DEC-51 §3.9 for the
  sources of DEC-51 §3.1's class; the project owner's word, 2026-12-23). With the reads EX-40 makes
  (under Fixed below), a member of `builder.channels` that the mapping's own method kept from the
  reading, a key's channel or annotation that the key's own methods kept from it, and a pydantic
  model's or a dataclass's field that a field name's own `__eq__` hid from the defaults read are
  read now — by reads this change leaves as they were. The routes, among them: a member left out of
  a `dict` subclass's own `items()`, of an `OrderedDict`'s own (a member in its storage alone), or
  by an `items` set on the instance; answered there with another value; ordered behind another
  spelling of one key; behind a mapping's own `items()`, or a read of its `__class__`, that raised
  (there the move is from that exception); behind a `str`-subclass key whose own `encode` refused,
  or whose own `__hash__` and `__eq__` made the duplicate test answer a collision — these two on
  CPython 3.10–3.13 only, and with no edit of the builder, since a functional `TypedDict` delivers
  both the key and the member; and a `model_fields` member or a dataclass field that a lookup by the
  raw field name did not find. Where such a member carries code of its own, those reads run it as
  they run it for a member held in plain sight — among them the stock-channel test's hash of a
  channel's class, `typing.get_origin`'s read of a declared type's `__class__`, the reducer naming's
  hash of a reducer's class, and a `model_fields` member's `__class__` or attribute access — and
  where that code raises, the exception leaves `gebra.extract()` as raised: DEC-51 §3.9 is the rule
  for these sources, an exception out of a read of an author's object (DEC-51 §3.1). Where the
  member is one the reading cannot read, `gebra.extract()` raises what the same member raises held
  in plain sight under its key's or field name's exact `str`, from the same function: among them a
  `LastValue` channel left half-built (an `AttributeError` from its `ValueType`), a typing alias
  with its `__origin__` removed, a half-built `dataclasses.Field` or pydantic `FieldInfo`, and a
  `BinaryOperatorAggregate` with no `operator` (each an `AttributeError`). One kind is named apart:
  a channel whose declared type is a typing alias whose `__args__` was set by hand to a value of no
  class of the author's own that cannot be iterated (`5`, say) makes `gebra.extract()` raise the
  interpreter's `TypeError` (`'int' object is not iterable` for `5`) from the state reading's own
  iteration of the alias's arguments, as the same alias held in plain sight does — an error no rule
  covers yet, accepted by the project owner the same day. Before this change, and in the released
  `0.2.0` (that wheel's code run as a source tree on the same environments, for the graph handed to
  `gebra.extract()`), each such source returned a document, or behind a mapping's own method that
  raised, that method's exception. What an adopter sees: for such a source that returned a document,
  `gebra verify`, `gebra verify --strict` and `gebra snapshot` now exit `2` on their crash path,
  with its invitation to report the crash, where they reported on the document (exit `0` for the
  source measured, a half-built channel left out of a `dict` subclass's `items()`), and a graph that
  mounts such a builder as a subgraph raises the same out of `gebra.extract()`.

- **Every extraction path stamps `ir_version` off the document it built** (card EX-24; IR-SPEC
  §8's lowest sufficient minor). The builder, compiled-only and fragment paths each build the
  document, read its floor over every level and every member, and stamp that; before, the
  builder path read a list of its own 1.2 constructs and the other two read their edges alone,
  which a declared `join_key` would have left below its floor — measured with the two slots
  declarable and the fragment stamped as before, `gebra.extract()` of a fragment whose child
  declares `join_key` ended with the document model's `ValidationError`. For a workflow that
  declares neither slot the stamp is the one each path wrote before — every committed golden keeps
  its bytes, and no test that pins an existing document's stamp or bytes moved. Every
  `contract-inferred` warning's `claims_not_upgraded` now lists `projection` and `join_key`
  after the five slots it listed, so that warning's `detail` moves for every workflow that
  infers a slot — outside hash scope; no `graph_version` moves.

- **Re-extraction under `ir_version` 1.2 is a format migration, and a mounted graph's level is
  diffed and counted** (card SD-15; IR-SPEC §8 as ratified by DEC-39 §3.7, DEC-40 §3.7 and DEC-43
  §3.1; DEC-39 §4 and DEC-40 §4). Two documents are a *format-migration pair* when the newer one
  needs a later `ir_version` than the older — the lowest version each one's constructs require,
  never the stamp — as the 1.2 extraction of a workflow does beside a 1.0 or 1.1 snapshot of it
  when the workflow mounts a compiled graph, holds an all-of barrier or a managed value, or has a
  router whose `Literal` hint differs from its `path_map`. Such a pair is compared once the newer
  document is down-projected to the older's version (`gebra.ir.down_project`): what is left is
  counted as any change is, and when nothing is left no V.S.F.E counter moves. Every surface says
  so in one phrase, `format migration: ir_version 1.1 -> 1.2` with the two versions:
  - *`gebra.versioning`*: `format_migration(before, after)` names the pair (a `FormatMigration`
    of the two versions), and `changed_components`/`next_version` count only what is left. The
    slices descend into every mounted graph's level (its topology S, its contracts and own
    `runtime` F, its state schema E), and a node's `barriers` is S; `components_for_path` reads a
    path under `nodes[].subgraph` at the mounted graph's level. A 1.0 or 1.1 document's slices are
    unchanged.
  - *`gebra.diff`*: `WorkflowDiff` gains `format_migration`, `barriers` (each node whose groups
    moved), `levels` (one `LevelDiff` per mounted graph whose level differs, recursively) and the
    property `pure_format_migration`; on a pair that is one, the deltas are what is left after the
    down-projection. `KeyDeclaration` names a state entry's `managed` flag.
  - *The store and the recorder*: a pure format migration is recorded, never refused — under the
    stored label's counters with a `+ir<version>` suffix (`1.2.3.3` → `1.2.3.3+ir1.2`, a new file;
    the stored snapshot is never rewritten), and the history row records the two floors — the
    lowest `ir_version` each document's constructs require, which for an over-stamped stored
    document is not its stamp (`SnapshotRecord.format_migration`,
    `gebra.store.FormatMigrationRecord`), which moves
    `meta.yaml`'s `store_version` to `"1.1"`; a store with no such row keeps `"1.0"` and every
    byte. A migration beside an edit bumps what the edit moves, and its row records the migration
    too. `gebra.versioning.migration_label`/`parse_store_label` write and read such a label, and
    `gebra.versioning.Version`'s grammar is unchanged. A `0.2.x` build refuses a `meta.yaml`
    stamped `"1.1"` (its model admits `"1.0"` and no `format_migration` member), so a store
    this release has recorded any format migration in — a 1.0 → 1.1 one too, whose documents
    `0.2.0` reads — is no longer readable by `0.2.x`.
  - *Lineage*: a step carries the row's `format_migration` (`LineageStep.format_migration`, and the
    lineage document's `step.format_migration` where a row records one); `compare()` returns the
    diff above.
  - *Freshness*: a fifth state, `migrated` — a format migration of the stored snapshot that
    differs from it in nothing once read at the lowest `ir_version` the stored document's
    constructs require — whose remedy is a re-snapshot; the `gebra_freshness` item passes on it with a
    `GebraFreshnessWarning`, as on `restamped`. A migration beside an edit is `stale`, its summary
    naming the migration beside the counters.
  - *The CLI* (CLI-SPEC §7's SD-15 note): the stamp-only line and the recorder's refusal of
    that pair now call it "a stamp change at equal floors, neither a format migration nor a
    workflow migration" (IR-SPEC §8); `gebra diff` prints the migration line and exits `0`
    with or without `--exit-code` when nothing else moved, renders a moved `barriers` group and a
    `child level of node <id>` section per mounted graph that differs; `gebra snapshot` and `gebra
    history` name the migration; a `+ir1.2` label is a stored side every verb resolves (CLI-SPEC
    §2.2 rule 1).

  What this means for a store `0.2.0` wrote: re-snapshotting an unedited workflow of the four
  shapes above records `<label>+ir1.2` and moves no counter, where this development line until now
  refused it (exit 2) or counted an E or S move; and between two 1.2 documents an edit inside a
  mounted graph is diffed, counted and recorded, where both verbs refused it as a defect of the
  diff engine. Two limits, stated: an edit made inside a mounted graph since the `0.2.0` snapshot
  is not reported by that first pair, which reads the older document's single node for it — the
  first 1.2 snapshot is the baseline such edits are counted from; and the engine names every pair
  whose newer document needs a later version a format migration, so a source edit that adds a
  router whose targets are decided at run time to a 1.0 workflow is reported as a format migration
  from 1.0 to 1.1 *and* an S move. DEC-45's disclosed exception and the top-level `checkpointer`
  correction of DEC-44 §3.3 and DEC-48 §3.5 (the entries below; the second is card EX-38's) are
  counted as such a residual is. Measured with the released `0.2.0` (its wheel from PyPI, one
  environment): for a workflow mounting a compiled graph and one with two all-of barriers, the
  document `0.2.0` writes is byte for byte this release's down-projected to its version. No golden,
  store golden or report member moves.
- **Run reports are `report_format` `1.5`, up from `1.4`** (card CLI-25; DEC-35 §3.3 — one
  `report_format` MINOR per release, and for this release only if a member moves). The member that
  moved is `subject.ir_version`, which admits `"1.2"`: a report over a document stamped `"1.2"` —
  the stamp `gebra.extract()` writes for a workflow that mounts a compiled graph it expands, or
  holds a managed value, an all-of barrier or a router `Literal` hint carried as a `codomain` (cards
  EX-21 and EX-23, below) or a declared `join_key` (card EX-24, above), and for an LCEL runnable
  whose node ids carry an `assign`, `each` or `leaf` segment (card EX-25, below) — carries it. The
  report's model has admitted it since IR 1.2
  landed (card IR-09) and `gebra verify` has written it since EX-21, under `report_format` `1.4`,
  whose specification typed the member `"1.0"` or `"1.1"`; REPORT-FORMAT-SPEC §1.6 gains the `1.5`
  row, opened late for that reason. Nothing else about a report's schema moves: no member is added,
  removed or retyped — the JSON schema of the run-report models at `v0.2.0` and now, prose
  descriptions set aside, differs in the stamp and in that one enumeration, a comparison
  `tests/verify/test_report_format_census.py` now holds — and this landing changes no exit-code
  derivation, finding set or strict-mode reach (what the validators now find inside a mounted graph
  is card VAL-18's, below); the human and SARIF renderings, which carry no `report_format`, are
  unchanged by it. What a reader of `1.4` reports meets, measured with the released `0.2.0` (its
  wheel from PyPI, in one environment): its models and its `gebra display --report` refuse a `1.5`
  report by its stamp, and its models refuse a report carrying `subject.ir_version` `"1.2"` at that
  member, stamped `1.4` or `1.5` — so the `1.4` reports carrying `"1.2"` that builds between IR-09
  and this landing wrote were already ones `0.2.0` could not read. A reader that takes the fields it
  knows off the parsed JSON, as REPORT-FORMAT-SPEC §1.6 advises, meets the stamp `"1.5"` on every
  report, and `"1.2"` in `subject.ir_version` on a report over a document stamped `"1.2"` — every
  document carrying a 1.2 construct is, and an IR document may carry the stamp without one; in an
  extraction note's `detail`, a JSON object the specification leaves open, it meets `reason` where
  `0.2.0` wrote `child_expansion`, and `level` on a record about a mounted graph's level (cards
  EX-21, EX-22 and EX-45, below); and a node id may carry an `assign`, `each` or `leaf` segment,
  which the IR's grammar admits since IR-09 and `gebra.extract()` writes since EX-25. In this build
  `gebra display --report` refuses a `1.4` report file, naming `1.5` — re-run `gebra verify` to get
  a `1.5` one. The JSON report and CLI goldens are re-stamped, the stamp the only byte that moved in
  each.
- **`gebra.extract()` writes the three derived `ir_version` 1.2 slots — a managed value as a
  marked state entry, an all-of barrier on its target node, and a router's distinct `Literal`
  codomain on its edge** (card EX-23; ratified DEC-40, DEC-46 and DEC-50). Each was kept, in
  part, beside the document — the managed keys in `managed_state_keys`, a barrier in its
  `barrier-flattened` warning, a distinct hint in a `router_codomains` record on the builder path
  — and is now in it; a managed entry's type is read for the first time.
  - *Managed values.* A managed value the builder holds as no channel — LangGraph's
    `RemainingSteps` and `IsLastStep`, or a `ManagedValue[V]` subclass of your own — is the state
    entry `{type: V, managed: true}`, its type the manager's value parameter (`int`, `bool`, …),
    read off the first class in the manager's MRO that names `ManagedValue[...]` (a `V` that is a
    type variable there, as through a generic intermediate class, is warned
    `state-type-unrepresentable`); it never carries `optional` or `reducer`. The top level's managed keys stay
    listed in `managed_state_keys` — none, now, for a `builder.managed` placed by hand that is no
    `dict`, whose keys were listed before by iterating it. A key the builder also holds as a
    channel stays its channel's plain entry, warned `state-key-managed-and-channel` (DEC-46). No
    managed entry is written, each warned, for two keys that normalize to one name
    (`state-managed-key-collision`), a key holding a lone surrogate (`state-key-unserializable`), a
    manager naming no value parameter or one with no spelling (`state-type-unrepresentable`), a key
    that is no `str` (`state-key-not-a-string`), or a level whose `builder.managed` — or, beside a
    managed key, `builder.channels` — is no `dict` (`state-managed-not-compared`). P-04 reads a
    managed key as written at `START` and P-02 as any state key (card VAL-18): measured, a loop
    whose node declares `@gebra.variant(key="remaining_steps", measure="value")` now passes P-02 by
    that variant, where it failed before with the key outside the state.
  - *Barriers.* A `waiting_edges` group of two or more distinct members into a node —
    `add_edge(["a", "b"], "c")` — is carried on `c` as a `barriers` group, beside `c`'s ordinary
    in-edges, which are written as before, and each such node gets one `barrier-read-per-edge`
    disclosure saying the validators read its in-edges one by one. `barrier-flattened` is never
    emitted any more — a group into END or of one distinct member draws no warning, and the code
    stays in the vocabulary, so an envelope that carries it still loads. `add_edge([], END)` is
    nothing at all; an empty group into a node is warned `waiting-edge-group-empty`. A group
    placed in `waiting_edges` by hand, not into END, that names no node is written as its edges
    and warned `waiting-edge-group-names-no-node`; one into END keeps the END rule, its members
    `finish` members, warned nowhere. One naming `START`, `END` as a member or a name holding a
    lone surrogate refuses the object, as before; so now does one naming a name that is no `str`
    (an untyped `TypeError` before) or held in something other than a `tuple` (a `frozenset` of
    members or a `list` group, which extracted before).
  - *Codomain.* The `Literal` return hint of a `.branches` router other than the conditional
    entry, whose edge is `conditional` beside a non-empty `path_map`, is written as the edge's
    `codomain` where its labels differ from the `path_map`'s keys — sorted, never merged into the
    `path_map`; the hint is read by the exact shape `Literal[...]`, a union of them with `None`,
    `Annotated` or `Command[...]` around one — a `Literal` nested deeper is no codomain. The
    conditional entry, a `send` router and a router with an empty `path_map` carry none. A hint
    with a member the label dispatch cannot spell, or a union mixing a `Literal` with another
    type, declares none and is warned `router-codomain-unspellable`. The `router_codomains` record
    is no longer written — beside a codomain the edge carries, or for a hint that declares none —
    and the member stays.
  - *Strings with no UTF-8 form.* A `path_map` label a `conditional` edge carries, or a branch name
    an edge carries as `condition`, that holds a lone surrogate refuses the object (inside a mounted
    graph, the graph is left as one node, `child-refused`), where the document had no
    `graph_version` before; a conditional entry's labels and name, and a `send` router's labels,
    are not refused.
  - *What moves.* A workflow with a managed value, an all-of barrier or a `Literal` hint carried
    as a `codomain` re-extracts to an `ir_version` 1.2 document with a new `graph_version`, which
    the released `0.2.0` refuses to load. Every other document is byte for byte what it was, the
    sources the new warnings name included. The refusals the bullets above call new are new: a
    `waiting_edges` name that is no `str`, a group or member holder that is no `tuple`, and a
    `conditional` label or a branch name holding a lone surrogate — `gebra verify` exits 2 on such
    an object, with or without `--strict`. No exit code moves for a warning: extraction warnings
    and disclosures are extraction notes, which no strict flag promotes, so `gebra verify --strict`
    exits as before for every source this entry names a warning for. Reading the slots runs no
    node, router, reducer or manager of the workflow (`tests/never_invokes_audit.md`, EX-23's
    entry). Four conformance goldens are added (`builder-managed-value`, `builder-barrier`,
    `builder-codomain`, `builder-keyless`), and every other golden kept its bytes.
  - *Stored snapshots.* Beside a 1.0 or 1.1 snapshot of an unedited source, the re-extraction is a
    format migration (DEC-40 §3.10), recorded as one and counted nowhere since card SD-15 (the
    entry above) — unless the source is also of a shape another entry names a counted move for,
    such as a top-level `checkpointer` outside LangGraph's domain (card EX-38, below), whose F move
    is then the pair's residual; until card SD-15 the store counted a managed value an E move and a
    codomain an S move, and refused a barrier (exit 2) with `gebra diff` reporting a stamp-only
    move.
- **`gebra.extract()` takes nine kinds of LCEL runnable it refused as a whole object, and reads the
  two that compose inside a chain** (card EX-25; ratified DEC-40 §3.5 — the `ir_version` 1.2 node-id
  tokens `assign`, `each` and `leaf` — and DEC-51 §3.3, what a read that raises gives there). All of
  it is about a runnable handed to `gebra.extract()` itself: a chain bound to a node of a graph is
  one node, as before.
  - *A bare object.* A bare `RunnablePassthrough`, `RunnablePick` or `RunnableGenerator`, or a bare
    prompt template, output parser, language model or tool, raised `ExtractionError`
    (`construct-not-carried`); it now extracts as the one-node document `%leaf[0]`, carrying the
    contract and the `prompt_digest` or `config_digest` the same object carries as a step of a
    chain. A passthrough given a function, or a generator, holds an opaque body: where a contract
    slot takes its default there, it is warned `opaque-lambda` beside the default, as a lambda is —
    at the root only. A contract declared on a generator's function is not read, there or in a
    chain, as before; the generator's `opaque-lambda` warning says so, and its `attachment_options`
    name the sidecar alone, though the default's own text, which it quotes, names the decorator
    too. The first three classes are taken by exact type, the other four by their base class, read
    from the object's type and never from the object; an author's subclass of one of those four is
    a `%leaf[0]` too, unless it also derives from a composite base: it is then named by that kind
    and warned `lcel-composition-not-stock`. Still refused, with the same error and reason (the
    message's list of the kinds this build emits now names ten): an object whose `__class__` claims
    one of these classes, or an assign's or an each's, and whose type is none of them; a retriever,
    a `RouterRunnable`, and an author's own `Runnable` derived from none of those base classes and
    no composite one; a subclass of the three exact classes; a `BaseGenerationOutputParser` subclass
    (it is no `BaseOutputParser`); and a configurable runnable.
  - *`assign` and `each`.* A `RunnableAssign` — what `RunnablePassthrough.assign(…)` builds, and the
    last step of the chain `Runnable.assign(…)` builds — is a frame whose children are its mapper's
    branches by key, `%assign[ctx]`, and a `RunnableEach` — what `.map()` builds — a frame whose one
    child is the runnable it maps over, `%each[0]`; a prompt or a model inside one now carries its
    digest, as anywhere else in a chain. As a chain step the frame keeps its id and the ids beneath
    it are new; bare, it was refused and is now extracted. A bare `each` whose mapped function
    declares a contract is warned `fragment-root-contract-not-carried`, as a bare binding or retry
    over one is, though its child carries the contract. A mapper whose class is neither
    `RunnableParallel` nor the parametrization those constructors build is not read — the frame has
    no children, warned `lcel-composition-not-stock` — and a subclass of `RunnableAssign`, or an
    object of the base `RunnableEach` derives from or of another subclass of it, is warned so too,
    as other composite subclasses are, its composition unread: at the root it is named
    `%assign[0]` or `%each[0]` where it was refused; inside a chain the warning is new and the
    document is as it was. That warning's message now says that the fragment walk reads none of the
    subclass's composition while its contract chain still reads its wrapper members, so the one the
    other composite subclasses already drew reads the new text; it stands beside the document, and
    no document's bytes move with it. On the 2.11 and 2.12
    lines of pydantic the parametrization is one class to a thread, and to a context that does not
    share pydantic's cache (a copy of one that holds it does), so a stock `assign` built in one
    thread and extracted in another is declined there (measured on 2.11.0, 2.11.10 and 2.12.5
    beside the suite; CI installs neither line); at 2.13.4 and the later ones tested it is one for
    the process.
  - *A branch key a node id cannot spell.* An empty key, and one that holds a lone surrogate, have
    no selector: that frame's children are named by index and warned `lcel-map-key-not-carried`, as
    they are where two keys are one in NFC; the warning's message now names all three cases. A
    `RunnableParallel` with such a key, at the root or as a chain's step, ended the extraction in
    `NodeIdError` and extracts so too.
  - *A compiled graph inside a chain*, under a frame of any kind — a sequence's step, a branch of a
    parallel, an `assign` or a `RunnableBranch`, a runnable a lambda captures, what an `each`, a
    retry, a fallback or a binding holds — stays one node, never expanded, and is now disclosed
    `subgraph-read-as-one-node` (`reached-from-body`, the read named `fragment-walk`) at its id; the
    disclosure changes no document.
  - *A read that raises.* What gebra reads of these objects it reads through their own attribute
    access. Among the reads are a wrapper member (`__wrapped__`, `func`, `afunc`, `coroutine`,
    `bound`), the `__dict__` or `__class__`, a model's field or its type's `model_fields`, what a
    tool's `args_schema` answers, the function a lambda holds, its globals and the objects its body
    names, a contract set by hand, and the keys and container of an `assign`'s mapper where they
    were set by hand; and every child of every chain is now asked whether it is a compiled graph.
    Where an author's class answers a read with code of its own, or a type check reaches a hook of
    an author's class, that code runs, and what comes out of it leaves `gebra.extract()` as it was
    raised — the author's exception, or the interpreter's or a library's over what the author's code
    answered — as it already did wherever these reads and checks were made. This is a ruled change
    to what extraction emits, disclosed by name, and not a correction under the extractor freeze's
    correction paragraph. A source every release extracts now ends with that exception where it is a
    chain handed to `gebra.extract()` directly that holds an `assign` whose branch, or an `each`
    whose mapped object, raises in one of these reads or checks; one of whose children has a type
    that meets an author's hook on a `Pregel` subclass — its `__subclasshook__`, or its metaclass's
    `__subclasscheck__` — that answers for the root's type and raises for the child's; or, on
    pydantic 2.11, one that holds a child no kind names whose type meets a raising hook on an
    author's `RunnableAssign` or `RunnableEachBase` subclass (measured on 2.11.0 and 2.11.10 beside
    the suite; CI installs no 2.11). A root every release refuses with the typed
    `construct-not-carried` ends with the exception instead where one of these reads raises: an
    `assign` or `each` subclass, an author's subclass of one of the four base classes, a stock leaf
    whose field holds such an object, an exact `assign`, `each` or passthrough that holds one, and
    on pydantic 2.11 a root that stays refused whose type meets such a hook. `gebra verify`, with or
    without `--strict`, and `gebra snapshot` then exit `2` on their crash path, with the traceback
    and the invitation to report the crash (a `KeyboardInterrupt` exits `130`): for such a chain in
    place of a verdict or a snapshot, for such a root in place of the refusal's message. Five
    answers are what they were: an `AttributeError` out of a wrapper member's read is the member's
    absence; one out of the `__dict__` read is no attached contract (for a pydantic model pydantic
    then answers with the model's own dictionary, and a contract there is still found); one out of a
    model field's read is the `model-field-unreadable` warning and no `config_digest`; one out of
    the type's `model_fields` is a `config_digest` that takes in no field, with no warning; and a
    tool's `args_schema`, or its model's `model_json_schema()`, that raises an `Exception` is the
    `annotation-invalid` warning whose rule is `tool-schema-unreadable`.
  - *A fallback or a binding over a callable, and a contract no declaration made.* Most of these
    need no class of an author's in the chain. Asked for a wrapper member it lacks, a fallback, a
    binding or a configurable runnable of langchain-core's looks at the callable that the runnable
    it holds is made of — its annotations, its signature or its names — and what that raises leaves
    the extraction, as at every place one was read before; an `AttributeError` alone reads as the
    member's absence, so the contract of a function whose annotation names a missing attribute is
    not found at the node of a fallback over it. A fallback (`.with_fallbacks([…])`) over a lambda,
    a passthrough or a tool evaluates the annotations of its function: a call in one runs, and one
    that cannot be evaluated ends the extraction in the error its evaluation raises, `NameError` for
    a name imported under `TYPE_CHECKING`, `SyntaxError` for quoted text that is no Python
    expression and `TypeError` for a union with a quoted name among them; and on CPython 3.10 one
    that evaluates, but to a subscripted built-in — a return hint `dict[str, Any]`, `list[str]` or
    an `Optional` that holds one — ends it in `TypeError` too, raised where langchain-core asks
    whether the hint names a runnable class. The annotations of a class used as the callable are
    evaluated too, and so are those of an object whose class annotates a field (from CPython 3.14
    on, where its module has `from __future__ import annotations`); for such an object that answers
    no `__globals__`, one held as text, quoted or under that import, that names anything but a
    built-in ends the extraction in `NameError`; one that answers `__globals__` has its annotations
    evaluated in the namespace it answers, where a call written in one runs. Before CPython 3.14 a
    `functools.partial`, an `operator.itemgetter` or another callable object that is no function,
    method or class and answers no `__annotations__` ends it there in `TypeError`, for whose text
    the `__repr__` of the object, or of what it holds, is run. A binding (`.bind(…)`,
    `.with_config(…)`, `.with_types(…)`, `.with_listeners(…)`, or a configurable runnable over one)
    takes the callable's signature: a built-in whose signature Python cannot give, as in
    `RunnableLambda(str)` — `dict`, `int` and `max` are others — ends the extraction in
    `ValueError`, and so does an `itemgetter` on CPython 3.10; and on CPython 3.14 the
    langchain-core lines tested evaluate a deferred annotation for it in the annotation's own scope,
    where a call written in it runs — under a fallback too, and at a chain's step and a graph's node
    as before — and the older two, 1.1.3 and 1.3.3, end it with the same `NameError`. A binding or a
    configurable runnable made to hold itself, a fallback made its own `runnable`, or two bindings,
    or a fallback and a binding, made to hold each other, ends the extraction in `RecursionError`,
    as at a chain's step before. And a `NodeContract` set on a function by hand, or changed by
    `model_copy(update=…)`, whose value the contract resolution cannot take ends it in the error it
    ends in wherever a contract is read, among them pydantic's `ValidationError` and
    `PydanticSerializationError`, `UnicodeEncodeError`, `UnicodeDecodeError` for bytes or a
    `bytearray` that are not UTF-8, and `RecursionError` for an `args_schema` that holds itself,
    holds a list that holds itself, or is nested deeply, as measured at 5,000 levels where 50
    extract (the entry on a declared `args_schema`, card EX-50, has `PydanticSerializationError` and
    `UnicodeEncodeError`). With one of these in an `assign`'s branch the chain extracted before, the
    `assign` one node, and `gebra verify` and `gebra snapshot` now exit `2` on it; at a root the
    error stands where the refusal stood.
  - *What moves.* A chain handed over that holds an `assign` with a branch, or an `each`,
    re-extracts to an `ir_version` 1.2 document with a new `graph_version`, which the released
    `0.2.0` refuses to load (measured on the three goldens below): a format migration, recorded as
    one and counted nowhere (card SD-15, above) — on four such sources, against the documents
    `0.2.0` wrote, the newer down-projected to `1.0` is the older byte for byte apart from
    `ir_version`, and no component moves. A whole object that was refused gets a first document.
    Every other document an extraction returns is byte for byte what it was — a graph with such a
    chain bound to a node, a chain whose `assign` or `each` is not read (the warned shapes above),
    the `lcel-composite` and `lcel-tool-bound` goldens and the drift suite's `lcel-fragment` among
    them. The validators read the nodes beneath the frame as they read every nested node, so an
    unedited source can draw a finding it did not: measured, an `assign` branch that declares
    `deterministic=True` beside a `network` effect draws P-08's `deterministic-llm-seed-unpinned`, a
    WARNING, and `gebra verify --strict` exits `1` where it exited `0`; and one that declares an
    `irreversible` effect beside an `idempotent=True` with no key draws P-06's
    `irreversible-with-keyless-idempotent`, FATAL, and plain `gebra verify` and `gebra snapshot`
    exit `1` where they exited `0`. A chain that holds none of the new shapes can end in an error
    where it extracted: where a child's type meets an author's hook that raises for it, as above.
    Reading the new shapes runs no runnable, generator or graph; it can run code written in an
    annotation and an author's object's own hooks, as listed (`tests/never_invokes_audit.md`,
    EX-25's entry). Three conformance goldens are added (`lcel-assign`, `lcel-each`, `lcel-leaf`),
    and every other golden kept its bytes.
- **The five validators read a document carrying `ir_version` 1.2 members, level by level** (card
  VAL-18; ratified DEC-39 and DEC-40 — PROPERTY-CATALOG-SPEC §0.3's subgraph-levels, barriers,
  `codomain` and managed-value conventions). Where a node carries a mounted graph's level
  (`subgraph`), every property checks that level as it checks a graph — the level has its own
  `entry` and `finish`, so its own `START` and `END`, its own nodes, edges, state schema and
  `runtime`, and each property reads there what it reads of any graph — and the node that mounts
  it stays one node of its own level, checked by its own declarations and never by what is inside
  it. One property is still one report: the findings of every level are merged and ordered once
  by the property's own rule, each node-quantified list in a passing witness is the union of the
  levels' own, and a node is named by its full path. A reference a level writes resolves against
  that level's nodes alone, and a key of one level's state is not a key of another's, even under
  the same name. P-02 composes the levels by rule: the certificate is written once, `START` first
  and `END` last, with each level's own order between them, and the cycle census is kept only
  while every level's is complete and their total is within the cap of 16; a level that declares
  no `runtime.recursion_limit` of its own reads the nearest one declared above it as its witness,
  a loop that budget alone covers passing with the same warning-grade note under its full-path
  ids and the declaration listed once, where it is declared. So a mounting graph that passed
  before can fail now: a mounted graph whose loop declares no bound at any level fails P-02 at
  its own level, and one holding a node no edge reaches fails P-01, where `gebra verify` passed
  both with the mounted graph unread. A `managed` state key is written at `START` for P-04
  (beside any upstream node declaring it among its outputs), and to P-02 it is a state key like
  any other — a recognized guard over a managed `int` with a wired exit is a witness, the flag
  alone is none. A node's `barriers`, an edge's `codomain` and the `projection` and `join_key`
  slots are read by none of the five, so a barrier target's reads are decided one in-edge at a
  time, as before. Every 1.0 and 1.1 document is read exactly
  as before — every 1.0 and 1.1 corpus document and committed golden keeps its reports byte for
  byte (the three committed 1.2 goldens now report their mounted levels), and
  `tools/golden_harness.py --report` and `tools/corpus_green.py --strict` print what they printed.
  No condition ID or report member moves, and this landing moves no `report_format` (the
  release's `1.5` is CLI-25's, above). Two costs of reading each
  level on its own are stated on the P-04 and P-06 pages: where a mounted graph's level flags a
  key only it declares, as extraction does for every key of a single-schema builder, a read of
  that key before any node of the level writes it is reported by no level; and a run that
  repeats a mounting node repeats the graph it mounts without that repetition being attributed to
  the mounted graph's nodes. What crosses between two levels is P-10's question, which no
  validator in this release answers. On a nested document two strings the run report renders
  can be untrue: `edge-target-undefined`'s rule copy, "Edge endpoint names a node that does
  not exist", for a reference naming a node of another level, and the census note's
  "enumeration stopped at the cap" where every level's census completed and only their total
  passed 16; and "the graph-level recursion_limit" does not say which level declared it. This
  build's human, SARIF and display renderings word none of these per level. `gebra.verify.graph` gains `document_levels`, the one
  enumeration of a document's levels, and `build_graph_model` accepts a level's document.
- **A compiled graph mounted as a node is extracted, and re-extracting an unchanged source that
  mounts one moves its digest** (card EX-21; ratified DEC-39, DEC-48, DEC-49). A compiled
  `StateGraph` that is a node's own bound object is written under that node as its `subgraph`:
  its nodes under `parent/child` ids, its edges, its own `entry`, `finish` and state schema, and
  a `runtime` where it has interrupt gates, a `checkpointer` of `True`, `False` or a saver, or a
  `gebra.recursion_limit` declared on its builder. A graph it mounts is written under it the same
  way, to any depth. The source may be a builder, or a compiled graph that still has its builder.
  Nothing is added where the two levels meet: the mounting node keeps the contract and the edges
  it had, and no edge joins them. A document that carries such a level is stamped `"1.2"`, which
  the released `0.2.0` refuses to load; every other document is byte for byte what it was. Reading
  a mounted graph runs no node, router or tool of it and takes no drawing
  (`tests/never_invokes_audit.md`, EX-21's entry); a cross-check the caller asks for may still
  draw it with the rest, behind the drawing gate, as before.
  - *What stays one node.* A mounted graph that holds no `StateGraph` builder, one already being
    read at an enclosing level, one whose `checkpointer` gives no value to read, and one extraction
    refuses. Each is disclosed as `subgraph-read-as-one-node`, its `detail` carrying the `reason` —
    `no-builder`, `re-entered`, `checkpointer-unreadable` or `child-refused`, the last with the
    refusal's own code, message and place — where it carried `child_expansion`. A graph only
    LangGraph's own discovery finds, one a node reaches through a sequence or a closure, say, is
    disclosed with a reason of its own, at the top of a compiled graph and at each expanded
    level whose discovery is made (the entry below).
  - *Each property checks a mounted graph's level as a graph of its own* (card VAL-18, the entry
    above): a finding inside an expanded one names the node by its full path, and it carries no
    disclosure; what crosses between its level and the one above is P-10's question, which no
    validator in this release answers, and no report says so. `gebra display` draws it as one
    node.
  - *Stored snapshots.* What this adds to the re-extraction of an unchanged source is a format
    migration (IR-SPEC §8) — a source can also hold, at its top level, a routing declaration of
    card EX-37's, whose edge is a workflow change. Since card SD-15 (the entry above) the store,
    the diff, lineage and the freshness check record it as one, and a mounted graph's level is in
    every counter's slice: between two 1.2 documents an edit inside it is diffed and counted.
    Until that card the re-snapshot was refused (exit 2), `gebra diff` reported a stamp-only move,
    and an edit inside the mounted graph alone was refused as a defect of the diff engine.
  - *Warnings and contracts.* A mounted graph's own extraction warnings join its parent's — a
    `contract-defaulted` for each of its nodes that declares no contract among them, so a source
    that had no warning can have some now. A warning about one of its nodes names it by its full
    path, and one about the level carries the mounting node's id as `level` in its `detail`. A
    sidecar entry keyed by such a path (`[nodes."search/rank"]`) applies to that node, where it was
    reported `annotation-unknown-node`, and a compensation hook declared in the mounted graph's code
    is written under the mounting node's path. A mounted graph's `checkpointer` that is none of
    `None`, `True`, `False` and a saver is warned as `unsupported-construct`
    (`checkpointer-outside-domain`) and written as no member. A managed value a mounted graph
    declares (`RemainingSteps`, say) is in no `managed_state_keys` list, which is the top level's;
    since EX-23 it is a marked entry of the mounted graph's own state schema (above).
  - *Parents that raise now.* Outside the refusals above, what reading a mounted graph raises is
    raised for the graph that mounts it, which extracted before. Such a mounted graph has a
    `checkpointer` read that raises anything but `AttributeError`; an interrupt-list read, or a read
    of its builder, that raises (a property of a subclass of LangGraph's compiled graph or of
    `StateGraph`, say); a node name, a plain edge's end or a branch name that is no `str` (a
    `waiting_edges` member or target that is no `str` is refused since card EX-23, so such a
    mounted graph is left as one node, `child-refused`, and its parent extracts; a state key that
    is no `str` gets no entry and one record since card EX-40, under Fixed below); two node
    names that are one name after Unicode normalization; or a retry policy, or a contract set by
    hand past its own model, that the IR cannot hold. `gebra verify` exits 2 on such a parent.

  `tests/extraction/golden/conformance/` gains `builder-subgraph` and `builder-subgraph-nested`. One
  drift golden moves, `drawable-fidelity`, whose fixture mounts a compiled graph; the drawing
  committed beside it does not.
- **Each expanded level of a document has its own subgraph discovery where LangGraph's own
  classes allow it, every record of a graph left as one node says why, and an asked-for
  cross-check compares the expanded levels the drawing shows** (card EX-22; ratified DEC-39,
  DEC-48). No document moves, and no digest; what moves is in the envelope.
  - *A reason on every record.* A graph only LangGraph's own discovery finds is disclosed as
    `subgraph-read-as-one-node` with `reason` `reached-from-body` — held inside a node, in its body,
    a sequence step or a lambda, rather than mounted as it — and, on a compiled graph with no
    builder, every graph that discovery finds with `compiled-only`. No record this release writes
    carries `child_expansion`: each carries one of the six reasons of INTROSPECTION-SPEC §4.1. A
    record `0.2.0` wrote, which carries `child_expansion` and no reason, still validates.
  - *A mounted graph's own discovery.* A mounted graph that is expanded is a compiled graph,
    whether a builder or a compiled graph was handed in, so the same discovery is made of it, under
    the same order and the same key — its getter called only where it and every graph it would
    reach are LangGraph's own stock objects, and the discovery calls nothing of a subclass of
    LangGraph's graph classes. What it finds is in that level's `child_levels` record
    (`subgraphs`, by full path), and a graph it finds that is held inside a node of that level is
    disclosed there; a record of a mount inside a mounted graph names the reads made at that level.
    On a builder handed in, this is the first call of LangGraph's `get_subgraphs()` the extraction
    makes, and it is made only of an expanded level.
  - *A mount that implements LangGraph's Pregel protocol and is no graph of LangGraph's* — a
    `RemoteGraph`, say — is disclosed `no-builder` on a builder too, where before only a compiled
    graph's discovery could find it. It is never expanded, and none of the protocol's methods —
    `invoke`, `stream`, `get_graph`, `get_state` and the rest — is called. Of the object,
    extraction reads what it reads of every node's bound object: its `__class__` for each class
    check, its `__dict__` for a carried contract, and the attributes the contract walk follows
    (`__wrapped__`, `func`, `afunc`, `coroutine`, `bound`), each through the object's own attribute
    access, so a `__getattr__`, `__getattribute__` or property its class defines runs for those
    names.
  - *The cross-check, per level.* Asked for (`cross_check=True`) on a compiled graph, the one
    drawing it takes is also compared, level by level, with each expanded level, from the part
    of the drawing that shows that level's inside. A difference is one `builder-compiled-divergence`
    naming the level in `detail.level`; each level's `child_levels` record gains a `cross_check`,
    which says the comparison was made, or why not: the drawing was not taken, it does not show that
    level (a graph compiled with `checkpointer=False`, which LangGraph does not draw inside its
    parent), or the level has an edge of kind `dynamic`. A level's entry or finish is not compared
    where the drawing does not keep that level's own start or end. Not asked for, every level's
    record says so. A source that had no divergence warning can have one now.
  - *More of the graph is keyed before any getter is called*: by default, beside the levels the
    top level's getter would reach, each expanded level and those its getter would reach.
- **A mounted graph's own recursion-limit binding, error handlers and folded node defaults are
  recorded for its level** (card EX-45; ratified DEC-48): at each level the entry above writes,
  from a builder and from a compiled graph alike. No document moves, and no digest. Reading a
  mounted graph's binding, handler map and node defaults runs no node, router or tool of it
  (`tests/never_invokes_audit.md`, EX-45's entry).
  - *The binding.* A limit bound on a mounted graph with `with_config(recursion_limit=…)` is
    compared with the `gebra.recursion_limit` declared on that graph's own builder and with
    nothing else — not with what the graph that mounts it declares, nor with a `gebra.toml`
    `[runtime]` table. An equal one is recorded. A different one is warned as
    `annotation-conflict`, and the declaration kept; one with no declaration is disclosed as
    `recursion-limit-bound-without-justification`; and a bound value that is no usable limit, or a
    `config` that is no mapping, is warned as `unsupported-construct`, so a source that had no
    warning can have one now. Each of these records carries the mounting node's id as `level` in
    its `detail`, and none of them fills a slot of the document.
  - *The record.* `ExtractedFrom` gains `child_levels`. For each level a document carries beneath
    its top one, by the id of the node that mounts it, it holds a `CompiledSurfaces` with that
    binding, the mounted graph's `node_error_handler_map` and the node defaults its nodes
    inherited (`set_node_defaults`), each node named by its full path. A document with no such
    level has none, and its envelope is written as it was.
  - *The order of the disclosures.* Those about a whole graph come first, the top level's and then
    each mounted graph's in the order of the mounting nodes' ids; an envelope holds one record per
    level, node and code, where it held one per node and code.
  - *Parents that raise now.* A graph that mounts another raises what the read of the other's
    `node_error_handler_map` raises, or the read of its folded node defaults, where it extracted
    before: an exception out of a property of a subclass of LangGraph's compiled graph or of
    `StateGraph`, say, or out of a handler map's own `items`. The two reads are the ones
    `gebra.extract()` already makes of a compiled graph handed to it, and pass what they pass
    there: an `AttributeError` from reading `node_error_handler_map`, `_node_defaults`, `nodes`, a
    member of the defaults or of a node's spec, or a map entry's class, and a `TypeError` from
    sorting the node names. `gebra verify` exits 2 on such a parent. An `AttributeError` from the
    class read of the map itself, or of `nodes`, is the interpreter's `isinstance` to let out or
    pass: CPython 3.10.20, 3.11.15, 3.12.13, 3.13.3, 3.13.15 and 3.14.6 let it out (measured
    2026-12-11), and where it is let out the parent raises it; on 3.13.18 the extraction did not
    raise it (CI's run on pull request 40), and the tests hold such a holder to being read as
    absent where the error is passed.
- **LangGraph 1.3 is a tested pairing: the matrix gains a fourth cell, on Python 3.11–3.13**
  (card GOV-19; VERSION-COMPAT §4's ceiling extension). langgraph 1.3.0 with langchain-core
  1.9.2 — the specification's resolution rule run on 2026-12-09, with langgraph-checkpoint
  4.3.2, langgraph-prebuilt 1.1.3, langgraph-sdk 0.4.14, langchain-protocol 0.0.22 and pydantic
  2.14.4 — enters as cell 4, the `compat-cell-4` extra, beside cells 1 to 3, which do not move.
  langgraph 1.3 declares `Requires-Python >=3.11`, so the cell runs on Python 3.11, 3.12 and
  3.13: every pin of the extra carries a `python_version >= '3.11'` marker (`uv lock` refuses the
  bare pins, because gebra declares 3.10), the extra installs nothing on 3.10, and CI's matrix
  has no cell-4 job there — 15 blocking cells and the `--pre` cell, 16 in all. The version check
  in `gebra.extract()` now reads each cell's own Pythons: a langgraph 1.3 pair is tested on
  3.11–3.13 and no longer warns `GebraVersionWarning` there, while on 3.10 — reachable only by
  an install that overrides langgraph 1.3's own `Requires-Python` — it is in range and untested
  and warns once, as an untested pairing does. Justified by drift-suite CI run
  48370064060 (`Gebra-Tech/gebra`; langgraph 1.3.0 + langchain-core 1.9.2 on Python
  3.11–3.13), in which no hard drift assertion failed and every drift golden held. Its soft
  divergences were the two lines no inventory held yet — langgraph 1.3 and langchain-core 1.9 —
  and each observed set equals the one langgraph 1.2 or langchain-core 1.8 recorded; they are
  now recorded in the drift suite's inventory, citing that run and version-gap issue
  [#35](https://github.com/Gebra-Tech/gebra/issues/35).
  Drift test 13's inventory gains the 1.3 line too: its fixture set and census as that run
  reported them, and its per-fixture reads as measured on local environments built to cell 4's
  pins on CPython 3.11, 3.12 and 3.13 — the run reports no per-fixture read on a line with no
  record — each equal to the 1.2 line's.
  The development lock, the `compat-test` extra and the acceptance-scenario job stay on cell 3.
  The tests that count or name the cells follow it, and three test-side fixes for what the 1.3
  line turned red came with it, none in the installed package: the per-line pins of the
  cross-check tests gained langgraph 1.3's entries, measured on it; the two summary-hook tests of
  `tests/version_drift/test_review.py` now read an emptied soft-divergence ledger, so a line
  with no recorded inventory, where drift test 13 records two divergences first (its fixture
  set and its census), no longer fails them; and five sample-workflow returns are annotated,
  because langgraph 1.3 imports `Self` from `typing`, which `mypy --strict` checking against
  the declared 3.10 floor reads as `Any`.
- **Routing declarations that are empty or unreadable get a ruled form, and re-extracting an
  unchanged source of these shapes shows a workflow change** (card EX-37; ratified DEC-45). A
  routing declaration reaches extraction at a `.branches` router, at the conditional entry and at a
  node (`destinations=`). What each now writes:
  - *An empty `path_map`* (`path_map={}` or `path_map=[]`, beside a `Literal` return hint or not) is
    read as no `path_map`: LangGraph routes such a router by its return value, as it routes one
    with no `path_map`, and registers no static target for either. A router gets the
    `{from, kind: dynamic, condition}` edge and `router-without-declared-targets` — its document is
    byte-identical to its `path_map`-less twin's where no `Literal` hint stands beside the empty
    `path_map` — and the conditional entry contributes no `entry` member and warns
    `conditional-entry-without-path-map`. Each warning names the empty declaration by its shape,
    never the holder or its type, and says how to declare targets: a non-empty `path_map`, or no
    `path_map` beside a `Literal` return hint. This closes the gap the `0.2.0` summary names (a
    router or conditional entry declared with `path_map={}` got no edge and no warning).
  - *A node's dict keys view or `deque`* held as `destinations=` is read as a tuple of the same
    names is — through `dict_keys.__iter__` (the type taken from an exact `dict`) and
    `deque.__iter__`, so no method of the holder or of a name runs — and the node gets its tuple
    twin's `conditional` or `send` edge, byte for byte; `0.2.0` warned it unreadable and drew no
    edge. A keys view or `deque` holding a name its tuple twin is refused for is refused as that
    tuple is. An empty one, like any empty `dict`, `tuple`, `list`, `set` or `frozenset`, is no
    declaration: no edge and no warning.
  - *A node's `destinations=` of any other type* — a `MappingProxyType`, a dict values or items
    view, a string, a generator, any other mapping or object — is read for nothing but its type and
    gets `{from, kind: dynamic}` with no `condition` (a node's declaration has no branch name) and
    one `routing-declaration-unreadable` naming the node and the holder's type; `0.2.0` warned it
    and drew no edge. A node that returns a `Command` routes by it, whatever `destinations=`
    holds, so its targets are decided at run time; for a node that returns no `Command`, or a
    holder that holds nothing, the edge over-approximates.
  - *A router's or the conditional entry's declaration of a type extraction does not read* — what a
    `path_map` whose own `copy()` returns something other than a `dict` leaves, or a `BranchSpec`
    assigned by hand — is **refused** at the object boundary: `ExtractionError` with reason
    `construct-not-carried`, its message naming the router, the holder's type and the remedy —
    pass the targets as a `dict` `path_map` (LangGraph converts a list of target names to one).
    The refusal is by the type alone, empty or not. `0.2.0` warned such a declaration and drew no
    edge, and `0.1.1` read it through its own methods; graphs both releases extracted are refused
    now, and a refused graph gets no document and no verdict (`gebra verify` exits 2).

  The documents that move: a graph with an empty router or a node's unread declaration gains a
  `dynamic` edge, so its `graph_version` moves and, where that edge is its only construct above
  `"1.0"`, its stamp moves to `"1.1"`; a node's keys view or `deque` gains its tuple twin's edge, a
  1.0 kind; an empty conditional entry's document does not move (it gains the warning), nor does a
  node's empty declaration's. **Re-extracting an unchanged source of a shape that gains an edge
  shows a workflow change** — an S move (topology), and a format migration as well where the floor
  moves — which is DEC-45's disclosed exception, for these shapes only, to "re-extraction of an
  unchanged source records a format migration, never a V.S.F.E bump"; by the store's rules the
  freshness check reports such a source's working definition stale against its stored snapshot,
  and a re-snapshot records the S move, with the format migration beside it where the floor moves
  (measured on documents built by hand since card SD-15's landing, the entry above). The verdicts move with the edge
  (DEC-45 §3.6): on a graph with an empty router or a node's unread declaration P-01's FATALs at the
  targets and the source go — the source is no dead end, and, where the source is reachable from
  `START`, condition (i) stands down, naming the nodes it covers in `dynamic_dependent` — and a
  loop that closes only through such a node's declaration is no cycle P-02 or P-06 sees; a node's
  keys view or `deque` gives its readable twin's verdicts.

  The compiled path declines the drawing's comparison for every document carrying a `dynamic` edge,
  as before, so an empty router's and a node's unread declaration's compiled extractions asked for
  the cross-check now record the decline, and the decline's reason is worded to be true of every
  source it names ("the document carries a `kind: dynamic` edge from (…), which declares no target
  for its source …"). The consumer copy that named a router as the source of every `dynamic` edge
  now names the edge's source: `gebra display`'s dispatch note reads `1 dynamic edge` (was `1
  dynamic router`), and the run report's `dynamic_dependent`, `outside_static_coverage` and
  `contained_readers` lines, in the human rendering and its evidence, no longer say a dynamic
  router dispatches; the goldens that moved are `tests/cli/goldens/display/document-dynamic.mmd`,
  `…/document-dynamic-overlaid.mmd` and `tests/report/goldens/human/dynamic-dispatch.txt`,
  `…/dynamic-dispatch-dataflow-failure.txt`, `…/contained-fragment.txt` and
  `…/contained-fragment-dataflow-failure.txt`, each in the reworded line alone. No field,
  vocabulary token or canonicalization rule changed, and there is no `ir_version` event (no
  format version was added): every document extraction now writes is one the format already
  admits.
- **A drawing is declined when an admitted graph holds an author's object where LangGraph's
  drawing would read or call it** (card EX-35; ratified DEC-44 §3.2). Admitting a graph by its
  class (EX-31, below) did not end the gate's work: a stock graph holds the author's objects, and
  LangGraph's drawing read them — it called a reducer channel's operator on a hand-built `Pregel`
  (PD-087), and on a stock `StateGraph` the `get` of a managed value whose class names a
  `langgraph` module, an author's cache key function and the truth hooks of an author's cache or
  retry policy (PD-089, PD-092), and it read a node's bound object, `metadata`, writers and write
  values through their own methods. The gate now tests, at every level the
  drawing would reach, the positions DEC-44 §3.2 names, each object by its type — compared by
  identity, or by the module its class's own namespace names — before anything of it is read; the
  members of a level, node, bound object, writer and checkpointer are read from an instance
  dictionary through the interpreter's own descriptor, and those of a write entry or a policy
  admitted by identity through its own class. What
  moves (DEC-44 §3.7): **a cross-check you ask for is declined**, its record's `declined` naming the
  level, the node where there is one, and the reason, where a graph — or a graph it mounts, the
  cross-check being drawn with `xray` — holds any of these: an instance dictionary of a level,
  node, bound object, writer or checkpointer that is not an exact `dict` or that no descriptor
  the interpreter owns reads (a class body binds `__dict__` itself), or a method set on such an
  instance; a node whose `metadata` is not plain data, or whose `triggers` or `channels` are in
  another shape than LangGraph's builders write; a node bound to an object of a class LangGraph
  does not define, or to a LangGraph object holding `tools_by_name` in its instance dictionary or
  a `name` that is not an exact `str`, or to a `Pregel` subclass; a member of `channels` that is no
  channel and not one of LangGraph's two managed-value classes itself — newly declined where its
  class names a `langgraph` module, which the channel-class test admitted, while an author's own
  managed value was declined before and only its reason's wording changes; a `__pregel_tasks`
  channel that is not LangGraph's `Topic`; a reducer channel whose value type — its `Annotated`,
  `Required` and `NotRequired` wrappers removed, a parameterised generic read as its origin
  (`list[str]` as `list`) and LangGraph's abstract-collection mapping applied — is neither one of
  the built-ins `list`, `dict`, `set`, `frozenset`, `tuple`, `str`, `int`, `float`, `bool`,
  `bytes`, `bytearray` and `object` nor a class LangGraph defines (a user class, a pydantic model,
  a `TypedDict`, and a value type the strip does not reach — a bare `typing.List` or an
  `Optional[…]` — among them); a reducer channel the drawing writes — the `str` input channel, or a
  channel a write entry, a static declaration or a registered declaration names — whatever its
  operator, and a tuple write entry whose value is not LangGraph's `PASSTHROUGH`; writers or write
  entries not held in an exact `list` or `tuple`, a write entry of a class other than LangGraph's
  three by identity (a `Command`, which EX-28 admitted as a LangGraph class, among them), a
  written channel or routing label whose type defines its own hash or
  comparison, a written channel or a `Send` target the level does not hold, a `Send` target that
  is not an exact `str`, and a write value, `skip_none` flag or `Send` payload that is not plain
  data; a value LangGraph caches on a node (`flat_writers`, `node`, `input_cache_key`) that does
  not pass the test of what it is computed from; and a node's own members — a `cache_policy` that
  is not `None` or LangGraph's `CachePolicy` itself (an author's policy object, falsy or not), a
  cache policy holding a key function other than LangGraph's `default_cache_key` (an author's
  function whose `__module__` names `langgraph` included; an author's own was declined before, by
  route 3, and only the reason's wording changes), a cache policy on a node that is not
  bound to LangGraph's `RunnableCallable` holding an `async` function or an exact function with
  exact-`str` names (a `functools.partial` or bound-method node, a callable instance, a
  `ToolNode`, a mounted graph, and a function whose `__module__` or `__qualname__` slot holds a
  `str` subclass), a `retry_policy` that is not `None` or
  an exact `list` or `tuple` of `RetryPolicy`, `tags` that are not `None` or an exact `list` or
  `tuple` of exact `str`s, and, each on a langgraph line that has the member, a `trace_policy`
  that is not `None` or LangGraph's `TracePolicy` and a node's or a `Send`'s `timeout` that is not
  `None` or LangGraph's `TimeoutPolicy` itself with `None` or exact `float` timeouts and an exact
  `str` `refresh_on`. The IR and `graph_version` are unchanged, and a `builder-compiled-divergence`
  such a comparison raised is no longer raised (so a `--strict` run whose only warning it was now
  passes). **A builderless graph whose own level holds any of these, and that was extracted from
  the drawing before, is refused** at the object boundary (`ExtractionError`,
  `no-extractable-surface`) — one whose `checkpointer` is outside the domain, or that holds an
  author's own managed value or channel class, was refused already, by route 2 or by the
  channel-class test, and one whose drawing failed inside LangGraph was refused too, for that;
  hand in the graph's builder, or a compiled graph that has one, where one exists; a
  builderless graph is drawn one level deep, so a shape inside a graph it mounts does not refuse
  it. **Two prices, in DEC-44 §3.2's words.** The bound-object test: if any node of a graph, or of
  a graph it nests, is a LangChain runnable object rather than a plain function, a `ToolNode` or a
  compiled LangGraph graph, gebra still extracts the same IR and `graph_version` from the
  `StateGraph` but no longer cross-checks it against LangGraph's own drawing; a hand-built
  `Pregel` with such a node is refused. The identifier test: a node with a cache policy that is
  bound otherwise than as a function node — a `functools.partial` or bound-method node, a callable
  instance, and, by the test's wording, a `ToolNode` or a mounted graph — loses its drawing,
  refused where the drawing is the only surface. The stock shapes of the ruling's census that the
  pinned langgraph lines build — forty-three on 1.2.22 and 1.1.10, thirty-nine on 1.0.10: a function node, a
  `ToolNode`, mounted children, branches, `destinations=`, `Send` routers, reducers over built-in
  types, plain `metadata`, plain `with_config()` copies, interrupt lists, hand-built `Pregel`s,
  `@entrypoint` workflows, savers, pydantic and `MessagesState` states and prebuilt agents —
  are drawn as before, before and after a first extraction has filled LangGraph's cached node
  values, with the identical `graph_version` a second time, but for two this change left declined
  as before: a root schema with a reducer, and a mounted child compiled with `checkpointer=True`,
  which is drawn since EX-34's fix (under Fixed).
  No warning or disclosure code is added. What this does not do: the drawn path is not free of
  the author's code — the tests trust the module name a class body or a function writes where
  they do not test identity; a `StateGraph` holding an author reducer on a state key keeps its
  drawing on the ruling's measurement of one such shape per environment, which did not reach the
  reducer, and on LangGraph's source, not on a test of the reducer; and the reads gebra makes for
  its own surfaces before or without the gate, and the hooks `abc` runs when a class check
  misses, are not hardened here (`tests/never_invokes_audit.md`, EX-35's entry and §5).
  `tests/sample_workflows/sentinel_gate_tests.py` and `stock_drawn_shapes.py` hold the recording
  fixtures and the stock shapes, and `tests/extraction/test_gate_tests.py` asserts them, at the
  root and one `xray` level down.
- **LangGraph's drawing is taken only of LangGraph's own graph classes, each level checked before
  any getter is called** (card EX-31; ratified DEC-44 §3.1). The gate in front of the drawing
  admitted any object that passed `isinstance(graph, Pregel)`, so for a user subclass of `Pregel`
  or `CompiledStateGraph` an extraction called the subclass's own `get_graph` and
  `get_subgraphs` — the cross-check's scan of the drawing's scope and the compiled-level
  subgraph discovery included — and the drawing read a `config` the subclass defines as a
  property. A graph object is now drawn only when its type is `Pregel` or `CompiledStateGraph`
  itself (compared by identity, never read from `__class__`), its instance dictionary is an
  exact `dict` holding no method set on the instance, its `nodes` and `channels` are exact
  `dict`s keyed by exact `str`s, each node LangGraph's `PregelNode` itself, and its `config`,
  `input_channels`, interrupt lists and `trigger_to_nodes` are plain data; every level a drawing
  or a getter would reach is checked first, found through each node's `subgraphs` in its
  instance dictionary, so no getter is called on an object that fails, and a graph that mounts
  itself ends the check. What moves: **a cross-check you ask for is declined**, its record's
  `declined` naming the level and the reason, for a user subclass of either class whatever its
  body defines (one that defines nothing, or names a `langgraph` module as its own, included),
  for a stock object whose instance dictionary is not an exact `dict`, holds a key that is not an
  exact `str` or a method set on the instance, or holds one of those members in another shape —
  `with_config(callbacks=[…])`, or a `config` holding any value that is not plain data, among
  them — and for a graph mounting any of these at a level its `xray` drawing would reach;
  the IR and `graph_version` are unchanged, and a `builder-compiled-divergence` such a comparison
  raised is no longer raised (so a `--strict` run whose only warning it was now passes). **A
  builderless object of these kinds is refused** at the object boundary (`ExtractionError`,
  `no-extractable-surface`) where it was extracted from the drawing before — hand in the graph's
  builder, or a compiled graph that has one, where one exists; a builderless graph is drawn one
  level deep, so what it mounts does not refuse it. **The compiled-level subgraph discovery**
  calls `get_subgraphs()` only on an object that passes, and only when each graph LangGraph's
  discovery holds under its nodes — mounted directly or reached from inside a node body, never one
  compiled with `checkpointer=False` — passes too.
  Otherwise, on an object whose type is still one of the two classes and whose instance
  dictionary, nodes and their `subgraphs` it can read, it takes gebra's own read of each node's
  `subgraphs`, which a `subgraph-read-as-one-node` record names `node-subgraphs` (beside
  `direct-mount` and `get-subgraphs`); that read also names a node whose first mounted graph
  tests false, which the getter omits. Elsewhere — a user subclass, for one — no compiled-level
  read is made: the records keep the direct-mount read alone and say the getter was not called,
  a mount only the getter found (one reached from inside a node body) is no longer disclosed,
  and `extracted_from.compiled.subgraphs` is empty. No warning or disclosure code is added. The reads gebra
  makes for its own surfaces before that check — the dispatch's `builder` read, the
  compiled-level `runtime` reads, the contract walk and the class checks — still read a foreign
  object through its own attribute access (`tests/never_invokes_audit.md`, EX-31's entry). In the
  suite, the tests that handed an authored drawing to the reading code through a `get_graph` set
  on a stock instance replace `gebra.extraction.compiled._draw` for their duration instead, and
  `tests/extraction/test_gate_key.py` holds DEC-44 §3.1's recording fixtures.
- **A compiled graph with a builder is extracted without LangGraph's drawing unless you ask for
  the cross-check** (card EX-41; ratified DEC-47). A default `gebra.extract()` of a compiled
  graph with a builder no longer calls LangGraph's `get_graph()` — on the compiled object or on
  any level a drawing of it would recurse into — and runs no hazard gate for a drawing, nor does
  `extract_compiled` handed a `Dispatch` whose `cross_check` is unset; `cross_check=True`, a new
  keyword-only argument of `gebra.extract()` carried to the compiled path by the new
  `Dispatch.cross_check` member, asks for it — as do the CLI's `--cross-check` and the pytest
  plugin's `--gebra-cross-check` (under Added) — and it is taken behind the gate as before, which
  may decline it. The envelope's cross-check record gains `requested`, and a default
  extraction's record says the cross-check was not requested (`requested` false, `performed`
  false, no `declined`); `builder-compiled-divergence` appears in the warnings and in the run
  report's notes only when it was asked for. A builder edited after `compile()` is one case of
  it: the document is the builder's, as before, and the warning by which a default extraction
  said that a node or an edge had been added to the builder after the compile is now raised only
  when the cross-check is asked for (LangGraph's own log line at each such edit is unchanged; an
  `END` edge added after the compile was reported under neither default). `requested` is
  written on every cross-check record, asked or not, and `gebra` 0.2.0 and the releases before
  it refuse to load an envelope that carries it. The record's documented rule — `declined`
  absent iff the cross-check was performed or was not requested — is not enforced: a hand-built
  record that breaks it still constructs, as before. The IR, `graph_version`, snapshots, diffs,
  verdicts and exit codes are unchanged, and a graph with no builder is read from the drawing
  behind the gate, or refused at the boundary, as before, whether or not the cross-check is
  asked for. Why: the drawing can run an author's code at positions `tests/never_invokes_audit.md`
  lists, and a default extraction of a `StateGraph`-built graph now takes no drawing, so it
  reaches none of them through one; the reads of gebra's own that the audit lists still run. The
  CLI's verbs that hand a live object to `gebra.extract()` and the pytest plugin take this default
  unless their flag asks, and a CLI or plugin run that passes it shows whether the comparison was
  performed or declined (under Added); `gebra.snapshot.snapshot()` takes it and has no flag. In
  the suite, the tests that pin the comparison, the gate or a drawing on this
  path ask for the cross-check and assert its record; the compiled path's, the runtime's and
  the disclosures' guarded children extract every builder-primary fixture both by default and
  asked, and the compiled path's child extracts its builderless object, which enters the gate,
  in both arms; and `tests/extraction/test_cross_check_on_request.py` holds the tripwires of
  DEC-47 §4's items (a) to (e), (g) and (i), the part of item (h) that holds of a CLI or plugin
  run without its flag, and a node whose runnable is a chain holding no graph, every
  extraction arm and control run inside the compiled path's guarded child.
- **The `ir_version` floor reads the whole document** (IR-SPEC §2.5 note 7 as amended at 1.2 —
  DEC-39 §3.3, DEC-40 §3.6). `lowest_ir_version` accepts a `WorkflowIR` and reads every level —
  `state` entries, nodes and edges — and still accepts an edge set, whose floor it reads from those
  edges alone, so a set of edge models any earlier release could build answers as before (an
  instance of a subclass of an edge model read as its base kind). A document carrying a 1.2 member
  and stamped `"1.0"` or `"1.1"` is refused at validation with an error naming the stamp, `"1.2"`
  and one offending node, edge or `state` key with its level, reported at `loc = ("edges",)` like
  the 1.1 refusal; a stamp above the floor is still admitted. An edge or `state` value whose type is
  none of the models its field declares — pydantic admits an object whose `__class__` claims one —
  is refused rather than read as no construct (a `ValidationError` at the floor, a `TypeError` from
  `lowest_ir_version`). New validity rules refuse what no conforming emitter writes: a child id
  outside its carrier's id prefix, an id repeated across levels, a `barriers` group of fewer than
  two members, with a repeated member, or repeating another group, a group member that names no node
  of its level or is not the source of a `normal` edge into the node, a repeated `codomain` label,
  an empty or repeating `join_key`, a `managed` entry carrying `optional` or `reducer`, and a
  `managed` value other than `true` (`1` included). The diff, the snapshot recorder and the
  freshness check apply the same whole-document floor to a model built past validation.
- **`ConditionalEdge.codomain` admits an array on every ingestion path** (IR-SPEC §2.5 note 8):
  behind the pre-validator that fills in a missing `kind`, a JSON array reaches the member as a
  list, so this one member turns an exact list into a tuple — in Python-mode validation too —
  while every other tuple member keeps strict mode's refusal. A typing consequence: mypy matches
  an unpacked `**{"from": …}` mapping against the new parameter, so a `ConditionalEdge(...)` call
  spelled that way type-checks once it passes `codomain=` explicitly; nothing changes at run
  time.
- **A change on its way to `main` runs CI once, not twice** (card GOV-20). It reaches the public
  repository as a commit on a `sync/` branch with a pull request opened for it, and CI ran for
  both: the same eighteen jobs over one tree, the second run's matrix cells queued behind the
  first's. `ci.yml` now skips the push of a `sync/` branch, and the pull request's run is the
  one before the merge. Every other push, every pull request, the weekly run and a manual
  dispatch start CI as before. The pages and comments that said CI runs on every push are
  reworded. Nothing in the library changes.
- **Development re-opened at `0.2.1.dev0`** (card REL-14). `0.2.0` is published and its tag is
  used, so `main` could not keep declaring it: while it did, every build made from a checkout
  named a release it was not, and a second `v0.2.0` tag on a later commit would have passed the
  release gate and fired the publish leg at a version the index already holds. `pyproject.toml`,
  `gebra.__version__` and `uv.lock` now declare `0.2.1.dev0` together — PEP 440's dev segment off
  the next patch, the form PD-036 ruled — so `tools/release_gate.py --tag v0.2.0` refuses with a
  version mismatch, and the release commit that cuts the next version is what drops the segment.
  The segment names the next patch by rule rather than by promise: what that release is numbered
  is decided at its own cut, as `0.0.2.dev0` was followed by `0.1.0` and `0.1.2.dev0` by `0.2.0`.
  Nothing about the published `0.2.0` moves: `pip install gebra` installs it exactly as before,
  the PyPI badge goes on reading the index, and this entry records no code change beyond the
  version literal itself. What changed for a reader is that the documentation names two numbers
  again, where at the release commit the two agreed — the README status paragraph says which
  number the index serves and which this checkout declares, its quickstart preamble says why the
  transcript shows the declared one, and the install guide says which of the two a checkout gives
  you and why a `.devN` sorts where it does. The pages CI executes verbatim carry the declared
  version, as they always have: the install guide, the pytest-plugin guide and the CLI reference
  print it in a transcript, and the IR concept page's example names it.

### Fixed

- **A declared `args_schema` is carried as JSON data, each value read by its own type** (card EX-50; the
  project owner's word for the moves listed below; INTROSPECTION-SPEC §1; IR-SPEC §3.1, §6.1; DEC-51 §3.4, §3.9, §3.12). A node's `args_schema` is a tool's
  own or the one `@gebra.contract(args_schema=…)` declares, and its values pass through three
  functions: the declaration's check, the hash and the dump. Each handed on, as the object it was
  given, whatever `isinstance(value, bool)` admitted, and an object can pass that test without being
  `True` or `False`: one that answers `bool` for its `__class__`, as a lazy proxy around `True` or a
  `Mock(spec=bool)` does, or, on CPython 3.12 and later, one of an `int` subclass whose metaclass's
  `mro()` lists `bool`. The document then carried the author's object, and `graph_version` was taken
  over that object's own `str()`, which for an ordinary object holds a memory address: the digest
  differed from run to run, neither dump could write the document, and `gebra snapshot` exited `2`.
  The three now decide by `type(value)`: a value is the JSON data its own type holds, or it is
  refused as any object JSON cannot carry is. None of the code the tests plant on such a value, its
  `__class__` included, runs from the declaration to the dump; where a pydantic model's
  `json_schema_extra` holds the value, pydantic reads it first, as it did. A schema of JSON data
  alone keeps its digest, and no conformance, round-trip or drift golden moves.

  What does move (measured on `0.2.0`, on the library before this change and after it, on the
  fifteen tested cells, CPython 3.14.7, pydantic 2.11 and 2.12, and the project's environment; the
  two verbs on five of these environments):

  - **An object of no JSON type that claims to be a `bool`.** `@gebra.contract` accepted it and now
    raises `GebraContractError` where it is written, so `gebra verify` over that module exits `2`
    where it exited `0`. In a tool's schema it leaves the node with no `args_schema` and one
    `annotation-invalid` warning (`tool-schema-unreadable`), as any other object there that JSON
    cannot carry does: `graph_version` moves, and is the same on every run from then on;
    `gebra verify` still exits `0`, and `gebra snapshot` records the workflow.
  - **A number that passes for a `bool`** — an `int` or `float` subclass that claims to be one, or
    an `int` subclass that lists it — was written as its own `str()` and is now the number it holds.
    `graph_version` moves where that text is not the one JSON gives the number: a `float` that
    Python spells otherwise (`5.0`, `1e+16` and `1e-07` are now `5`, `10000000000000000` and
    `1e-7`), a subclass with a text of its own, an `Enum` member for one, and a class that lists
    `bool` before `int` and defines neither `__str__` nor `__repr__`, whose text was `False`, for
    five as for nought. A NaN, an infinity and an integer outside ±(2**53−1) were carried, and a
    class whose `mro()` leaves `int` out ended `gebra.extract()` with a `TypeError`: these are now
    refused at the declaration, and in a tool's schema leave the node with no `args_schema` and that
    warning. Where the number is carried both dumps now write it: `dump_yaml` raised
    `RepresenterError` on it and, on CPython 3.12 and earlier, `dump_json`, at its default
    indentation, a `TypeError` on such a `float`.
  - **A `dict`, `list` or `tuple` subclass that claims to be a `bool`**, as a value in the schema,
    was written as its own text and is now the object or the array it is, what it holds read by
    these rules too: `graph_version` moves, unless that text was its JSON already (`[1]` is,
    `[1, 2]` and `{'k': 1}` are not). A `str` subclass that does is the text it holds, which is what
    was written unless its own `__iter__` said otherwise, and `dump_yaml`, which raised
    `RepresenterError` on it, now writes it; one that holds a lone surrogate ended `gebra.extract()`
    with a `UnicodeEncodeError`, and now leaves the node with no `args_schema` and the
    `slot-not-carriable` warning any such text gets.
  - **A value of no JSON type that claims to be an `int`, `float`, `str`, `dict`, `list` or `tuple`,
    a key that is no string and claims to be one, and either of them whose `__class__` raises
    anything but `AttributeError`** ended with a raw `TypeError`, or with the exception raised, out
    of `gebra.extract()` for a tool's schema and out of the decorator for its own (DEC-51 §3.4). A
    tool's schema holding one now declares nothing, with the `tool-schema-unreadable` warning, and
    `gebra verify` exits `0` where it exited `2`; `@gebra.contract` raises `GebraContractError` in
    that exception's place, for such a key in the object forms of `idempotent` and `deterministic`
    too. A value of a JSON type's subclass whose `__class__` raises so, or that claims a type asked
    for before its own (a `str` that claims `int`), ended the same way and is now the data it holds.
  - **The schema object itself** moves the same way where it claims to be a `dict` and is none, and
    `@gebra.contract` raises `GebraContractError` for one that is no `dict` and whose `__class__`
    raises so, in that exception's place. A tool's that is a `dict` is read as the `dict` it is,
    whatever its `__class__` answers or raises. What a tool holds in place of a `dict` is still
    asked whether it is a class, so a proxy standing for a pydantic model class is read as it was,
    and an exception out of that question still leaves `gebra.extract()`.
  - **What is built by hand, past both declarations**, is read by the same rules. Around an object
    of no JSON type that claims one, or whose `__class__` raises so, an IR document built in Python
    gives from `graph_version()` and from the dumps the `CanonicalizationError` and the
    `IRSerializationError` any such object gives there, where it gave a digest of the object's text,
    a raw `TypeError`, a `RepresenterError` or the exception raised. A `NodeContract` built around
    one and set as `__gebra_contract__` ends `gebra.extract()` with pydantic's
    `PydanticSerializationError`, as one around any object JSON cannot carry did, where it returned
    a document (the object claiming `bool`) or ended with that `TypeError` or exception. So
    does one built around a `dict`, `list` or `tuple` subclass that claims to be a `bool` and
    holds an object of no JSON type, where it returned a document. Where a release returned a
    document, the extraction now ends: a change to what extraction emits, named here as DEC-51
    §3.9 asks, and not a correction under the extractor freeze's correction paragraph. Around a
    subclass of a JSON type both move as above, but for a number or a text the hash refuses: such a
    document's `graph_version()` ends in `CanonicalizationError`, and such a contract's node is left
    with no `args_schema` and a `slot-not-carriable` warning for the number, while a `str` subclass
    with a lone surrogate still ends `gebra.extract()` there with a `UnicodeEncodeError`, as one
    that claims nothing does. An `IdempotentKey` or `DeterministicSpec` of an author's own subclass
    that claims to be a `bool` is hashed as the object it is, where the digest was taken over
    pydantic's text of it: both in such a document, and `deterministic` in such a contract too. A
    `StateField` subclass that claims to be a `str` is hashed likewise, where `graph_version()`
    ended with an `AttributeError`.

  No `ir_version` moves. Where `0.2.0` recorded a workflow whose digest moves here, the file it
  wrote holds a digest the IR beside it does not have, and `gebra snapshot` refuses that store (exit
  `2`) after this change as it did before it; a new store takes the workflow, and the next
  `gebra snapshot` finds nothing moved.

- **Coercion K reads a value by its own type, and an `Enum` member by the value its own dictionary
  stores** (card EX-29; DEC-38 §3.11; DEC-51 §3.4; DEC-52; INTROSPECTION-SPEC §7.4 (d)). Coercion K
  writes a model's fields, a mapping's members and a binding's `kwargs` into `config_digest`'s
  input, and what a chat prompt's messages hold into `prompt_digest`'s. It chose a value's row with
  `isinstance`, which reads `__class__` through the value's own attribute access whenever the type
  check fails, and it read an `Enum` member through `enum.Enum`'s `value` getter, which reads
  `_value_` the same way — so a `__getattribute__`, a `__class__` property or a `_value_` property
  of the author's ran inside `gebra.extract()`. It now decides by `type(value)`, with `issubclass`
  and for `bool` by identity, and takes a member's value from the member's own instance dictionary,
  under a `'_value_'` key that is exactly a `str`, and from nowhere else; a member whose dictionary
  holds none is the marker naming its class,
  `{"__gebra_unrepresentable__": "<top-level package>:<qualname>"}`. None of the author's code the
  tests plant on such values runs in Coercion K's reads any more; the `args_schema` that extraction
  takes from a decorator or a tool into a node's contract does not go through Coercion K, and what
  changes there is the entry above (card EX-50).

  No conformance, round-trip or drift golden moves, and no member of a stock class swept does. What
  does move, for both digests and wherever Coercion K is given the value — in a model's field, a
  mapping, a list, a tuple, a set, a binding's `kwargs`, a static message's content, or one of the
  single values a prompt's messages hold, such as a role (measured over 162 to 172 values, as many
  as each interpreter can make, on the library before this change and after it, on the fifteen
  tested cells, CPython 3.14.7, pydantic 2.11 and 2.12, and the project's environment):

  - **A member whose class keeps its value anywhere but the member's own dictionary** — behind a
    property or another descriptor of the class or a base, in a plain attribute of either, by an
    attribute hook or a setter of the author's, under another key, in a `_value_` slot, and, on
    CPython 3.11 and later, a member of an enum over `type` — digested by what its class answered
    and now digests as its class's marker. Two such members of one class digest alike, so an edit
    from one to the other no longer moves the digest.
  - **A member whose dictionary stores another value than its class answers** — a `_value_` property
    set on the class after creation, for one — digests by the stored value.
  - **Workflows whose extraction ended with an exception now extract**, and on the modules measured
    `gebra verify` exits `0` where it exited `2`; no warning says a marker was written. These hold
    an object of an `Enum` class with no value to read, a member whose dictionary is an object of
    the author's that is no `dict`, a member the author's code raises for when asked for `_value_`
    (that code ran during extraction and no longer does), a member that leads back to itself
    through members alone (`RecursionError`; now the `"cycle"` marker, or its class's where it
    stands in a slot), a value whose `__class__` raises anything but `AttributeError`, or a value
    whose `__class__` claims `int`, `float`, `str`, a container class or an `Enum` class.
  - **A value whose `__class__` claims `bool`, `bytes`, `bytearray` or `SecretStr`** is read as its
    own type. A claimant of `bytes` or `bytearray` was the `"bytes"` marker; one of `SecretStr` was
    omitted, or was the `"secret"` marker inside a list or a set; one of `bool` was written as its
    own `str()`, which for an ordinary object holds a memory address, so its digests differed from
    run to run. An `int` subclass whose metaclass's `mro()` lists `bool`, which CPython 3.12 and
    later let an author write, was written as its own `str()` too (`False`, which is not JSON,
    where that `mro()` puts `bool` before `int` and the class defines neither `__str__` nor
    `__repr__`), or ended the extraction with a `TypeError` where that `mro()` leaves `int` out: it
    is now the integer it holds, or its range's marker, and in the last case its class's marker. An
    `Enum` member over `int` whose class lists `bool` so was its own `str()` as well, and is now
    read as any member is: its stored value, or its class's marker where it stores none. Where the
    `__str__` of either raised, the extraction ended with that exception; it now finishes.
  - **A node holding a member with no stored value whose class's name UTF-8 cannot encode** loses
    that digest, with one `unsupported-construct` warning; `coerce()` and `config_form()` over a set
    that holds such a member raise the `CanonicalizationError` they document.

  One source text can digest differently on CPython 3.10 than on later versions. The interpreter
  decides what a member's dictionary holds where a base's `__init_subclass__` sets `_value_` on the
  new class, and in an `IntFlag` value made by calling a class whose base has a `_value_` attribute;
  and 3.10's enum machinery gives an enum it takes for one that cannot be pickled the module name
  `<unknown>`, which the marker then carries as its package (measured for an enum over a direct
  subclass of `Exception`). Unchanged: a member that stores `None` is coerced to `null` and one that
  stores a `SecretStr` to the `"secret"` marker, where a bare `None` or `SecretStr` is omitted (an
  open question, PD-141); and the read of a model's own fields, an exception out of which still
  leaves `gebra.extract()`, but for an `AttributeError`, which leaves that node without a
  `config_digest` and with one `unsupported-construct` warning. No `ir_version` moves; a workflow
  whose digest moves records one new version at its next `gebra snapshot`.

- **An author's `typer.Exit` raised while gebra reads the workflow is handed to the crash report,
  where typer used to return its code** (card CLI-26; CLI-SPEC §3.4; DEC-51 §3.10, §4). typer's own
  `main`, as the CLI runs it, returns the code of any `typer.Exit` it meets, so a `typer.Exit`
  raised inside a read extraction makes — the `func` read of a tool held as a chain step (measured
  with the tool's own `__getattribute__`), a `__subclasshook__` asked about the root's type during
  the dispatch's check — made `gebra verify` (with `--strict` and `--format json` too), `gebra
  snapshot` and `gebra diff --exit-code` on either side exit with that exit's own code: `0` with
  nothing on either stream and nothing stored for `Exit(0)`, `3` for `Exit(3)` (measured on the
  library before this change at both reads, every verb above; DEC-51 §3.10 records the same exits
  for `gebra verify` at the `func` read on the released wheels `0.0.1` to `0.2.0`). Now the CLI's
  resolver re-raises every exception out of its two calls that hand the object to extraction — the
  dispatch's `classify` (made without `--call`) and `gebra.extract()` — that is neither an
  `ExtractionError` nor one of the classes kept below, as a `gebra.cli.resolve.ExtractionCrash`
  raised from it, which reaches CLI-SPEC §3.4's crash report: exit `2`, the traceback naming the
  exception's class, the invitation to report it, nothing on stdout and nothing stored. An ordinary
  exception there — and one of gebra's own classes with no typed report at those calls, `StoreError`
  measured — was such a crash before and still is, but for the shapes named below whose own code
  makes printing fail, one of which this change moved; its report gains the resolver's line naming
  the class. The report prints the exception with `traceback.print_exc()`, which never happened to
  an author's `typer.Exit` before (typer's `main` read its `exit_code` and returned it), and
  printing it runs code of that exception's own, as of any other. Which package renders behind that
  call, and with which reads, is the environment's, not gebra's. Measured: the standard library's
  `traceback` on CPython 3.11.15, 3.12.13, 3.13.3 and 3.13.18, and on 3.10.20 the `exceptiongroup`
  backport, which puts its own functions in the place of `traceback.TracebackException`'s when it is
  imported there over the interpreter's own `sys.excepthook` — importing langgraph imports it,
  through anyio; under a workflow module that sets a hook of its own before that import, the
  standard library's renders on 3.10.20 too. On all five the exception's `__str__` runs once and its
  `__repr__` does not, and its `__notes__`, `__cause__`, `__context__`, `__class__` and more are
  read through its own attribute access; its `__bool__` runs on all but 3.13.18 — CLI-SPEC §7's
  CLI-26 note lists them all. Where such code raises and the renderer does not absorb it (a raising
  `__str__` it absorbs), printing fails with it: measured on all five with an exception whose own
  `__getattribute__` raises when its `__cause__` is read, the process ends on the interpreter's
  uncaught-exception status `1` for a `RuntimeError`, and on `0` with nothing printed for
  `SystemExit(0)` — so for an ordinary exception before and after this change, and now for an
  author's `typer.Exit`, which before exited with its own code: measured, an `Exit(0)` exited `0`
  and now ends on `1`, or on `0` for `SystemExit(0)`, and an `Exit(3)` whose `__cause__` read raises
  `SystemExit(0)` exited `3` and now ends on `0`. Of the ordinary exceptions measured, one changed
  its exit with this change: where its own `__getattribute__` raises when its `__traceback__` is
  read, the run gave the crash report, exit `2`, on CPython 3.10.20 and 3.11.15, whose `print_exc()`
  makes no such read of the exception it prints; there too it now ends on `1`, or on `0` for
  `SystemExit(0)`, as it did and does on the other three, because the report prints that exception
  as the cause of the resolver's own. Unchanged, each pinned by `tests/cli/test_author_exit.py`:
  `gebra --help` (typer's own `Exit(0)`), a usage error and a typed refusal; a `KeyboardInterrupt`
  raised inside either call (exit `130`, nothing printed); a `typer.Exit` raised while the module is
  imported, while the attribute is read or by the `--call` call — the typed refusal "no verdict was
  reached (stage: input)" it already was; and, measured and kept as found because CLI-SPEC does not
  say what they should give, an exception of typer's usage-error family raised by the workflow's
  code (a usage error), an `ExtractionError` (extraction's refusal — at the CLI's own `classify`
  with the `unsupported-object` reason, the input stage's "not a workflow object", naming the stock
  chain handed in), and the CLI's own `Refusal`, `UsageFailure` and `OutputError` (each one's
  report, exit `2`). `gebra.extract()` gives what it gave, and the pytest plugin is unchanged:
  measured and pinned as found by `tests/plugin/test_outcome_exceptions.py`, pytest's own outcome
  exceptions raised inside a read skip (`pytest.skip`) or xfail (`pytest.xfail`) every property item
  of the target, the session exiting `0`, and `pytest.exit` ends the whole session with the code it
  carries.

- **The state reading no longer runs methods of a `str`-subclass state key's or a `dict`-subclass
  `builder.channels` mapping's own class** (card EX-40; PD-089 §2; DEC-46 §3.10; DEC-50 §3.3 and
  §3.9; PD-135). Reading the state schema, `gebra.extract()` hashed each state key, compared it,
  called its own `encode` and rendered it with `repr()` in two warnings, and called the bound
  `items()` of the builder's `channels` mapping — so a key of the author's own `str` subclass (a
  functional `TypedDict` puts one on the builder unedited) had its `__hash__`, `__eq__`, `encode`
  and `__repr__` run, and a `dict` subclass held as `builder.channels` had its own `items` run
  (measured on the fifteen tested cells; on CPython 3.14 fewer of them ran). Now a
  `builder.channels` that is a `dict`, a subclass included, is read only through `dict.items`
  itself — its storage, in its storage's order — and every key is tested as a `str` on its type
  alone and read as an exact copy of its characters — for the Σ entry, the duplicate test, the
  `optional` flag, the defaults read from a pydantic model (its `model_fields` read through
  `dict.items` too) or a dataclass, and the warnings — so none of those methods runs; whether a key
  holds a code point UTF-8 cannot encode is decided on that copy's code points, never by asking a
  codec. Every extraction in the suite that plants no such object is unchanged in document and
  warnings, and every conformance, round-trip and drift golden is byte-identical. What moves, each
  for such a planted object, measured against the library before this change on CPython 3.10.20,
  3.13.3 and 3.14.7 (the channel keys that are no `str` and the two `encode` keys also on all twenty
  environments of the census) and, where marked, against the released `0.2.0` — that wheel's code
  run as a source tree on the same environments, for the graph handed to `gebra.extract()`, since
  `0.2.0` read no mounted graph's state:
  - a state key that is no `str` — an `int` key in a functional `TypedDict`, a key object, or one
    whose `__class__` claims `str` or raises — raised an untyped `TypeError`, or the `__class__`'s
    own exception, out of `gebra.extract()` (also `0.2.0`), held as a channel or (for the last two
    kinds) as a managed value; now the key has no entry and one `unsupported-construct`
    (`state-key-not-a-string`) names its type, as DEC-50 rules;
  - a `str`-subclass key whose own `encode` refuses a spelling UTF-8 encodes was dropped and warned
    `state-key-unserializable`, and is written now; one whose own `encode` accepts a spelling that
    holds a lone surrogate made `gebra.extract()` raise pydantic's `ValidationError`, and is dropped
    and warned now (both on CPython 3.10–3.13; on 3.14 the earlier outcome was already the new one);
    and an exact-`str` key holding a lone surrogate, in a process that has replaced Python's
    `strict` codec error handler by one returning a replacement, was written with that replacement
    (also `0.2.0`), and is dropped and warned now;
  - a key or `dict`-subclass `builder.channels` whose own method raised when the reading called it
    now gives the document its plain twin gives, the method no longer called — and where that raise
    had been absorbed while a dataclass schema's defaults were read (a node's input schema with a
    defaulted field so named, or on CPython 3.14 the state schema beside a distinct input schema),
    the schema's defaults are read now, so the field's key carries `optional: true` and the
    `graph_version` moves (also `0.2.0` before);
  - a key or `dict`-subclass `builder.channels` whose own method answered otherwise than `str`'s or
    `dict`'s — a `dict` subclass whose `items()` hid a member, dropping a key; a key whose
    `__repr__` answered something else in a warning's message; a standard-library `OrderedDict`
    reordered with `move_to_end`, which decided which of two spellings of one key was kept (also
    `0.2.0`) — is now read by its storage or its characters, as its plain twin is; and
  - the members such an answer, or such a key, kept the reading from reading are read now: what
    that moves, a document to an exception among it, is the entry under Changed above.
  Not changed, and recorded in the never-invokes audit: a `builder.channels` mapping that is no
  `dict` at all is still tested by an `isinstance` that reads its `__class__` and read through its
  own `items()`; `builder.schemas`, whatever its type, a `dict` subclass included, is still read
  so, and a schema's members held as one through their own iteration — as before, since none of
  the frozen rules says what the reading writes without them; these reads stay as found, and the
  project owner's selections of 2026-12-23 send them to a ruling after 0.3.0 (PD-136); an
  exception such a method raises leaves `gebra.extract()` as raised.

- **Shallow inference reads the annotations CPython 3.14 defers, and evaluates none of them**
  (card EX-33; PD-078; ANNOTATION-API-SPEC §4; INTROSPECTION-SPEC §1 rule 3 as DEC-51 §3.7
  states it). On CPython 3.14 (PEP 649/749) a `TypedDict` class keeps no `__annotations__` in its
  namespace, and a function's annotation expressions run when its `__annotations__` is first
  read. So the two §4 patterns that read annotations — input (a), a projection's declared keys,
  and output (b), a `TypedDict` return annotation's keys — found no keys for a `TypedDict` on
  3.14, the inferred contracts differed from 3.10–3.13 (the `annotations-resolved` conformance
  digest moved), and inference's read of a node function's annotations ran their expressions
  inside `gebra.extract()` — the LCEL stitcher's read of a chain function's source too, so a chain
  over a function naming a name that does not exist ended with `NameError`. Inference now reads a
  function that holds an `__annotate__` without running it: the state parameter's and the return's
  annotations are taken from the definition's own source, a name as the binding the annotation's
  scope holds (the class body, a closure cell, the module's globals, the builtins), a module
  attribute from that module's own namespace and a literal as its value; any other expression — a
  call, a subscript, an operator, a name nothing binds — is left unread and named by a new reason,
  `deferred-annotation`, in the `contract-defaulted` record's `why`. On 3.14 a `TypedDict`'s keys
  are read from its `__required_keys__` and `__optional_keys__`, in the order `typing` merged them,
  or sorted where that order cannot be read. Measured on CPython 3.14.7 with each tested pair's
  pins: every fixture of the §4 table infers the keys it infers on 3.13, and the fixtures whose
  annotations record or raise when evaluated show none of them run by inference. What 3.14 cannot
  match is an annotation only evaluation reads: a node whose annotation 3.10–3.13 evaluated at
  `def` from such an expression — a call returning a `TypedDict`, say — infers on 3.14 without it,
  so its inferred `input`/`output`, its D-011 default (`effect: [write]` on 3.10–3.13 and
  `pure: true` on 3.14 for a node whose only write evidence was such a return annotation) and its
  document's `graph_version` can differ from 3.13's; and on 3.14 the `contract-defaulted` record's
  `why` names `deferred-annotation` where an annotation inference consults — the return's, and the
  state parameter's while `input` is open — is an expression the read leaves unread: an ordinary
  `-> dict[str, Any]` among them, for which 3.13 names `not-a-projection`. Tests hold the keys, the
  default and that `why` on each interpreter. On CPython 3.10–3.13 nothing changes — every digest,
  conformance, round-trip and drift golden is byte-identical, and the tests holding them pass on
  the fifteen tested cells — and Python 3.14 stays outside the tested matrix until its extension
  (VERSION-COMPAT §4). Not changed here, and recorded in the never-invokes audit: on 3.14 the
  routing reader is still the first to evaluate the annotations of a function wrapped by a
  `RunnableLambda` bound to a node that declares `destinations=`, a case LangGraph does not
  evaluate while building the graph.

- **A graph compiled with `checkpointer=True` is no longer taken for one holding a user-defined
  checkpointer** (card EX-34; PD-081; INTROSPECTION-SPEC §1 rule 3 as DEC-44 §3.3 states it).
  The compiled path's drawing gate let a `checkpointer` that is `None` or `False` through and
  tested every other value as a saver, so LangGraph's own literal `True` — a subgraph's request
  that its state be kept under the saver its run supplies — was named "the user-defined
  checkpointer builtins:bool, whose `get_next_version()` the drawing calls once per
  write-application". LangGraph's drawing takes `get_next_version` from a checkpointer only when
  it is a `BaseCheckpointSaver` instance and uses its own `increment` otherwise: read in its
  source on the tested lines, and measured by this change's tests on langgraph 1.0.10, 1.1.10,
  1.2.22 and 1.3.0, where the drawing of a graph compiled with `True` calls `increment` and no
  saver's `get_next_version`. The gate now tests `True` by identity, as it tests `None` and
  `False`, and reads nothing else of it; its other tests, their order and what each reads are
  unchanged, and every other value it declined is declined with the same reason — a saver of the
  author's class, one whose `==` and truth test answer `True` among them, and, until card EX-38
  (below) gave a value outside the substrate's domain a reason of its own, an integer such as
  `1`. No document
  that extracted before this change moves in its IR or `graph_version`, and no golden file moves.
  What moves in those documents is outside hash scope (IR-SPEC §6.4): **a cross-check you ask for
  is performed** on a graph compiled with `checkpointer=True` and on a parent mounting such a
  child — `extracted_from.compiled.cross_check`, and the child level's record in
  `extracted_from.child_levels` — where it was declined; and where the two readings disagree,
  **the comparison can now raise `builder-compiled-divergence`** in `warnings` — a router-only
  graph with no `END` wiring, compiled with `True`, carries it as its `checkpointer=None` twin
  does. A graph holding `True` and another hazard the gate tests after the checkpointer has its
  cross-check declined, or is refused, with that hazard named. And **a hand-built `Pregel` with
  no builder holding `checkpointer=True`, refused at the object boundary until now, extracts** on
  the compiled-only path: a document where there was none, whose IR and `graph_version` are its
  own-saver twin's, with one `compiled-only-extraction`. **Such graphs are now drawn** wherever a
  drawing is taken — a cross-check you ask for, or the compiled-only path, asked or not — as their
  `checkpointer=None` twins are, so the reads `tests/never_invokes_audit.md` records as measured
  and not closed (its EX-34 entry and §5) reach them too: measured here for one, the
  `tools_by_name` property of an author `Runnable` whose class names a `langgraph` module, which
  the drawing runs for a `True` graph as for its `None` twin on langgraph 1.2.22 and 1.3.0 (a line
  reads that member from 1.2.19, by LangGraph's source; on 1.0.10 and 1.1.10 neither twin records
  it). A default extraction of a compiled graph with a builder takes no drawing (DEC-47), and its
  document and record do not move.

- **A top-level `checkpointer` outside LangGraph's domain is no longer written as an attached
  checkpointer, and a compiled graph's document no longer carries an empty `runtime`** (card
  EX-38; ratified DEC-44 §3.3, DEC-48 §3.5, DEC-49 §3.3). LangGraph's own type for a graph's
  `checkpointer` is `None`, `True`, `False` or a `BaseCheckpointSaver`, yet `compile()` admits
  other values — `1` and `0` on every tested langgraph line — and any object can be set on the
  compiled graph afterwards, and extraction wrote every such value as `runtime.checkpointer:
  {present: true}`, the document of a graph compiled with `True`. Now such a value is a known
  field with a value the IR cannot map (INTROSPECTION-SPEC §4.1, §8): the document's `runtime`
  carries **no `checkpointer` member**, and the extraction carries **one
  `unsupported-construct`** (`checkpointer-outside-domain` — the construct a mounted graph's
  level has used since EX-21, above) whose `detail` names the value as that record names it: an
  `int` or a `str` as itself — not a subclass of either — and anything else by its type
  (`a builtins:float` for `1.0`, `a decimal:Decimal`), and an integer beyond ±(2**53−1), a string
  holding a lone surrogate or a class name UTF-8 cannot encode by a description a report can
  carry; `ir_partial` is true, since at the top level a missing
  member states nothing. The value is told apart from the domain by identity alone and named
  without its own code running — the tests arm an object whose comparison, truth, hash, rendering
  and attribute reads record, whose `__class__` claims a saver class and whose metaclass records,
  and every value the mounted graph's tests arm, and none records. **A cross-check you ask for**
  of such a graph, or of a graph mounting one, is declined with a reason naming a value outside
  the domain — `the compiled graph binds as its checkpointer 1, a value outside the substrate's
  domain (None, True, False or a BaseCheckpointSaver; DEC-44 §3.3)` — where it named "the
  user-defined checkpointer builtins:int, whose `get_next_version()` the drawing calls once per
  write-application"; **a builderless graph holding one is refused** at the object boundary as
  before, with that reason. A saver of an author's own class keeps that older reason, and `None`,
  `False` and `True` keep their member and their cross-check. And **no `runtime` that holds no
  member is written** at the top level, as at a mounted graph's level (DEC-48 §3.5): the compiled
  path wrote `runtime: {}` for a compiled graph whose `checkpointer` gives no value to read — a
  subclass whose own `checkpointer` property raises `AttributeError` — where the builder path
  writes no `runtime`; now both write none, and, as before, no record is written for it.

  **The documents this moves** (EXTRACTOR-API-FREEZE §3's changelog-named correction class — a
  correction to how extraction reads a construct the format already carries, never an
  `ir_version` event; the class's "at the same `ir_version` floor" holds where the new document
  holds no construct `ir_version` 1.2 carries, and not otherwise, as DEC-48 §3.7 says): a graph
  compiled with a top-level `checkpointer` outside the domain loses
  its `runtime.checkpointer` member, and its whole `runtime` where nothing else is in it (no
  interrupt gate, no declared `recursion_limit`) — its document is then the one its builder
  gives, byte for byte; and a compiled graph whose `checkpointer` gives no value to read loses its
  `runtime: {}`. Each moves its `graph_version`. So **an unedited workflow of either shape
  re-extracts to a different document**. Measured with the released `0.2.0` (its wheel from PyPI,
  one environment: CPython 3.13.18, langgraph 1.3.3), whose document of a graph compiled with
  `1` or `0` is the one it writes for `True` and whose document of the subclass above carries
  `runtime: {}`, against this release's extraction of the same sources (CPython 3.13.3,
  langgraph 1.2.22), classified by this release's `gebra.versioning` and its freshness check: an
  F move at the same `ir_version` floor, and — for a graph compiled with `1` that also mounts a
  compiled graph, which `0.2.0` wrote at 1.0 — a format migration from 1.0 to 1.2 whose residual
  is F (the same sources compiled with `True`: no move, and a pure format migration); the
  freshness check reports the stored document of each moved shape stale (of the `True` sources,
  fresh and migrated), so the freshness marker fails on a moved shape until the workflow is
  re-snapshotted, which records the F move. No golden file moves. **Strict runs:** the new
  warning is reported wherever extraction warnings are, and moves no exit code, as no extraction
  warning does: `gebra verify --strict` over a graph compiled with `checkpointer=1` exits 0 before
  and after this change (measured on one graph).

- **Naming a type and rendering a node or branch name run none of the author's code** (card EX-30;
  PD-067, PD-076; the readings taken at landing are PD-100's). `gebra.extraction.type_identity` —
  the spelling that names a type in every boundary refusal, in warnings, in `extracted_from.source`
  and in the decorators' errors — now reads a Python-defined class's module by iterating the class's
  own namespace with an exact-`str` key test rather than by a hashing lookup, and uses each name
  only as an exact `str` copy. So a planted namespace key's `__eq__`, a `str`-subclass
  `__module__`'s `partition` and `__format__`, the `__class__` that `isinstance` read of a
  `__module__` that is no string, and a `str`-subclass `__qualname__`'s `__format__` no longer run.
  A class whose two names are exact strings, held in its namespace under exact-`str` keys, is
  spelled as before — the tests check every such class reachable in their process, LangGraph's,
  langchain-core's, pydantic's, the built-in types' and gebra's among them — and every conformance,
  round-trip and drift golden is byte-identical. A class whose names were set otherwise by hand can
  be spelled differently, and where its class identity is digest input — §7.4's `provider` member
  and its marker for an unrepresentable object — the `config_digest` or `prompt_digest` of the node
  holding it, and the document's `graph_version`, move with it: a namespace whose `__module__` entry
  is held only under a `str`-subclass key, and a `__module__` that is no string but whose
  `__class__` answers `str` (before, naming such a type ran that object's own `partition` —
  `AttributeError` where it has none), now give an empty package, and a `str`-subclass
  `__qualname__` or `__module__` whose own methods answer otherwise is read by what it stores. A
  name holding a lone surrogate, which only an assignment by hand can give a class, is named
  `<unnamed>` (a qualified name) or as the empty package (a module) wherever a type is named for a
  report: before, a hand-set `__gebra_contract__`, an unreadable `destinations=` holder or a prompt
  template of such a type made `gebra.extract()` raise pydantic's `ValidationError`, a refusal
  naming one carried a message or an `object_type` UTF-8 cannot encode, and such a workflow class
  put into `extracted_from.source` a string no UTF-8 output could hold. Digest input reads the class
  identity through `gebra.naming.digest_type_identity`, the same readers without that substitution;
  what the node of a model whose class identity holds a lone surrogate gets is card EX-36's (below)
  — until it, `gebra.extract()` raised `CanonicalizationError` from the digest computation.
  `gebra.naming.class_identity`
  names a class itself; `gebra.annotations.runtime.type_label` and `class_label`, which
  `gebra.annotations` never exported, are retired into these two — a module holding a lone surrogate
  past its first `.` is now named by its top-level package in their messages too, as the digest
  reading names it. **Node and branch names:** the builder reading takes every `str` node and branch
  name it reads from a builder's `nodes`, `edges`, `waiting_edges` and `branches` as its built-in
  `str` reading before it renders, sorts, compares or carries it, and carries each node's spec from
  its one pass over `nodes`, so no name is looked up; and `gebra.ir.escape_segment` copies a `str`
  subclass before its emptiness test, its normalization and its two replacements. So a node or
  branch name that is a `str` subclass has none of its own methods run by the builder reading or by
  node-id escaping — its `__repr__` in a message, its comparisons in a sort or against `START` and
  `END`, its `__hash__` in a lookup, its `__len__` and `replace`. On the compiled path the
  folded-defaults read still sorts the node names, on the langgraph lines whose builder carries
  `_node_defaults` (1.2 and 1.3), and looks each one up where a node default is set. The
  `barrier-flattened` record's `detail` carried the names as exact `str` objects (since EX-23, above,
  no such record is written; a barrier's ids ride its target node). A message renders
  a plain name as before, and a `str`-mixin enum member used as a node name as the string it is
  (`'a'`), where its own `repr()` gave `<N.A: 'a'>`; its node id and the document's `graph_version`
  are unchanged. A `str`-subclass name whose own methods answer otherwise is read by what it stores,
  its node id included, so such a graph's node ids — and its `graph_version` — follow what the names
  store (in the tests' case the name's own `replace` had given every node one id, and the document
  was refused at validation). A node or branch name that is not a `str` instance, which LangGraph
  stores where the author's own object supplies one, is read as before, but for the branch lookup's
  `__hash__`, which the builder reading no longer makes.

- **A class, reducer or exception name holding a lone surrogate no longer leaves a workflow
  without a document** (card EX-36; DEC-44 §3.4; DEC-50 §3.10). Python lets a class's or a
  function's name be set by hand to text holding a lone surrogate — a code point UTF-8 cannot
  encode, so a document carrying it has no canonical form and no `graph_version` (IR-SPEC §6.1
  step 6). Four places took such a name into what extraction writes, and each now writes what its
  rule gives a value with no spelling:
  - **Digest input.** Where the class identity INTROSPECTION-SPEC §7.4 writes into a node's digest
    input holds one — the model's own class, as the config surface's `provider`, or the class of a
    value that a model field, a binding's keyword arguments or a static prompt message's content
    holds, as its marker — `gebra.extract()` raised `CanonicalizationError`. Now that node's
    `config_digest` or `prompt_digest` is absent, with one `unsupported-construct`
    (`class-identity-unencodable`) naming the node and the class, the class by the reading messages
    use (which names such a class `<unnamed>`, or with an empty package where its module holds the
    surrogate), and the place — `member` (`provider`, `params` or `bound`) or the prompt's `item` —
    in its `location`. No re-spelled identity enters any digest, no other node's digest moves, and
    the graph is not refused. Where an earlier rule already stops the input — a
    `model_construct`-built model missing a field, a prompt item outside §7.4 (b)'s vocabulary, a
    mapping §7.4 (d) writes whole as its `"mapping:key"` marker — the outcome is the one it was.
    `gebra.extraction.prompt_form` answers such a template with a `PromptGap`
    (`"why": "class-identity-lone-surrogate"`, the `item`) where it raised; `coerce` and
    `config_form` write the identity as the class's names hold it, as before.
  - **A channel's declared type** whose rendering holds one — a class's qualified name, alone or
    inside `list[...]` — is written `type:unrepresentable`, warned `state-type-unrepresentable`, the
    key kept in the state schema: the document a type with no spelling (a `TypeVar`) gives.
  - **A reducer** whose rendered name holds one — a function's, or a callable instance's class's —
    is written `reducer:unrepresentable`, warned `state-reducer-unnameable`; the `reducer` member is
    kept, never dropped.
  - **A `retry_on` exception class** whose name holds one makes the node's whole trigger set
    opaque: `retry_on: []` with `retry-on-opaque`, the document a callable `retry_on` gives, never
    the other names alone.

  The last three gave a document whose `graph_version()` raised `CanonicalizationError` where the
  name is a plain `str`, and — for a channel type's or a `retry_on` class's `__qualname__` that is a
  `str` subclass — made `gebra.extract()` raise pydantic's `ValidationError`, an error holding the
  name that runs its own `__repr__` when it is rendered. **The new documents:** each such source now extracts to a document that
  has a `graph_version` where it had none — on the builder path, the compiled path and inside a
  mounted graph's level, where the state schema's records carry `level`. A snapshot carries its
  document's `graph_version`, so none of these could be stored before. No golden file moves, and in the
  tests every twin source — the same source with names UTF-8 encodes, a `TypeVar`, a callable
  `retry_on` — keeps the `graph_version` it had before this change. The check is made on what
  extraction had already read — the name's code points — and asks no codec; it reads nothing more of
  the class or the name and runs none of an author's code, and the record names the class through
  the readers that name a type in every message. What those earlier readings run is
  unchanged and named in `tests/never_invokes_audit.md` (EX-36's entry) — among them, a reducer
  function's or a generic type's name that is a `str` subclass still has its `__format__` and
  `__str__` run, once each, by the rendering of that name.

- **An integer in `gebra.toml` too long to render, or too large for a float, no longer breaks
  the extraction that reads it** (card EX-32; PD-076; ANNOTATION-API-SPEC §2). The TOML parser
  bounds only a decimal integer literal by Python's integer-string conversion limit (4300 digits
  by default), so a hexadecimal, octal or binary literal parses into an integer of any length.
  Two routes let such an integer break an extraction that reads the file, and both are closed:
  - **Every sidecar record names such an integer.** The `annotation-invalid` records the loader
    writes for a `schema` value it does not load (`schema-unknown`, its `schema` member), a
    `nodes` value that is not a table (`nodes-table-invalid`), a node entry that is not a table
    (`entry-not-a-table`) and a slot value the shared check rejects (`slot-value-invalid` — its
    `value`, the members of a `join_key` or `projection` value included) carried the integer
    itself, so past the limit `gebra.extract()` returned and `to_json` of its envelope raised
    `ValueError`. These records now read an integer as the `[runtime]` records have since card
    EX-19, and as the records of `gebra.recursion_limit` do: itself within ±(2**53−1), the I-JSON
    exact range IR-SPEC §6.3 fixes, and as `"an integer outside the I-JSON exact range
    ±(2**53−1)"` beyond it. **So these four records also move for an integer between ±(2**53−1)
    and the digit limit** — `schema = 9007199254740992`, or a `pure` of `2**60` — which they
    carried as its digits and now name the same way. The `[runtime]` records do not move, and
    no other value moves in any record: a string, a boolean, an integer within the range, a float,
    and every value a record named by its type before are carried or named as they were, and no
    record that was written before changes its rule, scope, node, slots or message.
  - **The shared slot check refuses such a value with its own error.** The check the decorator,
    the sidecar and a tool's `args_schema` share wrote an integer outside ±(2**53−1) into its
    refusal, and widened an integer `temperature` with `float()`: a `seed` or an `args_schema`
    integer past the digit limit raised `ValueError`, and an integer `temperature` past the float
    range — a 310-digit decimal is enough — raised `OverflowError`. Neither is the
    `GebraContractError` the sidecar and the tool-carried tier catch, so `gebra.extract()` raised.
    Both are now a `GebraContractError` (`slot-value-invalid`, slot `deterministic` or
    `args_schema`): from the sidecar, the slot's `annotation-invalid` record (`slot-value-invalid`),
    the sidecar declaring nothing for the slot; from a tool's schema, `tool-schema-unreadable`, the
    tier declaring nothing; on the decorator surface, the error `@gebra.deterministic(seed=2**53)`
    already raised. The refusal names such a number by its size — "seed is an integer of 14800
    bits, too long to render as digits, outside the I-JSON exact integer range ±(2**53−1) …" — or,
    for a `temperature`, as "an integer too large in magnitude to be a float". A refusal that
    wrote its number before keeps its message byte for byte, and an integer `temperature` a float
    can hold is widened as before. Whether an integer is past the float range is decided on its
    exact value, so a `temperature` whose own conversion raises `OverflowError` for any other
    reason — an `int` subclass's own `__float__`, an object that only claims to be an `int` —
    still raises it.

  An extraction that raised now returns a document: the rejected value is absent from it and its
  slot is left to the other tiers, as for any rejected declaration. No document that extracted
  before moves, since what moved is warning `detail` and messages, outside hash scope, and no
  golden file moves.

## [0.2.0] - 2026-11-16

A MINOR after the `0.1.1` patch, because rulings taken since then move public contracts. A loop
bounded only by LangGraph's recursion limit can now declare that limit with its justification,
and P-02 passes it by witness form (b); a compiled graph mounted as a node is disclosed as read
as one node wherever extraction's reads find it; P-04 no longer decides the reads a `Send` target
makes along its `send` edge; the run report carries what extraction said; and a router keyed by a
plain `Enum` with `str` values extracts. Semantic versioning's `0.y` rule lets anything change
before `1.0.0`, and this project cuts a MINOR when a ruled landing moves a public contract; this
one carries several breaks. Each move is named here with the ruling it follows, and the entries
below record how each landed. The number is `0.2.0` rather than the `0.1.2` the development
checkout's dev segment named — a segment that names the next patch by rule rather than by
promise — and no `0.1.2` was released.

What moved, each with its ruling:

- **`report_format` is `1.4`, up from `1.3`** (DEC-37 for `payload_readers`, DEC-35 §3.8 and
  DEC-36 §4 for `extraction_notes`; DEC-35 §3.3, one `report_format` MINOR per release, whose row
  in REPORT-FORMAT-SPEC §1.6 this cut stamps). Two optional members join: `payload_readers`, on
  P-04's pass witness and on its failing report's primary record, and `extraction_notes`, on the
  run report. A strict `1.3` consumer refuses a `1.4` report that carries either, and `gebra
  display --report` refuses a `1.3` report file, naming the version it reads — re-run `gebra
  verify` to get a `1.4` one.
- **P-04's verdict changes on graphs whose `Send` fan-out extracts as a `send` edge** (DEC-37,
  the ruling on P-04 over `Send` payloads). In `0.1.1` a node entered through a `send` edge that
  reads a key only the `Send` payload hands it — the per-branch `id` of a map-reduce worker, say
  — failed `read-key-never-written-on-path`, because its reads were decided against the state its
  sender had produced. Along that edge its reads are now not decided, and the node is named on
  `payload_readers`. A node entered only through `send` edges raises no P-04 obligation at all: a
  document whose only P-04 findings were reads at such nodes now passes, on one with other
  findings those reads drop out of them, and a passing report's `coverage` no longer lists that
  node's reads. A node also entered by an ordinary edge, a `path_map` label or `entry` has its
  reads decided over those in-edges alone: a key that some path from `START` through one of them
  leaves unwritten still fails at it, on a path that ends on one of them, and for such a node
  `coverage`, `satisfied_by` — which can now be empty on a covered entry —
  `writers_on_other_paths` and a finding's `path` can differ from `0.1.1`'s. The change runs one
  way: on the same document, no `0.1.1` P-04 pass becomes a fail. A router that declares its
  targets with no return hint naming `Send` extracts as `conditional`, and one whose hint names
  `Send` but that declares no targets as `dynamic`, and P-04 decides both exactly as before; on
  a document with no `send` edge, P-04 reports exactly as before. This is a verdict change on
  adopters' graphs, not only a fix: a gate that recorded `0.1.1`'s P-04 verdict on such a graph
  can see a fail become a pass, and its findings and witness change.
- **A graph's recursion limit can be declared** (DEC-36, the ruling on the declaration surface
  and the subgraph disclosure). `gebra.recursion_limit(graph, value, justification=…)` or a
  `[runtime]` table in `gebra.toml` fills `runtime.recursion_limit`, P-02's witness form (b), and
  P-02 passes a loop with no counter guard and no `variant` by that form, with its warning-grade
  note, which `--strict` promotes. A declared limit is a recorded step budget for the whole graph,
  its justification attested and never evaluated — not a bound on that loop, and not a statement
  that the loop halts; it does not clear a counter guard whose loop has no wired exit, which still
  fails `counter-guard-without-exit-edge`. A `with_config(recursion_limit=…)` binding never fills
  the slot: with no declaration it is disclosed, and P-02 fails the loop as before. `ir_version`
  does not move, and the declaration surface changes no IR document of a graph that declares
  nothing; one that declares a limit gets a different `graph_version`, since the slot — its
  justification included — is inside hash scope.
- **A compiled subgraph read as one node is disclosed wherever extraction's reads find it**
  (DEC-36): on the envelope's new `disclosures` member, in the run report's `extraction_notes`
  and on stderr. The disclosed set is a lower bound, not a census — a subgraph compiled with
  `checkpointer=False` and reached only from inside a node body is seen by no read — and every
  disclosure says so. A disclosure is not a warning and not a finding — no exit code moves and no
  strict flag promotes one — and it sits outside hash scope.
- **A plain `Enum` member with a `str` value is a routing label** (DEC-38, which amends DEC-32's
  ruling 1). Wherever extraction reads a builder — an uncompiled graph, or a compiled one through
  its `.builder` — a router keyed by such members, refused by `0.1.1`, now extracts with each
  label spelled as the member's stored value, and every other label that is not a string is still
  refused. The admission moves neither `ir_version` nor any existing digest: the label lands in
  the existing `path_map`, and no refused object ever produced IR. A compiled graph with no
  builder is read from LangGraph's drawing, as in `0.1.1`, and keeps the labels the drawing
  carries: LangGraph renders a router's keys with `str()` when the graph is compiled, so a plain
  `Enum` member's label there is that rendering (`AgentDecision.TOOL`), not its stored value. On
  the compiled path, the gate that card EX-28 landed holds the admission to the builder reading
  (DEC-38 §3.10): a compiled graph whose `destinations=` dict carries such a member as a label
  extracts from its builder with the compiled-level cross-check declined — LangGraph's own
  drawing would hash the member, reading its `_name_` — and
  `extracted_from.compiled.cross_check` records `performed: false` with the reason; a compiled
  graph with no builder whose drawing would carry a label that is not a string is refused with
  `no-extractable-surface` before the drawing runs.
- **A dict-valued `destinations=` is read the way LangGraph documents it** — keys are targets,
  values are labels (DEC-38, which rules it a changelog-named correction; card EX-27). This moves
  `graph_version` for a graph whose `destinations=` labels are not its own targets, and the
  verdicts read off that edge with it: P-01's `path-map-target-undefined`, which `0.1.1` reported
  where such a label named no node, is no longer reported there, and P-02, P-04 and P-06 now
  decide the edge LangGraph declares, so their verdicts on such a graph can differ from
  `0.1.1`'s. Two targets declared under one label, which `0.1.1` extracted, now refuse with
  `label-collision`, since a `path_map` keeps one target per label (DEC-32's ruling 2) — give
  each target its own label. A routing declaration held in anything but a `dict`, `tuple`,
  `list`, `set` or `frozenset` is now warned `unsupported-construct` and declares nothing; no
  decision record rules that posture, and `0.2.0` ships it as landed (PD-067). That moves
  `graph_version` wherever such a declaration compiled, and the verdicts read off the edges it
  declared can differ from `0.1.1`'s with it: a `destinations=` given as another mapping or
  iterable — a `MappingProxyType`, a `deque` or a dict view, say — which `0.1.1` read as
  declaring its edge, besides the router case the EX-27 entry under Fixed names.
- **Built-in-type subclasses in routing declarations and drawings are read as the built-in
  type** (DEC-32's `str`-subclass clause; DEC-38 §3.2 and §3.5): a `str` subclass used as a
  routing target, a drawn node id or a drawn label, and a `dict`, `tuple`, `list`, `set` or
  `frozenset` subclass holding a routing declaration are now read through the built-in type's own
  accessors, never the subclass's methods. A document moves inside hash scope only where those
  methods — truth test, hashing, comparison, iteration — disagree with the built-in type's.
- **Newly refused when a compiled graph has no builder, or declined on the cross-check where it
  has one** (DEC-19's Ruling 3, the drawing's hazard gate): a graph whose drawing carries a user
  mapper in a registered entry, a writer or write entry whose class LangGraph did not define, or
  static writes declared in any container but an exact `list` or `tuple` of exact tuples.
- **`gebra.testing.mutations`** (DEC-37): the four P-04 operators that inject a state read and
  the six self-loop operators of P-02 and P-06 now raise `ValueError` on an anchor a `send` edge
  enters, where the ruling changes what they predict; the module's mutation strategies draw those
  operators' anchors from the other nodes, and the new `send_targets()` names the ones excluded.
- **The catalog charter's vocabulary** (DEC-35, DEC-42): the registry's scope vocabulary gains
  `catalog` beside `phase-0-wedge` and `deferred-to-phase-1`, and no row carries it yet; the
  display-only `detail` of the not-implemented marker for a property with no validator no longer
  says the property is outside the Phase-0 wedge or calls its catalog section a stub — it says
  the property has no validator in this release, names its catalog section, and keeps "No verdict
  was reached — this is not a pass." verbatim. The status token `deferred-to-phase-1` is
  unchanged on the wire.
- **The tested matrix** (VERSION-COMPAT §3 and §4; a ceiling extension and a cap, neither of them
  a contract move): cell 3 moved to langgraph 1.2.22 with langchain-core pinned per Python —
  1.8.0 on Python 3.11–3.13, 1.7.7 on 3.10 — justified by drift-suite CI run 43651528532, in
  which every drift golden held. Python 3.14 is capped at the tested 3.13: the scheduled run
  42656942210 on CPython 3.14.4 was red, version-gap issue
  [#17](https://github.com/Gebra-Tech/gebra/issues/17) records it, and on 3.14 the first
  `gebra.extract()` still warns `GebraVersionWarning`.

One gap this release does not close: a router or a conditional entry declared with an empty
`path_map` (`path_map={}`) gets no edge — for the conditional entry, an empty `entry` — and, read
from an uncompiled builder, no warning, although LangGraph then routes by the router's return
value (read from LangGraph's source; gebra runs no graph). This is unchanged since `0.1.1`.

What did not move: `ir_version` is `1.0`, and `1.1` for a router whose targets are decided at run
time, as in `0.1.1` — neither DEC-36 nor DEC-38 moved it — and the `gebra.ir` package, the IR
models with their canonical form and serialization, is byte-identical to `0.1.1`'s source: the
format and its hashing did not move, though what extraction writes into it did where the bullets
above say. No condition ID of the wedge properties was added, removed or renamed, and no
severity, claim class or exit-code rule moved. The CLI's verbs — `verify`, `snapshot`, `diff`,
`display` and `history` — and their options and exit-code rules are as in `0.1.1`, and no name
was removed from any package's public exports. The `.gebra/` store format did not move: the
`gebra.store` package differs from `0.1.1`'s only in a docstring example's version. Compared with
the `0.1.1` sdist, every IR round-trip and canonical-form golden, every extraction conformance
and parity golden and every drift golden kept its bytes, except the `lcel-tool-bound`
conformance golden, retaken when the development lock moved to langchain-core 1.8.0 because its
`config_digest` carries the installed core's version; `builder-enum-labels` is new.

**The release cut itself** (card REL-13). The declared version is `0.2.0` in `pyproject.toml`,
`gebra.__version__` and `uv.lock` together, so the release workflow's install smoke and the
lockfile check agree with the tag; this dated section is what the release gate ships as the
release notes; the README's status paragraph and quickstart transcript, the three documentation
pages whose transcripts print the version and the IR concept page whose example names it were
swept to `0.2.0` and re-executed, and the install guide's paragraph on the two version numbers
and the adopter guide's note on which release carries its surfaces were brought to this release;
`SECURITY.md`'s supported line moves to `0.2.x`, the line this release opens; REPORT-FORMAT-SPEC
§1.6's `1.4` row is stamped by this cut, as DEC-35 §3.3 rules; and `CONTRIBUTING.md`'s dev-cut
examples name `0.2.1.dev1`, the next routine cut off this declaration. This change creates no
tag: the tag naming this version is pushed on the public repository after this landing's own CI
run is green, and the publish job runs only after a person approves it.

Everything below is the record of how that release was built, card by card, kept verbatim from
the `[Unreleased]` section it accumulated in after `0.1.1` — the dev cut that re-opened
development at `0.1.2.dev0` included, since that is where this line began.

### Added

- **The run report carries what extraction said: `extraction_notes`** (card CLI-12; DEC-35 §3.8,
  DEC-36 §4; REPORT-FORMAT-SPEC §1.2). A run whose subject was extracted from a live workflow now
  carries extraction's warnings, then its disclosures — a node that mounts a compiled subgraph read
  as one node (`subgraph-read-as-one-node`), a limit bound with `with_config` and declared nowhere
  (`recursion-limit-bound-without-justification`) — as structured records in the order extraction
  emitted them: `code`, a display-only `message`, the `node` and `slots` they name, and a JSON
  `detail`. Before, the warnings reached stderr only and the disclosures the Python API only, so a
  CI job reading the JSON or SARIF report never learned that a mounted subgraph's interior went
  unread. The human report shows the notes in a block of their own under the
  subject line, each disclosure under the label `extraction disclosure`, never the warning's;
  `--format json` carries each record whole; `--format sarif` carries one tool execution
  notification per note at level `note`, in `runs[0].invocations`, which a run with no note does
  not emit; and the pytest plugin's closing report prints them, its `ExtractionNote` gaining
  `disclosure`. `gebra verify`, `gebra snapshot` and `gebra diff` write every disclosure to stderr
  after the warnings, under the same label, and `gebra snapshot`'s refusal renders the notes with
  its report. **Notes are never findings**: no exit code, count or strict promotion turns on one,
  and the same IR verified as a document — which carries none, as a stored snapshot carries none —
  answers with the same exit code and the same gate. New in `gebra.verify`: `ExtractionNote`,
  `ExtractionNoteCode`, `extraction_notes_of(envelope)` and `with_extraction_notes(report,
  notes)`; `verify()` itself is unchanged, and the caller that extracted attaches the notes.
  `report_format` stays `1.4`: the member joins the row `payload_readers` opened, as the release's
  one MINOR. A strict `1.3` consumer refuses a `1.4` report that carries it.

- **P-04 reads a `Send` target's input as the payload it is** (card VAL-17; DEC-37).
  LangGraph's `Send(node, arg)` hands its target `arg`, not the graph state, and the IR's `send`
  edge records neither what the payload carries nor how many branches run. P-04 used to decide such
  a node's reads against the state its sender had produced, so a key that arrives only in the
  payload — the per-branch `id` of a map-reduce worker, say — failed
  `read-key-never-written-on-path`. A reachable node entered through a `send` edge is now a
  *payload reader*: along that edge its declared reads raise no obligation and are not decided,
  and the node is named on a new optional member, `payload_readers`, on the pass witness
  (`DataflowWitness`) or on a failing report's primary record (`P04Failure`) — neither a silent
  pass nor that failure. Where the same node is also entered by an ordinary edge, a `path_map`
  label or `entry`, its reads are decided over those in-edges alone and an offending path ends on
  one of them; on a loop that re-enters the node that way the path visits it twice. A `send`
  target's own writes still reach the nodes after it. The human report prints a `payload readers`
  line, SARIF carries `gebra/payloadReaders` in the primary result's property bag, and the pytest
  plugin's closing report names the readers. The ruling reaches a fan-out extracted as
  `kind: send` — a router that declares its targets and carries a `-> list[Send]` return hint. A
  router that declares its targets with no such hint extracts as `conditional`, and its target is
  decided exactly as before; one with the hint and no declared targets extracts as `dynamic`, as
  before.
  On a reader with a `send` arm, `satisfied_by` and `writers_on_other_paths` name only the writers
  upstream of it through its other in-edges, and `satisfied_by` can be empty on a covered entry
  when the reader is covered only by its own earlier visit.

- **DEC-37's three P-04 fixtures join the vendored corpus: 71 → 74** (card VAL-17; DEC-37;
  vault `Gebra-Tech/initial-documents@7b6995d`, re-vendored with the provenance manifest).
  Each matches P-04 by §0.3 model equality on arrival. `positive-05-send-template-payload-reader`
  passes, its `send` target named on `payload_readers`;
  `negative-05-payload-key-read-from-state-downstream` fails at the node after the fan-out that
  reads the payload key from the state — one finding, where the reading before DEC-37 gave two;
  and `negative-06-mixed-arm-reader-state-arm-unwritten` fails at a `send` target also entered by
  an ordinary edge, on the path through that edge. No existing fixture changed. The corpus floors
  (`CORPUS_FLOOR` 74; `dataflow-completeness` at 5 positive and 6 negative), the fidelity matrix's
  P-04 row (16 obligations, 14 matched) and the P-04 page's tour of the directory (eleven
  reports) move with it.

- **A plain `Enum` member whose stored value is a string is now a routing label** (card EX-27;
  DEC-38, which amends DEC-32's ruling 1). A router whose `path_map` is keyed by members of
  `class AgentDecision(Enum)` with `TOOL = "tool"` and `END = "finished"` was refused at the
  boundary; it now extracts, each label spelled as the member's stored value — `"finished"`,
  never `"END"` and never `"AgentDecision.END"` — so the plain enum, its `(str, Enum)` twin and
  the same graph keyed by plain strings extract byte-identical. Reading a label touches nothing
  of the member but its type and its own instance dictionary, through unbound accessors: no
  attribute of the member is looked up and none of its methods runs (no `str()`, `repr()`,
  `format()`, `.name` or `.value`), and the label gate is now `issubclass(type(label), str)`
  where it was `isinstance`, which read `__class__` through the member's own attribute access.
  Every other non-string label is still refused with `construct-not-carried` — `bool`, `int`,
  `IntEnum`, `IntFlag` and `Flag` members, an enum whose stored value is not exactly a `str`, an
  enum whose class or a base defines `_value_` — and the message now names the label's type,
  why it has no spelling, the admitted form and the workaround. A routing **target** that is an
  enum member is refused with `unrepresentable-node-id` — on a router, a node routing
  declaration or a conditional entry — before anything compares, hashes or escapes it; a member
  as a router's or a conditional entry's `path_map` target used to escape `extract()` as a raw
  `TypeError`. Where one object is both label and target — the identity map a `Literal[...]`
  hint with no `path_map` makes, or a `destinations=` tuple or list — it is read as a label
  first, so a key the label rule cannot spell keeps `construct-not-carried`, and an admitted
  member is then refused as a target. A string target, a `str` subclass included, is read as a
  built-in `str` first. Two labels that collide after projection, such as an enum value meeting
  a string label, refuse with `label-collision`. The `Literal` members of a router's return
  hint are spelled by the same rule in the `router_codomains` provenance record, outside hash
  scope: NFC-normalized as keys are, so a decomposed member equal to its key no longer records a
  disagreement, and a metadata string beside a `Literal` (`Annotated[Literal["a"], "doc"]`) is
  no longer recorded as a label. A return hint written as a string is still evaluated by
  `typing.get_type_hints()`, which reads each `Literal` member's `__class__` and hashes it;
  extraction adds no read of its own to that evaluation. **The admission moves neither
  `ir_version` nor any existing digest**: the label lands in the existing `path_map`, every
  document the admitted form produces is one the format already admits, and no refused object
  ever produced IR. A new conformance golden, `builder-enum-labels`, pins the admitted form, and
  every existing conformance, round-trip and drift golden is byte-identical. The rule applies
  wherever the builder is read — an uncompiled graph, or a compiled one through its `.builder`;
  a compiled graph with no builder keeps the labels the substrate drew, and is refused when a
  label it would draw is not a string (card EX-28, under Fixed below). On a compiled graph whose
  `destinations=` dict holds an enum member as a label, extraction used to stop at a raw
  `TypeError` before the compiled-level cross-check; it now completes, and that cross-check is
  declined: LangGraph's own drawing would hash the member, reading its `_name_` inside the
  substrate, so the drawing is not taken (card EX-28).
- **A compiled subgraph that extraction reads as one node is now disclosed** (card EX-20;
  DEC-36, which amends DEC-19's Ruling 1). In `ir_version` 1.0 and 1.1 a mounted subgraph is
  carried as its parent node only — no child nodes, edges, `entry`, `finish` or state — and
  extraction used to record the fact only in `extracted_from.compiled.subgraphs`, on the
  compiled path. The envelope `gebra.extract()` returns now has a `disclosures` member, after
  `warnings`: one `subgraph-read-as-one-node` record per node that either of two reads finds, in
  node-id order, carrying the node id, the read that saw it (`direct-mount`, `get-subgraphs` or
  both), the reads the extraction ran, the child members that were not read, that child
  expansion is the named ir 1.x feature of DEC-19's design register and is not performed in
  1.0/1.1 output, and the sentence that the set is a lower bound, not a census. The two reads: a
  node whose bound object is a `langgraph.pregel.Pregel` instance, read off the builder on the
  builder and the compiled path alike through the `isinstance` check DEC-36 rules, and
  `get_subgraphs()` on a compiled graph, which also reaches a subgraph a node holds through a
  sequence, a lambda or a closure, and skips every subgraph compiled with `checkpointer=False`.
  So a directly mounted `checkpointer=False` subgraph, which the getter misses, is disclosed;
  one reached only from inside a node body is seen by neither read, an uncompiled builder sees no
  subgraph that is not a node's own bound object, and a compiled graph with no builder sees no
  `checkpointer=False` subgraph — every record says the first, and a record made without a
  `get_subgraphs()` read says the second. The disclosures are a closed vocabulary of their own,
  exported from `gebra.extraction` (`ExtractionDisclosure`, `ExtractionDisclosureCode`,
  `DisclosureRule`, `DISCLOSURE_RULES`, `disclosure_rule`) — **not warnings**: the ten warning
  codes are unchanged, a subgraph-bearing extraction carries exactly the warnings it did, no
  exit code moves and no strict flag promotes a disclosure, so a strict run does not fail
  because a subgraph's interior was not checked. They sit outside hash scope, so no
  `graph_version`, conformance golden or stored snapshot moves. Every run that extracts the
  workflow now reports them, through the run report's `extraction_notes` (the first entry
  above); verifying a saved IR document or a stored snapshot extracts nothing and carries
  none.
  `extracted_from.compiled.subgraphs` still records what `get_subgraphs()` reported, now in the
  node-id order the ledger fixes (UTF-16 code units), which differs from the order it had only
  for node names that mix characters beyond U+FFFF with ones in U+E000–U+FFFF.
- **A graph's recursion limit can now be declared, and extraction carries it into
  `runtime.recursion_limit`** (card EX-19; DEC-36). The slot is P-02's witness form (b) — a
  justified step budget, a blanket over every cycle — and until now no surface could set it, so
  a loop with no counter guard and no `variant` failed P-02 however the graph was configured.
  Two surfaces declare it, both members required: `gebra.recursion_limit(graph, value,
  justification=…)`, a new top-level name that attaches `__gebra_runtime__` to the graph's
  builder — which every compiled copy, `with_config` copies included, shares — and returns the
  object it was given; and a `[runtime]` table in `gebra.toml`, `recursion_limit = { value = 38,
  justification = "…" }`, under the unchanged `gebra-sidecar-v1` schema tag, read on the builder,
  compiled and compiled-only paths. Both are read from graphs only: an LCEL chain's document
  never carries the slot, and a declaration made on a chain changes nothing extraction emits —
  a chain's edges run only from one step to the next, so it has no loop for the budget to bound;
  an invalid `[runtime]` table is still warned on every path. The call refuses a `bool` or
  non-integer value, one below `1`
  or above `2**53 − 1`, a blank or non-string justification, a second declaration on the same
  builder (identical value included) and an object that will not hold the attribute, with
  `GebraContractError`; the sidecar rejects the same declarations with an `annotation-invalid`
  warning of scope `runtime` naming the file, the key and the rule (new `SidecarRule` codes
  `runtime-table-invalid`, `runtime-key-unknown`, `recursion-limit-invalid`) and leaves the slot
  absent; the loader reports a sidecar's issues in the order the file writes its top-level keys,
  `[runtime]` and `[nodes]` alike. The code surface outranks the sidecar; a sidecar object that
  differs is an
  `annotation-conflict` of scope `graph`, and the code declaration is kept. A
  `with_config(recursion_limit=…)` binding on a compiled graph **never fills the slot**: beside
  an equal declaration it corroborates, beside a different one it is an `annotation-conflict`
  (the declaration kept), and with no declaration it is disclosed by a graph-scoped
  `recursion-limit-bound-without-justification` record on the envelope's `disclosures`; it is
  recorded in `extracted_from.compiled.recursion_limit_binding` (`RecursionLimitBinding`,
  `BindingOutcome`) in every case, and a bound value that is not a usable integer is an
  `unsupported-construct` warning and no binding. LangGraph's default limit is never read.
  gebra's own reads take the declaration and the binding from instance dictionaries, through
  the admitted class's own descriptor, so none of them runs a property or `__getattr__` of the
  graph; LangGraph's own drawing — the compiled-level cross-check, and the compiled-only path's
  topology read — still reads `config` through the object's attribute access and merges it, as
  it did before this change. With a
  declaration, P-02 passes such a loop via form (b)
  with its WARNING-grade note, and `--strict` promotes that note; without one — or with a binding
  alone — P-02 fails it as before. **No `ir_version` moves, and no document of a graph that
  declares nothing changes by a byte**; a graph that declares a limit gets a different
  `graph_version`, since the slot is inside hash scope. `contract(recursion_limit=…)` stays
  refused, its message now naming both surfaces. The new warnings render wherever warnings do;
  the binding record, a disclosure, is reported by every run that extracts the workflow,
  through the run report's `extraction_notes` (the first entry above).
- **An adopter guide** (card DOC-22; DEC-36, DEC-37, DEC-38). `docs/guides/adopter-guide.md`
  joins the site's guides: five shapes an existing agent uses, each with what gebra reads, what
  it reports and what to write, every example executed in CI over a small agent module whose
  node bodies raise if anything calls them. A loop bounded only by the recursion limit —
  `gebra.recursion_limit` and the sidecar's `[runtime]` table, P-02's pass by form (b) with its
  warning-grade note, the strict gate, and that a declared limit is a recorded bound, not a
  statement that the loop halts. A compiled graph mounted as a node — the
  `subgraph-read-as-one-node` disclosure on stderr, in the human report's extraction notes and in
  `--format json`, with no exit code moved. A key a `Send` hands its target — P-04's
  `payload_readers`, and the `Send` return hint with declared targets that makes the fan-out a
  `send` edge. A router keyed by an `Enum` — a plain `Enum` with `str` values, spelled by those
  values, and the forms still refused with the refusal's way round. And an approval gate in front
  of a write — a token the allow branch writes and the guarded write reads, which makes a route
  around the gate a P-04 finding: the pattern's three conditions, and a box naming what such a
  pass does not show (the token written before the gate, the proposal changed after the allow
  branch) beside the plain statement that gebra does not check gate ordering as a rule of its
  own. The P-02 and P-04 pages and the CI-gating guide link to it. The CLI reference's `--call`
  paragraph now says that without `--call` the attribute you named is never called, rather than
  that nothing is, and that importing the module still runs its top-level code; its import steps
  say the attribute is not called, beside a module `__getattr__` that `getattr` runs for a name
  the module does not hold.

### Changed

- **The documentation states which properties this release checks in one generated table, and no
  prose states it as a number** (card DOC-21; DEC-35 §3.5 (c), DEC-42 §3.1). "What gebra checks"
  gains a property catalog table — every catalog property's ID, slug, claim class, severity, scope
  and whether this release checks it — rendered from the property registry by the new
  `tools/property_table.py` and held to it in CI (`--check` in the `docs` job, and a test in every
  matrix cell). Prose that counted properties ("the five properties", "the other eight") points at
  the table instead, so a property's landing moves its row in the generated table, and the tests
  hold the README's two property rows and the hand-written *What each checked property decides*
  table to the registry, rather than leaving a stale count on every page; the catalog's size is the
  one count kept, and `tests/docs/test_property_counts.py` scans the README, the documentation and
  the package's own messages for count phrasings and fails on one. The README's row for the
  properties with no validator moves from "out of scope for this phase" to "in progress", citing the
  validator cards that carry the work: each has no validator in this release and is answered in
  every run that reaches a verdict by a structured not-implemented marker, never a silent pass. The
  pages whose prose still spoke of Phase 0 as the present, or called a property "outside this
  release", now use the charter's copy — a property *has no validator in this release*. The
  architecture overview no longer counts the places where code that is not gebra's runs: beside
  `--call`, imports and annotation evaluation it names the gated drawing a compiled graph is read
  through — LangGraph's own code, save for the members a `Pregel` subclass overrides, and able to
  read an author's objects through their own attribute access and hashing — and gebra's own reads
  that reach an author's objects, and points at the never-invokes audit as the reads measured so
  far, not a complete account; the CLI reference's opening stops counting paths and points there.
  The IR concept page describes a 1.1 document as what it is in this release — extracted, verified,
  snapshotted and diffed. Docstrings on `gebra.verify` that counted the wedge follow, and the API
  reference with them; no name, signature, verdict or report moves.

- **The tested matrix: cell 3 moves to langgraph 1.2.22 with langchain-core pinned per Python,
  and Python 3.14 stays outside the tested range** (card GOV-16; VERSION-COMPAT §3/§4; PD-078).
  The `compat-cell-3` and `compat-test` extras now pin langgraph 1.2.22 with
  langgraph-checkpoint 4.3.2, langgraph-prebuilt 1.1.2, langgraph-sdk 0.4.14,
  langchain-protocol 0.0.21 and pydantic 2.14.3, and langchain-core per Python: 1.8.0 on
  Python 3.11–3.13 and 1.7.7 on 3.10, because core 1.8.0 declares `Requires-Python >=3.11` — so
  each Python's cell installs what pip installs for that Python's users. The extension is
  justified by drift-suite CI run 43651528532 (langgraph 1.2.22 + langchain-core
  1.8.0 on Python 3.11–3.13, 1.2.22 + 1.7.7 on 3.10), in which every drift golden held. Each
  of cell 3's drift reports carried five soft divergences — langgraph 1.2's new `trace_policy`
  node-spec field, on the spec and on `add_node`, and three langchain-core surfaces whose 1.7 or
  1.8 line was not yet inventoried — and version-gap issue
  [#16](https://github.com/Gebra-Tech/gebra/issues/16) lists the eight distinct lines across the
  cell's four Pythons, the three core surfaces once per core. All of them are now recorded in the
  drift suite's inventory, citing that run and that issue. The
  split is a `python_version` marker on the extra's line, the one marker a compat extra may
  carry: `tools/matrix_constraints.py` reads it (`split_requirement`, `cell_pins`) and refuses
  any other. `uv.lock` and `tools/matrix-constraints.txt` follow; with the cells now pinning
  pydantic and langchain-protocol apart, neither is constrained any more, so the jobs that
  install no cell extra resolve them fresh, as they already resolve langgraph and
  langchain-core. The development lock follows cell 3 to langchain-core 1.8.0, so the
  `lcel-tool-bound` conformance golden, whose `config_digest` carries the installed core's
  version, is retaken there, as its README requires on a core lock bump; every other golden kept
  its bytes. Python 3.14 is capped at the tested ceiling, 3.13 — VERSION-COMPAT §4's red
  path: every frozen cell installs on CPython 3.14 and the drift suite holds there, but the
  full suite does not (the scheduled run 42656942210, on CPython 3.14.4 with cell 3's earlier
  pair, langgraph 1.2.10 + langchain-core 1.5.3, is red), because Python 3.14 stores
  annotations lazily (PEP 649/749) and shallow inference finds no annotation keys there.
  Version-gap issue:
  [#17](https://github.com/Gebra-Tech/gebra/issues/17).
  On 3.14 the first `gebra.extract()` therefore still warns `GebraVersionWarning`. No version
  literal moved.

- **P-01's `dead-end-node-not-wired-to-end` help names the explicit edge to END** (card CLI-12).
  The rule's `help` text in every SARIF log now leads with `builder.add_edge(<node>, END)` — the
  repair adopters needed when a builder ends its chain at a node with no outgoing edge — and says
  that a finish edge only the compiled graph's drawing shows is not declared by the definition P-01
  reads; giving the node another outgoing edge or listing it in `finish` are still named. Only the
  prose moved: no rule id, level, rank, result or fingerprint did, and the P-01 page shows the text.

- **`report_format` is `1.4`** (card VAL-17; DEC-37; REPORT-FORMAT-SPEC §1.6). The
  `payload_readers` member joins two envelope shapes (§1.6's new-optional-member row) and opens
  the `0.2.0` release's one MINOR (DEC-35 §3.3) — the row the release's later landings append to.
  A document whose only P-04 finding was a payload read through a `send` edge now passes P-04,
  and on such a document `coverage` no longer lists a send-only target's reads; every document
  without a `send` edge reports byte for byte as before, and no condition ID, severity, claim
  class or exit-code rule moved. A strict `1.3` consumer refuses a `1.4` report that carries the
  new member, and `gebra display --report` refuses a `1.3` report file, naming the version it
  reads — re-run `gebra verify` to get a `1.4` one. The JSON report goldens are re-stamped `1.4`.

- **Mutation operators refuse an anchor a `send` edge enters where DEC-37 changes their
  prediction** (card VAL-17). In `gebra.testing.mutations`, the four P-04 operators that inject a
  state read (`unwritten_read`, `self_write`, `boundary_read`, `universal_write`) predict how P-04
  decides it, and a `send` target's reads are now decided over its state arm alone or not at all;
  the self-loop operators of P-02 and P-06 (`removed_variant`, `removed_blanket`,
  `unqualified_variant`, `counter_guard_with_exit`, `counter_guard_without_exit`,
  `unprotected_cycle`) promise that P-04's verdict does not move across the pair, and a loop into a
  `send` target is a new state-arm edge that can move it. Each now raises `ValueError` on such an
  anchor, as the operators already do on a precondition their prediction rests on; the strategies
  draw these anchors from the other nodes, and the new `send_targets()` names the excluded ones.

- **The property registry carries the Phase-1 catalog charter's scope vocabulary, and a
  not-implemented marker says why in the charter's words** (cards VAL-16 and VAL-29; DEC-35,
  DEC-42). A registry row now carries one of three scopes: `phase-0-wedge` (the five validators that
  ship today), `catalog` (a property whose catalog section is ratified and whose validator ships —
  no property carries it yet) and `deferred-to-phase-1` (a property for which no validator ships,
  whether or not its catalog section is ratified; the token keeps its name on the wire and is read
  as "no validator in this release"). `gebra.verify.register_validator` accepts a validator for a
  row in either of the first two and refuses one for a `deferred-to-phase-1` row — and, whatever the
  scope, for a property that reads two snapshots through the one-snapshot path.
  `gebra.verify.verify()` treats a row in either shipped scope with no registered validator as a
  `dispatch` tool error (exit 2), exactly as it treated a missing wedge validator. The marker for a
  property with no validator now reads "P-03 signature-soundness has no validator in this release.
  Its catalog section is PROPERTY-CATALOG-SPEC §P-03. No verdict was reached — this is not a pass."
  In `0.1.1` it said the property was "outside the Phase-0 wedge (SOW §8)" and named its contract as
  "PROPERTY-CATALOG-SPEC §P-03 (stub; Verification-Properties §2 authoritative)" — the contract
  pointer no longer calls the section a stub or names another document as authoritative, and the
  sentence "No verdict was reached — this is not a pass." is kept verbatim. The same reason and
  sentence now appear on the human report's status line, in the pytest plugin's `--gebra-select`
  refusal (which follows each slug it refuses with that slug's own reason), in the golden harness's
  deferral reason, and on the P-12 marker lines of `gebra diff` and `gebra snapshot` — the snapshot
  line used to say "no safe/breaking classification exists in Phase 0". The status token
  `deferred-to-phase-1` is unchanged on the wire, this change moves no `report_format`, and no
  verdict, exit code, witness, condition ID or snapshot moves: only the marker's display-only
  `detail` prose differs in JSON output. Every reader that asks whether a property is live — the
  harness's deferral, the plugin's refusal, `tools/corpus_green.py`'s four clauses — now asks the
  registry row's scope rather than whether the property is one of the wedge five, so a property that
  lands is read as live everywhere at once. New: `gebra.verify.registry_counts()` and
  `RegistryCounts` (every property count, read off the table and the registrations when called),
  `deferred_slugs()`, `shipped_slugs()`, `SHIPPED_SCOPES`, the copy constants `DEFERRED_READING` and
  `NO_VERDICT`, and `MARKER_REASONS` (the reason each marker status states, one entry per status);
  the count pins in the test suite read them instead of literals.

- **Development re-opened at `0.1.2.dev0`** (card REL-12). `0.1.1` is published and its tag is
  used, so `main` could not keep declaring it: while it did, every build made from a checkout
  named a release it was not, and a second `v0.1.1` tag on a later commit would have passed the
  release gate and fired the publish leg at a version the index already holds. `pyproject.toml`,
  `gebra.__version__` and `uv.lock` now declare `0.1.2.dev0` together — PEP 440's dev segment off
  the next patch, the form PD-036 ruled — so `tools/release_gate.py --tag v0.1.1` refuses with a
  version mismatch, and the release commit that cuts the next version is what drops the segment.
  The segment names the next patch by rule rather than by promise: what that release is numbered
  is decided at its own cut, as `0.0.2.dev0` was followed by `0.1.0`. Nothing about the published
  `0.1.1` moves: `pip install gebra` installs it exactly as before, the PyPI badge goes on reading
  the index, and this entry records no code change beyond the version literal itself. What changed
  for a reader is that the documentation names two numbers again, where at the release commit the
  two agreed — the README status paragraph says which number the index serves and which this
  checkout declares, its quickstart preamble says why the transcript shows the declared one, and
  the install guide says which of the two a checkout gives you and why a `.devN` sorts where it
  does. The pages CI executes verbatim carry the declared version, as they always have: the
  install guide, the pytest-plugin guide and the CLI reference print it in a transcript, and the
  IR concept page's example names it.

- **The test suite's corpus pins read the provenance manifest instead of literals** (card
  TE-17). The fixture count, the IR-block count and the golden-harness obligation count were
  written as literals, or stated in docstrings, across eighteen test modules, so every sanctioned re-vendor that added or
  removed a fixture had to edit each of them. They now come from `tests/_corpus.py`, which
  reads the fixture entries of `tools/provenance-manifest.json` — the record the provenance
  guard already holds byte-exact — and compares them with the files on disk as a set: a
  fixture with no manifest entry, or an entry with no file, fails by name, exactly as a
  wrong literal did. The IR-block and pair counts are read from the fixtures' own YAML, and
  the obligation count from their `expected:` blocks by the harness's planning rule restated
  over the raw documents, so the harness's run is compared with a count it did not compute.
  `tests/test_provenance_check.py` reads the IR-SPEC row it seeds from the companion
  `docs/PROVENANCE.md` rather than restating its vault commit. A token scan keeps the old
  literals out of test code, and two mutation tests on a copied corpus show that an unlisted
  extra fixture and a removed listed fixture each still fail. No fixture, manifest entry or
  vendored byte moved, and nothing in the installed package changed.

### Fixed

- **A dict-valued `destinations=` is read the way LangGraph documents it: keys are targets,
  values are labels** (card EX-27). `add_node(..., destinations={"tool": "go to the tool"})`
  declares the edge to `tool`, labelled `"go to the tool"` — that is how the substrate documents
  the argument, validates it and draws it. The builder path read the dict the other way round
  and emitted `path_map: {"tool": "go to the tool"}`, a target that names no node: `gebra
  verify` failed P-01 on a well-formed graph (`path-map-target-undefined`), and extracting the
  compiled graph warned `builder-compiled-divergence`, because its drawing reads the dict
  correctly. It now emits `path_map: {"go to the tool": "tool"}`; P-01 passes and the
  cross-check agrees. **This moves `graph_version` for a graph whose `destinations=` dict
  carries labels that are not its own targets**: the next snapshot of such a workflow differs
  from the last in that edge, which `gebra diff` reports as an edit — a removed and an added
  conditional edge, an `S` change; on a node whose function is hinted to return `Send`, the
  corrected targets are the `send` edges' `to`, so those edges are what the diff shows removed
  and added. `ir_version` does not move, and no conformance golden carried the construct. Two
  targets declared under one label, which used to extract, now refuse with `label-collision`,
  because a `path_map` keeps one target per label — no edit a diff can show. A `destinations=`
  set holding a member that is not a string, whose member used to be refused as a label, is now
  refused whole as a target set (`unrepresentable-node-id`), so the string-hash seed cannot pick
  the reason. A `destinations=` dict whose label value is an admitted enum member, which used to
  escape `extract()` as a raw `TypeError`, extracts with the member's stored value as the label.
  A node routing declaration — `destinations=` or a `Command[Literal[...]]` return hint — no
  longer records a `router_codomains` entry: §6's codomain-capture rule runs on an
  `add_conditional_edges` router and nowhere else, because a node declaration's hint names goto
  targets, a role `path_map` keys do not share — and read in the corrected orientation, the
  `path_map` keys of a `destinations=` dict are its values, the labels, so comparing them with
  that hint would record a disagreement on every such node whose labels are not its targets.
  The routing mappings
  are read through `dict.items` and the built-in sequence types' own iterators, so a `dict`,
  `tuple`, `list`, `set` or `frozenset` subclass's own methods never run; a tuple-, list- or
  set-valued `destinations=` reads as before (a set's names in sorted order). A container that
  is none of those is warned `unsupported-construct` (`routing-declaration-unreadable`) and
  declares nothing, instead of being iterated through its own methods — which moves
  `graph_version` in one case that compiles: a router whose `path_map` is a `dict` subclass with
  its own `copy()` returning a mapping that is not a `dict` was read through that mapping's
  `items()` and is now warned and left without an edge.

- **The compiled path no longer takes a drawing that would hash routing labels that are not strings,
  or run a writer or write entry whose class LangGraph did not define** (card EX-28; DEC-38 §3.10).
  A dict-valued `destinations=` keeps its label values as written — `add_node(...,
  destinations={"tool": AgentDecision.TOOL})` compiles, because LangGraph checks only the keys — and
  LangGraph's own `get_graph()` drawing hashes and compares every label a writer declares for it; an
  `Enum` member's hash reads its `_name_` through the member's own attribute access. A compiled
  graph with no builder, whose drawing is its only surface, used to be drawn anyway, with each such
  row labelled by its target (`"review"` for a row declared `"finished"`); it is now refused at the
  boundary with `no-extractable-surface` before the drawing runs. On a compiled graph with a
  builder, the builder reading admits such a label only as an enum member of the admitted form and
  refuses every other: that graph extracts since the admission above (card EX-27), where `gebra
  0.1.1` stopped at a raw `TypeError`, and it ships with that drawing declined —
  `extracted_from.compiled.cross_check` records `performed: false` with the reason, and the IR is
  the builder reading's. Both hold at every subgraph level the cross-check draws. A label that is a
  `str` instance, a string-mixin member included, is drawn as before. The drawing also assembles the
  entries a writer registers for it (`ChannelWrite.register_writer`) through their write mappers,
  and the gate used to read a `ChannelWrite`'s own entries only, so on a hand-built `Pregel` a user
  mapper declared there ran while the drawing was taken; the gate now reads both kinds of entry, and
  every writer, each by its class before anything else. Newly refused at the boundary, or declined
  on the cross-check where a builder exists: a graph whose drawing carries a non-string label, a
  user mapper in a registered entry, a writer or write entry whose class LangGraph did not define (a
  foreign object; a subclass of LangGraph's own — the drawing would call a `ChannelWrite` subclass's
  own `invoke`; or another package's class, such as a langchain-core `RunnableLambda` registered as
  a writer on a hand-built `Pregel`), or static writes declared in any container but an exact `list`
  or `tuple` of exact tuples (LangGraph builds an exact `list`). Reading a drawing, gebra now tests
  each id and label by its type and copies a `str` subclass to a built-in `str` before using it,
  where `isinstance` read a non-string label's `__class__` through its own attribute access; a drawn
  row whose label is not a string — only a drawing LangGraph did not make can carry one now — is
  read as unlabelled and warned `unsupported-construct` (`drawn-label-unrepresentable`) instead of
  being relabelled silently. `ir_version` does not move, and every conformance, round-trip and drift
  golden is byte-identical. No document that still extracts changes inside hash scope, except where
  a drawn id or label is a `str` subclass whose own methods — its truth test, hashing or comparison
  — disagree with `str`'s: the old reading ran that code, the new one reads its characters.

- **A `gebra.toml` holding an integer too long to convert no longer stops extraction** (card
  EX-19). An integer literal in `gebra.toml` longer than Python's default integer-string
  conversion limit (4300 digits) made the TOML parser raise a `ValueError` that escaped
  `gebra.extract()`. Such a file is now reported as any file that cannot be parsed is: an
  `annotation-invalid` warning (`file-unparsable`) naming the file, and extraction proceeds
  without the sidecar.

## [0.1.1] - 2026-09-21

A patch release: four things a visitor or an adopter can see, and nothing at all in what the
library does. The README's "Where gebra fits" section now describes record-and-replay tooling
as a **category** — LangGraph's own checkpoint time travel, cassette-style replay in tests, and
runtime systems of record such as auditable — where it used to single out one research project
by author and year; the boundary the section draws is the one it always drew, that each of
those tools needs a run to have happened while gebra versions and verifies the definition
before any run exists. Every workflow in `.github/workflows/` now declares its own token grant
at the file level, `contents: read`, with each write named on the single job that needs it, and
a test enumerates the workflow tree against that table so a new workflow fails until it is
registered. Every commit that lands on the public repository now arrives as a pull request
carrying the maintainer's review note, whose checks re-run the CI matrix on the identical tree,
and it is merged by fast-forwarding that reviewed commit — so what sits on `main` is
byte-identical to what the checks ran on. And `SECURITY.md` names GitHub's private
vulnerability reporting — the "Report a vulnerability" button under the repository's Security
tab, enabled on 2026-09-20 — as the first route for a report, with the email address as the
second for a reporter who would rather not use GitHub.

Nothing in the library moved, which is why the number is a PATCH under semantic versioning's
`0.y` rule rather than the MINOR `0.1.0` was: the public surface did not grow. No source file
changed beyond the version literal itself — no public API, no IR field, no `ir_version`, no
condition ID, no `report_format`, no CLI verb, option or exit code, no dependency and no golden
byte. Upgrading from `0.1.0` changes what the project's pages, policy and workflows say and
nothing about what `gebra verify` reads or reports.

**The release cut itself** (card REL-11). The declared version is `0.1.1` in `pyproject.toml`,
`gebra.__version__` and `uv.lock` together, so the release workflow's install smoke and the
lockfile check agree with the tag; this dated section is what the release gate ships as the
release notes; the README's status paragraph and quickstart transcript, the three documentation
pages whose transcripts print the version and the IR concept page whose example names it were
swept to `0.1.1` and re-executed; `SECURITY.md`'s supported line stays `0.1.x`, the line this
release is on; and `CONTRIBUTING.md`'s dev-cut examples name `0.1.2.dev1`, the next routine cut
off this declaration. This change creates no tag: the tag naming this version is pushed on the
public repository after this landing's own CI run is green, and the publish job runs only after
a person approves it.

Everything below is the record of how that release was built, card by card, kept verbatim from
the `[Unreleased]` section it accumulated in after `0.1.0` — the dev cut that re-opened
development at `0.1.1.dev0` included, since that is where this line began.

### Changed

- **The ruled "Where gebra fits" third sentence now describes record-and-replay tooling as a
  category** (card PUB-10). PD-061's ruling (c) sentence 3, which the README carries verbatim,
  was amended on 2026-09-20: it singled out one research project with an author line, and a
  positioning sentence that names one third party dates itself and invites a "who else?"
  reading. The paragraph now names the category and three examples of it — LangGraph's own
  checkpoint time travel, cassette-style replay in tests, and runtime systems of record such as
  auditable — each described only as its own documentation describes it, read the same day:
  LangGraph's time travel re-executes the nodes after the checkpoint it resumes, so the sentence
  says it resumes a saved state and re-runs the tail rather than that it replays a recording.
  The boundary the sentence draws is unchanged and is what the section was always for: each of
  those tools needs a run to have happened, where gebra versions and verifies the definition
  before any run exists, and the two are complementary. The link on the word auditable stays;
  its author, affiliation and year are gone, and the overlap detail the sentence used to carry
  now lives where the comparison itself lives. `tests/docs/test_readme.py` re-pins the section
  to that boundary — the phrase list asks for "needs a run to have happened" and "before any run
  exists" in place of the two phrases naming one tool's pillar and one gebra property, and the
  check that holds the section to PD-061's own three paragraphs is green against the amended
  ruling. The section's date line reads 2026-09-20, the day those descriptions were read. No
  code, IR field, condition ID or version literal moves.

- **Development re-opened at `0.1.1.dev0`** (card REL-08). `0.1.0` is published and its tag is
  used, so `main` could not keep declaring it: while it did, every build made from a checkout
  named a release it was not, and a second `v0.1.0` tag on a later commit would have passed the
  release gate and fired the publish leg at a version the index already holds. `pyproject.toml`,
  `gebra.__version__` and `uv.lock` now declare `0.1.1.dev0` together — PEP 440's dev segment off
  the next patch, the form PD-036 ruled — so `tools/release_gate.py --tag v0.1.0` refuses with a
  version mismatch, and the release commit that cuts the next version is what drops the segment.
  The segment names the next patch by rule rather than by promise: what that release is numbered
  is decided at its own cut, as `0.0.2.dev0` was followed by `0.1.0`. Nothing about the published
  `0.1.0` moves: `pip install gebra` installs it exactly as before, the PyPI badge goes on reading
  the index, and this entry records no code change beyond the version literal itself. What changed
  for a reader is that the documentation names two numbers again, where at the release commit the
  two agreed — the README status paragraph says which number the index serves and which this
  checkout declares, its quickstart preamble says why the transcript shows the declared one, and
  the install guide says which of the two a checkout gives you and why a `.devN` sorts where it
  does. The pages CI executes verbatim carry the declared version, as they always have: the
  install guide, the pytest-plugin guide and the CLI reference print it in a transcript, and the
  IR concept page's example names it.

### Security

- **Every workflow declares its token grant, and the file level is read-only** (card REL-10).
  `ci.yml`, `gebra-gate-example.yml` and `drift-issue-drill.yml` declared no top-level
  `permissions:` block, so every job in them ran with whatever the repository's default token
  grant happens to be — the shape OpenSSF Scorecard's Token-Permissions check reads as the
  weakest a workflow can have, and the one it raised for each of the three files. All three now
  declare `contents: read` above their jobs, which is what a checkout needs and what
  `release.yml` and `scorecard.yml` already carried. The two jobs that open issues keep their
  own `contents: read` + `issues: write` blocks — `ci.yml`'s `drift-issues`, which writes the
  version-gap records the compatibility watch depends on, and the drill's job — because a
  job-level block replaces the file-level one rather than being narrowed by it. For the same
  reason `docs-pages.yml`'s `pages: write` and `id-token: write` moved from the file level onto
  its `deploy` job, the only job that deploys: the two writes were reachable from anywhere in
  that file and now are not. The copyable workflow in the CI-gating guide prints the same two
  lines, since that is the file adopters start from. Closing the gap that let this land
  unnoticed, `tests/test_workflow_permissions.py` enumerates the workflow tree against a
  declared table with a reason per workflow: a new workflow fails until it is registered, every
  workflow's top-level grant must equal its entry, no entry may grant a write, and every
  job-level write in the tree must be named with the job that holds it. This entry records what
  the files declare; what a Scorecard run reports about them is read on the code-scanning page.

## [0.1.0] - 2026-09-17

The Phase 0.5 polish release: what a first-time visitor meets, made true and served. The
README opens with the project logo, a badge row that reads the index, a "Start here" entry
for each of three audiences and a "Where gebra fits" section naming the tools beside gebra;
the long description every built distribution carries is built from that page with every
relative link and the logo rewritten to absolute GitHub URLs, and that built text is what the
index renders as the project page. The documentation site — twenty-one pages, whose
examples CI executes verbatim — is served at <https://gebra-tech.github.io/gebra/>. The
`test-locked` job uploads its gated coverage report to Codecov and the README carries the
Codecov badge; an OpenSSF Scorecard workflow is wired to run over the public repository; and
`SECURITY.md` says where to report a vulnerability privately and which release line receives
fixes. `gebra display --format html` writes one HTML page that renders the diagram when a
browser opens it (the renderer is fetched from a CDN at view time; nothing on the page runs
when it is emitted). Three example scenarios join `examples/ci_gate/` under
`examples/scenarios/`, each a small LangGraph workflow with one seeded defect and the verdict
gebra reaches on it, walked through on a use-cases page and run in CI two ways. The number is
the first MINOR because the public surface grew — the HTML format, the metadata and
classifiers the index shows, the served site — under semantic versioning's `0.y` rule that
the public API is not yet declared stable.

What moved in the library since `0.0.1`, named in full so a reader knows what did *not*: the
five validators read an `ir_version` 1.1 document — one carrying a `dynamic` edge — and reach
a verdict where they refused it with exit `2` (VAL-14); P-01's node conditions quantify over
the top-level nodes, so an extracted LCEL fragment with a nested frame reaches a verdict
(VAL-15), and with these two cards `report_format` moved from `1.1` to `1.3` by two MINOR
steps, each adding optional members to envelope shapes — so `gebra display --report` in this
build reads `1.3` report files only, refusing one written by `0.0.1` by name (re-running
`gebra verify` produces a current one); a `dynamic` edge is snapshotted, diffed and freshness-checked
(SD-13) and drawn (CLI-11), where each of those surfaces exited `2`; and the IR loader refuses
a document that declares one node `id` twice (IR-07) or is stamped below the `ir_version` its
edges require (IR-08). No other validator semantics moved: no condition ID was added or
removed, and the verdicts on the fixture corpus and the committed goldens for `ir_version`
1.0 documents are unchanged — each of those cards' entries below records the byte-for-byte
check it made. The exit-code contract and the five CLI verbs are as at `0.0.1`; `display`
gains the `--format html` value and nothing else on the command line moved. The `.gebra/`
store format did not move.

**The release cut itself** (card REL-07). The declared version is `0.1.0` in
`pyproject.toml`, `gebra.__version__` and `uv.lock` together, so the release workflow's
install smoke and the lockfile check agree with the tag; this dated section is what the
release gate ships as the release notes; the README's status paragraph and quickstart
transcript, the three documentation pages whose transcripts print the version and the IR
concept page whose example names it were swept to `0.1.0` and re-executed; and
`SECURITY.md`'s supported line is `0.1.x`. This change creates
no tag: the tag naming this version is pushed on the public repository after this landing's
own CI run is green, and the publish job runs only after a person approves it.

Everything below is the record of how that release was built, card by card, kept verbatim
from the `[Unreleased]` section it accumulated in after `0.0.1` — the dev cut that re-opened
development at `0.0.2.dev0` included, since that is where this line began.

### Added

- **Three example scenarios and a use-cases page** (card REL-06; `examples/scenarios/`,
  `docs/guides/use-cases.md`; `pyproject.toml`'s source-distribution include list gains
  `/examples`, so the scenarios ship in the sdist beside the pages that reproduce them). One
  scenario existed — `examples/ci_gate/`, the CI-gating guide's suite, seeding a P-06 defect.
  Three join it, each a small LangGraph workflow with one seeded defect from the wedge and the
  verdict gebra reaches on it: a research loop with no declared bound (P-02
  `cycle-without-termination-witness`, FATAL, DEFENSIBLE), a support-triage path on which the
  escalation node reads a key nothing on that path wrote (P-04 `read-key-never-written-on-path`,
  FATAL, DEFENSIBLE-A), and a document pipeline whose LLM node claims seed-only determinism
  (P-08 `deterministic-llm-temperature-unpinned`, WARNING, HEURISTIC — exit `0` by default,
  exit `1` under `--gebra-strict=determinism-replay`, the record unchanged under the promotion).
  Each scenario is four files: `workflow.py`, whose every node body records into a ledger and
  raises, and which prints its own verdict when run as a script; `test_verdict.py`, which asserts
  the seeded finding through the plugin's `gebra_workflow` and `gebra_verification` fixtures and
  gates the fixed variant green with `@pytest.mark.gebra` (nothing is marked red on purpose, so
  the suite is green as a suite); a `README.md`; and an `__init__.py`. CI runs them two ways: the
  `pip-editable` job gains a step running `python -m pytest examples/scenarios -q`, and the new
  page reproduces every `workflow.py` verbatim as an executed example whose printed verdict is
  the page's output block, with a second executed block per scenario showing the fix.
  `tests/docs/test_use_cases.py` holds the fences byte-equal to the files, checks the seeded
  defects by running `verify()` over each builder, fires a node body on both paths to show that
  the ledgers catch it, and runs the honest-claims lint over the page and the scenario sources.
  `examples/conftest.py` now discovers every scenario ledger and asserts each empty before and
  after every example test, refusing a scenario that keeps none. The site's navigation gains the
  page under Guides; the README and the home page count twenty-one pages.
- **Coverage shown on Codecov, an OpenSSF Scorecard workflow, and a security policy** (card
  REL-04; `SECURITY.md`, `README.md`, `.github/`; `pyproject.toml`'s source-distribution include
  list gains `SECURITY.md`). The coverage gate has held `gebra.verify`, `gebra.testing` and the
  pytest plugin above 80% each since TE-12, and the figures could be read only in a CI run's log
  and its artifacts. On the public repository the `test-locked` job now
  uploads `coverage.xml` to Codecov once the gate has passed — a red suite or a red gate uploads
  nothing — and the README shows the Codecov badge beside the CI badge. The gate is the floor
  and Codecov is the display, never the other way round: `.github/codecov.yml` turns off the
  commit statuses, pull-request comments and line annotations Codecov posts by default, and
  `docs/governance/coverage-gate.md` says why the badge and the per-scope figures need not agree
  to the decimal. The upload is the one step in `ci.yml` that reads a stored secret, and a
  missing or refused token turns it red rather than letting the badge go stale quietly. A
  workflow of its own, `.github/workflows/scorecard.yml`, runs the OpenSSF Scorecard checks over
  the public repository weekly and on pushes to `main` and uploads the findings to the
  repository's code-scanning page; it gates nothing, and its action is pinned to a commit the
  way the release workflow pins its publish action. Its result is not published to the public
  Scorecard API, and the README carries no Scorecard badge. `SECURITY.md` says where to report a
  vulnerability privately (gebra.dev@gmail.com, never a public issue), which release line
  receives fixes, what counts as a vulnerability in a tool that reads workflow definitions and
  runs none of them, and what a reporter can expect after writing; the README's "Start here"
  and contact sections and the contributor guide link it, and it ships in the source
  distribution beside the README that links it.
- **The documentation site is served at <https://gebra-tech.github.io/gebra/>** (card REL-03;
  `pyproject.toml` gains a `Documentation` project URL, so this reaches the index page too).
  All twenty pages were written and CI built them with `mkdocs build --strict` on every push,
  and nothing published the result — PD-051 ruling 6 recorded GitHub Pages as the destination
  and wired no publish step, so reading a page meant cloning the repository. A workflow of its
  own, `.github/workflows/docs-pages.yml`, now runs that same build on `main` and deploys what
  it writes to GitHub Pages. It is the `docs` job's own build command and the toolchain pinned
  in `docs/requirements.txt` — read out of those files by `tests/test_docs_pages_wiring.py`
  rather than restated, so the two cannot drift — run again on the same commit rather than
  handed over as an artifact; what is uploaded is `mkdocs.yml`'s `site_dir`. The deployment reads no secret — the `github-pages` environment mints an identity
  token for it, the credential-free posture the release workflow takes to PyPI — and it runs
  only on the public repository. The README's status row, its `## Documentation` lead and the
  site's own home page say where the pages are served instead of saying they are read in the
  repository; the pages themselves are unchanged and still ship in the source distribution.
- **`gebra display --format html`: one HTML page that renders the diagram** (card REL-05;
  `gebra.display.render_html`, the new module `gebra.display.html`, `gebra display`). `gebra
  display` emitted Mermaid text only, which a reader cannot look at without a renderer. The new
  `--format` value writes one HTML5 document — on stdout by default, or at `--output`, where a
  page belongs — carrying the **exact** Mermaid text `render_mermaid()` produces for the same
  subject and `--report` overlay: embedded as a JSON string literal in a
  `<script type="application/json" id="diagram">` element (byte-exact recovery, tested over
  every corpus emission; every `<` is written as its JSON escape `\u003c`, so no subject label can close the
  element) and again, HTML-escaped, in a `<noscript>` fallback. Its `<title>` is the subject
  line, and its one `<script type="module">` imports mermaid.js `11.17.2` from jsdelivr and
  renders the text when a browser opens the page. The page is a wrapper and nothing more: it
  adds no drawing rule, no vertex and no paint (its stylesheet is a layout frame that names no
  colour), the package gains no runtime dependency (the browser fetches the renderer at view
  time, so viewing needs the CDN reachable), and nothing on the page runs when it is emitted.
  `mermaid` stays the default and is byte-unchanged; the `--format` refusal now names both
  values; exit codes, input modes and the overlay's provenance checks are unchanged — a refused
  overlay under `html` writes no page. Landed on the post-final route: CLI-SPEC §4.4, §7 and
  Appendix A and DIAGRAM-STYLE-GUIDE §1.2 and §9 carry the amendment and its landing notes, and
  two new goldens pin the page.
- **P-01's node conditions quantify over the top-level nodes, so an extracted LCEL fragment
  with a nested frame reaches a verdict** (card VAL-15; `gebra.verify`). A node whose id has a
  proper path prefix that is itself a node — an LCEL fragment's children, which mount by path
  containment and never by edge — is **contained**: a constituent of its containment root, not a
  vertex of the enclosing control flow (PROPERTY-CATALOG-SPEC §0.3's containment convention,
  ratified DEC-33, 2026-09-06). P-01's conditions (i), (ii) and (iii) now quantify over the
  top-level nodes only; condition (iv), the graph and every other property read the document
  exactly as before, so a contained node's own edge still resolves and a dangling reference
  sourced at one is still `edge-target-undefined`. The two LCEL conformance documents that
  failed P-01 as written — 27 and 3 FATALs, every one on a contained child no author could have
  wired — reach `pass`, and `gebra verify` exits `0` on them with an empty `best_effort`, which
  makes P-02/P-04/P-06's verdicts on a nested fragment contract-bearing for the first time. The
  cost is surfaced, never silent, on the DEC-28 pattern: P-01's pass witness gains the optional
  `contained_nodes` (the contained ids, present only when non-empty, never part of the verdict),
  and P-04's report gains `contained_readers` — the contained nodes outside the static
  `START`-closure that declare a read, whose reads no analysis in the run covers — on the pass
  witness or on the primary finding. A contained node on a declared `START`-path keeps its P-04
  obligation exactly as before. No condition ID is added, and every corpus verdict is byte-unchanged:
  no corpus fixture nests an id (machine-checked on every load), so neither new member reaches the
  wire on any of them. The human rendering carries both as labelled evidence lines; the SARIF
  projection carries the P-04 one as the `gebra/containedReaders` property. The shared graph model
  exposes the split once for every validator (`GraphModel.contained_nodes`, `top_level_nodes`,
  `containment_root`).
- **`verify()` reads an `ir_version` 1.1 document — one carrying a `dynamic` edge — and reaches
  a verdict** (card VAL-14; `gebra.verify`). The `dynamic` edge kind (ratified DEC-28,
  2026-08-09) represents a router whose target set is not statically known — a bare-`Send`
  map-reduce, a hintless router — and `gebra.extract()` has emitted it since EX-03, while every
  validator refused the document as an `ir-validation` tool error (exit `2`, "no verdict was
  reached"). The wedge five now read it under the one convention PROPERTY-CATALOG-SPEC §0.3
  states for every graph builder, implemented once in the shared graph model: a `dynamic` edge
  contributes **no** edge to the graph — its targets are runtime facts — while its source still
  counts as wired (P-01 condition (iii)) and is never a dead end (condition (ii)); P-02 and P-06
  see no cycle and no retry re-entry through it; P-04 sees no path. The one genuinely new rule is
  P-01 condition (i)'s: when such a router is reachable from `START` it may target any node at
  runtime, so `node-unreachable-from-start` is reported for **no** node of that document — the
  false FATAL DEC-28 clause 1 forbids in terms. What that costs is surfaced, never hidden, by two
  optional diagnostics, each emitted only when non-empty and never part of a verdict: P-01's pass
  witness gains `dynamic_dependent` (the nodes no declared edge reaches from `START`, unflagged
  only because the router exists — a genuinely disconnected island lands here), and P-04's
  report gains `outside_static_coverage` (the nodes with declared reads that no declared path
  reaches, whose reads no analysis in the run therefore covers), on the pass witness or, when the
  reachable part of the graph fails, on the primary finding. No condition ID is added. The human
  rendering carries both as labelled evidence lines; the SARIF projection carries the P-04 one as
  the `gebra/outsideStaticCoverage` property. `gebra verify` and `@pytest.mark.gebra` follow,
  since both are `verify()`. Nothing changes for a 1.0 document: no corpus fixture carries the
  kind (machine-checked), the shared model records no dynamic source on any of them, and neither
  new member reaches the wire, so every existing verdict serializes byte for byte as before.

### Changed

- **The project page on the index carries a README whose links resolve** (card REL-02;
  `pyproject.toml`, and with it the long description every built distribution carries). PyPI
  renders the README and rewrites nothing in it (pypa/readme_renderer#163, open), so all
  forty-four of the page's relative links, its three `#anchor` links into its own sections and
  the logo were dead on the project page while resolving perfectly on GitHub. The long
  description is now **built** from `README.md` at package-build time by
  `hatch-fancy-pypi-readme` — pinned `==24.1.0` by the same rule that pins the backend: an
  isolated build resolves it fresh and it decides what the published page says, so a floating
  resolution could move that page under a release with no commit saying so. Three substitutions
  run in order: images to `raw.githubusercontent.com`, then every remaining relative target to
  `github.com/Gebra-Tech/gebra/blob/main/…`, then each bare `#anchor` to the repository page
  plus that anchor. The README in the repository is untouched — write relative links as before.
  The rewrite reads a link with exactly the grammar the page's own link test reads one with, so
  neither can see a link the other misses; `tests/test_packaging.py` applies the substitutions
  it reads out of `pyproject.toml` and holds the two lists equal, every rewritten path to a path
  in the tree, and the logo to the raw host. The source distribution gains `README.md` — the
  fragment a wheel built from the sdist needs — and `CLA.md`, the agreement both the README and
  `CONTRIBUTING.md` link, beside the `CONTRIBUTING.md`, `CHANGELOG.md`, `LICENSE` and `NOTICE`
  it already carried. The distribution metadata gains an `Issues` URL, the `Framework :: Pytest`
  classifier for the plugin it ships, three `Topic :: Software Development ::` classifiers, the
  `pytest` and `ci` keywords, and moves `Development Status` from `2 - Pre-Alpha` to
  `3 - Alpha`: the public API surfaces are frozen documents, the tested matrix is twelve
  blocking CI cells, and the package is published. A `Documentation` URL waited for a site that
  serves, and joined them one card later (REL-03, above). No version literal, no dependency, and
  nothing under `src/` moved.
- **The README opens for a first-time visitor: the logo, a live badge row, "Start here" and
  "Where gebra fits"** (card REL-01; `README.md` is also the long description the package
  carries). The page now leads with the project logo (`docs/assets/gebra-logo.png`, a
  Markdown image on the first line), then a badge row whose PyPI, Python and Downloads badges
  read the index (`shields.io/pypi/…`) in place of the static release and Python badges the
  pre-release posture required — GOV-14's "no badge reads a live index" was ruled while nothing
  was published, and the reason expired with `0.0.1` — then a **Start here** section with one
  entry per audience (use it; adopt it in CI; contribute) linking the quickstart, the
  documentation, the pytest-plugin guide, the `examples/ci_gate/` suite, the GitHub Action
  reference, `CONTRIBUTING.md`, `CLA.md` and the contributor guide, and a **Where gebra fits**
  section carrying the ratified relation to agent harnesses, LangSmith / LangGraph Studio and
  auditable in three sentences: what each one answers, "complementary — neither replaces the
  other", and the one overlap (auditable's PRE lints and P-01 graph-well-formed) named rather
  than hidden. No factual claim moved: the status table, the install routes, the quickstart
  transcript, the open-core statement and the version literals are unchanged; the status
  paragraph says the PyPI badge reads the index instead of repeating a number; and the
  boundary paragraph names P-01 and P-02 by number and slug on first use.
  `tests/docs/test_readme.py` holds the new page: the logo to the file it names, every live
  badge to this project and to the one PyPI page, the Python range to `pyproject.toml`'s floor
  and classifiers in the install prose (the check the static badge used to carry), the
  tagline to `pyproject.toml`'s description and the `gebra --help` docstring, every `#anchor`
  to a heading, and — where the development-process repository is checked out beside this
  one — the relation to the ruling's own text and the logo to the staged artwork byte for byte.
- **`gebra display` draws an `ir_version` 1.1 document: the headless router edge is carried on
  its source, and the last `dynamic`-edge decline is lifted** (card CLI-11; `gebra.display`,
  `gebra display`, `docs/specs/DIAGRAM-STYLE-GUIDE.md`). A `dynamic` edge (DEC-28) declares a
  router whose target set is not statically known, so it contributes no member to the drawn
  graph and there is no arrow to draw — and a Mermaid arrow needs a head, which is why SD-13
  lifted every other decline but this one (PD-059 D8: a diff descriptor can say "no target" in
  so many words; a drawing cannot). PD-060 rules the drawn form, amending the style guide's §3:
  the edge is **carried on its source**, the same representation the topology diff uses, in the
  guide's own vocabulary — the source vertex's label takes a `[Dn]` marker in the same bracket
  block the `[Fn]` finding markers ride, and a rendered `gebra dynamic dispatch` block carries
  one line per source (`D1 dynamic dispatch - plan: 1 dynamic router, targets not
  statically known, so no arrow is drawn`). No vertex is invented (DEC-26 §3's phantom rule) and no target set is
  implied, because nothing on the page points anywhere. One note per source, counted, numbered
  in authored order; a source the drawing never materializes — a reserved-segment reference,
  which (m5) keeps off the picture — is still noted, suffixed ` - no vertex carries
  this marker`, so nothing is dropped. The declared `condition` is elided exactly as a
  `conditional` edge's is. `gebra display` therefore exits `0` on such a document, plain and
  with a `--report` overlay, where it exited `2`; `gebra.ir.refuse_dynamic_edges` has no caller
  left in the library, and it and `DynamicEdgeUnsupportedError` **stay** exported for consumers
  written against the three ir 1.0 edge kinds (an export removal on that frozen surface is
  IR-MODELS-FREEZE §4's matter, so their docstrings and message move and nothing else does).
  **Nothing about an ir 1.0 diagram changes**: no palette value, no escape rule, no id mapping,
  no overlay paint — a `dynamic` edge takes no link index, so the `linkStyle` paints a report
  names land exactly where they landed, and every existing display golden and the corpus sweep
  (71 fixtures, 78 IRs; none carries the kind) are byte-identical.
- **A `dynamic` edge is diffed, snapshotted and freshness-checked like any other edge; the four
  declines VAL-14 left in place are lifted** (card SD-13; `gebra.diff`, `gebra.snapshot`,
  `gebra.audit.freshness`, the `@pytest.mark.gebra_freshness` gate, `gebra snapshot`, `gebra
  diff`). The ir 1.1 edge kind (DEC-28) declares a router whose target set is not statically
  known, and the topology diff's edge universe is the `graph_version` hash scope's topology
  slice — so it could neither drop the edge (two documents with different digests would diff as
  unchanged) nor invent a head for it (a vertex the document does not declare, the phantom
  class DEC-26 closed). PD-059 rules the representation: `gebra.diff.graph.topology_graph`
  carries a `dynamic` edge on its **source vertex** (the `DYNAMIC_ATTRIBUTE` attribute, a tuple
  of the edges' `condition` members in authored order) and inserts no `nx` edge —
  PROPERTY-CATALOG-SPEC §0.3's convention, adopted for the diff's builder by PD-059 — and the
  diff reports it as an `EdgeRef` of kind `"dynamic"` with `target=None`. Two documents differing only in such
  an edge now diff as what moved and never as unchanged: its presence is an added or removed
  edge with the source rewired, a moved source is a removal and an addition, a moved
  `condition` is an `EdgeChanged` whose targets are both `None`; the bump class is `S` in every
  case, and the version engine's own canonical-slice comparison agrees (held by the constructed
  table and by a hypothesis property over generated documents). With the representation ruled,
  `record`/`snapshot`/`record_document` record a `dynamic`-bearing document, a store whose
  current snapshot is one **extends and compares** — SD-12's interim ruling that such a store
  errors with guidance is superseded; nothing is migrated because nothing needs to be, the
  stored bytes never move — `freshness` answers the three content states over one (`restamped`
  cannot arise for a `dynamic`-bearing document, whose only admissible stamp is `"1.1"`), and the pytest gate
  reports a stale 1.1 store as stale. `gebra snapshot` exits `0` with a recording and `gebra
  diff` exits `0` with a comparison where both exited `2`; a `dynamic` edge renders as `edge
  plan -> (targets not statically known) [dynamic] guard route_legs`, and a persisting router
  whose guard moved as `edge plan [dynamic]: guard route_legs -> route_v2` — the guard alone,
  since the kind has no target to report as unchanged. **API:** `EdgeKind` gains `"dynamic"`,
  `EdgeRef.target` and `EdgeChanged.target_before`/`target_after` are `str | None` (the engine
  emits `None` on, and only on, a `dynamic` edge), `gebra.diff` exports `DYNAMIC_ATTRIBUTE`,
  `DiffAnchor` gains `ir_version` (each side's stamp, set by `resolve_subject`) and
  `WorkflowDiff` gains `stamp_only`. The engine floor DEC-34 §3 named — reachable only for a
  model built past validation — is kept and re-keyed on the stamp: `resolve_subject` refuses a
  document whose `ir_version` is below the minor its edges require (and names a stamp this build
  does not read as such), as a `ValueError` the CLI and the gate already report as a refusal.
  **The stamp-only pair gets one answer on every surface** (PD-059 D7b as ratified): a working
  definition that differs from the current snapshot in its `ir_version` stamp alone — an
  over-stamped twin, admitted by DEC-34 — moves the digest and no V.S.F.E counter (IR-SPEC §8:
  a format migration is not a workflow migration). The recorder's `no-version-movement` now
  says so and names the stamp instead of calling it a diff-engine defect; `gebra diff` renders
  one line naming both stamps and exits `0` with or without `--exit-code` (before this it crashed
  on the pair with an unhandled assertion); and the freshness check answers a new fourth state,
  `Freshness.RESTAMPED` — never `stale` — whose summary names both stamps, says only the stamp
  moved, and prescribes the remedy the recorder honours (re-stamp the working definition to the
  stored stamp, or record it after a real change — leading with whichever the direction admits,
  `FreshnessOutcome.working_stamp_is_higher`, since an extraction never over-stamps). The
  `@pytest.mark.gebra_freshness` item **passes** on a restamped store, because the definition
  did not change, and surfaces that summary as a `GebraFreshnessWarning` attributed to the
  marked function (promotable with `-W error::gebra.pytest_plugin.GebraFreshnessWarning`) — so
  the gate never fails without a remedy, and it and `gebra diff --exit-code` give the pair one
  answer (`FreshnessOutcome.stamps` carries the pair; `WorkflowDiff`'s docstrings name the
  exception to `has_changes == not identical`). The one shape that is neither identical, changed
  nor stamp-only — digests differ, no delta, equal stamps, a coverage defect the engine's slices
  make unreachable today — is guarded rather than assumed away: `gebra diff` reports it on
  stderr as the build defect it would be and exits `2` with or without `--exit-code`, never as a
  clean run (CLI-SPEC §3.2, §3.4). **What this card left declining:** `gebra display`
  and `gebra.display.render_mermaid`, on DIAGRAM-STYLE-GUIDE §3.4 — a diff descriptor can say
  "no target" in so many words, a drawn arrow cannot — so the drawing question was deliberately
  kept apart from the diff's (PD-059 D8) and owned by a CLI-track card, which lifted it in this
  same release (CLI-11, above). No 1.0
  snapshot, diff or freshness answer changes: a 1.0 document builds the graph it always built
  (the attribute is present only on a vertex that sources a `dynamic` edge), and the snapshot,
  diff, audit, lineage and DoD suites pass with their existing expectations unchanged.
- **`report_format` is `1.3`** (card VAL-15; `gebra.verify.REPORT_FORMAT`,
  `docs/specs/REPORT-FORMAT-SPEC.md` §1.6). The three optional members above join envelope
  shapes that did not carry them at `1.2` — `WellFormednessWitness.contained_nodes`,
  `DataflowWitness.contained_readers`, `P04Failure.contained_readers` — the new-optional-member
  MINOR row of §1.6's bump table, travelled by the same post-final route as `1.2` (a card of its
  own, an amendment-log row, this entry). Two consumer-side consequences, as at `1.2`: a strict
  `1.2` consumer (`extra="forbid"`) refuses a `1.3` report that carries one of the new members,
  which is the intended failure §1.6 asks consumers to read `report_format` for; and `gebra
  display --report` in this build refuses a `1.2` report file written by the previous build,
  naming the version it reads — re-running `gebra verify` produces a `1.3` report, and a store's
  `.gebra/reports/` audit exports are re-exported the same way. Exit-code derivation, the finding
  set and strict-mode reach are untouched.
- **P-01's `reachable_from_start` is the static `START`-closure of the top-level nodes, and on a
  pass the witness's three node lists partition the document** (card VAL-15; PROPERTY-CATALOG-SPEC
  §1.4 Step 5 as ratified at DEC-33, resolving PD-056). Since `1.2` a pass on a document with a
  reachable `dynamic` router listed *every* node under `reachable_from_start` and then named some
  of them again under `dynamic_dependent`; the member now keeps its name's plain meaning, and
  `reachable_from_start` ⊎ `dynamic_dependent` ⊎ `contained_nodes` is exactly the node set.
  `dynamic_dependent` and P-04's `outside_static_coverage` narrow to the top-level nodes, so a
  contained node is listed by `contained_nodes`/`contained_readers` alone and never twice. These
  are value rules PROPERTY-CATALOG-SPEC owns, recorded in §1.6's `1.3` row as catalog-driven
  rather than as a bump of their own. The human `dynamic-dependent` line no longer says "of these"
  (false under the partition); it states that the list sits beside the reachable list and still
  claims neither reachability nor unreachability. The two `dynamic-dispatch*` report goldens and
  their human renderings moved accordingly, with this ruling as the justification; and the SARIF
  rules catalog's condition-(i) description reads "every top-level node of the workflow
  definition", PROPERTY-CATALOG-SPEC Appendix C.2's amended copy — display prose that no
  fingerprint reads, so no result identity moved.
- **`report_format` is `1.2`** (card VAL-14; `gebra.verify.REPORT_FORMAT`,
  `docs/specs/REPORT-FORMAT-SPEC.md` §1.6). The three optional members above join envelope
  shapes that did not carry them at `1.1`, and `subject.ir_version` admits `"1.1"`, the stamp a
  `dynamic`-bearing document carries — both MINOR rows of §1.6's bump table, travelled by the
  post-final route the D-12 promotion fixed (a card of its own, an amendment-log row, this
  entry). Phase-0 shipped at `1.1` and stays recorded as such. Two consumer-side consequences:
  a strict `1.1` consumer (`extra="forbid"`) refuses a `1.2` report that carries one of the new
  members, which is the intended failure §1.6 asks consumers to read `report_format` for; and
  `gebra display --report` in this build refuses a `1.1` report file written by `0.0.1`, naming
  the version it reads — re-running `gebra verify` produces a `1.2` report, and a store's
  `.gebra/reports/` audit exports are re-exported the same way. Exit-code derivation, the finding
  set and strict-mode reach are untouched.
- **The remaining `dynamic`-edge refusals name the reason that is still theirs** (card VAL-14;
  `gebra.ir.refuse_dynamic_edges`, `gebra.diff.graph.topology_graph`, `gebra.snapshot.record` /
  `snapshot` / `record_document`, `gebra.audit.freshness`, the `@pytest.mark.gebra_freshness`
  gate, `gebra display`). These still decline a document carrying a `dynamic` edge, exactly as
  before and on the same terms — SD-12's interim ruling that a store holding one is neither
  extended nor migrated stands — but their message no longer says the validator semantics are
  pending. It says what is true now: the validators read the document; what is unruled is how an
  edge with no target is represented in a topology diff or a diagram (dropping it would compare
  two documents with different digests as unchanged; inventing a head would name a vertex the
  document does not declare), and lifting the decline needs a decision record on that
  representation, filed as follow-on traceability work. `gebra snapshot` on such a document
  therefore now reports the recorder's own refusal (`nothing was recorded: …`) rather than a
  no-verdict eligibility run, still at exit `2` with nothing written.
- **A workflow document stamped below the `ir_version` its own constructs require no longer
  loads** (card IR-08; `gebra.ir.WorkflowIR`). IR-SPEC §2.5 note 7 makes the stamp a floor and
  words it at the loader — "`ir_version` MUST be ≥ the lowest minor its constructs require
  (today: `"1.1"` iff any `dynamic` edge); loaders MUST reject a document stamped below it, and
  never re-stamp it" (ratified DEC-34, resolving spec-defect record PD-055) — and the model now
  enforces it: `WorkflowIR` raises a `ValidationError` at `edges` naming the stamp, the lowest
  sufficient minor and the offending edge, through every ingestion path (`load_yaml`,
  `load_json`, `read_ir`, `model_validate`, `model_validate_json`, the constructor). Before
  this, a hand-authored `"1.0"` document carrying a `dynamic` edge loaded, canonicalized to a
  digest differing from its correctly stamped twin's, and was verified and reported at its own
  stamp. `gebra verify`, `snapshot`, `diff` and `display` on such a file now report
  `stage: ir-validation` at exit `2`, before any property runs — CLI-SPEC §2.6's existing
  `ir-validation` row ("did not validate against the IR model") already covers it, so no new
  exit row or diagnostic is added.
  **Over-stamping is unchanged and still admitted.** A `"1.1"` document carrying no `dynamic`
  edge loads, verifies, records and digests exactly as before: the minimal-stamping rule is a
  MUST on *emitters* (promoted from the indicative at DEC-34), not a condition on documents, and
  a document that stamps above its floor uses no construct its loader lacks. The loader also
  never re-stamps an under-stamped document into a conforming one — `ir_version` is inside the
  hashed payload, so raising it would move the `graph_version` of the document its author wrote.
  **Nothing that conformed before changed.** No emitted digest moves and `ir_version` stays
  `1.0` (`IrVersion` stays `Literal["1.0", "1.1"]`): every vendored corpus payload and every
  committed golden still loads, with every canonical byte length and digest identical to what
  this build produced before *either* of the two identity constraints (pinned in
  `tests/ir/test_ir_version_stamp_floor.py` against IR-07's own pre-constraint capture).
  `gebra.extract()` is unaffected — every emitter already stamps through
  `gebra.ir.lowest_ir_version`, so no extraction path could produce the refused form.
  The rule is stated generally rather than as a `dynamic` special case: the construct → minor
  map lives only in `lowest_ir_version`, so a future minor carried by an edge kind inherits the
  floor without a second ruling.
- **A workflow document that declares one node `id` twice no longer loads** (card IR-07;
  `gebra.ir.WorkflowIR`). IR-SPEC §2.1 makes node-`id` uniqueness a MUST and words it at the
  loader — "a duplicate id has no meaning under §5.3's identity rules and loaders MUST reject
  it" (ratified DEC-22, resolving spec-defect record PD-032) — and the model now enforces it:
  `WorkflowIR` raises a `ValidationError` at `nodes` naming the repeated id and both positions
  that declare it, through every ingestion path (`load_yaml`, `load_json`, `read_ir`,
  `model_validate`, `model_validate_json`, the constructor). Before this, such a document
  loaded and canonicalized, and because §6.2 orders `nodes[]` by `id` its sort key tied — so
  authored array order, which §6.4 excludes from the hash, reached the digest and one node set
  had two `graph_version` values. That pair can no longer be built by loading, so §6.2's sort
  is total by construction.
  **Nothing that conformed before changed.** No emitted digest moves and `ir_version` stays
  `1.0`: every vendored corpus payload and every committed golden still loads, with every
  canonical byte length and digest identical to what this build produced before the constraint
  (pinned in `tests/ir/test_node_id_uniqueness.py`). Uniqueness is of the `id` alone and
  nothing else gained a rule: `entry`/`finish` members may still repeat (they are sets §6.3
  collapses) and duplicate edge objects are still content.
  **One extraction case moves with it.** Node ids are NFC-normalized before escaping (§5.1),
  so two builder node names differing only in Unicode composition — `"caf\u00e9"` and
  `"cafe\u0301"`, distinct dict keys that both display as *café* — normalize to one id
  (spelled as escapes here because the difference is invisible otherwise). `gebra.extract()`
  on such a builder used to return a document with a repeated id; it now raises the loader's
  `ValidationError` naming the collision. Loud beats silent, but a typed extraction error is
  what INTROSPECTION-SPEC §2's posture asks for there, and that is extractor-track work
  recorded on the card rather than done here.
  What moves for a CLI user is *when* the refusal happens: `gebra snapshot` on such a file now
  reports `stage: ir-validation` with the loader's message, before any property runs, where it
  previously reached the snapshot engine's own refusal. Both are exit `2` with nothing written.
  The engine-level refusals in `gebra.diff`, `gebra.snapshot` and `gebra.audit` are kept rather
  than removed: `model_copy(update=...)` builds a model past validation by design, so they stay
  the floor for a model that never went through a loader.
- **The provenance guard closes four evasions, and its manifest gains a `foreign_trees` /
  `foreign_files` declaration** (card GOV-10; `tools/provenance_guard.py`,
  `tools/provenance-manifest.json`, manifest `schema_version` 1 → 2). The guard is contributor
  tooling, not library API, so nothing you import from `gebra` changes. What changes for anyone
  running it: a symlink inside a guarded tree is now reported instead of skipped — a directory
  link used to hide everything beneath it from the *unlisted* check, and a listed file replaced
  by a link verified clean whenever the link's target carried the recorded bytes; the manifest
  now names the *other* repository's share of `docs/PROVENANCE.md` as well as its own, and a row
  claimed by neither declaration, claimed by both, or handed to the sibling while its file sits
  in this tree is a failure — so a manifest can no longer shrink its own scope and take rows out
  of the comparison with it; `--regenerate` names every entry it drops for a file no longer in
  the tree, because dropping one unguards its path; and a manifest missing a top-level key is
  reported as a sentence naming the key rather than as a `KeyError` traceback (the exit status
  was already 1). Existing manifests need the two new keys — regenerate, or add them by hand.
  `docs/governance/re-vendoring.md` now also sets out what a run in one repository decides on its
  own and what only a run with both repositories checked out side by side can check.
- **Development re-opened at `0.0.2.dev0`** (card GOV-15). `0.0.1` is published and its tag is
  used, so `main` could not keep declaring it: while it did, every build made from a checkout
  named a release it was not, and a second `v0.0.1` tag on a later commit would have passed the
  release gate and fired the publish leg at a version the index already holds. `pyproject.toml`,
  `gebra.__version__` and `uv.lock` now declare `0.0.2.dev0` together — PEP 440's dev segment off
  the next patch, the form PD-036 ruled — so `tools/release_gate.py --tag v0.0.1` refuses with a
  version mismatch, and the release commit that ships `0.0.2` is what drops the segment. Nothing
  about the published `0.0.1` moves: `pip install gebra` installs it exactly as before, and this
  entry records no code change beyond the version literal itself. What changed for a reader is
  that the documentation now names two numbers where it named one — the README badge carries the
  released version the install command below it delivers, the status paragraph names the declared
  dev version beside it, and the install guide says which of the two a checkout gives you and why
  a `.devN` sorts where it does. The transcripts CI executes verbatim — the install guide, the
  pytest-plugin guide, the CLI reference and the IR concept page — carry the declared version, as
  they always have.

## [0.0.1] - 2026-09-03

The first release of gebra — the Phase-0 wedge, as one package. `gebra.extract()` reads a
LangGraph `StateGraph` builder, a compiled graph or an LCEL `Runnable` and emits the frozen
Gebra IR (`ir_version` 1.0) without invoking anything it reads; the five wedge validators —
P-01 `graph-well-formed`, P-02 `termination-witness`, P-04 `dataflow-completeness`, P-06
`effect-safety` and P-08 `determinism-replay` — check that IR through `verify()` and return
structured witnesses and failures, each finding carrying its claim class, while the other
eight catalog properties answer with structured not-implemented markers; the `.gebra/`
snapshot store, V.S.F.E versioning, structural diff, lineage and audit export record how a
definition evolves; the `gebra` CLI carries `verify`, `snapshot`, `diff`, `display` and
`history` with the `0`/`1`/`2` exit contract and the text, JSON and SARIF report surfaces; the
pytest plugin loads through its `pytest11` entry point and the reusable CI-gate GitHub Action
runs it in a job; and the twenty-page documentation site, whose examples CI executes
verbatim, ships in the repository beside the code.

**The release cut itself** (card GOV-14). The declared version is `0.0.1` in `pyproject.toml`,
`gebra.__version__` and `uv.lock` together, so the release workflow's install smoke and the
lockfile check agree with the tag; this dated section is what the release gate ships as the
release notes; the README and the install guide lead with `pip install gebra`, with the
checkout route kept below them; and the publish job pins `pypa/gh-action-pypi-publish` to the
commit its `v1.14.2` release names rather than to a mutable branch ref. This change creates
no tag: the tag naming this version is pushed at the launch step, after this landing's own CI
run is green.

Everything below is the record of how that package was built, card by card, kept verbatim
from the `[Unreleased]` section it accumulated in.

### Added

- **The pre-merge checks that read their own records** (card TOOL-07). Three of the obligations a
  review owes before a merge are settled by a record this repository already keeps, and
  `python tools/pr_checklist.py --author <handle> --base main --head HEAD` now reads all three
  rather than asking a reviewer to recall the rule. The **CLA** verdict comes from
  `docs/governance/cla-signatures.md`, the append-only record the maintainer keeps: a row covers
  a contribution when its handle is the author's, its `CLA version` is the version `CLA.md`
  currently publishes, and its `Type` covers how the work is owned (`--employer-owned` asks for
  the corporate row instead) — and a code owner needs no row, as the record itself says. The
  **golden-file** verdict is `tools/golden_guard.py`'s, taken per commit, so a justified commit
  does not cover an unjustified one here either and this cannot pass a commit the `golden-guard`
  job fails. The **release** verdict is `tools/release_gate.py`'s: `--tag v0.0.1.dev1` gates a
  release cut before the tag exists, and without a tag it is the dry run CI's `build` job makes
  on every push, which catches an ordinary change that leaves the tree unable to release. Every
  refusal names the step that clears it — the signing address and the row to append, the trailer
  the commit is missing, the version the tag disagrees with — rather than a category. `--files`
  with `--message` is the git-free spelling for a change pasted in, `--format json` prints the
  same report as data, and the exit status separates the three outcomes: 0 passes, 1 refuses, 2
  means a check reached no verdict at all, which is not a pass. There is no bypass flag.
  What the tool deliberately leaves to the reviewer — commit format, card linkage, board sync and
  whether the prose overstates — is named in `CONTRIBUTING.md` and in the contributor guide's
  section 8 beside it. The maintainers' pre-merge review reaches the same three verdicts by
  running the same command, so neither side keeps its own copy of the rules.

- **The specialist pre-review, written down and computed** (card TOOL-06). Three areas of this
  repository are governed by a document nobody here may edit, and a change touching one gets a
  specialist pre-review against that document before the code owner's review — so that a
  factual disagreement with a frozen document reaches the maintainer as a citation rather than
  as an opinion. Which specialist a change owes is now computed from the change rather than
  remembered: `python tools/pre_review_routing.py --files $(git diff --name-only main...HEAD)
  --card EX-06` reports it, taking `git diff --name-only` output unchanged. Two triggers, and
  their union is the answer — the paths the change touches, and the track of the card it is
  written against, so an extractor card whose diff lands entirely in tests still gets the
  reviews its board is about. One path rule is computed rather than listed: a documentation
  page routes to the never-invokes reviewer when it carries an example CI executes, read off
  the page by `tools/docs_examples.py` itself, so a page gaining or losing an example moves the
  routing with no edit to the table. A pull-request label is deliberately not a trigger, since
  a label is set by the author of the change it would constrain. `--check` turns the report
  into a hook's gate (exit 1 means a pre-review is owed) and `--format json` prints the same
  routing as data. The same command prints the note the reviewer writes back (`--comment
  <specialist>`), pre-filled with what routed the change and what the verdict is measured
  against, and reads one back (`--check-comment <file>`) — reporting a template recorded
  unfilled, a verdict outside that reviewer's own vocabulary, a `BLOCK` naming no finding, and
  a finding whose routing was never written down. That last one is what keeps an escalation
  from evaporating, since one of the three routes a finding can take is the spec-defect
  protocol. The flow itself — the triggers, the note's shape, and the two exits a disagreement
  takes — is in `CONTRIBUTING.md` and in the contributor guide's section 8, whose transcript of
  both outputs is executed by the examples harness rather than transcribed.

- **A review scope and a machine-readable report for the provenance guard, and one place the
  read-only carve-out is read from** (card TOOL-05). `python tools/provenance_guard.py --only
  <path>` answers the question a *review* asks — what the guard says about the paths this change
  touches — rather than the question the CI job asks, which is whether the whole guarded surface
  is intact. It is repeatable and takes repo-relative paths, so `git diff --name-only` output
  pastes in unchanged, and it is a narrower report rather than a narrower check: the guarded
  surface is read exactly as the unscoped job reads it and what that run found is then filtered
  for listing. It narrows what is listed, never what is decided — the exit status stays the
  whole run's, because a change's effect need not land on a path the change touches (deleting a
  manifest row leaves the *fixture* unlisted; editing a `docs/PROVENANCE.md` row moves the
  cross-check). A scoped run can list nothing and still exit 1, in which case it reports how
  many findings lie outside the scope and says to re-run without `--only`, so a green scope is
  never mistakable for a green tree and a scoped review fails on exactly the trees CI fails on.
  A named path the manifest does not guard comes back as out of scope instead of being dropped,
  which turns "does provenance apply to this change at all" into a computed answer; `--only` is
  refused alongside `--regenerate`, which selects nothing. `--format json` prints the same run
  as data on stdout at the same exit status, each finding carrying its kind, path,
  classification and the remediation to relay, alongside `findings_outside_scope`. That
  remediation field is the second half: the sync rules in
  `docs/PROVENANCE.md` can record that a vendored file was transferred out of read-only status
  by a ratified ruling, and the guard now parses that record on each run instead of anyone
  remembering it — for such a file an in-place edit is sanctioned and owes no spec defect, while
  the manifest refresh in the same commit is still owed, so an edit arriving without it fails
  exactly as before. A carve-out naming no ratified ruling is not a transfer, nothing is keyed
  to a filename, and the manifest schema is unchanged. The maintainers' `/provenance-check` now
  reaches its integrity verdict by running this guard and reporting its exit status, and relays
  the routing the guard printed rather than composing routing of its own, so a review verdict
  and the CI job's verdict are one computation; what the review still reads for itself is the
  half no working tree carries — the vault hash in the commit message, the manifest-row updates,
  and whether a recorded carve-out cites a ruling that actually exists and is ratified. The
  contributor guide's vendored-files section gained the review scope, the JSON surface and the
  two routings.

- **A machine-readable honest-claims report, and one home for the allow-pragma** (card
  TOOL-04). `python tools/honest_claims_lint.py --format json` prints the run the CI job makes
  as data on stdout, at the same exit status: every violation with its path, line, kind and
  offending text; the lint's own remediation wording; and — this is the new half — every line
  a justified allow-pragma exempts, with the pragma that covers it and the reason given. The
  window a pragma reaches is now computed in exactly one place, `exempt_lines`, which the
  phrase gate itself applies, so a reviewer who has to reason past a substring list reads the
  exemptions this lint granted instead of forming a second opinion about which lines count.
  Two smaller corrections came with it: a pragma written in a syntax that has to be closed
  (`<!-- honest-claims: allow: -->`, `/* … */`) was reading its own comment terminator as a
  justification and so passing as justified — it is a bare pragma again, and a reason is
  reported without the terminator attached; and the two test modules that parsed the phrase
  file with their own inline reader now load it through the lint's loader, leaving the data
  file's format one reader. The maintainers' `/honest-claims` now reaches its phrase verdict by
  running this lint rather than by matching the list a second time, and takes the exempted lines
  from the same output rather than judging for itself which pragmas reach which line, so a
  review verdict and the CI job's verdict cannot differ; what the skill still reads for itself
  is the half no list can express, the sentence that carries its claim in a paraphrase. The
  contributor guide's honest-claims section gained the pragma, a worked example that the page's
  own test holds to being a live one rather than decoration, the JSON surface, and that division
  of labour.

- **Five entries added to the banned-phrase list** (card TOOL-04, owner-reviewed and
  owner-committed in both copies per the convention TE-15 set). Two of them are phrasings
  PROPERTY-CATALOG-SPEC §B.1 bans in any P-08 rendering and that had never been listed; three
  close singular forms of an entry that had been listed only in the plural, which is what let
  them through. The entries themselves are in `tools/honest-claims-phrases.txt`, which is where
  a list belongs and why this entry does not transcribe it — the four lines of this changelog
  that first did were refused by the lint, correctly, since a changelog is repository-authored
  prose like any other. Nothing repository-authored used any of the five. The bare singular
  word is deliberately *not* among them, and the reason is recorded in the file rather than
  left to be rediscovered: §B.3's warning template fixes, verbatim and with a conformance
  anchor, a clause that denies such a promise on a provider's behalf, and that clause reaches a
  reader as rendered output — where a per-line pragma, being a property of a source line,
  cannot reach it.

- **A review scope for the corpus lint** (card TOOL-03). `python tools/corpus_lint.py --only
  <path>` answers the question a *review* of a fixture change asks — what the gate says about
  the files this change touches — rather than the question the CI job asks, which is whether
  the whole corpus is clean. It is repeatable and takes any path ending in the fixture's
  directory and filename, so the output of `git diff --name-only` pastes in unchanged. It is a
  narrower report, never a narrower check: the corpus is read exactly as the unscoped gate
  reads it, and what that run found is then filtered to the named fixtures plus every
  corpus-wide finding no single file can own — the per-directory minimums, serial uniqueness
  and the grand-total floor, which is where a deletion shows up. A scoped verdict and a full
  one therefore cannot disagree about a fixture, which `tests/testing/test_fixture_review.py`
  asserts as set equality per fixture under every one of the lint's seeded rules. A token
  naming no fixture in the corpus stops the run rather than narrowing the scope quietly, and
  the refusal names the one legitimate cause — the change deletes that path — along with where
  its effect is judged instead. The maintainers' `/fixture-review` now reaches its conformance
  verdict by running this lint rather than by walking a checklist written beside it, so a review
  verdict and the CI job's verdict cannot differ; what the skill still reads for itself is the
  half no script can compute, the vault sign-off that makes a fixture revision a routed one. The
  contributor guide's fixture-corpus section gained the invocation and that division of labour.

- **The board-integrity check** (card TOOL-02). `tools/board_integrity.py` computes, over the
  task boards, the rules the maintainers' `/plan-status check` states: unique card identifiers
  in the `<PREFIX>-<NN>` / `<PREFIX>-D<N>` grammar, prerequisite tokens that each resolve to a
  card or a gate, no dependency cycles (reported as the full path), only the seven stored
  statuses with a claim recorded exactly when the status says one exists, `done` cards in
  `## Done` with every acceptance box checked and artifacts filled, `on-hold` cards that link
  their reason, `superseded` cards that name their replacement, a gate table consistent with
  the boards, board-index counts that match, and — given an earlier board state
  (`--base-plan`, or `--base`/`--head` to walk a push commit by commit) — every status change
  an arrow of the transition diagram, with `done`, `dropped` and `superseded` terminal and a
  claim legal only on a READY card. An `in-progress` claim with no linked activity for more
  than five working days is flagged stale as a WARNING (under `--git`, the newest commit
  mentioning the card counts as activity); warnings never fail a run, any ERROR does, and a
  plan that cannot be read is exit status 2 rather than a pass. It is stdlib-only, like the
  provenance guard, so the development-process repository — where the boards live — runs a
  byte-identical copy as its `board-integrity` job on every push with nothing to install, and
  the maintainers' `/plan-status check` runs the same script rather than restating its rules:
  one computation, not two readings.
  `tests/test_board_integrity.py` (139 items) drives every rule over miniature boards written
  in the real format, demonstrates the seeded dangling prerequisite, the seeded cycle and the
  seeded stale claim on a copy of the real boards with the originals byte-verified untouched,
  runs the real boards clean, and fakes the git boundary throughout. The contributor guide's
  section on the boards gained a paragraph naming what the check refuses.

- **The contributor guide** (card DOC-19). `docs/contributing/index.md` replaces the last
  placeholder the documentation skeleton reserved, so the site now has no unwritten page in it.
  It is the path from a clone to a first merged change, in the order a contribution meets each
  step: where the two repositories are and why part of this one is a byte-copy of another; the
  CLA and the signature record a reviewer actually checks; setup and the four local gates; how
  work is chosen and what makes a card claimable; the vendored files that may not be edited and
  the guard that refuses each way of editing them; the spec-defect protocol and the shortcut it
  exists to close; the fixture corpus and the four steps a revision takes; commit conventions and
  the one trailer that is not optional; and what the eighteen CI jobs refuse.

  `CONTRIBUTING.md` is referenced rather than superseded — it stays the mechanics reference and
  now links to the guide from its first line, and the one sentence it carried that the guide
  answers ("development-process documentation is maintained separately; contact the maintainer")
  is replaced by a pointer to the section that walks the route.

  Writing the last reserved page also settled the README's "Published documentation site" row,
  which had been `in development` because a skeleton remained. It stays `in development` for the
  other half of the claim: all twenty pages are written and CI builds the site with
  `mkdocs build --strict` on every push, but nothing deploys it — GitHub Pages is the recorded
  destination and no publish step is wired anywhere. The row's probe now checks that, and it
  cites no card, because no card in the plan publishes the site.

  Two examples run under the DOC-01 harness: the dependency gate computed over a four-card
  miniature board the example writes and reads back, printing a READY verdict, a not-a-candidate
  verdict and a refusal naming both an unfinished prerequisite and an unsigned gate; and the
  provenance guard run over a sandbox guarded tree, clean and then across the three ways a branch
  breaks it — an in-place edit, a deletion, and a file added by hand.
  `tests/docs/test_contributor_guide.py` (47 items) reads the page's claims off the things they
  describe rather than trusting them: the guard's failure classes off `Report`'s own fields in
  both directions, its diagnostics off its own strings, and the `--provenance-doc` qualifier off
  the parser's default and the workflow's command line; the readiness rule, the status vocabulary
  and the claim commit against the plan's definitions where that repository is checked out; the
  miniature board's own two patterns run over a real board, so the format it demonstrates is the
  format the boards use; the two golden trailer forms passed through `golden_guard.well_formed`
  and the Markdown carve-out fired against `golden_paths_touched` in both directions; the job
  table and the job count off `ci.yml`; the four gate commands held equal to `CONTRIBUTING.md`'s;
  what a fixture *is* held to the corpus's own README; the CLA route against `CLA.md`; and the
  walkthrough's prerequisite list against the card's own.

  These are also the first documentation examples to import one of this repository's own
  `tools/` modules, so the executable-examples harness gains a **fifth** derived page-level rule
  beside the four DOC-01 and DOC-18 established. The hazard is ordering, not this module:
  `GUARD_PROLOGUE` arms the whole `Runnable` subclass tree once, and a module imported by an
  example loads behind that sweep — so the day a `tools/` module grew a substrate import, its
  subclasses' `invoke` overrides would shadow the armed base and the trailer would report a clean
  run. The prologue therefore imports `tools.provenance_guard` itself, in front of the sweep; the
  new rule holds the prologue and the examples equal in both directions; and a third test imports
  each named module in a fresh interpreter and asserts it pulls no `langgraph`, `langchain_core`
  or `gebra`.

- **The install, compatibility and versioning guide** (card DOC-18; VERSION-COMPAT §1/§4 as the
  ruling specification, EX-12's first-extract check and the SD-02 version engine as the code it
  describes). `docs/guides/install-and-compatibility.md` replaces the documentation skeleton's
  placeholder with one page for two questions: can I run gebra here, and what does a version
  change mean.

  Nothing on it is hand-maintained prose about version numbers. Every shell command it shows is
  a command a named CI job runs, verbatim, with the one three-line checkout block declared as
  the exception. The tested matrix — four Python minors × three pair cells = twelve blocking
  cells plus one `--pre` early-warning cell — is checked pin for pin against the
  `compat-cell-{1,2,3}` extras and cell count for cell count against the workflow's own matrix,
  and the *bands* the runtime check compares an install against are checked against
  `classify_substrate` itself over a grid built from the page's own numbers, so a pairing the
  page calls tested that the classifier does not, or the reverse, fails the build.

  Seven examples run under the DOC-01 harness: the distribution's own declared requirements;
  the three compatibility classes over six installs; the self-check a project can run against
  its own environment; `GebraVersionWarning` firing once across two `extract()` calls, with its
  message and category; the same warning escalated to an error and filtered away; an
  out-of-range substrate carrying its structured `unsupported-construct` record on *every*
  envelope while raising no Python warning at all; and seven consecutive edits to one agent run
  through the real V.S.F.E comparator, each with the counters it moves and the label it
  produces. `tests/docs/test_install_and_compatibility.py` (64 items) re-derives all of it from
  the code and the metadata, and reconciles the ranges, pins, cell counts and freeze citation
  against the living document where that repository is checked out beside this one.

  Three of those examples are the first anywhere on the site to rebind an attribute of an
  imported module — they point the version check's metadata reader at an install the machine
  does not have — so the executable-examples harness gains a fourth page-level rule beside its
  sample-workflow, self-defined-graph and written-module rules: an AST scan of every discovered
  example refuses an assignment onto an attribute target unless `ATTRIBUTE_REBINDING_ALLOWED`
  names that example and that dotted target, held in both directions and fired by a control.
  The targets here are inert metadata readers; the rule exists because the same statement aimed
  at an armed `Runnable.invoke` would disarm the WA-07 guard and the harness's trailer would
  report a clean run.

- **The API reference and the architecture overview** (card DOC-17; the IR-06, VAL-12 and
  EX-15 freeze records as the frozen surfaces, and EX-15 §2 as the 1.x backlog appendix).
  `docs/reference/api.md` and `docs/reference/architecture.md` replace the documentation
  skeleton's last two reference placeholders.

  The API reference is **generated from the docstrings** of the five frozen surfaces — `gebra`
  (10 names), `gebra.ir` (68), `gebra.verify` (162), `gebra.extraction` (72) and
  `gebra.annotations` (55), 367 in all — by the new `tools/api_reference.py`. Each entry carries
  the definition as the source spells it (an annotated call signature, a class header with its
  fields or enum members, or an assignment with its annotation) and the defining docstring's own
  summary paragraph, plus its `Args:`/`Returns:`/`Raises:`/`Attributes:` sections where it
  declares them. The generator is static — `ast` over `src/`, importing nothing — so the
  reference renders without the execution substrate installed, and the page is a fixed point of
  `ruff format`, which also has an opinion about the Python inside a Markdown fence. Names
  exported by two surfaces are marked as such, and the three that are *different objects* of the
  same name (`NodeId`, `to_data`, `to_json`) say so.

  The architecture overview is the as-built map: the sixteen public packages and what each owns,
  the six stages from a live agent to a diff report with `graph_version` as the joint, the
  import-closure layering — exactly two of the sixteen pull `langgraph`/`langchain-core`, and a
  bare `import gebra` pulls neither — the five frozen surfaces with what changing each costs,
  the never-invokes boundary with all three of the places code that is not gebra's runs, and an
  appendix reproducing EX-15's nineteen-row 1.x design-tracked backlog verbatim, every row still
  needing a future decision record.

  Three examples run under the DOC-01 harness: the package census, the whole pipeline in one
  process (extract → identity → verify → two snapshots → diff, ending with an empty node-body
  ledger), and — on the reference itself, generated alongside its own expected output — the
  import of every name the page lists. Two CI steps join the `docs` job:
  `python tools/api_reference.py --undocumented` fails if any public symbol on a frozen surface
  has neither a docstring nor a `#:` block, and `--check` fails if the committed page is not
  what a fresh render produces. `tests/docs/test_api_reference.py` and
  `tests/docs/test_architecture_overview.py` hold both pages to the live packages — export sets
  in both directions, every signature's declared parameters, the import closure measured per
  package in a fresh interpreter, and the backlog appendix compared line for line with the
  freeze record.

- **The flagship tutorial "Travel booking, end to end"** (card DOC-16; the SOW §1/§2 DoD
  scenario and brief D-11's pipeline as the narrative spine).
  `docs/tutorials/travel-booking-end-to-end.md` replaces the documentation skeleton's placeholder
  with the whole pipeline over one agent — extract → verify → snapshot → evolve → diff →
  report — told over the **same assets the repository's acceptance scenario runs**: the
  travel-booking agent, the five seeded-defect variants and the eight-stage evolution sequence,
  imported from the same three fixture modules the dedicated DoD CI job imports, with no asset
  of the page's own. The five seeded defects are each shown caught by the property that owns
  them — condition ID, severity and claim class, location and gate, with defect 3's catch under
  the `determinism-replay` strict promotion shown as a gate move over an unchanged record — and
  each of the four evolution steps a reviewer would stop on is shown with its diff
  classification: the four `gebra diff` reports rendered in full, each carrying its bump class
  and the deferred-P-12 `not checked` marker. The healthy version is recorded through the eligibility gate, the two
  FATAL-bearing stages are shown refused with their reports and recorded handed-none, and the
  report leg ends with the per-version audit exports, the `lineage.json` document beside them
  and a green freshness check. A closing example runs all six legs in one process, each summary
  line derived from the objects it reports.

  Ten examples run under the DOC-01 harness. `tests/docs/test_travel_booking_tutorial.py` pins
  the page to the scenario's own sources: every defect fact re-derived from a fresh verify run
  and compared against the recorded `DEFECTS` expectations, the evolution rows against
  `EVOLUTION`, the four rendered diffs byte for byte against the verb, the recorder's refusals
  against its own reason vocabulary, the summary example's leg order against the DoD harness's
  `LEGS`, and the CI-job facts against the workflow — while asserting that no example on the
  page constructs a graph of its own, which is what makes "same assets as the scenario" a
  checked mechanism rather than an intention.

- **The CLI reference** (card DOC-15; CLI-SPEC and REPORT-FORMAT-SPEC as the merged surface,
  PROPERTY-CATALOG-SPEC §0.2 for the exit-code semantics). `docs/reference/cli.md` replaces the
  documentation skeleton's placeholder with the page a user or CI author looks a flag up in: the
  five verbs and every option each one takes, the three input modes and the grammar an invocation
  names its subject by, the exit codes `0`/`1`/`2` per verb, strict mode, the report surfaces
  `verify`, `display` and `history` write, the stdout/stderr split, and the difference between a
  usage error and a tool error.

  Eleven examples run under the DOC-01 harness. `the-exit-codes` runs one invocation per
  documented (verb, code) cell and prints the code each returned; `naming-the-subject` verifies
  one agent as a document, as a live builder behind `--call` and as a stored version, printing the
  `subject` block each run recorded; `strict-moves-the-gate` shows four strict policies over one
  document with the recorded severity unchanged in every row; and the remaining eight print the
  verb list, the human and machine report surfaces, a snapshot refused for a FATAL finding, a
  diff, a Mermaid diagram, a history listing and six usage diagnostics.

  The page's flag and exit-code tables are **asserted against the application rather than
  transcribed**. `tests/docs/test_cli_reference.py` compares each verb's flag table with that
  command's own declared options in both directions, reads every documented default and
  `--format` value set off the parameter, re-executes the exit-code transcript line by line,
  checks that the per-verb table covers exactly the cells that transcript demonstrates, runs the
  input-mode matrix against real invocations, and reconciles the three-code table cell for cell
  with CLI-SPEC §3.1's restatement of it — and, where the delivery repository is checked out
  beside this one, with the frozen property catalog itself. A flag added to a verb and left
  undocumented, a documented flag the verb does not have, a changed default and a moved exit code
  each fail the build.

- **The guide "Snapshot, diff and evolution"** (card DOC-14; brief D-11 In-Scope 1–7 and SOW §1's
  V.S.F.E vocabulary). `docs/guides/snapshot-diff-and-evolution.md` is the second published guide
  and the one a reviewer reads in front of a pull request: the `.gebra/` store and what each file
  in it is for, `graph_version` as the identity a snapshot is anchored to, what each of the four
  V.S.F.E counters counts, the anatomy of a `gebra diff` report, the per-version audit export, the
  freshness check, and the history listing's two different answers about one pair of versions.

  Thirteen examples run under the DOC-01 harness, and the walkthrough builds a real `.gebra/` tree:
  `eight-versions-one-store` records the whole travel-booking evolution sequence — the same eight
  stages the acceptance scenario evolves — and prints the store it wrote. The two breaking changes
  the page walks through in depth each carry their S/F/E bump class beside the deferred-P-12 marker
  rendered as `not checked [deferred-to-phase-1]`: `the-loop-bounds-carrier-leaves` puts the
  removed `variant` slot beside verification moving from a pass to a FATAL
  `cycle-without-termination-witness`, and `an-effect-class-escalates` prints the whole diff report
  for an `effect` slot gaining `billable`.

  The page's spine is `two-changes-one-counter`: an added optional state key and a removed key that
  two node contracts still declare carry the *same* bump class, the same marker status and the same
  green gate, so the guide teaches the bump class as a routing decision — which section of the diff
  to read — and never as a risk grade. `tests/docs/test_snapshot_guide.py` holds the page to its
  sources: the V.S.F.E table against `FIELD_COMPONENTS` in both directions, the store's paths
  against the store module's constants, every step's bump class and gate verdict re-derived from a
  store the test builds, the marker's fields against the shared registry instance, and the
  documented `gebra diff` exit codes against real in-process runs.

  These are the first site examples to drive the CLI, so the DOC-01 harness's WA-07 guard preloads
  `gebra.cli` ahead of its arming sweep, and `tests/sample_workflows/travel_booking_evolution.py`
  binds the shared family `TRIPPED` ledger under its own name — the arrangement
  `travel_booking_defects.py` already uses, which is what keeps the harness's fail-closed sweep
  from reading "records elsewhere" as "records nowhere". A fired ledger control for that module
  lands with it.

- **The guide "The pytest plugin and CI gating"** (card DOC-13; brief D-10 In-Scope 2 and 6, and
  the TE-13 rollout ladder). `docs/guides/pytest-plugin-and-ci-gating.md` is the first published
  guide and the adopter path the plugin was built for: one dependency and `@pytest.mark.gebra`,
  the `gebra_workflow` override behind `gebra_graph` and `gebra_verification`, which findings fail
  which test item, what `--gebra-strict` moves and what it leaves exactly where it stands, the
  `--gebra-select`/`--gebra-skip` trap of a green item list over a red run, the action's
  interface, and the report-only → gate → strict rollout with what each rung does and does not
  forgive.

  Eight examples run under the DOC-01 harness. `nothing-was-executed` opens the page by verifying
  the agent and printing its empty sentinel ledger; `severity-decides-the-item` and
  `a-warning-is-a-note` walk the default mapping over two seeded-defect variants — one ERROR that
  fails exactly one item out of five, one WARNING that fails none;
  `the-gate-moves-the-record-does-not` runs one defective agent under all three strict policies and
  shows the record line byte-identical while the item and the exit code move.

  The page's copyable parts are files this repository runs, not retellings. `examples/ci_gate/` is
  the example suite — a `conftest.py`, a marked module, and a second module marking a variant that
  fails its gate on purpose, kept outside `testpaths` so a bare `pytest` never collects it — and
  the page reproduces the first two byte for byte. `.github/workflows/gebra-gate-example.yml` runs
  all three rungs through the shipped action on every push and every pull request, and its last
  step compares each rung's `outcome` output against what the page documents, so a rung that
  stopped behaving as described turns the workflow red rather than dating the page.
  `tests/docs/test_ci_gating_guide.py` holds the reproductions, the workflow, the two interface
  tables, the mode-by-exit translation, the collected item ids and the quoted failure message to
  their sources. `[tool.mypy] files` gains `examples`, so a snippet a reader copies is type-checked
  as strictly as the package it uses.

- **The validator explainer "P-08 determinism-replay"** (card DOC-12; PROPERTY-CATALOG-SPEC §8 and
  Appendix B with the shared envelope of §0; the DEC-11 shape pins, the DEC-14 `divergence_handling`
  ruling, and the DEC-16 gap fixtures). `docs/validators/p08-determinism-replay.md` is the fifth and
  last per-validator page, and the one where the honest-claims boundary is the subject rather than a
  caveat: P-08 checks whether a declared `@gebra.deterministic` claim pins what such a claim has to
  pin, and never whether a provider reproduces anything. It answers what a reader holding one of its
  findings needs — which two effect tags make a claim carry a pinning obligation at all, what the
  claim ledger a pass returns says member by member, why the mandatory provider caveat is part of
  the shape of a pass rather than a courtesy added to it, why every finding is a WARNING that only
  `--gebra-strict` turns into a gate, and where the claim stops.

  Ten examples run under the DOC-01 harness, and every one of them starts from the **vendored
  property-fixture corpus** — three go on to edit the loaded document and re-validate it, which is
  how the page shows shapes the corpus does not carry. None builds a graph and none calls a model.
  `a-pass-and-its-claim-ledger` and `a-failure-and-its-record` are the corpus's own counterpart pair
  — the same classifier with and without the pinning — and between them walk every member of
  `DeterminismWitness`, `DeterminismClaim`, `DeterminismNodeLocation` and the §0.3 `Failure`,
  optional members included; P-08 is the only property in this release that populates
  `remediation`, and the page says what that prose is and is not. `every-fixture-in-the-corpus` runs
  all six at once and re-checks each report against its own `expected:` block.

  Four examples exist for the ways P-08 surprises people.
  `a-claim-on-a-node-with-no-llm-evidence` shows the non-LLM claim record, including `mixed/10`'s
  object form whose pinned seed is **dropped** from the witness because it was never part of the
  question. `a-claim-is-what-p-08-checks` puts the vacuous pass beside a one-boolean edit, so
  `deterministic: true`, `deterministic: false` and no annotation at all are three transcripts
  rather than three assertions. `two-findings-one-record` reads the §0.3 same-property packaging off
  `mixed/03`, where a co-failure carries its own severity and claim class but not the remediation.
  `every-finding-is-a-warning` runs all three negatives under two policies and shows the six runs
  producing **one** distinct (severity, claim class, blocking tally, snapshot eligibility) tuple:
  the gate moves, the record does not.

  `the-caveat-in-a-rendered-report` is the boundary as a reader meets it — the terminal rendering
  displaying the caveat at the same level as the pinned seed, and a *failing* P-08 block whose gate
  line reads `exit 0`. `what-p-08-reads` deletes every edge in a document, retypes every state field
  and drops every other annotation slot, and gets the same report value back; that is why
  `the-p-01-boundary-does-not-reach-p-08` can show `determinism-replay` staying out of
  `best_effort` and returning an identical answer on a graph P-01 rejects — the one wedge validator
  whose result needs no topology precondition.

  `tests/docs/test_validator_pages.py` gained the P-08 rows, and its `CLOSED_VOCABULARIES` entry is
  the first that is not report content: the Appendix B C-1 evidence tags are the closed *input*
  vocabulary that decides every P-08 verdict, read off the module constant so widening it fails the
  build rather than dating the page. The site index, the README's documentation list and status
  table, and the three pages that counted the written explainers now all say five.

- **The validator explainer "P-06 effect-safety"** (card DOC-11; PROPERTY-CATALOG-SPEC §6 and §0;
  the DEC-11 shape pins, DEC-05 D7 compensation-as-protection and D2 same-node dominance, the
  DEC-13 open-item rulings, and the DEC-16 gap fixtures). `docs/validators/p06-effect-safety.md`
  is the fourth per-validator page, and the first for a property that emits **two severities**:
  FATAL for the forbidden `irreversible` + keyless `idempotent` combination, ERROR for an
  unprotected effect in a retry region or a plain cycle. It answers what a reader holding one of
  those findings needs — which two tags raise an obligation at all, which region the node is in
  and why the two regions carry different condition IDs, what the protection ledger a pass returns
  says member by member, why a declared key or hook has to *bind*, and where the claim stops.

  Nine examples run under the DOC-01 harness, and none of them builds a graph. Seven read the
  **vendored property-fixture corpus**, so the page's transcripts are runs over the frozen
  examples the validator is already held to in CI; three write a small IR document by hand.
  `a-pass-and-its-protection-ledger` and `a-failure-and-its-record` are the corpus's own
  counterpart pair — the same booking-retry shape with and without the idempotency declaration —
  and between them walk every member of `EffectSafetyWitness`, `P06EffectRecord`, `P06NodeLocation`
  and the §0.3 `Failure`, optional members included. `every-fixture-in-the-corpus` runs all eight
  `effect-safety` fixtures at once, so each condition ID, each protection arm, each region and
  each evidence field arrives with the fixture that pins it, and all eight reports are re-checked
  against their own `expected:` blocks.

  Four examples exist for the ways P-06 surprises people.
  `retry-region-plain-cycle-or-neither` reads the DEC-13 region rule off four graphs — the router
  landing on the effect node, landing elsewhere on the loop, landing one `send` hop short of it,
  and a `retry_policy` region with no cycle to anchor on — so the send-closure rule and the
  anchor-free record are transcripts rather than assertions. `protection-has-to-bind` puts each
  protection arm beside its near-miss: a key that names the node's own declared output, and a hook
  left pointing at a node a refactor removed, with `dangling_compensation_hook` carrying the
  unbound name. `the-fatal-is-decided-without-the-graph` shows the FATAL firing on an acyclic
  graph and then, on a hand-written loop, the DEC-05 D2 same-node dominance that keeps the ERROR
  off the record. `three-findings-one-record` builds a document carrying all three condition IDs
  at once, showing the §6.4 Phase 5 order in which severity beats node identifier.

  `a-pass-on-a-broken-graph` is the P-01 boundary made concrete for this property: one typo in a
  `path_map` label, and P-06's own §0.3 degradation convention — *skip the edge* — drops the edge
  that closed the loop, so an unprotected node reports `region: acyclic` and
  `protection: none_required`. Fix the label and the same document produces the ERROR. It is why
  a P-06 pass on a run that failed P-01 is a diagnostic and not a verdict. `what-p06-reads`
  rewrites every state field, purity declaration, declared write and router condition in a fixture
  and gets the same report value back, then drops the effect node's declared `input` alone and
  watches the same idempotency key stop binding.

  `tests/docs/test_validator_pages.py` gained the P-06 rows and its `CLOSED_VOCABULARIES` entry
  now covers two enumerations rather than one — §6.3's `Region` and the protection arm — read off
  the models, so growing either fails the build rather than dating the page. The site index, the
  README's documentation list and the three pages that named the written explainers gained this
  one.

- **The validator explainer "P-04 dataflow-completeness"** (card DOC-10; PROPERTY-CATALOG-SPEC §4
  and §0; the DEC-11 shape pins, the DEC-05 D2 scope rule and the DEC-26 phantom-leak rule).
  `docs/validators/p04-dataflow-completeness.md` is the third per-validator page, and it answers
  the question a reader of a `read-key-never-written-on-path` finding has: which route arrives
  without the key, and what has to change. The every-path write-before-read rule and the four
  interpretation rules it rests on, the coverage-map pass witness field by field, the failure
  record with its offending path, both optional diagnostics, and the boundary of a
  declaration-reading check.

  Eight examples run under the DOC-01 harness, and none of them builds a graph. Six read the
  **vendored property-fixture corpus**, so the page's transcripts are runs over the frozen
  examples the validator is already held to in CI; two write a small IR document by hand.
  `a-pass-and-its-coverage-map` prints the serialized witness off a conditional split/merge and
  walks every member — one row per *(reachable reader, read key)* obligation, `satisfied_by` as
  a set of alternative covers rather than a single writer, and the `START` sentinel standing for
  the graph-input rule. `a-failure-and-its-record` reads the catalog's own express-path example:
  the state-key anchor with P-04's required `node` and its `path`, and `writers_on_other_paths`
  answering "but I do write that key". `every-obligation-in-the-corpus` runs all eight fixtures
  at once, so the four ways a path can arrive without a key — a branch that skips ahead, a
  branch that writes the wrong keys, a writer wired after its reader, and a loop entered at its
  reader — each arrive with the fixture that pins them and with the diagnostic that tells you
  which repair to make.

  Four examples exist for the ways P-04 surprises people.
  `a-loop-is-decided-at-its-first-arrival` runs the cycle-entry pair — the same four-node
  fare-refresh loop with the entry moved one node — so first-arrival semantics, and the reason
  a strongly connected component is never collapsed, are read off opposite verdicts rather than
  asserted. `two-findings-one-record` builds a document by hand that violates two obligations,
  showing §0.3's same-property packaging, the identifier order that fixes the primary, and that
  a co-failure record has no field for the two diagnostics. `an-unreachable-reader-is-p-01s`
  runs the DEC-05 D2 scope rule from both sides: an unreachable reader raises no obligation at
  all, and one added edge turns the same read into a FATAL finding. `best-effort-on-a-broken-graph`
  is the caveat that pairs with it — a run that fails P-01 lists P-04 among its best-effort
  diagnostics and hands back a path containing a step the document does not author, because
  P-04's degradation convention carries the missing vertex and DEC-26 then keeps it out of the
  record. `what-p04-reads` rewrites every declared type, reducer, effect, idempotency key and
  router condition in a fixture and gets the same report value back.

  `tests/docs/test_validator_pages.py` gained a `FAILURE_MODELS` map, so a property that emits a
  failure **subtype** is now held to the subtype's own members too — P-04's two DEC-11
  diagnostics reach a reader as record keys and are documented nowhere else. The site index, the
  README's documentation list and the two pages that named the written explainers gained this
  one.

- **The validator explainer "P-02 termination-witness"** (card DOC-09; PROPERTY-CATALOG-SPEC §2
  and §0, TERMINATION-WITNESS-SPEC, the DEC-11 shape pins and the DEC-23 amendments).
  `docs/validators/p02-termination-witness.md` is the second per-validator page, and it answers
  the question a reader of a failing build has: what does "this loop declares no bound" mean,
  and what would satisfy it? The three witness forms, the inventory-and-certificate pass
  witness, both failure records field by field, the closed note vocabulary, the guard grammar,
  and the honest boundary — witness presence, never semantic termination.

  Nine examples run under the DOC-01 harness, and none of them builds a graph. Six read the
  **vendored property-fixture corpus**, so the page's transcripts are runs over the frozen
  examples the validator is already held to in CI; two write a small IR document by hand; one
  reads no document at all. `a-pass-and-its-witness` prints the serialized witness off the
  canonical counter-guarded retry loop and walks every member — `form`, `element`, `source` and
  `discharges` per inventory entry, the acyclicity `certificate` a consumer re-checks without
  trusting the checker, and the abort-capped `cycles` census. `three-forms` runs all twelve
  P-02 fixtures at once, so each form arrives with the fixture that pins it and each finding
  with the shape of region it anchors on, self-loop and multi-cycle component included.
  `a-failure-and-its-record` reads the residual-SCC record: the sorted `nodes` beside the
  canonically-rotated `representative_cycle`, and what `exhaustive: false` does and does not
  say.

  Four examples exist for the ways P-02 surprises people. `outer-bound-does-not-bound-inner`
  runs the DEC-05 D1 flagship pair, so "a bound on the outer loop does not bound the inner one"
  is a transcript rather than a warning. `counter-guard-without-exit-edge` shows the second
  condition ID on the fixture that pins it — the `cycle` anchor with `counter_key` and
  `guard_edge`, and the D2 subsumption that keeps one root cause to one finding.
  `which-guards-are-recognized` asks the public recognizer about seven condition strings and
  prints its verdicts, which turns "why is my guard not a witness?" into something a reader can
  run against their own string — and `recognized-is-not-discharged` follows it with the trap
  that costs the most time: an **exit-on-truth** router, where the comparison gates the branch
  that leaves the loop, is recognized, discharges nothing, and fails with no note to read. Both
  wirings of one graph are run, so the repair is visible rather than described.
  `two-regions-and-a-near-miss` builds a small document by hand to
  show a record with everything filled in: a second region riding `co_failures` under the pinned
  ordering, and a `counter-key-not-qualified` note naming the misspelled `identifier` — a
  misspelled key never silently shrinks coverage.

  `blanket-limit-and-strict-mode` is the case the tutorial named but could not show: a report
  where **nothing failed** gates `1` under `--gebra-strict=termination-witness`, with the
  property still passing, the note still `severity: warning` and `blanket_only` doing the work
  — the gate moving and the record not.

  `tests/docs/test_validator_pages.py` gained two reconciliations that bind this page and the
  three explainers still to come: every field of the property's own evidence models (location
  subtypes, inventory entries, notes, the census) must be named on its page, and every member
  of a closed `Literal` vocabulary the page lists — P-02's five note kinds — must be there in
  full. The site index and the README's documentation list gained the page.

- **The validator explainer "P-01 graph-well-formed"** (card DOC-08; PROPERTY-CATALOG-SPEC §1
  and §0; the DEC-11 and DEC-12 shape pins). `docs/validators/p01-graph-well-formed.md` is the
  first of the five per-validator pages, written for someone holding a report rather than for
  someone learning the tool: what the validator checks, what every field of its witness and its
  failure record means, and where the claim stops.

  Six examples run under the DOC-01 harness, and none of them builds a graph: five read the
  **vendored property-fixture corpus** — a fixture is data, so the page's transcripts are runs
  over the frozen examples the validator is already held to in CI — and the sixth writes a
  one-node IR document by hand. `a-pass-and-its-witness` prints the serialized
  five-key witness (DEC-11's pin) off a corpus positive and re-checks the whole report against the
  fixture's own `expected:` block through §0.3's comparison; `a-failure-and-its-record` does the
  same for the catalog's canonical dangling-`path_map` typo, showing P-01's edge location with
  `source`, `label` and `undefined_target` — and the anchor's `target` deliberately absent, per
  §0.3's dangling-reference rule — beside the unreachable-node cascade riding `co_failures`.

  `four-conditions` runs all seven P-01 fixtures at once, so each condition appears with the
  fixture that pins it and the three distinctions a reader actually needs are read off a
  transcript: unreachable is not orphaned, orphaned is all three at once, and a dead end is about
  outgoing edges rather than about reaching the end of a workflow. `sentinel-wiring` makes DEC-11's
  orphan reading visible on the case that separates it from the rejected one — one node, no edges,
  passing when it is named in `entry`/`finish` and failing as an orphan with two cascades when it
  is not. `topology-only` strips the state schema, every node annotation and the router expression
  out of a passing fixture's document and shows the report is the same value, which is §1.3's
  "not read" list checked rather than believed. `well-formed-is-not-well-behaved` runs P-01 and
  P-02 over an unwitnessed reflection loop, so "well-formedness says nothing about cycles" is a
  transcript rather than a sentence.

  The closing section states the limits with the same discipline: condition (ii) is catalog-literal
  and a trap component is therefore not a P-01 finding (a recorded specification open item, not
  closed quietly here); a mounted subgraph is one opaque node whose interior is P-10's, which this
  release does not implement; and when P-01 fails, P-02, P-04 and P-06 become best-effort
  diagnostics on that run. The site index and the README's documentation list gained the page, and
  `tests/docs/test_docs_site.py`'s `LANDED_PAGES` is what drops it out of the placeholder
  assertions.

- **The tutorial "Verify and interpret"** (card DOC-07; PROPERTY-CATALOG-SPEC §0; SOW §6).
  `docs/tutorials/verify-and-interpret.md` runs the wedge five over the travel-booking agent —
  the same definition the acceptance scenario uses, imported rather than copied — and then reads
  what came back. It is organised around one question: for any line in a verify report, what
  exactly is being claimed, and on what evidence?

  Seven examples run under the DOC-01 harness, in the order a reader meets the material.
  `one-run-report` shows the shape of a run: thirteen outcomes of which five are verdicts and
  eight are structured not-implemented markers, a subject whose label is the caller's while its
  digest is computed, and a gate derived from the outcomes rather than decided per property.
  `five-witnesses` is the half no other page covers — what a **pass** actually contains: P-01's
  two deliberately empty lists (evaluated, not skipped), P-02's inventory entry and re-checkable
  acyclicity certificate, P-04's eighteen `(reader, key)` coverage rows including one satisfied
  at the `START` boundary, P-06's two records showing both protection kinds on one graph, and
  P-08's in-band `claim_class` beside its mandatory provider caveat.

  `reading-a-failure` walks the five seeded-defect variants and reads the failure record field by
  field, with the **locus** as the lesson: defect 1 anchors on an SCC because no single node is
  at fault, defect 4 on a state key with the offending `START`-rooted path, defects 2 and 5 on a
  node — the latter carrying `fanout: send` — and P-04's own `writers_on_other_paths` names the
  node that does write the key, just not on that path. `claim-classes` prints the two frozen
  tables a grade is read off: the property table a pass is displayed under, and the condition
  registry each finding's severity and class come from, with the emittable count computed rather
  than asserted. All three claim classes appear in executed transcripts on the page.

  `strict-mode` runs defect 3 under four policies and makes the record-versus-gate split
  mechanical: the exit code moves twice, and the four runs produce exactly **one** distinct
  `(condition, severity, claim class, warning tally)` tuple between them — printed as a set, so
  the invariance is shown rather than claimed. A per-property flag naming a different property is
  included as the useful negative. `p01-precondition` edits the extracted IR *document* — one
  node dropped from the wired-to-`END` set — to reach a FATAL P-01 finding, and shows
  `best_effort` naming the three topology properties whose passes on that run are diagnostics
  rather than contract-bearing verdicts. `the-rendered-report` prints slices of the real
  `render_human` output, the same rendering `gebra verify` writes, so the page's account of how
  a claim class rides every verdict line is a quotation rather than a description.

  The closing section is the honest boundary, stated as four claims the transcripts above already
  show: witness presence rather than semantic termination, with both P-02 transcripts as the
  evidence; a DEFENSIBLE-A pass as a statement about declarations; vacuous passes distinguished
  by the witness inventory rather than by the verdict word; and a pinned seed as a claim about
  the definition, which is why P-08 is HEURISTIC and carries its caveat.

- **The examples guard pre-imports `gebra.report`** (card DOC-07; WA-07).
  `tools/docs_examples.py` imports the gebra surface an example may use inside its prologue, so
  that a page's own imports reach modules already in `sys.modules` rather than the armed socket
  and the `Runnable` sweep sees every class that will be loaded. `gebra.report` was the first
  module a page imported that the prologue did not name — the verify tutorial's rendered-report
  example reaches it, and with it `rich`, whose import would otherwise have happened after socket
  construction stops being counted and starts raising. Nothing was unarmed by the omission, but
  the list exists so that this need not be checked by hand.

- **The sample-workflow ledger rule is mechanical** (card DOC-07; WA-07).
  A documentation example that builds against `tests/sample_workflows/` inherits that module's
  `TRIPPED` ledger, and whether the leg is live rather than vacuous depends on a control having
  fired one of its bodies inside a real guarded run. Which modules had such a control was a
  hand-maintained table beside a growing set of pages; it is now the source
  `test_every_example_importing_a_sample_workflow_carries_a_fired_ledger_control` reconciles
  against the modules actually imported by the discovered examples — the third rule of this shape,
  after `SELF_DEFINED_MARKERS` and `WRITES_A_MODULE`. It is fail-closed in both directions: an
  import form the parser does not recognise fails rather than reading as importing nothing.

- **The tutorial "Contracts and annotations"** (card DOC-06; ANNOTATION-API-SPEC §1–§6).
  `docs/tutorials/contracts-and-annotations.md` picks up exactly where "Extract your first IR"
  left off — six warnings and one sentence about clearing them — and works that sentence out:
  `@gebra.contract` and the six decorators beside it, the `gebra.toml` sidecar, the per-slot
  precedence chain between them, and the line inference will not cross. The page is
  organised around one question a reader can actually use: for any slot on any node, which
  surface set it, and how would you know.

  Six examples run under the DOC-01 harness, and the progression is deliberate — declare, then
  the rules that refuse a declaration, then a declaration that never arrives, then the second
  surface, then the whole chain in one transcript, then inference's ceiling.
  `declaring-contracts` re-declares the previous tutorial's research assistant and extracts it
  to **zero warnings**, which is the practical payoff stated as a transcript rather than as a
  promise. `decoration-time-rules` fires all four §1 consistency rules plus the
  attachment-impossible refusal, each printed with its stable `reason` code — including the
  duplicate-slot rule firing on two *identical* values, which is stricter than the cross-surface
  rule further down the page and is meant to be.

  `wrapped-declarations` documents a failure mode that is easy to hit and hard to diagnose:
  a decorator of the reader's own that forgets `functools.wraps` breaks the walk
  §6 relies on, so a well-formed declaration is invisible and the node reads as never annotated.
  The transcript makes the cost concrete — the node carrying `effects=["network"]` resolves to
  `pure: true`, the opposite claim, at defaulted grade — and the page states plainly that the
  failure is silent by construction, because nothing distinguishes "declared nothing" from
  "declared something a wrapper hid".

  `precedence` is the centrepiece: one graph with all four tiers live, printing every resolved
  slot with its ANNOTATION §5 grade beside it, then every warning, then two records in full.
  It shows the DEC-07 conflict (decorator kept, sidecar discarded, both values named) beside
  the non-conflict on another slot of the same node where the two surfaces agree; the
  tool-carried tier winning over a sidecar `args_schema`; `pure=False` occupying its slot and
  blocking the tier below, because "set" means not-`None`; the sidecar filling a vendored
  node's contract at declared grade; and a resolved contract no single surface authored —
  decorator `pure` plus sidecar `effects` — repaired by discarding the lower tier with an
  `annotation-invalid` naming both surfaces. `the-sidecar` covers the file itself: the schema
  line, node-id keys and their quoting, the stale-key warning, and why discovery-by-CWD makes
  a `graph_version` depend on where the command ran.

  `never-silent-upgrade` fires the §4 rule at the shape that tests it — a node that is as
  idempotent and as deterministic as code gets, whose extraction declares neither — and prints
  `claims_not_upgraded` from the inference record itself. Its second half is the §5 grade
  lookup made visual: two nodes resolve to the *same* contract, `{'pure': True, 'input':
  ('hits',)}` on both, and only the envelope tells them apart. The page states the corollary
  honestly rather than aspirationally: a declared `pure` may feed the idempotence implication
  and a heuristic one may not, and in this release nothing exercises it, because no implemented
  property validator reads `pure` at all (P-06 delisted it per DEC-13; P-07 is not in the
  wedge). The page is equally careful about what clearing the warnings buys: extraction
  warnings are not findings and never move an exit code, so what declaring changes is the
  *grade* of a value, not the gate — `docs/specs/CLI-SPEC.md` §3.5 is the line it keeps.

  Control coverage lands with the page. `WRITTEN_MODULE_LEDGER_CONTROLS` in
  `tests/docs/test_doc_examples.py` gains an entry for each of the five module-writing
  examples, and now carries the probe state per page rather than sharing one graph's state
  across all of them, so each control calls its node the way that page's workflow would. The
  floor assertion that no example of this shape can land uncontrolled is what makes the
  addition mechanical rather than remembered.

  Two shapes this page introduced needed controls the floor tests cannot find, and both are
  fired rather than argued. A **tool as a node** has an implementation reached by a route that
  is not a node call: the control drives `find_hotels.run(...)`, which is deliberately outside
  the armed invoke family, and the ledger entry it produces is what keeps the page's "read for
  its schema and never invoked" from resting on an empty list nobody could have filled. And an
  example that **decorates callables without building a graph** is matched by neither
  `SELF_DEFINED_MARKERS` nor `WRITES_A_MODULE`, so the decoration-time example arms its own
  targets and a control fires one — a decorator that called what it was handed now fails that
  page instead of printing a clean transcript.

- **The examples guard arms tool invocation by name** (card DOC-06; WA-07).
  `tools/docs_examples.py` now imports `langchain_core.tools` in its guard prologue, beside
  the `language_models` import that is there for the same reason. `BaseTool` overrides
  `invoke`/`ainvoke`, so a class entering the `Runnable` tree *after* the sweep would shadow
  the armed base and silently disarm tool invocation for every documentation example. It was
  in the tree before this change only because `gebra.extraction` imports it to read the
  tool-carried `args_schema` tier — a library import the guard must not depend on, since
  making that import lazy would have broken the leg with no test failing. The raiser controls
  gain a `tool-invoke` case, so the leg is now fired in the same run that claims it.

- **The tutorial "Extract your first IR"** (card DOC-05; INTROSPECTION-SPEC §0–§3, §4.1).
  `docs/tutorials/extract-your-first-ir.md` is the first written page of the Tutorials
  section: a small LangGraph `StateGraph` taken through `gebra.extract()` to IR YAML, read
  field by field, followed by the other half of what extraction hands back — the warnings
  that say how a value got into the document — and then the boundary of what reading a
  definition can know at all.

  Two examples run under the DOC-01 harness, and both **write their agent to a module and
  import it back** rather than defining it inline. That is not decoration: extraction locates
  a node's source the way any Python tool does, so a graph defined in a string-compiled
  `__main__` falls to the conservative defaults on every slot, and a transcript produced that
  way would not be the one a reader saving the same file gets. Writing the file makes the page
  reproducible in the strict sense — the bytes shown are the bytes extracted, and the
  inference the page teaches is the inference a reader sees.

  That shape needed the WA-07 sweep extended, and it is extended here rather than worked
  around on the page. `tools/docs_examples.py`'s trailer swept `__main__` and
  `tests/sample_workflows/` by name; a module an example writes at run time is called neither,
  so its ledger would have failed **open**. The sweep now also reaches any module whose
  `__file__` resolves inside the child's own working directory — the class "a module this
  example wrote", identified by where it is rather than by what the page calls it — and applies
  the unledgered leg to it too, so a written module keeping no ledger fails the example instead
  of reading as clean. No page cooperation is required and no page can evade it by how it
  spells the write. A mutation check confirms the clause is load-bearing: removed, a swallowed
  node call in the tutorial comes back clean.

  `your-first-ir` prints the whole document plus its six warnings and one record in full, so
  that `contract-inferred` is legible as a structured record — which pattern licensed which
  key (`state-access` for a literal read, `return-annotation-keys` for a `TypedDict` return),
  and the `claims_not_upgraded` list naming the slots inference never reaches.
  `knowability-classes` takes the same agent grown a little — a triage router that declares no
  targets, two searches that join, one node carrying a `@gebra.contract` — and demonstrates
  each of the four INTROSPECTION §0 classes from one extraction, with `barrier-flattened` and
  `unsupported-construct` beside them and the consequence a reader needs: a document carrying
  a `dynamic` edge stamps itself `ir_version: 1.1` and reaches **no verdict** from `verify` —
  gate `tool-error`, exit `2`, which is "no verdict", never "the workflow failed".

  The `checkpointer=False` blind spot (INTROSPECTION §4.1) is documented as an admonition
  rather than a footnote, because it is the one limitation on the page that a reader cannot
  detect for themselves: a subgraph compiled that way is invisible to subgraph discovery, so
  the recorded set of subgraph-bearing nodes is a **lower bound** and **no warning is possible
  for what was missed** — extraction cannot warn about what it cannot see, so the paragraph is
  the warning. It is separated from the unrelated scope line beside it: ir 1.0/1.1 carry a
  discovered subgraph as its parent node only, for every subgraph, visible or not.

  Four controls in `tests/docs/test_doc_examples.py` hold the new shape rather than trusting
  it: a fired ledger control per tutorial example (a node body called inside the real run, the
  raise swallowed, the sweep still reporting it); the same call made with an **empty state**,
  which is the accidental-invocation shape that finds a body arming itself too late — every
  body on the page therefore records on its first line, before a missing key can raise from a
  subscript; the fail-closed leg for a written module keeping no ledger; and a floor assertion
  that every example writing a module appears in the fired-control list, so the next page of
  this shape cannot land without one.

- **The concept page "The IR, node identity and graph_version"** (card DOC-03; IR-SPEC,
  DEC-10). `docs/concepts/ir-and-graph-version.md` is the second written page of the Concepts
  section, and the one a reader needs before a snapshot or a diff means anything: what the
  extracted document holds field by field, why `START`/`END` are not rows in `nodes[]` and a
  conditional edge is one edge per label, why the IR is hermetic and what that costs, how a
  node id is built and why a rename is a new identity rather than a moved one, and what a
  `graph_version` is a digest *of*. Labelled **spec-derived** at the top, in the form DOC-02
  established: the field set, the identity grammar, the canonicalization pipeline and the
  hash scope come from the frozen specification, every statement names the section it came
  from, and the page says plainly that those documents are internal contract documents not
  published with this site.

  The canonicalization detail is split by audience rather than averaged: the `graph_version`
  section gives a user the three facts that follow from the hash scope, and a subsection
  marked as contributor depth carries the pipeline a second implementation would have to
  reproduce byte for byte — the two normalizations, the array-sort rules, and why surface
  bytes are never hashed.

  Three examples run under the DOC-01 harness. `golden-vector-001` is the worked example the
  card asks for: **golden vector 001** itself — the specification's own pinned document —
  loaded, canonicalized and digested, printing the 537 canonical bytes, the digest, and the
  recompute-and-compare against the pinned value, with a walkthrough naming which rule
  produced each difference between the authored YAML and those bytes.
  `what-moves-a-graph-version` answers the question from the other side in one transcript:
  the same content authored with different habits and two snapshots taken months apart share
  one digest, while an extra effect tag and a prompt fingerprint each move it.
  `node-identity` shows the grammar working — path ids, `%2F` escaping, a synthetic LCEL
  segment beside the escaped `%25` form of a user who wrote that name literally, and the
  OpenInference attributes of IR-SPEC §5.4.

  Two of the acceptance boxes are held by machine rather than by review, in
  `tests/docs/test_ir_concept_page.py`. The worked example **is** the golden vector: its
  document literal is reconciled byte for byte against the committed
  `vector-001.authored.yaml`, the digest it checks itself against against
  `vector-001.digest`, and the canonical form and byte count in its transcript against
  `vector-001.canonical.json` — all three under `tests/ir/golden/`, so a
  golden-file event that skipped this page fails the build instead of leaving a stale
  transcript in the documentation. And where the specification set is checked out beside this
  repository, the hash-scope table is reconciled against DEC-10 **field for field in both
  directions**, so a field dropped, invented, or moved across the include/exclude line is
  caught; a companion check holds DEC-10 and its normative home in IR-SPEC §6.4 to each other,
  since the page cites both.

- **Brief D-12 is promoted from outline to a full in-repo contract, and its two contract
  specifications are stamped final** (card CLI-08; the F3 trigger is master plan §3's). The
  brief's own status note made promotion conditional on the D-08 IR models and the D-09
  result types freezing; both freezes were recorded on 2026-08-13 (IR-06, VAL-12), so the
  promotion has been eligible since and this change executes it. The record is
  `docs/governance/D-12-PROMOTION.md`, beside the two freeze records it cites.

  **Nothing in `src/` changes.** Promotion is a documentation and governance event: the five
  verbs, the report format, the diagram emitter and the exit codes are exactly what CLI-03…
  CLI-07 merged. What changes is that the documents describing them stop being amendable by
  Phase-0 cards. The record scopes that before claiming it — the vendored brief is not edited
  (WA-03/WA-11) and still reads OUTLINE; what "promoted" means here is the reading the plan
  itself fixed (a promotion record citing F3), and the record says so in as many words.

  **`CLI-SPEC.md`, `REPORT-FORMAT-SPEC.md` and `DIAGRAM-STYLE-GUIDE.md` are now FINAL**, each
  status block carrying the stamp, the date, the card and what final means: no Phase-0 card
  amends the contract further, and a later change needs its own card plus the document's own
  route — §1.6's bump table for the report format, a §7/§9 landing note for the other two.
  Editorial corrections and landing records are explicitly not amendments. **`report_format`
  is `1.1`, final** — the literal every producer and consumer in this repository already reads
  first.

  **Every open item in both Appendix Bs is closed or re-routed**, which is the obligation
  CLI-SPEC §7 wrote for this card, and each disposition lands in the item's own row as well as
  in the record, so the two cannot drift. Four are closed by the promotion (the two "stamped
  final at the promotion" items; CLI-SPEC's audit-export exposure, closed as a decision —
  the export is native JSON at `report_format` `1.1`, so a consumer reads it with no
  gebra-specific tooling and a sixth verb would widen the five-verb surface the brief fixes;
  and the `--call` UX question CLI-04 left for this card to weigh, **weighed and declined**,
  because any route that called a zero-argument attribute *because it looks like a factory*
  would make executing user code implicit — the one thing `--call`'s opt-in exists to
  prevent). `display`'s missing live-target mode is closed as a Phase-0 decision with the
  capability re-routed, on the structural ground that it would pull CLI-SPEC §0.5's tripwire
  obligation with it. The rest are re-routed to Phase-1 with their owners named, and the
  already-closed items are reaffirmed rather than reopened.

  **REPORT-FORMAT-SPEC §1.6 gained the bump rows open item OI-7 commissioned** for this card.
  The unrowed class — a documented member's *value rule* changing while the model is untouched
  — is split by direction: widening, or the same value coming to mean something else, is
  **MINOR** (the model parses either way, so the break is a misreading rather than a parse
  error); narrowing, or merely being made precise, is **none**, with the 2026-08-05
  `subject.source` correction recorded as the worked example. A value-rule change that also
  moves exit-code derivation, the finding set or strict reach stays MAJOR by the row that
  already existed. Adding the rows is not itself a bump: they classify future changes without
  making one.

  **`docs/specs/EXTENSION-SPEC.md` is the brief's last artifact-table row**, at the outline
  depth the brief asks for and no deeper: the rulings that already bind an eventual thin VS
  Code lens (D-028 clause (ii), DEC-26's thin-client-over-CLI wording, read-only, Apache-2.0,
  P2/Phase-1), the five constraints that make it thin, the six CLI surfaces it would wrap —
  all of which exist and are now contract-fixed — and eight questions a Phase-1 contract must
  settle, named and deliberately not answered. **No extension is built, designed or scheduled
  in Phase-0**, and the document opens by saying so; it lives in the repository-internal
  `docs/specs/` tree that `mkdocs.yml` excludes from the user documentation site, so no site
  reader meets a page describing an editor that does not exist (WA-12).

  Both new documents are pinned by tests rather than trusted as prose: `tests/docs/test_d12_promotion.py`
  checks that every repository path the record cites exists, that the two freeze records still
  name this card back, that each document the artifact table calls final actually carries a
  final stamp naming CLI-08, that the `1.1` the record stamps is the `1.1` the spec fixes, and
  that **every** Appendix B item is dispositioned **in both directions** — an item the specs
  carry and the record forgets is a dropped obligation, and one the record invents is a
  disposition of nothing. `tests/docs/test_extension_spec.py` holds the outline to being an
  outline: the opening denial, the P2/Phase-1 status, the absence of any extension source
  tree, the site exclusion (an edit that un-excluded `docs/specs/` turns the outline into a
  published promise and fails here), and that §3 names only verbs CLI-SPEC actually fixes.

- **The README is a working front page: an honest status table, install instructions, and a
  quickstart CI executes against the shipped wheel** (card DOC-04; SOW §1/§5/§6, D-028 via
  `docs/LICENSING.md`). The page now opens with what gebra is and the boundary it keeps,
  then a **status table** whose twelve rows each carry one of four states — `available`,
  `in development`, `out of scope for this phase`, `not in this repository` — and nothing
  claims `available` that this repository cannot answer for: `tests/docs/test_readme.py`
  gives every row a probe (the extractor's object families, the IR digest pipeline over a
  real document, the annotation surface, five implemented validators *and* eight
  not-implemented markers, the `pytest11` entry point beside the CI-gate action, the store
  and diff modules, the five registered CLI verbs) and, where the development-process
  repository is checked out beside this one, reconciles each row against the plan cards
  that produce it **in both directions** — a row may not claim more than the boards have
  delivered, nor stay behind them once they have.

  **Install instructions do not predate the wheel path.** Nothing is published, so the page
  says so and installs from a checkout; a test derives that premise from the declared
  version rather than asserting it, and refuses any index install while the version is a
  pre-release — so the day a final version is declared, the test's premise fails first and
  the install section is what has to be revisited. The **open-core statement** (D-028
  clauses (i), (iii), (v)) is present, and its wording is reconciled against
  `docs/LICENSING.md` where that record is available. Every relative link is checked to
  resolve, and no link may point at a page still carrying the DOC-01 placeholder marker
  (WA-12); the two badges that carry facts — the declared version and the tested Python
  range — are checked against `pyproject.toml`.

  **The quickstart is executed, not illustrated.** `tools/readme_quickstart.py` is a second
  documentation harness, disjoint from DOC-01's: the README marks its steps with
  `<!-- gebra-quickstart:file path=… -->` and `<!-- gebra-quickstart:console id=… exit=N -->`,
  and the harness writes the files, runs each command — split with `shlex`, leading
  `NAME=value` assignments applied, anything a shell would interpret refused rather than
  approximated — and holds its merged terminal output and exit status to the transcript the
  page shows, with a lone `...` line marking omitted output and every shown run required to
  appear contiguously and in order. The new `readme-quickstart` CI job runs it against **a
  fresh virtual environment holding only the wheel `uv build` produced** — no editable
  checkout, no dev extra, no lockfile — so a quickstart that only worked inside the
  repository fails there. Under WA-07 the harness generates a `sitecustomize.py` into that
  environment's `PYTHONPATH`, arming twelve socket entry points — connecting *and* the
  connectionless send/resolve routes a UDP query or a telemetry emitter would take —
  `StateGraph.compile`, and the whole `Runnable` invoke/stream/batch family (`BaseChatModel`
  included, so a stubbed model is unrunnable on its own account), recording each attempt
  before raising. The sweep is fail-closed in both directions: *every* command must leave the
  complete armed manifest behind unless its directive says `python=no`, and a family the
  guard could not arm is reported as a hole rather than passed over. A command may not set
  `PATH` (it would leave the environment under test) and a step may not write
  `sitecustomize.py` (it would take the guard's own slot); the guard directory goes first on
  `PYTHONPATH` so it cannot be shadowed either way.

  **The documentation harness now sweeps an example's own module.** A page may build the
  graph it shows rather than import a sample workflow — the README does, because a README a
  reader cannot reproduce is not one — and extraction unwraps a node to the bare callable, so
  the armed `invoke` family never sees a call on such a body. Pages that define a graph
  therefore arm their own node bodies (record into `TRIPPED`, then raise), and
  `tools/docs_examples.py`'s trailer sweeps `__main__` beside `tests/sample_workflows/` so a
  call a `try` block swallowed is still reported. Two tests hold the rule: one refuses an
  example that registers a node it defined without keeping a ledger, and one fires the
  README example's own body inside a swallowing `try` and requires the sweep to name it.

- **The compatibility posture is finalized — the tested matrix is frozen (F2)** (card
  GOV-08; VERSION-COMPAT §1/§4/§5, gate G7). The `compat-cell-{1,2,3}`/`compat-test`
  extras' substrate pins are frozen citing green drift-suite CI run 33336160085 — the
  CANDIDATE marker they carried since GOV-04 is gone — and the freeze-time pin lock
  closes the fresh-resolution exposure the G6 sign-off recorded: every pip-installing CI
  job (the 12 matrix cells, the DoD job, `pip-editable`, `docs`, and the `--pre` cell's
  dev half) now resolves under the new `tools/matrix-constraints.txt`, generated from
  the committed `uv.lock` by `tools/matrix_constraints.py` (`--check` runs as a test in
  every cell and refuses a lock/constraints skew; `--write` regenerates). The
  constraints are agreement-gated: distributions the cells pin divergently are never
  constrained — the extras remain the substrate's single source of truth — while family
  members every cell pins identically (pydantic, langchain-protocol today) are held to
  exactly that agreed version. The `--pre` cell's substrate resolve still reads the
  day's index (that early warning is the point of the cell, and its red now attributes
  to the substrate rather than to a dev tool — at the recorded cost that a prerelease
  *transitive* under stable named packages, the PD-030 §C4 arrival mode, now reaches
  the cell only via a named-package upgrade), and the build job's clean-venv wheel
  smoke stays a user-shaped fresh install by design.

  **The WA-05 golden-lifecycle guard is CI-enforced**, ending the review-only interim:
  the new `golden-guard` job (`tools/golden_guard.py`, stdlib-only, no bypass flag)
  fails any commit whose diff touches `tests/extraction/golden/`,
  `tests/version_drift/golden/` or `tests/ir/golden/` without a well-formed
  `Golden-Justification:` trailer carrying one of WA-05's two justification kinds
  (`drift-run=<run id>` or `DEC-<n> ir_version=<x.y>`) — judged per commit, with merge
  commits held to their combined diff so a merge resolution cannot smuggle a golden
  change past the constituent commits' trailers.

  **The post-phase watch is wired**: CI now also runs weekly (`schedule`) and on demand
  (`workflow_dispatch`), so the matrix, the `--pre` early-warning cell and the
  drift-issue automation keep observing the index when pushes stop arriving. The
  operating procedures — triage, ceiling extension, cap, the 2.0 watch, pin-lock
  maintenance — are the new `docs/governance/VERSION-COMPAT-RUNBOOK.md`.

- **The tag-triggered release workflow** (card GOV-03; SOW §5, the PD-036/GOV-D4
  destination ruling). Pushing a `v*` tag now produces built and validated distributions
  with no manual assembly: `.github/workflows/release.yml` gates the tag through the new
  `tools/release_gate.py` (stdlib-only, tested), builds wheel + sdist from the tagged
  commit (`uv build`), validates metadata (`twine check --strict`), verifies the artifacts
  are exactly one wheel + one sdist named for exactly the gated version, re-checks
  `py.typed`, installs the wheel into a clean environment against the gated version, and
  uploads the artifacts and extracted release notes to the run (90-day retention).

  The gate is the release policy held mechanically: tags parse inside a three-shape
  grammar — `vX.Y.Z.devN` dev cuts, `vX.Y.ZaN`/`vX.Y.ZbN`/`vX.Y.ZrcN` candidates, bare
  `vX.Y.Z` final — and must equal `v` + `[project].version` byte for byte; a final tag
  additionally requires its dated changelog section, whose body ships as the run's notes
  (dev/rc cuts ship `## [Unreleased]`). The publish leg (`publish-pypi`) targets PyPI via
  trusted publishing — OIDC under the `pypi` deployment environment with `id-token: write`
  and no stored credential of any kind, a fact `tests/test_release_wiring.py` pins along
  with the rest of the wiring — and is triple-gated to the launch: the gate emits
  `publish=true` only for the final form (which no Phase-0 tag carries), the ref must be a
  tag, and the event must be the tag push itself, so during Phase-0 every run stops at
  built-and-validated artifacts (PD-036) and a `workflow_dispatch` rehearsal can never
  publish, whatever ref it is issued on. CI's `build` job now runs the gate in
  dry-run mode plus the same pinned `twine check --strict` on every push, so the tree
  stays release-ready between cuts. Procedure documented in CONTRIBUTING.md ("Releases").

- **The concept page "What gebra checks"** (card DOC-02; PROPERTY-CATALOG-SPEC §0.1/§0.2,
  SOW §6). `docs/concepts/what-gebra-checks.md` is the first written page of the Concepts
  section: what the object under test is, the three claim classes, the severity ladder and
  what each grade does to the gate, the exit codes `0`/`1`/`2`, strict mode in both its bare
  and per-property forms, the five properties this release implements, and — the section the
  page exists for — what a finding does *and does not* claim. It is labelled **spec-derived**
  at the top: the claim-class, severity and exit-code tables are transcribed from the frozen
  specification rather than paraphrased, every statement names the section it came from, and
  the page says plainly that the specification set is an internal contract document that is
  not published with this site, so a reader knows what the section numbers are for.

  Two of its claims are not transcribed but executed. `severity-and-the-gate` verifies the
  five seeded-defect variants of the travel-booking agent and prints, for each, the finding's
  condition ID, severity and claim class beside the gate that follows from it — all three
  severities and all three claim classes in one transcript, with the two FATAL rows leaving
  the run ineligible for a snapshot, the two ERROR rows failing the gate while staying
  eligible for one, and the WARNING row passing with notes at exit `0`.
  `strict-changes-the-gate` runs that WARNING case twice, default and
  `--gebra-strict=determinism-replay`, to show the exit code moving from `0` to `1` while the
  record stays `severity: warning`, `claim_class: heuristic` — promotion changes the gate,
  never the record. Both run under the DOC-01 harness, so the transcripts are what the code
  printed rather than what the prose asserts.

  Two of the tables are held to the specification by machine rather than by review.
  `tests/docs/test_docs_site.py` reconciles the claim-class, severity and exit-code tables
  against the vendored property catalog **cell for cell** where the specification repository
  is checked out beside this one, with the single divergence — a pointer to a vault note no
  reader of this site can follow — declared as a named omission whose text is itself asserted
  against the spec, so a stale exemption cannot quietly license a real drift. A paraphrase
  that softened "Advisory lint; no proof claim." to "Advisory lint." fails the check.

  The page's examples import the seeded-defect module, so `tests/sample_workflows/
  travel_booking_defects.py` now binds `TRIPPED` under its own name — the *same list object*
  its bodies already record into, not a second ledger. Without it the harness's fail-closed
  sweep reads that module as keeping no ledger and refuses the example, which is the correct
  refusal: a sweep cannot tell "records elsewhere" from "records nowhere". A third
  parametrised control fires a defect twin's body inside a real example run and asserts the
  sweep reports it under this module's name, so the new leg is a tripwire that has been
  tripped rather than one that has only been added, and a second test pins the re-export to
  the *identity* of the family ledger — a rebinding rather than an in-place clear would leave
  the sweep reading a list nothing writes to, which is the silent vacuity it exists to
  refuse. `tests/docs/test_docs_site.py` also gained the landed-page bookkeeping the skeleton
  needs as pages get written: a page moves out of the placeholder set in the same change that
  drops its marker, checked in both directions.

- **The documentation site and the executable-examples harness** (card DOC-01; SOW §7,
  WA-07/WA-12). `mkdocs.yml` builds the user documentation from `docs/`, and a new `docs`
  CI job runs `mkdocs build --strict` — nav omissions, links resolving to nothing and
  missing anchors are failures, so the skeleton cannot rot quietly. The site is the six
  sections a reader navigates (Concepts, Tutorials, Validators, Guides, Reference,
  Contributing) with a page reserved for every planned one; all but two are **placeholders**
  that say so, describe no behaviour, and carry a machine-readable marker. The
  repository-internal contract documents that share the `docs/` tree — `docs/specs/`,
  `docs/governance/`, `docs/ci/` — are excluded from the site by name and are neither
  published nor shadowed by it; `tests/docs/test_docs_site.py` holds the exclusion list
  equal to the trees on disk in both directions. The toolchain is one pinned distribution in
  `docs/requirements.txt` rather than a project extra, so it stays out of `uv.lock` and out
  of all thirteen compatibility cells.

  The second half is `tools/docs_examples.py`, through which every later page's examples
  execute: a page marks a fenced block with `<!-- gebra:example id=… -->` (and, optionally,
  `<!-- gebra:output id=… -->`), and the harness runs *those bytes* in a child interpreter
  and holds the printed output to what the page shows. There is no second copy of the code
  to drift from the prose, and no "runs without error" mode — an example declaring no output
  must print nothing, so every example's stdout is pinned. Malformed markup is an error
  rather than a skip, because a typo that silently removed an example from CI would leave
  "examples executed verbatim" enforcing nothing. WA-07 is per example and has no
  per-page opt-out: name resolution and connecting raise from the child's first line,
  `StateGraph.compile` and every `Runnable.invoke`/`stream`/`batch` in the class tree raise
  before the page's code runs (compiling is not the only route to running something), socket
  construction raises once the page's own code begins, and the sample graphs' node bodies
  record the call in their module ledger before raising, so a swallowed sentinel still
  fails. That sweep is fail-closed — a sample workflow keeping no ledger is reported as
  unledgered and fails the example, because "nothing was recorded" must not read the same as
  "nothing ran"; `tests/sample_workflows/sentinel_graph.py` gained the ledger its family had
  been missing, recorded by `SentinelExecutedError` itself so every raise site in it and in
  the five modules reusing that class is covered at once. The child inherits an environment
  allowlist rather than the parent's, so a provider key or a tracing switch never reaches an
  example, and it reports its attempt list, ledger and unledgered set — any of the three
  non-empty fails the example. Every raiser is fired by a control
  probe inside the run that made the claim. Examples run from a temporary working directory,
  so one that writes a `.gebra/` store leaves the tree untouched. Both surfaces are wired:
  each discovered example is its own pytest item (so they run in every cell), and the `docs`
  job runs `python tools/docs_examples.py --report` as the counted report. The demonstration
  is `docs/contributing/executable-examples.md` — extract → verify → snapshot over the
  sentinel graph, executed and output-pinned like any other example.

- **The coverage gate** (card TE-12; briefs D-09 Deliverable 6 / D-10 Deliverable 8,
  SOW §2's supporting acceptance facts). `tools/coverage_gate.py` holds three surfaces
  — `gebra.verify`, `gebra.testing` and the pytest plugin — each **strictly above 80%**,
  aggregated per scope rather than as one project total, so a thin surface can no longer
  hide behind a healthy package average. CI runs it in the `test-locked` job after the
  suite; a scope at or below the floor exits 1 naming the scope and its mandate, and a
  report the gate cannot score honestly (missing, unreadable, measured without branch
  coverage, or matching no file for a scope) exits 2 rather than passing vacuously. There
  is no threshold flag and no bypass. The measurement mode changed with it, and the change
  is load-bearing: the job now measures with `coverage run -m pytest` instead of `pytest
  --cov`, because the plugin is a `pytest11` entry point whose module body runs during
  plugin loading — before pytest-cov starts — which recorded 161 module-level statements
  as never executed and cost the plugin scope 18.9 points of purely artificial miss.
  The gate detects a report measured the old way and refuses it instead of reporting the
  artifact as a regression. Exemptions are now policy rather than convention: structural
  exclusions stay in `[tool.coverage.report] exclude_also`, and a per-line `# pragma: no
  cover` inside a gated scope must carry its reason on the same line or the gate rejects
  it — the discipline the honest-claims lint already applies to its allow-pragma. The
  pragma is recognised by coverage.py's own default pattern rather than by one spelling, so
  every form coverage.py honours (`# pragma:no cover`, `# PRAGMA: NO COVER`) needs a reason
  too, and a machine directive trailing the pragma (`# noqa: …`) does not count as one. The
  policy, the local reproduction recipe and the honest boundary ("a floor under the test
  suite's reach, not a statement about the code's behaviour") are in
  `docs/governance/coverage-gate.md`, with CONTRIBUTING pointing at it. The job's coverage
  artifact is now `coverage-reports` (both `coverage.xml` and the `coverage.json` the gate
  reads); no dependency was added — `coverage` already came with the `dev` extra.

- **The CI-gate GitHub Action** (card TE-13; brief D-10 In-Scope 6/W12). A reusable
  composite action, `.github/actions/gebra-gate`, wraps the pytest plugin as a CI
  gate: one pytest invocation built from typed inputs (`tests`, `select`, `skip`,
  `pytest-args`), the `report-only` → `gate` → `strict` rollout ladder as a one-word
  `mode` switch (strict in both its bare and per-property forms via
  `strict-properties`), the run's closing `gebra` section appended to the step
  summary, one workflow annotation per run, and two step outputs (`exit-code`,
  `outcome`). The exit translation is deliberately asymmetric: `report-only` forgives
  test failures and nothing else — an interrupted, erroring, or empty run is red under
  every mode, so a gate that checked nothing can never pass. The composite is fully
  local (no `uses:` steps; a stdlib-only typed driver, `gate.py`, receives inputs as
  environment variables, so no input value is ever spliced into shell text — both
  posture points test-pinned), and the plugin stays the single authority over
  property-slug vocabulary: an unknown slug is the plugin's own configure-time
  refusal, surfaced as `outcome: error`. The repository's own DoD scenario job now
  issues its one pytest invocation through the action in default `gate` mode — the
  executed reference consumer, with the effective command unchanged. Rollout guidance
  for adopters is `docs/ci/github-action.md`, pinned to the action's manifest and to
  the workflow's own step by `tests/action/`.

- **The DEC-16 gap-fixture extension: the vendored corpus grows 60 → 71** (card TE-14;
  DEC-16/PD-013 authorization; vault `Gebra-Tech/initial-documents@e6ea366`, re-vendored
  with the provenance manifest and PROVENANCE rows in the same landing). Eleven
  R-05-authorized fixtures close the wedge-five coverage gaps the frozen catalog names in
  its own words, each matching its registered validator by §0.3 model equality on arrival:
  the P-08 top-up to the ≥3 pass + ≥3 fail house minimum (the §8.7 vacuous pass with empty
  `claims` and no caveat; the tutorial-§7 `{seed}`-object-with-`temperature`-absent shape),
  the P-01 condition-(iii) orphan negative under DEC-11's Reading A (primary plus its two
  intrinsic same-property cascades), the P-04 cycle-entry pair pinning the A8 T3
  SCC-collapse boundary (entry-at-writer passes, entry-at-reader fails with both
  DEC-11-kept diagnostics naming the in-cycle writer), the P-02 quartet (the unwitnessed
  self-loop exercising the surviving-self-loop SCC branch; the (b)-only pass whose
  WARNING-grade `scc-covered-only-by-recursion-limit` note, `blanket_only: true` location
  and blanket-path certificate the fidelity matrix had recorded as predictions — now the
  strict witness-note promotion's first corpus subject; the 20-cycle census-cap overflow
  carrying the corpus's first `variant` declaration and the bare `cycle-census-capped`
  note; the acyclic empty-inventory vacuous pass), and the two P-06 negatives DEC-13 left
  open (the corpus's first `retry_policy` declaration — a retry region with no cycle and
  no anchor — and the dangling compensation hook recorded through the
  `dangling_compensation_hook` evidence field, registry unchanged). Corpus counts, floors
  (`CORPUS_FLOOR` 71, per-directory `DIRECTORY_MINIMUMS`, `MIN_FIXTURES`), the fidelity
  matrix §5 cells and prose, the DEC-17 audit's V-10/V-13 verifications, the §3
  guard-recognizer tables (55 corpus guards, 12 recognized, the first R1-rejected
  ternaries) and every corpus-count pin across the suite move with it. Two catalog-named
  cases remain the recorded DEC-16 deferrals, not silently omitted: P-02's
  `recursion-limit-without-justification` note-only case and P-08's `deterministic: false`
  explicit disclaimer.

- **The CLI integration suite, and the render sign-off it records** (card CLI-07;
  CLI-SPEC §7; brief D-12's "subprocess tests against the fixture corpus" row). The five
  verbs are now exercised at the process boundary: `tests/cli/test_integration_flow.py`
  drives the SD-08 travel-booking evolution through real child processes of the shipped
  entry points — `verify` over the live definition and a stored version, the six clean
  stages recording under SD-08's own labels, the witness-removal stage's §0.2 FATAL
  refusal, stored-span and stored-versus-live diffs with their S/F/E classes, `history`
  over the live store with `--format json` byte-equal to the engine's `dump_lineage`, and
  `display` plain and overlaid with a report the flow's own `verify --output` wrote — with
  nine byte-compared goldens (`tool.version` normalized and nothing else);
  `tests/cli/test_integration_matrix.py` re-observes the §3.2 exit-code table per verb
  (at least one exit-2 per reachable §2.6 stage, the registry-dependent `dispatch` row in
  process by stated decision), the §3.3 strict forms, §3.5 format invariance, Appendix-A
  blank-cell refusals, §5.1 styled/plain equality on a real pipe, and the console script
  answering byte-identically to `python -m gebra.cli`;
  `tests/cli/test_integration_corpus.py` holds CLI-SPEC §0.1's presentation-only boundary
  as an equality over every corpus IR (exit code and JSON artifact equal to the library's
  own run, a SARIF representative per corpus directory schema-validated), and every stream
  the suite captures is swept against the TE-15 banned-phrase list. The "every
  witness/failure variant renders cleanly" sign-off owed to the VAL track is recorded as
  `docs/governance/RENDER-SIGNOFF.md` — the record VALIDATOR-API-FREEZE.md §3 defers to
  CLI-07 by name — pinned to its cited evidence by `tests/docs/test_render_signoff.py`.
- **The Phase-0 DoD scenario — five seeded defects, the end-to-end harness, and its
  dedicated CI job** (card SD-09; SOW §2 criterion 1; PD-006 R1/R2/R5; PD-047 mitigation).
  Five builder-level seeded-defect variants of the travel-booking agent
  (`tests/sample_workflows/travel_booking_defects.py`) with their expectations recorded
  beside them: a witness-stripped booking cycle (P-02 FATAL
  `cycle-without-termination-witness` on the five-node SCC), an unprotected
  irreversible/billable `book_flight` inside the structural retry region (P-06 ERROR
  `unprotected-effect-in-retry-region`), a seed-only determinism claim on the LLM-backed
  classifier (P-08 WARNING `deterministic-llm-temperature-unpinned`, gated exit 1 under the
  `determinism-replay` per-property promotion while the record stays warning/heuristic), an
  `express` label that skips both bookings (P-04 FATAL `read-key-never-written-on-path` at
  `(notify_traveler, itinerary)`), and a live `Send` fan-out whose billable worker is
  unprotected in the send-extended retry region (P-06 ERROR with `fanout: send` evidence —
  the mixed/09 reference pattern as a live graph, RATIFIED conditions only). `tests/dod/`
  runs the whole PD-006 R5 scenario — extract → verify → snapshot → evolve → diff → report
  — over one store: the healthy agent clean through the pytest plugin, every catch asserted
  by property + condition ID + locus + gate and negative-tested (the checker refuses a
  report the defect is absent from, and defects 2/5 are held to distinct loci), the
  evolution sequence recorded through the measured eligibility boundary, per-version audit
  exports conforming to the §6 snapshot profile, and — the PD-047 mitigation, documented in
  `docs/governance/DOD-SCENARIO.md` — a `reports/lineage.json` lineage document written
  beside the per-version reports, so the store's audit files answer "what changed" without
  a `gebra` installation. The dedicated `dod` CI job runs `pytest tests/dod
  tests/evolution` on the designated blocking cell (py3.13 / cell 3) with
  `timeout-minutes: 5` — the R5 budget made enforcing — and the suite reports the
  non-gating "gebra-work seconds" sub-metric per leg in the job's step summary.
- **`gebra display` — the fifth CLI verb, with its style contract** (card CLI-06;
  CLI-SPEC §4.4; PD-034). `gebra display <ir.yaml | V.S.F.E label>` renders a workflow
  definition as Mermaid text, emitted **directly from the IR** by the new `gebra.display`
  package (PD-034's ratified strategy: no `get_graph()`/`draw_mermaid()` dependency
  anywhere on the path) — the sentinel-augmented, label-expanded multigraph the validators
  anchor findings to, with unresolved references drawn as dashed phantom vertices rather
  than silently dropped. `--report run.json` (a `gebra verify --format json` artifact)
  paints the report's findings onto the drawing: severity-colored node fills and edge
  strokes, `[Fn]` markers, and a rendered legend carrying each finding's severity, claim
  class, condition ID and REPORT-FORMAT-SPEC §4.5 anchor phrase — accepted only after the
  §1.6 `report_format`-first read and the §4.4 provenance check (the report's recorded
  `subject.graph_version` must equal the displayed IR's own digest). The rules the diagram
  follows are `docs/specs/DIAGRAM-STYLE-GUIDE.md`, a new repo-authored contract artifact
  (the brief D-12 deliverable resolving OQ-12-02's overlay design), machine-pinned to the
  emitter by `tests/docs/test_diagram_style_guide.py`; emissions are parse-checked against
  the guide's licensed Mermaid subset by the new `tools/mermaid_check.py` across the whole
  corpus (60 fixtures, 67 IRs, plain and overlaid). `display` has no live-target mode: an
  import-shaped target is a usage error refused before any import happens (CLI-SPEC §4.4,
  OI-5), held in the never-invokes suite on `sys.modules` itself and in the
  substrate-blocked guarded child. An `ir_version` 1.1 `dynamic`-bearing document is
  declined exactly as `verify()` declines it — the diagram representation of a headless
  router edge lands with the kind's consumer-side semantics, not by improvisation.
- **The travel-booking evolution scenario — brief D-11's W9 sequence as a regression suite**
  (card SD-08; PD-006 R4 / PHASE-0-DOD-CHECKLIST §S2; SOW §2 criterion 1 context). Eight
  builder-level versions of the TE-05 travel-booking agent
  (`tests/sample_workflows/travel_booking_evolution.py`) covering D-11's three
  safe-extension shapes — a new optional Σ key, a new wired contracted node, a new guarded
  edge — and the three canonical breaking cases, with the read-key case in both spellings:
  removal *and* retype, termination-witness removal (the form-(c) `variant` carrier), and
  effect-class escalation into the P-06 trigger set. The expected V.S.F.E label and bump
  class per stage are recorded beside the builders (`EVOLUTION`), and `tests/evolution/`
  holds the engines to that record: recording the sequence assigns exactly the expected
  labels with byte-identical stores across independent runs; every one of the twenty-eight
  version pairs derives exactly the expected S/F/E classes in both directions, the
  deferred-P-12 marker on every diff and each step's delta content pinned by name (which
  key, which node, which slot); every snapshot reloads to the IR it was made from; and the
  eligibility boundary SD-09's DoD pipeline inherits is measured rather than assumed —
  v1–v6 verify clean and snapshot-eligible (P-04 skips a read of a key outside Σ, whose
  membership is the non-wedge P-03's finding, so the read-key pairs are graded only by
  the deferred P-12's structural classes), while v7–v8 carry the catalog's FATAL
  `cycle-without-termination-witness`, so the sequence stores all eight only through the
  recorder's documented handed-none-records posture. Classification is structural
  S/F/E only throughout; no output makes a safe/breaking claim (SOW §8; PD-006 R4).
- **Version-gap issue automation — the drift suite's failure handling wired end to end**
  (card GOV-07; VERSION-COMPAT §3–§4; SOW §2 criterion 4). Every matrix cell now writes
  a machine-readable drift report at the end of its pytest run
  (`tests/version_drift/conftest.py`, when CI sets `GEBRA_DRIFT_REPORT_FILE`): one
  context line naming the cell, Python and substrate pair, one stable
  `DRIFT-HARD-FAILURE` line per failed or errored drift test — now also emitted as a
  terminal section and, under Actions, an `::error` annotation each — plus the existing
  soft-divergence and review-proposal lines verbatim. Each cell uploads its report, and
  the new `drift-issues` CI job aggregates all thirteen once the matrix finishes,
  driving `tools/drift_issues.py` (new; stdlib-only): at most one open *version-gap*
  issue per frozen substrate cell — a hard failure blocks its cell AND lands in the
  issue, a soft-only divergence keeps its cell green and still lands in the issue — and
  the `--pre` cell's signals (or its red pytest gate, recorded in the artifact) open a
  *supported-range-review* issue instead, carrying the §5 R-06 routing. Issues dedup by
  a fingerprint marker: unchanged signals add nothing on later runs, changed signals
  land as comments, and an automation failure turns the job red rather than passing
  silently. A dry run (`--reports` without `--apply`) prints every payload offline; the
  tests drive the API flows through fake transports only (WA-07). The owner-triggered
  `drift-issue-drill` workflow demonstrates the live chain on demand — one golden byte
  flipped in the runner's checkout, the suite goes red, and real `[drill]`-labeled
  issues open from the real report (safe to close after inspection).
- **The three store-facing CLI verbs: `gebra snapshot`, `gebra diff`, `gebra history`**
  (card CLI-05; CLI-SPEC §4.2, §4.3, §4.5; PD-033). Four of the five verbs now exist —
  `display` remains CLI-06's. `gebra snapshot` records a V.S.F.E-versioned snapshot of an
  IR document or an import reference: one resolution serves both the eligibility
  `verify()` run and the write, PROPERTY-CATALOG-SPEC §0.2's recording rule is applied by
  the SD-03 engine off `gate.snapshot_eligible` (exit `1` with the FATAL findings rendered
  when it refuses; no bypass flag exists), an unchanged definition is a stated no-op at
  the label the store already holds, and `--quiet` writes the recorded label or nothing.
  `gebra diff BEFORE AFTER` renders the structural delta exactly as the engine returns
  it — both anchors (a stored side keeps its V.S.F.E label), the topology/contract/state
  deltas with contract values in canonical JSON, the `regrouped` flag, and the S/F/E bump
  class — with the deferred-P-12 marker rendered as *not checked* on every outcome: no
  diff is labelled safe or breaking, and `--exit-code` is an opt-in difference signal
  carrying no such claim. `gebra history` lists a store as PD-033's oldest-first table
  (index, version, digest prefix, created-at, a current-pointer marker, and a per-row
  step summary with an explicit `n/a` and a distinct marker for a counter that
  decreased); `--since`/`--until`/`--limit` pass through to `gebra.lineage.lineage`
  unchanged, `--reverse` is display-only, and `--format json` writes `dump_lineage`'s
  byte-stable projection verbatim. Never-invokes tripwires for the two new live-target
  paths (snapshot; diff with an import-reference side, the mixed case included) land in
  the same change, and every subcommand is golden-tested against a prepared store.
- **`gebra.snapshot.record_document`** (same card): the recording policy over a
  serialized IR document — the `gebra snapshot --ir` path, which has no extraction
  envelope to hand `record()`. Same label policy, same §0.2 eligibility application, same
  ir 1.1 decline; the provenance states what a document recording honestly knows (the
  caller's reference, the recording build's version, no sidecar).

- **The version-drift suite completed: tests 7–12** (card GOV-06; VERSION-COMPAT §3).
  `tests/version_drift/` now carries the full twelve-test §3 inventory. The six new tests
  cover the jsonschema getters (named-key document golden beside the core-IR golden; the
  full rendered dict is the row's designated *soft* half, recorded per release line), the
  `context_schema`/`config_schema` constructor surface (the legacy spelling must still
  deprecation-warn and auto-route — both spellings are held to one golden), the per-key
  channel objects behind Σ (`BinaryOperatorAggregate`/`LastValue` classes,
  `ValueType`/`UpdateType`, the recorded member sets), the 1.2-era additive `add_node`
  kwargs (`timeout=`/`error_handler=` round-trip into the node spec and
  `node_error_handler_map` on the line that has them, with the pre-1.2 fields held
  undisturbed against a cross-cell plain-twin golden; the 1.0/1.1 builders *swallow* both
  kwargs, so presence-gating — never try/except — decides which arm runs), LCEL fragment
  identity (drawn names + topology as a document golden, raw uuid-per-call ids asserted
  disjoint across draws and absent from the extracted ledger-§5 synthetic ids, double
  extraction byte-identical), and the compiled P-13 carriers (`runtime.interrupts` /
  `runtime.checkpointer` against a golden — the one registry fixture handed to
  `extract()` compiled). Special §3 semantics land with them: the row-9 DeltaChannel
  variant is `xfail(strict=False)` on every cell (beta never blocks; the marker itself is
  integrity-tested), and the row-4/row-8 failure branches now **block and route**: a
  drawable-only divergence records a templated `get-graph-demotion` review proposal, an
  observed `config_schema` removal records the 2.0-ceiling `major-version-review`
  proposal — recorded (with its optional `GEBRA_DRIFT_REVIEW_DIR` file drop and
  run-summary append) *before* the blocking assertion fires, then emitted at end of run as
  a terminal-summary section, a stable `DRIFT-REVIEW-PROPOSAL` line (the version-gap
  automation seam) and a CI annotation; both branches are dry-run-proven by driving the
  real tests to failure in
  `tests/version_drift/test_review.py`. `tools/drift_goldens.py` gains the two new
  document goldens; `tests/substrate.py` gains the `HAS_NODE_TIMEOUT` and
  `HAS_DELTA_CHANNEL` predicates. Verified locally on all three substrate cells across
  four CPython versions (seven combinations), goldens byte-identical on every run.

- **The version-drift suite, tests 1–6** (card GOV-05; VERSION-COMPAT §3). A new
  `tests/version_drift/` package runs the first six drift-detection conformance tests on
  every compatibility-matrix cell (it rides `pytest`, so all 13 cells exercise it against
  their own pinned substrates). Each test carries the §3 row's three parts: hard
  surface-shape preconditions asserted directly on the substrate (`StateNodeSpec` field
  floor, `BranchSpec` path/ends shape, `edges`/`waiting_edges` join classification, the
  `get_graph(xray=True)` drawing, `Send.node`/`.arg`, the six `RetryPolicy` fields), a hard
  golden compare of the extracted core IR (canonical bytes byte-identical + `graph_version`
  string-equal against `tests/version_drift/golden/`, taken at the locked substrate and
  required to hold byte-identically on every frozen cell — verified locally on all three
  substrate cells across four CPython versions), and a paired soft exact-set assertion
  against per-release-line surface inventories (`tests/version_drift/inventory.py`) — a
  soft-only divergence keeps the cell green and is emitted as a CI `::warning` annotation
  plus a stable machine-readable `DRIFT-SOFT-DIVERGENCE` line at the end of the run, never
  only a log entry. Test 4 additionally pins the drawable graph (node/edge counts +
  per-edge conditional flags, ledger-§5 path-id keyed) and holds it equal to the
  builder-derived IR modulo the per-level `__start__`/`__end__` pseudo-nodes and the xray
  subgraph expansion. Goldens follow the WA-05 lifecycle (`golden/README.md`); regenerate
  with the new `tools/drift_goldens.py --check|--write`, which double-takes every case and
  refuses to pin an unstable extraction. No drift fixture carries a chat model, a `bind()`
  wrapper, or a langgraph-1.2-only builder API — the composition rule that lets one byte
  golden hold across the whole matrix.

- **The `gebra` command line, with its first verb: `gebra verify`** (card CLI-04; CLI-SPEC
  §4.1). The package now declares one console script — `gebra = "gebra.cli:main"`, on `typer`
  per brief D-12, with `python -m gebra.cli` naming the same function — carrying the
  application level (`--version`, `--help`, exit-code discipline: usage errors `2`, SIGINT
  `130`, a crash `2` with the traceback and an invitation to file it, never a clean run) and
  the `verify` verb over all three CLI-SPEC §2 input modes: a serialized IR document, a stored
  snapshot version, and a live import target.
  - **Subject resolution is §2.2's grammar in its normative order** (V.S.F.E label → IR
    suffix → import reference), with the explicit `--ir`/`--import`/`--snapshot` selectors,
    `--store` for the snapshot store (default `./.gebra`, no upward search), and every
    resolution failure reported as the §2.6 tool error it is — exit `2`, the stage named
    (`input`/`extraction`/`ir-validation`), a stderr diagnostic stating that no verdict was
    reached, and the tool-error run report as the stdout artifact on whichever `--format` was
    selected. An ir 1.1 document is `verify()`'s own DEC-28 refusal, carried through unchanged.
  - **The never-invokes boundary of §2.4, exactly**: resolving `module:attribute` imports the
    module (the user's own act), reads the attribute, and refuses anything that is not already
    a workflow object — nothing is called, no signature is probed, and
    `gebra verify pkg:main` cannot start an application by accident. `--call` is the one
    opt-in that executes user code: one call, no arguments. The extractor (and with it
    langgraph) is imported only on this path — verifying an IR document or a snapshot reaches
    no substrate import at all, held by a guarded interpreter in
    `tests/cli/test_never_invokes.py` alongside the CLI-SPEC §0.5 item 3 sentinel tripwires
    (`tests/sample_workflows/sentinel_cli.py`) and a strong-form socket/compile child.
  - **Exit codes are the report's own** (§3.1/§3.2): the verb returns `gate.exit_code`
    unchanged — `0` pass (WARNING-grade notes included), `1` fail or strict promotion, `2`
    tool error — and `--format`/`--output`/`--color` never move it (§3.5).
  - **Strict mode in both spellings** (§3.3): bare `--strict` promotes every WARNING,
    `--strict=<slug>[,…]` the named properties'; `--gebra-strict` is an exact alias and both
    spellings show in `--help`. The flag is read off the raw argument list before parsing, so
    a bare `--strict` never swallows the target; giving the flag twice, an empty value, or an
    unrecognized slug is a usage error with a did-you-mean over the thirteen catalog slugs.
  - **Reports on the three §4.1 surfaces** through the CLI-03 rendering engine: `human` (the
    no-flag default), `json` (the lossless run report), `sarif` (the findings-only
    projection). `--output`/`-o` writes the artifact to a file (machine formats gain the §1.5
    trailing newline); stdout carries the artifact and nothing else, stderr the diagnostics —
    extraction warnings render there in emission order, never dropped, with §5.4's
    did-you-mean attached to an `annotation-unknown-node` record.
  - **Usage errors report everything at once** (§5.3): unknown flags (with suggestions from
    the verb's own flag set), selector conflicts, mode-restricted flags (`--sidecar`/`--call`
    outside an import subject), and strict-grammar problems arrive as one diagnostic; a usage
    error emits no run report on any format. Typer's shell-completion options are disabled
    (CLI-SPEC Appendix B OI-7, resolved).
  - Golden-tested end to end: one passing and one failing corpus fixture on all three
    surfaces (`tests/cli/goldens/`, `tool.version` normalized and nothing else), within a
    117-test suite across the shell, the strict reading, resolution, the verb, and the WA-07
    tripwires.
  - The declared `typer` floor rises `>=0.12` → `>=0.27`: `gebra.cli` imports the parser
    exceptions from `typer._click`, the click fork typer now vendors instead of depending on
    `click`, and an older typer has no such module — the floor states what the code needs.

- **The round-trip drift suite — designated corpus fixtures against live extractor output**
  (card TE-11; brief D-10 In-Scope 5 / Deliverable 6, and the risk row it answers: *hand-written
  fixtures drift from what `gebra.extract()` actually emits — golden tests pass against an IR no
  one produces*). `tests/drift/` pairs **sixteen vendored fixtures with sixteen mini LangGraph
  builder scripts** (seventeen pairs — one evolution fixture carries two IR blocks, so its one
  script has two factories), builds each graph live under the pinned substrate, extracts it, and
  compares the result against the fixture's own `ir:` block. No user-facing API changed; this is
  test infrastructure, and it runs inside the existing `test-locked` job and every version-matrix
  cell because `testpaths = ["tests"]` already covers it.
  - **The comparison is IR-SPEC §1.2's extractor-conformance operation with a fixture in the
    golden's place**: canonical bytes byte-identical **and** `graph_version` string-equal.
    Model equality would have failed every pair on declaration order alone — a builder yields
    its nodes and edges in §6 canonical order and a fixture is authored in reading order — and
    would have said nothing about content. A structural diff over the two canonical JSON
    documents is computed only to *render* a failure; the verdict is the bytes, and the suite
    substitutes one byte at every position of a green pair's canonical form to hold itself to
    that.
  - **The set is drawn from the fixtures whose every edge is `normal` or `send`, and the reason
    is recorded rather than glossed.** Extraction fills a *conditional* edge's `condition` slot
    with the declared branch name, and INTROSPECTION-SPEC §3's own row anticipates the
    divergence ("authored IRs may carry richer declared expressions in the same slot"), which is
    what every conditional fixture in the corpus does. `send` edges are **not** excluded: §6's
    `StateNodeSpec.ends` surface — `destinations=` on a `Send`-hinted node — has no `BranchSpec`
    behind it and so emits no `condition`, which is the shape the corpus's send fixtures
    declare, and one of them is designated. The cost is stated: `termination-witness` and
    `retry-coherence` have **no pair**, because every fixture in both is conditional. A real gap
    in this suite, on the card, not hidden by a different denominator.
  - **One corpus↔extractor divergence was found, and it is logged rather than edited away.**
    The corpus writes `reducer: operator.add`; extraction writes `_operator.add`, because
    `operator.add.__module__` *is* `_operator` and PD-021 D3 spells a reducer as Python carries
    it. Both sides are settled elsewhere — the extractor spelling is pinned in three EX-14
    conformance goldens under the WA-05 lifecycle at a signed gate, and the corpus is
    R-05-owned and vendored read-only under WA-04 — so the three affected pairs stay in the
    registry carrying the exact difference, and the suite fails if it widens *or* if it
    quietly goes away; the question is **deferred, not declined**, routed to TE-14 as the next
    card that opens the vault-first fixture flow. What it costs today: no validator reads a
    reducer's name (P-09 reads presence and absence), so no verdict moves — what differs is
    `graph_version`, and `gebra.diff`, whose `StateFacet.reducer_changed` compares the strings.
  - **Fourteen pairs round-trip byte-identically**, and they also agree at *model* level up to
    one named residue: a fixture node carrying neither `effect` nor `pure` leaves the slot
    open, which is what ANNOTATION-API-SPEC §4 inference fills, so the script closes it with
    `@gebra.contract(effects=[])` — canonically identical (§6.3 omit-normalizes an empty
    `effect`), `None` vs `()` in the models. Asserted, not tolerated. The three divergent pairs
    are held to the bytes and to their record only, not at model level.
  - **Ten seeded builder-script divergences are caught**, one per way a builder can move an IR
    field — `entry`, `finish`, `state` (membership and optionality), `nodes` (identity and
    three annotation slots), `edges` (presence and target). The same module's *unseeded*
    baseline is asserted byte-identical first, so each failure is attributable to its own edit.
  - **WA-07**: every node body in every script records itself and raises a `BaseException`
    subclass; the ledger is read on entry to and exit from every test, every body is fired to
    prove the arming is live, and every pair is extracted with `StateGraph.compile` armed to
    refuse — the subject is the builder level throughout (PD-023 D4). The suite adds no
    extraction path, so no new tripwire is owed; `tests/never_invokes_audit.md` §4 gains its
    paragraph.

- **The extractor + annotation API freeze and 1.x backlog (card EX-15; brief D-08 week-12
  milestone, G5 exit card)**. `docs/governance/EXTRACTOR-API-FREEZE.md` freezes the
  `gebra.extract()` entry point, the `gebra.extraction` package (72 exports), and the
  `@gebra.contract`/`gebra.toml`/inference annotation surface `gebra.annotations` (55
  exports), then records the design-tracked 1.x backlog: ten deferred slots — `projection`
  (P-10), subgraph child-topology expansion, `join_key` (P-11), `codomain` (P-05), `kind:
  join` (waiting-edge flattening), a managed-value marker slot, checkpointer *type*, tool
  projection for `BaseTool`-object bindings (EX-16/PD-043 D4), and the two non-mirrored
  `StateNodeSpec`/compiled-provenance field groups (EX-05/PD-023 D6, taken verbatim) —
  each cited to its INTROSPECTION-SPEC/IR-SPEC anchor and marked "needs future DEC". Any
  change emitting one of the ten rows requires a vault decision record plus an
  `ir_version` bump before it lands (WA-03/WA-04); an ordinary refactor that moves none of
  the frozen surface is unaffected.

- **The IR-models API freeze (card IR-06; freeze event F3, jointly with VAL-12)**.
  `docs/governance/IR-MODELS-FREEZE.md` freezes the `gebra.ir` model/node-identity/
  canonical-serialization surface — the ir 1.1 surface as amended by DEC-28 (the
  `dynamic` edge kind, the widened `ir_version` literal, the §8 minimal-stamping
  policy) — records the validator-consumer sign-off ("the IR gives validators what
  they need", read off VAL-11/TE-04's exercise) and the snapshot-consumer sign-off
  ("serialization is stable enough to snapshot and diff", read off SD-01…SD-04's
  exercise), and states the DEC-09 post-freeze policy: any further change requires a
  vault decision record plus an `ir_version` bump. With VAL-12 and CLI-02 already
  `done`, this record arms all three of CLI-08's prerequisites. `PD-048` (delivery-plan
  repo) files, as a WA-03 spec-defect record, the `retry_policy`/`variant`/
  `compensation` requiredness divergence between the IR-SPEC §2.5 model stubs and the
  vendored `schema.yaml` v2.2 that IR-01/IR-03/IR-05 each flagged as unfiled.

- **`gebra.audit` — the per-version audit export and the snapshot-freshness check** (card
  SD-07; brief D-11 In-Scope 6–7, W8). `export_store(store)` writes one JSON property report
  per stored version to `.gebra/reports/<version>.report.json`, and
  `freshness(ir, store=store)` answers whether the store's current snapshot is still the
  definition in front of you.
  - **The export has no schema of its own.** It is the `RunReport` of
    `docs/specs/REPORT-FORMAT-SPEC.md` §1 in the snapshot profile of its §6 — ratified at
    CLI-01, which states it in terms: "SD-07 defines no export schema of its own and carries
    no second version line". `subject.input_mode` is `snapshot`, `subject.version` is the
    label the file is named for, `subject.graph_version` is the stored snapshot's, and
    `check_profile` is those obligations as a function, run before every write so a document
    that does not conform never lands on disk. `read_export` parses a file back through the
    same model the verify path emits, which is what makes reading one a check rather than a
    JSON load.
  - **A run that reached no verdict is never written as an audit record.** §6.2's obligations
    are all about identity, and a `dispatch`-stage tool error carries a full subject — so it
    satisfies every one of them while carrying no outcomes at all. An export refuses it, with
    the reason carried into the message: a file at the audit path is read as *the* record of a
    stored version, and one that answered nothing would be indistinguishable from one that did.
  - **An export is byte-reproducible**, because the run report carries no wall-clock field
    (§1.3) — the dating rides the snapshot's own `extracted_from.extracted_at`. So
    re-exporting after a validator lands rewrites identical bytes for everything that did not
    change, and is a safe act rather than a change in the audit trail.
  - **Three things brief D-11 In-Scope 6 lists that the ratified profile does not carry**,
    stated rather than discovered: the *timestamp* (§1.3 refuses it — the dating rides the
    snapshot's `extracted_from.extracted_at`), a *claim class on a passing property* (§4.2: "a
    pass carries no per-record grade" — it is read from the property catalog), and the
    *classified diff against the previous version* (§0.4 and §7 note 5: a structural diff is
    not a run report). None of the three is lost: the first two are one join away and the diff
    is `gebra.lineage`'s, whose listing carries every version's digest and per-pair bump class
    and whose `compare()` returns the diff for any pair. Folding any of them in would be the
    second schema for one document that the ratification exists to prevent. The diff clause has
    a tension behind it — PD-006 R4's rationale asks for it while PD-006's own frozen checklist
    block, which is what G7 acceptance is verified against, does not — recorded as PD-047.
  - **Freshness answers in three states**, not two: `fresh`, `stale`, and a store that holds
    nothing at all, which is not the same event and does not want the same words. The
    comparison is against the store's **current** snapshot — the same one
    `gebra.snapshot.snapshot` makes before deciding whether to record — so the check and the
    recorder cannot disagree about whether anything moved. A stale outcome carries the whole
    `WorkflowDiff`, so it can say which of S/F/E moved without reading the store twice.
  - **It never writes and it grades nothing.** A freshness check that recorded the snapshot it
    was missing would be a gate that always passes. And P-12 `evolution-safety` is out of
    Phase-0 scope (SOW §8), so a stale outcome reports that the content moved and which
    counters moved with it, and stops.
  - **`gebra.audit` imports no substrate.** It takes a `WorkflowIR`, not a live workflow, so
    unlike `gebra.snapshot` the never-invokes claim holds for its import closure too — the
    extraction leg is the pytest plugin's, which already has it.
- **`@pytest.mark.gebra_freshness` — the snapshot-freshness gate in CI** (card SD-07; brief
  D-11 In-Scope 7 and deliverable 6). Mark a function that returns your workflow and its one
  item fails when what it returns is not the snapshot the store currently holds; the message
  names the store, both digests, which of S/F/E moved, and the call that records it. `store=`
  names the `.gebra/` directory, relative to pytest's rootdir and defaulting to `.gebra`;
  `name=` and `sidecar=` are the `gebra` marker's. It is a check on the store rather than a
  fourteenth property, which is why it is its own marker rather than an extra item on the
  `gebra` marker's per-property parametrization. `gebra.pytest_plugin.check_freshness` is the
  same question programmatically.
- **`gebra.snapshot` — the snapshot engine, wired to `extract()`** (card SD-03; brief D-11 W4
  and In-Scope 3). `snapshot(workflow, store=store)` runs the whole path a stored version
  needs: `gebra.extract()` produces the IR, the IR-SPEC §4.1 envelope wraps it with its
  provenance, the V.S.F.E label is derived, and `gebra.store` writes it.
  `record(envelope, store=store)` is the same call for a caller that already holds an
  extraction — which is what lets a verify run and the write share one resolution and one IR.
  Both answer with a `SnapshotOutcome`: what was done, under which label, to which file, and
  which of S/F/E moved relative to the previous version.
  - **The re-snapshot policy** (the card's decision). A call compares the working IR's
    `graph_version` against the store's **current** snapshot. Equal: nothing is written, no
    clock is read, and the call reports the label the store already holds — never a
    fabricated new one. Different: the label is `workflow_diff(current, working).bump(current
    label)`, so the counters that move are the ones the diff engine derived. Empty store:
    `1.0.0.0`, chosen rather than derived, because there is no earlier IR to compare against.
    The comparison is against `current` rather than the whole history, so reverting a
    workflow records a *new* version carrying the older digest: the history is a log of what
    happened, and two versions holding one digest is a shape the store and `gebra.lineage`
    both already model.
  - **The provenance bridge.** Extraction's `extracted_from` and the store's are different
    models with different jobs; this engine is where they meet. `source`, `extractor_version`
    and the sidecar path (including its absence — ANNOTATION-API-SPEC §2) cross over
    unchanged, and `extracted_at` is added here, because `gebra.store` reads no clock at all.
    That clock is injectable: pass `extracted_at` and the whole path from an envelope to the
    bytes on disk is a function of its arguments — two stores that never saw each other then
    hold identical bytes. `source` defaults to what extraction knows (the object's type
    identity) and can be given the reference the caller actually named, which is what a
    report over a stored version quotes back.
  - **The §0.2 recording rule is applied, never re-derived.** Hand the engine the `RunReport`
    of a verify run over the same IR and it refuses to record when `gate.snapshot_eligible`
    is false (PROPERTY-CATALOG-SPEC §0.2: a FATAL means no snapshot is recorded). It runs no
    validators and decides nothing about what a FATAL is; handed no report, it records, which
    is stated rather than defaulted around. It also checks that the report is *about* this IR,
    by comparing the digest the report's subject carries — one `verify()` computes rather than
    accepts — with the digest being stored, which makes CLI-SPEC §4.2's "the digest the store
    records is the digest the gate saw" true by construction rather than by caller discipline.
  - **A document repeating a node id is refused rather than stored**, on every path including
    the first snapshot of an empty store. Node ids MUST be unique within a document (IR-SPEC
    §2.1, ratified DEC-22); until IR-07 puts that on the model, the shipped floor is the diff
    engine's resolver, and this engine routes every IR through it before looking at the store.
    Storing such a document would put a label on content whose canonical form is
    authored-order-dependent, and would leave a store that reads fine and can never be added
    to, since every later call would be refused when it tried to diff against it.
  - **Refusals are coded** (`SnapshotError` with a reason): a current label outside the
    V.S.F.E grammar, which has no counter to bump; content that moved while the diff selected
    no component, which would put two contents under one label; and a run report about some
    other IR. Store faults propagate as the store's own `StoreError` — one fault, one
    vocabulary.
  - **Never-invokes (WA-07).** This is the first module outside `gebra/extraction/` that
    hands a live object to the extractor, so it carries the strong form of the guard:
    `tests/snapshot/test_travel_booking.py` snapshots the sentinel-guarded travel-booking
    agent twice in a fresh interpreter where name resolution, connection opening, socket
    construction and `StateGraph.compile` all raise, pins the stored document to that agent's
    node set and to a fresh extraction's digest, and arms every raiser the claim rests on.
    Importing `gebra.snapshot` imports the substrate; `gebra.store`, `gebra.versioning`,
    `gebra.diff` and `gebra.lineage` stay free of it and are tripwired for it.
  - **No safe/breaking claim is made anywhere.** P-12 `evolution-safety` is out of Phase-0
    scope (SOW §8), and the diff an outcome carries holds the structured marker that says so.

- **The plugin's gate flags — `--gebra-strict`, `--gebra-select`, `--gebra-skip`** (card
  TE-07; brief D-10 In-Scope 2 and W9; PROPERTY-CATALOG-SPEC §0.2). The severity contract the
  plugin already enforced now has its CI policy layer, and a run no longer ends without saying
  what it checked.
  - **`--gebra-strict`, in both of §0.2's forms.** Bare promotes every WARNING-grade record in
    the run; `--gebra-strict=<slug>[,<slug>…]` promotes only the named properties'. A promoted
    record fails its property's item — and is **unchanged** in the report: it keeps
    `severity: warning` and its claim class, because "promotion changes the gate, never the
    record". Nothing about the ladder moves with it: `gate.counts` is untouched, and a run
    whose only failure is a promotion is still snapshot-eligible. The flag reaches the
    `gebra_verification` fixture too, so a suite asserting on `report.gate.exit_code` sees the
    gate CI ran.
  - **Witness-note reach.** §0.2's promotion reach is about severity, so it includes
    WARNING-grade structured *witness notes* — records no finding walk can see. The item now
    carries them (`ItemOutcome.witness_notes`), notes them by default, and fails on one that a
    strict policy promoted. The live case is P-02's `scc-covered-only-by-recursion-limit`. Its
    promoted item is reported under `cycle-without-termination-witness`, an id the §0.4
    registry grades FATAL while the record is a WARNING-grade note — so the rendering joins
    back to the record for the grade and shows the id as an identity, which is
    REPORT-FORMAT-SPEC §4.6 rule 8 in terms.
  - **`--gebra-select` / `--gebra-skip`** subset which properties get an item —
    `enabled ∩ select \ skip`, repeatable and comma-separated, in catalog order however typed.
    Neither reaches `verify()`: the run still answers the whole catalog, so a skipped property
    is un-*itemized*, never unchecked, and `gebra_verification.report` still carries all
    thirteen outcomes. A slug outside the closed thirteen-slug vocabulary ends the session
    rather than being ignored, and so does a subset that would leave nothing to check.
  - **A closing `gebra` report**, printed with no flag, carrying REPORT-FORMAT-SPEC §5.1's
    obligations onto a pytest run. One block per verified target: the subject; every property
    by id and slug, with either a §4.3 witness summary and its catalog claim class or every
    failure-side record rendered per §4.4 and anchored per §4.5; the eight Phase-0 defers shown
    as *not checked*; the notes; the best-effort qualifier beside the reports it qualifies; and
    a summary with the counts, the exit code, the strict policy in force and each record it
    promoted. Two bounds rather than one blanket claim: it is **not** `gebra verify`'s human
    profile (that surface is CLI-03's), and the witness rows are summaries — the whole witness
    is on `gebra_verification.report`. It is a rendering, not a machine format: PD-015 (the
    CLI-D1 ruling) puts the native JSON envelope and its SARIF projection on
    `gebra verify --format`.
    One bound, stated rather than left to be found: the blocks are assembled in the process
    that ran the items, so under a plugin that distributes them to workers (`pytest-xdist`) the
    section is not expected on the controller. That combination is untested in this
    environment; the per-item report section travels with the report regardless.
  - The plugin implements no promotion of its own: it hands the policy to
    `gebra.verify.verify()` and reads `gate.promotions`, so §2.3's reach — the advisory row
    included — stays implemented once.

- **The pytest plugin — `pytest` as the front door to gebra verification** (card TE-06; brief
  D-10 In-Scope 2 and deliverable 2). `gebra.pytest_plugin` is registered as a `pytest11`
  entry point, so installing the package is the whole of switching it on — no `-p gebra`, no
  `conftest.py` wiring. Two surfaces:
  - **`@pytest.mark.gebra` — one test item per target × enabled property.** The marked
    function *is* the graph producer: whatever it returns (a `StateGraph`, a compiled graph,
    an LCEL `Runnable`, or a `WorkflowIR` you already hold) is extracted and handed to
    `gebra.verify.verify()`, and pytest collects one item per property, named the way D-10
    spells it — `test_gebra[travel_agent-termination-witness]`. The target's label comes from
    `@pytest.mark.gebra(name=...)` or from the function name without its `test_` prefix,
    because the id has to be known at collection time. Marked functions take fixtures like
    any other test, and compose with `@pytest.mark.parametrize`; the gebra component lands
    last in the id.
  - **`gebra_graph` — the extracted IR, for plain assertions.** Override `gebra_workflow` in
    your `conftest.py` (D-10's "conftest.py factory") and `gebra_graph` is that workflow's
    `WorkflowIR`, and `gebra_verification` the whole verification over it — a
    `TargetVerification` whose `.report` is the `RunReport` and whose `.extraction_notes` are
    the warnings extraction raised. The shipped `gebra_workflow` has no default and says so
    with the override to write, rather than failing as a missing fixture.
  - **Which properties get an item, and what fails one.** Every property this build
    registered a validator for, read off the registry rather than listed — the wedge five
    today. The eight SOW §8 defers get **no item**: not generating one is not a pass claim,
    and their structured not-implemented markers stay visible through `gebra_verification`.
    An item fails on the D-10 default severity mapping — a FATAL or ERROR **finding** *owned
    by that property* (REPORT-FORMAT-SPEC §2.3's owner attribution, so a co-failure riding
    another property's report fails the right item) — while a WARNING-grade finding is
    attached to the item as a note. A `WitnessNote` is not a finding and the item carries
    none: notes are "never gate-bearing" (PROPERTY-CATALOG-SPEC §P-02.3), they are reachable
    through `gebra_verification.report`, and they land on the item with TE-07 below. A P-08
    fixture whose report is `result: "fail"` at WARNING grade therefore
    passes its item, which is the distinction the mapping exists to make. A tool error (exit
    2, "no verdict was reached") fails every item of that target, and §0.3's best-effort
    qualifier rides the items that inherit it — including the passing ones, since a qualified
    pass is still qualified.
  - **Importing the plugin costs a session that does not use it nothing.** A `pytest11` entry
    point is imported at the start of *every* pytest session in an environment that has gebra
    installed, so the module's import closure is `pytest` plus the standard library: `gebra.ir`
    (~90 ms) and `gebra.verify` (~190 ms) resolve inside the functions that need them, and the
    extractor only on the branch handed a live workflow. Measured in a child process that
    imports nothing else.
  - **Never-invokes (WA-07).** gebra runs nothing on this path. It calls the function you
    marked — your code, called the way pytest calls any test — and hands what that returns to
    `gebra.extract()`, which imports and inspects. It reads no attribute off the target to
    classify it (one `isinstance`, then the extractor), because a `property` on a user object
    would be user code running inside a verification path; and it takes the fixture names
    pytest already resolved rather than asking `inspect.signature` for them, because from
    Python 3.14 that call evaluates the function's annotations. Two tripwires:
    `tests/plugin/test_plugin.py` reads the travel-booking agent's sentinel ledger after each
    in-process inner session, and `tests/plugin/test_hermeticity.py` runs a whole inner pytest
    session — the marker surface and the fixture surface, over that agent's already-extracted
    IR — in an interpreter where every substrate import, socket construction and name
    resolution raises after recording the attempt, which is the card's "importable without
    langgraph in fixture-only mode" as a test rather than a claim. Its armed control is the
    plugin's other resolution branch: the same guarded child handed a target that is not a
    `WorkflowIR` must reach the extractor, trips the blocker, and fails all five items.
  - **Extraction warnings are surfaced, not dropped** (INTROSPECTION-SPEC §8: "never silently
    droppable"). Each one rides its item and the run's closing `gebra notes` section, under its
    §8 taxonomy code — `contract-defaulted`, not the Python enum's name — so a default `pytest`
    run shows them without a flag. An explicit `gebra.toml` is declarable on both surfaces
    (`@pytest.mark.gebra(sidecar=...)`, or a `gebra_sidecar` fixture), which is
    ANNOTATION-API-SPEC §2's "reproducible/CI extraction SHOULD pass `sidecar=` explicitly";
    without one, discovery walks up from the pytest process's working directory, and
    sidecar-filled annotations move P-04 and P-06 verdicts as well as the digest.

- **The travel-booking agent fixture — the shared end-to-end substrate** (card TE-05; SOW §2
  criterion 1; briefs D-10 W4 and D-11 W4). `tests/sample_workflows/travel_booking.py` is a
  live LangGraph `StateGraph` re-expressing the `07-AI-Agent-Orchestration` tutorial agent the
  Phase-0 Definition of Done is written about: nine nodes, two routed re-entry decisions, one
  non-trivial SCC holding two simple cycles, a narrowed `input_schema=`, and the full decorator
  contract surface (`contract`, `deterministic`, `variant`, `idempotent`, `compensation`).
  It extracts to `ir_version` 1.0 with **no error and no warning**, and at v1 the wedge five
  all pass — exit code 0, snapshot-eligible, and nothing promoted under `--gebra-strict`.
  - **Clean by construction, not by omission.** The four frozen passages that quote this agent
    quote it broken — PROPERTY-CATALOG-SPEC §2.2 (unwitnessed booking cycle), §6.2
    (unprotected `irreversible`+`billable` `book_flight`), §4.2 (an express path that skips the
    booking nodes), §8.2 (an unpinned determinism claim on an LLM node). Seeding those is
    SD-09's card; v1 carries the same graph in each passage's *fixed* state, so a defect
    variant is one annotation edit away. The cycle carries P-02 witness form (c) — a `variant`
    on `replan`, which both simple cycles pass through — because form (a) is a guard grammar
    over `edges[].condition`, a slot IR-SPEC §2.4 fills from declared annotations/config and
    INTROSPECTION §3 fills, on the extraction path, with the declared branch *name*; and form
    (b) is `runtime.recursion_limit`, which no extraction path supplies at either level.
    `book_flight` and `book_hotel` carry one each of P-06's two admitted remedies, both bound
    to the IR they name. The narrowed `input_schema=` is PD-021 D1's author-side recovery, and
    without it P-04 would pass vacuously — so the builder takes a `narrow_input_schema` flag
    whose only job is to build that counterfactual, and the suite runs P-04 over both: under
    the counterfactual every obligation is discharged at START, under v1 every internal-key
    obligation names a writing node. Both pass; the difference is whether the verdict could
    have been anything else. P-02's certificate is likewise re-checked against a residual
    graph rebuilt from the IR, rather than taken on the validator's word.
  - **Never-invokes (WA-07).** Every node function and router records itself in a `TRIPPED`
    ledger and then raises a `BaseException` subclass, so no `except Exception` guard can
    swallow one. `tests/testing/test_travel_booking.py` asserts the ledger is empty on entry to
    *and* exit from every test (entry too, because the module-scoped extraction runs before the
    first test's own setup), *fires* all eleven bodies to prove the ledger is live, and runs the
    whole extract → verify path — at both the builder and the compiled level, with the document
    pinned to this agent's node set — in a fresh interpreter where name resolution, connection
    opening, socket construction and `StateGraph.compile` all raise. Every raiser the claim
    rests on is armed by a control matched on its full message, and two of those controls
    swallow the exception, so the record-before-raise design is exercised rather than described.
    Importing the module builds no graph and compiles nothing, proven the same way.
  - **The subject is the builder** (the explicit choice PD-023 asks TE-05 and SD-08 to make):
    `runtime.checkpointer` is read only off a compiled object, so the compiled document of this
    agent carries a `runtime` block and a different `graph_version` — pinned as a test, with
    `compile_travel_booking_agent()` exposed for the cards that want the §4 surface. No library
    code changed.

- **The never-invokes tripwire audit and the consolidated adversarial suite** (card EX-13;
  INTROSPECTION-SPEC §1 and DEC-19;
  SOW §2 criterion 5). `tests/never_invokes_audit.md` is the path-to-tripwire audit table:
  every extraction path in `src/gebra/extraction/` mapped to its tripwire test and armed
  control, the six DEC-19 `get_graph()` drawing routes and the §1 rule 4 hazards mapped to
  their armed fixtures, and a stated boundary for the provenance gate (WA-06). The table is
  machine-checked — `tests/test_never_invokes.py::test_the_audit_table_lists_every_extraction_path`
  reconciles it against the package on every run, so a path that lands without a tripwire row
  fails the suite. `tests/extraction/test_never_invokes_adversarial.py` extracts one workflow
  packing all four §1 rule 4 hazards (pydantic validator execution, `__init_subclass__`,
  decorator side effects, string/forward-ref annotation evaluation) through the public
  `gebra.extract()` and asserts none fired, with a seeded-execution test proving the invariant
  is not vacuous. Route 5 (a `__root__` channel's `ValueType()`, called as a constructor) gains
  a genuinely-armed fixture; the compiled guarded child now arms `Runnable.invoke` with a
  counted `ChannelWrite` allow-list and asserts `langgraph.pregel.remote` never enters
  `sys.modules`. No library code changed — the extractor was already never-invokes-conformant,
  and this card commits the audited evidence surface that says so.

- **The extractor-conformance suite and its committed goldens** (card EX-14;
  IR-SPEC §1.2–§1.3 layer 2 and §6; SOW §2
  criterion 3). Eight live conformance workflows —
  `tests/sample_workflows/conformance.py`, spanning the three object families (builder,
  compiled, LCEL) plus annotation resolution, the four edge kinds (`normal`, `conditional`,
  `send`, `dynamic`), both `ir_version` values, the §3.6 digest slots, the §3.7 runtime
  block, and all three §6.3 state-value forms — are each paired with a committed canonical
  serialization and `graph_version` under `tests/extraction/golden/conformance/`.
  `tests/extraction/test_conformance.py` re-extracts every workflow and requires the bytes
  **byte-identical** and the digest **string-equal**; it also runs the comparison against
  every single-byte substitution of every golden (and a JSON-equal but byte-different
  variant), so "a single differing byte is non-conformance" is executed, not quoted. The
  goldens follow the WA-05 lifecycle (see the README beside them);
  `tools/conformance_goldens.py --check|--write` is the sanctioned regeneration path, with
  an in-process determinism guard. One comparison is substrate-gated by exact pin: the
  tool-bound chain's `config_digest` embeds `metadata.lc_versions` — the installed
  langchain-core's own version string — so its golden holds only at the release it was
  taken at (langchain-core 1.5.2, the locked development pin) and skips with that stated
  reason anywhere else; every other golden holds byte-identically on every cell of the
  frozen version matrix (verified per cell). No library code changed: the extractor was
  already conformant, and this card commits the evidence surface that says so.

- **`ir_version` 1.1 and the `dynamic` edge kind; router edges are classified `send` vs
  `conditional` from declared return-type hints** (card EX-03;
  INTROSPECTION-SPEC §6, IR-SPEC
  §2.4/§2.5/§8, both as amended by the ratified DEC-28; PD-041).
  - **Classification.** `gebra.extract()` now reads a routing declaration's **declared
    return-type hint** — never its body — and emits `kind: send` when the hint names `Send`
    (bare `Send`, `list[Send]`/`Sequence[Send]`, or a `Union`/`Command` form admitting one).
    Everything else stays `kind: conditional`: a `Literal[…]` label hint, a plain `str`, a
    `Command[Literal[…]]` (which names no `Send`), an unreadable hint, or no hint at all. Both
    surfaces §6 covers are classified — `add_conditional_edges` routers and a node's
    `destinations=`/`Command[Literal[…]]` declaration — so the mainstream `Command`-routing
    idiom and a `Send` fan-out no longer extract to the same kind.
  - **A router that declares no targets is now extractable.** It emits
    `{from, kind: dynamic, condition}` — the fourth edge kind, ratified at DEC-28 — plus the
    `unsupported-construct` warning scoped to dynamic dispatch, replacing the boundary refusal
    the previous release raised for the canonical bare-`Send` map-reduce. The kind carries no
    `to` and no `path_map`, so the ambiguous "declared and empty" target set DEC-18 ruled out is
    not constructible on it.
  - **`ir_version` is stamped from content, not from the writing build.** Emitters write the
    lowest minor sufficient for the document: `"1.1"` iff a `dynamic` edge is present, `"1.0"`
    otherwise (`gebra.ir.lowest_ir_version`). **No existing document's canonical bytes move** —
    golden vector 001 still reproduces its 537 bytes and its digest, and a test appends a
    `dynamic` edge to every vendored corpus document and every golden, then removes it again, and
    requires the original bytes back exactly.
  - **A router codomain that ir 1.0 cannot carry is recorded beside the IR.** A `Literal[…]`
    return hint declaring targets *distinct* from the declared `path_map` lands in
    `extracted_from.router_codomains` and is never merged into `path_map` (§6's codomain-capture
    rule), so it cannot reach `graph_version`.
  - **The annotation-evaluation hazard is disclosed, not implied.** §6's read is
    `typing.get_type_hints()`, which §1 rule 3 permits with its own caveat: it evaluates string
    and forward-reference annotations, so an annotation *expression* runs. Evaluation is
    therefore scoped — a callable with no return annotation is never handed to it, an
    already-resolved annotation is read as it is, and only routing declarations are asked — every
    failure degrades to "no hint" (the conservative kind) with the reason reported, and the
    residue that remains has its own fixture and its own test rather than a footnote. A router
    **body** is never reached, which the tripwire suite holds to account with sentinels that
    record before they raise.
  - **The one thing to know if you consume a 1.1 document today:** `gebra verify` **refuses** it
    — exit `2`, `error.stage: "ir-validation"`, no verdict — and the structural diff and the
    shared validator graph model raise a `NotImplementedError` subclass naming the card that
    lands the semantics. That is deliberate rather than incomplete: a `dynamic` edge contributes
    no member to the graph the topology properties are computed over, so reading such a document
    under 1.0 rules would report nodes as unreachable that the router can reach at runtime. A
    wrong verdict is worse than an absent one.

- **`gebra.report` — the shared rendering layer: one run report, three surfaces** (card CLI-03;
  [REPORT-FORMAT-SPEC](docs/specs/REPORT-FORMAT-SPEC.md) §4/§5 and Appendix A;
  [CLI-SPEC](docs/specs/CLI-SPEC.md) §5; the CLI-D3 ruling PD-031). `render(report, "human" |
  "json" | "sarif")` turns the `RunReport` that `gebra.verify.verify()` returns into the surface
  a caller asked for. It reaches no verdict of its own: the severity tally it prints is
  `gate.counts`, the code is `gate.exit_code`, the promotions are `gate.promotions`, and every
  finding's severity and claim class are the record's own.
  - **Human terminal output** (`gebra.report.human`, the no-flag default) on `rich`, which
    PD-031 ruled and which this change promotes from a transitive dependency of `typer` to a
    declared core one (`rich>=13.8`) — the default surface cannot be conditionally absent.
    Every line is a `rich.text.Text` whose characters are decided before any style is attached,
    so PD-031's "degradation changes styling only" is an equality the suite asserts rather than
    an intention: strip the escapes from the styled rendering and it *is* the plain one. The
    block per property carries §4.2–§4.5's fact sets — the claim class with every verdict, a
    marker as *not checked* and never as a pass, `best_effort` stated beside the reports it
    qualifies rather than only in the summary, and a promotion shown as what a strict policy
    selected with the record's own WARNING grade intact.
  - **Native JSON** (`gebra.report.native`) — the run report itself under §1.5, lossless, with
    the one file-level rule §1.5 states (a file ends with a single trailing newline; a stream
    is not given one).
  - **SARIF 2.1.0** (`gebra.report.sarif`) — the lossy, findings-only projection of Appendix A:
    the `rules[]` catalog of all thirteen emittable §0.4 conditions in registry order whether or
    not they fired, one `result` per finding with the record's own grade in
    `properties["gebra/severity"]`, `logicalLocations` on every result, and A.6's fingerprints.
    The three declared losses stay losses: pass witnesses and not-implemented markers do not
    project at all, and FATAL collapses to `level: "error"` with the distinction surviving only
    in the property bag. No `physicalLocation` is fabricated (A.5: IR 1.0 carries no source
    spans, and a wrong anchor is worse than an absent one). A clean run emits `results: []`; an exit-2 run carries
    `run.properties["gebra/exitCode"]: 2`, so it can never read as a clean one.
  - **The rule copy** (`gebra.report.rules`) is the prose Appendix A.3 hands to this card:
    every `shortDescription` is A.3's own table cell, held equal to the spec by a test that
    parses it back out, and `fullDescription`/`help` state each condition and its remediation
    within §4.6's copy rules and Appendix C's ≤1024-character budget.
  - **Did-you-mean suggestions** (`gebra.report.suggestions`), which CLI-SPEC §7 puts on this
    card: `difflib` over a **closed** vocabulary — the five verbs, `PROPERTY_SLUGS`, a verb's
    own `--format` values — at most three candidates above a similarity floor, phrased as a
    question because §5.4 makes a suggestion a legibility aid and never a selection.
  - **Evidence.** `tests/report/` renders every §4 variant on all three surfaces against
    committed goldens; the variant catalog is proven complete against the *live* models — every
    concrete envelope class and every closed vocabulary member — rather than against a sample.
    Every emitted SARIF log validates against the vendored OASIS SARIF 2.1.0 schema document
    (`tests/schemas/sarif-2.1.0.json`) with `tools/json_schema.py`, a dependency-free draft-07
    subset validator that **refuses** any keyword it does not implement, so a construct it
    cannot check fails the run instead of passing unchecked. And the TE-15 banned-phrase matcher
    runs over the *rendered* text of every variant, not only over the templates — §4.6 rule 4
    makes a phrase composed from parts at run time a violation, which a file scan cannot see.


- **Structural mutation operators and metaproperty suite I — P-01 and P-02 under mutation**
  (card TE-09). `gebra.testing.mutations` gains seventeen operators that break the *topology*
  rather than a contract, and `tests/testing/test_metaproperties_structural.py` gains
  seventeen metaproperties that quantify what the two structural validators answer over them,
  each at a thousand examples. Eleven operators target P-01 `graph-well-formed` — a node
  nothing wires to, a leaf whose one inbound edge is then deleted, a sink left out of
  `finish`, a node wired to nothing at all, an emptied `entry`, and one per DEC-12 reference
  site (a bad `entry` id, a bad `finish` id, an unresolved edge `from`, an unresolved edge
  `to`, a dangling `path_map` label), plus the coherent repair. Six target P-02
  `termination-witness` — a cycle whose form-(c) `variant` is taken away, one whose form-(b)
  `recursion_limit` blanket is, one whose `variant` names a key outside Σ, a cycle running
  through two nodes rather than one, and the D4 pair whose members differ in a single
  `path_map` value. Nine of the eleven P-01 operators inject exactly one finding; the two
  that cascade do so in a shape the suite asserts in full, which is what makes the
  `(iii) → (i) → (ii)` suffix of §1.4 Step 5's root-cause order an executable claim rather
  than a review note. (The leading `F_iv` block is *not* covered here — no operator emits a
  condition-(iv) finding alongside another block — and stays pinned by the corpus's
  `mixed/04`.)
- **The WA-07 tripwire gains an eighth leg** (card TE-09). `tests/testing/test_hermeticity.py`'s
  guarded child now runs P-01 and P-02 over both halves of fifty structural mutations, in the
  interpreter where a substrate import, a socket and a name resolution each raise. What it adds
  over the contract leg is the two validators that read the *graph*, on the input where a
  validator would be tempted to resolve something: P-01 spells an unresolved reference back into
  a report rather than looking it up, and P-02 hands every router's declared `condition` to the
  TERMINATION-WITNESS-SPEC §3 recognizer, which is a regular expression over declared text and
  must stay one. New asserted keys `structural` / `structural_targets` /
  `structural_as_predicted`. The closure floor also moved **18 → 30**: it had been rising by one
  per card rather than being derived, and the real closure is 33 — so it had come to tolerate
  45% of the closure vanishing from the report, which is exactly what would make the two static
  scans that iterate that list silently vacuous.
- **`Mutation` carries the whole anchor of the finding it predicts**, in one location-valued
  slot (`Mutation.location`), because §1.3 anchors a P-01 reference finding at an *edge* and
  §2.3 anchors a P-02 finding at an SCC or a cycle — neither of which the record's `node` and
  `key` scalars can express. It also carries `Mutation.well_formed`, false exactly for a
  breaking P-01 mutation: PROPERTY-CATALOG-SPEC §0.3 defines the other four properties'
  results only over P-01-clean topology and says in terms that "cross-validator agreement on
  ill-formed input is NOT promised", so a cross-cutting metaproperty scopes on that flag
  rather than asserting agreement the frozen text declines to promise.
- **`gebra.testing.mutations.acyclic_envelope`** — the size-envelope narrowing that makes a
  draw carry no cycle, now public because every operator that *adds* one needs it, as does a
  suite that builds both polarities of a loop edit from a single draw.

- **`docs/governance/VALIDATOR-API-FREEZE.md` — the validator-result API freeze record**
  (card VAL-12, freeze event F3's VAL half, jointly with IR-06). Records the harness-consumer
  sign-off brief D-09's DoD names ("callable, structured, assertable"), evidenced from card
  TE-04's corpus-green run rather than asserted; states that any post-freeze change to the
  frozen surface — the `gebra.verify` result envelope, condition-ID/property registry, wedge
  validator entry points and the `RunReport`/`verify()` run-level models — now requires an
  R-05-routed decision, the same discipline WA-03/WA-04 already apply to the frozen specs this
  surface implements; and records D-12 promotion eligibility (CLI-08) as **VAL-12's half
  only** — IR-06 is `todo` as of this record, so CLI-08 is not yet READY, exactly as its own
  `prereqs` (`IR-06, VAL-12, CLI-02`) already say. The CLI render sign-off ("every witness/
  failure variant renders cleanly") is deliberately **not** captured here; it is CLI-07's.
  `tests/docs/test_validator_api_freeze.py` (9 tests) cross-checks every symbol the note names
  against the live `gebra.verify` exports in both directions, so the record cannot silently
  drift from the surface it freezes.

- **`python tools/corpus_green.py` — SOW §2 criterion 2 as one run** (card TE-04). The
  corpus-green definition PD-006 R3 fixes is four clauses, and until now each was checked by
  a different tool or by nothing: the load layer (all sixty fixtures load, lint against
  schema v2.2, their IR payloads validate, and their `expected:` blocks compose — this last
  one asserted in the form the next entry describes, never as an unqualified sixty), the wedge
  assertion layer (every obligation the ruling enumerates green by structural model
  equality — never string equality), the skip layer (every non-wedge component a structured
  skip naming its property and citing SOW §8, counted, never rendered as a pass) and the run
  layer (a `verify()` report listing all thirteen properties with the eight non-wedge
  markers). This command evaluates all four together and prints the result clause by clause.
  It distinguishes two kinds of shortfall and never conflates them: a **violation** is a
  shortfall nothing accounts for and fails the gate in every mode, while **residue** is one
  that carries a named cause or a routed decision-log row — reported, counted, and never
  rendered as a pass. The verdict line says which; it does not claim criterion 2 is met
  while anything is outstanding. `--strict` is the literal reading of the ruling and fails on
  residue too.
- **The composition ledger is now checked rather than described** (card TE-04). Twenty-seven
  of the sixty `expected:` blocks do not compose into a PROPERTY-CATALOG-SPEC §0.3 report,
  because the shapes they carry are ones the frozen specs deliberately do not model.
  `corpus_green.py` derives a named cause for each — a non-wedge owning property, a
  non-wedge record riding a wedge property's block, a condition ID §0.4 holds back, or
  `mixed/10`'s run-level wrapper — and *verifies* it rather than labelling it: the
  non-wedge-record case is only claimed where restricting those records out is what makes
  the wedge share compose. A block that stops composing with no such cause is a violation, so
  a fixture cannot quietly join the twenty-seven. **Those four causes are a closed set**, and
  closed by ruling rather than by convention: a fifth is a decision the acceptance criterion's
  owner takes, never an edit to this tool, which is what keeps "accounted for" from drifting
  into "whatever the gate currently tolerates".
- **`gebra.verify.verify(ir, policy=None)` — the run-level report and its gate** (card
  VAL-11). One call runs the registered validators over one IR and returns the `RunReport`
  of `docs/specs/REPORT-FORMAT-SPEC.md` §1: all thirteen catalog properties in catalog
  order, with a structured not-implemented marker wherever no validator is registered and
  never a silent pass; the IR's own identity (`ir_version` and the IR-SPEC §6
  `graph_version` digest, computed here rather than accepted); and the gate — the exit code,
  the outcome word, the severity counts, the strict policy in force with what it promoted,
  and snapshot eligibility. The exit codes are PROPERTY-CATALOG-SPEC §0.2's, derived over a
  whole run by §2.2: `0` for a pass (or `pass-with-notes` where a WARNING-grade record or
  note is present), `1` for a FATAL or ERROR finding — or for a WARNING promoted under
  strict mode — and `2` for a run that reached no verdict at all. Exit `2` is never a
  verification result: an unregistered member of the wedge five is a tool error rather than
  a thinner gate, and an exception escaping a validator is a tool error rather than a
  failing property. **Strict mode** ships in both of §0.2's forms — bare
  (`StrictPolicy(mode="all")`, every WARNING in the run) and per-property
  (`mode="per-property"` with the catalog slugs) — and it reaches WARNING failures,
  co-failures, advisories and WARNING-grade witness notes, matching on the **record's own**
  property, so a policy naming P-08 promotes a P-08 advisory riding another property's
  report. Promotion moves the gate and nothing else: the whole `properties` block is
  byte-identical with a strict flag on and off, and a promoted P-02 note leaves its report a
  pass with its witness intact. Only a FATAL suppresses snapshot recording; a promoted
  WARNING does not. Nothing on this path imports langgraph, executes a workflow node, calls
  a model or opens a network connection.
- **`RunReport.best_effort` — the P-01-clean precondition, reported** (card VAL-11).
  PROPERTY-CATALOG-SPEC §0.3 defines P-02, P-04 and P-06 results only over P-01-clean
  topology and calls their reports on a P-01 failure "best-effort diagnostics, not
  contract-bearing verdicts". P-01 runs first, its FATAL findings alone fix the run's gate
  (exit `1`, no snapshot, whatever the other four found), and `best_effort` names the three
  properties whose outcomes a consumer must read as diagnostics — a qualification, not a
  suppression: every report is still carried in full.

- **P-02's strict-mode surface, and the census cap tested at its boundary** (card VAL-08).
  `--gebra-strict` is a **gate** policy, so P-02's report is the same report under every
  policy — PROPERTY-CATALOG-SPEC §0.2 promotes a WARNING-grade record "with the report,
  witness, and note records unchanged", and DEC-11 item 6 ratified it in those words. What
  strict mode produces instead is a selection, and `gebra.verify.strict_promotions(report)`
  is it: given a P-02 report it returns one `StrictPromotion` per residual SCC that only a
  justified `recursion_limit` covers, each carrying the note's own kind, the residual-SCC
  location with `blanket_only: true`, and the condition ID TERMINATION-WITNESS-SPEC §6.1's
  strict row reports it under — `cycle-without-termination-witness`, the same RATIFIED ID a
  cycle with no witness at all fails under, since "no new condition ID is introduced". It
  returns promotions rather than a second report on purpose: a second report for one
  property and one IR would be the record changing, whatever produced it. A promotion
  carries no severity — the promoted record is the note and keeps its own `warning` grade —
  so nothing on this path can reach a run's FATAL count, which is the rule that keeps
  snapshot recording unaffected by a strict flag (`REPORT-FORMAT-SPEC` §2.5: "promotion
  moves the gate, not the ladder"). The lookup needs no re-analysis
  because a blanket never participates in residual construction, so the SCCs the strict row
  reports are exactly the ones the record already lists. Relatedly, the blanket note's
  location now carries `blanket_only: true`, which §6.1 fills from "justified
  `recursion_limit` present?" for the passing row as much as for the strict one; `false` is
  still never emitted. The **abort-capped cycle census** shipped at VAL-07 is unchanged and
  now tested where it matters: at B = 16 the list is complete, at B + 1 it is omitted
  entirely (never truncated) and replaced by the `cycle-census-capped` note, self-loops and
  parallel label-edges count against the cap on the spec's own rule rather than by vertex
  circuit, and the abort is taken *during* enumeration — on a complete twelve-node digraph
  with 119,481,284 simple cycles the search hands back exactly B + 1 circuits and stops.
  The run-report spec's §2.1 was corrected in the same change: it defined a note as one
  "riding a passing report's witness", which the promotable fail-path notes DEC-23 put on
  `Failure.notes`/`CoFailure.notes` contradict — §2.3's reach table was already right, so
  the definition now matches it. Prose only; no model changed and `report_format` stays
  `1.0`.
- **The P-02 `termination-witness` validator** (card VAL-07):
  `gebra.verify.check_termination_witness(ir)` — the last of the wedge five, so every
  Phase-0 validator now answers with a report rather than a not-implemented marker. P-02
  asks one question of the label-expanded graph: does **every simple cycle** carry a
  declared termination witness? Three forms answer it (TERMINATION-WITNESS-SPEC §2): a
  bounded counter in the state schema behind a recognized conditional exit (form (a),
  through the §3 guard grammar that shipped at VAL-06), a justified graph-level
  `recursion_limit` (form (b), a blanket), and an annotated loop `variant` (form (c),
  attested). Discharge follows the DEC-23 rulings exactly: only the gated then-label edge
  of a qualifying guard enters the witness set (Q1), and the D4 exit test is evaluated
  against the guard's dominator-derived natural loop with the SCC test as its fail-closed
  fallback (Q4) — which is what lets a nested inner loop's counter discharge while its
  escape stays inside the enclosing SCC. Coverage is decided by Lemma 1 — one residual
  acyclicity check, linear in the graph, never a cycle enumeration — and a failing SCC
  reports **one** representative witness-free cycle (`exhaustive: false`), extracted as the
  first back edge of a deterministic DFS. A counter guard none of whose labels leaves its
  loop fails under the distinct `counter-guard-without-exit-edge` condition (DEC-05 D4),
  which subsumes the base condition for its own SCC. On a pass the witness carries the
  S-element inventory, a re-checkable acyclicity certificate, and — per PD-011,
  unconditionally — the B-capped cycle census (B = 16; self-loops and parallel label-edges
  counted per T-W-SPEC §6.3), with the structured `cycle-census-capped` note when the cap
  aborts it. A justified `recursion_limit` covering cycles no element witness reaches is a
  **pass with a WARNING-grade note** (`scc-covered-only-by-recursion-limit`), one note per
  residual SCC with its representative cycle. Every claim states witness **presence** only:
  what a run does at runtime is never claimed, and the attested components are recorded and
  trusted, never checked.
- **The DEC-23 (PD-037 Q2) envelope extensions** that ride with it: `WitnessNoteKind`
  gains the fifth member `counter-key-not-qualified` — a recognized guard whose counter is
  absent from the state schema or not integer-compatible now surfaces the near-miss with
  the guard edge, the unmatched identifier and (for the wrong-type case) the declared
  type, so a misspelled counter never silently shrinks coverage — and `Failure`/`CoFailure`
  gain the structured same-property `notes` channel, carried unconditionally whenever the
  P-02 result is fail. `WitnessNote` carries the per-kind evidence fields
  (`guard_edge`/`identifier`/`declared_type`; `node`/`key`), and the report-format spec's
  rendering catalog names the new kind.

- **The 13-cell compatibility matrix, and the `compat-test` / `compat-cell-N` extras that pin
  it** (card GOV-04). CI stops testing four hand-written corner cells and starts exercising the
  compatibility surface the package actually promises: Python 3.10, 3.11, 3.12 and 3.13 across
  three pinned langgraph/langchain-core pairings — **twelve blocking cells** — plus one
  non-blocking `--pre` early-warning cell on 3.13. Every cell runs all four gates (`ruff check`,
  `ruff format --check`, `mypy`, `pytest`), not just the test suite: the substrate a cell pins
  changes what mypy resolves, so a cell that ran only `pytest` would leave the type surface
  unchecked on eleven cells of twelve.

  **The pins live in `pyproject.toml`, and they include transitives.** A matrix cell in the
  workflow carries a cell *number* and nothing else — `pip install -e ".[dev,compat-cell-1]"` —
  so there is exactly one place a cell's substrate is written down, and reproducing a CI cell
  locally is that same command. One extra per cell, because one extra cannot hold three: the
  cells pin the same distributions to different versions, so a single requirement set carrying
  all three is unsatisfiable by construction. `compat-test` is the newest frozen pair (the same
  pins as `compat-cell-3`), so `pip install "gebra[compat-test]"` installs a real cell rather
  than warning that the extra does not exist.

  Cell 1 pins `langgraph-checkpoint==4.0.3` — a bound, not a resolved value. Checkpoint 4.1.0
  changed a module-level `Reviver()` to `Reviver(allowed_objects="core")`, and that parameter
  first exists in the langchain-core 1.2 line, so an unbounded cell 1 floats to 4.1.1 and dies
  at `import langgraph.graph`. No resolver prevents it: checkpoint declares only
  `langchain-core>=0.2.38` and langgraph 1.0.10 declares `langgraph-checkpoint<5.0.0`, and the
  broken combination satisfies both. pydantic is pinned per cell (2.13.4 in all three today)
  rather than once for the matrix, because that agreement is a property of today's resolution
  and not a durable one. The values are **candidate pins**, marked as such at the extras
  themselves; they re-resolve when the tested matrix is frozen.

  **The `--pre` cell is unpinned, uncached and non-blocking, all three deliberately.** It
  installs `--pre langgraph langchain-core` fresh on every run — pinning or caching it would
  delete the early warning it exists to give — and a failure never blocks the run. It is also
  never silent: each gate reports its own outcome, and a red gate writes the resolved substrate
  and every outcome to the job summary and raises a warning annotation naming the
  supported-range review it routes to.

  `tests/test_compat_matrix.py` holds the workflow and the extras to each other — the cell
  count, the four gates per cell, the pin values, the transitive bounds, that no cell pins a
  yanked release, that no blocking cell is allowed to fail, and that each cell's pair is a
  *tested* pairing by `gebra.extraction.compat`'s own classification (the runtime check and the
  CI pins are separately derived from the same ranges, and must agree). It reads TOML and YAML
  and nothing else — no install, no build, no execution (WA-07).

  **What the new cells report today, stated rather than implied.** Every cell was run locally,
  step for step, before this landed. All 13 pass `ruff check` and `ruff format --check`, and
  cell 3 (langgraph 1.2.10 + langchain-core 1.5.3) passes the test suite on 3.10, 3.12 and 3.13,
  as does the `--pre` cell. Three things are red, none of them a packaging or substrate defect:

  - Cells 1 and 2 fail 36 extraction tests on every Python, from two causes rather than one.
    Fifteen are `tests/sample_workflows/sentinel_compiled.py` building its fixtures with
    langgraph 1.2-era builder APIs (`set_node_defaults`, `add_node(..., error_handler=...)`)
    that the 1.0.x and 1.1.x builders do not have. The other twenty-one, in
    `tests/extraction/test_digests.py`, have **no identified cause yet** — that module does not
    touch the compiled sentinel, so it is a separate investigation, not a cascade. Either way
    those pairings are inside the declared compatibility promise and had never actually been
    exercised.
  - All three 3.11 cells fail one further test that passes on 3.10, 3.12 and 3.13 with the same
    substrates — a CPython parse-depth difference, reproducible with the standard library
    alone, on the interpreter axis the old two-Python corner matrix could not see.
  - `mypy` is red on all 13 cells, and in the pre-existing `typecheck` job, for a reason that
    predates this card entirely: from a *cold* cache it reports two `--strict` errors whose
    message text carries a lone surrogate, and then crashes writing that text into its own
    cache — on a strict-UTF-8 pipe, which is what CI log capture is, it crashes while printing
    them, so the job shows an opaque internal error rather than the two lines behind it. A warm
    cache reports success, which is why it had gone unnoticed; a CI runner is always cold.
    Reproduce with `mypy --no-incremental`.

  All of it is left **blocking** rather than downgraded, which is what the version-compatibility
  policy requires. Closing each gap is separate, tracked work.

- **`docs/specs/CLI-SPEC.md` — the `gebra` command-line interface** (card CLI-02). The second
  of D-12's two contract artifacts: the verb set, how an invocation names what it operates on,
  the exit codes it returns, and the conventions its diagnostics follow. Like its sibling it is
  a specification, not an implementation — there is no `gebra` command, the package declares no
  console script, and the document says so.

  **Five verbs, and the fifth is `history`.** `verify | snapshot | diff | display | history`,
  per the CLI-D4 ruling (PD-033) that retired `trace` before it shipped — not as an alias or a
  deprecation shim, but as a name that does not exist. Each verb gets its arguments, its flags,
  what it writes and where, and its failure modes; Appendix A consolidates every flag against
  every verb, including the two absences (`snapshot`/`diff` have no `--format`; no verb has
  property selection or a config file) that are decisions rather than oversights.

  **A complete exit-code table.** PROPERTY-CATALOG-SPEC §0.2's three codes, restated and then
  assigned per verb with the condition in every cell — including the cells that read *never*,
  because `display` and `history` reach no gate. `verify` returns `gate.exit_code` from the run
  report and derives nothing beside it; `snapshot` applies §0.2's own recording refusal by
  reading `gate.snapshot_eligible`, with no flag to bypass it; `diff --exit-code` is an opt-in
  difference signal that carries no safe/breaking claim, since P-12 stays deferred and the
  marker renders as *not checked*. Usage errors are exit `2`, an interrupt is `130`, and a
  crash is a tool error rather than a finding.

  **Subject resolution, decided.** Three input modes matching the run report's own
  `Subject.input_mode` — a live import target, an IR document, a stored version — reached by one
  positional target whose grammar decides the mode (V.S.F.E label, then IR suffix, then import
  reference; the ordering is normative and the regexes are executed by a test), with explicit
  `--ir`/`--import`/`--snapshot` selectors that skip detection. Resolving an import target
  imports the module and reads the attribute — and then **refuses anything that is not already
  a workflow object** unless the invocation passed `--call`, which is the one path on which the
  CLI executes user code, calls once with no arguments, and probes no signature (a signature
  probe runs user code too, and "takes no arguments" does not tell a graph factory apart from
  an application entry point). The three verbs that can reach a live object each carry a
  never-invokes tripwire obligation in the spec, in the `BaseException`-sentinel,
  record-before-raise shape, asserted on the recorded call list rather than on an exit code.

  **Diagnostics per PD-031**, with `rich`, a degradation matrix covering `NO_COLOR`,
  `TERM=dumb`, non-tty capture and the explicit overrides, a stream split that keeps
  `--format json` output parseable, multi-error reporting in one pass, and did-you-mean
  suggestions scoped to closed vocabularies and to display only. The source anchors D-12 wanted
  are declared absent rather than faked: IR 1.0 carries no spans.

  **No configuration file, and no `GEBRA_*` environment variables** — the command line is the
  whole policy surface, `gebra.toml` stays the annotation sidecar it already is, and an
  invisible input to a CI gate is one a reviewer cannot see. `tests/docs/test_cli_spec.py`
  holds the document to the package: the verb set, the exit-code table's completeness, the
  input modes and tool-error stages read out of REPORT-FORMAT-SPEC's own model stubs, the
  disjointness of the two target grammars, and every package symbol the spec names.

- **`docs/specs/REPORT-FORMAT-SPEC.md` — the run-level report format** (card CLI-01). The
  contract PROPERTY-CATALOG-SPEC §0.3 hands out at its scope boundary: the wrapper around all
  thirteen `PropertyReport`s, plus IR identity, exit-code derivation and the serialization
  profile. It is a specification, not an implementation — no `gebra` command exists yet, and
  the document says so.

  **One document, three surfaces** (per PD-015, the CLI-D1 ruling): the native JSON of
  `--format json` is the run report itself, lossless; the default terminal output is a
  rendering of it; `--format sarif` is a lossy, findings-only projection. The wrapper is
  fixed as normative model stubs — `RunReport{report_format, tool, subject, properties, gate,
  error?}`, whose thirteen `properties` entries are the `NotImplementedMarker | PropertyReport`
  union `run_property()` already returns — with a `report_format` versioning policy and a
  serialization profile that carries no wall-clock field, so a report over one unchanged
  workflow is byte-reproducible.

  **Exit codes, derived once.** §0.2's ladder over a whole run: which records count as
  findings, how strict mode reaches WARNING failures, co-failures, advisories *and*
  warning-grade witness notes (matching on the record's owning property, not its host
  report), why promotion never rewrites the record, and why a missing wedge validator is a
  tool error rather than a thin gate. Snapshot eligibility is carried as a field so the CLI
  and the snapshot engines read one rule.

  **A rendering for every §0.3 variant.** Each of the 36 envelope models — five witnesses and
  their substructures, the failure records, the six anchors and six concrete locations, the
  not-implemented marker — has a row stating what the native JSON, the human surface and the
  SARIF projection do with it, including where SARIF drops it and why. Layout stays the
  renderer's; the fact set and the honest-claims copy rules do not.
  `tests/docs/test_report_format_spec.py` holds the document to the live models: a variant with
  no row, or a SARIF rule table that disagrees with the §0.4 registry about a severity or a
  claim class, fails a test.

  **Appendix A restates the SARIF mapping as an exporter contract**, with the `rules[]` catalog
  derived from the §0.4 registry's thirteen *emittable* condition IDs (held names never get a
  rule), fingerprint construction, and one honest gap: IR 1.0 carries no source spans, so
  results carry logical locations only and a Phase-0 SARIF log may not surface as GitHub
  code-scanning annotations. Fabricating an anchor to satisfy the ingestion path is refused.
  The optional `sarif-full` profile stays deferred.

  **§6 ratifies SD-07's audit-export schema**: the per-version export at
  `.gebra/reports/<version>.report.json` is the same `RunReport` in a snapshot profile, so
  there is no second schema and no second version line to keep in step.

- **Mutation operators and the contract/advisory metaproperty suite — `gebra.testing.mutations`**
  — the adversarial half of the hypothesis work: an operator takes a well-formed draw, breaks
  exactly one property at exactly one point, and hands back the verdict the validator that owns
  it must reach:

  ```python
  from hypothesis import given

  from gebra.testing.mutations import Mutation, dataflow_mutations
  from gebra.verify.properties.dataflow_completeness import check_dataflow_completeness


  @given(mutation=dataflow_mutations())
  def test_p04_says_what_the_operator_injected(mutation: Mutation) -> None:
      assert check_dataflow_completeness(mutation.origin).result == "pass"

      report = check_dataflow_completeness(mutation.ir)

      assert (report.result == "fail") == mutation.breaking
      if mutation.breaking:
          assert report.failure.property_condition == mutation.condition
          assert report.failure.location.node == mutation.node
  ```

  **Seventeen operators over the three contract and advisory validators.** P-04
  `dataflow-completeness`: a read no path writes, a node that writes only what it reads
  (first-arrival semantics), the `optional: true` boundary flip, a universally-written key, and
  a read of a key outside Σ. P-06 `effect-safety`: an unprotected trigger tag in a retry region
  and on a fresh cycle, the FATAL `irreversible` + keyless combination, an idempotency key that
  does not bind, a compensation hook that resolves to nothing — plus the two protections that
  discharge the obligation. P-08 `determinism-replay`: a bare claim on a node whose effects
  evidence a remote provider call, an unpinned or nonzero temperature, the two coherent claims,
  and the explicit `deterministic: false` disclaimer.

  **"Breaks exactly one property", made checkable.** A `Mutation` carries the *normalized*
  origin as well as the mutant, so the claim is about the pair: between them the only verdict
  that moves is the operator's target, and it moves exactly when the operator is a breaking one.
  That is asserted at scale over every operator, P-01 included — so a contract or advisory
  mutation never quietly damages the topology the other verdicts are defined over.

  **Thirty metaproperties, each at 1000 examples with no health check suppressed**
  (`tests/testing/test_metaproperties_contract.py`), against a target of twenty. They cover the
  must-write analysis and the validity of the path it attributes a violation to; the protection
  lattice and the reality of every cycle P-06 names; PROPERTY-CATALOG-SPEC §8.7's "must not
  couple to topology", mechanized by rewiring the graph under the advisory and comparing the
  report; and, over every operator at once, validator determinism, §0.4 condition-ID closure
  with the registry's own severity and claim-class grading, §0.3 envelope round-tripping and
  packaging, and the shared-graph-model seam. The count is machine-checked against the module,
  as is the example count, so a deleted metaproperty or a quietly reduced budget fails a test
  rather than weakening a claim that keeps its name.

  **`hypothesis` stays a development dependency**, on the same terms as the strategy library:
  `gebra.testing` does not import this module, and importing `gebra.testing.mutations` without
  hypothesis raises an `ImportError` naming this module and the extra.
  **Nothing here executes a workflow node, a model call or document content** (WA-07): the
  operators rewrite frozen pydantic values into new frozen pydantic values through the
  constructors, and everything run is in-repo and hermetic — the wedge validators and the shared
  graph pre-analysis, over serialized IR. The tripwire's guarded child now runs
  P-04, P-06 and P-08 over deliberately broken IR — a dangling compensation hook, an unwritten
  read, a determinism claim on a remote-provider node — in an interpreter where a substrate
  import, a socket and a name resolution each raise.

- **Hypothesis strategies for well-formed IR — `gebra.testing.strategies`** — generation for
  the properties a fixture corpus cannot cover, because the interesting shape space is larger
  than any hand-written set of files:

  ```python
  from hypothesis import given

  from gebra.ir import WorkflowIR
  from gebra.ir.canonical import graph_version
  from gebra.testing.strategies import WIDE_ENVELOPE, workflow_irs


  @given(ir=workflow_irs())
  def test_every_well_formed_workflow_has_a_digest(ir: WorkflowIR) -> None:
      assert graph_version(ir).startswith("sha256:")


  @given(ir=workflow_irs(envelope=WIDE_ENVELOPE))  # denser graphs, deeper ids
  def test_the_same_over_bigger_shapes(ir: WorkflowIR) -> None:
      assert graph_version(ir).startswith("sha256:")
  ```

  **What every draw satisfies**, tested rather than asserted in prose: it validates at
  `ir_version` 1.0 and reloads identically through `dump_json`/`load_json`; every
  `nodes[].id` is grammatical under IR-SPEC §5 and the ids are distinct; every reference
  resolves — `entry`, `finish`, an edge's `from`, a `normal`/`send` edge's `to`, every
  `path_map` value, `runtime.interrupts`, `annotations.compensation.hook`; the graph is
  **P-01 clean**, checked by running `graph-well-formed` itself over each draw rather than by
  re-deriving its conditions; the IR-SPEC §2.3 cross-field obligations hold
  (`input`/`output` ⊆ `keys(state)`, `idempotent.key` ∈ `input`); and every scalar is inside
  the §6.3 exact ranges, so `graph_version` never refuses a draw. The conjunction runs at
  1000 examples on each of the three size envelopes with no health check suppressed.
  **Verdicts other than P-01's are deliberately free.** A draw may or may not have a
  termination witness, complete dataflow, safe effects or pinned determinism — that variation
  is what the mutation suites will range over, and PROPERTY-CATALOG-SPEC §0.3 defines those
  validators over P-01-clean topology, which is what the strategies supply.
  **Sizes are envelopes, not knobs scattered through the code.** `SizeEnvelope` is a frozen
  record of maxima with three presets (`MINIMAL_ENVELOPE`, `DEFAULT_ENVELOPE`,
  `WIDE_ENVELOPE`); the minima are structural, which is what makes every counterexample shrink
  to the same floor — one node, `entry == finish ==` that node, and nothing else. Composition
  seams are explicit: `topologies()` yields the graph before any content is attached, and
  `workflow_irs()` takes a topology or a state schema to build around.
  **`hypothesis` stays a development dependency.** `gebra.testing` does not import this module,
  so `import gebra.testing` needs no hypothesis (test-proven in an interpreter where importing
  it raises); importing `gebra.testing.strategies` without it raises an `ImportError` that says
  which package and which extra.
  **Nothing here executes anything** (WA-07): the strategies build frozen pydantic values out
  of generated primitives, and the WA-07 tripwire's guarded child now generates from them and
  runs P-01 over each draw in an interpreter where a substrate import, a socket and a name
  resolution each raise.

- **`gebra.extract()` checks the installed substrate against the tested version matrix** —
  once per process, on the first call, per VERSION-COMPAT.md §4:

  ```python
  import gebra

  gebra.extract(builder)  # langgraph 1.0.5 + langchain-core 1.3.0: both in range, untested
  # UserWarning (gebra.extraction.GebraVersionWarning): gebra has not been tested against
  # this exact substrate pairing — …

  gebra.extract(builder)  # same process, second call: silent — the warning is warn-once
  ```

  **Three outcomes, never a fourth.** A pairing inside one of VERSION-COMPAT §1's three
  frozen cells, on a tested Python (3.10-3.13), is silent. An install where every package is
  individually within its declared `>=1.0,<2.0` range (Python has no declared ceiling) but
  the *pairing* is untested — or Python is above 3.13 — warns `GebraVersionWarning` once per
  process, never more. An install outside the declared range (`langgraph`/`langchain-core`
  `<1.0` or `>=2.0`, or Python `<3.10`) proceeds best-effort: no Python warning, but every
  envelope produced while the install stays out of range carries an `unsupported-construct`
  extraction warning naming the installed versions — an envelope is a record of one
  extraction, so the fact rides every one of them, not just the first.
  **`import gebra` never runs this check and never fails on version grounds.** The warning
  and the envelope fact are wired into `extract()` alone; a bare `import gebra` never
  reaches either, checked with warnings promoted to errors (`python -W error -c "import
  gebra"`) and by asserting a bare import never calls the version reader at all.
  **Nothing here imports langgraph or langchain-core.** Only their installed-distribution
  *metadata* (`importlib.metadata.version`) and `sys.version_info` are read.

- **A store's version history is queryable — `gebra.lineage.lineage`** — every version a
  `.gebra/` store holds, in the store's own order, with its digest, when it landed, and the
  V.S.F.E step from the version before it:

  ```python
  from gebra.lineage import dump_lineage, lineage

  history = lineage(store)

  history.versions  # ('1.0.0.0', '1.1.1.0', '1.1.2.0', '1.1.2.1')
  history.newest.graph_version  # 'sha256:296bc4bf…'
  history.newest.step.bump_class  # (Component.E,)
  history.newest.step.content_changed  # True

  lineage(store, limit=2).versions  # the two most recent
  lineage(store, since="1.1.1.0", until="1.1.2.0").versions
  dump_lineage(history)  # canonical JSON, byte-stable
  ```

  **A listing reads one file.** It opens `meta.yaml` and never a snapshot, so listing a
  hundred versions is one read — and what it reports is what the *index* records. Whether
  each snapshot file still hashes to the digest beside it is a different question with its
  own answer, `SnapshotStore.check()`.
  **Two different questions about a pair, and both are available.** `step.bump_class` is what
  the two *labels* record — which of V, S, F and E counts higher than on the row before.
  `gebra.lineage.compare(store, before, after)` is what the *content* says: both snapshots
  read and run through `workflow_diff`. Nothing in the store makes a label describe what
  changed, so the two can disagree over S, F and E, and neither is quietly preferred. They are
  comparable over those three and nowhere else: a diff never reports V, since the frozen
  scheme defines S, F and E and says nothing about what V counts — so a `1.x → 2.x` step is
  not a disagreement, it is outside the domain a diff speaks about. A step also reports which
  counters went *down*, because a history is not required to be label-monotonic, and reports
  nothing at all for a label outside the V.S.F.E grammar — the store's floor on a label is
  path-safety, not that grammar, so a listing stays total over what the store accepts.
  **One order, and a window that never lies about the whole.** Oldest first, the store's own
  append order; `since`/`until` are inclusive anchors and `limit` keeps the most recent rows.
  Whatever the window, `total`, `omitted_before`, `omitted_after` and each row's absolute
  `index` ride along, and a page's first row still reports its true predecessor in the store.
  **The output is a stable document.** `dump_lineage` emits canonical JSON through the same
  RFC 8785 emitter the content digest goes through, with one trailing newline, so a history
  can be held in a golden file; `lineage_document` is the same shape as a mapping. Members
  that do not apply are absent rather than null — no step on the oldest version, no bump
  class between labels that are not both V.S.F.E — so the mapping and its text describe one
  shape exactly.
  **Nothing here grades a change.** A step names which counters moved; a comparison returns a
  diff carrying the deferred-P-12 marker where a safe/breaking classification would sit.
  This is the engine, not a command: which verb exposes it, and what that verb's output looks
  like, is the CLI track's open question.

- **A diff says which V.S.F.E counters a change bumps — `gebra.diff.workflow_diff`** — the
  topology diff below, plus the contract and state-schema deltas, plus the bump class
  derived from them:

  ```python
  from gebra.diff import workflow_diff
  from gebra.versioning import Version

  diff = workflow_diff(store.read("1.4.2.0"), working_ir)

  diff.contracts.changed
  # (NodeContractChanged(node="book_flight", present_before=True, present_after=True,
  #                      slots=(SlotChange(slot="effect", before='["network"]',
  #                                        after='["billable","irreversible"]'),)),)
  diff.state.added
  # (StateKeyRef(key="hotel", declaration=KeyDeclaration(type="str", optional=True)),)
  diff.bump_class
  # frozenset({Component.F, Component.E})
  str(diff.bump(Version.parse("1.4.2.0")))
  # '1.4.3.1'
  ```

  **The class is read off the deltas, and it agrees with the version engine.** S when the
  topology moved, F when a node contract or the graph-level `runtime` block did, E when the
  state schema did. That is checked against `gebra.versioning`'s own `changed_components`
  on every constructed pair and over generated ones, in both directions — a component the
  diff failed to report would put a second workflow content under a label that already
  names one, and a label is a snapshot's file name.
  **Contract changes are reported slot by slot, valued in the canonical JSON the digest
  sees.** `effect`, `deterministic`, `variant`, `retry_policy`, `prompt_digest` and the rest
  each report their two sides; a node that gained or lost its `annotations` object entirely
  reports that too, since an empty contract and no contract are different content. State
  keys report per key, split into `type`, `reducer` and `optional`, so a key kept and
  re-declared reads as a retype rather than as a removal and an addition.
  **One flag exists for a change no routing graph can show.** Conditional edges are
  label-expanded before any graph algorithm runs, so merging two routers into one — or
  splitting one into two — leaves every route identical while the authored `edges` array,
  and with it the content digest, moves. `diff.regrouped` says so, which is what keeps the
  derived S bump honest.
  **A workflow that declares one node id twice is refused, not diffed.** Node ids must be
  unique within a document; every delta here is anchored on node identity, and such a document
  has none to anchor on — so it raises, naming the rule, rather than report a collapsed
  answer. Nothing extraction produces can hit this: substrate node names are dictionary keys,
  and it is reachable only by hand-building an IR.
  **No part of the output grades the change.** Every diff carries the property registry's
  own structured marker for P-12 `evolution-safety` — `status="deferred-to-phase-1"` — in
  the slot where a classification would sit. Phase 0 ships no safe/breaking classifier, and
  a test sweeps every string a diff renders to keep it that way.

- **Two workflow versions can be structurally diffed — `gebra.diff.topology_diff`** — a
  topology diff over networkx between two snapshots or IRs, reporting nodes and edges added,
  removed and rewired:

  ```python
  from gebra.diff import topology_diff

  diff = topology_diff(store.read("1.0.0.0"), store.read("1.1.0.0"))

  diff.nodes.added
  # ("audit",)
  diff.nodes.rewired
  # ("report",) — kept its identity, its connections moved
  diff.edges.changed
  # (EdgeChanged(kind="conditional", source="plan", label="done",
  #              target_before="work", target_after="audit", ...),)
  ```

  **The diff is anchored on node identity and on `graph_version`.** A node is its id and
  nothing else, so a renamed node is a new node — one removal plus one addition, never a
  fuzzy match. Both sides are named by their recomputed content digest: equal digests
  short-circuit to the empty diff, and each side taken from a snapshot carries its V.S.F.E
  label on the anchor. A snapshot whose stored digest disagrees with its own IR is refused
  rather than diffed under a wrong anchor.
  **"Changed" needs a persisting authored identity.** A router label whose target or guard
  moved, or the one remaining out-edge of a node whose target or guard moved, reports as a
  change with both sides shown; everything else — an edge re-kinded, a label renamed — is
  a removal plus an addition, because nothing authored ties the two sides together.
  **What the diff sees is the expanded routing graph, compared the way the digest compares
  content.** Reordered nodes or edges and a duplicated `entry` member are not changes here,
  exactly as they are not `graph_version` changes. And whenever the diff reports anything,
  the version engine's S counter moves for the same pair.
  **An empty topology diff does not mean nothing changed** — it means the expanded topology
  graph did not. Contract and state-schema changes are outside *this* function's scope, and
  so is re-grouping inside the `edges` field itself: two routers merged into one with every
  labeled route preserved keep the same graph, while the digest — and the S counter, which
  counts the authored field — still move. `workflow_diff` above covers all three.
  **No part of the diff calls a change safe.** It reports structure — what was added,
  removed, rewired — and nothing about what the change means.

- **Version numbers can be read, compared and derived — `gebra.versioning`** — the V.S.F.E
  scheme (S for topology, F for node contracts, E for the state schema) as a small engine
  that takes two IRs and a label and answers what the next label is:

  ```python
  from gebra.versioning import Version, changed_components, next_version

  changed_components(stored_ir, working_ir)
  # frozenset({Component.S, Component.E})   — the topology and the state schema moved
  str(next_version(Version.parse("1.4.2.0"), stored_ir, working_ir))
  # '1.5.2.1'
  ```

  **A label says which part of the workflow moved.** S counts topology changes — nodes,
  edges, START/END wiring; F counts contract changes — a node's `@gebra.effect`,
  `@gebra.deterministic`, `@gebra.variant` and the rest, plus the graph-level `runtime`
  block; E counts state-schema changes. Reading `1.4.2.0 → 1.5.2.1` tells you the topology
  and the schema moved and the contracts did not, before you open a diff. A prompt-body edit
  moves F: `prompt_digest` is part of a node's contract, so an edited prompt is a changed
  contract, not an invisible one.
  **The counters are independent — a bump resets nothing.** One change can move more than
  one of them, and the F counter still reads how many contract changes this workflow has
  seen since it was first snapshotted. Any change moves the version strictly forward, so
  sorting versions and sorting by when they were taken give the same order.
  **The comparison is by content, not by how the file was written.** Nodes listed in
  another order, an `entry` written as a one-element list, a state value written in its
  object form instead of as a bare type name — none of these is a new version, because none
  of them changes `graph_version`. The engine compares the same canonical form the digest is
  taken over, so the two do not disagree about whether a workflow changed.
  **Adding or removing a node moves S and F together**: the topology gained a vertex and the
  contract set gained a member (an empty one, if the node carries no contract). A rename is
  the same case — node identity is structural, so a renamed node is a new node.
  **`V` is yours.** Nothing in a workflow bumps the leading component; the engine carries it
  through untouched, for whatever generation you want to mark by hand.
  **What a version does not tell you** is *what* changed — for topology that is
  `gebra.diff`'s structural diff; contract and state-schema deltas have no diff engine yet
  — or whether a change is safe or breaking. No part of this classifies a change as safe.

- **A workflow's IR can be written to a `.gebra/` snapshot store and read back** —
  `gebra.store` persists an IR under the snapshot envelope (`version`, `extracted_from`,
  `graph_version`) and reads it back equal to what was written:

  ```python
  from gebra.store import ExtractedFrom, Snapshot, SnapshotStore

  snapshot = Snapshot.of(
      ir,
      version="1.0.0.0",
      extracted_from=ExtractedFrom(
          source="travel_booking:build_graph",
          extractor_version="0.0.1.dev0",
          extracted_at="2026-08-04T09:00:00Z",
      ),
  )
  store = SnapshotStore.for_project(project_root)
  store.write(snapshot)  # .gebra/snapshots/1.0.0.0.yaml + .gebra/meta.yaml
  store.read("1.0.0.0") == snapshot
  # True
  ```

  **The files are meant to be committed.** One snapshot per version, YAML in your models'
  own field order, block style, non-ASCII left as itself, LF endings, one trailing newline —
  so `git diff` on `.gebra/` shows what changed in the workflow rather than what the emitter
  felt like doing that morning. The same snapshot written twice produces byte-identical
  files, in the same process or in two runs under different `PYTHONHASHSEED`s: nothing in
  the store reads a clock, iterates a `set`, or otherwise varies per run. A write is a
  function of its arguments.
  **Every write is atomic** — the text goes to a temp file in the target's own directory, is
  flushed and `fsync`ed, and is then swapped in with `os.replace`. A reader never sees half
  a document. Across the two files a write touches, the snapshot lands before the index, so
  an interruption between them leaves a snapshot file the index does not mention — which
  every reader ignores, and which re-running the write completes. `SnapshotStore.check()`
  reports the whole store's state in one call, separating actual problems from that kind of
  harmless leftover.
  **A snapshot's `graph_version` is checked against its own IR** on every write and every
  read — recompute and string-compare, IR-SPEC §6.1 step 9. Editing the IR inside a stored
  file without touching its digest is caught rather than believed. Nothing is repaired
  behind your back: a damaged file is reported with a code you can branch on, and
  `read(version, verify=False)` is there for when you need to look at what is wrong.
  **A prompt edit is a new snapshot, not a silent overwrite.** Because `prompt_digest` and
  `config_digest` are inside the hash scope, two versions of a workflow that differ only in
  prompt text carry different `graph_version`s and land as two distinct files. With those
  slots empty they would be the same document — node bodies are opaque to the IR — which is
  exactly the gap those digests close. The prompt text itself is not in the file; only the
  fingerprint is.
  **The version label is a string this layer stores and never parses.** Parsing, comparing
  and bumping it is `gebra.versioning`'s job (below); deciding which version a newly
  extracted workflow gets, structural diff between two snapshots, the audit export under
  `.gebra/reports/`, and the `gebra snapshot` command are all still to come. What the label
  is checked for here is that it can safely be a file name.

- **A prompt edit changes `graph_version`** — nodes bound to a prompt template or to a chat
  model now carry `prompt_digest` / `config_digest`, so editing prompt text or a generation
  parameter moves the workflow's version exactly as editing an edge does:

  ```python
  chain = ChatPromptTemplate.from_messages([("system", "Be terse.")]) | model
  envelope = gebra.extract(chain)

  envelope.ir.nodes[0].annotations.prompt_digest
  # 'sha256:9c4f…'
  envelope.ir.nodes[1].annotations.config_digest
  # 'sha256:c7dd…'
  ```

  **The prompt itself never enters the IR** — only the fingerprint. Nothing gebra writes down
  contains your prompt text, your system message, or a value from your model config; a
  workflow's extracted document stays safe to commit, diff and publish. That is also why the
  digests exist: without them two workflows differing only in prompt text extract to identical
  documents with identical versions.
  **The digest is over a fixed projection, not over whatever a library happens to serialize.**
  A string template digests the exact UTF-8 bytes of its template — no trimming, no
  normalization. A chat template digests a canonical form over its messages in the order you
  wrote them, covering role-tagged message templates, `MessagesPlaceholder`, and static
  `SystemMessage`/`HumanMessage`/`AIMessage`/`ChatMessage`/`ToolMessage`. A model digests its
  class identity, its declared fields, and the kwargs of any `.bind()`-style wrapper around it
  (outermost wins), with secret-typed fields left out and `with_config` metadata excluded.
  **Two runs on two machines give the same digest.** Nothing time-, address- or
  environment-dependent reaches the bytes: a value gebra cannot represent in JSON is recorded
  by its *class name* rather than by `repr()` (which would embed a memory address), a
  `set`-valued parameter is ordered by content rather than by Python's per-process hash order,
  and the digest projection itself calls no property, method or `repr` on your model or your
  prompt — it reads declared pydantic fields and template attributes only. (One honest edge:
  Python lets a class override attribute access itself — a base-class `@property` shadowing a
  declared field, or a custom `__getattr__` — and such code runs on *any* attribute read;
  gebra reads the declared fields as pydantic defines them and does not scan for overrides.)
  **Two things it deliberately does not notice**, so they are worth stating: `template_format`
  and `input_variables`/`partial_variables` are not digested (two templates with identical text
  share a digest), and neither is anything passed through `with_config`.
  **One thing it does notice that may surprise you**: LangChain stamps its own version into a
  chat model's `metadata` field when you construct it, and that field is part of the config
  gebra digests — so upgrading `langchain-core` changes `config_digest`, and with it
  `graph_version`, for every model-bearing workflow.
  **Where a digest cannot be computed, it is absent and said so**: a prompt-template class
  outside the recognised set (a few-shot template, an image content part) leaves the slot empty
  and reports `unsupported-construct` naming the class — never a partial digest over the part
  gebra understood. A model reached only through a wrapper class gebra will not read gets no
  digest, and the existing `lcel-composition-not-stock` warning is what names it. (When this
  entry first landed that included `model.bind(...)`, whose LangChain-internal subclass was kept
  opaque; the EX-16 entry under *Changed* below admits the enumerated stock subclasses and closes
  that case, so a tool-bound model does carry a `config_digest`. Nothing has released between the
  two entries — this one is left as written with the correction beside it rather than rewritten,
  since it is the record of what that change shipped.)
  Digests are never rolled up onto a parent: the node whose own bound object is the template or
  the model is the one that carries the slot.

- **`gebra.extract()` takes an LCEL chain** — the third and last object family is wired in, so
  a bare `Runnable` extracts instead of being refused:

  ```python
  chain = RunnableLambda(plan) | RunnableParallel(docs=fetch, meta=describe)
  envelope = gebra.extract(chain)

  [node.id for node in envelope.ir.nodes]
  # ['%seq[0]', '%seq[1]', '%seq[1]/%map[docs]', '%seq[1]/%map[meta]']
  ```

  **The ids are structural, not names.** A chain's steps have no user-given names, so each one
  is keyed by where it sits: `%kind[selector]`, where `kind` is what holds it (`seq`, `map`,
  `branch`, `lambda`, `retry`, `fallback`, `bind`) and `selector` is its source key when it has
  one (a `RunnableParallel` dict key) and its position when it does not. A nested chain hangs
  off its parent's id with `/`, so containment is readable straight off an id. LangChain's own
  drawing ids are fresh UUIDs on every call and are never used — gebra reads the composition
  from the objects themselves and never draws at all.
  **Re-extracting an unchanged chain gives byte-identical ids and the same `graph_version`**,
  including across separate processes. That is worth stating because it is not free: LangChain
  reports a lambda's captured runnables in an order that can differ between runs, so gebra
  derives that order from the function's own compiled form instead of taking it as given.
  **Steps you have not annotated take the conservative default.** A stitched lambda body is
  opaque, so it gets `effect: ["write"]` — never `pure`, never `idempotent` — and says so with
  an `opaque-lambda` warning naming the node id you can attach a contract to, either with
  `@gebra.contract` on the function or with a `gebra.toml` entry keyed by that id.
  **Composition gebra will not read, it reports rather than guesses**: a subclass of one of the
  seven composition types (it could answer with code of its own, which gebra never runs), a
  lambda whose captured runnables sit behind an attribute of one of your own objects, a
  composition that contains itself, and one nested deeper than 32 levels. Each is one
  `unsupported-construct` warning naming what was not read.
  **Two limits worth knowing.** A `Runnable` that is none of the seven types and composes
  nothing — a bare `RunnablePassthrough`, a chat model on its own — has no id under this
  version's vocabulary and is refused rather than given an invented one; the same object is
  extracted normally *inside* a chain, where its position names it. And a chain bound as a
  node of a `StateGraph` is still extracted as that one node: expanding it in place is not part
  of this release.

- **`gebra.extract()` takes a compiled graph** — the second of the three object families is
  wired in, so a `CompiledStateGraph` (or any other Pregel object) extracts instead of being
  refused:

  ```python
  compiled = builder.compile(interrupt_before=["book"], checkpointer=saver)
  envelope = gebra.extract(compiled)

  envelope.ir.runtime.interrupts.before  # ('book',)
  envelope.ir.runtime.checkpointer  # Checkpointer(present=True)
  ```

  **The builder is what defines the graph.** Everything about topology, state and per-node
  declarations comes from the `.builder` backreference, exactly as if you had passed the
  uncompiled builder — extracting before and after `.compile()` gives you the same nodes, the
  same edges, the same state block and the same contracts. What compiling adds is the
  `runtime` block: which nodes are interrupt-gated (a `"*"` gate is expanded to the full node
  list) and whether a checkpointer is attached. Checkpointer presence is recorded either way,
  `true` or `false`, because at the compiled level it is a known fact; at the builder level the
  slot stays absent rather than being guessed. That means a compiled workflow and the same
  workflow before compiling have **different `graph_version` digests** — snapshot one level and
  stay on it. One further difference is LangGraph's rather than gebra's, and worth knowing if
  you use `set_node_defaults`: `compile()` writes those defaults into the builder's own node
  specs, so a `retry_policy` you never declared per node appears in the IR from the moment you
  compile, whichever level you then extract. The envelope records which nodes got theirs that
  way.
  **When the two levels disagree, the builder wins and the disagreement is reported.** gebra
  cross-checks the builder's topology against the compiled graph's own drawing; if they differ,
  the IR keeps the builder's reading unchanged and a `builder-compiled-divergence` warning
  carries both readings.
  **That drawing is the one thing gebra calls, and it is gated.** Producing it walks the
  compiled graph symbolically, and on langgraph 1.2.10 that walk reaches your code in five
  places — a custom channel's `get()`, a custom checkpointer's `get_next_version()`, a node's
  cache key function, a `ChannelWrite` mapper, and a `__root__` channel's value type, which it
  *constructs*. So gebra takes the drawing only from a real LangGraph `Pregel` whose channels,
  checkpointer, cache key functions and write mappers all come from LangGraph itself, at the
  graph and at every subgraph. Otherwise the cross-check is skipped, with the reason recorded in
  the envelope's provenance — so a run with no divergence warning is never ambiguous about
  whether the comparison happened.
  **Facts the IR has no field for are recorded beside it**, not dropped: which nodes carry a
  discovered subgraph, which node-spec members were filled in by `set_node_defaults` rather than
  declared, and the error-handler map.
  **A subgraph comes across as the node that holds it.** IR 1.0 carries a discovered subgraph as
  its parent node — the child's own nodes, edges and state are not expanded — and the envelope's
  provenance names which nodes those are. That is the complete form for this version, not a
  partial one: a workflow with subgraphs is warning-free like any other and can pass a
  warning-free check. Expanding children is the next version's first feature. One limit worth
  knowing: a subgraph compiled with `checkpointer=False` is invisible to LangGraph's own
  discovery, so the recorded list is a lower bound — nothing can report what it cannot see.
  **A Pregel object with no builder extracts from the compiled level alone**, with a single
  `compiled-only-extraction` warning saying so: the topology comes from the graph's own drawing,
  the state block is absent rather than guessed, and node contracts fall to the conservative
  defaults — a `gebra.toml` entry still applies. Here the drawing is the only surface there is,
  so an object that fails the gate above is refused with a typed error instead. That includes
  `RemoteGraph`, whose `get_graph()` is an HTTP call: `gebra.extract()` never opens a network
  connection, so it declines rather than fetching.
- **Node contracts now reach the IR** — the three declaration surfaces gebra already had are
  resolved against each other, per slot, and the result lands on the node. The order is fixed:
  a `@gebra.contract` decorator wins, then a LangChain tool's own `args_schema`, then a
  `gebra.toml` entry, then shallow inference fills whatever is left:

  ```python
  @gebra.contract(reads=["query"], writes=["plan"], effects=["network"])
  def plan_step(state: State) -> State: ...


  gebra.extract(builder).ir.nodes[0].annotations
  # Annotations(input=("query",), output=("plan",), effect=("network",))
  ```

  **A lower source fills gaps; it never overrides.** A `gebra.toml` entry that sets a slot the
  decorator already set to a *different* value is kept out, and the disagreement is reported as
  an `annotation-conflict` warning naming the node, the slot, both values and both sources.
  Two sources that say the same thing are not a disagreement, and "the same thing" is decided
  on the IR's own canonical bytes — so `reads=["b", "a"]` and `reads = ["a", "b"]` are one
  declaration, and a decorator's `temperature=0.0` and a TOML `temperature = 0` are one value.
  **A contract nobody wrote as a whole is checked as a whole.** Gap-filling can assemble a
  node that is `pure` in one source and effectful in another, or whose idempotency key names a
  state key its declared reads do not include. Every node's *resolved* contract is validated
  against the same rules the decorator enforces at import time; a violation drops the
  lower-precedence half and reports an `annotation-invalid` warning naming the rule, the slots,
  the sources and the values. It is never an error — a stale sidecar degrades visibly rather
  than bricking extraction. When a heuristic input set is what a declared key was checked
  against, the report says so and nothing is dropped.
  **Contracts survive `.compile()`.** Extraction follows `functools.wraps` chains and the
  substrate's own wrappers to find the callable you decorated, so extracting a workflow before
  and after compiling it yields identical contracts (there is a committed golden for it). If
  two callables in one chain carry different contracts, the outermost wins whole and both are
  named in a warning. A user decorator that does *not* apply `functools.wraps` hides the
  declaration — indistinguishable from never having written one, which is why `functools.wraps`
  is the thing to remember.
  **Every heuristic slot says it is one.** A slot filled by inference or by the conservative
  default carries a `contract-inferred` or `contract-defaulted` warning naming the node and the
  slot, which is how a later check can tell what you declared from what gebra guessed.
  A node with no declaration anywhere therefore gets the conservative default and a warning
  saying so — `effect: ["write"]` where the node writes state, `pure: true` where nothing in
  the body says it does. That is a no-evidence-found result, not a finding about the node.
  Nothing about any of this runs your code: the wrapper chain is attribute reads, a tool's
  `args_schema` is read by pydantic introspection, and node bodies are parsed, never called.
- **The state schema in the IR** — `gebra.extract()` now fills the `state` block, so an
  extracted workflow carries what its keys are as well as how its nodes are wired.
  `TypedDict`, pydantic and dataclass state schemas are all read, and each key comes across
  with its declared type, the `Annotated[T, reducer]` merge function where it has one, and an
  `optional` flag for the keys that arrive from outside:

  ```python
  class State(TypedDict):
      task: str
      notes: Annotated[list[str], operator.add]
      draft: str


  class Input(TypedDict):
      task: str


  gebra.extract(StateGraph(State, input_schema=Input)).ir.state
  # {"task":  StateField(type="str", optional=True),
  #  "notes": StateField(type="list[str]", reducer="_operator.add"),
  #  "draft": "str"}
  ```

  **`optional` follows what your graph declares, and it is worth declaring.** It means "this
  key is there before any node runs", which is what lets dataflow analysis tell a key someone
  forgot to write from one the caller supplies. With a plain `StateGraph(State)` the input
  schema *is* the state schema — a caller may pass any key — so every key is flagged and a
  read-before-write can never be reported. Naming a narrower `input_schema=` is what makes
  that distinction, and it is the difference between an analysis that can find a missing
  writer and one that cannot. A pydantic or dataclass field with a default is flagged too,
  for the same reason: it is there before any node runs.
  A value that carries neither a reducer nor a flag is written as the bare type name
  (`"str"`), which is the IR's canonical form for it — so an extracted schema and a
  hand-written one that spelled it the long way are the same document and the same
  `graph_version`.
  Where a declared type or reducer has no spelling gebra is willing to invent — a type
  variable, an enum-valued `Literal`, a channel class of your own — **the key keeps its place
  in the schema** and carries a marker plus a warning saying what could not be read. Dropping
  it would read downstream as "no such key", which is a different and wrong thing to say
  about a key your schema declares. Managed values (`RemainingSteps` and its kind) are the
  one exception: ir 1.0 has no slot for what they mean, so they are recorded on the envelope's
  provenance rather than described wrongly in the schema — without a warning, because
  declaring one is not a defect.
  Nothing about this runs your code. The type hints are already resolved on the builder by
  the time `extract()` sees it, so no annotation is evaluated, no validator fires, no channel
  property of yours is read, and no reducer is called — only named.
- **Shallow contract inference** — the third and last source a node contract can come from,
  and the only one you write nothing for: what your node's own source already makes obvious.
  `gebra.annotations.inference` reads a node function's AST and fills at most two slots,
  `input` and `output`, from a **closed** list of five patterns — a `TypedDict`/pydantic
  *projection* annotation on the state parameter; a literal `state["k"]` or `state.k` read in
  the body; a literal dict returned; a `TypedDict` return annotation; a literal
  `Command(update={...})`. That list is the whole of it, down to the asymmetry: a pydantic
  model is read as a projection on the state parameter and not on the return, because that is
  how the spec's table is written and output keys are a claim about what you *write*. A dict
  built by a helper, a computed key, `dict(**kwargs)`, a read inside a nested function — all
  deliberately out, because the point of stopping here is that every inferred key can be
  pointed at a line in your own node, and a contract nobody declared should never be more
  confident than that.
  Two of the exclusions are worth knowing about because they look like omissions and are not.
  `def node(state: State) -> State` — the ordinary LangGraph shape — infers **nothing** from
  its annotations: naming the whole state schema says which type flows through, not which
  keys this node cares about. And with several `return`s, either every one of them is a
  literal gebra can read or the write set is abandoned wholesale; half a write set reads as a
  complete one, and that is worse than none.
  What is left over gets the conservative floor rather than a guess: a node with visible
  writes resolves to `effect: ["write"]`, and one with no write evidence at all to
  `pure: true` — which is a "nothing found", not a proof, since a write inside a helper is
  exactly what shallow analysis cannot see. "Visible" means any of the patterns above
  matching, including a return annotation that names what the node writes even when the
  bodies' returns were too dynamic to read. A node whose body could not be read at all — a
  callable object, a `functools.partial`, something compiled from a string — takes the
  `effect: ["write"]` floor, never `pure`.
  **Inference never upgrades a contract.** It cannot produce `idempotent`, `deterministic`,
  `variant`, `compensation` or `args_schema`, in any shape, ever: those unlock retry,
  memoisation, termination-witness and compensation reasoning, and they stay something you
  opt into by declaring them. And everything inference *does* fill arrives with a structured
  warning attached — `contract-inferred` with the licensing pattern for each key, or
  `contract-defaulted` with the default applied and why no pattern matched — so a validator
  can always tell an author's declaration from a guess, and so can you.
  Nothing is evaluated on the way: no annotation is resolved (a string annotation, which is
  what `from __future__ import annotations` leaves behind, is simply not read rather than
  `eval`-ed back), no import is followed, and the only file opened is the one that defines
  the node.
  As with the decorators and the sidecar, none of this reaches the IR yet: the rules that
  resolve decorator against sidecar against inference are the next piece, so today inference
  is a function you can call on a node and every node still comes back with no resolved
  contract.
- **The `gebra.toml` sidecar** — you can now declare a node's contract in a file instead of
  on the function, which is the only option when the function is not yours to decorate: a
  third-party tool, a vendored callable, a bound method of a frozen class. The vocabulary is
  the same nine slots the decorators take, spelled the same way:

  ```toml
  schema = "gebra-sidecar-v1"

  [nodes.book_flight]
  reads   = ["itinerary", "budget"]
  writes  = ["booking_ref"]
  effects = ["network", "billable", "irreversible"]
  idempotent = { key = "booking_ref" }

  [nodes."research/tools/web_search"]   # nested nodes are quoted: "/" is not a bare key
  effects = ["network"]
  ```

  Which file governs is decided once per `extract()` call and never by merging: an explicit
  `gebra.extract(workflow, sidecar="…/gebra.toml")` wins outright, and otherwise the nearest
  `gebra.toml` walking up from the current directory to your repository root — the first one
  found, and only that one. A sidecar sitting above your checkout never reaches inside it.
  The table key is the node id exactly as the IR spells it, byte for byte, case-sensitively.
  For an ordinary node that is just its name. For a nested one it is the `/`-joined path, and
  a literal `/` or `%` *inside* a name arrives already escaped (`summarize%2Fmerge`) — quote
  the key, never escape it twice. A key that matches no node in the graph gets you an
  `annotation-unknown-node` warning rather than silence, because renaming a node gives it a
  new identity and a stale key is precisely the config drift a sidecar is prone to.
  **Nothing in a sidecar can break an extraction.** A file is config, so every way it can be
  wrong is a warning: a missing file, a syntax error, a `schema` that is not
  `"gebra-sidecar-v1"` (the file is skipped entirely and named), a key that is not one of the
  nine slots, an effect tag outside `{network, write, external, irreversible, billable}` (the
  tag is dropped, the rest of the entry stands), `pure = true` next to a non-empty `effects`
  (both go — the file gives no basis to prefer one), a `deterministic` table without its
  `seed`, or a value of the wrong shape. In every case the slot is left *unset* rather than
  filled with a guess, so the lower-precedence sources can still fill it, and the warning
  says which rule was violated. Note the one thing this means: an explicit `sidecar=` path
  that does not exist warns and proceeds without it — it does not fall back to the search,
  because silently using a *different* file than the one you named is the failure worth
  preventing.
  The absolute path of the file that was used is recorded on the envelope
  (`extracted_from.sidecar`), or its absence is. Sidecar-declared contracts affect
  `graph_version`, and where the file was found depends on where you ran from — so if two
  runs disagree, this field is what tells you why. For reproducible and CI runs, pass
  `sidecar=` explicitly and assert on that field.
  As with the decorators, nothing reads these declarations into the IR yet: the rules that
  resolve decorator against sidecar against inference are the next piece, so today a sidecar
  is found, parsed, validated and recorded, and every node still comes back with no resolved
  contract.
- **Contract decorators** — you can now declare what a node does, next to the node:
  `@gebra.contract(reads=[...], writes=[...], effects=[...], pure=..., idempotent=...,
  deterministic=..., args_schema=...)`, plus the shorthands `@gebra.pure`,
  `@gebra.effect("network", "billable")`, `@gebra.idempotent` / `@gebra.idempotent(key=...)`,
  `@gebra.deterministic` / `@gebra.deterministic(seed=42, temperature=0.0)`,
  `@gebra.variant(key=..., measure=...)` and `@gebra.compensation(hook=...)`. They stack
  freely.
  A decorator attaches its declaration under one attribute (`__gebra_contract__`) and hands
  you back **the same function** — it never wraps it, never reorders anything, and never
  calls it. That is what lets a contract survive `.compile()`: LangGraph re-wraps your
  function, not a wrapper gebra slipped underneath it. It is also why decorating costs
  nothing at runtime, and why `import gebra` plus a decorator pulls in neither LangGraph nor
  the extractor.
  If a stack contradicts itself you find out when you import the module, not when you run
  `gebra verify`. Setting the same slot twice is an error even if both values agree — inside
  one author's stack there is no config drift to excuse, so a duplicate is confusion worth
  catching. `pure=True` alongside a non-empty `effects` is an error. An effect tag outside
  `{network, write, external, irreversible, billable}` is an error. And the object form of
  `deterministic` needs its `seed`: `@gebra.deterministic(temperature=0.0)` on its own
  declares nothing you could replay.
  What you *cannot* declare is as fixed as what you can. Nine slots are annotatable and the
  set is closed; reaching for anything else — `retry_policy`, `prompt_digest`,
  `config_digest`, interrupt gates, checkpointing — tells you where that value actually comes
  from, because it is extracted or computed rather than declared. Two checks are deliberately
  *not* made here: whether an idempotency key is one of the node's inputs, and whether
  `irreversible` sits alongside `idempotent=True`. Both need the fully resolved contract,
  which does not exist until extraction reads the sidecar and inference too, so both are
  warnings there rather than import errors here.
  Nothing reads these declarations yet: `gebra.extract()` still returns nodes with no
  contract. The sidecar, inference and the precedence rules that combine the three are the
  next pieces.
- **Builder extraction** — `gebra.extract(builder)` now returns a real IR for an uncompiled
  `StateGraph`. This is the first of the three object families to get its rules, and it is
  the one that matters most, because the builder is the record of what you actually wrote:
  it is read *before* `compile()` folds defaults and turns your declarations into channels,
  and `compile()` is never called on it — the graph you hand in is the graph that is read.
  What comes back is the topology you declared. Every node you added becomes a node in the
  IR, with its name escaped only where it has to be (a literal `/` or `%` in a node name is
  percent-encoded, so that a node id can always be split on `/` without knowing anything
  about it). Every plain edge becomes an edge. Every `add_conditional_edges` router becomes
  one conditional edge carrying the branch's declared name and its `path_map` — the router's
  *body* is never read and never stored, because a guard in gebra is a reference to a
  decision, not a copy of it. `add_edge(START, x)` and `set_conditional_entry_point` both
  feed `entry`; `add_edge(x, END)` feeds `finish`.
  Two things it deliberately does not do. It reads no annotations — decorators, `gebra.toml`
  and inference are all still ahead — so every node comes back with no contract rather than
  with a guessed one, and passing `sidecar=` has no effect yet. And it does not decide
  whether a router is a `Send` fan-out, which is read from declared return-type hints and is
  its own piece of work; until then a fan-out router extracts as a conditional edge over the
  same declared targets, which claims strictly less than a `send` edge would.
  Where the builder declares something the IR has no shape for, you get told. A
  `waiting_edges` join flattens to plain edges with a `barrier-flattened` warning, because
  the IR cannot say "wait for all of these" and pretending otherwise would quietly change
  what a later check means. An entry router with no `path_map` extracts to an empty `entry`
  with a warning naming the branch, because which node runs first is genuinely a runtime
  decision. A `retry_policy` whose triggers are a callable rather than declared exception
  types extracts with an empty `retry_on` *and* a warning saying the trigger set is opaque —
  read them together, because the empty list means "not knowable", not "never retries". A
  list of retry policies projects the first and says how many were dropped.
  And where it cannot produce an honest IR at all it refuses, with a `reason` code, rather
  than handing back something that looks complete: a router that declares no targets, a node
  declared with `destinations=`, or a node whose name is the empty string.
- `entry` and `finish` accept the **empty list**, and it means something specific: no entry
  or finish wiring is statically knowable. This matters for a shape that is entirely
  ordinary — a workflow that reaches its end through a router (`{"done": END}`) rather than
  through an `add_edge(x, END)` has no finish *node* to name, and it now extracts cleanly
  and without a warning, because nothing about it is undeclared. A workflow that is
  genuinely unwired extracts to the same empty form *with* a warning. Both were previously
  unrepresentable. The empty string is not a second way to spell this and is rejected.
- The extraction entry point — `gebra.extract(workflow)`, plus `gebra.extraction` for the
  types around it. This is the front door of the library, and what landed is the door
  rather than the rooms behind it: `extract()` recognises which of the three object
  families it was handed — a LangGraph `StateGraph` builder, a compiled graph (or any
  other Pregel-protocol object), an LCEL `Runnable` — and refuses anything else with a
  typed `ExtractionError` naming the type it got. It classifies by `isinstance` and two
  attribute reads, so nothing you hand it is invoked, and a builder handed in is never
  compiled: those are checked by sentinel fixtures whose every node, router and LCEL step
  raises if it is ever called.
  A compiled graph is read through its `.builder` backreference, because the builder is
  what records what you wrote; one with no reachable builder takes the compiled-only path
  instead, which says so rather than pretending to know as much.
  Refusal has four causes, each with a stable `reason` code you can branch on rather than
  a message you would have to match: the object is not one of the three families, a
  Pregel-protocol object has no usable surface at all, a builder has no nodes to extract,
  or this build carries no extraction path for that family yet. That last one is the
  common case today — the per-family paths are separate work — and it is a refusal on
  purpose: half an IR that looks whole is worse than an error.
  `extract()` returns an `ExtractionEnvelope`: the IR, where it came from, and the
  warnings. The warnings are the one closed taxonomy the specs define, spelled exactly as
  ratified (`contract-inferred`, `contract-defaulted`, `opaque-lambda`,
  `builder-compiled-divergence`, `compiled-only-extraction`, `barrier-flattened`,
  `unsupported-construct`, `annotation-conflict`, `annotation-unknown-node`,
  `annotation-invalid`), and each one is a record, never a sentence: a code, the node it
  concerns, the contract slots it names, and structured detail. That shape is what makes
  them answerable — `envelope.slot_grade(node, slot)` tells you whether a contract slot
  was declared by you or produced by inference, which is the distinction a validator has
  to know before it reasons from a value, and the one the IR itself deliberately does not
  carry. Warnings are returned rather than raised through Python's `warnings` module, so
  no filter anywhere can drop one.
  The envelope sits *around* the IR, never inside it, and that is load-bearing: the
  content hash is computed from the IR alone, so a warning, a sidecar path, or an
  extractor version can never move a `graph_version`. Checked against the frozen golden
  vector rather than against itself — an envelope carrying three warnings digests to the
  same string as the bare IR.
- The effect-safety check — `from gebra.verify import check_effect_safety`. P-06
  `effect-safety` is the fourth of the five validators to land, and it answers one question
  about a workflow: is there a node you have tagged as spending money or doing something
  permanent, sitting somewhere the graph can re-enter it, with nothing declared to make that
  safe? The
  canonical case is the booking retry: `book_flight` charges a card and files a reservation, a
  check node routes back to it on failure, and nothing says what happens on the second lap. Two
  laps, two charges. This finds it in the definition instead of in the bill.
  Only two effect tags create the obligation — `irreversible` and `billable`. A node tagged
  `network`, `external`, `audit`, or with a tag of your own is not flagged for looping; those
  tags still ride along in the report as context, because when you read a finding you want the
  node's declaration as you wrote it, not a filtered version of it.
  Two declarations discharge it, and both are checked for whether they actually bind.
  `@gebra.idempotent(key="flight_id")` counts when `flight_id` is among the node's declared
  reads — a key the node generates itself is minted fresh on every attempt and stabilises
  nothing, so that reports as unprotected. A compensation hook counts when it names a node that
  exists; a hook naming nothing is a typo, not a safety net, and the bad name rides the finding
  as evidence.
  Where the node sits changes which finding you get, not whether you get one. A node the graph
  re-enters directly on a routing decision — or that a `Send` fan-out re-dispatches, or that
  declares its own retry policy — is in a *retry region*; a node reached only after intermediate
  work on the way round is in a plain *cycle*. Both are errors, with distinct condition IDs, so
  a report tells you which shape you are looking at. A node that no loop and no declared retry
  policy can re-enter needs nothing declared, and gets no finding: this does not flag every
  irreversible effect, which is exactly the thing that would make it useless.
  One combination is rejected on its own, loop or no loop: `irreversible` together with a bare
  keyless `@gebra.idempotent`. That is a claim about a provider deduplicating, tied to no input
  Gebra can see, and it is a fatal finding on an entirely straight-line graph.
  What a pass records is the declaration, and only the declaration. Gebra reads that you
  declared a key or a hook; it does not check that your provider deduplicates, or that the hook
  undoes anything, and it never runs the node to find out. The witness lists each cycle the
  graph contains, one representative loop apiece, and one record per effect-carrying node saying
  where it sits and what protects it there.
  All six of the property's fixtures reproduce their expected report as model equality, along
  with all four mixed fixtures that exercise it — including the one where the effect finding
  rides another property's report. The cycle analysis never enumerates loops: it asks which
  region each node belongs to and picks one representative cycle per finding, so a graph with
  2^60 distinct loops through a node still returns an answer — where enumerating them would not
  return at all.
- The dataflow check — `from gebra.verify import check_dataflow_completeness`. P-04
  `dataflow-completeness` is the third of the five validators to land, and it answers one
  question about a workflow: could any routing of this definition reach a node whose declared
  read has never been supplied? The canonical case is a branch that skips a writer — a new
  "express" label routes an availability check straight to the confirmation step, which reads a
  `booking_id` only the booking node writes. The express path never writes it, and the first
  pre-held booking crashes in production. This fails it at design time instead, and names the
  path it fails on.
  **Every** path, not some path. A read is covered only when every route from the graph's entry
  to the reading node passes through a writer of that key first — so two alternative branches
  that both write it are fine, and two branches where only one writes it are not. Which branch
  a router picks at runtime is not something this decides, and it never assumes the lucky one.
  A key declared `optional` in the state schema counts as supplied at the start, which is what
  makes it a graph input.
  Order matters as much as presence. A writer wired *after* its reader supplies nothing, so the
  common ordering slip — publish the itinerary after notifying the traveller about its URL — is
  a finding, not a pass. Inside a loop the same rule applies at the first arrival: a node's own
  write never satisfies its own read, because the first iteration runs before it. That last
  point is where a shortcut would be tempting and wrong: a loop is not summarised by the set of
  keys its members eventually write. Whether a loop entered at its reader is broken and the same
  loop entered at its writer is fine are two different answers, and this gives two different
  answers.
  What a failure carries is a person's next move: the state key, the reading node, and the
  shortest actual path from the start on which nothing wrote it. Where it helps, two further
  hints ride along — the writers that *do* cover the other paths, and any writer that exists but
  sits downstream of the reader. Neither changes the verdict; both shorten the search. A clean
  graph returns the coverage list instead: one entry per reachable read, naming what covers it.
  A node no route can reach is not this check's business at all — it produces no dataflow
  finding, because the topology gate already reports the node itself and one root cause deserves
  one report.
  All six of the property's fixtures reproduce their expected report as model equality, along
  with the dataflow half of the mixed loop fixture. The every-path question is answerable at
  all because the analysis never walks the routes: it solves for what must have been written
  by the time each node runs, so a graph with 2^60 distinct paths through it still returns an
  answer — where enumerating those paths would not return at all.
- The termination-witness guard recognizer — `from gebra.verify import classify_guard`. P-02's
  first half: given the declared condition string of a router edge, it decides whether that
  string is a *counter guard* — the `'retry' if … and retry_count < 3 else 'done'` shape — and,
  when it is, says which state key is the counter, which way the bound runs, what the bound is,
  and which of the two labels the comparison gates. `qualify_counter_guard` adds the second
  question a counter guard has to answer: is that key actually in the state schema, declared as
  an integer? Only `int` counts, in either of the two spellings the schema admits; anything else
  — `float`, `number`, a sized integer, an `Optional` wrapper — is not a counter, and the guard
  contributes nothing.
  What it reads is *syntax*, and that boundary is the point. A recognized guard means the
  definition names a bound. It does not mean the bound is ever reached, that the counter is
  advanced, or that the loop stops — those are questions about a running program, and the
  condition string is opaque Python that Gebra never executes.
  Everything outside the grammar is opaque, and opaque means **nothing at all** is taken from
  the string — not the part that looked fine. A condition carrying `or`, a negation, a nested
  ternary, a call like `len(...)`, a bracket, or a quoted string literal in the middle is
  rejected whole, even when a perfectly good `retry_count < 3` is sitting inside it. That is
  deliberate: a disjunct lets the loop continue no matter what the counter says, so half-reading
  one would claim a bound that is not there. The same fail-closed rule covers `==`, negative
  bounds, unquoted labels, non-ASCII identifiers and worklist-emptiness guards — each an
  excluded shape rather than a guessed one. The else-branch of a recognized guard is never
  treated as bounded either: it is selected exactly when the test is false, which for a
  conjunction says nothing about the counter. One length limit applies for a practical reason
  rather than a grammatical one: a bound of more than 640 digits is not recognized, because
  Python cannot print an integer that long without being reconfigured, and a bound that cannot
  be printed cannot appear in a report. Every real counter bound is a handful of digits.
  All eleven guard strings the termination-witness fixtures carry classify exactly as the
  frozen spec's own validation table says they should — the six recognized ones down to the
  counter key, the bound and the gated label, cross-checked against three fixtures' recorded
  expectations, and the five deliberately-opaque ones rejected at the lexical gate. Across the
  whole 60-fixture corpus, exactly eight of the forty-eight declared router conditions are
  recognized.
- The topology gate — `from gebra.verify import check_graph_well_formed`. P-01
  `graph-well-formed` is the second of the five validators to land, and the first that reads a
  graph: over the sentinel-augmented, label-expanded model it checks that every node is
  reachable from START, that every node with no outgoing edge is wired to END, that no node
  participates in nothing at all, and that every reference — each `entry` and `finish` id, each
  edge's `from` and `to`, and every `path_map` value — names a node that exists. A clean graph
  returns a structured witness listing what was checked (the reachable set, the nodes wired to
  END, and the two conditions evidenced as empty); a broken one returns the finding a person
  should fix first, with every other finding carried alongside it rather than dropped.
  Which finding comes first is the part worth knowing. The four conditions cascade — one typo
  in a router's target strands the node behind it, which strands its reader — so the report is
  ordered by root cause, and a reference that names nothing sorts behind one anchored at a node
  you can actually open. All six of the property's fixtures reproduce their expected report as
  model equality, and so does the topology half of the all-properties-pass fixture.
  Two boundaries it holds deliberately. It **never enumerates cycles**, and it never needs to:
  one graph build, one breadth-first pass and two degree scans, so the work it does grows with
  the size of the graph and not with how many cycles are in it — a graph carrying more simple
  cycles than there are grains of sand costs the same as a straight line of the same size. And it reads
  **only** topology — no state schema, no annotations, no router condition strings — so nothing
  about a node's contract can move its verdict.
- The shared graph pre-analysis the topology-facing validators read their graph from —
  `from gebra.verify import build_graph_model`. One module builds the graph P-01
  `graph-well-formed`, P-02 `termination-witness`, P-04 `dataflow-completeness` and P-06
  `effect-safety` all open with, so they agree on it by construction rather than by four
  parallel readings of the same passages: every `path_map` label expanded into its own
  directed edge before any algorithm runs, `START`/`END` materialized as real vertices and
  wired from `entry`/`finish` and from the blessed `"END"` label literal, parallel edges and
  self-loops kept distinct (merging them would let one discharged label-edge discharge its
  sibling), and iterative Tarjan components with the condensation utilities on top —
  reachability, a topological worklist order, induced subgraphs, and one deterministic
  shortest anchor cycle per request.
  Two things it deliberately does not do. By default it **resolves nothing into existence**:
  a reference naming no node contributes no vertex and no edge, and is recorded instead —
  with the role that failed, its anchor and its label — so the validator that owns the
  finding reads it off a record rather than re-deriving it, and a cascade is reported at each
  site rather than collapsed. (What to do with such a reference is the one thing the
  properties genuinely disagree about, and the property catalog says so: two of them drop it
  and two carry it as a phantom vertex, and cross-property agreement on ill-formed input is
  explicitly not promised. So it is a parameter, not a default chosen on four validators'
  behalf.) And it **enumerates no cycles**: the mandatory path is one component pass, since a
  graph's simple-cycle count can grow faster than exponentially in its size.
  It carries no property semantics — no condition ID, no severity, no witness — and it uses
  no graph library: every traversal is iterative and stdlib-only, so deep graphs cannot
  exhaust the interpreter's recursion limit and nothing new enters `import gebra.verify`'s
  import closure.
- The golden harness — `from gebra.testing import run_corpus`, and the
  `python tools/golden_harness.py` gate that runs it in CI. Every vendored fixture becomes
  one **obligation** per property it exercises, and each obligation is compared against the
  validator that owns it as PROPERTY-CATALOG-SPEC §0.3 model equality — set-comparison on
  the fields the specs mark order-free, never string or raw-dict equality. Which fields
  those are is read off the envelope models, where each mark carries its citation, so the
  harness decides nothing about ordering itself: a permuted P-04 `coverage` matches (§4.3
  says its order is not normative) and a permuted P-02 `certificate` does not (a permutation
  of a topological order certifies nothing).
  Sixty fixtures state seventy-eight obligations. **Five of P-08's six are asserted and
  green** — its four `determinism-replay` fixtures and `mixed/10`'s determinism witness
  entry, all model equality against `check_determinism_replay`; the sixth, `mixed/03`'s two
  advisory records, is an open fidelity-matrix entry. The rest are named, counted, structured
  absences rather than passes: a property outside the Phase-0 wedge is `deferred-to-phase-1`
  citing SOW §8, and a wedge property whose validator has not been wired yet is
  `pending-validator` — the same two statuses `gebra.verify.not_implemented` reports at the
  API level, so the harness and the registry say the same thing about the same absence.
  Neither is ever rendered as a pass.
  A cross-property `mixed/` fixture's `expected:` block is a run-level composition that no
  single validator produces whole — `mixed/04`'s carries a `dataflow-completeness`
  co-failure on a `graph-well-formed` primary, which the emission constructors' ownership
  check forbids a P-01 validator from emitting — so four **projection rules** say how one
  property's share is read out of it. Each rule is data carrying its citation, and each is
  logged in the fidelity matrix.
- `docs/governance/FIDELITY-MATRIX.md` — the decision log for every place a validator and a
  fixture disagree, with its route: fix the validator, or request a fixture revision through
  R-05 sign-off recorded vault-first. The corpus is a read-only vendored contract surface,
  so a mismatch is never resolved by editing a fixture here.
  It is machine-checked rather than maintained by hand: `tools/golden_harness.py`
  cross-checks the file against a live run in both directions, so a deviation with no open
  entry fails the gate and an open entry that no longer reproduces fails it too. The four
  open entries are exactly the three R-05 calls the corpus-reconciliation ruling left open,
  rediscovered from the corpus rather than transcribed — `mixed/10`'s pre-contract P-04
  witness sub-block, `mixed/03`'s two P-08 advisories carrying a bare node location, and
  `mixed/05`'s two pair-scoped `snapshot: ir_after` records. Two closed entries record the
  loop's first completed circuit: the P-08 negatives, whose deviation the reconciliation
  pass resolved.
- The fixture corpus is reconciled to the property catalog's per-property I/O contracts —
  the single shape-reconciliation pass the catalog mandates, ruled as DEC-17 and re-vendored
  from the specification vault. Twelve fixtures carried `expected:` blocks that predated the
  contracts they are written against: P-04 and P-06 failure records without their `location`
  discriminator or their `severity`/`claim_class`, three cycle lists in traversal order
  rather than least-id-first canonical rotation, one region named `cycle` where the region
  rule says `retry`, and the two P-08 `remediation` strings that were condensed action
  clauses rather than the warning grammar's closing paragraph. All twenty-two are now the
  shapes the catalog pins.
  What this buys a consumer: **every fixture in all five wedge directories now loads into a
  `PropertyReport`** — thirty of them, eight more than before, taking the whole corpus from
  25 of 60 to 33 — so a validator can be asserted against its fixtures as model equality
  rather than through a per-fixture normalization ledger. The four `determinism-replay`
  fixtures are the proof: they are model-equal to what `check_determinism_replay` produces,
  raw, and the deviation ledger that validator shipped with is gone.
- Corpus reconciliation tooling — `python tools/corpus_reconcile.py`, which holds that pass
  as data: each edit a *(before, after)* pair of the literal `expected:` block with the
  frozen passage that fixes its target shape, so the record of what changed and why is
  executable rather than prose. `--audit` prints it per item with citations; `--check` is
  the regression gate that exits 1 if any ruled revision were reverted.
  It never writes inside `tests/fixtures/properties/`, before or after a ruling — a corpus
  revision routes proposal → sign-off recorded vault-first → re-vendor commit citing the new
  vault hash, so what the tool produces is a *candidate* corpus elsewhere, and pointing
  `--emit` at the vendored tree is refused rather than confirmed. Because it reads whatever
  corpus it is given, the test suite reconstructs the pre-ruling bytes and requires the tool
  to reproduce the vendored ones from them, file for file: what was merged is checked against
  what was ruled, not asserted to match it.
- The hermetic fixture loader — `from gebra.testing import load_corpus, load_fixture`. A
  vendored property fixture is a *(Gebra IR, expected verdict, witness/failure)* triple, and
  this is the path from the file on disk to the two model surfaces it is a triple over:
  `yaml.safe_load` (in a private `SafeLoader` subclass, so a tag another library registers on
  the shared one cannot change what a fixture means) into `ir_version` 1.0 `WorkflowIR` for
  the IR blocks, and PROPERTY-CATALOG-SPEC §0.3's
  `PropertyReport.model_validate({"property": fixture["property"], **fixture["expected"]})`
  for the `expected:` block — the same class a validator's own output validates into, which
  is the whole of convention PC-6. All 60 vendored fixtures load, with every one of their 67
  IR blocks a 1.0 model. A cross-property `mixed/` fixture's owning property is not readable
  off the document, so it is derived from the primary finding's condition ID through the §0.4
  registry.
  Nothing is coerced on the way in: the four things PyYAML's safe constructor set admits and
  JSON does not — a non-string mapping key, a timestamp or binary scalar, `.nan`/`.inf`, a
  recursive anchor — are refused by name with a stable `FixtureErrorReason`, because a fixture
  that quietly changed meaning between the file and the model is the one failure a golden
  corpus cannot tolerate. `source_snippet` is carried as an inert string and is never
  compiled, imported or executed.
- Corpus lint — `python tools/corpus_lint.py`, running as its own CI job. It is the
  repository's corpus lint: schema v2.2 conformance, exactly one IR shape per
  fixture (with the `ir_before`/`ir_after` pair form tied to evolution-safety in both
  directions), the corpus README's per-directory positive/negative minimums, serial-number
  collisions, and witness/failure presence — 32 rules in a closed vocabulary, each seeded and
  proven to fire in a temporary copy of the corpus, never the corpus itself.
  The envelope rules are *read off the vendored `schema.yaml` at run time* rather than
  restated, so a re-vendored schema retunes the gate instead of silently outrunning it; the IR
  blocks are delegated to `WorkflowIR`, which `tools/schema_lockstep.py` already holds in
  lockstep with the same file's `gebra-ir` `$defs`. Whether each `expected:` block composes
  into a §0.3 report is reported per fixture and never gated — 33 of 60 do (all thirty
  wedge-directory fixtures, plus `mixed/02`, `/04` and `/08`), and the 27 that do not are
  shapes the frozen specs themselves carry as pending, under three headings the report names
  rather than blurring: the non-wedge witness/location shapes `schema.yaml` marks provisional,
  P-03's three condition IDs that §0.4 holds back, and `mixed/10`'s run-level wrapper, which
  §0.3's scope boundary assigns to REPORT-FORMAT-SPEC. A fourth heading — the *wedge* negatives
  whose `location` block predated its §P-nn.3 subtype — is gone with the corpus reconciliation
  below. Reconciling the rest routes through R-05 vault sign-off (WA-04), never a local edit.
  Nothing on the load path imports langgraph or langchain, opens a socket, or executes
  anything. The whole path — loader, corpus, lint — runs in an interpreter where a substrate
  import, a socket and a name resolution each raise, following the tripwire pattern ratified
  for the envelope: every trip is recorded before it raises, so a swallowed `ImportError`
  still fails the run; and each half has a negative control that deliberately trips it, so a
  tripwire that stopped working cannot hide behind a green suite (WA-07).
- P-08 `determinism-replay`, the first of the five validators —
  `from gebra.verify import check_determinism_replay`. It reads two annotation slots
  (`deterministic`, `effect`) over `nodes[]` and nothing else: no `edges[]`, no `state`, no
  `runtime`, and no graph machinery, as PROPERTY-CATALOG-SPEC §8.7 states in the negative.
  A declared `@gebra.deterministic` claim on a node whose effects evidence a remote LLM call
  (`external`/`network`, the D-011 proxy) must pin both halves of the D-013 contract: a bare
  boolean is `deterministic-llm-seed-unpinned`, and an object form whose `temperature` is
  absent or nonzero is `deterministic-llm-temperature-unpinned`. Everything else — a claim on
  pure local computation, an explicit `deterministic: false` disclaimer, a node with no claim
  at all — is coherent and recorded as such.
  Every finding is WARNING severity from a HEURISTIC property, always, both read off the §0.4
  registry rather than restated: P-08 checks the *coherence* of a determinism claim, never the
  behavior of a provider, and a pass witness carrying an LLM-backed claim carries the mandatory
  `provider-seed-reproducibility-not-guaranteed` caveat with it. Multiple findings pack the
  §0.3 way — canonical node order fixes the primary, the rest ride as same-property
  `co_failures` — and `remediation` renders from the Appendix B §B.3 warning grammar, which is
  display-only prose beside a fully structured verdict.
  All four vendored `determinism-replay` fixtures are reproduced as **model equality** against
  their own raw `expected:` blocks, as is `mixed/10`'s P-08 witness — no field is normalized on
  either side, and no deviation ledger stands between them, because the two fields §8 carried
  as pending were reconciled in the corpus pass below. Registration is what dispatch runs on:
  `run_property("determinism-replay", ir)` now returns a report, and the other four wedge
  slugs still answer with their structured not-implemented marker.
- Condition-ID and property registries — `from gebra.verify import emit_failure, run_property`:
  the two tables every report is dispatched and emitted through. `gebra.verify.conditions`
  carries the PROPERTY-CATALOG-SPEC §0.4 registry as its 21 frozen entries — 11 RATIFIED
  wedge strings, 8 RESERVED non-wedge names, 2 PROPOSED — each with the property that holds
  it, the severity and claim class §0.4 pins for it, its in-corpus precedent, and the dated
  decision record that ratified it. `gebra.verify.registry` carries the thirteen catalog
  slugs with their claim classes, severities and derivation references, and restates no
  condition ID: it reads them off §0.4, so the two tables cannot disagree.
  A validator cannot emit a condition ID the catalog does not know. Registration is closed
  at the type level — `ConditionId` is now a `Literal` over the registry's members, so an
  unregistered string is refused wherever a `Failure`, `CoFailure` or `Advisory` is built or
  loaded — and emittability is checked at `emit_failure()` / `emit_co_failure()` /
  `emit_advisory()`, which are the sole emission surface and read severity, claim class and
  the owning property off §0.4 rather than taking them from the caller. The two guards are
  separate on purpose: a name may be *registered but not emittable*, and a report is allowed
  to record one even though a validator may not produce it — the corpus does exactly that
  with the P-07/P-09/P-12 RESERVED names. Emittability turns on a dated record, never on the
  tier: `orphan-node` and `edge-target-undefined` were filed in the same PROPOSED table on the
  same day and are both emittable now — the first because DEC-11 ratified it by name, the
  second since DEC-12 did the same — while the eight RESERVED names, which have no such
  record, stay recordable but not emittable.
  Dispatch is registry-driven and never silently passes. `run_property(slug, ir)` returns a
  `PropertyReport` when a validator is registered and a structured `NotImplementedMarker`
  otherwise — `deferred-to-phase-1` for the eight properties outside the Phase-0 wedge,
  `not-yet-implemented` for a wedge property not yet wired in. The marker is deliberately
  not a `PropertyReport` (the §0.3 envelope knows only `pass` and `fail`), so it cannot be
  read as a verdict, and registering a validator for one of the eight is refused.
  One §0.3 packaging rule is enforced at the same surface: `emit_failure()` refuses an
  `advisories` entry from the emitting property itself, because advisories carry
  cross-property WARNING-class side findings and a same-property finding rides `co_failures`.
- Result-envelope models — `from gebra.verify import PropertyReport, validate_report`: the
  normative PROPERTY-CATALOG-SPEC §0.3 envelope every property report is written in, with
  the shapes ratified at review walkthrough #2 (DEC-11). `PropertyReport` carries a
  witness *xor* a failure and enforces it; `Failure`/`CoFailure`/`Advisory` carry the
  packaging rule (further same-property findings ride `co_failures`, cross-property
  WARNING-class side findings ride `advisories`, and every record carries its own severity
  and claim class); `Location` is the six-anchor discriminated union, joined by the wedge's
  concrete subtypes; `Witness` is the five-member union — `WellFormednessWitness` (the
  5-key form), `TerminationWitness` (inventory, acyclicity certificate, structured notes,
  the optional capped cycle census), `DataflowWitness`, `EffectSafetyWitness`,
  `DeterminismWitness` (the provider caveat is required exactly when a claim is LLM-backed).
  One set of models with two duties (A6 PC-6): the same classes validate a fixture's
  `expected:` block and a validator's output, so comparison is model equality rather than
  raw-dict or string equality. All 30 single-property corpus fixtures in the five wedge
  directories — both polarities, every wedge family — plus three cross-property `mixed/`
  blocks validate and round-trip through the envelope as they stand, and reports built from
  the constructors are asserted *equal* to the ones loaded from those fixtures; the
  remaining blocks are the non-wedge shapes the specs still mark provisional, and no model
  was relaxed to accommodate them.
  Report node ids reuse the frozen IR-SPEC §5 grammar byte-for-byte, which is also what
  keeps the reserved `__start__`/`__end__` spellings out of a serialized report: the
  report-side spelling is the display sentinel `START`/`END`, and `to_display()` is the
  projection. `to_data()`/`to_json()` are the canonical serialization profile (definition
  order, unset optionals omitted), and `models_equivalent()` compares two envelope values
  the way §0.3 defines comparison — model equality, with multiset comparison on the three
  fields the catalog says are order-independent. The condition-ID vocabulary these models
  carry is closed to the §0.4 registry by the entry above.
- YAML/JSON loaders and dumpers — `from gebra.ir import load_yaml, load_json, dump_yaml,
  dump_json, read_ir, write_ir`: the *surface* form of an IR document, for every
  `ir_version` 1.0 model rather than only `WorkflowIR`. A model reloads equal to itself
  through either format — model equality, not text equality — which is what SOW §2
  criterion 6 asks for; five committed round-trip goldens under
  `tests/ir/golden/roundtrip/`, all 67 vendored corpus IR payloads, a per-model table and
  eight round-trip properties carry that claim. `read_ir()`/`write_ir()` do the same for a
  file, choosing the format by suffix (`.yaml`/`.yml`/`.json`).
  YAML is loaded through the IR-SPEC §2.5 note 4 ingestion path — `yaml.safe_load`, a JSON
  re-encoding, then `model_validate_json` — so both entry points share one strict
  JSON-mode validation and a sequence lands in the tuple-typed members. The re-encoding
  refuses rather than coerces what JSON cannot carry: a non-string mapping key, `.inf` /
  `.nan` (or JSON's non-standard `Infinity`/`NaN` literals, which both Python's parser and
  pydantic's accept), a YAML timestamp, a recursive anchor each raise
  `IRSerializationError` (a `ValueError` with a stable `reason` code and the path of the
  offending value). So does a document past the size or depth ceilings — a YAML alias is
  one shared object when parsed and a full copy once re-encoded, so a few hundred bytes of
  nested aliases would otherwise expand without bound. YAML is parsed through this
  package's own subclass of PyYAML's safe loader, so a tag another library registers on the
  shared `SafeLoader` cannot change what a gebra document means.
  These are surface bytes and are never hashed: the dump keeps the representations
  canonicalization collapses (`entry` as authored, an empty `interrupts.before`, an
  explicit `kind`), so whether two documents are the same workflow stays a question for
  `graph_version()` and never for these bytes. Dump styling is fixed by the goldens: block YAML and two-space JSON, members
  in declaration order, non-ASCII written as itself, one trailing newline.
- Canonical serialization + `graph_version` — `from gebra.ir import canonical_bytes,
  graph_version, verify_graph_version`: the IR-SPEC §6 pipeline (DEC-10) over a validated
  `WorkflowIR`. `canonical_bytes()` produces the RFC 8785 (JCS) canonical form after
  hash-scope projection, omit-/representation-normalization and the Gebra array sorts
  (`nodes[]` by id as UTF-16 code units, `edges[]` bytewise by their own canonical bytes,
  set-valued arrays sorted, `args_schema` array order preserved); `graph_version()` renders
  its SHA-256 as `"sha256:<hex>"`; `verify_graph_version()` recomputes and string-compares.
  Scalar constraints are enforced before any bytes exist, per the ratified wide-integer
  ruling (PD-004): an integer outside ±(2⁵³−1) — in a model field or inside `args_schema` —
  is a `CanonicalizationError` (a `ValueError` carrying a stable `reason` code and the
  offending path), never a stringified value; NaN/Infinity are refused; identifier-role
  strings must be NFC. The JCS emitter (UTF-16 member sorting, ECMAScript number
  formatting) is implemented in-house and pinned by RFC-8785-derived unit and property
  tests. Golden vector 001 (IR-SPEC §6.5) is committed under `tests/ir/golden/` — authored
  YAML, the 537 canonical bytes, and the digest — and the test suite reproduces it
  byte-exactly, re-canonicalizes the canonical form to itself, and runs
  recompute-and-compare across all 67 vendored corpus IR payloads.
- IR 1.0 models — `from gebra.ir import WorkflowIR`: the normative IR-SPEC §2.5 interface as
  pydantic-v2 models. `WorkflowIR` carries the seven top-level fields (`ir_version`, `entry`,
  `finish`, `state`, `nodes`, `edges`, `runtime`), `Node`/`Annotations` carry the node
  contract — the eight retained slots plus the nine new-in-1.0 slots ratified in PD-003
  Appendix A (`args_schema`, `retry_policy`, `variant`, `compensation`, `prompt_digest`,
  `config_digest` on annotations; `recursion_limit`, `interrupts`, `checkpointer` on
  `runtime`) — and `Edge` is a union discriminated on `kind` over `NormalEdge`,
  `ConditionalEdge` and `SendEdge`. An edge object with no `kind` loads as kind `normal`,
  and the `from` member keeps that name on the wire — the Python attribute is `from_`, so
  output serialized with `by_alias=True` carries `from`. Every model sits on
  one frozen, `extra="forbid"`, strict base (`IRModel`) that also refuses the
  validation-skipping `model_construct()`.
- Node-identity utilities — `from gebra.ir import node_id_from_names, parse_node_id, …`: the
  IR-SPEC §5 node-id grammar as functions, so that code needing a node id — extraction,
  canonicalization — has one implementation to call rather than a grammar to re-derive.
  `escape_segment()` NFC-normalizes a source name and percent-escapes
  it (`/` → `%2F`, `%` → `%25`); `unescape_segment()` is its strict inverse;
  `node_id_from_names()` and `join_node_id()` build a `/`-joined path, one segment per nesting
  level; `synthetic_segment()` mints the LCEL tokens (`%seq[0]`, `%map[docs]`) over the closed
  seven-kind vocabulary 1.0 fixes; `parse_node_id()`/`split_node_id()` read an id back, and
  `openinference_attributes()` derives the three `graph.node.*` telemetry fields. The reserved
  segments `__start__` and `__end__` are refused at every nesting level, by every builder and
  every parser. A refusal raises `NodeIdError` — a `ValueError` carrying a `reason` code, the
  offending segment, and its nesting level.
- `nodes[].id` is now checked against that grammar when a `WorkflowIR` loads, which is where
  IR-SPEC §2.3 puts the requirement. The check is a plain Python validator, so
  `model_json_schema()` is unchanged.
- What these models decide is otherwise document *shape* — field names, aliases,
  requiredness, types, and edge discrimination. Canonical serialization and the
  `graph_version` hash are their own piece (above), the loaders another; the spec's
  cross-field obligations (an `idempotent` key appearing in `input`, `input`/`output` naming
  declared state keys) are reported by the property validators, so a document that violates
  one still loads. The grammar likewise binds the definition site only: the id-shaped
  strings that *refer* to a node — `entry`, `finish`, `from`, `to`, `path_map` values,
  `runtime.interrupts`, `compensation.hook` — are left to the stage that resolves them.
- Schema-lockstep CI check (IR-05, IR-SPEC §2.5 note 5): `tools/schema_lockstep.py` asserts
  `WorkflowIR.model_json_schema()` stays consistent with the vendored `schema.yaml`'s
  `gebra-ir` `$defs`, wired into CI as its own `schema-lockstep` job. The comparison is a
  field-name vocabulary diff over 14 conceptual locations (the workflow root, each
  annotation/runtime sub-object, and the edge kinds unioned), not full JSON-Schema
  equivalence or requiredness — the two schemas differ in shape by design (a discriminated
  union vs. a flat conditionally-required object), and two requiredness divergences are
  already ruled rather than accidental (`RecursionLimit.justification`;
  `retry_policy`/`variant`/`compensation`'s sub-fields), so a vocabulary-only comparison
  reports neither as drift while still catching an added, removed, or renamed field. The
  vendored schema is only ever read, never edited (WA-04/WA-11).
- Repository scaffold: src-layout `gebra` package with `py.typed`, subpackage
  stubs (`gebra.ir`, `gebra.verify`, `gebra.testing`), never-invokes tripwire
  test scaffold, the 60-fixture acceptance corpus and its parse gate, CI
  baseline (lint + 4-cell test matrix), Apache-2.0 licensing set (LICENSE,
  NOTICE, CONTRIBUTING with CLA).
- Toolchain quality gates: CI now runs `ruff check`, `ruff format --check`,
  `mypy --strict` and `pytest` on every push and pull request. The mypy
  configuration (`[tool.mypy]`, strict over `src/` and `tests/`, targeting the
  declared Python 3.10 floor) makes bare `mypy` the gate, so a local run and the
  CI job check the same thing.
- `.editorconfig` carrying the repository whitespace conventions (UTF-8, LF,
  final newline, 4-space Python at 100 columns, matching ruff), with the
  vendored fixture corpus explicitly opted out so no editor reformats it.
- Coverage tooling: `coverage.py` via `pytest-cov`, configured in
  `[tool.coverage.*]` (branch coverage over the `gebra` package) and measured by
  the locked CI test job, which uploads `coverage.xml`. No minimum is enforced
  yet.
- Development dependencies added for the new gates: `mypy`, `types-PyYAML`,
  `pytest-cov`.
- Contribution governance: `CLA.md` (the Individual Contributor License
  Agreement and how to sign it, manually during the private phase — a CLA bot is
  deferred to public launch), the signature record at
  `docs/governance/cla-signatures.md`, and a pull-request template that makes
  the CLA its first checklist item alongside commit format, the provenance
  guard, golden-file justification and the quality gates.
- Honest-claims lint (WA-06, TE-15): `tools/honest_claims_lint.py` scans `src/`, `docs/`,
  `README.md` and `CHANGELOG.md` for the banned overclaiming phrases listed in
  `tools/honest-claims-phrases.txt` (case-insensitive substring match), exempting the
  vendored fixture corpus (`tests/fixtures/properties/`) by path. A line that genuinely
  needs to quote banned wording (e.g. explaining the ban itself) can carry a justified
  `honest-claims: allow: <reason>` pragma on that line or the line directly above/below; an
  unjustified pragma is itself flagged, not a silent bypass. Wired into CI as its own
  dependency-free `honest-claims` job, alongside `provenance`. There is no bypass flag.
  `tools/honest-claims-phrases.txt` is committed as an owner-reviewed, owner-sanctioned
  artifact (a mechanical banned-phrase gate can never pass a file whose every line *is* the
  banned phrase, the same bootstrap tripwire GOV-09's provenance guard hit); a new test
  (`test_the_phrase_list_matches_the_companion_skills_copy`, skipped unless the
  development-process repository is checked out beside this one) asserts it stays
  phrase-for-phrase identical to the interactive `honest-claims` skill's own list, so the
  two cannot silently drift apart.
- Provenance guard: `tools/provenance_guard.py` and
  `tools/provenance-manifest.json` record the SHA-256 of every vendored file in
  this repository (the 63-file acceptance fixture corpus) and a new
  dependency-free CI job fails the build on an edited, deleted, or hand-added
  file. The manifest is derived from the vendored documentation package's
  provenance record; the sanctioned re-vendor path — vault first, then bytes,
  provenance rows and a regenerated manifest in one commit — is documented in
  `docs/governance/re-vendoring.md`. There is no bypass flag.

### Changed

- **A tool-bound chat model now carries a `config_digest`, and its tool set is part of
  `graph_version`** (card EX-16; INTROSPECTION-SPEC §7.4 (a) as amended by **DEC-21**, whose
  enumeration is the A1-D21 addendum; supersedes the PD-028 D5 recorded limit). `.bind()` on a
  chat model has returned a `RunnableBinding` **subclass** since langchain-core 1.4.0, and the
  composition gate matches by exact type — so until now `prompt | model.bind(tools=…)` was
  declined at that gate: the model got no node of its own and no digest, and only an
  `lcel-composition-not-stock` warning said so. The gate now admits an **enumerated** set of
  stock langchain-core binding subclasses (`gebra.extraction.stock`; `_ChatModelBinding` at the
  pinned substrate), so the model is discovered under the wrapper, carries its `config_digest`,
  and the bound tools ride the digest's `"bound"` overlay. Editing a tool's name, description or
  parameter schema — or adding one — now moves `graph_version`, exactly as editing prompt text
  does.
  - **This moves `graph_version` for existing tool-bound workflows**, because the node set gains
    the model's node. That is the ruled outcome rather than a side effect: DEC-21 closes the gap
    deliberately before the first release. It also closes a matrix inconsistency EX-17 recorded —
    below langchain-core 1.4.0 `bind()` returns the stock class, which was already admitted, so
    the same authored workflow used to extract to *different node sets* on different cells of the
    tested matrix. Both ends now agree.
  - **Every other `RunnableBinding` subclass stays declined**, with the same warning as before
    (DEC-20 stockness discipline): a subclass can answer `bound` or `kwargs` with code of its
    own, and extraction runs no such code. The admitted classes are checked — against the
    *installed* substrate, not against the source they were read in — to override neither member,
    and the enumeration itself is re-derived from the substrate by a drift test, so a
    langchain-core release that adds a stock binding subclass fails the suite instead of being
    silently admitted or silently missed.
  - **One limit worth knowing before relying on the slot.** Tools reach the digest through the
    ratified coercion K: the mainstream shape — the JSON-schema dicts a provider's `bind_tools`
    converts to — is digested member by member, but a tool passed as a `BaseTool` *object* is not
    JSON data and is recorded by its class identity, so swapping one `StructuredTool` for another
    does not move the digest. Tested in both directions and recorded as a 1.x item rather than
    improvised around.

- **P-04's emitted `location.path` no longer names phantom vertices** (DEC-26, the §0.3
  phantom-leak rule — closing the fork fidelity-matrix entry FM-008 had recorded, the same
  leak class DEC-12 closed for P-01's `terminal_nodes`). On P-01-dirty topology the
  degradation convention still carries the phantom internally and the verdict, condition,
  key and node anchor are exactly as before; only the reported path is cleansed
  (`mixed/04`'s emitted path drops `legal_hold_review`, pinned in both directions). The
  FM-008 row itself stays open as ruled recorded residue — this closes its fork, not its
  observation. Also under DEC-25 (PD-040): REPORT-FORMAT-SPEC OI-8 closes — Appendix C's
  state-key FQN is amended to `state:<key>`, which is what the shipped exporter already
  emits; and the `orphan-node` registry note reroutes its condition-(iii) fixture pointer
  to DEC-16 gap-fixture work (DEC-26 marker lift).

- **`mixed/08` corpus revision (DEC-24, WA-04 route) — the last fidelity-matrix deviation
  with a corpus route is closed, and the corpus-green gate now runs `--strict`.** The
  fixture's P-04 failure record gains the one optional diagnostic the shipped validator
  emits and four sibling fixtures already encoded emit-iff-non-empty for
  (`writers_on_other_paths: [compliance_gate]` — §4.4 Step 4 + DEC-11 decision 3); the
  revised block was verified equal to the validator's live output before filing. With it,
  every R3.2-scoped wedge obligation matches (41/41), FM-009 moves to the matrix's closed
  section, the R3.1 compose attribution is reclassified accounted-not-residue per the
  ratified PD-039 Q1 reading (the four causes are a closed set), and the `corpus-green` CI
  job takes `--strict` — SOW §2 criterion 2 in its literal form. A vault clarifying
  addendum to DEC-12 rides the same vault commit, fixing that its byte-identity sentence
  speaks about `mixed/04`'s merged fixture list, never P-01's own `co_failures` ordering.

- **`REPORT-FORMAT-SPEC` §4.5 records three FQN readings, and Appendix B gains OI-8** (card
  CLI-03; editorial, so `report_format` stays `1.1` per §1.6's last row). The edge FQN's
  `#<kind>` segment reports what the anchor carries (`conditional` when a label is present,
  `normal` otherwise), because an `EdgeLocation` carries no ledger edge kind; a cycle, SCC or
  path FQN is spaceless, because an FQN is an identifier and the spaced walk is the human
  surface's. And the state-key FQN is `state:<key>`: PROPERTY-CATALOG-SPEC Appendix C spells `state:<SchemaName>.<key>`, but
  IR 1.0's Σ is a nameless mapping and the §0.3 envelope carries no schema identity, so no
  producer can fill `<SchemaName>` — and supplying one from outside the report would make A.6's
  fingerprint depend on the caller. Appendix C is frozen and wins where the two differ, so the
  divergence is recorded as **OI-8** and filed as an issue-ready WA-03 spec-defect note
  (PD-040 in the delivery repository) rather than reinterpreted locally. Filed now rather than
  at the D-12 promotion because the FQN feeds `gebraConditionHash/v1`: nothing has shipped, so
  settling the spelling early costs nothing and settling it late moves fingerprints.
- **`REPORT-FORMAT-SPEC` A.4 records one refusal** (card CLI-03): a finding whose condition ID
  is registered but not emittable has no rule in the A.3 catalog, and A.4's "never dropped" is
  the rule a silent skip would break — so the exporter raises. `verify()` cannot produce such a
  report; only a document loaded from another build can carry one.
- **`CLI-SPEC` Appendix B OI-9 is closed** (card CLI-03). The rendering obligation it asked for
  landed at VAL-11 as `report_format` `1.1`'s `best_effort` field plus REPORT-FORMAT-SPEC §4.2,
  §4.6 rule 9 and §5.1 rule 7; CLI-03's human surface implements it and a test holds it there.


- **The P-06 `unprotected-cycle` operator now declares a termination-witness blanket on both
  halves** (card TE-09, applying TE-10's own hand-off note). The self-loop it adds is an
  unwitnessed simple cycle, so once P-02 was registered the same edit moved two verdicts and
  "breaks exactly one property" stopped being true of it. A justified
  `runtime.recursion_limit` (TERMINATION-WITNESS-SPEC §2.2; IR-SPEC §3.5) discharges every
  cycle at once without touching an edge kind, and no wedge validator but P-02 reads
  `runtime` at all, so P-06's `region == "cycle"` prediction is untouched. Making the loop
  `conditional` with a counter guard would have been the obvious repair and is the wrong one:
  a conditional intra-component edge puts the node in a structural retry region under
  PROPERTY-CATALOG-SPEC §6.4 Phase 3 (DEC-13), destroying the prediction the operator exists
  for.
- **Two golden-harness projection rules now apply the run-level rules
  `docs/specs/REPORT-FORMAT-SPEC.md` states, and two decision-log rows closed with them**
  (card TE-04). `PR-3` — a wedge property's findings riding another property's report as
  advisories — reduces **both** sides' locations to their §0.3 anchor before comparing, which
  is §3.2 rule 3 (a projected finding keeps its anchor and drops the concrete subtype's
  evidence) applied through `gebra.verify.anchor_location`. It was previously comparing the
  fixture's already-projected form against the property's own un-projected record, so the two
  sides could never agree on shape however right they were on substance. `PR-1` — one
  property's share of a mixed fixture's block — compares the restricted co-failures of a
  **merged** source list as a multiset, on §3.3's rule that above one property "order carries
  no meaning" and records are identified by `(property, property_condition, location)` rather
  than by position; everything else in the projected report stays exactly compared. Neither
  is a relaxation of the comparison: `Failure.co_failures` is not marked `SetCompared` (that
  would assert what PROPERTY-CATALOG-SPEC §1.4 Step 5 denies), no validator changed, and no
  vendored fixture was touched. P-01 still emits §1.4's order and P-08 still anchors on
  §8.3's subtype, both still pinned in their own suites.
- **`report_format` `1.1`** (card VAL-11, `docs/specs/REPORT-FORMAT-SPEC.md` §1.6, MINOR).
  Two members join shapes that did not carry them at `1.0`. `Promotion.property_condition`
  is now carried on a `witness-note` promotion where the owning property's spec fixes an
  identity for the promoted kind: P-02's `scc-covered-only-by-recursion-limit` promotes
  under `cycle-without-termination-witness` with `blanket_only: true` on its location, which
  is TERMINATION-WITNESS-SPEC §6.1's third profile row — "the strict promotion reuses the
  same condition ID … no new condition ID is introduced". `gate.promotions` is the only
  artifact a promotion appears in (a note does not project to SARIF), so at `1.0` that
  frozen rule had nowhere to land; this is the gap VAL-08 handed forward, closed. The
  identity names the promoted **item** and is never a grade — the record keeps its own
  WARNING severity, the id never enters `gate.counts`, and §4.6 gains the copy rule that
  says so. `RunReport.best_effort` is the second member. Two invariants `1.0` stated only in
  prose became model validators in the same change: §2.2's "the two never disagree" between
  `outcome` and `exit_code`, and `Promotion`'s own present-iff rules. No `1.0` document was
  ever produced — no `RunReport` existed in code until this card — so the bump is a
  bookkeeping event rather than a compatibility one.
- **`gebra.verify.strict_promotions()` now refuses a WARNING-grade note that carries no
  location** (card VAL-11, found at its pre-review), instead of answering with an empty
  selection. TERMINATION-WITNESS-SPEC §6.1 reports a promoted item on its residual SCC, so a
  note naming none has nothing to be promoted on — and a silently dropped promotion is a gate
  a strict run was owed. It joins the two refusals that were already there (an unknown
  WARNING-grade note kind, and a note anchored off an SCC) on the same rule. No shipped
  behaviour changes: every note P-02 emits carries its SCC. `verify()` turns all three into a
  `stage: "dispatch"` tool error rather than an exception, so a refusal cannot make one IR
  answer normally without a strict flag and raise with one.

- **`docs/specs/REPORT-FORMAT-SPEC.md` §1.3 — `subject.source` for an extracted subject** is
  the target reference the invocation resolved, not the extraction envelope's
  `extracted_from.source` (found while CLI-02 designed input modes). That envelope field is the
  extracted object's *type* identity, so it is the same string for every extracted run, which
  would have collapsed the SARIF `automationDetails.id` onto one value for every workflow in a
  repository — the opposite of what Appendix A.7 derives it for. No model changed, so
  `report_format` stays `1.0` (§1.6).
- **`mixed/10` corpus revision (DEC-23, WA-04 route) — the all-properties-pass fixture now
  passes for reasons the shipped validators can derive.** Three parts, one vault commit:
  its router guard is reworded to the corpus's prose-conjunct style
  (`'retry' if publish failed and attempts < 3 else 'done'`), so the declared P-02 bound is
  inside the TERMINATION-WITNESS-SPEC §3 grammar instead of hidden behind a quoted
  comparison; `price_data`/`news_data` are declared `optional: true` — running the shipped
  P-04 validator surfaced that the parallel fan-in reads otherwise fail under §4's
  every-path quantification, which the fixture's `unmodelled` P-04 sub-block had kept
  invisible; and that sub-block's pre-contract aggregate is replaced by the §4.3
  `DataflowWitness` the validator actually derives (closing fidelity-matrix entry FM-003 —
  the harness now asserts it as a matched obligation). The guard-recognizer census tests
  and the fidelity matrix moved in lockstep: nine of the corpus's forty-eight guards are
  now recognized, and fourteen routers (not fifteen) still declare a bound the grammar
  cannot reach — none of them claiming a P-02 witness; that residual idiom is registered
  as a candidate Phase-1 grammar widening, not a Phase-0 change.
- **Two numbers the decorators now refuse, because the IR could never carry them.** A
  non-finite `temperature` (`@gebra.deterministic(seed=1, temperature=float("nan"))`) and an
  integer outside the exact range JSON round-trips, ±(2⁵³−1), in either `deterministic.seed`
  or anywhere inside `args_schema`. Both were previously accepted at the decorator and then
  rejected by the canonical form, so the failure arrived as a `CanonicalizationError` the
  first time anything asked for a `graph_version` — with nothing pointing back at the
  decorator that introduced the value. You now find out where you wrote it. On the sidecar
  these are warnings and the slot is dropped, like every other sidecar validation failure.
  (TOML integers are 64-bit, so a large `seed` in a sidecar is an easy thing to write.)
- **Runtime dependency added on Python 3.10 only: `tomli`.** The `gebra.toml` sidecar is
  TOML, and the parser for it (`tomllib`) is in the standard library from 3.11 on. `tomli`
  is that same parser under its pre-stdlib name, so on 3.11+ nothing is installed and
  nothing changes. It was already a development dependency for the packaging tests; it is
  now a runtime one, conditional on `python_version < "3.11"`.
- The IR's `entry`/`finish` list form no longer requires at least one member, and the
  scalar form now requires a non-empty string. Both follow the ratified ruling DEC-18, which
  amended the specification and the vendored fixture schema together: the empty list became
  the way to say "no statically known sentinel wiring", so an empty *string* had to stop
  being a second way to say the same thing. Nothing that was valid before is invalid now
  except `entry: ""`/`finish: ""`, which no workflow could have meant; no existing document
  changes shape, and no `graph_version` moves — the frozen golden vector digests to the same
  string it always has. `ir_version` stays `1.0`.
- `ExtractionError` gained two `reason` codes for refusals the builder path can hit:
  `construct-not-carried` (the object is fine, this build has no shape for something it
  declares) and `unrepresentable-node-id` (a node name that is not a node id under any
  grammar — today, the empty string, which LangGraph itself accepts). Existing codes are
  unchanged.
- `edge-target-undefined` (P-01) is now **ratified and emittable**: its §0.4 decision
  record DEC-12 landed in the specification vault (commit `9093972`), so the condition-ID
  registry flips `ratified_by`/`precedent` accordingly and the vendored `mixed/04` fixture
  gains the ratified ID's first in-corpus precedent (one appended co-failure; primary and
  existing co-failures byte-identical). Re-vendored per the sanctioned procedure in
  `docs/governance/re-vendoring.md`.
- Build backend migrated from setuptools to **hatchling** (`hatchling>=1.27`),
  the backend ruled for this repository. The `[tool.setuptools.*]` tables are
  replaced by `[tool.hatch.build.targets.*]`; the wheel still ships `gebra/`
  from the src layout with its `py.typed` marker, and the project metadata
  (including the PEP 639 `license` expression) is unchanged. The setuptools-era
  `src/gebra.egg-info/` build artifact is removed.
- The repository is now **uv-managed**: `uv.lock` is committed and pins the
  default development environment. `uv sync --extra dev` is the documented
  setup path and CI syncs `--frozen`; `pip install -e ".[dev]"` remains
  supported and is exercised by its own CI job. Per-cell compatibility-matrix
  pins stay out of the lock.
- Development dependency added: `tomli` on Python 3.10 (stdlib `tomllib`
  covers 3.11+), used by the packaging tests to read `pyproject.toml`/`uv.lock`.
  (Since promoted to a runtime dependency by the sidecar loader — see the entry
  at the top of this section.)
- `mypy --strict` now also covers `tools/`, the development tooling CI executes;
  it stays out of the wheel; the sdist carries it so the shipped tests stay
  runnable.
- `ruff format`/`ruff check` scope now excludes the vendored fixture corpus
  (`tests/fixtures/properties/`) so the formatter never proposes edits to a
  frozen, byte-copy vendored surface (WA-04/WA-11).
### Fixed

- **The snapshot store no longer accepts a workflow it can never diff — the ir 1.1 decline is
  now made at the mouth, on every surface, and documented** (card SD-12, a regression card
  against SD-03/SD-07; the posture is PD-044 D11's — consumers with no 1.1 semantics decline,
  they do not default — over the edge kind DEC-28 ratified). A `dynamic`
  edge is what `gebra.extract()` emits for a router whose target set is not statically known —
  a bare-`Send` map-reduce, or a hintless router — and the validator graph model and the
  topology diff have declined such a document from the start. Three surfaces built on top of
  the diff had not, and the seam showed on all four of the ways it could:
  - **`gebra.snapshot.snapshot()` / `record()` stored one into an *empty* store.** The label a
    snapshot gets is derived by diffing it against the store's current one, so the first
    snapshot — the only one with nothing to diff against — was the one place the decline was
    never reached. Every later *changed* re-snapshot of that store then failed, in words about
    a topology graph the caller never asked for, leaving a store nothing could move forward.
    Both entry points now raise `DynamicEdgeUnsupportedError` **before anything is written**,
    and say so in their `Raises`.
  - **`gebra.audit.freshness()` did the same on a stale pair**, and now declines in all three
    of its states rather than only where a diff happens to run — reporting `unsnapshotted` for
    such a document would have sent a reader to a `snapshot()` call that refuses it.
  - **The `@pytest.mark.gebra_freshness` gate printed a raw traceback**, because the hook
    caught `GebraTargetError` and `ValueError` and the decline is a `NotImplementedError`
    subclass. The item now fails with the designed `pytrace=False` message — "the freshness
    check could not be made" — beside the damaged-store and unextractable-target refusals it
    belongs with, and it is reported as neither fresh nor stale, because no comparison was made.
  - **A store that already holds a 1.1 snapshot errors with guidance; nothing is migrated.** The
    refusal closes the route the snapshot engine owns; a store can still be in that state from a
    pre-fix build, a hand-written file, or a direct `SnapshotStore.write`, which has no edge-kind
    opinion of its own. Its bytes are left exactly as they are and stay readable through
    `SnapshotStore.read`: rewriting the document without its `dynamic` edge would delete a
    declared router from `graph_version` hash scope — the silent drop DEC-28's amendments forbid
    — and move a digest under a V.S.F.E label that already names other content.
  - **No ir 1.0 behaviour changed**; the guard tests the edge kind and nothing else. When the
    1.1 validator semantics land, these refusals are re-visited in the same card that lifts the
    validator gate.

- **Version-portable test suite: cells 1 and 2 of the tested matrix are green on all four
  Pythons** (card EX-17; PD-038 Findings 2–3). The GOV-04 13-cell matrix reported 36 red
  extraction tests on the two frozen
  VERSION-COMPAT §3 cells below langgraph 1.2, plus one
  CPython-3.11-only failure. None of them was a defect in `gebra`: the extraction code reads
  whatever surface the installed substrate has, and it was the *suite* that assumed one cell's.
  Three causes, each fixed where it was:
  - **15 failures in `tests/extraction/test_compiled.py`** — `tests/sample_workflows/sentinel_compiled.py`
    built two fixtures with `StateGraph.set_node_defaults(...)` and
    `StateGraph.add_node(..., error_handler=...)`, both introduced in **langgraph 1.2.0**, so
    fixture construction died on cells 1–2 and took the WA-07 tripwires down with it. The two
    fixtures now join the table only where their API exists; the tests that read them skip with
    a reason naming the API and the minor, and the names stay in every parametrization so the
    cases read as named skips rather than vanishing. New `tests/substrate.py` holds every such
    predicate in one table (read from `importlib.metadata`, never by importing the substrate),
    and `tests/test_substrate.py` re-derives each one from the installed packages so a
    mis-stated boundary fails a test instead of silently mis-gating a fixture.
  - **21 failures in `tests/extraction/test_digests.py`** — cause identified (PD-038 left it
    open): **langchain-core**, not langgraph, and not the digest rules. From core **1.4.7**
    `BaseChatModel` fills its `metadata` field with `{"lc_versions": …}`; below it the default
    is `None`, which INTROSPECTION-SPEC §7.4 (c) omits — so the config form legitimately has no
    `metadata` member on cells 1–2, and the fixture had the 1.5-era form hard-coded. From core
    **1.4.0** `bind()` answers with the `_ChatModelBinding` subclass; below it the stock
    `RunnableBinding` comes back and §5 stitching descends into it, so the model *is* discovered
    and no `lcel-composition-not-stock` record is due. Both are ruled behaviour, not spec
    defects — §7.4 (e) names a substrate release moving `config_digest` as exactly what the
    VERSION-COMPAT drift probes exist to detect — so the expectations now state what each
    substrate does, in both directions, and a new positive control pins the stock-binding
    reading on every cell.
  - **1 failure in `tests/annotations/test_inference.py`** — a 6000-term expression fails
    `ast.parse` on CPython 3.11 and parses on 3.10/3.12/3.13 (stdlib-only; no `gebra` and no
    substrate involved). The property being pinned — a body too deep for the machinery degrades
    to the D-011 floor, never an exception out of `infer()` — is unchanged and now asserted
    unconditionally, with the *route* to that floor pinned against what each interpreter's own
    `ast.parse` actually does. A second test at a depth every tested interpreter parses keeps
    the `body-too-deep` walk route covered everywhere.
  - Also fixed: the hash-seed determinism child in `tests/extraction/test_lcel.py` replaced the
    parent's `PYTHONPATH` instead of prepending to it, which dropped the substrate for anyone
    reproducing a matrix cell through a private prefix. Its assertions are unchanged.
- **Cold-cache `mypy --strict` failure on `main`, and a regression guard for the class**
  (card GOV-11; PD-038 Finding 1). From a cold cache — what every CI runner always is —
  `mypy` reported two genuine `--strict` errors at
  `tests/sample_workflows/sentinel_resolution.py:290-291` (a `typeddict-item` on the
  fixture's lone-surrogate state key and a `redundant-expr` on the always-truthy fixed
  2-tuple that guarded it), and mypy 2.3.0 then crashed serializing the surrogate-bearing
  error text into its own cache — on a strict-UTF-8 pipe (CI log capture) the crash happens
  before the two errors even print, so the `typecheck` job showed only an opaque internal
  error. Invisible under a warm developer `.mypy_cache`, which never re-runs a stale SCC and
  reports `Success`; the GOV-04 13-cell matrix multiplied the crash across all 13 cells.
  Both errors are now cleared without weakening the fixture: the surrogate-key read stays a
  literal `state["\ud800"]` subscript in source (the annotation-inference AST walk reads it
  as text, never at runtime — the node is armed and always raises first), carrying a
  targeted, justified `# type: ignore[typeddict-item]`; the redundant-expr is gone because
  the branch now tests `all(seen)` — a real runtime question — instead of a fixed 2-tuple's
  statically-known truthiness. `tests/test_mypy_cold_cache.py` is a new regression guard
  that shells `mypy` against a fresh `--cache-dir` (never against the repo's own
  `.mypy_cache`) so this class cannot hide behind a warm cache again; it runs in the default
  `pytest -q` lane (`test-locked` in CI), not only inside the 13-cell compat matrix.
  `tests/extraction/test_contracts.py::test_an_inferred_slot_the_ir_cannot_carry_is_dropped_and_unnamed`
  — the test that actually exercises the surrogate path through extraction — stays green and
  unchanged.

