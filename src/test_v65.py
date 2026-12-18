"""v65 · Sprawa w toku: summaries from the whole group, the first word as a
name, and one honest line for a wide story without a summary."""

import unittest

import ai_summaries as a
import summary_quality as q


ORLEN = {
    "title": "Poważny cyberatak na Orlen",
    "link": "https://sekurak.pl/orlen",
    "description": "Orlen ma problemy z dostępem do niektórych systemów. Trwa spotkanie zespołu kryzysowego.",
    "related": [
        {"title": "Cyberatak na Orlen. Możliwe problemy z płatnościami", "link": "https://cyberdefence24.pl/a",
         "description": "Na ograniczonej liczbie stacji występują utrudnienia przy płatnościach kartami, a część systemów zablokowano."},
        {"title": "ORLEN potwierdza atak hakerski", "link": "https://cyberdefence24.pl/b",
         "description": "Spółka potwierdziła atak hakerski i powiadomiła odpowiednie służby oraz CSIRT."},
    ],
}


class TestGroupMaterial(unittest.TestCase):
    def test_other_articles_go_to_the_ai(self):
        text = a.summary_source(ORLEN)
        self.assertIn("Inne źródło (cyberdefence24.pl): Na ograniczonej liczbie stacji", text)
        self.assertIn("powiadomiła odpowiednie służby", text)

    def test_fact_check_material_has_them_too(self):
        self.assertIn("płatnościach kartami", a.summary_material(ORLEN))

    def test_page_fetch_length_is_without_group(self):
        self.assertEqual(a.summary_source(ORLEN, with_group=False), ORLEN["description"])

    def test_texts_are_cut(self):
        long = dict(ORLEN, related=[{"title": "t", "link": "https://x.com/a", "description": "słowo " * 300}])
        self.assertLess(len(a.group_material(long)), a.RELATED_TEXT_LIMIT + 60)


class TestFirstWordName(unittest.TestCase):
    def test_firm_name_at_the_start_is_concrete(self):
        self.assertEqual(q.empty_sentences(
            "Orlen został celem poważnego ataku hakerskiego, który spowodował tymczasowe utrudnienia."), [])

    def test_common_word_at_the_start_is_not(self):
        self.assertTrue(q.empty_sentences("Sytuacja jest poważna i wymaga czujności."))


class TestInProgress(unittest.TestCase):
    def test_wide_story_without_summary_keeps_one_line(self):
        story = dict(ORLEN, summary="")
        single = {"title": "x", "link": "https://x.com", "summary": ""}
        self.assertEqual(a.mark_in_progress([story, single]), 1)
        self.assertEqual(story["summary"], a.IN_PROGRESS_SUMMARY)
        self.assertEqual(single["summary"], "")


if __name__ == "__main__":
    unittest.main()


class TestNewFillers(unittest.TestCase):
    def test_install_formula_and_source_mention(self):
        self.assertTrue(a.all_problems("Łatki są dostępne i zaleca się ich niezwłoczne zainstalowanie."))
        self.assertTrue(a.all_problems("Według innego źródła, hakerzy naruszyli system DOJ."))
        self.assertFalse(a.all_problems("Zaleca się zastosowanie SAP Security Note 3849308."))
