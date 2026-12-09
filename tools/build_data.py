# -*- coding: utf-8 -*-
"""Build the offline data files used by PaperLingo.

Run once (the generated files are committed alongside the app):

    python tools/build_data.py

Inputs live in ../_raw (downloaded from public sources):
  cmudict.dict              CMU Pronouncing Dictionary (BSD-style)
  COCA_with_translation.txt Chinese glosses (github.com/mahavivo/english-wordlists)
  COCA_20000.txt            frequency ranking
  NPEE_Wordlist.txt         Chinese postgraduate exam list
  TOEFL_abridged.txt
  GRE_abridged.txt
  CET_4+6_edited.txt
  lemma.en.txt              ECDICT lemma database

Outputs in ../data:
  ipa.json.gz   {word: ARPAbet->IPA}
  dict.json.gz  {word: [chinese gloss, COCA rank, tags]}
  lemma.json.gz {inflected form: lemma}
"""
from __future__ import annotations

import csv
import gzip
import io
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
RAW = os.path.abspath(os.path.join(ROOT, "..", "_raw"))
DATA = os.path.join(ROOT, "data")

ARPA = {
    "AA": "ɑ", "AE": "æ", "AH": "ʌ", "AO": "ɔ", "AW": "aʊ", "AY": "aɪ",
    "EH": "ɛ", "ER": "ɝ", "EY": "eɪ", "IH": "ɪ", "IY": "i", "OW": "oʊ",
    "OY": "ɔɪ", "UH": "ʊ", "UW": "u",
    "B": "b", "CH": "tʃ", "D": "d", "DH": "ð", "F": "f", "G": "ɡ", "HH": "h",
    "JH": "dʒ", "K": "k", "L": "l", "M": "m", "N": "n", "NG": "ŋ", "P": "p",
    "R": "r", "S": "s", "SH": "ʃ", "T": "t", "TH": "θ", "V": "v", "W": "w",
    "Y": "j", "Z": "z", "ZH": "ʒ",
}
VOWELS = {"AA", "AE", "AH", "AO", "AW", "AY", "EH", "ER", "EY", "IH", "IY", "OW", "OY", "UH", "UW"}


VOWEL_SYMS = set(ARPA[k] for k in VOWELS) | {"ə", "ɚ"}


def arpa_to_ipa(phones):
    syms = []
    for ph in phones:
        m = re.match(r"^([A-Z]+)([0-2])?$", ph)
        if not m:
            continue
        base, stress = m.group(1), m.group(2)
        if base in ("AH", "ER") and stress == "0":
            syms.append("ə" if base == "AH" else "ɚ")
            continue
        sym = ARPA.get(base)
        if not sym:
            continue
        if base in VOWELS and stress in ("1", "2"):
            # place the stress mark at the onset of the syllable: walk back over
            # at most three consonants, stopping at the previous vowel
            k = len(syms)
            moved = 0
            while k > 0 and syms[k - 1] not in VOWEL_SYMS and moved < 3:
                k -= 1
                moved += 1
            syms.insert(k, "ˈ" if stress == "1" else "ˌ")
        syms.append(sym)
    return "".join(syms)


def build_ipa():
    path = os.path.join(RAW, "cmudict.dict")
    ipa = {}
    with io.open(path, encoding="utf-8", errors="ignore") as fh:
        for line in fh:
            line = line.strip()
            if not line or line.startswith(";;;"):
                continue
            parts = line.split()
            if len(parts) < 2:
                continue
            word = parts[0].lower()
            if "(" in word:
                continue
            if not re.match(r"^[a-z][a-z'\-]*$", word):
                continue
            value = arpa_to_ipa(parts[1:])
            if value and word not in ipa:
                ipa[word] = value
    return ipa


def build_dict():
    rank = {}
    with io.open(os.path.join(RAW, "COCA_20000.txt"), encoding="utf-8", errors="ignore") as fh:
        for i, line in enumerate(fh):
            w = line.strip().lower()
            if w and re.match(r"^[a-z][a-z'\-]*$", w):
                rank.setdefault(w, i + 1)

    tags = {}
    for fname, tag in [
        ("CET_4+6_edited.txt", "cet"),
        ("NPEE_Wordlist.txt", "kaoyan"),
        ("TOEFL_abridged.txt", "toefl"),
        ("GRE_abridged.txt", "gre"),
    ]:
        path = os.path.join(RAW, fname)
        if not os.path.exists(path):
            continue
        with io.open(path, encoding="utf-8", errors="ignore") as fh:
            for line in fh:
                line = line.strip()
                if not line or line.startswith(";"):
                    continue
                m = re.match(r"^([A-Za-z][A-Za-z'\-\s]{0,30}?)\s*(?:\[|$)", line)
                if not m:
                    continue
                word = m.group(1).strip().lower()
                if " " in word:
                    continue
                tags.setdefault(word, set()).add(tag)

    gloss = {}
    path = os.path.join(RAW, "COCA_with_translation.txt")
    if os.path.exists(path):
        with io.open(path, encoding="utf-8", errors="ignore") as fh:
            current = None
            buf = []
            for line in fh:
                line = line.rstrip("\n").strip()
                if not line:
                    continue
                if line.startswith("———") or line.startswith("----"):
                    if current and buf:
                        gloss[current] = re.sub(r"\s+", " ", " ".join(buf))[:150]
                    current, buf = None, []
                    continue
                if current is None:
                    if re.match(r"^[A-Za-z][A-Za-z'\-]*$", line):
                        current = line.lower()
                    continue
                buf.append(line)
            if current and buf:
                gloss[current] = re.sub(r"\s+", " ", " ".join(buf))[:150]

    out = {}
    words = set(gloss) | set(rank) | set(tags)
    for w in words:
        entry = [gloss.get(w, ""), rank.get(w, 0), ",".join(sorted(tags.get(w, ())))]
        if entry[0] or entry[1] or entry[2]:
            out[w] = entry
    return out


def build_lemma():
    path = os.path.join(RAW, "lemma.en.txt")
    mapping = {}
    if not os.path.exists(path):
        return mapping
    with io.open(path, encoding="utf-8", errors="ignore") as fh:
        for line in fh:
            if line.startswith(";") or "->" not in line:
                continue
            head, forms = line.split("->", 1)
            lemma = head.split("/")[0].strip().lower()
            if not lemma:
                continue
            for form in forms.split(","):
                form = form.strip().lower()
                if form and form != lemma and re.match(r"^[a-z][a-z'\-]*$", form):
                    mapping[form] = lemma
    return mapping


def dump(name, obj):
    os.makedirs(DATA, exist_ok=True)
    path = os.path.join(DATA, name)
    raw = json.dumps(obj, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    with gzip.GzipFile(path, "wb", compresslevel=9) as fh:
        fh.write(raw)
    print("%-14s %6.1f MB raw  %6.1f MB gz  (%d entries)" % (name, len(raw) / 1e6, os.path.getsize(path) / 1e6, len(obj)))


def main():
    ipa = build_ipa()
    dump("ipa.json.gz", ipa)
    dct = build_dict()
    dump("dict.json.gz", dct)
    lemma = build_lemma()
    dump("lemma.json.gz", lemma)
    meta = {"ipa": len(ipa), "dict": len(dct), "lemma": len(lemma)}
    with io.open(os.path.join(DATA, "meta.json"), "w", encoding="utf-8") as fh:
        json.dump(meta, fh)
    print(meta)


if __name__ == "__main__":
    main()
