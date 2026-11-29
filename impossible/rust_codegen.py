"""Generic lowering from typed Impossible Event Sheets to consumer-owned Rust.

This first compiler slice lowers scalar state, comparisons, arithmetic, layout
entry events and a small set of generic state/audio actions. It deliberately
does not invent handlers for unsupported ACEs or render objects implicitly.
"""
from __future__ import annotations

import json
import re
from pathlib import PurePosixPath
from typing import Any


class CodegenError(ValueError):
    """A typed Event Sheet node cannot be lowered without changing semantics."""


def _slug(value: str) -> str:
    value = re.sub(r"([a-z0-9])([A-Z])", r"\1-\2", value)
    value = re.sub(r"[^A-Za-z0-9]+", "-", value).strip("-")
    return value.lower() or "main"


def _rust_string(value: str) -> str:
    # JSON string escapes used here are compatible with Rust string literals.
    return json.dumps(value, ensure_ascii=False)


def _validate_expression(expression: Any, where: str) -> None:
    if not isinstance(expression, dict) or len(expression) != 1:
        raise CodegenError(f"{where}: expression must contain exactly one operator.")
    if "const" in expression:
        value = expression["const"]
        if value is not None and not isinstance(value, (str, int, float, bool)):
            raise CodegenError(f"{where}: const supports only null, boolean, number or string values.")
        return
    if "ref" in expression:
        if not isinstance(expression["ref"], str) or not expression["ref"].strip():
            raise CodegenError(f"{where}: ref must be a non-empty state/input path.")
        return
    for operator in ("add", "sub", "mul", "div"):
        if operator in expression:
            operands = expression[operator]
            if not isinstance(operands, list) or len(operands) < 2:
                raise CodegenError(f"{where}: {operator} requires at least two operands.")
            for index, operand in enumerate(operands):
                _validate_expression(operand, f"{where}.{operator}[{index}]")
            return
    raise CodegenError(f"{where}: unsupported expression operator {next(iter(expression))!r}.")


def _validate_condition(condition: Any, where: str) -> None:
    if not isinstance(condition, dict):
        raise CodegenError(f"{where}: condition must be an object.")
    kind = condition.get("kind")
    if kind == "compare":
        if condition.get("op") not in ("eq", "ne", "lt", "lte", "gt", "gte"):
            raise CodegenError(f"{where}: unsupported comparison operator.")
        _validate_expression(condition.get("left"), f"{where}.left")
        _validate_expression(condition.get("right"), f"{where}.right")
        return
    if kind == "not":
        _validate_condition(condition.get("condition"), f"{where}.condition")
        return
    if kind in ("all", "any"):
        children = condition.get("conditions")
        if not isinstance(children, list) or not children:
            raise CodegenError(f"{where}: {kind} requires a non-empty conditions array.")
        for index, child in enumerate(children):
            _validate_condition(child, f"{where}.{kind}[{index}]")
        return
    raise CodegenError(f"{where}: unsupported condition kind {kind!r}.")


def _validate_action(action: Any, where: str) -> None:
    if not isinstance(action, dict):
        raise CodegenError(f"{where}: action must be an object.")
    kind = action.get("kind")
    if kind in ("set", "add", "set_x"):
        if not isinstance(action.get("target"), str) or not action["target"].strip():
            raise CodegenError(f"{where}: {kind} requires a non-empty target.")
        _validate_expression(action.get("value"), f"{where}.value")
        return
    if kind == "approach":
        if not isinstance(action.get("target"), str) or not action["target"].strip():
            raise CodegenError(f"{where}: approach requires a non-empty target.")
        _validate_expression(action.get("value"), f"{where}.value")
        _validate_expression(action.get("max_delta"), f"{where}.max_delta")
        return
    if kind == "set_animation":
        if not isinstance(action.get("target"), str) or not action["target"].strip():
            raise CodegenError(f"{where}: set_animation requires a non-empty target.")
        if not isinstance(action.get("animation"), str) or not action["animation"]:
            raise CodegenError(f"{where}: set_animation requires an animation name.")
        frame = action.get("from_frame", 0)
        if not isinstance(frame, int) or frame < 0:
            raise CodegenError(f"{where}: from_frame must be a non-negative integer.")
        return
    if kind == "beep":
        _validate_expression(action.get("frequency_hz", {"const": 440}), f"{where}.frequency_hz")
        _validate_expression(action.get("duration_ms", {"const": 80}), f"{where}.duration_ms")
        return
    raise CodegenError(f"{where}: unsupported action kind {kind!r}.")


def validate_event_sheet(document: dict[str, Any], source_path: str) -> None:
    if not isinstance(document, dict):
        raise CodegenError(f"{source_path}: Event Sheet root must be an object.")
    if document.get("format") != "impossible.event-sheet" or document.get("version") != 1:
        raise CodegenError(f"{source_path}: unsupported Event Sheet format/version.")
    execution = document.get("execution")
    if not isinstance(execution, dict):
        raise CodegenError(f"{source_path}: execution contract is missing.")
    if execution.get("tick") == "fixed":
        raise CodegenError(
            f"{source_path}: fixed-tick scheduling is declared but not lowered by this compiler slice; "
            "use source_frame until the deterministic fixed-step scheduler is implemented."
        )
    if execution.get("tick") != "source_frame":
        raise CodegenError(f"{source_path}: unsupported tick contract.")
    if execution.get("delta_seconds") != "source_dt":
        raise CodegenError(f"{source_path}: unsupported delta_seconds contract.")
    if execution.get("event_order") != "source_tree" or execution.get("action_order") != "declaration":
        raise CodegenError(f"{source_path}: event/action ordering must be explicit.")
    events = document.get("events")
    if not isinstance(events, list):
        raise CodegenError(f"{source_path}: events must be an array.")
    _validate_events(events, source_path)


def _validate_events(events: list[Any], where: str) -> None:
    for index, event in enumerate(events):
        location = f"{where}:events[{index}]"
        if not isinstance(event, dict) or not all(isinstance(event.get(key), str) and event[key] for key in ("id", "name")):
            raise CodegenError(f"{location}: every event needs a non-empty id and name.")
        trigger = event.get("trigger", {})
        if not isinstance(trigger, dict) or trigger.get("kind") not in ("on_layout_start", "every_tick"):
            raise CodegenError(f"{location}: unsupported trigger kind.")
        conditions = event.get("conditions", [])
        actions = event.get("actions", [])
        if not isinstance(conditions, list) or not isinstance(actions, list):
            raise CodegenError(f"{location}: conditions and actions must be arrays.")
        for child_index, condition in enumerate(conditions):
            _validate_condition(condition, f"{location}.conditions[{child_index}]")
        for child_index, action in enumerate(actions):
            _validate_action(action, f"{location}.actions[{child_index}]")
        subevents = event.get("subevents", [])
        if not isinstance(subevents, list):
            raise CodegenError(f"{location}: subevents must be an array.")
        _validate_events(subevents, f"{location}.subevents")


def _literal(value: Any) -> str:
    if value is None:
        return "Value::Null"
    if isinstance(value, bool):
        return f"Value::Bool({str(value).lower()})"
    if isinstance(value, (int, float)):
        return f"Value::Number({float(value)!r})"
    if isinstance(value, str):
        return f"Value::Text({_rust_string(value)}.to_owned())"
    raise CodegenError(f"Cannot lower constant type {type(value).__name__}.")


def _expression(expression: dict[str, Any]) -> str:
    if "const" in expression:
        return _literal(expression["const"])
    if "ref" in expression:
        return f"self.read_ref(frame, {_rust_string(expression['ref'])})"
    for operator in ("add", "sub", "mul", "div"):
        if operator in expression:
            parts = [_expression(item) for item in expression[operator]]
            result = parts[0]
            for part in parts[1:]:
                result = f"number_op({_rust_string(operator)}, {result}, {part})"
            return result
    raise CodegenError(f"Cannot lower expression {expression!r}.")


def _condition(condition: dict[str, Any]) -> str:
    kind = condition["kind"]
    if kind == "compare":
        return (
            f"compare({_rust_string(condition['op'])}, "
            f"{_expression(condition['left'])}, {_expression(condition['right'])})"
        )
    if kind == "not":
        return f"!({_condition(condition['condition'])})"
    if kind == "all":
        return "(" + " && ".join(_condition(item) for item in condition["conditions"]) + ")"
    if kind == "any":
        return "(" + " || ".join(_condition(item) for item in condition["conditions"]) + ")"
    raise CodegenError(f"Cannot lower condition kind {kind!r}.")


def _action_lines(action: dict[str, Any], indent: int) -> list[str]:
    pad = " " * indent
    kind = action["kind"]
    target = action.get("target", "")
    if kind == "set":
        return [f"{pad}self.set({_rust_string(target)}, {_expression(action['value'])});"]
    if kind == "set_x":
        return [f"{pad}self.set(&format!(\"{{}}.x\", {_rust_string(target)}), {_expression(action['value'])});"]
    if kind == "add":
        return [
            f"{pad}let next = number_op(\"add\", self.get({_rust_string(target)}), {_expression(action['value'])});",
            f"{pad}self.set({_rust_string(target)}, next);",
        ]
    if kind == "approach":
        return [
            f"{pad}let current = self.get({_rust_string(target)}).as_number().unwrap_or(0.0);",
            f"{pad}let desired = {_expression(action['value'])}.as_number().unwrap_or(current);",
            f"{pad}let step = {_expression(action['max_delta'])}.as_number().unwrap_or(0.0).abs();",
            f"{pad}self.set({_rust_string(target)}, Value::Number(approach(current, desired, step)));",
        ]
    if kind == "set_animation":
        return [
            f"{pad}self.set(&format!(\"{{}}.animation\", {_rust_string(target)}), Value::Text({_rust_string(action['animation'])}.to_owned()));",
            f"{pad}self.set(&format!(\"{{}}.frame\", {_rust_string(target)}), Value::Number({float(action.get('from_frame', 0))!r}));",
        ]
    if kind == "beep":
        frequency = _expression(action.get("frequency_hz", {"const": 440}))
        duration = _expression(action.get("duration_ms", {"const": 80}))
        return [
            f"{pad}audio.push(AudioRequest::Beep {{",
            f"{pad}    frequency_hz: {frequency}.as_number().unwrap_or(440.0).clamp(1.0, 20000.0) as u32,",
            f"{pad}    duration_ms: {duration}.as_number().unwrap_or(80.0).clamp(1.0, 10000.0) as u32,",
            f"{pad}}});",
        ]
    raise CodegenError(f"Cannot lower action kind {kind!r}.")


def _event_lines(event: dict[str, Any], trigger: str, indent: int) -> list[str]:
    if event.get("enabled", True) is False or event.get("trigger", {}).get("kind") != trigger:
        return []
    pad = " " * indent
    conditions = [_condition(item) for item in event.get("conditions", [])]
    predicate = " && ".join(conditions) if conditions else "true"
    lines = [f"{pad}if {predicate} {{"]
    for action in event.get("actions", []):
        lines.extend(_action_lines(action, indent + 4))
    for child in event.get("subevents", []):
        lines.extend(_event_lines(child, trigger, indent + 4))
    lines.append(f"{pad}}}")
    return lines


def generate_rust_source(
    project_name: str,
    viewport: dict[str, Any],
    sheets: list[dict[str, Any]],
    default_layout: str,
) -> str:
    width = int(viewport.get("width", 320))
    height = int(viewport.get("height", 240))
    layout_names: list[str] = []
    lines_by_layout: dict[str, dict[str, list[dict[str, Any]]]] = {}
    for sheet in sheets:
        layout = _slug(sheet.get("layout", sheet.get("name", sheet["id"])))
        if layout not in lines_by_layout:
            layout_names.append(layout)
            lines_by_layout[layout] = {"on_layout_start": [], "every_tick": []}
        for event in sheet["document"]["events"]:
            lines_by_layout[layout][event["trigger"]["kind"]].append(event)

    if not layout_names:
        raise CodegenError("At least one indexed Event Sheet is required for Rust code generation.")
    if default_layout not in lines_by_layout:
        default_layout = layout_names[0]

    layout_arms: list[str] = []
    for layout in layout_names:
        sections = lines_by_layout[layout]
        layout_arms.append(f"            {_rust_string(layout)} => {{")
        layout_arms.append("                if layout_changed {")
        for event in sections["on_layout_start"]:
            layout_arms.extend(_event_lines(event, "on_layout_start", 20))
        layout_arms.append("                }")
        for event in sections["every_tick"]:
            layout_arms.extend(_event_lines(event, "every_tick", 16))
        layout_arms.append("            }")
    layout_match = "\n".join(layout_arms)

    return f'''//! Generated by ImpossibleEngine. Do not hand-edit this file.
use std::collections::BTreeMap;
use foundation_runtime::{{AudioRequest, FrameContext, FrameOutput}};

pub const PROJECT_NAME: &str = {_rust_string(project_name)};
pub const LOGICAL_WIDTH: u32 = {width};
pub const LOGICAL_HEIGHT: u32 = {height};
pub const DEFAULT_LAYOUT: &str = {_rust_string(default_layout)};

#[derive(Clone, Debug, PartialEq)]
pub enum Value {{
    Null,
    Bool(bool),
    Number(f64),
    Text(String),
}}

impl Value {{
    pub fn as_number(&self) -> Option<f64> {{
        match self {{ Self::Number(value) => Some(*value), _ => None }}
    }}
    pub fn as_text(&self) -> Option<&str> {{
        match self {{ Self::Text(value) => Some(value.as_str()), _ => None }}
    }}
}}

pub struct GeneratedGame {{
    variables: BTreeMap<String, Value>,
    active_layout: String,
}}

impl Default for GeneratedGame {{
    fn default() -> Self {{ Self::new() }}
}}

impl GeneratedGame {{
    pub fn new() -> Self {{
        let mut game = Self {{
            variables: BTreeMap::new(),
            active_layout: String::new(),
        }};
        game.set("scene", Value::Text(DEFAULT_LAYOUT.to_owned()));
        game
    }}

    pub fn get(&self, path: &str) -> Value {{
        self.variables.get(path).cloned().unwrap_or(Value::Null)
    }}

    pub fn set(&mut self, path: &str, value: Value) {{
        self.variables.insert(path.to_owned(), value);
    }}

    fn read_ref(&self, frame: &FrameContext, path: &str) -> Value {{
        match path {{
            "input.up.pressed" => Value::Bool(frame.input.up.pressed),
            "input.up.held" => Value::Bool(frame.input.up.held),
            "input.down.pressed" => Value::Bool(frame.input.down.pressed),
            "input.down.held" => Value::Bool(frame.input.down.held),
            "input.left.pressed" => Value::Bool(frame.input.left.pressed),
            "input.left.held" => Value::Bool(frame.input.left.held),
            "input.right.pressed" => Value::Bool(frame.input.right.pressed),
            "input.right.held" => Value::Bool(frame.input.right.held),
            "input.confirm.pressed" => Value::Bool(frame.input.confirm.pressed),
            "input.confirm.held" => Value::Bool(frame.input.confirm.held),
            "input.cancel.pressed" => Value::Bool(frame.input.cancel.pressed),
            "input.cancel.held" => Value::Bool(frame.input.cancel.held),
            "input.pointer.x" => Value::Number(frame.input.pointer_x as f64),
            "input.pointer.y" => Value::Number(frame.input.pointer_y as f64),
            "input.pointer_primary.pressed" => Value::Bool(frame.input.pointer_primary.pressed),
            "input.quit_requested" => Value::Bool(frame.input.quit_requested),
            "input.players[0].direction" => Value::Text(format!("{{:?}}", frame.input.players[0].direction)),
            "input.players[1].direction" => Value::Text(format!("{{:?}}", frame.input.players[1].direction)),
            "input.players[0].held_buttons" => Value::Number(frame.input.players[0].held_buttons as f64),
            "input.players[1].held_buttons" => Value::Number(frame.input.players[1].held_buttons as f64),
            "input.players[0].pressed_buttons" => Value::Number(frame.input.players[0].pressed_buttons as f64),
            "input.players[1].pressed_buttons" => Value::Number(frame.input.players[1].pressed_buttons as f64),
            "frame.delta_seconds" => Value::Number(frame.delta.as_secs_f64()),
            "frame.elapsed_seconds" => Value::Number(frame.elapsed.as_secs_f64()),
            "frame.number" => Value::Number(frame.frame_number as f64),
            _ => self.get(path),
        }}
    }}

    pub fn update(&mut self, frame: &FrameContext) -> FrameOutput {{
        let requested_layout = self.get("scene")
            .as_text()
            .unwrap_or(DEFAULT_LAYOUT)
            .to_owned();
        let layout_changed = requested_layout != self.active_layout;
        if layout_changed {{
            self.active_layout = requested_layout.clone();
        }}
        let mut audio = Vec::new();
        match requested_layout.as_str() {{
{layout_match}
            _ => {{}},
        }}
        FrameOutput {{ draw_commands: Vec::new(), audio }}
    }}
}}

fn number_op(operator: &str, left: Value, right: Value) -> Value {{
    let (Some(left), Some(right)) = (left.as_number(), right.as_number()) else {{
        return Value::Null;
    }};
    let result = match operator {{
        "add" => left + right,
        "sub" => left - right,
        "mul" => left * right,
        "div" if right != 0.0 => left / right,
        _ => return Value::Null,
    }};
    if result.is_finite() {{ Value::Number(result) }} else {{ Value::Null }}
}}

fn compare(operator: &str, left: Value, right: Value) -> bool {{
    match operator {{
        "eq" => left == right,
        "ne" => left != right,
        "lt" | "lte" | "gt" | "gte" => {{
            let ordering = match (&left, &right) {{
                (Value::Number(a), Value::Number(b)) => a.partial_cmp(b),
                (Value::Text(a), Value::Text(b)) => Some(a.cmp(b)),
                _ => None,
            }};
            match (operator, ordering) {{
                ("lt", Some(std::cmp::Ordering::Less)) => true,
                ("lte", Some(std::cmp::Ordering::Less | std::cmp::Ordering::Equal)) => true,
                ("gt", Some(std::cmp::Ordering::Greater)) => true,
                ("gte", Some(std::cmp::Ordering::Greater | std::cmp::Ordering::Equal)) => true,
                _ => false,
            }}
        }}
        _ => false,
    }}
}}

fn approach(current: f64, desired: f64, max_delta: f64) -> f64 {{
    let difference = desired - current;
    if difference.abs() <= max_delta {{ desired }}
    else {{ current + difference.signum() * max_delta }}
}}
'''
