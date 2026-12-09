# -*- coding: utf-8 -*-
"""Text normalisation, sentence splitting, tokenisation and light lemmatisation.

No third-party dependencies: everything here is plain Python so the app can run
on a stock Windows Python installation.
"""
from __future__ import annotations

import re
import unicodedata

LIGATURES = {
    "\ufb00": "ff",
    "\ufb01": "fi",
    "\ufb02": "fl",
    "\ufb03": "ffi",
    "\ufb04": "ffl",
    "\ufb05": "st",
    "\ufb06": "st",
}

WORD_RE = re.compile(r"[A-Za-z][A-Za-z'\u2019\-]*")

STOPWORDS = set(
    """
    a about above across after afterwards again against all almost alone along already also
    although always am among amongst an and another any anyhow anyone anything anyway anywhere
    are around as at be became because become becomes becoming been before beforehand behind
    being below beside besides between beyond both but by can cannot could did do does doing
    done down during each either else elsewhere enough especially even ever every everyone
    everything everywhere except few for former formerly from further furthermore had has have
    having he hence her here hereafter hereby herein hereupon hers herself him himself his how
    however i if in indeed into is it its itself just latter latterly least less lest let like
    likely little lot many may me meanwhile might more moreover most mostly much must my myself
    namely neither never nevertheless next no nobody none noone nor not nothing now nowhere of
    off often on once one only onto or other others otherwise our ours ourselves out over own
    per perhaps please plus quite rather really same say says said see seem seemed seeming
    seems several she should since so some somehow someone something sometime sometimes somewhat
    somewhere still such than that the their theirs them themselves then thence there thereafter
    thereby therefore therein thereupon these they this those though through throughout thru thus
    to together too toward towards under until up upon us very via was we well were what whatever
    when whence whenever where whereafter whereas whereby wherein whereupon wherever whether
    which while whither who whoever whole whom whose why will with within without would yet you
    your yours yourself yourselves
    """.split()
)

# Words that are frequent in academic prose but carry little learning value.
FILLER = set(
    """
    also however therefore thus moreover furthermore nevertheless nonetheless hence thereby
    furthermore firstly secondly thirdly finally overall indeed particularly specifically
    generally typically usually often sometimes relatively rather quite somewhat approximately
    respectively namely i.e e.g etc et al cf vs fig figures table tables section sections
    chapter appendix supplementary doi http https www org com pdf journal university press
    vol pp no ibid
    """.split()
)

ABBREVIATIONS = set(
    """
    e.g i.e et al etc vs cf fig figs no pp p vol vols ed eds dr prof mr mrs ms jr sr inc ltd
    co corp dept univ assoc approx ca sec chap eq eqs ref refs min max u.s u.k st mt jan feb
    mar apr jun jul aug sep sept oct nov dec mon tue wed thu fri sat sun
    """.split()
)


def normalize_unicode(text: str) -> str:
    for bad, good in LIGATURES.items():
        text = text.replace(bad, good)
    text = text.replace("\u00a0", " ").replace("\u2009", " ").replace("\u202f", " ")
    text = text.replace("\u00ad", "")  # soft hyphen
    text = text.replace("\u2010", "-").replace("\u2011", "-")  # unicode hyphens
    text = unicodedata.normalize("NFC", text)
    return text


def clean_inline(text: str) -> str:
    """Collapse spaces inside one logical line."""
    text = normalize_unicode(text)
    text = text.replace("\u2019", "'").replace("\u2018", "'")
    text = text.replace("\u201c", '"').replace("\u201d", '"')
    text = re.sub(r"[ \t]+", " ", text)
    return text.strip()


def join_lines(lines, hyphenated=True):
    """Join physical PDF lines into a paragraph.

    Handles end-of-line hyphenation ("cogni-\\ntion" -> "cognition") and keeps
    a space otherwise.
    """
    out = ""
    for raw in lines:
        line = clean_inline(raw)
        if not line:
            continue
        if not out:
            out = line
            continue
        if hyphenated and re.search(r"[A-Za-z][\s]*-$", out) and re.match(r"^[a-z]", line):
            out = re.sub(r"[\s]*-$", "", out) + line
        else:
            out = out + " " + line
    out = re.sub(r"\s+", " ", out)
    return out.strip()


def _prev_token(text: str, idx: int) -> str:
    j = idx - 1
    while j >= 0 and (text[j].isalnum() or text[j] in ".-"):
        j -= 1
    return text[j + 1 : idx].strip().lower().strip(".")


def _is_abbreviation(text: str, dot: int) -> bool:
    token = _prev_token(text, dot)
    if not token:
        return False
    if token in ABBREVIATIONS:
        return True
    # single initial, e.g. "J. Smith"
    if len(token) == 1 and token.isalpha():
        return True
    # dotted abbreviation like "i.e." or "U.S."
    if re.fullmatch(r"(?:[a-z]\.){2,}[a-z]?", token + "."):
        return True
    return False


def split_sentences(text: str):
    """Split a paragraph into sentences, tolerating academic abbreviations."""
    text = re.sub(r"\s+", " ", text).strip()
    if not text:
        return []
    out = []
    start = 0
    i = 0
    n = len(text)
    closers = "\"')]\u201d\u2019"
    while i < n:
        ch = text[i]
        if ch in ".!?":
            if ch == "." and _is_abbreviation(text, i):
                i += 1
                continue
            # decimal number 3.14
            if ch == "." and i > 0 and i + 1 < n and text[i - 1].isdigit() and text[i + 1].isdigit():
                i += 1
                continue
            j = i + 1
            while j < n and text[j] in closers:
                j += 1
            if j >= n or text[j].isspace():
                k = j
                while k < n and text[k].isspace():
                    k += 1
                if k >= n:
                    piece = text[start:].strip()
                    if piece:
                        out.append(piece)
                    break
                nxt = text[k]
                if nxt.isupper() or nxt.isdigit() or nxt in "\"'\u201c\u2018([":
                    piece = text[start:k].strip()
                    if piece:
                        out.append(piece)
                    start = k
                    i = k
                    continue
        i += 1
    tail = text[start:].strip()
    if tail:
        out.append(tail)
    return [s for s in out if len(s) > 1]


IRREGULAR = {
    "is": "be", "are": "be", "was": "be", "were": "be", "been": "be", "being": "be",
    "has": "have", "had": "have", "having": "have",
    "does": "do", "did": "do", "done": "do", "doing": "do",
    "made": "make", "found": "find", "shown": "show", "shown": "show",
    "led": "lead", "ran": "run", "began": "begin", "begun": "begin",
    "drew": "draw", "drawn": "draw", "grew": "grow", "grown": "grow",
    "held": "hold", "kept": "keep", "left": "leave", "meant": "mean",
    "met": "meet", "paid": "pay", "put": "put", "read": "read",
    "rose": "rise", "risen": "rise", "saw": "see", "seen": "see",
    "sought": "seek", "took": "take", "taken": "take", "thought": "think",
    "understood": "understand", "went": "go", "gone": "go", "wrote": "write",
    "written": "write", "children": "child", "people": "person",
    "data": "data", "analyses": "analysis", "hypotheses": "hypothesis",
    "criteria": "criterion", "phenomena": "phenomenon",
}


def lemma(word: str) -> str:
    w = word.lower().strip("'-")
    if w in IRREGULAR:
        return IRREGULAR[w]
    if len(w) <= 3:
        return w
    if w.endswith("ies") and len(w) > 4:
        return w[:-3] + "y"
    if w.endswith(("sses", "shes", "ches", "xes", "zes")):
        return w[:-2]
    if w.endswith("s") and not w.endswith(("ss", "us", "is")):
        return w[:-1]
    if w.endswith("ied") and len(w) > 4:
        return w[:-3] + "y"
    if w.endswith("ed") and len(w) > 4:
        base = w[:-2]
        if len(base) > 2 and base[-1] == base[-2] and base[-1] not in "aeiou":
            base = base[:-1]
        return base
    if w.endswith("ing") and len(w) > 5:
        base = w[:-3]
        if len(base) > 2 and base[-1] == base[-2] and base[-1] not in "aeiou":
            base = base[:-1]
        return base
    return w


def tokens(text: str):
    return WORD_RE.findall(text)


def word_key(word: str) -> str:
    return word.lower().strip("'-")


def crop(text: str, limit: int = 240) -> str:
    text = re.sub(r"\s+", " ", text).strip()
    if len(text) <= limit:
        return text
    cut = text[:limit]
    if " " in cut:
        cut = cut[: cut.rfind(" ")]
    return cut + "\u2026"
