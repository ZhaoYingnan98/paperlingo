#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Download the raw word lists used to build PaperLingo's offline data.

Usage:
    python tools/fetch_sources.py

Files land in ../_raw. Then run:
    python tools/build_data.py
"""
from __future__ import annotations

import os
import sys
import time
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.abspath(os.path.join(HERE, "..", "_raw"))

FILES = [
    (
        "cmudict.dict",
        "https://raw.githubusercontent.com/cmusphinx/cmudict/master/cmudict.dict",
        "CMU Pronouncing Dictionary (American IPA source)",
    ),
    (
        "lemma.en.txt",
        "https://raw.githubusercontent.com/skywind3000/ECDICT/master/lemma.en.txt",
        "ECDICT lemma table (MIT)",
    ),
    (
        "COCA_20000.txt",
        "https://raw.githubusercontent.com/mahavivo/english-wordlists/master/COCA_20000.txt",
        "COCA frequency ranks (personal study only)",
    ),
    (
        "COCA_with_translation.txt",
        "https://raw.githubusercontent.com/mahavivo/english-wordlists/master/COCA_with_translation.txt",
        "Chinese glosses (personal study only)",
    ),
    (
        "NPEE_Wordlist.txt",
        "https://raw.githubusercontent.com/mahavivo/english-wordlists/master/NPEE_Wordlist.txt",
        "Chinese postgraduate exam word list",
    ),
    (
        "TOEFL_abridged.txt",
        "https://raw.githubusercontent.com/mahavivo/english-wordlists/master/TOEFL_abridged.txt",
        "TOEFL word list",
    ),
    (
        "GRE_abridged.txt",
        "https://raw.githubusercontent.com/mahavivo/english-wordlists/master/GRE_abridged.txt",
        "GRE word list",
    ),
    (
        "CET_4+6_edited.txt",
        "https://raw.githubusercontent.com/mahavivo/english-wordlists/master/CET_4%2B6_edited.txt",
        "CET-4/6 word list",
    ),
]


def main():
    os.makedirs(RAW, exist_ok=True)
    for name, url, note in FILES:
        dst = os.path.join(RAW, name)
        if os.path.exists(dst) and os.path.getsize(dst) > 1000:
            print("skip   %-28s already downloaded" % name)
            continue
        print("fetch  %-28s %s" % (name, note))
        started = time.time()
        try:
            with urllib.request.urlopen(url, timeout=120) as resp, open(dst, "wb") as fh:
                total = 0
                while True:
                    chunk = resp.read(1 << 20)
                    if not chunk:
                        break
                    fh.write(chunk)
                    total += len(chunk)
            print("       %-28s %.1f MB in %.1fs" % ("", total / 1e6, time.time() - started))
        except Exception as exc:
            print("       FAILED: %s" % exc)
            print("       You can download it manually and put it in %s" % RAW)
    print("")
    print("Now run:  python tools/build_data.py")


if __name__ == "__main__":
    main()
