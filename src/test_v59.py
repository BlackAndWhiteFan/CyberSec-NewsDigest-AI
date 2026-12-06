"""v59 · Mapa pojęć: tag line from the concept mirror in the tops."""
import unittest
from pathlib import Path

import concepts
import monthly_top

CONCEPTS = {
    "H090": {"kategoria": "Ataki na aplikacje i kod", "etap_ukc": "I (Wejście) · 5 – Wykorzystanie luki (Exploitation)", "cwe": "CWE-94: Code Injection"},
    "H150": {"kategoria": "Podatności i ich obsługa", "etap_ukc": "", "cwe": ""},
    "H164": {"kategoria": "Podatności i ich obsługa", "etap_ukc": "I (Wejście) · 5 – Wykorzystanie luki (Exploitation)", "cwe": ""},
}


class TestTags(unittest.TestCase):
    def test_ukc_step(self):
        self.assertEqual(concepts.ukc_step("III (Działania na celu) · 17 – Oddziaływanie / szkoda (Impact)"),
                         "Unified Kill Chain 17: Oddziaływanie / szkoda")
        self.assertEqual(concepts.ukc_step(""), "")

    def test_vulnerability_case_gets_category_step_and_cwe(self):
        event = {"terms": ["H090", "H150", "H164"], "cves": ["CVE-2026-1"]}
        self.assertEqual(concepts.event_tags(event, CONCEPTS),
                         "🏷️ Podatności i ich obsługa · Unified Kill Chain 5: Wykorzystanie luki · CWE-94: Code Injection")

    def test_cwe_only_with_cve(self):
        self.assertNotIn("CWE", concepts.event_tags({"terms": ["H090"], "cves": []}, CONCEPTS))

    def test_no_entries_no_line(self):
        self.assertEqual(concepts.event_tags({"terms": ["H999"]}, CONCEPTS), "")
        self.assertEqual(concepts.event_tags({}, CONCEPTS), "")

    def test_missing_files_mean_no_tags(self):
        self.assertEqual(concepts.load_concepts.__wrapped__(Path("/nonexistent.csv")), {})
        self.assertEqual(concepts.load_names.__wrapped__(Path("/nonexistent.csv")), [])

    def test_files_in_repo_follow_the_contract(self):
        rows = concepts.read_rows(concepts.CONCEPTS_PATH)
        self.assertTrue(rows)
        self.assertEqual(list(rows[0]), ["id", "kategoria", "etap_ukc", "technika_mitre", "cwe", "ciag"])
        self.assertEqual(list(concepts.read_rows(concepts.NAMES_PATH)[0]), ["nazwa", "typ"])

    def test_tag_line_sits_between_title_and_summary(self):
        event = {"title": "Java4shell", "link": "https://cert.pl/a", "articles": 2, "sources": 2,
                 "first_date": "2026-11-18", "terms": ["H090"], "cves": ["CVE-2026-114938"], "summary": "Streszczenie."}
        lines = monthly_top.format_event_line(1, event).splitlines()
        self.assertTrue(lines[1].startswith("🏷️ "))
        self.assertEqual(lines[2], "> Streszczenie.")


if __name__ == "__main__":
    unittest.main()
