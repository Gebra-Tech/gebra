"""The extraction-disclosure vocabulary — beside the warnings taxonomy, never inside it.

Normative authority: INTROSPECTION-SPEC §8, "Extraction disclosures" (ratified — DEC-36,
2026-10-28), for the record and its order; §3 row (iv) and §4.1 for the one record this build
emits; DEC-19 Ruling 1 as DEC-36 §3.7 amends it; IR-SPEC §4.1's ``disclosures`` row and the
ledger's §6 comparator for what "node-id order" means.

**What a disclosure is.** §8: a structured record "of a fact about what a *complete,
conforming* document does not contain". It is **not a warning**: it is not a row of the §8
warning table, so it is no :class:`~gebra.extraction.warnings.ExtractionWarningCode` and cannot
become one; it does not count against the warning-free strict-mode bar; it moves no exit code
and no strict flag promotes it (PROPERTY-CATALOG-SPEC §0.6 item 8: a note is never a finding).
It is not silently droppable either, which is why it rides the value ``gebra.extract()``
returns — :attr:`~gebra.extraction.envelope.ExtractionEnvelope.disclosures`, after the
warnings, outside hash scope, where nothing can carry it into a ``graph_version``.

**The vocabulary is closed** and grows only by an R-06 decision record. DEC-36 admits two
codes and DEC-40 a third, and each joins :class:`ExtractionDisclosureCode` with the change that
emits it; this build emits DEC-36's two — ``subgraph-read-as-one-node`` (EX-20) and
``recursion-limit-bound-without-justification`` (EX-19).

**One record per level, node and code, in the §8 order** — graph-scoped records first, the top
level's before each expanded child level's and those in the node-id order of their carriers, then
node-scoped ones in node-id order; within one level or one node, by code (DEC-48 §3.2). A
graph-scoped record is a child level's where its ``detail`` names one in ``level`` (§8, "A record
about a child level"); a node-scoped one stands at the level its node's path locates. Node-id order
is the ledger §6 comparator, UTF-16 code units — the order of ``nodes[]`` in canonical form
(IR-SPEC §6.2), which is not Python's string order wherever an id mixes characters beyond U+FFFF
with ones in U+E000–U+FFFF. :func:`disclosure_order` is that key, and the envelope refuses a
sequence that is not strictly increasing under it, so the order holds by construction rather than
by each emitter's care.

**Structured, never a bare string** (§8): a record carries ``code``, a display-only
``message``, an optional ``node`` and a JSON-shaped ``detail``, held to the same reportable-data
discipline a warning's ``detail`` is. :data:`DISCLOSURE_RULES` is the §8 table's "what it
carries" column in the form the model validator checks.

**The subgraph record, and why its set is a lower bound.** A compiled graph mounted directly as a
node is expanded where it can be (:mod:`gebra.extraction.children`; DEC-39), and a node whose
subgraph this document does *not* carry is disclosed: a direct mount left unexpanded with the
reason it was (:class:`UnexpandedReason`), and a subgraph only the compiled level's discovery found
in the form 1.0/1.1 output gave every such node (DEC-36 §3.7), which carries no reason. Two reads
find such a node, and the disclosed set is what is left unexpanded of their
union: the §3 direct-mount read — a node whose bound object is a ``langgraph.pregel.Pregel``
instance — and §4.1's ``get_subgraphs()``, which also reaches a subgraph a node holds through a
sequence, a lambda's ``deps`` or a closure, and which skips any subgraph compiled with
``checkpointer=False``. Where INTROSPECTION-SPEC §1 rule 3's order withholds that getter — from
a foreign object, or from a level whose nodes' ``subgraphs`` hold a graph that is not a
stock-substrate object — §4.1's discovery is the order's own read of each node's ``subgraphs``
instead, made only at a level whose type is ``Pregel`` or ``CompiledStateGraph`` itself and
whose instance dictionary, nodes and their ``subgraphs`` it can read in LangGraph's shapes, and
named ``node-subgraphs`` in the record, never as the getter (ratified — DEC-44 §3.1); at any
other level — a user subclass among them — neither read runs.
So the set is a **lower bound, never a census**: a subgraph compiled with
``checkpointer=False`` and reached only from inside a node body is seen by neither read, on the
compiled-only path every ``checkpointer=False`` child is invisible, and wherever
``get_subgraphs()`` was not read — an uncompiled builder offers none — so is every subgraph that
is not itself a node's bound object. Every record carries the ruled lower-bound sentence and the
reads its extraction ran; a record made without the getter also says, in its message, what that
leaves unseen.

**The binding record.** A compiled graph can bind a limit with ``with_config(recursion_limit=…)``,
and that binding is never a declaration: it carries no justification, so it fills no part of
``runtime.recursion_limit`` (ANNOTATION-API-SPEC §1a, §3; INTROSPECTION-SPEC §4.1). Beside a
declaration it corroborates or conflicts; with no declaration on either surface it is disclosed —
one graph-scoped ``recursion-limit-bound-without-justification`` record carrying the bound value,
the two surfaces that declare the slot, and that no witness is read from the binding alone
(DEC-36 §3.3, §3.6). There is one per level: an expanded child's binding that its own builder does
not declare is that level's, naming it and the one surface that declares a child level's slot
(DEC-48 §3.2, §3.3). Not warned, because binding a limit is ordinary substrate use rather than a
defect. It is disjoint from P-02's ``recursion-limit-without-justification`` note: that note is
about a slot that is *present* with an empty justification, a document the ruled surfaces never
produce, and this record fires only when the slot is *absent*.

Nothing here imports langgraph, reads a workflow object, opens a socket, or executes anything
(WA-07). The reads that find a subgraph live with the paths that own them — the direct-mount read
in :mod:`gebra.extraction.builder`, ``get_subgraphs()`` in :mod:`gebra.extraction.compiled` — and
hand this module node ids; the binding read lives in :mod:`gebra.extraction.runtime` and hands
this module a number.
"""

from __future__ import annotations

from collections.abc import Collection, Iterable, Mapping
from dataclasses import dataclass
from enum import Enum
from typing import Any, Final

from pydantic import Field, field_validator, model_validator

from gebra.extraction.base import ExtractionModel
from gebra.extraction.warnings import _reportable
from gebra.ir.identity import NodeIdStr, validate_node_id

__all__ = [
    "DISCLOSURE_RULES",
    "DisclosureRule",
    "ExtractionDisclosure",
    "ExtractionDisclosureCode",
    "UnexpandedMount",
    "UnexpandedReason",
    "disclosure_rule",
    "unexpanded_mount_disclosures",
]


class ExtractionDisclosureCode(str, Enum):
    """The closed disclosure vocabulary ``gebra.extract()`` emits (INTROSPECTION §8; DEC-36).

    A second enumeration rather than members of
    :class:`~gebra.extraction.warnings.ExtractionWarningCode`, because DEC-36 §3.6 rules the
    disclosure "beside the §8 warning taxonomy, and deliberately outside it": a code here can
    never be read as a warning, and the warning vocabulary keeps its ten codes. Adding a code is
    a decision record, not a code change.
    """

    SUBGRAPH_READ_AS_ONE_NODE = "subgraph-read-as-one-node"
    RECURSION_LIMIT_BOUND_WITHOUT_JUSTIFICATION = "recursion-limit-bound-without-justification"


class UnexpandedReason(str, Enum):
    """Why a mounted graph was left unexpanded — the ``reason`` its record carries (§4.1, §8).

    The four codes the direct-mount read's expansion ends in. §4.1's list is closed at six; the
    other two are the compiled-level discovery's, and the records it makes carry no reason in
    this build.
    """

    NO_BUILDER = "no-builder"
    """The mounted object's instance dictionary holds no ``StateGraph`` builder to read."""

    RE_ENTERED = "re-entered"
    """Its builder is already being read, at an enclosing level of this document (§2)."""

    CHECKPOINTER_UNREADABLE = "checkpointer-unreadable"
    """The read of its ``checkpointer`` found no value (DEC-48 §3.1)."""

    CHILD_REFUSED = "child-refused"
    """Its own reading refused at the §3 boundary (DEC-39 §3.4)."""


@dataclass(frozen=True)
class DisclosureRule:
    """What one disclosure row requires of the records that carry its code.

    The §8 table's "what it carries" column in the form the model validator can check — the
    shape :class:`~gebra.extraction.warnings.WarningRule` gives the warning rows, and like it no
    stricter than the row states.

    Attributes:
        origin: The table row and the decision record it reads, cited so the requirement is
            traceable.
        carries: The row's "what it carries" column, condensed.
        node_required: The row names a node id: the record is node-scoped.
        detail_required: The ``detail`` members the row names, under the keys the emitter
            writes them with.
    """

    origin: str
    carries: str
    node_required: bool = False
    detail_required: frozenset[str] = frozenset()


#: The two rows this build emits, with the requirement the ruling states for each. The subgraph
#: row has two forms, and :class:`ExtractionDisclosure` holds a record to one of them: the
#: ``reason`` a mount was left unexpanded (DEC-39 §3.4), or, for a subgraph only the compiled
#: level's discovery found, the pointer DEC-36 §3.6 gave 1.0/1.1 output. The binding row is
#: graph-scoped, so it names no node — an expanded child's names its level, in ``detail``.
DISCLOSURE_RULES: Final[Mapping[ExtractionDisclosureCode, DisclosureRule]] = {
    ExtractionDisclosureCode.SUBGRAPH_READ_AS_ONE_NODE: DisclosureRule(
        origin="INTROSPECTION §8 (§3 row (iv), §4.1); DEC-19 Ruling 1 as amended by DEC-36",
        carries=(
            "the node id; which read(s) saw it; the reason it was left unexpanded, or that child "
            "expansion is the named ir 1.x feature; that its interior was not read under this "
            "node; that the disclosed set is a lower bound, never a census"
        ),
        node_required=True,
        detail_required=frozenset({"seen_by", "interior_not_read", "lower_bound"}),
    ),
    ExtractionDisclosureCode.RECURSION_LIMIT_BOUND_WITHOUT_JUSTIFICATION: DisclosureRule(
        origin="INTROSPECTION §8 (§4.1); ANNOTATION §3; DEC-36 §3.3, §3.6; DEC-48 §3.2, §3.3",
        carries=(
            "the bound value; the surfaces that declare the slot at that level; at a child level, "
            "the level; that no witness is read from the binding alone"
        ),
        detail_required=frozenset({"bound_value", "declaration_surfaces", "witness"}),
    ),
}


def disclosure_rule(code: ExtractionDisclosureCode) -> DisclosureRule:
    """The registry rule for ``code``. Total over the enum, so it never returns ``None``."""
    return DISCLOSURE_RULES[code]


class ExtractionDisclosure(ExtractionModel):
    """One structured disclosure record, riding the provenance envelope (INTROSPECTION §8).

    Attributes:
        code: The disclosure code — the whole vocabulary is :class:`ExtractionDisclosureCode`.
        message: The disclosure in words, within the wording §8 rules for its code.
            **Display-only**: every fact a consumer branches on lives in the fields below,
            never in this string.
        node: The node id the disclosure is about, in the escaped IR-SPEC §5 form, or ``None``
            for a graph-scoped one. Required for the codes whose row names a node id.
        detail: The rest of the row's "what it carries" column, as JSON data — checked the way
            a warning's ``detail`` is, and required to hold the members the code's
            :class:`DisclosureRule` names. For ``subgraph-read-as-one-node``: ``seen_by`` (the
            reads that saw this node — ``direct-mount``, and ``get-subgraphs`` or, where
            INTROSPECTION-SPEC §1 rule 3's order withholds that getter at a level whose type is
            ``Pregel`` or ``CompiledStateGraph`` itself and whose instance dictionary, nodes and
            their ``subgraphs`` the order can read, ``node-subgraphs``),
            ``reads_performed`` (the reads this extraction ran, which is what the lower bound
            rests on), ``interior_not_read`` (the child's ``nodes``, ``edges``, ``entry``,
            ``finish`` and ``state``), ``lower_bound`` (the ruled sentence that the set of such
            nodes is a lower bound, not a census) and one of two: ``reason``, one of
            ``no-builder``, ``re-entered``, ``checkpointer-unreadable`` and ``child-refused`` —
            with, for ``re-entered``, ``enclosing_carrier`` (the carrier of the level whose
            builder was re-entered, ``None`` for the top level) and, for ``child-refused``,
            ``child_reason`` and ``child_message`` (the refusal's own code and message) and
            ``construct`` (the full path it stands at) — or
            ``child_expansion`` (that child expansion is the named ir 1.x feature of DEC-19's
            design register, not performed in ``ir_version`` 1.0/1.1 output). For
            ``recursion-limit-bound-without-justification``: ``bound_value``,
            ``declaration_surfaces`` (the surfaces that declare the slot at that level) and
            ``witness`` (that none is read from the binding alone) — with, where the level is an
            expanded child's, ``level``, the id of the node that mounts it.
    """

    code: ExtractionDisclosureCode
    message: str = Field(min_length=1)
    node: NodeIdStr | None = None
    detail: dict[str, Any] = Field(default_factory=dict)

    @field_validator("detail", mode="before")
    @classmethod
    def _detail_is_reportable_data(cls, detail: object) -> object:
        """Refuse what a report could not carry, and give sequences one representation."""
        if not isinstance(detail, dict):
            return detail  # not a mapping: let strict validation report it
        return {
            key: _reportable(value, path=f"detail[{key!r}]", depth=0, record="disclosure")
            for key, value in detail.items()
        }

    @model_validator(mode="after")
    def _carries_what_its_row_names(self) -> ExtractionDisclosure:
        """Hold the record to :data:`DISCLOSURE_RULES` — the table's own "carries" column."""
        rule = disclosure_rule(self.code)
        if rule.node_required and self.node is None:
            raise ValueError(
                f"{self.code.value!r} names a node id ({rule.origin}); this record has none"
            )
        missing = sorted(rule.detail_required.difference(self.detail))
        if missing:
            raise ValueError(
                f"{self.code.value!r} carries {sorted(rule.detail_required)} in its detail "
                f"({rule.origin}); this record lacks {missing}"
            )
        if self.code is ExtractionDisclosureCode.SUBGRAPH_READ_AS_ONE_NODE:
            _require_one_subgraph_form(self.detail)
        if self.node is None and "level" in self.detail:
            _require_a_carrier(self.detail["level"])
        return self


#: What a subgraph record carries beside the one ``reason`` (§4.1, §8).
_REASON_CARRIES: Final[Mapping[str, frozenset[str]]] = {
    UnexpandedReason.NO_BUILDER.value: frozenset(),
    UnexpandedReason.RE_ENTERED.value: frozenset({"enclosing_carrier"}),
    UnexpandedReason.CHECKPOINTER_UNREADABLE.value: frozenset(),
    UnexpandedReason.CHILD_REFUSED.value: frozenset({"child_reason", "child_message", "construct"}),
}


def _require_one_subgraph_form(detail: Mapping[str, Any]) -> None:
    """Refuse a subgraph record that is not in exactly one of its row's two forms (§8).

    Raises:
        ValueError: if it carries both ``reason`` and ``child_expansion``, or neither, or a
            ``reason`` that is no :class:`UnexpandedReason` code, or lacks what that reason's
            record carries beside it.
    """
    if ("reason" in detail) == ("child_expansion" in detail):
        raise ValueError(
            "'subgraph-read-as-one-node' carries in its detail either the 'reason' a mount was "
            "left unexpanded or, in 1.0/1.1 output's form, 'child_expansion' "
            "(INTROSPECTION-SPEC §8); this record carries "
            f"{'both' if 'reason' in detail else 'neither'}"
        )
    if "reason" not in detail:
        return
    reason = detail["reason"]
    if not isinstance(reason, str) or reason not in _REASON_CARRIES:
        raise ValueError(
            f"{reason!r} is no reason a mount is left unexpanded for in this build; those are "
            f"{sorted(_REASON_CARRIES)}, four of the six codes of INTROSPECTION-SPEC §4.1"
        )
    missing = sorted(_REASON_CARRIES[reason] - set(detail))
    if missing:
        raise ValueError(
            f"a mount left unexpanded as {reason!r} carries {sorted(_REASON_CARRIES[reason])} in "
            f"its detail (INTROSPECTION-SPEC §8); this record lacks {missing}"
        )


def _require_a_carrier(level: object) -> None:
    """Refuse a graph-scoped record whose ``level`` is not a node id — the carrier it is ordered
    by (§8).

    Raises:
        ValueError: if it is no string, or one the IR-SPEC §5 grammar does not admit.
    """
    if not isinstance(level, str):
        raise ValueError(  # noqa: TRY004 - pydantic lets a TypeError escape as itself
            f"a record's 'level' is the id of the node that mounts it (INTROSPECTION-SPEC §8); "
            f"this record's is {level!r}"
        )
    validate_node_id(level)


def node_id_order(node: str) -> bytes:
    """The ledger §6 comparator for node ids: UTF-16 code units, as sortable bytes.

    "Compared as UTF-16 code units — the same comparator as JCS member sorting" (IR-SPEC §6.2's
    ``nodes[]`` row), which is the order the ids have in a canonical document. Big-endian UTF-16
    compares bytewise exactly as code units do. It differs from Python's code-point order where
    an id holds a character beyond U+FFFF — a surrogate pair, which sorts *below* U+E000–U+FFFF.
    """
    return node.encode("utf-16-be")


def disclosure_order(disclosure: ExtractionDisclosure) -> tuple[int, bytes, str]:
    """The §8 order's key: the top level's graph-scoped records, each child level's by its
    carrier's id, then the node-scoped ones by node id — by code within a level or a node."""
    code = disclosure.code.value
    if disclosure.node is not None:
        return (2, node_id_order(disclosure.node), code)
    level = disclosure.detail.get("level")
    return (0, b"", code) if level is None else (1, node_id_order(level), code)


def in_disclosure_order(
    disclosures: Iterable[ExtractionDisclosure],
) -> tuple[ExtractionDisclosure, ...]:
    """``disclosures`` sorted into the §8 order."""
    return tuple(sorted(disclosures, key=disclosure_order))


# ── The subgraph record ──────────────────────────────────────────────────────────────────

#: INTROSPECTION-SPEC §3 row (iv)'s read on ``StateNodeSpec.runnable`` — a node whose bound
#: object is a ``langgraph.pregel.Pregel`` instance (DEC-36 §3.6) — as a record names it.
DIRECT_MOUNT_READ: Final = "direct-mount"

#: §4.1's compiled-level discovery, ``get_subgraphs()``, as a record names it.
GET_SUBGRAPHS_READ: Final = "get-subgraphs"

#: §4.1's discovery where INTROSPECTION-SPEC §1 rule 3's order withholds the getter: the order's
#: own read of each node's ``subgraphs``, made only where that rule makes it, as a record names
#: it — never as the getter (ratified — DEC-44 §3.1).
NODE_SUBGRAPHS_READ: Final = "node-subgraphs"

#: The three reads in the order a record lists them, which is the order §8 names them in.
SUBGRAPH_READS: Final = (DIRECT_MOUNT_READ, GET_SUBGRAPHS_READ, NODE_SUBGRAPHS_READ)

#: The two compiled-level reads, either of which a compiled extraction's discovery ran.
COMPILED_SUBGRAPH_READS: Final = (GET_SUBGRAPHS_READ, NODE_SUBGRAPHS_READ)

#: What a node read as one node leaves unread, by the IR member names of the graph it mounts.
INTERIOR_NOT_READ: Final = ("nodes", "edges", "entry", "finish", "state")

#: The lower-bound sentence INTROSPECTION-SPEC §8 rules for ``subgraph-read-as-one-node``,
#: carried verbatim in every record's ``detail`` and message.
LOWER_BOUND: Final = (
    "The set of mounts this document knows of is a lower bound, not a census: a subgraph "
    "compiled with `checkpointer=False` and reached only from inside a node body is "
    "invisible, and on the compiled-only path (INTROSPECTION-SPEC §4.3 rule 4), where no "
    "builder-level direct-mount read exists, every `checkpointer=False` child is."
)

#: DEC-36 §3.6's last field for the record, as ``detail`` carries it: a pointer to the design
#: register, never a statement that the expansion is available.
CHILD_EXPANSION: Final = (
    "the named ir 1.x feature of DEC-19's design register; not performed in ir_version 1.0/1.1 "
    "output"
)

#: Appended to the message on an uncompiled builder, which has no ``get_subgraphs()`` to read.
NO_GETTER_ON_A_BUILDER: Final = (
    "On an uncompiled builder no `get_subgraphs()` read exists, so a subgraph that is not "
    "itself a node's bound object is invisible here whatever its checkpointer."
)

#: Appended to the message on a compiled graph whose ``get_subgraphs()`` is missing or failed.
GETTER_UNREADABLE: Final = (
    "This graph's `get_subgraphs()` could not be read, so a subgraph that is not itself a "
    "node's bound object is invisible here whatever its checkpointer."
)

#: Appended to the message on a compiled graph whose ``get_subgraphs()`` INTROSPECTION-SPEC §1
#: rule 3's order withheld where the order's own read could not be made either (DEC-44 §3.1).
GETTER_WITHHELD: Final = (
    "This graph's `get_subgraphs()` was not called — INTROSPECTION-SPEC §1 rule 3's order "
    "withholds it here — and the order's own read could not be made, so a subgraph that is "
    "not itself a node's bound object is invisible here whatever its checkpointer."
)


#: Appended to the message at an expanded child's level, whose own ``get_subgraphs()`` this build
#: does not read: the direct-mount read is the only one made there.
GETTER_NOT_READ_IN_A_CHILD: Final = (
    "Inside a mounted graph no `get_subgraphs()` is read, so a subgraph there that is not "
    "itself a node's bound object is invisible here whatever its checkpointer."
)


@dataclass(frozen=True)
class UnexpandedMount:
    """One direct mount left unexpanded, and what its record carries beside the reason.

    Attributes:
        node: The carrier's id — its full path, at whatever level it stands.
        reason: Why it was left unexpanded.
        within: The carrier of the level the mount stands at; ``None`` at the top level.
        enclosing: For ``re-entered``, the carrier of the level whose builder was re-entered;
            ``None`` when that is the top level.
        child_reason: For ``child-refused``, the child's refusal code.
        child_message: For ``child-refused``, the child's refusal in words.
        construct: For ``child-refused``, the full path the refusal stands at.
        declared_at: For ``child-refused`` over a routing target, the node that declares it —
            in words only: the record's ``construct`` is the child's level (DEC-49 §3.6).
    """

    node: str
    reason: UnexpandedReason
    within: str | None = None
    enclosing: str | None = None
    child_reason: str | None = None
    child_message: str | None = None
    construct: str | None = None
    declared_at: str | None = None


def unexpanded_mount_disclosures(
    mounts: Iterable[UnexpandedMount],
    *,
    discovered: Iterable[str] = (),
    discovered_by: str | None = None,
    reads_performed: Collection[str],
    unseen: str | None = None,
) -> tuple[ExtractionDisclosure, ...]:
    """One ``subgraph-read-as-one-node`` record per direct mount left unexpanded, in node-id order.

    §8's ruled wording, its ``(<reason>)`` clause and its clause for each reason. The reads a
    record names are those made at its own level: the caller's at the top level, and the
    direct-mount read alone at an expanded child's.

    Args:
        mounts: The mounts, at every level.
        discovered: The top-level node ids a compiled-level read reported a subgraph under; a
            mount among them names that read too.
        discovered_by: The compiled-level read that found ``discovered``, or ``None``.
        reads_performed: The reads this extraction ran at the top level.
        unseen: The sentence naming what a read missing at the top level leaves unseen, as
            :func:`subgraph_disclosures` takes it.

    Returns:
        The records, in node-id order; empty when every mount was expanded.
    """
    also_seen = frozenset(discovered)
    records: list[ExtractionDisclosure] = []
    for mount in sorted(mounts, key=lambda mount: node_id_order(mount.node)):
        top = mount.within is None
        seen = {DIRECT_MOUNT_READ, *((discovered_by,) if mount.node in also_seen else ())}
        performed = reads_performed if top else (DIRECT_MOUNT_READ,)
        tail = unseen if top else GETTER_NOT_READ_IN_A_CHILD
        detail: dict[str, Any] = {
            "seen_by": tuple(read for read in SUBGRAPH_READS if read in seen),
            "reads_performed": tuple(read for read in SUBGRAPH_READS if read in performed),
            "reason": mount.reason.value,
            "interior_not_read": INTERIOR_NOT_READ,
            "lower_bound": LOWER_BOUND,
        }
        if mount.reason is UnexpandedReason.RE_ENTERED:
            detail["enclosing_carrier"] = mount.enclosing
        if mount.reason is UnexpandedReason.CHILD_REFUSED:
            detail["child_reason"] = mount.child_reason
            detail["child_message"] = mount.child_message
            detail["construct"] = mount.construct
        records.append(
            ExtractionDisclosure(
                code=ExtractionDisclosureCode.SUBGRAPH_READ_AS_ONE_NODE,
                message=(
                    f"node `{mount.node}` mounts or reaches a compiled subgraph that this "
                    f"document carries as one node ({mount.reason.value}); it is not expanded "
                    f"under this node — {_why_unexpanded(mount)} {LOWER_BOUND}"
                    f"{'' if tail is None else f' {tail}'}"
                ),
                node=mount.node,
                detail=detail,
            )
        )
    return tuple(records)


def _why_unexpanded(mount: UnexpandedMount) -> str:
    """§8's ruled clause for ``mount``'s reason, as the sentence it ends."""
    if mount.reason is UnexpandedReason.RE_ENTERED:
        level = (
            "the top level"
            if mount.enclosing is None
            else f"the level of carrier `{mount.enclosing}`"
        )
        return f"its interior is an enclosing level of this document ({level}) and is read there."
    unread = "its interior (child nodes, edges, entry, finish and state) was not read"
    if mount.reason is not UnexpandedReason.CHILD_REFUSED:
        return f"{unread}."
    declared = "" if mount.declared_at is None else f", over what `{mount.declared_at}` declares"
    return (
        f"{unread}, because the child's own reading refused at `{mount.construct}` "
        f"(`{mount.child_reason}`){declared}: {mount.child_message}."
    )


def subgraph_disclosures(
    *,
    direct: Iterable[str] = (),
    discovered: Iterable[str] = (),
    discovered_by: str | None = None,
    reads_performed: Collection[str],
    unseen: str | None = None,
) -> tuple[ExtractionDisclosure, ...]:
    """One ``subgraph-read-as-one-node`` record per node a read saw, in node-id order.

    The union DEC-36 §3.6 rules, with DEC-44 §3.1's read beside the getter: a node is disclosed
    when the direct-mount read, ``get_subgraphs()`` or — where §1 rule 3's order withholds that
    getter — the order's own read saw it, and its record names which. The message is §8's
    ruled wording with its ``(<reason>)`` clause absent — §8 states that clause is absent in
    1.0/1.1 output, where every mount is left unexpanded — the pointer to child expansion
    DEC-36 §3.6 asks for, and, when the caller names one, the sentence saying what this
    extraction's reads could not see beyond the ruled remainder. This build still discloses a
    subgraph in this form where only a compiled-level read saw it (DEC-48 §3.6's window);
    :func:`unexpanded_mount_disclosures` is the form of a mount it left unexpanded itself.

    Args:
        direct: The node ids whose bound object the direct-mount read found to be a compiled
            graph.
        discovered: The node ids a compiled-level read reported a subgraph under.
        discovered_by: The compiled-level read that found ``discovered`` — ``get-subgraphs``
            or ``node-subgraphs`` (:data:`COMPILED_SUBGRAPH_READS`) — named by the caller, never
            assumed; ``None``, the default, when none ran, and then ``discovered`` must be empty.
        reads_performed: The reads this extraction ran, from :data:`SUBGRAPH_READS`. Recorded
            on every record, because the lower bound rests on them: an empty record list means
            "these reads saw nothing", never "there is nothing".
        unseen: The sentence naming what a missing read leaves unseen —
            :data:`NO_GETTER_ON_A_BUILDER`, :data:`GETTER_UNREADABLE` or
            :data:`GETTER_WITHHELD` — appended to the message only; ``detail`` keeps the ruled
            sentence alone, and ``reads_performed`` is the structured fact.

    Returns:
        The records, in node-id order; empty when no read saw a node.

    Raises:
        ValueError: if a node is attributed to a read that ``reads_performed`` does not name,
            ``reads_performed`` names a read that is not one of :data:`SUBGRAPH_READS`, or
            ``discovered_by`` is not a compiled-level read — an emitter's inconsistency, never
            a property of the workflow.
    """
    unknown = sorted(set(reads_performed).difference(SUBGRAPH_READS))
    if unknown:
        raise ValueError(f"no subgraph read is named {unknown}; the reads are {SUBGRAPH_READS}")
    found = frozenset(discovered)
    if discovered_by is None:
        if found:
            raise ValueError("nodes are attributed to no compiled-level read")
    elif discovered_by not in COMPILED_SUBGRAPH_READS:
        raise ValueError(
            f"{discovered_by!r} is not a compiled-level read; those are {COMPILED_SUBGRAPH_READS}"
        )
    seen: dict[str, frozenset[str]] = {
        DIRECT_MOUNT_READ: frozenset(direct),
        GET_SUBGRAPHS_READ: found if discovered_by == GET_SUBGRAPHS_READ else frozenset(),
        NODE_SUBGRAPHS_READ: found if discovered_by == NODE_SUBGRAPHS_READ else frozenset(),
    }
    unperformed = sorted(read for read, ids in seen.items() if ids and read not in reads_performed)
    if unperformed:
        raise ValueError(
            f"nodes are attributed to {unperformed}, a read this extraction did not run"
        )
    performed = tuple(read for read in SUBGRAPH_READS if read in reads_performed)
    tail = LOWER_BOUND if unseen is None else f"{LOWER_BOUND} {unseen}"
    return tuple(
        ExtractionDisclosure(
            code=ExtractionDisclosureCode.SUBGRAPH_READ_AS_ONE_NODE,
            message=(
                f"node `{node}` mounts or reaches a compiled subgraph that this document "
                "carries as one node; its interior (child nodes, edges, entry, finish and "
                "state) was not read — child expansion is the named ir 1.x feature of "
                "DEC-19's design register, not performed in ir_version 1.0/1.1 output. "
                f"{tail}"
            ),
            node=node,
            detail={
                "seen_by": tuple(read for read in SUBGRAPH_READS if node in seen[read]),
                "reads_performed": performed,
                "interior_not_read": INTERIOR_NOT_READ,
                "lower_bound": LOWER_BOUND,
                "child_expansion": CHILD_EXPANSION,
            },
        )
        for node in sorted(
            seen[DIRECT_MOUNT_READ] | seen[GET_SUBGRAPHS_READ] | seen[NODE_SUBGRAPHS_READ],
            key=node_id_order,
        )
    )


def split_subgraph_disclosures(
    disclosures: Iterable[ExtractionDisclosure],
) -> tuple[tuple[str, ...], tuple[ExtractionDisclosure, ...]]:
    """The node ids of the ``subgraph-read-as-one-node`` records, and every other record.

    What the compiled path needs from the builder reading it layers on: the nodes the builder's
    direct-mount read disclosed, to union with ``get_subgraphs()``'s, and the records of any
    other code, carried through unchanged.
    """
    parents: list[str] = []
    others: list[ExtractionDisclosure] = []
    for disclosure in disclosures:
        # The test is what keeps another code's records out of the union.
        if (
            disclosure.code is ExtractionDisclosureCode.SUBGRAPH_READ_AS_ONE_NODE
            and disclosure.node is not None
        ):
            parents.append(disclosure.node)
        else:
            others.append(disclosure)
    return tuple(parents), tuple(others)


# ── The binding record ───────────────────────────────────────────────────────────────────

#: The two surfaces that declare ``runtime.recursion_limit`` (ANNOTATION-API-SPEC §1a, §2), as
#: the binding record names them — the disclosure's pointer at what the author can write.
DECLARATION_SURFACES: Final = ("gebra.recursion_limit", "gebra.toml [runtime]")

#: The one of them that declares an expanded child level's: the sidecar's table is the top level's
#: alone (IR-SPEC §3.8; DEC-48 §3.2).
CHILD_DECLARATION_SURFACES: Final = DECLARATION_SURFACES[:1]

#: The binding record's statement about witnesses, carried verbatim in its ``detail``.
NO_WITNESS_FROM_A_BINDING: Final = (
    "no termination witness is read from a with_config binding alone: a bound number carries "
    "no justification, so it fills no part of runtime.recursion_limit"
)


def recursion_limit_binding_disclosure(
    bound_value: int, *, carrier: str | None = None
) -> ExtractionDisclosure:
    """The graph-scoped ``recursion-limit-bound-without-justification`` record (DEC-36 §3.6).

    Emitted when the compiled object binds a usable limit through ``with_config`` and neither
    declaration surface declares the slot, so ``runtime.recursion_limit`` is absent and the
    binding is provenance only (INTROSPECTION-SPEC §4.1, §8). Its message states what the
    document carries and what was not read — never that a loop is or is not bounded.

    An expanded child's is its level's: it names the level, and the one surface that declares a
    child level's slot (DEC-48 §3.2).

    Args:
        bound_value: The bound limit — an exact ``int`` the binding read has already found
            usable (at least ``1``, within ±(2⁵³−1)).
        carrier: The id of the node that mounts the object, where that is an expanded child;
            ``None`` for the top level's.
    """
    if carrier is not None:
        return ExtractionDisclosure(
            code=ExtractionDisclosureCode.RECURSION_LIMIT_BOUND_WITHOUT_JUSTIFICATION,
            message=(
                f"the compiled graph that node `{carrier}` mounts binds "
                f"recursion_limit={bound_value} through `with_config`, and the one surface that "
                "declares the slot at that level does not — `gebra.recursion_limit(graph, value, "
                "justification=...)` on the mounted graph's own builder — so that level's "
                "`runtime.recursion_limit` is absent from this document. The binding is recorded "
                "beside it, and no termination witness is read from the binding alone: a bound "
                "number carries no justification."
            ),
            detail={
                "bound_value": bound_value,
                "declaration_surfaces": CHILD_DECLARATION_SURFACES,
                "witness": NO_WITNESS_FROM_A_BINDING,
                "level": carrier,
            },
        )
    return ExtractionDisclosure(
        code=ExtractionDisclosureCode.RECURSION_LIMIT_BOUND_WITHOUT_JUSTIFICATION,
        message=(
            f"the compiled graph binds recursion_limit={bound_value} through `with_config`, and "
            "neither surface that declares the slot does — `gebra.recursion_limit(graph, value, "
            "justification=...)` in code, or the `[runtime]` table of `gebra.toml` — so "
            "`runtime.recursion_limit` is absent from this document. The binding is recorded "
            "beside it, and no termination witness is read from the binding alone: a bound "
            "number carries no justification."
        ),
        detail={
            "bound_value": bound_value,
            "declaration_surfaces": DECLARATION_SURFACES,
            "witness": NO_WITNESS_FROM_A_BINDING,
        },
    )
