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


class TestRankAndGrouping(unittest.TestCase):
    def test_wide_story_outranks_single_headline(self):
        orlen = {"title": "ORLEN potwierdza atak hakerski", "link": "https://cyberdefence24.pl/orlen", "description": "",
                 "related": [{"title": "Poważny cyberatak na Orlen", "link": "https://sekurak.pl/orlen"},
                             {"title": "Cyberatak na Orlen", "link": "https://cyberdefence24.pl/orlen2"}]}
        single = {"title": "Hackers Exploit Critical Barracuda Flaw", "link": "https://thehackernews.com/b", "description": ""}
        self.assertGreater(s.candidate_rank(orlen), s.candidate_rank(single))

    def test_lowercase_word_is_not_the_product_name(self):
        from event_grouping import document_frequency, same_event
        a = "Krytyczna luka w Oracle Database nieodkryta przez 24 lata. Czym jest Oracle24Shell?"
        b = "Redis suffers security breach exposing customer database backups"
        self.assertFalse(same_event(a, b, document_frequency([a, b])))
        c = "24-Year-Old Oracle24Shell Database Flaw Lets Attackers Run Code"
        self.assertTrue(same_event(a, c, document_frequency([a, c])))

    def test_cyberatak_na_counts_like_atak_na(self):
        # v68: Orlen is now also a Polish organization (+1), so another firm here.
        a = {"title": "Poważny cyberatak na Axpo", "link": "https://sekurak.pl/o", "description": ""}
        b = {"title": "Atak na spółkę Crédit Agricole. Wyciekły dane setek tysięcy osób", "link": "https://cyberdefence24.pl/c", "description": ""}
        self.assertEqual(s.prioritize_article(a), s.prioritize_article(b))

    def test_group_takes_best_score_of_its_articles(self):
        lead = {"title": "Spotkanie zespołu", "link": "https://sekurak.pl/o", "description": "",
                "related": [{"title": "ORLEN potwierdza atak hakerski w Polsce", "link": "https://cyberdefence24.pl/o"}]}
        self.assertEqual(s.group_score(lead), s.prioritize_article(lead["related"][0]))

    def test_item_without_summary_goes_last(self):
        items = [{"title": f"Hackers exploit critical flaw {i}", "link": f"https://x.com/{i}", "description": "",
                  "summary": "Pełne streszczenie z faktami z artykułu, które ma więcej niż jedno zdanie. " * 2} for i in range(10)]
        items.insert(0, {"title": "Incydent w CyberFolks. Cyberatak na hosting, zero-day exploited",
                         "link": "https://sekurak.pl/c", "description": "", "summary": ""})
        kept = s.limit_daily(items)
        self.assertNotIn("https://sekurak.pl/c", [item["link"] for item in kept])

    def test_correction_request_carries_only_problem_items(self):
        import json
        import ai_summaries as a
        messages = [{"role": "system", "content": "S"},
                    {"role": "user", "content": json.dumps({"artykuly": [{"id": i, "tytul": "t", "tekst": "x"} for i in range(1, 15)]})}]
        content = json.dumps({"streszczenia": [{"id": i, "tekst": "y"} for i in range(1, 15)]})
        fixed = a.correction_messages(messages, content, {4: ["problem"]})
        self.assertEqual([item["id"] for item in json.loads(fixed[1]["content"])["artykuly"]], [4])
        self.assertEqual([item["id"] for item in json.loads(fixed[2]["content"])["streszczenia"]], [4])

    def test_each_problem_summary_gets_its_own_request(self):
        import json
        from unittest import mock
        import ai_summaries as a
        calls = []

        def fake(provider, key, messages, opener, sleep, max_tokens=2000):
            ids = [item["id"] for item in json.loads(messages[-2]["content"])["streszczenia"]]
            calls.append((ids, max_tokens))
            return json.dumps({"streszczenia": [{"id": ids[0], "tekst": "Poprawione streszczenie."}]})

        problems = {1: ["a"], 2: ["b"]}
        content = json.dumps({"streszczenia": [{"id": 1, "tekst": "x"}, {"id": 2, "tekst": "y"}]})
        with mock.patch.object(a, "ask_provider", fake), mock.patch.object(a, "find_problems", lambda *z: problems):
            a.enforce_rules({"name": "P"}, "k", [{"role": "user", "content": "{}"}], content,
                            {1: "x", 2: "y"}, None, None)
        self.assertEqual(calls, [([1], a.CORRECTION_TOKENS), ([2], a.CORRECTION_TOKENS)])
