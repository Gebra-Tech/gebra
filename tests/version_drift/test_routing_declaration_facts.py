"""The substrate facts DEC-45 §3.1's MUST rests on, and the keys view type's subclass set (EX-37).

DEC-45 §3.1 reads an empty ``path_map`` as no ``path_map`` because the substrate itself does: its
``from_path`` copies a ``dict`` ``path_map`` by the holder's own ``copy()`` and converts a ``list``,
so ``path_map={}`` and ``path_map=[]`` both reach ``BranchSpec.ends`` as an exact ``{}``; the branch
writer registers no static target for an empty ``ends``, as for ``ends is None``; and ``_finish``
maps a returned label through ``ends`` only ``if self.ends:``, routing by the router's return value
otherwise (DEC-45 §5 rows 1 and 16). DEC-45 §3.3 (d) and §3.4 admit a node's dict keys view by
``issubclass`` against the type taken from an exact ``dict`` — sound only while that type's
subclasses are ``odict_keys`` alone and Python code can derive from neither (§5 row 31).

An A1 addendum pinning rows 1 and 16 is owed (DEC-45 §3.9) and waits for the next R-06 record that
stages the A1 note (PD-086 §10 item 12); until then these tests carry the facts. Nothing is run:
each fact is read from the substrate's own source text and from the attributes of objects built and
compiled here — no router, node or writer is called.
"""

from __future__ import annotations

import inspect
from collections import OrderedDict, deque
from typing import Any

import pytest
from langgraph.graph._branch import BranchSpec

from tests.sample_workflows import sentinel_declarations as sd

#: The dict keys view type, taken from an exact ``dict`` as DEC-45 §3.4 rules.
DICT_KEYS: type[Any] = type({}.keys())
#: An ``OrderedDict``'s keys view type.
ODICT_KEYS: type[Any] = type(OrderedDict().keys())


def _source(function: Any) -> str:
    """The function's source text with every run of whitespace collapsed to one space."""
    return " ".join(inspect.getsource(function).split())


def _branch_writer_static(compiled: Any, source: str) -> list[Any]:
    """The static writes each branch writer on ``source`` registered at ``compile()``.

    ``ChannelWrite.register_writer`` stores them on the writer as ``_is_channel_writer`` — ``None``
    when the branch registered none. Read as an attribute of the compiled node's writers; nothing
    is called.
    """
    found = []
    for writer in compiled.nodes[source].writers:
        if "_is_channel_writer" in vars(writer) and type(writer).__name__ == "RunnableCallable":
            found.append(vars(writer)["_is_channel_writer"])
    return found


def test_from_path_copies_a_dict_path_map_and_converts_a_list() -> None:
    """§5 rows 1 and 16: a ``dict`` by its own ``copy()``, a ``list`` to its identity map, the hint
    consulted only when ``path_map`` is neither — by source, and on the objects built."""
    source = _source(BranchSpec.from_path)
    assert "if isinstance(path_map, dict): path_map_ = path_map.copy()" in source
    assert (
        "elif isinstance(path_map, list): path_map_ = {name: name for name in path_map}" in source
    )
    assert "else:" in source.split("path_map_ = {name: name for name in path_map}", 1)[1]

    empties: tuple[object, ...] = ({}, [])
    for empty in empties:
        ends = sd.router_graph(empty).branches["a"]["route"].ends
        assert type(ends) is dict
        assert ends == {}
    assert sd.router_graph(None).branches["a"]["route"].ends is None


def test_the_branch_writer_registers_no_static_target_for_an_empty_ends() -> None:
    """§5 rows 1 and 16: ``run`` registers static writes ``if self.ends`` and ``None`` otherwise, so
    an empty ``ends`` and ``ends is None`` register none while a declared map registers one per
    label — by source, and by the compiled object's attributes."""
    source = _source(BranchSpec.run)
    assert "if self.ends else None" in source

    assert _branch_writer_static(sd.router_graph({}).compile(), "a") == [None]
    assert _branch_writer_static(sd.router_graph(None).compile(), "a") == [None]
    (declared,) = _branch_writer_static(sd.router_graph({"to_b": "b", "to_c": "c"}).compile(), "a")
    assert declared is not None
    assert [label for _, label in declared] == ["to_b", "to_c"]


def test_finish_maps_a_label_through_ends_only_when_ends_is_truthy() -> None:
    """§5 row 16: ``_finish`` tests ``if self.ends:`` — an empty ``ends`` routes by the router's
    return value, as ``ends is None`` does — read from the source, never run."""
    source = _source(BranchSpec._finish)
    assert "if self.ends: destinations" in source
    assert "self.ends[r] for r in result" in source
    assert "else: destinations = cast(" in source


def test_the_dict_keys_view_type_is_subclassed_by_odict_keys_alone() -> None:
    """§5 row 31: in this process the dict keys view type's one subclass is ``odict_keys``; its
    metaclass is ``type``; Python code can derive from neither, so ``issubclass`` against it admits
    an ``OrderedDict``'s view and no class a Python module defines. ``deque``'s metaclass is
    ``type`` too, so the sort's ``issubclass`` never consults a holder's metaclass."""
    assert type(DICT_KEYS) is type
    assert type(deque) is type
    assert DICT_KEYS.__subclasses__() == [ODICT_KEYS]
    for base in (DICT_KEYS, ODICT_KEYS):
        with pytest.raises(TypeError):
            type("Derived", (base,), {})
    assert type(type(OrderedDict().keys())) is type
    assert type({}.keys()) is DICT_KEYS
