"""v55 · Oś czasu (List 45, task 6): timeline and glossary entries of a case."""
import json
import unittest
from pathlib import Path

import monthly_top

TOPS = Path(__file__).resolve().parent.parent / "data" / "tops"


class TestTimeline(unittest.TestCase):
    def test_all_articles_oldest_first_without_duplicates(self):
        event = [
            {"date": "2026-11-20", "source": "b.com", "title": "B", "link": "https://b.com/1", "terms": ["H090"],
             "related": [{"source": "c.com", "title": "C", "link": "https://c.com/1"}]},
            {"date": "2026-11-18", "source": "a.pl", "title": "A", "link": "https://a.pl/1", "terms": ["H150", "H090"],
             "related": [{"source": "b.com", "title": "B", "link": "https://b.com/1"}]},
        ]
        timeline = monthly_top.event_timeline(event)

        self.assertEqual([item["link"] for item in timeline], ["https://a.pl/1", "https://b.com/1", "https://c.com/1"])
        # v70 (List 63): plus summary and whats_new; _record is not saved.
        self.assertEqual({key: timeline[0][key] for key in ("date", "source", "title", "link")},
                         {"date": "2026-11-18", "source": "a.pl", "title": "A", "link": "https://a.pl/1"})
        self.assertEqual(set(timeline[0]), {"date", "source", "title", "link", "summary", "whats_new", "_record"})

    def test_fields_are_saved(self):
        self.assertIn("timeline", monthly_top.TOP_FIELDS)
        self.assertIn("terms", monthly_top.TOP_FIELDS)

    def test_saved_tops_have_a_timeline_for_every_article(self):
        for path in sorted(TOPS.glob("*.json")):
            for record in json.loads(path.read_text(encoding="utf-8")):
                self.assertTrue(0 < len(record["timeline"]) <= record["articles"], f"{path.name}: {record['title']}")
                self.assertTrue(all(term.startswith(("H", "DOP-")) for term in record["terms"]), path.name)


if __name__ == "__main__":
    unittest.main()
