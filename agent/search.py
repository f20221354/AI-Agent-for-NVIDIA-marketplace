"""B. Keyword search (Okapi BM25) over each product's free text: description, certifications,
application domains, mounting, SDK, listings. Covers questions no column answers
("which box suits railways?"). Plain Python, no model, no vector store.
"""
import math
import re
from collections import Counter

TEXT_COLUMNS = ["display_name", "description", "certifications", "application_domains", "mounting",
                "sdk_support", "marketplace_listings", "partner_programs", "cooling", "cellular",
                "compute_module", "form_factor", "functional_safety", "operating_temp_condition"]
STOP = set("a an and are as at be by can do does for from has have i in is it its me my of on or "
           "the to what which with you your how many much any".split())
# Words that carry no product meaning: a keyword hit on only these is not a match ("stop it making things up" -> "up").
WEAK = set("""up down out over just also will would should could about get got so if this that these those there here
then than when where why who whom whose was were been being am not no yes all some each every other another more most
less least very really actually still even ever only own same such too again further once our we us they them their
him her his she he i'm it's that's what's thing things stuff make making made stop stopped tell know want need like
please thanks thank way ways kind sort lot lots doe going gonna let say said see seen look one ones two""".split())


def stem(t):
    """Very light suffix stripping so 'robotics' meets 'robotic' and 'cameras' meets 'camera'."""
    if len(t) > 4 and t.endswith("s") and not t.endswith("ss"):
        t = t[:-1]
    return t[:-2] if len(t) > 6 and t.endswith("ic") else t   # robotic(s) -> robot


def tokens(text):
    return [stem(t) for t in re.findall(r"[a-z0-9]+(?:[.-][a-z0-9]+)*", str(text).lower()) if t not in STOP]


class BM25:
    def __init__(self, products, k1=1.5, b=0.75):
        self.products = products
        self.docs = [tokens(" ".join(str(p.get(c) or "") for c in TEXT_COLUMNS)) for p in products]
        self.tf = [Counter(d) for d in self.docs]
        self.avg = sum(map(len, self.docs)) / len(self.docs)
        df = Counter(t for d in self.docs for t in set(d))
        n = len(self.docs)
        self.idf = {t: math.log(1 + (n - f + 0.5) / (f + 0.5)) for t, f in df.items()}
        self.k1, self.b = k1, b

    def search(self, query, top=5):
        q = tokens(query)
        scored = []
        for p, tf, d in zip(self.products, self.tf, self.docs):
            s = 0.0
            for t in q:
                if t in tf:
                    s += self.idf[t] * tf[t] * (self.k1 + 1) / (tf[t] + self.k1 * (1 - self.b + self.b * len(d) / self.avg))
            if s > 0:
                matched = sorted({t for t in q if t in tf})
                scored.append((round(s, 2), p, matched))
        return sorted(scored, key=lambda x: -x[0])[:top]
