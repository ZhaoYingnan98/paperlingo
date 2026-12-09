# -*- coding: utf-8 -*-
"""Offline lexicon: American IPA, Chinese glosses, frequency band and exam tags."""
from __future__ import annotations

import gzip
import json
import os

from .textutil import lemma as rule_lemma

LEVEL_ORDER = ["cet", "kaoyan", "toefl", "gre"]


class Lexicon(object):
    def __init__(self, data_dir):
        self.ipa = self._load(os.path.join(data_dir, "ipa.json.gz"))
        self.dic = self._load(os.path.join(data_dir, "dict.json.gz"))
        self.lemmas = self._load(os.path.join(data_dir, "lemma.json.gz"))
        self.has_dict = bool(self.dic)
        self.lemma_cache = {}

    @staticmethod
    def _load(path):
        if not os.path.exists(path):
            return {}
        with gzip.open(path, "rb") as fh:
            return json.loads(fh.read().decode("utf-8"))

    def lemma(self, word):
        w = word.lower().strip("'-")
        if w in self.lemma_cache:
            return self.lemma_cache[w]
        lem = self.lemmas.get(w) or rule_lemma(w)
        if lem not in self.ipa and lem not in self.dic:
            lem = w
        self.lemma_cache[w] = lem
        return lem

    def info(self, word):
        w = word.lower().strip("'-")
        lem = self.lemma(w)
        entry = self.dic.get(w) or self.dic.get(lem) or ["", 0, ""]
        ipa = self.ipa.get(w) or self.ipa.get(lem) or ""
        tags = [t for t in entry[2].split(",") if t] if len(entry) > 2 and entry[2] else []
        rank = entry[1] if len(entry) > 1 else 0
        return {
            "word": w,
            "lemma": lem,
            "ipa": ipa,
            "zh": entry[0] if entry else "",
            "rank": rank,
            "tags": tags,
            "level": self._level(rank, tags) if self.has_dict else "",
        }

    @staticmethod
    def _level(rank, tags):
        if "gre" in tags:
            return "GRE"
        if "toefl" in tags:
            return "托福"
        if "kaoyan" in tags:
            return "考研"
        if rank and rank <= 3000:
            return "核心"
        if rank and rank <= 8000:
            return "进阶"
        if not rank:
            return "专业/低频"
        return "进阶"

    def batch(self, words):
        out = {}
        for w in words:
            try:
                out[w] = self.info(w)
            except Exception:
                continue
        return out
