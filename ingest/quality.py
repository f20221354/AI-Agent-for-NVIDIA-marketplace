"""Step 4: automatic data-quality checks. Every finding becomes a row in the Data_Quality sheet.

Checks are generic (no product names hard-coded):
  - extraction: unknown attributes, values that did not parse, layout warnings
  - completeness: key fields missing for the product's category
  - consistency: numbers in the description vs. the spec table
  - cross-document: a system's specs vs. the datasheet of the module inside it
  - comparative claims in descriptions ("4x ... AI compute") vs. the catalog's like-for-like numbers
"""
from __future__ import annotations

import re
from dataclasses import dataclass

from .catalog import Product


@dataclass
class Issue:
    severity: str   # error | warning | info
    check: str
    product_id: str
    column: str
    finding: str


# lifecycle and module links are reported once, by check_portfolio and check_cross_document
REQUIRED = {
    "Module": ["ai_tops|fp4_tflops|fp16_tflops", "power_max_w", "memory_gb", "form_factor",
               "module_ttp_max_c|module_junction_max_c"],
    "Partner System": ["ai_tops", "memory_gb", "operating_temp_min_c", "operating_temp_max_c",
                       "cooling", "ip_rating", "compute_module"],
    "Developer Kit": ["power_max_w"],
    "Board Kit": ["power_max_w"],
}
KEY_FIELDS = {"ai_tops|fp4_tflops|fp16_tflops", "ai_tops", "power_max_w", "memory_gb", "lifecycle_status",
              "operating_temp_min_c", "operating_temp_max_c"}


def _nums(pattern: str, text: str) -> list[float]:
    return [float(x.replace(",", "")) for x in re.findall(pattern, text)]


def check_extraction(p: Product, out: list[Issue]):
    for attr, raw, page in p.unmapped:
        out.append(Issue("error", "extraction", p.product_id, "", f"Unknown attribute '{attr}' = '{raw}' (p.{page}). Kept in Specs_Long only; add it to the schema."))
    for attr, raw, page in p.parse_failures:
        out.append(Issue("error", "extraction", p.product_id, attr, f"Could not parse '{raw}' (p.{page})."))
    for w in p.raw.warnings:
        out.append(Issue("warning", "extraction", p.product_id, "", w))


def check_description_sourced(p: Product, out: list[Issue]):
    for r in p.long:
        if r.section == "description":
            out.append(Issue("info", "from description", p.product_id, r.column,
                             f"Value {r.value!r} taken from the description, not the spec table: '{r.raw_value}' (p.{r.page})."))


def check_completeness(p: Product, out: list[Issue]):
    for spec in REQUIRED.get(p.get("category"), []):
        if not any(p.get(c) is not None for c in spec.split("|")):
            sev = "warning" if spec in KEY_FIELDS else "info"
            out.append(Issue(sev, "completeness", p.product_id, spec.replace("|", " or "), "Not stated in the datasheet."))


def check_description(p: Product, out: list[Issue]):
    d = p.raw.description
    tops = {v for v in (p.get("ai_tops"), p.get("ai_tops_super")) if v is not None}
    for n in _nums(r"(\d[\d,]*)\s*(?:INT8\s+)?TOPS\b", d):
        if tops and n not in tops:
            out.append(Issue("warning", "description vs table", p.product_id, "ai_tops", f"Description says {n:g} TOPS; table says {sorted(tops)}."))
    base = (p.get("power_min_w"), p.get("power_max_w"))
    sup = (p.get("power_super_min_w"), p.get("power_super_max_w"))
    for lo, hi in re.findall(r"(\d+(?:\.\d+)?)\s*[–-]\s*(\d+(?:\.\d+)?)\s*W\b", d):
        rng = (float(lo), float(hi))
        if base[1] is None:
            continue
        if rng == tuple(map(float, base)):
            continue
        if sup[1] is not None and rng == tuple(map(float, sup)):
            out.append(Issue("info", "description vs table", p.product_id, "power_max_w",
                             f"Description quotes {lo}–{hi} W, which is the Super-mode range (base mode is {base[0]}–{base[1]} W). Quote the mode with the number."))
        else:
            out.append(Issue("warning", "description vs table", p.product_id, "power_max_w", f"Description says {lo}–{hi} W; table says {base[0]}–{base[1]} W."))
    for n in _nums(r"(\d+)\s?GB\s+(?:LPDDR\w*|memory)", d):
        if p.get("memory_gb") is not None and n != p.get("memory_gb"):
            out.append(Issue("warning", "description vs table", p.product_id, "memory_gb", f"Description says {n:g} GB; table says {p.get('memory_gb')} GB."))
    usb = sum(_nums(r"(\d+)x\s+USB", d)) + (1 if re.search(r"\bOTG\b", d) else 0)
    if usb and p.get("usb_ports") is not None and usb != p.get("usb_ports"):
        out.append(Issue("warning", "description vs table", p.product_id, "usb_ports", f"Description lists {usb:g} USB ports; table says {p.get('usb_ports')}."))
    eth = sum(_nums(r"(\d+)x\s*(?:RJ45|GbE)", d)) + sum(_nums(r"(\d+)\s+GigE", d))
    if eth and p.get("ethernet_ports") is not None and eth != p.get("ethernet_ports"):
        out.append(Issue("warning", "description vs table", p.product_id, "ethernet_ports", f"Description lists {eth:g} Ethernet ports; table says {p.get('ethernet_ports')}."))
    m = re.search(r"(-?\d+)\s*(?:to|~)\s*\+?(\d+)\s*°?\s?C\b", d)
    if m and p.get("operating_temp_min_c") is not None:
        if (float(m.group(1)), float(m.group(2))) != (p.get("operating_temp_min_c"), p.get("operating_temp_max_c")):
            out.append(Issue("warning", "description vs table", p.product_id, "operating_temp", f"Description says {m.group(0)}; table says {p.get('operating_temp_min_c')} to {p.get('operating_temp_max_c')} °C."))
    if re.search(r"PoE\s+opt", d, re.I):
        out.append(Issue("info", "description vs table", p.product_id, "poe_ports", f"Description calls PoE optional; table lists {p.get('poe_ports')} PoE port(s). Confirm which SKU includes PoE before quoting."))


def check_cross_document(p: Product, by_id: dict[str, Product], out: list[Issue]):
    mod = by_id.get(p.get("linked_module_id") or "")
    method = p.get("module_link_method") or ""
    if not mod:
        if p.get("category") != "Module" and method:
            out.append(Issue("warning", "cross-document", p.product_id, "linked_module_id", f"Module inside not linked: {method}."))
        return
    if "family" in method:
        out.append(Issue("info", "cross-document", p.product_id, "linked_module_id", f"Linked to {mod.product_id} by {method}, not by exact module name. Confirm the exact module SKU."))
    mod_tops = {v for v in (mod.get("ai_tops"), mod.get("ai_tops_super")) if v is not None}
    if p.get("ai_tops") is not None and mod_tops and p.get("ai_tops") not in mod_tops:
        out.append(Issue("warning", "cross-document", p.product_id, "ai_tops",
                         f"{p.get('ai_tops')} TOPS (basis: {p.get('ai_tops_basis') or 'not stated'}) vs. {sorted(mod_tops)} TOPS in the {mod.get('product_name')} datasheet "
                         f"(basis: {mod.get('ai_tops_basis') or 'not stated'}). Same module, different published figure: quote both with their source."))
    for col in ("memory_gb", "fp32_tflops"):
        if p.get(col) is not None and mod.get(col) is not None and p.get(col) != mod.get(col):
            out.append(Issue("warning", "cross-document", p.product_id, col, f"{p.get(col)} here vs. {mod.get(col)} in the {mod.get('product_name')} datasheet."))


def check_claims(p: Product, products: list[Product], out: list[Issue]):
    for m in re.finditer(r"(?:over\s+)?(\d+(?:\.\d+)?)x\s+([A-Z][\w-]*(?:\s+[A-Z][\w-]*)*)\s+AI\s+(?:compute|performance)", p.raw.description):
        ref_name = m.group(2)
        refs = [q for q in products if ref_name.lower() in (q.get("product_name") or "").lower() and q.get("ai_tops")]
        if refs and p.get("ai_tops"):
            best = max(refs, key=lambda q: q.get("ai_tops"))
            ratio = p.get("ai_tops") / best.get("ai_tops")
            out.append(Issue("warning", "comparative claim", p.product_id, "ai_tops",
                             f"Description claims '{m.group(0)}'. Like-for-like TOPS: {p.get('ai_tops')} vs. {best.get('ai_tops')} ({best.get('product_name')}) = {ratio:.1f}x. "
                             f"The claim likely compares FP4 TFLOPS ({p.get('fp4_tflops')}) with INT8 TOPS. Published peaks only."))
        else:
            out.append(Issue("info", "comparative claim", p.product_id, "", f"Description claims '{m.group(0)}'. Check the basis before quoting."))


def check_portfolio(products: list[Product], out: list[Issue]):
    with_tops = [p for p in products if p.get("ai_tops") is not None]
    no_basis = [p.product_id for p in with_tops if not p.get("ai_tops_basis")]
    no_sparsity = [p.product_id for p in with_tops if not re.search(r"sparse|dense", p.get("ai_tops_basis") or "", re.I)]
    if no_basis:
        out.append(Issue("warning", "portfolio", "(all)", "ai_tops_basis",
                         f"TOPS precision (INT8, FP8…) stated for {len(with_tops) - len(no_basis)} of {len(with_tops)} products. "
                         f"Missing for: {', '.join(no_basis)}. Do not rank products on raw TOPS across different bases."))
    if no_sparsity:
        out.append(Issue("warning", "portfolio", "(all)", "ai_tops_basis",
                         f"Sparse vs. dense stated for {len(with_tops) - len(no_sparsity)} of {len(with_tops)} products. "
                         f"Missing for: {', '.join(no_sparsity)}. A sparse figure is about 2× a dense one; do not rank across them."))
    missing_lc = [p.product_id for p in products if not p.get("lifecycle_status") and not p.get("lifecycle_until_year")]
    if missing_lc:
        out.append(Issue("warning", "portfolio", "(all)", "lifecycle_status", f"No lifecycle status for {len(missing_lc)} of {len(products)} products: {', '.join(missing_lc)}."))
    eol = [p.product_id for p in products if (p.get("lifecycle_status") or "").upper() == "EOL"]
    if eol:
        out.append(Issue("info", "portfolio", "(all)", "lifecycle_status", f"EOL products (do not recommend for new designs): {', '.join(eol)}."))


def run_checks(products: list[Product]) -> list[Issue]:
    by_id = {p.product_id: p for p in products}
    out: list[Issue] = []
    for p in products:
        check_extraction(p, out)
        check_completeness(p, out)
        check_description_sourced(p, out)
        check_description(p, out)
        check_cross_document(p, by_id, out)
        check_claims(p, products, out)
    check_portfolio(products, out)
    rank = {"error": 0, "warning": 1, "info": 2}
    return sorted(out, key=lambda i: (rank[i.severity], i.check, i.product_id))
