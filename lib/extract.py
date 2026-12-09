# -*- coding: utf-8 -*-
"""PDF extraction tuned for academic papers.

Reading order comes from the PDF content stream (pypdf's default order), which is
correct for the vast majority of journal PDFs. Coordinates are used only to
rebuild lines, paragraphs and headings - no column guessing, which is what makes
this stable across publishers.
"""
from __future__ import annotations

import logging
import re
import statistics
from collections import Counter

from pypdf import PdfReader

from .textutil import clean_inline, join_lines

logging.getLogger("pypdf").setLevel(logging.ERROR)

SECTION_NAMES = {
    "abstract": "abstract", "summary": "abstract",
    "introduction": "introduction", "background": "introduction",
    "literature review": "related", "related work": "related", "related literature": "related",
    "prior work": "related",
    "theoretical background": "theory", "theory": "theory", "conceptual framework": "theory",
    "hypotheses": "theory", "hypothesis": "theory",
    "method": "method", "methods": "method", "methodology": "method",
    "materials and methods": "method", "data": "method", "data and methods": "method",
    "measures": "method", "participants": "method", "procedure": "method", "analysis": "method",
    "results": "results", "findings": "results", "result": "results",
    "discussion": "discussion", "general discussion": "discussion",
    "conclusion": "conclusion", "conclusions": "conclusion", "concluding remarks": "conclusion",
    "limitations": "conclusion", "implications": "conclusion",
    "references": "references", "bibliography": "references", "works cited": "references",
    "appendix": "appendix", "appendices": "appendix",
    "acknowledgements": "acknowledgement", "acknowledgments": "acknowledgement",
    "funding": "acknowledgement", "notes": "appendix", "supplementary materials": "appendix",
}

META_RE = re.compile(
    r"(?i)(research-article|asrxxx|doi[:\s]|https?://|www\.|journals\.|©|copyright|"
    r"first published|review in advance|annual review of|vol\.\s*\d|pp\.\s*\d|"
    r"received|accepted|published online|corresponding author|all rights reserved|"
    r"downloaded from|guest \(|ip:\s*\d|\.cls\b)"
)


class Line(object):
    __slots__ = ("text", "x", "y", "end_x", "font", "page", "bold")

    def __init__(self, text, x, y, font, page):
        self.text = text
        self.x = x
        self.y = y
        self.font = font or ""
        self.page = page
        self.bold = bool(re.search(r"(bold|black|semibold|heavy)", self.font, re.I))
        self.end_x = x + len(text) * 4.3

    def __repr__(self):
        return "Line(p%s y=%.0f x=%.0f %r)" % (self.page, self.y, self.x, self.text[:40])


def _compose(cm, tm):
    """Device-space position of a text fragment: CTM x text matrix."""
    try:
        ca, cb, cc, cd, ce, cf = [float(v) for v in cm]
        ta, tb, tc, td, te, tf = [float(v) for v in tm]
    except Exception:
        return None
    x = ca * te + cc * tf + ce
    y = cb * te + cd * tf + cf
    return x, y


def _raw_fragments(page):
    frags = []

    def visitor(text, cm, tm, font_dict, font_size):
        if not text:
            return
        stripped = text.replace("\n", " ").strip()
        if not stripped:
            return
        pos = _compose(cm, tm)
        if pos is None:
            return
        x, y = pos
        try:
            font = str(font_dict.get("/BaseFont", "")) if font_dict else ""
        except Exception:
            font = ""
        frags.append((x, y, font, stripped))

    page.extract_text(visitor_text=visitor)
    return frags


def _page_lines(page, page_no):
    frags = _raw_fragments(page)
    if not frags:
        return []
    lines = []
    cur = []
    cur_y = None
    for x, y, font, text in frags:
        if cur_y is None or abs(y - cur_y) <= 2.6:
            cur.append((x, y, font, text))
            if cur_y is None:
                cur_y = y
        else:
            lines.append(_make_line(cur, cur_y, page_no))
            cur = [(x, y, font, text)]
            cur_y = y
    if cur:
        lines.append(_make_line(cur, cur_y, page_no))
    clean = []
    for ln in lines:
        if not ln.text or len(ln.text) < 2:
            continue
        if clean and clean[-1].text == ln.text:
            continue
        clean.append(ln)
    return clean


def _make_line(seg, y, page_no):
    seg = sorted(seg, key=lambda g: g[0])
    text = ""
    prev_end = None
    for x, gy, font, t in seg:
        if prev_end is not None and (x - prev_end) > 1.0 and text and not text.endswith(" ") and not t.startswith(" "):
            text += " "
        text += t
        prev_end = x + len(t) * 4.3
    return Line(clean_inline(text), seg[0][0], y, seg[0][2], page_no)


def _is_noise(text):
    if len(text) < 3:
        return True
    if re.fullmatch(r"[\d\s.\-\u2013\u2014/()%:]+", text):
        return True
    if re.match(r"(?i)^(arxiv|doi|https?://|www\.|journals?\.|onlinelibrary\.|downloaded from|guest \(|ip:|page \d+)", text):
        return True
    if re.search(r"@[\w.]+\.\w+", text) and len(text) < 80:
        return True
    if len(text) < 45 and text.count(".") >= 4:
        return True
    return False


def _repeated_line_filter(pages_lines):
    pages = len(pages_lines)
    counter = Counter()
    for lines in pages_lines:
        seen = set()
        for ln in lines:
            key = re.sub(r"\d+", "#", ln.text.lower()).strip()
            if len(key) > 4 and key not in seen:
                seen.add(key)
                counter[key] += 1
    threshold = max(3, int(pages * 0.45))
    repeated = {k for k, v in counter.items() if v >= threshold}
    out = []
    for lines in pages_lines:
        keep = []
        for ln in lines:
            key = re.sub(r"\d+", "#", ln.text.lower()).strip()
            if key in repeated and len(ln.text) < 150:
                continue
            if _is_noise(ln.text):
                continue
            keep.append(ln)
        out.append(keep)
    return out


def _heading_kind(line):
    low = re.sub(r"^\d+(?:\.\d+)*\.?\s+", "", line.text.strip()).lower().strip(" .:")
    return SECTION_NAMES.get(low)


def _fix_heading_case(text):
    if text.isupper() or text.islower():
        return text
    letters = [c for c in text if c.isalpha()]
    if len(letters) < 4:
        return text
    transitions = sum(1 for i in range(1, len(letters)) if letters[i].isupper() != letters[i - 1].isupper())
    if transitions >= 3:
        return text.title()
    return text


def _looks_like_heading(line):
    text = line.text.strip()
    if len(text) < 2 or len(text) > 72:
        return False
    words = text.split()
    if len(words) > 9:
        return False
    if _heading_kind(line):
        return True
    if text.isupper() and len(words) <= 9 and re.search(r"[A-Z]{2,}", text):
        return True
    if re.match(r"^\d+(\.\d+)*\.?\s+[A-Z]", text) and len(text) < 72:
        return True
    if line.bold:
        if text.endswith(".") and len(words) <= 5:
            return False
        if re.search(r"[.!?]$", text) and len(words) > 6:
            return False
        if re.match(r"^(figure|table|fig\.|tab\.)\s*\d+", text, re.I):
            return False
        return True
    return False


def _alpha_ratio(text):
    letters = sum(ch.isalpha() for ch in text)
    return letters / max(1, len(text))


def extract_pdf(path, max_pages=80):
    reader = PdfReader(path)
    n_pages = len(reader.pages)
    pages_lines = []
    for i in range(min(n_pages, max_pages)):
        try:
            pages_lines.append(_page_lines(reader.pages[i], i + 1))
        except Exception:
            pages_lines.append([])

    total_chars = sum(sum(len(l.text) for l in ls) for ls in pages_lines)
    if total_chars < 400:
        return {
            "title": "",
            "pages": n_pages,
            "sections": [],
            "warnings": [
                "没有抽取到可用文本：这份 PDF 很可能是扫描件。请先用 OCR 工具转成可选中文字的 PDF，再导入。"
            ],
            "stats": {"pages": n_pages, "chars": total_chars, "words": 0},
        }

    title = _guess_title(reader, pages_lines)
    pages_lines = _repeated_line_filter(pages_lines)
    pages_lines = _drop_page_one_front(pages_lines)

    flat = []
    for lines in pages_lines:
        flat.extend(lines)

    # median line spacing, used to detect paragraph gaps
    gaps = [a.y - b.y for a, b in zip(flat, flat[1:]) if 0 < a.y - b.y < 40 and a.page == b.page]
    median_gap = statistics.median(gaps) if gaps else 12.0

    left_margin = {}
    page_x = {}
    for ln in flat:
        page_x.setdefault(ln.page, []).append(ln.x)
    for page, xs in page_x.items():
        xs.sort()
        left_margin[page] = xs[max(0, int(len(xs) * 0.08))]

    sections = []
    current = {"heading": "", "type": "body", "level": 0, "paragraphs": [], "page": 1}
    para_lines = []
    prev = None
    stop = False

    def flush_para():
        if not para_lines:
            return
        text = join_lines(para_lines)
        del para_lines[:]
        if not text or _alpha_ratio(text) < 0.45:
            return
        words = len(text.split())
        if words < 10 and not (words >= 6 and text.rstrip().endswith((".", "?", "!", '."'))):
            return
        current["paragraphs"].append(text)

    def flush_section():
        flush_para()
        if current["paragraphs"]:
            sections.append(dict(current))
        current["paragraphs"] = []

    for ln in flat:
        if stop:
            break
        kind = _heading_kind(ln)
        if _looks_like_heading(ln) and (kind or ln.bold or ln.text.isupper()):
            text = _fix_heading_case(ln.text.strip().rstrip(":").strip())
            if kind and text.islower():
                text = text.title()
            if kind in ("references", "acknowledgement"):
                stop = True
                continue
            flush_section()
            level = 1
            m = re.match(r"^(\d+(?:\.\d+)*)\.?\s+", text)
            if m:
                level = m.group(1).count(".") + 1
                text = re.sub(r"^\d+(?:\.\d+)*\.?\s+", "", text)
            current = {
                "heading": text,
                "type": kind or "body",
                "level": level,
                "paragraphs": [],
                "page": ln.page,
            }
            prev = None
            continue

        if prev is not None:
            new_par = False
            if ln.page != prev.page:
                new_par = not re.search(r"[A-Za-z][\s]*-$", prev.text)
            else:
                gap = prev.y - ln.y
                indent = ln.x - left_margin.get(ln.page, ln.x)
                if gap > median_gap * 1.5:
                    new_par = True
                elif indent > 8.5:
                    new_par = True
                elif (
                    prev.text.endswith((".", "?", "!", ":"))
                    and prev.end_x - left_margin.get(ln.page, 0) < 0.62 * 330
                    and gap > median_gap * 1.05
                ):
                    new_par = True
            if new_par:
                flush_para()
        para_lines.append(ln.text)
        prev = ln

    flush_section()

    merged = []
    for sec in sections:
        if merged and len(" ".join(sec["paragraphs"]).split()) < 12 and sec["type"] == "body":
            merged[-1]["paragraphs"].extend(sec["paragraphs"])
            continue
        merged.append(sec)

    merged = _trim_front_matter(merged)
    if not merged:
        return {
            "title": title,
            "pages": n_pages,
            "sections": [],
            "warnings": ["PDF 文字层存在，但无法重建段落，可能是特殊编码字体。"],
            "stats": {"pages": n_pages, "chars": total_chars, "words": 0},
        }

    words = sum(len(p.split()) for s in merged for p in s["paragraphs"])
    return {
        "title": title,
        "pages": n_pages,
        "sections": merged,
        "warnings": [],
        "stats": {"pages": n_pages, "chars": total_chars, "words": words},
    }


def _drop_page_one_front(pages_lines):
    if not pages_lines:
        return pages_lines
    first = pages_lines[0]
    abstract_y = None
    for ln in first:
        if _heading_kind(ln) == "abstract":
            abstract_y = ln.y
            break
    if abstract_y is None:
        return pages_lines
    keep = [ln for ln in first if ln.y <= abstract_y + 1]
    return [keep] + pages_lines[1:]


def _trim_front_matter(sections):
    drop_titles = {"corresponding author", "author note", "citation", "article info"}
    out = []
    seen_abstract = False
    for sec in sections:
        low = sec["heading"].lower().strip(" :")
        if low == "keywords":
            # the prose after the keyword list is usually the start of the
            # introduction; keep it, but drop the list itself
            prose = [p for p in sec["paragraphs"] if not _is_keyword_list(p)]
            if prose:
                out.append(
                    {
                        "heading": "Introduction",
                        "type": "introduction",
                        "level": 1,
                        "paragraphs": prose,
                        "page": sec["page"],
                    }
                )
            continue
        if low in drop_titles:
            continue
        if sec["type"] == "abstract":
            seen_abstract = True
        if not seen_abstract and sec["page"] == 1 and sec["type"] == "body":
            continue
        out.append(sec)
    if not seen_abstract:
        out = sections
    return [s for s in out if s["paragraphs"]]


def _is_keyword_list(text):
    words = text.split()
    if len(words) > 24:
        return False
    if text.rstrip().endswith((".", "?", "!")):
        return False
    return text.count(",") >= 2 or text.count(";") >= 2


def _looks_like_author_line(text):
    words = text.split()
    if len(words) > 24:
        return False
    parts = [p.strip() for p in text.split(",") if p.strip()]
    if len(parts) >= 3:
        nameish = 0
        for part in parts:
            toks = part.split()
            if 1 <= len(toks) <= 5 and all(t[:1].isupper() or t in ("van", "de", "del", "von", "der") for t in toks):
                nameish += 1
        if nameish >= 3:
            return True
    if re.search(r"\band\b", text) and len(words) <= 7:
        caps = sum(1 for w in words if w[:1].isupper())
        if caps >= 3:
            return True
    if re.search(r"\b[A-Z]\.", text) and len(words) <= 12:
        caps = sum(1 for w in words if w[:1].isupper())
        if caps >= 0.6 * len(words):
            return True
    return False


def _guess_title(reader, pages_lines):
    try:
        meta = reader.metadata or {}
        meta_title = re.sub(r"\s+", " ", str(meta.get("/Title", "") or "").strip())
        if (
            12 < len(meta_title) < 220
            and not META_RE.search(meta_title)
            and not (meta_title.count(",") >= 2 and len(meta_title.split()) >= 10)
        ):
            return meta_title
    except Exception:
        pass
    if not pages_lines:
        return ""
    lines = list(pages_lines[0])
    abstract_y = None
    for ln in lines:
        if _heading_kind(ln) == "abstract":
            abstract_y = ln.y
            break
    pool = []
    for ln in lines:
        if abstract_y is not None and ln.y <= abstract_y:
            continue
        if META_RE.search(ln.text) or len(ln.text) < 8:
            continue
        if re.match(r"(?i)^key\s*words?\b", ln.text):
            continue
        if re.search(r"(?i)(university|department|institute|school of|@)", ln.text):
            continue
        pool.append(ln)
    # the title is set in bold; the journal masthead usually is not
    bold_pool = [ln for ln in pool if ln.bold]
    if bold_pool:
        pool = bold_pool
    cands = [ln.text for ln in pool[:4]]
    if not cands:
        return ""
    parts = []
    for text in cands:
        if parts and _looks_like_author_line(text):
            break
        parts.append(text)
        if len(" ".join(parts)) > 170:
            break
    title = re.sub(r"\s+", " ", " ".join(parts)).strip(" .")
    title = re.sub(r"(?<=[A-Za-z])\s+-(?=[A-Za-z])", "-", title)
    title = re.sub(r"(?i)\s+key\s*words?$", "", title).strip(" .")
    return title[:240]
