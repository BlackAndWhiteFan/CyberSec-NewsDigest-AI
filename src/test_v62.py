"""v62 · Eksploatacja i fakty: Bridge Report W49."""
import unittest

from event_grouping import document_frequency, same_event
from language_rules import RULES
from summary_quality import added_claims, load_style

LIVESPACE_BEFORE = ("W aplikacji Livespace CRM doszło do wycieku danych, w którym ujawniono hasła przechowywane "
                    "w formie jawnej w systemie rejestracji.")
LIVESPACE_AFTER = ("W aplikacji Livespace CRM doszło do wycieku danych, w wyniku którego ujawniono hashe (skróty "
                   "haseł) przechowywane w formie jawnej w systemie rejestracji.")


class TestEksploatacja(unittest.TestCase):
    def test_noun_allowed_verb_still_listed(self):
        forms = [form for _, form, _ in load_style()]
        self.assertNotIn("eksploatacj*", forms)
        self.assertIn("eksploatuj*", forms)
        self.assertTrue(any("„Eksploatacja” podatności też jest poprawna" in rule for rule in RULES))


class TestCorrectorClaims(unittest.TestCase):
    def test_livespace_hashes_are_an_added_claim(self):
        self.assertEqual(added_claims(LIVESPACE_BEFORE, LIVESPACE_AFTER), ["hashe"])

    def test_same_claim_in_other_words_is_fine(self):
        self.assertEqual(added_claims("Wyciekły skróty haseł.", "Wyciekły hashe (skróty haseł)."), [])
        self.assertEqual(added_claims("To luka dnia zerowego.", "To luka zero-day."), [])
        self.assertEqual(added_claims("Luka jest wykorzystywana w atakach.", "Luka jest aktywnie wykorzystywana."), [])

    def test_exploit_is_not_exploitation(self):
        self.assertEqual(added_claims("Opublikowano exploit.", "Opublikowano exploit, luka jest aktywnie wykorzystywana."),
                         ["aktywne wykorzystywanie"])


class TestTwoWordNames(unittest.TestCase):
    def test_air_force_is_not_whatsapp_to_force(self):
        a = "Włamanie do Cloud One. Co wiadomo o ataku na platformę chmurową US Air Force?"
        b = "WhatsApp to Force iPhone Users to Update iOS as Website-Based Malware Attacks Spread"
        self.assertFalse(same_event(a, b, document_frequency([a, b])))

    def test_same_two_word_name_still_matches(self):
        a = "Atak hakerski na US Air Force. Zagrożenie dla danych wojskowych"
        b = "US Air Force cloud platform reportedly hacked in latest federal breach"
        self.assertTrue(same_event(a, b, document_frequency([a, b])))


if __name__ == "__main__":
    unittest.main()
