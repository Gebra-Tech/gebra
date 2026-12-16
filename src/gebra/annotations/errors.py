"""``GebraContractError`` — the decoration-time refusal of ANNOTATION-API-SPEC §1.

§1 puts the annotation surface's *errors* in exactly one place: "Decoration-time consistency
rules (violations raise ``GebraContractError`` at import time — cheap, early, never at
extraction)". Everything else on the annotation surface degrades instead: the sidecar's
validation is warning-grade "because the sidecar is config and extraction stays total" (§2),
the cross-surface precedence conflicts are warnings (§3, DEC-07), and even a resolved contract
that violates a §1 invariant across surfaces is repaired-with-a-warning rather than raised
(§3). So this exception says something narrow and specific: **one author's own decorator
stack contradicts itself**, and "a single author's stack has no drift to excuse".

Where it is raised is part of the meaning. A decorator runs when the defining module is
imported, so a violation surfaces at ``import my_agent``, before any graph is built and long
before ``gebra.extract()`` — which is the whole point of §1 putting these four rules here
rather than in the resolved-contract pass.

**Why one class with a reason code**, rather than a hierarchy: the same reasoning
:mod:`gebra.extraction.errors` records for :class:`~gebra.extraction.errors.ExtractionError`.
The refusals are one posture with several causes, and a caller that wants to branch does it
on :attr:`GebraContractError.reason` — a stable string — exactly as callers branch on
:class:`~gebra.ir.identity.NodeIdErrorReason`. It subclasses :class:`Exception` rather than
``TypeError`` or ``ValueError`` because the causes are split between the two: a duplicate
slot is neither a wrong type nor a bad value.

Nothing here imports langgraph, opens a socket, or executes anything (WA-07).
"""

from __future__ import annotations

from collections.abc import Mapping
from enum import Enum
from typing import Any

__all__ = ["ContractErrorReason", "GebraContractError"]


class ContractErrorReason(str, Enum):
    """Why decoration was refused — a stable code to branch on.

    The first four are the four §1 consistency rules, one code each, so that "each rule
    raises" is a checkable statement rather than a shared code with a variable message. The
    last three are refusals of a *shape* the surface does not have: a slot that is not one
    of the eleven, a value that is not of the slot's kind, and a target that cannot carry the
    attribute at all. The two ``ir_version`` 1.2 slots' shape rules (§1: ``projection``,
    DEC-39; ``join_key``, DEC-40) raise ``slot-value-invalid``, naming the rule they break in
    :attr:`GebraContractError.detail`. The graph-level call of §1a (``gebra.recursion_limit``, ratified —
    DEC-36) raises three of the same codes, with ``slot`` ``"runtime.recursion_limit"``:
    ``duplicate-slot`` for a second declaration on one carrier, ``slot-value-invalid`` for a
    value or justification its call-time rules refuse, ``attachment-impossible`` for a carrier
    that will not hold the attribute.

    Attributes:
        DUPLICATE_SLOT: A slot was set twice across one decorator stack. §1: "Each slot is
            settable **at most once** across a decorator stack; a duplicate slot assignment
            is an error, not a merge — **regardless of value, identical duplicates
            included**." Deliberately stricter than §3's cross-surface rule, where identical
            values are not a conflict. §1a applies the same rule per carrier to the
            graph-level declaration: a second ``gebra.recursion_limit`` call on a builder, or
            on any compiled copy of it, is this error.
        PURE_EFFECT_EXCLUSIVE: ``pure=True`` and a non-empty ``effects`` were both declared
            (decision D-011). Checked over the whole stack, so declaring them through two
            different decorators is caught the same way as declaring both at once.
        UNKNOWN_EFFECT_TAG: An ``effects`` tag outside the closed D-011 vocabulary
            :data:`~gebra.annotations.slots.EFFECT_TAGS`. §1: "an unknown tag is an error".
        DETERMINISTIC_SEED_REQUIRED: The ``deterministic`` object form was used without
            ``seed``. §1 names the case outright: "``@gebra.deterministic(temperature=0.0)``
            without ``seed=`` raises at decoration time"; the frozen ledger §3 shape
            ``{seed: int, temperature?: number}`` owns the ruling.
        UNKNOWN_SLOT: A keyword that is not one of the eleven annotatable slots — a typo, or
            one of the slots §1 puts out of annotation reach ("extracted or computed, never
            annotated").
        SLOT_VALUE_INVALID: A slot's value is not of that slot's kind — a bare string where
            a sequence of state keys is meant, a non-string effect tag, an ``args_schema``
            that is not a JSON object, a recursion limit that is not an integer of at least
            ``1`` or a blank justification. Also the refusal to overwrite a namespaced
            attribute gebra did not attach — a ``__gebra_contract__`` that is not a
            ``NodeContract``, a ``__gebra_runtime__`` that is not a declaration the §1a call
            would write.
        ATTACHMENT_IMPOSSIBLE: The target cannot carry ``__gebra_contract__`` at all — a
            slotted or frozen object, a ``functools.partial``. §6 names this case and names
            its answer: "the **sidecar is the designated fallback**".
    """

    DUPLICATE_SLOT = "duplicate-slot"
    PURE_EFFECT_EXCLUSIVE = "pure-effect-exclusive"
    UNKNOWN_EFFECT_TAG = "unknown-effect-tag"
    DETERMINISTIC_SEED_REQUIRED = "deterministic-seed-required"
    UNKNOWN_SLOT = "unknown-slot"
    SLOT_VALUE_INVALID = "slot-value-invalid"
    ATTACHMENT_IMPOSSIBLE = "attachment-impossible"


class GebraContractError(Exception):
    """A decorator stack contradicts itself — raised at import time (§1).

    Attributes:
        reason: The :class:`ContractErrorReason` code — match on this, not on the message.
        slot: The annotation slot the refusal is about, as its IR name, or ``None`` for a
            refusal that is not about one slot (an unknown keyword, an unattachable target).
        detail: Which part of a structured value was refused, and by which shape rule, as JSON
            data — empty where the message and :attr:`reason` already say it all. Filled for the
            two ``ir_version`` 1.2 slots, whose §1/§2 rules ask a refusal to name "the offending
            member, key or value" (``projection``, DEC-39) or "the value found" (``join_key``,
            DEC-40) and the violated rule: ``detail["violation"]`` is the rule's stable code, and
            the members beside it locate the offending part. Every string in it was checked to
            be a ``str`` before it was copied in, and a value of another type is named by its
            type, so reading it renders nothing the author supplied. The sidecar loader copies it
            into its ``annotation-invalid`` record.
    """

    def __init__(
        self,
        message: str,
        *,
        reason: ContractErrorReason,
        slot: str | None = None,
        detail: Mapping[str, Any] | None = None,
    ) -> None:
        super().__init__(message)
        self.reason = reason
        self.slot = slot
        self.detail: Mapping[str, Any] = {} if detail is None else dict(detail)
