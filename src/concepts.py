"""v59 · Mapa pojęć: the concept mirror of CyberSec Mozaika (Letter 57).

The bridge (cybersec-most) generates two files from the mother workbook; the
author passes them to the digest like the language mirror (step K5):

- data/glosariusz_pojecia.csv – id;kategoria;etap_ukc;technika_mitre;cwe;ciag
- data/nazwy_wlasne.csv – nazwa;typ

The top 5 of the week and the top 10 of the month show one tag line per case:
the category of its glossary entries, the Unified Kill Chain step and, for
vulnerabilities, the CWE type. Without the files the tops work as before.
"""

import csv
import re
from collections import Counter
from functools import lru_cache
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data"
CONCEPTS_PATH = DATA / "glosariusz_pojecia.csv"
NAMES_PATH = DATA / "nazwy_wlasne.csv"
MAX_CWE = 2


def read_rows(path):
    if not Path(path).exists():
        return []

    lines = [line for line in Path(path).read_text(encoding="utf-8-sig").splitlines() if not line.startswith("#")]
    return list(csv.DictReader(lines, delimiter=";"))


@lru_cache(maxsize=None)
def load_concepts(path=CONCEPTS_PATH):
    """{H###: row} from the concept mirror; {} when the file is missing."""
    return {row["id"]: row for row in read_rows(path) if row.get("id")}


@lru_cache(maxsize=None)
def load_names(path=NAMES_PATH):
    """[(name, type)] from the proper-name list; [] when the file is missing."""
    return [(row["nazwa"].strip(), row["typ"].strip()) for row in read_rows(path) if row.get("nazwa")]


def ukc_step(stage):
    """'I (Wejście) · 1 – Eksploatacja (Exploitation)' -> 'Unified Kill Chain 1: Eksploatacja'."""
    match = re.search(r"·\s*(\d+)\s*[–-]\s*(.+?)(?:\s*\([A-Za-z][^()]*\))?\s*$", stage)
    return f"Unified Kill Chain {match.group(1)}: {match.group(2).strip()}" if match else ""


def most_common(values):
    values = [value for value in values if value]
    return Counter(values).most_common(1)[0][0] if values else ""


def event_tags(event, concepts=None):
    """One tag line for a top case, or '' when its entries say nothing."""
    concepts = load_concepts() if concepts is None else concepts
    rows = [concepts[term] for term in event.get("terms", []) if term in concepts]

    if not rows:
        return ""

    parts = [most_common(row.get("kategoria", "") for row in rows)]
    parts.append(ukc_step(most_common(row.get("etap_ukc", "") for row in rows)))

    if event.get("cves"):
        cwes = []

        for row in rows:
            cwe = row.get("cwe", "").strip()

            if cwe and cwe not in cwes:
                cwes.append(cwe)

        parts.append(", ".join(cwes[:MAX_CWE]))

    parts = [part for part in parts if part]
    return "🏷️ " + " · ".join(parts) if parts else ""
