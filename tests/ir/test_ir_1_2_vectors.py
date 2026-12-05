"""The IR 1.2 conformance and nesting vectors — card IR-10 (DEC-39 §3.2, DEC-40 §3.8, DEC-43 §3.5).

The vectors live in ``tests/ir/golden/ir-1.2/`` (its README is the authority for what each one
pins and states the count). This module holds what the vectors are checked *for*, beside the
byte-for-byte re-derivation ``tests/ir/test_canonical.py`` runs over every triple:

1. **The set.** :data:`VECTORS` lists one vector per ruled construct; the README's count line and
   table, and the files on disk, are that list exactly.
2. **H3** (IR-SPEC §7, as activated at 1.2 — DEC-39 §3.2). On the nesting vectors, the
   containment read off the document's own structure equals the proper segment-prefix relation
   over its ids, both ways; the breach vector is refused with the ruled error, and its repaired
   twin passes the check.
3. **Stamping** (IR-SPEC §8's minimal-stamping policy, §2.5 note 7's floor). Each 1.2 vector is
   stamped ``"1.2"`` and needs ``"1.2"``; with its 1.2 construct removed it needs the lower minor
   its README row names — loaded at that minor, and refused below it. Where the construct is
   extraction-populated, the hand removal equals :func:`gebra.ir.down_project` apart from the stamp.
4. **The refusals** (the DEC-22 pattern): each refused vector is refused through every ingestion
   path the package ships, naming its cause.
5. **What each part-B vector records**, beyond its bytes: the two comparators (13), one edge and
   one group (08), the agreeing ``codomain`` collapsing (15), the managed entry's object form and
   its down-projection to its companion (16), the barrier's down-projection to the 1.1 bytes (12).

Everything is pure data (WA-07): committed YAML and JSON read off disk, validated and
canonicalized; nothing is extracted, imported from a workflow, or executed.
"""

from __future__ import annotations

import copy
import json
import re
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Final

import pytest
import yaml
from pydantic import ValidationError

from gebra.ir import (
    IR_VERSIONS,
    IrVersion,
    WorkflowIR,
    canonical_bytes,
    down_project,
    graph_version,
    load_json,
    load_yaml,
    lowest_ir_version,
    read_ir,
)

VECTOR_DIR: Final = Path(__file__).parent / "golden" / "ir-1.2"
README: Final = VECTOR_DIR / "README.md"

Document = dict[str, Any]


# ── Removing a vector's 1.2 construct (the stamping box), as edits of the authored tree ────


def _nodes(document: Document) -> Iterator[Document]:
    """Every node of the document's top level (the vectors carry part-B constructs there)."""
    yield from document["nodes"]


def _without_subgraphs(document: Document) -> Document:
    for node in _nodes(document):
        node.pop("subgraph", None)
    return document


def _without_projection_and_subgraph(document: Document) -> Document:
    for node in _nodes(document):
        node.pop("subgraph", None)
        node.get("annotations", {}).pop("projection", None)
    return document


def _without_barriers(document: Document) -> Document:
    for node in _nodes(document):
        node.pop("barriers", None)
    return document


def _without_codomain(document: Document) -> Document:
    for edge in document["edges"]:
        edge.pop("codomain", None)
    return document


def _without_managed_entries(document: Document) -> Document:
    """DEC-43 §3.5: the whole entry, and the ``state`` member it empties — never the flag."""
    state = {
        key: value
        for key, value in document.get("state", {}).items()
        if not (isinstance(value, dict) and value.get("managed") is True)
    }
    document.pop("state", None)
    if state:
        document["state"] = state
    return document


def _without_join_key(document: Document) -> Document:
    for node in _nodes(document):
        annotations = node.get("annotations", {})
        annotations.pop("join_key", None)
        if "annotations" in node and not annotations:
            node.pop("annotations")
    return document


def _carries_a_segment(node_id: str, *kinds: str) -> bool:
    return any(segment.startswith(f"%{kind}[") for segment in node_id.split("/") for kind in kinds)


def _without_frame_children(document: Document) -> Document:
    """IR-SPEC §8: every node whose id carries an ``assign``/``each`` segment, with its edges."""
    removed = {
        node["id"] for node in _nodes(document) if _carries_a_segment(node["id"], "assign", "each")
    }
    document["nodes"] = [node for node in _nodes(document) if node["id"] not in removed]
    document["edges"] = [
        edge
        for edge in document["edges"]
        if edge["from"] not in removed and edge.get("to") not in removed
    ]
    return document


def _leaf_renamed(document: Document) -> Document:
    """The ``leaf`` token removed: the node written under the user segment ``%25leaf[0]`` —
    the same text as a user name, whose ``%`` escapes (IR-SPEC §5.1–§5.2), so it carries no
    token and needs nothing newer."""
    renamed = json.loads(json.dumps(document).replace('"%leaf[0]"', '"%25leaf[0]"'))
    assert isinstance(renamed, dict)
    return renamed


# ── The vector set ────────────────────────────────────────────────────────────────────────


@dataclass(frozen=True)
class Vector:
    """One IR-10 vector, as the README's table row states it."""

    name: str
    #: ``"1.2"`` or ``"1.0"`` for an accepted vector; ``None`` for a refused one.
    stamp: IrVersion | None
    #: The minor its document needs once its 1.2 construct is removed (1.2 vectors only).
    removed_floor: IrVersion | None = None
    remove: Callable[[Document], Document] | None = None
    #: Whether the IR-SPEC §8 down-projection removes the construct (extraction-populated).
    projected_away: bool = False
    #: The ruled error a loader names, for a refused vector.
    refusal: str | None = None


def _accepted(
    name: str,
    removed_floor: IrVersion,
    remove: Callable[[Document], Document],
    *,
    projected_away: bool,
) -> Vector:
    return Vector(name, "1.2", removed_floor, remove, projected_away)


VECTORS: Final[tuple[Vector, ...]] = (
    _accepted("01-subgraph-own-wiring", "1.0", _without_subgraphs, projected_away=True),
    _accepted("02-two-level-nesting", "1.0", _without_subgraphs, projected_away=True),
    _accepted("03-sibling-subgraphs", "1.0", _without_subgraphs, projected_away=True),
    _accepted("04-projection", "1.0", _without_projection_and_subgraph, projected_away=False),
    _accepted("05-dynamic-edge-in-child", "1.0", _without_subgraphs, projected_away=True),
    Vector(
        "06-containment-breach",
        None,
        refusal="subgraph.nodes[1] has the id 'booking/confirm', which does not carry its "
        "carrier's id 'book' as a proper segment-prefix",
    ),
    _accepted("07-barriers-two-groups", "1.0", _without_barriers, projected_away=True),
    _accepted("08-barrier-beside-plain-edge", "1.0", _without_barriers, projected_away=True),
    Vector("09-one-member-list-no-entry", "1.0"),
    Vector("10-one-member-group", None, refusal="barriers[0] has 1 member(s)"),
    Vector("11-empty-group", None, refusal="barriers[0] has 0 member(s)"),
    _accepted("12-barriers-down-project", "1.1", _without_barriers, projected_away=True),
    _accepted("13-barrier-comparators", "1.0", _without_barriers, projected_away=True),
    _accepted("14-codomain-distinct", "1.0", _without_codomain, projected_away=True),
    Vector("15-codomain-agreeing", "1.0"),
    _accepted("16-managed-entry", "1.0", _without_managed_entries, projected_away=True),
    _accepted("17-join-key-scalar", "1.0", _without_join_key, projected_away=False),
    _accepted("18-join-key-list", "1.0", _without_join_key, projected_away=False),
    _accepted("19-assign-frame", "1.0", _without_frame_children, projected_away=True),
    _accepted("20-each-frame", "1.0", _without_frame_children, projected_away=True),
    _accepted("21-leaf-root", "1.0", _leaf_renamed, projected_away=False),
)

BY_NAME: Final = {vector.name: vector for vector in VECTORS}
ONE_POINT_TWO: Final = tuple(vector for vector in VECTORS if vector.stamp == "1.2")
REFUSED: Final = tuple(vector for vector in VECTORS if vector.stamp is None)

#: The two companions: each the older document of its vector's format-migration pair (§8).
COMPANIONS: Final = {
    "12-barriers-down-project": "12-barriers-down-project.older",
    "16-managed-entry": "16-managed-entry.older",
}

#: The nesting vectors H3 is read on (box 2 names one level, two levels and siblings).
NESTING: Final = (
    "01-subgraph-own-wiring",
    "02-two-level-nesting",
    "03-sibling-subgraphs",
    "04-projection",
    "05-dynamic-edge-in-child",
)


def _authored(name: str) -> Document:
    document: Document = yaml.safe_load(
        (VECTOR_DIR / f"{name}.authored.yaml").read_text(encoding="utf-8")
    )
    return document


def _refused(name: str) -> Document:
    document: Document = yaml.safe_load(
        (VECTOR_DIR / f"{name}.refused.yaml").read_text(encoding="utf-8")
    )
    return document


def _load(document: Document) -> WorkflowIR:
    """JSON-mode ingestion, the IR-SPEC §2.5 note-4 route."""
    return WorkflowIR.model_validate_json(json.dumps(document))


def _without_stamp(ir: WorkflowIR) -> bytes:
    """Canonical bytes apart from ``ir_version`` — the format-migration pair's comparison (§8)."""
    tree = json.loads(canonical_bytes(ir))
    tree.pop("ir_version")
    return json.dumps(tree, sort_keys=True, ensure_ascii=False).encode("utf-8")


def _restamped(document: Document, stamp: str) -> Document:
    return {**document, "ir_version": stamp}


# ── 1. The set: one vector per ruled construct, stated in the README ─────────────────────


def _readme_rows() -> list[str]:
    """The vector names in the README's count table, in order."""
    rows: list[str] = []
    for line in README.read_text(encoding="utf-8").splitlines():
        match = re.match(r"^\| (\d\d) \| `([^`]+)` \|", line)
        if match:
            assert match.group(2).startswith(match.group(1) + "-"), line
            rows.append(match.group(2))
    return rows


def test_the_readme_states_the_count_and_lists_every_vector() -> None:
    """Box 1: "the vector count equals the ruled construct count, stated in the vectors' README"."""
    text = README.read_text(encoding="utf-8")
    stated = re.findall(r"(\d+) ruled constructs, (\d+) vectors", text)

    assert stated == [(str(len(VECTORS)), str(len(VECTORS)))]
    assert _readme_rows() == [vector.name for vector in VECTORS]


def test_the_files_on_disk_are_the_vector_set_and_its_two_companions() -> None:
    """Nothing unlisted, nothing missing: a triple per accepted vector and per companion, one
    ``.refused.yaml`` per refused vector, and the README."""
    expected = {"README.md"}
    for vector in VECTORS:
        if vector.stamp is None:
            expected.add(f"{vector.name}.refused.yaml")
        else:
            expected |= {f"{vector.name}.{part}" for part in ("authored.yaml", "canonical.json")}
            expected.add(f"{vector.name}.digest")
    for companion in COMPANIONS.values():
        expected |= {
            f"{companion}.{part}" for part in ("authored.yaml", "canonical.json", "digest")
        }

    assert {path.name for path in VECTOR_DIR.iterdir()} == expected


# ── 2. H3: containment equals the proper segment-prefix relation ──────────────────────────


def _containment(
    nodes: list[Document], carriers: tuple[str, ...] = ()
) -> Iterator[tuple[str, str]]:
    """``(node id, carrier id)`` for every node beneath every carrier, read off the nesting."""
    for node in nodes:
        for carrier in carriers:
            yield node["id"], carrier
        if "subgraph" in node:
            yield from _containment(node["subgraph"]["nodes"], (*carriers, node["id"]))


def _ids(nodes: list[Document]) -> Iterator[str]:
    for node in nodes:
        yield node["id"]
        if "subgraph" in node:
            yield from _ids(node["subgraph"]["nodes"])


def _proper_segment_prefix(prefix: str, node_id: str) -> bool:
    head, tail = prefix.split("/"), node_id.split("/")
    return len(head) < len(tail) and tail[: len(head)] == head


def _prefix_relation(ids: list[str]) -> set[tuple[str, str]]:
    return {(a, b) for a in ids for b in ids if _proper_segment_prefix(b, a)}


@pytest.mark.parametrize("name", NESTING)
def test_h3_containment_is_the_prefix_relation_on_every_nesting_vector(name: str) -> None:
    """IR-SPEC §7 (H3), activated at 1.2: ``o ⊑ o'`` iff ``ε(o')``'s id is a proper path prefix of
    ``ε(o)``'s — read here over the loaded document, in both directions. The vectors carry no
    LCEL fragment, so subgraph nesting is the only containment they hold."""
    canonical = json.loads(canonical_bytes(_load(_authored(name))))
    ids = list(_ids(canonical["nodes"]))
    contained = set(_containment(canonical["nodes"]))

    assert len(ids) == len(set(ids))  # unique over every level (DEC-39 §3.2)
    assert contained, "a nesting vector nests"
    assert contained == _prefix_relation(ids)


def test_h3_the_nesting_vectors_cover_one_level_two_levels_and_siblings() -> None:
    """Box 2's three shapes, by what the documents hold, not by their names."""
    depths: dict[str, int] = {}
    for name in NESTING:
        contained = set(_containment(_authored(name)["nodes"]))
        depths[name] = max(
            sum(1 for node, _ in contained if node == node_id) for node_id, _ in contained
        )
    assert depths["01-subgraph-own-wiring"] == 1
    assert depths["02-two-level-nesting"] == 2

    siblings = _authored("03-sibling-subgraphs")
    children = {
        node["id"]: [child["id"].split("/")[-1] for child in node["subgraph"]["nodes"]]
        for node in siblings["nodes"]
        if "subgraph" in node
    }
    assert children == {"hotels": ["search", "book"], "flights": ["search", "book"]}


def test_h3_a_sibling_child_is_contained_in_its_own_carrier_only() -> None:
    """Two prefixes, two identities (DEC-39 §3.2): ``flights/search`` lies beneath ``flights``
    and not beneath ``hotels``, though both children name a node ``search``."""
    contained = set(_containment(_authored("03-sibling-subgraphs")["nodes"]))

    assert ("flights/search", "flights") in contained
    assert ("flights/search", "hotels") not in contained
    assert ("hotels/search", "hotels") in contained


def _python_mode(value: Any) -> Any:
    """Lists → tuples, recursively — the Python-mode input strict mode wants (§2.5 note 4)."""
    if isinstance(value, list):
        return tuple(_python_mode(item) for item in value)
    if isinstance(value, dict):
        return {key: _python_mode(item) for key, item in value.items()}
    return value


def _refusals_everywhere(document: Document, path: Path) -> list[str]:
    """Each ingestion path's refusal text: the constructor, ``model_validate`` in both modes,
    ``load_json``, ``load_yaml`` and ``read_ir`` over the committed file itself."""
    text = json.dumps(document)
    attempts: list[Callable[[], object]] = [
        lambda: WorkflowIR(**_python_mode(document)),
        lambda: WorkflowIR.model_validate(_python_mode(document)),
        lambda: WorkflowIR.model_validate_json(text),
        lambda: load_json(WorkflowIR, text),
        lambda: load_yaml(WorkflowIR, path.read_text(encoding="utf-8")),
        lambda: read_ir(path),
    ]
    messages: list[str] = []
    for attempt in attempts:
        with pytest.raises(ValidationError) as raised:
            attempt()
        messages.append(str(raised.value))
    return messages


@pytest.mark.parametrize("vector", REFUSED, ids=lambda vector: vector.name)
def test_each_refused_vector_is_refused_everywhere_with_the_ruled_error(vector: Vector) -> None:
    """The DEC-22 pattern: refused at load, named, never repaired — six ingestion paths, one
    error each, the record that rules it cited."""
    path = VECTOR_DIR / f"{vector.name}.refused.yaml"
    assert vector.refusal is not None
    record = "DEC-39" if vector.name.startswith("06-") else "DEC-40"

    for message in _refusals_everywhere(_refused(vector.name), path):
        assert "1 validation error" in message
        assert vector.refusal in message
        assert record in message


def test_h3_the_breach_is_a_string_prefix_and_not_a_segment_prefix() -> None:
    """Vector 06's id starts with its carrier's name, so only the segment reading refuses it:
    ``booking/confirm`` begins with ``book`` but not with ``book/`` (IR-SPEC §3.8: "a proper
    segment-prefix over the §5.1 delimiter")."""
    child = _refused("06-containment-breach")["nodes"][1]["subgraph"]["nodes"][1]["id"]

    assert child.startswith("book")
    assert not _proper_segment_prefix("book", child)


def test_h3_the_breach_repaired_loads_and_passes_the_check() -> None:
    """The refusal is the containment rule and nothing else: write the child under its carrier's
    prefix and the same document loads, with containment equal to the prefix relation."""
    repaired = json.loads(
        json.dumps(_refused("06-containment-breach")).replace('"booking/confirm"', '"book/confirm"')
    )
    canonical = json.loads(canonical_bytes(_load(repaired)))
    ids = list(_ids(canonical["nodes"]))

    assert set(_containment(canonical["nodes"])) == _prefix_relation(ids)
    assert ("book/confirm", "book") in set(_containment(canonical["nodes"]))


def test_a_child_level_is_floored_as_a_document_of_its_own() -> None:
    """Vector 05's child, read as a document of its own level (IR-SPEC §1.1 "level"), needs
    ``"1.1"`` for its ``dynamic`` edge: admitted there, refused at ``"1.0"``. The floor reads
    every level, so the whole document's floor is the ``subgraph`` it is carried in."""
    child = _authored("05-dynamic-edge-in-child")["nodes"][1]["subgraph"]

    assert lowest_ir_version(_load({"ir_version": "1.1", **child})) == "1.1"
    with pytest.raises(ValidationError, match="1.1"):
        _load({"ir_version": "1.0", **child})
    assert lowest_ir_version(_load(_authored("05-dynamic-edge-in-child"))) == "1.2"


# ── 3. Stamping: "1.2" iff a 1.2 construct is present; removed, the lower minor ───────────


@pytest.mark.parametrize("vector", ONE_POINT_TWO, ids=lambda vector: vector.name)
def test_each_1_2_vector_stamps_1_2_and_restamps_lower_with_its_construct_removed(
    vector: Vector,
) -> None:
    """Box 4. Stamped ``"1.2"`` and needing it; its 1.2 construct removed, the document needs the
    lower minor its README row names — admitted stamped there, and refused one minor below (the
    floor is that minor, not merely at or below it)."""
    assert vector.remove is not None and vector.removed_floor is not None
    authored = _authored(vector.name)
    ir = _load(authored)
    assert ir.ir_version == "1.2"
    assert lowest_ir_version(ir) == "1.2"

    removed = vector.remove(copy.deepcopy(authored))
    restamped = _load(_restamped(removed, vector.removed_floor))

    assert lowest_ir_version(restamped) == vector.removed_floor
    assert lowest_ir_version(_load(removed)) == vector.removed_floor  # the "1.2" twin, over-stamped
    below = IR_VERSIONS.index(vector.removed_floor) - 1
    if below >= 0:
        with pytest.raises(ValidationError, match=r"ir_version"):
            _load(_restamped(removed, IR_VERSIONS[below]))


@pytest.mark.parametrize("vector", ONE_POINT_TWO, ids=lambda vector: vector.name)
def test_the_down_projection_removes_exactly_the_extraction_populated_constructs(
    vector: Vector,
) -> None:
    """IR-SPEC §8: where the construct is extraction-populated, the hand removal is the
    down-projection apart from the stamp; where it is declared (``projection``, ``join_key``) or
    names nothing (``leaf``), the down-projection keeps it and the document still needs
    ``"1.2"``."""
    assert vector.remove is not None and vector.removed_floor is not None
    authored = _authored(vector.name)
    projected = down_project(_load(authored), vector.removed_floor)
    assert projected.ir_version == "1.2"  # never re-stamped

    if vector.projected_away:
        removed = _load(vector.remove(copy.deepcopy(authored)))
        assert _without_stamp(projected) == _without_stamp(removed)
        assert lowest_ir_version(projected) == vector.removed_floor
    else:
        assert lowest_ir_version(projected) == "1.2"


def test_the_declared_projection_survives_the_down_projection_its_subgraph_does_not() -> None:
    """Vector 04 (IR-SPEC §8): "a declared construct on a node the older format carried
    (``projection`` on a carrier) is never removed by the down-projection"."""
    projected = down_project(_load(_authored("04-projection")), "1.0")
    book = next(node for node in projected.nodes if node.id == "book")

    assert book.subgraph is None
    assert book.annotations is not None and book.annotations.projection is not None
    assert dict(book.annotations.projection.in_) == {"destination": "city"}


def test_a_leaf_root_names_nothing_for_the_down_projection() -> None:
    """Vector 21 (IR-SPEC §8: "``leaf`` … name[s] nothing — such a root having no older
    document"): the projection is the document; only renaming the node removes the token."""
    ir = _load(_authored("21-leaf-root"))

    assert canonical_bytes(down_project(ir, "1.1")) == canonical_bytes(ir)
    renamed = _load(_leaf_renamed(_authored("21-leaf-root")))
    assert [node.id for node in renamed.nodes] == ["%25leaf[0]"]
    assert lowest_ir_version(renamed) == "1.0"


@pytest.mark.parametrize("name", ["09-one-member-list-no-entry", "15-codomain-agreeing"])
def test_the_1_0_vectors_need_nothing_newer(name: str) -> None:
    """09 and 15 pin forms that carry no 1.2 construct in canonical form: stamped ``"1.0"``, and
    the floor is ``"1.0"``."""
    ir = _load(_authored(name))

    assert ir.ir_version == lowest_ir_version(ir) == "1.0"


# ── 4. The companions: the older document of each pair, byte for byte ────────────────────


@pytest.mark.parametrize(("name", "older"), sorted(COMPANIONS.items()))
def test_the_down_projection_restamped_at_its_floor_is_the_committed_older_document(
    name: str, older: str
) -> None:
    """Vector 12 (DEC-40 §3.3: "byte-equal to the 1.1 document apart from ``ir_version`` … and
    byte-identical once restamped at its own floor") and vector 16 (DEC-43 §3.5: "restamped at its
    own floor, ``"1.0"``, it is that document byte for byte, with its digest")."""
    older_ir = read_ir(VECTOR_DIR / f"{older}.authored.yaml")
    floor = lowest_ir_version(older_ir)
    assert older_ir.ir_version == floor

    projected = down_project(_load(_authored(name)), "1.1")
    assert _without_stamp(projected) == _without_stamp(older_ir)

    restamped = _load(_restamped(json.loads(canonical_bytes(projected)), floor))
    assert canonical_bytes(restamped) == (VECTOR_DIR / f"{older}.canonical.json").read_bytes()
    assert graph_version(restamped) == (
        (VECTOR_DIR / f"{older}.digest").read_text(encoding="ascii").strip()
    )


def test_the_managed_vector_keeps_its_object_form_and_projects_to_no_state() -> None:
    """Vector 16 (DEC-40 §3.4: "never collapsing"; DEC-43 §3.5: "its down-projection to
    ``"1.1"`` carries no ``state``"). The declared ``input`` naming the key stays as written."""
    canonical = (VECTOR_DIR / "16-managed-entry.canonical.json").read_bytes()
    projected = down_project(_load(_authored("16-managed-entry")), "1.1")

    assert b'"state":{"remaining_steps":{"managed":true,"type":"int"}}' in canonical
    assert projected.state is None
    assert projected.nodes[0].annotations is not None
    assert projected.nodes[0].annotations.input == ("remaining_steps",)


# ── 5. What the part-B vectors record beyond their bytes ──────────────────────────────────


def _utf16(text: str) -> bytes:
    return text.encode("utf-16-be")


def test_the_comparator_vector_pins_both_orders_where_they_disagree() -> None:
    """Vector 13. UTF-16 code units (``nodes[]``, ``entry``, each group) put U+1F600 before
    U+E000; bytes of the UTF-8 serialization (``edges[]``, the outer ``barriers`` array) put it
    after. The control shows the two orders really disagree on these ids."""
    grin, pua0, pua1 = "\U0001f600", "\ue000", "\ue001"
    assert sorted([grin, pua0], key=_utf16) == [grin, pua0]
    assert sorted([grin.encode(), pua0.encode()]) == [pua0.encode(), grin.encode()]

    canonical = json.loads((VECTOR_DIR / "13-barrier-comparators.canonical.json").read_bytes())

    assert [node["id"] for node in canonical["nodes"]] == ["t", grin, pua0, pua1]
    assert canonical["entry"] == [grin, pua0, pua1]
    assert [edge["from"] for edge in canonical["edges"]] == [pua0, pua1, grin]
    assert canonical["nodes"][0]["barriers"] == [[pua0, pua1], [grin, pua0]]


def test_a_group_beside_a_plain_edge_is_one_edge_and_one_group() -> None:
    """Vector 08 (DEC-40 §3.3: "one edge, one group — the document identical to the group-only
    source's"). The IR dedupes no edge, so the one ``draft → review`` edge is the emitter's
    set-merge: a document that wrote the plain edge a second time would be another document."""
    authored = _authored("08-barrier-beside-plain-edge")
    canonical = json.loads(canonical_bytes(_load(authored)))
    into_review = [edge["from"] for edge in canonical["edges"] if edge.get("to") == "review"]

    assert into_review == ["draft", "research"]
    assert [node.get("barriers") for node in canonical["nodes"] if node["id"] == "review"] == [
        [["draft", "research"]]
    ]
    doubled = {**authored, "edges": [*authored["edges"], {"from": "draft", "to": "review"}]}
    assert canonical_bytes(_load(doubled)) != canonical_bytes(_load(authored))


def test_the_one_member_list_document_is_the_refused_one_less_its_group() -> None:
    """Vectors 09 and 10: the document a one-member list yields carries no ``barriers`` entry;
    the same document with the one-member group written in is the refused vector."""
    document, refused = _authored("09-one-member-list-no-entry"), _refused("10-one-member-group")
    for node in refused["nodes"]:
        node.pop("barriers", None)

    assert _restamped(refused, "1.0") == document
    assert b"barriers" not in canonical_bytes(_load(document))


def test_the_agreeing_codomain_canonicalizes_to_the_document_without_it() -> None:
    """Vector 15 (IR-SPEC §6.3): the agreeing set collapses to absence — the same canonical bytes
    and ``graph_version`` as the document with the member deleted."""
    authored = _authored("15-codomain-agreeing")
    without = _without_codomain(copy.deepcopy(authored))
    assert authored != without

    assert canonical_bytes(_load(authored)) == canonical_bytes(_load(without))
    assert graph_version(_load(authored)) == graph_version(_load(without))
    assert b"codomain" not in canonical_bytes(_load(authored))


def test_the_distinct_codomain_is_carried_sorted_beside_its_map() -> None:
    """Vector 14: a set that differs from ``keys(path_map)`` is carried, sorted (§6.2)."""
    canonical = json.loads((VECTOR_DIR / "14-codomain-distinct.canonical.json").read_bytes())
    edge = canonical["edges"][0]

    assert edge["codomain"] == ["approve", "escalate", "reject"]
    assert sorted(edge["path_map"]) == ["approve", "reject"]


def test_the_scalar_join_key_is_also_the_one_member_list_form() -> None:
    """Vector 17 (IR-SPEC §3.10: a scalar string iff exactly one key): the same document with
    each ``join_key`` authored as a one-member list has the vector's bytes."""
    authored = _authored("17-join-key-scalar")
    as_lists = copy.deepcopy(authored)
    for node in as_lists["nodes"]:
        node["annotations"]["join_key"] = [node["annotations"]["join_key"]]

    assert canonical_bytes(_load(as_lists)) == (
        (VECTOR_DIR / "17-join-key-scalar.canonical.json").read_bytes()
    )
