"""The guarded child's half of EX-37's tripwires (DEC-45 §4; INTROSPECTION-SPEC §1 rule 4).

``tests/extraction/test_routing_declarations.py`` runs this module inside the compiled path's
guarded child (``tests/extraction/test_compiled.py``'s ``_TRIPWIRE``): :func:`prepare` runs in the
child's prelude, while ``StateGraph.compile`` still exists and before the sockets, the name lookups
and ``Runnable.invoke`` are armed — it builds every shape of
``tests/sample_workflows/sentinel_declarations.py`` twice (one graph for the builder path, one to
compile, so a holder ``compile()`` consumes or reads is never the builder path's), compiles the
second where ``compile()`` accepts it, and empties the ledger after both. :func:`run` runs in the
child's probe, under the guard: each shape is extracted on the builder path and, where it
compiled, on the compiled path by default and with the cross-check asked for, ``graph_version()``
taken where a document results, the ledger emptied before each extraction and read after it.

The compiled path's counters are the child's own (``_gate_inside``, ``_drawings``): the caller
passes them, and each compiled extraction reports how many gates for a drawing it entered inside
the builder-primary path and how many drawings it took (DEC-47 §4 item (k)).
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

#: The report's per-extraction keys, in order.
FIELDS = ("outcome", "reason", "message", "ir_version", "edges", "entry", "warnings", "records")


def prepare() -> dict[str, tuple[object, object | None, str | None]]:
    """Every shape as (builder, compiled or ``None``, why ``compile()`` refused or ``None``)."""
    from tests.sample_workflows import sentinel_declarations as sd
    from tests.sample_workflows import sentinel_graph as sg

    prepared: dict[str, tuple[object, object | None, str | None]] = {}
    for name in (*sd.EXTRACTABLE_SHAPES, *sd.REFUSED_SHAPES):
        builder = sd.shape(name)
        kind = (sd.EXTRACTABLE_SHAPES.get(name) or sd.REFUSED_SHAPES[name][:2])[1]
        compiled: object | None = None
        refused_by_compile: str | None = None
        if kind in sd.BUILDER_ONLY_AT_A_NODE and name.startswith("dec45-node-"):
            refused_by_compile = "builder path only"
        else:
            try:
                compiled = sd.shape(name).compile()
            except Exception as error:  # noqa: BLE001 - the substrate's refusal, recorded
                refused_by_compile = type(error).__name__
        prepared[name] = (builder, compiled, refused_by_compile)
    del sg.LABEL_READS[:]
    return prepared


def _document(envelope: Any) -> dict[str, Any]:
    from gebra.extraction.warnings import ExtractionWarningCode

    ir = envelope.ir
    edges = []
    for edge in ir.edges:
        row = {"kind": edge.kind, "from": edge.from_}
        for member in ("to", "condition", "path_map"):
            value = getattr(edge, member, None)
            if value is not None:
                row[member] = dict(value) if member == "path_map" else value
        edges.append(row)
    entry = ir.entry if isinstance(ir.entry, str) else list(ir.entry)
    warnings = [
        [
            warning.code.value,
            (warning.detail or {}).get("construct"),
            (warning.detail or {}).get("why"),
        ]
        for warning in envelope.warnings
        if warning.code
        in (
            ExtractionWarningCode.UNSUPPORTED_CONSTRUCT,
            ExtractionWarningCode.BUILDER_COMPILED_DIVERGENCE,
        )
    ]
    return {"ir_version": ir.ir_version, "edges": edges, "entry": entry, "warnings": warnings}


def _one(extract: Callable[[], Any], counters: dict[str, list[Any]]) -> dict[str, Any]:
    from gebra.extraction import ExtractionError
    from tests.sample_workflows import sentinel_declarations as sd
    from tests.sample_workflows import sentinel_graph as sg

    before = {name: len(values) for name, values in counters.items()}
    del sg.LABEL_READS[:]
    tripped = (len(sg.TRIPPED), len(sd.TRIPPED))
    row: dict[str, Any]
    try:
        envelope = extract()
    except ExtractionError as error:
        row = {"outcome": "refused", "reason": error.reason.value, "message": str(error)}
    else:
        envelope.graph_version()
        row = {"outcome": "extracted", **_document(envelope)}
        compiled = getattr(envelope.extracted_from, "compiled", None)
        if compiled is not None:
            check = compiled.cross_check
            row["cross_check"] = [check.requested, check.performed, check.declined]
    row["records"] = list(sg.LABEL_READS)
    row["tripped"] = [*sg.TRIPPED[tripped[0] :], *sd.TRIPPED[tripped[1] :]]
    del sg.LABEL_READS[:]
    row["counts"] = {name: len(values) - before[name] for name, values in counters.items()}
    return row


def _extractor(workflow: object, *, asked: bool) -> Callable[[], Any]:
    """``gebra.extract`` of ``workflow``, asking for the cross-check or not, as a thunk."""
    import gebra

    if asked:
        return lambda: gebra.extract(workflow, cross_check=True)
    return lambda: gebra.extract(workflow)


def run(
    prepared: dict[str, tuple[object, object | None, str | None]], counters: dict[str, list[Any]]
) -> dict[str, Any]:
    """Extract every prepared shape on each path it takes; the report, JSON-able."""
    report: dict[str, Any] = {}
    for name, (builder, compiled, refused_by_compile) in prepared.items():
        entry: dict[str, Any] = {
            "compile": "accepted" if compiled is not None else refused_by_compile,
            "builder": _one(_extractor(builder, asked=False), counters),
        }
        if compiled is not None:
            entry["default"] = _one(_extractor(compiled, asked=False), counters)
            entry["asked"] = _one(_extractor(compiled, asked=True), counters)
        report[name] = entry
    return report
