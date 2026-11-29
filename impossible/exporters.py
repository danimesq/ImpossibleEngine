"""Generic project validation and Rust source export for ImpossibleEngine.

The compiler owns .ieproj/Event Sheet interpretation. RustMultiConsoleFoundation
is consumed only through its public game-agnostic runtime crate and target hosts.
"""
from __future__ import annotations

import json
import shutil
from dataclasses import asdict, dataclass
from pathlib import Path, PurePosixPath
from typing import Any

from .rust_codegen import CodegenError, generate_rust_source, validate_event_sheet


class ExportError(RuntimeError):
    """A project validation or target export failed."""


@dataclass
class ExportReport:
    target: str
    status: str
    output_directory: str
    artifacts: list[str]
    commands: list[list[str]]
    warnings: list[str]
    diagnostics: list[str]


SUPPORTED_TARGETS = {"pc-modern", "web-wasm", "nintendo-3ds", "atari-2600"}
FOUNDATION_RUNTIME_GIT = "https://github.com/danimesq/RustMultiConsoleFoundation"
FOUNDATION_RUNTIME_REV = "e9c8b04338577456b13532ad1cea7179be1203cf"


def _safe_project_path(root: Path, value: str, label: str) -> Path:
    relative = PurePosixPath(value)
    if relative.is_absolute() or not value or any(part in ("", ".", "..") for part in relative.parts):
        raise ExportError(f"{label} must be a safe project-relative path: {value!r}")
    path = root.joinpath(*relative.parts)
    resolved_root = root.resolve()
    resolved = path.resolve()
    if resolved != resolved_root and resolved_root not in resolved.parents:
        raise ExportError(f"{label} escapes the project directory: {value!r}")
    return path


def _read_json(path: Path, label: str) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise ExportError(f"Could not read {label}: {error}") from error
    if not isinstance(value, dict):
        raise ExportError(f"{label} must contain a JSON object.")
    return value


def _indexed_names(raw: dict[str, Any], key: str) -> list[str]:
    node = raw.get(key, {})
    if not isinstance(node, dict):
        raise ExportError(f"Project index field {key!r} must be an object.")
    values = node.get("items", [])
    if not isinstance(values, list) or not all(isinstance(value, str) and value for value in values):
        raise ExportError(f"Project index field {key!r}.items must be an array of names.")
    return values


def load_and_validate_project(
    project_path: str | Path,
) -> tuple[dict[str, Any], dict[str, Any], Path, list[dict[str, Any]]]:
    project_file = Path(project_path).expanduser().resolve()
    if project_file.name != "project.ieproj":
        raise ExportError("Export requires a native project folder containing project.ieproj.")
    if not project_file.is_file():
        raise ExportError(f"Project index not found: {project_file}")
    root = project_file.parent
    raw = _read_json(project_file, "project.ieproj")

    if raw.get("format") != "impossible-engine-project" or raw.get("projectFormatVersion") != 1:
        raise ExportError("Unsupported .ieproj format; expected impossible-engine-project version 1.")
    editor_model = raw.get("editorModel")
    if not isinstance(editor_model, dict) or editor_model.get("schemaVersion") != 1:
        raise ExportError("Project has no supported editorModel schemaVersion 1.")

    indexed: dict[str, list[str]] = {
        "objectTypes": _indexed_names(raw, "objectTypes"),
        "layouts": _indexed_names(raw, "layouts"),
        "eventSheets": _indexed_names(raw, "eventSheets"),
    }
    for folder, names in indexed.items():
        for name in names:
            path = _safe_project_path(root, f"{folder}/{name}.json", f"{folder} resource")
            if not path.is_file():
                raise ExportError(f"Indexed resource is missing: {path.relative_to(root)}")
            document = _read_json(path, path.relative_to(root).as_posix())
            if folder == "eventSheets":
                try:
                    validate_event_sheet(document, path.relative_to(root).as_posix())
                except CodegenError as error:
                    raise ExportError(str(error)) from error

    assets = editor_model.get("assets", [])
    if not isinstance(assets, list):
        raise ExportError("editorModel.assets must be an array.")
    for asset in assets:
        if not isinstance(asset, dict) or not asset.get("id") or not asset.get("source"):
            raise ExportError("Every asset needs a stable id and source path.")
        source = _safe_project_path(root, str(asset["source"]), f"asset {asset.get('id')} source")
        if not source.is_file():
            raise ExportError(f"Asset source is missing: {asset['source']}")
        variants = asset.get("variants", {})
        if not isinstance(variants, dict):
            raise ExportError(f"Asset variants must be an object: {asset['id']}")
        for target_id, variant in variants.items():
            variant_path = _safe_project_path(root, str(variant), f"asset {asset['id']} variant for {target_id}")
            if not variant_path.is_file():
                raise ExportError(f"Asset variant is missing for {asset['id']} ({target_id}): {variant}")

    event_sheets = editor_model.get("event_sheets", [])
    layouts = editor_model.get("layouts", [])
    if not isinstance(event_sheets, list) or not event_sheets:
        raise ExportError("At least one typed Event Sheet is required for Rust code generation.")
    if not isinstance(layouts, list):
        raise ExportError("editorModel.layouts must be an array.")

    sheets: list[dict[str, Any]] = []
    for index, metadata in enumerate(event_sheets):
        if not isinstance(metadata, dict):
            raise ExportError(f"editorModel.event_sheets[{index}] must be an object.")
        source_path = metadata.get("source_path")
        if not isinstance(source_path, str) or not source_path:
            raise ExportError(f"Event Sheet {metadata.get('id', index)!r} has no source_path.")
        path = _safe_project_path(root, source_path, "Event Sheet source")
        if not path.is_file():
            raise ExportError(f"Event Sheet source is missing: {source_path}")
        document = _read_json(path, source_path)
        try:
            validate_event_sheet(document, source_path)
        except CodegenError as error:
            raise ExportError(str(error)) from error
        matching_layouts = [
            layout for layout in layouts
            if isinstance(layout, dict) and layout.get("event_sheet_id") == metadata.get("id")
        ]
        layout_name = matching_layouts[0].get("name") if matching_layouts else metadata.get("name", metadata.get("id", "main"))
        sheets.append({
            "id": str(metadata.get("id", path.stem)),
            "name": str(metadata.get("name", path.stem)),
            "layout": str(layout_name or "main"),
            "document": document,
        })

    if not sheets:
        raise ExportError("No indexed Event Sheet documents were connected to editorModel.event_sheets.")
    return raw, editor_model, root, sheets


def _bundle_project(root: Path, editor_model: dict[str, Any], destination: Path) -> list[str]:
    destination.mkdir(parents=True, exist_ok=True)
    copied: list[str] = []
    index = root / "project.ieproj"
    shutil.copy2(index, destination / "project.ieproj")
    copied.append("project.ieproj")

    for folder in ("objectTypes", "layouts", "eventSheets"):
        source_folder = root / folder
        if not source_folder.is_dir():
            continue
        for resource in sorted(source_folder.rglob("*.json")):
            relative = resource.relative_to(root)
            target = destination / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(resource, target)
            copied.append(relative.as_posix())

    for asset in editor_model.get("assets", []):
        source = str(asset["source"])
        source_path = _safe_project_path(root, source, "asset source")
        target = destination / source
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source_path, target)
        copied.append(source)
        for target_id, variant in asset.get("variants", {}).items():
            variant_path = _safe_project_path(root, str(variant), f"variant {target_id}")
            variant_destination = destination / str(variant)
            variant_destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(variant_path, variant_destination)
            copied.append(str(variant))
    return copied


def _atari_preflight(
    raw: dict[str, Any], editor_model: dict[str, Any], root: Path, output: Path
) -> ExportReport:
    warnings = [
        "This is an asset/capability preflight only. No Atari 2600 ROM is generated.",
        "Atari 2600 has no framebuffer or conventional tilemap; its backend needs a TIA-aware object scheduler and cycle-verified scanline kernels.",
    ]
    assets: list[dict[str, Any]] = []
    for asset in editor_model.get("assets", []):
        variants = asset.get("variants", {})
        selected = variants.get("atari-2600") or asset["source"]
        if Path(selected).suffix.lower() == ".svg":
            warnings.append(f"{asset['id']}: SVG requires palette-aware lowering before ROM generation.")
        assets.append({
            "id": asset["id"],
            "kind": asset.get("kind", "unknown"),
            "source": asset["source"],
            "selected_atari_variant": selected,
            "explicit_variant": "atari-2600" in variants,
            "file_exists": (root / selected).is_file(),
        })

    manifest = {
        "format": "impossible.atari2600-preflight",
        "version": 1,
        "project": raw.get("name"),
        "target": "atari-2600",
        "status": "preflight-only",
        "rom_generated": False,
        "assets": assets,
        "warnings": warnings,
        "hardware_constraints_to_lower": [
            "TIA player/missile/ball/playfield scheduling",
            "scanline cycle budget and WSYNC timing",
            "128-byte RAM allocation",
            "ROM capacity and reset vectors",
            "NTSC/PAL frame timing",
            "palette and playfield representation",
        ],
    }
    output.mkdir(parents=True, exist_ok=True)
    bundled = _bundle_project(root, editor_model, output / "atari-2600-source")
    manifest["bundled_source_files"] = bundled
    destination = output / "atari-2600-preflight.json"
    destination.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return ExportReport(
        target="atari-2600",
        status="preflight-only",
        output_directory=str(output),
        artifacts=[str(destination)],
        commands=[],
        warnings=warnings,
        diagnostics=["The TIA-aware ROM compiler is not implemented; no ROM was generated."],
    )


def _crate_name(project_name: str) -> str:
    import re
    name = re.sub(r"[^a-zA-Z0-9]+", "_", project_name.lower()).strip("_") or "game"
    if name[0].isdigit():
        name = f"game_{name}"
    return f"impossible_{name}"


def export_project(
    project_path: str | Path,
    target: str,
    output_dir: str | Path,
    foundation_root: str | Path | None = None,
) -> dict[str, Any]:
    """Generate a generic Rust consumer crate; Foundation target linking is separate."""
    if target not in SUPPORTED_TARGETS:
        raise ExportError(f"Unsupported export target: {target}")
    raw, editor_model, project_root, sheets = load_and_validate_project(project_path)
    output = Path(output_dir).expanduser().resolve()
    output.mkdir(parents=True, exist_ok=True)

    if foundation_root and target != "atari-2600":
        foundation = Path(foundation_root).expanduser().resolve()
        if not (foundation / "Cargo.toml").is_file() or not (foundation / "crates" / "foundation-runtime").is_dir():
            raise ExportError("Foundation root must contain Cargo.toml and crates/foundation-runtime.")

    if target == "atari-2600":
        return asdict(_atari_preflight(raw, editor_model, project_root, output))

    layouts = editor_model.get("layouts", [])
    default_layout = "main"
    if layouts and isinstance(layouts[0], dict):
        default_layout = str(layouts[0].get("name") or layouts[0].get("id") or "main")
    try:
        source = generate_rust_source(
            str(raw.get("name") or project_root.name),
            raw.get("viewport") if isinstance(raw.get("viewport"), dict) else {},
            sheets,
            default_layout,
        )
    except CodegenError as error:
        raise ExportError(str(error)) from error

    generated = output / "generated-rust"
    source_dir = generated / "src"
    source_dir.mkdir(parents=True, exist_ok=True)
    crate_name = _crate_name(str(raw.get("name") or project_root.name))
    cargo_toml = f'''[package]
name = "{crate_name}"
version = "0.1.0"
edition = "2021"
publish = false

[lib]
crate-type = ["rlib", "cdylib"]

[dependencies]
foundation-runtime = {{ git = "{FOUNDATION_RUNTIME_GIT}", rev = "{FOUNDATION_RUNTIME_REV}" }}
'''
    (generated / "Cargo.toml").write_text(cargo_toml, encoding="utf-8")
    (source_dir / "lib.rs").write_text(source, encoding="utf-8")

    bundled = _bundle_project(project_root, editor_model, output / "project-source")
    manifest = {
        "format": "impossible.rust-export",
        "version": 1,
        "project": raw.get("name") or project_root.name,
        "target": target,
        "status": "source-generated",
        "generated_crate": "generated-rust",
        "generated_source": "generated-rust/src/lib.rs",
        "foundation_dependency": {
            "crate": "foundation-runtime",
            "git": FOUNDATION_RUNTIME_GIT,
            "revision": FOUNDATION_RUNTIME_REV,
        },
        "bundled_project_files": bundled,
        "lowered_semantics": [
            "ordered Event Sheet traversal",
            "layout-start and per-tick triggers",
            "typed state reads and writes",
            "boolean comparisons and nested all/any/not conditions",
            "numeric add/subtract/multiply/divide expressions",
            "generic add and approach actions",
            "animation-state metadata writes",
            "semantic beep requests through Foundation AudioRequest",
        ],
        "not_yet_lowered": [
            "layout/object instance rendering and sprite/texture asset decoding",
            "the remaining built-in and third-party add-on ACE catalogue",
            "target-specific application entrypoints, final linking and binary packaging",
            "Atari 2600 TIA, NES PPU/APU and Commodore 64 VIC-II/SID machine-code backends",
        ],
    }
    manifest_path = output / "export-manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    warnings = [
        "This export contains generated Rust source, not a native executable, Web bundle or console image.",
        "Object/layout rendering and asset decoding are not part of this compiler slice yet.",
        "Only the typed Event Sheet operations listed in export-manifest.json are lowered; unsupported operations fail with diagnostics.",
    ]
    return asdict(ExportReport(
        target=target,
        status="source-generated",
        output_directory=str(output),
        artifacts=[
            str(generated / "Cargo.toml"),
            str(source_dir / "lib.rs"),
            str(manifest_path),
            str(output / "project-source" / "project.ieproj"),
        ],
        commands=[],
        warnings=warnings,
        diagnostics=[
            f"Generated one consumer-owned Rust crate from {len(sheets)} Event Sheet(s).",
            "No game-specific crate or gameplay implementation was added to RustMultiConsoleFoundation.",
            f"Bundled {len(bundled)} indexed project/source files.",
        ],
    ))
