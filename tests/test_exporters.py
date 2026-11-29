import json
import tempfile
import unittest
from pathlib import Path

from impossible.exporters import export_project, load_and_validate_project
from impossible.rust_codegen import CodegenError, validate_event_sheet

PROJECT = Path(__file__).resolve().parents[1] / "examples" / "multiPong" / "project.ieproj"


def _event_sheet(events):
    return {
        "format": "impossible.event-sheet",
        "version": 1,
        "execution": {
            "tick": "source_frame",
            "delta_seconds": "source_dt",
            "event_order": "source_tree",
            "action_order": "declaration",
        },
        "events": events,
    }


class GenericRustExporterTests(unittest.TestCase):
    def test_reference_project_generates_consumer_owned_rust(self):
        raw, _editor, _root, sheets = load_and_validate_project(PROJECT)
        self.assertEqual(raw["name"], "multiPong")
        self.assertEqual(len(sheets), 3)

        with tempfile.TemporaryDirectory() as directory:
            report = export_project(PROJECT, "pc-modern", directory)
            self.assertEqual(report["status"], "source-generated")
            generated = Path(directory) / "generated-rust"
            source = (generated / "src" / "lib.rs").read_text(encoding="utf-8")
            manifest = json.loads((Path(directory) / "export-manifest.json").read_text(encoding="utf-8"))
            self.assertIn("pub struct GeneratedGame", source)
            self.assertIn("foundation_runtime::{AudioRequest, FrameContext, FrameOutput}", source)
            self.assertNotIn("foundation-multipong", (generated / "Cargo.toml").read_text(encoding="utf-8"))
            self.assertEqual(manifest["target"], "pc-modern")
            self.assertIn("layout/object instance rendering and sprite/texture asset decoding",
                          manifest["not_yet_lowered"])

    def test_project_without_pong_name_or_game_id_is_accepted(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "CrystalGarden"
            (root / "eventSheets").mkdir(parents=True)
            (root / "layouts").mkdir()
            (root / "objectTypes").mkdir()
            (root / "eventSheets" / "Main.json").write_text(json.dumps(_event_sheet([{
                "id": "increment-counter",
                "name": "Increment arbitrary counter",
                "trigger": {"kind": "every_tick"},
                "conditions": [{
                    "kind": "compare",
                    "op": "eq",
                    "left": {"ref": "input.confirm.pressed"},
                    "right": {"const": True},
                }],
                "actions": [{
                    "kind": "add",
                    "target": "garden.crystals",
                    "value": {"const": 1},
                }],
            }])), encoding="utf-8")
            (root / "layouts" / "Main.json").write_text(json.dumps({
                "format": "impossible.layout", "version": 1, "id": "Main", "eventSheet": "Main"
            }), encoding="utf-8")
            index = {
                "format": "impossible-engine-project",
                "projectFormatVersion": 1,
                "name": "Crystal Garden",
                "objectTypes": {"items": [], "subfolders": []},
                "layouts": {"items": ["Main"], "subfolders": []},
                "eventSheets": {"items": ["Main"], "subfolders": []},
                "usedAddons": [],
                "editorModel": {
                    "schemaVersion": 1,
                    "metadata": {},
                    "assets": [],
                    "objects": [],
                    "layouts": [{"id": "layout-main", "name": "Main", "event_sheet_id": "sheet-main"}],
                    "event_sheets": [{
                        "id": "sheet-main", "name": "Main",
                        "source_path": "eventSheets/Main.json", "events": [],
                    }],
                },
            }
            (root / "project.ieproj").write_text(json.dumps(index), encoding="utf-8")

            report = export_project(root / "project.ieproj", "web-wasm", root / "build")
            self.assertEqual(report["status"], "source-generated")
            source = (root / "build" / "generated-rust" / "src" / "lib.rs").read_text(encoding="utf-8")
            self.assertIn('"garden.crystals"', source)
            self.assertIn('number_op("add"', source)

    def test_unknown_action_fails_instead_of_becoming_a_magic_string(self):
        document = _event_sheet([{
            "id": "bad", "name": "Unsupported action",
            "trigger": {"kind": "every_tick"},
            "actions": [{"kind": "invent_gameplay", "target": "player"}],
        }])
        with self.assertRaisesRegex(CodegenError, "unsupported action kind"):
            validate_event_sheet(document, "Main.json")

    def test_fixed_tick_is_rejected_until_scheduler_is_lowered(self):
        document = _event_sheet([{
            "id": "fixed", "name": "Fixed tick declaration",
            "trigger": {"kind": "every_tick"},
            "actions": [],
        }])
        document["execution"]["tick"] = "fixed"
        document["execution"]["delta_seconds"] = "fixed_delta"
        with self.assertRaisesRegex(CodegenError, "fixed-tick scheduling is declared but not lowered"):
            validate_event_sheet(document, "Main.json")

    def test_invalid_expression_fails_with_location(self):
        document = _event_sheet([{
            "id": "bad", "name": "Invalid expression",
            "trigger": {"kind": "every_tick"},
            "actions": [{"kind": "set", "target": "x", "value": {"magic": "do something"}}],
        }])
        with self.assertRaisesRegex(CodegenError, "unsupported expression operator"):
            validate_event_sheet(document, "Main.json")

    def test_atari_is_still_an_explicit_preflight_not_a_fake_rom(self):
        with tempfile.TemporaryDirectory() as directory:
            report = export_project(PROJECT, "atari-2600", directory)
            self.assertEqual(report["status"], "preflight-only")
            manifest = json.loads(Path(report["artifacts"][0]).read_text(encoding="utf-8"))
            self.assertFalse(manifest["rom_generated"])
            self.assertIn("TIA player/missile/ball/playfield scheduling",
                          manifest["hardware_constraints_to_lower"])


if __name__ == "__main__":
    unittest.main()
