# DIAGRAM-STYLE-GUIDE — Mermaid rendering of the Gebra IR

> **What this document is.** A repo-authored **contract specification**, produced by card
> CLI-06 — the artifact brief D-12's table names for OQ-12-02 ("Mermaid rendering of the IR;
> overlay design"). It fixes how `gebra display` draws a workflow definition as Mermaid text
> and how a run report's findings are painted onto that drawing, so that the emitter, its
> tests (CLI-07), and any later lens over the same diagram (the P2 VS Code extension,
> CLI-08's EXTENSION-SPEC outline) draw one picture instead of several.
>
> **Authority.** The emit-vs-overlay question is settled by PD-034 (CLI-D2, ratified
> 2026-08-04): the diagram is emitted **directly from the `WorkflowIR`** by a gebra-owned
> emitter — no dependency on LangGraph's `get_graph()` or `draw_mermaid()` anywhere in the
> `display` path — and PlantUML is demoted out of Phase-0 (§8). This guide resolves the
> latitude PD-034 reserves to CLI-06 (id mapping, style choices, overlay encoding,
> large-graph handling) and changes nothing PD-034 fixed. The verb's flags, modes and exit
> codes are CLI-SPEC §4.4's; the envelope shapes painted here are PROPERTY-CATALOG-SPEC
> §0.3's (frozen); the report wrapper is REPORT-FORMAT-SPEC's.
>
> **The presentation-only boundary binds the diagram** (CLI-SPEC §0.1). A diagram states
> what the IR declares and what a run report recorded — it reaches no verdict, computes no
> structural fact of its own beyond the spec-fixed §2.4 label expansion it shares with every
> graph-algorithm consumer, and never labels a workflow safe, correct, or verified. Every
> painted finding carries its claim class (WA-06; PD-034).
>
> **Status: FINAL.** Ratified as CLI-06's artifact, and **stamped final at the D-12 promotion
> on 2026-08-31** (card CLI-08; the record is
> [docs/governance/D-12-PROMOTION.md](../governance/D-12-PROMOTION.md)). Final means no
> Phase-0 card amends this contract further; a later change needs its own card and a landing
> note in §9. The guide's two deferrals move with it and are not reopened by the promotion:
> PlantUML stays out of Phase-0 (§8) and large-graph folding stays a Phase-1 possibility (§6).

---

## Table of contents

- [1. The artifact](#1-the-artifact)
- [2. Identity: Mermaid ids and labels](#2-identity-mermaid-ids-and-labels)
- [3. Topology](#3-topology)
- [4. The verification overlay](#4-the-verification-overlay)
- [5. Palette](#5-palette)
- [6. Large graphs](#6-large-graphs)
- [7. Copy rules](#7-copy-rules)
- [8. PlantUML](#8-plantuml)
- [9. Conformance](#9-conformance)

---

## 1. The artifact

1. **One Mermaid flowchart per invocation**, UTF-8 text, beginning (after the `%%` header
   comments of rule 5) with exactly `flowchart TD`. Top-down is the reading direction of
   the reports rendered beside it (START first, END last); no other direction is emitted in
   Phase-0.
2. **The diagram is the stdout artifact and nothing else rides it** (CLI-SPEC §5.2):
   `gebra display --ir workflow.ir.yaml | mmdc -i -` is a valid pipeline. Diagnostics go to
   stderr. `--color`/`--no-color` govern the stderr diagnostics only — the diagram itself
   is plain Mermaid text on every setting (CLI-SPEC §4.4); its colors are Mermaid
   directives (§5), not terminal escapes. Under `gebra display --format html` (CLI-SPEC
   §4.4; REL-05, §9) the stdout artifact is instead one HTML page that carries this text
   unchanged, byte for byte — a wrapper around the artifact, never a second drawing.
3. **Byte-reproducible.** Equal inputs (IR, and report when one is given) produce identical
   bytes across runs, processes and platforms. The diagram embeds **no tool version** and no
   timestamp; provenance is the subject line in the header and, on the overlay path, the
   report's own recorded identity (§4.1). This is what makes the CLI-07 goldens
   byte-comparable with nothing normalized.
4. **Line discipline.** Every line, including the last, ends with `\n`; the same bytes are
   written to a stream and to `--output`. Indentation inside the flowchart body is two
   spaces, and two more for each enclosing subgraph block (§3.5's level clusters nest); blank
   lines separate the header, the node definitions (§3.5's level clusters among them), the
   edges, the dispatch notes (§3.3, when present), the barrier notes (§3.6, when present), the
   findings legend (§4.3, when present), and the style directives, in that order — the chrome
   blocks in that order, so a reader meets what the definition declares (§3) before what a
   run recorded (§4).
5. **Header comments.** The artifact opens with `%%` comment lines (invisible in a rendered
   diagram; part of the text artifact) stating, in order:
   - `%% gebra display: workflow definition as Mermaid (DIAGRAM-STYLE-GUIDE)`
   - `%% subject: <source> (<input_mode>)` — the CLI-SPEC §2.1 subject label, when the
     caller supplied one (the verb always does; the library function admits `None`);
   - `%% ir_version: <ir.ir_version>`;
   - on the overlay path, the `%% overlay:` lines of §4.1.

## 2. Identity: Mermaid ids and labels

The IR node-id grammar (IR-SPEC §5) and Mermaid's identifier rules are different languages,
so the emitter assigns every drawn element a Mermaid-legal id **deterministically derived
from the model vertex it draws** (PD-034's required property). The mapping deliberately does
not borrow LangGraph's `:`-nesting convention (PD-034 finding 6).

1. **Vertex ids.** The sentinel vertices `__start__`/`__end__` map to the fixed ids
   `START` and `END`. Every other vertex (a declared node id, or a carried unresolved
   reference, §3.2) maps to `n_` + the escape of the vertex string: each character in
   `[A-Za-z0-9]` is kept; every other character is replaced by `_` + two lowercase hex
   digits per UTF-8 byte (`_` itself becomes `_5f`). The escape is injective, so two
   distinct vertices can never collide on a Mermaid id. This is the mapping of a document's
   top level and of every declared node at any level; a child level's own START and END and,
   in a document of more than one level, every carried reference take rule 5's
   level-qualified ids.
2. **Chrome ids.** Findings-legend nodes are `f_1`, `f_2`, … in finding order, and `f_0` for
   the §4.3 statement entry when there is no finding to number; that subgraph's id is
   `gebra_findings`. Dispatch-note nodes (§3.3) are `d_1`, `d_2`, … in note order, in the
   subgraph `gebra_dynamic`; barrier-note nodes (§3.6) are `b_1`, `b_2`, … in note order, in
   the subgraph `gebra_barriers`. The id families (`START`/`END`, `n_…`, rule 5's `s_…`,
   `e_…`, `r_…` and `c_…`, `d_…` + `gebra_dynamic`, `b_…` + `gebra_barriers`, `f_…` +
   `gebra_findings`) are prefix-disjoint by construction.
3. **No emitted id is a Mermaid keyword.** The reserved words (`end`, `subgraph`,
   `flowchart`, `graph`, `classDef`, `class`, `linkStyle`, `style`, `click`, `direction`,
   `default`) cannot arise from the mapping above (`END` is upper-case; every other id
   carries its prefix); the conformance checker refuses them anyway (§9).
4. **Labels.** Every node and edge label is a double-quoted Mermaid string of the display
   text with exactly five escape rules, each to a Mermaid decimal entity: `#` → `#35;`,
   `"` → `#34;`, `<` → `#60;`, `>` → `#62;`, and every control character (below U+0020,
   and U+007F) → `#<decimal>;`. The angle brackets are escaped because Mermaid's default
   label mode reads HTML-shaped text as markup, and a node id such as an LCEL
   `%map[<lambda>]` segment must render as its own characters, not vanish into a tag. All
   other characters, including non-ASCII, are kept verbatim. Display text for a vertex is its report-side spelling:
   `__start__`/`__end__` render as `START`/`END` (PROPERTY-CATALOG-SPEC §0.3's display
   sentinels — the same spelling a report shown beside the diagram uses); every other
   vertex renders its id byte-for-byte, never unescaped and never re-derived.
5. **Level-qualified ids (ir 1.2 — §3.5).** A document's levels share one Mermaid id space,
   and only a declared node's id is unique across them (IR-SPEC §2.1, DEC-39 §3.2): every
   level has its own START and END, and two levels may each carry a reference of one
   spelling — or one level a reference spelling another level's node. Writing `esc(x)` for
   rule 1's escape, a child level whose carrier is `c` draws its START as `s_` + `esc(c)`
   and its END as `e_` + `esc(c)`, both labeled with the display sentinels, and is drawn in
   the cluster `c_` + `esc(c)`; in a document of more than one level, a carried reference `x`
   of the level whose carrier is `c` is `r_` + `esc(c)` + `__` + `esc(x)`, with `esc(c)`
   empty at the top level (`r___` + `esc(x)`). Declared nodes keep rule 1's `n_` + `esc(id)`
   at every level, and a document of one level — every 1.0 and 1.1 document — takes rule 1
   alone, so its ids do not move. The qualified forms are injective: every `_` the escape
   writes is followed by two hex digits, so an escape never contains `__`, and `__` splits
   the carrier's escape from the reference's.

## 3. Topology

### 3.1 The drawn graph

The drawing is the **sentinel-augmented, label-expanded multigraph** of IR-SPEC §4.2
(m1)–(m5) — in code, `gebra.verify.graph.build_graph_model(ir,
carry_unresolved_references=True)`. This is the one shared implementation of the §2.4
label-expansion rule "every graph-algorithm consumer already applies" (PD-034), so the
topology the diagram draws is expressed in exactly the vocabulary the validators anchor
findings to; the emitter runs **none** of the analyses that model offers (no reachability,
no components) — verification content enters only through a run report (§4). Over a 1.2
document with subgraph levels the model is read **per level** (§3.5): each level's own,
built from that level's members alone, with its own START and END.

Concretely:

- **(m1)/(m2)** each `entry` member draws as an edge `START → e`, each `finish` member as
  `f → END`, both in the normal-edge style — the sentinel wiring the IR declares;
- **(m3)** each `path_map` label draws as one labeled arrow `from → path_map[label]`, the
  label being the map key; a label valued `"END"` targets the END vertex;
- **(m4)** `to: "END"` on a `normal`/`send` edge is **not** a sentinel reference (the
  literal is blessed for `path_map` values only — IR-SPEC §4.2 (m4) as corrected at
  DEC-27): it resolves like any other target, to a declared node of that id if one exists,
  else as an unresolved reference (§3.2);
- **(m5)** START has no incoming and END no outgoing edge; a declared reference spelling a
  reserved segment (`__start__`/`__end__`) is never materialized, so an edge wired to one
  is not drawn (its finding, if a report carries one, is legend-only — §4.5).

### 3.2 Vertices

| Vertex | Shape | Class (§5) | Label |
|---|---|---|---|
| START / END | stadium — `START(["START"])` | `gebra_sentinel` | the display sentinel |
| declared node (`ir.nodes[]`) | rectangle — `n_x["…"]` | none (renderer default) | the node id, byte-for-byte |
| carried unresolved reference | rectangle | `gebra_unresolved` (dashed) | the reference string, byte-for-byte |

A **carried unresolved reference** is a declared reference (an `entry`/`finish` member, an
edge endpoint, a `path_map` value) naming no node in the document. It is drawn — dashed,
in the muted §5 style — because the declaration is IR content and a diagram that silently
dropped it would hide exactly the defect P-01 reports there; the dashed style states "the
definition names this; no node of this id exists", nothing more. Node **annotations**
(contracts, effects, digests) and the state schema Σ are not drawn in Phase-0: a run
report's findings carry the annotation facts that matter onto the diagram (§4), and a
per-node contract dump is a Phase-1+ possibility, not a present capability.

**Definition order** is fixed: START; the declared nodes in `ir.nodes[]` order; the carried
references in first-recorded model order; END.

### 3.3 Edges

| Edge | Arrow | Label |
|---|---|---|
| `normal` (including m1/m2 sentinel wirings) | solid `-->` | none |
| `conditional`, per expanded label | solid `-->\|"label"\|` | the `path_map` key |
| `send` | dashed `-.->` | none |
| `dynamic` | **none** — carried on the source, below | none |

The dashed `send` arrow denotes the **dynamic fan-out template**: the IR is deliberately
silent on the runtime fan-out count, and the diagram draws one arrow — never N — so it
cannot imply one (PD-034). A `conditional` edge's `condition` string (the declared router
expression) is **not** drawn: the per-label arrows carry the router's structure, and the
expression is declared IR content a reader finds in the document itself — elided here as a
legibility choice, stated so it is not read as absence. Edges are emitted in the model's
emission order (entry wirings, finish wirings, then `ir.edges` in authored order with each
router's labels in authored order) — the order that makes Mermaid's link indices, and with
them §4.4's `linkStyle` paints, deterministic. A `dynamic` edge takes no place in that order,
so the indices a report's paints name are the indices the static edges already had.

#### The `dynamic` edge: carried on its source, never drawn as an arrow

A `dynamic` edge (`ir_version` 1.1 — DEC-28) declares that its source's target set is not
statically known — a router's, or, since DEC-45, a node's whose routing declaration
extraction does not read: it carries neither `to` nor `path_map`, and contributes **no member** to
$G$, its targets being Runtime-only (PROPERTY-CATALOG-SPEC §0.3) — and so none to the drawn
multigraph, which is that model plus §3.1's carried references. So there is no arrow to draw
and no head to invent — a head would name a vertex the document declares **nowhere, not even as
a reference** (§3.2 draws declared references and nothing else; DEC-26 §3 closed the same class
one surface over, ruling that no §0.3 location field may name such a vertex) and would state a
target set the definition deliberately does not, which is the whole reason the kind exists.
Ruled at **CLI-11 (PD-060)**: the edge is **carried on its source**, the representation PD-059
D1 fixed for the topology diff, in this artifact's own vocabulary.

1. **A marker on the source vertex.** Its label takes a `[Dn]` marker, in the same bracket
   block the §4.4 finding markers ride and ahead of them — `plan [D1 F2]` — so a reader meets
   the definition's own fact before the overlay's.
2. **A rendered dispatch note**, which is what `Dn` resolves to: a
   `subgraph gebra_dynamic["gebra dynamic dispatch"]` block of one node per source, labeled on
   one line:

   ```
   D<i> dynamic dispatch - <from>: <routers>, targets not statically known, so no arrow is drawn
   ```

   where `<routers>` reads `1 dynamic edge` or `N dynamic edges` — the kind is named on the
   count because a source can declare `conditional` edges too (the table above), and the note
   counts only these. The block renders whenever the document declares such an edge,
   overlay or not; like the §4.3 legend it is chrome — wired to nothing, in the neutral §5
   `gebra_info` style — and it precedes that legend (§1.4).
3. **One note per source, not one per edge.** Notes are numbered `D1, D2, …` in the order
   their sources first appear in `ir.edges`; a source declaring two `dynamic` edges is marked once
   and its note states the count. The multiplicity PD-059 D1 keeps in the diff's descriptor
   multiset is therefore *stated*, not drawn twice on one vertex.
4. **The source is named by the `from` string the document declares**, byte-for-byte — the
   same text its own label carries when it is drawn (§3.2), and no display projection.
5. **Nothing is dropped.** A source the drawing never materializes — a reference spelling a
   reserved segment, which (m5) keeps out of the picture (§3.1) — has no vertex to mark, so its
   note carries the suffix ` - no vertex carries this marker`. The note block is the complete
   list of `dynamic` sources; the picture is the subset with markable sources, exactly as §4.5
   splits the legend from the picture for findings. The suffix says *this marker is on no vertex*,
   not "the source is not drawn": a `from` spelling `__start__` sits beside a drawn START stadium,
   and that stadium is the sentinel, never the reference.
6. **The source takes no style of its own.** Node fill is §4.4's severity channel, and a
   second meaning on it would collide precisely where a dispatching node also carries a
   finding. The dispatch fact rides the label marker and the note instead — the channel §5's
   degradation rule prefers, since a monochrome rendering then loses styling, not facts.
7. **The `condition` string is elided**, as a `conditional` edge's is and for the same reason:
   declared IR content a reader finds in the document. Stated so the absence is not read as a
   router with no declared guard.

An `ir_version` 1.1 document that carries no `dynamic` edge draws exactly the 1.0 picture: the
stamp is a header fact (§1.5), not a drawing one.

### 3.4 Documents this guide declines

**None.** Every document the IR loaders accept has a drawing here, and no `dynamic` edge is
dropped from it: the §3.3 note block is the complete list of `dynamic` sources, with the picture
carrying the markable subset. (What the drawing does *not* carry is stated where each rule states it
and is not a decline: annotations and Σ are not drawn in Phase-0 (§3.2), a `condition` string is
elided (§3.3), and a reference spelling a reserved segment is never materialized (§3.1 (m5)).)

There was one class, and this section recorded it: the `dynamic`-bearing ir 1.1 document
(DEC-28), declined by CLI-06 because a drawn arrow needs a head and the headless `dynamic` edge's
form on the page was unruled — PD-059 D8 held that question apart from the topology diff's
deliberately, since the two share a fact and not an audience (a diff descriptor can say "no
target" in so many words; a Mermaid arrow cannot), and filed it as the CLI-track card CLI-11.
**CLI-11 ruled it (PD-060, 2026-09-14)** and §3.3 carries the ruling, so the decline is lifted:
`gebra display` emits a diagram for such a document, plain and overlaid, at exit `0`. It was
the last of the five — the validators left this posture at VAL-14 (2026-09-04) under
PROPERTY-CATALOG-SPEC §0.3's convention, and the structural diff, the snapshot recorder and the
freshness check at SD-13 (PD-059, 2026-09-07).

The §4.1 pairing refusals are not declines of a *document*: they refuse an overlay report that
does not name this drawing's graph, and the drawing itself is emitted for the same document
without `--report`.

### 3.5 Subgraph levels (ir 1.2 — DEC-39)

A node's `subgraph` member (IR-SPEC §3.8; ratified — DEC-39) carries a mounted child as a
document of its own **level** — its own `entry`/`finish`, nodes and edges — and **no edge joins
two levels**: the carrier is one vertex of its own level, and its children are members of the
subdocument's `nodes[]` and of no other level's (DEC-39 §3.1; PROPERTY-CATALOG-SPEC §0.3's
subgraph-levels convention). Ruled at **CLI-13 ([PD-126])**:

1. **Every level is drawn**, in the order `gebra.verify.graph.document_levels` returns — the
   evaluation order every validator reads: the top level first, then each carrier's level
   depth-first, siblings in ledger order — each as §3.1's model of that level alone, with its
   own START and END stadiums (§2.5's ids, the display sentinel labels, `gebra_sentinel`), its
   declared nodes, its carried references and its edges in §3.3's vocabulary. A child's own
   `entry`/`finish` members are drawn as that level's (m1)/(m2) wirings, from its own START and
   to its own END.
2. **A carrier stays one vertex of its own level** — the rectangle it was, with its own
   incidences — and **owns a cluster**: `subgraph c_<esc>["<carrier> subgraph"]`, holding its
   level's vertex definitions in §3.2's order and then the clusters of that level's own
   carriers, nested to any depth, so a cluster sits inside the cluster of the level whose node
   carries it. The title names the carrier by its id, byte-for-byte. **No connector** joins
   the carrier to its cluster, and no edge joins two levels: the document states none, and the
   drawing states nothing the document does not (DEC-39 §3.11).
3. **A reference names a vertex of its own level only.** A child's edge naming a node of
   another level — the carrier's level included — is that child level's unresolved reference,
   drawn as that level's dashed carried reference (§3.2) inside its cluster, as P-01 reports it
   at that level; a top-level edge naming a child's id is likewise the top level's carried
   reference. §2.5's qualified ids keep each apart from the declared node of the same spelling.
4. **Edges are emitted level by level** in the same order, each level's in §3.3's model order,
   so the top level's link indices are the ones it would have alone and §4.4's paints index one
   sequence across the levels.
5. **Dispatch notes are per level** (§3.3): a `from` string is a reference of its own level,
   so one spelling at two levels is two sources; notes are numbered in level order, and each
   marker rides its own level's vertex.
6. **A cluster takes no style**: the renderer's default subgraph frame, as a declared node
   takes the default rectangle (§3.2); node fill stays §4.4's severity channel.

Every vertex drawn is a level's declared node, a reference a level's own edges, `entry`,
`finish` or `path_map` name (§3.2's carried references, drawn at the top level since CLI-06),
or a level's own sentinel; no vertex is invented. The guide reads DEC-39 §3.11's "no vertex
absent from `nodes[]`", at every level as at the top, as excluding invented vertices
([PD-126]) — DEC-26's phantom rule being the closest ratified analogy and not a rule over
drawings. A document carrying no `subgraph` member has one level and draws exactly the
picture it drew before.

### 3.6 Barrier targets (ir 1.2 — DEC-40)

A node's `barriers` member (IR-SPEC §3.11; ratified — DEC-40 §3.3) records the `waiting_edges`
all-of groups whose target is that node. It contributes **no member to $G$**
(PROPERTY-CATALOG-SPEC §0.3): the edges into the target are the ordinary `normal` edges the
document already carries, one per member, and the group is node metadata, not an edge. So the
drawing adds no arrow, no hyperedge and no junction vertex for it — the in-edges stay the
arrows §3.3 draws — and carries the groups **on the target** instead, in the form §3.3 gives a
`dynamic` edge. Ruled at **CLI-13 ([PD-126])**:

1. **A marker on the target vertex**: `[Bn]`, in the shared bracket block after any `Dn` and
   before the §4.4 finding markers — `join [D1 B1 F2]`.
2. **A rendered barrier note**, which `Bn` resolves to: a
   `subgraph gebra_barriers["gebra barrier groups"]` block of one node per target, after the
   dispatch notes and before the findings legend, labeled on one line:

   ```
   B<i> all-of barrier - <target>: <count> <groups> - each member's normal edge into the node is drawn as its own arrow, and the document does not state whether the node waits on a group alone
   ```

   where `<count>` reads `1 group` or `N groups` and `<groups>` writes each group as its
   members in document order, comma-separated inside parentheses, the groups in document order
   separated by spaces — `2 groups (cars, hotels) (flights, hotels)`. The last clause is
   DEC-40 §3.3's own limit: the document records the group and nothing about the target's
   other triggers.
3. **One note per target**, numbered `B1, B2, …` in `nodes[]` order, levels in §3.5's order.
   The target is named by its id, byte-for-byte; a target is always a declared node of its
   level, so every marker has a vertex.
4. **The target takes no style of its own**, for §3.3 rule 6's reason; the notes take
   `gebra_info`, like the dispatch notes.

A 1.2 document that carries neither `subgraph` nor `barriers` draws the 1.1 picture: the
stamp is a header fact (§1.5), not a drawing one.

## 4. The verification overlay

### 4.1 Pairing: overlays name their own graph

The overlay input is a native-JSON run report (`gebra verify --format json` output). Before
anything is painted (CLI-SPEC §4.4; REPORT-FORMAT-SPEC §1.6):

1. `report_format` is read first, off the parsed JSON; a MAJOR this build does not know is
   refused, and so is a MINOR this build does not read (§1.6 grants a strict consumer that
   refusal; the diagnostic names the format this build reads).
2. The document must validate as a `RunReport`.
3. The report must **name its own graph**: a report with no `subject` (a tool error that
   preceded IR identity) is refused — it carries no `graph_version` for the provenance
   check, and no findings to paint.
4. `subject.graph_version` must equal the displayed IR's own IR-SPEC §6 digest, computed by
   the same `gebra.ir.graph_version` pipeline everything else uses. A mismatch is refused:
   painting one workflow's findings onto another's topology would be a false statement
   about both. The comparison is a string-compare of two digests — a provenance check,
   never a verdict.

An accepted overlay adds `%% overlay:` header lines stating the report's own facts,
verbatim from the report: the (elided) `graph_version`, `gate.outcome` with
`gate.exit_code`, the `gate.counts` triple, `gate.strict` when its mode is not `off`, the
`gate.promotions` count when it is non-empty (with §0.2's own sentence — promotion moves
the gate, never the record), and — when `best_effort` is non-empty — the §1.3 statement
that those properties' outcomes are best-effort diagnostics, not contract-bearing
verdicts.

### 4.2 What is painted

The overlay paints **findings** — REPORT-FORMAT-SPEC §2.1's definition: a failing report's
primary `Failure`, every `CoFailure`, every `Advisory`, each with its own severity, claim
class, condition ID and location. In code the walk is
`gebra.report.findings.findings_of`, the same §2.1 traversal the terminal renderer uses.
Nothing else is painted: pass witnesses, witness notes and not-implemented markers are
report content, not diagram paint (the run report beside the diagram carries them), and a
strict-mode promotion moves the gate, never the record — a promoted finding is painted at
its own recorded severity like any other (§0.2).

### 4.3 Finding indices and the legend

Findings are numbered `F1, F2, …` in report order (properties in catalog order, records in
their §1.4 rule-3 order). **Every finding appears exactly once in the legend**, whatever
its anchor: the legend is a `subgraph gebra_findings["gebra findings overlay"]` block of
one node per finding, styled by the finding's severity class, labeled on one line:

```
F<i> <severity> [<claim-class>] <condition-id> - <location phrase>
```

- the severity word and claim class are the record's own, in their serialized spellings —
  the claim class is **always** displayed with the painted finding (WA-06; PD-034), and the
  legend is a rendered element, visible in the diagram, not a comment;
- the location phrase is REPORT-FORMAT-SPEC §4.5's one-line anchor phrase
  (`gebra.report.anchors.location_phrase`), so the diagram and the terminal report name an
  anchor identically;
- a finding whose owner is in `report.best_effort` carries the suffix ` (best-effort)`;
- a finding with no drawable anchor (§4.5) carries the suffix
  ` - not drawn in this diagram`.

Legend nodes are wired to nothing: the legend is chrome, visually a box of labeled entries,
and never adds an edge to the workflow picture. With an accepted overlay and **zero**
findings, the legend still renders, with one neutral entry stating the report's own gate
outcome and pointing at the run report — e.g. for a pass:
`no findings to paint - gate: pass (exit 0); per-property claim classes are in the run
report` — never a bare pass badge, never "no issues" (the wording rules of §7 bind it).
For a tool-error report that carries a subject, the entry states that no verdict was
reached and names the stage.

### 4.4 Paint by location kind

Dispatch is on the anchor's frozen `kind` discriminator (PROPERTY-CATALOG-SPEC §0.3);
concrete subtypes paint as their anchor kind. Two paint channels keep distinct meanings:
**node fill** (severity classDef) marks a finding anchored *at* a vertex; **linkStyle**
(severity stroke) marks a finding anchored *along* edges.

| kind | Anchor resolution | Paint |
|---|---|---|
| `node` | the named vertex | severity class on the vertex + ` [Fn]` appended to its label |
| `edge` | expanded edges with the anchor's source and target; the anchor's `label` when present narrows to that label-expansion; a dangling anchor (`target` omitted) matches the carried-reference edge for its `undefined_target` (and `label`, when present) | severity `linkStyle` on each matched edge + `[Fn]` on its label |
| `cycle` | the member edge set: for each consecutive pair of the recorded rotation, closing wrap included, every expanded edge between that pair | severity `linkStyle` over the set + `[Fn]` on each member edge's label |
| `scc` | every expanded edge with both endpoints in the member set | as `cycle` |
| `path` | for each consecutive pair of the recorded node sequence, every expanded edge between that pair, in path order | as `cycle` |
| `state-key` | the location's `node` when present (Σ has no vertex; the attributed reader/writer is the nearest relevant node — PD-034's anchor latitude, resolved here; P-04's `DataflowLocation` always names one) | severity class on that vertex + ` [Fn]` on its label; legend-only when the location names no node |

Resolution details, fixed so two implementations cannot diverge:

- A report-side node reference resolves to the declared node of that exact id when one
  exists, else `START`/`END` resolve to the sentinels, else to a carried reference vertex
  of that string, else the finding is **not drawn** (§4.5). Preferring the declared node
  makes a user node genuinely named `START` win over the sentinel reading, which is the
  only deterministic choice available to a reader of the serialized form (the projection is
  stated forward-only — `gebra.verify.base.from_display`'s own caveat).
- A pair with **parallel edges** paints all of them: the record names vertices, not which
  parallel edge, and painting a subset would be a derivation the record does not license.
- **Levels (ir 1.2 — §3.5).** A full-path node id locates its level (PROPERTY-CATALOG-SPEC
  §0.3: findings name a node by its full §5 path, unique over the whole document). An anchor
  is resolved **within the level of each declared node it names** and, for an
  unresolved-reference anchor (P-01 condition (iv)), **within each level at which its
  unresolved string is a carried reference**, by the first bullet's order read at that level —
  the display sentinels to that level's START and END; an anchor naming neither is resolved
  within every level. It is painted wherever it resolves (the record names vertices, not a
  level, and painting a subset would be the derivation the parallel-edge bullet refuses). A
  link is painted only between two vertices of one level, since no link joins two levels
  (§3.5).
- Multiple findings on one element: the element takes the **highest** severity's style
  (fatal > error > warning) and accumulates every marker — `[F1 F3]`.
- Cycle and SCC paints are linkStyle runs, never `subgraph` boxes: a vertex can sit in two
  findings' member sets, and Mermaid puts a node in at most one subgraph — a grouping box
  would collide exactly where overlays overlap. (PD-034 offers either encoding; this guide
  fixes the linkStyle run.) The condition ID labeling PD-034 requires rides the `[Fn]`
  markers, which resolve in the rendered legend to the condition ID on the same line.

### 4.5 Nothing is dropped

A finding whose anchor has no on-picture element — a reserved-segment reference that (m5)
keeps out of the drawing, a report-side name resolving to no vertex — is still numbered,
still in the legend, suffixed ` - not drawn in this diagram`. The legend is the complete
finding list; the picture is the subset with drawable anchors. (For a report that passed
§4.1's digest check, anchors resolve in practice; the rule exists so the corner cases
degrade to honesty rather than silence. Since CLI-13 a 1.2 document's child levels are
drawn (§3.5), so a finding a run report names at a child's id resolves as a top-level finding
does. One known corner predates CLI-13 and is not ruled here, at every level alike: a P-01
anchor for an unresolved `from` or an unresolved `finish` member names that reference as both
its source and its unresolved target, which no drawn edge joins, so it is listed not drawn.)

## 5. Palette

One visual vocabulary with the terminal renderer (PD-031: fatal/error in the red family,
warning in amber). Class and stroke values are fixed here so every emission styles alike:

```
classDef gebra_fatal fill:#dc2626,stroke:#7f1d1d,color:#ffffff
classDef gebra_error fill:#fecaca,stroke:#dc2626,color:#7f1d1d
classDef gebra_warning fill:#fef3c7,stroke:#d97706,color:#78350f
classDef gebra_sentinel fill:#f3f4f6,stroke:#374151,color:#111827
classDef gebra_unresolved fill:#f9fafb,stroke:#6b7280,stroke-dasharray: 4 3,color:#374151
classDef gebra_info fill:#f3f4f6,stroke:#6b7280,color:#111827
```

Link paints: fatal `stroke:#7f1d1d,stroke-width:3px`; error
`stroke:#dc2626,stroke-width:2px`; warning `stroke:#d97706,stroke-width:2px`.

`gebra_info` styles the chrome entries that grade nothing: the zero-findings legend entry
(§4.3), every dispatch note (§3.3) and every barrier note (§3.6). A child level's own START
and END (§3.5) take `gebra_sentinel` like the top level's; a level cluster takes no class.
Only the classes an emission uses are declared in it. Severity is **never** carried by color alone: the severity word is
in the legend line and the `[Fn]` marker is on the painted element, so a monochrome
rendering of the diagram loses styling, not facts — the same degradation rule the terminal
surface holds (REPORT-FORMAT-SPEC §5.1 rule 7, carried to this artifact).

Emission order of the style block: `classDef` lines (fixed order: fatal, error, warning,
sentinel, unresolved, info — those used), then `class` assignment lines grouped per class
in definition order (the node definitions block's order, clusters included), then `linkStyle`
lines in ascending link index.

## 6. Large graphs

**Phase-0 draws everything.** No automatic collapsing, sampling, or elision: every declared
node, every carried reference, and every expanded edge is in the picture, because a diagram
that silently dropped elements would misstate the definition it claims to draw — the same
rule the report surfaces hold (REPORT-FORMAT-SPEC §4.4 "never a summary that drops
records"). The honest costs are stated instead: a wide `path_map` draws one arrow per
label (that is the router's actual structure), and layout of a large drawing is the
renderer's job, not this artifact's. **Nesting is drawn, not folded** (§3.5): every level of
a 1.2 document is in the picture, each inside its carrier's cluster at any depth; this guide
adds no folding rule for depth, and a deep or wide nesting is laid out by the renderer like
any large drawing. Interactive folding, subgraph collapsing and
level-of-detail are Phase-1+ possibilities for the extension lens (D-028), named here only
as possibilities.

## 7. Copy rules

REPORT-FORMAT-SPEC §4.6 binds every string this artifact emits — labels, dispatch notes (§3.3),
legend lines, header comments — and the TE-15 lint scans the emitter's templates like any other
source.
In particular: the claim class is always displayed with a painted finding (§4.3); a
diagram never states or implies a verdict of its own — the gate line in the overlay header
is the report's own recorded outcome, quoted; witness-presence wording is the only wording
P-02 content gets; a zero-findings overlay names the gate outcome and points at the run
report, never "no issues found"; and the subject is the workflow **definition** — nothing
here describes runtime behavior.

## 8. PlantUML

There is **no PlantUML emitter in Phase-0** (PD-034: demoted out of the phase). PlantUML
output is a possibility a later phase may take up under its own card; it is named here so
its absence reads as decided, and nothing in this repository emits or tests it (WA-12: this
sentence describes a decision, not a capability).

## 9. Conformance

- **The emitter** is `gebra.display` (`render_mermaid(ir, report=None, source=None)`), and
  `gebra display` (CLI-SPEC §4.4) is its one CLI caller. Every rule above is testable and
  tested: ids and escapes (§2), the drawn multigraph and its ordering (§3), the pairing
  refusals (§4.1), per-kind paint and the legend (§4.3–§4.5), the palette block (§5).
- **The licensed Mermaid subset** is exactly what this guide names: `%%` comments,
  `flowchart TD`, rectangle and stadium node definitions with double-quoted labels, solid
  and dotted arrows with optional quoted labels, the chrome `subgraph … end` blocks (§3.3's
  dispatch notes, §3.6's barrier notes and §4.3's findings legend, each holding node
  definitions and nothing else, never nested and never inside a level cluster), the §3.5
  level clusters (`subgraph c_… … end`, each holding node definitions and the clusters of the
  levels beneath it, nested to any depth), `classDef`/`class`/`linkStyle` with the §5
  declarations. `tools/mermaid_check.py` is the
  conformance checker: a dependency-free validator of that subset which **refuses any
  construct outside it** — an undefined node reference (Mermaid itself would silently
  auto-vivify a vertex for a typo'd id), a keyword id, a malformed label entity, a
  `linkStyle` index no emitted link has, a subgraph nested anywhere but a level cluster inside
  a level cluster, a subgraph id defined twice — so an emission it cannot check
  fails the suite instead of passing unchecked (the `tools/json_schema.py` discipline).
  CLI-07's corpus-level suite runs every emission through it.
- **What "parse-checked" claims.** The checker parses the emitted text against the licensed
  subset of Mermaid's documented flowchart grammar; it is not the Mermaid renderer, and
  rendering in external viewers is exercised where D-12's Definition of Done places it
  (the executed-examples harness and the flagship tutorial, DOC track).
- **CLI-08 (D-12 promotion), landed 2026-08-31.** This guide is stamped final with CLI-SPEC and
  REPORT-FORMAT-SPEC; the record is
  [docs/governance/D-12-PROMOTION.md](../governance/D-12-PROMOTION.md), which carries the
  artifact table the stamp completes. Nothing above changed: no rule, no palette value, no
  escape, no emitter behavior. The one forward reference this guide already made — that a later
  lens over the same diagram should draw one picture rather than several — now has its
  addressee in [EXTENSION-SPEC.md](EXTENSION-SPEC.md) §4.2, which binds a Phase-1 extension to
  §4's encoding rather than letting it invent one.
- **CLI-11 (the headless router edge on the page), landed 2026-09-14.** The one document class
  §3.4 declined is drawn: a `dynamic` edge is carried on its source as a `[Dn]` marker and a
  rendered dispatch note (§3.3), ruled in [PD-060] on the latitude CLI-11's own
  `decisions_to_implementer` reserves for the drawn form. The amendment touches §1.4 (the block
  order), §2.2 (the `d_…`/`gebra_dynamic` id family), §3.3 (the ruling and the edge-table row),
  §3.4 (which now declines nothing), §5 (`gebra_info` styles the notes too) and this section's
  licensed-subset sentence. **Nothing else moved**: no palette value, no escape rule, no id
  mapping, no §4 paint rule — an ir 1.0 document draws the bytes it drew before, and a `dynamic`
  edge still takes no link index, so the paints a report names land where they landed. PD-060
  also records the disposition of the two `gebra.ir` symbols the lifted decline used
  (`refuse_dynamic_edges`, `DynamicEdgeUnsupportedError`): they **stay** on that frozen export
  surface for consumers outside this package, an export removal being IR-MODELS-FREEZE §4's
  matter rather than a card's.
- **REL-05 (`--format html`), landed 2026-09-15.** `gebra display` gains an HTML wrapper:
  `gebra.display.render_html(ir, report=None, source=None)` (the new module
  `gebra.display.html`, exported beside `render_mermaid`) returns one HTML5 document carrying
  §1's artifact — the exact text `render_mermaid` produces for the same arguments, header
  comments, drawing and style block alike — embedded as a JSON string literal (byte-exact
  recovery, tested against every corpus emission, plain and overlaid) and again as a
  `<noscript>` fallback, with one module script that imports mermaid.js at the exact pinned
  release **`11.17.2`** from
  `https://cdn.jsdelivr.net/npm/mermaid@11.17.2/dist/mermaid.esm.min.mjs` and renders the text
  when a browser opens the page. **The HTML wrapper carries §1's artifact unchanged; no rule,
  palette value, escape or id mapping moved**: a Mermaid emission is byte-identical to before
  (the CLI-06 and CLI-11 goldens and the corpus sweep unchanged), the page's own stylesheet is
  a layout frame that names no fill, stroke or colour, and the §4 paint rules are untouched
  because the page never reads a finding — it hands the text to the renderer whole. The pin is
  held to this note by `tests/docs/test_diagram_style_guide.py`: the release the emitter
  imports is the value written here, so neither moves alone. No SRI `integrity` attribute is
  emitted — an ES-module `import` statement carries none, the ESM entry loads chunk files an
  entry-point hash would not cover, and the hash was not fetched at landing (the card's own
  condition for adding one); the exact release on jsdelivr's immutable versioned path is the
  whole of the page's dependency, and the package gains none. What "renders" claims here: a
  browser that opens the page fetches that release at view time, so it needs the CDN
  reachable then — the page is self-contained as a document, not as an offline bundle; this
  guide's own parse-check (above) is unchanged, and is still not that observation. §8 is
  untouched: PlantUML stays out.

- **CLI-13 (IR 1.2 on the page: subgraph levels and barrier targets), landed 2026-12-16.**
  An ir 1.2 document is drawn level by level: a carrier stays one vertex of its own level and
  owns a cluster holding its child level — that level's own START and END, its nodes, its
  carried references and its edges — nested for deeper levels, with no connector and no edge
  between two levels (§3.5); a node's `barriers` groups ride a `[Bn]` marker and a rendered
  barrier note while its in-edges stay the ordinary arrows (§3.6); and §4.4's anchors resolve
  within the level their full-path ids — or a P-01 anchor's unresolved string — locate, so a
  finding VAL-18's per-level validators report at a child's id resolves as a top-level finding
  does (§4.5 names the known older corner, an unresolved `from` or `finish` member, listed not
  drawn at every level).
  Ruled in [PD-126] on the latitude the card's `decisions_to_implementer` reserves (cluster
  form and titles, nested rather than flattened clusters, whether a PD is needed). The
  amendment touches §1.4 (the block order and nested indentation), §2.1–§2.2 and the new §2.5
  (the `s_…`, `e_…`, `r_…`, `c_…` and `b_…` + `gebra_barriers` id families), §3.1 (read per
  level), the new §3.5 and §3.6, §4.4 (the level rule), §4.5 (the parenthetical), §5 (the
  sentinel and info classes, class-line order), §6 (nesting drawn, not folded) and this
  section's licensed-subset sentence; `tools/mermaid_check.py` admits level clusters nested
  inside level clusters and nothing else nested. **Nothing else moved**: no palette value, no
  escape rule, no §4.1 pairing rule, no legend wording; a document of one level without
  `barriers` — every 1.0 and 1.1 document — draws the bytes it drew before (the CLI-06,
  CLI-11 and REL-05 goldens and the corpus sweep unchanged), and the HTML wrapper carries the
  new text exactly as it carries the old.

[PD-060]: the delivery-side record, in the development-process repository at
`docs/plan/decisions/PD-060-cli-11-the-headless-router-edge-on-the-page.md`.

[PD-126]: the delivery-side record, in the development-process repository at
`docs/plan/decisions/PD-126-cli-13-subgraph-levels-and-barrier-targets-on-the-page.md`.
