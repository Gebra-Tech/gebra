"""Integers outside ±(2⁵³−1) in ``gebra.toml``, on both declaration surfaces (card EX-32).

``tomllib`` bounds only a decimal integer literal by the interpreter's 4300-digit integer-string
limit: a hexadecimal, octal or binary literal parses into an integer of any length, and a
decimal one into an integer of up to 4300 digits. Two routes let such an integer break an
extraction that reads a sidecar, or its rendering (PD-076; each measured on 2026-11-13 before
this card was placed), and this module pins both closed:

* **Records.** Every value a record of the sidecar loader carries reads an integer as the
  ``[runtime]`` records have since EX-19 and as the code surface does
  (:func:`~gebra.annotations.runtime.describe_declared`): itself within ±(2⁵³−1), the I-JSON
  exact range IR-SPEC §6.3 fixes, and named as "an integer outside the I-JSON exact range"
  beyond it. An integer past the digit limit had no text, so the envelope's ``to_json`` raised.
* **The slot check.** The check both surfaces share refuses such a value with its own
  :class:`~gebra.annotations.errors.GebraContractError` — ``slot-value-invalid`` — so the
  sidecar warns (ANNOTATION-API-SPEC §2: "extraction stays total") and the decorator raises the
  error it already raised for ``seed=2**53``. Until EX-32 the check's own refusal rendered the
  number (``ValueError`` past the digit limit) and the ``temperature`` widening called
  ``float()`` (``OverflowError`` past the float range), and neither is the error the sidecar
  and the tool-carried tier catch, so ``gebra.extract()`` raised.

What does not move is pinned beside it: an integer within ±(2⁵³−1) is still carried as itself, a
refusal that renders its number today keeps its message byte for byte, and every other TOML
value kind is carried or named as before. The WA-07 half lives with the fixtures: the new
sidecars are rows of :data:`~tests.sample_workflows.sentinel_sidecars.SIDECAR_FIXTURES`, which
the sidecar tripwire reads, extracts, digests and renders under its guard, and the outsized tool
schema is a node of ``build_probed_tool_graph``, which the resolution tripwire extracts under
its own.
"""

from __future__ import annotations

import re
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Final

import pytest
from langchain_core.tools import StructuredTool

import gebra
from gebra.annotations import ContractErrorReason, GebraContractError, read_sidecar
from gebra.annotations.contract import read_contract
from gebra.extraction import ExtractionEnvelope, ExtractionWarning, ExtractionWarningCode, extract
from gebra.extraction.envelope import to_json
from gebra.ir.models import DeterministicSpec
from tests.sample_workflows import sentinel_contracts as sc
from tests.sample_workflows import sentinel_graph as sg
from tests.sample_workflows import sentinel_resolution as sr
from tests.sample_workflows import sentinel_sidecars as ss

#: How a record names an integer outside ±(2⁵³−1) — the code surface's phrase, written out so
#: the expectation is this module's and not the code's.
NAMED: Final = "an integer outside the I-JSON exact range ±(2**53−1)"

#: The largest integer the canonical form carries exactly (IR-SPEC §6.3).
EXACT: Final = 2**53 - 1

#: Three literals past the digit limit, one per base TOML spells besides decimal.
PAST_THE_LIMIT: Final[dict[str, str]] = {
    "hexadecimal": ss.HEX_PAST_THE_DIGIT_LIMIT,
    "octal": "0o" + "7" * 4934,
    "binary": "0b" + "1" * 14800,
}

#: Each literal's size, as a refusal that cannot render its digits names it.
BITS: Final[dict[str, int]] = {"hexadecimal": 14800, "octal": 14802, "binary": 14800}

#: The token each record position's sidecar text carries where the value goes.
VALUE: Final = "@VALUE@"


@dataclass(frozen=True)
class Position:
    """One place a sidecar record carries the value it found.

    Attributes:
        text: The sidecar, with :data:`VALUE` where the literal goes.
        rule: The record's ``detail["rule"]``.
        path: Where in ``detail`` the value is carried.
    """

    text: str
    rule: str
    path: tuple[str | int, ...]


_ENTRY = f"{ss.SCHEMA_LINE}\n[nodes.plan_step]\n"

#: The five positions the card names — the ``schema`` value, the ``nodes`` value, a node's
#: table, a rejected ``pure`` and ``reads`` — and four more that reach the same reading: a
#: rejected ``effects``, and the ``join_key`` and ``projection`` values a record carries whole.
POSITIONS: Final[dict[str, Position]] = {
    "schema": Position(f"schema = {VALUE}\n", "schema-unknown", ("schema",)),
    "nodes": Position(f"{ss.SCHEMA_LINE}\nnodes = {VALUE}\n", "nodes-table-invalid", ("value",)),
    "a node's table": Position(
        f"{ss.SCHEMA_LINE}\n[nodes]\nplan_step = {VALUE}\n", "entry-not-a-table", ("value",)
    ),
    "pure": Position(f"{_ENTRY}pure = {VALUE}\n", "slot-value-invalid", ("value",)),
    "reads": Position(f"{_ENTRY}reads = {VALUE}\n", "slot-value-invalid", ("value",)),
    "effects": Position(f"{_ENTRY}effects = {VALUE}\n", "slot-value-invalid", ("value",)),
    "join_key": Position(f"{_ENTRY}join_key = {VALUE}\n", "slot-value-invalid", ("value",)),
    "a join_key member": Position(
        f'{_ENTRY}join_key = ["plan", {VALUE}]\n', "slot-value-invalid", ("value", 1)
    ),
    "a projection value": Position(
        f"{_ENTRY}projection = {{ in = {{ query = {VALUE} }}, out = {{}} }}\n",
        "slot-value-invalid",
        ("value", "in", "query"),
    ),
}


def _extract(tmp_path: Path, text: str) -> ExtractionEnvelope:
    sidecar = ss.write_sidecar(tmp_path, text)
    return extract(sg.build_sentinel_graph(), sidecar=sidecar)


def _sidecar_record(envelope: ExtractionEnvelope, rule: str) -> ExtractionWarning:
    """The one ``annotation-invalid`` the loader wrote under ``rule``."""
    (record,) = [
        warning
        for warning in envelope.warnings_of(ExtractionWarningCode.ANNOTATION_INVALID)
        if warning.detail.get("surface") == "sidecar" and warning.detail.get("rule") == rule
    ]
    return record


def _at(detail: Any, path: tuple[str | int, ...]) -> Any:
    carried = detail
    for step in path:
        carried = carried[step]
    return carried


def _renders(envelope: ExtractionEnvelope, *, model_equal: bool = True) -> None:
    """The envelope renders, encodes as UTF-8, and reads back equal to itself.

    ``model_equal=False`` compares the reloaded envelope's own rendering with the first one
    instead: a tool-carried ``args_schema`` holds its arrays as tuples, which reload as lists —
    equal bytes, unequal models — on the tree as found too.
    """
    rendered = to_json(envelope)
    rendered.encode("utf-8")
    reloaded = ExtractionEnvelope.model_validate_json(rendered)
    if model_equal:
        assert reloaded == envelope
    else:
        assert to_json(reloaded) == rendered
    assert envelope.graph_version().startswith("sha256:")


def _no_long_number(message: str) -> None:
    """No run of digits a reader could take for the number: the refusal names it instead."""
    assert re.search(r"\d{20,}", message) is None, message[:200]


# ── Records: every position names such an integer rather than carrying it ────────────────


@pytest.mark.parametrize("literal", sorted(PAST_THE_LIMIT))
@pytest.mark.parametrize("position", sorted(POSITIONS))
def test_an_integer_past_the_digit_limit_is_named_in_every_record(
    tmp_path: Path, position: str, literal: str
) -> None:
    """Extraction returns, the record names the value, and the envelope renders and reloads."""
    where = POSITIONS[position]

    envelope = _extract(tmp_path, where.text.replace(VALUE, PAST_THE_LIMIT[literal]))

    assert _at(_sidecar_record(envelope, where.rule).detail, where.path) == NAMED
    _renders(envelope)


#: Decimal literals each side of ±(2⁵³−1), and the longest decimal the parser admits: each is
#: rendered by the interpreter, and only those outside the exact range are named.
DECIMALS: Final[dict[str, tuple[str, object]]] = {
    "2**53-1": (str(EXACT), EXACT),
    "-(2**53-1)": (str(-EXACT), -EXACT),
    "2**53": (str(EXACT + 1), NAMED),
    "-(2**53)": (str(-EXACT - 1), NAMED),
    "2**60": (str(2**60), NAMED),
    "4300 digits": ("9" * 4300, NAMED),
    "-(4300 digits)": ("-" + "9" * 4300, NAMED),
}


@pytest.mark.parametrize("literal", sorted(DECIMALS))
@pytest.mark.parametrize("position", sorted(POSITIONS))
def test_a_record_carries_an_exact_integer_and_names_one_beyond_the_range(
    tmp_path: Path, position: str, literal: str
) -> None:
    """The bound is ±(2⁵³−1), tested from both sides: an integer the canonical form carries
    exactly is carried as itself, as before EX-32; one beyond it is named, as the ``[runtime]``
    records and the code surface name it — including an integer the interpreter can render,
    which these records carried until EX-32."""
    where = POSITIONS[position]
    text, expected = DECIMALS[literal]

    envelope = _extract(tmp_path, where.text.replace(VALUE, text))

    assert _at(_sidecar_record(envelope, where.rule).detail, where.path) == expected
    _renders(envelope)


@pytest.mark.parametrize(
    ("toml", "carried"),
    [
        ('"plan_step"', "plan_step"),
        ("true", True),
        ("false", False),
        ("0", 0),
        ("-1", -1),
        ("0.5", 0.5),
        ("1e308", 1e308),
        ("inf", "a non-finite TOML float (inf)"),
        ("-inf", "a non-finite TOML float (-inf)"),
        ("nan", "a non-finite TOML float (nan)"),
        ("2026-08-02", "a datetime:date"),
        ("2026-08-02T10:00:00", "a datetime:datetime"),
        ("2026-08-02T10:00:00Z", "a datetime:datetime"),
        ("10:00:00", "a datetime:time"),
        ("[1, 2]", "a builtins:list"),
    ],
)
def test_every_other_value_kind_is_carried_as_before(
    tmp_path: Path, toml: str, carried: object
) -> None:
    """Only integers outside ±(2⁵³−1) moved: every other TOML value kind a record can meet is
    carried as itself or named by its kind exactly as before EX-32 (the as-found reading,
    written out)."""
    envelope = _extract(tmp_path, f"{ss.SCHEMA_LINE}\nnodes = {toml}\n")

    assert _sidecar_record(envelope, "nodes-table-invalid").detail["value"] == carried


# ── The slot check: its own error on both surfaces ────────────────────────────────────────


@dataclass(frozen=True)
class SlotCase:
    """A slot value the shared check refuses, on the sidecar.

    Attributes:
        line: The ``[nodes.plan_step]`` line.
        slot: The slot it is refused for.
        names: What the refusal says in place of the number.
    """

    line: str
    slot: str
    names: str


_HEX = ss.HEX_PAST_THE_DIGIT_LIMIT
_DEC310 = ss.DECIMAL_PAST_THE_FLOAT_RANGE
_TOO_LARGE_FOR_A_FLOAT = "temperature is an integer too large in magnitude to be a float"

SLOT_CASES: Final[dict[str, SlotCase]] = {
    **{
        f"seed, {literal}": SlotCase(
            f"deterministic = {{ seed = {PAST_THE_LIMIT[literal]} }}",
            "deterministic",
            f"seed is an integer of {BITS[literal]} bits, too long to render as digits, "
            "outside the I-JSON exact integer range",
        )
        for literal in sorted(PAST_THE_LIMIT)
    },
    "temperature, 310 digits": SlotCase(
        f"deterministic = {{ seed = 1, temperature = {_DEC310} }}",
        "deterministic",
        _TOO_LARGE_FOR_A_FLOAT,
    ),
    "temperature, -(310 digits)": SlotCase(
        f"deterministic = {{ seed = 1, temperature = -{_DEC310} }}",
        "deterministic",
        _TOO_LARGE_FOR_A_FLOAT,
    ),
    "temperature, hexadecimal": SlotCase(
        f"deterministic = {{ seed = 1, temperature = {_HEX} }}",
        "deterministic",
        _TOO_LARGE_FOR_A_FLOAT,
    ),
    "args_schema member": SlotCase(
        f"args_schema = {{ maximum = {_HEX} }}",
        "args_schema",
        "args_schema.maximum is an integer of 14800 bits, too long to render as digits",
    ),
    "args_schema array item": SlotCase(
        f"args_schema = {{ enum = [1, {_HEX}] }}",
        "args_schema",
        "args_schema.enum[1] is an integer of 14800 bits, too long to render as digits",
    ),
    "args_schema nested member": SlotCase(
        f"args_schema = {{ properties = {{ a = {{ default = {_HEX} }} }} }}",
        "args_schema",
        "args_schema.properties.a.default is an integer of 14800 bits, too long to render",
    ),
}


@pytest.mark.parametrize("case", sorted(SLOT_CASES))
def test_the_sidecar_warns_where_the_slot_check_refuses_and_extraction_completes(
    tmp_path: Path, case: str
) -> None:
    """The slot's ``annotation-invalid`` record, the slot left unset, and an envelope that
    renders: ANNOTATION-API-SPEC §2's "extraction stays total", for a number the check could not
    render and a temperature it could not widen."""
    slot_case = SLOT_CASES[case]
    text = f"{_ENTRY}{slot_case.line}\n"

    envelope = _extract(tmp_path, text)

    record = _sidecar_record(envelope, "slot-value-invalid")
    assert (record.node, record.slots) == ("plan_step", (slot_case.slot,))
    assert record.detail["reason"] == "slot-value-invalid"
    assert slot_case.names in record.message
    _no_long_number(record.message)
    assert (
        read_sidecar(ss.write_sidecar(tmp_path / "again", text))
        .entries["plan_step"]
        .declared_slots()
        == ()
    )
    _renders(envelope)


#: The same values on the decorator surface: (call, slot, what the refusal says in their place).
DECORATOR_CASES: Final[dict[str, tuple[Callable[[], object], str, str]]] = {
    "deterministic(seed=16**3700)": (
        lambda: gebra.deterministic(seed=16**3700),
        "deterministic",
        "seed is an integer of 14801 bits, too long to render as digits",
    ),
    "deterministic(seed=-(16**3700))": (
        lambda: gebra.deterministic(seed=-(16**3700)),
        "deterministic",
        "seed is a negative integer of 14801 bits, too long to render as digits",
    ),
    "contract(deterministic={seed: 16**3700})": (
        lambda: gebra.contract(deterministic={"seed": 16**3700}),
        "deterministic",
        "seed is an integer of 14801 bits, too long to render as digits",
    ),
    "deterministic(seed=1, temperature=10**309)": (
        lambda: gebra.deterministic(seed=1, temperature=10**309),
        "deterministic",
        _TOO_LARGE_FOR_A_FLOAT,
    ),
    "deterministic(seed=1, temperature=-(10**309))": (
        lambda: gebra.deterministic(seed=1, temperature=-(10**309)),
        "deterministic",
        _TOO_LARGE_FOR_A_FLOAT,
    ),
    "contract(deterministic={seed: 1, temperature: 16**3700})": (
        lambda: gebra.contract(deterministic={"seed": 1, "temperature": 16**3700}),
        "deterministic",
        _TOO_LARGE_FOR_A_FLOAT,
    ),
    "contract(args_schema={maximum: 16**3700})": (
        lambda: gebra.contract(args_schema={"maximum": 16**3700}),
        "args_schema",
        "args_schema.maximum is an integer of 14801 bits, too long to render as digits",
    ),
    "contract(args_schema={enum: [1, 16**3700]})": (
        lambda: gebra.contract(args_schema={"enum": [1, 16**3700]}),
        "args_schema",
        "args_schema.enum[1] is an integer of 14801 bits, too long to render as digits",
    ),
}


@pytest.mark.parametrize("case", sorted(DECORATOR_CASES))
def test_the_decorator_surface_raises_its_own_error_for_the_same_values(case: str) -> None:
    """§1's grade for the shared check: ``GebraContractError`` at decoration time, as for
    ``seed=2**53`` — never the interpreter's ``ValueError`` or ``OverflowError``."""
    make, slot, names = DECORATOR_CASES[case]

    with pytest.raises(GebraContractError) as caught:
        make()

    assert caught.value.reason is ContractErrorReason.SLOT_VALUE_INVALID
    assert caught.value.slot == slot
    assert names in str(caught.value)
    _no_long_number(str(caught.value))


#: The hooks a comparison or a format spec needs an argument for, when a control calls them.
_HOOK_ARGUMENTS: Final[dict[str, tuple[object, ...]]] = {
    **{name: (0,) for name in ("__lt__", "__le__", "__gt__", "__ge__", "__eq__", "__ne__")},
    "__format__": ("",),
}


def _fire(klass: type[int], value: int, name: str) -> object:
    """Call one hook as the class defines it — the control's own, deliberate use of it."""
    return getattr(klass, name)(value, *_HOOK_ARGUMENTS.get(name, ()))


@pytest.mark.parametrize(
    "entry", ["outsized-int-seed", "outsized-int-args-schema-member", "outsized-int-temperature"]
)
def test_the_check_refuses_an_int_subclass_on_its_exact_copy_running_none_of_its_hooks(
    entry: str,
) -> None:
    """The check works on the exact ``int`` ``int.__index__`` takes, so an author's ``int``
    subclass gets the refusal and none of its hooks runs: every rendering, comparison and
    conversion of ``OutsizedInt`` raises this suite's sentinel, which would replace the
    ``GebraContractError`` (the decorator tripwire runs the same rows under its guard). The
    control fires every hook, ``__float__`` at ``temperature`` excepted — there the widening's
    ``float()`` runs a subclass's own ``__float__`` on every tree, so that one is ``int``'s."""
    with pytest.raises(GebraContractError) as caught:
        sc.REFUSED_DECORATIONS[entry]()
    assert caught.value.reason is ContractErrorReason.SLOT_VALUE_INVALID

    armed = sc.OutsizedInt(16**3700)
    for name in sc.OUTSIZED_INT_HOOKS:
        with pytest.raises(sc.ContractSentinelError):
            _fire(sc.OutsizedInt, armed, name)
    at_temperature = sc.OutsizedTemperature(10**309)
    for name in sc.OUTSIZED_INT_HOOKS:
        if name == "__float__":
            with pytest.raises(OverflowError):
                float(at_temperature)
            continue
        with pytest.raises(sc.ContractSentinelError):
            _fire(sc.OutsizedTemperature, at_temperature, name)


class _OwnOverflowInt(int):
    """An ``int`` of a value a float holds whose own ``__float__`` raises ``OverflowError``."""

    def __float__(self) -> float:
        raise OverflowError("its own conversion")


class _IntClaimant:
    """Not an ``int``: its ``__class__`` claims one, and its ``__float__`` raises."""

    @property  # type: ignore[misc]
    def __class__(self) -> type:
        return int

    def __float__(self) -> float:
        raise OverflowError("the claimant's conversion")


class _HalfInt(int):
    """An ``int`` past the float range whose own ``__float__`` answers ``0.5``."""

    def __float__(self) -> float:
        return 0.5


def test_only_an_integer_no_float_can_hold_is_refused_at_temperature() -> None:
    """The new refusal is decided on the value's real type and exact value: an ``int`` subclass
    whose own ``__float__`` raises for a value a float holds, and an object that only claims to
    be an ``int``, keep the ``OverflowError`` they raised before EX-32; an ``int`` subclass past
    the range is refused; one whose own ``__float__`` answers is widened to that answer, as
    before (the as-found outcomes, measured on both trees)."""

    def target() -> None:
        raise AssertionError("never invoked")

    with pytest.raises(OverflowError, match="its own conversion"):
        gebra.deterministic(seed=1, temperature=_OwnOverflowInt(1))
    with pytest.raises(OverflowError, match="the claimant's conversion"):
        sc.untyped.deterministic(seed=1, temperature=_IntClaimant())
    with pytest.raises(GebraContractError) as caught:
        gebra.deterministic(seed=1, temperature=type("Big", (int,), {})(10**309))
    assert _TOO_LARGE_FOR_A_FLOAT in str(caught.value)
    declared = read_contract(gebra.deterministic(seed=1, temperature=_HalfInt(10**309))(target))
    assert declared is not None
    assert declared.deterministic == DeterministicSpec(seed=1, temperature=0.5)


def test_a_refusal_that_rendered_its_number_keeps_its_message(tmp_path: Path) -> None:
    """The refusals that rendered before EX-32 are byte-identical: a number the interpreter can
    render is still shown in full, on both surfaces (the messages written out as found)."""
    refusal = (
        "seed is 9007199254740992, outside the I-JSON exact integer range ±(2**53−1) "
        "(IR-SPEC §6.3; PD-004). The value is serialized into the IR and digested, so a number "
        "JSON cannot round-trip exactly could not be carried"
    )
    with pytest.raises(GebraContractError) as caught:
        gebra.deterministic(seed=2**53)
    assert str(caught.value) == refusal

    text = ss.SIDECAR_FIXTURES["out_of_range_seed"].text
    assert isinstance(text, str)
    envelope = _extract(tmp_path, text)
    record = _sidecar_record(envelope, "slot-value-invalid")
    assert record.message == (
        "the sidecar entry for 'act_step' declares 'deterministic' in a form the slot does not "
        f"carry: {refusal}. The slot is left unset"
    )

    longest = 10**4299  # 4300 digits: the interpreter's limit, and still rendered
    with pytest.raises(GebraContractError) as caught:
        gebra.contract(args_schema={"maximum": longest})
    assert str(caught.value).startswith(f"args_schema.maximum is {longest}, outside the I-JSON")


def test_a_temperature_within_the_float_range_is_still_widened(tmp_path: Path) -> None:
    """The ``OverflowError`` is the only new refusal: an integer ``temperature`` a float can hold
    is widened as before, on both surfaces, and a non-finite float keeps its own refusal."""

    def target() -> None:
        raise AssertionError("never invoked")

    declared = read_contract(gebra.deterministic(seed=1, temperature=2**60)(target))
    assert declared is not None
    assert declared.deterministic == DeterministicSpec(seed=1, temperature=float(2**60))

    reading = read_sidecar(
        ss.write_sidecar(tmp_path, f"{_ENTRY}deterministic = {{ seed = 1, temperature = 10 }}\n")
    )
    assert reading.entries["plan_step"].deterministic == DeterministicSpec(seed=1, temperature=10.0)

    with pytest.raises(GebraContractError) as caught:
        gebra.deterministic(seed=1, temperature=float("inf"))
    assert str(caught.value) == (
        "temperature is inf; JSON has no form for it, so it could not be serialized into the IR "
        "or digested"
    )


# ── The tool-carried tier reads a schema through the same check ──────────────────────────


def test_a_tool_schema_integer_past_the_digit_limit_is_the_tiers_warning() -> None:
    """§1's tool-carried ``args_schema`` is normalized through the shared check, which now
    refuses such an integer with its own error: the tier declares nothing, its record names the
    tool and why, and the envelope renders — where ``gebra.extract()`` raised until EX-32. The
    schema the author's code produced is read on the exact copy ``int.__index__`` takes:
    ``armed_outsized_schema_tool`` holds the integer as an ``ArmedOutsizedInt``, none of whose
    hooks runs. The tools' implementations and that integer's hooks are armed, and the controls
    at the end fire each of them."""
    del sr.TRIPPED[:]

    envelope = extract(sr.build_probed_tool_graph())

    for node in ("outsized_schema_tool", "armed_outsized_schema_tool"):
        (record,) = [
            warning
            for warning in envelope.warnings_for(node)
            if warning.code is ExtractionWarningCode.ANNOTATION_INVALID
        ]
        assert record.detail["rule"] == "tool-schema-unreadable"
        assert (
            "args_schema.maximum is an integer of 14801 bits, too long to render"
            in (record.detail["why"])
        )
        _no_long_number(record.message)
    _renders(envelope, model_equal=False)
    assert sr.TRIPPED == []

    graph = sr.build_probed_tool_graph()
    tool = graph.nodes["outsized_schema_tool"].runnable
    assert isinstance(tool, StructuredTool)
    assert tool.func is not None
    with pytest.raises(sr.ResolutionSentinelError):
        tool.func()  # the armed control: the body does trip when it is called
    assert sr.TRIPPED == ["outsized_schema_tool.impl"]
    del sr.TRIPPED[:]
    armed = graph.nodes["armed_outsized_schema_tool"].runnable
    assert isinstance(armed, StructuredTool)
    assert armed.func is not None
    with pytest.raises(sr.ResolutionSentinelError):
        armed.func()
    assert sr.TRIPPED == ["armed_outsized_schema_tool.impl"]
    del sr.TRIPPED[:]
    assert isinstance(armed.args_schema, dict)
    held = armed.args_schema["maximum"]
    assert type(held) is sr.ArmedOutsizedInt
    for name in sr.OUTSIZED_INT_HOOKS:
        with pytest.raises(sr.ResolutionSentinelError):
            _fire(sr.ArmedOutsizedInt, held, name)
    assert sr.TRIPPED == [f"ArmedOutsizedInt.{name}" for name in sr.OUTSIZED_INT_HOOKS]
    del sr.TRIPPED[:]
