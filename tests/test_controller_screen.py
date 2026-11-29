"""Tests for the Controller Screen source contract."""
import unittest

from impossible.controller_screen import ControllerScreenError, parse_controller_screen


def sample():
    return {
        "format": "impossible-controller-screen",
        "version": 1,
        "name": "Controller",
        "designResolution": {"width": 320, "height": 240},
        "widgets": [
            {"id": "jump", "type": "button",
             "rect": {"x": 0.75, "y": 0.7, "width": 0.2, "height": 0.25},
             "actions": ["JUMP"]}
        ],
    }


class ControllerScreenTests(unittest.TestCase):
    def test_parses_normalized_geometry_and_logical_actions(self):
        screen = parse_controller_screen(sample())
        self.assertEqual(screen.name, "Controller")
        self.assertEqual(screen.widgets[0].rect, (0.75, 0.7, 0.2, 0.25))
        self.assertEqual(screen.widgets[0].actions, ("JUMP",))

    def test_rejects_duplicate_widget_ids(self):
        raw = sample()
        raw["widgets"].append(dict(raw["widgets"][0]))
        with self.assertRaisesRegex(ControllerScreenError, "duplicate"):
            parse_controller_screen(raw)

    def test_rejects_geometry_outside_normalized_bounds(self):
        raw = sample()
        raw["widgets"][0]["rect"]["x"] = 0.9
        with self.assertRaisesRegex(ControllerScreenError, "bounds"):
            parse_controller_screen(raw)

    def test_rejects_invalid_action_list(self):
        raw = sample()
        raw["widgets"][0]["actions"] = ["", 2]
        with self.assertRaisesRegex(ControllerScreenError, "actions"):
            parse_controller_screen(raw)

    def test_rejects_unknown_version(self):
        raw = sample()
        raw["version"] = 2
        with self.assertRaisesRegex(ControllerScreenError, "unsupported"):
            parse_controller_screen(raw)


if __name__ == "__main__":
    unittest.main()
