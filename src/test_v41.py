"""v41: guard of the Karton Prasówki (docs/karton.html), ecosystem rule 9
"Karton zawsze aktualny" (Letters 24–25).

The Karton keeps one version marker, <meta name="prasowka-wersja"> (the
newest version in CHANGELOG_PL_EN.md). Every version updates the Karton in the
same round; a stale Karton turns this test red on the branch test run, before
the merge. v57 (author decision of 29.11.2026, Most README §6.8): the Karton
shows only Prasówka's own version; the mother workbook and bridge versions are
in the Bridge Report, so a mirror update (step K5) no longer touches the Karton.
"""

import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
KARTON = ROOT / "docs" / "karton.html"


def karton():
    return KARTON.read_text(encoding="utf-8")


def meta(name):
    match = re.search(rf'<meta name="{name}" content="([^"]+)">', karton())
    return match.group(1) if match else None


def changelog_version():
    text = (ROOT / "CHANGELOG_PL_EN.md").read_text(encoding="utf-8")
    return re.search(r"^## (v\d+[a-z]?)\b", text, re.MULTILINE).group(1)


def visible_state():
    return re.search(r'<div class="eyebrow">(.*?)</div>', karton()).group(1)


class TestKartonMarkers(unittest.TestCase):
    def test_karton_exists_with_own_marker_only(self):
        self.assertTrue(KARTON.exists(), "docs/karton.html is missing")
        self.assertIsNotNone(meta("prasowka-wersja"))
        self.assertIsNone(meta("plik-matka-wersja"), "the Karton shows only Prasówka's own version (v57)")

    def test_digest_version_matches_changelog(self):
        self.assertEqual(meta("prasowka-wersja"), changelog_version(),
                         "update docs/karton.html together with CHANGELOG_PL_EN.md")

    def test_visible_state_matches_markers(self):
        state = visible_state()
        self.assertIn(f"stan na {meta('prasowka-wersja')} ", state)
        self.assertNotIn("plik-matka", state)
        self.assertIn("Prasówka (CyberSec AI News Digest)", state)


class TestKartonNumbers(unittest.TestCase):
    def test_test_count_matches_suite(self):
        suite = unittest.defaultTestLoader.discover(str(ROOT / "src"), pattern="test_*.py",
                                                     top_level_dir=str(ROOT / "src"))
        shown = re.search(r"<b>(\d+)</b><span>testów jednostkowych</span>", karton()).group(1)
        self.assertEqual(int(shown), suite.countTestCases(),
                         "update the test count in docs/karton.html")


if __name__ == "__main__":
    unittest.main()
