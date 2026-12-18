"""v69 · Bez plotek: kept reservations, one story by its firm, a subject."""

import unittest

import ai_summaries as a
import event_grouping as g
import summary_quality as q

RECORD = "Orlen said card payments were disrupted. The attack reportedly involved ransomware, according to local media."


class TestLostHedges(unittest.TestCase):
    def test_rumour_stated_as_fact(self):
        self.assertTrue(q.lost_hedges("W ataku na Orlen użyto ransomware.", RECORD))
        self.assertTrue(q.lost_hedges("Za atakiem stoi grupa APT28.", "The campaign is believed to be the work of APT28."))

    def test_reservation_kept(self):
        self.assertEqual(q.lost_hedges("Według nieoficjalnych informacji użyto ransomware.", RECORD), [])

    def test_confirmed_claim(self):
        self.assertEqual(q.lost_hedges("Gang ransomware Akira przyznał się do ataku.",
                                       "The Akira ransomware gang claimed the attack."), [])
        self.assertEqual(q.lost_hedges("Za atakiem stoi grupa APT28.",
                                       "Researchers attribute the campaign to APT28 with high confidence."), [])

    def test_in_all_problems(self):
        self.assertTrue(q.unsupported_labels("W ataku na Orlen użyto ransomware.", RECORD))


ORLEN = "Orlen doświadczył cyberataku, który spowodował tymczasowe utrudnienia w płatnościach kartą na stacjach paliw. Działania zabezpieczające wpłynęły na dostępność niektórych systemów informatycznych koncernu."
TAURON = "Tauron poinformował o możliwym nieuprawnionym dostępie do danych osobowych klientów w systemach spółek sprzedażowych. Firma prowadzi analizę i może wprowadzić przerwy w obsłudze klienta."
RECORD_SUMMARY = "Orlen i Tauron zgłosiły cyberataki, które zakłóciły płatności kartą na stacjach paliw oraz mogły doprowadzić do kradzieży danych klientów. Nie potwierdzono powiązania incydentów."


class TestNamedStory(unittest.TestCase):
    def setUp(self):
        self.items = [{"summary": ORLEN}, {"summary": TAURON}, {"summary": RECORD_SUMMARY}] + [
            {"summary": f"Inna sprawa numer {i} o czymś zupełnie innym."} for i in range(11)]
        self.frequency = g.story_frequency(self.items)

    def test_roundup_joins_the_orlen_story(self):
        self.assertTrue(g.same_story(self.items[0], self.items[2], self.frequency, 14))

    def test_two_firms_stay_apart(self):
        self.assertFalse(g.same_story(self.items[0], self.items[1], self.frequency, 14))

    def test_first_word_is_a_name(self):
        self.assertIn("orlen", g.name_stems(ORLEN))
        self.assertNotIn("firma", g.name_stems("Firma poinformowała o ataku."))

    def test_generic_names_do_not_join(self):
        a_ = "Ataki na Microsoft Exchange w Polsce: przestępcy przejmują serwery pocztowe firm i instalują webshelle."
        b_ = "Microsoft wydał łatki dla Windows: przestępcy przejmują konta użytkowników przez phishing i webshelle."
        items = [{"summary": a_}, {"summary": b_}] + [{"summary": f"Sprawa {i} zupełnie inna."} for i in range(10)]
        self.assertFalse(g.same_named_story(a_, b_, g.story_frequency(items), 12))


class TestSubject(unittest.TestCase):
    def test_subjectless_opener(self):
        self.assertTrue(a.all_problems("Wskazano na możliwość nieuprawnionego dostępu do danych klientów."))


if __name__ == "__main__":
    unittest.main()


class TestWritersWhenGroqRunsOut(unittest.TestCase):
    def test_mistral_is_the_last_writer(self):
        self.assertEqual([p["name"] for p in a.PROVIDERS][-1], "Mistral")
        self.assertEqual(a.PROVIDERS[-1]["key_variable"], "MISTRAL_API_KEY")

    def test_long_limit_is_not_waited_for(self):
        import io
        import urllib.error

        sleeps = []

        def opener(request, timeout=None):
            raise urllib.error.HTTPError("u", 429, "Too Many Requests", {"Retry-After": "3600"}, io.BytesIO())

        provider = dict(a.PROVIDERS[0])
        a.EXHAUSTED.clear()
        with self.assertRaises(urllib.error.HTTPError):
            a.ask_provider(provider, "k", [{"role": "user", "content": "x"}], opener, sleeps.append)
        self.assertIn(provider["name"], a.EXHAUSTED)
        self.assertNotIn(60, sleeps)
        a.EXHAUSTED.clear()
