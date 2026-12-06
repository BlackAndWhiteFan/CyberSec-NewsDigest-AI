"""v60 · Kto co zrobił: observers are not perpetrators; notes fixed by the corrector."""
import unittest

from language_notes import after_proofreading
from roles import observers, role_problems
from summary_quality import quality_problems

GREYNOISE = ("Serwery Check Point zostały zhakowane w kampanii prowadzonej przez grupę "
             "GreyNoise Threat 13 z ponad 99 adresów IP.")


class TestRoles(unittest.TestCase):
    def test_greynoise_case(self):
        problems = role_problems(GREYNOISE)
        self.assertEqual(len(problems), 1)
        self.assertIn("„grupę GreyNoise”", problems[0])
        self.assertIn("nie sprawca", problems[0])

    def test_role_problem_is_soft(self):
        self.assertTrue(any("GreyNoise" in p for p in quality_problems(GREYNOISE)))
        self.assertFalse(any("GreyNoise" in p for p in quality_problems(GREYNOISE, soft=False)))

    def test_observer_as_source_or_victim_is_fine(self):
        for text in (
            "Według GreyNoise grupa ShinyHunters skanuje serwery.",
            "Hakerzy zaatakowali Check Point i ESET.",
            "Badacze Check Point Research opisali grupę Storm-2570.",
        ):
            self.assertEqual(role_problems(text), [], text)

    def test_names_from_the_concept_mirror(self):
        names = dict(observers())
        self.assertIn("Mandiant", names)
        self.assertNotIn("ShinyHunters", names)
        self.assertTrue(role_problems("Atak przeprowadziła grupa hakerska Mandiant."))


class TestNotesAfterProofreading(unittest.TestCase):
    def test_removed_calque_counts_as_fixed(self):
        notes = [{"type": "style", "used": "nieautoryzowanemu atakującemu", "fixed_by": "remains"},
                 {"type": "style", "used": "zero-dayów", "fixed_by": "remains"}]
        after_proofreading(notes, "Luka daje atakującemu bez uwierzytelnienia RCE; trzy zero-dayów.")
        self.assertEqual([note["fixed_by"] for note in notes], ["ai", "remains"])


if __name__ == "__main__":
    unittest.main()
