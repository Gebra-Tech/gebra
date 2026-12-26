"""The cross-check asked for over the sample factories, pinned per factory (DEC-47 §4 item (m)).

Since DEC-47 (ratified 2026-12-01; EX-41) a default ``gebra.extract()`` of a compiled graph with
a builder takes no LangGraph drawing, so the comparison of gebra's reading of the builder with
LangGraph's drawing of the compiled graph runs only where a caller asks for it. This module is
the census item (m) adds, taken by the owner's selection at ratification: one test asks for the
cross-check over a named set of the repository's sample factories, under the compiled path's
guard, and pins per factory the record's outcome — performed, or declined with the opening words
of its reason —, the delta keys of the divergence it warns where it warns one, and what the
extraction adds to each sentinel ledger, as exact sets, every ledger empty when each extraction
begins and emptied when it ends; every armed node, router, tool and model body of the set records
into at least one of the seven ledgers of :data:`NODE_BODY_LEDGERS` before it raises, and those
seven are asserted empty for every factory and once the set is built. Any other outcome, delta
keys or ledger record is red, and so is a factory added to the samples, or removed from them,
until it is pinned here or named among those left out.

The sample factories are every module-level function of ``tests/sample_workflows/`` whose name
begins ``build_`` or ``compile_``, defined in that module and callable with no argument — the set
PD-091 §2.3 measured. The census set is every one of them but those :data:`EXCLUDED` names, each
with its reason: the one fixture built for the builder path only, builders LangGraph's
``compile()`` turns down, builders the builder reading refuses at the boundary before any
cross-check (each extracted in the child to check that refusal), objects that take no
builder-primary path — a compiled graph with no builder, a LangChain runnable — and, where the
substrate lacks the API they build with (langgraph 1.0 and 1.1), two factories, with the
substrate's own reason. Every extraction runs inside the compiled path's guarded child
(``tests/extraction/test_compiled.py``'s ``_TRIPWIRE``, after its own assertions), the factories
of the set built and compiled in its prelude, before it takes ``StateGraph.compile`` away and arms
``Runnable.invoke`` and the sockets, no socket constructed meanwhile;
``tests/cross_check_census.py`` holds the child's half.

EX-42's check, in the child: the ``drawing_gate_tripwire`` marker cannot count a child process,
so the child counts the builder-primary extraction and the gate itself and asserts that each
extraction of the set took that path once and entered the gate once inside it. The census's
armed control runs in the same child, under the same guard: every ledger the census pins is
seeded with one record and the node-body ledger's recorder is fired, each through the census's own
measuring step, which must report it; a record seeded between two steps is reported as stray; and
a default extraction is counted entering no gate.
"""

from __future__ import annotations

import json
from typing import Any

import pytest

from tests import cross_check_census as census
from tests import substrate
from tests.extraction.test_compiled import _run_guarded
from tests.sample_workflows import sentinel_subgraphs

_TAG = "CENSUS-REPORT "

# ── the factories left out, each with its reason ───────────────────────────────────────────────

#: The one fixture built for the builder path only (``sentinel_subgraphs.BUILDER_ONLY``).
BUILDER_PATH_ONLY = (
    "built for the builder path only: its parent mounts an ArmedPregel, which records every "
    "attribute read of it into MOUNT_READS and whose execution and drawing entry points raise; "
    "in its module's words, compiling its parent would have the substrate inspect it, and the "
    "compiled path's drawing gate reads every level's channels by design"
)
#: Builders whose ``compile()`` turns a routing label into a string the fixture arms.
COMPILE_COERCES_THE_LABEL = (
    "a builder whose routing label raises when made a string, which LangGraph's compile() does "
    "(measured: compile() raises); a fixture of the builder reading's labels, never compiled here"
)
#: Builders ``compile()`` refuses.
COMPILE_REFUSES = (
    "a builder LangGraph's compile() refuses (measured: a routing target that is no node, or no "
    "entry point), so there is no compiled graph to compare"
)
#: Builders the builder reading refuses before the cross-check — checked by the census test.
REFUSED = (
    "refused at the boundary by the builder reading, before the cross-check's gate is entered, "
    "so there is no envelope and no record (each is extracted in the child, and the census test "
    "asserts the refusal and its reason); the error's reason: {}"
)
#: Compiled graphs with no builder.
NO_BUILDER = (
    "a compiled graph with no builder (a hand-built Pregel, or a compiled graph whose builder "
    "was deleted): the compiled-only path, where the drawing is the only surface and is taken "
    "behind the gate, or refused at the boundary, whether asked or not (DEC-47 §3.2), and no "
    "cross-check record is written"
)
#: Objects that are no graph.
NOT_A_GRAPH = (
    "a LangChain runnable, not a graph: the fragment path, which has no §4.3 cross-check to "
    "take (DEC-47 §3.2); one of them, an author's own Runnable, is refused at the boundary there "
    "(measured; since EX-25 a bare chat model is the one-node leaf document, DEC-40 §3.5)"
)

#: EX-31's recording fixtures for the drawing gate's key (``sentinel_gate_key``).
KEY_FIXTURES = (
    "a recording fixture of the drawing gate's key (EX-31): its builder arms recorders that "
    "attribute every record to the frame that made it, and tests/extraction/test_gate_key.py "
    "extracts it in process and pins it there — build_cyclic asked, with its getter calls and "
    "records, build_depth_two by the levels each extraction keys, the others asked and by default "
    "with their outcomes and records; build_measured returns three objects, not a graph"
)

#: The builders the builder reading refuses at the boundary, by the error's reason.
REFUSED_BY_REASON: dict[str, tuple[str, ...]] = {
    "construct-not-carried": (
        "sentinel_graph.build_int_enum_label_graph",
        "sentinel_graph.build_int_valued_enum_label_graph",
        "sentinel_graph.build_object_valued_enum_label_graph",
        "sentinel_graph.build_shadowed_enum_label_graph",
        "sentinel_graph.build_subclass_valued_enum_label_graph",
    ),
    "label-collision": ("sentinel_graph.build_nfc_collision_label_graph",),
    "unrepresentable-node-id": ("sentinel_graph.build_unnamed_node_graph",),
}

#: The factories left out on every pinned line, by reason.
EXCLUDED_BY_REASON: dict[str, tuple[str, ...]] = {
    BUILDER_PATH_ONLY: ("sentinel_subgraphs.build_armed_mount_parent",),
    COMPILE_COERCES_THE_LABEL: (
        "sentinel_graph.build_enum_classes_collision_graph",
        "sentinel_graph.build_enum_label_graph",
        "sentinel_graph.build_enum_string_collision_graph",
        "sentinel_graph.build_nonstring_label_graph",
        "sentinel_graph.build_str_mixin_enum_label_graph",
    ),
    COMPILE_REFUSES: (
        "sentinel_graph.build_enum_entry_target_graph",
        "sentinel_graph.build_enum_node_target_graph",
        "sentinel_graph.build_enum_router_target_graph",
        "sentinel_graph.build_reserved_routing_target_graph",
        "sentinel_graph.build_set_target_graph",
        "sentinel_graph.build_unwired_graph",
    ),
    **{REFUSED.format(reason): names for reason, names in REFUSED_BY_REASON.items()},
    NO_BUILDER: (
        "sentinel_compiled.build_armed_mapper_pregel",
        "sentinel_compiled.build_armed_root_pregel",
        "sentinel_compiled.build_author_channel_write_pregel",
        "sentinel_compiled.build_drawn_enum_label_builderless",
        "sentinel_compiled.build_foreign_write_entry_pregel",
        "sentinel_compiled.build_foreign_writer_pregel",
        "sentinel_compiled.build_gated_pregel",
        "sentinel_compiled.build_recording_channel_pregel",
        "sentinel_compiled.build_registered_entry_subclass_pregel",
        "sentinel_compiled.build_registered_foreign_entry_pregel",
        "sentinel_compiled.build_registered_label_pregel",
        "sentinel_compiled.build_registered_mapper_pregel",
        "sentinel_lcel.build_builderless_pregel",
        "sentinel_runtime.build_armed_config_pregel",
        "sentinel_runtime.build_armed_runtime_pregel",
        "sentinel_runtime.build_planted_dict_pregel",
        "sentinel_runtime.build_planted_key_pregel",
        "sentinel_runtime.build_recording_declaration_pregel",
        "sentinel_runtime.build_review_pregel",
        "sentinel_subgraphs.build_mounted_pregel",
    ),
    KEY_FIXTURES: (
        "sentinel_gate_key.build_cyclic",
        "sentinel_gate_key.build_depth_two",
        "sentinel_gate_key.build_discovery_tripwire",
        "sentinel_gate_key.build_foreign_root",
        "sentinel_gate_key.build_measured",
    ),
    NOT_A_GRAPH: (
        "conformance.build_assign",
        "conformance.build_composite",
        "conformance.build_each",
        "conformance.build_leaf",
        "conformance.build_tool_bound",
        "sentinel_digests.build_bound_chain",
        "sentinel_digests.build_chain",
        "sentinel_digests.build_recording_values_chain",
        "sentinel_digests.build_shadowing_model",
        "sentinel_digests.build_tool_bound_chain",
        "sentinel_lcel.build_binding",
        "sentinel_lcel.build_branch",
        "sentinel_lcel.build_call_rooted_capture",
        "sentinel_lcel.build_chain",
        "sentinel_lcel.build_closure_dep",
        "sentinel_lcel.build_colliding_map_keys",
        "sentinel_lcel.build_declared_frame_root",
        "sentinel_lcel.build_deep_composition",
        "sentinel_lcel.build_deps_hazard",
        "sentinel_lcel.build_double_capture",
        "sentinel_lcel.build_escaped_map_key",
        "sentinel_lcel.build_fallbacks",
        "sentinel_lcel.build_lambda_with_deps",
        "sentinel_lcel.build_lambda_with_two_deps",
        "sentinel_lcel.build_missing_member_dep",
        "sentinel_lcel.build_nested",
        "sentinel_lcel.build_not_stock",
        "sentinel_lcel.build_ordered_branch",
        "sentinel_lcel.build_ordered_fallbacks",
        "sentinel_lcel.build_ordered_sequence",
        "sentinel_lcel.build_parallel",
        "sentinel_lcel.build_probed_subclass",
        "sentinel_lcel.build_retry",
        "sentinel_lcel.build_self_referential",
        "sentinel_lcel.build_sentinel_lambda",
        "sentinel_lcel.build_sentinel_sequence",
        "sentinel_lcel.build_sourceless_lambda",
        "sentinel_lcel.build_stock_module_dep",
        "sentinel_lcel.build_three_step_sequence",
        "sentinel_lcel.build_unnameable",
        "sentinel_lcel.build_user_module_dep",
        "sentinel_lcel.build_with_config",
        "sentinel_lcel.build_wrapped_dep",
    ),
}

#: Two factories that build with an API langgraph 1.2.0 introduced: in the census set where the
#: substrate has it, left out with the substrate's own reason where it does not (1.0, 1.1).
NEEDS_THE_SUBSTRATE: dict[str, tuple[bool, str]] = {
    "sentinel_compiled.build_error_handler_graph": (
        substrate.HAS_NODE_ERROR_HANDLER,
        substrate.NODE_ERROR_HANDLER_REASON,
    ),
    "sentinel_compiled.build_folded_defaults_graph": (
        substrate.HAS_NODE_DEFAULTS,
        substrate.NODE_DEFAULTS_REASON,
    ),
}

#: Every factory left out on this environment's substrate, with its reason.
EXCLUDED: dict[str, str] = {
    **{name: reason for reason, names in EXCLUDED_BY_REASON.items() for name in names},
    **{name: reason for name, (present, reason) in NEEDS_THE_SUBSTRATE.items() if not present},
}

# ── what the cross-check asked for returns, per factory of the set ────────────────────────────

#: The outcome of a comparison that ran.
PERFORMED = "performed"

#: The ledgers the census set's armed bodies — node, router, tool and model bodies that record
#: before they raise — record into: every armed body of the set records into at least one of them
#: (``sentinel_graph.TRIPPED`` takes every ``SentinelExecutedError`` constructed, whatever the
#: body's module; the others are the conformance, CLI, digest, resolution, routing and
#: travel-booking families' own). ``sentinel_routing_futures.TRIPPED`` is held out: its bodies
#: raise ``SentinelExecutedError`` and so record into ``sentinel_graph.TRIPPED`` too, and the
#: licensed evaluation of a string annotation writes ``annotation-expression-ran`` there, which
#: :data:`LEDGER_RECORDS` pins exactly. A stock runnable bound as a node —
#: ``sentinel_digests.build_builder``'s two prompt templates — arms nothing and records nothing, and
#: the child's ``invoke`` raisers do not reach its own ``invoke`` (measured: a template's
#: ``invoke`` run under the guard trips nothing), so a run of such a node alone would not be seen
#: here.
NODE_BODY_LEDGERS = (
    "conformance.TRIPPED",
    "sentinel_cli.TRIPPED",
    "sentinel_digests.TRIPPED",
    "sentinel_graph.TRIPPED",
    "sentinel_resolution.TRIPPED",
    "sentinel_routing.TRIPPED",
    "travel_booking.TRIPPED",
)

# ── pins: generated from the guarded child's reports, then read (start) ───────────────────────────

#: Every sentinel ledger of the samples (``census.ledgers``), in name order.
LEDGERS: tuple[str, ...] = (
    "class_hooks.ASKED",
    "conformance.TRIPPED",
    "cross_check_shapes.BODIES",
    "cross_check_shapes.LEDGER",
    "cross_check_shapes.TRIPWIRE",
    "sentinel_cli.FACTORY_CALLS",
    "sentinel_cli.IMPORTED",
    "sentinel_cli.TRIPPED",
    "sentinel_compiled.AUTHORED_DRAWINGS",
    "sentinel_compiled.TRIPPED",
    "sentinel_declarations.TRIPPED",
    "sentinel_digests.RESIDUE",
    "sentinel_digests.TRIPPED",
    "sentinel_gate_key.BODIES",
    "sentinel_gate_key.RECORDS",
    "sentinel_gate_tests.BODIES",
    "sentinel_gate_tests.RECORDS",
    "sentinel_graph.DRAWN_LABEL_READS",
    "sentinel_graph.EVALUATED_READS",
    "sentinel_graph.LABEL_READS",
    "sentinel_graph.TRIPPED",
    "sentinel_lcel.PROBED",
    "sentinel_lcel.TRIPPED",
    "sentinel_reads.LATER",
    "sentinel_reads.READS",
    "sentinel_resolution.PROBED",
    "sentinel_resolution.TRIPPED",
    "sentinel_routing.TRIPPED",
    "sentinel_routing_futures.TRIPPED",
    "sentinel_runtime.CARRIER_READS",
    "sentinel_runtime.HOOKS",
    "sentinel_state.PROBED",
    "sentinel_state.TRIPPED",
    "sentinel_subgraphs.MOUNT_READS",
    "stock_drawn_shapes.BODIES",
    "travel_booking.TRIPPED",
)

#: Per factory of the census set: the outcome of the cross-check asked for — performed, or
#: ``"declined: "`` and the first seven words of the record's reason — and the delta keys of the
#: divergence it warns, if it warns one. The same on the three pinned lines and the four CPythons
#: CI runs each on (1.0.10, 1.1.10 and 1.2.22, CPython 3.10 to 3.13), but for the two factories
#: :data:`NEEDS_THE_SUBSTRATE` names, extracted on 1.2.22 alone.
OUTCOMES: dict[str, tuple[str, tuple[str, ...]]] = {
    "conformance.build_barrier": (PERFORMED, ()),
    "conformance.build_codomain": (PERFORMED, ()),
    "conformance.build_dynamic": ("declined: the document carries a `kind: dynamic` edge", ()),
    "conformance.build_enum_labels": (PERFORMED, ()),
    "conformance.build_gated": (PERFORMED, ()),
    "conformance.build_keyless": (PERFORMED, ()),
    "conformance.build_linear": (PERFORMED, ()),
    "conformance.build_managed_value": (PERFORMED, ()),
    "conformance.build_resolved": ("declined: the compiled graph binds, at the node", ()),
    "conformance.build_send": (PERFORMED, ()),
    "conformance.build_subgraph": (PERFORMED, ()),
    "conformance.build_subgraph_declared": (PERFORMED, ()),
    "conformance.build_subgraph_nested": (PERFORMED, ()),
    "conformance.build_surface": (PERFORMED, ()),
    "sentinel_cli.build_graph": (PERFORMED, ()),
    "sentinel_compiled.build_agreeing_graph": (PERFORMED, ()),
    "sentinel_compiled.build_all_gates_graph": (PERFORMED, ()),
    "sentinel_compiled.build_armed_cache_policy_graph": (
        "declined: the compiled graph binds a cache key",
        (),
    ),
    "sentinel_compiled.build_armed_channel_graph": (
        "declined: the compiled graph binds the user-defined channel",
        (),
    ),
    "sentinel_compiled.build_armed_channel_subgraph_parent": (
        "declined: the subgraph at 'legs' binds the user-defined",
        (),
    ),
    "sentinel_compiled.build_armed_checkpointer_graph": (
        "declined: the compiled graph binds the user-defined checkpointer",
        (),
    ),
    "sentinel_compiled.build_command_routing_graph": (PERFORMED, ()),
    "sentinel_compiled.build_drawn_enum_label_compiled": (
        "declined: the compiled graph declares the routing label",
        (),
    ),
    "sentinel_compiled.build_drawn_enum_label_subgraph_parent": (
        "declined: the subgraph at 'route' declares the routing",
        (),
    ),
    "sentinel_compiled.build_empty_gates_graph": (PERFORMED, ()),
    "sentinel_compiled.build_error_handler_graph": (PERFORMED, ()),
    "sentinel_compiled.build_folded_defaults_graph": (PERFORMED, ()),
    "sentinel_compiled.build_gated_graph": (PERFORMED, ()),
    "sentinel_compiled.build_natural_divergence": (PERFORMED, ("finish_only_in_compiled",)),
    "sentinel_compiled.build_recording_channel_graph": (
        "declined: the compiled graph binds the user-defined channel",
        (),
    ),
    "sentinel_compiled.build_router_to_end_graph": (PERFORMED, ()),
    "sentinel_compiled.build_seeded_divergence": (
        PERFORMED,
        ("edges_only_in_builder", "nodes_only_in_builder"),
    ),
    "sentinel_compiled.build_subgraph_parent": (PERFORMED, ()),
    "sentinel_compiled.build_two_node_builder": (PERFORMED, ()),
    "sentinel_compiled.build_ungated_graph": (PERFORMED, ()),
    "sentinel_digests.build_builder": ("declined: the compiled graph binds, at the node", ()),
    "sentinel_graph.build_barrier_graph": (PERFORMED, ()),
    "sentinel_graph.build_destinations_graph": (PERFORMED, ("finish_only_in_builder",)),
    "sentinel_graph.build_drawn_enum_label_graph": (
        "declined: the compiled graph declares the routing label",
        (),
    ),
    "sentinel_graph.build_escaped_names_graph": (PERFORMED, ()),
    "sentinel_graph.build_foreign_trigger_graph": (PERFORMED, ()),
    "sentinel_graph.build_literal_hinted_enum_label_graph": (PERFORMED, ()),
    "sentinel_graph.build_non_nfc_label_graph": (PERFORMED, ()),
    "sentinel_graph.build_planted_dict_enum_label_graph": (PERFORMED, ()),
    "sentinel_graph.build_recorded_enum_label_graph": (PERFORMED, ()),
    "sentinel_graph.build_recording_ends_graph": (
        "declined: the compiled graph declares the routing label",
        (),
    ),
    "sentinel_graph.build_recording_sequences_graph": (
        "declined: the document carries a `kind: dynamic` edge",
        (),
    ),
    "sentinel_graph.build_retry_graph": (PERFORMED, ()),
    "sentinel_graph.build_router_terminated_graph": (PERFORMED, ()),
    "sentinel_graph.build_send_hinted_router_graph": (PERFORMED, ()),
    "sentinel_graph.build_sentinel_graph": (PERFORMED, ()),
    "sentinel_graph.build_start_to_end_graph": (PERFORMED, ()),
    "sentinel_graph.build_targetless_router_graph": (
        "declined: the document carries a `kind: dynamic` edge",
        (),
    ),
    "sentinel_graph.compile_sentinel_graph": (PERFORMED, ()),
    "sentinel_resolution.build_async_graph": (PERFORMED, ()),
    "sentinel_resolution.build_declared_graph": (PERFORMED, ()),
    "sentinel_resolution.build_foreign_carrier_graph": (PERFORMED, ()),
    "sentinel_resolution.build_inference_graph": (PERFORMED, ()),
    "sentinel_resolution.build_opaque_graph": (
        "declined: the compiled graph binds, at the node",
        (),
    ),
    "sentinel_resolution.build_parity_graph": (
        "declined: the compiled graph binds, at the node",
        (),
    ),
    "sentinel_resolution.build_probed_tool_graph": (
        "declined: the compiled graph binds, at the node",
        (),
    ),
    "sentinel_resolution.build_tool_graph": ("declined: the compiled graph binds, at the node", ()),
    "sentinel_resolution.build_uncarriable_inference_graph": (PERFORMED, ()),
    "sentinel_resolution.build_wrapper_graph": (PERFORMED, ()),
    "sentinel_resolution.compile_parity_graph": (
        "declined: the compiled graph binds, at the node",
        (),
    ),
    "sentinel_routing.build_arming_annotation_graph": (PERFORMED, ()),
    "sentinel_routing.build_async_send_router_graph": (PERFORMED, ()),
    "sentinel_routing.build_codomain_distinct_graph": (PERFORMED, ()),
    "sentinel_routing.build_conditional_forms_graph": (PERFORMED, ()),
    "sentinel_routing.build_dynamic_command_router_graph": (
        "declined: the document carries a `kind: dynamic` edge",
        (),
    ),
    "sentinel_routing.build_dynamic_send_hinted_graph": (
        "declined: the document carries a `kind: dynamic` edge",
        (),
    ),
    "sentinel_routing.build_lambda_send_router_graph": (PERFORMED, ()),
    "sentinel_routing.build_node_destinations_send_graph": (PERFORMED, ()),
    "sentinel_routing.build_relabelled_send_graph": (PERFORMED, ()),
    "sentinel_routing.build_send_forms_graph": (PERFORMED, ()),
    "sentinel_routing.build_send_to_end_graph": (PERFORMED, ("finish_only_in_compiled",)),
    "sentinel_routing.build_stringly_annotated_graph": (PERFORMED, ()),
    "sentinel_routing.build_unevaluable_node_hint_graph": (PERFORMED, ()),
    "sentinel_runtime.build_armed_config_compiled": (
        "declined: the compiled graph is a tests:ArmedConfigCompiled, a",
        (),
    ),
    "sentinel_runtime.build_armed_runtime_loop": (PERFORMED, ()),
    "sentinel_runtime.build_declared_loop": (PERFORMED, ()),
    "sentinel_runtime.build_hand_set_recording_declaration": (PERFORMED, ()),
    "sentinel_runtime.build_planted_config_attribute_key_compiled": (
        "declined: the compiled graph holds an instance-dictionary key",
        (),
    ),
    "sentinel_runtime.build_planted_config_compiled": (
        "declined: the compiled graph holds `config` content that",
        (),
    ),
    "sentinel_runtime.build_planted_config_key_compiled": (
        "declined: the compiled graph holds `config` content that",
        (),
    ),
    "sentinel_runtime.build_planted_dict_builder": (PERFORMED, ()),
    "sentinel_runtime.build_planted_key_builder": (PERFORMED, ()),
    "sentinel_runtime.build_review_loop": (PERFORMED, ()),
    "sentinel_runtime.build_undeclared_loop": (PERFORMED, ()),
    "sentinel_runtime.compile_declared_loop": (PERFORMED, ()),
    "sentinel_runtime.compile_undeclared_loop": (PERFORMED, ()),
    "sentinel_subgraphs.build_builderless_mount_parent": (PERFORMED, ()),
    "sentinel_subgraphs.build_direct_mount_parent": (PERFORMED, ()),
    "sentinel_subgraphs.build_every_mount_parent": (PERFORMED, ()),
    "sentinel_subgraphs.build_leg_child": (PERFORMED, ()),
    "sentinel_subgraphs.build_reached_mount_parent": (PERFORMED, ()),
    "sentinel_subgraphs.build_unchecked_builderless_mount_parent": (PERFORMED, ()),
    "sentinel_subgraphs.build_unchecked_direct_mount_parent": (PERFORMED, ()),
    "sentinel_subgraphs.build_unchecked_reached_mount_parent": (PERFORMED, ()),
    "sentinel_subgraphs.build_unicode_mounts_parent": (PERFORMED, ()),
    "travel_booking.build_travel_booking_agent": (PERFORMED, ()),
    "travel_booking.compile_travel_booking_agent": (PERFORMED, ()),
    "travel_booking_defects.build_defect_1_unwitnessed_cycle": (PERFORMED, ()),
    "travel_booking_defects.build_defect_2_unprotected_retry": (PERFORMED, ()),
    "travel_booking_defects.build_defect_3_false_determinism": (PERFORMED, ()),
    "travel_booking_defects.build_defect_4_unsupplied_read": (PERFORMED, ()),
    "travel_booking_defects.build_defect_5_fanout": (PERFORMED, ()),
    "travel_booking_evolution.build_travel_booking_v2": (PERFORMED, ()),
    "travel_booking_evolution.build_travel_booking_v3": (PERFORMED, ()),
    "travel_booking_evolution.build_travel_booking_v4": (PERFORMED, ()),
    "travel_booking_evolution.build_travel_booking_v5": (PERFORMED, ()),
    "travel_booking_evolution.build_travel_booking_v6": (PERFORMED, ()),
    "travel_booking_evolution.build_travel_booking_v7": (PERFORMED, ()),
    "travel_booking_evolution.build_travel_booking_v8": (PERFORMED, ()),
}

#: What an extraction that asks for the cross-check adds to the sentinel ledgers — gebra's own
#: reads, made asked or not, among them —, as exact sets, for each factory that adds anything
#: to any ledger; every other factory of the set adds nothing.
LEDGER_RECORDS: dict[str, dict[str, frozenset[str | tuple[str, ...]]]] = {
    "sentinel_resolution.build_probed_tool_graph": {
        "sentinel_resolution.PROBED": frozenset({"ProbedArgs"}),
    },
    "sentinel_routing.build_arming_annotation_graph": {
        "sentinel_routing_futures.TRIPPED": frozenset({"annotation-expression-ran"}),
    },
}
# ── pins: generated from the guarded child's reports, then read (end) ─────────────────────────────

#: The builders refused at the boundary, which the child extracts to check the refusal.
REFUSED_AT_THE_BOUNDARY = tuple(name for names in REFUSED_BY_REASON.values() for name in names)

# The prelude builds the census set before the guard is up, where the child only counts the
# sockets it constructs (`built`): it asserts that the builds constructed none.
_PRELUDE = (
    "import tests.cross_check_census as census\n"
    "_sockets = len(built)\n"
    f"census_prepared = census.prepare({sorted(EXCLUDED)!r}, {sorted(REFUSED_AT_THE_BOUNDARY)!r})\n"
    "assert len(built) == _sockets, ('the census prelude constructed a socket', built[_sockets:])\n"
)
_PROBE = f"import json as _json\nprint({_TAG!r} + _json.dumps(census.run(census_prepared)))\n"


@pytest.fixture(scope="module")
def report() -> dict[str, Any]:
    """The guarded child's report: its own assertions held, nothing tripped its guard."""
    result = _run_guarded(_PROBE, _PRELUDE)

    assert result.returncode == 0, result.stderr[-6000:]
    assert "WA07-TRIP" not in result.stderr, result.stderr[-6000:]
    lines = result.stdout.splitlines()
    tagged = [line for line in lines if line.startswith(_TAG)]
    assert len(tagged) == 1, result.stdout[-2000:]
    # The guard's own record of a tripped raiser — `Runnable.invoke` on anything but LangGraph's
    # ChannelWrite, a socket, a name lookup, `StateGraph.compile` — printed last: empty.
    assert lines[-1] == "[]", lines[-1]
    found: dict[str, Any] = json.loads(tagged[0][len(_TAG) :])
    return found


def _records(added: dict[str, list[Any]]) -> dict[str, frozenset[str | tuple[str, ...]]]:
    return {
        label: frozenset(record if type(record) is str else tuple(record) for record in records)
        for label, records in added.items()
    }


def _pinned(found: dict[str, Any]) -> tuple[str, tuple[str, ...], dict[str, Any]]:
    """One extraction as the pins read it: outcome, delta keys, ledger records."""
    record = found["record"]
    outcome = PERFORMED if record["performed"] else f"declined: {record['declined']}"
    keys = tuple(found["divergences"][0]) if found["divergences"] else ()
    return outcome, keys, _records(found["ledgers"])


def test_the_cross_check_asked_for_over_the_sample_factories_returns_what_is_pinned(
    report: dict[str, Any],
) -> None:
    """Item (m): per factory of the named set, the outcome, the delta keys and the ledgers.

    The set is named by its exclusion list: every sample factory is either pinned here or left
    out with its reason, so a factory added or removed is red until it is classified, and each
    builder left out as refused at the boundary is extracted and must be refused so. Each
    extraction of the set asked for the cross-check, took the builder-primary path once and
    entered the gate once inside it (asserted in the child, again here); where the gate admitted
    the drawing one drawing was taken, and where the gate declined it none was, the record's
    reason being the gate's own. What each extraction added to the sentinel ledgers is pinned as
    exact sets, nothing was recorded after one extraction ended and before the next began, and the
    seven ledgers every armed body of the set records into (:data:`NODE_BODY_LEDGERS`) are empty
    for every factory, and once the set was built.
    """
    universe = set(report["factories"])
    left_out = {name for names in EXCLUDED_BY_REASON.values() for name in names}

    assert set(OUTCOMES).isdisjoint(left_out), sorted(set(OUTCOMES) & left_out)
    assert set(NEEDS_THE_SUBSTRATE) <= set(OUTCOMES), sorted(NEEDS_THE_SUBSTRATE)
    assert universe == set(OUTCOMES) | left_out, (
        sorted(universe - set(OUTCOMES) - left_out),
        sorted((set(OUTCOMES) | left_out) - universe),
    )
    assert set(report["extractions"]) == universe - set(EXCLUDED), sorted(report["extractions"])
    assert report["not_built"] == {}, report["not_built"]
    # The one fixture built for the builder path only is the module's own table's.
    assert set(EXCLUDED_BY_REASON[BUILDER_PATH_ONLY]) == {
        f"sentinel_subgraphs.{factory.__name__}"
        for factory in sentinel_subgraphs.BUILDER_ONLY.values()
    }
    assert report["ledgers"] == list(LEDGERS), report["ledgers"]
    # No armed body of the set recorded while the set was built and compiled (before the guard),
    # nor during the child's own arms: the seven ledgers hold nothing at either point.
    assert not set(report["at_build"]) & set(NODE_BODY_LEDGERS), report["at_build"]
    assert not set(report["leftover"]) & set(NODE_BODY_LEDGERS), report["leftover"]

    for name, found in report["extractions"].items():
        assert found["error"] is None, (name, found["error"])
        assert found["stray"] == {}, (name, found["stray"])
        assert found["path"] == [1, 1, 0], (name, found["path"])
        assert found["record"]["requested"] is True, (name, found["record"])
        assert (found["record"]["declined"] is None) is found["record"]["performed"], name
        assert len(found["divergences"]) <= 1, (name, found["divergences"])
        assert [] not in found["divergences"], (name, found["divergences"])
        (gate,) = found["gate"]
        if gate is None:
            assert found["drawings"] == 1, (name, found["drawings"])
        else:
            assert found["drawings"] == 0, (name, found["drawings"])
            assert found["record"]["declined"] == gate, (name, found["record"], gate)
        assert not set(found["ledgers"]) & set(NODE_BODY_LEDGERS), (name, found["ledgers"])

    # Each builder left out as refused at the boundary is refused so, before the gate.
    refusals = {
        name: (found["refused"], found["path"], found["drawings"], found["stray"], found["ledgers"])
        for name, found in report["refusals"].items()
    }
    assert refusals == {
        name: (reason, [1, 0, 0], 0, {}, {})
        for reason, names in REFUSED_BY_REASON.items()
        for name in names
    }, refusals

    expected = {
        name: (outcome, keys, LEDGER_RECORDS.get(name, {}))
        for name, (outcome, keys) in OUTCOMES.items()
        if name not in EXCLUDED
    }
    pinned = {name: _pinned(found) for name, found in report["extractions"].items()}
    differing = {
        name: {"found": pinned.get(name), "pinned": expected.get(name)}
        for name in sorted(set(pinned) | set(expected))
        if pinned.get(name) != expected.get(name)
    }
    assert differing == {}, differing


def test_the_census_sees_every_ledger_it_pins_and_counts_the_gate(report: dict[str, Any]) -> None:
    """The census's armed control, in the same child and under the same guard.

    Every ledger the census pins is seeded with one record and the census's own measuring step
    reports that record on that ledger alone; the node-body ledger's recorder — a
    ``SentinelExecutedError`` constructed and never raised — is fired and reported the same way;
    and a record seeded between two measured steps is reported by the second as stray. No node
    runs and no graph is invoked. And the gate count is not vacuous: the first factory of the set,
    extracted by default, is counted taking the builder-primary path, entering no gate, taking no
    drawing, and recording the cross-check as not requested.
    """
    controls = report["controls"]

    assert set(controls["seeded"]) == set(LEDGERS), sorted(controls["seeded"])
    for label in LEDGERS:
        assert controls["seeded"][label] == {label: [census.SEEDED]}, (label, controls["seeded"])
    assert "sentinel_graph.TRIPPED" in NODE_BODY_LEDGERS
    assert controls["fired"] == {"sentinel_graph.TRIPPED": [census.FIRED]}, controls["fired"]
    # A record made between two measured steps is reported by the second, as stray.
    assert controls["between"] == {"stray": {LEDGERS[0]: [census.SEEDED]}, "ledgers": {}}

    default = controls["default"]
    assert default["factory"] == next(iter(report["extractions"])), default["factory"]
    assert default["path"] == [1, 0, 0], default["path"]
    assert (default["gate"], default["drawings"]) == ([], 0), default
    assert default["record"] == {"requested": False, "performed": False, "declined": None}
    assert default["ledgers"] == {}, default["ledgers"]
