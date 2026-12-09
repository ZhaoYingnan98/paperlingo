#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Batch mode: a folder of PDFs -> a section-level dataset (CSV).

This is the research-facing entry point of PaperLingo. It turns papers into
rows of measurable discourse features, so the same pipeline used by the
reading app can be used for corpus work in computational social science,
science of science, or applied linguistics.

Examples
--------
python research/batch.py papers/ --out research/out/corpus.csv
python research/batch.py papers/ --sections --out research/out/corpus.csv
"""
from __future__ import annotations

import argparse
import csv
import io
import os
import re
import sys
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "vendor"))
sys.path.insert(0, ROOT)

from lib.analyze import analyze  # noqa: E402
from lib.extract import extract_pdf  # noqa: E402
from lib.lexicon import Lexicon  # noqa: E402

MOVE_KEYS = [
    "background", "gap", "purpose", "method", "result", "interpretation",
    "elaboration", "limitation", "implication", "conclusion",
]


def doc_row(path, doc, analysis):
    st = analysis.get("style", {})
    metrics = st.get("metrics", {})
    words = analysis.get("meta", {}).get("words", 0) or 1
    moves = {m["key"]: m["count"] for m in analysis.get("structure", {}).get("moves", [])}
    total_moves = sum(moves.values()) or 1

    row = {
        "file": os.path.basename(path),
        "title": doc.get("title", ""),
        "pages": doc.get("pages", 0),
        "words": words,
        "sentences": analysis.get("sentences", 0),
        "avg_sent_len": metrics.get("avg_len", ""),
        "median_sent_len": metrics.get("median_len", ""),
        "long_sent_ratio": metrics.get("long_ratio", ""),
        "lexical_density": metrics.get("lexical_density", ""),
        "nominalization_per_100w": metrics.get("nominal_rate", ""),
        "passive_per_100w": metrics.get("passive_rate", ""),
        "hedges_per_100w": metrics.get("hedge_rate", ""),
        "boosters_per_100w": metrics.get("booster_rate", ""),
        "first_person_per_100w": metrics.get("first_person_rate", ""),
        "citations": metrics.get("citations", ""),
        "citations_per_1000w": round((metrics.get("citations", 0) or 0) / words * 1000, 2),
        "sections": len(analysis.get("structure", {}).get("outline", [])),
    }
    for key in MOVE_KEYS:
        row["%s_share" % key] = round(moves.get(key, 0) / total_moves, 3)
    row["top_terms"] = ";".join(v["w"] for v in analysis.get("vocab", [])[:12])
    return row


def walk_sections(tree, depth=1):
    for node in tree:
        yield node, depth
        for child in node.get("children", []):
            yield from walk_sections([child], depth + 1)


def section_rows(path, doc, analysis):
    rows = []
    for i, (node, depth) in enumerate(walk_sections(analysis.get("structure", {}).get("tree", []))):
        points = node.get("points", [])
        top_move = ""
        if points:
            counts = {}
            for p in points:
                counts[p["kind"]] = counts.get(p["kind"], 0) + 1
            top_move = max(counts.items(), key=lambda kv: kv[1])[0]
        rows.append(
            {
                "file": os.path.basename(path),
                "title": doc.get("title", ""),
                "section_index": i,
                "depth": depth,
                "heading": node.get("heading", ""),
                "type": node.get("type", ""),
                "words": node.get("words", 0),
                "sentences": node.get("sentences", 0),
                "claim": (node.get("claim") or {}).get("text", ""),
                "dominant_point_kind": top_move,
                "n_points": len(points),
                "terms": ";".join(node.get("terms", [])),
            }
        )
    return rows


def write_csv(path, rows):
    if not rows:
        print("no rows to write")
        return
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with io.open(path, "w", encoding="utf-8-sig", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
    print("wrote %d rows -> %s" % (len(rows), path))


def main():
    parser = argparse.ArgumentParser(description="PDF folder -> discourse feature CSV")
    parser.add_argument("pdf_dir", help="folder with PDFs (searched recursively)")
    parser.add_argument("--out", default="research/out/corpus.csv", help="output CSV path")
    parser.add_argument("--sections", action="store_true", help="also write one row per section")
    parser.add_argument("--limit", type=int, default=0, help="only process the first N PDFs")
    args = parser.parse_args()

    if not os.path.isdir(args.pdf_dir):
        print("not a folder: %s" % args.pdf_dir)
        return 2

    pdfs = []
    for base, _dirs, files in os.walk(args.pdf_dir):
        for name in sorted(files):
            if name.lower().endswith(".pdf"):
                pdfs.append(os.path.join(base, name))
    if args.limit:
        pdfs = pdfs[: args.limit]
    if not pdfs:
        print("no PDFs found under %s" % args.pdf_dir)
        return 2

    lex = Lexicon(os.path.join(ROOT, "data"))
    rows, sec_rows, skipped = [], [], []

    for i, path in enumerate(pdfs, 1):
        print("[%d/%d] %s" % (i, len(pdfs), os.path.basename(path)))
        try:
            doc = extract_pdf(path)
            if not doc.get("sections"):
                skipped.append((path, "no text layer"))
                continue
            analysis = analyze(doc, lex)
            rows.append(doc_row(path, doc, analysis))
            if args.sections:
                sec_rows.extend(section_rows(path, doc, analysis))
        except Exception:
            skipped.append((path, traceback.format_exc().splitlines()[-1]))
            continue

    write_csv(args.out, rows)
    if args.sections:
        base, ext = os.path.splitext(args.out)
        write_csv(base + "_sections" + ext, sec_rows)
    if skipped:
        print("\nskipped %d file(s):" % len(skipped))
        for path, why in skipped:
            print("  - %s (%s)" % (os.path.basename(path), why))
    return 0


if __name__ == "__main__":
    sys.exit(main())
