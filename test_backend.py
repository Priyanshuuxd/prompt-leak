import csv
import json
import subprocess
import sys
import unittest
from pathlib import Path

PROJECT_FOLDER = Path(__file__).parent
RESULT = PROJECT_FOLDER / "output" / "result.csv"


def run(*args):
    return subprocess.run([sys.executable, "backend.py", *args],
                          cwd=PROJECT_FOLDER, capture_output=True, text=True)


class SampleVisits(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        RESULT.unlink(missing_ok=True)
        cls.result = run()
        with RESULT.open(encoding="utf-8", newline="") as file:
            reader = csv.DictReader(file)
            cls.columns = reader.fieldnames
            cls.rows = list(reader)

    def verdict(self, value):
        found = [row["verdict"] for row in self.rows if row["value"] == value]
        self.assertEqual(len(found), 1, f"{value} should appear in exactly one row")
        return found[0]

    def test_result_has_the_columns_from_the_readme(self):
        self.assertEqual(self.columns, ["site", "company", "category", "value",
                                        "in_A", "in_B", "in_C", "verdict"])

    def test_same_in_A_and_B_but_different_on_C_is_a_ghost_id(self):
        # The check from my README: this value comes back after a fresh private window.
        self.assertEqual(self.verdict("gh7Kq2ZpW9xLm4Rt"), "ghost ID")

    def test_a_value_that_changes_every_visit_is_a_one_time_id(self):
        self.assertEqual(self.verdict("a91Fx03KdLq7ZmPw"), "one-time ID")

    def test_a_value_that_is_the_same_everywhere_is_a_setting(self):
        self.assertEqual(self.verdict("G-CHATEX1"), "setting")

    def test_the_chatbots_own_addresses_are_never_listed(self):
        self.assertFalse([row for row in self.rows if row["site"] == "chat.example"])

    def test_short_or_plain_values_are_not_counted(self):
        values = {row["value"] for row in self.rows}
        for plain in ("pageview", "3829471", "1920x1080", "collect"):
            self.assertNotIn(plain, values)

    def test_the_page_info_says_it_is_sample_data(self):
        about = json.loads((PROJECT_FOLDER / "output" / "about.json").read_text())
        self.assertTrue(about["sample"])
        self.assertEqual(about["ghost_sites"], ["adnet-example.test"])


class Errors(unittest.TestCase):
    def test_a_missing_log_gives_a_clear_message(self):
        result = run("--a", "data/does_not_exist.har")
        self.assertEqual(result.returncode, 1)
        self.assertIn("Could not read", result.stdout)


if __name__ == "__main__":
    unittest.main(verbosity=2)
