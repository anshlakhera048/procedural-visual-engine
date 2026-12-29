"""Theme registry: adding a theme never requires touching the renderer."""
from __future__ import annotations

from typing import TYPE_CHECKING

from .exceptions import ThemeNotFoundError

if TYPE_CHECKING:
    from themes.base import BaseTheme

_REGISTRY: dict[str, type["BaseTheme"]] = {}


def register(theme_cls: type["BaseTheme"]) -> type["BaseTheme"]:
    """Class decorator: ``@register`` on a BaseTheme subclass."""
    name = theme_cls.name
    if not name:
        raise ValueError(f"{theme_cls.__name__} must set a non-empty `name`")
    if name in _REGISTRY and _REGISTRY[name] is not theme_cls:
        raise ValueError(f"duplicate theme name: {name!r}")
    _REGISTRY[name] = theme_cls
    for alias in theme_cls.aliases:
        _REGISTRY.setdefault(alias, theme_cls)
    return theme_cls


def get_theme_class(name: str) -> type["BaseTheme"]:
    ensure_builtin_themes()
    try:
        return _REGISTRY[name]
    except KeyError:
        raise ThemeNotFoundError(
            f"unknown theme {name!r}; available: {', '.join(list_themes())}") from None


def list_themes() -> list[str]:
    ensure_builtin_themes()
    return sorted({cls.name for cls in _REGISTRY.values()})


def theme_info() -> list[dict]:
    ensure_builtin_themes()
    seen, out = set(), []
    for cls in _REGISTRY.values():
        if cls.name in seen:
            continue
        seen.add(cls.name)
        out.append({"name": cls.name, "description": cls.description,
                    "presets": sorted(cls.presets), "aliases": list(cls.aliases)})
    return sorted(out, key=lambda d: d["name"])


_loaded = False


def ensure_builtin_themes() -> None:
    global _loaded
    if _loaded:
        return
    _loaded = True
    import themes  # noqa: F401  (imports register every built-in theme)
