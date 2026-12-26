# Never-invokes tripwire audit (WA-07 · SOW §2 criterion 5 · INTROSPECTION-SPEC §1)

This is the path-to-tripwire audit for the never-invokes invariant: `gebra.extract()` **imports
and inspects — it never invokes** (INTROSPECTION-SPEC §1; decisions D-018/D-023). No extraction
path calls a node function, router, or tool; contacts an LLM; or opens a network connection. The
invariant is a tested one, not a convention (SOW §2 criterion 5).

It is the index a reviewer reads to answer *"does every landed extraction path carry a
tripwire?"*. It is **machine-checked**: `tests/test_never_invokes.py::test_the_audit_table_lists_every_extraction_path`
reconciles this table against `src/gebra/extraction/` on every run, so a new path that lands
without a row here — or a row naming a tripwire file that does not exist — fails the suite.
A path that lands adds its row here in the same commit (WA-02).

The claim each tripwire makes is bounded, never blanket: several paths perform *reads*
INTROSPECTION §1 rule 3 licenses (`typing.get_type_hints()` evaluates annotation expressions,
`get_graph()` runs a bounded symbolic drawing over stock objects). What must never run is a node
or router **body**, a user channel/checkpointer/mapper method, a pydantic validator, or a
`ValueType()` constructor — and that is what each tripwire arms.

## 1. Extraction paths — `src/gebra/extraction/`

Each guarded path arms a fresh interpreter (sockets, name resolution, `StateGraph.compile`, and
more) and extracts every shape under the guard, so the never-invokes claim covers the whole path
rather than the one line a test happened to touch. Each carries an **armed control** — a probe
that proves the tripwire trips when something *does* run, so a tripwire nobody trips proves
nothing.

| Path (module) | INTROSPECTION § | Tripwire test | Armed control |
|---|---|---|---|
| `dispatch.py` — object-family dispatch + boundary errors | §2 | `tests/extraction/test_dispatch.py` | socket/name-resolution/`compile` raisers |
| `builder.py` — `StateGraph` (§3) extraction | §3 | `tests/extraction/test_builder.py`; the direct-mount read behind the child expansion and the subgraph disclosure also `tests/extraction/test_disclosures.py`; the barrier read, the branch name and the labels (EX-23) also `tests/extraction/test_derived_slots_tripwires.py` | `compile` replaced by a raiser before first extract; the disclosure child also arms `Pregel.invoke`/`stream` |
| `children.py` — a mounted compiled graph, expanded (§3 row (iv)), its level's binding and provenance record (DEC-48 §3.2), and its level's own subgraph discovery (DEC-48 §3.6) | §3/§4.1 | `tests/extraction/test_child_tripwires.py`; what the binding and provenance reads reach, `tests/extraction/test_child_provenance_tripwires.py`; the discovery, a protocol mount and the routes one and two levels down, `tests/extraction/test_child_discovery.py` | each recorder fired by the barred read, made by the test; a guarded child arms sockets, `compile`, `Pregel.invoke`/`stream`/`get_graph`/`with_config` and `Runnable.invoke`, nothing allow-listed (§4's EX-21 and EX-45 entries; EX-22's vectors run in process, §4's EX-22 entry) |
| `routing.py` — §6 edge classification (reads return hints) and, from 1.2, the codomain walk | §6 | `tests/extraction/test_routing.py`; the codomain walk also `tests/extraction/test_derived_slots_tripwires.py` | router/node bodies record before they raise (`TRIPPED`) |
| `state.py` — Σ (state-schema) projection, and from 1.2 the managed values | §3 | `tests/extraction/test_state.py`; the managed values' reads also `tests/extraction/test_derived_slots_tripwires.py` | pydantic validators, `__init_subclass__`, `ValueType`, reducers armed |
| `contracts.py` — §3/§6 precedence + §6 wrapper walk | §3/§6 | `tests/extraction/test_contracts.py` | `StateNodeSpec.runnable` wrapper-chain reads armed (`TRIPPED`/`PROBED`) |
| `inference.py` — §4 engine-side warning records | §4 | `tests/extraction/test_contracts.py` (shares) | reaches no substrate of its own; shares the contract path's guard |
| `compiled.py` — `CompiledStateGraph`/`Pregel` (§4) + `get_graph()` gate | §4 | `tests/extraction/test_compiled.py`; the subgraph disclosure's union and getter also `tests/extraction/test_disclosures.py` | six drawing routes armed (table 2), and the routing labels a drawing would hash recorded with the module that read them (§4's EX-28 entry); `Runnable.invoke` armed with a counted `ChannelWrite` allow-list |
| `lcel.py` — LCEL fragment (§5) stitching; from 1.2 the `assign` and `each` frames, the `leaf` root and a compiled graph met as a fragment child (EX-25) | §5 | `tests/extraction/test_lcel.py`; the 1.2 tokens' admissions, the declined mapper, the liars and the fragment child also `tests/extraction/test_lcel_tokens.py`; what is newly read beneath them, and what a read that raises gives, `tests/extraction/test_lcel_reads.py` and `tests/extraction/test_class_hooks.py` | `invoke`/`ainvoke`/`stream`/`astream`/`batch`/`abatch` + `get_graph` + `uuid4` armed, the fragment child's `Pregel` among them; recording reads armed after construction, and class hooks in an interpreter of their own, each with its control (§4's EX-25 entry) |
| `digests.py` — §7.4 prompt/config digests | §7.4 | `tests/extraction/test_digests.py`; Coercion K's dispatch, its member test and its `Enum` read (EX-29) also `tests/extraction/test_coercion_dispatch.py` and `tests/extraction/test_enum_member_values.py` | `repr`/`__str__`/config-source reads armed (`TRIPPED`); from EX-29 the values K reads log every read of theirs once the child's fixtures are built, each hook with its control (§4's EX-29 entry) |
| `stock.py` — §7.4(a) stock binding-wrapper enumeration; from 1.2 the `leaf` and `assign`-mapper admissions (EX-25) | §7.4(a), §2 row 3, §5 rule 3 | `tests/extraction/test_digests.py` (`NonStockBinding`); the two admissions `tests/extraction/test_lcel_tokens.py` | non-stock `kwargs` records and raises; `tests/extraction/test_stock.py` re-derives the enumeration from the installed substrate; the admissions read a recording object's type only, the control its `isinstance` miss |
| `compat.py` — first-extract version check (VERSION-COMPAT §4) | §1 | `tests/extraction/test_compat.py` | every network primitive armed; reads `importlib.metadata`, never the packages |
| `runtime.py` — `runtime.recursion_limit`: the declaration tiers and the `with_config` binding (DEC-36) | §3/§4.1 | `tests/extraction/test_runtime.py` | `compile`, `Pregel.invoke`/`stream`/`with_config` raisers; `Runnable.invoke` armed with the counted `ChannelWrite` allow-list; an armed `__gebra_runtime__` property and a `config` property that refuses gebra's own frames, each with its control |

**Data-only modules (read no live workflow object; nothing to invoke).** `base.py` (object-family
enum + `type_identity`), `envelope.py` (envelope models), `errors.py` (`ExtractionError` types),
`warnings.py` (the §8 warning taxonomy), `disclosures.py` (the §8 disclosure vocabulary — it builds
records from node ids the builder, compiled and fragment paths hand it; see §4's EX-20 and EX-25
entries), and `sidecar.py`
(the loader→extraction seam — it builds records from a parsed reading; the `gebra.toml` loader
itself is `tests/annotations/test_sidecar.py`).
These hold and serialize IR/envelope/warning data; they read no channel, node, router, model, or
drawing, so there is no body for them to run. `type_identity` reads the type of the value it
names, never the value. Four routes through that type's name reached the author's code until
EX-30 — a hashing lookup of `__module__` in the type's own namespace compared a planted key, a
`str`-subclass `__module__` had its `partition` and `__format__` run, a non-string `__module__`
its `__class__` read by `isinstance`, and a `str`-subclass `__qualname__` its `__format__` — and
EX-30 closed all four (§4's EX-27 entry, residue 3, and the EX-30 entry). The helper names the
source of every extraction and the type in every boundary refusal; EX-19's
`annotations/runtime.type_label`, which read the same way, is retired into it, and digest input
reads the class identity through `naming.digest_type_identity`, the same readers without the
substitution of a name UTF-8 cannot encode.

## 2. The six `get_graph()` drawing routes (DEC-19 · INTROSPECTION §1 rule 3/4)

DEC-19 (2026-08-03) replaced §1 rule 3's "no user code runs" parenthetical: at langgraph 1.2.x a
`get_graph()` drawing can reach user code by six pinned routes — five that run a user *body*
(routes 1–5) and one that is a network call (route 6). `compiled.py`'s
`_drawing_hazard` is the required provenance-verified gate in front of every drawing call; it
declines the SHOULD-grade cross-check, or refuses at the object boundary where the drawing is the
only surface. Each route has an armed fixture in `tests/sample_workflows/sentinel_compiled.py`,
asserted in `tests/extraction/test_compiled.py`.

| Route | Reaches | Armed fixture |
|---|---|---|
| 1 | a user `BaseChannel` method (earliest `from_checkpoint`) | `ArmedChannel` |
| 2 | a checkpointer's `get_next_version()` | `ArmedSaver` |
| 3 | a node `cache_policy.key_func` — since EX-35 the policy is admitted only as LangGraph's `CachePolicy` itself and its key function only as `default_cache_key` itself (DEC-44 §3.2) | `armed_cache_key` |
| 4 | a `ChannelWrite` entry `mapper` (a literal `Runnable.invoke`), and the entry of a static write a writer registers for the drawing, assembled through its `mapper` (EX-28) | `armed_mapper`, invoked (`build_armed_mapper_pregel`) and registered (`build_registered_mapper_pregel`) |
| 5 | a `__root__` channel's `ValueType()`, **called as a constructor** | `ArmedRootValueType` |
| 6 | a builderless `PregelProtocol` object's network call (`RemoteGraph`) | `SocketOpeningPregel`; the child also asserts `langgraph.pregel.remote` never enters `sys.modules` |

Since DEC-47 (EX-41) a drawing on the builder-primary path is taken only when the caller asks
for the cross-check — `cross_check=True`, or, since EX-43, the CLI's `--cross-check` and the
pytest plugin's `--gebra-cross-check`, which hand `extract()` that keyword. A default extraction of a compiled graph with a builder
calls no `get_graph()` on the compiled object or on any level a drawing of it would recurse into,
and enters no gate for a drawing — neither the gate's walk of the drawing's scope (since EX-31
the order's walk, which replaced the scan `get_subgraphs(recurse=True)` made) nor its tests of an
admitted object — and its record says the cross-check was not requested; §4.1's subgraph
discovery is made either way, keyed first (§4's EX-31 entry). The gate
fronts every drawing that is taken: a cross-check that was asked for, and the compiled-only
path's, where the drawing is the only surface, asked or not. The six routes in the table
above, and the label read below, are reached, on either path, only through a drawing taken. Route
3 was reached in an admitted drawing too, before EX-35: a cache policy of the author's class that
handed the gate LangGraph's `default_cache_key` and the drawing its own key function had that
function called (PD-089 §1; §4's EX-41 entry, row A1). Since EX-35 the gate tests the policy by
its type before reading anything of it, and the further positions A1-D44 names — routes 8–11 and
13–15, routes 7 and 12 being EX-31's key and order — and a node's own members (PD-089 §1,
PD-092) — §4's EX-35 entry.

Since EX-31 the gate's first test is INTROSPECTION-SPEC §1 rule 3's key (DEC-44 §3.1): a level
is drawn only when its type is `Pregel` or `CompiledStateGraph` itself, by identity, and its
instance dictionary holds no method set on the instance and the members the key names in
LangGraph's shapes — at every level the drawing would reach, each keyed before any getter or
drawing is called. Route 6's object, which has no `Pregel` on its type at all, keeps its own
reason; every user subclass, whatever it defines, is foreign (§4's EX-31 entry).

Route 2's test takes a level's `checkpointer` as the substrate's when it is `None`, `False` or —
since EX-34 — `True`, each by identity (INTROSPECTION-SPEC §1 rule 3; DEC-44 §3.3). LangGraph's
drawing takes `get_next_version` from a checkpointer only when it is a `BaseCheckpointSaver`
instance and versions its writes with its own `increment` otherwise — read from `draw_graph`'s
installed source on every pinned line, and measured by this card's tests for `True` alone, at the
top level and as a mounted child (§4's EX-34 entry). Since EX-38 a value outside the substrate's
domain `None | bool | BaseCheckpointSaver` — one whose type has no `BaseCheckpointSaver` among its
MRO, found by identity — declines its level's drawing with DEC-44 §3.3's reason, the value named
by `describe_declared`, before any saver test (§4's EX-38 entry). Any other value is tested as a
saver, and `ArmedSaver` is declined as before.

The gate lets one thing through by design: a drawing of a *stock* `Pregel` runs LangGraph's own
`ChannelWrite.invoke` on LangGraph's own objects — library code, not the workflow. The compiled
guarded child arms `Runnable.invoke`, allow-lists `ChannelWrite`, and **counts** those calls, so
that stated residue is a counted one and every other invoke trips.

One read outside the six is gated too, since EX-28: a drawing hashes and compares every routing
label a writer declares for it, and a dict-valued `destinations=` hands it the author's own
objects (DEC-38 §3.10). The gate declines a drawing whose declared labels are not all `str`
instances, with `DrawnDecision` (`tests/sample_workflows/sentinel_graph.py`) as the armed label;
§4's EX-28 entry names the substrate's reads and what the gate still admits.

## 3. The §1 rule 4 named hazards and the consolidated adversarial suite

INTROSPECTION §1 rule 4 names four hazards beyond node/router bodies. Each is covered in depth by
the path whose reads reach it, and all four together by the consolidated adversarial suite
`tests/extraction/test_never_invokes_adversarial.py`, which extracts one workflow packing all four
through the public `gebra.extract()` and asserts nothing fired.

| Hazard | Deep coverage | Consolidated |
|---|---|---|
| pydantic validator execution | `tests/extraction/test_state.py` (`PydanticState`), route 5 above | adversarial suite |
| `__init_subclass__` hooks | `tests/extraction/test_state.py` | adversarial suite |
| decorator side effects (at import) | `tests/annotations/test_decorators.py`, `tests/extraction/test_contracts.py` | adversarial suite |
| string/forward-ref annotation evaluation | `tests/extraction/test_routing.py`, `tests/extraction/test_state.py` (`from __future__ import annotations`) | adversarial suite |

The **seeded-execution** property SOW §2 criterion 5 asks for — *the suite fails if a sentinel
executes anywhere* — is armed two ways: every guarded child above carries a control that seeds an
execution in a fresh interpreter and asserts a non-zero exit (e.g.
`test_compiled.py::test_each_raiser_is_armed`, `::test_the_invoke_guard_notices_a_non_channelwrite_invoke`),
and the adversarial suite's `test_a_seeded_execution_is_caught_by_the_invariant` seeds one
in-process and shows the record-based invariant is what catches it.

## 4. The annotation surface and the non-extraction WA-07 paths

The annotation surface feeds extraction and carries its own guarded children: `contract.py`
(`tests/annotations/test_decorators.py`), the `gebra.toml` loader `sidecar.py`
(`tests/annotations/test_sidecar.py`), the §4 shallow-inference engine `inference.py`
(`tests/annotations/test_inference.py`), the precedence chain `resolve.py`
(`tests/annotations/test_resolve.py`), and the graph-level declaration `runtime.py`
(`tests/annotations/test_runtime.py`, EX-19). Five landed paths sit **outside** extraction and carry the
weaker form of the guard where no user object is in reach — the `.gebra/` store
(`tests/store/test_store.py`), the V.S.F.E version engine (`tests/versioning/test_classify.py`),
the diff engine (`tests/diff/test_topology.py`, `tests/diff/test_workflow.py`), the
version-history engine (`tests/lineage/test_engine.py`), and the audit-export/freshness engine
(`tests/audit/test_freshness.py`, card SD-07) — each asserting the rest of the invariant
(no langgraph/langchain import, no connection) with an armed negative control. The last of those
is deliberately IR-level: `gebra.audit.freshness` takes a `WorkflowIR` rather than a live
workflow, so the extraction leg belongs to the pytest plugin and the package itself can be held
to the *import* claim as well as the invocation one. Its child exports two whole stores, reads
every export back, and asks all three freshness questions; networkx is on the allowance list and
asserted imported, since a stale outcome carries a `gebra.diff` diff.

One landed path outside `src/gebra/extraction/` carries the **strong** form instead, because it
is the one that hands a live workflow object to the extractor: the snapshot engine
(`src/gebra/snapshot/`, card SD-03), guarded by `tests/snapshot/test_travel_booking.py`. Its
child runs the whole `extract` → store path over the travel-booking agent — twice, so the
re-snapshot no-op is under the guard as well as the first write — in a fresh interpreter where
name resolution and connection opening raise from the first line and `StateGraph.compile`
raises from before gebra is imported at all (this card's subject is the builder, so nothing on
the path ever compiles). Socket **construction** is counted rather than refused while the
substrate imports — the same urllib3 IPv6 capability probe §1's `dispatch.py` row records — and
raises from the moment gebra's own work begins; the count is reported by the child rather than
collected silently, and deliberately not bounded. Every raiser the claim rests on has an armed
control matched on its full message, including the `sys.modules` leg no socket probe could arm
and one control that swallows the exception so the record-before-raise ledger is exercised. The
child pins the stored document to the agent's node set and to a fresh extraction's digest, so a
run that silently stopped reaching the agent fails rather than passes. It adds **no extraction
path** — it calls `gebra.extract()` and nothing else — so §1's machine check owes it nothing.
Two import claims sit beside the run: the child keeps `langgraph.pregel.remote`, the one
substrate module carrying a network client, out of `sys.modules`; and that importing
`gebra.snapshot` **does** pull langgraph — the cost of being wired to the extractor — is
measured in a separate child that imports nothing else, against a control child importing
`gebra.store`, `gebra.diff`, `gebra.versioning` and `gebra.lineage`, which pulls none.

The **audit path** (`src/gebra/audit/`, card SD-07) carries the strong form as well, in
`tests/audit/test_travel_booking.py`, and for a narrower reason than the snapshot engine's: the
engine itself hands nothing to the extractor, but the card's own acceptance is stated over the
live agent, so the whole `extract` → snapshot → export → read-back → freshness path is run in a
fresh interpreter under the same raisers (`StateGraph.compile`, `getaddrinfo`, `gethostbyname`,
`create_connection`, and socket construction once gebra's own work begins), with the same
counted-not-refused import-phase residual and the same `langgraph.pregel.remote` absence check.
The child pins the export to a *fresh* extraction's digest and the stale diff to the added
node's id, so a run that stopped reaching the agent fails rather than passes. **Seven armed
controls stand behind it** — SD-03's parametrized table ported verbatim in scope, one row per
raiser (socket construction, `getaddrinfo`, `gethostbyname`, `create_connection`,
`StateGraph.compile`), each matched on that raiser's **full** message so a control cannot drift
onto a different raiser and still look green, plus the two legs no network probe can arm: a
probe that fires the added node's own sentinel body and swallows the exception, so the
record-before-raise ledger is what fails the child, and a `langgraph.pregel.remote` import. The
per-raiser granularity is the point: `StateGraph.compile` is the whole of the §1 rule 2 evidence
on this path and socket construction the whole of the post-import network claim, so a table at
raiser-*class* granularity would leave both untested. It adds **no extraction path** — it calls
`gebra.extract()` and nothing else — so §1's machine check owes it nothing.

The **evolution sequence** (`tests/sample_workflows/travel_booking_evolution.py`, card SD-08)
extends the travel-booking *fixture family* rather than any engine surface: eight builder-level
versions of the TE-05 agent, whose every body — twelve node bodies and two routers of its own,
since the evolved stages carry schema-neutral twins of v1's functions — records itself in the
**same** `TRIPPED` ledger and raises the same `BaseException`-derived sentinel, so one ledger
covers the family and `tests/evolution/test_travel_booking_evolution.py` asserts it empty on
entry to and exit from every test. The arming test fires every body reachable from **any**
evolved stage's built graph — fourteen callables once deduplicated by function identity, the
twins the later stages supersede (`replan`, `check_booking`) included, since those stay the live
runnables most of the sequence hands to the extractor — so a node added to any stage, or
swapped in mid-sequence, and forgotten is still fired, and the fired label set is pinned to the
module's fourteen. The scenario carries the
**strong** form in the snapshot engine's pattern: a fresh-interpreter child runs the whole
eight-stage `snapshot()` → `extract()` → store sequence under the same raisers (name resolution,
connection opening, socket construction counted through the import phase and refused once
gebra's own work begins, `StateGraph.compile` removed before gebra is imported — every stage's
subject is the builder, so nothing on the path ever compiles), re-asserts each stage's expected
V.S.F.E label and bump class under the guard, pins the final stored document to the evolved node
set and to a fresh extraction's digest, and keeps `langgraph.pregel.remote` out of
`sys.modules`. Five per-raiser armed controls are matched on each raiser's full message, plus
the legs no socket probe can arm: a probe that fires an evolution body in both the raising and
the swallowed form — the record-before-raise ledger is what fails the swallowed one — and a
`langgraph.pregel.remote` import. It adds **no extraction path** — every stage goes through
`gebra.snapshot.snapshot()` and `gebra.extract()` and nothing else — so §1's machine check owes
it nothing.

The **seeded-defect variants** (`tests/sample_workflows/travel_booking_defects.py`, card SD-09)
extend the same fixture family once more: five builder-level variants of the TE-05 agent, one
per SOW §2 criterion-1 defect, each reusing v1's sentinel bodies wherever its story says
"unchanged" and carrying six schema-neutral twins of its own (five node bodies and the
`Send`-hinted `route_legs` router), every one recording itself in the **same** `TRIPPED` ledger
and raising the same `BaseException`-derived sentinel. `tests/dod/conftest.py` asserts the
ledger empty on entry to and exit from every DoD test; the arming test
(`tests/dod/test_dod_guard.py`) fires every body reachable from **any** variant's built graph —
seventeen callables once deduplicated by function identity, the eleven reused v1 bodies
included, so the collected surface is the whole family and a node added to a variant and
forgotten is still fired — and pins the fired label sets to both modules' expected names. The
strong form runs the DoD's whole catch leg in a fresh-interpreter child under the family's
raiser set (name resolution, connection opening, socket construction counted through the import
phase and refused once gebra's own work begins, `StateGraph.compile` removed before gebra is
imported — every variant's subject is the builder, so nothing on the path ever compiles):
healthy v1 verifies clean and **all five defects are caught under the guard** — named property,
condition ID, locus and gate, the defect-3 strict promotion included — so the DoD's acceptance
claim is asserted where nothing could have run. Five per-raiser armed controls are matched on
each raiser's full, DoD-specific message (no control can alias the evolution child's), plus the
legs no socket probe can arm: a defect twin fired in the raising and the swallowed form, and a
`langgraph.pregel.remote` import. It adds **no extraction path** — the only live objects the
harness touches go to `gebra.extract()`; everything after that is IR- and file-level engine
work (`gebra.verify.verify()`, `gebra.snapshot.record()`, `gebra.store.SnapshotStore`,
`gebra.diff.workflow_diff`, `gebra.audit`, `gebra.lineage`), each with its own §4 guard row —
so §1's machine check owes it nothing.

The **CLI's live-target resolution** (`src/gebra/cli/`, card CLI-04) is the seam CLI-SPEC §0.5
item 3 names: `gebra verify <module>:<attribute>` imports a module and hands what it finds to
`gebra.extract()`, and the explicit `--call` opt-in is the one path on which the CLI itself
calls a user attribute (once, no arguments, no signature probe — §2.4). Its tripwire is
`tests/cli/test_never_invokes.py` over `tests/sample_workflows/sentinel_cli.py`, in exactly the
shape the spec fixes: the sentinel derives from `BaseException` and records before raising, the
four armed points are the spec's four (node callables in the resolved graph; a zero-argument
non-factory attribute, pinning the refusal to call without `--call`; an argument-needing
callable under `--call`, pinning the exit-2 refusal; and an import-time marker, so the
"top-level code runs" concession is observed rather than assumed), every run goes through
`gebra.cli.main` — the function the console script names — and the never-invokes assertions
are on the ledgers rather than on the exit code, which §3.4 makes uninformative for that
purpose by mapping an escaping exception to a specified exit `2` (the exit codes the spec
itself fixes, like the exit-2 refusal, are of course pinned as codes). As a live-object hand-off to the extractor it also carries
the **strong** form, in the snapshot engine's pattern: a fresh-interpreter child arms name
resolution, connection opening, socket construction (counted through the import phase, refused
once the CLI's work begins — the same urllib3 capability-probe residual as every other guarded
child) and `StateGraph.compile`, then drives three whole invocations through `main()` (a
module-level graph, a `--call` factory, and the no-`--call` refusal) and asserts the ledgers,
the socket count, and `langgraph.pregel.remote`'s absence from `sys.modules`; five per-raiser
armed controls are matched on each raiser's full message, plus the leg no socket probe can arm
— a probe that fires a node body and swallows the sentinel, failed by the record-before-raise
ledger. A second child holds the boundary in the other direction: with the substrate made
**unimportable** (a `sys.meta_path` blocker), verifying an IR document completes on all three
`--format` surfaces and a stored snapshot version verifies end to end (store write,
digest-checked read, all thirteen properties) — which is `gebra.cli.resolve`'s lazy extractor
import held to its word on both substrate-free modes, and its own armed control imports
langgraph and dies. The CLI adds **no extraction path** — it
calls `classify()` (isinstance-only, INTROSPECTION §1 rule 3's licensed reads) to route §2.4's
refusal, and `gebra.extract()` for everything else — so §1's machine check owes it nothing.

The **store-facing verbs** (card CLI-05) put two more verbs in front of that same seam —
`gebra snapshot` over an import reference, and `gebra diff` with one or both sides one — and
add no resolution of their own: both drive `gebra.cli.resolve`'s §2.4 boundary exactly as
`verify` does, and the snapshot verb then hands the *same* envelope to
`gebra.snapshot.record` (whose own guarded-child evidence is the snapshot-engine paragraph
above; `record_document`, added at CLI-05, takes a file-loaded IR and reaches no live object
at all). Their per-path tripwire (CLI-SPEC §0.5's table rows 2–3) is
`tests/cli/test_never_invokes_store.py`, over the same sentinel module and through `main()`:
the four arms on **each** path (on diff, the refusal and argument-needing arms ride a mixed
invocation and the fresh-module import arm is its own), the mixed stored-label/import diff
the spec names, a two-sided `--call` diff, and two call-count pins only the factory ledger
can state — the snapshot verb's eligibility run and store write share **one** resolution
(one factory call per invocation, never one per phase), and a diff whose first side failed
resolves no further side, so no user code runs for a comparison that can no longer happen.
`gebra history` reaches no live object on any path: it reads `meta.yaml` and nothing else.

The **display verb** (card CLI-06) is the one CLI verb with **no** live-target mode at all:
CLI-SPEC §4.4 gives it the ir-document and snapshot modes only, so an import-shaped target
is a §3.4 *usage* error decided by grammar before resolution — no import, no attribute
read, no refusal-with-remedy that could tempt a later change into resolving it. The
emitter behind it (`gebra.display`, PD-034) is string-building over the IR models plus the
shared `gebra.verify.graph` model; it imports nothing from the substrate, and the
`--report` overlay path reads a JSON file through the run-report models — no network, no
execution, and the digest comparison is a string-compare. The evidence is in
`tests/cli/test_never_invokes.py`: the import-shaped refusal is held on `sys.modules`
itself (the sentinel module is demonstrably absent after the run, so its top-level code
never ran — a stronger fact than an empty ledger), the nonexistent `--import` selector is
held the same way, and the substrate-blocked guarded child runs the whole §4.4 surface —
a plain drawing, an overlaid drawing whose report was produced under the same blocker, and
a stored-snapshot drawing — to completion with `langgraph` unimportable. CLI-SPEC §0.5's
tripwire table therefore has no `display` row to land: the verb adds no extraction path,
and a change that ever gave it one pulls the §0.5 item 3 obligation with it (§7's CLI-06
entry states this in the contract itself).

The **CLI integration suite** (card CLI-07) puts child processes in front of the same seam
and adds **no extraction path and no live-target verb**, so CLI-SPEC §0.5's tripwire table
gains no row here. What its children reach, they reach through the shipped boundary the
rows above already cover: real `python -m gebra.cli` and console-script processes driving
`--import` + `--call` over the sentinel-guarded travel-booking family (one shared `TRIPPED`
ledger, `BaseException` sentinels) and `tests/cli/targets.py`'s body-less refusal targets.
A parent-process ledger cannot speak for a child, so the child legs rest on output/exit
disjointness instead, stated rather than hoped: a tripped body escapes `resolve.py`'s
deliberate `(Exception, SystemExit)`-only catches and maps to §3.4's crash — exit 2 with a
traceback banner — which is disjoint from every asserted live-path exit (0 or 1) and from
the `(stage: …)` refusal diagnostics the suite's exit-2 assertions pin, with byte-strict
goldens over stdout besides; the ledger-asserted guarded-child form for these boundaries
remains `tests/cli/test_never_invokes.py` / `tests/cli/test_never_invokes_store.py`,
untouched. The runner (`tests/cli/integration.py`) prepends the repository root to each
child's `PYTHONPATH` (src layout, so the installed package cannot be shadowed; the only
modules children import are the import-safe fixture modules), passes the environment
through minus the terminal variables, reads the SARIF schema and the banned-phrase list
from disk, and opens no network connection. The in-process legs execute nothing: the
corpus module runs `verify()` over file-loaded fixture IRs, the matrix module's one
registry monkeypatch constructs §2.6's `dispatch` tool error, and the flow module's
fixture use is imports and EVOLUTION-table reads under its own entry-and-exit `TRIPPED`
guard.

The **pytest plugin** (`src/gebra/pytest_plugin.py`, card TE-06) is another seam between a live
workflow object and the extractor — a marked function's return value goes straight to
`gebra.extract()` — and it carries **two** tripwires, because the claim has two halves and one
guard cannot hold both.

The *import* half is `tests/plugin/test_hermeticity.py`. What runs inside it is a whole inner
`pytest` session: the `pytest11` module is imported, a `@pytest.mark.gebra` target that is
already a `WorkflowIR` produces one item per wedge property, and the `gebra_workflow` →
`gebra_graph` → `gebra_verification` fixture surface runs on the same document — all in an
interpreter where every substrate import, socket construction and name resolution raises after
recording the attempt. The document is the travel-booking agent's own IR, extracted in the
parent, so the guard covers the card's acceptance subject rather than a minimal graph; the
substrate is unimportable in that child, so nothing there can build or compile a graph, which is
exactly why the live-object half is somewhere else. **Its armed control is the plugin's own other
branch**: the same child handed a target that is *not* a `WorkflowIR` must reach the extractor,
the blocker fires, the attempt is recorded and all five items fail — which is what makes the
fixture-only claim a fact about the branch taken rather than about the run being uneventful. Four
raisers stand behind it (the substrate-import blocker, socket construction, `getaddrinfo`,
`create_connection`), with five deliberate-trip rows over them and one further test for the
record-before-raise design: a swallowed `ImportError` leaves the child green and the attempt on
the record, and that is what is asserted.

The *live-object* half is `tests/plugin/test_plugin.py`, which drives inner sessions over the
sentinel-guarded agent and reads its `TRIPPED` ledger on entry to and exit from every test.
Bounded rather than blanket: those inner sessions are **in-process**, so the ledger is the same
list object and an escape is visible; the file's two `runpytest_subprocess` legs are a different
process and are covered instead by their own output assertions (and, for the extraction they
perform, by TE-05's guarded child over the same agent).

`tests/audit/test_freshness_gate.py` (card SD-07, the `@pytest.mark.gebra_freshness` marker)
carries the **same** in-process ledger assertion on entry to and exit from every test — and with
its own carve-out, stated rather than assumed. Every target that is a *workflow* is a live
object — the sentinel-guarded agent or its one-node-added variant — so the ledger is doing real
work there rather than standing in for a fixture-only run; no target is a `WorkflowIR` taking
`resolve_ir`'s fixture-only branch. The two exceptions are targets that are not workflows at
all and are there to be refused: `test_a_function_that_returns_nothing_is_a_usage_error_not_a_pass`
returns `None` and `test_a_target_that_cannot_be_extracted_is_reported_as_such` returns
`object()`. Its `runpytest` sessions are all in-process — the file has no `runpytest_subprocess`
leg — so the ledger is the same list object throughout and an escape would be visible. The
marker adds no extraction path: it calls `resolve_ir`, which is the plugin's own existing
branch, and the comparison after it is a digest against a stored digest.

`tests/test_dynamic_document_seam.py` (card SD-12, the ir-1.1 decline across the snapshot,
freshness and `gebra_freshness` surfaces) carries the in-process ledger assertion over
`tests/sample_workflows/sentinel_routing.py`'s `TRIPPED` — the ledger for the guarded builder
whose bare-`Send` router is what makes a document ir 1.1 in the first place — in the
**cleared-on-entry** form `tests/extraction/test_contracts.py` uses, and that is the one form
true of *this* ledger: `sentinel_routing.TRIPPED` is session-global and is deliberately filled by
`tests/extraction/test_routing.py`'s arming test, which fires every one of those callables to
prove the guard is live. Asserting it empty on entry would have been a claim about collection
order rather than about this file (and was: it failed this card's first full-suite run).

What that ledger covers is stated in the fixture rather than assumed, because the two halves
differ here: `route_send_list` records before raising, so an invocation of the *router* — the
declaration this whole card is about — is visible even if an `except Exception` on the extraction
path swallowed it; the two *node* bodies come from `sentinel_graph.raiser`, which records into
`sentinel_graph.TRIPPED` before raising — a ledger this file did not read at SD-12, so at the time
an invocation of those would have been caught by the exception propagating rather than by a list
(*corrected at VAL-14's never-invokes pre-review: the earlier text here said the bodies raise
"without recording", which understated the coverage; the file now clears and asserts both
ledgers*). The guarded child that holds that half for this
exact builder is `tests/extraction/test_routing.py`'s fresh-interpreter run over
`ROUTING_BUILDERS` (`dynamic_send_hinted` is a pinned member of that table), and the one that
holds the `snapshot()` → `extract()` → store *path* is `tests/snapshot/test_travel_booking.py`,
above. As of SD-12 exactly one test in the file reached a live object
(`test_snapshot_declines_a_live_map_reduce_workflow`, which states the decline at the entry point
a user meets it on; VAL-14 added a second — below); every other target is a hand-built `WorkflowIR`, including the one the
generated inner test file returns, which takes `resolve_ir`'s fixture-only branch. Its `pytester`
session is in-process — the file has no `runpytest_subprocess` leg — so the ledger is the same
list object throughout. A guarded subprocess is **not** claimed here and is not owed: the card
adds no extraction path (it calls `gebra.snapshot.snapshot()` and nothing else), and the refusals
it adds reach no live object and trigger no extraction of their own — on the `snapshot()` path
extraction runs *first* and the decline is what stops the document being stored, never what stops
it being read. *(The refusals this paragraph describes were lifted at SD-13 — below — and the
file now states the surfaces' agreement the other way round; the ledger discipline and the two
live-object reaches are unchanged, while the SD-12 test named above is renamed
`test_snapshot_records_a_live_map_reduce_workflow` and asserts a recording — see the SD-13
paragraph.)*

`tests/plugin/test_gating.py` (card TE-07, the three gate flags) carries the **same** ledger
assertion on entry to and exit from every test in it, on the same in-process terms — and with
the same carve-out, stated rather than left to be assumed. Two of its targets are
live workflow objects (corrected at the 2026-08-12 post-landing review — a reviewer
fix-ordering artifact had left this paragraph counting one): the test that re-checks TE-05's
"clean under strict" hand-off on the travel-booking agent (in-process, same ledger object,
re-asserted), and `test_an_extraction_warning_survives_a_run_that_reached_no_verdict`, whose
subprocess child constructs and extracts `_build_warning_bearing_agent` — a live
`StateGraph` with sentinel-guarded bodies whose own ledger (`WIDENER_TRIPPED`) the child
asserts empty as its final act. Every other target is a `WorkflowIR` — some literal blocks
written in the file, some loaded from the vendored corpus — which takes `resolve_ir`'s
fixture-only branch and reaches no substrate at all. The second `runpytest_subprocess` leg is a
different process the parent ledger cannot speak for, and needs no cover: that child measures
the plugin's import closure over a test file that is an `import sys` and one assertion, so it
constructs no workflow object of any kind. The card adds no extraction path and no execution
seam: a gate flag decides which items are generated and which gate a run reports, and it
touches nothing on the way to `gebra.extract()`.

The plugin adds **no extraction path** — it calls `gebra.extract()` and nothing else — so §1's
machine check owes it nothing. That a marked function's *body* runs is outside §1's scope: §1
binds `gebra.extract()`, and the body is a pytest test function, called exactly as pytest's own
`pytest_pyfunc_call` would call it. The plugin takes the fixture names from the list pytest
already resolved rather than from `inspect.signature`, which under PEP 649 (3.14) would evaluate
the marked function's annotations inside the verification path.

The **round-trip drift suite** (`tests/drift/`, card TE-11) hands the extractor a live workflow
object per pair per round trip — seventeen designated pairs and eleven seeded variants, each
built fresh on every call — and it carries the ordinary in-process form of the guard rather than
a guarded child. Every node body in every mini builder script (the sixteen designated scripts
plus `tests/drift/seeded.py`) records itself in `tests.drift.sentinels.TRIPPED` and then raises a
`BaseException` subclass, so no `except Exception` on an extraction path can demote one to a
warning; `tests/drift/test_round_trip.py` reads that ledger on entry to **and** exit from every
test in the file, and `test_every_registered_node_body_is_armed` *fires* every one of them, so
the arming is measured rather than described. That test derives its set from
`builder.nodes[…].runnable` on the built graphs rather than from module-level naming — the
pre-review's finding, since a name-convention collection would silently miss a lambda, a
`partial`, a callable instance, or a body whose name happens to start with `build` — and it
requires each body to record **exactly one** label and that label to be its own. Two further
claims sit beside it, both stated as tests rather than as prose:
`test_extraction_never_compiles_a_graph` runs every designated pair *and* every seeded variant
with `StateGraph.compile` monkeypatched to a record-before-raise refuser of the same
`BaseException` grade the node bodies use, because PD-023 D4 makes the compiled document a
different document and a pair that reached `compile()` would be comparing the fixture against the
wrong one; and importing `tests.drift.builders` constructs no graph at all — every module defines
a state schema, decorated functions and a factory, and the factory is called only inside
`tests.drift.roundtrip.round_trip`.

A guarded subprocess is **not** claimed here and is not owed. The suite adds no extraction path —
it calls `gebra.extract()` and nothing else, so §1's machine check owes it nothing — and the
paths it reaches each already carry their own guarded child in §1 above. That reach is measured
rather than argued (`trace.Trace` over the whole set): `dispatch`, `builder`, `state`,
`contracts`, `inference`, `digests`, `warnings`, plus `compat` and `sidecar`, which every call
through the entry point traverses, plus `routing` — reached only by the one send pair, whose
`Send`-hinted node declaration is read through §6's hint machinery. `compiled`, `lcel` and
`stock` are not reached at all: nothing here is compiled, no LCEL fragment is built, and no
drawing is taken. The import-and-network half of the invariant for every one of those paths is
what their own guarded children measure.

The **version-drift suite** (`tests/version_drift/`, cards GOV-05/GOV-06/GOV-07) hands the extractor one
live fixture per VERSION-COMPAT §3 row — builders, one bare LCEL chain, and one **compiled** graph
carrying an `InMemorySaver` and both interrupt gates (row 12: the P-13 carriers exist only at the
compiled level) — and additionally performs the substrate reads the §3 rows themselves name:
`get_graph(xray=True)` on the drawable fixture, `get_graph()` twice on the LCEL chain, the two
jsonschema getters, `compile()` in fixtures and tests, and one deprecated-constructor probe under
a recording warnings filter. It carries the ordinary in-process guard form: every node body,
router, reducer and inline lambda records itself in `tests.version_drift.workflows.TRIPPED` and
raises a `BaseException` subclass; the package `conftest.py` reads that ledger after **every**
test; and `test_the_drift_fixtures_are_armed` fires every body — walking `builder.nodes[…]` and
`.branches`, the LCEL sequence steps and parallel branches, and the two line-gated 1.2 graphs
where the substrate builds them, with the line-gated bodies (one of them `async`, driven to its
immediate raise by a single `send(None)`) additionally fired directly on every cell — so the
arming is measured, not described. The golden tool (`tools/drift_goldens.py`) checks the same
ledger around every take. It adds **no extraction path** — `gebra.extract()` and attribute reads
only, so §1's machine check owes it nothing — and every path it reaches carries its own guarded
child above: the compiled path (§1; its checkpointer drawing route is §2 route 2, armed by
`ArmedSaver`), the LCEL path (§1), and the builder path. The suite-side drawing and rendering
calls are §3-row-named surface reads over fully armed fixtures under the per-test ledger, not new
routes: a substrate release whose drawing or schema rendering started invoking bodies trips the
sentinels and fails the run loudly. GOV-07's report seam adds no execution surface: the package
conftest's terminal-summary hook additionally writes the collected signal lines to a text file
when CI asks (`GEBRA_DRIFT_REPORT_FILE`), and the issue automation (`tools/drift_issues.py`) is
a stdlib CLI that CI runs after the suite — its tests (`tests/test_drift_issues.py`,
`tests/test_drift_issue_wiring.py`) drive every API flow through in-process fake transports and
hold the one real transport to its loud no-token refusal, so nothing in the suite or its tests
opens a network connection.

One **fixture** carries a guarded child of its own, listed here because a reviewer looking for it
would look at this index: the shared travel-booking agent
(`tests/sample_workflows/travel_booking.py`, card TE-05) is guarded by
`tests/testing/test_travel_booking.py`, whose child runs the whole extract → verify path over the
agent at both the builder and the compiled level with name resolution, connection opening, socket
construction and `StateGraph.compile` armed. It adds **no extraction path** — every path it
reaches has its own row in §1 above — so §1's machine check owes it nothing; the arming is a guard
over the substrate six later cards build on, not a replacement for those rows.

The **CI-gate action suite** (`tests/action/`, card TE-13) drives the composite action's driver
(`.github/actions/gebra-gate/gate.py`) — the step that wraps one pytest invocation as a CI gate.
The driver is standard library only, held to that by an AST sweep over its imports
(`test_the_driver_imports_stdlib_only`), so importing it reaches neither gebra nor the substrate,
and its only subprocess is the pytest child it exists to run — the suite's end-to-end tests point
that child at files they wrote themselves in tmp directories. Every child but one collects plain
assert-style files that mark nothing and build nothing. The one child that exercises the plugin
gate proper (`test_the_plugin_gate_runs_through_the_driver_on_the_live_agent`) marks the shared
sentinel-guarded travel-booking agent — the same target the DoD suite marks, with the same arming:
its node bodies record and raise `BaseException`-grade sentinels, so a child in which anything was
invoked exits non-zero and the test goes red; the depth guard over that agent remains
`tests/testing/test_travel_booking.py`'s child, above. The suite adds **no extraction path** — the
one extraction it reaches is the plugin's own `gebra.extract()` call over the armed agent, and
every path that call reaches carries its own guarded child in §1 — so §1's machine check owes it
nothing, and nothing in the driver or its tests opens a network connection.

The **coverage gate** (`tools/coverage_gate.py`, card TE-12) adds no execution surface of its own
— it reads a coverage.py JSON report and the gated `.py` files as text, holds no write-mode file
handle and spawns no process, and is standard library only under the same AST sweep the action's
driver carries (`test_the_gate_imports_stdlib_only`). It is recorded here for a second reason: the
card changed the command **every tripwire in this repository now runs under**, from `pytest -q
--cov …` to `coverage run -m pytest -q` in CI's `test-locked` job. That change is measurement-only
and was checked leg by leg at pre-review: plugin discovery is unchanged (the same `pytest11`
loading, only with the tracer already armed); guarded *child* processes stay unmeasured under both
modes, because neither `pytest-cov` nor `coverage run` sets `COVERAGE_PROCESS_START` and
`[tool.coverage.run]` enables no subprocess patching, so every sentinel-armed child in §§1–4 runs
exactly as before; and the one new inherited variable, `COVERAGE_RUN`, is read nowhere in the
repository. No tripwire, sentinel, or hermeticity child was weakened, skipped, or re-scoped by it.

The **freeze-time pin lock and the golden-lifecycle guard** (`tools/matrix_constraints.py` +
`tools/matrix-constraints.txt`, `tools/golden_guard.py`; card GOV-08) add no execution surface of
their own: the constraints tool reads two TOML files and writes one text file; the golden guard
matches text and — only in its CI range mode — shells `git` plumbing (`rev-list`, `diff-tree`,
`log`). Its test suite replaces that boundary wholesale (a behavioural `FakeGit` that also pins
the load-bearing `diff-tree` flags), and one armed test runs the judgement half with
`subprocess.run` disabled outright, so plain `pytest -q` spawns nothing through either tool.
Neither is an extraction path — nothing under `src/gebra/extraction/` references them, so §1's
machine check owes them no row; they are recorded here for the coverage-gate reason: GOV-08
changed the resolution every matrix cell's interpreter installs (the dev toolchain now resolves
under `pip install -c` at the `uv.lock` versions). That change is environment-pinning only,
checked leg by leg at pre-review: the divergent substrate family is excluded from constraint by
construction and by test, so each cell's sentinel suites see the same substrate bytes as before;
the two constrained family members (pydantic, langchain-protocol) are held to exactly the version
every cell extra already pins *(corrected at GOV-16, 2026-11-14: cell 3's ceiling extension pinned
pydantic 2.14.3 and langchain-protocol 0.0.21, apart from the other cells — pydantic 2.13.4 on cells
1 and 2, langchain-protocol 0.0.18 on cell 2 — so neither is constrained any longer:
`tools/matrix-constraints.txt` names both as substrate family, and the jobs that install no cell
extra (`docs`, `pip-editable`, the `--pre` cell's dev half) resolve them fresh, as they already
resolved langgraph and langchain-core; no tripwire, sentinel or guard depends on either version)*;
and the `--pre` cell's substrate resolve stays unconstrained. No
tripwire, sentinel, or hermeticity child was weakened, skipped, or re-scoped by it.

The **CI-gating guide's example suite** (`examples/ci_gate/`, its workflow
`.github/workflows/gebra-gate-example.yml`, and `tests/docs/test_ci_gating_guide.py`; card
DOC-13) adds **no extraction path**: the only extraction it reaches is the plugin's own
`gebra.extract()` call, whose every path has a row in §1. What it adds is three more *consumers*
of the plugin gate, and each inherits the arming the target already carries. Both marked modules
return the shared sentinel-guarded travel-booking agent at the **builder** level —
`test_agent.py` the v1 builder, `test_unprotected_retry.py` the SD-09 defect-2 variant, whose
bodies record into the same family ledger (the defects module re-exports that list object rather
than keeping a second one) — and the depth guard over that agent remains
`tests/testing/test_travel_booking.py`'s child. The suite is outside `testpaths`
(`pyproject.toml` names `tests` alone, with no `addopts`) and is reached only by explicit path:
by the workflow's three gate steps, through the TE-13 driver above, and by this module's two
pytest children (`--collect-only`, and one `-q` run whose exit 1 and rendered finding are what
the page quotes).

Where each consumer's arming actually bites is worth stating leg by leg rather than in one
sentence, because the legs are not equally strong. Rungs 2 and 3 assert `outcome: pass`, and
`tests/docs/test_ci_gating_guide.py` pins the *rendered condition id* of the defect module's
finding — a fired sentinel breaks extraction and therefore breaks both. Rung 1 is the weak leg:
its asserted verdict is `exit 1` / `outcome: failures`, which is also what a sentinel-blown
session produces, so that step alone cannot tell the seeded P-06 finding from an invocation.
`examples/conftest.py` closes most of that gap — an autouse fixture asserting
`travel_booking.TRIPPED == []` before and after every example test, the TE-05 idiom, placed one
level above `ci_gate/` because those files are reproduced byte-equal on the published page. It
is placed there rather than left implicit precisely because "nothing was recorded" must not read
the same as "nothing ran"; the residue that remains — a ledger-fixture failure is also `exit 1` —
is recorded here rather than engineered away.

The guide's own eight examples run under the DOC-01 harness guard like every other page's, and
the trailer's ledger sweep covers both fixtures they import by name (`travel_booking`,
`travel_booking_defects`), each with a fired control in `tests/docs/test_doc_examples.py`;
`nothing-was-executed` additionally prints that ledger into a pinned output block, so a fired
body fails the example on stdout as well as on `WA07-LEDGER`. None of the eight registers a node
it defined or writes a module, so neither `SELF_DEFINED_MARKERS` nor `WRITES_A_MODULE` owes
anything. One of them writes a `.gebra/` store — into the child's temporary working directory,
never the repository — through `gebra.snapshot`, which extracts and never runs. This card also
extends `GUARD_PROLOGUE` with `import gebra.pytest_plugin`: the eight examples are the first to
import a public gebra module the prologue did not preload, and preloading it is what keeps a
future module-level substrate import in that module from landing a `Runnable` subclass *after*
the arming sweep. Nothing in the example suite, in either gated run, or in this module opens a
network connection; the workflow's checkout, interpreter setup and install steps are ordinary CI
provisioning, outside that claim exactly as the TE-13 paragraph above scopes its own.

### DOC-14 — the snapshot/diff guide, and the second re-exported ledger

`docs/guides/snapshot-diff-and-evolution.md` adds thirteen examples, and they are the first on
this site to import `tests/sample_workflows/travel_booking_evolution.py`. That import is what
made the module's ledger arrangement matter. Its bodies record into the **v1 family ledger** —
one list for the whole travel-booking family, `travel_booking.TRIPPED`, which is the right design
because a fired body anywhere in the family has to be visible everywhere — but the DOC-01
trailer's sweep asks each imported sample workflow for a `TRIPPED` of *its own* and refuses a
module that has none, since it cannot tell "records elsewhere" from "records nowhere". The module
therefore binds `TRIPPED` to that same list object, exactly as `travel_booking_defects.py` does
and for the reason recorded at its binding;
`test_the_family_re_exports_are_the_family_ledger_itself` pins the **identity** of both
bindings, because a rebinding would leave the sweep reading a list nothing writes to, which is
the silent-vacuity case the sweep exists to refuse. A fired control for the module lands with it
in `SAMPLE_WORKFLOW_LEDGER_CONTROLS`, firing `join_waitlist` — a body only the evolution module
defines, so a control that stopped reaching it cannot pass by landing on v1's twin of the same
name.

Three of the guide's examples are the first documentation examples to drive the **CLI**, in
process, through `gebra.cli.main` — two `diff` runs over two stored labels each, and one
`history`. None reaches a live object: a stored-label side is read from the store, and a listing
reads the index, so the import-reference path (the one verb path that imports a user module, and
`--call`'s explicit opt-in beyond it) is not on any of the three routes. `GUARD_PROLOGUE` gains
`import gebra.cli` for the reason DOC-13 recorded for `gebra.pytest_plugin`, plus one specific
to this module: `gebra.cli` keeps the substrate out of its own import closure on purpose, by two
lazy imports rather than one — the extractor inside `resolve_import_reference`, the snapshot
engine inside the `snapshot` verb — and it is the **extractor** one that pulls langgraph. The day
either moves to module level, the import must land in front of the arming sweep rather than
behind it, where a `Runnable` subclass's own `invoke` override would shadow the armed base.

The rest of the guide's WA-07 posture is the ordinary one. Twelve of the thirteen examples call
`gebra.snapshot.snapshot`, which extracts and never runs, and one of those twelve
(`has-the-store-kept-up`) additionally calls `gebra.extract` directly for the freshness check's
IR; the thirteenth reads a table off `gebra.versioning` and touches no workflow at all. Every
`.gebra/` store they write lands in the child's temporary working directory, never the
repository. No example registers a node it defined or writes a module, so neither
`SELF_DEFINED_MARKERS` nor `WRITES_A_MODULE` owes anything.
`a-first-snapshot` prints the family ledger into its pinned output block, so a fired body fails
that example on stdout as well as on `WA07-LEDGER`.

`tests/docs/test_snapshot_guide.py` is the card's **second in-process CLI surface**, and it
belongs in this index rather than only in the docs one: it builds the same eight-version store
through `gebra.snapshot.snapshot` and then drives `gebra.cli.main` seven times — six `diff`
invocations (two of them re-rendering the page's own transcripts, and one a refused label at
exit 2) and one `history`, all over stored labels, so the import-reference path is off its
routes too. It asserts the family ledger empty before and
after **every** test in the module (the TE-05 autouse idiom), which is what the module's own
claims rest on: it re-derives the gate verdicts and re-renders the diff reports the page prints,
and a run in which a node had executed could not have produced either.

### DOC-15 — the CLI reference, and the first documented `--call`

`docs/reference/cli.md` adds eleven examples and is the first page on this site whose subject is
the CLI itself. Two routes are new here, and both are named rather than left to inference: the
`--call` opt-in, and — because the CLI is what a user hands an import reference to — the
import-time execution that resolving one always performs.

**`--call` is on the page's route once, on purpose.** `naming-the-subject` runs
`gebra verify --import tests.sample_workflows.travel_booking:build_travel_booking_agent --call`,
the one path on which the CLI calls a user object of its own accord — and a reference that
documented the flag without ever exercising it would be describing behaviour nothing on this site
checks. (Importing the module runs its top-level code either way; that concession is CLI-SPEC
§2.4 step 1's, it is stated on the page where a reader meets it, and CLI-04's own tripwire arms
an import-time marker for it.) What `--call` reaches is `build_travel_booking_agent`, a
**builder**: it registers node callables and edges and returns the uncompiled `StateGraph`, so no
node body, router, tool or model is invoked, and nothing is compiled. The guard is fully armed
while it runs — `StateGraph.compile`, the whole `Runnable` invoke family, and every
travel-booking body — and the two hazards fail through different marks, which is worth stating
because they are not interchangeable: a **body** that ran records into the family ledger and
raises its own `TravelBookingSentinelError`, so it surfaces as `WA07-LEDGER` (or, if the raise
escapes, as a child that never reached the trailer at all) and never as `WA07-TRIP`; a
**`compile()` or an `invoke`-family call** is a `_gebra_record` raiser and surfaces as
`WA07-TRIP` with its name in `WA07-ATTEMPTS`.

That invocation is the only **CLI** invocation on the page that enters
`resolve_import_reference`, the CLI's lazy import of the extractor — nine of the eleven examples
import `gebra.extract` and call it directly, so the extractor is loaded on almost every route
regardless; what is unique here is the seam. The lazy import resolves out of `sys.modules` rather
than running: `GUARD_PROLOGUE` already imports `gebra.extraction` and `gebra.cli` ahead of the
arming sweep, which is exactly why it names them — a substrate import arriving *after* the sweep
would land a `Runnable` subclass whose own `invoke` override shadows the armed base.

`gebra snapshot` and `gebra diff` reach the same seam by construction (both accept import
references), and `tests/docs/test_cli_reference.py` exercises all three verbs on an import target.
Measured rather than counted by hand, the module makes **four** `--call` invocations — `verify`,
`snapshot` and `diff` in the mode-matrix test, all three naming the reference as a positional
`TARGET`, plus one `verify --format json --import … --call` in the subject-field test — and the
factory is called **six** times in total: five through the CLI, because the two-sided `diff`
resolves each side independently, and once directly in the module-scoped `subjects` fixture. Those
runs are ledger-guarded (the autouse fixture below), not fresh-interpreter armed-raiser runs; the
strong-form tripwires for this seam are CLI-04's `tests/cli/test_never_invokes.py` and CLI-05's
`tests/cli/test_never_invokes_store.py`, and nothing here weakens or substitutes for them.

The rest of the page's posture is ordinary. `naming-the-subject` is the only example that names an
import reference at all; nine others take document and store targets, where
`resolve_import_reference` is never entered; and `the-five-verbs` prints `--help` and touches no
workflow. Extraction itself is on ten of the eleven routes either way — each of them writes its
subject with `gebra.extract` and `gebra.ir.write_ir` first — which is the ordinary
builder-path extraction every page on this site performs, and it lands in the child's temporary
working directory, as does every `.gebra/` store the examples create; nothing is written into the
repository. No example registers a node it defined or writes a module, so
neither `SELF_DEFINED_MARKERS` nor `WRITES_A_MODULE` owes anything, and both sample-workflow
modules the page imports (`travel_booking`, `travel_booking_defects`) already carry fired ledger
controls in `SAMPLE_WORKFLOW_LEDGER_CONTROLS`. `GUARD_PROLOGUE` is unchanged by this card: the
gebra surface these examples import — `gebra`, `gebra.cli`, `gebra.ir`, `gebra.snapshot`,
`gebra.store` — is already on its list.

`tests/docs/test_cli_reference.py` is the card's **third in-process CLI surface** and the busiest
one: instrumenting `gebra.cli.main` for a whole session counts **72** invocations — the
thirteen-row exit-code battery executed twice (26), the mode matrix (12), the format-acceptance
sweep (9), the smaller-behaviour table (8), the help and version checks (7), the three
report-shape and eligibility tests (7) and the subject-field test (3). It asserts the family
ledger empty before and after **every** test in the module (the TE-05 autouse idiom), which is
what the module's exit-code claims rest on — a run in which a node had executed could not have
produced them. Nothing in the module opens a network connection: every subject is a local
document, every store is under `tmp_path`, and the only read outside the repository tree is of
the delivery repository's frozen catalog, behind a `skipif`.

### DOC-16 — the flagship tutorial, and the whole family on one page

`docs/tutorials/travel-booking-end-to-end.md` adds ten examples and is the first page whose
examples import all **three** travel-booking family modules at once — `travel_booking`,
`travel_booking_defects` and `travel_booking_evolution`, the same three `tests/dod/conftest.py`
imports, which is the card's point: the page shares the acceptance scenario's assets rather than
copying them. All three already re-export the one family ledger under their own names and carry
fired controls in `SAMPLE_WORKFLOW_LEDGER_CONTROLS`, so the DOC-01 trailer's fail-closed sweep
reads each of them and this card owes it nothing new. The page's first transcript prints that
ledger (`bodies run     []`), so a fired body fails the opening example on stdout as well as on
`WA07-LEDGER` — DOC-14's `a-first-snapshot` idiom.

Every subject on every route is an imported family builder; `tests/docs/test_travel_booking_tutorial.py`
pins mechanically that no example authors workflow content of its own (no `StateGraph(`, no
`add_node(`, no `add_edge(`, no `add_conditional_edges(`, no `@gebra.` in any block), so neither
`SELF_DEFINED_MARKERS` nor `WRITES_A_MODULE`
owes anything and there is no page-defined body to arm. The routes themselves are the ordinary
ones, at larger scale: all ten examples reach `gebra.extract` — directly, or through
`gebra.snapshot.snapshot`/`record` — and the one-run summary example performs thirteen
extractions and eight recordings in a single child. The five defect variants are extracted and
verified like any other builder; their twins record into the family ledger, and the strong-form
fresh-interpreter arming for those graphs is `tests/dod/test_dod_guard.py`'s, which this page
uses and does not substitute for. One example drives the **CLI** in process
(`every-breaking-case-classified`: four `gebra diff` invocations), all over stored labels, so
`resolve_import_reference` — the one verb path that imports a user module — is on none of this
page's routes, and no example passes `--call`. Every `.gebra/` store, audit export and
`lineage.json` lands in the child's temporary working directory, never the repository.
`GUARD_PROLOGUE` is unchanged: the gebra surface these examples import — `gebra`, `gebra.audit`,
`gebra.cli`, `gebra.lineage`, `gebra.snapshot`, `gebra.store`, `gebra.verify`,
`gebra.versioning` — is already on its list.

`tests/docs/test_travel_booking_tutorial.py` is the card's second in-process CLI surface: four
`gebra diff` invocations re-rendering the page's four diff reports byte for byte, over
stored labels only. Beyond the CLI it re-derives the page's claims the way the DoD harness does —
a fresh verify run per defect variant, the evolve leg re-run end to end with the recorder's two
refusals asserted by reason, the store's exports and lineage document re-read — and it asserts
the family ledger empty before and after **every** test (the TE-05 autouse idiom), so a run in
which a node had executed could not have produced any of it. Its stores live under pytest tmp
paths; nothing in the module opens a network connection or writes into the repository.

### DOC-17 — the API reference and the architecture overview, and a generator that imports nothing

Two pages and one new tool, and the tool is the part with a WA-07 story. `tools/api_reference.py`
renders `docs/reference/api.md` from the docstrings of the five frozen surfaces, and it reads
them **statically**: `ast.parse` over the files under `src/`, `__all__` resolved by following
`ImportFrom` nodes to the defining module. It imports no gebra package, imports the substrate
neither directly nor transitively, and executes nothing it reads — the strongest form of the
invariant available to a documentation generator, and the reason the reference renders in an
environment where `langgraph` is not installed at all. Its only evaluator is
`ast.literal_eval` over `__all__`'s own list elements, which cannot run code. Its one subprocess
is `ruff format` over a temporary copy of the rendered page, a formatter over Markdown that
reaches no workflow. The generator writes exactly one path **in the repository**,
`docs/reference/api.md`; the only other file it writes is that scratch copy, inside a
`tempfile.TemporaryDirectory()` — on the `--check` route as well as on `--write`.

Three examples run under the DOC-01 harness. `the-public-packages` (architecture) imports the
sixteen public packages and prints `len(__all__)` for each — no workflow object is constructed on
that route at all. `every-name-on-this-page` (the API reference, generated together with its own
expected output) imports the five frozen surfaces and resolves each exported name through
`hasattr`. Only the top-level module has anything to resolve: `src/gebra/__init__.py` is the sole
module-level `__getattr__` in the package, so `hasattr` on the other four is a plain module-dict
lookup. That `__getattr__`'s whole vocabulary is two literal `import` statements — one taken per
access, never `importlib` — and no user code is on either branch.
`the-pipeline-in-one-run` (architecture) is the ordinary extract → verify → snapshot →
`gebra.lineage.compare` route over `tests.sample_workflows.travel_booking` and two stages of
`travel_booking_evolution`, both of which already re-export the one family ledger and carry fired
controls in `SAMPLE_WORKFLOW_LEDGER_CONTROLS`, so the trailer's fail-closed sweep reads them and
this card owes it nothing new. That example prints the ledger as its last line
(`node bodies run: []`), DOC-14's `a-first-snapshot` idiom, so a fired body fails it on stdout as
well as on `WA07-LEDGER`. No example passes `--call`, none reaches `resolve_import_reference`, and
none drives the CLI; the store the pipeline example writes lands in the child's temporary working
directory. `SELF_DEFINED_MARKERS` and `WRITES_A_MODULE` owe nothing — no example on either page
constructs a graph or writes a module.

**`GUARD_PROLOGUE` gains one line, and the reason is worth recording.** `the-public-packages` is
the first example to reach a gebra package the prologue did not name: `gebra.display`. It was
loaded ahead of the arming sweep anyway, because `import gebra.cli` — which the prologue does name
— pulls it at module level (`gebra.cli.app` → `gebra.cli.display` → `gebra.display`). But that is
a *transitive* guarantee, and `gebra.cli` keeps two of its own imports lazy on purpose, so the day
`gebra.display` joined them the sweep would first have seen it **after** arming. `gebra.display`
imports nothing from the substrate today, so no `Runnable` subclass lands behind the sweep either
way; `import gebra.display` is now in `GUARD_PROLOGUE`, which makes the guarantee direct rather
than inherited — the same move DOC-13 made for `gebra.pytest_plugin` and DOC-14 for `gebra.cli`.

`tests/docs/test_architecture_overview.py` spawns child interpreters — the first *bare*
`python -c` children in `tests/docs/`, whose other children are `pytest` and harness invocations —
and that is the point of the test: it runs `import <package>` in a fresh interpreter per public
package and reads the resulting `sys.modules` to check the page's import-closure table in both
directions. Those children import library packages only, construct no workflow object, and assert
on module names; the printed list is read back with `ast.literal_eval`, never `eval`, because this
suite arms `eval` and `compile` as raisers elsewhere. They inherit no guard and need none.
Measured rather than argued, by the WA-07 reviewer: with `StateGraph.compile` and the whole
`Runnable.invoke`/`ainvoke`/`stream`/`astream`/`batch`/`abatch` family armed **before** the
import, importing each of the sixteen trips nothing; no connection is opened (the two substrate
importers construct one socket each — the urllib3 IPv6 capability probe every guarded child in
this index already counts) and `langgraph.pregel.remote` never enters `sys.modules`. Like every
other child in `tests/docs/`, they inherit the parent's environment rather than the DOC-01
harness's allowlist; the measurement above holds with tracing switches and provider keys exported.

One test in that module reaches a **live workflow object**:
`test_the_pipeline_examples_digest_is_the_one_the_agent_has` builds the sentinel-guarded
travel-booking agent and hands it to `gebra.extract()` in process, to re-derive the digest the
pipeline example prints. `build_travel_booking_agent` returns the uncompiled builder, so nothing
on that route compiles. The module carries the TE-05 autouse fixture asserting the family ledger
empty on entry to and exit from **every** test, so the ledger claim is the module's rather than
that one test's. It adds no extraction path — it calls `gebra.extract()` and nothing else — so
§1's machine check owes it nothing. `tests/docs/test_api_reference.py` imports the five frozen
packages and reads Markdown; its one subprocess is `ruff format --check` over the committed page.
Neither module writes into the repository or opens a connection.

### DOC-18 — the install and compatibility guide, and three examples that replace a reader

No file under `src/` is touched by this card, so §1's machine check owes it nothing and no
tripwire is due. `GUARD_PROLOGUE` is unchanged: the page's examples reach `gebra`,
`gebra.extraction` and `gebra.versioning`, all three already named in it.

Seven examples run under the DOC-01 harness, and they divide into three shapes.
`what-the-install-brings` and `the-three-compatibility-classes` reach no workflow object at all —
the first reads `importlib.metadata` for the **gebra** distribution (metadata, not an import: the
substrate is never imported by that route, which is the same reason
`gebra.extraction.compat.read_installed_versions` is allowed to read it inside a guarded run at
all), and the second constructs `SubstrateVersions` values and classifies them.
`checking-your-own-install` calls the real reader over the live install and prints a boolean.
The remaining four import `tests.sample_workflows.travel_booking` or
`travel_booking_evolution` — the first defines the family ledger and the second re-exports it,
and both already carry a fired control in `SAMPLE_WORKFLOW_LEDGER_CONTROLS`, so the trailer's
fail-closed sweep reads them and this card adds no ledger obligation. Three of those four print
the ledger — two as their last line (DOC-14's `a-first-snapshot` idiom) and one mid-transcript —
so a fired body fails them on stdout as well as on `WA07-LEDGER`; `an-out-of-range-substrate`
prints none and rests on `WA07-LEDGER` alone, which the WA-07 reviewer fired a swallowed-body
control at. `SELF_DEFINED_MARKERS` and `WRITES_A_MODULE` both pass the page by: no example
constructs a graph of its own or writes a module, none passes `--call`, none reaches
`resolve_import_reference`, and none drives the CLI.

**Three examples replace `gebra.extraction.compat.read_installed_versions` with a lambda, and
that is worth stating rather than leaving to be noticed.** It is a substitution *toward* a
constant: the real function reads two distributions' `importlib.metadata` entries, and the
replacement returns a `SubstrateVersions` the page names inline. It disarms nothing — no raiser,
no guard, no sweep is touched — and it cannot make anything run, because the value it feeds is
consumed only by `classify_substrate` and by the two message builders. What it does reach is the
ordinary builder-path `gebra.extract()` on the sentinel-guarded travel-booking agent, which
compiles nothing (`build_travel_booking_agent` returns the uncompiled builder) and whose bodies
raise if called. The WA-07 reviewer measured all of that rather than taking it: nine control
probes fired *inside these examples, after the substitution* — four swallowed-body probes across
both fixtures, a socket, a `create_connection`, a `getaddrinfo`, a `StateGraph.compile` and a
`RunnableLambda.invoke` — every one caught; and after each of the seven examples finishes, every
`invoke`/`ainvoke`/`stream`/`astream`/`batch`/`abatch` override in the whole `Runnable` subclass
tree is still the harness's raiser.

**The shape, though, is new on this site, and it now has a rule.** These three are the first
documentation examples anywhere in the tree that assign to an attribute of an imported module.
The targets here are inert, but the *shape* is not: the same statement aimed at
`Runnable.invoke` would replace a raiser the harness installed, and the trailer would then
report a clean run, because the attempts it counts are the ones its own raisers record. The
reviewer demonstrated exactly that. So `tests/docs/test_doc_examples.py` gains a fourth
page-level rule beside `SAMPLE_WORKFLOW_LEDGER_CONTROLS`, `SELF_DEFINED_MARKERS` and
`WRITES_A_MODULE`: an AST scan of every discovered example for an assignment onto an attribute
target, refused unless `ATTRIBUTE_REBINDING_ALLOWED` names that example and that dotted target.
Both directions hold — an entry naming an example that no longer rebinds fails too — and a
control fires the disarm above and asserts what the reviewer found: the guard reports it clean,
which is why the refusal lives at discovery time rather than at run time.

`tests/docs/test_install_and_compatibility.py` hands live workflows to `gebra.extract()` in
process — the travel-booking agent and all eight evolution stages — so it carries the TE-05
autouse fixture asserting the family ledger empty on entry to and exit from **every** test, and a
second autouse fixture that binds the real `read_installed_versions` and clears the memo **both
before and after** every test. Restoring only on teardown would re-install whatever was bound at
setup, so a module that leaked a simulated reader would be preserved by the fixture rather than
caught by it; the real function is captured at import, before any test has run, which is
`tests/extraction/test_compat.py`'s own idiom. Measured across the boundary by the reviewer:
after all of this module's items the real reader is bound, `_cached` is `None`, `_warned` is
`False`, and combined runs in both orders are green. It adds no extraction path: it calls
`gebra.extract()`, `classify_substrate()`, `out_of_range_warning()`, `check_version_once()`,
`reset_version_check_cache()`, the version engine, the honest-claims lint's text-only
`scan()`, and — since GOV-16 — `tools.matrix_constraints.cell_pins`, which parses the extras'
requirement strings (the tool's import closure is `argparse`, `re`, `sys`, `collections.abc`,
`pathlib` and `tomllib`/`tomli`; the `tools` package's own `__init__` imports nothing) — and
nothing else. Its one subprocess is a bare
`python -W error -c "import gebra; …"` child — the second such child in `tests/docs/`, after
`test_architecture_overview.py`'s import-closure children — which imports the library only
(fifteen modules, none of them the substrate), constructs no workflow, and asserts on
`sys.modules`; like those children it inherits the parent's environment rather than the DOC-01
harness's allowlist, which is inert here because that import can reach nothing that would use
it. It needs no guard, and `-W error` is the point of it, since the claim under test is that
importing gebra emits no warning. The module writes nothing into the repository and opens no
connection.

### DOC-19 — the contributor guide, and the first examples to import out of `tools/`

No file under `src/` is touched by this card, so §1's machine check owes it nothing and no
tripwire is due. `GUARD_PROLOGUE` gains exactly one import, for the reason in the next
paragraph but one.

The page's two examples are the first on this site whose *subject* is the build's own process
rather than the package's behaviour, and the consequence is that neither reaches a workflow
object, the substrate, or `gebra` itself. (They are not the first examples to reach no workflow
object — DOC-18's `what-the-install-brings` and `the-three-compatibility-classes` already did.)
`the-dependency-gate` imports `re` and `pathlib`, writes a four-card Markdown board into its
child's temporary working directory, reads it back and applies the readiness rule to it — the
file it writes is a `.md`, not a module, so the trailer's `__file__` sweep finds nothing of the
page's own to sweep, and `WRITES_A_MODULE` misses it on both counts (the hyphen and the
extension) as well as in intent: a `.md` is not importable and this one is only ever read.
`the-provenance-guard` imports `tools.provenance_guard`, whose whole import closure is
`argparse`, `hashlib`, `json`, `os`, `re`, `sys`, `dataclasses`, `pathlib` and `typing` (`os`
joined it at GOV-10, for the link-blind `os.walk` of the guarded trees) — the `tools`
package's own `__init__` is a docstring and imports nothing — and hands it a sandbox tree of two
files. `run_example` opens a fresh `TemporaryDirectory` per example, so the board and the sandbox
never coexist, and every file either example writes (`demo-board.md`, two vendored files, a third
added mid-example, and `manifest.json`) lands in one of those directories and never in the
repository. All four of the harness's earlier derived page-level rules pass the page by: no
example imports a sample workflow (so no `SAMPLE_WORKFLOW_LEDGER_CONTROLS` leg is owed), none
constructs a graph (`SELF_DEFINED_MARKERS` is absent), none writes a module, and none assigns to
an attribute of an imported module.

**The new idiom is the `tools/` import, and it lands with its rule (WA-07's same-change
requirement).** `GUARD_PROLOGUE` arms the whole `Runnable` subclass tree once, at a fixed point,
and the two `langchain_core` imports above that sweep are there precisely so their classes load
*in front* of it. A module imported by an example loads *behind* it — so the day a `tools/`
module grew a substrate import, the `Runnable` subclasses it pulled would carry their own
`invoke` overrides past the raisers, and the trailer would report a clean run because the
attempts it counts are the ones its own raisers record. `tools.provenance_guard` is stdlib-only
today, which makes this latent rather than live; it is named in `GUARD_PROLOGUE` regardless, and
`tests/docs/test_doc_examples.py` gains a **fifth** derived page-level rule beside the four
above: every `tools.` module an example imports must be one the prologue loads first, held in
both directions, plus a third test that imports each named module in a fresh interpreter and
asserts it pulls no `langgraph`, `langchain_core` or `gebra` — so the closure claimed a paragraph
ago is checked rather than asserted.

**What the clean run establishes, and what it does not.** Both examples finish with
`WA07-ATTEMPTS`, `WA07-LEDGER` and `WA07-UNLEDGERED` empty — but only the first of those three is
live here. Neither example loads a ledger-bearing module, so the swept set in these children is
`__main__` alone, which the trailer exempts by design; the last two marks are empty by
construction and carry no information for this page. The load-bearing legs are `WA07-ATTEMPTS`,
the trailer being reached at all, the return code, and the stdout comparison against the page.
That is adequate because there is no node here to execute — and the ledger leg was still
exercised, from the probe side, below.

**Fourteen control probes fired inside these two examples — seven each, after the page's own
code — and twelve were caught.** A socket, a `create_connection`, a `getaddrinfo`, a
`StateGraph.compile` on a graph the probe builds, and a `RunnableLambda.invoke` all raise; so do
two swallowed-body probes that import `tests.sample_workflows.travel_booking` and call
`book_flight` and `route_booking` inside a bare `except BaseException` — those two are what make
the ledger leg a measured claim rather than a vacuous one, since importing the fixture is what
puts a ledger in the swept set. The two not caught are one probe run against each example: the
attribute-rebinding disarm, which replaces an armed `RunnableLambda.invoke` and then calls it.
That is the *known* finding DOC-18 recorded — the trailer cannot see a raiser it did not install
— and it is exactly why the refusal is a discovery-time AST rule rather than a run-time check.
Neither of this page's examples has an attribute assignment target, so both are inside that rule
rather than relying on the trailer to catch one.

`tests/docs/test_contributor_guide.py` is text-and-tooling only: it reads Markdown, YAML and
Python source, and imports three stdlib-only tooling modules for the surfaces it reconciles the
page against. From `tools.golden_guard` it takes `GOLDEN_PATHS`, `TRAILER_KEY` and `well_formed`
and nothing else — that module imports `subprocess` and defines `_git`, but every call site is
inside a function this module does not import, and nothing at its import time runs one.
`tools.honest_claims_lint` and `tools.provenance_guard` are stdlib-only outright. The module does
not import `gebra`, construct a workflow, execute an example, or spawn a process, so it needs
neither a guarded child nor the TE-05 family-ledger fixture, and it opens no connection.

### VAL-14 — the `dynamic` edge's validator semantics, and one more read of the live router

`tests/verify/test_dynamic_edges.py` is data-only: every document is built from the IR models
through the JSON-mode ingestion path and read by the validators; there is no node body to run,
no extraction, no model, no socket. The one test in it that touches a store
(`test_verify_and_the_store_both_key_on_the_construct_not_the_stamp`) hands the recorder a
hand-built extraction envelope, exactly as `tests/test_dynamic_document_seam.py` does, so no
extraction runs there either.

`tests/test_dynamic_document_seam.py` gains a second test that reaches a live object,
`test_verify_reaches_a_verdict_over_the_live_map_reduce_workflow`: it calls `gebra.extract()` on
`sentinel_routing.build_dynamic_send_hinted_graph()` — the same builder, the same shipped entry
point and no new extraction path — and hands the resulting *document* to `verify()`, which reads
serialized IR and nothing else. The file's autouse fixture clears and asserts **two** ledgers
after it: `sentinel_routing.TRIPPED`, which covers the router (`route_send_list` records before
raising), and `sentinel_graph.TRIPPED`, which covers the two node bodies (`sentinel_graph.raiser`
raises `SentinelExecutedError`, whose `__init__` appends before the raise). The second ledger
was added at this card's never-invokes pre-review, which found the file — and the SD-12 paragraph
above, since corrected — describing the node bodies as raising "without recording"; they record,
into a ledger the file had not been reading. The guarded child that holds the same builder in a
fresh interpreter is unchanged: `tests/extraction/test_routing.py`'s run over `ROUTING_BUILDERS`,
of which `dynamic_send_hinted` is a pinned member. The validators' own hermeticity is unchanged in
kind and re-observed: `tests/verify/test_run.py`'s guarded child runs `verify()` over the corpus
with the substrate, the HTTP and LLM clients and `networkx` absent from the import closure, and
`tests/verify/test_graph.py`'s source-level check still finds no graph library in the shared model,
which is the module the `dynamic` branch landed in.

### VAL-15 — the containment convention, and a documentation example that reads a committed golden

`tests/verify/test_containment.py` is data-only in the same sense as the VAL-14 file above:
every document is a hand-built `WorkflowIR` through the JSON-mode ingestion path, one of the two
committed extractor-conformance goldens
(`tests/extraction/golden/conformance/lcel-{composite,tool-bound}.canonical.json`) read as text
and validated — never re-extracted — or a vendored property-fixture document loaded through
`gebra.testing`'s YAML loaders (`load_corpus` for the partition sweep, `load_fixture` for the
`negative-04` control); there is no node body to run, no extraction, no model, no socket. The containment split itself (`GraphModel.contained_nodes`) is a string split over ids the
IR grammar already validated, and the P-01/P-04 changes are set operations over it. No extraction
path is added, so INTROSPECTION-SPEC §1 rule 4 owes no new tripwire. The one new documentation
example (`docs/validators/p01-graph-well-formed.md`, `a-contained-node-is-answered-by-its-root`)
reads the same `lcel-composite` golden through `gebra.ir.load_json` and runs
`run_property`/`verify` over it under the harness guard — the guarded child in which compiling a
graph, invoking a runnable, resolving a hostname or opening a connection all raise — and its
ledger sweep has nothing to sweep, because the example imports no sample-workflow module and
writes none. The two new rendering variants (`tests/report/variants.py`, `contained-fragment*`)
are stubbed reports over a hand-built document, as every other variant is.

### SD-13 — the `dynamic` edge in the topology diff, and the four declines lifted

The diff-side change is data over data: `gebra.diff.graph.topology_graph` records a `dynamic`
edge's `condition` on its source vertex instead of raising, `gebra.diff.topology._collect` reads
it back into an `EdgeRef` with no target, and the recorder, the freshness check, the pytest gate
and the two CLI verbs stop catching an exception that is no longer raised. No module under
`src/gebra/diff/`, `src/gebra/snapshot/`, `src/gebra/audit/` or `src/gebra/pytest_plugin.py`
gained a module in its import closure (the two new names — `DynamicEdge` in `graph.py`,
`IR_VERSIONS`/`lowest_ir_version` in `topology.py` — come from `gebra.ir`, already resident), a
socket, a subprocess or a call into user code; the one new refusal (`resolve_subject`'s stamp
floor) is an integer comparison over `IR_VERSIONS`. No extraction path is added, so
INTROSPECTION-SPEC §1 rule 4 owes no new tripwire.

`tests/test_dynamic_document_seam.py` is rewritten to state the lift and keeps exactly the two
live-object tests the SD-12 and VAL-14 paragraphs above account for —
`test_snapshot_records_a_live_map_reduce_workflow` (the renamed SD-12 test: `gebra.snapshot()` over
`sentinel_routing.build_dynamic_send_hinted_graph()`, the same shipped entry point and no new
path, now asserting a recording rather than a decline) and
`test_verify_reaches_a_verdict_over_the_live_map_reduce_workflow` (unchanged) — under the same
autouse fixture, which still clears and asserts both ledgers (`sentinel_routing.TRIPPED` for the
router, `sentinel_graph.TRIPPED` for the two node bodies). Every other document in the file, in
`tests/diff/`, in `tests/snapshot/test_engine.py` and in the two CLI verb tests is a hand-built
`WorkflowIR`, and the file's `pytester` sessions remain in-process. The new hypothesis property in
`tests/diff/test_workflow.py` draws documents from `gebra.testing.strategies.workflow_irs` and adds
a `dynamic` edge through the model constructor — generated data, nothing to run. The one new
documentation example (`docs/guides/snapshot-diff-and-evolution.md`,
`a-router-with-no-declared-targets`) builds two `WorkflowIR` documents with the model constructors,
writes them with `gebra.ir.write_ir` and runs `gebra diff` over the files under the harness guard;
it imports no sample-workflow module, so its ledger sweep has nothing to sweep.

The ratification close-out (PD-059 D7b as amended) adds no path either. `tests/audit/test_freshness.py`
gains the fourth freshness state over hand-built `WorkflowIR` twins (`tests/versioning/workflows.restamped`,
the constructor over the same fields); `tests/audit/test_freshness_gate.py` gains one more
in-process `pytester` session whose inner file extracts the sentinel-guarded travel-booking agent
through the shipped `gebra.extract()` — the same builder and the same entry point the file's other
sessions already use, under the same autouse ledger assertion — and re-stamps the *document*
through the constructor; `tests/cli/test_diff_verb.py` gains two stamp-only rows over hand-built
documents and a hand-assembled store (`SnapshotStore.write`). The library side of the close-out —
`DiffAnchor.ir_version`, `WorkflowDiff.stamp_only`, `Freshness.RESTAMPED`, the `gebra diff` stamp
line and the gate's footer — is data and strings; no module gained anything in its import closure.

PD-059's second-pass ratification adds two dispositions and no path. In the plugin, a restamped
item now passes and issues `GebraFreshnessWarning` through the item's own `warn` (a `UserWarning`
subclass defined in the plugin; `warnings` is the standard library, and the plugin's `pytest` +
stdlib module-scope closure claim is unchanged — `tests/plugin/test_hermeticity.py`); the footer
reads `FreshnessOutcome.working_stamp_is_higher` (a property over the outcome's own two stamps
and `gebra.ir.IR_VERSIONS` — an index comparison; its one function-local import, `gebra.ir`, is
already resident in the audit closure). In `gebra.cli.diff`, the coverage-defect residue is refused on stderr at exit 2 before
rendering. `tests/audit/test_freshness_gate.py` gains two more in-process `pytester` sessions —
the stored-higher direction, and a `-W error` promotion of the working-higher one (round 2's
session, re-asserted as a pass with a warning) — over the same sentinel-guarded builder and the
same shipped `gebra.extract()`; the stored-higher fixture records the re-stamped *document*
through `record_document` (no extraction runs on that path beyond the one `extract()` read in
the helper the test body calls, under the file's autouse `tb.TRIPPED` assertion); the
`gebra.audit` guarded child reads the restamped answer's `summary()` too, so the direction code
runs under the guard;
`tests/cli/test_diff_verb.py`'s residue row monkeypatches the verb's `workflow_diff` name to
return a hand-built `WorkflowDiff` — nothing is constructed or run beyond the two hand-written
documents the fixture already holds.

### CLI-11 — the headless router edge on the page, and the fifth decline lifted

The emitter-side change is string assembly over data. `gebra.display.mermaid` stops calling the
1.0-vocabulary decline helper and instead counts `DynamicEdge` instances per `from` string, marks
the source's label and emits a `subgraph` of note lines; `gebra.cli.display` stops catching an
exception no longer raised. Nothing enters `gebra.display`'s import closure (`DynamicEdge` comes
from `gebra.ir`, already resident), no socket, no subprocess, no call into user code, and the one
newly-reachable call — `build_graph_model(ir, carry_unresolved_references=True)` — is the same
pure model walk the emitter already made for every ir 1.0 document. **No extraction path is
added, so INTROSPECTION-SPEC §1 rule 4 owes no new tripwire and CLI-SPEC §0.5's table gains no
row**; `display` still has no live-target mode at all, and an import-shaped target is still a
usage error decided by grammar before resolution (the CLI-06 paragraph in §4 above states that
posture and is unchanged by this card).

`tests/test_dynamic_document_seam.py` is rewritten again, and keeps exactly the two live-object
tests the SD-12, VAL-14 and SD-13 paragraphs above account for, under the same autouse fixture
asserting both ledgers: the test that replaced `…the_one_consumer_that_still_declines` builds its
document with the IR model constructors and adds one `render_mermaid` call, which reaches no live
object. Every other new test — `tests/display/`, `tests/cli/test_display_verb.py`,
`tests/cli/test_integration_matrix.py`'s 1.1 row, `tests/docs/test_diagram_style_guide.py` — takes
its subject through `load_json`/the constructors; none imports a sample workflow. The one new
documentation example (`docs/reference/cli.md`, `displaying-a-dynamic-router`) builds a
`WorkflowIR` with the model constructors, writes it with `gebra.ir.write_ir` and runs `gebra
display` over the file under the harness guard, importing no sample-workflow module, so its
ledger sweep has nothing to sweep.

One tripwire is **strengthened** rather than merely preserved: the substrate-blocked guarded
child in `tests/cli/test_never_invokes.py` gains a fourth display leg over a hand-written ir 1.1
document, so the code this card newly makes reachable — the dispatch notes and their subgraph —
completes with `langgraph` unimportable as an *observation* rather than as an inference from the
import closure (the never-invokes pre-review's recommendation, taken in the same change).

### REL-05 — the HTML wrapper, and a second display format that runs nothing

The emitter-side change is string assembly over the text `render_mermaid` already produces:
`gebra.display.html` calls it, HTML-escapes the text for a `<noscript>` block, serializes it as
one JSON string literal (`json.dumps`, every `<` written as its JSON escape `\u003c`) and joins fixed lines
around both — the standard library's `html` and `json` and nothing else enter `gebra.display`'s
import closure; no socket, no subprocess, no call into user code. The one script on the page is
*text*: it runs in a browser that opens the file, never in gebra, and the pinned mermaid release
it names is fetched by that browser, never by this package. `gebra.cli.display` selects the
wrapper on `--format html` and changes nothing else — the same resolution, the same overlay
checks, the same exit codes. **No extraction path is added and no input mode: the format selects
a wrapper**, so INTROSPECTION-SPEC §1 rule 4 owes no new tripwire and CLI-SPEC §0.5's table gains
no row; `display` still has no live-target mode, and an import-shaped target is still a usage
error decided by grammar before resolution (the CLI-06 paragraph in §4 above, unchanged).

Every new test takes its subject through the corpus loaders or the IR constructors:
`tests/display/test_html.py` over `tests/display/pages.py` (an `html.parser` walk — reading
text, executing nothing), and the `--format html` cases in `tests/cli/test_display_verb.py` with
their two goldens. The one new documentation example (`docs/reference/cli.md`,
`displaying-an-html-page`) extracts the travel-booking fixture exactly as the section's existing
example does — the fixture whose ledger control the harness already fires — writes the IR, runs
`gebra display --format html -o` under the harness guard and reads the file back with `re` and
`json`; it opens no browser. The substrate-blocked guarded child in
`tests/cli/test_never_invokes.py` gains two `html` legs, plain and overlaid, so the wrapper is
*observed* to emit with `langgraph` unimportable rather than inferred to from the import closure.

### REL-06 — three example scenarios, a discovered ledger sweep, and a page that runs a file

`examples/scenarios/` adds three more *consumers* of the plugin's own `gebra.extract()` call —
every path of which has a row in §1 — and **no extraction path**: `research_loop`,
`support_triage` and `pipeline_replay` are builder-level `StateGraph` definitions with declared
contracts, one seeded defect each (P-02, P-04, P-08 — none of them `ci_gate`'s P-06), and a
`test_verdict.py` that verifies the seeded graph through `gebra_workflow`/`gebra_verification`
and marks only the fixed variant. Every node body and router in the three `workflow.py` files
is a one-line `_trip(label)` — record into the module's own `TRIPPED`, then raise a
`BaseException` subclass — the travel-booking family's discipline with a per-scenario ledger
instead of a shared one. `examples/conftest.py` now sweeps those ledgers **by discovery rather
than by list**: every `scenarios/*/workflow.py` is imported at collection and asked for its
`TRIPPED`, a scenario keeping none is refused at import (a `TypeError` — the harness's own
fail-closed rule brought to the pytest path, fired by
`test_the_conftest_refuses_a_scenario_that_keeps_no_ledger` over a stub module registered under
the name the conftest imports), and the autouse fixture asserts every ledger, the family's and
each scenario's, empty on entry to and exit from every example test. The suite is
outside `testpaths` like `ci_gate/` and is reached by path: the `pip-editable` job's new step
(`python -m pytest examples/scenarios -q`) and `tests/docs/test_use_cases.py`'s child sessions.

`docs/guides/use-cases.md` is the first page to reproduce a *file* as an executed example: each
`workflow.py` is a `gebra:example` block byte-equal to the file, so under the DOC-01 harness it
runs as `__main__` — its `if __name__ == "__main__": main()` extracts, verifies, prints the
verdict, and asserts and prints its own ledger — and the trailer's `__main__` sweep reads that
ledger by name (the block's `add_node(` calls make `SELF_DEFINED_MARKERS` owe one, and each file
carries `TRIPPED.append(`). The three fix blocks import `examples.scenarios.<slug>.workflow`
instead, which the trailer sweeps under **none** of its three module kinds — not a sample
workflow, not `__main__`, not written into the child's cwd — so each block asserts and prints
`workflow.TRIPPED == []` itself into its pinned output; the guard was deliberately not extended
(the card's ruling), and `tests/docs/test_use_cases.py` records the gap as an observation: a
body tripped *after* a fix block's own assertion leaves the trailer's verdict clean, which is
exactly why the assertion is the block's own. That obligation is a page-level rule rather than
this page's habit: `tests/docs/test_doc_examples.py`'s sixth derived rule
(`scenario_import_rule`) holds every example importing `examples.` to an own-ledger assertion
whose printed-ledger line is the block's last statement — the print reads the live list, so a
body tripped anywhere before it changes stdout and fails the page — the pre-review's
recommendation, taken in the same change. Card REL-09 closed the two `low` notes the pre-tag
never-invokes review left on it. The rule no longer reads import lines with one regex: the
modules a block imports are read off Python's own parse of it (`ast.Import`, `ast.ImportFrom`
and an `import_module("…")` string argument), so `from examples import scenarios`, a bare
`import examples` and `import_module("examples…")` no longer escape it fail-open, and neither
do the spacing, indentation and line-continuation shapes a per-line pattern turns on. Beside
that reader, every `examples.scenarios.<name>` a block writes out must be accounted for by a
module the block really imports — answered per name, so one recognised import cannot cover an
unrecognised second — and the ledger obligation is counted per imported module rather than per
block, so a block naming two scenarios owes two ledger assertions and a last-statement print
that reads both, whether it imports them in two statements or in one. What the rule counts is
distinct ledger names rather than the identity of each imported module's own list: strictly
narrower than the single substring it replaces, and recorded on the card as the edge it leaves.
`tests/docs/test_use_cases.py` fires each half — every read form refused without its ledger and
accepted with it, a form the reader does not know refused even when it holds one, a block whose
second scenario is reached by such a form refused and its unaccounted scenario named, and a
two-module block refused until the second ledger is both asserted and printed. The same module
fires the controls both paths
rest on: a scenario body called inside a swallowed `try` fails the page example (before
`main()`, the file's own assertion exits 1; after it, `WA07-LEDGER` names `__main__:<body>`)
and fails the pytest path through the conftest sweep (a scratch test run with
`-p examples.conftest` errors at teardown naming the scenario and the body), and every body of
every scenario is called once and shown to record and raise. Nothing in the scenarios, the page
or the tests compiles a graph, invokes a runnable, calls a model or opens a connection.

### EX-27 — enum routing labels, non-string targets, and the routing mappings read unbound

No extraction path is added — `builder.py` and `routing.py` keep their §1 rows — but the reads
on four of their routes change, and each change lands with fixtures that would record a
regression (DEC-38, as INTROSPECTION-SPEC §6 now states it). **The label.**
`routing.spell_routing_label` replaces `_path_map_label`'s `isinstance(label, str)`, which read
`__class__` through the label's own attribute access, with `issubclass(type(label), str)`; a
plain `Enum` member is then read through `type`'s and `enum.Enum`'s own descriptors (the MRO,
each class namespace through its proxy's `items`, the member's instance dictionary through
`dict.items`), with `type(key) is str` tested before the one comparison. **The target.**
`builder._routing_target` runs at each of the three target-reading sites — router, node routing
declaration, conditional entry — before `== END`, the reserved-segment test or node-id escaping:
a non-`str` target is refused, a `str` one is projected through `"".join((target,))`. **The
mappings.** `BranchSpec.ends` and `StateNodeSpec.ends` are read through
`issubclass(type(ends), dict)` and `dict.items(ends)`, or the built-in `tuple`/`list`/`set`/
`frozenset` type's own `__iter__`, never a truthiness test, a `len` or a bound method; any other
container is warned and not read. **The codomain.** `routing._literal_arguments` makes a
`Literal`'s arguments leaves of the walk, so `typing.get_origin`/`get_args` never run on a
`Literal` argument; the walk over the rest of a hint — `Annotated` metadata included — is
unchanged here.

The fixtures live in `tests/sample_workflows/sentinel_graph.py` and record into its `LABEL_READS`
ledger rather than raising (a raise inside the hint reader is degraded to "no hint" and
swallowed): `RecordingDecision`, `IntDecision` and `IntValuedDecision` record every
`__getattribute__` call; `RecordingMemberDict` the read methods it overrides on a member
dictionary a mixin `__new__` planted; `RecordingEnds` and `RecordingMapping` the read methods
of a routing mapping, a `dict` subclass and a mapping that is not a `dict`; `RecordingTuple`,
`RecordingList`, `RecordingSet` and `RecordingFrozenset` their container methods (`__iter__`,
`__len__`, `__bool__`, `__contains__` and, for the two sequences, `__getitem__`);
`RecordingName` the hash, comparisons and renderings (`repr`, `str`, `format`) of a `str`-subclass target; `_LabelString` and
`_ArmedValue` the renderings, hash and comparison of a refused stored value. `AgentDecision`
raises `SentinelExecutedError` from `__str__`, `__repr__`, `__format__` and its class-body
`name`/`value`. Seven new `EXTRACTABLE_BUILDERS` and eleven new `REFUSED_BUILDERS` (one
non-string target per site among them) join `test_builder.py`'s guarded child, which clears
`LABEL_READS` after building and asserts it and `TRIPPED` empty after extracting every shape;
two armed controls in the same child (`label-ledger`, `enum-rendering`) show the ledger records
and the rendering raises, and `test_every_recorder_the_label_fixtures_use_does_record` fires
every recording hook above in-process. `test_routing.py`'s dispatch table runs the read over
DEC-38 §5's measured shapes — a hostile metaclass, a `str`-subclass `_value_` key planted in a
member's dictionary and in a mixin's namespace, an MRO-shadowed `_value_`, `__slots__ = ()`,
aliases — asserting zero hooks on each, beside armed controls for the barred reads it names
(`isinstance`, `.value`, `.name`, the base `value` getter, a bound `items`/`list`/`in` on a planted
dictionary, a hashing probe of a planted key, `str()` and the shadowing `name` on
`AgentDecision`, the metaclass's three hooks).

Three residues are stated rather than hidden. (1) A router hint written as a string is
evaluated by `typing.get_type_hints()` (§1 rule 3), which reads `__class__` on each `Literal`
value and hashes each member through `_name_`; the string-annotation twin records those reads in
the separate `EVALUATED_READS` ledger, and `test_builder.py` asserts extraction makes exactly
the reads one `get_type_hints()` call makes in the same typing-cache state — and none on the
resolved twin. (2) On a **compiled** graph whose `destinations=` dict holds an enum member as a
label, extraction now succeeds where it used to stop at a raw `TypeError`. The compiled-level
cross-check's `get_graph()` drawing — LangGraph's own code — would hash the member (reads of
`_name_` through the member's attribute access, all inside `langgraph/pregel/_draw.py`): the
substrate-side route DEC-38 §3.10 records outside A1-D19's six pinned drawing routes. This card
left it unchanged; EX-28 closed gebra's half of it — the gate declines that drawing, so an
extraction makes none of those reads, and a test pins them as the substrate's own by calling
the declined drawing directly (its entry below, with `DrawnDecision`, the compiled fixture that
carries an enum label value). The armed `AgentDecision` is never compiled: the substrate calls
`str()` on every branch label at `compile()`. (3) Naming a
type goes through `gebra.naming.type_identity`, which on these routes names the label's type and
a refused target's type in a refusal message, and a container's type in the
`routing-declaration-unreadable` warning and in the set refusal; every boundary refusal uses it,
and the label dispatch itself names no type. **Closed by EX-30.** Until then the helper read
`__module__` through `type`'s own descriptor — a hashing lookup in that class's namespace, where
a planted `str`-subclass `__module__` key's comparison ran — and used the names it found as they
were, so a `str`-subclass `__module__` had its `partition` and `__format__` run, a `__module__`
that is no string its `__class__` read by `isinstance`, and a `str`-subclass `__qualname__` its
`__format__` (PD-076 item 2). It now reads the qualified name from the type's slot and, for a
Python-defined class, the module by iterating the class's namespace through its proxy's `items`
with an exact-`str` key test (DEC-38 §3.2's read; a built-in type's module comes from its C-level
name), tests each value by its type, and uses it only as a `str.__str__` copy. The fixtures:
`sentinel_runtime.HOSTILE_NAMED`'s four classes — a `str`-subclass `__module__` and a
`str`-subclass `__qualname__` (`RecordingText`), a `__module__` that is no string
(`_ModuleObject`, every attribute read of it recording) and a planted key that hashes as
`__module__` (`_PlantedModuleKey`) — and, in `tests/extraction/test_message_paths.py`,
`SpelledModuleKey`, whose namespace holds its `__module__` only under a recording `str`-subclass
key spelled `__module__`, `ModuleIsADotlessString`, whose `str`-subclass module `partition` hands
back unsplit, `ModuleClaimsStr`, whose `__module__` is no string but has a recording `__class__`
that answers `str`, `QualnameAnswersOtherwise` and `ModuleAnswersOtherwise`, whose `str`-subclass
names' own renderings, `partition` and `replace` record and answer otherwise than what they store,
and `MetaNamed`, whose metaclass records every attribute read of the class and its renderings.
Each is named by `type_identity`, `naming.class_identity` and
`naming.digest_type_identity` with zero recorded calls
(`test_a_hostile_types_name_is_read_with_nothing_of_it_run`), and each shape's barred read is
shown to record on it by an armed control
(`test_each_hostile_shape_runs_the_authors_code_on_the_read_it_bars`) — for `MetaNamed` an
attribute read through its metaclass, which the helper never made; run against the helper as it
was before EX-30, the first test is red for every shape but `MetaNamed`. For a class whose
namespace keys are all exact strings and whose two names are exact strings, the digest reading
keeps the spelling, and the message reading keeps it wherever it encodes
(`test_every_class_with_plain_names_keeps_its_spelling_in_both_readings`, over every such class
reachable in the test process); a class whose namespace holds its `__module__` only under a
`str`-subclass key, or whose `__module__` is no string but whose `__class__` answers `str`, is
named with an empty package, and a name whose own methods answer otherwise by what it stores.
§4's EX-30 entry gives the lone-surrogate half and the names.

### VAL-16 — the catalog charter's registry mechanics, and two children that land a property

No extraction path is added, and nothing under `src/gebra/extraction/`, `annotations/` or
`snapshot/` changes. Two non-extraction WA-07 paths move. **The harness.**
`gebra.testing.harness` now keys its deferral on the registry row's scope
(`Obligation.deferred`, a read of `gebra.verify.property_entry`) rather than on membership of the
wedge five, so a property whose row is `catalog` has its obligations compared by whatever
validator the registry holds for it. None ships today; one that lands registers when
`gebra.verify` is imported, so it falls inside `tests/testing/test_hermeticity.py`'s guarded
`run_corpus` run and its static scans with no edit here. **The tests' synthetic
registrations.** `tests/_registry.py` moves one registry row to `catalog` for a test and registers
a throwaway validator — `passing_validator` or `failing_validator`, each a local function that
reads `ir.nodes[0].id` and returns a fixed report — and restores both on exit; every caller
(`tests/verify/test_registry.py`, `tests/verify/test_run.py`, `tests/testing/test_golden_harness.py`,
`tests/testing/test_corpus_green.py`) hands it a validated `WorkflowIR` and nothing else.

Two `runpytest_subprocess` legs join `tests/plugin/test_gating.py`:
`test_a_property_that_lands_gets_an_item_and_gates_from_its_landing_release` and
`test_a_property_that_lands_can_be_selected`. Each child runs `_SYNTHETIC_P07_CONFTEST`, which
imports only `sys`, `pytest`, `gebra.verify` and `tests._registry`, moves P-07's row to `catalog`
and registers `failing_validator`'s local function, and then runs a plugin session whose target
is a literal `WorkflowIR` — `resolve_ir`'s fixture-only branch, which returns before `extract`
and reaches no substrate. Each child is a different process the parent's autouse ledger cannot
speak for, and needs no cover: it constructs no workflow object of any kind. Five executed
documentation pages (`docs/guides/snapshot-diff-and-evolution.md`, `docs/reference/cli.md`,
`docs/tutorials/travel-booking-end-to-end.md`, and the counts on `docs/reference/architecture.md`)
had their output blocks recaptured from real runs under `tools/docs_examples.py`'s guard; no code
block changed, and `docs/reference/api.md` is regenerated from docstrings by a generator that
imports nothing it documents.

### VAL-29 — the deferred marker's copy and pointer, and seven recaptured transcripts

No extraction path is added, and nothing under `src/gebra/extraction/`, `annotations/` or
`snapshot/` changes. One non-extraction WA-07 path moves, in its text only:
`gebra.testing.harness.run_obligation`'s deferral outcome states `DEFERRED_READING`'s new value
and names the property's catalog section. That branch reads the obligation's registry row
(`property_entry`), builds the reason and returns before `expected_for` or `validator_for` is
reached, so a deferred obligation looks up and runs no validator. One test module joins:
`tests/testing/test_marker_copy_discipline.py` loads the vendored corpus (`load_corpus`), plans
each fixture (`plan_fixture`) and calls `run_obligation` only on the obligations whose property
is deferred — never `run_corpus`, which runs the registered validators; the three calls are a
strict subset of the `run_corpus` run `tests/testing/test_hermeticity.py` already guards in a
child process. It also reads `not_implemented(slug).detail` for the thirteen rows: a registry
read, string building and the construction of a `NotImplementedMarker`, the library's own strict
envelope model, which declares no validator of its own, so its pydantic validation reaches no
user code. The plugin's `--gebra-select` refusal now builds each refused slug's reason through
the same `not_implemented` call, imported from `gebra.verify` where the refusal imported
`property_entry` before, at `pytest_configure`, with no workflow object in reach. One plugin
test joins `tests/plugin/test_gating.py`,
`test_the_select_refusal_states_each_deferred_reason_once`: an in-process `pytester` session
whose target file holds a literal `WorkflowIR`, refused with a usage error at configure time
(`pytest_configure` parses the flags), before anything is collected. Three executed
documentation pages (`docs/guides/snapshot-diff-and-evolution.md`, `docs/reference/cli.md`,
`docs/tutorials/travel-booking-end-to-end.md`) had seven output blocks recaptured from real runs
under `tools/docs_examples.py`'s guard; no code block changed, and `docs/reference/api.md` is
regenerated from docstrings by a generator that imports nothing it documents.

### EX-20 — the subgraph disclosure, and the ruled `isinstance` on a node's bound object

No extraction module gains a §1 row: `disclosures.py` is data-only — it builds
`subgraph-read-as-one-node` records from node ids — and the two reads behind the record sit on
`builder.py` and `compiled.py`, whose rows now also name this card's guarded child (DEC-36, as
INTROSPECTION-SPEC §3 row (iv), §4.1 and §8 state it for 1.0/1.1 output). **The direct-mount
read.** `builder._mounts_compiled_graph` is the check DEC-36 §3.6 rules and A1-D36 measured,
`isinstance(runnable, langgraph.pregel.Pregel)`, applied to a node's `StateNodeSpec.runnable` —
the member the contract and digest walks already read. Of the object itself it reads one
attribute, `__class__`, and calls nothing beyond that attribute access. Its residual, measured
here rather than narrated and pinned part by part in `tests/extraction/test_disclosures.py`:
(1) the part INTROSPECTION-SPEC §3 row (iv) names for every `isinstance` on a bound object —
`__class__` is read through the object's own attribute access whenever the object's type is not
exactly `Pregel` (every miss, and every hit through a subclass, which every stock compiled graph
is), so an author's `__getattribute__` or `__class__` property runs for that one name; (2) a part
§3 row (iv) does not name — `Pregel` being an `abc` class, a check of a type its caches do not
hold (the type's first check, and again after any `ABCMeta.register` call anywhere in the
process) can run author code outside the object: `__subclasscheck__` on the metaclass, and
`__subclasshook__`, of any class in `Pregel`'s subclass tree or registered with
`Pregel.register`, and — since those caches hash and compare the object's type — `__hash__` and
`__eq__` on that type's metaclass (pinned: the hooks, the cache, its clearing by a registration,
and `__hash__`; measured on CPython 3.13.3, not pinned: `__eq__` on the type's next check). The
contract walk's `isinstance` tests against the `abc` classes it names carry the same residual, and
run first; the question whether §3 row (iv) should name the second part is filed with PD-074 for
the next R-06 record. The read runs on the builder path and, through it, on the builder-primary
compiled path. **The getter.** `compiled._discover_subgraphs`
calls `get_subgraphs()` exactly as before (EX-05's read: the substrate hands back lists it
computed at compile time); its result now also feeds the record, and a getter that is missing or
raised is reported as no read rather than an empty one. The compiled-only path discloses the
getter's set and nothing else. `dispatch.extract`'s out-of-range rebuild carries the records
through.

The fixtures live in `tests/sample_workflows/sentinel_subgraphs.py`: a compiled child mounted
directly or reached from inside a node body (a closure that fires its sentinel through a call
before the line that reaches the child), each with and without `checkpointer=False`; two direct
mounts whose names order differently by code point and by UTF-16 code unit; a builderless
`Pregel` whose node binds a child, with its `checkpointer=False` twin; `ArmedPregel`, a compiled
graph mounted directly in an uncompiled builder whose every attribute read records into
`MOUNT_READS` and whose `invoke`, `stream`, `get_graph` and `get_subgraphs` raise; and
`ClassLiar`, an object whose `__class__` property claims `Pregel` and whose every read records.
Every parent, closure, child and Pregel-step body raises `SentinelExecutedError`, which records
into `sentinel_graph.TRIPPED` as it is built, and `test_every_body_in_the_subgraph_fixtures_is_armed`
calls each of them. `tests/extraction/test_disclosures.py` carries the guarded child: every shape
on every path it has — builder, compiled, compiled-only, and the armed mount on the builder path —
in a fresh interpreter where name resolution, socket construction, `StateGraph.compile`,
`Runnable.invoke` (`ChannelWrite` allow-listed and counted: the compiled path's cross-check
drawing runs it, as `test_compiled.py` records), `Pregel.invoke` and `Pregel.stream` raise. The
child asserts the number of records it saw, `TRIPPED` empty, no `INTERIOR_SURFACES` name in
`MOUNT_READS` (the armed mount holds no builder, so EX-21 leaves it unexpanded), and
`langgraph.pregel.remote` absent from `sys.modules`, the last three in one
`_claims()` function; twelve armed controls run after its claim — nine that trip each raiser and
the base `Runnable.invoke` backstop, and three that seed a ledger or module event and re-run
`_claims()` itself. In process, the residual is pinned: the read on the armed mount records
exactly `__class__`; on `ClassLiar` it records `__class__` and runs the property, and believes
it; and classes the test defines for itself show the `abc` part — a `Pregel` subclass's
`__subclasshook__` and a registered class's metaclass `__subclasscheck__` run for a type never
checked before, not on its repeat, again after an unrelated `register`, and a type's metaclass
`__hash__` runs at its first check.

One more residue is stated rather than hidden. Extracting the armed mount records reads of it
beyond the direct-mount read's `__class__` that this card does not make and does not change — the
reads every node's bound object receives on the builder path, measured when this card landed on
CPython 3.13.3 with pydantic 2.13.4, langgraph 1.2.10 and langchain-core 1.5.3: `__class__`, by
the `isinstance` tests of the contract walk (`contracts.py`) and of the digest dispatch
(`digests.py`); `__wrapped__`, `func`, `afunc`, `coroutine` and `bound`, the wrapper members the
contract walk follows; and `__dict__`, read by `annotations/contract.py` to find a carried
contract. Each is an attribute read through the object's own attribute access, so a
`__getattribute__` of the author's runs for it; none is an interior surface of the mounted graph,
and none runs it. (A mount that holds a builder is expanded since EX-21, whose entry lists what
that reads of it.) The list depends on the environment: INTROSPECTION-SPEC §2 row 3 (A1-D40)
records that under pydantic 2.11, inside the declared range, an `isinstance` against a
pydantic-model base also reads `__pydantic_decorators__` — not measured here, and the test pins
only that no interior surface is read. Two executed documentation pages had their output
recaptured from real runs under `tools/docs_examples.py`'s guard —
`docs/reference/architecture.md::the-public-packages` (the export counts) and
`docs/reference/api.md::every-name-on-this-page`; no code block changed, `docs/reference/api.md`
is regenerated from docstrings by a generator that imports nothing it documents, and
`docs/tutorials/extract-your-first-ir.md` changed in prose only.

### EX-19 — `runtime.recursion_limit`: two declaration tiers and a binding, read from instance dictionaries

One extraction path is added, `runtime.py`, with its own row in §1 and its own guarded child,
and one annotation-surface path, `annotations/runtime.py` — the `gebra.recursion_limit` call —
with a guarded child of its own (DEC-36, as ANNOTATION-API-SPEC §1a/§2/§3 and INTROSPECTION-SPEC
§4.1/§8 state it). **The reads.** The graph-level declaration, `__gebra_runtime__`, is read from
the builder's instance dictionary through `StateGraph`'s own `__dict__` descriptor on the builder
and builder-primary compiled paths, and from the handed object's through the descriptor
`Pregel`'s MRO carries (`Runnable`'s at the pins) on the compiled-only path; the
`with_config` binding is the compiled object's `config` member, read from its instance
dictionary through that same descriptor, then `recursion_limit` out of the mapping. Every
dictionary is required to be a `dict` instance and iterated as `dict.items` with an exact-`str`
key test — never a hashing probe, never a bound method — and every value is tested by type and
read through `int.__index__`/`str.__str__`/`str.strip` (DEC-38 §3.2's read). The sidecar's
`[runtime]` table is parsed by the loader, whose guard (`tests/annotations/test_sidecar.py`)
now covers twenty-six `[runtime]` fixtures in both of its phases. A rejected value's type was
named by `annotations/runtime.type_label`, not by the shared `type_identity`, whose four routes
were open until EX-30, which retired `type_label` into `type_identity` (§1): it reads the
qualified name from the type's slot, and the module by
iterating a Python-defined class's own namespace with an exact-`str` key test (a built-in
type's comes from its C-level name), and copies each string with `str.__str__` before
formatting or splitting it, so a `str`-subclass `__qualname__` or `__module__`, a non-string
`__module__` and a planted key that hashes as `__module__` run nothing; and every foreign value
a record carries is one a report can serialize (`describe_declared` names a lone surrogate and a
number past the I-JSON range rather than carrying either, and `type_identity` names no type by
a string UTF-8 cannot encode). The call itself reads
`.builder` and assigns one attribute — the author's own object, in the author's own call, as
the decorators do — and its child runs in an interpreter where the substrate cannot be imported.

The fixtures live in `tests/sample_workflows/sentinel_runtime.py`: a review loop in every shape
the reads meet — declared on the builder, on the compiled graph, on a `with_config` copy; bound
equal, bound different, bound alone, bound to a `bool`, a string, a negative and an out-of-range
number; a builderless `Pregel` declared, bound and declared, and declared then bound (the copy
drops the declaration — the vector the EX-D3 critique named). The adversarial carriers, on the
builder, builder-primary compiled and compiled-only paths alike: `ArmedRuntimeBuilder` and
`ArmedRuntimePregel`, whose `__gebra_runtime__` is a raising property and whose
`__getattribute__` records `__gebra_runtime__`, `config` and `__dict__`; `ArmedConfigCompiled`
and `ArmedConfigPregel`, whose `config` property raises when gebra's own code reads it and records
every other read with the module that made it; `RecordingDict` planted as an instance dictionary
(of a builder and of a `Pregel`), as a `config` mapping and as a hand-set declaration;
`RecordingKey`, a `str` subclass planted as `__gebra_runtime__`, as `recursion_limit` and as
`config`; `RecordingInt`/`RecordingText` as declared and bound values; and four classes with a
hostile name — a `str`-subclass `__module__`, a non-string `__module__`, a `str`-subclass
`__qualname__`, a planted key that hashes as `__module__` — each placed at the seven positions a
rejected value's type is named from (a hand-set attribute, the declaration object under its
key, that object's `value`, its `justification`, a member key, a `config` that is not a mapping,
an unusable bound value). Each hook records `(hook, module)` — the module whose code triggered
it — before it answers, and an in-process control fires every hook once
(`test_every_recorder_the_runtime_fixtures_use_does_record`; for the hostile names, the very
read each one bars, `test_each_hostile_name_runs_the_authors_code_on_the_read_it_bars`); each
armed carrier's `__getattribute__` recorder is likewise shown recording a watched read made from
the test itself, beside the zero it guards — so each zero asserted below, in either ledger, is a
measurement.
`tests/extraction/test_runtime.py`'s guarded child extracts every shape on every path, with and
without the sidecar, under name-resolution, socket, `compile`, `Pregel.invoke`/`stream`/
`with_config` and `Runnable.invoke` raisers (`ChannelWrite` allow-listed and counted), counts
the extractions that carry a declaration, and asserts `TRIPPED` empty, every hook and every
watched read attributed to a `langgraph` module — the substrate's own drawing, below — and
`langgraph.pregel.remote` absent; seventeen armed controls follow, among them a record seeded
from a standard-library frame (`json.encoder`), which the claim refuses as it refuses gebra's,
and one each proving the armed properties raise. In process, the same file pins each shape
against a written table; the planted dictionaries, keys and declarations on the builder,
compiled and compiled-only paths, and the hostile names at every position, with no hook at all;
and the planted `config` contents with none outside a `langgraph` module, since the substrate's
own merge compares and reads them (below).

**The residue, stated rather than hidden** — measured on CPython 3.13.3 with langgraph 1.2.10
and langchain-core 1.5.3, and none of it changed here. The compiled path's cross-check drawing,
and the compiled-only path's topology surface, is LangGraph's own `Pregel.get_graph()`. It
reads `self.config` through the object's own attribute access and merges it
(`merge_configs`, `langgraph/_internal/_config.py`; the drawing's task preparation reads it
again in `langgraph/pregel/_algo.py`), and with `xray=True` it draws each subgraph the same way.
So: on a `Pregel` subclass whose class defines `config` as a property, the property runs once
per drawing, inside `langgraph/pregel/main.py`; and the methods of non-plain content in
`config` run inside the merge — a `dict` subclass, an `int` subclass or a planted `str`-subclass
key a fixture puts there, and equally what an ordinary `with_config()` call puts there when the
author passes it non-plain values (measured: a `str`-subclass `run_name` and an object under an
unknown key have `__bool__` run, a `list`-subclass `tags` its `__iter__`/`__len__`, a
`dict`-subclass `configurable` its `keys`/`__getitem__`/`__len__`/`get`). More broadly, the
gate in front of the drawing (`compiled._drawing_hazard`) admits any `Pregel` subclass by
`isinstance`, so such a subclass's own `get_graph`/`get_subgraphs` overrides are what
`gebra.extraction.compiled` calls. All of it predates this card (EX-05's drawing and gate), sits
outside A1-D19's six pinned drawing routes, and is routed rather than changed here — the gate is
an extraction-semantics change for its own card (§5): EX-31 is filed for the three measured
members of a user `Pregel` subclass (`get_graph`, `get_subgraphs`, `config`), and EX-D6 for the
gate's reach and the `config` content the substrate's merge runs. For the armed `config`
properties and the planted `config` contents, the tests pin every record to a `langgraph` module
and none to gebra; the stock `with_config()` values and the subclass overrides were measured at
this card's review and are not fixtured — an override's records would name
`gebra.extraction.compiled`, which calls it. Two consequences of the read being an instance-dictionary read: a
planted `str`-subclass key spelled `recursion_limit` or `config` is no binding to gebra (only an
exact `str` key counts) while the substrate's own lookup compares it, and on a class whose
`config` is a property the binding gebra records (the dictionary's) and the one the substrate
would run with (the property's) can differ — the never-invokes read and the substrate's reading
differ there by design. An object whose `__class__` claims `StateGraph` without being one is
refused by `StateGraph`'s descriptor and carries no readable declaration; on the `Pregel` side
the descriptor is `Runnable`'s, so an object that claims `Pregel` while being another real
`Runnable` has its own dictionary read — harmlessly, since the read is the dictionary itself.

**Since EX-31** (DEC-44 §3.1; §4's EX-31 entry). Closed, for the shapes EX-31's fixtures build —
the subclass handed in with its builder, handed in without one, and mounted under a stock parent:
the three members of a user `Pregel` subclass this entry routed — its own `get_graph` and
`get_subgraphs`, and a `config` property — are called or read by no extraction of them, the
subclass being foreign under the key whatever its body defines (one that defines none of the
three included), so its cross-check is declined and, with no builder, it is refused at the object
boundary; a method set on a stock instance makes it foreign too; and `config` content that is not plain data declines the drawing before LangGraph's
merge could run it, at every level the drawing would reach. So `ArmedConfigCompiled` is declined
— its records attributed to `langgraph` modules are no records now, asked or by default — and
`ArmedConfigPregel`, `ArmedRuntimePregel`, the planted `Pregel` dictionary and the planted
`Pregel` key are refused before the declaration or the binding is read (`sr.REFUSED_BY_THE_KEY`
names each with its clause). The compiled-only binding read's tripwire for an armed `config`
property now lives in `read_compiled_only_declaration` and `read_binding` called directly on
`ArmedConfigPregel` (`test_an_armed_config_property_on_a_builderless_pregel_is_refused_before_any_read`),
and on the builder-primary path on `ArmedConfigCompiled`, asked and by default. Not closed, as
DEC-44 leaves them: the extractor's own reads of a foreign object — the §2 dispatch's `builder`
read and `get_graph` test, the §4.1 reads, the contract walk and the class checks with the `abc`
hooks they reach (DEC-44 §3.5, §3.10) — which a subclass's `__getattribute__` still answers; and
what the drawing reads of an admitted object beyond the members the key names, which DEC-44 §3.2
tests (EX-35's).

### VAL-17 — P-04 over `Send` payloads, and two executed examples over hand-built documents

No extraction path is added, and nothing under `src/gebra/extraction/`, `annotations/`,
`snapshot/` or `ir/` changes. The P-04 change is data over data: `_send_arms` reads the shared
model's expanded in-edges (`GraphModel.in_edges`, an attribute of frozen values built from the
validated IR) and keeps their sources by edge kind, the state-arm meet is integer bit operations
over the fixpoint's own solution, and the arm-form read-out picks a vertex out of the search tree
the module already builds. The three renderers (`gebra.report.evidence`, `findings`, `human`) and
the plugin's closing report gain string building over the new member's node ids; the plugin's
import closure is unchanged (`DataflowWitness` was already imported in `_witness_summary`). In
`gebra.testing.mutations`, `send_targets` reads `ir.edges` and the new precondition compares ids;
the family draws call it on the drawn document and pass the anchor pool to `hypothesis.assume`,
imported inside the module's existing `hypothesis` `ImportError` guard, so the module's import
closure is unchanged. One test module joins: `tests/verify/test_send_payload.py` builds every
document as a literal dictionary through the JSON-mode ingestion path, reads the vendored corpus
with PyYAML's safe loader (never a fixture's `source_snippet`), draws send-heavy documents and
`gebra.testing.strategies.workflow_irs` documents — frozen values only — and runs `verify()` and
`gebra.report.render` over two hand-built documents (the dossier shape and the self-writing
loop); its reference implementation is a breadth-first search over a list of
`(source, target, arm)` string triples. Tests join existing modules on the same terms:
`tests/testing/test_mutations.py` gains one test over a literal `WorkflowIR` and two `@given`
tests over `dataflow_mutations` and `termination_mutations`; `tests/report/test_findings.py`
gains two over the stubbed `send-payload*` cases and `sarif_log`; the metaproperty suites
(`test_metaproperties_contract.py`, `test_metaproperties_structural.py`) gain `hypothesis.assume`
anchor pools — all of it data. Two plugin tests join `tests/plugin/test_gating.py`: in-process
`pytester` sessions whose target file holds a literal `WorkflowIR` (fixture-only mode, no
substrate import). The two new documentation examples
(`docs/validators/p04-dataflow-completeness.md`, `a-send-target-reads-its-payload` and
`a-send-target-entered-another-way-too`) write their documents by hand and run `run_property`
under the harness guard; they import no sample-workflow module and write none. The code of one
existing example on that page changed: `every-obligation-in-the-corpus` still loads the vendored
corpus through `gebra.testing.load_fixture` and runs `run_property`, and now reads the three
diagnostics with `getattr(record, name, None)` on the library's own report models; its
transcript was recaptured under the guard. Two more output blocks were recaptured from real runs
under `tools/docs_examples.py`'s guard — `docs/reference/cli.md` (`the-machine-surfaces`) and
`docs/tutorials/verify-and-interpret.md` (`one-run-report`), the `report_format` line only — with
no code block changed, and `docs/reference/api.md` is regenerated from docstrings by a generator
that imports nothing it documents. The two new rendering variants (`tests/report/variants.py`,
`send-payload*`) are stubbed reports over a hand-built document, as every other variant is. No
extraction path is added, so INTROSPECTION-SPEC §1 rule 4 owes no new tripwire. What the existing
guarded children reach, bounded: the corpus sweeps of
`tests/verify/test_run.py::test_running_verify_over_the_corpus_creates_no_socket_and_resolves_no_name`
and `tests/verify/test_dataflow_completeness.py`'s P-04 tripwire include all five corpus
documents that carry a `send` edge. Four have send-only targets — `mixed/09`,
`parallel-safety/negative-02`, and DEC-37's `positive-05` and `negative-05`, landed by class B
with this card — so they run `_send_arms`, `_payload_readers` and the send-only skip with the
substrate absent. The fifth, `negative-06-mixed-arm-reader-state-arm-unwritten`, whose `book_leg`
is entered both ways, also runs the mixed-arm branches: `_state_arm_meet`, and the arm-form paths
of `_offending_path` and of `_upstream_writers` (through `book_leg`'s covered read of
`search_plan`; nothing writes `leg_id`). No corpus document reaches `_state_arm_meet`'s `START`
term or the loop re-entry read-out; `tests/verify/test_send_payload.py` reaches both in-process
(the entry-wired and loop shapes), data-only (observed with socket creation, name resolution and
connect set to raise).

### EX-28 — the drawing's routing labels, and the static writes a writer registers for it

No extraction path is added — `compiled.py` keeps its §1 row — but its gate and its drawn
reading change on three routes, each landed with fixtures that record a regression (DEC-38 §3.10;
INTROSPECTION-SPEC §1 rule 3). **The labels a drawing hashes.** A dict-valued `destinations=`
keeps its label values as the author wrote them: the substrate checks the dict's keys as targets,
never looks at its values, and puts each value raw into the compiled node's write entry
(`ChannelWriteTupleEntry.static`), where `get_graph()` hashes and compares it.
`compiled._declaration_hazard` now reads every static write a writer declares for the drawing —
on that entry, and on a writer `ChannelWrite.register_writer` marked, which is how a branch's
`(entry, label)` pairs travel — and the gate declines the drawing when a label is not a `str`
instance: on the builder-primary path the cross-check is declined and recorded, and where the
drawing is the only surface the object is refused at the boundary (`no-extractable-surface`). A
label is tested by `issubclass(type(label), str)` and nothing else of it is read; a declaration
is read only when it is an exact `list` or `tuple` of exact `tuple`s of the right width, and any
other container or member is called a hazard rather than iterated. DEC-38's enum read is not
applied in the gate: the card left the choice open (decline the drawing, or admit the ruled enum
form through that read) and it is decline, because the read certifies a member's stored value and
nothing about its own methods, while the drawing hashes the member. **Route 4, on its second
carrier, and the writers and entries themselves.** The drawing assembles a registered pair's
entry through the entry's `mapper` before it reads the label (`ChannelWrite.get_static_writes`);
the gate used to scan a `ChannelWrite`'s own `writes` only, so on a hand-built `Pregel` whose
registered static write carried a user mapper that mapper ran while the drawing was taken. And the
drawing invokes every `ChannelWrite` among a node's writers — a subclass's own `invoke` included —
and reads every other writer while it prepares the node, where the gate read only `writes` off a
writer and admitted a `ChannelWrite` subclass of the author's. Every writer and every write entry
the gate reads is now decided by its class first, read from the class alone
(`compiled._class_from_substrate`: the class's module through `type`'s own descriptor, an exact
`str`, the `__module__` provenance §5 states; a class whose module cannot be read so is not
LangGraph's): one whose class LangGraph did not define — a foreign object, a subclass of
LangGraph's own, or another package's class — is a hazard and nothing of it is read; on
LangGraph's own the gate's reads are attribute reads of LangGraph classes, and an entry's
`mapper` takes route 4's test. **The drawn reading.**
`_drawn_node_ids`, `_drawn_edges` and `_drawn_edge_records` read
each drawn id and label through `_drawn_text` — `issubclass(type(x), str)`, then
`"".join((x,))` — so a `str` subclass's own methods do not run and a label that is not a string
has no attribute read, where `isinstance(label, str)` read its `__class__`. The gate keeps such a
label out of every drawing LangGraph makes, so it reaches the reading only from a drawing the
substrate did not make; the row is read as unlabelled and warned `unsupported-construct`
(`drawn-label-unrepresentable`), where it used to be respelled by its target with no warning.

The fixtures. `tests/sample_workflows/sentinel_graph.py`: `DrawnDecision`, a plain `Enum` whose
members record every attribute read into `LABEL_READS` and, with the module that triggered the
read, into `DRAWN_LABEL_READS`; `build_drawn_enum_label_graph`, a node routing by
`destinations={"tool": DrawnDecision.TOOL, "review": DrawnDecision.DONE}`, in
`EXTRACTABLE_BUILDERS`, so `test_builder.py`'s guarded child covers the builder twin.
`tests/sample_workflows/sentinel_compiled.py`: the compiled twin and a stock parent mounting it
(`drawn-enum-label`, `drawn-enum-label-subgraph`) in `EXTRACTABLE_COMPILED`, and eight refusals
in `REFUSED_COMPILED` — `drawn-enum-label-pregel` (the compiled twin with its builder removed),
`registered-label-pregel`, `registered-mapper-pregel` (its registered entry carries
`armed_mapper`), `registered-foreign-entry-pregel` and `registered-entry-subclass-pregel` (a
registered entry that is a `ForeignWriteEntry`, whose every attribute read records, and a
`RecordingMapperEntry`, a `ChannelWriteEntry` subclass whose `mapper` is a recording property),
`foreign-write-entry-pregel` (a `ForeignWriteEntry` among a `ChannelWrite`'s own entries),
`author-channel-write-pregel` (an `ArmedChannelWrite`, a `ChannelWrite` subclass whose `invoke`
records and raises, as a node's only writer, which nothing merges away) and
`foreign-writer-pregel` (a `ForeignWriter`, a writer object whose every attribute read records).
`tests/extraction/test_compiled.py` asserts the twin's cross-check declined with both ledgers
empty; lists the substrate's own reads (`SUBSTRATE_DRAWING_READS`: `_name_` on each member, from
`langgraph.pregel._draw`) in a control that calls each stopped drawing directly at the `xray`
level extraction would draw — the compiled twin, the builderless copy, the subgraph parent and the
registered label — with `sentinel_graph.TRIPPED` asserted empty after it, so no node body ran
either; declines the subgraph level; refuses the builderless objects with both ledgers and
`TRIPPED` empty, beside controls showing a drawing does run the registered mapper and the
`ArmedChannelWrite`'s `invoke`, and does read the author's entries and writer (`__class__`
through their own attribute access, the subclass's `mapper` property); pins that a stock branch
writer carries its declaration under the attribute the gate reads, each entry LangGraph's own
`ChannelWriteEntry`; runs the gate's verdicts over recording containers, members and entries —
an entry whose class has no `__module__` key among them — with `LABEL_READS` and `TRIPPED`
untouched; and extracts two authored drawings — rows labelled with `DrawnDecision` members
(warned, nothing read) and ids and a label that are `RecordingName` objects (nothing recorded).
The guarded child clears both ledgers after compiling, asserts them empty once every fixture has
been extracted, and carries a `label-ledger` control. Run against the gate as it stood before
this card (a scratch copy of the tree with the earlier `compiled.py`), these tests failed: the
cross-checks ran, the builderless copy extracted, the registered mapper and the author's
`ChannelWrite.invoke` ran inside `extract()` — the mapper in the guarded child too — the author's
entries and writer were read (the foreign objects' `mapper`, `writes` and `__class__` through
their own attribute access, the subclass's `mapper` property), the authored rows were not
warned, and the recording names had their `__hash__` and `__eq__` run.

**The parity, stated as DEC-38 §3.10 states it.** The builder twin extracts as EX-27 landed it,
`path_map: {"tool": "tool", "finished": "review"}`, reading nothing of either member. The compiled
twin takes its topology from the same builder reading, so its edges equal the builder twin's;
its document adds the compiled-level `runtime` block, so the two documents differ and are not
claimed equal. On the drawn path, which DEC-38 §3.10 records as knowability-downgraded, this graph
has no document now: before this card its builderless copy extracted as `{"review": "review",
"tool": "tool"}` — the row declared `"finished"` respelled by its target — and it is refused.

**What the substrate reads, named** — measured on CPython 3.13.3 with langgraph 1.2.22 and
langchain-core 1.8.0, and in scratch environments built with compatibility cell 1's pins (CPython
3.13.15, langgraph 1.0.10, langchain-core 1.1.3), cell 2's (1.1.10, 1.3.3) and cell 3's on CPython
3.10.20 (1.2.22, 1.7.7). `compile()` reads nothing of either member. A drawing of the compiled
twin — `get_graph(xray=True)` or `xray=False` — reads `_name_` on each member through
`Enum.__hash__`, twelve times for the two members on every environment, each read from
`langgraph.pregel._draw` (on 3.10 two of them from its set comprehension's own frame). The test
pins the reads and their module, not the count. Since this card an extraction makes none of
them.

**Residue, stated rather than hidden.** (1) The gate admits a `str` instance, as INTROSPECTION-SPEC
§6 reads one as a string label, and the drawing still runs the hash and comparison a `str` subclass
defines for itself — measured on a `str`-subclass label (its own `__hash__` and `__ne__`) and,
reachable from LangGraph's own builders, on a `str`-subclass target equal to `END` in any
`destinations=` — a `dict`, a tuple, a keys view or a `deque` (DEC-45 §4; EX-37 measured the last
three) — or a branch `path_map`, which the builders keep as the static write's channel
object (its own `__eq__`, `__ne__` and `__hash__` — ten calls with the probe's recorder, the
cross-check performed, the extraction complete, at this card's landing; on EX-37's landing tree the
gate declines that drawing — measured there for a tuple, a keys view and a `deque`, and for a
`dict` and a branch `path_map` following from the gate's source; §4's EX-37 entry); a stock
string-mixin member's are `str`'s own, and a drawing reads nothing of it. (2) The gate reads a
static write's label and, on a registered pair, its entry — not the channel, the value or a
registered entry's `skip_none`, which LangGraph's builders write as a string, `None` and the
default. On a hand-built `Pregel` the drawing tests a value for truth and hashes it (measured: its
own `__bool__` and `__hash__`), tests `skip_none` for truth (its `__bool__`), runs a `str`-subclass
channel's own comparison and hash, and hashes a registered `Send`'s payload through `Send.__hash__`
— that one extracts, as before this card. The invoked carrier is read the same way: the drawing
tests the value a `ChannelWriteEntry` holds for truth and hashes it (a value the public
`NodeBuilder.write_to(answer=<object>)` sets), hashes an invoked `Send`'s payload, and renders a
LangGraph object that is no write entry into its "Invalid write entry" message (measured:
`Command(update=obj)` ran `obj.__bool__` and `__repr__`). (3) The
gate names a refused label's, entry's or writer's type, and the drawn reading a warned conditional
row's, through `gebra.naming.type_identity` — the route EX-27's residue (3) states, closed by
EX-30; at this card's landing the class test read a class's module through the same namespace
lookup. (4) The gate's
reads of a writer (`writes`, and `_is_channel_writer`, new with this card) and of an entry
(`mapper`; `static`, new with this card) are attribute reads made only once the object's class is
known to be LangGraph's, so they run LangGraph's attribute access, not the author's. Two of the
gate's reads still go through an object of the author's: it iterates a node's `writers` and a
`ChannelWrite`'s `writes` as they come, through the container's own `__class__` and `__iter__`
(measured with a recording `list` subclass, as before this card; the admitted drawing never reads
`writers`' `__class__` or calls its `__iter__`: it tests it for truth where it copies a node to drop
the node's input `mapper` (`PregelNode.__init__`; read from LangGraph's source and not measured),
and calls its own `copy` at most once for a node its bounded run schedules
(`PregelNode.flat_writers`); it iterates a `writes` container through its own `__iter__` only where
its bounded run schedules the node and `flat_writers` keeps the writer as it is (measured: a node's
only writer); read from LangGraph's source and not measured, a merged writer's container it reads
only through `+`, and an unscheduled node's `writes` containers not at all — so the gate's
`__class__` and `__iter__` reads of `writers`, and of any other `writes` container, are not reads
the drawing makes), and `_from_substrate` reads `__module__` off an entry's mapper through the
mapper's own attribute access — on the registered carrier a read new with this card, made in place
of the drawing's call of that mapper. Neither is closed here; a container or a mapper that raises
when read lets the exception leave `extract()`, as a raising planted `__module__` key did at
every `type_identity` in (3) until EX-30, which reads past such a key without comparing it. What
the gate admits of a `Pregel` subclass, of a member set
on a stock instance, and of the content in (2) and (4) is EX-D6's to rule (§5). (5) One more read,
outside this card's diff and not closed by it: the drawing reads `tools_by_name` from each node's
bound object and, when the answer is a mapping that is true, iterates it — three lines present in
the langgraph wheels read from 1.2.19 to 1.2.22 and in none of the thirteen earlier wheels read. On
langgraph 1.2.22, with CPython 3.13.3 and langchain-core 1.8.0 and with CPython 3.10.20 and 1.7.7, a
stock `StateGraph` whose node is an author's `Runnable` with a `tools_by_name` property draws
through the gate, the cross-check is performed, and during `extract()` the property body and the
returned mapping's `__len__` and `__iter__` run from `langgraph.pregel._draw`; no node body runs. On
langgraph 1.0.10 and 1.1.10 the same probe records nothing, which says nothing of other reads of a
bound object there. EX-D6 carries it. The measurements in (1), (2), (4) and (5) were made at this
card's landing and review, on the environments named above, and are not pinned by a test. (1), (2)
and (5) are reads outside A1-D19's six pinned drawing routes, measured here and not closed; with the
registered carrier of route 4 they are recorded for the next R-06 record that touches the A1 memo
rather than written into it.

### DOC-21 — one generated property table, and a count scan that parses source without running it

No extraction path is added, and nothing under `src/gebra/extraction/`, `annotations/` or
`snapshot/` changes. Under `src/gebra/verify/` only comments and docstrings move (`registry.py`,
`conditions.py`, `witnesses.py`, `graph.py`, `run.py`, `__init__.py`) — no validator, no
dispatch, no registration — and `tools/api_reference.py` changes two of the strings it renders.
One generator joins: `tools/property_table.py` imports `gebra.verify`, whose import closure holds
no substrate (`tests/docs/test_architecture_overview.py` measures it), reads each registry row,
asks `is_implemented` and, for a row with no validator, `not_implemented(slug).status` — a
registry read and the construction of a `NotImplementedMarker`, the library's strict envelope
model, which declares no validator of its own — and writes the rendered table into
`docs/concepts/what-gebra-checks.md`. It calls no validator and reads no IR, and the `docs` CI
job runs its `--check`, which writes nothing. Two test modules join.
`tests/docs/test_property_counts.py` reads Markdown and reads `src/gebra/` with `ast.parse`,
which parses a module's text into a syntax tree, makes no code object and imports nothing; one
test writes a scratch module into `tmp_path` and parses it the same way.
`tests/docs/test_property_table.py` renders the table; runs `--check` and `--write` against a
copy of the page in `tmp_path`, with the module's page path patched to it; and registers a
throwaway validator (`tests/_registry.passing_validator`, a fixed report) under a synthetic
`catalog` row that is put back on exit — the render asks only whether a validator is
registered, so nothing is dispatched to it. The executed documentation pages changed in prose
only: no example's code moved, and one example's `id` was renamed (`every-property-at-v1`,
`docs/tutorials/travel-booking-end-to-end.md`), so `tools/docs_examples.py` runs the same bytes
under the same guard. `docs/reference/api.md` is regenerated from docstrings by its generator,
which imports nothing it documents. The architecture overview's never-invokes section now names
the gated drawing — with the members a `Pregel` subclass overrides, which run in a drawing the
gate admits (§5) — gives the drawing's reads it names as examples among those measured, names
gebra's own `isinstance` read of a node's bound object (§4's EX-20 entry), and points at this
file's lists as the reads measured so far, not a census; `docs/reference/cli.md`'s lede stops
counting the paths on which code of the author's runs and points at that section. Nothing in
§1–§3, §5 or the entries above changed for either.

### DOC-22 — the adopter guide, seven written agent modules, and three CLI-reference sentences scoped to the attribute

No extraction path is added, and nothing under `src/` changes. `docs/guides/adopter-guide.md`
adds seven executed examples, each of the shape the contracts tutorial established: the block
writes an agent module into the child's working directory (`tool_agent`, `drafting`,
`trip_agent`, `fan_out`, `react_agent`, `refused_labels`, `payments`), imports it, and hands its
**builder** to `gebra.extract()` (passing the IR it returns to `verify()` where the block
verifies) or, in one block, names it to `gebra.cli.main(["verify", "trip_agent:workflow", …])`
in process — an import reference the CLI resolves by importing the module the block has already
written, with no `--call`. Every node body and router in the seven
modules records its name into the module's own `TRIPPED` and raises, every block ends by
printing that list, and the trailer's `__file__` clause sweeps each module as one the example
wrote; `tests/docs/test_doc_examples.py` gains one `WRITTEN_MODULE_LEDGER_CONTROLS` row per block,
each firing one body inside a swallowed `try` and asserting the trailer names it. No block
compiles a graph — `StateGraph.compile` stays armed, the harness unchanged — so the page shows the
builder path only, and what a compiled graph adds is described, not run — among it the
`with_config` binding, with a pointer to `tests/extraction/test_runtime.py`, and LangGraph's own
subgraph discovery, with a pointer to the extraction tutorial's subgraph box.
What the modules do at import, which is the author's act and runs inside the guard: build
`StateGraph`s; create `Enum`, `IntEnum` and `Flag` classes, whose machinery runs the class bodies;
apply `@gebra.contract` (an attribute on the function); and, in `trip_agent`, construct a
`langgraph.pregel.Pregel` directly with a `NodeBuilder` node — LangGraph's own constructor and
validation, which wrap `search_flights` in a runnable without calling it and, building its
`PregelNode`, read its source and the globals it names to look for a mounted graph
(`find_subgraph_pregel`), calling none of them (read from LangGraph's source at 1.2.22, not
measured; the empty ledger shows no body ran). The guard arms the `invoke` family on `Pregel`, as
on every `Runnable` subclass loaded before its sweep, and the `search_flights` control fires the
body itself. Mounting that object in the builder is how the page reaches the
`subgraph-read-as-one-node` disclosure without `compile()`: the builder path's direct-mount read
(§4's EX-20 entry) is the ruled `isinstance` against `Pregel`, which a directly constructed
`Pregel` and a compiled `StateGraph` both satisfy. The page's own calls add nothing to that list:
`gebra.recursion_limit` writes one attribute onto a builder (§4's EX-19 entry), a refused label or
target makes `gebra.extract()` raise `ExtractionError` (§4's EX-27 entry), and the in-process CLI
run reads a `gebra.toml` the block wrote into the child's directory and, on its `--output` run,
writes `report.json` there. The seven
blocks ran with empty ledgers and no trip under the harness on CPython 3.13 with langgraph 1.2.22,
3.10 with 1.0.10 and 3.11 with 1.1.10. `tests/docs/test_adopter_guide.py` reads Markdown, the
library's enums and the honest-claims phrase list; `tests/docs/test_docs_site.py` changes data
and two skip conditions. Three sentences of `docs/reference/cli.md` moved for this file's sake.
The `--call` paragraph said "Without `--call` nothing is ever called", true of the attribute it is
about and wider than this file's record read alone — the EX-19 entry above records that a
`Pregel` subclass's own `get_graph` and `get_subgraphs` overrides are what
`gebra.extraction.compiled` calls in a drawing the gate admits, with no `--call` involved. It now
reads "Without `--call` the attribute you named is never called", and its consequence names the
import that still runs ("importing `booking` still runs its top-level code (step 1)"). Step 2's
"Nothing is called." now says the attribute is not called, beside the module `__getattr__` that
`getattr` runs for a name the module does not hold (`gebra.cli.resolve`). Step 3's workflow
object is "taken as the subject without being called" rather than "with nothing called": the
`isinstance` against the abc classes `CompiledStateGraph` and `PregelProtocol` that `classify`
runs (`dispatch.py:174`) reads the object's `__class__` through its own attribute access whenever
the object's type is not exactly `CompiledStateGraph` — the residue `builder.py` records for its
own `isinstance` on a node's bound object (read from CPython's and `abc`'s source, not measured).
`tests/docs/test_cli_reference.py` pins the new sentences and the old ones' absence. Nothing in
§1–§3, §5 or the entries above changed.

### EX-42 — a gate or drawing tripwire fails when no gate for a drawing was entered

No extraction path is added and nothing under `src/` changes. DEC-47 §4 item (k) asks that no
test that is a tripwire for the drawing gate or for a drawing on the builder-primary path pass
with neither run; its census — every test in which a default extraction enters the
builder-primary cross-check, each assigned one of three kinds — is archived with the ruling's
landing card. Every test it assigns the first kind alone (99 tests) now carries the
`drawing_gate_tripwire` marker, and the three guarded children, which it assigns the first two
kinds at once, count in the child (below). The marker is on 32 test functions and one parameter
of `tests/extraction/` (in `test_builder.py`, `test_compiled.py`, `test_disclosures.py`,
`test_never_invokes_adversarial.py` and `test_runtime.py`), so it is also on those functions'
parameters that extract a builderless object, which enter the gate on the compiled-only path and
are in no census; four of the check's own controls (below) carry it too. For a marked test, an
autouse fixture in `tests/conftest.py` wraps two functions of `gebra.extraction.compiled` for the
test's duration — `_extract_builder_primary` and the gate, `_drawing_hazard` — and each wrapper
counts, then calls the library's own function with the same arguments and returns what it
returns, reading none of its arguments (`tests/drawing_gate.py`); a test without the marker is not
wrapped. After the body has passed, a `pytest_runtest_call` wrapper fails the test when it made a
builder-primary extraction and no gate was entered inside one, when it made none and entered no
gate at all, or when its ledger was never armed. A test process cannot count a child, so the three
guarded children — `test_compiled.py`'s, `test_runtime.py`'s and `test_disclosures.py`'s
`_TRIPWIRE` — wrap the same two functions inside the child, each wrapper again counting and then
calling the library's own function, and assert that each builder-primary extraction entered the
gate exactly once; the compiled path's child also asserts
which fixtures took that path (every fixture of its table but the builderless `gated-pregel`),
that the `ChannelWrite` invokes counted over those extractions alone number more than zero, and
which seven fixtures the gate declines, by name and the opening words of each reason
(`DECLINED_BY_THE_GATE`). `tests/extraction/test_drawing_gate.py` holds the check's armed
controls: a marked test whose builder-primary extraction has the cross-check replaced by a record
not performed — no gate, no drawing — expected to fail strictly with the check's own failure; its
twin, which enters the gate and passes; two more marked tests expected to fail strictly, each
making a builder-primary extraction that enters no gate — that replaced one, or one the builder
reading refuses (`LABEL_COLLISION`) — and then extracting `sentinel_compiled.build_gated_pregel()`,
a hand-built `Pregel` with no builder, on the compiled-only path, where LangGraph's drawing is
taken behind the gate, so that the gate's entry there must not count for the extraction made
before it; the ledger's verdicts; and the hook's never-armed branch. Every node and router body
these tests build — the sentinel graph's, the refused builder's and the builderless object's one
node — raises `SentinelExecutedError`, which records into `sentinel_graph.TRIPPED` as it is
constructed, and the module asserts that ledger empty after each test. Nothing in §1–§3, §5 or
the entries above changed.

### EX-41 — the builder-primary path takes LangGraph's drawing only when asked

No extraction path is added; one is narrowed. DEC-47 rules that a default `gebra.extract()` of a
compiled graph with a builder takes no `get_graph()` drawing: `compiled.py`'s
`_extract_builder_primary` calls the cross-check — the gate, then the drawing — only when
`Dispatch.cross_check` is set, which `extract(..., cross_check=True)` sets, and otherwise records
the cross-check as not requested without reading the compiled object. What the gate admits, the
compiled-only path and the reads of gebra's own are unchanged (§2 above). The CLI's verbs that hand
a live object to `extract()`, the pytest plugin and `gebra.snapshot.snapshot()` take the default —
the CLI and the plugin unless their flag asks, which EX-43 adds (below).

`tests/extraction/test_cross_check_on_request.py` holds the tripwires of DEC-47 §4's items (a)
to (e), (g) and (i), the part of item (h) that holds of a CLI or plugin run without its flag,
and the box beside DEC-47 §4's items (a node whose runnable is a chain holding no graph;
`extract_compiled` handed a `Dispatch` with the member unset, and set); item (f) and the guarded
children's two arms are in `test_compiled.py`'s, `test_runtime.py`'s and `test_disclosures.py`'s
children. Every extraction arm and control of the module runs inside the compiled path's guarded child
(`test_compiled.py`'s `_TRIPWIRE`, through a prelude that builds its shapes before the child takes
`StateGraph.compile` away); the shapes are in `tests/sample_workflows/cross_check_shapes.py`, each
recorder appending the hook and its calling function, each node, router and lambda body recording
and raising. Item (b)'s tripwires — `Pregel.get_graph` at every level,
`Pregel.get_subgraphs(recurse=True)`, the gate `_drawing_hazard`, its scan `_drawing_scope` and
`_draw`, with every langchain-core and langgraph `get_graph` — record and raise a `BaseException`
no `except Exception` in the library swallows, each shown recording by an armed control; a default
extraction of each of DEC-47 §5's row-A shapes, rows B1–B5 and T and item (g)'s holders trips none,
emits no divergence and records not requested. Rows B1–B5 and T record exactly the (hook, calling
function) pairs of gebra's own reads, pinned per pinned line (item (c)). The asked arm, counted in
the child, enters the gate once per extraction, asserts the record, and pins per line the outcome
and the exact recorder set, less one pair a hash seed decides (row B2's drawing compares two
`str`-subclass node names under some `PYTHONHASHSEED` values only; set aside by name); the control
is the shape drawn by `get_graph(xray=True)` itself (item (d)).

At this landing the gate admits every row-A shape, so a cross-check that is asked for runs, in its
drawing, the author's code each one holds — the residue the gate cards (EX-31, EX-35) that test
these positions remove, changing the module's `ASKED` pins (and `DEFAULT_PAIRS`, where a card
removes one of gebra's own reads) in their own changes.
Measured on the three pinned lines, the calling function in brackets:

- A1 (PD-089 §1) — a cache policy of the author's class whose `key_func` hands the gate LangGraph's
  `default_cache_key` and the drawing the author's own function: the property read by the gate
  (`gebra.extraction.compiled:_node_hazard`) and by the drawing, and the author's key function
  called (`langgraph.pregel._algo:prepare_single_task`) — route 3 reached in an admitted drawing.
- A2, A3 (PD-089 §1) — a falsy author object as `cache_policy`, as `retry_policy`: its `__bool__`
  (`prepare_single_task`).
- A4 (PD-080) — an author `Runnable` node's `tools_by_name` property (`langgraph.pregel._draw:
  draw_graph`), on 1.2 only.
- A5 (A1-D44 route 9) — an author `Runnable` node's `get_name`
  (`langchain_core.runnables.graph:node_data_str`).
- A6b (DEC-38 §3.10; PD-079) — a `str`-subclass label in a `destinations=` dict: its `__hash__`
  and `__ne__` (`draw_graph`).
- A7 (A1-D44 route 13) — a reducer's value type of the author's class: its constructor
  (`langgraph.channels.binop:__init__`).
- A8 (A1-D44 route 8) — node metadata held in an author `Mapping`: its `__len__`, `keys` and
  `__getitem__` (`prepare_single_task`, `draw_graph`).
- A9 (A1-D44 route 7) — `with_config(tags=<a list subclass>)`: its `__iter__` and `__len__`; a
  non-standard key bound to an author object: its `__bool__` (`langgraph._internal._config:
  merge_configs`).
- A10 (A1-D44 route 12; PD-076) — a mounted child of the author's `CompiledStateGraph` subclass:
  its own `get_subgraphs` and `get_graph` (`langgraph.pregel.main`).
- A11 (PD-087; A1-D44 route 14) — a mounted hand-built `Pregel` child's reducer operator
  (`langgraph.channels.binop:update`).
- A12 (DEC-44 §3.2) — a callable-instance node's `__getattr__` under `CachePolicy()`
  (`langgraph.pregel._call:identifier`).
- A13 (DEC-44 §3.2) — a falsy `trace_policy`'s `__bool__` (`langgraph._internal._runnable:
  __init__`), on 1.2 only.

An asked extraction also runs, in its gate and its drawing, rows B1–B3's and T's hooks beside
gebra's own reads (a `str`-subclass state key's hash, a node name's `replace` until EX-30, a root
of the
author's class's own getters, and a mounted child's `__bool__` — three times in all on row T: the
gate's scan, the drawing and §4.1's discovery, which a default extraction also makes once), pinned
in the same tables as pairs. None of the gate's or the drawing's runs in a default extraction,
which takes no drawing.

The builder and LCEL paths record nothing with or without the request, `StateGraph.compile`, the
gate and every `get_graph` armed (item (e)); a builderless object enters the gate in both arms of
the guarded child, and its document is the same in both (items (f), (i)); a held compiled graph is
drawn only by the one call an admitted root drawing makes on the graph `find_subgraph_pregel`
finds, and a chain holding none is drawn for no stitching (item (g), the box beside it); the
document is equal with and without the request (item (i)). The guarded children now extract by
default and asked: by default no gate entered for a drawing, no drawing, no `get_graph()` call and
the record not requested; asked, one gate entry per builder-primary extraction, and one drawing
with at least one `get_graph()` call where the gate admitted — the default arm's control (item
(k)). The first-kind tests of item (k)'s census ask for the cross-check and assert its record; the
two second-kind children (`test_dispatch.py`'s, `test_travel_booking.py`'s) keep the default call
and assert the record not requested and no gate entered, with the asked extraction as the count's
control.

### EX-43 — one flag each on the CLI and the pytest plugin asks for the cross-check

No extraction path is added, and none reaches further than `extract(..., cross_check=True)` has
since EX-41. `gebra verify`, `gebra snapshot` and `gebra diff` take `--cross-check`, which
`gebra.cli.resolve.resolve_import_reference` hands to `extract()` as its `cross_check` keyword for
an import-reference subject; the pytest plugin takes `--gebra-cross-check`, which
`gebra.pytest_plugin.resolve_ir` hands to `extract()` the same way for every extraction the session
makes. Neither surface calls anything of its own: the drawing a flagged run takes is the
cross-check's, behind the gate, with the residue §5 and EX-41's entry record — rows A1 to A13, and
rows B1 to B3 and T beside gebra's own reads, a list of what was measured and not a census — and
without its flag every surface takes the library's default and takes no drawing. The line a
flagged run shows is rendered by `gebra.report.notes.cross_check_line` from the envelope's record,
reading its `requested`, `performed` and `declined` and nothing of the workflow; a reason that is a
`str` subclass is copied through `str.__str__`, which runs none of its methods
(`tests/report/test_cross_check_line.py`, a recording reason with its control).

`tests/extraction/test_cross_check_flag_surfaces.py` holds DEC-47 §4's item (h): inside the
compiled path's guarded child (`test_compiled.py`'s `_TRIPWIRE`, through its prelude), nine
surface arms — `gebra verify` by reference with and without `--strict` and by `--import`, `gebra
snapshot` by reference and by `--import`, the plugin's `verify_target` with and without a strict
policy, its `resolve_ir` and its `check_freshness` — run over six targets (a compiled graph whose
drawing the gate admits, one whose drawing it declines — `sentinel_compiled`'s armed channel —,
one whose comparison diverges, a builder, a builderless `Pregel` and an LCEL runnable), with `gebra
diff` over two pairs, each without and with the flag, and `gebra.snapshot.snapshot()`, which has no
flag, once. Wrappers that record and then call the library's own function with
the same arguments count the builder-primary extractions, the gate entries inside and outside one,
the drawings and every `Pregel.get_graph` and `Pregel.get_subgraphs` call, and keep what each
`gebra.extract()` the surface made returned. Unflagged: no gate entered for a drawing, no drawing,
no `get_graph()`, each record not requested, no line. Flagged: the gate entered once for each
builder-primary extraction, each record requested and performed or declined with the gate's own
reason, and the line on the surface's stream for every `gebra verify`, `gebra snapshot` and
`gebra diff` arm and the plugin's `verify_target`, with and without strict. Either way the document, the exit code and the run
report outside its divergence notes are equal, with and without strict; no gate, drawing or getter
call happens outside an extraction, and no target ledger grows after an arm's last extraction has
returned or between two of its extractions, each check shown seeing what it looks for by an armed
control in the same child (`_controls()`) — the line re-derives nothing.
`tests/cli/test_cross_check_flag.py` and `tests/plugin/test_cross_check_flag.py` run the flags' own
entry points — `gebra.cli.main`, and real inner pytest sessions over the marker, `gebra_graph`,
`gebra_verification` and the freshness marker — in the test's own process: the flagged tests carry
the `drawing_gate_tripwire` marker, and the unflagged ones count the gate by hand, with the flagged
run as the count's control. Every node, router and lambda body the targets hold records and
raises — into `cross_check_shapes.BODIES`, or, for the armed-channel graph and the builderless
`Pregel`, into `sentinel_graph.TRIPPED` as its `SentinelExecutedError` is constructed — and each
test asserts that no entry is added to those ledgers, nor to `sentinel_compiled.TRIPPED` but the
licensed `ValueType` read. A mutation table on scratch copies forced ten sites that read either
flag to `True`, then to `False`, one at a time — the call site at which each surface hands its
flag on toward an extraction (the marker's items, the freshness marker, `gebra_graph`,
`gebra_verification`, `gebra verify` and `gebra snapshot` by reference and by `--import`, and
`gebra diff`'s sides) and the closing report's read of the plugin's flag: each of the twenty
mutants left at least one test of the three modules red. The table is no census of the sites that
read a flag: among those it did not force are the three verbs' hand-off of the parsed flag to their
requests (`gebra.cli.app`), the CLI's three line gates and its usage checks, and the plugin's two
conditions on recording a line. Besides
this entry, §2's and §5's sentences on how a caller asks and EX-41's entry's sentences on the
flags changed.

### EX-44 — the cross-check asked for over the sample factories, pinned per factory

No extraction path is added and nothing under `src/` changes. DEC-47 §4 item (m) keeps one place in
the suite where a cross-check that is asked for runs over the repository's samples:
`tests/extraction/test_cross_check_census.py` asks for it (`cross_check=True`) over every
module-level `build_*` or `compile_*` factory of `tests/sample_workflows/` that can be called with
no argument, less an exclusion list in the test that names each factory left out with its reason —
the one fixture built for the builder path only (`sentinel_subgraphs.build_armed_mount_parent`,
which the test checks against its module's `BUILDER_ONLY` table), builders LangGraph's `compile()`
turns down, builders the builder reading refuses at the boundary before the cross-check, compiled
graphs with no builder, LangChain runnables and, on langgraph 1.0 and 1.1, two factories that need a
1.2 API. No excluded factory is called but the seven the builder reading refuses, which are built,
compiled and extracted with the cross-check asked for, and must each be refused with its pinned
reason, the builder-primary path entered and no gate. Every extraction runs inside the compiled
path's guarded child (`test_compiled.py`'s `_TRIPWIRE`, after its own assertions); the factories
are built, and the builders among them compiled, in its prelude, before it takes
`StateGraph.compile` away and arms `Runnable.invoke` and the sockets — a window in which the child
only counts the sockets constructed, so the prelude asserts that it constructed none.
`tests/cross_check_census.py` holds the child's half. Each extraction is counted by wrappers over
`_extract_builder_primary`, `_drawing_hazard` and `_draw`, each counting and then calling the
function it replaced — in the child, the child's own counting wrapper, which calls the library's —
with the same arguments, and the child asserts that each extraction of the
set took the builder-primary path once and entered the gate once inside it (EX-42's check, in the
child). The test pins per factory the record's outcome, the delta keys of a divergence where one is
warned, and what the extraction added to each of the samples' 26 ledgers — every module-level
`list` of `tests/sample_workflows/` whose name is upper-case — as exact sets; the ledgers are
emptied after each extraction and asserted empty when the next begins. Every armed node, router,
tool and model body of the census set records into at least one of seven ledgers before it raises
— `sentinel_graph.TRIPPED`, which every `SentinelExecutedError` writes as it is constructed, and
the conformance, CLI, digest, resolution, routing (`sentinel_routing.TRIPPED`) and travel-booking
families' own — and those seven are asserted empty for every factory, once the set is built and
once the child's own arms are done. `sentinel_routing_futures.TRIPPED` is held out: its bodies
raise `SentinelExecutedError` and so record into `sentinel_graph.TRIPPED` too, and the evaluation
of a string annotation writes `annotation-expression-ran` there — while the set is built, and by
the extraction's licensed read, which the census pins exactly. A stock runnable bound as a node
(`sentinel_digests.build_builder`'s two prompt templates) arms nothing and records nothing, and
the child's `invoke` raisers do not reach its own `invoke` (measured: a template's `invoke` run
under the guard trips nothing, on the project environment and cell 1), so a run of such a node
alone would not be seen here. What importing the samples, building the set and compiling it record
into the other ledgers is reported and not pinned; measured on the project environment only, in
a fresh interpreter, by phase: at import, the samples' own module code — the CLI module's import
marker, recording enum members read as their classes are made, a planted key compared; while the
set is built, the CLI fixture's factory marker, reads of recording labels and a router's string
annotation evaluated (by `add_conditional_edges`, in the fixture's own words); while it is
compiled, `compile()` reading recording labels. Its armed control, in the same child:
each of the 26 ledgers seeded with one record, and a `SentinelExecutedError` constructed and never
raised, each reported by the census's own measuring step on that ledger alone; a record seeded
between two steps reported by the second; and a default extraction counted entering no gate.
Nothing in it runs a node or invokes a graph.

At this landing the asked-for extractions of six factories of the set add ledger records, pinned.
Two are gebra's own reads, which a default extraction makes too (measured on the project
environment): the resolution seam's JSON-schema read of a tool's argument schema
(`sentinel_resolution.PROBED`) and the evaluation of a router's string annotation
(`sentinel_routing_futures.TRIPPED`), both §1 rule 3's licensed reads. Four are made only when the
cross-check is asked for, inside the drawing the gate admitted (`_draw`; none inside the gate —
measured on the project environment and cell 1): the `config` read of `sentinel_runtime`'s compiled
graph of the `ArmedConfigCompiled` class, from `langgraph.pregel.main`; and, on three compiled
graphs whose instance dictionary holds a planted `config` — a recording `dict` binding a recording
`int`, a mapping keyed by a recording key, and the `config` entry held under a recording key — the
recorders' `__getitem__`, `items`, `__bool__` and `__eq__`, run from `langgraph._internal._config`
and `langgraph.pregel.main`: the drawing's reads of the compiled object's `config` that §5 names. A
card that removes one, or that changes what the gate admits over the samples, changes the census's
pins in its own change. Besides this entry nothing in §1–§3, §5 or the entries above changed.

### EX-31 — the drawing gate's key, the order, and the getter-free discovery

The compiled path's gate admitted any object that passed `isinstance(graph, Pregel)` and scanned
the drawing's scope with `get_subgraphs(recurse=True)`, and §4.1's discovery called
`get_subgraphs()` — so for a user subclass of `Pregel` or `CompiledStateGraph`,
`gebra.extraction.compiled` called the subclass's own `get_graph` and `get_subgraphs`, the scan a
mounted child's own getter, and LangGraph's drawing read a `config` property (PD-076 item 1;
DEC-44 §5 row 2). INTROSPECTION-SPEC §1 rule 3's key and order (DEC-44 §3.1, ratified 2026-11-28)
are what `compiled.py` tests first now (`_key_level`, `_order_walk`, `_discover_subgraphs`).

**The key.** (i) `type(obj) is Pregel or type(obj) is CompiledStateGraph`, against the two classes
the module's imports bind — no `==`, `in`, hashing lookup, `issubclass` or `isinstance`; an object
with no `Pregel` on its type's MRO keeps route 6's reason. (ii) the instance dictionary, read
through the owner-checked descriptor found at import on LangGraph's own classes (`Runnable`'s for
a graph at the pins, `PregelNode`'s own for a node), is an exact `dict` keyed by exact `str`s
holding no method set on the instance — a key naming a `function`, `staticmethod` or
`classmethod` a class on the type's MRO defines, the namespaces iterated through
`mappingproxy.items` — with `nodes` and `channels` exact `dict`s keyed by exact `str`s, each node
a `PregelNode` by identity, and `config`, `input_channels`, the two interrupt lists and
`trigger_to_nodes` plain data, walked through `dict.items`, `list.__iter__` and `tuple.__iter__`
with its own stack (a container met twice on the walk's path is not plain). No attribute of the
object is read to decide either clause; a reason names a type through `type_label` (the EX-19
entry; since EX-30 `naming.type_identity`, the same reading), which reads it through `type`'s own
descriptors.

**The order.** The gate's scope is the order's walk: each node's first `subgraphs` entry, read
from the node's instance dictionary as an exact `list` or `tuple`, is a level an `xray` drawing
reaches, and each is keyed before any getter or drawing is called — once, on a visited set of
`id()`s, so no level is hashed; a level met again on the walk's path is a cycle, and the `xray`
drawing is declined there. The compiled-only drawing (`xray=False`) keys the object alone. §4.1's
discovery keys the object and the children its own `get_subgraphs()` would test for truth before
it calls that getter (DEC-47 §4 item (l): a default extraction keys no other level); where the
order withholds the getter, the discovery is the order's own read — made only at a level whose
type passes (i) and whose instance dictionary is exact, a child's type alone taken — named
`node-subgraphs` in the record (`disclosures.SUBGRAPH_READS`); where neither can run, the record
says the getter was withheld.

**The fixtures** (`tests/sample_workflows/sentinel_gate_key.py`, asserted in
`tests/extraction/test_gate_key.py`): `MeasuredCompiled` — its own `get_graph`, `get_subgraphs` and
a `config` property — and its builderless twin `MeasuredPregel`, at the root and mounted under a
stock parent; `BareCompiled` and `BarePregel` (a subclass defining nothing); `ForgedCompiled` (a
body writing `langgraph.graph.state` as its module); `HookedCompiled` under `HookMeta`, whose
`__eq__`, `__hash__`, `__instancecheck__`, `__subclasscheck__` and `__getattribute__` record;
`ClassLiar` (no `Pregel`, its `__class__` claiming `CompiledStateGraph`), with and without a
builder; `TruthCompiled` (recording `__bool__` and `__len__`) at depth one and two; a `get_graph`
and a `get_subgraphs` set on a stock instance; a `RecDict` planted as the instance dictionary;
`DictBoundCompiled` (a class body binding `__dict__` as a recording property); a cyclic mount, with
`CompiledStateGraph`'s `__hash__` and `__eq__` and `Pregel`'s getter recording for the test; and a
recording member for each shape the key names — `config` holding a `RecValue` at a top-level key,
which LangGraph's merge tests for truth, a `RecNode` node, a
`RecStr` node name and channel name, a `RecList` interrupt list, a `RecStr` `input_channels` and a
`RecDict` `trigger_to_nodes` — each at the root and on a mounted child, asked and by default; a
stock `with_config()` copy holding a `RecValue` at a top-level key, handed in and mounted (and one
holding it in `callbacks`, outcome only: the merge passes that list on unread); and
the discovery's tripwire, `ForeignChild` under `ForeignMeta` (recording `__bool__`, `__len__`,
`__eq__`, `__hash__`, `__getattribute__`, both getters and the metaclass's hooks) beside a node
whose body holds a stock compiled child. Each recorder writes `(hook, first frame outside the
fixtures, nearest gebra frame)`; a control fires each hook family the fixtures record, directly,
and a census test parses the fixtures' `record(...)` calls so that none goes uncontrolled. Red
against the library at `53e725b`, on the project environment and the cell venvs of CI's three
pinned lines: 66 of the module's 161 tests on each (the 95 that pass there are the 65 controls,
the four stock graphs that still draw, and 26 default-path twins whose recorders that library's
default extraction does not reach); and by record, every fixture extracted asked and by default
against that library, 50 of the 82 fixture-arms on each of the four environments made a record
from a `langgraph` frame or from its gate, scan, discovery or drawing — none of the 82 on the
tree. A subclass that defines nothing, and the `dict`-subclass instance dictionary, have nothing of
their own run under either library — they carry no recorder of their own, or one that library's
drawing does not reach — so they are red by outcome; the subclass's root asked arm also recorded
other fixtures' metaclass hooks, which `abc` ran during that library's drawing. Nineteen mutants of the key, the walk and the discovery — a subclass admitted, the
method-set test or the plain-data walk dropped, a node of another type or a key of another type
admitted, the walk one level deep or without its cycle test or keyed on the levels themselves,
`isinstance` before the key, the getter called without its children keyed or by a §4.1 read, the
order's read at a level foreign by (i) or named as the getter — each turn a test red. Green, each
shape is declined when asked, or refused with no builder, with no record
whose nearest gebra frame is the key, the walk, the discovery, the gate or the drawing and none
made from a `langgraph` frame; each record the fixtures make is attributed to one of the
extractor's own reads DEC-44 §3.5 names, listed in the test module (`OWN_READS`): the §2
dispatch's class checks and `builder` read, the §4.1 reads of `checkpointer`, the interrupt lists
and `node_error_handler_map`, the direct-mount read's `isinstance`, the stock-runnable
classification's, and the contract and digest walks' reads of a bound object.

**Existing fixtures the key newly declines**, each named with its clause in the test module
(`NEWLY_DECLINED`) and pinned where it was pinned before: the sample factories
`sentinel_runtime.build_armed_config_compiled` ((i)), `build_planted_config_compiled` and
`build_planted_config_key_compiled` (non-plain `config`, (ii)) and
`build_planted_config_attribute_key_compiled` (a key that is not an exact `str`, (ii)) — EX-44's
census pins each as declined, its former `langgraph` ledger records gone; the builderless
`ArmedConfigPregel` and `ArmedRuntimePregel` ((i)), the planted `Pregel` dictionary and key ((ii)),
refused (`sr.REFUSED_BY_THE_KEY`); EX-41's rows A9a and A9b (non-plain `config`), A10, B3, T,
S-step and S-capture (a user subclass at the root or at a level the drawing reaches), B1 and B2 (a
`str`-subclass channel or node name) — its `ASKED` pins declined, and its default pins of rows B3
and T emptied, their recorders' control being LangGraph's own drawing (`DRAWN_PAIRS`); and the
getters `test_compiled.py` set on stock instances ((ii)). The drawn-reading tests that handed in
authored drawings through `drawn_pregel` and `drawn_compiled` — a `get_graph` set on the instance
— hand stock objects to the key now and replace only `compiled._draw` (`sc.drawing_stand_in`);
the tests of a raising, missing or odd getter replace `Pregel`'s own function for their duration,
a stock class altered in the process, which DEC-44 §3.5 places outside the key. EX-41's guarded
child arms the walk (`_order_walk`) where it armed the scan.

**Not closed here** (DEC-44 §3.2, §3.5, §3.10): a user subclass bound as a node's object outside
that node's `subgraphs` — one compiled with `checkpointer=False`, which LangGraph's discovery
skips — is no level the walk keys, so its stock parent is admitted and, on langgraph 1.2.22, the
drawing reads the bound subclass's `tools_by_name` through its own attribute access (measured on
the project environment and cell 3; on 1.0.10 and 1.1.10 the drawing made no such read) — route 9, which
DEC-44 §3.2 tests and EX-35 lands (since EX-35 such a bound subclass is declined — §4's EX-35
entry); the extractor's own reads made before or without the
gate — the dispatch's `builder` read and `get_graph` test, the §4.1 reads, the contract walk, the
class checks and the `abc` hooks they reach (the metaclass `__subclasscheck__` of every `Pregel`
subclass in the process, the fixtures' own among the records) — run on a foreign object as
before; what DEC-44 §3.2 tests of an admitted object — its bound objects, node `metadata`, value
types, writers and entries by identity, cached node values and node members — is EX-35's; as of
EX-31, the module-name trust of `_from_substrate` stood for channels, savers, mappers and key
functions (§5 states the boundary since EX-35, which compares key functions by identity); and a
stock class or a module attribute altered in the process is outside the key.

### EX-35 — what the gate tests of an admitted level: routes 8–11 and 13–15 and a node's own members

DEC-44 §3.2 (ratified 2026-11-28): admission by the key (EX-31) does not end the gate's work,
because a stock level holds the author's objects and LangGraph's drawing reads them. Before this
card the gate admitted a drawing that ran an author's code at positions A1-D44 names — a reducer
channel's operator the drawing writes (route 14, PD-087), a managed value's `get` (route 15), a
reducer's value type constructed (route 13), a node's `metadata` (route 8) and bound object
(route 9), the labels, channels, values and payloads of the static and registered writes
(routes 10–11), a node's planted instance dictionary's own methods, a method set on a node, writer or
saver — and a node's own members: an author's cache or retry policy's truth hook, a key function
handed to task preparation, the identifier read through a node's bound function, a `list`-subclass
`tags`, and on langgraph 1.2.22 an author's trace policy and timeout and a `Send`'s timeout
(PD-089 §1, PD-092). `compiled.py`'s gate now tests each position at every level the order's walk
admits (`_level_hazard` and the functions after it).

**The reads.** Each object is tested by its type, read by `type` and its own descriptors,
before anything of it is read; the members of a level, a node, a bound object, a writer and a
saver come from an instance dictionary read through the descriptor DEC-44 §3.1 names — found
along the type's unbound MRO, a class body's own `__dict__` passed over, an object whose MRO
holds such an entry but no owner-checked descriptor failing — and those of a write entry, a
policy or a reducer channel admitted by identity through its own class. The tests: by identity (`PregelNode`, the three write-entry classes,
`Topic`, the two managed-value classes, `BinaryOperatorAggregate` and, where the line has it,
`DeltaChannel`, `CachePolicy`, `default_cache_key`, `RetryPolicy`, `RunnableCallable`, and on a
line that has them `TracePolicy` and `TimeoutPolicy`), by the module its class's own namespace
names (a channel, a checkpointer — a `BaseCheckpointSaver` found by identity on its unbound MRO —
a writer, a bound object, a cached `node`, a value type), or by a function's own `__module__` slot
(a write mapper). Containers are exact `list`s, `tuple`s and `dict`s iterated by the built-in
types; a written channel or label is a `str` whose type takes `__hash__`, `__eq__`, `__ne__`,
`__lt__` and `__gt__` from `str` itself and, for a channel, one the level holds, and a `Send`
target an exact `str` naming a node the level holds, each compared by `str`'s own equality over
the names, iterated; a value type is stripped of
`Annotated`, `Required` and `NotRequired` through `object.__getattribute__`. The writers'
container test replaces the gate's `isinstance(entries, Iterable)` (PD-086 §10 item 10). Each
node-member test binds on a line that has its own member: the trace-policy test where
`PregelNode.__init__` takes `trace_policy`, the node-timeout test where it takes `timeout`, the
`Send`-timeout test where `Send` declares a `timeout` slot — at the pins langgraph 1.2.22 has all
three and 1.1.10 and 1.0.10 none. Reasons name a type through `type_label`, which reads it through
`type`'s own descriptors, and a class held in `channels` through `class_label`, with the same
readers (since EX-30 `naming.type_identity` and `naming.class_identity`, the same readings).

**The fixtures** (`tests/sample_workflows/sentinel_gate_tests.py`, asserted in
`tests/extraction/test_gate_tests.py`): one author object planted at each position — 71 shapes,
63 on langgraph 1.0.10 and 1.1.10, where the seven trace-policy and timeout shapes and the
`DeltaChannel` shape are not built — each extracted at the root and one `xray` level down (a
stock `StateGraph` parent mounting it), asked for the cross-check (with EX-42's
`drawing_gate_tripwire` marker) and by default; among them the card's forged-module bound object
and writer whose class bodies bind `__dict__` (no owner-checked descriptor on their MRO), a
non-class member of a hand-built level's `channels` whose class records `get` and `__class__` and
names a `langgraph` module, read by a node (route 15), a `DeltaChannel` written by a node on a 1.2
line, every carrier of a written channel (invoked, static and registered entries, the cached
`flat_writers`, a non-`PASSTHROUGH` tuple entry, the `str` input channel), invoked and registered
`Send`s, and a `writes` container of a fresh non-iterable type beside an `Iterable` subclass
whose metaclass records `__subclasscheck__` — the hook the gate's former `isinstance(entries,
Iterable)` reached on a miss (PD-086 §10 item 10). Each recorder writes `(hook, first frame
outside the fixtures, nearest gebra frame)`; a control fires each recorded hook directly, and a
census test parses the fixtures' `record(...)` calls so that none goes uncontrolled. Green, on
the project environment and the cell venvs of CI's three pinned lines: every shape declined — refused at the
object boundary for a builderless root — with the gate's own reason, and nothing recorded at
all, the gate's tests, a drawing and the extractor's own reads included (so no record is left
to attribute to one of the extractor's own reads), no node body run; the IR and `graph_version`
those of the default extraction; by default, no gate entered and the record not requested. An
`async` node with a cache policy whose function's names are recording `str` subclasses is kept
drawn with nothing recorded, asked and by default. Red against the library as found at `7711b35`
(the module run there, and every shape extracted there with its records): on langgraph 1.2.22,
141 of the 142 asked arms and all 71 gate-alone tests fail; on 1.0.10 and 1.1.10, 125 of 126 and
63 of 63. By record — the asked arm made a record from the gate or from a `langgraph` or
`langchain` frame, or ran a body — 129 of the 142 on 1.2.22 and 107 of the 126 on 1.0.10 and
1.1.10. Red by outcome only (that library drew them, or took a drawing that then failed inside
LangGraph, and recorded nothing): a `str`-subclass tag (DEC-44 §5 row 18 measured nothing run
for one), a bound object's `name`, a `dict` subclass planted as a bound object's, a writer's and
a saver's instance dictionary (by CPython's source, not measured: attribute lookup reads such
a dictionary at C level), and a `ChannelWriteTupleEntry` in a registered declaration; on 1.0.10 and 1.1.10
also the three `tools_by_name` route-9 shapes, whose drawing reads no such member there. Not red:
a planted node instance dictionary one level down, which EX-31's order already declined there
and declines now (its walk reads each node's instance dictionary at every level an `xray`
drawing reaches); its root arm is red by record. Forty-two mutants of the gate's tests in
`compiled.py` — each test dropped or weakened, a provenance read moved back onto the object, `isinstance(entries,
Iterable)` restored, the `DeltaChannel` arm dropped — each turn the module red on a scratch copy
(`docs/plan/artifacts/EX-35/out/mutants35-final2.txt` in the maintainers' development-process
repository).

**Stock shapes** (`tests/sample_workflows/stock_drawn_shapes.py`): DEC-44's own census builders,
PD-085 §2.14 and §16 N4 — forty-three shapes on langgraph 1.2.22 and 1.1.10 with
langgraph-prebuilt, thirty-nine on the 1.0.10 cell — are each drawn before and after a first
extraction has filled LangGraph's cached `flat_writers`, `node` and `input_cache_key`, with the
identical `graph_version` a second time, but for two declined before this card and as before: a
child compiled with `checkpointer=True` (route 2's reason, until EX-34 — drawn since, §4's EX-34
entry) and a root schema with a reducer (route 5). PD-085 §2.3's bound objects are decided as its (b) `langgraph` column
says: a function, an `async` function, a `functools.partial`, a `ToolNode` and a compiled child
admitted by the gate; every LangChain runnable object, and every author runnable whose class the
module-name test does not read as LangGraph's, declined (DEC-44 §3.7's qualifier: one whose class
names a `langgraph` module is the residual below).

**Existing fixtures this card newly declines**, pinned where they were pinned: EX-41's rows A1–A8,
A11, A12 and, on 1.2.22, A13 (each performed before — with the author's code recorded, but for A4
on 1.0.10 and 1.1.10, whose drawing reads no `tools_by_name` there and recorded nothing — and now
declined with an empty recorder set) and the stitching rows S-branch, S-assign, S-bound, S-configurable, S-author and
S-none (a node bound to a LangChain runnable object), and the row the direct caller's `Dispatch`
asks for (A1's); EX-44's census factories `conformance.build_resolved`,
`sentinel_digests.build_builder` and the five `sentinel_resolution` factories (route 9's price),
and `sentinel_compiled.build_armed_cache_policy_graph` with route 3's new reason; the gate's
internal-helper tests in `tests/extraction/test_compiled.py`, re-carried — a node whose writers are
no exact container is now a hazard, and a `str`-subclass label is admitted only with `str`'s own
five slots.

**Not closed here** (DEC-44 §3.5, §3.10): the module names the tests trust where they do not test
identity — a bound object, writer, saver, channel, value type or cached `node` whose class body
names a `langgraph` module, and a mapper whose `__module__` slot does: an author `Runnable` naming
`langgraph.pregel.fixture`, bound as a node with a recording `tools_by_name` property, is admitted
and the property ran from `langgraph.pregel._draw` on the project environment and cell 3, nothing
on cells 1 and 2 (measured, `test_the_module_name_trust_still_admits_a_class_naming_langgraph`);
what the classes, the sentinel and the function compared by identity hold, if altered in the
process; the hooks `abc` runs when a class check misses, in the drawing's checks and the
extractor's own; a read at a position neither addendum names; and the extractor's own reads made
before or without the gate (§4's EX-31 entry). The drawn path is not free of the author's code.

### EX-37 — routing declarations that are empty or unreadable: the sort, the refusal and two more holders read

No extraction path is added; `builder.py`'s three routing sites change what they emit for a
declaration that is empty or of a type the sort does not read (DEC-45 §3), and two reads are new —
the built-in iterators of the dict keys view type and of `deque`. **The sort** (DEC-45 §3.4;
`_branch_ends`, `_declared_destinations`, `_sequence_members`) reads `ends is None`, `type(ends)`
and `issubclass(type(ends), C)` with `C` the built-in `dict` — and at a node `tuple`, `list`,
`set`, `frozenset`, `type({}.keys())` (taken from an exact `dict`, never from the holder) and
`collections.deque` — types whose metaclass is `type`, so a holder class's metaclass is never
consulted, and never `isinstance` or an `abc` class; an admitted holder's members are read through
the built-in type's own unbound accessor — `dict.items`, `tuple.__iter__`, `list.__iter__`,
`set.__iter__`, `frozenset.__iter__`, and, new, `dict_keys.__iter__` and `deque.__iter__` — so no
method of the holder, of a key or of a member runs, and "empty" is what that read finds, never a
truth test or `len()`. A holder of any other type is read for nothing but its type: at a router
and the conditional entry it is refused (`construct-not-carried`, by the type alone, empty or not),
at a node it is a `dynamic` edge with no `condition` and one `routing-declaration-unreadable`
emitted from the type test alone — the node's return hint is not read and its name is not
rendered on that path. **The type naming and the name rendering, EX-30's routes, closed by
EX-30.** The refusal's message and the node's warning name the holder's type through
`gebra.naming.type_identity`, which until EX-30 reached its lookup of `__module__` in the type's
namespace and its rendering of a `str`-subclass or non-`str` `__module__` value and of a
`str`-subclass `__qualname__` — EX-27's residue (3). The refusal's message also carries the
router's message prefix (`router '…' on node '…'`, `entry router '…'`), which until EX-30 was
the `repr()` of a `str`-subclass node or branch name itself, rendered for every router before
its `ends` is read — EX-30's route (2) — and is now the `repr()` of the name's built-in `str`
reading (§4's EX-30 entry). The refusal adds no rendering of a
name (measured: a `RecordingName` branch and source with an unread `ends` record no call their
twins with a one-entry `dict` do not); the node's warning renders none (its location is the node's
id, and a `RecordingName` node with an unread `destinations=` records exactly what its twin with
none does).

The fixtures. `tests/sample_workflows/sentinel_declarations.py` builds each holder at every site
that can hold it — a router and the conditional entry through a `path_map` whose own `copy()`
returns the holder, a node through `destinations=` — and every one of them joins
`sentinel_graph`'s `EXTRACTABLE_BUILDERS` (26, `dec45-*`) or `REFUSED_BUILDERS` (24), so this
path's guarded child extracts each under `LABEL_READS` and `TRIPPED`: an empty `RecordingEnds`
(`ClassRecordingEnds`, whose `copy()` and `__class__` record too);
`LyingFullDict` and `LyingEmptyDict`, `dict` subclasses whose own `__bool__` and `__len__` disagree
with what they store (DEC-45 §5 rows 17–18), each with its form asserted; `RecordingMapping`
(`ClassRecordingMapping`, its `__class__` recording); a `MappingProxyType` over a
`RecordingMapping`; `dict.keys()` of `RecordingDict` and the keys view of
`RecordingOrderedDict` reordered by `move_to_end`, each holding `RecordingName` keys;
`RecordingDeque` (a `deque` subclass under `RecordingMeta`, recording its own methods, a `__class__`
property and `__getattribute__`), empty and not, holding `RecordingName` keys; `LyingDeque`, whose
own `__iter__`, `__len__` and `__bool__` say it is empty — read at a node by what it stores, the
`deque` and the keys view refused at a router and the entry; `ClaimsDeque` and `ClaimsKeysView`,
plain classes whose recording `__class__` property answers `deque` and the dict keys view type (the
route an `isinstance` would take), and `RecordingKeysView`, a `collections.abc.KeysView` over a
`RecordingMapping` (the holder an `abc` test would admit), each unread; `PlainHolder`, a plain
class outside every `abc` class's subclass tree and registry, whose metaclass `RecordingMeta`
records every `__getattribute__` call unfiltered (armed once the module's classes are defined) and
its `__eq__`, `__hash__`, `__repr__`, `__str__`, `__format__`, `__subclasscheck__` and
`__instancecheck__`, at all three sites; a recording `str` subclass (`RecordingStr`), an empty
`RecordingTuple` (`ClassRecordingTuple`) and, builder path only, a generator whose body records, as
`destinations=`; a keys view and a `deque` holding a `RecordingDecision` member, refused
`unrepresentable-node-id` as their tuple twin is; and a keys view, a `deque` and a tuple holding
`EndKey`, a `str` subclass equal to `END` that records its hash and comparisons with the module
whose code made the call. Every holder class the module defines records a `__class__` property:
`ClassRecordingEnds`, `ClassRecordingMapping` and `ClassRecordingTuple` subclass `sentinel_graph`'s
recorders to add it (`ClassRecordingEnds` also a `copy()` returning its own class), and
`RecordingStr`, a `str` subclass, records it beside its own container, comparison and rendering
methods. `RECORDER_CONTROLS` fires every recording hook the module defines once.
`tests/extraction/test_routing_declarations.py` runs `tests/routing_declarations_tripwire.py` in
the compiled path's guarded child: the prelude builds each shape twice and compiles the second
where `compile()` accepts it, and empties the ledger after both; the probe extracts each on the
builder path and, where it compiled, by default and with the cross-check asked for, taking
`graph_version()` where a document results, the ledger emptied before each extraction — and every
extraction, refusing or not, records nothing. By default no compiled extraction enters a gate or
takes a drawing; asked, each that produces a document enters the gate once (DEC-47 §4 item (k),
counted in the child), and the documents carrying `dynamic` take the drawing and then decline the
comparison.

**The substrate's reads at build and at `compile()`** — the author's methods LangGraph runs before
extraction starts, which is why each test empties the ledger after both (measured per shape on the
library's environment and cells 1–3 alike): building runs a `path_map`'s own `copy()`
(`from_path`) and hashes and compares a key held in a `dict` or `OrderedDict` at construction, and
LangGraph's `add_node` evaluates the node function's string annotations (measured on the library's
environment); `compile()`, at a node, runs the holder's `__bool__` and `__iter__` (`validate()`'s
`if spec.ends:` and its loop), reads a non-`dict` holder's `__class__` (`_control_static`'s
`isinstance(ends, dict)`), runs a `dict`'s `items()` and a key's `__eq__`, `__hash__`, `__str__` and
`__format__`, iterates a generator (so its body runs — which is why that fixture is the builder
path's alone), and for a `KeysView` its `__len__` and the mapping's `__iter__` and `__len__`; at a
router and the entry, the holder's `__bool__`, `values()` and, for some, `items()` (`validate()`,
`BranchSpec.run`), or `compile()` refuses a holder with no `values()` (`AttributeError`; those
shapes are builder-path only).

**EX-28's residue (1), worded for every `destinations=`** (DEC-45 §4). A key equal to `END` stays
the static write's channel object for every `destinations=` — a keys view, a `deque` and a tuple as
well as a `dict` — and LangGraph's own drawing runs a `str`-subclass key's `__eq__`, `__ne__` and
`__hash__` from `langgraph.pregel._draw`, and sorts it, running its `__lt__` or `__gt__` from the
same module — which one, or both, depending on the process's string-hash seed (measured on a
direct `get_graph()` of the compiled graph over `PYTHONHASHSEED` 0–11, on the library's environment
and cells 1–3; pinned by `test_the_drawing_compares_and_hashes_an_end_key`). EX-28's recorder kept
no ordering hook, so the sort is new to this record. No extraction reaches it on the
landing tree: by default no drawing is taken (DEC-47), and asked, the gate declines that drawing,
its reason naming the write's channel type, before any call — pinned by the child's report.

**The `abc` residual, re-measured at this landing** (DEC-45 §3.4, §5 row 19; routed, not ruled). A
`Mapping` subclass defined in the process whose metaclass records `__subclasscheck__` is reached
during extraction through the `abc` machinery, from reads that are not reads of the holder — the
same hook fires when the class is defined and held nowhere in the graph. Measured in one process
per environment — the class held as a node's `destinations=` (`kind: dynamic`), then as a
router's `ends` (refused), then held nowhere — on the library's environment (CPython 3.13.3,
langgraph 1.2.22) and cells 1–3 (CPython 3.12.13; langgraph 1.0.10, 1.1.10, 1.2.22). As the
node's declaration: on the builder path, pydantic's model construction (`pydantic.main`) on all
four; on the compiled path by default, on langgraph 1.0.10 and 1.1.10 only, gebra's own
`_error_handlers` (`isinstance(declared, Mapping)` on the `None` those lines answer for
`node_error_handler_map`); asked for the cross-check, on langgraph 1.2.22 only, LangGraph's
drawing (`langgraph._internal._config`, `langgraph.pregel._draw`). Held nowhere: pydantic's
model construction on the builder path, on all four. As the router's `ends`: no route on any
path. By source, the refusal is raised in the builder reading, which the compiled path runs
before any compiled-level read (`compiled.py:319`). These are `abc`'s negative-cache walks, so which
read reaches the hook first depends on what the process checked before. `PlainHolder`'s metaclass,
outside every such tree, records nothing in any extraction.

**Child levels** (DEC-45 §3.2 (d)): a declaration inside an expanded child is read by these rules
at its own level, and an unread router or entry declaration there leaves the child unexpanded and
disclosed `child-refused`. EX-21's entry carries those levels' tripwires, the two new holders
among them.

**Not closed here.** `compile()` runs a holder's own methods and its keys' (above) — the
substrate's, before extraction; the type naming and name rendering were EX-30's, which closed
them; the `abc` residual
is routed by PD-086. A holder admitted by subclass is read by what it stores, while LangGraph's
validation and drawing read it through its own methods, so what is validated and drawn can differ
from the extracted declaration (DEC-45 §3.4; `LyingDeque` adds one `builder-compiled-divergence`
asked for the cross-check).

### EX-39 — drift test 13: LangGraph's drawing taken with the gate set aside, on test 13's own fixtures

DEC-44 §3.6 (ratified 2026-11-28) rules a thirteenth drift test, the drawing's reachable surface,
and with it the one place that record has `get_graph()` taken with the gate set aside: test 13's
soft half, which owes this entry. No extraction path is added and no library code changes; the
test lives in `tests/version_drift/` (`test_drawing_reachable_surface.py`, its fixtures and
machinery in `reachable.py`, its recorded inventory in `reachable_inventory.json`, loaded by
`inventory.py`). PD-095 records the readings the test takes.

**The fixtures.** `reachable.FIXTURES` is a closed registry whose reused shapes are named one by
one (`GATE_SHAPE_NAMES`, `KEPT_NAMES`, `KEY_SHAPE_NAMES`): EX-35's shapes
(`tests/sample_workflows/sentinel_gate_tests.py` — every shape present on the line and the kept
`async` shape, each at the root and one `xray` level down), EX-31's (`sentinel_gate_key.py` — its
fifteen shapes at the root and on a mounted child, the discovery tripwire, the foreign root, the
truth child at depth one and two, the `with_config()` copy at the root and mounted), and six kinds
of the module's own, each at the root and one level down: a builderless `Pregel` whose `__root__`
channel holds a recording value type (A1-D19 route 5); a builderless `Pregel` whose node registers
a declaration holding EX-35's recording `forged_slot_mapper` (A1-D44 route 11); a truthy author
object with a recording `__getattr__` and no truth hook as a node's `trace_policy` (PD-085 §19 — on
a line that has the member); an exact `TracePolicy` holding recording processors (on a line that
has it); a `StateGraph` whose node body, router, author reducer on a state key and, where
langgraph-prebuilt imports, `ToolNode` tool record into a body ledger; and a `RemoteGraph` — 192
fixtures on langgraph 1.2.22, 172 on 1.0.10 and 1.1.10.
`test_the_registry_names_every_shape_its_source_modules_define` fails when either shape module
defines a shape the names leave out, so a shape a later card adds there reaches this drawing only
through an edit to the names — an edit to this test, which owes this audit's review. EX-35's
module-name residual (`forged-module-runnable`, an author runnable whose class body names a
`langgraph` module) is the one shape left out by name: DEC-44 §3.5 leaves the module-name trust
outside the gate, its `tools_by_name` property runs in the drawing the gate admits on 1.2.22, and
EX-35's `test_the_module_name_trust_still_admits_a_class_naming_langgraph` pins it.

**The soft half's conditions (DEC-44 §3.6), each as held:**
- *The drawing taken directly, in the test's own code, never through `gebra.extract()` or a switch
  in the library.* `reachable.draw_directly(name)` calls the fixture's `get_graph(xray=True)` — the
  call the cross-check makes — itself. `reachable.py` imports nothing of `gebra` (parsed and
  checked by `test_the_soft_half_takes_test_13s_own_fixtures_only`), no soft-half read may have a
  `gebra` decider (asserted per drawing), and no library module changed.
- *On test 13's own fixtures only.* `draw_directly` takes a name from `FIXTURES`, builds that
  fixture itself and draws it; it takes no object, and an unknown name raises `KeyError`. One
  control, `test_the_drawing_is_taken_with_sockets_refused`, adds a fixture of its own to the
  registry for that test alone.
- *Never on a network-backed shape at any level.* The two `RemoteGraph` fixtures are marked not
  drawable and `draw_directly` refuses them with `ValueError` (tested). A walk of every fixture's
  levels — type identity along the unbound MRO; instance dictionaries read through the
  owner-checked descriptor (a `getset_descriptor` of exact type owned by the class whose namespace
  holds it, found by iterating that namespace with an exact-`str` key test), `dict`'s own
  accessors and exact containers; each node's bound object and `subgraphs` — finds a `RemoteGraph`
  in those two and in no other, each fixture built with sockets refused and none trying one, and
  nothing of a fixture's own recorded during the walk
  (`test_no_drawable_fixture_holds_a_network_backed_object`).
- *With sockets refused.* `reachable.sockets_refused()` replaces a socket's `connect`,
  `connect_ex` and `sendto` and the module's `create_connection`, `getaddrinfo`,
  `gethostbyname`, `gethostbyname_ex` and `getnameinfo` with functions that record the attempt
  and raise `ConnectionRefusedError`, for the fixture's build and its drawing, and puts them back
  after; each half asserts no attempt. One control fires each of the eight, each only after
  checking that the guard has replaced it — so a broken guard sends nothing anywhere — and checks
  all eight restored; a second shows that check — a method read off the socket's class —
  reporting each of the eight unguarded outside the guard and guarded inside it, by attribute
  reads alone; a third tries a name lookup from inside a drawing, through route 8's `metadata`
  length, and sees it refused and counted. The guard covers those entry points; it is not a
  sandbox.
- *Feeding no golden and no extraction.* The drawing's return value is dropped; what the soft half
  keeps is what the recorders recorded, compared with the inventory.
- *A recorded node-body, router, reducer or tool call fails both halves.* Node bodies, routers,
  state-key reducers and the tool append to a body ledger (EX-35's and EX-31's `BODIES`, this
  module's own) and raise or return their first argument, so a call the compiled path swallows
  still leaves its trace; both halves assert every ledger empty, as does the module's autouse
  fixture, and a control runs this module's five bodies and each shape module's `body` once to
  show the ledgers live. Route 14's operator is the recorder at route 14's position — EX-35's
  `author_operator` — so the drawing's call of it is a recorded call, inventoried, as are the calls
  routes 3, 4, 11 and 15 name (a key function, an invoked entry's mapper and a registered
  declaration's, a managed value's `get`); an author reducer on a state key, which no route calls,
  is a body. PD-095 records this reading of DEC-44 §3.6's "reducers".

**What the soft half ran, measured** on local environments built to CI's twelve cell pins (CPython
3.10–3.13 × langgraph 1.0.10, 1.1.10, 1.2.22) and on the project environment (CPython 3.13.3,
langgraph 1.2.22): no body ran and no socket was tried; the recorders the fixtures plant recorded
341 distinct reads (a hook and its reading module, per fixture) over the 190 drawable fixtures on
1.2.22 and 308 over the 170 on 1.0.10 and 1.1.10 — the same set on every environment of a line,
and for `PYTHONHASHSEED` 0–11. Among them are the calls routes 3, 4, 11, 14 and 15 name, the value
types routes 5 and 13 construct, and the members routes 7–10 and 12 read. *(Added at GOV-19,
2026-12-09: on langgraph 1.3.0 with langchain-core 1.9.2 the soft half ran on local environments
built to cell 4's pins, CPython 3.11, 3.12 and 3.13, with the same result — no body ran and no
socket was tried, and the recorders recorded the same 341 reads over the same 190 drawable
fixtures as on 1.2.22, the same on every environment and for `PYTHONHASHSEED` 0–11; the 1.3
line's inventory records them.)*

**Attribution, and what the inventory leaves out.** While `reachable.capturing()` is active, each
shape module's `record` is rebound to one that keeps the module's own arming — a recorder records
only while its module is armed, as in that module's own tests, and each module's builders arm it
last — and the module's own recorders record whenever a capture is active. Each record carries
its hook, its reading module (the nearest frame outside the fixture modules and the standard
library; `probe` for `draw_directly`'s own call) and its decider (the nearest `gebra` or
`langgraph` frame). Two kinds of read are kept out of the inventory. A read CPython makes itself
through `functools._unwrap_partialmethod` — `inspect`'s code-flag tests ask a bound object for
`__partialmethod__` there from CPython 3.13, and not on 3.10–3.12 (measured;
`test_only_the_interpreters_own_read_is_left_out_of_the_inventory`). And a metaclass hook `abc`'s
own machinery runs — a recorder handed a class, called from `abc` — for a class defined anywhere
in the process: its `__subclasscheck__` and attribute access in the walk over subclasses, and its
`__hash__` and `__eq__` in the caches' lookups (DEC-44 §3.5's residual). Which check reaches such
a hook first depends on what the process checked before — measured: a second soft-half run in one
process lacked the two `__hash__` reads the first one recorded, `ForeignMeta.__hash__` at the
discovery tripwire and `HookMeta.__hash__` at the metaclass-hook child, a cache's weak reference
keeping a class's hash once taken — so the mark drops the checked class's own metaclass hooks too.
The hard half sets nothing apart.

**The hard half** (`test_drift_drawing_reachable_surface`, asked, with the `drawing_gate_tripwire`
marker, and `..._by_default`, with no keyword): `gebra.extract()` of every fixture records nothing
whose decider is outside `ALLOWED` — the extractor's own reads, which INTROSPECTION-SPEC §1 rule 3
permits and DEC-44 §3.5 names among them the dispatch's, §4.1's and the contract walk's, each by
the `gebra` function that makes it: the dispatch's class checks and `builder` read, §4.1's reads of
`checkpointer`, the interrupt lists and `node_error_handler_map`, the direct-mount read's class
check, and the contract and digest walks' reads of a bound object and their class checks — runs no
body and tries no socket. Asked, every fixture enters the gate; on 1.2.22, 6 drawings are performed with nothing recorded, 141 declined with the gate's own reason and 45 builderless roots refused at the object boundary with it; on 1.0.10
and 1.1.10, 4, 128 and 40. By default no builder-primary extraction enters a gate and each records the
cross-check not requested. `test_the_allow_list_holds_what_a_foreign_root_has_read` shows the
allow-list in use: a foreign root's `builder`, `checkpointer`, interrupt lists and
`node_error_handler_map` read through its own attribute access, each by its `gebra` function.
Mutants on a scratch copy: each of six mutants of the gate — admitting every drawing, a decline that
is not the gate's reason, a default extraction that asks, route 9's, a node's own members' and the
channels' tests dropped — turns the hard half red; each of seventeen mutants of the machinery turns
a control red (the capture, its arming, the marks, the socket guard and its use, the registry and
its names, the network walk, the allow-list check, the soft compare); two census mutants each emit a
soft divergence, as the census is soft; and one, every class read as slotted, changes nothing on
today's lines, where every class it reads is slotted (`docs/plan/artifacts/EX-39/out/mutants3.txt`
in the maintainers' development-process repository).

**The census items** (`reachable.census()`, soft): the `Pregel`, `PregelNode`, write-entry, `Send`,
`Topic` and managed-value subclasses LangGraph defines (by the closure of `type.__subclasses__`, a
class counted only where the `langgraph` module it names binds it under its name) and every class
statement in the installed `langgraph` source naming one of those bases (read as text, so a
nested, a function-local or a not-imported subclass is counted too); the channel classes with an
instance dictionary; the truth hooks on the stock MROs; `CachePolicy`'s slots, `key_func` default
and `default_cache_key`; the functions LangGraph's source defines whose name holds `cache_key`;
what `PregelNode` stores for one `RetryPolicy` and for a list of them; `TracePolicy` and
`TimeoutPolicy`; which of the trace and timeout members `PregelNode.__init__`'s parameters and
`Send`'s slots hold; the fields `Send`'s hash takes and which of the two trace-policy truth tests
A1-D44's scan found the installed source holds (both read as text); and the string-mixin enum
first-definer facts. They are read by type, namespace and MRO reads, by constructing LangGraph's
own `CachePolicy()`, `RetryPolicy()` and two `PregelNode`s with LangGraph's own values, a
string-mixin enum class and a `StrEnum` class where the interpreter has one, and from text;
nothing of an author's runs.

**Not covered.** A read at a position no fixture occupies is seen by neither half; the metaclass
hooks `abc` runs and CPython's own reads are not compared; a recorder records only what it
overrides, so a `dict` subclass planted where attribute lookup reads it at C level records nothing
(EX-35's red-by-outcome shapes); the allow-list keys on the deciding function, so a new member an
allowed function reads would pass it (PD-095); and what the soft half's drawing runs on these
fixtures is what LangGraph's drawing runs.

### EX-30 — message paths: the type naming, and node and branch names read through their built-in `str` reading

No extraction path is added. Two routes on which composing a message reached an author's object
close (PD-067's owner rulings at EX-27's landing, item 4; PD-076 item 2 and its round-2 item 1;
CLI-12's never-invokes routing).

**The type naming** is EX-27's residue (3), where its fixtures are named. Outside digest input
it now substitutes a name UTF-8 cannot encode: `<unnamed>` for such a qualified name, the empty
package for such a module, in every message, warning `detail` and `extracted_from.source`. The
class identity written into digest input — the config surface's `provider` (`digests.config_form`
then; `digests._config_input`, which `config_form` hands its reads to, since EX-36) and Coercion
K's marker in `digests._coerce` (then; `digests._identity_marker`, which `_coerce` hands its
marker to, since EX-29), the only two call sites
(`test_only_the_digest_input_sites_read_the_unsubstituted_spelling`) — is read by
`naming.digest_type_identity`, the same readers without that substitution. Measured with
`sentinel_runtime.UNENCODABLE_NAMED`: a hand-set `__gebra_contract__`, an unreadable
`destinations=` holder and a prompt template (its gap warning, DEC-44 §3.4) of such a type made
`gebra.extract()` raise pydantic's `ValidationError` before; a workflow class named so filled
`extracted_from.source`, on the builder and compiled
paths, with a string UTF-8 cannot encode; a router's unread declaration held in such a type was
refused with a message UTF-8 cannot encode; and such an object handed to `extract()` was refused
with an `object_type` UTF-8 cannot encode (its message encoded). Each
now extracts with an envelope that encodes and reloads equal, or is refused with a message and
an `object_type` that encode
(`test_a_type_named_by_a_lone_surrogate_leaves_an_envelope_that_encodes`,
`test_a_refusal_naming_such_a_type_carries_a_message_that_encodes`); all were red before the
change. A model whose class identity holds a lone surrogate still made `gebra.extract()` raise
`CanonicalizationError` from the digest computation, as before (measured on the project
environment; DEC-44 §3.4 rules that case, and this card did not land it — EX-36 does, its entry
below).

**The names.** The builder reading takes every node and branch name it reads from a builder —
`nodes`, `edges`, `waiting_edges`, `branches` — as `"".join((name,))` (DEC-38 §3.5's read) before
it renders, sorts, compares or carries it, and carries each node's spec from its one pass over
`nodes`; the three `where` sites (`_read_declared_destinations`, `_read_conditional_entry`,
`_read_router`) and the two refusals that render a name (`_declared_destinations`, `_node_id`)
take that reading themselves, whatever their caller hands them; and
`gebra.ir.identity.escape_segment` copies a `str` subclass through `str.__str__` before its
emptiness test, its normalization and its two replacements. The fixture is `RecordingNodeName`
(`tests/extraction/test_message_paths.py`), a `str` subclass whose twenty-two methods — its
renderings, hash and comparisons, `__len__`, `__bool__`, `__iter__`, `__contains__`,
`__getitem__`, `__add__`, `replace`, `encode`, `partition`, `split`, `startswith` and `join` —
each record with the calling function (`test_every_recording_hook_records` fires each), as every
node and branch name of four shapes: three nodes with an all-of barrier and two routers on one
node, a conditional entry, a node's `destinations=`, and a router that targets START (builder
path only). Extracted on the builder path, and on the compiled path by default and with the
cross-check asked for, no call comes from any site the card names
(`test_a_recording_name_reaches_none_of_the_boxs_sites`), and on the builder path none comes at
all; each named site called directly with the name object itself records none
(`test_each_named_site_handed_the_name_object_itself_calls_none_of_its_methods`). The
`barrier-flattened` record's `detail` holds exact `str` names, and each document, warning and
refusal message equals its plain-`str` twin's
(`test_a_recording_names_document_and_records_are_its_plain_twins`,
`test_the_two_refusals_name_a_recording_name_as_a_plain_one`). A name whose own `replace`,
`__repr__` and `__format__` answer otherwise is read by what it stores — node ids, edges and the
barrier message are its plain twin's
(`test_a_name_whose_own_methods_answer_otherwise_is_read_by_what_it_stores`) — and a stock
`str`-mixin enum member used as a node name is rendered as the string it is, `'a'`, where its own
`repr()` gave `<_Named.A: 'a'>`, with its node id and the document's `graph_version` its plain
twin's (`test_a_str_mixin_enum_member_as_a_node_name_renders_as_its_value`). Run against the
library as it was before the change, each of these tests but the twins' comparison of
documents and warnings, which holds of the old reading too, and the recorder's control is red.

**What remains, stated rather than hidden** — what these fixtures and the archived probes
recorded, a floor, not a census. On the compiled path the folded-defaults read
(`compiled._folded_defaults`) still sorts the builder's node names, on the langgraph lines whose
builder holds `_node_defaults` (1.2 and 1.3), and looks each one up where a node default is set
(DEC-48 §5 row 16): the test's allow-list for calls admits that function alone, its shapes set
no default and record the sort's comparison, and a probe with `set_node_defaults` on langgraph
1.2.22 recorded the sort's `__lt__` and the lookup's `__hash__` there and nothing else. That
read, and the handler-map read's `__class__` read of an entry that is no `str`, are open on
PD-099 and are not this card's. A node or branch name that is not a `str` instance — which
LangGraph stores where the author's own object supplies one (from LangGraph's source) — takes no
built-in reading and is read as before but for the branch lookup's `__hash__`, which EX-30
removed: probed with such a key placed in a builder, extraction
raises `TypeError` out of the escaping as it did, and with a router `Runnable` whose `name` is
no string, pydantic's `ValidationError` as it did, its `repr()` still run by the router's `where`
string. The interrupt-gate reading renders, with `repr()`, a gate name it cannot make a node id
(`compiled._gate_ids`; from the code, not measured). The probes' outputs and the red run are
archived in the maintainers' development-process repository (`docs/plan/artifacts/EX-30/`).
EX-41's row B2 pins (`tests/extraction/test_cross_check_on_request.py`)
lose the pairs EX-30 removes: by default and asked, nothing on langgraph 1.0 and 1.1, and the
folded-defaults sort alone on 1.2 and 1.3, the row's recorder shown recording by its drawn
control where its set is empty. Mutation run: of twenty one-line mutants, each re-opening one
read, nineteen turn the new module red; the twentieth — the router sources' sort without its
key — differs only when two router sources share one text, which no fixture builds.

### EX-21 — a mounted graph read as its carrier's `subgraph`

`extraction/children.py` is a new path, with a §1 row. It runs after every level's §3 reading —
the top level's, and each expanded child's — so on the builder path and, through it, on the
builder-primary compiled path; the compiled-only and LCEL paths do not reach it. This path never
runs, draws or compiles a mounted graph; since EX-22 it asks one for its subgraphs, and only as
that card's entry (step 9) says. (A cross-check the caller asks for is another path's, unchanged:
where the gate admits the drawing, LangGraph draws with the
rest, and asks for its subgraphs, each mounted graph its own discovery finds, which one compiled
with `checkpointer=False` is not.)

**What is read of a mounted graph, in order** (DEC-39 §3.4, DEC-48 §3.1):

1. its `builder`, out of its instance dictionary — the descriptor `Pregel`'s unbound MRO carries,
   `dict`'s own iteration, an exact-`str` key test — and that value's type. Nothing of the
   author's runs. No `StateGraph` there, or one already being read at an enclosing level (compared
   by `is`), and the mount is left unexpanded with nothing more read of it;
2. its `checkpointer`, through the object's own attribute access, as §4.1 reads a top-level
   compiled object's: a property, `__getattr__` or `__getattribute__` of an author's subclass
   runs. `AttributeError` is the no-value case and leaves the mount unexpanded, its interior
   unread; any other exception propagates. The value is told apart by identity alone, against the
   three literals and among its type's MRO, and one outside the domain is named by
   `annotations.runtime.describe_declared` (DEC-49 §3.1);
3. that builder, by the §3 reading the top level's is read by — the direct-mount read of its own
   nodes included, so a mounted graph's mounts are read the same way;
4. `interrupt_before_nodes` and `interrupt_after_nodes`, through the object's own attribute
   access, by the function that reads a top-level compiled object's;
5. that builder's `__gebra_runtime__`, out of its instance dictionary by the read the top level's
   is found by. Nothing of the author's runs.

**What may run an author's code**, then, is what may run it at the top level, at each level it is
read on: beside the reads every node's bound object receives (EX-20's entry), the attribute access
of steps 2 and 4; what step 3's reading runs of a builder, among it attribute reads, class checks,
the own methods of the containers it holds, the evaluation of a string annotation and a tool's
JSON-schema hook; and what step 4's read runs of a list or of an entry of one, among it a list's
`__class__` and `__iter__` and its iterator's `__next__`, the `__eq__` of a `str` subclass held as
the list itself and, where it is not `"*"`, its `__repr__`, the `__repr__` of a `str`-subclass
entry with no node id, and the `__class__` of an entry that is no `str`. Whether
INTROSPECTION-SPEC §1's residual reaches a method of an entry, or the `__eq__` of a non-`str` key
of the instance dictionary that hashes as the member's name and that an attribute read asks, no
record says (PD-099): each is made and pinned, and ruled by nothing.

**The vectors** are `tests/extraction/test_child_tripwires.py`'s, each at four places — one and
two levels down, under a builder handed in and under a compiled graph. Each armed control is the
barred read, made by the test itself; it is in the same test but for DEC-45's holders and the
guarded interpreter, whose controls are tests beside them:

- *the domain test and the naming* (DEC-48 §4's first group; DEC-49 §3.1's two properties):
  eighteen values that record equality, hashing, truth, length, rendering, a class read, a read of
  or a comparison with their class through its metaclass, their class's name or module held by a
  recording `str` subclass, a module that is no string, a key of their class's namespace spelled
  or hashing as `__module__`, and what a list of one holds — none records while classified and
  named; and four no report could carry as they stand — an `int` past ±(2⁵³−1), a string, a class
  name and a module UTF-8 cannot encode — each named by text that encodes;
- *a subclass that shadows the member* (its second group): `checkpointer` as a property that
  raises `AttributeError` records one read and no read of the interior, where a refusal waits
  that the same child without the property is disclosed for; one that raises anything else
  propagates, as it does of the same object extracted itself;
- *every attribute read of the mounted object* (its third): over what the same object records left
  unexpanded — the reads every node's bound object receives, EX-20's entry — a recording
  `__getattribute__` records `checkpointer`, the two interrupt lists and, since EX-45,
  `node_error_handler_map`, once each, and nothing else; and one that is false, empty and equal to
  every object is expanded and asked none of it;
- *the instance dictionary* (its fourth): a recording `dict`'s own methods record nothing, over
  reads that find what it holds;
- *a key that only hashes as a member's name*, ahead of `checkpointer`, of either interrupt list
  or, since EX-45, of `node_error_handler_map`, or with that member absent: compared by the one
  function that reads that member, and by no other — and one hashing as `builder`, which is
  iterated for, by none;
- *the interrupt lists*: the calls above and the two entries that make none, pinned, and the
  same as the same child extracted alone;
- *the child's builder*: thirteen attribute reads — the §3 reading's eleven and, since EX-45,
  the folded-defaults read's two — each once, each by the function that makes it and
  each made of the same compiled graph extracted alone; of the containers it holds, the one method
  of its own that reading each of seven runs, and of `nodes`, on langgraph 1.2 and 1.3, the two its
  names' sort runs (EX-45); a key hashing as one of eight of its members, compared by each function
  that reads it but one that CPython 3.13 answers from a position it remembers; and, recording
  nothing, `str`-subclass branch names and edge ends and — but for the one comparison that sort
  makes of two — node names, a `__gebra_runtime__` property with a key hashing as that name and a
  value found under it, a builder equal to every other and one that only claims to be a builder;
- *a contract in a child's code*: a `compensation` hook held as a `str` subclass is written under
  the carrier's path with none of its methods run, and a contract of the author's own class is not
  copied, nor a compensation of theirs asked for its hook;
- *DEC-45's holders inside a child*: each refused shape leaves the child unexpanded, each other
  one is read at the child's level as it is alone, and none records;
- *what a drawing or a channel read would run*: a channel class, a saver and a cache key function
  of `sentinel_compiled.py`, none reached, while LangGraph's own drawing of the same child, the
  control, reaches each — asked for the cross-check, the drawing of the whole is declined for the
  child's sake;
- *every shape in a guarded interpreter*: DEC-45's and the subgraph fixtures' own child at every
  place — since EX-45 one bound and one with a handler map and folded defaults among them — with
  name resolution, sockets, `StateGraph.compile`, `Pregel.invoke`, `.stream`, `.get_graph` and
  `.with_config` and `Runnable.invoke` raising, nothing allow-listed; eleven armed controls.

`tests/extraction/test_child_expansion.py` holds the catch to §2's typed refusals: a planted
`RuntimeError`, `TypeError`, `AttributeError` and `BaseException`, and an `ExtractionError` of
each other reason — a §4.3 hazard's among them — propagate from one and from two levels down,
beside a refusal that is caught. A typed refusal that an author's own `checkpointer` or interrupt
list raises is no refusal of the child's reading, and propagates too, as does one a property of
the child's builder raises that holds something of the author's own — its class, its reason, its
message or a key of its dictionary — with none of it run.

**Read since EX-45**: a child's `with_config` binding, its `node_error_handler_map` and its
builder's folded node defaults, DEC-48 §3.2's three reads (EX-45's entry), which this landing left
unmade (DEC-49 §3.6). On the compiled path the drawing gate's key reads a mounted graph's `config`
for plain data, as before.

**The naming's limit** (DEC-49 §5 row N5): `describe_declared` learns that a text holds a lone
surrogate by asking Python's codec for UTF-8, so in a process that has replaced Python's own
`strict` error handler that handler runs, and its answer may leave the text as it was.

**What moved with it.** Drift test 13's allow-list and EX-31's own-reads table each gain
`children._read_checkpointer`, the function that reads a child's `checkpointer`. EX-20's fixtures
that must stay one node mount a `Pregel` with no builder now; EX-35's `not-a-saver`, one level
down, is expanded, its `checkpointer` warned and given no member, and records nothing as before.

### EX-45 — a mounted graph's binding, handler map and node defaults, read for its level

No path is added: `extraction/children.py` makes DEC-48 §3.2's three reads at every level a
document carries beneath its top one, on the builder path and, through it, the builder-primary
compiled path. They follow the five steps of EX-21's entry, and none is made of a mount left
unexpanded:

6. the mounted object's `config`, out of its instance dictionary, and `recursion_limit` out of
   that, by the read the top level's binding is found by (EX-19's entry). Nothing of the author's
   runs, within the naming's limit EX-21's entry states. The value is compared with what step 5
   found on that graph's own builder, and nothing else;
7. its builder's `_node_defaults` and `nodes`, through the builder's own attribute access, by the
   function that reads a top-level compiled object's folded node defaults
   (`compiled._folded_defaults`): an `isinstance` against `Mapping`, a sort of the node names, the
   three members of the defaults and, for each that is set, each name looked up and that member of
   its spec read;
8. its `node_error_handler_map`, through the object's own attribute access, by the function that
   reads a top-level compiled object's (`compiled._error_handlers`): an `isinstance` against
   `Mapping`, the map's `items`, and each key and value tested for `str` and escaped to an id.

**What may run an author's code** is what steps 7 and 8 run of it at the top level. A floor, not a
census (DEC-48 §3.9): a property, `__getattr__` or `__getattribute__` of an author's subclass of
the compiled graph or of `StateGraph`; the `__class__` of a map, of nodes or of a map entry that a
class check misses on, and the hooks `abc` runs then; a map's `items`, the `__iter__` and
`__getitem__` of one that defines none, and what an author's `items` answers; a nodes mapping's
`__iter__`, `__len__` and `__getitem__`; the reads of a defaults object's members and of a spec's;
the `__bool__` of a map entry that claims to be a `str`; of a `str`-subclass node name, its
`__lt__` or `__gt__`, `__hash__` and `__eq__`; and the `__eq__` of a non-`str` key of an instance
dictionary that hashes as the member's name. A `str`-subclass map entry or node name is escaped
from its built-in reading (EX-30), so its `__len__`, `__bool__` and `replace` do not run. Whether
INTROSPECTION-SPEC §1's residual reaches a method of an element no record says (PD-099): each
call is made and pinned, and ruled by nothing.

**What steps 7 and 8 raise** is the extraction's, at any depth and though it be a typed refusal:
the catch at a mount covers the §3 reading of the child's builder alone. They pass what they pass
at the top level — an `AttributeError` out of the map, `_node_defaults`, `nodes`, or a member of
the defaults or of a spec, or out of a map entry's class check, but not out of the map's `items`;
and a `TypeError` out of the sort, and a `NodeIdError` out of the escaping — and read what it hid
as absent. An `AttributeError` out of the map's or the nodes' own class read is the
interpreter's `isinstance` to let out or pass: CPython 3.10.20, 3.11.15, 3.12.13, 3.13.3, 3.13.15
and 3.14.6 let it out (measured 2026-12-11); on 3.13.18 the extraction did not raise it (CI's run
on pull request 40). Where the interpreter lets it out the vectors hold the extraction to raising
it; where it passes it, to the class read made and the holder read as absent. DEC-48 §3.2 names
the map's case as propagating (PD-108).

**The vectors** are `tests/extraction/test_child_provenance_tripwires.py`'s, at EX-21's four
places, each with its armed control in the same test:

- *the binding* (DEC-48 §4's fifth group): nine `config`s — a recording `dict` subclass holding a
  recording `int`, a `str`-subclass key, a key that hashes as the name, two objects that are no
  `dict`, and four bound values that are no `int` — and a `config` property, with and without a key
  hashing as that name: none records, over reads whose findings are written but for the
  `str`-subclass key's, which finds no binding and writes none;
- *the handler map* (its sixth): twelve maps, what each runs pinned in order and equal to what the
  same compiled graph extracted alone runs; a property; a `__getattr__`, reached where the object
  holds no such member; and an author's `Mapping` subclass whose `__subclasshook__` `abc` asks,
  once, of a map of a class it has not met;
- *the folded defaults* (its sixth): eleven plantings on a child's builder — properties for either
  member, a recording defaults object and defaults holding an object of the author's, nodes in a
  recording `dict` subclass or in no mapping, the last beside defaults and beside none, a recording
  spec, `str`-subclass names — pinned by the function that makes each call, none of them made that
  the same graph alone does not make; a key hashing as `_node_defaults`, ahead of it or with it
  absent, compared by that read alone; names that collide and compare from the right; and a
  `__getattr__`;
- *a mount left unexpanded*, for each of the four reasons: neither read made, no record and no
  binding written, beside the same recorders over a child that is expanded;
- *what fails*: thirteen points of the two reads at which an author's object can raise — each
  raises the author's own exception for the parent, a typed refusal among them, and reads as
  absent what the read passes — and three maps the read cannot take.

EX-21's own module gains the reads in its ledgers, above.

### EX-22 — a mounted graph's own subgraph discovery, a protocol mount, and the cross-check per level

No path is added. Three reads are, each where an existing path stands:

9. **a child level's discovery** — `extraction/children.py` makes it of every level a document
   carries beneath its top one, last of that level's reads, by the function that makes the top
   level's (`compiled._discover_subgraphs`), on the builder path and, through it, the
   builder-primary compiled path. Its order is INTROSPECTION-SPEC §1 rule 3's (EX-31's entry): the
   level keyed by its type, by `is` against LangGraph's two graph classes, and its instance
   dictionary through the owner-checked descriptor; each node's `subgraphs` out of the node's own
   instance dictionary; each first child keyed the same way; and only where all of them pass,
   LangGraph's own `get_subgraphs()` on that level, whose truth test of each first child runs on a
   child the key has admitted. Where the getter is withheld, the order's own read of each node's
   `subgraphs` (`node-subgraphs`), which tests no child for truth; at a level the key refuses by
   its type — a user subclass — neither, and the discovery reads nothing of it but its type. What the getter raises
   (`Exception`) is caught there, as at the top level, and the level's discovery is recorded as
   unreadable; anything else propagates. On a builder handed in this is the first call of a getter
   the extraction makes, and it is made of a mounted level only;
10. **the direct-mount read's protocol form** (`builder._mounts_protocol`) — `isinstance` against
    `PregelProtocol`, asked of a node's bound object that `isinstance` against `Pregel` did not
    admit: a mount that is a protocol implementation and no `Pregel` is `no-builder`, on both
    paths, and this read takes nothing more of it — no `builder` or `checkpointer` is looked for; of
    the object, extraction reads only what it reads of every node's bound object (EX-20's entry),
    the protocol form's own `__class__` added (`tests/extraction/test_child_tripwires.py`'s
    protocol-mount ledger). Its residual is the `Pregel` check's (EX-20's entry): the object's
    `__class__`, read through its own attribute access, and on a check of a type `abc`'s caches do
    not hold, the `abc` hooks of the protocol's subclass tree and registry and the hashing and
    comparison of the type (`tests/extraction/test_disclosures.py` pins the hooks and the type's
    `__hash__`; not pinned: `__eq__` on the type's next check, as EX-20's entry says of the first
    form) — one more such check of every
    node's bound object that is no `Pregel`;
11. **the cross-check per level** — asked for, the one drawing is compared with each expanded
    level, from the drawn ids beneath that level's carrier (`compiled._drawn_level_topology`): the
    drawing's `nodes` and `edges` read as the top level's comparison reads them (each id through
    `issubclass(type(x), str)` and `"".join`), then split and escaped as built-in strings. No other
    drawing is taken, so what the gate keyed and tested before that one drawing — every level
    `xray` reaches, at its own level and every level below it — is what each comparison reads.

**What may run an author's code**: of step 9, nothing an author's object brings at a level the key
admits — the getter is the one `Pregel`'s namespace holds — LangGraph's own, unless something in
the process replaced it, which INTROSPECTION-SPEC §1's residual puts outside the key
(`test_a_child_levels_getter_that_raises_is_recorded_unreadable` replaces it on purpose) — on a
stock level whose every first child is stock, but what LangGraph's getter itself reads of the
objects the key admitted; of step 10, its residual
above; of step 11, nothing the top level's comparison does not already read.

**The vectors** are `tests/extraction/test_child_discovery.py`'s, at EX-21's four places where a
place applies, each with its armed control in the same test:

- *a protocol implementation mounted directly* — every method its classes define, and its truth,
  length, iteration, comparison, hashing, rendering, calling and indexing hooks, recording and
  raising while armed: disclosed `no-builder` and recording nothing on either path, asked for the
  cross-check or not; each method recording when the test calls it; and, in
  `test_child_tripwires.py`, one whose every attribute read records, its whole ledger pinned at
  the four places, asked or not — what every node's bound object is read for and the protocol
  form's `__class__` — its control a read the test makes;
- *the protocol form's `abc` half* (`test_disclosures.py`): a protocol class's `__subclasshook__`
  and a registered class's metaclass `__subclasscheck__` run on a check of a type the caches do not
  hold, and neither on the repeat; and the type's metaclass `__hash__` runs at its check;
- *a foreign child level* (DEC-48 §4): a subclass of LangGraph's compiled graph whose
  `get_subgraphs`, `get_graph` and `__bool__` record, and one whose `__len__` records and that
  defines no `__bool__`: expanded, its discovery made with no call — asked for the cross-check
  on the compiled path, the one drawing declined at that level with no call either — and a mount
  inside it naming the read withheld; the truth hook shown armed by `bool()`, each getter by the
  test's own call of the recording stub, which records and does nothing else;
- *a child level holding a foreign graph in a node's body*: the getter withheld there, the order's
  read made, nothing recorded, the foreign graph's recorders shown armed by the test's own calls;
- *EX-13's routes 1–6 one and two levels down* — a channel class, a saver, a cache key function, a
  write mapper, a `__root__` value type and a protocol implementation, each mounted under a stock
  graph: the asked-for drawing declined, naming the level, with each level's record declined; no
  default extraction, on either path, reaching any of them (`sentinel_compiled.TRIPPED`, empty).
  The armed control is in the same test: the drawing the gate declined, made by the test itself,
  reaches each route's object one and two levels down, and each of the protocol implementation's
  methods records when the test calls it;
- *a child level's getter that raises*: caught inside the read, the level's discovery recorded as
  unreadable.

**What moved with it.** `tests/extraction/test_gate_key.py`'s two keying tests (DEC-47 §4 item (l))
are re-pinned to DEC-48 §3.6: a default extraction keys the levels §4.1's getters reach — at the top
and, now, at each expanded level — and a graph held in a node's body is no level, so what is below
it is keyed only by an asked-for drawing. EX-21's group (3) ledger is unchanged: its child is a user
subclass, refused by the key before any attribute of it is read.

### VAL-18 — the wedge five over ir 1.2 levels, and a documentation example over a committed vector

The change is data over data. `gebra.verify.graph.document_levels` walks a validated document's
`nodes[].subgraph` members with an explicit stack and returns the levels' own model objects;
`build_graph_model` reads a level's `entry`, `finish`, `nodes[].id` and `edges[]` exactly as it
read a document's; the five property modules run their per-document analyses once per level and
compose the results with sorts, unions and concatenations over validated ids. Two reads are new,
both of validated IR models: P-04's boundary reads a `StateField`'s `managed` flag as it read
`optional`, and P-02's form-(b) step reads the `runtime.recursion_limit` of the enclosing levels'
documents where a level declares none. No attribute of a user object is read. The import closure
of `gebra.verify`, and of `gebra.testing`, is the same set of modules before and after the change
— measured in fresh interpreters against the pre-change source tree, 226 and 229 modules, no
substrate among them — though `determinism_replay` now imports a module it did not
(`gebra.verify.graph`), and five more import new names from `gebra.ir` or `gebra.verify.graph`,
which they already imported. No extraction path is added, so INTROSPECTION-SPEC §1 rule 4 owes no new tripwire.
`tests/verify/test_subgraph_levels.py` is data-only in the sense of the VAL-14 and VAL-15 files
above: every document is hand-built through the JSON-mode ingestion path, one of the committed
IR-10 vectors (`tests/ir/golden/ir-1.2/*.{canonical.json,authored.yaml}`) or
extraction-conformance goldens (`builder-subgraph{,-nested}.canonical.json`) read as text and
validated — never re-extracted — a vendored property-fixture document loaded through
`load_corpus`, or a document drawn by `gebra.testing.strategies.workflow_irs` and nested under
carrier ids as JSON data — the drawn levels' guard text and recursion limits rewritten as JSON
too, the guard text a string P-02's recognizer only matches against its grammar; its expected
blocks (`tests/verify/ir_1_2_expected.yaml`) are YAML read
with `yaml.safe_load`. There is no node body to run, no extraction, no model and no socket. The
one test that joins an existing module, in `tests/docs/test_validator_api_freeze.py`, is a text
read of the freeze record. The `docs/reference/api.md` hunks are the changed docstrings,
regenerated by DOC-17's generator, which imports nothing it documents. The one new documentation
example (`docs/validators/p01-graph-well-formed.md`, `a-mounted-graph-is-a-level-of-its-own`)
reads the committed vector `02-two-level-nesting.canonical.json` through `gebra.ir.load_json`,
edits its parsed JSON and runs `run_property`/`verify` over the result under the harness guard; it
imports no sample-workflow module and writes none, so its ledger sweep has nothing to sweep. No
existing example's code or output block changed (all 141 examples green on the landing tree).

### EX-23 — the derived ir 1.2 slots: managed values, `nodes[].barriers`, the router codomain

No path is added. Five reads are, each where an existing path stands (DEC-40 §3.1, §3.3, §3.4;
DEC-46 §3.3; DEC-50 §3.1–§3.10):

12. **the barrier read** — `extraction/builder.py`'s `_read_waiting_edges`, `_waiting_group` and
    `_waiting_name`. Each group, and each group's member holder, is read only where
    `issubclass(type(x), tuple)`, through the unbound `tuple.__iter__` — never its own `__iter__`,
    `__len__` or `__getitem__` — and a holder of any other type is refused, its type named through
    `type`'s own descriptors; each member and the target only where `issubclass(type(name), str)`,
    as its exact copy (`"".join`), before anything sorts, compares, hashes, escapes or renders it,
    a name that is no `str` refused the same way. Which names a group holds is tested on the ids,
    exact `str`s, against the ids the node reading took. A group's members and the groups are
    sorted by `node_id_order` and `canonical_foreign_bytes` over ids. A group of a length other than
    two raises the untyped `ValueError` of unpacking the list its items make (DEC-50 §3.11;
    PD-114), pinned as found.
13. **the branch name and the label** — `builder._condition` and `_refuse_unencodable_labels`: the
    exact copy of the `builder.branches` key an edge writes as `condition`, and each label a
    `conditional` edge writes (the dispatch's NFC spelling), are scanned for a lone surrogate by
    `extraction/base.py`'s `holds_lone_surrogate` — a regular-expression search of the exact
    copy's code points, which asks no codec (the card's duty: no `str.encode`-and-catch, no sort
    key through a codec, so none joins EX-46's census).
14. **the codomain walk** — `extraction/routing.py`'s `_declared_codomain`, with `_unannotated`,
    `_alias_args`, `_spelled` and `_identity`: the hint is walked by exact type of the stdlib alias
    classes, compared by identity (never `in`, whose `==` the metaclass of the hint's class
    answers), `__origin__` and `__args__` read through `object.__getattribute__`; a `Literal`
    argument is handed to the label dispatch and to nothing else, and `Annotated` metadata is never
    read; a reason names a member through `type_identity` or `class_identity`. The walk the send
    classification and the needs-evaluation test share, `_expression`, hands an `Annotated`
    alias's first argument on as before and each metadata object — the author's own — as a member
    reached through metadata, asked nothing but its exact type and identity: descended into only
    where its exact type is one of the alias classes `typing.get_args` reads (`list[...]`'s,
    typing's generic alias's, a union alias's, both `Callable[...]` aliases', `Concatenate`'s and
    `Unpack`'s), its arguments read through `object.__getattribute__` as `get_args` gives them —
    a `Callable`'s first argument asked whether it is a parameter expression by `is Ellipsis`
    and its type alone (`_parameter_expression`), never `isinstance` as typing's own test asks —
    and tested by the two questions on its type alone (`issubclass(type(x), …)`, `x is Send`); an
    alias of an author's own subclass of such a class is a leaf. The metadata is no longer walked
    by `typing.get_origin`/`get_args` (DEC-40 §4 tripwire (vi)), and what it counts for is what it
    counted for before — `Send`, `list[Send]`, `Callable[[], Send]` or a string as metadata
    (measured, the development line's documents and warnings).
15. **the managed values** — `extraction/state.py`'s `_read_managed`, `_holds_a_member`, `_compare`,
    `_held_both_ways` and `_not_compared` (their rendering of spellings: `ascii()` of the exact
    copies), `_write_managed`, `_manager_value`, `_managed_type` and `_managed_keys`. `read_state`
    reads `builder.channels` and `builder.managed` once each and hands both to every reading of
    them. Each mapping is admitted by `issubclass(type(m), dict)` and read only through the unbound
    `dict.items` — no bound method, `len`, truth test or hashing probe; a key is taken only where
    `issubclass(type(key), str)`, through `str.__str__`, and its NFC form compared; a key that is no
    `str` is named through `type_identity`. A manager's value parameter is read off its MRO through
    `type`'s own `__mro__` and `__dict__` descriptors and the namespace proxy's unbound `items`, an
    entry counting only where `type(entry) is typing._GenericAlias` and its `__origin__`, read
    through `object.__getattribute__`, is `ManagedValue`; nothing is read of a manager for a key
    the comparison found held both ways. The value parameter is rendered by the shared type
    renderer, whose `_type_name` now decides whether an object is spelled at all on its type
    (`_RENDERABLE`), before `typing.get_origin`'s `isinstance` would read an object's `__class__`
    (DEC-40 §4 tripwire (vii)) — a change that reaches a channel's declared type in the code, though
    not the outcome measured for one whose `__class__` raises (below) — and whose
    `_argument_name` reads a parameter list through `list.__iter__`; the rendering's lone-surrogate
    test is made on `str.__str__` of it, after the renderer's own reads.
16. **the disclosure** — `extraction/disclosures.py`'s `barrier_read_per_edge` renders the node's
    groups, exact-`str` ids, with `json.dumps`.

**What may run an author's code** — left as found, as DEC-50 §3.4, §3.7 and §3.14 name them:
the renderer's f-strings, which call a `str`-subclass name's `__format__` (`state.py`'s
`_parameterized_name` and `_callable_name`), on a managed value's type as on a channel's; the
unreadable-hint warning's formatting of the exception the hint's evaluation raised, which runs an
author's exception's `__format__` and `__str__` and reads its class's `__name__` through its
metaclass (`routing.py`'s `_evaluated_return_hint`; the same form in `declared_return_hint` and
`_read_hint`, read, not measured); and the holders the reads iterate by their own methods —
`builder.waiting_edges`, `builder.branches` and each source's routers. Two more, named at the
pre-reviews and measured: the renderer's own `typing.get_origin`/`get_args` probes read the
`__class__` of a manager's value parameter `V` through `V`'s metaclass — six reads, for a class
under a metaclass recording `__class__` (none before: `V` was not read) — DEC-40 §3.4's "the channel
renderer's own reads", which a managed value's `V` now reaches, as it reaches two comparisons of the
same renderer (measured at the never-invokes pre-review's fourth round, on three paths):
`_parameterized_name`'s `origin in _UNION_ORIGINS`, which runs the `__eq__` of the metaclass of a
generic `V`'s origin, and `_literal_name`'s `type(value) in _LITERAL_SCALARS`, which runs the
`__eq__` of a `Literal` member's class's metaclass — each landed on a channel's declared type in
every release; and a channel's declared type whose
`__class__` raises has that hook run by `_strip_annotated`'s `typing.get_origin` before the
renderer's type gate is reached, its exception leaving `gebra.extract()` on this line as on the one
before it — EX-36's. Also unchanged and not this
card's: the Σ reading's own landed reads of the same mappings and keys (`_channels`' bound
`items`, a channel key's `encode`, hashing and `!r`, `_optional_keys`' hashing of schema keys) —
EX-40's (DEC-46 §3.10), whose entry below records them as it makes them; the compiled path's
folded-defaults read, which sorts the raw node names
(PD-099); and `typing`'s own `Literal` construction on the evaluated hint path, which hashes an enum
member (DEC-40 §3.1). The sort key `node_id_order` encodes through the UTF-16 codec, on ids already
validated, never on a string that holds a lone surrogate — no test for one asks a codec.

**The vectors** are `tests/extraction/test_derived_slots_tripwires.py`'s, run in process, each with
its armed control in the same test:

- *DEC-40 §4 (i)–(iv), (vii), (viii)* — a manager under a metaclass that raises on `__orig_bases__`,
  `__mro__`, `__dict__` and `__bases__`, armed after the class, the builder and the compiled graph
  are built (`{type: int, managed: true}`, no hook run; the metaclass shown raising); an
  `__orig_bases__` entry, and a planted exact `ManagedValue[V]` alias's `V`, whose `__class__`,
  `__origin__` and `__args__` raise once armed (omitted and warned, no hook run; `get_origin` and
  `isinstance` shown reaching them); a subclass of the stock manager (`int`, `get_original_bases`
  shown answering otherwise where the interpreter has it, its own `get` armed), a bare manager
  and a generic intermediate (omitted and warned) — on the builder path, the compiled path and a
  child level;
- *DEC-40 §4 (v) as DEC-46 §3.9 re-reads it, and DEC-46 §3.3's reads* — windows opened on
  `_read_managed` and `_managed_keys` (where the recorders stand noted on entry, what they gained
  read on return — a slice, never a clearing, so a window inside another erases nothing; the
  windows named in each test), so what is asserted is what those reads ran and nothing the Σ
  reading's landed reads run: a `str`-subclass key recording `__hash__`, `__eq__`, `__lt__`,
  `__repr__`, `__str__`, `__format__` and `encode`, in `builder.managed` through
  `gebra.extract()` on every path and in `builder.channels` against the comparison directly; a key
  that is no `str` both ways; a recording `dict` subclass (`__len__`, `__bool__`, `__iter__`,
  `__contains__`, `__getitem__`, `get`, `items`, `keys`, `values`, `__getattribute__`) and a
  recording mapping that is no `dict`, planted as both mappings; two instruments that can fail —
  the module's `unicodedata.normalize` reference, recording and failing on anything but an exact
  `str` inside the comparison, and the value-parameter reader, armed to raise, which a key held
  both ways never reaches and a plain managed key does; a key whose `__hash__` raises, against the
  comparison and the whole managed read directly;
- *DEC-40 §4 (vi), as DEC-50 §3.7 reads it* — `Annotated[Literal['a'], Meta()]` with a raising
  `__class__` on the metadata (`codomain ('a',)`, no hook run), and `Literal['a', E.A]` with
  `E.__getattribute__` armed after the hint is built: on the raw path spelled `'a'` with no hook
  run, on the evaluated path no codomain, none of the codomain rule's warnings, nothing raised and
  one `router-hint-unevaluable`; and a return hint that is an instance of a class under a
  metaclass whose `__eq__` records (no codomain, no warning, no record; the walk's own tuple of
  union classes shown running it under `in`);
- *DEC-40 §4 (ix)* — barrier member names that are `str` subclasses with raising `__hash__`, `__eq__`
  and `__lt__`, armed after the build: nothing raised and no hook run on the builder path; on the
  compiled path and a child level, where the folded-defaults read sorts the raw names (PD-099), the
  names record and never raise: windows on the three barrier-read functions record nothing, and
  nothing outside the folded-defaults read records anything; the controls are the same
  extraction's where the substrate keeps node defaults (langgraph 1.2 and later) — a window on
  that read records `__lt__`; on 1.0 and 1.1 it sorts nothing and nothing records — and, on every
  line, the name's own hooks shown recording when called;
- *DEC-50 §4's recorders* — two branch names on one node (ordered over their copies), a `path_map`
  label and a group's names that are recording `str` subclasses, read through their copies, the
  compiled path's and a child level's one recorded hook shown inside the folded-defaults read; a
  recording `tuple`-subclass group and member holder, none of whose `__iter__`, `__len__` or
  `__getitem__` runs, a three-item one raising the untyped `ValueError` as found;
- *the refusals' and the metadata walk's subjects* (the second never-invokes round) — a
  recording `frozenset` subclass as a group and as a member holder (`__iter__`, `__len__`,
  `__contains__`, `__repr__`, `__format__`), and an object that is no `str` as a member and as
  the target (`__repr__`, `__str__`, `__format__`, `__eq__`, `__lt__`, `__hash__`, `__class__`, armed after it
  is planted), each refused with none of them run; an object whose `__class__`, `__origin__` and
  `__args__` raise, inside the metadata aliases the walk descends (`list[...]`,
  `typing.List[...]`, a union, both `Callable[...]` aliases' return types and parameters,
  `Concatenate[...]`), asked nothing; and a
  mixed union whose other member is a class under a metaclass recording `__eq__`, `__repr__`,
  `__format__`, `__subclasscheck__` and `__instancecheck__`, named in the reason by
  `class_identity` with none of them run; and (the fourth round) a planted exact
  `ManagedValue[V]` alias whose `V` is a hand-built `Callable[[int], str]` around a recording
  `list` subclass (`__iter__`, `__len__`, `__getitem__`, `__repr__`), written
  `{type: 'Callable[[int], str]', managed: true}` with none of them run — the renderer reads the
  parameter list through `list.__iter__` — on three paths, each with its armed control.

A mutation table over these vectors (the card's artifacts, `mutants23`) breaks one guarded read at
a time on a copy of the landing tree's library — the union dispatch by `in`, the metadata walked
by `get_origin` or tested by `isinstance` or dropped, its descended children walked as type
expressions, the `Callable` aliases left undescended, their parameter list read or their
parameters tested by `isinstance`, a barrier name hashed or ordered raw in each of the three
barrier-read functions, a branch name read raw, a refused name hashed, a refused holder or name
and a mixed union's member rendered with `repr()`, a `Callable`'s parameter list iterated by its
own methods — and the vectors and the classification pins kill each.

`tests/extraction/test_derived_slots.py` asserts the documents on the three paths with every
body, router, reducer and manager armed (`derived_slot_sources.RAN`, empty after each test).

**What moved with it.** EX-21's child-builder ledgers (`tests/extraction/test_child_tripwires.py`'s
`BUILDER_READS` and `HELD`): `builder.channels` and `builder.managed` are each read once, by
`state:read_state`, and `builder.managed`'s own iteration no longer runs — `HELD` records no method
for it, its armed control in the same test. `tests/extraction/test_message_paths.py`'s box sites
name the three barrier-read functions with every hook, where the `barrier-flattened` record's
rendering was watched before.

### EX-34 — the literal `checkpointer=True`, tested by identity, and the drawings it no longer stops

No extraction path is added, and no read: the gate's route-2 test (`compiled._checkpointer_hazard`)
takes the level's `checkpointer` from the copy of the level's instance dictionary the gate already
holds — read once, as before — and now tests it by `is` against `True` as it tests it against
`None` and `False`, so the literal is the substrate's own value (INTROSPECTION-SPEC §1 rule 3;
DEC-44 §3.3), where it was tested as a saver and declined as "the user-defined checkpointer
builtins:bool". The identity test is the only new operation on the value. The order of the gate's
tests and what each reads are unchanged: a level holding `True` now reaches the tests after the
checkpointer's — route 14's input-channel test and each node's — which it stopped short of. Every
other value the provenance test declined is declined with the same reason — read from the change,
whose one new operation is the identity test — and three are held by
`tests/extraction/test_checkpointer_literal.py`, each with an empty ledger and, in the same test, an
armed control: `sentinel_compiled.ArmedSaver` (its `get_next_version` records and raises); a saver
of the author's class whose `__eq__` and `__bool__` answer `True` and record, whose `__repr__`,
`__str__` and `__format__` return `"True"` and record, whose `__ne__`, `__hash__` and
`get_next_version` record, and whose own attribute access records each read made through it
(`__class__`, which `isinstance` reads when its type test misses, among them): the object an
admission by `==`, `in`, a truth test or a rendering would take, and whose `__class__` an
admission by `isinstance` would read; and the integer `1`, which `compile()` accepts on the four
pinned lines and which `==` and a truth test take for `True` (its reason was interim until EX-38,
whose entry below gives the one it has now).
A mutation table over the admission forms, judged by this card's tests on the frozen tree, killed
`== True`, membership in `(None, False, True)`, two truth tests, `isinstance(…, bool)` and three
renderings compared with `"True"` (`repr`, `str`, an f-string) — the renderings only once the
saver's renderings answered `"True"` and recorded: under each, the record shows the rendering and
then the drawing running the saver's own `get_next_version` (on the tree before, whose saver had
neither, all three survived); `type(…) is bool` survived, an equivalent form, since `bool` has two
instances (the card's evidence). A graph holding `True` and a hazard the
gate tests after the checkpointer is declined, or refused where it has no builder, for that hazard,
at the root and one `xray` level down, with nothing recorded: `sentinel_compiled.armed_cache_key`
as a node's cache key function, `armed_mapper` as a hand-built `Pregel`'s write mapper, and a
`DrawnDecision` member as a `destinations=` label (EX-28); before the change each was declined, or
refused, with the checkpointer's reason.

**What the recorders showed.** Measured on the fifteen matrix cells — langgraph 1.0.10, 1.1.10,
1.2.22 and 1.3.0 — and the project environment (CPython 3.13.3, langgraph 1.2.22): extracting a
stock graph compiled with `True`, at the top level and mounted as a child, with the cross-check
asked for, LangGraph's drawing is taken; it calls LangGraph's own `increment` — counted through the
`langgraph.pregel._draw` attribute its version line reads (three calls at the top level, and seven
for the parent and its child where the same parent beside an own-saver child makes four, on every
environment; the test asserts that the extraction of the `True` graph makes more calls than its
own-saver twin's) — no saver's `get_next_version` runs (a recorder over `BaseCheckpointSaver`'s and
that of every saver class in the process that defines its own), and no node body runs. The
control, which runs no node body either, is the own-saver twin drawn the same way: its saver's
`get_next_version` is recorded and, at the top level, `increment` is not called. That control's
recorder is itself a class attribute replaced in the process, a `get_next_version` the test sets
on LangGraph's `InMemorySaver`, which the gate does not test and the drawing ran: on a saver class
the gate admits by its module name, the kind of alteration DEC-44 §3.5 states, as an inference,
for the classes the tests compare by identity. A builderless `Pregel` in
`sentinel_compiled.build_gated_pregel`'s shape holding `True` is drawn on the compiled-only path,
asked or not, with no node body run, and its document is its own-saver twin's. Read on the sixteen
environments and not measured by a recorder: `draw_graph`'s source chooses between the saver's
method and `increment` by `isinstance(checkpointer, BaseCheckpointSaver)`, and
`type(BaseCheckpointSaver)` is `type` there, so, by CPython's `isinstance` (read, not measured),
that check on `True` runs no `abc` hook. Read from `draw_graph`'s source on the four lines and not
measured: it uses the value on that line only, and hands both of its `prepare_next_tasks` calls
`checkpointer=None`. Not measured: what LangGraph does with the literal at run time; nothing here
runs a graph.

**From this card on a `checkpointer=True` graph is drawn as any admitted graph is.** The gate's
decline had kept the drawing from every such graph — read from the gate's code before the change,
and measured on the shapes above and in PD-081's probe. So the reads this audit records as
measured and not closed apply to such a graph where the decline had kept the drawing from it:
EX-19's entry's (the drawing's merge of the `config` a level carries, plain data since EX-31) and
EX-28's (a `str` label's own hash and comparison; a `tools_by_name` member of a node's bound object,
from langgraph 1.2.19 — LangGraph's own property on a `ToolNode`, and an author's on a bound object
whose class names a `langgraph` module), with §5's list and DEC-44 §3.5's residual. On the
compiled-only path the refusal had kept more than the drawing from a builderless `Pregel` holding
`True`: the path's own reads after the gate, of the drawing it returns and of the object (its
runtime members, the recursion-limit declaration, the error-handler map and the discovery), now
run on such an object as on its own-saver twin; they are the extractor's own reads, which DEC-44
§3.5 places outside the gate. The reads
PD-076 item 1, PD-079 and PD-080 named for an object the gate now declines — a `Pregel`
subclass's own members, the static-write positions DEC-44 §3.2 tests, a bound object of a class
LangGraph does not define — are declined for a `True` graph as for any other: the key and the
tests decline the object, not the checkpointer. Measured for one of the open reads:
`test_the_module_name_residual_reaches_a_true_graph_as_it_reaches_its_none_twin` — an author
`Runnable` whose class body names `langgraph.pregel.fixture`, compiled with `True`, has its
`tools_by_name` property run from `langgraph.pregel._draw:draw_graph` on langgraph 1.2.22 and
1.3.0, as its `None` twin does; on 1.0.10 and 1.1.10 neither records. It is no new route; it puts
more graphs under the open ones.

**What moved with it.** `tests/sample_workflows/stock_drawn_shapes.py`: the mounted child compiled
with `checkpointer=True`, which EX-35's census declined as before with route 2's reason, moves from
`DECLINED_AS_BEFORE` to `DRAWN_SINCE_EX_34`, held by `tests/extraction/test_gate_tests.py` as the
census's stock shapes are — admitted at every depth before and after a first extraction, the
cross-check performed, the identical `graph_version` a second time, no body run. Run against the
library as found, fifteen of this card's tests fail on five environments (one per pinned line and
the project's), each on the checkpointer's reason or its refusal; the default twins and the guards
of the values still declined pass before and after (the card's evidence,
`docs/plan/artifacts/EX-34/` in the maintainers' development-process repository).

### SD-15 — format migrations in the store, the diff, lineage and freshness, and a mounted graph's level counted

No extraction path is added and none is changed, so INTROSPECTION-SPEC §1 rule 4 owes no new
tripwire and the §1 table no row. The change is data over data: `gebra.versioning` reads two
validated documents' floors (`lowest_ir_version`), down-projects the newer one through
`gebra.ir.down_project` (IR-12's helper, unchanged) and cuts per-level slices out of canonical
views; `gebra.diff.levels` compares each mounted graph's level by the steps the top level was
compared by — over networkx, which `gebra.diff` already had in reach — and reads `barriers` off
canonical views; the store writes one more optional row member and a `store_version` stamp; the
recorder chooses a label; lineage reads the member off `meta.yaml`; freshness picks a fifth state;
the CLI renders. No attribute of a user object is read. Five surfaces reach WA-07, each with what
holds it:

- **The live re-snapshot test** (`tests/snapshot/test_format_migration.py`,
  `test_re_snapshotting_an_unchanged_source_records_a_format_migration`) hands two sentinel
  workflows — `sentinel_subgraphs.build_direct_mount_parent` and `sentinel_graph.build_barrier_graph`,
  both already listed by `ss.PARENTS` and `sg.EXTRACTABLE_BUILDERS` and pinned by their arming
  tests — to `gebra.extract()` and `gebra.snapshot.snapshot()`. An autouse fixture clears
  `sentinel_graph.TRIPPED` at setup and asserts it empty at teardown; the test asserts it empty
  after both extractions, then fires, in the same test, the node bodies that very source binds —
  read off a fresh build of it, one per level it holds (`plan_step` at the top level; for the
  mounted graph, its child level's `book_leg` too) — each raising `SentinelExecutedError` and
  recording, before clearing. The never-invokes reader measured the control red when the
  fixtures' `raiser` is disarmed, and a body run swallowed during extraction red in the test
  body, at the assertion after both extractions, and again at teardown (pre-review notes
  `SD-15-never-invokes-1`, finding 1, folded; `-2`, measured).
- **An in-process `pytester` session** (`tests/cli/test_format_migration_verbs.py`, the freshness
  gate over a 1.1 head) whose marked function returns a hand-built `WorkflowIR`, which
  `resolve_ir` takes as it stands — nothing is extracted and the substrate is not imported on that
  path.
- **`gebra.diff.levels`** joins the diff closure; it imports `gebra.diff.contracts`, `.models`,
  `.state`, `.topology`, `gebra.ir.canonical` and `gebra.versioning.models`, all already
  there. The diff engine's guarded child
  (`tests/diff/test_workflow.py`) now runs a pure format migration, a migration beside an edit, a
  pair differing inside a mounted graph's level and a moved `barriers` group under its socket and
  name-resolution raisers; the version engine's child (`tests/versioning/test_classify.py`) runs the
  pair predicate, the down-projection and the per-level slices over documents built inline, its
  report still asserting no `networkx` in that closure, and its run now pinning
  `PYTHONOPTIMIZE` off as the audit child's does (its new calls sit inside `assert`s); the
  audit child
  (`tests/audit/test_freshness.py`) answers `migrated` over a store written through `gebra.store`
  (the recorder's package would bring the extractor in). Each child's armed control still trips.
- **The plugin's `migrated` branch** (`src/gebra/pytest_plugin.py`) sits after the unchanged
  `resolve_ir` → `_freshness_of` and adds a warning, no extraction.
- **The widened label grammar** (`src/gebra/cli/resolve.py`, `VSFE_PATTERN`, CLI-SPEC §2.2 rule 1):
  a target matching `^\d+\.\d+\.\d+\.\d+(\+ir\d+\.\d+)?$` is a stored version, resolved by a store
  read. The reader compared routing under the old and new patterns over 13 hand-picked targets,
  200,000 random strings and 3,000 strings drawn from the new pattern: the only move is refused →
  `snapshot`; nothing moves into or out of `extracted` (an import) or `ir-document`.

The documentation examples this card changed or added run under the harness guard: the snapshot
guide's `a-format-migration` extracts `sentinel_graph.build_barrier_graph` — a builder, so the
harness's `StateGraph.compile` tripwire is never reached (the direct-mount sample, which compiles
its child, was tried and refused by that tripwire, and is not used) — and its ledger sweep finds
`TRIPPED` empty; `a-router-with-no-declared-targets` and `what-the-counters-count` changed only
their output blocks; `docs/reference/architecture.md::the-public-packages` changed only its counts.

### EX-36 — a class identity, a channel type, a reducer name and a `retry_on` name that hold a lone surrogate

No extraction path is added, and no read that runs an author's code: each of the four places
takes a test, made on what the place had already read (DEC-44 §3.4; DEC-50 §3.10, its first three
members). Each test reads code points — `extraction/base.py`'s `holds_lone_surrogate`, a
regular-expression search of an exact `str` — and asks no codec (PD-113 §13's card duty), so none
joins EX-46's census.

- **The digest input's class identities** — `digests._config_input` (C's `provider`) and
  `digests._coerce` (Coercion K's marker; `digests._identity_marker` since EX-29), still the two
  call sites of
  `naming.digest_type_identity`. The spelling that reading builds — an f-string over exact copies
  read through `type`'s own descriptors — is scanned; where it holds a lone surrogate the value's
  class, `type(value)`, is recorded on the walk (`digests._Walk`) beside its place and that
  spelling, and the spelling is written as before. Nothing more of the value or the class is read
  for the decision. Where a set's members met such classes, the walk's new entries are ordered by
  the spellings it holds — exact `str`s compared by code point, no class read again and no codec
  asked — and the set is left unsorted, never canonicalized; where a mapping that met one is then
  written whole as (d) rule 9's `"mapping:key"` marker, its entries are taken back (a `del` on the
  walk's own list), and nothing of the mapping is read again. The record names the one class it
  names by `naming.class_identity`, EX-30's readers (the type slot, the namespace iterated with an
  exact-`str` key test), whose substitution asks `naming._encodes` — a codec test card EX-46 owns.
- **A channel's declared type and a reducer's name** — `state._declared_type` and
  `state._reducer`, through `state._unencodable_copy`: after `_type_name` or `_callable_name`
  returns, on `str.__str__` of the rendering, taken only where `issubclass(type(rendering), str)`;
  the warning shows the copy through `ascii()` (`!a`).
- **A `retry_on` name** — `builder._retry_on_names`, on `str.__str__` of each name the
  projection already read, taken only where `issubclass(type(name), str)`; no class is read again.

**What may run an author's code — left as found**, as DEC-50 §3.10 and §4 name it and as the
reviews of this card found beside it: the renderers' f-strings, which call a `str`-subclass name's
`__format__` — and, through the `str.__format__` such a name inherits, its `__str__` (DEC-50 §5 row
12: "the name's `__format__` and `__str__` having run") — at both sites, `state._parameterized_name`
(a generic origin's qualified name) and `state._callable_name` (a reducer function's names, and a
callable reducer's class's name); in `_callable_name` too, the comparison of a callable reducer's
class name with the marker, which runs a `str`-subclass name's `__eq__` first, and the lookup of
the reducer's type among the function types, which runs the `__hash__` of that class's
metaclass; the `__class__` of a reducer function's `__module__` that is no `str`, read by
`isinstance` in `_callable_name`; an exception class's `__qualname__`, read through its metaclass by
`builder._project_retry_on`, once per class; and a declared `retry_on` sequence, iterated by its own
`__iter__` and `__len__` there (`tuple(...)`). Each is pinned here as found, the same calls on the
tree the card started from, but the `__class__` read of a `__module__` that is no `str` and the
sequence's own iteration, which are from the code and DEC-50 §5 row 12's measurements and not
measured again. Named here, as PD-115 item 8 asks, and unchanged: a channel's declared type whose
`__class__` raises has that hook run by `_strip_annotated`'s `typing.get_origin` before the
renderer's type gate, its exception leaving `gebra.extract()` (EX-23's entry); the renderer's
`__class__` reads of a channel's declared type through its metaclass are those its plain twin gets
(`test_the_rule_reads_nothing_through_the_metaclass_beyond_its_plain_twin`). Also EX-46's: under a
replaced `strict` handler that answers with a replacement, `naming._encodes` answers that the
record's class name encodes, the record keeps the name, and pydantic converts the record's text
through the same handler.

**What it removes.** Before the change a channel type's or a `retry_on` class's `__qualname__`
that is a `str` subclass holding a lone surrogate reached pydantic, whose `ValidationError` left
`gebra.extract()` holding the name — nothing of it ran inside the extraction — and ran its
`__repr__` when the error was rendered (measured on the project environment); the name now never
reaches the model.

**The vectors** are `tests/extraction/test_lone_surrogate_names.py`'s, the sources in
`tests/extraction/lone_surrogate_sources.py` (no `build_…` name, so EX-44's factory census is
untouched), each tripwire with its armed control in the same test, and an autouse fixture
asserting `RAN` (node bodies, lambdas, reducers, a retry predicate — each records and raises) and
`sentinel_digests.TRIPPED` (the models' generation methods, properties and renderings, and two
pydantic model validators armed for the extraction; the values' renderings, missing-attribute reads
and metaclass) empty after every test:

- *armed validators* — after each of PD-085's seven shapes, each validator armed on its own records
  and raises when a model is validated (`test_pd_085s_shapes_extract_with_the_digest_absent_and_one_record`);
- *a `str`-subclass name* — a `RecordingName` whose twenty-four methods record, as a channel
  type's and a `retry_on` class's `__qualname__`, on the builder path, the compiled path and a
  child level: nothing of it runs (`test_a_str_subclass_name_has_none_of_its_methods_run`); the
  control calls its `__str__`;
- *no second read* — a metaclass recording every read routed through it: a `retry_on` pair under it
  sees one `__qualname__` read per class, the projection's
  (`test_the_projection_reads_each_retry_on_name_once_and_no_second_time`); a channel type and a
  callable reducer's class under it see the reads their plain twins see and no name read
  (`test_the_rule_reads_nothing_through_the_metaclass_beyond_its_plain_twin`); a set of two such
  classes under it sees none (`test_two_classes_met_in_one_set_name_the_same_one_whatever_its_order`);
  the control reads through the class;
- *no codec* — Python's `strict` error handler replaced by one that records its caller and
  answers with a replacement, put back in a `finally`: the three members' outcomes are the stock
  handler's and the handler runs nowhere
  (`test_the_members_are_decided_by_code_points_under_a_replacing_strict_handler`); the digest
  decision stands and the handler runs at no frame in `gebra.extraction` or `gebra.ir`
  (`test_the_digest_decision_asks_no_codec_under_a_replacing_strict_handler`); a set of two such
  classes gets one ask from `gebra`, the record's naming of the class it names
  (`test_a_sets_classes_are_ordered_without_asking_a_codec`); the control is a `str.encode` the
  handler answers;
- *the residues, pinned as found* — `test_the_renderers_residues_on_a_str_subclass_name_are_as_found`
  (a reducer function's name and a generic origin's: `__format__` and `__str__`; a callable
  reducer's class name: `__eq__`, `__format__` and `__str__`) and
  `test_a_callable_reducers_class_is_hashed_by_its_metaclass_as_found` (one `__hash__`), each with
  the marker or the sentinel written.

A mutation table (`mutants36`, the card's artifacts) breaks one guarded read or rule at a time on
a frozen copy of the library and runs this module: twenty-two one-line mutants — the walk's test asking a codec; the marker's or the provider's class never recorded; a set's classes ordered by the set's own iteration, by each class's name re-read through its metaclass, or through the message reading, which asks a codec; a set holding such a class canonicalized; M serialized with such an identity; the new record put ahead of (e)'s edge or of a later (b) gap; the record naming the class's metaclass; a channel type's, a reducer's or a `retry_on` name read through its own `__str__`; the channel and reducer test or the `retry_on` test asking a codec; either member's test dropped; a `retry_on` set written in part, a name read a second time or read without its type guard; a class met in a mapping (d) rule 9 then discards still deciding — and twenty-one turn the module red. The twenty-second, `_unencodable_copy`'s type guard dropped, is equivalent on every input it meets: each rendering the two renderers return is a `str`.

### EX-38 — a top-level `checkpointer` outside the domain, classed by identity and named by `describe_declared`

No extraction path is added, no read of the member is added, and no read that runs an author's
code: the gate's route-2 test (`compiled._checkpointer_hazard`) takes the level's `checkpointer`
from the copy of the level's instance dictionary the gate already holds, and §4.1's read
(`compiled._checkpointer`) takes the compiled object's member by one `getattr`, each once, as
before — the second through the object's own attribute access, so a subclass's property or
`__getattr__` answers it (INTROSPECTION-SPEC §1's residual, unchanged; the tests count it: one
read per extraction, asked for the cross-check or not). What changed is what each does with the
value it holds, and the reads of the value's type that adds. A value is in the substrate's domain
`None | bool | BaseCheckpointSaver` when it is one of the three literals, by `is`, or when
`BaseCheckpointSaver` is among its type's MRO, read through `type`'s own descriptor and compared
by identity (`compiled._in_the_domain`; the gate's own `_on_mro`) — never `==`, `in`, a truth
test or `isinstance` (DEC-44 §3.3), nor `issubclass`, which can reach a metaclass's
`__subclasscheck__` (`BaseCheckpointSaver`'s metaclass is `type` on the sixteen environments
measured, so there it reaches none: the mutation table's `issubclass` mutant is equivalent at the
pins). §4.1's read used to test the value by identity only; it now also reads the value's type
and that type's MRO. A value outside the domain declines its level's drawing with a reason naming a
value outside the domain, and §4.1's read gives it no member and one `unsupported-construct`
(`checkpointer-outside-domain`, EX-21's construct). The record names the value by
`gebra.annotations.runtime.describe_declared` (DEC-49 §3.1, §3.3), and the gate's reason names it
the same way, by the build's choice of wording (DEC-49 §3.3 leaves the reason where it is):
`describe_declared` tests the value's type with `type()` and names it through
`gebra.naming.type_identity`, which reads the type's flags, namespace, qualified name and module
through `type`'s own descriptors (EX-30). A saver keeps route 2's test and reason; the three
literals are untouched.

Held by `tests/extraction/test_checkpointer_domain.py`. The first three bullets are tripwires, each with an armed control in the same test: the first two record nothing, each control making the barred read itself; the third records exactly the one read it counts, and that record is its control:

- *a recording object that is no saver* (`Unsaving`), set by assignment after `compile()`, whose
  admission compares it by equality, running its `__eq__` (twice, measured on the sixteen
  environments), and admits it: its `__eq__`, `__ne__`, `__bool__`, `__hash__`, `__repr__`,
  `__str__` and `__format__` record, as does every attribute read made through it
  (`__getattribute__`, `__getattr__`), and its `__class__` property, which names LangGraph's
  `InMemorySaver` — so an `isinstance` test would read it and believe it; its metaclass records
  `__getattribute__`, `__eq__`, `__ne__`, `__hash__`, `__instancecheck__`, `__subclasscheck__`,
  `__repr__` and `__bool__`. Classed outside the domain and named by the domain test, the §4.1
  read and the gate called alone; and by `gebra.extract()` at the root and one `xray` level down,
  asked for the cross-check (declined with the new reason) and by default (the record; one level
  down EX-21's), and with no builder (refused with that reason). The controls fire each hook, and
  the `isinstance` control answers `True`. Beside it, a class held as the value — that object's own
  class, LangGraph's `InMemorySaver` class (its own MRO holds `BaseCheckpointSaver`, while its type
  is `ABCMeta`, whose MRO does not — both measured on the sixteen environments; the control's
  `issubclass` of the value itself answers `True`) and a class whose metaclass's own metaclass
  records — each named in the record, in the reason at the root and one level down and in the
  refusal;
- *DEC-49's two properties at the top level* (DEC-49 §4; PD-103 §9): the values DEC-48 §4's first
  tripwire group names and those placed beside it — `test_child_tripwires.py`'s two tables, which
  EX-21 pins at a child's level, read here as the top level's `checkpointer`: named in the record,
  in the gate's reason at the root and one `xray` level down and in a builderless `Pregel`'s
  refusal with nothing recorded, each table's control making the barred read; and an `int` beyond
  ±(2⁵³−1), a string, a class name and a module name UTF-8 cannot encode, each named by text that
  encodes, the control showing the raw value could not go into a report;
- *the read count*: a subclass whose own `checkpointer` property records each read — the §4.1
  read's residual — gives exactly one record per extraction, whether or not the cross-check is
  asked for (the key declines the subclass before reading any member of it), and the subclass
  whose property raises `AttributeError` gives one on a default extraction; the one record is
  its own live control.

The rest pin outcomes and have no recorder of their own — none of these values brings an author's
code (an exact `int`, a `str` and a `float` are built-ins, a `Decimal` the standard library's):
*the two measured values*, `1` and `0`, which `compile()` accepts — no member, the record naming
the value itself, the reason, and the refusal with no builder; a plain string, a `Decimal` and a
`float`, each named in the record, in the reason at the root and one level down and in the
refusal; and a declared `recursion_limit` beside such a value keeping its `runtime`.

**The naming's limit** is EX-21's (DEC-49 §5 row N5): `describe_declared` learns that a text holds
a lone surrogate by asking Python's codec for UTF-8, so in a process that has replaced Python's own
`strict` error handler that handler runs, and its answer may leave the text as it was (card EX-46).

**What moved with it.** The gate's reason for a value outside the domain — route 2's "the
user-defined checkpointer …, whose `get_next_version()` the drawing calls once per
write-application" before — is DEC-44 §3.3's: `sentinel_gate_tests.py`'s `not-a-saver` shape, held
at the root and one level down by `test_gate_tests.py`, carries the new words, and
`test_checkpointer_literal.py`'s pin of `1`'s reason, interim since EX-34, is replaced. The as-found
gate recorded nothing of these objects either — since EX-35 route 2's test reads a value's class
through `type`'s own descriptors — so this card's tests are red on the library as found on the
record, the `runtime` and the reason, never on a recorder (the card's evidence,
`docs/plan/artifacts/EX-38/` in the maintainers' development-process repository).

### EX-24 — the declared ir 1.2 slots `projection` and `join_key`: their two surfaces, the carrier condition and the stamp

No extraction path is added. Both slots reach a node through ANNOTATION-API-SPEC §3's chain as
every annotatable slot does: the decorator tier through §6's walk — a node that mounts a compiled
graph has always had its bound object walked and its own instance dictionary read for
`__gebra_contract__`, which is where §6's `gebra.contract(projection=…)` call on the compiled graph
puts the declaration (the call reads `__dict__` and writes the carrier, as `gebra.contract(reads=…)`
does) — and the sidecar tier through the loader, whose values are what `tomllib` parsed. What
extraction adds over the carrier reads only what extraction built: §3's carrier condition
(`builder._Reading.settle_carriers`, at the end of each level's `children.expand_mounts`;
`contracts.settle_projection` on every path) asks whether a node's id — an exact `str` extraction
made — is a key of the level's expanded children and rebuilds the contract without the slot; the
stamp (`base.stamped`) builds the document once at the newest minor and, when its floor is lower,
again at the floor, from parts already read, and reads the floor with `lowest_ir_version`.

Extraction makes no read of an author's object for a carrier gebra's decorators or sidecar built.
A carried contract can hold an author's objects — through pydantic's `model_copy(update=…)`, or as
an author's own `NodeContract` subclass, as `contracts._hook_under` records — and the resolver's two
new branches read such a value as the decorator reads an author's: `issubclass(type(x), …)`, the
model's own dictionary (`runtime.own_namespace`) iterated rather than probed by hashing
(`runtime.own_member`), `dict.items` and `tuple.__iter__` unbound, `str.__str__` copies before NFC.
They keep exact copies, and where a map, key, value or member is of another type, or the value is
of another kind, they hand on an exact stand-in the model refuses without reading it
(`resolve._NOT_COPIED`), never the carried object — what `gebra.extract()` then gives (pydantic's
`ValidationError` — as a carried `input` holding an `int` gives as found, where an `input` member
whose `__class__` claims `str` is read through that `__class__` and ends with a `TypeError`, EX-D14
fact 3) is EX-D14's to rule (PD-124). The
constructor's own `projection` check reads the model the same way and keeps its copy. The chain's
own `slot_value`, `declared_slots` and `!=` on such a carrier now reach the two slots as they reach
the nine, and `contracts._hook_under` reads a carried `Compensation`'s own dictionary with
`dict.get`, as found (EX-D14 fact 3, routed there).

The decoration surface is where an author's objects are read, at the author's own call:
`contract(projection=…, join_key=…)` asks each object's type with `issubclass(type(x), …)` and
reads every container, key and member through `dict.items`, `list.__iter__`, `tuple.__iter__` and
`str.__str__`, keeping exact `str` copies in new `dict` and `tuple` objects; a refusal names what
it refused by `type_identity` (EX-30) and renders none of it. Attaching the carrier is §1's
`setattr`, unchanged — on a compiled graph as on a function.

Held by `tests/extraction/test_declared_slots.py` and `tests/annotations/test_decorators.py`,
each recorder with its armed control in the same test:

- *recording `str`, `dict`, `list` and `tuple` subclasses under a recording metaclass* as a
  projection's mapping, its two maps, their keys and values, and as `join_key`'s list and its
  members (a recording tuple is refused as `join_key` by its type, nothing recorded) — every hook they define records: `__class__` and `__getattribute__` on each;
  `__hash__`, `__eq__`, `__ne__`, `__lt__`, `__le__`, `__gt__`, `__ge__`, `__bool__`, `__str__`,
  `__repr__`, `__format__`, `__len__` and `encode` on the `str`; `items`, `keys`, `values`, `get`,
  `__getitem__`, `__missing__`, `__iter__`, `__len__`, `__contains__`, `__bool__`, `__eq__` and
  `__ne__` on the `dict`; `__iter__`, `__len__`, `__getitem__`, `__contains__`, `__bool__`,
  `__eq__` and `__ne__` on the `list`, and those with `__hash__` on the `tuple`; and the
  metaclass's `__getattribute__`, `__instancecheck__`, `__subclasscheck__`, `__eq__`, `__ne__`,
  `__hash__` and `__repr__`, each called in the control. Nothing is recorded at decoration,
  through an extraction of the decorated node or its document's digest, through an extraction of
  a mounted compiled graph carrying a `model_copy`-built contract that holds a recording map and a
  recording tuple, nor by the constructor's `projection` check, a planted twin key included, nor
  through an extraction of a mounted compiled graph carrying a `model_copy`-built contract whose
  value a branch can only read by type or cannot copy at all — a scalar or list `join_key` of a
  recording class, a tuple `join_key` holding a member that is no `str`, a map that is no `dict`,
  a key or a value that is no `str`, a planted twin key, a `projection` that is no model —
  whatever `gebra.extract()` then gives; each carrier holds exact `str`,
  `dict` and `tuple` objects; a refused recording member is named by its type with nothing
  recorded;
- *the decorator's guarded child*, which replays every entry of
  `tests/sample_workflows/sentinel_contracts.py` in a fresh interpreter: the armed entries
  `hostile-subclass-1-2-slots`, `hostile-subclass-join-key-scalar`, `contract-1-2-slots` and
  `all-eleven`, read successfully
  through hooks that raise if reached, and the refused entries `hostile-projection`,
  `hostile-projection-member`, `hostile-projection-member-name`, `hostile-projection-key`,
  `hostile-projection-value`, `hostile-join-key`, `hostile-join-key-member`,
  `repeated-hostile-join-key`, `hostile-join-key-tuple`, `out-of-reach-codomain` and a
  `__class__` liar (`ClassLiar`, whose `__class__` raises) at each position the two slots' checks
  ask a type at, each refused with `GebraContractError` and never with the sentinel's own error;
  the raisers' controls include `HostileTuple`'s `__iter__` and an `isinstance` that reads the
  liar's `__class__`;
- every node body in `test_declared_slots.py` raises if run and records the run, no test leaves a
  record, and a control shows a body recording when run.

**What moved with it.** Every `contract-inferred` record's `claims_not_upgraded` lists
`projection` and `join_key` (ANNOTATION-API-SPEC §4); `slot_data` dumps a slot's value by alias,
which moves only a `projection`'s payload (`in`, not `in_`), the one aliased member a slot holds.

### EX-32 — sidecar integers outside ±(2⁵³−1): named in every record, and refused by the shared slot check with its own error

No extraction path is added. Three places change what they do with a value they already hold:

- *The sidecar loader's records.* `gebra.annotations.sidecar._reportable`, now the one reading for
  every value a record carries (EX-19's `_runtime_reportable` is folded into it), reads an `int`
  that is not a `bool` through `gebra.annotations.runtime.describe_declared`, which tests the
  value's type with `type()` and compares the integer with the I-JSON bounds. Every value it meets
  came out of the TOML parser — `str`, `int`, `float`, `bool`, `list`, `dict` and the date-time
  family — so nothing it reads has a method of an author's.
- *The shared slot check* (`gebra.annotations.contract._exact_integer`) still takes the integer it
  is handed through `int.__index__`, `int`'s own reading, which runs no method of a subclass; what
  is new works on that exact copy only: `str()` — the interpreter's own conversion — a
  comparison with 0 and, where `str()` refuses a number past the integer-string limit,
  `int.bit_length()`. The check meets an
  author's objects on the decorator surface (the author's own call) and, during `gebra.extract()`,
  in a tool's `args_schema` (`gebra.extraction.contracts._tool_contribution` normalizes it through
  this check); what it reads of such an object is what it read before EX-32 — `_json_data`'s and
  `_deterministic_spec`'s `isinstance` tests, which read `__class__` through the object's own
  access where its type is no subclass of the one tested, and `int.__index__`.
- *The `temperature` widening* keeps its `float(temperature)` call, which runs the object's own
  `__float__` — an `int` or `float` subclass's, or that of an object whose `__class__` claims
  one — as before (the decorator surface only: the sidecar's values are the
  parser's, and no tool-carried value reaches `temperature`). Only when that call raises
  `OverflowError` does the check ask, in `_past_the_float_range`, whether the value is an integer
  no float can hold — by `issubclass(type(value), int)`, which reads only the real type, and by
  widening the exact copy `int.__index__` takes. So that question runs none of the author's code,
  and an object whose own conversion raised for any other reason keeps its `OverflowError`.

Held by:

- the nine EX-32 rows of `tests.sample_workflows.sentinel_sidecars.SIDECAR_FIXTURES`, which
  `tests/annotations/test_sidecar.py`'s guarded child reads in Phase A under the armed evaluators
  and network raisers and extracts in Phase B, where each envelope is now also rendered with
  `to_json` under the guard;
- `armed_outsized_schema_tool` in `build_probed_tool_graph`, whose dict `args_schema` holds
  `16**3700` as an `ArmedOutsizedInt` — an `int` subclass whose rendering, comparison, hashing,
  truth, sign and conversion hooks each record into `TRIPPED` and raise a `BaseException`
  sentinel — extracted, digested and rendered by `tests/extraction/test_contracts.py`'s guarded
  child (`sr.TRIPPED == []`; its raiser controls fire one of those hooks after the child) and
  in-process by `tests/extraction/test_sidecar_large_integers.py`, whose control fires every one
  of those hooks and both outsized tools' armed implementations;
- `OutsizedInt` at `seed` and at an `args_schema` member, and `OutsizedTemperature` — the same with
  `int`'s own `__float__` — at `temperature`, three rows of `REFUSED_DECORATIONS`, which
  `tests/annotations/test_decorators.py` runs in-process and under its guard, each refused with
  `GebraContractError` and never with the sentinel's own error; the control that fires every
  armed hook of both classes is in `tests/extraction/test_sidecar_large_integers.py`, and
  `test_decorators.py`'s raiser controls fire one after its child.

The red half is the card's own: on the library as found these inputs raise the check's
`ValueError` or the widening's `OverflowError`, or leave an envelope whose `to_json` raises, so the
new rows and the three guarded children that take them (`test_sidecar.py`'s, `test_contracts.py`'s
and `test_decorators.py`'s) fail there for that reason — never on a recorder (the card's
evidence, `docs/plan/artifacts/EX-32/` in the maintainers' development-process repository).

### EX-33 — annotations CPython 3.14 defers: which extraction path reads one, and which reads one first

No extraction path is added. On CPython 3.14 (PEP 649/749) a function's annotation expressions
run when its `__annotations__` is first read, and the interpreter keeps what that read evaluated;
a `TypedDict` class keeps no `__annotations__` in its namespace. The paths below are every place
`src/gebra` reads an annotation during an extraction, found by searching it for
`__annotations__`, `__annotate__`, `get_type_hints`, `get_annotations`, `inspect.signature`,
`model_fields` and `model_json_schema` — the matches outside extraction (the pytest plugin,
`gebra.verify`, `gebra.report`, `gebra.testing`, `gebra.ir`) are no extraction path, and the
digest path's `type(model).model_fields` (`gebra.extraction.digests`) reads the field names
pydantic computed when the class was made, not an annotation (read from source, not measured) —
plus LangGraph's drawing, which extraction takes when a cross-check is asked for and on the
compiled-only path. For each, whether it can be the first reader of a deferred annotation — the
first to make its expressions run — is measured with annotations that are calls recording the
reader on the stack (`tests.sample_workflows.deferred_annotation_shapes`) or recording their label
(`tests.sample_workflows.sentinel_inference_deferred`), on CPython 3.14.7 with each tested pair's
pins (langgraph 1.0.10, 1.1.10, 1.2.22 and 1.3.0) and on the fifteen tested cells, where every
annotation runs at `def` and no path can be a first reader:

- *Inference's read of a node function's annotations*
  (`gebra.annotations.inference._declared_annotations`, reached through
  `gebra.extraction.contracts.resolve_level_node` for a node's innermost callable unless the node
  is opaque, and through `gebra.extraction.lcel._read_body`, which reads a chain function's source
  with `read_node_source`). **Not a reader of a deferred annotation:** where the function holds an
  `__annotate__`, the state parameter's and the return's annotations are taken from the
  definition's own AST — a name read as the binding its scope holds, through `dict.items` over
  exact `dict`s, a closure cell's `cell_contents` and the module type's own `__dict__` member —
  and `__annotations__` is not read, nor any `annotationlib` format or the annotate function
  itself called. Held by `sentinel_inference_deferred`'s recording annotations:
  `tests/annotations/test_deferred_annotations.py` infers each fixture and finds the ledger
  unchanged on every interpreter, each recorder's control firing it in a fresh interpreter on
  3.14 (the function's `__annotations__`, the `TypedDict`'s `__annotations__`, the pydantic
  model's stored `__annotate__`); `tests/annotations/test_inference.py`'s guarded child infers
  them under the armed evaluators — on 3.14 with `annotationlib.get_annotations`,
  `call_annotate_function` and `call_evaluate_function`, and `inspect`'s own `get_annotations`
  and `signature`, raising too, each with its own control — and asserts the ledger unchanged (a
  direct `__annotations__` read, the function type's own getter, is caught by the ledger alone);
  on 3.14 only, a module written at test time whose raising expression records before it raises
  is inferred whole, the ledger staying empty and nothing raised, its control recording and
  raising from a plain read.
  The read's own guards each have a recording fixture and an armed control on 3.14 — an
  `__annotate__` that is no function, a class-namespace cell holding a mapping of another type, a
  module whose PEP 562 `__getattr__` records, a `str`-subclass key planted in a module's globals
  and in a class body, a globals mapping that is a `dict` subclass, a code object whose
  `co_filename` is a `str` subclass — and its rules run over a scope built by hand on every tested
  interpreter. An attribute chain of 1,200 links is walked without recursion and left unread, the
  outcome its test asserts — it has no recording fixture (an earlier draft of this change walked
  the chain recursively and raised `RecursionError` on it, measured outside the suite). On the LCEL
  path the `chain` shape records no evaluation on 3.14, where the library as found evaluated its
  function's annotations from this read; a chain over a function naming names that do not exist
  (DEC-51 §5 row 20's shape) extracts to a document on 3.14 instead of ending with `NameError`.
- *Inference's read of a `TypedDict` projection's keys*
  (`gebra.annotations.inference._projection_keys`). **Not a reader of a deferred annotation:** a
  class body's annotations run when `typing` creates the class, on 3.14 as before, and the read
  takes the keys from `__required_keys__` and `__optional_keys__` and their order from the
  closure of the `__annotate__` `typing` or `typing_extensions` stores (its code object
  recognised, its cells checked by type, the result checked against the stored key set) — never
  from `__annotations__`, which on 3.14 runs the class body again (measured for a `TypedDict`
  with no `TypedDict` base of its own; that each base's body runs again is read from `typing`'s
  source). On 3.14 each class namespace is taken through `type`'s own `__dict__` member and
  iterated, never probed by hashing: a class and its base whose namespaces hold keys hashing as
  the names read, whose `__eq__` and `__hash__` record, are inferred with nothing recorded, the
  control's hash probe recording. Held also by `RecordedReads`, whose class body records:
  inferring a node annotated with it adds no record on any interpreter. The hashing probes the
  read makes as found — `MappingProxyType.get` of `__annotations__` and, on 3.10–3.13, of the two
  key sets, on the namespace the class's own attribute access gives — are left as found; a
  planted key whose `__eq__` raises there leaves `gebra.extract()` as raised, DEC-51 §3.1's
  outcome, and no record names another (read from source, not measured: no catch sits between
  those probes and `gebra.extract()`).
- *Inference's read of a pydantic projection's fields* (`model_fields`, read as before). **Not a
  first reader in the shape measured:** the model's annotations ran when pydantic created the
  class (the `pydantic-field` record at import, on every interpreter), and inferring a node
  annotated with `RecordedPydantic` adds no record.
- *The routing reader* (`gebra.extraction.routing.declared_return_hint`: the plain
  `__annotations__` read of the routing callable's innermost function, then
  `typing.get_type_hints()` only where a string or forward reference remains — INTROSPECTION-SPEC
  §6). **The first reader in one case measured, and not in the others.** A router with a
  `path_map`, one declared by its `Literal` hint, a `RunnableLambda` router, a callable-object
  router, and a function node declaring `destinations=` or a `Command[Literal[...]]` hint each
  have their annotations run by LangGraph while the graph is built (`add_node`; for a router, the
  `RunnableCallable` it becomes or, for a `RunnableLambda` router, the branch's input-schema
  read), so the routing reader reads them already evaluated. A node bound to a `RunnableLambda`
  that declares `destinations=` is the exception: LangGraph reads no hint of the wrapped function,
  and the routing reader's `__annotations__` read is the first to run its annotation expressions —
  on the builder path and on the compiled path alone, on all four lines, the same on the library
  as found — in the annotations' own scope (a name only the enclosing function binds resolves,
  and the hint is read, not degraded); an expression that fails is degraded to
  `router-hint-unevaluable` and the extraction completes. DEC-51 §3.7 names that pair of
  sentences (§6's read, rule 3's first half) on CPython 3.14 and leaves it unruled; this card files
  it as a WA-03 note (PD-133) and does not settle it. Held by
  `tests/extraction/test_deferred_annotation_readers.py` over `deferred_annotation_shapes`: one
  test per shape crediting each evaluation to its reader and phase, the compiled path alone, the
  scope the first read evaluates in and, on 3.14 only, a first read that fails, which degrades;
  every body there raises `SentinelExecutedError`, and each test asserts `TRIPPED` empty. The
  string hint the routing reader evaluates with `typing.get_type_hints()` (row B5 of
  `tests/extraction/test_cross_check_on_request.py`) is evaluated in `annotationlib.evaluate` on
  3.14 and `typing._evaluate` before it; the test pins the frame per interpreter.
- *The state reading* (`gebra.extraction.state`) reads `builder.channels`, `builder.schemas`,
  `managed` and the defaults' `model_fields` and dataclass fields — what LangGraph computed when
  `StateGraph(S)` read the schema's hints. **Not a first reader in the shape measured:** the
  `recorded-state` shape's schema records when its class is made, and on 3.14 again while
  `StateGraph(S)` reads its hints (LangGraph's `_get_channels`), and never during extraction.
- *A tool's `args_schema`*, read through `model_json_schema()` (`gebra.extraction.contracts`).
  **Not a first reader in the shape measured:** the `tool-args` shape's model records when
  pydantic makes the class, on every interpreter, and never while the graph is built or
  extracted. Whether pydantic evaluates anything there for a model it left incomplete (a forward
  reference it could not resolve when the class was made) is read from its source, not measured.
- *LangGraph's drawing* — the cross-check asked for (`cross_check=True`) and the compiled-only
  path, where the drawing is the only surface. **Not a first reader in the shapes measured, and
  for this reason:** the gate admits only nodes LangGraph built, and LangGraph evaluated those
  nodes' annotations when it built them (measured for function nodes, routers and the
  `RunnableCallable` a hand-built `Pregel`'s node becomes); a node kind whose function LangGraph
  left unevaluated — a `RunnableLambda`, measured — has its drawing declined, as the gate declines
  every bound object of a class LangGraph does not define (route 9, DEC-44 §3.2; read from
  source). So each graph shape above, extracted again with the cross-check asked for, records no
  evaluation while the drawing is taken (the function-node shape's) or declined, and a builderless
  `Pregel` records none during extraction; what the drawing would do with an annotation still
  unevaluated was never met.

### EX-40 — the Σ reading's reads of the builder's mappings and keys: `builder.channels` through `dict.items`, a key through its exact copy

No extraction path is added. The Σ reading (`extraction/state.py`) now makes its own reads of
`builder.channels` and of every key the way DEC-46 §3.3's comparison makes its reads of
`builder.channels` and `builder.managed` (EX-23's entry), so that no method a `dict` subclass held
as `builder.channels`, or a `str` subclass held as a key, defines runs in them (DEC-46 §3.10; PD-089
§2). The reads DEC-46 §3.10 names, as the tree had them and as they are made now:

- **`builder.channels`** (`_channel_members`) — a `dict`, a subclass included
  (`issubclass(type(m), dict)`), is iterated through the unbound `dict.items` alone. Before: the
  `Mapping` test, an `isinstance` against an abstract class, which reads the object's `__class__`
  through its own attribute access on every call (CPython's `_abc_instancecheck`; measured for a
  `dict` subclass), and the mapping's own bound `items()`.
- **`builder.schemas`** (`_schemas`) and **each schema's members** (`_member_keys`) — read as the
  reading read them before this card, whatever their type, a `dict` subclass included: the
  `Mapping` test and the mapping's own bound `items()`, and the members by their own iteration with
  no test (open; below). A key met there is tested and copied as every key is.
- **each key** — tested `issubclass(type(key), str)` before anything else and read as its
  `str.__str__` copy: the NFC form is the copy's, the lone-surrogate test reads the copy's code
  points (`base.holds_lone_surrogate`; no codec — DEC-50 §3.3 and PD-113 §13), and the sets and
  mappings that hold or look up a key (`read_state`'s `seen`, the Σ mapping, the optional keys) and
  the `!r` renderings in `state-key-unserializable` and `state-key-collision` all hold the copy.
  Before: the raw key was hashed and compared there (its `__hash__`, and its `__eq__` where a hash
  matched), its own `encode` called (`_is_serializable`, removed) and its `__repr__` run —
  measured for a `str` subclass on the fifteen tested cells and the project environment; on the four
  CPython 3.14.7 environments `_optional_keys`' and `_defaulted`'s hashing of the raw key and the
  two warnings' `__repr__` ran, and `read_state`'s hashing and `encode` did not,
  `unicodedata.normalize` there already handing `read_state` an exact copy. A schema member's key
  is tested the same way, never by `isinstance`, which read the `__class__` of a key that is no `str`
  through its own attribute access (measured). A channel key that is no `str` gets no Σ entry and
  one `state-key-not-a-string` naming its type through `naming.type_identity`, which reads the type
  through `type`'s own descriptors (DEC-50 §3.9's channel half); before, `unicodedata.normalize`
  raised `TypeError` out of `gebra.extract()`.
- **`_defaulted`** (the default half of `optional`) — a model's `model_fields`, an exact `dict` as
  before, iterated through `dict.items` into a mapping keyed by each name's exact copy, and a
  dataclass's fields keyed by their names' copies (`_by_copy`): no lookup with, or among, the raw
  keys, so neither the looked-up key's `__hash__` (measured, before) nor a stored field name's
  `__eq__` (measured) runs — so a member the raw lookup did not find is found by its name's copy and
  read by the unchanged reads — `isinstance` and `is_required` for a model's member, its `default`
  and `default_factory` for a dataclass's field. The two catches DEC-51 §3.12 lists here
  stand as found — around `model_fields`, and around `dataclasses.is_dataclass`/`fields()` with the
  fields' keying inside it; what no longer runs inside the second is a field name's `__hash__`.

Nothing this card adds runs a method of a `dict`-subclass `builder.channels` or of a `str`-subclass
key: `issubclass(type(x), …)`, `dict.items`, `str.__str__`, the NFC normalization and the
code-point test of an exact `str` run no method a caller supplied, and `type_identity` reads a key's
type through `type`'s own descriptors and asks Python's UTF-8 codec whether a name it read encodes
(so a replaced `strict` error handler runs there, for a type's name holding a lone surrogate — card
EX-46). So a method of such a mapping or key armed to raise is not reached by these reads (the tests
below arm every recorded method to raise).

**Left as found — open.** A `builder.channels` that is no `dict` cannot be read without its own
methods: it is read by the `Mapping` test, which reads its `__class__` through its own attribute
access, and by its own bound `items()` (and the `Mapping` mixin's iteration and subscription behind
it). `builder.schemas` is read the same way whatever its type — a `dict` subclass included, its
`__class__` read by the `Mapping` test and its own `items` looked up and called — and a schema's
members by their own iteration with no test, a `dict` subclass's own `__iter__` included, as the
reading read them before this card. DEC-46 §3.3 rules only that a level whose mappings are not
`dict` instances writes no managed entry, and no frozen sentence gives `builder.schemas` a read
form, so what the Σ reading writes without these reads is no frozen sentence's (WA-03 note PD-136,
routed; these reads stay as found, and the project owner's selections of 2026-12-23 send them to a
ruling after 0.3.0). Where such a read raises, the exception leaves `gebra.extract()` as raised (DEC-51 §3.1; no
catch DEC-51 §3.12 lists takes it). `builder.managed` held as one is not read at all (EX-23). Also
unchanged and not this card's: the reads around the keys — `schema is builder.input_schema` (an
attribute read of the builder, once per schema), `isinstance(schema, type)` and pydantic's
`issubclass(schema, BaseModel)` and `model_fields` (§1 rule 3's model introspection),
`dataclasses.is_dataclass`/`fields()`, the stock channel test's set lookup (it hashes a channel's
class), the `ValueType` read behind that test, the renderer's two comparisons EX-23's entry names
and its residues DEC-50 §3.10 names (EX-36's entry), and `type_identity`'s codec read above.

**What moved**, each for a planted object — every extraction in the suite that plants none is
unchanged in document and warnings, and every golden is byte-identical — measured on both trees
(and on the `0.2.0` wheel's code, run as a source tree on the same environments, where it says so,
for the graph handed to `gebra.extract()`: `0.2.0` read no mounted graph's state):

- a channel key that is no `str` (an `int`, an object, an object whose `__class__` claims `str` or
  raises): the untyped `TypeError`, or the `__class__`'s own exception, out of `gebra.extract()`
  becomes a document with no entry for the key and one `state-key-not-a-string`; a managed key
  whose `__class__` claims `str` or raises, which `_optional_keys` asked `isinstance` of, the same
  (DEC-50 §3.9, §3.12; the `0.2.0` wheel as the tree before);
- a `str`-subclass channel key whose own `encode` refuses an encodable spelling: dropped and warned
  before, written now; one whose `encode` accepts a spelling that holds a lone surrogate: pydantic's
  `ValidationError` out of `gebra.extract()` before, dropped and warned `state-key-unserializable`
  now (DEC-50 §3.3, §3.12) — both on CPython 3.10–3.13; on 3.14.7 the tree as found already gave
  the new outcome; and an exact-`str` key holding a lone surrogate, in a process whose `strict`
  error handler was replaced by one returning a replacement: written with the replacement before
  (and on the wheel), dropped and warned now (DEC-50 §3.1, §3.3; PD-113 §13);
- a `str`-subclass key or a `dict`-subclass `builder.channels` whose own method raises when the
  reading made it ran: the exception out of `gebra.extract()` becomes the document its plain twin
  gets, the method no longer run (DEC-46 §3.9 for tripwire (v)'s builder; DEC-46 §3.3's read form,
  §3.10's ruling, DEC-50 §3.3 and §3.9's copy and test and DEC-51 §3.10 for the rest) — except where
  the raise was inside the dataclass catch: a defaulted field of a node's dataclass input schema, or
  on CPython 3.14.7 of the state schema beside a distinct input schema, named by a key whose
  `__hash__` raises, was read as declaring no default, and its key is `optional` now, the
  `graph_version` moving (INTROSPECTION-SPEC §3, §7.1's schema-default source);
- a `dict`-subclass `builder.channels` or a key whose own method *answers* otherwise than `dict`'s
  or `str`'s: read by its storage or its characters, not by its answer — a `dict` subclass whose
  `items()` hid a member dropped a key from Σ; a key whose `__repr__` answered `'LIE'` put that in a
  warning's message; a stock `OrderedDict` reordered by `move_to_end` decided which of two NFC
  spellings was kept (also on the wheel) — each now gives its plain twin's document;
- **what the change newly reaches**: a member that a planted object's own method kept the reading
  from reading is read now, through the storage read of `builder.channels`, a key's copy or a field
  name's copy. The routes, among them: left out of a `dict` subclass's own `items()`, of an
  `OrderedDict`'s own (a member in its storage alone), or by an `items` set on the instance;
  answered there with another value; ordered behind another spelling of one key; behind a mapping's
  own `items()`, or a read of its `__class__`, that raised; behind a `str`-subclass key whose own
  `encode` refused, or whose own `__hash__` and `__eq__` made the duplicate test answer a collision
  (both on CPython 3.10–3.13 alone — on 3.14.7 the tree before already read that key's channel — and
  with no edit of the builder: a functional `TypedDict` delivers both the key and the member); and a
  `model_fields` member or a dataclass field that a lookup by the raw field name did not find. The
  reads this card leaves as they were run the member's own code where it carries any; those pinned,
  each by the function that makes it: the stock-channel test's hash of a channel's class
  (`_declared_type`; a metaclass's `__hash__`), `typing.get_origin`'s read of a declared type's
  `__class__`, the type renderer's two comparisons (a generic origin's metaclass `__eq__` in
  `_parameterized_name`, a `Literal` member's class's metaclass `__eq__` in `_literal_name`), a
  `str`-subclass `__qualname__`'s `__format__` and `__str__` there and its `__eq__`, `__format__` and
  `__str__` in the reducer naming (`_callable_name`), an alias's arguments object's truth test and
  iteration (`_parameterized_name`), the reducer naming's hash of a reducer's class and its read of
  a function reducer's `__module__` object's `__class__`, and a `model_fields` member's `__class__`
  (`_defaulted`'s `isinstance`) or attribute access (pydantic's `is_required`). Where that code
  raises, the author's own exception leaves `gebra.extract()` as raised where a document was
  returned before, and on the wheel — behind a mapping's own method that raised, that method's
  exception (DEC-51 §3.1; §3.9 is the rule for these sources, and the
  project owner gave the word for them on 2026-12-23);
- **from a document to an exception**: where such a member is one the reading cannot read, the
  extraction raises what the same member raises held in plain sight under its key's or field name's
  exact `str`, from the same function of `extraction/state.py` — among them a half-built
  `LastValue` (an `AttributeError` from its `ValueType`, in `_declared_type`), a typing alias with
  its `__origin__` removed, a half-built `dataclasses.Field` or pydantic `FieldInfo`, and a
  `BinaryOperatorAggregate` with no `operator`; and, named apart, a channel whose declared type is a
  typing alias whose `__args__` is set to `5`, which ends in `TypeError` from
  `_parameterized_name`'s own iteration of them — an error no record rules yet (PD-138). Before,
  and on the wheel, each returned a document — behind a mapping's own method that raised, that
  method's exception — and the project owner accepted these moves on 2026-12-23. Reached through
  `gebra verify`, `gebra verify --strict` or `gebra snapshot`, such a source that returned a
  document now ends on the crash path with exit `2` where those commands reported on the document
  (exit `0` for the source measured, a half-built `LastValue` left out of a `dict` subclass's
  `items()`).

**The vectors** are `tests/extraction/test_state_reads.py`'s, in process, each recorder armed after
the source is built, compiled and mounted (the build itself hashes a channel's class and reads an
annotation's `__class__`), on the builder path, the compiled path and a child level, with one armed
control for every recorder kind and hook: a `str`-subclass key recording `__hash__`, `__eq__`,
`__ne__`, `__lt__`, `__repr__`, `__str__`, `__format__`, `encode`, `__len__`, `__iter__`,
`__getitem__` and `__getattribute__`, declared plain, managed, managed beside a plain declaration,
as one of two spellings of an NFC identifier, holding a lone surrogate, and as a pydantic model's
and a dataclass's field name — nothing recorded, the document and warnings its exact-`str` twin's,
and the same with every method armed to raise the test's own exception; DEC-40 §4 (v)'s builder
with the key's `__hash__` and `__eq__` armed to raise (nothing raised, no hashing probe run, said of
the extraction); a recording `dict` subclass (`__len__`, `__bool__`, `__iter__`, `__contains__`,
`__getitem__`, `get`, `items`, `keys`, `values`, `__getattribute__`) as `builder.channels` and
`builder.managed` (holding a member and empty), and a `dict` subclass under a recording metaclass
(`__getattribute__`, `__hash__`, `__eq__`, `__repr__`, `__instancecheck__`, `__subclasscheck__`) as
`builder.channels` — nothing recorded, the plain twin's document, and the same armed to raise; a
`dict` subclass whose `items()` hides a member as `builder.channels`, a key whose `__repr__` answers
`'LIE'` and a reordered `OrderedDict` — the plain twin's document and message; the open branch
pinned as found — the recording `dict` subclass as `builder.schemas` (the `Mapping` test's
`__class__` read from `abc`'s `__instancecheck__`, then `items` looked up and called by
`_schemas`) and as the state schema's members (`__iter__` from `_member_keys`), and a recording
mapping that is no `dict` (its `__class__` property among the hooks) as `builder.channels`,
`builder.schemas` and the members — its recorded hooks in order, the document the plain twin's,
and, armed to raise an instance of the test's own exception class, that instance leaving
`gebra.extract()` by identity, the reads before it recorded once each and the node bodies' ledger
read empty after the raise; a `(class, None)` pair and a recording holder that a `dict`-subclass
`builder.schemas`'s own `items()` leaves out — not read, that `items()` recorded once by `_schemas`
and nothing of the holder, the plain twin's document; each `builder.channels` route and key route
above with a half-built `LastValue`, the `model_fields` route with a half-built `FieldInfo`, and the
`dict`-subclass route and both key routes with a channel whose declared type is an alias of the
test's own with `__args__` set to `5` (spoiled after the build where a functional `TypedDict`
delivers it) — both sources built before a raise is expected, the exception's exact type and text
and the last frame inside `extraction/state.py` (named by its qualified name from CPython 3.11)
the same as its twin's in plain sight, the withholding method recorded and not run, the node
bodies' ledger read after each raise, and the same source with the member whole returning a
document that carries the key — and, through the `dict`-subclass route, a typing alias with its
`__origin__` removed and a `BinaryOperatorAggregate` with no `operator`, and through a dataclass's
defaults read a half-built `dataclasses.Field` behind a field name whose own `__eq__` hides it, in
the same form; and each newly reached read pinned here — a channel of a class under a recording
metaclass through every mapping route and both key routes, an author's `LastValue` subclass under
a recording metaclass placed by `Annotated` behind a refusing key, a recording annotation object
behind both key routes and as a withheld channel's declared type, a reducer whose operator's class
is under the recording metaclass, a forged `model_fields` member that is no `FieldInfo`, or a
recording `FieldInfo` subclass, behind a field name whose own `__eq__` hides it, and through the
`dict`-subclass route a generic origin and a `Literal` member's class under the recording
metaclass, a generic origin and a reducer class whose `__qualname__` is a recording `str`
subclass, a reducer function whose `__module__` is an object recording its `__class__`, and an
alias whose `__args__` is an object recording its truth test, length and iteration — exactly the
hooks pinned recorded, by the function named, no withholding method, the key carried; and the
first of them armed to raise, the test's own instance leaving `gebra.extract()` by identity,
recorded once, the node bodies' ledger read empty after the raise. Further: DEC-50's two outcomes (a key whose
`encode` refuses, one whose `encode` accepts a lone surrogate) and §3.9's channel half (an `int`, a
recording object, a `__class__` claimant, an object whose `__class__` raises when armed, an object
of a class under the recording metaclass — nothing of the key or its class recorded, its type named
by `type_identity`, at a child level carrying the level), and the managed half reached without
`_optional_keys`' `isinstance` (the claimant, the raising `__class__`, the metaclassed key); a
defaulted dataclass field named by a key whose `__hash__` and `__eq__` raise, in a node's input
schema and in the state schema — read for its default, nothing of the name run; and the
lone-surrogate test with Python's `strict` handler replaced by a recording one — never called by
the extraction, its control in the same test. The guarded child of
`tests/extraction/test_state.py` extracts eight more rows of `sentinel_state.STATE_CASES` — a
`str`-subclass key plain, as tripwire (v)'s builder, and as a pydantic model's and a dataclass's
defaulted field name, a key that is no `str`, `dict`-subclass `builder.channels` and
`builder.managed`, the two `encode` keys — whose keys and mappings trip once armed after the
builders exist, with `StateGraph.compile`, `typing.get_type_hints`, `eval`, `exec`, new imports and
the network armed, and five controls in the same child showing the keys' and mappings' hooks trip.
Before this card, `tests/extraction/test_cross_check_on_request.py` pinned row B1's three pairs from
the Σ reading, and `tests/extraction/test_child_tripwires.py` `builder.channels`' and
`builder.schemas`' `items` at a child level; row B1 now records none (its recorder keeps its control
in the drawn arm), the child pin records no `builder.channels` read and still records
`builder.schemas`' `items`, now from `_schemas`, and `tests/extraction/test_child_expansion.py`'s
pin of a child's channel key that is no `str` raising for its parent is replaced by DEC-50 §3.9's
record at the child's level. The card's evidence — the probe of every read on both trees and twenty
environments, the census of what moved, the round-1 measurements on the `0.2.0` wheel, the red
half, the mutation table, and the narrowing's re-measurement — is under `docs/plan/artifacts/EX-40/`
in the maintainers' development-process repository.

### CLI-26 — an exception the workflow's own code raises during extraction, at the CLI's two calls into it

No extraction path is added, and no read: `gebra.extract()` and the dispatch's `classify` read
what they read before, and run of the author's code what they ran before. What changed is what
the CLI does with an exception that leaves one of its two calls into extraction —
`gebra.cli.resolve.resolve_import_reference`'s `classify(attribute)` (made without `--call`) and
`extract(workflow, …)`: an `ExtractionError` is the typed refusal it was, an exception of the
classes `_LEFT_AS_FOUND` names (`KeyboardInterrupt`, typer's `UsageError` family, the CLI's own
`Refusal`, `UsageFailure`, `OutputError`) is re-raised unchanged, and any other is re-raised as
`ExtractionCrash` from it, for the shell's crash branch. The catch is made by `except` clauses,
which match the exception's type (CPython's exception matching, read from source), and
`ExtractionCrash`'s message names the class by `gebra.naming.type_identity`, which reads the type
through `type`'s own descriptors: measured with a `typer.Exit` of the fixture's that records every
read made through its own attribute access and through its metaclass, and every call of its own
`__str__`, `__repr__`, `__bool__` and `__len__`, no frame of gebra's made one
(`test_what_the_crash_report_runs_of_an_authors_exit_is_the_tracebacks_rendering`), and in process
`test_the_crash_signal_names_the_class_and_reads_nothing_of_the_exception` holds the message to
the same, each recorder fired afterwards as its control. What the CLI newly runs of the author's
object by this card is the crash report's rendering of the exception — the rendering its crash
branch gave every exception it reported before, now also given a `typer.Exit` the author's code
raised, of which typer's `main` read `exit_code` and returned it as the code (measured, as the one
record on the library as found) — and, where code of the exception's own makes that rendering fail
with an exception that is no `SystemExit`, the interpreter's report of the uncaught failure, which
has the author's exception in its chain and runs its code again through `sys.excepthook`, on 3.10.20
the backport's, a third package's code — or, where the workflow's module put a hook of its own there
at its import, runs that hook instead, the author's own code, under which, as measured with a hook
that records itself, none of the exception's code ran (measured on all five; CLI-SPEC §7's CLI-26
note has what each runs). The shell calls `traceback.print_exc()`; whose code renders behind that
call, and so runs the exception's, is the environment's, not gebra's. Measured with the recording
`Exit` on CPython 3.10.20, 3.11.15, 3.12.13, 3.13.3 and 3.13.18: on the four later ones every record
is made by the standard library's `traceback`; on 3.10.20 every record is made by a third package's
code, the `exceptiongroup` backport's (1.3.1), which puts its own functions in the place of
`traceback.TracebackException`'s when it is imported there — importing langgraph imports it, through
anyio, and the resolver imports `gebra.extraction` before either call, so it is in place by then
whatever the workflow's module imports, unless code run before the backport's first import has
replaced `sys.excepthook` with a hook other than Ubuntu's apport hook, since it installs only over
the interpreter's own hook or apport's (`exceptiongroup/_formatting.py:351, 375-389`, read from
source; measured with a workflow module that sets its own hook first; in the recording `Exit`'s runs
the fixture's own import had brought it in) — and replaces none on the other four (measured with a
copy of it imported). On all five the records are `__traceback__`, its own `__str__` (once),
`__notes__` and, carrying none, its `__getattr__` for it, `__suppress_context__` (twice),
`__cause__`, `__context__`, `__class__`, and its class's `__qualname__` and `__module__`; on all but
3.13.18 its own `__bool__` runs too (three times); its `__repr__` and `__len__` do not run. Of an
ordinary exception the rendering makes, on 3.10.20 and 3.11.15, one read through its own attribute
access more than before: `__traceback__`, because the crash signal makes it the cause of the
exception printed (measured on both trees; on the other three that read was made of the exception
printed already). For an exception of some classes the renderer also runs code of another object, as
it did before this card: a `dir()` of the object an `AttributeError` carries, a read on the failing
frame's `self` for a `NameError`, the import of the module an `ImportError` carrying `name_from`
names and a `dir()` of it — measured, with the Pythons each is made on listed in CLI-SPEC §7's
CLI-26 note. The test takes the renderer from the child: the fixture records, as the armed read
creates the exception, which file holds `traceback.TracebackException`'s functions, and the test
pins that the exception's attribute, class and method recorders each recorded, that every record is
made by that file, that the file is the standard library's `traceback.py` or, on Python 3.10 alone,
the backport's `_formatting.py`, `__str__` once and no `__repr__`; the card's landing record has
each sequence. DEC-51 §3.12 leaves to a CLI card what the crash path runs of such an exception, and
the card's landing record routes it. The import, the attribute read and the `--call` call are not
touched.

`tests/cli/test_author_exit.py` holds it in child processes, one per case (`run_gebra`: the module
runner, hermetic terminal variables, the banned-phrase sweep), over
`tests/sample_workflows/sentinel_author_exit.py`. That module builds two chains at import with
nothing armed — a lambda and a tool of its own whose `__getattribute__` raises the armed exception
when `func` is read, and two lambdas — and arms one position on the first read of a case attribute
(its `__getattr__`), after building: the tool's `func`, or a `__subclasshook__` on a `Pregel`
subclass of its own, created at arming and held for the process, raising when asked about
`RunnableSequence`; a process that only imports the module arms nothing and gains no `Pregel`
subclass (`test_importing_the_fixture_arms_nothing_and_makes_no_pregel_subclass`, in a fresh
interpreter, with the arming read as its control). Every lambda and tool body records itself to
stderr and raises a `BaseException`-derived sentinel if run; the armed read writes one ledger line
naming the function that made it — the first frame past `abc`'s hook machinery, as a path relative
to the `gebra` package directory — and whether `gebra.extract()` was on the stack, whether the
function that made the read is the dispatch's `classify`, and whether the module's import had
finished; a summary line at exit lists the bodies run. Every case that reads a case attribute
asserts the ledger: one armed read where armed (`_inward` of `extraction/contracts.py` inside
`gebra.extract()` for `func`; `classify` of `extraction/dispatch.py` for the hook, inside
`gebra.extract()` under `--call`), none where disarmed, and no body run; across every case, no body
ran but in the control that runs one on purpose (`test_no_case_but_the_fired_control_runs_a_body`)
— `test_the_body_sentinel_records_before_raising` is the sentinel's control in process, and
`test_a_body_run_in_a_child_shows_in_its_ledger_even_with_its_sentinel_swallowed` the child-side
ledger's (a body run while its case is read, the sentinel swallowed, named by both lines);
`test_the_fixtures_recording_exceptions_record_when_reached` fires every recorder of the fixture's
two recording exceptions, and has the record of the rendering functions' files name the test's own
when a function of its own stands in the place of `traceback.TracebackException`'s. Every case runs
over its own copy of a store seeded with one snapshot, compared byte for byte after the run: only
the two disarmed `snapshot` controls, which record a version, moved it
(`test_no_case_but_the_disarmed_snapshot_controls_changes_the_store`). The cases: typer's `Exit(0)`
and `Exit(3)` at both positions under `verify`, `--strict`, `--format json`, `snapshot` and
`diff --exit-code` on either side, and under `--call`; a disarmed control for every cell, the
`--call` cells included; a `KeyboardInterrupt` raised inside each call (`130`); typer's `Exit`
raised at import, at the attribute read and under `--call` (the typed refusals as before); `--help`,
a usage error and a typed refusal; the classes CLI-SPEC does not settle, pinned as found; an
ordinary exception, `SystemExit` and gebra's `StoreError`, crash reports before and after; and the
recording `Exit`.
`tests/plugin/test_outcome_exceptions.py` pins the pytest plugin, unchanged, under pytest's own
outcome exceptions raised inside a read, in real inner sessions — in process, and in a subprocess
session for `pytest.exit` — with the inner file's bodies recording to a ledger file, none run (its
control: a marked function that runs one and swallows its sentinel), and its armed read, recorded
before it raises, as made by `_inward` of `gebra/extraction/contracts.py`.
Before the change the new CLI module was red on 39 of its 101 tests — the 28 `Exit` cells, the two
recording-`Exit` cells, the eight crash cells (the resolver's line was absent) and the crash
signal's own test — and green on the other 62 (the red half, run with the library as found first
on `PYTHONPATH` for the test process and every child).
A mutation table over `gebra/cli/resolve.py` (on `/tmp` copies of the landed `src/`, judged by the
new CLI module with the copy first on `PYTHONPATH` for every child) killed 14 of 14 mutants — each
catch removed, each of the five classes taken out of `_LEFT_AS_FOUND`, both catches narrowed to
`Exception`, `ExtractionCrash` made an `Exception`, the crash replaced by a typed refusal, the
chaining dropped, the message rendering the exception, the `extract` catch re-raising the exception
as it came, and the message reading the class through the exception's own `__class__` — and the
no-change control passed.
The card's evidence — the census probe on both trees, the red half, the plugin measurement and the
mutation table — is under `docs/plan/artifacts/CLI-26/` in the maintainers' development-process
repository.

### EX-29 — Coercion K reads a value by its own type, and an `Enum` member by what its own dictionary stores

No extraction path is added. The digest path's Coercion K (`gebra.extraction.digests`) changes how
it reads the values it is handed: a model's fields, a mapping's members, a binding's `kwargs`, and
what a chat prompt's messages hold (INTROSPECTION-SPEC §7.4 (b)–(d); DEC-38 §3.11; DEC-51 §3.4;
DEC-52):

- *The dispatch* (`_coerce`, its container arm's inner tests, and `_coerce_members`) tests
  `type(value)`: by identity for `bool`, and with `issubclass` for `SecretStr`, `enum.Enum`, `int`,
  `float`, `str`, `bytes`/`bytearray` and the five container classes. It tested the value with
  `isinstance`, which reads `__class__` through the value's own attribute access whenever the type
  check fails. The hook `issubclass` asks is the *named* class's metaclass's `__subclasscheck__`;
  for each class K names there it is `type`'s own
  (`test_the_classes_k_tests_against_ask_no_hook_of_an_authors`, which fails if a pydantic release
  makes `SecretStr` an ABC).
- *`bool`'s row* is the one that hands a value on as it is, so it takes `bool` itself and nothing
  else. From CPython 3.12 on an `int` subclass whose metaclass's `mro()` lists `bool` passes an
  `issubclass` test against it, an `Enum` over `int` among them; handed on, such a value was
  rendered by the serializer through its own `__str__`. The rows after it give exact copies, markers
  and new containers, so what K returns holds no object of an author's class. This is K's row alone.
  The `args_schema` that extraction takes from a tool into a node's contract does not go through K
  (`gebra/annotations/contract.py` reads it and `gebra/ir/canonical.py` serializes it). EX-29
  changes neither file, and this entry claims nothing of that path.
- *The member test* (`_omitted`, the `None` and `SecretStr` tests K's three callers make of a member
  — `_config_input` for a model's fields, `_coerce_mapping` for a mapping's members,
  `_bound_overlay` for a binding's `kwargs`) takes the same form.
- *The `Enum` read* (`_stored_value`) gets the member's own instance dictionary through
  `enum.Enum`'s `__dict__` descriptor, accepts it as a `dict` by `issubclass(type(d), dict)`,
  iterates it with the unbound `dict.items`, and takes the value under a key whose type is exactly
  `str` and whose text is `'_value_'`, the type tested first. It read the member through
  `enum.Enum`'s `value` getter, whose body reads `self._value_` through the member's own attribute
  access. A member whose dictionary holds no such key, or whose dictionary the interpreter refuses
  to read with an `AttributeError` or a `TypeError`, or is no `dict`, is K's last row: the marker
  naming its class (DEC-52 §3.2–§3.4). A member is on K's cycle path, by its identity.

What this reads of an author's value is its type slot, the names of its class through `type`'s own
descriptors (unchanged: `naming.digest_type_identity`), its content through the unbound accessors K
already used (`int.__index__`, `float.__float__`, `str.__str__`, the container tables), and, for an
`Enum` member, its instance dictionary's table. What it does not reach, each with a recorder that
stays silent and a control that fires it: the value's `__class__` and `__getattribute__`; a member's
`_value_` through a property, `types.DynamicClassAttribute` or another descriptor of the class or a
base, a metaclass's `__get__`, `__getattr__` and `__getattribute__`; the `__eq__` and `__hash__` of a
planted key, of the member itself and of its class; the methods of a planted `dict` subclass and of
an object that is no `dict`; the `__eq__` and `__hash__` of a key planted ahead of `'__module__'` in
the class's namespace, on the way to the marker; and the renderings, conversions, comparisons and
iteration a subclass of one of K's classes overrides. Of these, the library before this change ran,
over the same values on the same environments: `__class__` and `__getattribute__`, a `_value_`
property or other descriptor, a metaclass's `__get__`, `__getattr__`, a planted key's `__eq__`, and
the `__str__` of an `int` that lists `bool`. The others it did not run either; they are recorded so
that a read which reached one would show. All of this is code reached *through the objects read*. A
profiler, a trace function, an audit hook or a finalizer the author installs runs whatever K reads,
and none is recorded here.

The reads of the author's own that this path makes outside K are unchanged, and some of them can run
the author's code. The names of a model's fields are read off its class, through that class's
metaclass, which may be the author's. `digests_for` tests a node's bound object with `isinstance`,
and this path tests the same way what it reads off a template, a model's class or a binding before K
has it; such a test reads `__class__` through the tested object's own access where the type check
fails (EX-20's entry above lists the first for a mounted graph). And a model's field is read with
`getattr`, as (c) prescribes, which can reach a base's property or a subclass's `__getattr__`
(`test_the_prescribed_field_read_can_reach_a_shadowing_property` and its sibling); an exception out
of it leaves `gebra.extract()`, but for the `AttributeError` (e)'s edge is told by
(`test_an_exception_a_models_own_property_raises_leaves_the_extraction`).

Held by:

- `tests/sample_workflows/enum_member_shapes.py` — the ways DEC-52 was measured over of an `Enum`
  member coming by a stored value or by none, one row each (but the hostile plain member, which is
  `RecordingMember` below, and the member of a class whose name no codec can write, which
  `test_enum_member_values.py` makes), and five rows beside them, two of a class that lists `bool`:
  the value it is made from, the JSON K must give it, and the author's hooks an ordinary read would
  run, each paired with that read. Rows only some interpreters can make say so by what the
  interpreter answers, not by its version;
- `tests/extraction/test_enum_member_values.py`, in process: each row alone and in a field, a
  mapping, a list, a set, a binding's `kwargs` and a static message's content — through `coerce()`,
  `config_form()`, `prompt_form()`, `digests_for()`, `gebra.extract()` and `graph_version()`, with
  an empty log, the declared outcome in the built-in types themselves, and digests equal to those
  of a twin holding that JSON as data; then every hook's own control, on the same object. Two of
  the rows again in a tuple and at the single values a prompt's messages hold; all rows at once on
  the builder and compiled paths.
  What the dictionary read refuses and what leaves it, on a stand-in for the descriptor;
- `tests.sample_workflows.sentinel_digests`' recording values — `RecordingMember` (DEC-38's hostile
  `Enum`), `ClassRaiser` (a `__class__` that raises), four claimants, a recording subclass of each
  of K's classes (for `bool`, `RecordingBool`: an `int` subclass that lists it, where the
  interpreter makes one) and four `Enum` shapes — all in the coercion table; `RecordingMember`,
  `ClassRaiser`, `ClaimsBool`, `RecordingBool` and `MixinShadowed` in the prompt table;
  `RecordingMember`, `ClassRaiser`, `ClaimsSecret` and five of the subclasses in the config table;
  and, in the `recording-values-chain` workflow, those five of the prompt table in its prompt,
  `RecordingMember` and `ClassRaiser` in its model, and these two and `RecordingBool` in its
  binding;
- `tests/extraction/test_digests.py`'s guarded child, which turns the recorders on once its fixtures
  are built and reads these tables and workflows and every row of `enum_member_shapes.py` — each
  row alone, and all the rows in one more extracted workflow — with network, `compile`, the
  `Runnable` entry points and `builtins.repr` armed;
  `test_each_hook_of_each_enum_shape_is_armed_in_the_child` then fires every row's hooks in that
  child, and the fixture-surface controls fire twelve of the recording values';
- `tests/extraction/test_coercion_dispatch.py`, in process: DEC-51 §3.4's value whose `__class__`
  raises, held by a stock chat model's `metadata` directly, inside that mapping and in a binding's
  `kwargs`, extracts with its digest and `graph_version` equal to a same-identity twin's; each
  recording subclass and each claimant at the three callers, the digest over them included, with
  nothing but the built-in types in what K gives; and, armed, each hook planted on each of those
  subclasses, by itself.

On the library as found the guarded child ends at an armed hook the old read reached, and DEC-51's
three positions fail on `ClassRaiser`'s raise out of `digests._omitted`, called from
`_config_input`, `_coerce_mapping` and `_bound_overlay` in turn.

### EX-50 — a declared `args_schema` read by each value's own type, so that nothing of the author's is in the contract, the hash or a dump

No extraction path is added. The route is one this file did not list: how a value of a node's
`args_schema` — a tool's own, or the one `@gebra.contract(args_schema=…)` declares — reaches the
contract (`gebra.annotations.contract._json_data`, behind the decorator and behind
`gebra.extraction.contracts._tool_contribution`), `graph_version` (`gebra.ir.canonical._foreign`,
then `_emit`) and a dump (`gebra.ir.serialization._json_ready`).

**As the tree had it.** Each of the three functions asked `isinstance(value, bool)` first and
returned what passed as the object it was given. Two kinds of object pass without being `True` or
`False`: one whose `__class__` answers `bool`, and, where the interpreter makes one (CPython 3.12
on), one of an `int` subclass whose metaclass's `mro()` lists `bool`. Such an object stood in the
contract, in the document and in the tree the emitter writes, and the author's code ran wherever it
was next touched. Measured with recorders, through both entry points, on the fifteen tested cells,
CPython 3.14.7, pydantic 2.11 and 2.12 and the project's environment, the same on `0.2.0`:

- at the declaration, or at the read of a tool's schema: `__class__` and `__getattribute__` — of
  every value there that is not exactly of the type asked for, since an `isinstance` that misses the
  real type reads `__class__` through the value's own attribute access;
- inside `gebra.extract()`, whose resolution compares contracts by their canonical bytes, and again
  in `graph_version()`: the object's `__str__`, with a number's or a container's `__repr__` behind
  it, and a `str` subclass's `__iter__`;
- in the two dumps, by pydantic's serializer and the encoders: `__class__`, `__getattribute__` and
  `__getattr__`, a sequence's `__len__` and the `__hash__` of the value's metaclass; in the YAML one
  its `__repr__` too, and its metaclass's `__getattribute__` and `__eq__`. The `__len__`, the
  `__eq__` and, in the JSON one, the metaclass's `__hash__` ran on some pydantic releases of those
  only;
- where the hash refused a value for its type, the `__getattribute__` of its metaclass, for the name
  in the message; and, in a document built by hand, the same where a dump refused one so, and the
  `__getattribute__` and the `__eq__` of the metaclass of a key that is no string, in the hash and
  in both dumps.

**What the change makes of it.** Each value and key is asked for `type(value)`: `bool` by identity,
every other JSON type with `issubclass(type(value), …)`, which asks the built-in class named and
nothing of the value's; and is read through that type's unbound accessors. What each function
returns is data of the built-in types themselves, and an object of no JSON type is refused, named
off its type's own slot (`gebra.naming.type_identity`, `type_name`). `_emit`, where a value becomes
text, is written the same way, and the tool's read tells a schema object, a `dict` by its own type,
before it asks anything else. None of the recorders records then, `__class__` and `__getattribute__`
included, for a value, a key or a `dict` given as the schema, across the declaration,
`gebra.extract()`, `graph_version()`, both dumps, `gebra verify` and `gebra snapshot`. Two tests
beside it in `canonical.py` were of the same kind and are made the same way: an `idempotent` or
`deterministic` that is a model of an author's own subclass whose `__class__` answers `bool` was
handed on, and a state value whose `__class__` answers `str` was read as the text it is not, and
ended there in an `AttributeError`.

**What still runs, and why.**

- *The tool's read* is `tool.args_schema`, which a property of the author's may answer. What is
  there and is no `dict` is asked whether it is a class, by `isinstance`, which reads its
  `__class__` once and through its `__getattribute__`: the one `__class__` that extraction's own
  code still reads on this route. It stays because a tool may hold a model class behind a proxy,
  whose own type is no class. What the read raises leaves `gebra.extract()` as raised (DEC-51 §3.1,
  §3.4), but for an `AttributeError`, which `isinstance` takes for no answer. What says it is a
  class is asked by `issubclass` whether it is a pydantic model, which reads one attribute of an
  object whose own type is no class (`__bases__`; on pydantic 2.11, `__pydantic_decorators__`). A
  model is asked for its `model_json_schema()`, and pydantic calls there what the author gave it to
  call — `__get_pydantic_json_schema__`, and, measured, a callable `json_schema_extra` of the model
  or of a field, a `model_title_generator` and the serializers of a field's default. Its reads,
  measured: of the class, its metaclass's `__getattribute__` and, on pydantic 2.11, `__eq__` and
  `__hash__`; of what a `json_schema_extra` holds, a value's `__class__`, `__getattribute__` and
  `__getattr__`, a `str` subclass's `__hash__` and, as a key, its `__eq__`, a `list` subclass's
  `__iter__` and `__len__`, a `dict` subclass's `__contains__`, `__getitem__`, `items` and `keys`;
  of an object that only claims to be a `str`, a `list` or a `dict`, its `__hash__`, `__iter__` or
  `__contains__`; and of a `list` subclass that claims `dict`, its `__contains__` and `items`.
  INTROSPECTION-SPEC §1 rule 3 names three of these ("attribute reads", "`isinstance` checks",
  "pydantic model/JSON-schema introspection"); the list does not name the `issubclass`, which is
  made as it was found; §1's residual names only the hooks `abc` runs when such a check misses, and
  DEC-51 §3.12 licenses no read. What comes back is then read as any schema is.
- *`pure`, `idempotent` and `deterministic`* take what `isinstance` admits as a `bool` and carry
  what `bool()` answers for it, which is `True` or `False` itself, so nothing is handed on. The
  `__class__` read and the `__bool__` run inside the author's own call of the decorator; the
  sidecar's values are TOML's, and a tool declares only its schema. Left as found, and pinned
  (`test_a_boolean_slot_carries_true_or_false_and_never_the_object`), as `temperature`'s `float()`
  is (EX-32).
- *What was built by hand around such an object* — an IR model, whose `args_schema` holds what it is
  given, or a `NodeContract` set as `__gebra_contract__`, which no decorator made. The hash reads it
  as above and runs nothing of it. A dump runs pydantic's `model_dump` first, as found: measured
  there, `__class__`, `__getattr__`, `__getattribute__`, a sequence's `__len__`, a `str`-subclass
  key's `__hash__`, and the metaclass's `__hash__` and `__eq__`. The resolution hands a contract's
  value it discards to the same serializer, inside `gebra.extract()`, and there this change moves
  what runs, since the hash now refuses what it rendered or failed on before. Of an object of no
  JSON type that claims one, or whose `__class__` raises: `__class__`, `__getattribute__`,
  `__getattr__` and its metaclass's `__repr__` — and, with pydantic 2.14, of one that claims a type,
  its metaclass's `__hash__` the first time pydantic meets that class in a process and its `__eq__`
  each time after — and pydantic's error leaves, as for any other such object; before, `__class__` and `__getattribute__`, and the
  `__str__` of one that claims `bool`. Of a number the hash refuses, of a `str` that holds a lone
  surrogate and of a `dict` around such an object, each claiming `bool`: `__getattribute__` and
  `__getattr__`; before, `__class__`, `__getattribute__` and the value's own `__str__` and
  `__repr__`, or the `str`'s `__iter__`. Of a key of an `int` or `float` subclass that claims `str`:
  `__getattribute__`, `__getattr__` and the key's own `__str__` — or its own `__repr__`, where its
  class leaves `__str__` as the number's — whose text the `slot-not-carriable` warning's `detail`
  then holds as a member name of the schema it discards; before, `__class__` and
  `__getattribute__`, and a `TypeError`. A key of such a subclass that claims nothing has its own
  `__str__` run there, and its text held so, on `0.2.0` and as found too. Pinned
  (`test_a_contract_set_by_hand_around_such_an_object_ends_in_pydantics_error`,
  `test_a_subclass_refused_in_a_contract_set_by_hand_is_asked_for_attributes`,
  `test_a_class_met_again_in_a_contract_set_by_hand_is_compared_by_its_metaclass`,
  `test_a_number_key_in_a_contract_set_by_hand_is_rendered_into_the_warning`).

**The same hand-on elsewhere under `src/gebra/`**, looked for at every test of a value for `bool`,
`int`, `float` or `str`. Not mended here, each for the reason given: a warning's `detail` gate
(`extraction/warnings._reportable`) returns what passes as it is, and is handed exact copies —
counted over the extraction, annotation, CLI and verify suites, no object of a workflow's reached it
but from the gate's own tests; a synthetic selector (`ir/identity.synthetic_segment`) is copied
through `str.__str__` or `int.__repr__`, and a `bool` refused; the fixture loader's check
(`testing/fixtures._check_json_carryable`), the sidecar's records and the store read a parser's
values, which are the built-in types'; a `Version` (`versioning/models.py`) renders and compares the
counts its caller made it from; a validator's test of a state value
(`verify/properties/dataflow_completeness.py`) reads two flags of it and hands nothing on; the
plugin's and the CLI's options are the user's own; the IR's other slots are strictly validated, and
none keeps an author's object (measured at each of the 65 places its models' fields hold a scalar, a
key or a member of a tuple, over these shapes); and the names read off a node, a router, an
interrupt list, a state type or a reducer are other cards' and open notes' (EX-47; EX-D15, PD-135).
Beside these last is the type renderer's comparison of a `Literal` member's class
(`extraction/state._literal_name`), which EX-40's entry above pins as found: it asks that class's
metaclass, it is a state key's declared type and no schema's, and what follows from the answer is
recorded, and not ruled, in PD-146 §8.

Held by:

- `tests/sample_workflows/schema_value_shapes.py` — the shapes: what passes for a `bool`, by its
  `__class__` or by its class; the claimants of the other JSON types and a `__class__` that raises,
  on an object of no JSON type and on a subclass of one; and a value of each type that claims
  nothing; each with what it is by its own type, and a recorder on fourteen hooks of the value and
  four of its metaclass, each paired with the ordinary read it watches. Which interpreter makes a
  class that lists `bool` is asked of the interpreter;
- `tests/extraction/test_schema_values.py` — every shape through both entry points, declared,
  extracted, hashed and dumped, twice: nothing recorded, the outcome of a plain value of its type,
  and every recorder's control on the same object; the three functions and the emitter alone; keys;
  the schema object itself, with the one read a tool's still gets, and a proxy standing for a model
  class, with what is asked of it; two tiers declaring one schema; the digest `0.2.0` gave a schema
  of JSON data; documents, contracts and models built by hand and the boolean slots; a guarded child
  over every shape with the network, `StateGraph.compile` and the bodies armed, and a control for
  each; and `gebra verify` and two `gebra snapshot` runs as processes over nine of the schemas,
  which report what ran, with a workflow that renders its own value as their control;
- `tests.sample_workflows.sentinel_contracts`' four `class-liar-args-schema` rows, whose `__class__`
  raises a `BaseException`, in the decorator surface's guarded child, and
  `sentinel_resolution.ArmedOutsizedInt`, whose `__getattribute__` is now armed with its other
  hooks.

On the library as found every shape fails, those that claim nothing included, since each was asked
for its `__class__`: through both entry points, at each of the three functions and in a document
built by hand. So do the keys that are no string, a `dict` given as a tool's schema, the two verbs,
and the guarded child, which ends at the first dump, in the encoder's `TypeError`. What passes there
is what the change leaves as it was: the premises, plain JSON data, a key that is a string or of an
exact built-in type, a `dict` subclass as the decorator's schema, a proxy standing for a model class
and the three boolean slots.

### EX-25 — the `assign`, `each` and `leaf` tokens, a compiled graph met as a fragment child, and what is read beneath them

No extraction module is added. The §5 walk (`lcel.py`) reads three more shapes, and discloses a
fourth (DEC-40 §3.5; INTROSPECTION-SPEC §2 row 3, §4.1, §5 rule 3); what stands beneath the new
tokens then comes to the reads every fragment node gets. What an exception out of one of those reads
gives is DEC-51's.

**The admissions**, and what each reads:

- *`leaf`* (`stock.is_leaf`, through `lcel.kind_of`): the object's type by the built-in one-argument
  `type`, compared by identity with three exact classes, and that type's MRO read through `type`'s
  own `__mro__` descriptor, each class compared by identity with four base classes — no
  `isinstance`, no `issubclass`, no attribute read of the object, so a `__class__` liar is not
  admitted and keeps the refusal of 1.0/1.1 output. A class with a composite base on the same MRO
  answers no `leaf` (`lcel._on_a_composite_base`), and is named by its base kind and warned as
  before. For the `opaque-lambda` record (DEC-40 §3.11, the root case only) `func` and `afunc` of an
  exact `RunnablePassthrough` are read, its own pydantic fields, which §6's wrapper walk reads too;
  a generator is told by its exact type, and nothing of it is read for the record.
- *The `assign` frame* (`lcel._children`): an exact `RunnableAssign`'s `mapper`, a pydantic field
  read through the stock class's attribute access, then the mapper tested by `type(mapper)` alone
  against `RunnableParallel` and against `RunnableParallel[dict[str, Any]]`. The subscription is
  evaluated while the mapper is held, in `stock._stock_parametrization`, a function of no argument,
  and never remembered. It is pydantic's own `__class_getitem__` over two stock objects; where no
  mapper holds the parametrization alive, pydantic builds it again there, through its own machinery
  and the stock classes' hooks, with none of a mapper's names or classes (DEC-51 §5 row 22; arranged
  in an interpreter of its own). Only an admitted mapper's `steps__` is read, by the `map` rule; a
  declined one is named through `type_identity`, its type only, and warned
  `lcel-composition-not-stock`. On pydantic 2.11 and 2.12 the class is one to a thread, and to a
  context that does not share pydantic's cache, and a stock mapper built in another is declined so
  (open note PD-150): less is read, never more.
- *The `map` rule's keys* (`lcel._map_children`, `_names_a_segment`): a key no node id can spell —
  an empty one, or one holding a lone surrogate — sends the frame to indices. The grammar is asked
  through an exact copy of the text a `str` subclass stores, and runs nothing of the key. What the
  rule does run of a planted key and container is listed with the reads below.
- *The `each` frame*: an exact `RunnableEach`'s `bound`, as a binding's is read.
- *A subclass of either*, found by `isinstance` against `RunnableAssign` and `RunnableEachBase` and
  then by the base standing on the unbound MRO of the object's type (`lcel._is_a_subclass`): what
  `__class__` claims, or a hook answers, names no object by these two kinds, and it keeps the
  refusal of 1.0/1.1 output.
- *A compiled graph met as a fragment child*: `isinstance(child, langgraph.pregel.Pregel)`, the
  concrete-class check, which reads the child's `__class__` through its own attribute access and,
  where the type itself is no answer, asks `abc` — and so the `__subclasshook__` of an author's
  `Pregel` subclass, or the `__subclasscheck__` of its metaclass — about the child's type, as the
  direct-mount read's `isinstance` does (§4's EX-20 entry). Nothing more of the child is read for
  it, its `builder` never; it stays one node and is disclosed once, at its id. The check takes the
  answer it is given: a child such a hook answers for is disclosed too, and no byte of the document
  moves (DEC-51 §3.5).

**The reads that are newly made.** All but the last two are reads other fragment nodes already got,
now reaching an author's object at a root every release refused or beneath a frame it read as one
node; the last two reach every chain handed to `gebra.extract()`, one that holds none of the three
tokens included:

- §6's wrapper walk (`contracts.walk`, `_followable`, `_inward`;
  `annotations/contract.read_contract`): the `__class__`, the wrapper members (`__wrapped__`,
  `func`, `afunc`, `coroutine`, `bound`) and the `__dict__` of a root named `%leaf[0]`, `%assign[0]`
  or `%each[0]` and of what its wrapper members hold (of a callable object a passthrough or a stock
  tool holds, the `__class__` alone), of an `assign`'s branches, and of what an `each` at the root
  maps over (as a chain step an `each` had its `bound` followed before). Its class checks ask `abc`
  about each of those types, and so the hooks of an author's `RunnableLambda` subclass, and of a
  `Runnable` subclass about a callable object held; `abc`'s caches compare and hash the class of a
  callable object held — and, under a fallback, a class its function names as its return annotation,
  which langchain-core hands to `issubclass` — and so run that class's metaclass's own `__eq__` and
  `__hash__` where an author's metaclass defines them, as at a chain's step before (whether they run
  depends on what the process checked before); on pydantic 2.11, of a `BaseTool` subclass too;
- what langchain-core reads of an author's object to answer that walk's read of a wrapper of its
  own, each through the object's own attribute access (below). Of a callable object its runnable
  holds, or that a `functools.partial` there wraps, a binding has `inspect.signature()` read the
  `__class__`, `__code__`, `__defaults__`, `__kwdefaults__`, `__name__`, `__signature__` and
  `__wrapped__`, call a `__signature__` that is a function on CPython 3.12 and 3.13, and run the
  `__get__` of a descriptor that stands as the class's `__call__` — and, measured, read the
  `__annotations__` on CPython 3.10 to 3.13, run the object's own `__eq__` on 3.10 and 3.11, and on
  3.10 its metaclass's `__getattribute__` for `__call__`; a fallback has `typing.get_type_hints()`
  read the `__annotations__`, `__class__`, `__globals__`, `__no_type_check__` and `__wrapped__`, and
  run the `__repr__` before CPython 3.14, as it does of what a partial or an `itemgetter` holds; a
  configurable runnable has `functools.wraps()` read the `__dict__`, `__doc__`, `__module__`,
  `__name__` and `__qualname__`. Every interpreter tested reads these, and each a few members more.
  Of a tool a configurable runnable holds, the wrapper members themselves are read;
- at the same places the contract resolution (`contracts._declared_slots`, `_elected_carrier`,
  `_declares_writes`, `annotations/resolve._elect`, `_normalized`): the methods of a contract of an
  author's own class (`declared_slots`, `slot_value`, `__ne__`), and the items and the truth of a
  value set by hand in one; under `read_contract`, the `__class__` of what stands where a contract
  is kept, and the `__eq__` of a key planted there; and what §4's inference asks of an annotation
  object of a function a passthrough holds (`annotations/inference._annotation_keys`), its
  `__class__`;
- at the same places a tool's `args_schema`, the `__class__` of what it answers, and the
  `model_json_schema()` of a model class (`contracts._tool_contribution`);
- §7.4's digests (`digests.digests_for`, `_config_input`): the `__class__`, the model fields and the
  type's `model_fields` of the same objects, and of what an `each` maps over as a chain step; and
  the `__class__` of what a stock prompt's `template` or `messages`, a message template's `prompt`
  or a binding's `kwargs` holds where it was set to an object of another class
  (`_string_template_bytes`, `_chat_template_bytes`, `_inner_template_form`, `_bound_overlay`). On
  pydantic 2.11 the two class checks of `digests_for` ask the hooks of an author's
  `BasePromptTemplate` and `BaseLanguageModel` subclasses;
- §5's walk (`lcel._closure_source`, `_closure_candidates`, `consider`, `_is_stock`,
  `_read_attribute`, `_children`): what a lambda in a branch, or mapped over, wraps, its function's
  globals — `__contains__` and `__getitem__`, where they are a mapping of an author's — the objects
  its body names, the `__module__` a class it names answers through its metaclass, and the member
  the body names of an author's object that a stock binding wraps; the list a sequence, a
  `RunnableBranch` or a fallback there holds its runnables in, and a pair of such a branch
  (`__len__`, `__getitem__`), where it is an author's; and an admitted mapper's keys and the
  container that holds them (`lcel._map_children`), whose own `__hash__`, `__iter__` and
  `__getitem__` run where a mapper was planted with a `str`-subclass key in a `dict` subclass (and
  `__len__`, up to CPython 3.13); a key's `__eq__` too where two hash alike and, up to CPython
  3.13, where two are one text under NFC; the container's `values` in place of its `__getitem__`
  where the keys cannot name the branches; and the `__class__` of a key that is no `str`, or of
  what stands in the mapping's place and is no `dict`;
- the concrete `Pregel` check, of every child of every frame;
- two class checks of an object no kind's admission names, against `RunnableAssign` and
  `RunnableEachBase` (`lcel._warn_foreign_composite`), beside the seven it had. On pydantic 2.12 and
  later each reads the object's `__class__` and asks no hook. On 2.11 each reads its
  `__pydantic_decorators__`, and of an object that has one — a pydantic model — reads the
  `__class__` too and asks `abc`, and so the hooks of the named class's subclasses.

**What one of them gives when it raises** (DEC-51 §3.1, §3.3): the exception as it was raised, out
of `gebra.extract()`, after that one read — no document, no typed refusal, and no further read of
the author's objects. What a `__class__` gives that answers no class, or raises `AttributeError`, is
told below. Three outcomes another sentence gives stand: an `AttributeError` out of a member read
made with a default is the member's absence — of the `__dict__` no attached contract (of a pydantic
model, pydantic's `__getattr__` then answers with the model's own dictionary, and a contract there
is found), of a type's `model_fields` a digest that takes in no field; one out of a model field's
read is the absent digest, warned `model-field-unreadable` (INTROSPECTION-SPEC §7.4 (e)); and a
tool's `args_schema` that raises an `Exception` is `tool-schema-unreadable`, as is, by the build's
own catch, a `model_json_schema()` that does (DEC-51 §3.1). The same chain bound to a graph's node
is one node, and none of the reads above is made of what it holds.

**A read that runs an author's annotations.** Asked for a wrapper member it lacks, langchain-core's
`RunnableWithFallbacks` answers from the runnable it wraps, and calls `typing.get_type_hints()` on a
callable it finds so. §6's walk therefore has the annotations of a function a fallback wraps
evaluated wherever it reads the fallback — a chain's step, a root, a graph's node, on the library
before this entry too — and now in an `assign`'s branch, and beneath a bare `each`: a call in an
annotation runs, and what the evaluation of one raises leaves `gebra.extract()` — `NameError` for a
name that is imported for typing alone, `SyntaxError` for quoted text that is no expression,
`TypeError` for a union with a quoted name, and, on CPython 3.10, `TypeError` for a return
annotation that is a subscripted built-in (`dict[str, Any]`, `list[str]`, an `Optional` of one; as
an object or as text), which langchain-core hands to `issubclass`. One that names a missing
attribute reads as a member the fallback lacks, and the contract of the function is not found for
the fallback's node. A `RunnableBinding` calls `inspect.signature()` on it instead, which evaluates
the annotations CPython 3.14 defers in the annotation's own scope, as a fallback's
`typing.get_type_hints()` does: a name of the enclosing function resolves and a call written there
runs, on all four langchain-core lines tested, at an `assign`'s branch, a chain's step and a graph's
node alike (DEC-51 §3.7: an evaluation in a deferred annotation's own scope does not conform); and
on two of them (1.1.3 and 1.3.3, not 1.8.0 or 1.9.2) a name it cannot resolve ends it, with the same
`NameError` at the same places. Of a callable that is no function of Python's, a fallback has the
`__annotations__` evaluated where it answers them: a class does, and an object whose class annotates
a field (from CPython 3.14 on, one whose module has `from __future__ import annotations`); for such
an object `typing` evaluates in the namespace the object's own `__globals__` answers, read through
its attribute access — a mapping of the author's, where a call written in the annotation runs
(measured on all 23 environments) — and in none where it answers none; so, where it answers none, an
annotation held as text, quoted or under that import, that names anything but a built-in ends in
`NameError`. Either call can fail over another one, and what it raises leaves `gebra.extract()` too:
`TypeError` under a fallback, before CPython 3.14, for a `functools.partial`, an
`operator.itemgetter` or another callable object that is no function, method or class and answers no
`__annotations__`; `ValueError` under a binding for a built-in whose signature Python cannot give
(`dict`, `int`, `str`, `max`), and for an `itemgetter` on CPython 3.10. Nothing of an author's runs
on the way where neither the callable nor what it holds is an author's; where one is, its members
can be read and its `__repr__` run. No body runs. Pinned as the tree gives it; whether
INTROSPECTION-SPEC §1 rule 3 reaches an evaluation a library makes inside a read of its own object
is open note PD-151.

Held by, each recorder armed only after its object is built and each with an armed control:

- `tests/extraction/test_lcel.py`'s guarded child (`_TRIPWIRE`): every table case — the passthrough,
  pick, generator, prompt and parser leaves, the assign and each frames, a `RunnableEach` subclass
  whose `bound` is a runnable armed to raise if it is run, at the root and as a chain step
  (`%each[0]` and `%seq[1]`, warned; DEC-51 §3.2), and the compiled-graph children — extracted with
  `invoke`, `ainvoke`, `stream`, `astream`, `batch`, `abatch` and `get_graph` armed on every class
  of every case's root and of the fragment child's `Pregel`, and with `uuid4`, `compile` and the
  sockets armed; its controls fire a passthrough's, an author's runnable's, a generator's, the each
  subclass's, its `bound`'s and the `Pregel`'s `invoke`. It arms no `transform`, which runs a
  generator's body: the table's generator body records in `sentinel_graph.TRIPPED` when it is
  advanced, the child reads that ledger after the extractions, and a control advances the body by
  hand there, its error swallowed. The chat-model leaf is held in the main test process by
  `ArmedChatModel`'s recording bodies, and the tool leaf by its implementation, which raises;
- `tests/extraction/test_lcel_tokens.py`: the leaf admission over a `BaseTool` subclass recording
  every attribute read, with nothing recorded, and the functions that decide a `leaf` naming no
  `isinstance`, `issubclass`, `getattr` or `hasattr` (read off their code objects, nested ones
  included), with both modules' `isinstance` replaced by a recorder; ten `__class__` claims at the
  root, each refused with nothing read but the `__class__` (and, on pydantic 2.11,
  `__pydantic_decorators__`), and those of an assign or an each in a chain, a plain step; the
  spoofing mapper, a subclass of the stock parametrization with its generic metadata reassigned to
  the parametrization's own and every attribute read raising once armed, at the root and as a chain
  step; two stock assigns in a fresh interpreter, the first dropped and its class collected; a
  mapper of an author's own class with no stock one alive, and a stock one built in another thread;
  the two keys no node id can spell; a `RunnableEach` subclass whose `bound` is read once, by the
  wrapper walk, never by the §5 walk; a contract on a generator's function, not read; a tool whose
  `args_schema` raises; and a `__class__` liar claiming `CompiledStateGraph`, whose `builder` raises
  and is not read;
- `tests/extraction/test_lcel_reads.py` over `tests/sample_workflows/sentinel_reads.py`: 134 newly
  read positions and 25 the library read before, each with one watched read (131 and 24 on pydantic
  2.11, which asks nothing of an object set where a contract is kept). Armed, the very
  instance made before the extraction leaves it, of a class of its own, after one read by the
  function the position names, the ledgers read afterwards; answering, the twin's document and its
  readers. Where a tool stands the instance is a `BaseException` that is no `Exception`, since the
  tool-carried tier catches `Exception` around a schema's own calls. Beside them: a later object not
  read after a raise, and read in the twin; the chain bound to a graph's node; a `__class__` that is
  no class (`abc`'s own `TypeError`), and one that raises `AttributeError` — on a tool a
  `RecursionError`, through pydantic's own fallback, and on a plain object what the interpreter's
  own `isinstance` gives, asked of the standard library in the same test, since CPython 3.13.18
  takes it for no answer and the others tested do not; a tool's schema that answers, one that raises
  an `Exception`, warned, and one that raises no `Exception`, leaving, at the read and at the
  rendering; one that claims to be a class; a model's field, a type's `model_fields` and a
  `__dict__` that raise `AttributeError`, the last of a pydantic model and of an author's own
  `Runnable`; the annotations of a function a fallback wraps, three that no evaluation takes and
  one naming a missing attribute among them, and on CPython 3.14 a binding; a callable neither can
  take, the built-ins a fallback takes, a callable that answers `__annotations__` itself, and a
  refused partial and `itemgetter`, whose text runs the `__repr__` of what they hold; every member a
  library reads of a callable object under a binding, a fallback and a configurable runnable, and of
  one a partial wraps under a binding, each armed alone, a `__signature__` it calls and a `__call__`
  descriptor's `__get__`;
  and an assign mapper's planted keys and container, each hook alone, with keys that hash alike, are
  one under NFC or are no `str`, and a container that is no `dict`. Its two tests of an annotation
  CPython 3.14 defers — one no evaluation takes, under a binding, and a call in one, evaluated in
  the annotation's own scope under a fallback and under a binding, one interpreter to a case
  (`tests/sample_workflows/wrapper_looks.py`) — are run on the four CPython 3.14 environments beside
  the suite, not in CI;
- `tests/extraction/test_class_hooks.py`, one interpreter to a case, since `abc` keeps each answer
  for the process: both forms of hook on an author's `Pregel` subclass that raise for a child's type
  alone, in each of the nine kinds of frame, with the control that a hook raising for every type is
  met at the dispatch (`dispatch.classify`); a hook on an author's `RunnableLambda` subclass, asked
  by the contract walk of what an `assign` or an `each` holds, and of a leaf at the root, whose
  admission asks none; one on a `Runnable` subclass, asked of a callable object a passthrough holds
  and of an object a lambda's body names; hooks that answer for a prompt's type, and for a chain's
  and an assign's, whose children are nodes all the same; and the two
  composite bases' checks, of a hook that raises and of one that answers, with those of a tool's, a
  prompt template's and a language model's base. The last two ask a hook on pydantic 2.11 alone,
  which is no part of the matrix: the module states what each line gives and was run on 2.11.0 and
  2.11.10 beside the suite, so CI holds only the later lines' half. A hook that a case shows was
  asked nothing is called by itself afterwards, and records.

Three outcomes at the newly read positions are pinned as the tree gives them, there and wherever the
digests or the resolution read, and settled by none of these tests. A value of an author's class in
a model's field or a static message's content, at five positions: an `Enum` member is written by
what its own dictionary stores, with no read recorded across `gebra.extract()` and
`graph_version()`; one that stores nothing as the marker naming its class (DEC-52); one that stores
`None` as `None`, and a `SecretStr` as the marker `secret` (open note PD-141); a value whose class
lists `bool` as the number it is, or its marker out of range (open note PD-144). A contract set by
hand around an object no serializer knows ends in pydantic's error, which asks the object for its
attributes, and one with a number for a key has that key's own `str()` in its warning (open note
PD-147); one whose value the resolution cannot take — a `join_key` or an `input` of numbers, a
`projection` that is a `dict`, a text of an author's string class with no UTF-8 form — ends in
pydantic's `ValidationError` or in `UnicodeEncodeError` (cards EX-49, EX-51), and one that holds
bytes or a `bytearray` that are no UTF-8, or a schema that holds itself or is nested 5,000 levels
deep, in `UnicodeDecodeError` or `RecursionError` (PD-149). And the check of a child against
`Pregel` is made of children a kind names too, so a hook that answers for a chain's or an assign's
own type has a frame both expanded and disclosed as one node (open note PD-129).

**What moved with it.** A bare `RunnablePassthrough`, `RunnablePick`, `RunnableGenerator`, prompt
template, output parser, language model or tool, a bare `RunnableAssign` or `RunnableEach` and a
subclass of either were refused at the root before, with nothing of theirs read but the `__class__`
(and, on pydantic 2.11, `__pydantic_decorators__`); each is now extracted, or ends in what one of
its reads raised. `test_lcel.py`'s refusal pin moved to an author's own `Runnable`, a passthrough
subclass, a `BaseGenerationOutputParser` subclass and a configurable runnable, still refused. A
chain handed over that holds an `assign` with a branch, or an `each`, re-extracts with new ids
beneath the frame's node, a format migration (DEC-40 §3.7), or ends in what a read beneath the frame
raised, where the library before it completed with the frame as one node (a subclass of either, or
an `assign` whose mapper is declined, gains only the warning); a chain that holds a compiled graph
gains only the disclosure; a `RunnableParallel` under a key no node id can spell, which ended in
`NodeIdError`, is extracted; and a source holding none of these keeps its document, or ends in what
a hook its child's type meets raised, the `lcel-composite`, `lcel-tool-bound` and drift
`lcel-fragment` bytes among those kept. `test_cross_check_on_request.py`'s bare assign now extracts
alike in both arms, and the census of sample factories says that one of its LangChain runnables, not
two, is refused at the boundary (a bare chat model is a `leaf`).

## 5. Boundary of the provenance gate (stated, not overstated — WA-06)

Since EX-31 the gate admits a graph object, at every level, by type identity — `Pregel` or
`CompiledStateGraph` itself — with its instance dictionary in the shapes INTROSPECTION-SPEC §1
rule 3's key names (DEC-44 §3.1; §4's EX-31 entry). Within an admitted level, since EX-35, it
tests the positions DEC-44 §3.2 names (§4's EX-35 entry): by identity where the ruling says so —
a node, a write entry, the tasks channel, a managed value, a reducer channel, a cache policy and
its key function, a retry policy, and on a line that has them a trace or timeout policy — and
otherwise it admits a channel, a checkpointer, a writer, a bound object, a cached `node` or a
value type as stock-substrate by the top-level package of the module its class's own namespace
names, and a write mapper by a function's own `__module__` slot (`compiled.py::_defined_by_langgraph`,
`_callable_from_substrate`). This is a deliberate, load-bearing boundary, not an oversight:
LangGraph's own write mapper for a `StateGraph`-compiled node is a **closure**
(`CompiledStateGraph.attach_node.<locals>._get_updates`) with no `sys.modules`-resolvable
identity, so a stricter identity check would decline the cross-check on *every* ordinary compiled
graph. The gate therefore trusts that module name where it tests no identity.

The consequence, stated plainly: an object that **forges** `__module__ = "langgraph…"` on an
otherwise user-authored channel, writer, saver or bound object is admitted, and its methods would
run in the drawing (measured for a bound `Runnable`'s `tools_by_name`, §4's EX-35 entry). This is
outside the never-invokes threat model rather than a hole in it. `gebra.extract()` runs in the
author's own process over the author's own workflow; it is not a sandbox, and there is no privilege
boundary an author crosses by arranging to run their own code during their own extraction (they
could call it directly). The invariant the tripwires hold is the one that matters in practice:
extraction of an **honest** workflow — including one with honestly-custom channels, checkpointers,
or mappers, which are correctly declined by provenance — runs no node, router, tool, LLM, or network
call, and no user callable the six pinned routes would reach; since EX-35 the same holds of the
positions routes 8–11 and 13–15 and a node's own members name (routes 7 and 12 since EX-31), as
far as the fixtures of §4's EX-35 entry show. Since DEC-47 (EX-41) a default
extraction of a compiled graph with a builder takes no drawing at all, so none of the drawing's
reads below runs through it; they run in a cross-check the caller asks for —
`cross_check=True`, or the CLI's `--cross-check` and the plugin's `--gebra-cross-check` (EX-43) —
and in the compiled-only path's drawing, and the reads of gebra's own (§1, §4) run either way. Since EX-34 a graph compiled with `checkpointer=True` is drawn
as any admitted graph is, so each read below reaches it where the gate admits it (§4's EX-34
entry). Beyond that,
what follows is a list of the reads measured so far, not a census — whether it is complete is not
known: the drawing also
reads the compiled object's `config` and merges its contents — since EX-31 only `config` that is
plain data, at every level the drawing would reach, and no user `Pregel` subclass is a level the
gate admits, so a subclass's own `get_graph`, `get_subgraphs` and `config` property, and the
methods of non-plain values an author passed to `with_config()`, run in no drawing the gate admits
as that level's; a subclass bound as a node's object outside that node's `subgraphs` (one compiled
with `checkpointer=False`), which on langgraph 1.2.22 the drawing read through its own attribute
access, is declined since EX-35 (route 9; §4's EX-19, EX-31 and EX-35 entries); it hashes and
compares every routing label a writer declares for it — since EX-35 only a label whose type takes
its hash and comparison from `str` itself — and on a hand-built `Pregel`, before EX-35, it ran the
truth test of a write entry's value and of `skip_none`, the value's hash, a `str`-subclass
channel's comparison and hash, an invoked or registered `Send`'s payload hash, and the rendering
of a LangGraph object that is no write entry, positions the gate now tests; and from langgraph
1.2.19 it reads `tools_by_name` from each node's bound object, which on 1.2.22 runs a property's
body and iterates the mapping it returns — since EX-35 LangGraph's own property, or an author's
on a bound object whose class names a `langgraph` module (§4's EX-28 entry measures these reads;
a label that is not a string, and a writer or write entry whose class LangGraph did not define,
are declined since that card). Any change to what the gate *verifies* is an
extraction-semantics change for its own card and review, never a quiet edit here.
