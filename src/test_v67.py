"""v67 · Na miarę: a too large request is split, three style rules."""

import io
import json
import unittest
import urllib.error
from unittest import mock

import ai_summaries as a
import summary_quality as q


class TestSplitOn413(unittest.TestCase):
    def test_batch_is_split_for_the_same_model(self):
        calls = []

        def fake(provider, key, messages, opener, sleep, max_tokens=2000):
            ids = [item["id"] for item in json.loads(messages[-1]["content"])["artykuly"]]
            calls.append((provider["name"], ids))
            if len(ids) > 2:
                raise urllib.error.HTTPError("u", 413, "Payload Too Large", {}, io.BytesIO())
            return json.dumps({"streszczenia": [{"id": i, "tekst": f"Streszczenie {i}."} for i in ids]})

        providers = [{"name": "A", "key_variable": "K"}, {"name": "B", "key_variable": "K"}]
        batch = [(i, {"title": f"Tytuł {i}", "link": f"https://x.pl/{i}", "description": "Opis."}) for i in range(1, 5)]
        with mock.patch.object(a, "ask_provider", fake), \
                mock.patch.object(a, "enforce_rules", lambda p, k, m, c, summaries, *z: summaries):
            ok = a.summarize_batch(batch, providers, {"K": "k"}, None, None, [])
        self.assertTrue(ok)
        self.assertEqual(calls, [("A", [1, 2, 3, 4]), ("A", [1, 2]), ("A", [3, 4])])
        self.assertEqual([article["summary"] for _, article in batch],
                         ["Streszczenie 1.", "Streszczenie 2.", "Streszczenie 3.", "Streszczenie 4."])


class TestStyle(unittest.TestCase):
    def test_new_rules(self):
        self.assertEqual(len(q.style_problems("Hackerzy uzyskali dostęp przez voice phishing.")), 2)
        self.assertTrue(q.style_problems("Wiper napisany w Rustu."))
        self.assertEqual(q.style_problems("Atak hakerski opisał The Hacker News."), [])


if __name__ == "__main__":
    unittest.main()


class TestShorterAndFaster(unittest.TestCase):
    def test_correction_prompt_has_no_calque_list(self):
        messages = a.build_request_messages([(1, {"title": "x", "link": "https://x.pl", "description": "Orlen."})])
        self.assertIn("Unikaj kalk", messages[0]["content"])
        fixed = a.correction_messages(messages, '{"streszczenia": [{"id": 1, "tekst": "y"}]}', {1: ["problem"]})
        self.assertNotIn("Unikaj kalk", fixed[0]["content"])
        self.assertIn("Słowniczek", fixed[0]["content"])

    def test_timed_out_model_is_not_asked_again(self):
        calls = []

        def slow(system, user, opener):
            calls.append("slow")
            raise TimeoutError("The read operation timed out")

        def busy(system, user, opener):
            calls.append("busy")
            raise urllib.error.HTTPError("u", 503, "Service Unavailable", {}, io.BytesIO())

        items = [{"id": 1, "tekst": "Streszczenie."}]
        a.correct_in_chunks(items, [("slow", slow, 1), ("busy", busy, 1)], None, lambda s: None)
        self.assertEqual(calls.count("slow"), 1)
        self.assertEqual(calls.count("busy"), len(a.PROOFREAD_RETRY_WAITS) + 1)
