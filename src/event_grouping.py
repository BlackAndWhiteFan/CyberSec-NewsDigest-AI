"""Detection of the same event reported by different sources.

Titles are compared word by word. Each word is shortened to its first
STEM_LENGTH letters, so Polish inflected forms ("Fakturownia",
"Fakturowni") and English forms ("patches", "patched") match. A shared word
counts only when it is rare in the day's pool of articles: "Fakturownia",
found in two titles, is strong evidence; "Microsoft", found in ten, is not.
Generic security vocabulary ("exploit", "wyciek", "million"...) is ignored.

Two titles describe the same event when they share a CVE identifier or an
event name made of letters and digits ("PHP2Shell", "Plex2Shell", "Log4j";
v26), when
their rare shared words reach SIMILARITY_THRESHOLD, or when they share one
name found in no other title. A word counts as a name when it has a capital
letter inside ("BeyondTrust") or is capitalized in the middle of a title
written in sentence case ("ofiarą firma Fakturownia.pl"). In Title Case
titles every word is capitalized, so capitalization says nothing there.

The rules favour precision: a missed duplicate only repeats a story, while a
false match would hide a different one.

Event names with digits are checked before word rarity, because a big event
appears in many titles of the day ("PHP2Shell" in five), so its name is not
"rare" (seen in the digest test of 22.10.2026: three PHP2Shell articles shown
separately). Such a shared name or CVE is also strong enough to merge two
articles from the same source (The Hacker News wrote about PHP2Shell twice).
"""

import re
from collections import Counter

from article_selection import is_roundup, prioritize_article, source_domain
from kev import article_cves


STEM_LENGTH = 5
MIN_WORD_LENGTH = 3
SIMILARITY_THRESHOLD = 2.0
NAME_MIN_LENGTH = 6
NAME_ENDING_LENGTH = 3

CVE_PATTERN = re.compile(r"cve-\d{4}-\d{4,}")
# A word of at least 5 characters with at least 2 letters and a digit.
EVENT_NAME_PATTERN = re.compile(r"(?<![\w-])(?=\w*[^\W\d_]\w*[^\W\d_])(?=\w*\d)\w{5,}(?![\w-])")
# Names of threat groups and generic technical names with digits are not one
# event: APT28 or Storm-1849 appear in many different stories.
NOT_EVENT_NAME = re.compile(r"^(apt|unc|fin|ta|tag|storm|dev|uat|win|windows|covid|ipv|sha|aes|arm|x86|x64)\d")

STOPWORDS = frozenset(
    """
    the and for with from that this into over after amid about via are was
    has have its new how why what who all can may than more most out off
    against under using use used now not but you your our their they his her
    one two three four five six first last says said report reports
    oraz jak dla czy ale lub nie się jest są był była było przez przy pod nad
    już jeszcze tylko nowy nowa nowe nowych nowym kolejny kolejna kolejne
    tym razem czyli który która które którzy jego jej ich tego tej ten
    """.split()
)


# Stems of generic news and security words that say nothing about which
# event an article describes.
GENERIC_STEMS = frozenset(
    """
    explo vulne attac hacke secur criti patch updat flaw zero day bug bugs
    warns fixes resea milli billi recor data users custo remot code malwa
    ranso breac leak leaks targe activ campa actor threa group syste devic
    serve netwo softw onlin compa firms gover state natio servi appli
    dane danyc wycie atak ataku ataki cyber haker włama podat luka luki lukę
    firma firmy firm polsk polsc polak polac ofiar spraw użytk klien pacje
    bezpi inter sieci kolej milio rekor syste aplik usług dostę infor
    """.split()
)


def title_cves(title):
    return set(CVE_PATTERN.findall(title.casefold()))


# v44: product names written as capitals, a hyphen or a space and a number
# ("GPT-6", "GPT 6": three articles on 7.11.2026 shown separately).
PRODUCT_VERSION = re.compile(r"(?<![\w-])([A-Z]{3,})[- ](\d{1,2})(?![\w.,])")
NOT_PRODUCT_VERSION = frozenset({"aes", "sha", "rsa", "cve", "top", "ios", "tls", "ssl", "php", "usb", "nis"})


def title_event_names(title):
    """Names with letters and digits, e.g. "php2shell" (CVE ids excluded)."""
    names = EVENT_NAME_PATTERN.findall(CVE_PATTERN.sub(" ", title.casefold()))
    names = {name for name in names if not NOT_EVENT_NAME.match(name)}
    names |= {
        f"{letters.lower()}{number}"
        for letters, number in PRODUCT_VERSION.findall(CVE_PATTERN.sub(" ", title))
        if letters.lower() not in NOT_PRODUCT_VERSION
    }
    return names


# v50: Microsoft's monthly security update has many titles ("November
# 2026 Patch Tuesday fixes 1,235 flaws", "Microsoft Fixes Nearly 1,100
# Security Vulnerabilities", 11.11.2026), with different numbers and no
# shared CVE or rare name.
PATCH_TUESDAY = re.compile(r"patch tuesday|wtorek z łatkami|wtorkowe łatki", re.IGNORECASE)
MICROSOFT_FIXES = re.compile(
    r"microsoft\W.*\b(?:fix\w*|patch\w*|łat\w*|napraw\w*)\b.*?\b\d[\d,. ]*\s*"
    r"(?:\w+\s+)?(?:flaws|vulnerabilities|bugs|security|luk\w*|podatnoś\w*|błęd\w*)",
    re.IGNORECASE,
)


def is_patch_tuesday(title):
    return bool(PATCH_TUESDAY.search(title) or MICROSOFT_FIXES.search(title))


def strong_match(title_a, title_b):
    """True when two titles share a CVE id or an event name with digits, or
    both report Microsoft's monthly security update (v50)."""
    return bool(
        title_cves(title_a) & title_cves(title_b)
        or title_event_names(title_a) & title_event_names(title_b)
        or is_patch_tuesday(title_a) and is_patch_tuesday(title_b)
    )


def is_title_case(words):
    """Return True when most longer words of a title are capitalized."""
    long_words = [word for word in words if len(word) >= 4 and word[0].isalpha()]

    if not long_words:
        return False

    capitalized = sum(1 for word in long_words if word[0].isupper())
    return capitalized / len(long_words) >= 0.6


def title_words(title):
    """Return {stem: (word, looks_like_name)} for comparing titles."""
    text = CVE_PATTERN.sub(" ", title)
    tokens = list(re.finditer(r"\w+", text))
    title_case = is_title_case([token.group() for token in tokens])
    words = {}

    for position, token in enumerate(tokens):
        original = token.group()
        word = original.casefold()

        if len(word) < MIN_WORD_LENGTH or word.isdigit() or word in STOPWORDS:
            continue

        stem = word[:STEM_LENGTH]

        if stem in GENERIC_STEMS:
            continue

        sentence_start = position == 0 or text[: token.start()].rstrip()[-1:] in ".:!?"
        name_like = bool(re.search(r"[a-ząćęłńóśźż][A-ZĄĆĘŁŃÓŚŹŻ]", original)) or (
            not title_case and original[0].isupper() and not sentence_start
        )

        previous_word, previous_name = words.get(stem, ("", False))
        words[stem] = (max(word, previous_word, key=len), name_like or previous_name)

    return words


def title_stems(title):
    """Return the set of word stems used for comparing titles."""
    return set(title_words(title))


def document_frequency(titles):
    """Count in how many distinct titles each stem appears."""
    counts = {}

    for title in set(titles):
        for stem in title_stems(title):
            counts[stem] = counts.get(stem, 0) + 1

    return counts


def stem_weight(count, rare_limit=2):
    """Weight of a shared stem found in `count` titles of the pool."""
    if count <= rare_limit:
        return 1.0

    if count == rare_limit + 1:
        return 0.25

    return 0.0


# v31: names of companies and products in Title Case titles ("Quest
# Diagnostics", "Capcom"). In such titles every word is capitalized, so the
# name rule further below says nothing. Two rules:
# 1. A pair of capitalized, non-generic words shared by both titles and rare
#    in the pool ("Quest Diagnostics").
# 2. A single shared word counts only when the article texts (descriptions,
#    Polish summaries) show it is a name: always capitalized, never written
#    in lowercase ("Capcom"). Without such evidence ("Popular", "Allows") a
#    single word never merges stories.
# Common platform names appear in different stories on the same day, so
# they never count.
COMMON_NAMES = frozenset(
    """
    microsoft google apple amazon meta windows linux android chrome firefox
    office exchange azure cloud server servers update updates security cisa
    fbi nsa europol interpol github openai cisco fortinet ivanti oracle
    router routers plugin plugins browser browsers firewall firewalls
    report reports warning researchers python javascript wordpress docker
    kubernetes nodejs gitlab apache nginx
    center centre manager software product products platform portal suite
    studio console service services system systems enterprise edition
    """.split()
)
# v33: the product-type words at the end ("Siemens Software Center" and
# "Atlassian … Data Center", 26.10.2026) name no company on their own.
CAPITALIZED = re.compile(r"[A-ZĄĆĘŁŃÓŚŹŻ][\w-]*")


# v48: Polish endings on common platform names ("Androida", "Windowsa",
# "Microsoftu") – on 10.11.2026 a Telegram flaw "na Androida" joined an
# APT29 campaign against "iOS i Androida".
COMMON_STEMS = COMMON_NAMES | {"linuks", "iphone", "ipad", "macos"}


def common_platform(lower):
    return lower in COMMON_STEMS or any(
        lower.startswith(name) and len(lower) - len(name) <= NAME_ENDING_LENGTH
        for name in COMMON_STEMS
        if len(name) >= 5
    )


def usable_name(word):
    lower = word.casefold()
    return not (
        len(lower) < 4
        or lower in STOPWORDS
        or common_platform(lower)
        or lower[:STEM_LENGTH] in GENERIC_STEMS
        or NOT_EVENT_NAME.match(lower)
        or lower.isdigit()
    )


def title_name_pairs(title):
    """Pairs of consecutive capitalized usable words, lowercased."""
    words = re.findall(r"[\w-]+", CVE_PATTERN.sub(" ", title))
    return {
        f"{a.casefold()} {b.casefold()}"
        for a, b in zip(words, words[1:])
        if CAPITALIZED.fullmatch(a) and CAPITALIZED.fullmatch(b) and usable_name(a) and usable_name(b)
    }


def text_names(texts):
    """Words that the texts show to be names: always capitalized, never
    written in lowercase ("Capcom potwierdziło…", "…dewelopera Capcom").
    The texts are article descriptions and Polish summaries, where ordinary
    words also appear in lowercase."""
    capitalized, lowercase = set(), set()

    for text in texts:
        for word in re.findall(r"[\w-]+", re.sub(r"<[^>]+>", " ", text or "")):
            if word.islower():
                lowercase.add(word)
            elif CAPITALIZED.fullmatch(word) and not word.isupper():
                capitalized.add(word.casefold())

    return {name for name in capitalized - lowercase if usable_name(name)}


def shared_rare_name(title_a, title_b, frequency, rare_limit, names=frozenset()):
    """True when both titles name the same rare company or product."""
    for pair in title_name_pairs(title_a) & title_name_pairs(title_b):
        if all(frequency.get(word[:STEM_LENGTH], 2) <= rare_limit for word in pair.split()):
            return True

    words_a = {word.casefold() for word in re.findall(r"[\w-]+", title_a)}
    words_b = {word.casefold() for word in re.findall(r"[\w-]+", title_b)}

    return any(
        len(word) >= 5 and frequency.get(word[:STEM_LENGTH], 2) <= rare_limit
        for word in words_a & words_b & set(names)
        if usable_name(word)
    )


# v44: places are names, but not of one event ("Japan Airlines" and
# "Japan's GMO", 29.10.2026).
PLACE_NAMES = frozenset(
    """
    japan japonia china chiny chin russia rosja rosji ukraine ukraina ukrainy
    europe europa europie europy poland polska polski usa america ameryka
    iran israel izrael korea north south india indie brazil germany niemcy
    france francja francji britain british brytyjski london california
    florida texas
    """.split()
)
FREQUENT_NAME_LIMIT = 8


def neighbour_before(title, word):
    """The word right before `word` in a title ('' at the start)."""
    match = re.search(rf"(\w[\w.-]*)\s+{re.escape(word)}\b", title, re.IGNORECASE)
    return match.group(1) if match else ""


# Small words that English Title Case leaves lowercase: after them a
# capitalized word is an ordinary word of the headline ("to Force").
TITLE_SMALL_WORDS = frozenset("to the a an of for and as in on by with from at or".split())


def part_of_other_name(title_a, word_a, title_b, word_b):
    """v62: True when the word ends a longer name in one title ("US Air Force")
    and stands after a small word of an English headline in the other ("to
    Force"). Narrow on purpose: Title Case capitalizes every other word, so
    only the small words show that the word is not a name."""
    before_a = neighbour_before(title_a, word_a)
    before_b = neighbour_before(title_b, word_b)

    def joins_name(before):
        return len(before) > 1 and before[0].isupper() and before.casefold() not in TITLE_SMALL_WORDS

    def small(before):
        return before in TITLE_SMALL_WORDS

    return (joins_name(before_a) and small(before_b)) or (joins_name(before_b) and small(before_a))


def common_word_in(title, word):
    """v64: True when `word` stands lowercase inside a sentence-case title."""
    words = re.findall(r"[^\W\d_][\w'’-]*", title)
    long_words = [w for w in words[1:] if len(w) > 3]

    if long_words and sum(w[0].isupper() for w in long_words) / len(long_words) >= 0.6:
        return False  # Title Case headline: capital letters say nothing

    return any(w == word.casefold() and w.islower() for w in words[1:])


def cut_inner_capital_name(title, word, other):
    """True when word is written with a capital inside in title ("LinkedIn")
    and other stops before that capital ("Linked"); an ending on either side
    ("LinkedInie") is fine."""
    for token in re.findall(r"\w+", title):
        if token.casefold() != word:
            continue

        inner = [index for index, letter in enumerate(token) if index and letter.isupper()]

        if inner and len(other) <= inner[-1]:
            return True

    return False


def shared_frequent_name(title_a, title_b, frequency, names=frozenset()):
    """v44: one company or product named in both titles, even when it is in
    many titles of the day.

    A big event appears in many titles, so its name is not "rare" and the
    rarity rules miss it: Chainalysis (2.11 and 7.11.2026), Binance (31.10,
    4.11) and OpenSSH (6.11) each went out twice. The word must look like a
    name in a title (capital inside "OpenSSH", capital in the middle of a
    sentence-case title "z Binance"), or be a name in the article texts and
    capitalized in both titles. Common platforms (COMMON_NAMES), places and
    words in more than FREQUENT_NAME_LIMIT titles never count.
    """
    words_a = title_words(title_a)
    words_b = title_words(title_b)
    capitalized_a = {word.casefold() for word in re.findall(r"\w+", title_a) if word[0].isupper()}
    capitalized_b = {word.casefold() for word in re.findall(r"\w+", title_b) if word[0].isupper()}

    for stem in words_a.keys() & words_b.keys():
        word_a, name_a = words_a[stem]
        word_b, name_b = words_b[stem]

        if (
            frequency.get(stem, 2) > FREQUENT_NAME_LIMIT
            or max(len(word_a), len(word_b)) < 5
            or abs(len(word_a) - len(word_b)) > NAME_ENDING_LENGTH
            or not same_name(word_a, word_b)
            or word_a in PLACE_NAMES
            or word_b in PLACE_NAMES
            or not usable_name(word_a)
            or not usable_name(word_b)
        ):
            continue

        # v62: a word of a two-word name ("US Air Force") is not the same
        # name as the word alone ("WhatsApp to Force iPhone Users…", 2.12.2026).
        if part_of_other_name(title_a, word_a, title_b, word_b):
            continue

        # v64: a name in one title ("Oracle Database") written as an ordinary
        # lowercase word in a sentence-case title ("…exposing customer database
        # backups", Redis, 17.12.2026) is not the same name.
        if common_word_in(title_a, word_a) or common_word_in(title_b, word_b):
            continue

        # v66: a name with a capital inside ("LinkedIn", "OpenSSH") is matched
        # only by itself with an ending, not by its beginning ("Candiru-Linked
        # WeChat Exploit…" joined "…rekrutacji na LinkedIn", 1Password, 18.12.2026).
        if cut_inner_capital_name(title_a, word_a, word_b) or cut_inner_capital_name(title_b, word_b, word_a):
            continue

        in_texts = (word_a in names or word_b in names) and word_a in capitalized_a and word_b in capitalized_b

        if name_a or name_b or in_texts:
            return True

    return False


def same_event(title_a, title_b, frequency, threshold=SIMILARITY_THRESHOLD, rare_limit=2, names=frozenset()):
    """Return True when two titles most likely describe the same event.

    rare_limit is the largest number of titles in which a word still counts
    as rare. Within one day it is 2 (only the compared pair); across a month
    it grows with the event, whose name appears in all of its articles.
    """
    if strong_match(title_a, title_b):
        return True

    words_a = title_words(title_a)
    words_b = title_words(title_b)
    shared = words_a.keys() & words_b.keys()

    score = sum(stem_weight(frequency.get(stem, 2), rare_limit) for stem in shared)

    if score >= threshold:
        return True

    if shared_rare_name(title_a, title_b, frequency, rare_limit, names):
        return True

    if shared_frequent_name(title_a, title_b, frequency, names):
        return True

    # One name found only in these titles. The two words may differ only by
    # an inflectional ending (at most NAME_ENDING_LENGTH letters), so the name
    # "Medyc" does not match the adjective "medycznej".
    return any(
        frequency.get(stem, 2) <= rare_limit
        and (words_a[stem][1] or words_b[stem][1])
        and max(len(words_a[stem][0]), len(words_b[stem][0])) >= NAME_MIN_LENGTH
        and abs(len(words_a[stem][0]) - len(words_b[stem][0])) <= NAME_ENDING_LENGTH
        and same_name(words_a[stem][0], words_b[stem][0])
        and not common_word_in(title_a, words_a[stem][0])
        and not common_word_in(title_b, words_b[stem][0])
        and not cut_inner_capital_name(title_a, words_a[stem][0], words_b[stem][0])
        and not cut_inner_capital_name(title_b, words_b[stem][0], words_a[stem][0])
        for stem in shared
    )


def same_name(word_a, word_b):
    """True when two words are one name in different inflected forms (v33).

    The weekly top of 26.10.2026 merged "Fortinet" with "FortiSIEM" (only
    the beginning "forti" is shared) and an MCP Python SDK story with a
    Pillow flaw (Python is a platform name, see COMMON_NAMES). Forms of one
    name share everything but the ending: "Capcom" / "Capcomu",
    "Fakturownia" / "Fakturowni".
    """
    a, b = word_a.casefold(), word_b.casefold()

    if not (usable_name(a) and usable_name(b)):
        return False

    shorter = min(len(a), len(b))
    prefix = 0

    while prefix < shorter and a[prefix] == b[prefix]:
        prefix += 1

    return prefix >= shorter - 2


def is_polish(article):
    return source_domain(article).endswith(".pl")


def representative_key(article):
    """Order group members: highest score first, Polish sources on ties."""
    return (prioritize_article(article), is_polish(article))


def group_events(articles, pool=None):
    """Merge articles about the same event from different sources.

    Articles are taken from the highest priority down; each one joins the
    first group whose leading article describes the same event, otherwise it
    starts a new group. Comparing with the leader only (not with every member)
    prevents chains of loosely related titles. Articles from the same source
    are merged only on a strong match (shared CVE id or event name with
    digits): a site may follow up its own story, but similar titles from one
    site are usually different stories.

    Returns one representative per group, highest priority first; each
    representative gets a "related" list with the other articles.
    """
    pool_titles = [
        a.get("title", "") for a in (pool if pool is not None else articles)
    ]
    frequency = document_frequency(pool_titles)

    groups = []

    # v29: CVE ids from the title and the lead of the feed text also tie
    # articles (PHP2Shell articles without the name in the title, 23.10).
    # v56: a title that names CVE ids decides on its own (see merge_by_cves).
    def lead_cves(article):
        if is_roundup(article):
            return set()

        named = {cve.upper() for cve in title_cves(article.get("title", ""))}
        return named or set(article_cves(article))

    lead = {id(article): lead_cves(article) for article in articles}
    names = text_names(article.get("description", "") for article in (pool if pool is not None else articles))

    def strong(leader, article):
        return strong_match(leader.get("title", ""), article.get("title", "")) or bool(
            lead.get(id(leader), set()) & lead.get(id(article), set())
        )

    for article in sorted(articles, key=representative_key, reverse=True):
        for group in groups:
            leader = group[0]
            sources = {source_domain(member) for member in group}

            if source_domain(article) in sources:
                if strong(leader, article):
                    group.append(article)
                    break

                continue

            if strong(leader, article) or same_event(
                leader.get("title", ""), article.get("title", ""), frequency, names=names
            ):
                group.append(article)
                break
        else:
            groups.append([article])

    representatives = []

    for group in groups:
        leader = dict(group[0])
        leader["related"] = group[1:]
        representatives.append(leader)

    return representatives


def merge_by_cves(articles, use_summaries=False):
    """v35: merge selected articles that share a lead CVE id, after the page
    texts are fetched and "cves" set (kev.mark_kev).

    group_events runs before the article pages are fetched, and many feeds
    give only a teaser without the CVE id, so one vulnerability could appear
    several times (Brotli CVE-2026-111497 three times on 27.10.2026, Apple
    CVE-2026-86950 twice on 28.10.2026). The article with the highest
    priority (Polish source on ties) leads; the others and their related
    articles become its related articles. Returns the merged list, in the
    original order of the leaders.

    use_summaries=True (second pass, after the AI summaries): CVE ids in the
    summaries count too, for articles whose page names the CVE only after its
    first 600 characters (SecurityWeek on Apple CVE-2026-86950, 28.10.2026);
    the leader keeps its own summary.
    """
    from kev import find_cves

    def known(item):
        # v56: a title that names CVE ids decides on its own – the page may
        # also list other CVEs in "see also" links (sekurak.pl on Cisco Secure
        # Email Gateway CVE-2026-76519 joined Java4Shell CVE-2026-114938 on
        # 19.11.2026, and its KEV flag reached the Java summary).
        named = {cve.upper() for cve in title_cves(item.get("title", ""))}

        if named:
            return named

        found = set(item.get("cves", []))

        if use_summaries:
            found |= set(find_cves(item.get("summary", "")))

        return found

    merged = []

    for article in articles:
        cves = known(article)
        target = next(
            (item for item in merged if cves and cves & known(item) and not is_roundup(item)),
            None,
        )

        if target is None or is_roundup(article):
            merged.append(article)
            continue

        if representative_key(article) > representative_key(target):
            position = merged.index(target)
            article, target = target, article
            merged[position] = target

        target["related"] = list(target.get("related", [])) + [
            {key: value for key, value in article.items() if key != "related"}
        ] + list(article.get("related", []))
        target["cves"] = sorted(set(target.get("cves", [])) | set(article.get("cves", [])))
        target["kev"] = sorted(set(target.get("kev", [])) | set(article.get("kev", [])))
        target["continuation"] = bool(target.get("continuation") or article.get("continuation"))

        if not target.get("previous") and article.get("previous"):
            target["previous"] = article["previous"]

    stage = "ze streszczeń" if use_summaries else "ze stron"
    print(f"SCALENIE PO CVE ({stage}): {len(articles) - len(merged)} artykułów dołączonych do innych pozycji")
    return merged


# v44: the same amounts of money or people in two summaries. The six
# articles about the CERT Polska bug bounty (4.11.2026) had different titles
# without a shared name, but the same "20 tys. zł" and "1 mln zł".
AMOUNT = re.compile(
    r"(\d{1,3}(?:[ \u00a0]\d{3})+|\d+(?:[.,]\d+)?)\s*(tys\.?|mln|mld|milion\w*|miliard\w*|million|billion)?"
    r"|(?<!\w)(milion|miliard)\w*",
    re.IGNORECASE,
)
MIN_AMOUNT = 1000


def amounts(text):
    """Numbers of at least MIN_AMOUNT, with "tys.", "mln", "mld" applied;
    years and CVE ids do not count."""
    text = re.sub(r"CVE-\d{4}-\d+", " ", text or "", flags=re.IGNORECASE)
    found = set()

    for match in AMOUNT.finditer(text):
        if match.group(3):
            found.add(10 ** 6 if match.group(3).lower().startswith("milion") else 10 ** 9)
            continue

        number = float(re.sub(r"[ \u00a0]", "", match.group(1)).replace(",", "."))
        unit = (match.group(2) or "").lower()

        if unit.startswith("tys"):
            number *= 1000
        elif unit.startswith(("mln", "milion", "million")):
            number *= 10 ** 6
        elif unit.startswith(("mld", "miliard", "billion")):
            number *= 10 ** 9
        elif 1900 <= number <= 2100:
            continue

        if number >= MIN_AMOUNT:
            found.add(round(number))

    return found


def summary_names(text):
    """Capitalized words in the middle of a sentence ("platforma CERT
    Polska", "program Bug Bounty")."""
    found = set()

    for match in re.finditer(r"(?<=[^.!?:\s] )([A-ZĄĆĘŁŃÓŚŹŻ][\w-]{4,})", text or ""):
        word = match.group(1)

        if usable_name(word) and word.casefold() not in PLACE_NAMES:
            found.add(word.casefold()[:STEM_LENGTH])

    return found


# v61: summary words that say nothing about which story it is.
STORY_STOPWORDS = frozenset("""
które który która którzy oraz został została zostały zostało może mogą przez także jednak firma
firmy według wersji wersja luka luki lukę podatność podatności atakujący atakującym atakującemu
atakujących ataków atakach ataku użytkowników danych dostęp dostępu systemu systemów aktualizacji
aktualizację łatka łatki łatkę poprawkę poprawka umożliwia pozwala wykorzystywana wykorzystywane
wykorzystanie sprawcy badacze dotyczy
""".split())
STORY_OVERLAP = 0.45
STORY_SHARED_STEMS = 5


def story_stems(summary):
    """v61: six-letter stems of the longer words of a summary."""
    return {
        word[:6]
        for word in re.findall(r"[a-ząćęłńóśźż0-9]{5,}", summary.lower())
        if word not in STORY_STOPWORDS
    }


def story_frequency(articles):
    return Counter(stem for article in articles for stem in story_stems(article.get("summary", "")))


def same_story_words(summary_a, summary_b, frequency, count):
    """v61: two Polish summaries share the core of their content – at least
    STORY_SHARED_STEMS stems that are not common that day, covering
    STORY_OVERLAP of the shorter summary. Catches the same story from a
    Polish and an English source, whose titles share no words (the UK ban
    on ransomware payments twice on 5.12.2026). On the archive since
    19.10.2026 it finds only real echoes (Chainalysis, CERT Polska bug
    bounty, GPT-6 Cyber, Canada's export permits, the UK ban)."""
    limit = max(2, count * 0.3)
    stems_a = {stem for stem in story_stems(summary_a) if frequency[stem] <= limit}
    stems_b = {stem for stem in story_stems(summary_b) if frequency[stem] <= limit}

    if not stems_a or not stems_b:
        return False

    shared = len(stems_a & stems_b)
    return shared >= STORY_SHARED_STEMS and shared / min(len(stems_a), len(stems_b)) >= STORY_OVERLAP


# v63: names that appear in many unrelated summaries (CERT Polska templates).
COMMON_NAME_STEMS = frozenset({"polska", "polski", "cert"})


def first_word_name(word):
    from polish_words import is_proper_name

    return len(word) >= 4 and word[:1].isupper() and bool(is_proper_name(word))


def name_stems(summary):
    """v63: stems of names (capitalized words inside a sentence) and of long
    numbers (CVE ids, amounts, versions) in a summary."""
    stems = set()

    for sentence in re.split(r"(?<=[.!?])\s+", summary):
        words = re.findall(r"[\wąćęłńóśźżĄĆĘŁŃÓŚŹŻ][\w.-]*", sentence)

        for position, word in enumerate(words):
            word = word.rstrip(".-")

            # v69: the first word only when Morfeusz knows it only as a name
            # ("Orlen doświadczył…", "Tauron poinformował…").
            if position == 0 and not first_word_name(word):
                continue

            if re.fullmatch(r"CVE-\d{4}-\d+|[\d.]*\d{4,}[\d.]*", word):
                stems.add(word.lower())
            elif word[0].isupper() and len(word) >= 4 and not (word.isupper() and len(word) <= 4):
                # Short acronyms (API, PHP, USD, LPE) are words, not names.
                stem = word.lower()[:6]

                if stem not in COMMON_NAME_STEMS:
                    stems.add(stem)

    return stems


def continues_story(summary, earlier_summary, frequency, count):
    """v63: a summary continues an earlier one (another day) when they share
    the core of their words (same_story_words) and at least one name or long
    number. Across days the words alone joined unrelated stories on the
    archive (Ipsos / Maersk, two CERT Polska notices); with a shared name only
    real follow-ups remain (SAP 5 and 8.12, the UK ban 4 and 5.12, Veeam,
    Drupal, Foxconn, Java4shell…)."""
    return bool(name_stems(summary) & name_stems(earlier_summary)) and same_story_words(
        summary, earlier_summary, frequency, count
    )


def same_story(article_a, article_b, frequency=None, count=0):
    """v44: two summaries tell the same story when they share two amounts,
    or one amount and one name (checked on the archive since 19.10.2026:
    only the bug bounty articles of 4.11 match). v61: or the core of their
    words (same_story_words), when the day's frequency is given."""
    def text(article):
        return f"{article.get('title', '')}. {article.get('summary', '')}"

    shared = amounts(text(article_a)) & amounts(text(article_b))

    if len(shared) >= 2:
        return True

    if shared and summary_names(article_a.get("summary", "")) & summary_names(article_b.get("summary", "")):
        return True

    if frequency is None:
        return False

    summary_a, summary_b = article_a.get("summary", ""), article_b.get("summary", "")

    return same_story_words(summary_a, summary_b, frequency, count) or same_named_story(
        summary_a, summary_b, frequency, count
    )


# v69: names too broad to tell one story from another (platforms, countries)
# and years; on the archive they joined NIKKE with APT29 (JavaScript), two
# Chinese campaigns (2026) and two British stories.
GENERIC_NAME_STEMS = frozenset({
    "micros", "window", "linux", "google", "androi", "javasc", "github",
    "brytan", "chińsk", "chiny", "rosyjs", "rosja", "rosji", "ameryk", "europe", "unii",
})

# v69: shared rare stems that join two summaries naming the same firm.
NAMED_STORY_STEMS = 5


def same_named_story(summary_a, summary_b, frequency, count):
    """v69: the same name and at least NAMED_STORY_STEMS rare stems. "Polish
    energy giants report cyberattacks…" (The Record, 18.12.2026) shared with
    the Orlen summary of sekurak.pl the name and "cyberatak, płatności,
    kartą, stacjach, paliw" – too few for STORY_OVERLAP of a longer summary,
    and its title names no firm."""
    names = {
        stem for stem in name_stems(summary_a) & name_stems(summary_b)
        if stem not in GENERIC_NAME_STEMS and not re.fullmatch(r"20\d\d", stem)
    }

    if not names:
        return False

    limit = max(2, count * 0.3)
    stems_a = {stem for stem in story_stems(summary_a) if frequency[stem] <= limit}
    stems_b = {stem for stem in story_stems(summary_b) if frequency[stem] <= limit}
    return len(stems_a & stems_b) >= NAMED_STORY_STEMS


def merge_by_story(articles):
    """v44: merge selected articles whose summaries tell the same story
    (after the AI summaries), like merge_by_cves."""
    merged = []
    frequency = story_frequency(articles)

    for article in articles:
        target = next(
            (
                item for item in merged
                if not is_roundup(item) and not is_roundup(article)
                and same_story(item, article, frequency, len(articles))
            ),
            None,
        )

        if target is None:
            merged.append(article)
            continue

        if representative_key(article) > representative_key(target):
            position = merged.index(target)
            article, target = target, article
            merged[position] = target

        target["related"] = list(target.get("related", [])) + [
            {key: value for key, value in article.items() if key != "related"}
        ] + list(article.get("related", []))
        target["cves"] = sorted(set(target.get("cves", [])) | set(article.get("cves", [])))
        target["kev"] = sorted(set(target.get("kev", [])) | set(article.get("kev", [])))
        target["continuation"] = bool(target.get("continuation") or article.get("continuation"))

    print(f"SCALENIE PO TREŚCI: {len(articles) - len(merged)} artykułów dołączonych do innych pozycji")
    return merged


CONTEXT_DAYS = 14
CONTINUATION_DAYS = 7


def add_context(articles, records, pool_titles=()):
    """v34: the latest earlier report of the same event from the archive
    (up to CONTEXT_DAYS days back) as "previous", so the AI can tell the
    story (test of 26.10.2026: a Plex2Shell write-up without the CISA
    warning of 22.10, which was older than the 3 days of "Ciąg dalszy").

    A record matches by a shared CVE id (the lead CVE ids, see kev), an
    event name with digits or the same-event rule. Articles that already
    have a context (continuations) are left as they are. Returns the
    number of articles that got a context.
    """
    from kev import find_cves

    frequency = document_frequency(
        list(pool_titles)
        + [record.get("title", "") for record in records]
        + [article.get("title", "") for article in articles]
    )
    names = text_names(
        [record.get("summary", "") for record in records]
        + [article.get("description", "") for article in articles]
    )
    ordered = sorted(
        (record for record in records if record.get("summary") and not is_roundup(record)),
        key=lambda record: record.get("date", ""),
        reverse=True,
    )
    added = 0

    for article in articles:
        if article.get("previous") or is_roundup(article):
            continue

        cves = set(article.get("cves", []))

        for record in ordered:
            if record.get("link") == article.get("link"):
                continue

            record_cves = set(record.get("cves", [])) | set(find_cves(record.get("title", ""), record.get("summary", "")))

            if (cves & record_cves) or same_event(
                article.get("title", ""), record.get("title", ""), frequency, names=names
            ):
                article["previous"] = {
                    "date": record.get("date", ""),
                    "title": record.get("title", ""),
                    "summary": record.get("summary", ""),
                }
                added += 1
                break

    print(f"KONTEKST: wcześniejsze doniesienie z archiwum dla {added} z {len(articles)} artykułów")
    return added


def mark_continuations(articles, recent_records, pool_titles=()):
    """Mark articles that continue events delivered in recent digests.

    recent_records are archive entries (with "title" and "link"). A marked
    article gets "continuation": True and is shown in a separate section.
    """
    frequency = document_frequency(
        list(pool_titles)
        + [record.get("title", "") for record in recent_records]
        + [article.get("title", "") for article in articles]
    )
    recent_links = {r.get("link") for r in recent_records}
    names = text_names(
        [record.get("summary", "") for record in recent_records]
        + [article.get("description", "") for article in articles]
    )

    for article in articles:
        if article.get("link") in recent_links:
            continue

        for record in recent_records:
            if same_event(article.get("title", ""), record.get("title", ""), frequency, names=names):
                article["continuation"] = True
                # v34: the earlier report, as context for the AI summary.
                article["previous"] = {
                    "date": record.get("date", ""),
                    "title": record.get("title", ""),
                    "summary": record.get("summary", ""),
                }
                break

    return articles
