"""Platform-neutral Controller Screen source model and validation.

Controller layouts are authored once and translated by platform adapters. This
module intentionally has no GUI, transport, game-runtime, or hardware imports.
"""
from __future__ import annotations

from dataclasses import dataclass
import json
from pathlib import Path
from typing import Any


class ControllerScreenError(ValueError):
    """Raised for invalid controller-screen data."""


@dataclass(frozen=True)
class ControllerWidget:
    id: str
    kind: str
    rect: tuple[float, float, float, float]
    actions: tuple[str, ...]


@dataclass(frozen=True)
class ControllerScreen:
    format_version: int
    name: str
    design_width: int
    design_height: int
    widgets: tuple[ControllerWidget, ...]


SUPPORTED_WIDGETS = {"button", "dpad", "joystick", "gesture-area"}


def parse_controller_screen(raw: dict[str, Any]) -> ControllerScreen:
    """Validate controller screen JSON and preserve its normalized geometry/actions."""
    if not isinstance(raw, dict) or raw.get("format") != "impossible-controller-screen":
        raise ControllerScreenError("format must be 'impossible-controller-screen'")
    version = raw.get("version")
    if version != 1:
        raise ControllerScreenError(f"unsupported controller-screen version: {version!r}")
    name = raw.get("name")
    if not isinstance(name, str) or not name.strip():
        raise ControllerScreenError("name must be a non-empty string")
    resolution = raw.get("designResolution")
    if not isinstance(resolution, dict):
        raise ControllerScreenError("designResolution must be an object")
    width, height = resolution.get("width"), resolution.get("height")
    if not isinstance(width, int) or isinstance(width, bool) or width <= 0:
        raise ControllerScreenError("designResolution.width must be a positive integer")
    if not isinstance(height, int) or isinstance(height, bool) or height <= 0:
        raise ControllerScreenError("designResolution.height must be a positive integer")
    widgets_raw = raw.get("widgets")
    if not isinstance(widgets_raw, list):
        raise ControllerScreenError("widgets must be an array")
    widgets: list[ControllerWidget] = []
    seen_ids: set[str] = set()
    for index, widget in enumerate(widgets_raw):
        prefix = f"widgets[{index}]"
        if not isinstance(widget, dict):
            raise ControllerScreenError(f"{prefix} must be an object")
        widget_id, kind = widget.get("id"), widget.get("type")
        if not isinstance(widget_id, str) or not widget_id.strip():
            raise ControllerScreenError(f"{prefix}.id must be a non-empty string")
        if widget_id in seen_ids:
            raise ControllerScreenError(f"duplicate widget id: {widget_id}")
        seen_ids.add(widget_id)
        if kind not in SUPPORTED_WIDGETS:
            raise ControllerScreenError(f"{prefix}.type is unsupported: {kind!r}")
        rect = widget.get("rect")
        if not isinstance(rect, dict):
            raise ControllerScreenError(f"{prefix}.rect must be an object")
        coords = tuple(rect.get(k) for k in ("x", "y", "width", "height"))
        if any(not isinstance(v, (int, float)) or isinstance(v, bool) for v in coords):
            raise ControllerScreenError(f"{prefix}.rect requires numeric x/y/width/height")
        x, y, w, h = (float(v) for v in coords)
        if not all(0.0 <= v <= 1.0 for v in (x, y, w, h)) or w <= 0 or h <= 0:
            raise ControllerScreenError(f"{prefix}.rect values must be normalized and dimensions positive")
        if x + w > 1.0 or y + h > 1.0:
            raise ControllerScreenError(f"{prefix}.rect exceeds normalized display bounds")
        actions = widget.get("actions", [])
        if not isinstance(actions, list) or any(not isinstance(a, str) or not a.strip() for a in actions):
            raise ControllerScreenError(f"{prefix}.actions must be an array of non-empty action names")
        widgets.append(ControllerWidget(widget_id, kind, (x, y, w, h), tuple(actions)))
    return ControllerScreen(version, name.strip(), width, height, tuple(widgets))


def load_controller_screen(path: str | Path) -> ControllerScreen:
    """Load a UTF-8 JSON Controller Screen from a project resource file."""
    try:
        raw = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ControllerScreenError(f"cannot read Controller Screen: {exc}") from exc
    return parse_controller_screen(raw)
