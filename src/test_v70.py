"""v70 · Co nowego: summary and whats_new in the timeline of data/tops/ (List 63)."""

import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import ai_summaries as a
import monthly_top

EVENT = [
    {"date": "2026-12-08", "source": "x.com", "title": "NemesIIS flaw in IIS", "link": "https://x.com/1",
     "summary": "Microsoft wydał poprawkę luki NemesIIS (CVE-2026-142748) w IIS 8 grudnia 2026 r.",
     "related": [{"source": "y.com", "title": "IIS RCE patched", "link": "https://y.com/1"}]},
    {"date": "2026-12-12", "source": "z.com", "title": "NemesIIS worm", "link": "https://z.com/1",
     "summary": "Badacze opisali robaka, który wykorzystuje lukę NemesIIS i sam atakuje kolejne serwery IIS."},
]


def event():
    return {"title": "NemesIIS", "timeline": monthly_top.event_timeline(EVENT)}


class TestTimelineFields(unittest.TestCase):
    def test_summary_from_the_archive_record(self):
        timeline = monthly_top.event_timeline(EVENT)
        self.assertEqual([item["summary"] for item in timeline],
                         [EVENT[0]["summary"], EVENT[0]["summary"], EVENT[1]["summary"]])
        self.assertTrue(all(item["whats_new"] is None for item in timeline))

    def test_saved_without_internal_keys(self):
        with tempfile.TemporaryDirectory() as folder:
            path = monthly_top.save_top("weekly", "2026-W50", [event()], folder)
            saved = json.loads(Path(path).read_text(encoding="utf-8"))[0]["timeline"]
        self.assertEqual(set(saved[0]), {"date", "source", "title", "link", "summary", "whats_new"})


class TestWhatsNew(unittest.TestCase):
    def run_with(self, answer):
        events = [event()]

        def fake(items, writers, opener, sleep, system=None, key=None, log=None):
            self.requests = items
            return {1: answer}, {}, {1: "test"}

        with mock.patch.object(a, "correct_in_chunks", fake), mock.patch.object(a, "event_writers", lambda *z: []):
            a.whats_new_for_events(events, {"GROQ_API_KEY": "k"})
        return events[0]["timeline"]

    def test_one_request_per_later_record(self):
        self.run_with("Pojawia się robak, który sam atakuje kolejne serwery IIS.")
        self.assertEqual(len(self.requests), 1)
        self.assertEqual(self.requests[0]["wczesniej"], [EVENT[0]["summary"]])
        self.assertEqual(self.requests[0]["nowy"], EVENT[1]["summary"])

    def test_sentence_goes_on_the_new_article_only(self):
        timeline = self.run_with("Pojawia się robak, który sam atakuje kolejne serwery IIS.")
        self.assertEqual([item["whats_new"] for item in timeline],
                         [None, None, "Pojawia się robak, który sam atakuje kolejne serwery IIS."])

    def test_nothing_new_filler_and_too_long_stay_null(self):
        for answer in ("BRAK", "Sytuacja się zaostrza.", "Sprawa nabiera tempa.", "Pojawiły się nowe informacje.",
                       "Pojawia się robak " + "bardzo " * 30 + "groźny."):
            self.assertIsNone(self.run_with(answer)[-1]["whats_new"], answer)

    def test_first_article_has_no_request(self):
        self.assertEqual(a.whats_new_items([{"timeline": monthly_top.event_timeline(EVENT[:1])}]), [])


if __name__ == "__main__":
    unittest.main()
