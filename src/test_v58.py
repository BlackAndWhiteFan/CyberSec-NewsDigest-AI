"""v58 · Głos wielu serwisów: guidance keywords and wide coverage."""
import io
import unittest
from contextlib import redirect_stdout

import article_selection as s


def art(title, host):
    return {"title": title, "link": f"https://{host}/a", "source": host, "description": ""}


class TestGuidance(unittest.TestCase):
    def test_post_quantum_and_agency_warnings_score(self):
        for title in (
            "NSA Urges Immediate Post-Quantum Cryptography Migration as AI Speeds Up Attacks",
            "CISA, ONCD, NSA issue cryptography warnings, quantum-resistance guidance",
            "Governments, Tech Giants Urge Faster Transition to Post-Quantum Cryptography",
        ):
            self.assertGreaterEqual(s.prioritize_article(art(title, "x.com")), s.MIN_PRIORITY_SCORE, title)

    def test_polish_post_quantum_is_guidance(self):
        self.assertIn("guidance", s.categorize_article(art("Apel o przejście na kryptografię postkwantową", "a.pl")))

    def test_plain_quantum_marketing_is_not(self):
        self.assertNotIn("guidance", s.categorize_article(art("New quantum computer startup raises funds", "a.com")))


class TestWideCoverage(unittest.TestCase):
    def test_story_in_three_services_passes_without_keywords(self):
        articles = [
            art("Tech giants sign rare joint statement on encryption", "a.com"),
            art("Rare joint statement on encryption signed by tech giants", "b.com"),
            art("Tech giants' joint statement on encryption explained", "c.com"),
            art("Unrelated product launch", "d.com"),
        ]
        with redirect_stdout(io.StringIO()):
            kept = s.relevant_articles(articles)
        self.assertEqual([a["source"] for a in kept], ["a.com", "b.com", "c.com"])

    def test_two_services_are_not_enough(self):
        articles = [
            art("Tech giants sign rare joint statement on encryption", "a.com"),
            art("Rare joint statement on encryption signed by tech giants", "b.com"),
        ]
        with redirect_stdout(io.StringIO()):
            self.assertEqual(s.relevant_articles(articles), [])

    def test_one_service_many_times_is_not_wide(self):
        articles = [art(f"Tech giants joint statement on encryption, part {n}", "a.com") for n in range(4)]
        with redirect_stdout(io.StringIO()):
            self.assertEqual(s.relevant_articles(articles), [])


if __name__ == "__main__":
    unittest.main()
