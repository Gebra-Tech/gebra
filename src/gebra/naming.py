"""How gebra names a *type* when it has to name one — INTROSPECTION-SPEC §7.4 (DEC-15).

One module with no dependencies, because two lanes need it and neither may import the other.
:mod:`gebra.extraction` names the type of an object it refuses (§2 "naming the object type"),
the source of every extraction and the type of a declared value it cannot read;
:mod:`gebra.annotations` names the type of a decorator argument it refuses. Putting the reading
here keeps it a single definition: it is digest-adjacent (§7.4 (c)/(d) fixes the spelling for
class identities in digest input), and two copies of a digest-adjacent spelling drift.

Two readings share one set of readers, and differ in one step:

* :func:`type_identity` (and :func:`class_identity`, of a class itself) — the spelling for
  messages, warning ``detail`` and ``extracted_from.source``. A name UTF-8 cannot encode is
  substituted, so whatever it names, a report can carry it.
* :func:`digest_type_identity` — the same spelling as digest input (§7.4 (c)'s ``"provider"``,
  (d)'s marker for an unrepresentable object), with nothing substituted: what a lone surrogate
  in digest input calls for is §7.4 (d)'s own rule (DEC-44), not a spelling chosen here.

For every class whose two names UTF-8 can encode — every class a ``class`` statement or the
substrate makes, unless a name is assigned by hand — the two readings are one string.

Beside them, :func:`type_name` is the short spelling — the type's bare ``__name__`` — that the
refusals of :mod:`gebra.ir` have always used, read the same way: off the type's own slot.

``gebra.extraction`` re-exports :func:`type_identity`, so ``gebra.extraction.type_identity``
and ``gebra.extraction.base.type_identity`` continue to resolve.

Nothing here imports langgraph, opens a socket, or executes anything (WA-07).
"""

from __future__ import annotations

import types
from typing import Final, cast

__all__ = ["class_identity", "digest_type_identity", "type_identity", "type_name"]

#: ``Py_TPFLAGS_HEAPTYPE`` — a class made by a ``class`` statement or ``type()``, whose
#: ``__module__`` is an entry of its own namespace rather than part of its C-level name.
_HEAP_TYPE: Final = 1 << 9

#: The name of a class that carries no readable qualified name.
_UNNAMED: Final = "<unnamed>"

#: Absence of a namespace entry, told apart from an entry whose value is ``None``.
_MISSING: Final = object()


def type_identity(value: object) -> str:
    """``value``'s type as ``"<top-level package>:<qualname>"`` — e.g. ``"builtins:dict"``.

    The identity spelling INTROSPECTION-SPEC §7.4 (c)/(d) fixes for class identities, used
    wherever this package names a *type* rather than a value in something a report carries:
    the object an :class:`~gebra.extraction.errors.ExtractionError` refuses, the ``source``
    reference of :class:`~gebra.extraction.envelope.ExtractedFrom`, a warning's message and
    ``detail``, and the value a :class:`~gebra.annotations.errors.GebraContractError` refuses.

    Naming a type rather than showing a value keeps the value's code out of the message: a
    message built with ``{value!r}`` runs the value's own ``__repr__``. Nothing is read off the
    value at all — only its type, and the type only as :func:`class_identity` reads a class.
    A name that UTF-8 cannot encode — a lone surrogate, which only a name assigned by hand can
    hold — is substituted, so the spelling always encodes; digest input reads the spelling
    without that substitution (:func:`digest_type_identity`).
    """
    return _spelling(type(value), encodable=True)


def class_identity(cls: type) -> str:
    """``cls`` itself as ``"<top-level package>:<qualname>"`` — :func:`type_identity`'s reading,
    of a class rather than of a value's type.

    It reads the class only through ``type``'s own descriptors, so a metaclass hook never runs:
    the qualified name from its type slot; the module, for a class defined in Python (a heap
    type), from an iteration of the class's own namespace (an exact ``dict`` behind its proxy)
    with an exact-``str`` key test — never a hashing lookup, so a planted key's ``__eq__`` never
    runs, and a namespace whose ``__module__`` entry is held only under a ``str``-subclass key
    names no module (DEC-38 §3.2's read) — and, for a built-in type, from its C-level name. A
    value found is used only when its type is ``str`` or a subclass of it, and then only as an
    exact copy (``str.__str__``), so a ``str`` subclass stored as a ``__qualname__`` or
    ``__module__`` has none of its own methods run, and a module that is not a string has
    nothing of it read. A qualified name the class does not carry as a string is ``"<unnamed>"``;
    a module it does not carry as one is the empty package. Where UTF-8 cannot encode the
    package or the name, that part is substituted the same way.
    """
    return _spelling(cls, encodable=True)


def digest_type_identity(value: object) -> str:
    """``value``'s type in the class-identity spelling, as digest input (§7.4 (c)/(d)).

    The readers of :func:`type_identity`, with no substitution for a name UTF-8 cannot encode:
    the spelling is what a class's names hold. A class identity that holds a lone surrogate has
    no UTF-8 encoding (IR-SPEC §6.1 step 6), and what follows for the digest is §7.4 (d)'s rule,
    not this function's. For every other class this is :func:`type_identity`'s string.
    """
    return _spelling(type(value), encodable=False)


def type_name(value: object) -> str:
    """``value``'s type by its bare name — ``"dict"``, not ``"builtins:dict"`` — for a message.

    ``type(value).__name__`` asks the type's metaclass, whose ``__getattribute__`` an author can
    write; this reads the type's own slot through ``type``'s descriptor, as :func:`type_identity`
    reads the qualified name, and keeps an exact ``str`` copy, so nothing of the value, its class
    or its metaclass runs. Unlike a ``__qualname__``, a ``__name__`` always encodes: CPython takes
    no other, when a class is made or when one is assigned.
    """
    return str.__str__(type.__dict__["__name__"].__get__(type(value)))


# ── Internals ────────────────────────────────────────────────────────────────────────────


def _spelling(cls: type, *, encodable: bool) -> str:
    """``"<top-level package>:<qualname>"`` from the readers below, as exact ``str`` objects.

    The package is the module's text before its first ``.``; the encodability check, when it
    applies, is made on each part as spelled, so a class keeps one spelling wherever its
    digest spelling encodes.
    """
    module = _module_text(cls)
    package = "" if module is None else str.partition(module, ".")[0]
    name = _qualname_text(cls)
    qualname = _UNNAMED if name is None else name
    if encodable:
        package = package if _encodes(package) else ""
        qualname = qualname if _encodes(qualname) else _UNNAMED
    return f"{package}:{qualname}"


def _qualname_text(cls: type) -> str | None:
    """``cls``'s qualified name from its type slot, as an exact ``str`` copy, or ``None``."""
    try:
        name = type.__dict__["__qualname__"].__get__(cls)
    except Exception:  # noqa: BLE001 - a name is never worth failing a message over
        return None
    if not issubclass(type(name), str):  # pragma: no cover - the slot holds a string
        return None
    return str.__str__(cast("str", name))


def _module_text(cls: type) -> str | None:
    """``cls``'s module as an exact ``str`` copy, or ``None`` when it carries none as a string.

    A heap type keeps its module as the ``__module__`` entry of its own namespace: found by
    iterating the namespace through its proxy's own ``items`` with an exact-``str`` key test.
    A built-in type's module is computed by ``type``'s own getset from its C-level name, a
    read that touches no namespace — where some built-in types (``function``, ``type``) keep
    a descriptor under that key.
    """
    module: object = _MISSING
    try:
        if type.__dict__["__flags__"].__get__(cls) & _HEAP_TYPE:
            namespace = type.__dict__["__dict__"].__get__(cls)
            for key, entry in types.MappingProxyType.items(namespace):
                if type(key) is str and key == "__module__":
                    module = entry
                    break
        else:
            module = type.__dict__["__module__"].__get__(cls)
    except Exception:  # noqa: BLE001 - a name is never worth failing a message over
        return None
    if module is _MISSING or not issubclass(type(module), str):
        return None
    return str.__str__(cast("str", module))


def _encodes(text: str) -> bool:
    """Whether UTF-8 can encode ``text`` — false only for a string holding a lone surrogate."""
    try:
        str.encode(text, "utf-8")
    except UnicodeEncodeError:
        return False
    return True
