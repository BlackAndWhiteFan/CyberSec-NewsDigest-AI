"""v63 · Ciąg dalszy po treści: continuation by summary content across days."""
import io
import unittest
from contextlib import redirect_stdout

import article_selection
from event_grouping import name_stems
from main import mark_continuations_by_story

SAP_5 = {"title": "SAP potwierdził cyberatak, kod źródłowy może być zagrożony", "date": "2026-12-05",
         "summary": "SAP potwierdził incydent, w którym hakerzy uzyskali dostęp do tokenów uwierzytelniających "
                    "pracowników i mogli kopiować oraz modyfikować kod źródłowy w serwisie GitHub. Firma nie "
                    "znalazła dowodów na nieautoryzowany dostęp do danych biznesowych klientów."}
SAP_8 = {"title": "SAP bada incydent związany z jego repozytoriami na GitHubie",
         "summary": "SAP potwierdziło incydent w swoich repozytoriach na GitHubie, w wyniku którego atakujący "
                    "wykradli tokeny uwierzytelniania pracowników i zmodyfikowali kod źródłowy. Firma nie wykryła "
                    "dowodów na nieautoryzowane naruszenie systemów ani danych klientów."}
RAILWAY = {"title": "Railway podało szczegóły incydentu",
           "summary": "Railway ujawniło, że nieuprawniona osoba mogła uzyskać dostęp do zaszyfrowanych zmiennych "
                      "środowiskowych klientów, w tym kluczy API i poświadczeń baz danych. Firma zaleciła "
                      "natychmiastową rotację wszystkich zmiennych środowiskowych."}
NORTHFLANK = {"title": "Northflank security breach", "date": "2026-11-02",
              "summary": "Firma Northflank poinformowała o incydencie, w którym wykradnięto i nieuprawnienie "
                         "wykorzystano klucze API AI klientów platformy. Firma zaleciła rotację wszystkich "
                         "zmiennych środowiskowych i kluczy po wykryciu wycieku."}


class TestContinuationByStory(unittest.TestCase):
    def run_mark(self, today, earlier):
        with redirect_stdout(io.StringIO()):
            mark_continuations_by_story(today, earlier)
        return [bool(article.get("continuation")) for article in today]

    def test_sap_in_polish_after_english_is_a_continuation(self):
        self.assertEqual(self.run_mark([dict(SAP_8)], [SAP_5]), [True])

    def test_similar_words_without_a_shared_name_are_not(self):
        self.assertEqual(self.run_mark([dict(RAILWAY)], [NORTHFLANK]), [False])

    def test_name_stems_skip_short_acronyms_and_keep_cve_ids(self):
        stems = name_stems("Luka w PHP i API. Dotyczy CVE-2026-113585 w oprogramowaniu Livespace.")
        self.assertIn("cve-2026-113585", stems)
        self.assertIn("livesp", stems)
        self.assertNotIn("php", stems)
        self.assertNotIn("api", stems)


class TestPqc(unittest.TestCase):
    def test_pqc_acronym_is_guidance(self):
        article = {"title": "Amid Encryption Rumors, Anthropic Reveals AI Found Attack on PQC", "description": ""}
        self.assertIn("guidance", article_selection.categorize_article(article))


if __name__ == "__main__":
    unittest.main()
