"""v66 · Bez zmyśleń: no invented "no patch", transitive "wyciec", batches of 4."""

import unittest

import ai_summaries as a
import summary_quality as q

ORACLE = "Oracle udostępniło odpowiednią poprawkę 15 grudnia tego roku. Poprawkę zawierają wersje 19.33 i 23.26.4."


class TestNoPatch(unittest.TestCase):
    def test_invented_no_fix_is_rejected(self):
        for text in ("Luka istniała w kodzie przez 24 lata i nie została jeszcze naprawiona.",
                     "Luka była obecna w kodzie przez 24 lata i nadal nie ma dostępnej poprawki.",
                     "Brak poprawki dla wersji 21.x."):
            self.assertTrue(q.unsupported_labels(text, ORACLE), text)

    def test_fixed_is_fine(self):
        self.assertEqual(q.unsupported_labels("Poprawkę zawierają wersje 19.33 i 23.26.4.", ORACLE), [])

    def test_no_fix_said_in_the_article_stays(self):
        self.assertEqual(q.unsupported_labels("Nie ma jeszcze poprawki.", "Oracle has not yet released a fix."), [])
        self.assertEqual(q.unsupported_labels("Luka nie została jeszcze załatana.", "Luka nie została jeszcze załatana przez producenta."), [])


class TestLanguage(unittest.TestCase):
    def test_transitive_wyciec(self):
        self.assertTrue(q.style_problems("Napastnik wyciekł sekrety CI/CD."))
        self.assertEqual(q.style_problems("Wyciekły dane 400 tysięcy osób."), [])
        self.assertEqual(q.style_problems("Token wyciekł do sieci."), [])

    def test_rotated_credentials(self):
        self.assertTrue(q.style_problems("Firma obróciła potencjalnie zagrożone poświadczenia."))
        self.assertEqual(q.style_problems("Firma zrotowała poświadczenia."), [])


class TestBatch(unittest.TestCase):
    def test_batch_of_four(self):
        self.assertEqual(a.BATCH_SIZE, 4)


if __name__ == "__main__":
    unittest.main()
