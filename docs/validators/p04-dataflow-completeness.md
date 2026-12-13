# P-04 `dataflow-completeness`

P-04 asks one question about a workflow definition: **can any routing of this graph reach a node
whose declared read has never been supplied?**

The quantifier is the whole property. For every node and every key that node declares it reads,
*every* path from `START` to it must contain a **predecessor** that declares it writes that key — or
the key must be a declared graph input — or, from `ir_version` 1.2, a key flagged `managed`,
which no extraction in this release writes — which counts as written at `START` (§4). The node's own
declaration does not count, and one covered path is not enough. (A path that enters the node through
a `send` edge is the one exception: along it the node reads the payload that edge hands it rather
than the graph state, so no write is required there — [a section
below](#a-send-target-reads-its-payload) says what is reported instead.) The branch that skips the
declared writer is the branch nobody exercised, and it is the one P-04 is looking for.

Every P-04 finding is **FATAL** and **DEFENSIBLE-A**. Fatal is a design-time grade: it fails the
gate and suppresses snapshot recording for that run, because a definition that admits a route to a
node without the key that node declares it needs is unfit to run on that route. Defensible-**A**
rather than plain defensible because the reads and writes P-04 reasons over are the *declared*
`input`/`output` annotations, and their truthfulness is trusted the way a type annotation is
(§4.2). What P-04 settles is whether the declarations line up along every path; what it cannot
settle is whether a node that declares a write performs one. This page is about reading those
findings — what the validator checks, what each field of its witness and its failure record means,
and where the claim stops.

!!! note "Section numbers, and where they point"

    `§` references are to **PROPERTY-CATALOG-SPEC** — §4 is its P-04 section, §0 the shared
    report envelope. That is an internal contract document and is not published with this site;
    the numbers are here so a statement can be *checked* against it rather than taken on trust.
    The transcripts are not spec-derived: they are what this release printed.

!!! note "Following along"

    Six of the ten examples here run over the vendored property-fixture corpus in this
    repository, `tests/fixtures/properties/` — one YAML document per fixture, carrying an IR and
    the verdict the specification expects for it; the other four write a small IR document by
    hand. To run them yourself, clone the repository and put its root on `PYTHONPATH` — the
    corpus is located from `tests.__file__`, so an example works from any directory. Nothing here
    builds or compiles a LangGraph graph: a fixture is data, and the illustrative builder code
    some fixtures carry is an inert string that is never compiled or run.

## What P-04 checks

On P-01-clean topology, P-04 runs over the same **sentinel-augmented, label-expanded** graph P-01
and P-02 do: the document's nodes plus the implicit `START` and `END` vertices, with `entry` wiring
`START` to its members, `finish` wiring its members to `END`, and each `path_map` entry expanded
into its own edge. A `send` edge — the fan-out kind — is in that graph too, and the paths through
it are paths like any other, but what its target reads along it is the payload the edge delivers
rather than the graph state; the last rule below is about that (§4.4 Steps 0, 2 and 4; ledger
§4). Over that graph, five interpretation rules decide what a path means, and each of them is
visible in a report (§4.2).

**Routing is conservative.** Every `path_map` label is one edge, and P-04 admits every labelled
successor as a route a run could take. Which label a router actually fires is P-05's question, not
this one — so "that branch only fires for pre-held bookings" is not an answer to a P-04 finding.
It is a description of the path the finding names.

**Graph inputs are written at `START`.** A state key declared `optional: true` — meaning the key
is a graph input *or carries a default* (IR-SPEC §2) — is supplied before any node runs, so it is
treated as written at `START`. So is a key flagged `managed: true` (`ir_version` 1.2; DEC-40), a
value the runtime computes for every task, such as a remaining-step budget, whatever the nodes'
declared outputs say; no extraction in this release writes the flag, so this is the reading of a
document that carries it. A witness row reading `satisfied_by: ["START"]` is one of those two
rules, and nothing else.

**Reads and writes are the declared annotations.** `annotations.input` and `annotations.output`,
exactly; an absent annotation is an empty set rather than an unknown one.
[Contracts and annotations](../tutorials/contracts-and-annotations.md) is where those declarations
come from, in code or in a sidecar.

**A node's own write never satisfies its own read.** The state P-04 decides a node's reads against
is the state *before* that node runs, which is the runtime fact that a first arrival sees only
what its predecessors left. On a loop that is the difference between a pass and a fail, and it has
[its own section](#a-loop-is-decided-at-its-first-arrival) below.

**A `send` edge delivers a payload, not the state.** A node entered through a `send` edge runs
with the payload that edge hands it as its input, and the IR records neither what a payload
carries nor how many branches run. So along that edge the node's declared reads raise no
obligation and are not decided, the report names the node on `payload_readers` instead, and any
other edge into it is decided as usual. That has [its own section](#a-send-target-reads-its-payload)
too.

One scope rule follows, and it is why a P-04 report can be quieter than you expect: **the
quantification is over `START`-paths only.** A node no path from `START` reaches raises no P-04
obligation at all — for a top-level node on a document with no `dynamic` edge, its reads are
P-01's finding and not this property's (§4.1; decision record DEC-05, qualified at DEC-33), and
the two cases that qualifier carves out are named on the report rather than left silent
([`outside_static_coverage` and `contained_readers`](#what-a-pass-does-not-claim), below). That
has [its own section](#the-p-01-boundary) too.

P-04 has exactly one thing to say when a document does not satisfy the rule:

| Condition | What it requires | Condition ID | Anchor |
|---|---|---|---|
| **write before read, on every path** | for every reachable node and every key it declares it reads, every `START`-path to that node contains a declared writer of the key — unless the key is a graph input or a `managed` key; along a `send` edge the node reads its payload instead, and only its other in-edges are held to this | `read-key-never-written-on-path` | the reading node and the key, with one offending path |

That one string is the whole P-04 vocabulary. It is in the frozen condition-ID registry and
emittable by this release (§0.4) — a validator may not emit a string the registry does not hold,
and [what gebra checks](../concepts/what-gebra-checks.md#the-diagnostic-vocabulary-is-frozen)
explains why that matters downstream.

## A pass carries a coverage map

A passing property does not return a bit. It returns a **witness**: structured, re-checkable
evidence, never prose (§0.3). P-04's is a coverage map — one row per obligation the validator
discharged — in the form pinned by decision record DEC-11. The fixture below is a booking router
whose two alternative branches both write the key their merge point reads.

<!-- gebra:example id=a-pass-and-its-coverage-map -->
```python
from pathlib import Path

import tests
from gebra.testing import load_fixture
from gebra.verify import models_equivalent, run_property, to_json

CORPUS = Path(tests.__file__).parent / "fixtures" / "properties" / "dataflow-completeness"

fixture = load_fixture(CORPUS / "positive-02-conditional-both-branches-write.yaml")
report = run_property("dataflow-completeness", fixture.ir)
inputs = [key for key, field in fixture.ir.state.items() if getattr(field, "optional", None)]

print(f"fixture   {fixture.fixture_id}")
print(f"graph     {len(fixture.ir.nodes)} nodes, {len(fixture.ir.edges)} authored edges")
print(f"state     {len(fixture.ir.state)} keys, of which graph inputs: {inputs}")
print(f"result    {report.result} — the failure field is {report.failure}")
print("witness   serialized in the report profile:")
print(to_json(report.witness))
expected = fixture.expected_report()
print(f"equals the fixture's own expected block: {models_equivalent(report, expected)}")
```

<!-- gebra:output id=a-pass-and-its-coverage-map -->
```text
fixture   dataflow-completeness/positive-02-conditional-both-branches-write.yaml
graph     4 nodes, 3 authored edges
state     4 keys, of which graph inputs: ['request']
result    pass — the failure field is None
witness   serialized in the report profile:
{
  "kind": "dataflow",
  "coverage": [
    {
      "node": "check_availability",
      "key": "request",
      "satisfied_by": [
        "START"
      ]
    },
    {
      "node": "reserve_flight",
      "key": "availability",
      "satisfied_by": [
        "check_availability"
      ]
    },
    {
      "node": "reserve_flight",
      "key": "request",
      "satisfied_by": [
        "START"
      ]
    },
    {
      "node": "reserve_package",
      "key": "availability",
      "satisfied_by": [
        "check_availability"
      ]
    },
    {
      "node": "reserve_package",
      "key": "request",
      "satisfied_by": [
        "START"
      ]
    },
    {
      "node": "send_summary",
      "key": "reservation_id",
      "satisfied_by": [
        "reserve_flight",
        "reserve_package"
      ]
    }
  ]
}
equals the fixture's own expected block: True
```

`check_availability` routes to `reserve_flight` or to `reserve_package`; both write
`reservation_id`; both converge on `send_summary`, which reads it. The three authored edges become
four once the router's two labels are expanded, and the sentinel wiring adds two more.

**`kind`** is the discriminator. The envelope's witness type is a union with one member per
property, and every consumer reads `kind` before anything else (§0.3).

**`coverage` holds one row per discharged obligation** — per *(reachable reader, read key)* pair,
not per node and not per key. `reserve_flight` reads two keys and so contributes two rows;
`request` is read by three nodes and so appears three times. Six rows for a four-node graph is
what a complete map looks like — but **an absent row is not evidence of anything**. Four
different things put a reader outside the map: it declares no reads, it is
[not reachable from `START`](#the-p-01-boundary), the key it reads is not in the state schema
at all, which is P-03's question and never raises a P-04 obligation (§4.4), or
it is entered only through a `send` edge, whose reads are payload reads — and that last one is named on
`payload_readers` ([below](#a-send-target-reads-its-payload)). A node of a mounted graph's
level is not among them: its reads are decided at its own level and its rows are in the same
map ([below](#what-a-pass-does-not-claim)).

**`node` and `key` are the obligation.** Together they are the question P-04 asked: *when control
arrives here, has this key been supplied?*

**`satisfied_by` is a set of alternatives, not a single writer.** This is the field most likely to
be misread. `send_summary`'s row names *both* branch writers, and exactly one of them runs on any
given execution — what the row claims is that every `START`-path to `send_summary` contains at
least one of them, which is precisely the every-path rule discharged. A single name in the list
means only that there happened to be one such writer, never that the writer dominates by some
stronger argument.

**`START` in `satisfied_by` means the graph-input rule** — or, for a key flagged `managed`, the
managed-key rule above, beside any upstream node that declares the key among its outputs.
`request` is
the one key this fixture declares `optional: true`, so it is covered before any node runs. The
sentinel is a display spelling in the report, never a node id you could route to.

**The order of `coverage` is not part of the shape — but the order inside a row is compared.**
The rows above are sorted; the fixture's own `expected:` block lists `reserve_flight`'s two keys
the other way round, and the last line is still `True`, because §4.3 declares the row order
non-normative and §0.3's comparison then treats `coverage` as a set. `satisfied_by` is *not*
marked that way: §4.3 fixes no order for it, so this release emits it in the same node-identifier
order every other list in a report uses, and an equality check against a witness compares it
position by position. Sort your own list the same way, or compare it as a set yourself.

**The last line is the corpus's own claim, re-run.** `models_equivalent` is §0.3's comparison:
model equality, with multiset comparison on the fields the specification marks order-free. The
validator's output and the fixture's `expected:` block validate into the *same* class, so the
frozen example and the result type cannot drift apart.

!!! note "`run_property` versus `verify()`"

    `run_property` is the single-property dispatch, which is what a page about one validator
    wants. A whole run goes through `verify()`, which additionally derives the gate and answers
    for all thirteen catalog properties.
    [Verify and interpret](../tutorials/verify-and-interpret.md) works through a full run.

## A failure names a reader, a key and a path

The other half of the envelope. A failing property fills `failure` with a structured record: the
violated **condition ID**, the **location** it was found at, its **severity** and its **claim
class** (§0.3). The fixture below is the catalog's own P-04 example — a booking agent that grew an
`"express"` label routing pre-held requests straight past the node that writes `booking_id`.

<!-- gebra:example id=a-failure-and-its-record -->
```python
from pathlib import Path

import tests
from gebra.testing import load_fixture
from gebra.verify import models_equivalent, run_property, to_json

CORPUS = Path(tests.__file__).parent / "fixtures" / "properties" / "dataflow-completeness"

fixture = load_fixture(CORPUS / "negative-01-express-path-skips-writer.yaml")
report = run_property("dataflow-completeness", fixture.ir)
failure = report.failure

print(f"fixture   {fixture.fixture_id}")
print(f"result    {report.result} — the witness field is {report.witness}")
print(f"findings  1 primary + {len(failure.co_failures or ())} same-property co-finding")
print("record    serialized in the report profile:")
print(to_json(failure))
expected = fixture.expected_report()
print(f"equals the fixture's own expected block: {models_equivalent(report, expected)}")
```

<!-- gebra:output id=a-failure-and-its-record -->
```text
fixture   dataflow-completeness/negative-01-express-path-skips-writer.yaml
result    fail — the witness field is None
findings  1 primary + 0 same-property co-finding
record    serialized in the report profile:
{
  "property_condition": "read-key-never-written-on-path",
  "location": {
    "kind": "state-key",
    "key": "booking_id",
    "node": "send_confirmation",
    "path": [
      "START",
      "check_availability",
      "send_confirmation"
    ]
  },
  "severity": "fatal",
  "claim_class": "defensible-a",
  "writers_on_other_paths": [
    "book_flight"
  ]
}
equals the fixture's own expected block: True
```

Field by field, because every one of them is load-bearing.

**`property_condition`** is the machine-readable half of the finding: the stable string to key on
rather than parsing prose. It is a registry entry, frozen verbatim (§0.4).

**`location` is typed, and P-04 extends the type.** The envelope has six structural anchors — node,
edge, cycle, SCC, state-key and path — and P-04 uses the **state-key** anchor: `key` names the
channel, and P-04 adds two members of its own. `node` is optional on the anchor and required here,
because a dataflow finding always names the reader that would have been surprised. `path` is the
new evidence: a shortest `START`-to-reader route on which the key is never written, with ties
broken deterministically so a re-run prints the same one. Here it is the express route, three
vertices long, and it is what you go and look at.

**`severity` and `claim_class` are read off the registry, not restated by the validator.** For
P-04 they are `fatal` and `defensible-a` on every finding, which is why a P-04 failure both fails
the gate and suppresses snapshot recording for that run (§0.2).

**`writers_on_other_paths` is the answer to "but I do write that key".** `book_flight` declares
`booking_id` as an output and is upstream of the reader — on the standard route. The diagnostic
names the writers that cover *some* path so a reader is not left doubting the report, and it is
the clearest signal that a declared writer for the key exists somewhere and the gap is on this
route. It is an optional
member kept by DEC-11, emitted only when non-empty, and it is never part of the verdict: a finding
carrying it and a finding without it are equally FATAL.

**One path, not all of them.** The express route is *a* shortest route on which the key is
unwritten; there may be others, and the record does not enumerate them. It is a place to look, not
a census.

**The optional members are absent, not empty.** `co_failures`, `downstream_writers`,
`remediation`, `advisories`, `subsumed_by` and `notes` are all unset on this record, and the report
profile drops unset members rather than writing nulls — so an omitted key and a validator that set
nothing produce the same document. `remediation` is display-only prose and is never parsed;
`advisories` carries cross-property WARNING-class side findings; `notes` carries structured
same-property notes that P-04 never emits, since its own vocabulary is one condition and no note
kinds; and `subsumed_by` is [the P-01 interaction](#the-p-01-boundary) below — a field this
release's validators never set on a record.

## Every obligation in the corpus

The corpus's P-04 directory is where the property is pinned: five positives and six negatives,
each negative a different way for a path to arrive without a key. (§4.6 rosters all eleven: the
six decision record DEC-05 reviewed, the cycle-entry pair DEC-16 authorized, and the `send`-payload
trio of DEC-37.) Running the validator over all eleven at once is the shortest tour of what
P-04 can say.

<!-- gebra:example id=every-obligation-in-the-corpus -->
```python
from pathlib import Path

import tests
from gebra.testing import load_fixture
from gebra.verify import models_equivalent, run_property

CORPUS = Path(tests.__file__).parent / "fixtures" / "properties" / "dataflow-completeness"

fixtures = [load_fixture(path) for path in sorted(CORPUS.glob("*.yaml"))]
diagnostics = ("writers_on_other_paths", "downstream_writers", "payload_readers")
agreed = 0
for fixture in fixtures:
    report = run_property("dataflow-completeness", fixture.ir)
    agreed += models_equivalent(report, fixture.expected_report())
    record = report.witness if report.result == "pass" else report.failure
    if report.result == "pass":
        at_start = sum("START" in entry.satisfied_by for entry in record.coverage)
        summary = f"{len(record.coverage)} obligations, {at_start} covered at START"
    else:
        summary = f"{record.location.node} reads {record.location.key}"
    print(f"{fixture.path.stem:52}{report.result:6}{summary}")
    if report.result == "fail":
        print(f"    unwritten on {' -> '.join(record.location.path)}")
    found = [
        f"{name} {', '.join(getattr(record, name))}"
        for name in diagnostics
        if getattr(record, name, None)
    ]
    if found:
        print(f"    {'; '.join(found)}")

print(f"\n{agreed} of {len(fixtures)} reports equal the fixture's own expected block")
```

<!-- gebra:output id=every-obligation-in-the-corpus -->
```text
negative-01-express-path-skips-writer               fail  send_confirmation reads booking_id
    unwritten on START -> check_availability -> send_confirmation
    writers_on_other_paths book_flight
negative-02-writer-downstream-of-reader             fail  notify_traveler reads itinerary_url
    unwritten on START -> compile_itinerary -> notify_traveler
    downstream_writers publish_itinerary
negative-03-fan-in-missing-branch-writer            fail  price_quote reads loyalty_tier
    unwritten on START -> identify_traveler -> create_guest_profile -> price_quote
    writers_on_other_paths fetch_loyalty_profile
negative-04-cycle-entry-at-reader                   fail  review_quote reads quote
    unwritten on START -> prepare_search -> review_quote
    writers_on_other_paths fetch_fare_quote; downstream_writers fetch_fare_quote
negative-05-payload-key-read-from-state-downstream  fail  confirm_itinerary reads leg_id
    unwritten on START -> plan_legs -> book_leg -> confirm_itinerary
    payload_readers book_leg
negative-06-mixed-arm-reader-state-arm-unwritten    fail  book_leg reads leg_id
    unwritten on START -> plan_legs -> review_plan -> book_leg
    payload_readers book_leg
positive-01-linear-itinerary-pipeline               pass  5 obligations, 2 covered at START
positive-02-conditional-both-branches-write         pass  6 obligations, 3 covered at START
positive-03-parallel-fanout-reduced-results         pass  5 obligations, 2 covered at START
positive-04-cycle-entry-at-writer                   pass  5 obligations, 1 covered at START
positive-05-send-template-payload-reader            pass  3 obligations, 2 covered at START
    payload_readers book_leg

11 of 11 reports equal the fixture's own expected block
```

Six failures, one condition ID, six different repairs — which is why the diagnostics are worth
reading before you decide what to change.

**A branch that skips ahead** (`negative-01`). The express label routes past the only writer. The
repair is routing: either the express branch also passes through a writer, or the key becomes a
graph input with a caller-supplied value.

**A branch that writes the wrong keys** (`negative-03`). Both branches do real work — one fetches a
loyalty profile, the other creates a guest profile — and only one writes the key the merge point
reads. Nothing skips ahead here; the repair is to make the guest branch supply a default, or to
declare the key optional.

**A writer on the wrong side of the reader** (`negative-02`). `publish_itinerary` writes
`itinerary_url`, and it is wired *after* the node that reads it. The write-before-read closure is
ordered, so a writer downstream contributes nothing to a reader upstream — and this is exactly
what `downstream_writers` is for. When you see that field and not the other one, the graph almost
certainly has two edges in the wrong order.

**A loop entered at its reader** (`negative-04`) fills *both* diagnostics with the same node, which
is a shape only a cycle produces: `fetch_fare_quote` is upstream of `review_quote` by the back
edge and downstream of it by the forward edge. It gets [the next section](#a-loop-is-decided-at-its-first-arrival)
to itself.

**A payload key read from the state** (`negative-05`). `leg_id` arrives in `book_leg`'s payload
and nothing writes it to the state, so the node after the fan-out that reads it from the state
fails on the one path there. `book_leg`'s own reads along its `send` edge are not decided — it
is named on `payload_readers` instead — which is why the report carries one finding and not two.
The repair is on the reading side: have the later node not read `leg_id` from the state.
Writing it there from `book_leg` instead needs a reducer on `leg_id` — the fan-out runs one
`book_leg` per leg, in the same step, and concurrent writes to a key with no reducer are P-09's
question, which has no validator in this release, so no report here would catch the omission.

**A payload reader entered by state too** (`negative-06`). `book_leg` is also reached through
`review_plan`, and on that arm its read of `leg_id` is a read of the state, which nothing wrote.
The path ends on the state-arm edge from `review_plan`, never on the `send` edge. The repair is
on that arm: have `review_plan` (or `plan_legs`) write `leg_id`, or enter `book_leg` through the
`send` edge only. Both shapes have [their own section](#a-send-target-reads-its-payload), with
`positive-05`, the fan-out that passes.

Two things about the passes are worth keeping. `positive-03` covers a fan-in read with two
*concurrent* writers whose channel declares a reducer, and `positive-02` covers one with two
*alternative* writers; P-04 treats them identically, because the every-path rule does not count
writers — it asks only whether some path avoids all of them. And whether concurrent writes to one
channel are safe is P-09's question, not this one.

The last line matters as much as the rest: every one of the eleven reports equals the fixture's
own `expected:` block. These are frozen examples the validator is held to in CI, not illustrations
written beside it.

## A loop is decided at its first arrival

The rule most likely to surprise on a cyclic graph: a node's own write never satisfies its own
read, and neither does a write that happens later in the loop. What P-04 decides a read against is
the state *before* the node runs — which is the runtime fact that iteration one sees only what
preceded it. The corpus pins that with two fixtures that are the same loop with the entry moved
one node.

<!-- gebra:example id=a-loop-is-decided-at-its-first-arrival -->
```python
from pathlib import Path

import tests
from gebra.testing import load_fixture
from gebra.verify import run_property

CORPUS = Path(tests.__file__).parent / "fixtures" / "properties" / "dataflow-completeness"


def wiring(ir):
    for edge in ir.edges:
        labelled = getattr(edge, "path_map", None)
        if labelled is None:
            yield f"{edge.from_} -> {edge.to}"
        else:
            for label, target in labelled.items():
                yield f"{edge.from_} -{label}-> {target}"


for name in ("positive-04-cycle-entry-at-writer", "negative-04-cycle-entry-at-reader"):
    fixture = load_fixture(CORPUS / f"{name}.yaml")
    report = run_property("dataflow-completeness", fixture.ir)
    print(f"{name}   entry {fixture.ir.entry}")
    for step in wiring(fixture.ir):
        print(f"    {step}")
    if report.result == "pass":
        covered = next(
            entry
            for entry in report.witness.coverage
            if (entry.node, entry.key) == ("review_quote", "quote")
        )
        print(f"    pass  review_quote reads quote, satisfied_by {', '.join(covered.satisfied_by)}")
    else:
        location = report.failure.location
        print(f"    fail  {location.node} reads {location.key}, unwritten on ", end="")
        print(" -> ".join(location.path))
```

<!-- gebra:output id=a-loop-is-decided-at-its-first-arrival -->
```text
positive-04-cycle-entry-at-writer   entry prepare_search
    prepare_search -> fetch_fare_quote
    fetch_fare_quote -> review_quote
    review_quote -refresh-> fetch_fare_quote
    review_quote -book-> book_trip
    pass  review_quote reads quote, satisfied_by fetch_fare_quote
negative-04-cycle-entry-at-reader   entry prepare_search
    prepare_search -> review_quote
    review_quote -> fetch_fare_quote
    fetch_fare_quote -again-> review_quote
    fetch_fare_quote -book-> book_trip
    fail  review_quote reads quote, unwritten on START -> prepare_search -> review_quote
```

The same four nodes, the same fare-refresh loop, the same two members in the cycle — and opposite
verdicts. In the first the loop is entered at its writer, so every route to `review_quote` passes
through `fetch_fare_quote` and the quote is declared written before the read. In the second a
refactor moved the entry one node later, onto the reader: "assess first, fetch only when it is
stale". From the second lap onward a writer has run, and it is the *first* lap that arrives
without one — which is the offending path the record names, three vertices long and traversing no
edge of the cycle at all: it reaches the loop only at its final vertex, the reader.

Two consequences follow for anyone reading a P-04 report on a cyclic graph.

**A writer inside the loop is not automatically a cover.** Being in the same strongly connected
component as the reader says nothing on its own; what matters is whether some `START`-path reaches
the reader without passing through a writer first. Both fixtures above have a writer in the
component, and only one of them passes. Collapsing the loop into a single vertex with the writes of
all its members unioned would produce the same answer for both — and the wrong one for
`negative-04`, which is why the validator does no such collapse (§4.1).

**The repair for an entry-at-reader loop is usually the entry.** Point `START` at the writer, or
seed the key as a graph input; changing the loop body does not move the first arrival.

## A `Send` target reads its payload

LangGraph's `Send(node, payload)` runs `node` with `payload` as its input — one run per `Send` a
router returns — and the node's return value is written to the graph state through the declared
reducers. The IR records such a fan-out as one `send` edge, a *template*: it names the node the
branches run and records neither how many branches run nor what each payload carries (IR-SPEC
§2.4). Along a `send` edge, then, P-04 has nothing to decide a read against, and it says so
rather than guessing: a reachable node entered through one is a **payload reader**, its declared
reads along that edge raise no obligation and are not decided, and the report names it on
`payload_readers` (§4.4 Steps 2 and 4; decision record DEC-37). Below, a planner fans out one
booking per leg; each booking reads the plan and the leg it was handed, and no node writes
`leg_id` to the state.

<!-- gebra:example id=a-send-target-reads-its-payload -->
```python
import json

from gebra.ir import WorkflowIR, load_json
from gebra.verify import run_property, to_json

document = {
    "ir_version": "1.0",
    "entry": "plan_legs",
    "finish": "confirm_itinerary",
    "state": {
        "request": {"type": "str", "optional": True},
        "search_plan": "str",
        "leg_id": "str",
        "bookings": {"type": "list", "reducer": "operator.add"},
    },
    "nodes": [
        {"id": "plan_legs", "annotations": {"input": ["request"], "output": ["search_plan"]}},
        {
            "id": "book_leg",
            "annotations": {"input": ["search_plan", "leg_id"], "output": ["bookings"]},
        },
        {"id": "confirm_itinerary", "annotations": {"input": ["bookings"], "output": []}},
    ],
    "edges": [
        {"from": "plan_legs", "to": "book_leg", "kind": "send"},
        {"from": "book_leg", "to": "confirm_itinerary"},
    ],
}

fanned_out = run_property("dataflow-completeness", load_json(WorkflowIR, json.dumps(document)))
print(f"as a send edge     {fanned_out.result}")
print(to_json(fanned_out.witness))

router = {"from": "plan_legs", "kind": "conditional", "path_map": {"book_leg": "book_leg"}}
hintless = {**document, "edges": [router, document["edges"][1]]}
labelled = run_property("dataflow-completeness", load_json(WorkflowIR, json.dumps(hintless)))
location = labelled.failure.location
print(f"as a router label  {labelled.result} — {location.node} reads {location.key}")
```

<!-- gebra:output id=a-send-target-reads-its-payload -->
```text
as a send edge     pass
{
  "kind": "dataflow",
  "coverage": [
    {
      "node": "confirm_itinerary",
      "key": "bookings",
      "satisfied_by": [
        "book_leg"
      ]
    },
    {
      "node": "plan_legs",
      "key": "request",
      "satisfied_by": [
        "START"
      ]
    }
  ],
  "payload_readers": [
    "book_leg"
  ]
}
as a router label  fail — book_leg reads leg_id
```

**`book_leg` has no coverage row, and that is the point.** Its reads of `search_plan` and `leg_id`
arrive in the payload, so they are neither covered nor failed — they were not decided, and
`payload_readers` says so on the witness itself, where a pass would otherwise read as if every
reachable reader had been checked. It is the third of P-04's coverage-cost lists, beside
`outside_static_coverage` and `contained_readers`, and the only one inside the reachable graph:
those two name readers no declared path reaches, this one names a reader some declared `START`-path
does reach but whose input along a `send` edge P-04 cannot see. Like them it is present only when
non-empty, and it is never a finding: a report carrying it and the same report without it are the
same verdict.

**What `book_leg` writes still counts.** `confirm_itinerary` reads `bookings`, and its row names
`book_leg` as the cover: a `send` target's writes return to the graph state through the reducers
like any node's, so they reach the nodes after it. A key that arrives in a payload, on the other
hand, is not a state write — a node after `book_leg` that read `leg_id` from the state would fail
on the path through it.

**The ruling reaches an edge extracted as `send`, and only that.** The last two lines run the same
graph with the fan-out written the way a `Send` router with no return type hint is extracted: a
`conditional` edge with one label per declared target. A router label delivers the state, so
`book_leg` is an ordinary reader there and its unwritten `leg_id` is a finding. Extraction emits a
`send` edge only when a router both declares its targets — a `path_map`, a list of targets — and
carries a `Send` return-type hint, `def route(state) -> list[Send]:`. With the targets and no
hint it is the `conditional` form shown here; with the hint and no declared targets — the
common map-reduce shape — it is a `dynamic` edge, which contributes no path, so a target nothing
else wires is outside P-04's reach and is named on `outside_static_coverage` instead. Both
declarations are true ones, so they are the
change to make when a P-04 report names a key a `Send` hands its target;
[contracts and annotations](../tutorials/contracts-and-annotations.md) covers where
declarations come from, and the
[adopter guide](../guides/adopter-guide.md#a-key-a-send-hands-its-target) extracts the `send`
and the `conditional` form from a builder each. And because the payload's contents are not in the
IR, a
pass with a `payload_readers` line says nothing about them either: whether the router actually
puts `leg_id` in every `Send` is outside what P-04 reads.

A node can be entered both ways — through a `send` edge and through an ordinary one — and then
it reads a payload on one arm and the graph state on the other. P-04 decides its reads over the
**state arm** alone: every in-edge that is not a `send` edge.

<!-- gebra:example id=a-send-target-entered-another-way-too -->
```python
import json

from gebra.ir import WorkflowIR, load_json
from gebra.verify import run_property

state = {"request": {"type": "str", "optional": True}, "search_plan": "str", "leg_id": "str"}
nodes = {
    "plan_legs": (["request"], ["search_plan"]),
    "review_plan": (["search_plan"], []),
    "retry_check": ([], []),
    "book_leg": (["search_plan", "leg_id"], []),
}
fan_out = {"from": "plan_legs", "to": "book_leg", "kind": "send"}
retry = {"retry": "book_leg", "done": "END"}
shapes = {
    "also entered from review_plan": [
        fan_out,
        {"from": "plan_legs", "to": "review_plan"},
        {"from": "review_plan", "to": "book_leg"},
    ],
    "re-entered by a retry loop": [
        fan_out,
        {"from": "book_leg", "to": "retry_check"},
        {"from": "retry_check", "kind": "conditional", "path_map": retry},
    ],
}
for label, edges in shapes.items():
    named = {edge["from"] for edge in edges} | {edge.get("to") for edge in edges}
    document = {
        "ir_version": "1.0",
        "entry": "plan_legs",
        "finish": "book_leg",
        "state": state,
        "nodes": [
            {"id": name, "annotations": {"input": reads, "output": writes}}
            for name, (reads, writes) in nodes.items()
            if name in named
        ],
        "edges": edges,
    }
    report = run_property("dataflow-completeness", load_json(WorkflowIR, json.dumps(document)))
    failure = report.failure
    print(f"{label}: {report.result}, {failure.location.node} reads {failure.location.key}")
    print(f"    unwritten on   {' -> '.join(failure.location.path)}")
    print(f"    payload_readers {list(failure.payload_readers)}")
```

<!-- gebra:output id=a-send-target-entered-another-way-too -->
```text
also entered from review_plan: fail, book_leg reads leg_id
    unwritten on   START -> plan_legs -> review_plan -> book_leg
    payload_readers ['book_leg']
re-entered by a retry loop: fail, book_leg reads leg_id
    unwritten on   START -> plan_legs -> book_leg -> retry_check -> book_leg
    payload_readers ['book_leg']
```

**The offending path ends on the state arm.** In the first document `book_leg` is a payload
reader and also a state reader, entered from `review_plan`. Its read of `search_plan` is covered
on that arm, and its read of `leg_id` is not — nothing writes it before `review_plan` hands over
the state. The finding's path runs through `review_plan`: the shorter route through the `send`
edge is not an offending path, because along it `book_leg` reads its payload. A reading that
skipped a `send` target's reads altogether would have passed this document and lost a real gap.

**On a loop, the path visits the reader twice.** In the second document the only state-arm edge
is the `retry` label, so the route to it runs through `book_leg` itself: the first visit is the
payload run, and the last is the retry, which reads the state the payload run left — still
without `leg_id`. That route is the evidence, so the path lists `book_leg` twice. In both
documents `payload_readers` rides the failure record, the one carrier a failing report has.

## Two findings, one record

One property reports once. When several obligations fail, the deterministically-first finding
fills `failure` and every further same-property finding rides `co_failures`, so nothing is dropped
(§0.3). The corpus's negatives each violate exactly one obligation, so here is a small document
written by hand that violates two — a booking flow whose `book` step was wired last.

<!-- gebra:example id=two-findings-one-record -->
```python
import json

from gebra.ir import WorkflowIR, load_json
from gebra.verify import run_property, to_json

document = {
    "ir_version": "1.0",
    "entry": ["intake"],
    "finish": ["book"],
    "state": {
        "request": {"type": "str", "optional": True},
        "plan": "str",
        "booking_id": "str",
        "confirmation_ref": "str",
        "receipt": "str",
    },
    "nodes": [
        {"id": "intake", "annotations": {"input": ["request"], "output": ["plan"]}},
        {"id": "charge", "annotations": {"input": ["booking_id", "plan"], "output": ["receipt"]}},
        {"id": "notify", "annotations": {"input": ["confirmation_ref", "receipt"], "output": []}},
        {
            "id": "book",
            "annotations": {"input": ["plan"], "output": ["booking_id", "confirmation_ref"]},
        },
    ],
    "edges": [
        {"from": "intake", "to": "charge"},
        {"from": "charge", "to": "notify"},
        {"from": "notify", "to": "book"},
    ],
}

report = run_property("dataflow-completeness", load_json(WorkflowIR, json.dumps(document)))
print(f"result    {report.result}")
print(f"findings  1 primary + {len(report.failure.co_failures)} same-property co-finding")
print(to_json(report.failure))
```

<!-- gebra:output id=two-findings-one-record -->
```text
result    fail
findings  1 primary + 1 same-property co-finding
{
  "property_condition": "read-key-never-written-on-path",
  "location": {
    "kind": "state-key",
    "key": "booking_id",
    "node": "charge",
    "path": [
      "START",
      "intake",
      "charge"
    ]
  },
  "severity": "fatal",
  "claim_class": "defensible-a",
  "co_failures": [
    {
      "property": "dataflow-completeness",
      "property_condition": "read-key-never-written-on-path",
      "location": {
        "kind": "state-key",
        "key": "confirmation_ref",
        "node": "notify",
        "path": [
          "START",
          "intake",
          "charge",
          "notify"
        ]
      },
      "severity": "fatal",
      "claim_class": "defensible-a"
    }
  ],
  "downstream_writers": [
    "book"
  ]
}
```

Both findings trace to one mistake — `book` belongs before `charge` — and both are reported.

**Which finding is primary is determined, not chosen.** Obligations are enumerated node by node in
the IR's own UTF-16 code-unit order over node identifiers, then key by key within a node, and the
first violated one becomes the primary (§4.4). Here that puts the nodes in the order `book`,
`charge`, `intake`, `notify` — nothing like the order they were authored in — so `charge`'s
missing `booking_id` leads and `notify`'s missing `confirmation_ref` follows.

**A co-failure carries its own property, condition, location, severity and claim class** — enough
to act on, and each is graded on its own account rather than inheriting the primary's.

**A co-failure does not carry the diagnostics.** `downstream_writers` names `book` on the primary;
`notify`'s finding would have named `book` too, and the co-failure model has no field for it and
admits no extras (§0.3). If you are triaging from the co-failures alone, the diagnostics are on the
primary or nowhere — and that goes for the three report-level ones too, `outside_static_coverage`,
`contained_readers` and `payload_readers`, which ride the primary finding because it is the one
carrier a failing report has ([below](#what-a-pass-does-not-claim), and
[above](#a-send-target-reads-its-payload) for the third).

## The P-01 boundary

P-04 and P-01 both walk the topology, and where they meet there is one rule and one caveat.

The rule is scope: **a node no path from `START` reaches raises no P-04 obligation.** For a
top-level node its reads are owned by P-01's unreachable-node finding — one root cause, one
report, no double-blame (§4.1; DEC-05; the top-level qualifier is DEC-33's, and the section on
[what a pass does not claim](#what-a-pass-does-not-claim) says what happens to a reader P-01 does
not quantify over). The document below is that rule from both sides: a compliance node that reads
a key nobody writes, first with nothing routing to it and then with one edge added.

<!-- gebra:example id=an-unreachable-reader-is-p-01s -->
```python
import json

from gebra.ir import WorkflowIR, load_json
from gebra.verify import run_property, to_data

document = {
    "ir_version": "1.0",
    "entry": ["intake"],
    "finish": ["close"],
    "state": {
        "ticket": {"type": "str", "optional": True},
        "resolution": "str",
        "audit_ref": "str",
    },
    "nodes": [
        {"id": "intake", "annotations": {"input": ["ticket"], "output": ["resolution"]}},
        {"id": "close", "annotations": {"input": ["resolution"], "output": []}},
        {"id": "audit_log", "annotations": {"input": ["audit_ref"], "output": []}},
    ],
    "edges": [
        {"from": "intake", "to": "close"},
        {"from": "audit_log", "to": "close"},
    ],
}

for label, edges in (
    ("nothing routes to audit_log", document["edges"]),
    ("intake -> audit_log added", [*document["edges"], {"from": "intake", "to": "audit_log"}]),
):
    ir = load_json(WorkflowIR, json.dumps({**document, "edges": edges}))
    print(label)
    for slug in ("graph-well-formed", "dataflow-completeness"):
        report = run_property(slug, ir)
        if report.result == "pass" and slug == "dataflow-completeness":
            obligations = [f"{e.node}/{e.key}" for e in report.witness.coverage]
            print(f"    {slug:22}pass  obligations {', '.join(obligations)}")
        elif report.result == "pass":
            print(f"    {slug:22}pass")
        else:
            anchor = to_data(report.failure.location)
            site = anchor.get("node", "?")
            key = f"/{anchor['key']}" if "key" in anchor else ""
            print(f"    {slug:22}fail  {report.failure.property_condition} at {site}{key}")
```

<!-- gebra:output id=an-unreachable-reader-is-p-01s -->
```text
nothing routes to audit_log
    graph-well-formed     fail  node-unreachable-from-start at audit_log
    dataflow-completeness pass  obligations close/resolution, intake/ticket
intake -> audit_log added
    graph-well-formed     pass
    dataflow-completeness fail  read-key-never-written-on-path at audit_log/audit_ref
```

`audit_log` reads `audit_ref`, which no node in either document writes. In the first it is
unreachable, and P-04's coverage map does not mention it at all — the obligation is never raised,
so there is nothing to report and nothing to suppress. Wire it up and the same read becomes a
FATAL finding. Two readings follow. A P-04 pass covers the reachable graph and says nothing about
the rest of the document; and if a P-04 report is quieter than a graph deserves, look for a P-01
unreachable-node finding first, because the read behind it may well be uncovered and is simply not
this property's to file. (Note which verdict is contract-bearing here: the first document fails
P-01, so its P-04 pass is a best-effort diagnostic by the rule below. The one to trust is the
second, where the graph is clean and the finding is real.)

`subsumed_by` is the envelope's field for stating that relationship explicitly on a record —
`subsumed_by: "P-01"`, meaning "this finding is owned upstream" (§0.3; DEC-05) — and the corpus
fixture `mixed/04` is where the specification pins the shape. **No validator in this release sets
it.** The field is part of the envelope and is read by the renderers, but the qualification a run
actually hands you is the `best_effort` list in the next example, not a flag on the record. Do not
write a consumer that waits for one.

The caveat is the other direction. **P-04's results are defined over P-01-clean topology** (§0.3),
and a run that fails P-01 says so rather than leaving you to remember it:

<!-- gebra:example id=best-effort-on-a-broken-graph -->
```python
from pathlib import Path

import tests
from gebra.testing import load_fixture
from gebra.verify import to_data, verify

CORPUS = Path(tests.__file__).parent / "fixtures" / "properties" / "mixed"

fixture = load_fixture(CORPUS / "04-dangling-path-map-target-orphans-downstream-reader.yaml")
report = verify(fixture.ir)

print(f"fixture      {fixture.fixture_id}")
print(f"gate         {report.gate.outcome}, exit {report.gate.exit_code}")
print(f"best_effort  {list(report.best_effort)}")
for slug in ("graph-well-formed", "dataflow-completeness"):
    failure = report.outcome_for(slug).failure
    anchor = to_data(failure.location)
    site = anchor.get("node") or f"{anchor['source']}/{anchor['label']}"
    print(f"{slug:22} fail  {failure.property_condition} at {site}")

path = report.outcome_for("dataflow-completeness").failure.location.path
authored = set()
for edge in fixture.ir.edges:
    labelled = getattr(edge, "path_map", None)
    if labelled is None:
        authored.add((edge.from_, edge.to))
    else:
        authored.update((edge.from_, target) for target in labelled.values())
gaps = [step for step in zip(path, path[1:]) if step not in authored and step[0] != "START"]

print(f"offending path         {' -> '.join(path)}")
print(f"steps of it the document does not author: {gaps}")
```

<!-- gebra:output id=best-effort-on-a-broken-graph -->
```text
fixture      mixed/04-dangling-path-map-target-orphans-downstream-reader.yaml
gate         fail, exit 1
best_effort  ['termination-witness', 'dataflow-completeness', 'effect-safety']
graph-well-formed      fail  path-map-target-undefined at triage/legal
dataflow-completeness  fail  read-key-never-written-on-path at compliance_log
offending path         START -> intake -> triage -> compliance_log
steps of it the document does not author: [('triage', 'compliance_log')]
```

One typo — a `path_map` label pointing at a node that was renamed away — and the run reports P-01's
dangling reference, lists the topology-reading properties as best-effort diagnostics, and hands
back a P-04 record whose path contains a step the document does not author. That is not a defect
in the record: on ill-formed topology each validator degrades in its own documented way, and
P-04's is to keep the missing vertex as a placeholder with no declared reads or writes so that the
reads *behind* it are still analysed. The placeholder is then removed from the emitted path, because no location field
may name a vertex the document does not carry (§0.3; decision record DEC-26).

It also means P-04 and the corpus can disagree here, and the disagreement is recorded rather than
hidden: `mixed/04` files the same read as a `subsumed_by: P-01` co-failure — no independent gap —
while the validator, on its own carried graph, finds `compliance_log` *reachable* and raises the
obligation for real. DEC-05's subsumption is keyed on unreachability, and under P-04's own
degradation convention this reader is reachable. §0.3 is explicit that these conventions are local
and that cross-validator agreement on ill-formed input is not promised. What it all means for a
reader is simple: **a P-04 finding on a run that failed P-01 is a lead, not a verdict.** Fix the
wiring, re-run, and read the report you get then.

## What P-04 reads

`entry`, `finish`, the **keys** of `state` and each key's `optional` flag — and, from
`ir_version` 1.2, its `managed` flag — `nodes[].id`, each node's `annotations.input` and
`annotations.output`, and each edge's `from`/`to`/`kind`/`path_map` (§4.3), at every level of
the document, a node's `subgraph` followed only to find the levels. That is the whole list,
and everything else in a document is read by some other property or by none — a node's
`barriers` among them (§0.3, DEC-40; no extraction in this release writes `barriers` or
`managed`, so those are the readings of a document that carries them). The example below
checks the list on a flat corpus document; the level walk, the `managed` flag and the unread
`barriers` are pinned by the test suite (`tests/verify/test_subgraph_levels.py`):

<!-- gebra:example id=what-p04-reads -->
```python
import json
from pathlib import Path

import tests
from gebra.ir import WorkflowIR, dump_json, load_json
from gebra.testing import load_fixture
from gebra.verify import models_equivalent, run_property

CORPUS = Path(tests.__file__).parent / "fixtures" / "properties" / "dataflow-completeness"

fixture = load_fixture(CORPUS / "negative-04-cycle-entry-at-reader.yaml")
document = json.loads(dump_json(fixture.ir))

reducers = []
for key, field in document["state"].items():
    if isinstance(field, str):
        document["state"][key] = "object"
    else:
        field["type"] = "object"
        if field.pop("reducer", None) is not None:
            reducers.append(key)
changed = [
    f'every declared type rewritten to "object" ({len(document["state"])} keys)',
    f"every declared reducer removed (on {', '.join(reducers)})",
]
for node in document["nodes"]:
    for member in ("effect", "idempotent", "pure", "deterministic", "variant", "retry_policy"):
        if node["annotations"].pop(member, None) is not None:
            changed.append(f"{node['id']}.annotations.{member}")
for edge in document["edges"]:
    if edge.pop("condition", None) is not None:
        changed.append(f"{edge['from']}.condition (the router expression)")

rewritten = load_json(WorkflowIR, json.dumps(document))
before = run_property("dataflow-completeness", fixture.ir)
after = run_property("dataflow-completeness", rewritten)

print(f"changed   {len(changed)} things P-04 does not read:")
for member in changed:
    print(f"            {member}")
print("kept      entry, finish, the state keys and their optional flags, nodes[].id,")
print("          annotations.input/output, and every edge's from/to/kind/path_map")
print(f"verdicts  {before.result} before, {after.result} after")
print(f"reports equal: {models_equivalent(before, after)}")
```

<!-- gebra:output id=what-p04-reads -->
```text
changed   9 things P-04 does not read:
            every declared type rewritten to "object" (6 keys)
            every declared reducer removed (on refresh_round)
            prepare_search.annotations.pure
            review_quote.annotations.pure
            fetch_fare_quote.annotations.effect
            fetch_fare_quote.annotations.idempotent
            book_trip.annotations.effect
            book_trip.annotations.idempotent
            fetch_fare_quote.condition (the router expression)
kept      entry, finish, the state keys and their optional flags, nodes[].id,
          annotations.input/output, and every edge's from/to/kind/path_map
verdicts  fail before, fail after
reports equal: True
```

Every declared type replaced with a placeholder, every reducer dropped, every effect and
idempotency declaration removed, the router's condition string deleted — and the report is the same
value, offending path and diagnostics included. Three things follow. **A state key's declared type
is not P-04's business**: this property asks whether a key was supplied, never what shape the value
has. (It is somebody's: P-03 checks a read against the schema, and P-02 requires a bounded
counter's key to be declared `int`. So the rewrite above is safe for *this* property and would
move a P-02 verdict on the same document — `refresh_round` is that fixture's counter.) **The
router's guard string is not read here** either, which is what makes the conservative-routing rule
real rather than aspirational: P-04 could not favour one label over another even if it wanted to.
And what is invariant is the *type* of every key, not the number of them — the state schema's size
is in P-04's cost, in both of the bounds the specification gives it (§4.5).

The reverse also holds, and is the reason the annotations matter so much:
`annotations.input`/`output` are the only place P-04 looks for reads and writes, and an absent
declaration reads as an empty set rather than as an unknown. A node missing its `input` raises no
obligation of its own, so a real gap goes unmentioned; a node missing its `output` covers nothing
for the nodes after it, so a covered read is reported as a gap. Both directions are why extraction
warns on every slot it had to infer or default, and why
[what inference will never do for you](../tutorials/contracts-and-annotations.md#what-inference-will-never-do-for-you)
is worth reading beside a P-04 report of either colour.

## What a pass does not claim

A P-04 pass says that on **every** `START`-path to every reachable reader, some earlier node
**declares** that it writes the key — along every edge that delivers the graph state; a read along a
`send` edge is a payload read, named on `payload_readers` and not decided — a statement about the
declarations in a document, and about nothing else. Five things stay on the far side of that line,
and the second of them is about a failure rather than a pass, because the same trust runs in both
directions.

* **A declared write is not a write.** This is the whole of the `-A` in DEFENSIBLE-A. A node
  annotated `output: ["booking_id"]` whose body returns an empty dict passes P-04 and fails at
  run time. gebra never executes the node, so the annotation is trusted the way a type annotation
  is — and like a type annotation, it is worth being accurate about.
* **And a finding is a finding about declarations too.** The mirror matters more, because it is
  FATAL and it blocks a gate: a node that really does write the key, but whose `output` slot was
  inferred, defaulted or never declared, produces exactly the finding on this page. Before you
  rewire a graph on P-04's say-so, check the extraction warnings for a `contract-inferred` or
  `contract-defaulted` entry naming that node — the repair may be a declaration rather than an
  edge.
* **A covered read is not a good value.** P-04 asks whether the key was supplied before the read,
  never whether the value is correct, current, or of the declared type. A stale value written three
  nodes ago covers the obligation exactly as well as a fresh one.
* **The path is possible, not predicted.** Every labelled successor counts as a route, so a
  finding on the express branch does not claim that the express branch is ever taken. Whether a
  router's labels are exhaustive and reachable is P-05's question, and this release does not
  implement P-05 — a run answers for it with a structured not-implemented marker, never a silent
  pass.
* **A key outside the state schema is P-03's finding.** A node declaring a read of a key that
  `state` does not carry raises no P-04 obligation; the mismatch is a schema-membership question,
  and P-03 is likewise not implemented in this release.

**A mounted graph's level is decided as a graph of its own.** Where the document carries a
mounted graph's own nodes and edges (`ir_version` 1.2), each of that level's readers is decided
over that level's `START`-paths, its own state schema and its own `START`-written keys — its
keys flagged `optional` or `managed` (no extraction in this release writes `managed`) — while
the mounting node is a reader and writer of its
own level by its own declared annotations, never by its inside (§0.3's subgraph-levels
convention; DEC-39). Nothing is inferred across levels: a key of the level above is not a key of
the mounted graph's level, even under the same name. One cost follows, and the ruling records
it rather than reporting it: a mounted graph's `START`-written keys are its own flags — for a
graph extracted from a single-schema builder, every key of its schema — while the mount
supplies only the same-named keys of the level above, so where the mounted graph's level flags
a key only it declares, a read of that key made before any node of that level writes it is
reported by no level. Which
keys a mount supplies is P-10's question, which no validator in this release answers.

**A barrier target is read one in-edge at a time.** A node's `barriers` member (`ir_version`
1.2; DEC-40) records each group of predecessors the builder declared into the node together,
beside its ordinary in-edges; the document does not say whether the node waits on a group
alone. P-04 does not read it, so a read of a key that only some members of a group write is reported as it would be
without the member — a precision cost the ruling names and does not price. No extraction in
this release writes the member, so this is the reading of a document that carries it.

So the reading of a P-04 pass is "every declared read of the graph state is covered by a declared
write on every route that can reach it", with the `send`-edge reads `payload_readers` names left
undecided, and the reading of a failure is "here is a route on which one is not" — a
statement about the definition in front of you, not a prediction about a run. That is the value of
the check: the branch nobody exercised is exactly the branch a per-path rule reaches, and it
reaches it before anything runs. The same rule is what the
[adopter guide](../guides/adopter-guide.md#an-approval-gate-in-front-of-a-write) borrows for an
approval gate: a key the gate's allow branch writes, declared as a read of the write it guards,
makes a route around the gate a finding — under three conditions, and with two ways a pass can
still mislead, which that section names.

Four smaller limits worth keeping straight, three of which the report names on the record so
they are never silent. **A pass is about reachable readers** — the
[boundary section](#the-p-01-boundary) above is the whole of that story. **"Reachable" means
reachable by declared edges.** A `dynamic` edge — the `ir_version` 1.1 kind for a source whose
destinations are not statically known — a router that declares none, or, since DEC-45, a node whose
routing declaration extraction does not read — contributes no path to the graph P-04
quantifies over (§4.4 Step 0; DEC-28), so a node only such an edge's source can reach generates no
obligation, and because P-01 does not report it unreachable on such a document (its condition
(i) is deliberately silenced there — a router that may target any node makes static
unreachability an unsafe claim), no analysis covers that node's reads at all. The report does
not let that pass silently: on a document with a reachable `dynamic` edge it carries
`outside_static_coverage`, the sorted list of **top-level** nodes with declared reads that no
declared START-path reaches — on the pass witness, or on the primary finding when the
reachable part of the graph fails — emitted only when non-empty and never a finding in its own
right. Read a pass beside that list as "every read on a declared path is covered; these readers
were not analysed", and declare the router's targets (a `path_map`, a `Literal[...]` return
hint, or `destinations=`) when you want them to be.
[The extraction tutorial](../tutorials/extract-your-first-ir.md#a-dynamic-edge-and-what-the-validators-make-of-it)
shows the field on a real document.

**And a contained node is answered by the node that contains it.** A node whose id has another
node's id as a proper path prefix — `%seq[1]/%map[docs]` under `%seq[1]`, which is how an LCEL
fragment's children are emitted (mounted by path containment, never by edge) — is a constituent
of that **containment root**, not a vertex of the enclosing control flow, and P-01's three
node-quantified conditions do not evaluate it (§0.3's containment convention; DEC-33 — the
[P-01 page](p01-graph-well-formed.md#a-contained-node-is-answered-by-its-root) walks through
it). So a contained node outside the static `START`-closure is a reader P-01 will never call
unreachable, and if it declares a read there would be nobody to say so. The report says so:
`contained_readers` is the sorted list of contained nodes with declared reads that no declared
START-path reaches — on the pass witness, or on the primary finding when the reachable part of
the graph fails — emitted only when non-empty, never a finding in its own right, and saying
nothing about the interior of the root (§4.4 Step 2). It is a separate member from
`outside_static_coverage` because the remedy is different — a containment root to look at,
rather than a router to declare targets for — and the two never list the same node: since
DEC-33 `outside_static_coverage` is restricted to top-level nodes, so a contained reader on a
document that also has a `dynamic` edge appears in `contained_readers` alone. A contained
node that *is* on a declared START-path — wired from a reachable node, or listed in `entry` — is
an ordinary reachable reader: it appears in `coverage` or as a finding, exactly as any other node
does, and never in this list. The fragment the P-01 page verifies declares no reads on its
children, so its P-04 witness carries no `contained_readers` at all; the member appears only
when there is something to say.

**And a read along a `send` edge is not decided.** A node entered through a `send` edge reads,
along that edge, the payload the edge delivers — and the IR carries neither the payload's keys
nor anything that would let P-04 check them, so those reads raise no obligation. The report
names such a node on `payload_readers`, on the pass witness or on the primary finding, emitted
only when non-empty and never a finding in its own right ([the section
above](#a-send-target-reads-its-payload)). Read a pass beside that list as "every read along a
state-carrying edge is covered; these readers' reads along a `send` edge were not checked" —
and if one of those reads is really a read of the graph state, the node is entered by an
ordinary edge too and that read is decided there.

## Where this page is checked

Every example above is executed in CI, in a child interpreter where compiling a graph, invoking a
runnable, resolving a hostname or opening a connection all raise. The output blocks are what those
runs printed, and three of them additionally re-check the whole report against the corpus's own
frozen `expected:` block — [executable examples](../contributing/executable-examples.md) explains
the mechanism.

The frozen contract behind this page is PROPERTY-CATALOG-SPEC §4 with the shared envelope of §0;
the shapes it pins were ratified in decision records DEC-11 (the coverage-map witness and the two
kept diagnostics) and DEC-05 (the `START`-path scope), with DEC-26 fixing what a location may name
on ill-formed topology, DEC-28 adding `outside_static_coverage`, DEC-33 adding
`contained_readers` and restricting the former to top-level nodes, and DEC-37 deciding a `send`
target's reads over its state arm and adding `payload_readers`.
`gebra.verify.properties.dataflow_completeness` and its tests are where
that contract is implemented and pinned in this repository. The other written explainers are
[P-01 `graph-well-formed`](p01-graph-well-formed.md),
[P-02 `termination-witness`](p02-termination-witness.md),
[P-06 `effect-safety`](p06-effect-safety.md) and
[P-08 `determinism-replay`](p08-determinism-replay.md).
