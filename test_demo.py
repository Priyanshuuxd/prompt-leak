"""End-to-end check on the demo site (demo/demo_site.py), whose ghost IDs are known in advance.
If the tool cannot find them here, its "no ghost ID" on a real chatbot would mean nothing.
Needs the browsers: uv run playwright install chromium firefox. Takes about a minute."""
import csv
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

PROJECT_FOLDER = Path(__file__).parent
sys.path.insert(0, str(PROJECT_FOLDER / "demo"))
import demo_site  # noqa: E402

PORT = 8766


def browsers_installed():
    try:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            return all(Path(getattr(p, name).executable_path).exists() for name in ("chromium", "firefox"))
    except Exception:
        return False


@unittest.skipUnless(browsers_installed(), "Playwright browsers not installed")
class DemoSite(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        server = demo_site.start(PORT)
        cls.folder = tempfile.TemporaryDirectory()
        logs, out = Path(cls.folder.name) / "logs", Path(cls.folder.name) / "out"
        try:
            cls.collected = subprocess.run(
                [sys.executable, "collect.py", f"http://chat.localhost:{PORT}", "--all", "--vary", "--headless",
                 "--wait", "3", "--out", str(logs)], cwd=PROJECT_FOLDER, capture_output=True, text=True)
        finally:
            server.shutdown()
            server.server_close()
        subprocess.run([sys.executable, "backend.py", "--site", "chat.localhost", "--output", str(out),
                        *[arg for v in "abc" for arg in (f"--{v}", str(logs / f"visit_{v.upper()}.har"))]],
                       cwd=PROJECT_FOLDER, capture_output=True, text=True, check=True)
        subprocess.run([sys.executable, "which_detail.py", "--site", "chat.localhost", "--logs", str(logs),
                        "--output", str(out)], cwd=PROJECT_FOLDER, capture_output=True, text=True, check=True)
        with (out / "result.csv").open(encoding="utf-8", newline="") as file:
            cls.rows = list(csv.DictReader(file))
        with (out / "which_detail.csv").open(encoding="utf-8", newline="") as file:
            cls.details = {row["site"]: row["depends_on"] for row in csv.DictReader(file)}
        cls.about = json.loads((out / "about.json").read_text(encoding="utf-8"))
        cls.device = json.loads((logs / "visit_A_device.json").read_text(encoding="utf-8"))

    @classmethod
    def tearDownClass(cls):
        cls.folder.cleanup()

    def ghosts(self, site):
        return [row for row in self.rows if row["site"] == site and row["verdict"] == "ghost ID"]

    def test_all_three_visits_ran(self):
        self.assertEqual(self.collected.returncode, 0, self.collected.stdout + self.collected.stderr)

    def test_a_code_built_in_the_browser_and_sent_is_found(self):
        found = self.ghosts("fp-client.localhost")
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0]["where"], "sent")

    def test_a_code_built_on_the_server_and_sent_back_is_found(self):
        found = self.ghosts("fp-server.localhost")
        self.assertTrue(found and all(row["value"].startswith("srv1") for row in found), found)
        self.assertTrue(all(row["where"] == "came back" for row in found))

    def test_the_raw_details_behind_it_are_seen_leaving(self):
        sent = {row["value"] for row in self.rows
                if row["site"] == "fp-server.localhost" and row["verdict"] == "device details sent"}
        self.assertIn(f"screen {self.device['screen']}", sent)

    def test_harmless_analytics_is_not_called_a_ghost_id(self):
        self.assertEqual(self.ghosts("analytics.localhost"), [])
        self.assertIn("SITEKEY7demo", {row["value"] for row in self.rows if row["verdict"] == "setting"})

    def test_changing_one_detail_shows_what_the_ghost_ids_are_built_from(self):
        # Both demo trackers use screen size and time zone, so both IDs change when either one changes.
        self.assertEqual(self.details, {"fp-client.localhost": "screen size and time zone",
                                        "fp-server.localhost": "screen size and time zone"})

    def test_the_page_info_names_both_trackers(self):
        self.assertEqual(self.about["ghost_sites"], ["fp-client.localhost", "fp-server.localhost"])


if __name__ == "__main__":
    unittest.main(verbosity=2)


PLANT_PORT = 8767


@unittest.skipUnless(browsers_installed(), "Playwright browsers not installed")
class CatchOnDemoSite(unittest.TestCase):
    """collect.py --plant and catch.py: both known ghost IDs must be CAUGHT, and nothing else."""

    @classmethod
    def setUpClass(cls):
        server = demo_site.start(PLANT_PORT)
        cls.folder = tempfile.TemporaryDirectory()
        logs, out = Path(cls.folder.name) / "logs", Path(cls.folder.name) / "out"
        try:
            subprocess.run([sys.executable, "collect.py", f"http://chat.localhost:{PLANT_PORT}", "--all", "--plant",
                            "--headless", "--wait", "3", "--out", str(logs)],
                           cwd=PROJECT_FOLDER, capture_output=True, text=True, check=True)
        finally:
            server.shutdown()
            server.server_close()
        subprocess.run([sys.executable, "catch.py", "--site", "chat.localhost", "--logs", str(logs), "--output", str(out)],
                       cwd=PROJECT_FOLDER, capture_output=True, text=True, check=True)
        with (out / "caught.csv").open(encoding="utf-8", newline="") as file:
            cls.rows = list(csv.DictReader(file))
        # The same logs as "another computer": every code there is the same, so all of them must be cleared.
        subprocess.run([sys.executable, "catch.py", "--site", "chat.localhost", "--logs", str(logs),
                        "--other", str(logs), "--output", str(out / "other")],
                       cwd=PROJECT_FOLDER, capture_output=True, text=True, check=True)
        with (out / "other" / "caught.csv").open(encoding="utf-8", newline="") as file:
            cls.cleared = list(csv.DictReader(file))

    @classmethod
    def tearDownClass(cls):
        cls.folder.cleanup()

    def test_both_planted_ghost_ids_are_caught(self):
        caught = {row["site"] for row in self.rows if row["verdict"].startswith("CAUGHT")}
        self.assertEqual(caught, {"fp-client.localhost", "fp-server.localhost"})

    def test_the_random_visit_code_and_the_site_key_are_not_caught(self):
        self.assertFalse([row for row in self.rows if row["site"] == "analytics.localhost"])

    def test_made_up_device_details_sent_raw_are_found(self):
        raw = {row["value"] for row in self.rows if row["verdict"].startswith("device details sent")}
        self.assertIn("1371x917", raw)

    def test_a_code_that_is_the_same_on_another_computer_is_cleared(self):
        self.assertFalse([row for row in self.cleared if row["verdict"].startswith("CAUGHT")])
