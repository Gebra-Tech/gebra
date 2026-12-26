# Extractor + annotation API freeze (EX-15)

> **What this is.** The freeze record for card EX-15 (tracked in the maintainers' development-process repository).
> Brief D-08 names this event in terms at its API-freeze milestone (freeze,
> documentation pass, handoff to the serialization and CLI tracks). The delivery
> plan lists EX-15 among
> **G5**'s exit cards ("Integrated substrate + API freezes"); it is not one of the three
> named freeze events F1–F3 (master plan §3) — G5 exits it on its own, alongside TE-11.
> This document is the extractor half of that documentation pass: the freeze of
> `gebra.extract()`, the `gebra.extraction` package, and the `@gebra.contract`
> annotation surface (`gebra.annotations`), together with the design-tracked 1.x backlog
> the specs already name but ir 1.0 has no slot for.

**Status: FROZEN**, recorded 2026-08-13.

## 1. What is frozen

The public surface of `gebra.extract()`/`@gebra.contract` and their two subpackages, as
landed by EX-01 through EX-14, EX-16, and EX-17 (all `status: done` on
`boards/extractor.md`):

### 1.1 Top-level `gebra` entry points (INTROSPECTION-SPEC §2; ANNOTATION-API-SPEC §1, §1a)

Eleven names, resolved lazily out of the two subpackages below (`gebra/__init__.py`'s
`__getattr__`, PEP 562) so that neither the substrate nor the extractor is in the closure
of a bare `import gebra`: `extract`, `ExtractionError`, `contract`, `GebraContractError`,
`pure`, `effect`, `idempotent`, `deterministic`, `variant`, `compensation`, and
`recursion_limit` — the graph-level declaration of `runtime.recursion_limit`, the eleventh
name DEC-36 adds (ANNOTATION-API-SPEC §1a; the additive member landed by EX-19, 2026-11-12),
resolved out of `gebra.annotations` like the decorators.

### 1.2 `gebra.extraction` (79 exports)

- **Entry points & dispatch registry** — `extract`, `extract_builder`, `extract_compiled`,
  `extract_lcel_fragment`, `extractor_for`, `register_extractor`, `unregister_extractor`,
  `Extractor`, `Dispatch`, `ObjectFamily`.
- **Provenance envelope & compiled/LCEL facts** (IR-SPEC §4; INTROSPECTION-SPEC §4.1/§5) —
  `ExtractionEnvelope`, `ExtractedFrom`, `CompiledSurfaces`, `CrossCheck`, `FoldedDefault`,
  `Declarations`, `NodeContracts`, `NodeDigests`, `StateReading`, `PromptGap`,
  `FragmentKind`, `FragmentReading`, `stitch_fragment`.
- **Errors & the §8 warnings taxonomy** — `ExtractionError`, `ExtractionErrorReason`
  (+`LABEL_COLLISION`, the DEC-32-sanctioned additive member, 2026-08-22),
  `ExtractionModel`, `ExtractionWarning`, `ExtractionWarningCode`, `WarningRule`,
  `WARNING_RULES`, `warning_rule`, `contract_warnings`, `sidecar_warnings`,
  `unknown_node_warnings`, `out_of_range_warning`, `FINDING_CODES`,
  `HEURISTIC_GRADE_CODES`.
- **Extraction disclosures** (INTROSPECTION-SPEC §8; DEC-36, the additive members landed by
  EX-20, 2026-11-12) — `ExtractionDisclosure`, `ExtractionDisclosureCode`, `DisclosureRule`,
  `DISCLOSURE_RULES`, `disclosure_rule`: the closed vocabulary beside the warnings taxonomy,
  never a member of it, carried on the envelope's `disclosures` member outside hash scope.
  EX-19 (2026-11-12) appended DEC-36's second code,
  `recursion-limit-bound-without-justification`, with its rule row; EX-23 (2026-12-15) appended
  DEC-40's third, `barrier-read-per-edge`, with its rule row.
- **The derived `ir_version` 1.2 slots** (INTROSPECTION-SPEC §3, §6; DEC-40 §3.1, §3.3, §3.4,
  landed by EX-23, 2026-12-15) — nothing was retired and no export was added:
  `ExtractedFrom.managed_state_keys` stays the top level's provenance list of managed keys;
  `ExtractedFrom.router_codomains` and its record model `RouterCodomain` stay, though no
  extraction of this build writes a record — a router's distinct `Literal` codomain is now its
  edge's `codomain`, and none is written for a hint that declares no codomain (DEC-50 §3.11);
  and `ExtractionWarningCode.BARRIER_FLATTENED` stays in the ten-code vocabulary, which no
  extraction of this build emits, whatever its stamp — an envelope an earlier release wrote,
  carrying it, still loads (DEC-40 §3.3, §4: no envelope member retired).
- **The `ir_version` 1.2 synthetic kinds** (IR-SPEC §5.2; INTROSPECTION-SPEC §2 row 3, §5 rule 3;
  DEC-40 §3.5; card EX-25) — no export was added or retired: `FragmentKind` gains
  three members, `assign`, `each` and `leaf` (ten, the whole §5.2 vocabulary), `FRAGMENT_CLASSES`
  a row for `RunnableAssign`, one for `RunnableEach` and one for each of the three exact-type leaf
  classes, and `kind_of` answers the three; the four leaf base families and the two admissions are
  names of `gebra.extraction.stock`, which `gebra.extraction` does not re-export (§2 row 16); and
  the exported `FragmentReading` gains the member `mounts`, the method `disclosures()` and the
  keyword-only `opaque_body` on `add`, a fragment's envelope carrying `subgraph-read-as-one-node`
  where a frame holds a compiled graph.
- **The `runtime.recursion_limit` binding** (INTROSPECTION-SPEC §4.1; ANNOTATION-API-SPEC §3;
  DEC-36, the additive members landed by EX-19, 2026-11-12) — `RecursionLimitBinding`,
  `BindingOutcome`: the compiled object's `with_config(recursion_limit=…)` binding and what it
  did beside the declarations (corroborates, conflicts, disclosed), carried on the additive
  `CompiledSurfaces.recursion_limit_binding` member, provenance outside hash scope — a binding
  never fills the slot. Also additive under DEC-36: `WarningRule.graph_scopes`, under which
  the two annotation rows admit a graph-level record with no node and no slots —
  `annotation-conflict` at `detail.scope` `graph`, naming `runtime.recursion_limit` in
  `detail.slot`, and `annotation-invalid` at `detail.scope` `graph` or `runtime`; the ten-code
  warning vocabulary and the `AnnotationSlot` set — nine slots then, eleven since EX-24 (§1.3) —
  are unchanged by them.
- **The cross-check on request** (INTROSPECTION-SPEC §4.3 rule 2; DEC-47, the additive members
  landed by EX-41, 2026-12-03) — `extract()`'s keyword-only `cross_check` (default `False`),
  `Dispatch.cross_check` (default `False`), the member that carries the request to the compiled
  path, and `CrossCheck.requested` (default `True`, written on every cross-check record): on a
  compiled graph with a builder, LangGraph's drawing is taken only when the caller asks, and a
  default extraction records the cross-check as not requested — `requested` false, `performed`
  false, no `declined`. Unlike DEC-32's and DEC-36's additive members, the defaults of the
  keyword and of `Dispatch.cross_check` change what an unchanged call of `extract()` or of
  `extract_compiled` returns outside hash scope — its cross-check record and its
  `builder-compiled-divergence` warnings — and move no byte of any document (DEC-47 §3.6); the
  CHANGELOG names the change. `gebra` 0.2.0 and the releases before it refuse to load an
  envelope whose cross-check record carries `requested`.
- **Annotation-resolution bridge** (§7.4 digests; ANNOTATION-API-SPEC §5 slot grades) —
  `ANNOTATION_SLOTS`, `AnnotationSlot`, `SlotGrade`, `slot_grade`, `CarrierRule`,
  `config_form`, `prompt_form`, `digests_for`, `coerce`, `type_identity`, `to_data`,
  `to_json`.
- **LCEL fragment kind & stock-binding admission** (§5; §7.4 (c)/(d)) — `kind_of`,
  `is_binding`, `ADMITTED_BINDING_CLASSES`, `STOCK_BINDING_NAMES`,
  `STOCK_BINDING_SUBCLASSES`, `FRAGMENT_CLASSES`, `WRAPPER_MEMBERS`.
- **Σ / state reading & node resolution** (§3 `.channels` row) — `read_state`,
  `state_schema_of`, `resolve_node`, `walk`, `UNREPRESENTABLE`,
  `UNREPRESENTABLE_REDUCER`, `UNREPRESENTABLE_TYPE`.
- **Version-compat first-extract check** (VERSION-COMPAT §4; EX-12) —
  `check_version_once`, `classify`, `classify_substrate`, `read_installed_versions`,
  `SubstrateVersions`, `VersionCheck`, `CompatClass`, `GebraVersionWarning`.
- **Sidecar loading** — `load_sidecar` (the annotation-precedence read of the resolved
  `gebra.toml` path; the sidecar model itself is §1.3's).

### 1.3 `gebra.annotations` (58 exports)

- **Decorators & the shorthand family** (ANNOTATION-API-SPEC §1) — `contract`, `pure`,
  `effect`, `idempotent`, `deterministic`, `variant`, `compensation`,
  `CONTRACT_ATTRIBUTE`, `NodeContract`, `NodeSource`, `carriable`, `GebraContractError`,
  `ContractErrorReason`, `Blocker`, `SLOT_KEYWORDS`.
- **The graph-level declaration** (ANNOTATION-API-SPEC §1a; DEC-36, the additive members
  landed by EX-19, 2026-11-12) — `recursion_limit`, `RUNTIME_ATTRIBUTE`,
  `RecursionLimitViolation`: the call that declares `runtime.recursion_limit` on a graph's
  builder, the attribute it attaches, and the closed vocabulary of what a declaration can get
  wrong, shared by the call (an error), the sidecar's `[runtime]` table and the
  extraction-time read (warnings).
- **`gebra.toml` sidecar** (§2) — `discover_sidecar`, `read_sidecar`,
  `SIDECAR_FILENAME`, `SIDECAR_SCHEMA`, `SidecarReading`, `SidecarSource`, `SidecarRule`,
  `SidecarIssue`, `repository_root`. Additive under DEC-36 (EX-19, 2026-11-12): the
  `[runtime]` table under the unchanged `gebra-sidecar-v1` tag — `SidecarReading.recursion_limit`
  and three `SidecarRule` members, `runtime-table-invalid`, `runtime-key-unknown` and
  `recursion-limit-invalid`.
- **Shallow inference** (§4; DEC-08 pattern table) — `infer`, `infer_node`, `Inference`,
  `InferenceFinding`, `InferredKey`, `Pattern`, `DEFAULT_EFFECT`, `EFFECT_TAGS`,
  `NEVER_INFERRED`, `INFERENCE_SLOTS`, `read_node_source`, `SourceCache`, `SourceRule`,
  `StateSchema`. Additive (card EX-33, 2026-12-23): `Blocker` gains `deferred-annotation`, a
  reason reported only where the interpreter defers annotations (CPython 3.14, PEP 649/749) — an
  annotation the inference read leaves unread: an expression only evaluation turns into an
  object, a name whose binding the read does not take (no scope of the annotate function holds
  it, or the namespace that would is no exact `dict`), or a function that holds an
  `__annotate__` that is not its own definition's; and there
  `NodeSource.annotations` holds only the state parameter's and the return's annotations, an
  unread one as a private marker object where 3.10–3.13 hold the interpreter's value.
- **Per-slot precedence & the resolved contract** (§3) — `resolve`, `Resolution`,
  `ResolutionIssue`, `ResolutionRule`, `PRECEDENCE`, `IssueKind`, `Contribution`,
  `DefaultRule`, `ANNOTATION_SLOTS`, `AnnotationSlot`, `IDENTIFIER_SLOTS`, `TIER_SLOTS`,
  `SlotGrade`, `slot_bytes`, `slot_data`, `read_contract`, `Surface`.
- **The two declared `ir_version` 1.2 slots** (ANNOTATION-API-SPEC §1–§5; DEC-39 §3.5, DEC-40
  §3.2; the additive members landed by EX-24, 2026-12-16) — no export was added or retired:
  `AnnotationSlot` and `ANNOTATION_SLOTS` grow from nine members to eleven (`projection`,
  `join_key`), and with them `SLOT_KEYWORDS`, `NodeContract`'s fields, `IDENTIFIER_SLOTS` and
  `NEVER_INFERRED`; `contract()` gains the keywords `projection` and `join_key`;
  `GebraContractError` gains a keyword-only `detail` (default empty), the broken shape rule and
  where it was found; `ResolutionRule` gains `projection-without-subgraph`, §3's carrier
  condition. Module-level and outside the package's exports: `SlotShapeRule` in
  `gebra.annotations.contract`, the closed vocabulary of `detail["violation"]`;
  `without_projection` in `gebra.annotations.resolve`; and `settle_projection` in
  `gebra.extraction.contracts`. A `tuple` is refused as `join_key` on the decorator surface
  (§1 types the keyword `str | list[str]`); the carrier's own composite-key form is a tuple.

This is the **Python callable/model surface** — entry-point signatures, dispatch
registration, the envelope/warning shapes, and the decorator/sidecar/inference/precedence
API — not the IR document `ir_version` itself, which is IR-06's own freeze
(`IR-MODELS-FREEZE.md`). Nothing here changes what ir 1.0/1.1 can carry; §2 below is the
list of what it still cannot.

## 2. The 1.x backlog — deferred slots, each needing a future DEC

Every row below is a shape the extractor already reads, classifies, or declines today,
but for which ir 1.0/1.1 carries no ledger slot. Each is anchored to the spec section
that names the gap, and none of them may be emitted, coerced, or improvised into an
existing slot without the decision record named — that is the WA-03 discipline this
freeze exists to keep explicit rather than let drift into a quiet local call.

| # | Item | What it would carry | Spec anchor | Status |
|---|---|---|---|---|
| 1 | `projection` | Declared parent↔child state projection for a subgraph (P-10) | INTROSPECTION-SPEC §7.3 item 2; IR-SPEC §8 "Named deferred 1.x candidates: P-10 / P-11 slots" | Deferred to 1.x by walkthrough #1 (DEC-09, 2026-07-18) — filed as **needs future DEC**; the record is DEC-39 (2026-11-03), at `ir_version` 1.2, as `annotations.projection`, declared-only. Landed by EX-24 on both declaration surfaces — `contract(projection=…)` applied as a call to the mounted compiled graph, and the sidecar — and kept only on a node whose IR entry carries a `subgraph`; on any other node it is rejected with `annotation-invalid` (`projection-without-subgraph`) |
| 2 | Subgraph child-topology expansion | Child nodes, child edges, and the child's own `entry`/`finish`/Σ for a discovered subgraph (ir 1.0/1.1 carries the parent node only) | INTROSPECTION-SPEC §4.1 (Subgraph discovery); DEC-19 (2026-08-03) | Named "the first 1.x feature"; its own design register (boundary-edge encoding, child `entry`/`finish`/Σ carriage, per-level sentinel ban, `ir_version` bump, H3 activation, P-10 consumption) is ratified as **not to be improvised in 1.0** — filed as **needs future DEC**; the record is DEC-39 (2026-11-03), at `ir_version` 1.2 and with no boundary edge. Landed by EX-21 for a compiled `StateGraph` mounted directly as a node; a mount extraction leaves unexpanded (INTROSPECTION-SPEC §4.1's reasons), and a subgraph reached any other way, is still its parent node only |
| 3 | `join_key` | Declared branch join keys for a merge node (P-11) | INTROSPECTION-SPEC §7.3 item 2; IR-SPEC §8 | Deferred to 1.x by walkthrough #1 (DEC-09, 2026-07-18) — filed as **needs future DEC**; the record is DEC-40 (2026-11-10), at `ir_version` 1.2, as `annotations.join_key` — a string, or a set of strings — declared-only, any node may carry it. Landed by EX-24 on both declaration surfaces, `contract(join_key=…)` and the sidecar |
| 4 | `codomain` | A router codomain declared independently of `path_map` (P-05(i) coverage) | INTROSPECTION-SPEC §7.3 item 5; §6 codomain-capture rule (DEC-29, 2026-08-10) | Disposition awaited walkthrough #2 (not ratified by walkthrough #1), and the hint landed in provenance only, warning-free — filed as **needs future DEC**; the record is DEC-40 (2026-11-10), at `ir_version` 1.2. Landed by EX-23: the hint's distinct label set is a `.branches` router's `conditional` edge's `codomain`, and no provenance record is written (DEC-50 §3.11) |
| 5 | `kind: join` | The all-of barrier semantics of `waiting_edges` (flattened in 1.0/1.1 output to one `normal` edge per source, with a `barrier-flattened` warning) | INTROSPECTION-SPEC §7.3 item 3 | Candidate name recorded; flattening was the accepted 1.0 posture — filed as **needs future DEC**; the record is DEC-40 (2026-11-10), at `ir_version` 1.2, as `nodes[].barriers`, never an edge kind. Landed by EX-23: a group of two or more distinct members rides its target node, disclosed `barrier-read-per-edge`, and `barrier-flattened` is never emitted |
| 6 | Managed-value marker slot | A `RemainingSteps`-style managed-value declaration (P-02 corroborating provenance only in 1.0/1.1 output, never a core-IR field there) | INTROSPECTION-SPEC §3 (`.channels` row); §7.3 item 4 | No candidate slot name was recorded — filed as **needs future DEC**; the record is DEC-40 (2026-11-10), at `ir_version` 1.2, as the Σ entry's `managed` flag. Landed by EX-23 for a managed key the builder holds as no channel; `managed_state_keys` stays the top level's provenance list |
| 7 | Checkpointer *type* | Which checkpointer class/backend is configured (ir 1.0/1.1 carries only `runtime.checkpointer.present: bool`) | IR-SPEC §3.7 evolution note | "If ever wanted, lands as an additive-optional 1.x extension — never a change to `present`" — **needs future DEC** |
| 8 | Tool projection for `BaseTool`-object bindings | A bound `BaseTool` object's own surface (name/description/schema), so an edit to it moves `config_digest` the way a JSON-schema-dict tool already does | INTROSPECTION-SPEC §7.4 (c)/(d) | Recorded by EX-16 (PD-043 D4): a `BaseTool` object digests by class identity under rule 12 today; widening it is a §7.4 (b)-shaped closed-vocabulary extension — **needs future DEC** |
| 9 | Non-mirrored `StateNodeSpec` builder fields | `metadata`, `cache_policy`, `defer`, `timeout`, the error-handler pair (`is_error_handler`/`error_handler_node`) | INTROSPECTION-SPEC §3 (node-spec table row: "Read but not mirrored in ir 1.0") | Recorded by EX-05 (PD-023 D6, verbatim): dropped, not read at all — **needs future DEC** |
| 10 | Non-mirrored compiled-level provenance facts | `node_error_handler_map`; the folded-`set_node_defaults` resolution (which node declared it) | INTROSPECTION-SPEC §4.1 ("still land in provenance only — no ir 1.0 slot; candidate 1.x extensions") | Recorded by EX-05 (PD-023 D6, verbatim): carried in `CompiledSurfaces.error_handlers` / `CompiledSurfaces.folded_defaults` provenance today, not the core IR — **needs future DEC** |
| 11 | PD-028 D1 fact-pin correction | The ratified correction PD-028's consequences route to this backlog | PD-028 consequences | *(row added at the 2026-08-13 post-landing review — routed here by its PD but missing from the table as landed)* — **needs future DEC** |
| 12 | `_ChatModelBinding` exact-type posture at 1.x | Whether the stock-binding admission stays exact-type or admits subclasses | PD-028 D5 | *(added 2026-08-13, same review)* — **needs future DEC** |
| 13 | Builder-level bound-tool digest coverage | PD-028 D10's coverage gap | PD-028 D10 | *(added 2026-08-13)* — **needs future DEC** |
| 14 | Recognized-template / configurable-fields / `lc_secrets` extension points | PD-014's named extension points | PD-014 via PD-028 | *(added 2026-08-13)* — **needs future DEC** |
| 15 | `RunnableRetry` → `retry_policy` carrier | LCEL retry wrapper mapped to the declared retry slot | PD-025 | *(added 2026-08-13)* — **needs future DEC** |
| 16 | Synthetic composition kinds beyond §5.2 | New segment-kind tokens for compositions 1.0 refuses | PD-025 | *(added 2026-08-13)* — filed as **needs future DEC**; the record is DEC-40 (2026-11-10), at `ir_version` 1.2, as the tokens `assign`, `each` and `leaf`. Landed by EX-25: a bare runnable of the classes that record admits is extracted, and every other one stays refused; a `RunnableBindingBase` subclass keeps `%bind[0]` |
| 17 | Router-contract surface | `@gebra.contract` on a router is silently inert in 1.0/1.1 (PD-044 D13) | PD-044 D13 | *(added 2026-08-13)* — **needs future DEC** |
| 18 | Send-classified codomain recording | No codomain is recorded or carried for a `send`-classified router: 1.0/1.1 output recorded one for a conditional branch only (PD-044 D14), and since EX-23 a `send` edge carries none and no `router_codomains` record is written for any router (DEC-50 §3.11) | PD-044 D14 | *(added 2026-08-13)* — **needs future DEC** |
| 19 | Non-string `path_map` label projection | One form admitted by DEC-38 (2026-11-03, amending DEC-32 ruling 1; landed by EX-27 with no `ir_version` bump, §3): a plain `Enum` member whose stored value is an exact `str` is spelled as that value, read from the member's own instance dictionary through unbound accessors. Every other non-string label is still declined — DEC-32 rules refusal; a wider closed projection table (exact-type `bool` first: `"true"`/`"false"`, matching §7.4(d) Coercion K's JCS rendering) is the candidate for those residual forms. Design constraints from the 2026-08-20 probes, as corrected by DEC-38, bind any further row: explicit dispatch order (a `str` instance, then the admitted `Enum` form, then refusal; enum-int hybrids would match two rows of a wider table); no instance dunder reads and no attribute read of a member (`int.__str__` resolves through `object.__str__` to a subclass `__repr__`; `int.__repr__(x)` is a safe spelling, but the enum machinery's own `name` getter is not — it reads `_name_` through the member's attribute access, and a class-body `name` property overrides it — so the one read of a member that reaches no user code is its own instance dictionary through unbound accessors, DEC-38 §3.11); composite `Flag` `.name` is `None` on py3.10 vs `"A|B"` on 3.13 (interpreter-varying — cannot enter hash scope); source-dict equal-hash merges (`{True: 'a', 1: 'b'}`) happen before extraction can see them, so collision-is-error is enforceable only post-projection; str-subclass labels never reach the table (verbatim-value, DEC-32). Trigger for every residual form: a genuine production refusal report (waived for the admitted form alone, DEC-38 §3.9). | DEC-32; DEC-38 | *(added 2026-08-22; the admitted form and the `name`-getter correction recorded 2026-11-11, EX-27)* — each residual form **needs future DEC** |

Items 9 and 10 are EX-05's non-mirrored-fields disposition (PD-023 D6), taken here
verbatim per that decision's own "Consequences" clause ("EX-15 takes D6 verbatim as the
non-mirrored-fields disposition its objective names"). One further D6 item — the subgraph
boundary-wiring encoding — is **not** listed as an open backlog row: PD-023 flagged it "a
defect rather than a backlog row until it is ruled," and DEC-19 (2026-08-03) has since
ruled it (ir 1.0 carries the parent node only; child expansion is 1.x). It appears above
as backlog item 2 instead, on its ratified DEC-19 terms.

## 3. Post-freeze change policy

An ordinary change to `gebra.extraction` or `gebra.annotations` that does not move the
surface in §1 or emit one of the §2 rows — a refactor, a new test, a bug fix to a
declined/refused shape — is unaffected by this freeze and follows the usual WA-08 review
(IR-spec and never-invokes pre-review, then human merge).

A change that would emit a §2 item as a new slot or a new token — landing `projection`,
`join_key`, `codomain`, `kind: join`, a managed-value marker, checkpointer type, tool
projection, or a new ledger slot for any §3/§4.1 non-mirrored field — is a **minor
`ir_version` bump** under IR-SPEC §8's additive-optional rule, and per WA-03/WA-04 that
requires a vault decision record *first*: a proposal, R-06 vault sign-off, a re-vendored
commit citing the new vault hash, and the `ir_version` bump landed alongside the code change
in one PR. A §2 item whose landing adds no slot and no token — an extractor-admission rule
that begins populating an existing, ratified slot from a newly admitted source, with no slot
shape, hash-scope or canonicalization rule change (DEC-15's class) — still needs its vault
decision record first, and is **not** an `ir_version` event: IR-SPEC §8 names a new optional
slot or a new closed-vocabulary token as the minor and a change to the canonical bytes or
digests of existing valid documents as the major, and such a landing is neither. Row 19's
admitted form is that case, ruled so by DEC-38 §3.8 (2026-11-03): its label is spelled into
the existing `path_map: dict[str, str]`, every document it produces is one the format
already admits, and no refused object ever produced IR, so no existing digest moves. None of
the backlog rows may be improvised into an existing slot, coerced into provenance-as-data, or
inferred from a heuristic in the meantime — the extractor's present posture (decline, or
provenance-only, per §2's "Status" column) is the conforming one until its DEC lands.

A correction to how the extractor reads a construct the format already carries — at the same
`ir_version` floor, moving the bytes of the documents that construct produces — is a
changelog-named change to extraction output, never an `ir_version` event (ruled 2026-11-03
with DEC-38's ratification, PD-067): it reaches an adopter as an edit — the next snapshot of an
affected workflow differs from the last in the moved bytes, which `gebra diff` reports like any
other change — and the CHANGELOG entry names the correction and the documents it moves.
EX-27's reading of a dict-valued `destinations=` in the orientation the substrate documents
(keys are targets, values are labels) is such a correction: it moves `graph_version` for a
graph whose `destinations=` dict carries labels that are not its own targets — the diff shows
the misread conditional edge removed and its corrected twin added, or, on a node hinted to
return `Send`, the `send` edges whose `to` changes. EX-27's correction also refuses one shape
the misreading extracted: two targets declared under one label now refuse at the boundary with
`LABEL_COLLISION`, as INTROSPECTION-SPEC §6's collision rule requires of any `path_map`. That
is no edit an adopter's diff can show, so the CHANGELOG entry names it beside the bytes the
correction moves.

DEC-45's change to routing declarations that are empty or unreadable (ratified 2026-11-28;
landed by EX-37) is classed apart from the correction paragraph above, as DEC-45 §3.7 rules it:
a **disclosed workflow change** on re-extraction, and a **refusal of graphs earlier releases
extracted**. An empty `path_map` is read as no `path_map` (the router's `dynamic` edge; the
conditional entry's warning); a node's dict keys view and `deque` are read as a tuple is; a
node's `destinations=` of any other type is a `dynamic` edge with no `condition` and
`routing-declaration-unreadable`; and a router's or the conditional entry's declaration of a
type extraction does not read is refused at the boundary with `construct-not-carried`, the
remedy a `dict` `path_map`. Re-extracting an unchanged source that holds an empty router, a
node's keys view or `deque`, or a node's `destinations=` of another type shows a workflow
change — an S move, and a format migration as well where the added edge raises the floor (an
empty conditional entry moves no byte, and a refused graph leaves no document) —
which is the outcome IR-SPEC §8 and DEC-40 give as the reason to hold a carrier out of a format
event; DEC-45 takes that outcome knowingly, as one exception for these shapes and no other, and
requires it disclosed by name in the CHANGELOG and in the upgrade note of the release that
carries it. It does not meet the correction paragraph's words "at the same `ir_version` floor" where
the floor moves, nor "it reaches an adopter as an edit" where a graph is refused, and it is not
classed under that paragraph. No `ir_version` event: no field, token or canonicalization rule
changed.

## 4. What this freeze does not claim

This record states extractor/annotation API surface stability and the 1.x backlog's spec
anchors only. It does not claim: that gate **G5** is signed (G5's exit-card list, master
plan §4, is larger than this one card — TE-11 is also still open as of this writing); that
any §2 backlog item is ratified beyond what its row's Status column records (row 19 records
DEC-38's one admitted form; a row the record has not yet brought up to date with a later DEC
is amended by the card that lands that DEC — "candidate" and "needs future DEC" throughout,
never "planned" or "coming"); that the IR-models freeze (IR-06) or
the validator-result freeze (VAL-12) are this document's to record — each is its own
card's; or that the rows in §2 are the *complete* set of everything ir 1.x might ever
need — they are the deferred items the specs and the EX-05/EX-16 cards name today, and a
future review may add rows the same way EX-16 added row 8.
