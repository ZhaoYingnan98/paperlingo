# -*- coding: utf-8 -*-
"""Turn an extracted paper into a study pack.

Four learning tracks are produced from the same sentence index:

1. vocabulary   - ranked, with IPA / Chinese gloss / exam tag / example
2. chunks       - lexical bundles, verb+preposition, adjective+noun
3. patterns     - reusable academic sentence frames found in the text
4. structure    - rhetorical moves, connectives, section outline
5. style        - quantitative fingerprint + a ready-to-paste AI prompt
"""
from __future__ import annotations

import math
import re
from collections import Counter, defaultdict

from . import data_academic as D
from .textutil import FILLER, STOPWORDS, WORD_RE, lemma as rule_lemma, split_sentences

MOVE_ORDER = [
    "background", "gap", "purpose", "method", "result",
    "interpretation", "elaboration", "limitation", "implication", "conclusion",
]

BAD_BUNDLE_TOKENS = set(
    """
    it this these those we they he she i you our their its his her my your them us him me
    is are was were be been being am has have had do does did not no can could may might
    must shall should will would if because which who whom whose when where while but and
    or so than then there here what how why all any some more most such very just also only
    """.split()
)

BUNDLE_WHITELIST = {
    "the extent to which", "in terms of", "as a result of", "as a result", "in line with",
    "at the same time", "on the other hand", "in contrast to", "with respect to",
    "in relation to", "the degree to which", "for the purpose of", "in the context of",
    "a growing body of", "the role of", "the nature of", "the fact that", "to the extent that",
    "in the case of", "as opposed to", "on the basis of", "in response to", "in addition to",
    "as well as", "the way in which", "the question of whether", "one of the most",
    "at least in part", "to some extent", "in the absence of", "in the presence of",
    "the relationship between", "the distinction between", "the effect of", "the impact of",
    "the influence of", "the use of", "the development of", "the introduction of",
}

ACADEMIC_VERBS = set(
    """
    analyze analyse assess assume attribute characterize characterise compare comprise conclude
    conduct confirm consider constitute construct contribute demonstrate derive determine
    distinguish employ establish estimate evaluate examine expand explain explore extend identify
    illustrate implement imply indicate interpret investigate maintain measure obtain occur
    outline perceive perform propose provide reflect regard relate remain require reveal suggest
    support underlie undertake yield
    """.split()
)

NOMINAL_SUFFIX = re.compile(r"(tion|sion|ment|ness|ity|ance|ence|ism|ship|ancy|ency)$", re.I)
PASSIVE_RE = re.compile(r"\b(?:is|are|was|were|be|been|being)\s+(?:\w+ly\s+)?\w+(?:ed|en|wn)\b", re.I)
CITATION_RE = re.compile(r"\([^()]{0,80}?(?:19|20)\d{2}[a-z]?[^()]{0,40}?\)")


def analyze(doc, lex):
    global _DICT
    _DICT = lex.dic
    sections, sentences, sindex = _build_sentences(doc)
    vocab = _build_vocab(sentences, lex)
    chunks = _build_chunks(sentences)
    patterns = _build_patterns(sentences)
    structure = _build_structure(sections, sentences, lex)
    style = _build_style(sentences, vocab, chunks, patterns, structure)
    lexmap = _build_lexmap(sentences, lex)

    total_words = sum(len(s["text"].split()) for s in sentences)
    return {
        "sections": sections,
        "sentences": len(sentences),
        "meta": {
            "words": total_words,
            "sentences": len(sentences),
            "read_min": max(1, int(total_words / 200)),
            "difficulty": style["difficulty"],
        },
        "vocab": vocab,
        "chunks": chunks,
        "patterns": patterns,
        "structure": structure,
        "style": style,
        "lexicon": lexmap,
    }


# ---------------------------------------------------------------------------
# sentence index
# ---------------------------------------------------------------------------
def _build_sentences(doc):
    sections = []
    sentences = []
    for si, sec in enumerate(doc.get("sections", [])):
        out_sec = {
            "id": "sec%d" % si,
            "heading": sec.get("heading") or "正文",
            "type": sec.get("type") or "body",
            "level": sec.get("level", 1),
            "paragraphs": [],
        }
        for para in sec.get("paragraphs", []):
            parts = split_sentences(para)
            if not parts:
                continue
            pid = "par%d" % len(sentences)
            out_para = {"id": pid, "sentences": []}
            for text in parts:
                text = _repair_hyphens(text)
                if len(text) < 12:
                    continue
                if out_para["sentences"] and out_para["sentences"][-1]["text"] == text:
                    continue
                sid = "s%d" % len(sentences)
                sentences.append(
                    {"id": sid, "text": text, "sec": si, "par": pid, "words": len(text.split())}
                )
                out_para["sentences"].append({"id": sid, "text": text})
            if out_para["sentences"]:
                out_sec["paragraphs"].append(out_para)
        if out_sec["paragraphs"]:
            sections.append(out_sec)
    index = {s["id"]: s for s in sentences}
    return sections, sentences, index


HYPHEN_RE = re.compile(r"\b([A-Za-z]{2,})\s*-\s*([a-z]{2,})\b")


def _repair_hyphens(text):
    """Re-join words broken across lines ("cul-tural" -> "cultural")."""
    def known(w):
        return w in _DICT or w.rstrip("s") in _DICT or (w + "s") in _DICT

    def repl(m):
        left, right = m.group(1), m.group(2)
        joined = (left + right).lower()
        if left.islower() and known(joined):
            return left + right
        return left + "-" + right
    return HYPHEN_RE.sub(repl, text)


_DICT = {}


# ---------------------------------------------------------------------------
# vocabulary
# ---------------------------------------------------------------------------
def _build_vocab(sentences, lex, limit=120):
    counts = Counter()
    forms = defaultdict(set)
    cap_mid = Counter()
    refs = defaultdict(list)

    for sent in sentences:
        toks = WORD_RE.findall(sent["text"])
        for i, tok in enumerate(toks):
            low = tok.lower()
            if len(low) < 3 or low in STOPWORDS or low in FILLER:
                continue
            if re.fullmatch(r"[\d.]+", low):
                continue
            lem = lex.lemma(low)
            counts[lem] += 1
            forms[lem].add(low)
            if i > 0 and tok[0].isupper():
                cap_mid[lem] += 1
            if len(refs[lem]) < 6:
                refs[lem].append(sent)

    scored = []
    for lem, count in counts.items():
        if count < 1:
            continue
        info = lex.info(lem)
        rank = info["rank"]
        if cap_mid[lem] >= max(1, 0.7 * count) and not rank and count >= 2:
            continue
        score = 0.0
        if rank:
            score += max(0.0, (12000.0 - rank) / 12000.0) * 2.4
        else:
            score += 1.8
        tags = info["tags"]
        if "gre" in tags:
            score += 1.0
        elif "toefl" in tags:
            score += 0.7
        elif "kaoyan" in tags:
            score += 0.4
        if lem in ACADEMIC_VERBS:
            score += 0.9
        score += 0.3 * math.log(1 + count)
        if rank and rank <= 1500:
            score -= 1.2
        if rank and rank <= 3000:
            score -= 0.4
        if len(lem) >= 9:
            score += 0.15
        if score < 1.0:
            continue
        scored.append((score, lem, count, info))

    scored.sort(key=lambda x: (-x[0], -x[2], x[1]))
    out = []
    for score, lem, count, info in scored[:limit]:
        examples = sorted(
            [s for s in refs[lem] if 8 <= s["words"] <= 42],
            key=lambda s: s["words"],
        )
        ex = examples[0] if examples else (refs[lem][0] if refs[lem] else None)
        out.append(
            {
                "w": lem,
                "forms": sorted(forms[lem]),
                "count": count,
                "ipa": info["ipa"],
                "zh": info["zh"],
                "rank": info["rank"],
                "tags": info["tags"],
                "level": info["level"],
                "score": round(score, 2),
                "ex": ({"sid": ex["id"], "text": ex["text"]} if ex else None),
            }
        )
    return out


# ---------------------------------------------------------------------------
# chunks
# ---------------------------------------------------------------------------
def _tokens(text):
    return [w.lower() for w in WORD_RE.findall(text)]


def _bundle_ok(key):
    if key in BUNDLE_WHITELIST:
        return True
    toks = key.split()
    if any(t in BAD_BUNDLE_TOKENS for t in toks):
        return False
    if toks[0] in ("of", "that", "which", "who", "whose", "when", "where", "if", "because", "so", "than"):
        return False
    if toks[-1] in ("of", "and", "or", "but", "the", "a", "an", "in", "on", "at", "by", "for", "with", "to", "from", "as", "that"):
        return False
    if len([t for t in toks if len(t) >= 4]) < 2:
        return False
    if any(t in ("figure", "table", "fig", "panel", "note", "source", "width", "line") for t in toks):
        return False
    return True


def _build_chunks(sentences):
    grams = defaultdict(lambda: {"count": 0, "sids": []})
    for sent in sentences:
        toks = _tokens(sent["text"])
        for n in (3, 4, 5):
            for i in range(0, len(toks) - n + 1):
                part = toks[i : i + n]
                if any(len(w) < 2 for w in part):
                    continue
                if all(w in STOPWORDS for w in part):
                    continue
                key = " ".join(part)
                if re.search(r"\d", key):
                    continue
                entry = grams[key]
                entry["count"] += 1
                if sent["id"] not in entry["sids"]:
                    entry["sids"].append(sent["id"])

    drop = set()
    for k, v in grams.items():
        toks = k.split()
        if len(toks) < 2:
            continue
        for sub in (" ".join(toks[1:]), " ".join(toks[:-1])):
            if sub in grams and grams[sub]["count"] <= v["count"]:
                drop.add(sub)

    bundles = []
    min_count = 3 if len(sentences) > 260 else 2
    for k, v in grams.items():
        if k in drop or v["count"] < min_count:
            continue
        if not _bundle_ok(k):
            continue
        n = len(k.split())
        bundles.append(
            {
                "text": k,
                "count": v["count"],
                "n": n,
                "score": v["count"] * (1 + 0.25 * (n - 3)),
                "sids": v["sids"][:4],
            }
        )
    bundles.sort(key=lambda x: (-x["score"], -x["count"], x["text"]))
    bundles = bundles[:30]

    vp = defaultdict(lambda: {"count": 0, "sids": []})
    for verb, prep in D.VERB_PREPS:
        rx = re.compile(r"\b%s(?:s|es|ed|d|ing)?\s+%s\b" % (re.escape(verb), re.escape(prep)), re.I)
        for sent in sentences:
            m = rx.search(sent["text"])
            if not m:
                continue
            key = "%s %s" % (verb, prep)
            vp[key]["count"] += 1
            if sent["id"] not in vp[key]["sids"]:
                vp[key]["sids"].append(sent["id"])
    verb_items = [
        {"text": k, "count": v["count"], "sids": v["sids"][:3]}
        for k, v in vp.items()
    ]
    verb_items.sort(key=lambda x: (-x["count"], x["text"]))

    adj_set = set(D.ACADEMIC_ADJS)
    an = defaultdict(lambda: {"count": 0, "sids": []})
    for sent in sentences:
        toks = WORD_RE.findall(sent["text"])
        for i in range(len(toks) - 1):
            a = toks[i].lower()
            b = toks[i + 1]
            if a not in adj_set:
                continue
            if b.lower() in STOPWORDS or len(b) < 3:
                continue
            key = "%s %s" % (a, b.lower())
            an[key]["count"] += 1
            if sent["id"] not in an[key]["sids"]:
                an[key]["sids"].append(sent["id"])
    adj_items = [
        {"text": k, "count": v["count"], "sids": v["sids"][:3]}
        for k, v in an.items() if v["count"] >= 1
    ]
    adj_items.sort(key=lambda x: (-x["count"], x["text"]))
    adj_items = adj_items[:30]

    return {
        "bundles": bundles,
        "verbs": verb_items[:30],
        "adjnoun": adj_items,
    }


# ---------------------------------------------------------------------------
# sentence patterns
# ---------------------------------------------------------------------------
def _build_patterns(sentences):
    out = []
    for p in D.PATTERNS:
        try:
            rx = re.compile(p["re"], re.I)
        except re.error:
            continue
        hits = []
        for sent in sentences:
            m = rx.search(sent["text"])
            if not m:
                continue
            hits.append(
                {
                    "sid": sent["id"],
                    "text": sent["text"],
                    "match": m.group(0),
                }
            )
            if len(hits) >= 3:
                break
        if not hits:
            continue
        out.append(
            {
                "key": p["key"],
                "name": p["name"],
                "cat": p["cat"],
                "skeleton": p["skeleton"],
                "note": p["note"],
                "hits": hits,
            }
        )
    out.sort(key=lambda x: (MOVE_ORDER.index(_cat_to_move(x["cat"])) if _cat_to_move(x["cat"]) in MOVE_ORDER else 99, x["name"]))
    return out


def _cat_to_move(cat):
    return {
        "引出背景": "background",
        "指出空白": "gap",
        "提出目的": "purpose",
        "描述方法": "method",
        "报告结果": "result",
        "解释讨论": "interpretation",
        "让步转折": "gap",
        "提出主张": "interpretation",
        "定义概念": "purpose",
        "总结收束": "conclusion",
        "表达评价": "implication",
    }.get(cat, "background")


# ---------------------------------------------------------------------------
# structure: moves, connectives, outline
# ---------------------------------------------------------------------------
def _profile_section(ss, lex):
    """Condense one section into: claim + evidence/counter points + key terms."""
    if not ss:
        return {"words": 0, "sentences": 0, "claim": None, "points": [], "terms": []}
    words = sum(len(s["text"].split()) for s in ss)
    claim = None
    for s in ss:
        t = s["text"].strip()
        if t[:1].isupper() and len(t.split()) >= 9:
            claim = s
            break
    if claim is None:
        claim = ss[0]

    used = {claim["id"]}
    points = []

    def add(kind, label, s):
        if s["id"] in used:
            return
        used.add(s["id"])
        points.append({"kind": kind, "label": label, "sid": s["id"], "text": s["text"]})

    counter_re = re.compile(r"\b(?:however|although|though|yet|whereas|in contrast|by contrast|critics?|contrary|conversely|on the other hand)\b", re.I)
    evidence_re = re.compile(r"\b(?:for example|for instance|for one|data|evidence|stud(?:y|ies)|survey|experiment|analysis|sample|participants)\b", re.I)
    cite_re = re.compile(r"\((?:[A-Z][^()]{0,50}?)\d{4}[a-z]?\)")
    claim_re = re.compile(r"\b(?:argue|propose|suggest|indicate|imply|therefore|thus|conclude|show|demonstrate|contend)\b", re.I)

    for s in ss[:40]:
        if counter_re.search(s["text"]):
            add("counter", "反驳 / 转折", s)
        if len(points) >= 3:
            break
    for s in ss[:60]:
        if evidence_re.search(s["text"]) or cite_re.search(s["text"]):
            add("evidence", "论据", s)
        if len(points) >= 5:
            break
    for s in ss[:60]:
        if claim_re.search(s["text"]):
            add("claim", "观点", s)
        if len(points) >= 6:
            break

    cnt = {}
    for s in ss:
        for w in WORD_RE.findall(s["text"]):
            lw = w.lower()
            if len(lw) < 4 or lw in STOPWORDS or lw in FILLER:
                continue
            info = lex.dic.get(lw) or lex.dic.get(lex.lemma(lw)) or ["", 0, ""]
            rank = info[1] if len(info) > 1 else 0
            if rank and rank < 1200:
                continue
            lem = lex.lemma(lw)
            cnt[lem] = cnt.get(lem, 0) + 1
    terms = [w for w, c in sorted(cnt.items(), key=lambda kv: (-kv[1], kv[0]))[:8]]
    order = {s["id"]: i for i, s in enumerate(ss)}
    points.sort(key=lambda p: order.get(p["sid"], 0))
    return {
        "words": words,
        "sentences": len(ss),
        "claim": {"sid": claim["id"], "text": claim["text"]},
        "points": points,
        "terms": terms,
    }


def _build_structure(sections, sentences, lex):
    by_sec = defaultdict(list)
    for s in sentences:
        by_sec[s["sec"]].append(s)

    paragraphs = []
    move_counts = Counter()
    for si, sec in enumerate(sections):
        sec_type = sec["type"]
        prior = D.SECTION_MOVE_PRIOR.get(sec_type, D.SECTION_MOVE_PRIOR["body"])
        paras = sec["paragraphs"]
        for pi, para in enumerate(paras):
            text = " ".join(s["text"] for s in para["sentences"])
            scores = {}
            for move, meta in D.MOVES.items():
                n = 0
                for cue in meta["cues"]:
                    n += len(re.findall(cue, text, re.I))
                scores[move] = n * 1.0
            for i, m in enumerate(prior):
                scores[m] = scores.get(m, 0) + 0.3 * (len(prior) - i) / len(prior)
            if pi == 0:
                scores["background"] += 0.25
                scores["purpose"] += 0.15
            if pi == len(paras) - 1:
                scores["conclusion"] += 0.2
                scores["implication"] += 0.1
            move = max(scores.items(), key=lambda kv: kv[1])[0]
            if scores[move] < 0.5:
                if si == 0 and pi == 0:
                    move = "background"
                elif sec_type in ("discussion", "results", "conclusion"):
                    move = "interpretation"
                else:
                    move = "elaboration"
            move_counts[move] += 1
            meta = D.MOVES[move]
            paragraphs.append(
                {
                    "pid": para["id"],
                    "sec": sec["id"],
                    "sidx": si,
                    "move": move,
                    "label": meta["label"],
                    "color": meta["color"],
                    "desc": meta["desc"],
                    "words": len(text.split()),
                    "lead": para["sentences"][0]["text"],
                    "sid": para["sentences"][0]["id"],
                }
            )

    # connective inventory
    found = []
    for text, func, zh in D.CONNECTIVES:
        rx = re.compile(r"\b%s\b" % re.escape(text), re.I)
        hits = [s for s in sentences if rx.search(s["text"])]
        if not hits:
            continue
        found.append(
            {
                "text": text,
                "func": func,
                "zh": zh,
                "count": len(hits),
                "sid": hits[0]["id"],
                "example": hits[0]["text"],
            }
        )
    found.sort(key=lambda x: (-x["count"], x["text"]))
    found = found[:40]

    outline = []
    for si, sec in enumerate(sections):
        ss = by_sec.get(si, [])
        outline.append(
            {
                "id": sec["id"],
                "heading": sec["heading"],
                "type": sec["type"],
                "level": sec["level"],
                "words": sum(len(s["text"].split()) for s in ss),
                "sentences": len(ss),
                "paras": len(sec["paragraphs"]),
            }
        )

    # argument skeleton: leading and closing sentence of each section
    skeleton = []
    for si, sec in enumerate(sections):
        ss = by_sec.get(si, [])
        if not ss:
            continue
        open_s = next((x for x in ss if x["text"][:1].isupper() and len(x["text"].split()) >= 8), ss[0])
        close_s = next((x for x in reversed(ss) if x["text"].rstrip().endswith((".", "?", "!"))), ss[-1])
        skeleton.append(
            {
                "id": sec["id"],
                "heading": sec["heading"],
                "type": sec["type"],
                "open": {"sid": open_s["id"], "text": open_s["text"]},
                "close": {"sid": close_s["id"], "text": close_s["text"]},
            }
        )

    intro = next((s for s in sections if s["type"] == "introduction"), None)
    thesis = None
    pool = []
    if intro and intro["paragraphs"]:
        pool = [s for para in intro["paragraphs"] for s in para["sentences"]]
    elif sections and sections[0]["paragraphs"]:
        pool = [s for para in sections[0]["paragraphs"] for s in para["sentences"]]
    for cand in pool:
        text = cand["text"].strip()
        if text[:1].isupper() and len(text.split()) >= 12:
            thesis = cand
            break
    if thesis is None and pool:
        thesis = pool[0]

    profiles = [_profile_section(by_sec.get(i, []), lex) for i in range(len(sections))]
    tree = []
    stack = []
    for si, sec in enumerate(sections):
        prof = profiles[si]
        node = {
            "id": sec["id"],
            "heading": sec["heading"],
            "type": sec["type"],
            "level": max(1, int(sec.get("level") or 1)),
            "words": prof.get("words", 0),
            "sentences": prof.get("sentences", 0),
            "claim": prof.get("claim"),
            "points": prof.get("points", []),
            "terms": prof.get("terms", []),
            "children": [],
        }
        while stack and stack[-1]["level"] >= node["level"]:
            stack.pop()
        if stack:
            stack[-1]["children"].append(node)
        else:
            tree.append(node)
        stack.append(node)

    return {
        "outline": outline,
        "tree": tree,
        "paragraphs": paragraphs,
        "moves": [
            {
                "key": m,
                "label": D.MOVES[m]["label"],
                "color": D.MOVES[m]["color"],
                "desc": D.MOVES[m]["desc"],
                "count": move_counts.get(m, 0),
            }
            for m in MOVE_ORDER
            if move_counts.get(m, 0)
        ],
        "connectives": found,
        "skeleton": skeleton,
        "thesis": thesis,
    }


# ---------------------------------------------------------------------------
# style fingerprint
# ---------------------------------------------------------------------------
def _syllables(word):
    w = word.lower()
    groups = re.findall(r"[aeiouy]+", w)
    n = len(groups)
    if w.endswith("e") and n > 1:
        n -= 1
    return max(1, n)


def _build_style(sentences, vocab, chunks, patterns, structure):
    n = max(1, len(sentences))
    lengths = [s["words"] for s in sentences]
    total_words = sum(lengths)
    avg = total_words / n
    med = sorted(lengths)[n // 2]
    long_ratio = sum(1 for x in lengths if x >= 35) / n
    short_ratio = sum(1 for x in lengths if x <= 12) / n

    tokens = []
    for s in sentences:
        tokens.extend(WORD_RE.findall(s["text"]))
    content = [t for t in tokens if t.lower() not in STOPWORDS and len(t) > 1]
    lexical_density = len(content) / max(1, len(tokens))

    nominal = sum(1 for t in content if len(t) > 5 and NOMINAL_SUFFIX.search(t))
    nominal_rate = nominal / max(1, len(tokens)) * 100

    passive = sum(len(PASSIVE_RE.findall(s["text"])) for s in sentences)
    passive_rate = passive / max(1, len(tokens)) * 100

    first_person = sum(len(re.findall(r"\b(?:we|our|us|I)\b", s["text"])) for s in sentences)
    fp_rate = first_person / max(1, len(tokens)) * 100

    hedges = sum(len(re.findall(r"\b(?:%s)\b" % "|".join(sorted(set(D.HEDGES), key=len, reverse=True)), s["text"], re.I)) for s in sentences)
    boosters = sum(len(re.findall(r"\b(?:%s)\b" % "|".join(sorted(set(D.BOOSTERS), key=len, reverse=True)), s["text"], re.I)) for s in sentences)
    citations = sum(len(CITATION_RE.findall(s["text"])) for s in sentences)

    syll = sum(_syllables(t) for t in tokens)
    flesch = 206.835 - 1.015 * avg - 84.6 * (syll / max(1, len(tokens)))

    rare = sum(1 for v in vocab if v["rank"] == 0 or v["rank"] > 8000)
    rare_ratio = rare / max(1, len(vocab)) if vocab else 0

    difficulty = (
        0.40 * min(1.0, avg / 30.0)
        + 0.25 * min(1.0, nominal_rate / 9.0)
        + 0.20 * min(1.0, rare_ratio / 0.5)
        + 0.15 * min(1.0, long_ratio / 0.45)
    )
    difficulty = round(min(1.0, difficulty), 2)
    level = "入门" if difficulty < 0.35 else "中等" if difficulty < 0.55 else "偏难" if difficulty < 0.72 else "高难"

    labels = []
    if avg >= 27:
        labels.append("长句密集")
    elif avg >= 21:
        labels.append("中长句为主")
    else:
        labels.append("句子偏短")
    if nominal_rate >= 8:
        labels.append("高名词化")
    if passive_rate >= 3.2:
        labels.append("被动语态频繁")
    if hedges / max(1, len(tokens)) * 100 >= 2.0:
        labels.append("措辞克制")
    if boosters / max(1, len(tokens)) * 100 >= 1.2:
        labels.append("断言较强")
    if fp_rate >= 1.2:
        labels.append("第一人称作者在场")
    if citations >= 20:
        labels.append("文献密度高")
    if short_ratio >= 0.18:
        labels.append("长短句交替")

    # representative sentences
    reps = []
    def add(kind, label, sent):
        if sent and all(r["sid"] != sent["id"] for r in reps):
            reps.append({"kind": kind, "label": label, "sid": sent["id"], "text": sent["text"], "words": sent["words"]})

    add("long", "最长句：看它如何用从句层层限定", max(sentences, key=lambda s: s["words"]))
    add("short", "最短句：看它如何用短句落锤", min((s for s in sentences if s["words"] >= 8), key=lambda s: s["words"], default=None))
    densest = max(sentences, key=lambda s: sum(1 for t in WORD_RE.findall(s["text"]) if NOMINAL_SUFFIX.search(t)))
    add("nominal", "名词化最重：注意 -tion/-ment 的堆叠", densest)
    hedge_sent = max(sentences, key=lambda s: len(re.findall(r"\b(?:may|might|could|suggest|seems?|likely|possible)\b", s["text"], re.I)))
    add("hedge", "最谨慎：情态动词与模糊限制语", hedge_sent)

    # topic sentences from body paragraphs
    topic = None
    for p in structure["paragraphs"]:
        if p["sidx"] > 0 and 15 <= p["words"] <= 60:
            topic = next((s for s in sentences if s["id"] == p["sid"]), None)
            if topic:
                add("topic", "标准主题句：观点先行", topic)
                break

    fingerprint = [
        ("平均句长", "%.1f 词" % avg, "英文顶刊常见 22–30 词；越短越接近科普"),
        ("句长中位数", "%d 词" % med, "中位数比平均更抗极端值"),
        ("长句占比", "%.0f%%" % (long_ratio * 100), "≥35 词的句子比例"),
        ("词汇密度", "%.2f" % lexical_density, "实词/总词；0.45–0.55 为学术常态"),
        ("名词化密度", "%.1f / 百词" % nominal_rate, "-tion/-ment/-ity 等抽象名词"),
        ("被动语态", "%.1f / 百词" % passive_rate, "方法部分通常更高"),
        ("模糊限制", "%.1f / 百词" % (hedges / max(1, len(tokens)) * 100), "may/suggest/likely 等"),
        ("强势断言", "%.1f / 百词" % (boosters / max(1, len(tokens)) * 100), "demonstrate/clearly 等"),
        ("第一人称", "%.1f / 百词" % fp_rate, "we/our；社科人文更常见"),
        ("文献引用", "%d 处" % citations, "括号引用数量"),
        ("易读度", "%.0f" % flesch, "Flesch；学术文本通常 10–40"),
    ]

    return {
        "difficulty": difficulty,
        "level": level,
        "labels": labels,
        "fingerprint": [{"name": a, "value": b, "hint": c} for a, b, c in fingerprint],
        "metrics": {
            "avg_len": round(avg, 1),
            "median_len": med,
            "long_ratio": round(long_ratio, 3),
            "lexical_density": round(lexical_density, 3),
            "nominal_rate": round(nominal_rate, 2),
            "passive_rate": round(passive_rate, 2),
            "hedge_rate": round(hedges / max(1, len(tokens)) * 100, 2),
            "booster_rate": round(boosters / max(1, len(tokens)) * 100, 2),
            "first_person_rate": round(fp_rate, 2),
            "citations": citations,
            "flesch": round(flesch, 1),
        },
        "reps": reps,
        "prompt": _build_prompt(vocab, chunks, patterns, reps, labels, avg, nominal_rate),
    }


def _build_prompt(vocab, chunks, patterns, reps, labels, avg, nominal_rate):
    lines = []
    lines.append("# 学术英语风格复刻提示词（复制给任意 AI 使用）")
    lines.append("")
    lines.append("你是一位学术写作教练兼代笔。请严格模仿下面这篇论文的**语言风格**，而不是复述它的内容。")
    lines.append("")
    lines.append("## 一、风格指纹")
    lines.append("- 文体：英文学术期刊论文（研究论文）")
    lines.append("- 平均句长：%.1f 词；名词化密度：%.1f/百词" % (avg, nominal_rate))
    lines.append("- 风格标签：%s" % "、".join(labels))
    lines.append("- 语气：克制、以证据为中心，避免口语化与情绪化形容词")
    lines.append("")
    lines.append("## 二、高频词伙（优先复用这些搭配）")
    for c in chunks["bundles"][:12]:
        lines.append("- %s" % c["text"])
    for c in chunks["verbs"][:10]:
        lines.append("- %s" % c["text"])
    lines.append("")
    lines.append("## 三、可复用句型（保留骨架，替换内容）")
    for p in patterns[:10]:
        lines.append("- %s → %s" % (p["skeleton"], p["cat"]))
    lines.append("")
    lines.append("## 四、代表句（模仿其节奏与信息密度，不要照抄）")
    for r in reps[:6]:
        lines.append("- %s" % r["text"])
    lines.append("")
    lines.append("## 五、任务")
    lines.append("1. 用同一风格写一段 150–200 词的引言，主题是【你的研究主题】。")
    lines.append("2. 段落结构必须是：背景 → 已有研究 → 空白 → 本文目的。")
    lines.append("3. 至少使用 5 个上面的词伙、3 个上面的句型。")
    lines.append("4. 不要出现 “very” “a lot of” “I think” 等口语表达；不要杜撰文献。")
    lines.append("5. 写完后，用表格列出你复用了哪些词伙与句型。")
    return "\n".join(lines)


def _build_lexmap(sentences, lex, limit=6000):
    words = set()
    for s in sentences:
        for t in WORD_RE.findall(s["text"]):
            low = t.lower()
            if len(low) < 3 or low in STOPWORDS:
                continue
            words.add(low)
            if len(words) >= limit:
                break
        if len(words) >= limit:
            break
    out = {}
    for w in words:
        info = lex.info(w)
        out[w] = {
            "ipa": info["ipa"],
            "zh": info["zh"],
            "rank": info["rank"],
            "level": info["level"],
            "lemma": info["lemma"],
        }
    return out
