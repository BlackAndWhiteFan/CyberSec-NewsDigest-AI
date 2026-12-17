"""v64 · Szersze sito: threats, law enforcement, "hackers", "flaw", "atak na"."""
import unittest

import article_selection as s


def score(title, description=""):
    return s.prioritize_article({"title": title, "description": description, "link": "https://example.com/a"})


class TestWiderSieve(unittest.TestCase):
    def test_stories_that_scored_zero_now_pass(self):
        for title in (
            "Atak na Orlen może być atakiem na państwo. Koncern ujawnia skalę cyberzagrożeń",
            "Russian-Linked Hackers Used New Mesh Tool Against Ukrainian Targets",
            "Two Critical Wasmtime Flaws Could Let Attackers Escape the Sandbox",
            "LiteLLM Compromised in Fresh Supply Chain Attack",
            "953 Online Stores Infected in Long-Lasting Malware Campaign",
            "Police dismantles Gootloader, CastleRAT, StealC malware infrastructure",
            "Holenderska policja zatrzymała 24-latka podejrzewanego o związki z ShinyHunters",
            "Phishing na UODO – oszuści wyłudzają dane o monitoringu wizyjnym",
        ):
            self.assertGreaterEqual(score(title), s.MIN_PRIORITY_SCORE, title)

    def test_arrests_outside_cyber_stay_out(self):
        for title in ("UOKiK stawia Legimi zarzuty o zmianę zasad", "Wychwalali sprawcę ataku w Krakowie. 11 osób zatrzymanych"):
            self.assertLess(score(title), s.MIN_PRIORITY_SCORE, title)

    def test_threats_and_law_count_once(self):
        self.assertEqual(score("Police arrest malware gang behind botnet"), 2)

    def test_funding_news_is_excluded(self):
        self.assertTrue(s.is_excluded({"title": "Dreeze Emerges From Stealth With $33M", "link": "https://x.com/a"}))


if __name__ == "__main__":
    unittest.main()
