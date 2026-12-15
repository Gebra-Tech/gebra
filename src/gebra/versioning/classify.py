"""Which of S, F and E a change to a workflow touches — the comparator half of the engine.

Normative authority: brief D-11 In-Scope 2 states this card's job in one sentence —
"parser, comparator, and bump logic: **compare the working IR against the latest snapshot**
and bump S (topology), F (node/contract), and/or E (state schema) accordingly" — and D-11's
Context is where the three domains are spelled out:

* **S — topology**: "nodes; edges of kind normal | conditional | send; START/END wiring".
* **F — node/contract**: "``@gebra.contract(...)``, ``@gebra.pure``, ``@gebra.effect(...)``,
  ``@gebra.idempotent(key="...")``, ``@gebra.deterministic(seed=...)``" — the ``annotations``
  object of IR-SPEC §2.3 and §3.
* **E — state schema**: "state-schema Σ changes" — IR-SPEC §2.2's ``state`` mapping.

:data:`FIELD_COMPONENTS` is that prose turned into a table over the frozen core-IR field
vocabulary, and :func:`components_for_path` is the lookup. Five of its rows are dispositions
this card had to take, because the frozen text does not decide them:

* **``runtime`` → F.** The graph-level block (``recursion_limit``, ``interrupts``,
  ``checkpointer``) is neither topology nor Σ, and what is left of the three domains is
  contract: it is declared configuration one level up from a node, of the same kind as the
  slots beside it in ``annotations``. (It is *not* a witness-uniformity argument. P-02's
  three witness carriers deliberately do not share one component: form (a) is a
  bounded-counter guard in ``edges[].condition`` → S, form (b) is ``runtime.recursion_limit``
  → F, form (c) is ``nodes[].annotations.variant`` → F. A reader watching for
  witness changes watches S and F, and no single counter can be read as "witnesses".)
* **``nodes[].annotations`` → F sweeps in the six new-in-1.0 §3 slots** — ``args_schema``,
  ``retry_policy``, ``variant``, ``compensation``, ``prompt_digest``, ``config_digest``.
  D-11's F enumeration is the five decorator surfaces, and it predates those slots; they are
  contract content on a node, so they land where the rest of ``annotations`` lands. The
  consequence worth stating: **a prompt-body edit bumps F**, because decision D-025 put
  ``prompt_digest`` inside the hash scope and the digest it moves is a node's.
* **``edges[].condition`` → S**, by the ``edges`` row rather than a row of its own. A guard
  is declared content (IR-SPEC §2.4) and so has a colourable claim to F, but it is what an
  edge *routes on* — rewriting it changes where the workflow goes, which is the reason S
  exists. It is the one member of ``edges`` where this was a choice.
* **``ir_version`` → no component.** IR-SPEC §8: "Two migration regimes, never conflated.
  P-12 ``evolution-safety`` classifies **workflow migrations** … This section governs
  **format migrations** — diffs between IR *schemas*." A V.S.F.E label counts changes to a
  workflow, so an IR-format bump is not one of its business. (The row was unreachable while
  the field was a ``Literal["1.0"]``; since DEC-28 widened it to admit ``"1.1"`` a pair can
  differ in the stamp alone — an over-stamped twin of the same content — and then the
  digests differ while no counter moves, which is the one case the covering property below
  names rather than covers. The snapshot recorder reports it as no version movement.)
* **Bumps are derived from canonical field slices, not "via P-12 diff classes"** — the route
  IR-SPEC §4.1's parenthetical and the field ledger §7 gloss for ``version``. P-12
  ``evolution-safety`` has no validator in this release, so its classes do not exist to
  derive from; what is decidable without it is which *domain* moved, which is what S, F and
  E are defined over in the first place.

And one overlap in the frozen text, resolved: D-11 lists "nodes" inside S's parenthetical
while naming F "node/contract". The split taken here is **presence and identity → S,
contract → F**, which means adding or removing a node moves *both* counters — the topology
gained a vertex and the contract set gained a member (empty, if the node carries none). An
id rename is the same case, because IR-SPEC §5.3 makes a rename a new identity rather than
a modification ("Renaming a node … is a **new identity**; lineage across such changes is
the job of the V.S.F.E diff layer"). That is why the table maps a path to a *set*: at
``nodes[].id`` the answer is genuinely both.

**The comparison runs on the canonical form, not on the models.** :func:`canonical_view`
parses back what :func:`~gebra.ir.canonical.canonical_bytes` emits, every slice is cut out
of that, and two slices are compared as **bytes through the same emitter**
(:func:`component_bytes`), never as Python values. IR-SPEC §6.2 normalizes authored array
order away and §6.3 normalizes representations (a singleton ``entry`` list to a scalar, a
bare state type-string and its object form onto one shape, an empty optional array onto
absence), so reusing the §6 walk rather than re-deriving it buys the property that matters:
**two IRs with equal ``graph_version`` change no component, and two IRs with different
``graph_version`` change at least one — unless the only differing byte is the ``ir_version``
stamp, the one hash-scope member with no component (above).** A version engine that
disagreed with the digest in the second direction would put two workflow contents under one
label — and since PD-012 makes the label a file name, under one file.

That second direction is why the comparison is by bytes. IR-SPEC §1.2 makes the canonical
bytes the identity of content ("a single differing byte in canonical form is
non-conformance"), and Python equality is strictly coarser than it: ``True == 1`` and
``1 == 1.0``. That is not hypothetical here — ``annotations.args_schema`` is a JSON Schema
carried verbatim (``dict[str, Any]``, IR-SPEC §3.1), the one place in ir 1.0 where the JSON
*type* at a path is unconstrained, so editing ``{"const": true}`` to ``{"const": 1}`` moves
the digest while ``==`` sees no change at all.

**ir 1.2 — the slices descend into ``subgraph`` per level, and a node's ``barriers`` is
topology** (card SD-15; DEC-39 §4, DEC-40 §4). A mounted child is "a document of its own
level" (IR-SPEC §3.8) and §6's rules apply to it "per level, no new rule", so the S/F/E
definition does too: child topology → S, child contracts and ``runtime`` → F, child ``state``
→ E (DEC-39 §4's words for this card). :func:`components_for_path` reads a path under
``nodes[].subgraph`` as the same path at the child's level, recursively, and each slice
carries every child's slice keyed by its carrier's id. A node's ``barriers`` groups are an
all-of wiring of the edges into it (§3.11) — what a node *waits on*, the reason S exists — so
``("nodes", "barriers")`` → S, and the S slice carries the member (DEC-40 §4: necessary and
not sufficient — the slice took node ids only). The other part-B members were covered
already: ``codomain`` rides ``edges`` (S), ``join_key`` rides ``annotations`` (F), ``managed``
rides ``state`` (E). A slice gains its new keys only where a document carries the member, so a
1.0 or 1.1 document's slices are what they were, byte for byte.

**ir 1.2 — a format-migration pair is classified by its residual** (card SD-15; IR-SPEC §8,
ratified DEC-39 §3.7, DEC-40 §3.7, DEC-43 §3.1). Two documents of one extracted source whose
floors differ — the older's lowest sufficient ``ir_version`` below the newer's — are a format
migration, and what a V.S.F.E counter counts on such a pair is its *residual*: the older
document against the newer one down-projected to the older's floor
(:func:`~gebra.ir.models.down_project`, the shared helper beside
:func:`~gebra.ir.models.lowest_ir_version`). An empty residual is a pure format migration and
moves no counter; a non-empty one is a format migration *and* a workflow change, the residual
classified as any pair is. :func:`format_migration` is the test and
:func:`changed_components` applies it, so a re-extraction that only gained the
extraction-populated constructs §8 names (a mounted graph's level, ``barriers``, ``codomain``,
a ``managed`` entry, ``assign``/``each`` children) bumps no S, F or E here; a declared 1.2
construct (``projection``, ``join_key``) is never down-projected, so one gained beside an
upgrade is a change (DEC-39 §3.10). The down-projection refuses a document it would leave with no node
(DEC-43 §3.6); that ``ValueError`` reaches the caller unchanged.

What this module is *not* is the diff engine. It reports which counters move, and nothing
about what changed: no added/removed/rewired sets, no witnesses, no safe/breaking verdict.
Those belong to :mod:`gebra.diff` — which reports the topology, contract and state-schema
deltas and derives its bump class from them, against this table — and to P-12, which SOW §8
defers out of Phase 0 entirely.

Nothing in this module imports langgraph, opens a socket, or executes anything (WA-07).
"""

from __future__ import annotations

import json
from collections.abc import Mapping, Sequence
from typing import TYPE_CHECKING, Any, Final, cast

from gebra.ir.canonical import canonical_bytes, canonical_foreign_bytes
from gebra.ir.models import IR_VERSIONS, WorkflowIR, down_project, lowest_ir_version

if TYPE_CHECKING:
    from gebra.ir.models import IrVersion
from gebra.versioning.models import Component, FormatMigration, Version

__all__ = [
    "FIELD_COMPONENTS",
    "LEVEL_MEMBERS",
    "canonical_view",
    "changed_components",
    "component_bytes",
    "component_slice",
    "components_for_path",
    "down_projected",
    "format_migration",
    "next_version",
]

_TOPOLOGY: Final = frozenset({Component.S})
_CONTRACT: Final = frozenset({Component.F})
_SCHEMA: Final = frozenset({Component.E})
_IDENTITY: Final = frozenset({Component.S, Component.F})
_LEVEL: Final = frozenset({Component.S, Component.F, Component.E})

#: The members of a document *of its own level* — the top-level document less ``ir_version``,
#: which is exactly a ``subgraph`` subdocument's member set (IR-SPEC §3.8). A path under
#: ``nodes[].subgraph`` continues with one of these.
LEVEL_MEMBERS: Final = frozenset({"entry", "finish", "state", "nodes", "edges", "runtime"})

#: The S/F/E definition over the frozen core-IR field vocabulary (IR-SPEC §2.1–§3): which
#: components a change at a field moves. Keyed by field path from the document root with
#: array indices left out — ``("nodes", "id")``, never ``("nodes", 0, "id")``. A path is
#: classified by its **longest matching prefix**, so this table stays at the depth where the
#: answer changes: everything under ``edges`` is topology and everything under
#: ``nodes[].annotations`` is contract, neither needing a row per member.
#:
#: The values are *sets* because one path genuinely moves two counters: a node's identity is
#: its presence in the topology **and** the key its contract hangs from, so adding, removing
#: or renaming a node moves S and F together (see the module docstring). An empty set means
#: "no V.S.F.E component" and has exactly one row, ``ir_version``.
#:
#: Two rows are ir 1.2's (card SD-15). ``nodes[].barriers`` is topology (DEC-40 §4).
#: ``nodes[].subgraph`` — the member whole, a child level arriving or leaving — is the one
#: row that names what a change *may* move rather than what it always moves: the child's
#: topology and node set (S) and its contracts (F) always, and its Σ (E) only where that
#: level, or one beneath it, carries ``state`` (DEC-39 §4); never under-reported. Every path
#: *beneath* the member is the same path at the child's level, which
#: :func:`components_for_path` reads rather than this table listing.
FIELD_COMPONENTS: Final[Mapping[tuple[str, ...], frozenset[Component]]] = {
    ("ir_version",): frozenset(),
    ("entry",): _TOPOLOGY,
    ("finish",): _TOPOLOGY,
    ("edges",): _TOPOLOGY,
    # The array itself — a node arriving or leaving — and the id that is its identity. Both
    # rows carry the same answer; the second is kept because it is where the S half of it
    # comes from, and a reader looking up `nodes[].id` should not have to infer that.
    ("nodes",): _IDENTITY,
    ("nodes", "id"): _IDENTITY,
    ("nodes", "annotations"): _CONTRACT,
    ("nodes", "barriers"): _TOPOLOGY,
    ("nodes", "subgraph"): _LEVEL,
    ("state",): _SCHEMA,
    ("runtime",): _CONTRACT,
}


def components_for_path(path: Sequence[str]) -> frozenset[Component]:
    """The V.S.F.E components a change at a core-IR field moves — possibly none, possibly three.

    ``path`` is a field path from the document root with array indices omitted, matched by
    longest prefix against :data:`FIELD_COMPONENTS`::

        components_for_path(("edges", "condition"))            # {S}
        components_for_path(("nodes", "id"))                   # {S, F}
        components_for_path(("nodes", "annotations", "pure"))  # {F}
        components_for_path(("nodes", "barriers"))             # {S}
        components_for_path(("state",))                        # {E}
        components_for_path(("ir_version",))                   # frozenset()

    **A path under ``nodes[].subgraph`` is read at the child's level** (ir 1.2 — DEC-39 §4,
    card SD-15): ``("nodes", "subgraph", *rest)`` answers what ``rest`` answers at the top
    level, recursively, so a child's topology is S, its contracts and ``runtime`` F and its
    ``state`` E::

        components_for_path(("nodes", "subgraph", "edges"))                 # {S}
        components_for_path(("nodes", "subgraph", "nodes", "annotations"))  # {F}
        components_for_path(("nodes", "subgraph", "state", "task"))         # {E}
        components_for_path(("nodes", "subgraph"))                          # {S, F, E}

    ``rest`` must begin with a member a level carries (:data:`LEVEL_MEMBERS`) — a child level
    has no ``ir_version`` of its own. The member whole, ``("nodes", "subgraph")``, answers the
    union of what a level arriving or leaving can move: S and F always, E only where that
    level, or one beneath it, carries ``state`` — the one row that is an upper bound.

    This is the surface :mod:`gebra.diff` reads when it maps a diff delta onto a bump class:
    one table, consulted, rather than two implementations of the same three sentences.

    Raises:
        KeyError: if no prefix of ``path`` is a core-IR field — including the empty path,
            which names the whole document rather than a field — or if a path under
            ``nodes[].subgraph`` continues with something a level does not carry. The field
            set is closed (IR-SPEC §2.1, frozen by DEC-09 and widened only by ratified
            minors), so an unknown path is a caller's mistake and not a document's.
    """
    path = tuple(path)
    if len(path) > 2 and path[:2] == ("nodes", "subgraph"):
        rest = path[2:]
        if rest[0] not in LEVEL_MEMBERS:
            raise KeyError(
                f"{path!r} is not a core-IR field path: beneath nodes[].subgraph a path "
                f"continues with a member of the child's level, one of {sorted(LEVEL_MEMBERS)}"
            )
        return components_for_path(rest)
    for stop in range(len(path), 0, -1):
        prefix = path[:stop]
        if prefix in FIELD_COMPONENTS:
            return FIELD_COMPONENTS[prefix]
    raise KeyError(
        f"{path!r} is not a core-IR field path; the core-IR field set is "
        f"{sorted({name for (name, *_rest) in FIELD_COMPONENTS})}"
    )


def canonical_view(ir: WorkflowIR) -> dict[str, Any]:
    """``ir``'s canonical form as a JSON tree — IR-SPEC §6.1 steps 2–6, parsed back.

    The document this returns is the one the ``graph_version`` digest is taken over, so
    anything §6.2/§6.3 normalizes away (authored array order, a singleton ``entry`` list, a
    state value's object-versus-scalar surface) is already gone. Going through the emitted
    bytes rather than re-walking the models is deliberate: there is one canonical walk in
    this package, and a comparator that used a second one would be a second opinion about
    what counts as a change.

    A parsed tree is a place to *cut slices*, not a place to compare them —
    :func:`component_bytes` is what compares. Typed as a plain JSON object rather than as
    :data:`~gebra.ir.canonical.Json`, because that is what it is on the way back in — a tree
    whose shape comes from the emitter that produced it rather than from this signature.

    Raises:
        CanonicalizationError: if ``ir`` carries a value the canonical form refuses (a
            non-NFC identifier, a non-finite number, an integer outside ±(2⁵³−1)). Such a
            document has no digest, so it has no version either.
    """
    view: dict[str, Any] = json.loads(canonical_bytes(ir))
    return view


def component_slice(view: Mapping[str, Any], component: Component) -> dict[str, Any]:
    """The part of a canonical ``view`` that ``component`` counts changes to.

    The three slices between them determine the whole canonical document except
    ``ir_version``; ``nodes[].id`` appears in two of them, which is the "presence → S,
    contract → F" split of the module docstring showing through — an added node is a change
    to both. Of the ir 1.2 members (DEC-39, DEC-40; card SD-15), ``codomain`` rides ``edges``
    and ``managed`` rides ``state``; a node's ``barriers`` is carried by the S slice
    (``"barriers"``, keyed by node id); and each node's ``subgraph`` by all three — every slice
    carries the same slice of each child level, keyed by its carrier's id (``"subgraphs"``),
    recursively, the E slice only for a child whose own E slice holds something (a child with
    no ``state`` anywhere beneath it has nothing for E to count). A key is present only where a
    document carries the member, so the slices of a 1.0 or 1.1 document are the ones they were
    before ir 1.2.

    ``view`` may be a whole document's canonical view or one level of it (a ``subgraph``
    object): the slice is cut the same way at every level.

    Compare slices with :func:`component_bytes`, not with ``==``: this is a tree of parsed
    JSON, and Python equality does not distinguish ``true`` from ``1``.

    Raises:
        ValueError: for :attr:`Component.V`, which no workflow change derives.
    """
    if component is Component.V:
        raise ValueError(
            "V is not derived from a workflow change: the frozen package defines S, F and E "
            "and leaves V to the caller (SOW §1; brief D-11 In-Scope 2)"
        )
    nodes: list[Any] = view.get("nodes", [])
    cut: dict[str, Any]
    if component is Component.S:
        cut = {
            "entry": view.get("entry"),
            "finish": view.get("finish"),
            "edges": view.get("edges"),
            "nodes": [node.get("id") for node in nodes],
        }
        barriers = {node.get("id"): node["barriers"] for node in nodes if "barriers" in node}
        if barriers:
            cut["barriers"] = barriers
    elif component is Component.F:
        cut = {
            "nodes": [[node.get("id"), node.get("annotations")] for node in nodes],
            "runtime": view.get("runtime"),
        }
    else:
        cut = {"state": view.get("state")}
    children = {
        node.get("id"): child
        for node in nodes
        if "subgraph" in node
        for child in (component_slice(node["subgraph"], component),)
        if component is not Component.E or _holds_something(child)
    }
    if children:
        cut["subgraphs"] = children
    return cut


def _holds_something(cut: Mapping[str, Any]) -> bool:
    """Whether a slice carries any member — an all-absent E slice is a level with no Σ."""
    return any(value is not None for value in cut.values())


def component_bytes(view: Mapping[str, Any], component: Component) -> bytes:
    """A component's slice of ``view``, serialized — the value the comparison compares.

    Through :func:`~gebra.ir.canonical.canonical_foreign_bytes`, the same RFC 8785 emitter
    the digest goes through, so two slices are equal exactly when their canonical bytes are
    — the identity IR-SPEC §1.2 uses, rather than the coarser one Python's ``==`` offers
    (``True == 1``; see the module docstring on ``args_schema``).

    An absent member is spelled ``None`` in a slice and is dropped by the emitter's
    null-normalization, which keeps it distinct from an *empty* one: a workflow with no
    ``runtime`` block serializes to ``{}`` where one with an empty block serializes to
    ``{"runtime":{}}``.

    Raises:
        ValueError: for :attr:`Component.V`, as :func:`component_slice`.
    """
    return canonical_foreign_bytes(component_slice(view, component))


def format_migration(before: WorkflowIR, after: WorkflowIR) -> FormatMigration | None:
    """Whether ``before`` → ``after`` is a format-migration pair, and between which floors.

    IR-SPEC §8 (ratified — DEC-39 §3.7): two documents of one extracted source are a
    format-migration pair iff the lowest minor the older's constructs require
    (:func:`~gebra.ir.models.lowest_ir_version`, the §2.5 note 7 floor) is below the lowest
    minor the newer's require — the floor, never the stamp, and one-directional: when
    ``after``'s floor is the lower one (an older build's re-extraction, a removed mount) there
    is no migration and the pair is compared as it stands. A pair whose floors are equal and
    whose stamps differ is the stamp-only pair (DEC-34, PD-059 D7b), which is not a migration.

    The engine cannot see whether two documents are of one source; it answers for the pair it
    is handed, as every comparison here does.

    Returns:
        The two floors, or ``None`` when the pair is no format migration.

    Raises:
        TypeError: as :func:`~gebra.ir.models.lowest_ir_version` raises, for a document
            holding a member none of the models its field declares.
    """
    older = lowest_ir_version(before)
    newer = lowest_ir_version(after)
    if IR_VERSIONS.index(older) < IR_VERSIONS.index(newer):
        return FormatMigration(from_ir_version=older, to_ir_version=newer)
    return None


def down_projected(before: WorkflowIR, after: WorkflowIR) -> WorkflowIR:
    """The ``after`` side a classification of ``before`` → ``after`` compares.

    ``after`` down-projected to ``before``'s floor when the pair is a format migration
    (:func:`format_migration`; :func:`~gebra.ir.models.down_project` — removing every
    extraction-populated construct the event bullets above that floor introduce, IR-SPEC §8),
    so that what is compared is the pair's *residual*; ``after`` itself otherwise.

    Raises:
        ValueError: if the down-projection would leave no node — a 1.2 document whose every
            node lies beneath a non-root ``assign`` or ``each`` frame (DEC-43 §3.6). Such a
            document is hand-built (a conforming emitter writes the frame's own node), and it
            has no residual to classify, so it is refused rather than compared.
        TypeError: as :func:`format_migration` and :func:`~gebra.ir.models.down_project`.
    """
    migration = format_migration(before, after)
    if migration is None:
        return after
    return down_project(after, cast("IrVersion", migration.from_ir_version))


def changed_components(before: WorkflowIR, after: WorkflowIR) -> frozenset[Component]:
    """Which of S, F and E differ between two IRs — the bump-category selection.

    The comparison is by canonical content, so it answers "did this domain change", not
    "was this document authored differently"::

        changed_components(v1, v1_with_nodes_listed_in_another_order)  # frozenset()
        changed_components(v1, v1_with_a_new_edge)                     # {S}
        changed_components(v1, v1_with_a_node_marked_pure)             # {F}
        changed_components(v1, v1_with_a_new_state_key)                # {E}
        changed_components(v1, v1_with_a_node_added)                   # {S, F}
        changed_components(v1_1, v1_2_re_extraction_of_it)             # frozenset()

    **A format-migration pair is classified by its residual** (IR-SPEC §8; card SD-15): when
    ``after``'s floor is above ``before``'s, ``after`` is down-projected to ``before``'s floor
    first (:func:`down_projected`), so a re-extraction that only gained constructs of a later
    minor — a mounted child's level, a barrier, a router's codomain, a managed Σ entry —
    selects nothing, and an edit made beside them selects what it selects on any pair.

    :attr:`Component.V` is never in the result — see the module docstring.

    Raises:
        CanonicalizationError: if either document has no canonical form (and therefore no
            digest to be a version of).
        ValueError: as :func:`down_projected`, for a newer document with no projection.
    """
    before_view = canonical_view(before)
    after_view = canonical_view(down_projected(before, after))
    return frozenset(
        component
        for component in Component.derived()
        if component_bytes(before_view, component) != component_bytes(after_view, component)
    )


def next_version(current: Version, before: WorkflowIR, after: WorkflowIR) -> Version:
    """``current``, bumped for every component that differs between ``before`` and ``after``.

    The engine's one-call surface: ``current`` is the label of the snapshot being compared
    against — the store's *current* version, for :mod:`gebra.snapshot`, which SD-01's index
    does not require to be the newest row — ``before`` is that snapshot's IR and ``after`` is
    the working one. An unchanged workflow
    comes back with the same version — whether it is re-snapshot at all is
    :mod:`gebra.snapshot`'s idempotency policy, and whether it is written under a fresh label
    is the caller's. So does a pure format migration (:func:`format_migration` with an empty
    residual): no V.S.F.E counter moves, and the store writes the migrated snapshot under
    :func:`~gebra.versioning.models.migration_label` of this version.

    Raises:
        CanonicalizationError: as for :func:`changed_components`.
        ValueError: as for :func:`changed_components`.
        VersionFormatError: with reason ``TOO_LONG`` if the bumped label could no longer be
            a snapshot's file name.
    """
    return current.bump(*changed_components(before, after))
