"""Deterministic catalog tools for the Q&A agent (Part II).

The rule-based router in ask.py turns a question into calls to these functions and writes
the answer from what they return (in production a language model would do that step; these
functions would stay the same). The numbers come only from here, so every figure has a page.
No embeddings or vector store: the catalog has 20 rows and typed columns, so exact
filters are faster and cannot return a "similar" wrong product.
"""
from dataclasses import dataclass
from pathlib import Path

import openpyxl

CATALOG = Path(__file__).resolve().parents[1] / "excel_output" / "nvidia_marketplace_catalog.xlsx"


@dataclass
class Fact:
    product: str
    column: str
    value: object
    source: str          # "p.1 table", "p.1 description", "derived: ..."
    file: str
    raw: str | None      # the datasheet wording, when the value comes from the page

    def cite(self):
        where = self.source if self.source.startswith("derived") else f"{self.file}, {self.source}"
        raw = f' ("{self.raw}")' if self.raw else ""
        return f"{self.value}{raw} [{where}]"


class Catalog:
    def __init__(self, path=CATALOG):
        wb = openpyxl.load_workbook(path, read_only=True)
        rows = list(wb["Catalog"].iter_rows(values_only=True))
        src = list(wb["Catalog_Sources"].iter_rows(values_only=True))
        self.columns = list(rows[0])
        self.products = [dict(zip(self.columns, r)) for r in rows[1:]]
        # Catalog_Sources has the same shape and row order as Catalog
        self.sources = {p["display_name"]: dict(zip(self.columns, r)) for p, r in zip(self.products, src[1:])}
        dq = list(wb["Data_Quality"].iter_rows(values_only=True))
        self.issues = [dict(zip(dq[0], r)) for r in dq[1:]]     # severity, check, product_id, column, finding
        self.raw = {}
        long = list(wb["Specs_Long"].iter_rows(values_only=True))
        h = long[0]
        for r in map(lambda x: dict(zip(h, x)), long[1:]):
            self.raw.setdefault((r["display_name"], r["column"]), r["raw_value"])

    # --- tools -----------------------------------------------------------
    def find(self, name):
        """Product whose name contains every word of `name` (case-insensitive)."""
        words = name.lower().split()
        hits = [p for p in self.products if all(w in p["display_name"].lower() for w in words)]
        if len(hits) != 1:
            raise LookupError(f"'{name}' matches {len(hits)} products: {[p['display_name'] for p in hits]}")
        return hits[0]

    def fact(self, product, column):
        p = product if isinstance(product, dict) else self.find(product)
        name = p["display_name"]
        return Fact(name, column, p.get(column), self.sources[name].get(column) or "not stated",
                    p["source_file"], self.raw.get((name, column)))

    def compare(self, names, columns):
        return {c: [self.fact(n, c) for n in names] for c in columns}

    def filter(self, constraints, category=None):
        """constraints: list of (label, column(s), test). A product passes, fails, or is
        'unknown' when a needed value is not stated. Unknown is never counted as a pass."""
        out = []
        for p in self.products:
            if category and p["category"] not in category:
                continue
            checks = []
            for label, cols, test in constraints:
                cols = [cols] if isinstance(cols, str) else cols
                vals = [p.get(c) for c in cols]
                facts = [self.fact(p, c) for c in cols]
                if all(v is None for v in vals):
                    checks.append((label, "unknown", facts))
                else:
                    checks.append((label, "pass" if test(*vals) else "fail", facts))
            status = ("fail" if any(s == "fail" for _, s, _ in checks)
                      else "unknown" if any(s == "unknown" for _, s, _ in checks) else "pass")
            out.append((p, status, checks))
        order = {"pass": 0, "unknown": 1, "fail": 2}
        return sorted(out, key=lambda x: order[x[1]])

    def findings(self, product, checks=("comparative claim", "cross-document", "description vs table")):
        """Data-quality findings for one product: claims checked, conflicts between datasheets."""
        p = product if isinstance(product, dict) else self.find(product)
        pid = p["source_file"].lower().replace("_datasheet.pdf", "")
        return [i for i in self.issues if i.get("product_id") == pid and i.get("check") in checks
                and "Linked to" not in str(i.get("finding"))]

    def coverage(self, column, category=None):
        ps = [p for p in self.products if not category or p["category"] in category]
        return sum(p.get(column) is not None for p in ps), len(ps)
