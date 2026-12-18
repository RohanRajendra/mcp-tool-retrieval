"""BM25 (Okapi) over tool text. Own implementation so scoring is fully deterministic."""
from __future__ import annotations

import math
import re
from collections import Counter

# Fixed English stopword list. Kept short on purpose: words that carry meaning for
# tool requests ("up", "down", "last", "new", "open", "all", "not") are NOT here.
STOPWORDS = frozenset(
    """
    a an the and or but if then so of to in on at by for with from into onto about as
    is are was were be been being am do does did done have has had having
    i me my mine we us our you your yours he him his she her it its they them their
    this that these those there here what which who whom whose when where why how
    can could should would will shall may might must
    please just also very too some any each such than
    """.split()
)

_CAMEL_1 = re.compile(r"([a-z0-9])([A-Z])")
_CAMEL_2 = re.compile(r"([A-Z]+)([A-Z][a-z])")
_NON_ALNUM = re.compile(r"[^A-Za-z0-9]+")


def tokenize(text: str) -> list[str]:
    s = _CAMEL_1.sub(r"\1 \2", text)
    s = _CAMEL_2.sub(r"\1 \2", s)
    out = []
    for w in _NON_ALNUM.split(s):
        w = w.lower()
        if w and w not in STOPWORDS:
            out.append(w)
    return out


class BM25Index:
    def __init__(self, docs: dict[str, str], k1: float = 1.2, b: float = 0.75):
        self.k1 = k1
        self.b = b
        self.doc_ids = sorted(docs)
        self.tfs: list[Counter] = []
        self.lens: list[int] = []
        df: Counter = Counter()
        for did in self.doc_ids:
            toks = tokenize(docs[did])
            tf = Counter(toks)
            self.tfs.append(tf)
            self.lens.append(len(toks))
            df.update(tf.keys())
        n = len(self.doc_ids)
        self.avgdl = (sum(self.lens) / n) if n else 0.0
        # Lucene-style IDF, always positive.
        self.idf = {t: math.log(1 + (n - c + 0.5) / (c + 0.5)) for t, c in df.items()}

    def search(self, query: str, k: int | None = None) -> list[tuple[str, float]]:
        q_terms = tokenize(query)
        scores = []
        for i, did in enumerate(self.doc_ids):
            tf = self.tfs[i]
            norm = self.k1 * (1 - self.b + self.b * self.lens[i] / self.avgdl) if self.avgdl else self.k1
            s = 0.0
            for t in q_terms:
                f = tf.get(t)
                if f:
                    s += self.idf[t] * f * (self.k1 + 1) / (f + norm)
            scores.append((did, s))
        scores.sort(key=lambda p: (-p[1], p[0]))
        return scores if k is None else scores[:k]
