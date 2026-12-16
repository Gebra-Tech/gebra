"""The Mermaid emitter — DIAGRAM-STYLE-GUIDE §1–§3 and §5, assembled in one pass.

PD-034 (CLI-D2, ratified) fixes the strategy this module implements: the diagram is emitted
**directly from the ``WorkflowIR``** — no ``get_graph()``, no ``draw_mermaid()``, nothing
from the substrate anywhere on this path. The drawn graph is the sentinel-augmented,
label-expanded multigraph of :func:`gebra.verify.graph.build_graph_model`, with unresolved
references carried as dashed phantom vertices (guide §3.1–§3.2) — the same §2.4 expansion
every graph-algorithm consumer applies, so the picture and the findings painted onto it
speak one vocabulary.

The emitter draws; it decides nothing. It runs none of the model's analyses. A
``dynamic``-bearing document (ir 1.1 — DEC-28) draws like any other since CLI-11 (PD-060):
the headless ``dynamic`` edge — a router's or, since DEC-45, a node's — is **carried on its
source**, exactly as PD-059 D1 carries it in the
topology diff — a ``[Dn]`` marker on the source vertex and a rendered dispatch note (guide
§3.3) — because an arrow needs a head and any head here would name a vertex the document
declares nowhere, not even as a reference (the guide's §3.2 draws *declared* references and
nothing else; DEC-26 §3 closed the same class one surface over, for report evidence), and
would imply the target set DEC-28's kind exists to deny. No consumer in
this package declines the document now, and none imports the 1.0-vocabulary decline helper
``gebra.ir`` still exports for consumers outside it.

**Subgraph levels and barriers (ir 1.2 — DEC-39, DEC-40; guide §3.5–§3.6, CLI-13).** Every
level of the document is drawn: the levels are :func:`gebra.verify.graph.document_levels`'
(the order every validator evaluates them in), each is its own
:func:`~gebra.verify.graph.build_graph_model` with its own START and END, and a carrier stays
one vertex of its own level while its children are drawn inside a cluster it owns — nested for
deeper levels, with no connector between the carrier and its cluster and no edge between two
levels, because the document states none (DEC-39 §3.1). A node's ``barriers`` groups are carried
on the node — a ``[Bn]`` marker and a rendered barrier note — and its edges stay the ordinary
``normal`` arrows it always drew: no hyperedge, no vertex absent from the document (DEC-40
§3.3; DEC-26). A document of one level — every 1.0 and 1.1 document — draws exactly the bytes it
drew before.

Nothing here imports langgraph, executes anything, or opens a socket (WA-07).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Final

from gebra.display.overlay import Overlay, VertexKey, build_overlay, check_pairing
from gebra.ir import DynamicEdge, WorkflowIR, graph_version
from gebra.verify.base import Severity, to_display
from gebra.verify.graph import (
    END_VERTEX,
    START_VERTEX,
    GraphModel,
    LevelDocument,
    build_graph_model,
    document_levels,
)
from gebra.verify.run import RunReport

__all__ = ["mermaid_label", "mermaid_vertex_id", "render_mermaid"]

#: The one drawing header of guide §1.1.
_HEADER: Final = "flowchart TD"

#: The §5 class declarations, in their fixed emission order; only used classes are emitted.
_CLASS_DEFS: Final[tuple[tuple[str, str], ...]] = (
    ("gebra_fatal", "fill:#dc2626,stroke:#7f1d1d,color:#ffffff"),
    ("gebra_error", "fill:#fecaca,stroke:#dc2626,color:#7f1d1d"),
    ("gebra_warning", "fill:#fef3c7,stroke:#d97706,color:#78350f"),
    ("gebra_sentinel", "fill:#f3f4f6,stroke:#374151,color:#111827"),
    ("gebra_unresolved", "fill:#f9fafb,stroke:#6b7280,stroke-dasharray: 4 3,color:#374151"),
    ("gebra_info", "fill:#f3f4f6,stroke:#6b7280,color:#111827"),
)

#: Severity → node class name (§5).
_SEVERITY_CLASS: Final[dict[Severity, str]] = {
    "fatal": "gebra_fatal",
    "error": "gebra_error",
    "warning": "gebra_warning",
}

#: Severity → link paint (§5).
_LINK_STYLE: Final[dict[Severity, str]] = {
    "fatal": "stroke:#7f1d1d,stroke-width:3px",
    "error": "stroke:#dc2626,stroke-width:2px",
    "warning": "stroke:#d97706,stroke-width:2px",
}

_KEEP: Final = frozenset("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789")


def _escape(text: str) -> str:
    """Guide §2.1's escape: ``[A-Za-z0-9]`` kept, every other character ``_`` + hex per byte.

    Every ``_`` in the result is followed by two lowercase hex digits, so the result never
    contains ``__`` and never ends in ``_`` — which is what lets the level-qualified ids of
    guide §2.2 join two escapes with ``__`` and stay injective.
    """
    escaped: list[str] = []
    for char in text:
        if char in _KEEP:
            escaped.append(char)
        else:
            escaped.extend(f"_{byte:02x}" for byte in char.encode("utf-8"))
    return "".join(escaped)


def mermaid_vertex_id(vertex: str) -> str:
    """The Mermaid id of a model vertex — guide §2.1's deterministic, injective mapping.

    Sentinels take the fixed ids ``START``/``END``; every other vertex is ``n_`` + its
    escape: characters in ``[A-Za-z0-9]`` kept, every other character replaced by ``_``
    plus two lowercase hex digits per UTF-8 byte (so ``_`` itself becomes ``_5f``, and the
    escape is prefix-free, hence injective).

    This is the mapping of a document's **top level** and of every declared node at any level
    (node ids are unique over the whole document — DEC-39 §3.2). A child level's own START and
    END, and a carried reference in a document of more than one level, take the
    level-qualified ids of guide §2.2 instead.
    """
    if vertex == START_VERTEX:
        return "START"
    if vertex == END_VERTEX:
        return "END"
    return "n_" + _escape(vertex)


def mermaid_label(text: str) -> str:
    """``text`` under the guide §2.4 escape rules, ready to sit inside a quoted label.

    Exactly five rules, each to a Mermaid decimal entity: ``#`` → ``#35;``, ``"`` →
    ``#34;``, ``<`` → ``#60;``, ``>`` → ``#62;``, and control characters → ``#<dec>;``.
    Everything else — non-ASCII included — is kept verbatim.
    """
    escaped: list[str] = []
    for char in text:
        if char in {"#", '"', "<", ">"} or ord(char) < 0x20 or ord(char) == 0x7F:
            escaped.append(f"#{ord(char)};")
        else:
            escaped.append(char)
    return "".join(escaped)


@dataclass(frozen=True)
class _DrawnLevel:
    """One level of the drawing — guide §3.5.

    Attributes:
        position: The level's place in :func:`~gebra.verify.graph.document_levels`' order —
            ``0`` for the top level. Overlay paints are keyed by it (guide §4.4).
        carrier: The id of the node whose ``subgraph`` this level is; ``None`` at the top.
        parent: The enclosing level's position; ``None`` at the top.
        document: The level's own members.
        model: The level's own drawn multigraph (its own START and END).
        qualified: Whether carried references take level-qualified ids — true in every
            document of more than one level (guide §2.2), so that no two levels' vertices can
            meet on one Mermaid id.
    """

    position: int
    carrier: str | None
    parent: int | None
    document: LevelDocument
    model: GraphModel
    qualified: bool

    def vertex_id(self, vertex: str) -> str:
        """The Mermaid id of one of this level's vertices (guide §2.1–§2.2)."""
        if self.carrier is not None and vertex in (START_VERTEX, END_VERTEX):
            prefix = "s_" if vertex == START_VERTEX else "e_"
            return prefix + _escape(self.carrier)
        if self.qualified and vertex in self.model.carried:
            key = "" if self.carrier is None else _escape(self.carrier)
            return f"r_{key}__{_escape(vertex)}"
        return mermaid_vertex_id(vertex)

    @property
    def cluster_id(self) -> str:
        """``c_`` + the carrier's escape — the id of the cluster this level is drawn in."""
        assert self.carrier is not None
        return "c_" + _escape(self.carrier)


def _drawn_levels(ir: WorkflowIR) -> tuple[_DrawnLevel, ...]:
    """Every level, in evaluation order, each with its own model (guide §3.5)."""
    levels = document_levels(ir)
    qualified = len(levels) > 1
    position_of: dict[int, int] = {}
    drawn: list[_DrawnLevel] = []
    for position, level in enumerate(levels):
        position_of[id(level.document)] = position
        parent = position_of[id(level.enclosing[-1])] if level.enclosing else None
        drawn.append(
            _DrawnLevel(
                position=position,
                carrier=level.carrier,
                parent=parent,
                document=level.document,
                model=build_graph_model(level.document, carry_unresolved_references=True),
                qualified=qualified,
            )
        )
    return tuple(drawn)


@dataclass(frozen=True)
class _DispatchNote:
    """One rendered dispatch note — guide §3.3's form for a headless ``dynamic`` edge.

    A ``dynamic`` edge contributes no member to $G$ (its targets are Runtime-only —
    PROPERTY-CATALOG-SPEC §0.3) and so none to the drawn multigraph, which is that model plus
    §3.2's carried references. There is therefore no arrow to draw and no head to invent: the
    fact is carried on the edge's *source* instead, as this note and the ``[Dn]`` marker its
    :attr:`marker` puts on that source's label.

    Attributes:
        index: The note number, ``1``-based, in the order the sources first appear in
            ``ir.edges`` — levels in evaluation order (guide §3.5).
        source: The ``from`` string the document declares, byte-for-byte — the same text the
            source's own label carries when it is drawn.
        routers: How many ``dynamic`` edges this source declares (two hintless routers on one
            node are two, as two parallel static edges are two arrows; a node's own unread
            routing declaration is one — DEC-45).
        marked: Whether a vertex of the drawing carries this note's marker. False when the
            model resolved the source to nothing and did not carry it — a reserved-segment
            spelling, which (m5) never materializes (guide §3.1). Deliberately *not* "the
            source is drawn": for a ``from`` spelling ``__start__`` a stadium labelled START
            is on the picture, and it is the sentinel, not this reference.
        level: The position of the level whose ``edges[]`` declares the edge (``0`` for the
            top level — guide §3.5).
    """

    index: int
    source: str
    routers: int
    marked: bool
    level: int = 0

    @property
    def marker(self) -> str:
        """``D1`` — the label marker, in the same bracket block the ``[Fn]`` markers ride."""
        return f"D{self.index}"

    @property
    def text(self) -> str:
        """The note's one line (guide §3.3), unescaped — the assembly applies §2.4."""
        routers = "1 dynamic edge" if self.routers == 1 else f"{self.routers} dynamic edges"
        line = (
            f"{self.marker} dynamic dispatch - {self.source}: {routers}, targets not "
            "statically known, so no arrow is drawn"
        )
        if not self.marked:
            line += " - no vertex carries this marker"
        return line


def _dispatch_notes(levels: tuple[_DrawnLevel, ...]) -> tuple[_DispatchNote, ...]:
    """One note per source declaring a ``dynamic`` edge, in first-authored order (§3.3).

    Grouped per source rather than per edge because the drawn form is an annotation on a
    vertex: two ``dynamic`` edges from one node mark that node once and are counted on its one
    note. Per level, levels in evaluation order (§3.5): a ``from`` string is a reference of its
    own level, so one spelling at two levels is two sources.

    Markability is the **drawing's** own membership question — is this ``from`` string a
    declared node or a carried reference of its level (§3.2's two markable vertex classes)? —
    and is asked that way rather than through
    :attr:`~gebra.verify.graph.GraphModel.dynamic_sources`, which answers §0.3's *participation*
    question. The two sets coincide on these sources today, by the builder's own construction,
    and a reserved-segment spelling is outside both: it is never a node id (IR-SPEC §5.1) and
    never carried, so (m5) leaves no vertex to mark.
    """
    notes: list[_DispatchNote] = []
    for level in levels:
        routers: dict[str, int] = {}
        for edge in level.document.edges:
            if isinstance(edge, DynamicEdge):
                routers[edge.from_] = routers.get(edge.from_, 0) + 1
        markable = level.model.node_ids | level.model.carried
        base = len(notes)
        notes.extend(
            _DispatchNote(
                index=base + offset,
                level=level.position,
                source=source,
                routers=count,
                marked=source in markable,
            )
            for offset, (source, count) in enumerate(routers.items(), start=1)
        )
    return tuple(notes)


@dataclass(frozen=True)
class _BarrierNote:
    """One rendered barrier note — guide §3.6's form for a node's ``barriers`` member.

    DEC-40 §3.3: each group is one ``waiting_edges`` all-of group whose target is this node;
    the group is node metadata, not a member of $E$, and the edges into the node stay the
    ordinary ``normal`` ones, one per distinct member. So nothing is added to the picture's
    edges — no hyperedge, no junction vertex — and the groups are carried on the target, as
    the ``[Bn]`` marker :attr:`marker` puts on its label and this note's line.

    Attributes:
        index: The note number, ``1``-based, in ``nodes[]`` order, levels in evaluation order.
        level: The position of the target's level.
        target: The target node's id, byte-for-byte.
        groups: The groups in document order, each its members in document order.
    """

    index: int
    level: int
    target: str
    groups: tuple[tuple[str, ...], ...]

    @property
    def marker(self) -> str:
        """``B1`` — the label marker, after any ``Dn`` and before the ``[Fn]`` markers."""
        return f"B{self.index}"

    @property
    def text(self) -> str:
        """The note's one line (guide §3.6), unescaped — the assembly applies §2.4."""
        count = "1 group" if len(self.groups) == 1 else f"{len(self.groups)} groups"
        groups = " ".join(f"({', '.join(group)})" for group in self.groups)
        return (
            f"{self.marker} all-of barrier - {self.target}: {count} {groups} - each member's "
            "normal edge into the node is drawn as its own arrow, and the document does not "
            "state whether the node waits on a group alone"
        )


def _barrier_notes(levels: tuple[_DrawnLevel, ...]) -> tuple[_BarrierNote, ...]:
    """One note per node carrying a non-empty ``barriers`` member (guide §3.6).

    The groups are read through the unbound ``tuple`` methods, as the IR module's own 1.2 reads
    are (:mod:`gebra.ir.models`' WA-07 note): a document built by ``model_copy(update=...)`` can
    hold a ``tuple`` subclass there, and its own ``__bool__``/``__len__``/``__iter__`` are never
    run here.
    """
    notes: list[_BarrierNote] = []
    for level in levels:
        for node in level.document.nodes:
            barriers = node.barriers
            if barriers is None or tuple.__len__(barriers) == 0:
                continue
            notes.append(
                _BarrierNote(
                    index=len(notes) + 1,
                    level=level.position,
                    target=node.id,
                    groups=tuple(
                        tuple(tuple.__iter__(group)) for group in tuple.__iter__(barriers)
                    ),
                )
            )
    return tuple(notes)


def _vertex_order(level: _DrawnLevel) -> tuple[str, ...]:
    """Guide §3.2's definition order: START, declared nodes as authored, phantoms, END."""
    model = level.model
    carried_in_order: list[str] = []
    seen: set[str] = set()
    for record in model.unresolved:
        reference = record.reference
        if reference in model.carried and reference not in seen:
            carried_in_order.append(reference)
            seen.add(reference)
    return (
        START_VERTEX,
        *(node.id for node in level.document.nodes),
        *carried_in_order,
        END_VERTEX,
    )


def _marker_suffix(markers: tuple[str, ...]) -> str:
    """`` [F1 F3]`` — the guide §4.4 marker block, or the empty string."""
    return f" [{' '.join(markers)}]" if markers else ""


def _node_line(level: _DrawnLevel, vertex: str, markers: tuple[str, ...], indent: str) -> str:
    """One node definition line, marker suffix included (guide §3.2, §3.3, §3.6, §4.4).

    The marker families share one bracket block — §3.3's dispatch marker, then §3.6's barrier
    marker, then the §4 finding markers — ``plan [D1 B1 F2]``, so a reader meets the
    definition's facts before the overlay's.
    """
    diagram_id = level.vertex_id(vertex)
    label = mermaid_label(to_display(vertex) + _marker_suffix(markers))
    if vertex in (START_VERTEX, END_VERTEX):
        return f'{indent}{diagram_id}(["{label}"])'
    return f'{indent}{diagram_id}["{label}"]'


def _edge_line(tail: str, head: str, kind: str, label: str | None) -> str:
    """One edge line in the guide §3.3 arrow vocabulary, over two drawn ids."""
    arrow = "-.->" if kind == "send" else "-->"
    if label is None:
        return f"  {tail} {arrow} {head}"
    return f'  {tail} {arrow}|"{mermaid_label(label)}"| {head}'


def render_mermaid(
    ir: WorkflowIR, *, report: RunReport | None = None, source: str | None = None
) -> str:
    """The subject's topology as Mermaid text, per DIAGRAM-STYLE-GUIDE.

    Args:
        ir: The workflow definition to draw — every level of it (guide §3.5).
        report: A run report whose findings are painted onto the drawing (guide §4). It
            must be a report **about this IR**: the §4.1 pairing checks run first.
        source: The CLI-SPEC §2.1 subject label for the header comment, when the caller
            has one.

    Returns:
        The complete artifact, every line ``\\n``-terminated (guide §1.4).

    Raises:
        gebra.ir.CanonicalizationError: on the overlay path only, when the displayed IR
            has no §6 digest for the §4.1 provenance check to compare.
        gebra.display.OverlayPairingError: when ``report`` fails the §4.1 pairing checks.
    """
    levels = _drawn_levels(ir)
    notes = _dispatch_notes(levels)
    barriers = _barrier_notes(levels)
    topology_markers: dict[VertexKey, list[str]] = {}
    for note in notes:
        if note.marked:
            topology_markers.setdefault((note.level, note.source), []).append(note.marker)
    for barrier in barriers:
        topology_markers.setdefault((barrier.level, barrier.target), []).append(barrier.marker)
    overlay: Overlay | None = None
    if report is not None:
        digest = graph_version(ir)
        check_pairing(digest, report)
        overlay = build_overlay(tuple(level.model for level in levels), report, digest=digest)

    lines: list[str] = [
        "%% gebra display: workflow definition as Mermaid (DIAGRAM-STYLE-GUIDE)",
    ]
    if source is not None:
        lines.append(f"%% subject: {source}")
    lines.append(f"%% ir_version: {ir.ir_version}")
    if overlay is not None:
        lines.extend(overlay.header_lines)
    lines.append(_HEADER)

    children: dict[int, list[_DrawnLevel]] = {}
    for level in levels:
        if level.parent is not None:
            children.setdefault(level.parent, []).append(level)
    defined: list[tuple[_DrawnLevel, str]] = []

    def emit_level(level: _DrawnLevel, indent: str) -> None:
        for vertex in _vertex_order(level):
            key = (level.position, vertex)
            markers = list(topology_markers.get(key, ()))
            if overlay is not None:
                markers.extend(overlay.vertex_markers.get(key, ()))
            lines.append(_node_line(level, vertex, tuple(markers), indent))
            defined.append((level, vertex))
        for child in children.get(level.position, ()):
            assert child.carrier is not None
            title = mermaid_label(f"{child.carrier} subgraph")
            lines.append(f'{indent}subgraph {child.cluster_id}["{title}"]')
            emit_level(child, indent + "  ")
            lines.append(f"{indent}end")

    lines.append("")
    emit_level(levels[0], "  ")

    edge_lines: list[str] = []
    for level in levels:
        for edge in level.model.edges:
            index = len(edge_lines)
            markers = overlay.link_markers.get(index, ()) if overlay is not None else ()
            suffix = _marker_suffix(tuple(markers))
            label: str | None
            if edge.label is not None:
                label = edge.label + suffix
            elif suffix:
                label = suffix.lstrip(" ")
            else:
                label = None
            tail, head = level.vertex_id(edge.source), level.vertex_id(edge.target)
            edge_lines.append(_edge_line(tail, head, edge.kind, label))
    if edge_lines:
        lines.append("")
        lines.extend(edge_lines)

    if notes:
        lines.append("")
        lines.append('  subgraph gebra_dynamic["gebra dynamic dispatch"]')
        lines.extend(f'    d_{note.index}["{mermaid_label(note.text)}"]' for note in notes)
        lines.append("  end")

    if barriers:
        lines.append("")
        lines.append('  subgraph gebra_barriers["gebra barrier groups"]')
        lines.extend(f'    b_{note.index}["{mermaid_label(note.text)}"]' for note in barriers)
        lines.append("  end")

    if overlay is not None:
        lines.append("")
        lines.append('  subgraph gebra_findings["gebra findings overlay"]')
        for entry in overlay.legend:
            label_text = mermaid_label(entry.text)
            lines.append(f'    f_{entry.index}["{label_text}"]')
        lines.append("  end")

    lines.append("")
    lines.extend(_style_lines(defined, notes, barriers, overlay))
    return "\n".join(lines) + "\n"


def _style_lines(
    defined: list[tuple[_DrawnLevel, str]],
    notes: tuple[_DispatchNote, ...],
    barriers: tuple[_BarrierNote, ...],
    overlay: Overlay | None,
) -> list[str]:
    """The guide §5 style block: used classDefs, class assignments, linkStyle paints.

    Class members are listed in definition order — the order the node definitions block
    (clusters included) defines them in.
    """
    members: dict[str, list[str]] = {}
    sentinels = [
        level.vertex_id(vertex) for level, vertex in defined if vertex in (START_VERTEX, END_VERTEX)
    ]
    members["gebra_sentinel"] = sentinels
    carried = [
        level.vertex_id(vertex) for level, vertex in defined if vertex in level.model.carried
    ]
    if carried:
        members["gebra_unresolved"] = carried
    if notes:
        # Chrome, like the §4.3 statement entry: a dispatch note states a fact about the
        # definition and grades nothing. The source vertex itself takes no class here — the
        # node-fill channel stays §4.4's severity channel (§3.3).
        members.setdefault("gebra_info", []).extend(f"d_{note.index}" for note in notes)
    if barriers:
        # Chrome too, and for the same reason the target takes no class (§3.6).
        members.setdefault("gebra_info", []).extend(f"b_{note.index}" for note in barriers)
    if overlay is not None:
        for level, vertex in defined:
            severity = overlay.vertex_severity.get((level.position, vertex))
            if severity is not None:
                members.setdefault(_SEVERITY_CLASS[severity], []).append(level.vertex_id(vertex))
        for entry in overlay.legend:
            name = _SEVERITY_CLASS[entry.severity] if entry.severity is not None else "gebra_info"
            members.setdefault(name, []).append(f"f_{entry.index}")

    lines = [
        f"  classDef {name} {declarations}" for name, declarations in _CLASS_DEFS if name in members
    ]
    lines.extend(
        f"  class {','.join(ids)} {name}" for name, _ in _CLASS_DEFS if (ids := members.get(name))
    )
    if overlay is not None:
        lines.extend(
            f"  linkStyle {index} {_LINK_STYLE[overlay.link_severity[index]]}"
            for index in sorted(overlay.link_severity)
        )
    return lines
