"""v60 · Kto co zrobił: a company that observes or reports an attack is not
its perpetrator (PW4, Letters 45 and 57).

25.11.2026 a summary said a campaign was run "przez grupę GreyNoise Threat 13";
GreyNoise is the company that watches scans and wrote the report. Names and
their types come from data/nazwy_wlasne.csv (concept mirror of CyberSec
Mozaika) and data/role_nazw.csv (the digest's own list of security firms).
"""

import re
from functools import lru_cache
from pathlib import Path

from concepts import DATA, load_names, read_rows

ROLES_PATH = DATA / "role_nazw.csv"

# Types that describe observers, vendors and services, never perpetrators.
OBSERVER_TYPE = re.compile(
    r"firma|organizacja|zespół badaczy|zespół krajowy|cert|producent|fintech|giełda|"
    r"wyszukiwarka|portal|serwis|narzędzie|konferencja|raport",
    re.IGNORECASE,
)
# Only these words may stand between the actor word and the name, so that
# "Hakerzy zaatakowali Check Point" (Check Point is the victim) stays fine.
ACTOR_ADJECTIVES = r"hakersk\w*|przestępcz\w*|cyberprzestępcz\w*|ransomware|APT|rosyjsk\w*|chińsk\w*|północnokoreańsk\w*|irańsk\w*"
ACTOR_WORDS = r"grup\w*|gang\w*|sprawc\w*|cyberprzestępc\w*|haker\w*|operator\w*|aktor\w*"


@lru_cache(maxsize=None)
def observers(path=ROLES_PATH):
    """[(name, type)] of names that must not be called perpetrators."""
    rows = [(row["nazwa"].strip(), row["typ"].strip()) for row in read_rows(path) if row.get("nazwa")]
    rows += [(name, kind) for name, kind in load_names() if OBSERVER_TYPE.search(kind)]
    return sorted(set(rows), key=lambda row: -len(row[0]))


def role_problems(text, names=None):
    """Soft problems for an observer named as the perpetrator ("grupa GreyNoise")."""
    problems = []

    for name, kind in observers() if names is None else names:
        pattern = re.compile(rf"(?i:\b(?:{ACTOR_WORDS})(?:\s+(?:{ACTOR_ADJECTIVES}))?)\s+{re.escape(name)}\w*")
        match = pattern.search(text)

        if match:
            problems.append(
                f"„{match.group(0)}” – {name} to {kind}, a nie sprawca ataku; napisz, że {name} "
                "opisał(a) albo zaobserwował(a) kampanię, a sprawcę nazwij tak, jak artykuł"
            )

    return problems
