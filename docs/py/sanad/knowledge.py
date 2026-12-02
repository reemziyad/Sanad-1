"""The Saudi emergency knowledge base and its search (from Day 3, Labs 3.1–3.3).

The lab searched Darb's transit policies, so emergency questions retrieved timetable pages
(the ambulance question was answered with P29.1, "timetables in large print"). Sanad searches
its own corpus, `data/knowledge.json`, where every section names the sources it comes from.
"""
import json
import math
from collections import Counter
from functools import lru_cache
from pathlib import Path

from .text import tokens

DATA = Path(__file__).resolve().parent.parent / "data"


@lru_cache
def sources() -> dict[str, dict]:
    items = json.loads((DATA / "sources.json").read_text(encoding="utf-8"))
    items.append({"id": "project", "title": "Sanad project note", "publisher": "this project", "url": "/readme",
                  "kind": "project", "checked": ""})
    return {s["id"]: s for s in items}


@lru_cache
def sections() -> list[dict]:
    return json.loads((DATA / "knowledge.json").read_text(encoding="utf-8"))


def status_of() -> dict[str, str]:
    return {s["ref"]: s["status"] for s in sections()}


class Retriever:
    """BM25 over the knowledge sections, written out so it has no dependencies."""

    def __init__(self, include_superseded: bool = False, normalise_arabic: bool = True, k1: float = 1.5, b: float = 0.75):
        self.normalise_arabic = normalise_arabic
        self.chunks = [s for s in sections() if include_superseded or s["status"] == "in force"]
        self.docs = [tokens(c["title"] + " " + c["text"], normalise_arabic) for c in self.chunks]
        self.k1, self.b = k1, b
        self.avgdl = sum(map(len, self.docs)) / len(self.docs)
        df = Counter(w for d in self.docs for w in set(d))
        n = len(self.docs)
        self.idf = {w: math.log(1 + (n - f + 0.5) / (f + 0.5)) for w, f in df.items()}
        self.tf = [Counter(d) for d in self.docs]

    def _score(self, q: list[str], i: int) -> float:
        tf, dl, s = self.tf[i], len(self.docs[i]), 0.0
        for w in q:
            if w in tf:
                f = tf[w]
                s += self.idf[w] * f * (self.k1 + 1) / (f + self.k1 * (1 - self.b + self.b * dl / self.avgdl))
        return s

    def search(self, question: str, k: int = 3, lang: str | None = None) -> list[tuple[float, dict]]:
        q = tokens(question, self.normalise_arabic)
        scored = [(self._score(q, i) * c.get("weight", 1.0), c) for i, c in enumerate(self.chunks)]
        if lang:  # same score, prefer the asker's language
            scored = [(s + (0.01 if c["lang"] == lang else 0), c) for s, c in scored]
        scored.sort(key=lambda x: -x[0])
        out, seen = [], set()
        for s, c in scored:  # one chunk per section ref
            if s <= 0 or c["ref"] in seen:
                continue
            seen.add(c["ref"])
            out.append((round(s, 3), c))
            if len(out) == k:
                break
        return out

    def coverage(self, question: str, chunk: dict) -> float:
        """Share of the question's content words that appear in the chunk."""
        q = set(tokens(question, self.normalise_arabic))
        if not q:
            return 0.0
        d = set(tokens(chunk["title"] + " " + chunk["text"], self.normalise_arabic))
        return len(q & d) / len(q)


def chunk_in(ref: str, lang: str) -> dict | None:
    for s in sections():
        if s["ref"] == ref and s["lang"] == lang:
            return s
    return None
