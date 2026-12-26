# Extractor-conformance goldens — WA-05 lifecycle surface

These files are the committed reference half of the **extractor-conformance suite**
(IR-SPEC §1.2/§1.3 layer 2; SOW §2 criterion 3). Each workflow in
`tests/sample_workflows/conformance.py::CASES` pairs with:

- `<name>.canonical.json` — the exact canonical serialization (IR-SPEC §6: RFC 8785 JCS
  pipeline) of the extracted core IR, byte for byte, no trailing newline;
- `<name>.digest` — the rendered `graph_version` (`"sha256:" + 64 lowercase hex`), one line.

`tests/extraction/test_conformance.py` re-extracts every workflow and requires the
canonical bytes **byte-identical** and the digest **string-equal**. A single differing byte
is non-conformance (IR-SPEC §1.2) — the suite also proves that operationally, by checking
that every single-byte substitution of a golden breaks the comparison.

## Lifecycle (WA-05 — binding)

A golden here changes **only** in a commit carrying its justification. WA-05 (master plan
§5) names exactly two:

1. a green-path matrix extension citing the drift-suite run, or
2. a ratified IR change with the `ir_version` bump and its decision record (DEC-NN —
   DEC-28's `dynamic` kind is this shape).

One further category is **proposed by EX-14 and pends owner sanction** (flagged for the
human reviewer on the EX-14 card, not asserted as WA-05's own content): a ratified
extraction-semantics DEC that moves extracted bytes while `ir_version` stays put — the
DEC-21 shape (INTROSPECTION-SPEC §7.4 (e)); a golden diff citing such a DEC should be
treated as justified once the owner ratifies the category.

Regenerate with `python tools/conformance_goldens.py --write` (it re-extracts twice and
refuses to write an unstable serialization, and refuses to take a substrate-gated golden
away from its exact pin) and commit the diff together with the justification. An
unjustified golden diff is drift by definition and blocks; since GOV-08 the `golden-guard` CI
job enforces it, failing a commit that changes a golden here without a well-formed
`Golden-Justification:` trailer.

**Provenance of the current set** — taken 2026-08-10 under EX-14 (initial creation, not a
change), at the locked development substrate: langgraph 1.2.10, langchain-core 1.5.2,
langgraph-checkpoint 4.1.1, pydantic 2.13.4 (`lcel-tool-bound`, which a langchain-core lock
bump retakes, is held at the gate below). Routing goldens are deliberately post-EX-03
(PD-044's consequence note: routing shapes golden only after the `send`/`dynamic`
classification landed) and the tool-bound golden is post-EX-16 (its admission moved the
node set for tool-bound workflows by design). `builder-enum-labels` was added on 2026-11-11
under EX-27 — a new case, not a change: DEC-38 admits a plain `Enum` routing label whose
stored value is exactly a `str`, `ir_version` stays `1.0`, and every golden above kept its
bytes. It was taken at langgraph 1.2.10, langchain-core 1.5.3, pydantic 2.13.4, and its
commit carries the WA-05 trailer `Golden-Justification: DEC-38 ir_version=1.0 …`.
`lcel-tool-bound` was retaken on 2026-11-14 under GOV-16, when cell 3's ceiling extension moved
the locked development line to langgraph 1.2.22, langchain-core 1.8.0 on Python 3.11 and later
(the lock resolves 1.7.7 below 3.11) and pydantic 2.14.3; its commit carries
`Golden-Justification: drift-run=43651528532 …`, and every other golden here kept its bytes.
`builder-subgraph` and `builder-subgraph-nested` were added on 2026-12-11 under EX-21 — two
new cases, not a change: DEC-39 carries a directly mounted compiled graph as its node's
`subgraph`, the first `ir_version` 1.2 documents extraction writes, and every golden above kept
its bytes. They were taken at langgraph 1.2.22, langchain-core 1.8.0, pydantic 2.14.3, and
their commit carries the WA-05 trailer `Golden-Justification: DEC-39 ir_version=1.2 …`.
`builder-managed-value`, `builder-barrier`, `builder-codomain` and `builder-keyless` were added
on 2026-12-15 under EX-23 — four new cases, not a change: DEC-40 carries a managed value, a
`waiting_edges` barrier and a router's distinct `Literal` codomain in the core IR from
`ir_version` 1.2, one golden per slot, and the keyless graph brings DEC-43 §3.3's MUST (an empty
Σ is no `state` member) under the extractor-conformance check at the top level, a 1.0 document
every release writes; every golden above kept its bytes. They were taken at langgraph 1.2.22,
langchain-core 1.8.0, pydantic 2.14.3, and their commit carries the WA-05 trailer
`Golden-Justification: DEC-40 ir_version=1.2 …`.
`builder-subgraph-declared` was added on 2026-12-16 under EX-24 — a new case, not a change: the
two declared 1.2 slots, `projection` (DEC-39) and `join_key` (DEC-40), now have their
declaration surfaces, and this golden declares both on `builder-subgraph`'s workflow — the
carrier `book`'s `projection`, and `join_key` on `plan` and on the child node `book/search`;
every golden above kept its bytes. It was taken at langgraph 1.2.22, langchain-core 1.8.0,
pydantic 2.14.3, and its commit carries the WA-05 trailer
`Golden-Justification: DEC-40 ir_version=1.2 …`, whose text names DEC-39's `projection` beside
DEC-40's `join_key`.
`lcel-assign`, `lcel-each` and `lcel-leaf` were added on 2026-12-26 under EX-25 — three new
cases, not a change: DEC-40 §3.5 admits the §5.2 tokens `assign`, `each` and `leaf` from
`ir_version` 1.2, one golden per token, each model-free so that its bytes hold on every cell; every
golden above kept its bytes (`lcel-composite`, whose passthrough children are named by their frame,
among them). They were taken at langgraph 1.2.22, langchain-core 1.8.0, pydantic 2.14.3, and their
commit carries the WA-05 trailer `Golden-Justification: DEC-40 ir_version=1.2 …`.

## Composition — what each golden pins

| golden | family | surface pinned |
|---|---|---|
| `builder-linear` | builder | minimal graph: normal edges, scalar `entry`/`finish`, PD-021 optional-input Σ |
| `builder-surface` | builder | conditional edge (`condition` + `path_map`), `retry_policy`, all three §6.3 Σ value forms (bare string / reducer object / optional flag), `%2F` node-id escaping, list `entry`/`finish` |
| `builder-send` | builder | `send` edges, one per declared target of a `-> list[Send]`-hinted router (§6) |
| `builder-dynamic` | builder | the `kind: dynamic` edge — an `ir_version` "1.1" document (DEC-28) |
| `builder-enum-labels` | builder | a `path_map` keyed by plain `Enum` members whose stored values are exactly `str`, spelled as those values (INTROSPECTION-SPEC §6, DEC-38) — the same bytes as the graph keyed by the string-mixin twin or by plain strings |
| `builder-subgraph` | builder | one subgraph level — an `ir_version` "1.2" document (DEC-39): the child's full-path ids (one `%2F`-escaped), wiring and own Σ; its `runtime` (a gate, `checkpointer.present` false, its builder's `recursion_limit`); a code-declared `compensation.hook` under the carrier; the carrier's edges as they are without it |
| `builder-subgraph-nested` | builder | two subgraph levels: a grandchild's router to its own `END`, an `All` gate expanded over its own nodes, a saver of its own; the level between them with no `runtime` member (DEC-48 §3.5) |
| `builder-subgraph-declared` | builder | the two declared 1.2 slots on `builder-subgraph`'s level (DEC-39 §3.5, DEC-40 §3.2): the carrier's `projection`, declared by `gebra.contract(projection=…)` called on the mounted compiled graph (ANNOTATION-API-SPEC §6); `join_key` as a scalar on `plan`, from its decorator, and as a sorted list on the child node `book/search`, from a sidecar entry keyed by its full path |
| `builder-managed-value` | builder | the managed marker — an `ir_version` "1.2" document (DEC-40 §3.4): the prebuilt agent's `remaining_steps: NotRequired[RemainingSteps]` as the Σ entry `{type: int, managed: true}` (no `optional`, no `reducer`), declared read by a node |
| `builder-barrier` | builder | `nodes[].barriers` — an `ir_version` "1.2" document (DEC-40 §3.3): an all-of group of two members on its target beside the target's two ordinary in-edges, and a one-member `add_edge` list that adds no group |
| `builder-codomain` | builder | a `conditional` edge's `codomain` — an `ir_version` "1.2" document (DEC-40 §3.1): a `Literal` hint of three labels beside a two-label `path_map`, sorted as an identifier set, never merged into the `path_map` |
| `builder-keyless` | builder | an empty Σ written as no `state` member, never `state: {}` (DEC-43 §3.3) — an `ir_version` "1.0" document |
| `compiled-runtime` | compiled | §3.7 `runtime`: `interrupts.before`/`after` + `checkpointer.present` |
| `lcel-composite` | lcel | six §5.2 synthetic kinds (`seq`, `map`, `lambda`+dep, `branch`, `retry`, `bind`) and a `prompt_digest` carrier |
| `lcel-tool-bound` | lcel | the EX-16 admission: `prompt \| model.bind(tools=…)` with the model's `config_digest` carrying the tool overlay — **substrate-gated**, see below |
| `lcel-assign` | lcel | the `assign` token — an `ir_version` "1.2" document (DEC-40 §3.5): `RunnablePassthrough.assign(answer=prompt \| parser, context=…) \| parser`, the frame's child `%seq[0]` with its two branches by source key and the `prompt_digest` on `%seq[0]/%assign[answer]/%seq[0]` |
| `lcel-each` | lcel | the `each` token — an `ir_version` "1.2" document (DEC-40 §3.5): `prompt \| parser.bind(…).map()`, the binding `%seq[1]/%each[0]` and the parser beneath it |
| `lcel-leaf` | lcel | the `leaf` token — an `ir_version` "1.2" document (DEC-40 §3.5): a bare prompt template as the one node `%leaf[0]`, carrying its `prompt_digest` |
| `annotations-resolved` | builder | the ANNOTATION-API-SPEC §3 resolution tiers: decorator (incl. `deterministic`), sidecar (`idempotent.key`, `compensation.hook`), tool-carried `args_schema`, shallow inference, the opaque floor, the undeclared default |

Version portability: EX-17 bisected the surfaces that move across the frozen VERSION-COMPAT
§3 matrix. Every golden above except `lcel-tool-bound` must hold byte-identically on every
matrix cell and Python (verified against all three cells' substrate pins at the EX-14
acceptance run; the executions are recorded in that card's `artifacts` on the extractor
board). `builder-enum-labels` postdates that run: it was taken on the development
substrate, and the CI matrix run on the commit that adds it is its first observation on
the other cells and Pythons. EX-23's four were taken on the development substrate too; the
conformance suite was run on them on each of the fifteen matrix cells before their commit (the
run is recorded on that card's `artifacts`). `builder-subgraph-declared` was taken on the
development substrate too; the conformance suite was run on it on each of the fifteen matrix cells
before its commit (the run is recorded on EX-24's `artifacts`). So were EX-25's three,
`lcel-assign`, `lcel-each` and `lcel-leaf`: taken on the development substrate, and run on each of
the fifteen matrix cells before their commit (recorded on EX-25's `artifacts`).
`lcel-tool-bound` embeds a `BaseChatModel` `config_digest`, which projects the installed
core's `model_fields` (INTROSPECTION-SPEC §7.4 (c)) — and from core 1.4.7 that projection
contains `metadata.lc_versions`, **the installed core's own version string**, merged in at
construction even over an explicitly passed `metadata`. Every core release therefore moves
this digest (§7.4 (e)'s ruled movement at its sharpest), so the committed bytes can hold
only at the **exact** release they were taken at: the comparison is gated on
`langchain-core == 1.8.0` — since GOV-16's lock refresh the locked development pin on Python
3.11 and later, which is where the locked-env CI jobs run, and cell 3's core there
(`TOOL_BOUND_CORE_PIN` in the conformance module) — and skips with that stated reason anywhere
else: cells 1 and 2, and cell 3 on Python 3.10 and a 3.10 checkout of the lock, whose core is
1.7.7 (PD-078); cell 3's core pin moves with each
ceiling extension ("1.2.latest + latest core in band", re-resolved per PD-030 Q2). The
extraction *capability* for tool-bound chains stays tested on every cell by
`tests/extraction/test_digests.py`/`test_stock.py`, which compute expectations from the
installed substrate. **A lock bump that moves langchain-core retakes this golden in the
same commit** — the bump is the WA-05 justification, and `tools/conformance_goldens.py
--check` makes the stale-skip visible if that is missed.

DEC-03 boundary: these are **live** fixtures — source programs extracted against the pinned
substrate — and live in the package repo. The vendored hermetic corpus at
`tests/fixtures/properties/` is the *document*-conformance surface and never contains live
fixtures; nothing here touches it.
