import csv
import subprocess
import sys
import unittest
from pathlib import Path

PROJECT_FOLDER = Path(__file__).parent
RESULT = PROJECT_FOLDER / "output" / "result.csv"


class CheckFromReadme(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        RESULT.unlink(missing_ok=True)
        cls.run_result = subprocess.run(
            [sys.executable, "backend.py"], cwd=PROJECT_FOLDER, capture_output=True, text=True
        )
        with RESULT.open(encoding="utf-8", newline="") as file:
            reader = csv.DictReader(file)
            cls.columns = reader.fieldnames
            cls.rows = {row["site"]: row for row in reader}

    def test_result_has_the_columns_from_the_readme(self):
        self.assertEqual(self.columns, ["site", "after_accept", "after_reject"])

    def test_mistrals_own_request_is_never_listed(self):
        # Real example: chat.mistral.ai/api/trpc/event.sendEventToDatalake goes to Mistral itself.
        self.assertNotIn("mistral.ai", self.rows)

    def test_hotjar_gets_my_word_after_accepting_and_after_rejecting(self):
        self.assertEqual(self.rows["hotjar.com"]["after_accept"], "yes")
        self.assertEqual(self.rows["hotjar.com"]["after_reject"], "yes")

    def test_doubleclick_gets_my_word_only_after_accepting(self):
        self.assertEqual(self.rows["doubleclick.net"]["after_accept"], "yes")
        self.assertEqual(self.rows["doubleclick.net"]["after_reject"], "no")

    def test_a_site_that_never_got_my_word_is_not_listed(self):
        self.assertNotIn("googletagmanager.com", self.rows)


if __name__ == "__main__":
    unittest.main(verbosity=2)
