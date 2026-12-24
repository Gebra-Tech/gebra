# CLI-SPEC — the `gebra` command-line interface

> **What this document is.** A repo-authored **contract specification**, produced by card
> CLI-02. It fixes the surface brief D-12's artifact table calls "five subcommands: flags, exit
> codes, diagnostics style" — the verb set, how an invocation names what it operates on, the
> exit codes it returns, and the conventions its diagnostics follow — so that the rendering
> engine (CLI-03), the four verb cards (CLI-04…CLI-06) and the integration suite (CLI-07) build
> against one surface instead of five.
>
> **It is not user documentation.** As of card CLI-04 (2026-08-21) the package ships the
> `gebra` console script (`gebra.cli`, on `typer` per brief D-12) carrying the application
> level and the `verify` verb; as of card CLI-05 (2026-08-22) the three store-facing
> verbs beside it (`snapshot`, `diff`, `history` — §4.2, §4.3, §4.5); and as of card
> CLI-06 (2026-08-23) the fifth verb, `display` (§4.4), with its DIAGRAM-STYLE-GUIDE
> artifact — the full §1.1 verb set now ships, and an unknown verb is refused, never
> advertised. The CLI reference a user will read is DOC-15's, written after
> the verbs merge (WA-12 — docs tell no futures). The frozen, vendored specs (PROPERTY-CATALOG-SPEC, IR-SPEC,
> INTROSPECTION-SPEC, ANNOTATION-API-SPEC, …) live in the delivery repository and are
> read-only; this file restates them where it must and redefines nothing.
>
> **Status: FINAL.** Ratified as CLI-02's artifact (2026-08-05) and **stamped final at the
> D-12 promotion on 2026-08-31** (card CLI-08; the record is
> [docs/governance/D-12-PROMOTION.md](../governance/D-12-PROMOTION.md), which also
> dispositions every item in Appendix B). Final means no Phase-0 card amends this contract
> further: the verb set is five, the exit codes are §3's, and a later change needs its own
> card and a landing note in §7 recording what moved and why. Editorial corrections and
> landing records are not amendments.

---

## Table of contents

- [0. Scope, authority, status](#0-scope-authority-status)
- [1. The command surface](#1-the-command-surface)
- [2. Subject resolution](#2-subject-resolution)
- [3. Exit codes](#3-exit-codes)
- [4. The verbs](#4-the-verbs)
- [5. Diagnostics conventions](#5-diagnostics-conventions)
- [6. Configuration](#6-configuration)
- [7. Conformance obligations](#7-conformance-obligations)
- [Appendix A — the consolidated flag table](#appendix-a--the-consolidated-flag-table)
- [Appendix B — open items](#appendix-b--open-items)

---

## 0. Scope, authority, status

### 0.1 The presentation-only boundary

**The CLI adds no verification semantics of its own.** This is brief D-12's own framing of its
mandate — "D-12 owns **presentation only**: it wraps logic delivered by other teams and adds no
verification semantics of its own" — and it is the constraint every other section of this
document is written under. Concretely:

1. **No verdict is reached here.** Whether a property passes, which condition ID a finding
   carries, what a witness contains and what claim class it holds are the property catalog's
   (PROPERTY-CATALOG-SPEC §0.1–§0.4) and the validators' (VAL track). The CLI calls them and
   shows what they returned.
2. **No exit code is invented here.** §3 restates PROPERTY-CATALOG-SPEC §0.2's three codes and
   points at REPORT-FORMAT-SPEC §2 for the derivation over a whole run. Where this document
   assigns a code to a non-`verify` verb, it assigns one of those three to an outcome that verb
   already has; it defines no fourth **verdict-bearing** code and no fourth meaning. (The one
   code outside the ladder is `130` for an interrupt, §3.4 — the statement that the run was
   killed, which is not an answer about a workflow at all.)
3. **No structural fact is computed here.** Topology, Σ, node contracts, digests and V.S.F.E
   labels come from the IR and the SD engines. A diff's bump class is
   `WorkflowDiff.bump_class`; a history row's step is `LineageStep`; a report's severity counts
   are `gate.counts`. The CLI recomputes none of them, and a renderer that recomputed one would
   be a second place for the derivation to drift.
4. **No copy overstates what was checked.** Every rendered finding carries its claim class,
   witness-presence wording is the only wording P-02 gets, and a not-implemented marker is
   never shown as a pass (REPORT-FORMAT-SPEC §4.6, WA-06, lint-enforced by TE-15).
5. **Nothing is executed.** §0.5.

A change that would give a verb a verdict of its own — a severity the catalog does not define,
a safe/breaking classification for a diff, a pass/fail for `display` — is out of scope for this
document and for every card that cites it. The route for one is a spec change in the track that
owns the semantics, never a flag added here.

### 0.2 What this document fixes

1. The verb set and the invocation shape (§1), per the CLI-D4 ruling (PD-033).
2. Subject resolution: the three input modes, the target grammar, and what resolving a live
   target is and is not allowed to do (§2) — the card's `input-mode design` decision.
3. The exit codes of every verb, as a complete table (§3), passing through
   PROPERTY-CATALOG-SPEC §0.2 and REPORT-FORMAT-SPEC §2.
4. Each verb's arguments, flags, output surface and failure modes (§4) — the card's
   `flag surface details` decision, consolidated in Appendix A.
5. The diagnostics conventions (§5), per the CLI-D3 ruling (PD-031): framework, degradation,
   streams, multi-error reporting, did-you-mean suggestions, and the copy rules.
6. Configuration: what is *not* configurable in Phase-0 and why (§6) — the card's
   `config-file support` decision.

### 0.3 Authority chain

| Question | Authority |
|---|---|
| Severity ladder, the three exit codes, strict-mode semantics | PROPERTY-CATALOG-SPEC §0.2 — **frozen**; this document restates, never redefines |
| Claim classes, condition IDs, witness/failure/location shapes | PROPERTY-CATALOG-SPEC §0.1, §0.3, §0.4 — **frozen** |
| The run report, exit-code derivation over a run, rendering catalog, SARIF projection | REPORT-FORMAT-SPEC (card CLI-01) |
| Which machine formats ship, and under which flag | PD-015 (CLI-D1 ruling, ratified 2026-07-31) |
| Terminal diagnostics framework and its degradation | PD-031 (CLI-D3 ruling, ratified 2026-08-04) |
| The fifth verb's name and its output shape | PD-033 (CLI-D4 ruling, ratified 2026-08-04) |
| Diagram strategy and overlay encoding | PD-034 (CLI-D2 ruling, ratified 2026-08-04); DIAGRAM-STYLE-GUIDE (CLI-06) |
| What extraction may do to a live object | INTROSPECTION-SPEC §1–§2 — **frozen**; in code, `gebra.extraction.extract` |
| Sidecar discovery and annotation precedence | ANNOTATION-API-SPEC §2, §5 — **frozen** |
| Store layout, paths, file naming | PD-012 (SD-D2 ruling); in code, `gebra.store.SnapshotStore` |
| Snapshot writing, re-snapshot and version-assignment policy | SD track (SD-01, SD-02, SD-03) |
| Structural diff content and its S/F/E bump class | SD track (SD-04, SD-05); in code, `gebra.diff` |
| Version history content and its JSON projection | SD track (SD-06); in code, `gebra.lineage` |
| The pytest plugin's own flag surface | brief D-10; card TE-07 |

Where this document and a frozen spec appear to disagree, the frozen spec wins and the
disagreement is a defect to file (WA-03), never a local reinterpretation. Where it and
REPORT-FORMAT-SPEC appear to disagree about a report, REPORT-FORMAT-SPEC wins and the fix is an
edit to one of the two.

### 0.4 What this document does not own

- **Verification semantics** — §0.1.
- **The run report's shape, its serialization and its SARIF projection** — REPORT-FORMAT-SPEC.
  This document says which surface a flag selects, never what the surface contains.
- **Renderer architecture, palette, column widths, exact layout and wording** — CLI-03's
  latitude (its card and PD-031), within REPORT-FORMAT-SPEC §4/§5's fact sets and copy rules.
- **Diagram style, overlay encoding, large-graph handling** — CLI-06 and DIAGRAM-STYLE-GUIDE,
  within PD-034's sketch.
- **Snapshot policy** — whether an unchanged workflow is re-snapshot, and what label a new
  snapshot gets, are SD-03's; `gebra snapshot` passes the question to the engine and reports
  the answer.
- **The pytest plugin's flags** — TE-07's. The two surfaces must tell the same story in the
  same vocabulary (D-12's shared-formatting requirement); they are not required to spell their
  flags identically, and §3.3 fixes the one spelling they do share.

### 0.5 Never-invokes

WA-07 and INTROSPECTION-SPEC §1 bind every path this document describes: **no verb executes a
workflow node, a router, a tool or a model, and none opens a network connection.** Two
consequences are worth stating explicitly, because the CLI is the one place a user hands gebra a
*live* object rather than a file:

1. **Importing is not invoking, and it is the user's own act.** Resolving an import target
   (§2.4) imports the named module, which runs that module's top-level code — the same thing
   `import travel_booking` does in a REPL. Beyond that import, **the CLI calls nothing on its
   own initiative**: it reads the attribute, and it hands what it found to `extract()`. The one
   case where the CLI calls a user object at all is the explicit `--call` opt-in of §2.4, which
   exists precisely so that executing user code is something a user asked for by name.
2. **What happens after that is `extract()`'s, and this document does not restate it.**
   INTROSPECTION-SPEC §1 is the never-invokes authority for extraction, including the one
   substrate call it licenses — `get_graph()`, which the shipped extractor makes behind the
   hazard gate `gebra.extraction.compiled` documents: on a compiled graph with no builder, where
   the drawing is the only surface, and on one with a builder only for the §4.3 rule-2
   cross-check the caller asks for (DEC-47). The CLI takes the library's default: without
   `--cross-check` (§4.1–§4.3) it hands `extract()` no such request, so on a compiled graph with
   a builder no drawing is taken; with it, it hands `extract()` that request and nothing more,
   and the drawing is taken behind the same gate, which may decline it. The CLI adds no call of
   its own to that surface and relaxes no gate; claiming here that extraction makes *no*
   substrate call would misstate the frozen rules it defers to.
3. **The tripwire lands with the path, per card.** WA-07 requires never-invokes coverage in the
   same change as each new extraction path, and three verbs can reach one:

   | Path | Card that must land its tripwire |
   |---|---|
   | `gebra verify` over a live target | CLI-04 |
   | `gebra snapshot` over a live target | CLI-05 |
   | `gebra diff` with one or both sides a live target | CLI-05 |

   Each lands a sentinel target module exercised **through the CLI's own entry point**, not
   through `extract()` alone, arming at least: node callables in the returned graph; an
   attribute that is a zero-argument callable but not a graph factory (pinning §2.4's refusal
   to call without `--call`); an attribute whose callable needs arguments (pinning the exit-2
   refusal); and an import-time marker, so the "top-level code runs" concession above is
   observed rather than assumed. The sentinel derives from `BaseException` and **records the
   call before raising**, and the assertion is on that record — never on the exit code, which
   §3.4 makes uninformative by mapping an escaping exception to a specified exit `2`. This is
   the pattern `tests/sample_workflows/sentinel_resolution.py` already uses, and the reason it
   uses it.

`gebra display` and `gebra history` reach no live object at all: `history` reads a store, and
`display` accepts no import reference (§4.4) — an import-shaped target given to it is a usage
error, not a resolution.

### 0.6 Code anchors

The package symbols this document names. They exist, and as of CLI-04 the `verify` verb calls
its rows through `gebra.cli`; as of CLI-05 the store- and diff-facing rows are called by
`snapshot`, `diff` and `history`; and as of CLI-06 the loader and store rows are called by
`display` too, whose emitter is `gebra.display` (PD-034; DIAGRAM-STYLE-GUIDE).
`tests/docs/test_cli_spec.py` imports every row, so a rename in the package fails a test
here rather than rotting quietly in prose.

| Symbol | What the CLI uses it for |
|---|---|
| `gebra.__version__` | `tool.version` in a run report; `gebra --version` |
| `gebra.extraction.extract` | the one extraction entry point, for a live target (§2.4) |
| `gebra.extraction.ExtractionError` | a refused object — exit 2, `stage: "extraction"` |
| `gebra.ir.read_ir` | loading an IR document, YAML or JSON by suffix (§2.2) |
| `gebra.ir.YAML_SUFFIXES` | the `.yaml`/`.yml` half of the suffix rule |
| `gebra.ir.JSON_SUFFIXES` | the `.json` half of the suffix rule |
| `gebra.ir.IR_VERSION` | `subject.ir_version` |
| `gebra.ir.graph_version` | `subject.graph_version` for a subject that carries no digest yet |
| `gebra.store.SnapshotStore` | every store read and write (§2.5) |
| `gebra.store.STORE_DIRNAME` | the default store directory name (`.gebra`) |
| `gebra.store.SNAPSHOTS_DIRNAME` | where snapshots live under it |
| `gebra.store.REPORTS_DIRNAME` | where SD-07's audit exports live under it |
| `gebra.store.META_FILENAME` | the store index `history` and `current` are read from |
| `gebra.store.StoreError` | a store refusal — exit 2 |
| `gebra.versioning.Version` | parsing and comparing a V.S.F.E label |
| `gebra.versioning.VersionFormatError` | a malformed label — exit 2 |
| `gebra.diff.workflow_diff` | `gebra diff`'s engine call |
| `gebra.diff.WorkflowDiff` | what it renders, including `bump_class` |
| `gebra.diff.EVOLUTION_SAFETY_DEFERRED` | the deferred-P-12 marker every diff carries (§4.3) |
| `gebra.lineage.lineage` | `gebra history`'s engine call |
| `gebra.lineage.compare` | the two-version diff over a store (§4.3) |
| `gebra.lineage.dump_lineage` | `gebra history --format json` |
| `gebra.lineage.LINEAGE_DOCUMENT_VERSION` | the version line that projection carries |
| `gebra.lineage.LineageError` | an unknown or empty window — exit 2 |
| `gebra.verify.PROPERTY_SLUGS` | the thirteen catalog slugs `--strict=<slug>` ranges over |
| `gebra.verify.WEDGE_SLUGS` | the five whose absence is a dispatch error (§3.1) |
| `gebra.verify.NotImplementedMarker` | the outcome shown as *not checked*, never as a pass |
| `gebra.verify.to_json` | the serialization profile a machine report is written under |

---

## 1. The command surface

### 1.1 The five verbs

```
gebra verify | snapshot | diff | display | history
```

| Verb | One line | Wraps | Card |
|---|---|---|---|
| `verify` | Run the registered validators over a workflow definition and report the result. | `verify()` aggregation (VAL-11) over `gebra.extraction` / `gebra.ir` | CLI-04 |
| `snapshot` | Record a V.S.F.E-versioned snapshot of a workflow definition. | `gebra.store` + SD-03's engine | CLI-05 |
| `diff` | Show what moved between two workflow definitions, and which counters it bumps. | `gebra.diff.workflow_diff` | CLI-05 |
| `display` | Render a workflow definition as Mermaid, optionally overlaid with a run report. | CLI-06's emitter over `gebra.ir` | CLI-06 |
| `history` | List the versions a store holds, oldest first, with per-step summaries. | `gebra.lineage` | CLI-05 |

**The fifth verb is `history`, not `trace`.** PD-033 (CLI-D4, ratified 2026-08-04) renamed it
before it shipped: `trace` means runtime traces bound to a graph in a future hosted
surface, so the name collided at three separate layers, and nothing in the package spells a
verb `trace`. `gebra trace` is not an alias, not a deprecation shim and not a hidden command —
it does not exist, and a user who types it gets the unknown-verb diagnostic of §5.4.

### 1.2 Invocation shape

```
gebra [--version] [--help]
gebra <verb> [ARGUMENTS] [OPTIONS]
```

- One verb per invocation. There are no verb aliases and no abbreviation matching: `gebra ver`
  is an unknown verb, not `verify` (an abbreviation that resolves today can resolve elsewhere
  when a later verb is added, and a CI line that changes meaning on upgrade is worse than one
  that fails).
- Options may follow their arguments or precede them; `--` ends option parsing, so a target
  whose name begins with `-` stays addressable.
- Long options only, with two exceptions: `-o` for `--output` and `-h` for `--help`. A one-verb,
  CI-facing tool gains little from short flags and loses the readability of a CI line that
  states what it does.

### 1.3 Options every verb accepts

| Option | Meaning |
|---|---|
| `--help`, `-h` | Print the verb's usage and exit `0`. |
| `--color` / `--no-color` | Force styled or plain output, overriding auto-detection (§5.1). |

`--version` is an application-level option only (`gebra --version`): it prints
`gebra <gebra.__version__>` on stdout and exits `0`. It is not a per-verb flag, because a run
report already carries `tool.version` and a second place to read it invites the two to drift.

### 1.4 What is not a verb

- **No `gebra run`, and no execution flag anywhere.** gebra never executes a workflow (D-018,
  amended by D-023: execution belongs to the substrate). This is not a gap to be closed later
  in this repository.
- **No `gebra init`, `test` or `push`.** Those were D-04's Rust/clap CLI for the bespoke DSL
  pipeline, which brief D-12 supersedes.
- **No `gebra export`.** MCP/OpenAPI export of verified IR is brief D-13, post-MVP.
- **No extension commands.** The VS Code lens (decision D-028) is P2 and outline-level only
  (CLI-08); nothing in Phase-0's CLI serves it.
- **No property-selection flags** (`--select`, `--skip` or equivalents) on `gebra verify`. The
  exit codes of §3 are defined over a run of all thirteen properties, and REPORT-FORMAT-SPEC
  §1.4 rule 2 makes a run missing a wedge validator a tool error rather than a thin gate wearing
  a pass. Selection stays with the pytest plugin (TE-07), where the scope of a test run is the
  user's own choice, expressed per test rather than per gate.

---

## 2. Subject resolution

A verb operates on a **subject**: one workflow definition, obtained one of three ways. The
three ways are exactly REPORT-FORMAT-SPEC's `Subject.input_mode` values, and resolution is what
fills that model.

### 2.1 The three input modes

| `input_mode` | The subject is | Obtained by | `subject.source` |
|---|---|---|---|
| `extracted` | a live object in an importable module | `gebra.extraction.extract` (§2.4) | the target reference the invocation named, verbatim (e.g. `travel_booking:build_graph`) |
| `ir-document` | a serialized IR file | `gebra.ir.read_ir` | the path exactly as the invocation gave it |
| `snapshot` | one stored version in a `.gebra/` store | `gebra.store.SnapshotStore.read` | the stored snapshot's `extracted_from.source` |

`subject.version` (the V.S.F.E label) is present exactly in `snapshot` mode, and
`subject.extractor_version` exactly in `extracted` mode — both are REPORT-FORMAT-SPEC §1.2's
model invariants, not this document's rules.

### 2.2 The target grammar and the detection rule

Every verb that takes a subject takes it as a positional `TARGET`. The mode is read off the
target's own grammar, in this order, and the three grammars are disjoint:

1. **V.S.F.E label** — four dot-separated ASCII decimal components (`gebra.versioning.Version`),
   optionally followed by the format-migration suffix `+ir<major>.<minor>` a store label carries
   when its snapshot records a pure format migration (`gebra.versioning.migration_label`; amended
   at SD-15 — §7's note), matching `^\d+\.\d+\.\d+\.\d+(\+ir\d+\.\d+)?$`. → `snapshot` mode,
   resolved against the store of §2.5. Examples: `1.4.2.0`, `1.4.2.0+ir1.2`.
2. **IR document** — a target whose suffix is one of `gebra.ir.YAML_SUFFIXES` or
   `gebra.ir.JSON_SUFFIXES` (`.yaml`, `.yml`, `.json`). → `ir-document` mode. Example:
   `build/travel-booking.ir.yaml`. The suffix decides, and nothing sniffs content — the same
   rule `read_ir` already applies.
3. **Import reference** — `module[.submodule…]:attribute`, matching
   `^[A-Za-z_][A-Za-z0-9_]*(\.[A-Za-z_][A-Za-z0-9_]*)*:[A-Za-z_][A-Za-z0-9_]*$`. →
   `extracted` mode. Example: `travel_booking:build_graph`.
4. **Anything else** is a resolution failure: exit `2`, `stage: "input"`, with the diagnostic
   of §5.4 naming which of the three shapes the target came closest to.

Rule 1 precedes rule 2 because a label has no suffix, and rule 2 precedes rule 3 because a
Windows path can carry a colon while no import reference carries a recognized IR suffix. A
target that would match two rules is a bug in this table, not a coin flip in an implementation:
the ordering is normative and CLI-04 tests it directly.

**Not every verb accepts every mode.** The rules above say which mode a target *names*; which
modes a verb *takes* is that verb's own table (§4), consolidated in Appendix A. A target whose
grammar names a mode its verb does not accept is a usage error (exit `2`, §3.4) saying so — it
is never resolved through a mode the verb does not have. This is what closes `gebra display`:
rule 3 is not available there, so `gebra display travel_booking:build_graph` is refused before
any import happens, and `display` reaches no live object on any path (§0.5, §4.4).

### 2.3 Explicit mode selectors

Detection is a convenience, never the only way in. Each mode has an explicit selector that
skips detection entirely:

| Selector | Mode | Notes |
|---|---|---|
| `--ir PATH` | `ir-document` | Removes the detection ambiguity for a path §2.2 would read as something else (a file literally named `1.4.2.0`, say). It does not widen the loader: `read_ir` still chooses YAML or JSON by suffix, and still refuses a suffix it does not recognize. |
| `--import REF` | `extracted` | `REF` must match rule 3's grammar. |
| `--snapshot VERSION` | `snapshot` | `VERSION` must be a V.S.F.E label held by the store. |

The selectors are mutually exclusive with each other and with a positional `TARGET`. Giving two
is a usage error (exit `2`, §3.4) naming both, never a silent precedence. Giving none, on a verb
that requires a subject, is a usage error too — no verb guesses a default subject from the
working directory.

### 2.4 Import-path resolution, and its never-invokes boundary

Resolving `module:attribute` is exactly three steps, and the boundary between them and anything
else is load-bearing (§0.5, WA-07):

1. **Import the module** with `importlib.import_module`. The module's top-level code runs — the
   user asked for this module by naming it, and a definition that only exists after its module
   executes cannot be reached any other way. `sys.path` is the interpreter's own (the working
   directory and `PYTHONPATH` behave as they do for any Python program); the CLI inserts no
   path of its own, so an invocation that works in a shell works the same way under CI.
2. **Read the attribute** with `getattr`. Nothing is called.
3. **Refuse anything that is not already a workflow object** — unless the invocation carried
   `--call`:
   - the attribute **is** a workflow object (a `StateGraph`, a compiled graph, or another
     `Runnable`) → it is the subject, and nothing was called;
   - the attribute is anything else → refused: exit `2`, `stage: "input"`, naming what it found
     and telling the user either to name a module-level graph object (`graph = build_graph()`
     in their own module — the construction then happens at import, which is step 1's already-
     licensed act) or to pass `--call` if they want gebra to call this attribute.

**`--call` is the one place the CLI executes user code on purpose, and it is opt-in.** With it,
step 3 calls the named attribute **once, with no arguments**, and takes the return value as the
subject. Three rules bound it:

- **No arity introspection.** The CLI does not probe the callable's signature to decide whether
  calling it is safe: a signature probe is itself user-influenced (`__signature__`,
  `__wrapped__`), and "takes no arguments" does not distinguish a graph factory from an
  application entry point. It calls with no arguments; a callable that needed some raises, and
  that is exit `2`, `stage: "input"`, with the exception reported.
- **gebra makes no claim about what the call does.** A factory that reaches the network or
  warms a model client is doing so because the user named it and passed `--call` — the same
  category as the module-level code step 1 runs. What this document fixes is what *gebra*
  does: one call, no arguments, nothing else, and then `extract()`'s frozen read-only
  introspection over whatever came back (§0.5 item 2).
- **The refusal is the default.** Without `--call`, no attribute is ever called, so
  `gebra verify travel_booking:main` cannot start an application by accident. The refusal
  message is a usage aid, not a fallback that quietly does it anyway.

`extract()` then produces the IR and its envelope. `--sidecar PATH` overrides
ANNOTATION-API-SPEC §2's discovery for this extraction (it is `extract()`'s own `sidecar`
argument, passed through); it is accepted only in `extracted` mode, since the other two modes
extract nothing, and giving it elsewhere is a usage error rather than a silently ignored flag.
On `gebra diff`, where each side resolves independently, `--sidecar` is accepted only when
exactly one side is an import reference; with two, discovery applies to both and the flag is a
usage error rather than a path silently used twice.

Extraction warnings are rendered, never dropped (§5.2). An `ExtractionError` is exit `2` with
`stage: "extraction"`.

### 2.5 Store resolution

`--store DIR` names the store directory itself — the directory that contains
`gebra.store.SNAPSHOTS_DIRNAME` and `gebra.store.META_FILENAME`. Its default is `./.gebra` —
the `gebra.store.STORE_DIRNAME` directory in the working directory, which is what
`SnapshotStore.for_project(Path.cwd())` computes.

There is **no upward search** for a store. Sidecar discovery walks upward because
ANNOTATION-API-SPEC §2 says it does; a store does not, because an invocation that silently
found a parent project's store would write a snapshot into a history the user was not looking
at. A store that does not exist reads as an empty one (that is `SnapshotStore`'s own rule), so
`gebra history` in a project with no store lists an empty history and exits `0`; `gebra
snapshot` creates the store on first write.

### 2.6 Resolution failures

Every failure below is exit `2` — no verdict was reached — and carries the
REPORT-FORMAT-SPEC §2.4 stage it maps to:

| Failure | `stage` |
|---|---|
| Target matches none of the three grammars | `input` |
| IR document missing, unreadable, or of an unrecognized suffix | `input` |
| Module not importable, attribute missing, attribute not a workflow object with no `--call` given, or a `--call` attribute that raised | `input` |
| Version label malformed, or not held by the store | `input` |
| Store index unreadable, snapshot file missing or failing its digest check | `input` |
| Importing the module raised | `input` |
| A `--report` overlay file is unreadable, is not a valid run report, or carries a `report_format` MAJOR this build does not know (§4.4) | `input` |
| `extract()` raised `ExtractionError` | `extraction` |
| An IR document did not validate against the IR model (`ir_version` 1.0, 1.1 or 1.2), or has no canonical form | `ir-validation` |
| A wedge validator is not registered, or a validator answered for another property | `dispatch` |

Reach: `ir-validation` applies to every verb that loads an IR document; `dispatch` is reached
only by a run that dispatches validators — `gebra verify`, and the eligibility run inside
`gebra snapshot` (§4.2). Everything else applies to every verb that resolves a subject. For
verbs that emit no run report (§4.3–§4.5), the stage is still the vocabulary the diagnostic
uses, so one taxonomy covers the whole CLI.

---

## 3. Exit codes

### 3.1 The three codes

PROPERTY-CATALOG-SPEC §0.2 fixes three, and those three are the only codes that say anything
about a workflow. Restated here, not redefined:

| Exit code | Condition (§0.2) |
|---|---|
| `0` | Verify pass: zero FATAL/ERROR findings. WARNING findings may be present; they are rendered as notes and do not affect the code. |
| `1` | Verify fail: at least one FATAL or ERROR finding — or a WARNING promoted under strict mode. FATAL additionally suppresses snapshot recording. |
| `2` | Tool error: extraction or IR validation failed before any property ran. No verdict was reached; exit 2 is never a verification result. |

The derivation over a whole run — which records count as findings, how strict mode reaches
them, and why a missing wedge validator is a tool error — is REPORT-FORMAT-SPEC §2, and
`gebra verify` returns `gate.exit_code` from the run report it rendered. It computes nothing
alongside it.

### 3.2 The complete per-verb table

Every verb, every code it can return, and the condition. A cell reading *never* is a statement,
not an omission: that verb cannot return that code.

| Verb | `0` | `1` | `2` |
|---|---|---|---|
| `verify` | `gate.outcome` is `pass` or `pass-with-notes` — no FATAL/ERROR finding, and no strict promotion | `gate.outcome` is `fail` — at least one FATAL or ERROR finding, or at least one WARNING-grade record promoted by the strict policy (§3.3) | `gate.outcome` is `tool-error` — any row of §2.6; the run report carries `error.stage` and no outcomes |
| `snapshot` | the store call completed: a snapshot was recorded, or SD-03's policy recorded nothing because nothing moved | recording was refused because the run was not snapshot-eligible — `gate.snapshot_eligible` is `false` which, for a run that reached a verdict, is `counts.fatal > 0` (§0.2: a FATAL means no snapshot is recorded; the field's full derivation is REPORT-FORMAT-SPEC §2.5's) | subject resolution failed (§2.6), the run that decides eligibility reached no verdict (any tool-error stage, §2.6), or the store refused the write (`StoreError`) |
| `diff` | the comparison completed — by default whether or not anything moved; and, with or without `--exit-code`, when the two sides differ in their `ir_version` stamp alone (no content differs and no counter moves — §4.3, PD-059 D7b) or are a format migration with nothing else moved (§4.3, SD-15) | **only with `--exit-code`**: the comparison completed and the two sides differ in content (`WorkflowDiff.has_changes`). A difference signal, never a verdict — §4.3; a stamp-only pair and a pure format migration are not a difference | either side failed to resolve (§2.6), a stored snapshot failed its digest check, the engine refused the pair (a format migration whose down-projection leaves no node — DEC-43 §3.6), or the engine found neither a delta nor a stamp move nor a format migration for two differing digests — a coverage defect in the diff engine, reported on stderr per §3.4 and never as a clean run, with or without `--exit-code` |
| `display` | the diagram was emitted | *never* — `display` reaches no verdict and reports no difference | the subject failed to resolve (§2.6), or an overlay report was refused (§4.4) |
| `history` | the history was listed, including an empty history from a store that does not exist | *never* — a listing is not a verdict | the store index was unreadable, or a window argument named a version the history does not hold |

Two rules bind the whole table:

- **Exit `2` never carries a verdict.** Whatever partial work happened, an exit-2 invocation
  says only that no answer was reached — REPORT-FORMAT-SPEC §2.4 keeps `properties` empty for
  exactly this reason.
- **Exit `1` is only ever "the gate says no".** For `verify` it is a failing gate; for
  `snapshot` it is §0.2's own refusal to record; for `diff --exit-code` it is a requested
  difference signal. No verb returns `1` for a condition it merely found interesting.

### 3.3 Strict mode

```
--strict                      promote every WARNING in the run
--strict=<slug>[,<slug>…]     promote only the named properties' WARNINGs
```

`--gebra-strict` is accepted as an **exact alias** of `--strict`, in both forms. It is the
spelling PROPERTY-CATALOG-SPEC §0.2 writes, and the one TE-07's pytest plugin is to carry, so
an invocation copied from the frozen spec — or from a CI file that also runs the plugin — works
unchanged; `--strict` is the canonical spelling for a dedicated binary, matching the unprefixed
`--format` §0.5 writes. The two spellings are one flag: same semantics, same recording, and
giving both is a usage error rather than a double promotion. **`gebra verify --help` shows both
spellings**, so a reader who arrived from the frozen spec finds the one they typed.

- `<slug>` values are the thirteen catalog slugs of `gebra.verify.PROPERTY_SLUGS`. An
  unrecognized slug is a usage error (exit `2`) with the did-you-mean of §5.4 — never a silently
  ignored name, which would leave a CI gate quietly weaker than its author believed.
- The policy in force is recorded verbatim in `gate.strict` (`mode: off | all | per-property`,
  with `properties` for the third), so a reader of the report knows which gate produced the
  code.
- **Promotion moves the gate, never the record.** A promoted finding keeps `severity: warning`
  and its claim class; the only trace is `gate.exit_code`, `gate.outcome` and
  `gate.promotions`. Rendering a promoted HEURISTIC advisory with the weight of a DEFENSIBLE
  finding is the overstatement WA-06 exists to prevent (REPORT-FORMAT-SPEC §4.6 rule 6).
- **Reach** is REPORT-FORMAT-SPEC §2.3's, unchanged: WARNING failures, co-failures, advisories
  (matched on the record's own owning property, not its host report) and WARNING-grade witness
  notes.
- `--strict` is accepted by `gebra verify` only. It is a gate policy, and the other four verbs
  have no gate; in particular `gebra snapshot` does not take it, because snapshot eligibility
  turns on `counts.fatal` alone and promotion never moves the ladder (REPORT-FORMAT-SPEC §2.5).

### 3.4 Usage errors, interrupts and unhandled exceptions

- **A usage error is exit `2`**: an unknown verb, an unknown flag, a missing required argument,
  two mutually exclusive selectors, a flag on a verb that does not accept it, a target naming a
  mode the verb does not accept (§2.2), or a flag value outside its closed set. A usage error is
  **not** a tool error in the run report's sense: the invocation never became a run, so it has
  no `ToolError.stage`, and **no run report is emitted on any format** — including
  `--format json`, where the alternative would be a report describing something that never ran.
  It is a stderr diagnostic and an exit code, and nothing else (§5.5).
- **An interrupt (SIGINT) is exit `130`** — the shell convention for "terminated by SIGINT",
  and deliberately outside §0.2's three codes, which describe answers. A CI system reading
  `130` learns the run was killed, not that a workflow failed.
- **An unhandled exception is exit `2`**, reported as a tool error with the traceback on
  stderr and an invitation to file it. A crash is not a finding (REPORT-FORMAT-SPEC §2.4) and
  must never be reported as a clean run.
- **A build defect a verb detects is exit `2` too**, with the fact on stderr and the same
  invitation, and no traceback, since the verb saw it coming. The one named instance:
  `gebra diff` over a pair whose digests differ while the engine reports no delta and no
  `ir_version` stamp move — a coverage defect in the diff engine, unreachable through the
  engine today and guarded rather than assumed (PD-059, second-pass ratification). It exits
  `2` with or without `--exit-code`: no answer was reached, so there is no difference to
  signal and nothing to render.
- **An `--output` file that cannot be written is exit `2`**, with a stderr diagnostic naming
  the path and the failure — no traceback, since a missing directory is an environment fact
  rather than a bug to file. The run may have reached a verdict, but the artifact was not
  delivered where the invocation asked, and an undelivered answer is never presented as one;
  the artifact is not rerouted to stdout, which the invocation asked to keep clean. *(Recorded
  at CLI-04, 2026-08-21 — this case predates no behavior; the first build to have `--output`
  ships this rule.)*

### 3.5 What never moves an exit code

- **Extraction warnings.** They are rendered (§5.2), and they are not findings: the severity
  ladder is the catalog's, and INTROSPECTION-SPEC §8's warning taxonomy is a different
  vocabulary. A warning-free extraction is a strict-mode bar for the *extractor*'s conformance
  suite (EX-14), not a CLI gate.
- **Extraction notes in the run report.** The warnings above, and the disclosures
  INTROSPECTION-SPEC §8 admits beside them (DEC-36, DEC-40), carried as `extraction_notes` since
  `report_format` 1.4 (REPORT-FORMAT-SPEC §1.2). A note is never a finding: it moves no exit
  code, enters no count, and no strict flag promotes it (PROPERTY-CATALOG-SPEC §0.6 item 8).
  A disclosure is outside the warning taxonomy, so it does not count against the extractor's
  warning-free bar either (DEC-36 §3.8). *(Added at CLI-12, 2026-11-13.)*
- **Not-implemented markers.** A property whose registry row is `deferred-to-phase-1` has no
  validator in this release; a run is neither stronger nor weaker for saying so
  (REPORT-FORMAT-SPEC §2.2).
- **Did-you-mean suggestions, progress output and styling.** Display only.
- **`--no-color`, `--format`, `-o`.** Choosing a surface never changes the answer written on
  it. CLI-07 tests this directly: the same subject under all three `verify` formats returns one
  exit code.

---

## 4. The verbs

Each subsection fixes the verb's synopsis, its arguments and flags, what it writes, and its
exit codes. Layout, column widths, ordering within a block and phrasing are CLI-03's, CLI-05's
and CLI-06's latitude within REPORT-FORMAT-SPEC §4/§5 and DIAGRAM-STYLE-GUIDE.

### 4.1 `gebra verify`

```
gebra verify [TARGET] [--ir PATH | --import REF | --snapshot VERSION] [--store DIR]
             [--sidecar PATH] [--call] [--cross-check] [--strict[=SLUG,…]]
             [--format {human,json,sarif}] [--output PATH] [--color | --no-color]
```

Resolves a subject (§2), obtains its IR, runs the registered validators through the `verify()`
aggregation (VAL-11), and writes the resulting run report on the selected surface. It reaches
no verdict of its own and returns `gate.exit_code`.

| Flag | Value | Default | Meaning |
|---|---|---|---|
| `--ir` / `--import` / `--snapshot` | see §2.3 | — | explicit mode selectors, mutually exclusive with `TARGET` |
| `--store` | directory | `./.gebra` | the store `--snapshot` resolves against (§2.5) |
| `--sidecar` | path | ANNOTATION-API-SPEC §2 discovery | the `gebra.toml` extraction uses; `extracted` mode only (§2.4) |
| `--call` | — | off | call the named attribute once, with no arguments, to obtain the workflow object; `extracted` mode only, and the only path on which the CLI executes user code (§2.4) |
| `--cross-check` | — | off | ask the extraction for the builder-primary cross-check (DEC-47 §3.2) and show its outcome on stderr (§5.2); `extracted` mode only — elsewhere nothing is extracted and the flag is a usage error. It moves no exit code and adds no run-report member; the report differs only by the `builder-compiled-divergence` note an asked-for comparison may add (§3.5) |
| `--strict` | absent, bare, or `=<slug>[,<slug>…]` | absent | strict promotion (§3.3); alias `--gebra-strict` |
| `--format` | `human`, `json`, `sarif` | `human` | which of REPORT-FORMAT-SPEC §0.1's three surfaces to write |
| `--output`, `-o` | path | stdout | write the artifact to a file instead of stdout (§5.2) |
| `--color` / `--no-color` | — | auto-detected | force styled or plain output (§5.1) |

**Formats.** `human` is the default terminal rendering (REPORT-FORMAT-SPEC §5, PD-031's
framework). `json` is the run report itself, serialized under §1.5's profile — lossless, and
what the pytest plugin and any non-GitHub CI consume. `sarif` is the lossy, findings-only SARIF
2.1.0 projection of REPORT-FORMAT-SPEC's Appendix A — a clean run still emits a log with
`results: []`, so a
consumer closes fixed alerts. This answers REPORT-FORMAT-SPEC's open item OI-6: **`json` must
be spelled explicitly**; the no-flag default is the human surface, and `--format human` is a
legal way to say so in a script that wants to be explicit.

**Snapshot subjects.** `--snapshot 1.4.2.0` verifies a stored version rather than the working
definition: `subject.input_mode` is `snapshot`, `subject.version` carries the label, and
`subject.graph_version` is the stored digest. This is the same document SD-07's audit export
writes (REPORT-FORMAT-SPEC §6); the CLI does not write that file (Appendix B, OI-4).

**Exit codes.** §3.2's `verify` row.

### 4.2 `gebra snapshot`

```
gebra snapshot [TARGET] [--ir PATH | --import REF] [--store DIR] [--sidecar PATH]
               [--call] [--cross-check] [--quiet] [--color | --no-color]
```

Records a V.S.F.E-versioned snapshot of the resolved subject in the store. `--snapshot` is not
a selector here: a stored version is already a snapshot.

| Flag | Value | Default | Meaning |
|---|---|---|---|
| `--ir` / `--import` | see §2.3 | — | explicit mode selectors |
| `--store` | directory | `./.gebra` | the store written to; created on first write (§2.5) |
| `--sidecar` | path | discovery | as `verify` (§2.4) |
| `--call` | — | off | as `verify` (§2.4) |
| `--cross-check` | — | off | as `verify`; the snapshot recorded carries no cross-check record, so what is recorded does not change |
| `--quiet` | — | off | write only the recorded version label to stdout, or nothing when nothing was recorded |
| `--color` / `--no-color` | — | auto-detected | as `verify` |

**The §0.2 recording rule binds this verb.** A FATAL finding means no snapshot is recorded, so
`gebra snapshot` reads `gate.snapshot_eligible` from a verify run over the same subject and
refuses to write when it is `false` (exit `1`, with the FATAL findings rendered so the refusal
is legible). It applies that field; it does not re-derive the rule, and there is no flag to
bypass it — a flag that recorded a snapshot §0.2 says must not be recorded would be the CLI
adding semantics of its own (§0.1).

**The subject is resolved once.** The eligibility run and the write share one resolution and one
IR: a module is imported once, a `--call` attribute is called at most once per invocation, and
the digest the store records is the digest the gate saw. Resolving twice would double any
side effect the user's own module has and could, in principle, record a snapshot of something
the gate never examined.

**What it writes.** On success: the version label recorded, the file it was written to, and
which of S/F/E moved relative to the previous current version. When SD-03's policy records
nothing (an unchanged workflow, per its own re-snapshot rule), that is exit `0` and a statement
that nothing moved — never a fabricated new label. Label assignment and re-snapshot policy are
SD-03's; this verb reports the engine's answer.

**Exit codes.** §3.2's `snapshot` row.

### 4.3 `gebra diff`

```
gebra diff BEFORE AFTER [--store DIR] [--sidecar PATH] [--call] [--cross-check]
           [--exit-code] [--output PATH] [--color | --no-color]
```

Renders the structural delta from `BEFORE` to `AFTER`. Both sides are positional and both are
required: there is no implied "latest versus working" default, because a default that changed
with the store's contents would make a CI line mean different things on different days. Each
side resolves independently by §2.2's rules, so a version label, an IR document and an import
reference may be mixed freely — `gebra diff 1.4.2.0 travel_booking:build_graph` compares a
stored version against the working definition.

| Flag | Value | Default | Meaning |
|---|---|---|---|
| `--store` | directory | `./.gebra` | the store a version-label side resolves against |
| `--sidecar` | path | discovery | applies to an import-reference side; a usage error when the sides that are import references number anything other than one (§2.4) |
| `--call` | — | off | applies to every import-reference side of this invocation (§2.4) |
| `--cross-check` | — | off | applies to every import-reference side, each side's outcome line naming it (§5.2); a usage error when neither side is one. The rendering and the exit code do not change |
| `--exit-code` | — | off | return `1` when the two sides differ (§3.2) |
| `--output`, `-o` | path | stdout | write the rendering to a file |
| `--color` / `--no-color` | — | auto-detected | as `verify` |

**What it renders.** `WorkflowDiff` as the engine returns it: both anchors (each side's
`graph_version`, plus its V.S.F.E label when the side came from a snapshot), the topology,
contract and state deltas, the `regrouped` flag, and the **S/F/E bump class**. When both sides
are stored versions the engine call is `gebra.lineage.compare`, which reads both snapshots with
the store's digest check on. A `dynamic` edge (`ir_version` 1.1 — DEC-28; diffed since SD-13
under PD-059) has no target, and its line says so rather than leaving a blank or inventing a
head: `edge plan -> (targets not statically known) [dynamic] guard route_legs`; on a persisting
router whose guard moved the line carries the guard alone — `edge plan [dynamic]: guard
route_legs -> route_v2` — because the kind has no target to report as unchanged. The phrase is
fixed by the verb, not by the engine, and is the one place this document names a rendering of
the engine's `None`.

**The stamp-only pair is named, at exit `0`.** Two sides that differ in their `ir_version` stamp
and in nothing else — an over-stamped twin of the same content, admitted by IR-SPEC §2.5 note 7
(DEC-34) — have different digests and an empty bump class: `ir_version` is inside the digest
and outside every V.S.F.E slice (IR-SPEC §8, "two migration regimes, never conflated"). The
verb renders the header (bump class `none`) and then one line, `only the ir_version stamp
moved: 1.0 -> 1.1 — no content differs and no V.S.F.E counter moves (IR-SPEC §8: a stamp
change at equal floors, neither a format migration nor a workflow migration)` (the parenthesis
reworded at SD-15 — §7's note), and exits `0` with or without `--exit-code`: no content
differs, so there is no difference to signal (§3.2's `diff` row; PD-059 D7b as ratified — until
its close-out this pair was an unhandled exception, §3.4).

**A format migration is named, and so is each mounted graph's level** (SD-15 — §7's note). When
the after side needs a later `ir_version` than the before side (IR-SPEC §8's format-migration
pair, read by floor, never by stamp), the engine compares the after side down-projected to the
before side's version, and the verb renders one line in the phrase every surface uses —
`format migration: ir_version 1.1 -> 1.2` — after the header. When that comparison finds
nothing, the line says so and the run exits `0` with or without `--exit-code`, as for the
stamp-only pair; when it finds something, the sections below the line are what it found, and
`--exit-code` exits `1`. A node whose `barriers` groups moved renders in its level's topology
section; a node carrying a mounted graph's level (`subgraph`) whose level differs gets a section
of its own, `child level of node <id>`, with that level's counters and its own topology, contract
and state sections, nested levels after it.

**The deferred-P-12 marker is rendered honestly.** Every `WorkflowDiff` carries
`EVOLUTION_SAFETY_DEFERRED` — the property registry's `not_implemented("evolution-safety")`
marker. It renders as *not checked*, with its status, exactly as a marker renders in a run
report (REPORT-FORMAT-SPEC §4.2): **no diff is labelled safe or breaking**, in any format, at
any severity. P-12 `evolution-safety` has no validator in this release, the bump class is a
statement about which counters moved and not about risk, and copy that turned one into the
other would be precisely the overclaim WA-06 forbids. A diff has no surrounding pass/fail
context to read the marker against, so one more rule holds here that §4.2 there states for a
run: the marker is **never** rendered as a pass, as "no issues found", or as a clean bill —
a diff that changed nothing says the counters did not move, which is a different sentence.

**Exit codes.** §3.2's `diff` row. `--exit-code` is opt-in for a reason: without it, a CI step
that diffs for information never fails on having found information, and with it the `1` means
"these differ", carrying no claim about whether the difference is safe.

### 4.4 `gebra display`

```
gebra display [TARGET] [--ir PATH | --snapshot VERSION] [--store DIR]
              [--report PATH] [--format {mermaid,html}] [--output PATH] [--color | --no-color]
```

Emits the subject's topology as Mermaid text, directly from the IR (PD-034: no dependency on
`draw_mermaid()` or `get_graph()` anywhere in this path), optionally overlaid with a run
report's findings per DIAGRAM-STYLE-GUIDE — or, under `--format html`, as one HTML document
carrying that same text (the wrapper paragraph below; REL-05).

| Flag | Value | Default | Meaning |
|---|---|---|---|
| `--ir` / `--snapshot` | see §2.3 | — | explicit mode selectors |
| `--store` | directory | `./.gebra` | the store `--snapshot` resolves against |
| `--report` | path | — | a native-JSON run report (`--format json` output) whose findings are painted onto the diagram |
| `--format` | `mermaid`, `html` | `mermaid` | `mermaid` — the diagram as Mermaid text, Phase-0's one format; `html` — the same text in one HTML document that renders it in a browser (REL-05, below); PlantUML stays demoted out of the phase (PD-034) |
| `--output`, `-o` | path | stdout | write the artifact to a file (recommended for `html`) |
| `--color` / `--no-color` | — | auto-detected | governs the **diagnostics** on stderr only; the artifact itself is plain text on every setting |

**No live-target mode in Phase-0.** `display`'s input is a loaded `WorkflowIR` — an IR document
or a stored snapshot. That is PD-034's finding 2 and CLI-06's own prereq set (the IR loaders,
no extraction card); adding an import-reference mode would add extraction scope no card owns
(Appendix B, OI-5). An import-shaped target is therefore a usage error here, not a resolution
(§2.2), which is what makes `display`'s never-invokes claim total (§0.5). A user who wants a
diagram of a live definition writes the IR out first.

**Overlays name their own graph.** `--report` reads a run report the way REPORT-FORMAT-SPEC
§1.6 requires of any consumer — `report_format` first, refusing a MAJOR this build does not
know — and is refused (exit `2`, `stage: "input"`) when the file is unreadable, is not a valid
run report, or carries a `subject.graph_version` differing from the displayed IR's digest:
painting one workflow's findings onto another's topology would be a false statement about both,
and comparing two recorded digests is a provenance check, not a verdict. Every painted finding
carries its claim class, exactly as the terminal renderer does (PD-034, WA-06).

**Every document the loaders accept has a diagram.** An `ir_version` 1.1 document — one
carrying a `dynamic` edge (DEC-28) — draws like any other since CLI-11: the headless `dynamic`
edge — a router's or, since DEC-45, a node's — is carried on its source, as a marker on that
vertex's label and a rendered dispatch note
naming the source and stating that no arrow is drawn (DIAGRAM-STYLE-GUIDE §3.3, PD-060). No
head is invented and no target set implied, so nothing the document declares is dropped and
nothing it does not declare is drawn.

**The HTML wrapper (`--format html`, REL-05).** The artifact is one complete HTML5 document,
`gebra.display.render_html`'s, carrying the **exact** Mermaid text `render_mermaid` produces
for the same subject and overlay — header comments, drawing and style block, byte for byte —
embedded as a JSON string literal in a `<script type="application/json" id="diagram">`
element (no HTML-entity round trip touches a label; `JSON.parse`, or `json.loads`, gives the
text back) and again, HTML-escaped, in a `<noscript>` fallback. Its `<title>` is the §2.1
subject label, and its one `<script type="module">` imports mermaid.js from a CDN at an exact
pinned release (DIAGRAM-STYLE-GUIDE §9 names it) and renders the text when a browser opens
the page. The wrapper is presentation over presentation: it adds no rule, no vertex, no paint
— every drawing rule is the guide's — and the package gains no runtime dependency, because
the browser fetches the renderer, never gebra. The page is self-contained as a *document*
(one file, the text inside it), not as an offline bundle: viewing needs the CDN reachable at
view time. Nothing on the page runs when it is emitted (§0.5 is unchanged — the format
selects a wrapper, not an input mode), and the format moves no exit code: a refused overlay
or an unresolved subject is the same `2` with nothing on stdout, whichever format was asked
for. The same bytes go to stdout or to `--output`; a file is the artifact's natural home.

**Exit codes.** §3.2's `display` row.

### 4.5 `gebra history`

```
gebra history [--store DIR] [--since VERSION] [--until VERSION] [--limit N]
              [--reverse] [--format {human,json}] [--output PATH]
              [--color | --no-color]
```

Lists what the store holds. Takes no subject: the store *is* the subject.

| Flag | Value | Default | Meaning |
|---|---|---|---|
| `--store` | directory | `./.gebra` | the store listed (§2.5) |
| `--since` | version label | oldest | inclusive oldest row to show; must be a version the history holds |
| `--until` | version label | newest | inclusive newest row to show; must be a version the history holds |
| `--limit` | non-negative integer | all | at most this many rows, dropping the oldest first — so `--limit 10` is the ten most recent of the selected range; `0` is a legal empty window |
| `--reverse` | — | off | display newest first — a presentation-layer reversal of an unchanged engine order |
| `--format` | `human`, `json` | `human` | see below |
| `--output`, `-o` | path | stdout | write the listing to a file |
| `--color` / `--no-color` | — | auto-detected | as `verify` |

`--since`, `--until` and `--limit` are `gebra.lineage.lineage`'s own window arguments, passed
through unchanged; their refusals (an unknown label, a window whose ends are inverted, a
negative limit) are `LineageError` and exit `2`.

**The output shape is PD-033's ruling**: a table, **oldest first** — the order `Lineage` itself
fixes — with one row per `LineageEntry` and columns for the index, the version label, the
`graph_version` (short form is fine; a digest prefix must read as a prefix), the created-at
timestamp, a current-pointer marker, and a step summary. The step summary is sourced only from
that row's `LineageStep`: which components bumped, in V.S.F.E order, whether content changed,
and a distinct marker for a component that *decreased*. A row whose step is absent or
non-comparable (the oldest row, or a label outside the V.S.F.E grammar) renders an explicit
`n/a`, never a blank cell that could be read as "no change".

**A window states that it is one.** `Lineage` carries `total`, `omitted_before` and
`omitted_after` for the whole history however small the window is, and a paged listing shows
them, so a `--limit 5` view is never mistaken for the entire history.

**`gebra history` never renders a full structural diff inline** (PD-033). The step summary says
which counters moved; a user who wants the content answer for a step runs `gebra diff` between
the two labels. `--format json` is `gebra.lineage.dump_lineage`'s existing byte-stable
projection, stamped with `LINEAGE_DOCUMENT_VERSION` — no second schema is introduced here.
There is no `sarif` value: SARIF is a findings format and a history has no findings.

**Exit codes.** §3.2's `history` row.

---

## 5. Diagnostics conventions

The section brief D-12's OQ-12-03 asks for ("**Output:** diagnostics section of
`CLI-SPEC.md`"), settled by the CLI-D3 ruling.

### 5.1 Framework and degradation

**`rich` is the rendering library** (PD-031), added to the package's core dependencies rather
than an extra, because the default no-flag path is the human surface and cannot be
conditionally absent. gebra builds its own thin renderer on top of it (CLI-03): `rich` supplies
tables, panels, styled text and terminal-capability detection; it supplies no diagnostics
engine, and the mapping from a `PropertyReport` to renderables is gebra's own, taken off the
structured envelope rather than re-derived from prose.

| Situation | Behavior |
|---|---|
| Interactive terminal, full capability | Full styling: severity-colored labels, tables/panels, structured anchors |
| `NO_COLOR` set, `TERM=dumb`, or `--no-color` | Plain text: identical structure and content, severity words spelled out, no color codes emitted |
| Non-tty (piped, redirected, captured by a CI runner) | Auto-detected: plain by default with no flag, `$COLUMNS` or 80 columns wide. Raw ANSI escapes are never written into a log file by default |
| `--color` | Styling forced on regardless of detection |

**Degradation changes styling only** (PD-031, REPORT-FORMAT-SPEC §5.1 rule 7). No finding is
dropped, reordered, truncated or reworded going from styled to plain: the two outputs carry the
same facts, and CLI-07 goldens both.

### 5.2 Streams, and what goes where

- **stdout carries the artifact**: the run report (human, JSON or SARIF), the Mermaid text (or,
  under `display --format html`, the HTML page carrying it — §4.4), the history table, the
  diff rendering, the recorded version label. Nothing else. So
  `gebra verify --format json > report.json` writes exactly the report bytes, and
  `gebra display --ir ir.yaml | mmdc -i -` is a valid pipeline.
- **stderr carries diagnostics about the run**: extraction warnings, tool-error messages, usage
  errors, did-you-mean suggestions, progress, and the cross-check's outcome on a run that passed
  `--cross-check`. A machine-format consumer parsing stdout never has to strip them.
- `--output`/`-o` writes the artifact to a file instead of stdout. A report written to a file
  ends with a single trailing newline; one written to a stream does not add one
  (REPORT-FORMAT-SPEC §1.5). A file that cannot be written is the §3.4 exit-`2` case stated
  there: a diagnostic, no artifact anywhere, never a silent fallback to stdout.
- **Extraction notes are rendered on every surface.** On stderr, always, in emission order, as
  the structured records they are: the warnings of INTROSPECTION-SPEC §8's closed taxonomy,
  each under the `extraction warning` label, then the disclosures §8 admits beside them, each
  under its own `extraction disclosure` label and never a warning's (DEC-36 §4). They are
  never silently dropped, and they never move an exit code (§3.5). Since `report_format` 1.4
  the run report carries the same records as `extraction_notes` (REPORT-FORMAT-SPEC §1.2), so
  the human surface shows them in a block of their own, `--format json` carries them as
  serialized, and `--format sarif` carries them as tool execution notifications
  (REPORT-FORMAT-SPEC A.2). Both stderr and the artifact show a note, so a terminal shows each
  twice; §7's CLI-12 note says why. *(Open item OI-2 until CLI-12, 2026-11-13: before it the
  run report carried no such member, and the warnings had no machine-format home.)*
- **The cross-check's outcome is rendered on stderr, and only there** (DEC-47 §3.4). A run that
  passed `--cross-check` shows, for each extraction whose envelope carries a cross-check record
  — a compiled graph with a builder — one line after that extraction's notes:
  `cross-check: requested and performed — LangGraph's drawing was compared with the builder's reading`, or `cross-check: requested and declined — ` followed by the reason the record
  gives, verbatim; `gebra diff` names the side (`cross-check (BEFORE): …`). The label is the
  line's own, neither a warning's nor a disclosure's, and the line is rendered from the
  envelope's record alone, re-deriving nothing from the user's object. It is no extraction note,
  no finding and no run-report member — whether a report format carries the record is
  REPORT-FORMAT-SPEC's to rule (DEC-47 §3.4) — and it moves no exit code. A builder, an LCEL
  fragment and a compiled graph with no builder carry no record, and a run on one shows no line,
  flag or not. *(Added at EX-43, 2026-12-04.)*

### 5.3 Multi-error reporting in one run

OQ-12-03's first requirement. A run reports **everything it found, in one pass**:

- every finding of every property that produced one — the primary `Failure`, every `CoFailure`,
  every `Advisory` — never a first-error-and-stop, and never a summary that drops records
  (REPORT-FORMAT-SPEC §4.4);
- pass reports and not-implemented markers alongside the failures, so a reader sees what was
  checked and what was not (§5.1 rules 4–5 there);
- independent invocation errors together where they are independent: two mutually exclusive
  selectors and an unknown flag are one diagnostic listing both, not two runs of the tool.

Dependent errors are not invented: once subject resolution fails, no properties ran, so the
output is the tool error and nothing else (§2.6, REPORT-FORMAT-SPEC §2.4).

### 5.4 Did-you-mean suggestions

OQ-12-03's third requirement, and the one PD-031 explicitly left to this section. Suggestions
are computed with the standard library's `difflib` — no dependency — over **closed vocabularies
only**, where a nearest match is a fact rather than a guess:

| Mistyped | Suggested from |
|---|---|
| a verb | the five verbs of §1.1 |
| a `--strict=` slug | `gebra.verify.PROPERTY_SLUGS` |
| a `--format` value | that verb's own value set (§4) |
| a flag name | that verb's flags |
| a `--since`/`--until`/`--snapshot` label | the labels the store's history holds |
| a sidecar or annotation key naming no node | the IR's node ids, when an extraction warning already reports the mismatch |

Rules: at most three candidates; only candidates above a similarity threshold (the exact
threshold is CLI-03's latitude); the suggestion is **display-only** — it never changes an exit
code, never selects a candidate on the user's behalf, and never appears in a machine format.
The last row is the "misspelled node names and state keys" case OQ-12-03 names; the *finding*
there is the extractor's warning, and the suggestion is only a legibility aid attached to it.

### 5.5 Tool-error anatomy

A tool error is an invocation that became a run and then reached no verdict — every row of
§2.6. It reports, in every case: the **stage** it stopped at (§2.6's vocabulary, which is
REPORT-FORMAT-SPEC §2.4's), what was being resolved, the underlying detail as display-only
prose, and — explicitly — **that no verdict was reached**. A *usage* error is the other exit-2
case and has none of this: no stage, no run report, a stderr diagnostic only (§3.4). An exit-2
run is never
presented as a clean run, on any surface: in `--format json` it is the tool-error `RunReport`
with `properties: []`; in `--format sarif` it is either no log at all or a log carrying
`run.properties["gebra/exitCode"]: 2` (REPORT-FORMAT-SPEC Appendix A.7).

### 5.6 Copy rules

REPORT-FORMAT-SPEC §4.6 binds every string the CLI emits, including strings a renderer
assembles at run time and strings in stderr diagnostics. In one line each: the claim class is
always displayed with a finding or verdict; P-02 wording is witness-presence only; the subject
is the workflow **definition**, never the running agent; a not-implemented marker is never
rendered as a pass or counted in a "checks passed" tally; a HEURISTIC advisory never carries the
weight of a DEFENSIBLE finding, promoted or not; prose fields (`remediation`, `CoFailure.note`,
marker and tool-error details) are shown to people and parsed by nothing.

These are lint-enforced, not merely asserted: `tools/honest_claims_lint.py` (TE-15) scans
`src/**/*.py` and `docs/**/*.md`, so renderer templates are in scope, and CLI-07's acceptance
includes "no banned phrases in any captured output".

### 5.7 Source anchors: an honest absence

D-12's diagnostics ambition includes "source anchors pointing at the builder call site where
extraction captured it". **IR 1.0 carries no source spans** — no file, no line, no column, in
IR-SPEC, INTROSPECTION-SPEC or ANNOTATION-API-SPEC — and the extraction envelope records
provenance without a call site (REPORT-FORMAT-SPEC A.5). Phase-0's CLI therefore anchors every
diagnostic **structurally**, on the location the envelope carries (node, edge, cycle, SCC,
state key, path, rendered per REPORT-FORMAT-SPEC §4.5), and **fabricates no file/line anchor**
for any surface, including SARIF, where a wrong anchor would move a baseline matcher's
fingerprints in ways it would read as real churn. Closing the gap needs an extraction-side
capability; it is open item OI-1 here and in REPORT-FORMAT-SPEC, not a defect in either.

---

## 6. Configuration

### 6.1 No configuration file in Phase-0

**The CLI reads no configuration file.** Every option is a flag, and the command line is the
whole policy surface. Three reasons, in the order they bind:

1. **`gebra.toml` is already taken, and by something else.** It is ANNOTATION-API-SPEC §2's
   annotation sidecar: its contents are *inputs to the IR*, they ride inside the `graph_version`
   hash scope, and its discovery walks upward from the working directory. CLI options are
   neither inputs to the IR nor part of any digest. Putting run policy in the same file would
   put two precedence systems with different scopes in one place, and make "the digest moved"
   and "the gate moved" answerable only by reading which table an edit landed in.
2. **A config file adds a precedence ladder the report would have to record.** `gate.strict`
   records "the policy in force" so a reader knows which gate produced a code. With defaults,
   a file, environment variables and flags, honest recording means recording *where* the policy
   came from too — a schema change to a ratified format, for options that are three characters
   apart from being explicit on the command line.
3. **The options that would live in a file are CI-policy options that CI already expresses
   verbatim.** `--strict`, `--format` and `--store` sit in a workflow file, a Makefile or a
   `tox` line as readable text that reviewers see in a diff. PROPERTY-CATALOG-SPEC §0.2 spells
   strict mode as a flag; a CI line that says what it enforces is a feature.

Reopening this is an amendment to this document plus a card — never a file quietly read by an
implementation.

### 6.2 Environment

The CLI honors exactly the terminal conventions `rich` already implements, and defines no
variable of its own:

| Variable | Effect |
|---|---|
| `NO_COLOR` | plain output, as if `--no-color` (§5.1) |
| `TERM=dumb` | plain output |
| `COLUMNS` | output width; 80 columns when absent off a tty |

**There are no `GEBRA_*` environment variables in Phase-0** — same argument as §6.1 item 2: an
invisible input to a gate is an input a reviewer cannot see. `PYTHONPATH` and the working
directory matter for import targets and for sidecar discovery, but they are the interpreter's
and the annotation spec's, not options this CLI defines (§2.4).

### 6.3 Reproducing an invocation

Because the flags are the whole surface, an invocation reproduces by copying the command line —
and a run report carries what it needs to be re-read later: `tool.version` (which build),
`subject.*` (what was verified, and how it was obtained), `gate.strict` (which policy). With
`tool.version` fixed and the same IR, the run report is byte-identical across runs, processes
and platforms (REPORT-FORMAT-SPEC §1.4 rule 5), which is what makes CLI-07's goldens possible
at all.

---

## 7. Conformance obligations

**CLI-03 (rendering engine)** — the human surface for `verify` per REPORT-FORMAT-SPEC §4/§5 and
§5.1 here; degradation per §5.1; `--format json`/`sarif` per REPORT-FORMAT-SPEC §1.5 and
Appendix A; the stream discipline of §5.2; the did-you-mean machinery of §5.4. Add `rich` to
the package's core dependencies (PD-031). **Landed 2026-08-08** as `gebra.report`:
`render(report, format)` and `write(report, stream, format)` for the three surfaces,
`TerminalOptions` carrying §1.3's `--color`/`--no-color` pair, and
`gebra.report.suggestions.did_you_mean` for §5.4 over a caller-supplied closed vocabulary.
`rich>=13.8` is a declared core dependency. The verbs that will call all of this are CLI-04's
and CLI-05's; nothing here parses a flag or resolves a subject.

**CLI-04 (`gebra verify`)** — §2's resolution including the detection-rule ordering and the
per-verb mode restriction, §3.2's `verify` row including tool-error stages, §3.3's strict flag
and its alias (both spellings tested, both shown in `--help`), §4.1's flag table. Land the
never-invokes tripwire for `verify`'s live-target resolution in the same change, in the shape
§0.5 item 3 fixes — sentinel armed at four points, `BaseException`-derived, asserted on the
recorded call list rather than on the exit code. **Landed 2026-08-21** as `gebra.cli`: the
`gebra` console script and `python -m gebra.cli` both name `gebra.cli.main`, which returns
the exit code rather than exiting; the §3.3 strict grammar is read off the raw argument list
before parsing (`gebra.cli.invocation`), which is what keeps a bare `--strict` from
swallowing the target a conventional optional-value option would eat; §2's three resolutions
live in `gebra.cli.resolve` with the extractor imported only on the import-reference path,
so an ir-document or snapshot run reaches no substrate import at all (held by a guarded
interpreter in `tests/cli/test_never_invokes.py`, beside the §0.5 item 3 sentinel arms and
the strong-form socket/compile child this seam owes as the third live-object hand-off to
`extract()`). The §0.5 tripwire module is `tests/sample_workflows/sentinel_cli.py`.

**CLI-05 (`snapshot`, `diff`, `history`)** — §4.2, §4.3 and §4.5, including the §0.2 recording
refusal, single subject resolution per invocation, the S/F/E bump class in diff output, the
deferred-P-12 marker rendered as *not checked*, and PD-033's oldest-first table with per-row
step summaries and explicit `n/a`. **Two of the three live-target paths are this card's**
(`snapshot`, and `diff` on either or both sides), so it lands their tripwires too, in the same
shape (§0.5 item 3) — including the mixed case where one side is a stored label and the other
an import reference. **Landed 2026-08-22** as three verb modules beside `verify`'s
(`gebra.cli.snapshot`, `gebra.cli.diff`, `gebra.cli.history`, over shared plumbing in
`gebra.cli.common` and line rendering in `gebra.cli.render`): `snapshot` resolves once, runs
the eligibility `verify()` over that one IR, and hands the report to the SD-03 engine, which
applies `gate.snapshot_eligible` — via `gebra.snapshot.record` for an import subject (the
resolver now carries the extraction envelope for exactly this hand-off) and via
`gebra.snapshot.record_document`, added to the engine at this card, for the `--ir` mode an
extraction envelope cannot honestly describe; `diff` resolves each side by §2.2's grammar
with `gebra.lineage.compare` on the both-stored path and `gebra.diff.workflow_diff`
otherwise, a stored side handed in whole so its anchor keeps the V.S.F.E label; `history`
passes the window arguments through to `gebra.lineage.lineage` unchanged and writes
`dump_lineage` verbatim under `--format json`. The §0.5 item 3 tripwires are
`tests/cli/test_never_invokes_store.py`, over CLI-04's own sentinel module — the four arms
on the snapshot path, the mixed and two-sided diff cases, and the two call-count pins only a
ledger can state (one resolution serves the gate and the write; a dead run resolves no
further side).

**CLI-06 (`display` + DIAGRAM-STYLE-GUIDE)** — §4.4, including the IR-only input surface, the
overlay's `report_format` and digest checks, and claim classes on painted findings. `display`
reaches no live object by construction (an import-shaped target is a usage error, §2.2); a
change that ever gave it one makes it a live-target path and pulls §0.5 item 3's obligation
with it. **Landed 2026-08-23** as `gebra.cli.display` over the new `gebra.display` package
(PD-034's IR-native emitter; `docs/specs/DIAGRAM-STYLE-GUIDE.md` is the style contract):
the diagram is the sentinel-augmented, label-expanded multigraph drawn per the guide's §3,
with unresolved references carried as dashed phantom vertices; `--report` reads the
native-JSON run report with `report_format` first (an unknown MAJOR refused by that fact
alone — §1.6's MUST — and any other `report_format` this build's strict models were not
built against refused naming the one they read: for a higher MINOR that is the refusal
§1.6's MAY grants a strict consumer, and for `1.0` it is the models' own pinned literal,
a format nothing ever emitted per §1.6's amendment log), then refuses a subject-less report (a tool
error that preceded IR identity records no `graph_version` for the provenance check and
holds no findings to paint — the "overlays name their own graph" rule applied to the one
report shape that names none) and a digest mismatch; a `dynamic`-bearing ir 1.1 document
was declined as the `ir-validation` §2.6 row, as `verify()` declined it at the time (that
decline is lifted at CLI-11 — the note below; `display` draws such a document, and with it the
last of the five declines is gone). The
diagram is plain Mermaid text on stdout on every color setting; conformance is
parse-checked by `tools/mermaid_check.py` (the guide's §9 checker) across the corpus in
`tests/display/` and `tests/cli/test_display_verb.py`.

**CLI-07 (integration suite)** — the exit codes of §3.2 on constructed cases for all five
verbs (including at least one `2` per stage the verb can reach), the format flags of §4, the
`--strict` forms of §3.3, and both styled and plain renderings of one subject (§5.1). Goldens
normalize `tool.version` and nothing else.

**TE-07 (pytest plugin)** — keeps its own `--gebra-` prefixed flags; §3.3's alias exists so the
strict spelling is shared. Plugin and CLI output must tell the same story in the same
vocabulary (brief D-12), which means the same claim classes, the same severity words and the
same witness-presence wording — not the same layout.

**DOC-15 (CLI reference)** — documents the verbs that have merged, and only those, with
examples executed in CI (WA-12). This document is a contract for implementers; it is not that
reference and must not be published as one. **Landed 2026-09-01** as `docs/reference/cli.md`,
which is the published page and excluded from nothing; this file stays out of the site by name
(`mkdocs.yml`'s `exclude_docs`). The reference is held to the application rather than to this
document: `tests/docs/test_cli_reference.py` compares each verb's flag table with that
command's own declared options in both directions, re-executes the page's exit-code transcript,
and reconciles the §3.1 three-code table cell for cell — so a change here that the
implementation does not follow fails the reference's build, not only this file's own suite.

**CLI-08 (D-12 promotion)** — stamps this document final alongside REPORT-FORMAT-SPEC, and
closes or re-routes every open item below. **Landed 2026-08-31.** Both obligations are
discharged in [docs/governance/D-12-PROMOTION.md](../governance/D-12-PROMOTION.md): the
status block above carries the stamp and says what final means, and every Appendix B item
now records its disposition in its own row — OI-8 and OI-10 closed by the promotion (the
second weighed and declined: a route that called a zero-argument attribute *because it looks
like a factory* would make executing user code implicit, which is what §0.5's opt-in exists
to prevent), OI-4 and OI-5 closed as Phase-0 decisions with the capability re-routed, OI-1,
OI-2, OI-3 and OI-6 re-routed to Phase-1 cards, and OI-7 and OI-9 reaffirmed as already
closed. No `src/` change rides this card: promotion is a documentation and governance event,
and the surface it stamps is exactly what CLI-04…CLI-07 merged.

**VAL-14 (the `dynamic` edge's validator semantics) — landed 2026-09-04**, a post-final landing
note under §6 item 3 of the promotion record (a card plus a note here; no contract of this
document moves). `verify()` reads an `ir_version` 1.1 document — one carrying a `dynamic` edge
(DEC-28) — under PROPERTY-CATALOG-SPEC §0.3's ruled convention and reaches a verdict, so
`gebra verify` exits `0` or `1` on such a document where it exited `2` before, and its run report
is `report_format` `1.2` (REPORT-FORMAT-SPEC §1.6). The §2.6 `ir-validation` row above reads
accordingly. What still declined at that landing, and why, was unchanged in kind: `snapshot` and
`diff` refused a `dynamic`-bearing document because the topology diff had no ruled
representation for a headless edge (§3.2's `snapshot` row: "the store refused the write" — the
eligibility run now *does* reach a verdict, so the refusal was the recorder's own, reported as
`nothing was recorded`), and `display` refused it on DIAGRAM-STYLE-GUIDE §3.4. *(The first two
of those declines are lifted at SD-13 and `display`'s at CLI-11 — the notes below.)* One
consumer-side consequence of the `1.2`
bump lands on `display --report`: a `1.1` report file written by the previous release is refused
naming the version this build reads (§4.4; REPORT-FORMAT-SPEC §1.6's MAY), and re-running
`verify` produces a `1.2` one.

**VAL-15 (P-01's containment convention and witness partition) — landed 2026-09-07**, the second
post-final landing note under §6 item 3 of the promotion record (a card plus a note here; no
contract of this document moves). P-01's node-quantified conditions now quantify over the
top-level nodes (PROPERTY-CATALOG-SPEC §0.3's containment convention, DEC-33), so `gebra verify`
exits `0` on an extracted LCEL fragment with a nested frame where it exited `1` with a FATAL
`orphan-node` cascade before; the run report is `report_format` `1.3` (REPORT-FORMAT-SPEC §1.6),
carrying the optional `contained_nodes` and `contained_readers` members when they are non-empty,
and its `reachable_from_start` lists the static `START`-closure of the top-level nodes. No verb,
flag or exit-code rule of this document changes. The same consumer-side consequence as at `1.2`
lands on `display --report`, one version on: a `1.2` report file is refused naming `1.3`, and
re-running `verify` produces a `1.3` one.

**VAL-17 (P-04 over `Send` payloads) — landed 2026-11-13**, a post-final landing note under §6
item 3 of the promotion record (a card plus a note here; no contract of this document moves).
P-04 reads a node entered through a `send` edge as a payload reader (PROPERTY-CATALOG-SPEC §4,
DEC-37): its reads along that edge raise no obligation and are named on the optional
`payload_readers` member, so `gebra verify` exits `0` on a document whose only P-04 finding was
a payload read through a `send` edge, where it exited `1` with a FATAL
`read-key-never-written-on-path` before; the run report is `report_format` `1.4`
(REPORT-FORMAT-SPEC §1.6, the `0.2.0` release's row). No verb, flag or exit-code rule of this
document changes. The same consumer-side consequence lands on `display --report`, one version
on: a `1.3` report file is refused naming `1.4`, and re-running `verify` produces a `1.4` one.

**VAL-18 (the wedge five over `ir_version` 1.2 levels) — landed 2026-12-12**, a post-final
landing note under §6 item 3 of the promotion record (a card plus a note here; no contract of
this document moves). The five validators evaluate every `subgraph` level of an `ir_version` 1.2
document as a document of its own, and P-04 reads a `managed` state key as written at `START`
(PROPERTY-CATALOG-SPEC §0.3; DEC-39, DEC-40), so `gebra verify` exits `1` on a document that
mounts a graph whose loop declares no bound at any level, or one holding a node no edge reaches,
where it exited `0` before with the mounted graph unread; a finding inside a mounted graph names
the node by its full path. The run report stays `report_format` `1.4` — no member moves; the
row for a report carrying `ir_version` 1.2 is another card's. No verb, flag or exit-code rule of
this document changes. *(That row is opened at CLI-25 — the note below.)*

**SD-13 (the `dynamic` edge in the topology diff) — landed 2026-09-07**, the third post-final
landing note under §6 item 3 of the promotion record (a card plus a note here; no contract of
this document moves). PD-059 rules the headless edge's representation — carried on its source
vertex in the diff's graph, reported as a descriptor with no target — so `gebra snapshot`
records a `dynamic`-bearing document (exit `0`, a label derived by the diff on every later
change) and `gebra diff` compares one (exit `0`; the rendering §4.3 names), where both exited
`2` before; a store whose current snapshot is an ir 1.1 document extends and compares, and the
`gebra_freshness` gate reports such a store as fresh or stale rather than as a check that could
not be made. No verb, flag or exit-code rule of this document changes: the §3.2 `snapshot` and
`diff` rows' exit `2` still covers the store's and the engine's refusals, which no longer include
this document class — the engine's remaining document refusals are a repeated node id (DEC-22)
and an `ir_version` stamped below the floor its edges require (DEC-34), both reachable only for
a model built past validation. `display` still declines the document on DIAGRAM-STYLE-GUIDE
§3.4; PD-059 D8 keeps the drawing question apart from the diff's, and names the CLI-track card
(CLI-11) that owns it. *(That last decline is lifted at CLI-11 — the note below.)*

**CLI-11 (the `dynamic` edge in `gebra display`) — landed 2026-09-14**, the fourth post-final
landing note under §6 item 3 of the promotion record (a card plus a note here; no contract of
this document moves). PD-060 rules the headless `dynamic` edge's drawn form — carried on its
source as a `[Dn]` marker and a rendered dispatch note, so no vertex is invented (DEC-26 §3)
and no target set implied (DEC-28) — and amends DIAGRAM-STYLE-GUIDE §3 accordingly, §3.4 now
declining nothing. So `gebra display` emits a diagram for a `dynamic`-bearing ir 1.1 document,
plain and with a `--report` overlay, at exit `0` where it exited `2` before; it was the last
consumer that declined such a document, and `gebra.ir.refuse_dynamic_edges` now has no caller
in the library (it stays exported for consumers outside it — an export removal on the frozen
IR surface is IR-MODELS-FREEZE §4's matter, not a card's). No verb, flag or exit-code rule of
this document changes: §3.2's `display` row still reads exit `2` for a subject that fails to
resolve (§2.6) or an overlay report refused (§4.4), a set that no longer includes this document
class. `display` remains the verb with no live-target mode (§4.4, Appendix B OI-5): the change
removes a refusal inside the emitter and adds no input mode, so §0.5's tripwire table gains no
row.

**REL-05 (`--format html`) — landed 2026-09-15**, the fifth post-final landing note under §6
item 3 of the promotion record (a card plus a note here; no contract of this document moves).
`gebra display` gains a second `--format` value, `html`: one HTML5 document on stdout (or at
`--output`) carrying the exact Mermaid text `render_mermaid` produces for the same subject
and overlay — embedded as a JSON string literal and as a `<noscript>` fallback — with one
module script that imports mermaid.js `11.17.2` from
`https://cdn.jsdelivr.net/npm/mermaid@11.17.2/dist/mermaid.esm.min.mjs` and renders the text
in the browser (`gebra.display.render_html`, the new module `gebra.display.html`;
DIAGRAM-STYLE-GUIDE §9 carries the matching note). §4.4's usage line and flag row and
Appendix A's `--format` cell now read `mermaid`, `html`; `mermaid` stays the default and the
Phase-0 artifact, byte-unchanged (the five display goldens and the corpus sweep are identical;
the two new goldens are new files, not moved ones). The wrapper is presentation over
presentation — it adds no drawing rule, no vertex, no paint, and the package gains no runtime
dependency; no SRI `integrity` attribute is emitted, because an ES-module `import` statement
carries none and the ESM entry loads chunk files an entry-point hash would not cover (the
guide's note records both). No verb, exit-code rule or input mode changes: §3.2's `display`
row still reads `0` emitted, `1` never, `2` for a subject that fails to resolve (§2.6) or an
overlay report refused (§4.4), whichever format was asked for, and an import-shaped target is
still a usage error refused by grammar before any import — the format selects a wrapper, not
an input mode, so §0.5's tripwire table gains no row. The substrate-blocked guarded child in
`tests/cli/test_never_invokes.py` gained two `html` legs, plain and overlaid, so the wrapper
is observed to emit with the substrate unimportable rather than inferred to.

**CLI-12 (extraction notes in the run report) — landed 2026-11-13**, a post-final landing note under
§6 item 3 of the promotion record (a card plus a note here). **What moved.** The run report carries
what extraction said as `extraction_notes` (REPORT-FORMAT-SPEC §1.2; PROPERTY-CATALOG-SPEC §0.6 item
8, DEC-35 §3.8), appended to the `report_format` 1.4 row VAL-17 opened, so the warnings §5.2 renders
— and the disclosures INTROSPECTION-SPEC §8 admits beside them (DEC-36), which no surface printed
before — have a machine-format home: the human surface shows them in a block of their own under the
subject line, `--format json` as serialized, `--format sarif` as tool execution notifications at
`level: "note"` (REPORT-FORMAT-SPEC A.2). `gebra verify` attaches them, and so does `gebra
snapshot`'s eligibility run, whose report the refusal renders; `gebra diff` writes no run report,
and its stderr carries every note of an import-reference side. §3.5 gains the row that notes never
move an exit code, which `tests/cli/test_extraction_notes.py` tests directly: the same IR verified
live, with its notes, and as an IR document, without them, returns one exit code on every surface
and under `--strict`. **What stayed.** The stderr rendering of §5.2: every warning still arrives on
stderr under `extraction warning`, in emission order, and the disclosures follow under their own
`extraction disclosure` label, never a warning's prefix, so a CI log grepped for warnings counts
none of them. **Both stderr and the artifact show a note**, which is the question DEC-35 §3.8 left
to this note: stderr stays the diagnostic channel a log reader has whatever surface stdout carries,
and the human artifact is the run report rendered, which now carries the notes, so a report written
with `--output`, piped or captured is whole on its own; the price is that a terminal shows each note
twice. No verb, flag or exit-code rule changes. **Why.** EX-20's disclosure is the consumer OI-2
waited for: without a member, a CI consumer reading JSON or SARIF never learned that a mounted
subgraph was read as one node or that a slot was inferred. The same card carried the catalog
charter's copy into this document — §3.5's marker bullet and §4.3's P-12 sentence now say *has no
validator in this release* (DEC-42 §3.1, the token read as DEC-42 §3.3 states) where they named
Phase 0 as the present — and rewrote the rule help of P-01's `dead-end-node-not-wired-to-end` to
name the explicit edge to END, `builder.add_edge(<node>, END)`, the fix adopters needed when a
builder ends its chain at a node with no outgoing edge. OI-2 is closed below.

**EX-43 (the cross-check flag) — landed 2026-12-04**, a post-final landing note under §6 item 3 of
the promotion record (a card plus a note here). **What moved.** DEC-47 (ratified 2026-12-01) has
the builder-primary path take LangGraph's drawing only when the caller asks for the cross-check,
and gives the CLI one flag that asks (its §3.2): `--cross-check`, off by default, on the three
verbs that hand a live object to `extract()` — `verify`, `snapshot` and `diff` (§4.1–§4.3,
Appendix A). It reaches an import-reference subject only — on `diff`, every import-reference side
— and is a usage error where nothing is extracted, as `--call` is. A run that passes it hands
`extract()` `cross_check=True` and nothing more (§0.5 item 2), and shows each extraction's
cross-check outcome on stderr (§5.2's new bullet; DEC-47 §3.4). §0.5 item 2's sentence that the
CLI hands `extract()` no such request, which EX-41 wrote while the CLI had no flag, now reads
what holds with it. Why the flag rather than the drawing by default, in DEC-47's terms (§2,
§3.7): the drawing can run an author's code at positions `tests/never_invokes_audit.md` lists, so
a default extraction of a compiled graph with a builder takes no drawing, and a caller who wants
the comparison asks for it. **What stayed.** Without the flag every verb takes the library's
default, as since EX-41: on a compiled graph with a builder, no drawing. No exit code moves: the outcome line
is no note and no finding, and a `builder-compiled-divergence` warning an asked-for comparison
raises is an extraction note like any other (§3.5), carried in `extraction_notes` as before; the
run report gains no member; `display` and `history`, which reach no live object, take no flag;
and the snapshot `snapshot` records carries no cross-check record, flag or not. The surfaces'
default stays the library's: option (c), the drawing by default from the CLI and the plugin, was
declined at ratification (DEC-47 §2). The pytest plugin's own flag, `--gebra-cross-check`, is
brief D-10's (§0.4) and lands in the same change. The tripwires are
`tests/extraction/test_cross_check_flag_surfaces.py` — the three verbs without and with the flag,
`verify` and `snapshot` also by `--import`, in the compiled path's guarded child, the gate counted
there — and `tests/cli/test_cross_check_flag.py`, through `gebra.cli.main` in this process. **For this document's owner.** §3.5's first bullet says
a warning-free extraction is a strict-mode bar for the extractor's conformance suite (EX-14);
that suite compares canonical bytes and `graph_version` and asserts nothing of warnings, so the
sentence names a bar the suite does not hold. It is left as it is — the distance was routed to
this card from PD-091 §10 item 5, not ruled — and is named here for whoever owns this document's
next amendment.

**CLI-25 (`report_format` 1.5: the run report admits `ir_version` 1.2) — landed 2026-12-15**, a
post-final landing note under §6 item 3 of the promotion record (a card plus a note here; no
contract of this document moves). **What moved.** One verb's output: `gebra verify --format json`
writes `report_format` `1.5`, the `0.3.0` release's row of REPORT-FORMAT-SPEC §1.6, where it
wrote `1.4`. The member that moved is `subject.ir_version`, which admits `"1.2"` — the code has
admitted it since IR-09, and `gebra verify` over a workflow that mounts a compiled graph it
expands has written it since EX-21, under `1.4` — and the §2.6 `ir-validation` row above now
names `1.2` beside the two older stamps. `display --report` follows (§4.4): a `1.4` report file
is refused naming `1.5`, and re-running `verify` produces a `1.5` one. **What stayed.** Every
verb, flag, stream and exit-code rule: no member joins the report, and the human and SARIF
renderings, which carry no `report_format`, are byte for byte what they were. **Why.** DEC-35
§3.3 has the release bump the format only if a member moves, and names this one; it moved at
IR-09, which opened no row, so the bump is taken late, on a card of its own.

**SD-15 (re-extraction under `ir_version` 1.2 is a format migration) — landed 2026-12-15**, a
post-final landing note under §6 item 3 of the promotion record (a card plus a note here). **What
moved.** One contract and three verbs' output. *The contract:* §2.2 rule 1 reads a V.S.F.E label
optionally followed by a format-migration suffix, `+ir<major>.<minor>` (`1.2.3.3+ir1.2`) — the
label the store gives a snapshot that records a pure format migration under the stored counters
(IR-SPEC §8: "the V.S.F.E label does not bump"; PD-012: a label is a file name, so the migrated
document needs one of its own). No IR suffix and no import reference matches the suffixed form,
so the three grammars stay disjoint, and every verb that resolves a stored version resolves it.
*The output:* `gebra diff` renders a format-migration pair — the after side needing a later
`ir_version` than the before side — with one line in the phrase every surface uses,
`format migration: ir_version 1.1 -> 1.2`, and exits `0` with or without `--exit-code` when
nothing else differs once the after side is read at the before side's version; with a residual it
renders the residual's sections below that line and `--exit-code` exits `1`. It renders a moved
`barriers` group in the topology section and a `child level of node <id>` section per mounted
graph whose level differs (§4.3). `gebra snapshot` records such a pair rather than refusing it
(exit `0`, `recorded 1.2.3.3+ir1.2`, a `moved` line naming the migration), and `gebra history`'s
step cell names it. The stamp-only line's parenthesis now reads "a stamp change at equal
floors, neither a format migration nor a workflow migration" (§4.3), since IR-SPEC §8 as
amended has that pair "not a migration". **What stayed.** Every verb, flag and stream; §3.2's
exit codes — a pure
format migration joins the stamp-only pair as a `diff` exit `0`, and the coverage-defect residue
§3.4 names is still exit `2`, now with "nor a format migration" in its definition; every CLI
golden's bytes. **Why.** IR-SPEC §8 (ratified DEC-39 §3.7, DEC-40 §3.7): "the store, the diff,
lineage and the freshness audit record it as a format migration"; DEC-39 §4 has the S/F/E slices
descend into each mounted graph's level, so two 1.2 documents that differ only inside one are
classified, never refused as a coverage defect (PD-104 §3.2 measured that refusal).

**CLI-26 (an exception the workflow's own code raises during extraction) — landed 2026-12-24**, a
post-final landing note under §6 item 3 of the promotion record (a card plus a note here; no
contract of this document moves — at the two calls below, an exception that is neither an interrupt
nor a typed refusal is now handed to the shell's crash report, §3.4's exit `2`). **What moved.**
typer's own `main`, as the shell runs it, returns the code of any `typer.Exit` it meets, so a
`typer.Exit` raised inside a read extraction makes of the workflow's own object — a chain step's
tool `func`, a `__subclasshook__` asked about the root's type during the dispatch's check — made
`gebra verify` (with `--strict` and `--format json` too), `gebra snapshot` and
`gebra diff --exit-code` on either side exit with that exit's own code: `0` with nothing on either
stream and nothing stored for `Exit(0)`, against §3.4's "must never be reported as a clean run"
(DEC-51 §3.10 measured it for `verify`, `--strict` and `gebra snapshot`, and this card's census
probe of the tree as found for every verb named here; DEC-51 §4 left it to a CLI card, this one).
`gebra.cli.resolve` now re-raises every exception out of its two calls that hand the object to
extraction — the dispatch's `classify` (made without `--call`) and `extract()` — that is neither an
`ExtractionError` nor one of the classes below, as an `ExtractionCrash` raised `from` it, which no
typer, click or verb handler takes: it reaches the shell's crash branch — exit `2`, the traceback
(naming the exception's class) and the invitation, nothing on stdout, nothing stored. An ordinary
exception there was that crash before and still is, but for the shapes named below whose own code
makes the report fail, one of which this card moved; its report now also carries the resolver's line
naming the class. **What stayed.** The shell's `main`, so typer's own `Exit(0)` for `--help` keeps
its meaning; a usage error; a typed refusal; an interrupt (`130`, a `KeyboardInterrupt` raised
inside either call included); the import, the attribute read and `--call`, which refused
`typer.Exit` typed as an `Exception` already ("no verdict was reached", stage `input`); and
`gebra.extract()` itself, which gives what it gave (DEC-51 §3.1). **For this document's owner** —
what this document does not say, measured and left as found (`tests/cli/test_author_exit.py`): a
`KeyboardInterrupt` raised by the workflow's own code is exit `130`, as a SIGINT is; an exception of
typer's usage-error family raised by it is reported as a usage error, and the CLI's own `Refusal`,
`UsageFailure` and `OutputError` as each is, exit `2`; an `ExtractionError` raised by it is
extraction's typed refusal — at the CLI's own `classify`, with the `unsupported-object` reason, the
input stage's "not a workflow object", naming the stock object handed in. The crash report renders
the exception as it rendered every exception it reported, an author's `typer.Exit` now among them,
and the rendering runs any code of the exception's own (DEC-51 §3.12). The shell calls
`traceback.print_exc()`; which package renders behind that call, and with which reads, is the
environment's, not gebra's. Measured with a `typer.Exit` that records what is read of it, on CPython
3.10.20, 3.11.15, 3.12.13, 3.13.3 and 3.13.18: on the four later ones the standard library's
`traceback` renders it; on 3.10.20 the `exceptiongroup` backport (1.3.1) does, which puts its own
functions in the place of `traceback.TracebackException`'s when it is imported there over the
interpreter's own `sys.excepthook` — `gebra.extraction` imports langgraph, and through it anyio,
which imports the backport — and replaces none on the other four (measured with a copy of it
imported). Under a workflow module that sets a hook of its own before that import, the standard
library's `traceback` renders on 3.10.20 too (measured). On all five the rendering runs the
exception's own `__str__` once and no `__repr__`, reads its `__traceback__`, `__notes__` (through
its `__getattr__` where it carries none), `__suppress_context__`, `__cause__`, `__context__` and
`__class__` through its own attribute access, and its class's `__qualname__` and `__module__`
through the class's metaclass; on all but 3.13.18 it also runs the exception's `__bool__`, three
times. On the tree as found typer's `main` read its `exit_code` alone. §0.5 item 1 has the CLI call
nothing on its own initiative beyond the import — "The one case where the CLI calls a user object at
all is the explicit `--call` opt-in of §2.4" — and these are calls of the author's exception's own
methods that the crash branch makes without `--call`, as it made them for every exception it
rendered before this card. For some classes the rendering also runs code of another object, before
this card as after it (measured on both trees, each as the cause of an exception that reached the
crash branch): for an `AttributeError` carrying a `name`, a `dir()` of the object it carries as
`obj`, on all five but 3.11.15; and, on 3.12.13, 3.13.3 and 3.13.18, for a `NameError` carrying a
`name`, a read of that name on the failing frame's `self`, and for an `ImportError` carrying
`name_from`, an import of the module it names and a `dir()` of it, which runs that module's own
`__dir__`. Where code of the exception's own raises under the rendering and the renderer does not
absorb it, the crash report fails with it: measured on all five with an exception whose own
`__getattribute__` raises a `RuntimeError` when its `__cause__` is read, `traceback.print_exc()`
raises inside the shell's crash branch and the process ends on the interpreter's uncaught-exception
status `1` — the code §3.1 gives a failing gate — with no invitation; so for an ordinary exception
before this card and after it, and now for an author's `typer.Exit(0)`, which exited `0` before. A
`SystemExit` raised in that read ends the process on its own code instead, `0` included, with
nothing printed — measured on all five for `SystemExit(0)`: an ordinary exception's on both trees,
and an author's `typer.Exit`'s after this card, where before it typer returned that `Exit`'s own
code and no such read was made — so an author's `Exit(3)` of that shape, exit `3` before this card,
ends on `0` after it. What breaks the report differs by renderer (each measured): a `__bool__` that
raises gives the same `1`, or `0` for `SystemExit(0)`, on all but 3.13.18, which does not run it and
prints the report; a `RuntimeError` out of a read of `__notes__` breaks it on 3.10.20 alone, and a
`SystemExit(0)` out of it on all five; out of `__str__`, neither breaks it, on any; and a
`SystemExit(0)` out of a read of the class's `__qualname__` or `__module__` ends the process on `0`
on all five, but with other lines already on stderr on 3.10.20, 3.11.15 and 3.12.13, whose renderers
make that read in `format_exception_only`. A failure that is no `SystemExit` is left uncaught, with
the author's exception in its chain, and the interpreter's report of it — through `sys.excepthook`,
on 3.10.20 the backport's, which fails on it as well ("Error in sys.excepthook") — runs code of the
exception's own again: measured for a `RuntimeError` out of that `__cause__` read, the rendering's
reads and calls over again up to the raising one on 3.10.20, 3.13.3 and 3.13.18, and a read of
`__notes__` on 3.11.15 and 3.12.13; then, on all five, a read of its `print_file_and_line`, one of
its class's `__module__` and a call of its own `__str__` as the exception's line is written. Where
the workflow's module has put a `sys.excepthook` of its own in place at its import, the interpreter
runs that hook instead, the workflow's own code: measured on all five with a hook that records
itself, under which none of the exception's code ran. Of the ordinary exceptions measured, one
changed its exit with this card: where its own `__getattribute__` raises when its `__traceback__` is
read, the run gave the crash report, exit `2`, on 3.10.20 and 3.11.15, whose `print_exc()` makes no
such read of the exception it prints, and failed so on the other three; it now fails so on all five
— `1`, or `0` for `SystemExit(0)` — since the report prints that exception as the
`ExtractionCrash`'s cause, and each renderer reads a cause's `__traceback__`. Two more for the
owner: the report's invitation to file the crash is printed for an exception the workflow's own code
raised as for any other; and §3.4 has an unhandled exception "reported as a tool error", while the
shell's crash branch, which these cases now reach, writes no stage and no report on any format
(§5.5) — as it did for every crash before. The pytest plugin, whose flags §0.4 leaves to TE-07 and
whose outcomes this document does not state, is unchanged; its outcomes under pytest's own outcome
exceptions raised inside a read are measured and pinned as found by
`tests/plugin/test_outcome_exceptions.py`.

---

## Appendix A — the consolidated flag table

Every flag, every verb. `•` = accepted; blank = not accepted (giving it is a usage error, exit
`2`, §3.4).

| Flag | `verify` | `snapshot` | `diff` | `display` | `history` |
|---|---|---|---|---|---|
| `TARGET` (positional) | • | • | two, required | • | |
| `--ir PATH` | • | • | | • | |
| `--import REF` | • | • | | | |
| `--snapshot VERSION` | • | | | • | |
| `--store DIR` | • | • | • | • | • |
| `--sidecar PATH` | • | • | • | | |
| `--call` | • | • | • | | |
| `--cross-check` | • | • | • | | |
| `--strict[=SLUG,…]` (alias `--gebra-strict`) | • | | | | |
| `--format` | `human`, `json`, `sarif` | | | `mermaid`, `html` | `human`, `json` |
| `--report PATH` | | | | • | |
| `--exit-code` | | | • | | |
| `--quiet` | | • | | | |
| `--since` / `--until` / `--limit` | | | | | • |
| `--reverse` | | | | | • |
| `--output`, `-o` | • | | • | • | • |
| `--color` / `--no-color` | • | • | • | • | • |
| `--help`, `-h` | • | • | • | • | • |

Application-level: `gebra --version`, `gebra --help`.

Two absences are deliberate and stated so an implementer does not read them as oversights:
`snapshot` and `diff` have no `--format` (Appendix B, OI-3), and no verb has `--select`,
`--skip` or a config-file flag (§1.4, §6.1).

---

## Appendix B — open items

| Id | Item | Owner / route |
|---|---|---|
| OI-1 | No source anchors exist in IR 1.0, so diagnostics anchor structurally and SARIF results carry no `physicalLocation` (§5.7). Pairs with REPORT-FORMAT-SPEC OI-1. | **Re-routed to Phase-1 at the D-12 promotion (CLI-08, 2026-08-31): IR/EX tracks.** Not closable by a presentation decision — IR 1.0 carries no source spans, IR-SPEC is frozen, and adding them is an `ir_version` question. §5.7 declares the absence rather than fabricating an anchor, and that stays the Phase-0 answer. Not a Phase-0 blocker. |
| OI-2 | ~~Extraction warnings have no machine-format home: they render to stderr, and the run report defines no warning field (§5.2).~~ **Closed at CLI-12, 2026-11-13: the run report carries them.** `extraction_notes`, a new optional member at `report_format` 1.4 (REPORT-FORMAT-SPEC §1.2, §1.6), carries the warnings and the disclosures INTROSPECTION-SPEC §8 admits beside them, and every surface shows them (§5.2, §7's CLI-12 note). | Closed. Routed as an amendment to REPORT-FORMAT-SPEC (a new optional member, MINOR per its §1.6) on evidence of a consumer that needs them structured, and **re-routed unchanged at CLI-08 (2026-08-31)** under the post-final route. The consumer was EX-20's subgraph disclosure, and the member was ruled by DEC-35 §3.8 (PROPERTY-CATALOG-SPEC §0.6 item 8). |
| OI-3 | `snapshot` and `diff` have no `--format json`: neither engine ships a stable JSON projection, and inventing one here would be a new schema no card owns. `--quiet` covers the scripting case for `snapshot`. | A future card owning the projection, plus an amendment here. **Re-routed to Phase-1 at CLI-08 (2026-08-31)**, unchanged in substance; §0.1 rule 3 is why the projection cannot be invented at this layer. |
| OI-4 | SD-07's audit export (`.gebra/reports/<version>.report.json`, REPORT-FORMAT-SPEC §6) is exposed by no verb: no Phase-0 card wires it to the CLI. | **Closed as a decision at CLI-08 (2026-08-31).** SD-07 landed (`gebra.audit`, 2026-08-12) and writes the export through the store; **no verb produces, discovers or is wired to it**, and none is added. Not "no verb touches it", which would be false: the file is native JSON at `report_format` `1.1` — the same document `gebra verify --format json` emits — so `display --report` (§4.4) already reads it like any other run report, digest check and all, and that is the disposition's own point. A consumer needs no gebra-specific tooling and the export needs no verb, while a sixth verb would widen the five-verb §1.1 surface brief D-12 fixes. Exposing it later is a Phase-1 card plus an amendment here. |
| OI-5 | `display` has no live-target (import-reference) input mode (§4.4), per PD-034 finding 2 and CLI-06's prereq set. | **Closed as a Phase-0 decision at CLI-08 (2026-08-31); the capability is re-routed to Phase-1.** Not added, for a structural reason rather than a budgetary one: an import reference makes `display` a live-target path and pulls §0.5 item 3's tripwire obligation with it (§7's `display` paragraph says exactly this). A Phase-1 card that wants it owns the added extraction scope *and* the tripwire; the specified refusal is stable meanwhile. |
| OI-6 | No configuration file and no `GEBRA_*` environment variables (§6). | An amendment here plus a card, on evidence of a need the command line cannot meet. **Re-routed unchanged at CLI-08 (2026-08-31)**: §6.1's argument — a file that could set `gate.strict` moves a gate outcome out of the invocation and into something a reviewer may not read — is the reason it is not reopened at the promotion. |
| OI-7 | ~~`typer` ships `--install-completion`/`--show-completion` by default. Shell completion is not part of this contract; CLI-04 either disables the pair or documents it as outside the specified surface.~~ **Closed at CLI-04, 2026-08-21: disabled.** The application is built with the pair off (`add_completion=False`), so the options do not exist on any verb; `tests/cli/test_app.py::test_the_completion_pair_is_not_part_of_the_surface` holds it there. Re-adding completion is a CLI-08 (or later-card) amendment to this contract, not a default drifting back in. | Closed. |
| OI-8 | ~~This document is ratified as CLI-02's artifact and stamped final at the D-12 promotion.~~ **Closed at CLI-08, 2026-08-31: stamped.** The status block at the top of this document carries the stamp and states what final means; [docs/governance/D-12-PROMOTION.md](../governance/D-12-PROMOTION.md) is the record. | Closed. |
| OI-9 | ~~PROPERTY-CATALOG-SPEC §0.3 defines P-02/P-04/P-06 results **only over P-01-clean topology** ("best-effort diagnostics, not contract-bearing verdicts" otherwise), but no rendering obligation says so.~~ **Closed at CLI-03, 2026-08-08.** The amendment this item asked for landed at VAL-11 as `report_format` `1.1`: `RunReport.best_effort` carries the qualification into the artifact (REPORT-FORMAT-SPEC §1.3), §4.2 gives it two rendering rows, §4.6 rule 9 forbids showing a best-effort report as a plain verdict, and §5.1 rule 7 requires the human surface to state it *where those reports are*, not only in the summary. | Closed. CLI-03's `gebra.report.human` implements §5.1 rule 7 and `tests/report/test_human.py::test_best_effort_is_stated_where_its_reports_are` holds it there; a SARIF log carries no such qualification by design (§4.2: "SARIF has no place to qualify a result's weight"). |
| OI-10 | `--call` (§2.4) is the CLI's only path that executes user code, and it is opt-in. Whether the common `build_graph()` layout deserves a smoother route than "write `graph = build_graph()` in your module, or pass `--call`" is a UX question Phase-0 answers conservatively. *CLI-04 implementation note (2026-08-21): the conservative shape cost nothing to build and reads well in the refusal message — the refusal names the found type and both remedies in one sentence, and the tripwire suite pins that no probe softens it. No smoother route was added; whether one is wanted is evidence for CLI-08 to weigh, not a gap this card found.* **Closed at CLI-08, 2026-08-31: weighed and declined.** Three cards of evidence later — the refusal's wording, the tripwire suites that pin no probe softens it, and CLI-07's process-level matrix — no smoother route survives the boundary that decides it: any route that calls a zero-argument attribute *because it looks like a factory* makes executing user code implicit, which is precisely what `--call`'s opt-in exists to prevent (§0.5). Phase-1 inherits the argument, not an open question. | Closed. |
