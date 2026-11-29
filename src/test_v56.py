"""v56 · Osobne CVE: a title that names CVE ids decides on its own."""
import unittest

from event_grouping import group_events, merge_by_cves

JAVA = {"title": "Krytyczna podatność w środowisku Java", "link": "https://cyberdefence24.pl/java",
        "source": "cyberdefence24.pl", "description": "CERT Polska: luka CVE-2026-114938 w JVM.",
        "cves": ["CVE-2026-114938"], "score": 5}
# The sekurak.pl page also links to its Java4Shell article ("see also").
CISCO = {"title": "Krytyczna podatność w Cisco Secure Email Gateway (CVE-2026-76519). Atakujący może wykonać dowolny kod",
         "link": "https://sekurak.pl/cisco", "source": "sekurak.pl",
         "description": "Cisco łata CVE-2026-76519. Zobacz też: Java4Shell (CVE-2026-114938).",
         "cves": ["CVE-2026-76519", "CVE-2026-114938"], "score": 4}
JAVA4SHELL = {"title": "Java4Shell (CVE-2026-114938), czyli jak optymalizacje spowodowały RCE",
              "link": "https://sekurak.pl/java4shell", "source": "sekurak.pl",
              "description": "", "cves": ["CVE-2026-114938"], "score": 4}


class TestTitleCves(unittest.TestCase):
    def test_other_cve_in_page_does_not_merge(self):
        merged = merge_by_cves([dict(JAVA), dict(CISCO)])
        self.assertEqual(len(merged), 2)

    def test_same_cve_in_title_still_merges(self):
        merged = merge_by_cves([dict(JAVA), dict(JAVA4SHELL)])
        self.assertEqual(len(merged), 1)

    def test_daily_grouping_keeps_cisco_apart(self):
        groups = group_events([dict(JAVA), dict(CISCO), dict(JAVA4SHELL)])
        titles = [[group["title"]] + [r["title"] for r in group["related"]] for group in groups]
        cisco_group = next(group for group in titles if CISCO["title"] in group)
        self.assertEqual(cisco_group, [CISCO["title"]])


if __name__ == "__main__":
    unittest.main()
