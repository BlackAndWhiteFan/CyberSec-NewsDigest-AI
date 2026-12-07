"""v61 · Mniej echa, więcej treści: echo summaries, thin items, advice pieces."""
import io
import unittest
from contextlib import redirect_stdout

from article_selection import THIN_SUMMARY, daily_rank, has_context_title
from event_grouping import merge_by_story
from language_rules import RULES

UK_PL = {"title": "Brytyjski sektor publiczny otrzyma zakaz płacenia okupów cyberprzestępcom",
         "link": "https://cyberdefence24.pl/uk", "source": "cyberdefence24.pl",
         "summary": "Rząd Wielkiej Brytanii wprowadzi zakaz płacenia okupów w atakach ransomware dla sektora "
                    "publicznego i infrastruktury krytycznej oraz obowiązek zgłaszania ataków."}
UK_EN = {"title": "U.K. to Ban Hospitals, Schools, and Critical Infrastructure From Paying Ransomware Gangs",
         "link": "https://thehackernews.com/uk", "source": "thehackernews.com",
         "summary": "Rząd Wielkiej Brytanii wprowadzi zakaz płacenia okupu grupom ransomware dla podmiotów sektora "
                    "publicznego i infrastruktury krytycznej. Ustawa przewiduje obowiązkowe zgłaszanie ataków w ciągu "
                    "72 godzin oraz pełny raport po 28 dniach."}
VEEAM = {"title": "Hackers now exploiting critical Veeam flaws patched in August",
         "link": "https://bleepingcomputer.com/veeam", "source": "bleepingcomputer.com",
         "summary": "W Veeam Service Provider Console występują dwie krytyczne podatności, które są aktywnie "
                    "wykorzystywane w atakach. Firma wydała aktualizację do wersji 9.3.0.35057."}
SAP = {"title": "SAP potwierdził cyberatak, kod źródłowy może być zagrożony",
       "link": "https://kapitanhack.pl/sap", "source": "kapitanhack.pl",
       "summary": "SAP potwierdził incydent, w którym hakerzy uzyskali dostęp do tokenów uwierzytelniających "
                  "pracowników i mogli kopiować oraz modyfikować kod źródłowy w serwisie GitHub."}


class TestEcho(unittest.TestCase):
    def test_polish_and_english_echo_merge(self):
        with redirect_stdout(io.StringIO()):
            merged = merge_by_story([dict(UK_PL), dict(VEEAM), dict(UK_EN), dict(SAP)])
        self.assertEqual(len(merged), 3)
        uk = next(item for item in merged if "Brytan" in item["summary"])
        self.assertEqual(len(uk["related"]), 1)

    def test_different_stories_stay_apart(self):
        with redirect_stdout(io.StringIO()):
            self.assertEqual(len(merge_by_story([dict(VEEAM), dict(SAP)])), 2)


class TestThinAndAdvice(unittest.TestCase):
    def test_thin_summary_ranks_one_lower(self):
        base = {"title": "A", "link": "https://example.com/a", "description": ""}
        full = dict(base, summary="x" * THIN_SUMMARY)
        thin = dict(base, summary="Port poinformował o wycieku danych.")
        self.assertEqual(daily_rank(full) - daily_rank(thin), 1)

    def test_advice_and_discussion_titles(self):
        for title in ("Sztuczna inteligencja weszła do energetyki. Jak nie stracić kontroli nad infrastrukturą krytyczną?",
                      "Patches Take Weeks, Here's What to Do Until Then"):
            self.assertTrue(has_context_title({"title": title}), title)

    def test_rules(self):
        joined = "\n".join(RULES)
        self.assertIn("fizycznym dostępem", joined)
        self.assertIn("Korea Południowa", joined)


if __name__ == "__main__":
    unittest.main()
