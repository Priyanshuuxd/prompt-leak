import csv
import json
import shutil
import subprocess
import sys
import tempfile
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

    def row(self, value):
        found = [row for row in self.rows if row["value"] == value]
        self.assertEqual(len(found), 1, f"{value} should appear in exactly one row")
        return found[0]

    def verdict(self, value):
        found = [row["verdict"] for row in self.rows if row["value"] == value]
        self.assertEqual(len(found), 1, f"{value} should appear in exactly one row")
        return found[0]

    def test_result_has_the_columns_from_the_readme(self):
        self.assertEqual(self.columns, ["site", "company", "category", "value", "where",
                                        "in_A", "in_B", "in_C", "fingerprint_features", "verdict"])

    def test_same_in_A_and_B_but_different_on_C_is_a_ghost_id(self):
        # The check from my README: this value comes back after a fresh private window.
        self.assertEqual(self.verdict("gh7Kq2ZpW9xLm4Rt"), "ghost ID")

    def test_a_value_that_changes_every_visit_is_a_one_time_id(self):
        self.assertEqual(self.verdict("a91Fx03KdLq7ZmPw"), "one-time ID")

    def test_a_value_that_is_the_same_everywhere_is_a_setting(self):
        self.assertEqual(self.verdict("G-CHATEX1"), "setting")

    def test_same_everywhere_from_a_fingerprinting_script_is_a_possible_ghost_id(self):
        # One laptop: a device ID can survive even the switch to Firefox in visit C.
        # It is only flagged because the same company's script used 3 or more fingerprinting features.
        self.assertEqual(self.verdict("Hw8Ks2Lp0Qn4Zt6X"), "possible ghost ID")

    def test_a_site_key_in_a_script_address_is_not_a_possible_ghost_id(self):
        # Real run on Copilot, Dec 7: Clarity's tag xb4wsyn0y3 was flagged, but it is the same for every visitor.
        self.assertNotIn("xb4wsyn0y3", {row["value"] for row in self.rows if "ghost" in row["verdict"]})

    def test_script_file_names_are_not_ghost_ids(self):
        # Real run on Copilot, Dec 7: Chromium got unauth-...-48dfb92981.js, Firefox another file, so its name looked like a ghost ID.
        values = {row["value"] for row in self.rows}
        self.assertFalse({"unauth-faq-48dfb92981", "unauth-faq-7c2e10ab33"} & values)

    def test_a_load_balancer_cookie_is_not_an_id(self):
        # copilot.com, Dec 14: ASLBSA names the server machine that answered, not the visitor.
        self.assertNotIn("0003482c8e1f7a9b", {row["value"] for row in self.rows})

    def test_an_address_in_base64_is_not_an_id(self):
        # meta.ai, Dec 14: aHR0cHM6Ly93d3cubWV0YS5haS8 is https://www.meta.ai/ in base64, the same for everyone.
        self.assertNotIn("aHR0cHM6Ly9jaGF0LmV4YW1wbGUv", {row["value"] for row in self.rows})

    def test_file_names_inside_any_text_are_not_ids(self):
        self.assertNotIn("google-logo_40", {row["value"] for row in self.rows})

    def test_headers_of_static_files_describe_the_file_not_the_visitor(self):
        # Copilot and Perplexity, Dec 7: a script's file ID, a CDN-cached image's request ID and a cached answer's
        # trace ID were the same in both Chromium windows. Answers from a cache only count for their cookies.
        values = {row["value"] for row in self.rows}
        for value in ("96f935fc-c01e-0066-480d-8561fb000000", "1c36fd91-501e-003e-48ba-4e68e8000000",
                      "fb5ab6adc96bd8fa3d346394"):
            self.assertNotIn(value, values)

    def test_fingerprinting_features_are_counted_per_company(self):
        counts = {row["site"]: row["fingerprint_features"] for row in self.rows}
        self.assertEqual(counts["adnet-example.test"], "5")
        self.assertEqual(counts["googletagmanager.com"], "1")
        self.assertEqual(counts["hotjar.com"], "0")

    def test_the_chatbots_own_requests_are_never_listed_as_sent_ids(self):
        # Its own session codes are not tracking; only what it sends back or reads about the device counts.
        self.assertFalse([row for row in self.rows if row["site"] == "chat.example" and row["where"] == "sent"])

    def test_a_code_the_server_sends_back_is_a_ghost_id_too(self):
        # Demo site, Dec 7: a server-side fingerprinter was invisible, because only requests were read.
        row = self.row("vX3kP9mQ2rT7wZ5n")
        self.assertEqual(row["verdict"], "ghost ID")
        self.assertEqual(row["where"], "came back")
        self.assertEqual(row["site"], "visitor-id.test")

    def test_a_random_code_in_the_servers_answer_is_a_one_time_id(self):
        self.assertEqual(self.verdict("req7Aa1Bb2Cc3Dd4"), "one-time ID")

    def test_a_device_cookie_set_by_the_chatbot_itself_is_a_ghost_id(self):
        row = self.row("dEv1Ce7Kq2Zp9Lm4")
        self.assertEqual((row["site"], row["company"], row["where"], row["verdict"]),
                         ("chat.example", "the chatbot itself", "came back", "ghost ID"))

    def test_raw_device_details_sent_to_a_server_are_listed(self):
        sent = {(row["site"], row["value"]): row for row in self.rows if row["verdict"] == "device details sent"}
        self.assertIn(("adnet-example.test", "screen 1920x1080"), sent)
        self.assertIn(("visitor-id.test", "time zone Europe/Berlin"), sent)
        gpu = sent[("chat.example", "graphics card ANGLE (Intel, Intel(R) UHD Graphics 620 Direct3D11 vs_5_0 ps_5_0, D3D11)")]
        self.assertEqual((gpu["in_A"], gpu["in_B"], gpu["in_C"]), ("yes", "yes", "no"))
        self.assertEqual(sent[("visitor-id.test", "screen 1920x1080")]["where"], "device details sent")

    def test_robot_check_companies_are_never_listed(self):
        # Real run on chatgpt.com, Dec 7: a Cloudflare check shown only to Chromium looked like 3 ghost IDs.
        self.assertFalse([row for row in self.rows if row["site"] == "cloudflare.com"])

    def test_short_or_plain_values_are_not_counted(self):
        values = {row["value"] for row in self.rows}
        for plain in ("pageview", "3829471", "1920x1080", "collect"):
            self.assertNotIn(plain, values)

    def test_the_page_info_says_it_is_sample_data(self):
        about = json.loads((PROJECT_FOLDER / "output" / "about.json").read_text())
        self.assertTrue(about["sample"])
        self.assertEqual(about["ghost_sites"], ["adnet-example.test", "chat.example", "visitor-id.test"])
        self.assertEqual(about["device_detail_sites"], ["adnet-example.test", "chat.example", "visitor-id.test"])


class WithoutFeatureLogs(unittest.TestCase):
    def test_logs_saved_by_hand_without_feature_lists_still_work(self):
        with tempfile.TemporaryDirectory() as folder:
            for name in "ABC":
                shutil.copy(PROJECT_FOLDER / "data" / f"visit_{name}.har", Path(folder) / f"visit_{name}.har")
            paths = [arg for name in "abc" for arg in (f"--{name}", str(Path(folder) / f"visit_{name.upper()}.har"))]
            result = run(*paths)
        self.assertEqual(result.returncode, 0, result.stdout)
        with RESULT.open(encoding="utf-8", newline="") as file:
            rows = {row["value"]: row for row in csv.DictReader(file)}
        self.assertEqual(rows["gh7Kq2ZpW9xLm4Rt"]["verdict"], "ghost ID")
        self.assertEqual(rows["Hw8Ks2Lp0Qn4Zt6X"]["verdict"], "setting")


class FirstParty(unittest.TestCase):
    def test_a_device_code_sent_to_the_chatbot_itself_is_found_with_first_party(self):
        # paskn on #9, Dec 14: first-party fingerprinting counts too.
        with tempfile.TemporaryDirectory() as folder:
            result = run("--first-party", "--output", folder)
            self.assertEqual(result.returncode, 0, result.stdout)
            with (Path(folder) / "result.csv").open(encoding="utf-8", newline="") as file:
                rows = {row["value"]: row for row in csv.DictReader(file)}
            about = json.loads((Path(folder) / "about.json").read_text())
        row = rows["Fp1sT9pArTy4Hk2W"]
        self.assertEqual((row["site"], row["where"], row["verdict"]), ("chat.example", "sent to the chatbot", "ghost ID"))
        self.assertTrue(about["first_party"])

    def test_without_first_party_it_is_not_read(self):
        with tempfile.TemporaryDirectory() as folder:
            run("--output", folder)
            values = (Path(folder) / "result.csv").read_text(encoding="utf-8")
        self.assertNotIn("Fp1sT9pArTy4Hk2W", values)


class Errors(unittest.TestCase):
    def test_a_missing_log_gives_a_clear_message(self):
        result = run("--a", "data/does_not_exist.har")
        self.assertEqual(result.returncode, 1)
        self.assertIn("Could not read", result.stdout)


if __name__ == "__main__":
    unittest.main(verbosity=2)
