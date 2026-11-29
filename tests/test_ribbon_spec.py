"""Structural tests for the data-driven GTK ribbon specification."""
import unittest

from impossible.ui.ribbon_spec import BACKSTAGE_ITEMS, EXPORTERS, QUICK_ACCESS, TABS


class RibbonSpecTests(unittest.TestCase):
    def test_tabs_have_unique_ids_and_groups(self):
        ids = [tab["id"] for tab in TABS]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertIn("home", ids)
        self.assertIn("view", ids)
        self.assertIn("events", ids)
        for tab in TABS:
            self.assertTrue(tab["groups"], tab["id"])

    def test_every_ribbon_button_has_an_action_and_icon(self):
        for tab in TABS:
            for group in tab["groups"]:
                for item in group["buttons"]:
                    self.assertTrue(item["label_key"])
                    self.assertTrue(item["icon"])
                    self.assertTrue(item["action"])

    def test_backstage_and_quick_access_are_wired(self):
        self.assertTrue(any(item.get("action") == "open_project" for item in BACKSTAGE_ITEMS))
        self.assertTrue(any(item.get("action") == "save_project" for item in QUICK_ACCESS))
        self.assertTrue(any(item.get("action") == "export_project" for item in BACKSTAGE_ITEMS))

    def test_exporters_have_names_icons_and_expected_targets(self):
        self.assertEqual(
            [item["id"] for item in EXPORTERS],
            ["pc-modern", "web-wasm", "nintendo-3ds", "atari-2600"],
        )
        self.assertEqual(len({item["id"] for item in EXPORTERS}), 4)
        self.assertTrue(all(item["icon"] for item in EXPORTERS))

    def test_home_ribbon_exposes_export(self):
        home = next(tab for tab in TABS if tab["id"] == "home")
        actions = [item["action"] for group in home["groups"] for item in group["buttons"]]
        self.assertIn("export_project", actions)


if __name__ == "__main__":
    unittest.main()
