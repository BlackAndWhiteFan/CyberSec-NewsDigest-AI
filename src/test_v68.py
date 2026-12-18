"""v68 · Swojskie sprawy: Polish incidents, organizations and attack words score."""

import unittest

import ai_summaries as a
import article_selection as s


def score(title, link="https://sekurak.pl/a"):
    return s.prioritize_article({"title": title, "link": link, "description": ""})


class TestPolishIncidents(unittest.TestCase):
    def test_incident_titles_score_like_english_breaches(self):
        english = score("Redis Development Systems Hacked, Customer Data Exposed", "https://www.securityweek.com/r")
        self.assertGreaterEqual(score("Incydent bezpieczeństwa / wyciek w Tauron (TAURON Sprzedaż)"), english)
        self.assertGreaterEqual(score("Comarch informuje o incydencie / potencjalnym wycieku w BI Point"), english)

    def test_advice_on_incident_analysis_is_not_an_incident(self):
        self.assertNotIn("threats", s.categorize_article(
            {"title": "Jak używać AI do analizy incydentu?", "link": "https://x.pl", "description": ""}))


class TestPolishOrganizations(unittest.TestCase):
    def test_names_with_endings(self):
        for title in ("Cyberatak na Orlen", "Problemy Orlenu z płatnościami", "Wyciek w Tauronie", "Atak na ePUAP"):
            self.assertTrue(s.names_polish_organization(title), title)

    def test_longer_words_and_lowercase_do_not_match(self):
        for title in ("Energetyka pod ostrzałem", "Allegro ma non troppo".lower(), "Pekaowski"):
            self.assertFalse(s.names_polish_organization(title), title)


class TestAttackWords(unittest.TestCase):
    def test_hack_intrusion_theft(self):
        for title in ("Foxconn Confirms Server Hack Amid $15 Million Extortion Attempt",
                      "Chainalysis Confirms Intrusion Into Internal Tools",
                      "US Power Giant NRG Reveals Customer Data Theft"):
            self.assertIn("threats", s.categorize_article({"title": title, "link": "https://x.com", "description": ""}), title)

    def test_no_false_friends(self):
        for title in ("Hackathon winners announced", "Wojna i okupacja Krymu"):
            self.assertEqual(score(title), 0, title)


class TestPatchFiller(unittest.TestCase):
    def test_patch_nobody_mentioned(self):
        self.assertTrue(a.all_problems("Nie zgłoszono dostępnej łatki."))
        self.assertFalse(a.all_problems("Poprawka jest w wersji 1.9.3.1039."))


if __name__ == "__main__":
    unittest.main()
