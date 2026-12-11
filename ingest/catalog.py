"""Step 3: turn raw datasheets into catalog rows, with the source of every value.

Order of precedence for each value:
  1. the spec table (exact value, datasheet + page)
  2. the description paragraph, only for facts the table lacks (marked "description")
  3. derived by a stated rule (marked "derived: <rule>")
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

from .extract import RawDatasheet
from .schema import COLUMN_BY_KEY, parse_attribute

CATEGORY_BY_DEVICE_TYPE = {
    "system-on-module": "Module",
    "developer kit": "Developer Kit",
    "board kit": "Board Kit",
}
CATEGORY_ORDER = ["Module", "Developer Kit", "Board Kit", "Partner System"]


@dataclass
class LongRow:
    """One value with its provenance: the Specs_Long sheet."""
    product_id: str
    section: str        # table | description | derived
    spec_type: str
    attribute: str
    raw_value: str
    column: str | None
    value: object
    page: int | None


@dataclass
class Product:
    product_id: str
    source_file: str
    raw: RawDatasheet
    values: dict = field(default_factory=dict)
    sources: dict = field(default_factory=dict)   # column -> "p.1 table" / "p.1 description" / "derived: ..."
    long: list[LongRow] = field(default_factory=list)
    unmapped: list[tuple[str, str, int]] = field(default_factory=list)
    parse_failures: list[tuple[str, str, int]] = field(default_factory=list)

    def set(self, column: str, value, source: str, *, overwrite: bool = True):
        if value is None or (not overwrite and self.values.get(column) is not None):
            return False
        self.values[column] = value
        self.sources[column] = source
        return True

    def get(self, column: str):
        return self.values.get(column)


def product_id_from_file(name: str) -> str:
    stem = re.sub(r"_datasheet$", "", name.rsplit(".", 1)[0], flags=re.I)
    return re.sub(r"[^a-z0-9]+", "_", stem.lower()).strip("_")


# ---------------------------------------------------------------- description facts
# Each rule: column, regex, converter. Applied only where the spec table left the column empty.
DESCRIPTION_RULES = [
    ("price_usd", r"\$\s?(\d[\d,]*(?:\.\d+)?)", lambda m: float(m.group(1).replace(",", ""))),
    ("part_number", r"P/N\s*([\d-]{6,})", lambda m: m.group(1)),
    ("lifecycle_until_year", r"until (\d{4})", lambda m: int(m.group(1))),
    ("pin_compatible_with", r"pin-compatible with ([A-Z][\w .-]*?)(?=[;,.)]|$)", lambda m: m.group(1).strip()),
    ("ecc_memory", r"\bECC\b", lambda m: True),
    ("functional_safety", r"optional functional safety", lambda m: "Optional"),
    ("functional_safety", r"functional safety|safety MCU", lambda m: "Yes"),
    ("power_max_w", r"up to (\d+)\s?W\b([^;,.]*)", lambda m: int(m.group(1))),
    ("cooling", r"\bfanless\b", lambda m: "Fanless"),
    ("ip_rating", r"\b(IP\d{2})\b", lambda m: m.group(1)),
    ("fp16_tflops", r"(\d+(?:\.\d+)?)\s*(GFLOPS|TFLOPS)\s*FP16",
     lambda m: round(float(m.group(1)) / (1000 if m.group(2) == "GFLOPS" else 1), 3)),
]
CPU_MODEL_RE = re.compile(r"(Cortex-A\d+AE?|Carmel|Denver|Neoverse-V\d+AE?)")


def apply_description(p: Product):
    desc, page = p.raw.description, p.raw.description_page
    for column, pattern, convert in DESCRIPTION_RULES:
        m = re.search(pattern, desc, flags=re.I if column in ("cooling",) else 0)
        if not m:
            continue
        value = convert(m)
        if p.set(column, value, f"p.{page} description", overwrite=False):
            p.long.append(LongRow(p.product_id, "description", "", "", m.group(0).strip(), column, value, page))
    # "up to 275 INT8 TOPS (sparse)" / "up to 157 INT8 TOPS (Super mode)": the basis of the TOPS figure, kept only
    # when the number matches the table's base or Super-mode TOPS. Sparse/dense is recorded only when printed.
    for m in re.finditer(r"(\d[\d,]*)\s*(INT8|FP8|FP16|FP4)\s*TOPS(?:\s*\((sparse|dense)\b[^)]*\))?", desc):
        n = int(m.group(1).replace(",", ""))
        where = ("" if p.get("ai_tops") == n else
                 f", printed with the {n} TOPS Super-mode figure" if p.get("ai_tops_super") == n else None)
        if where is None:
            continue
        basis = f"{m.group(2)} TOPS" + (f" ({m.group(3)})" if m.group(3) else "")
        if p.set("ai_tops_basis", basis, f"p.{page} description{where}", overwrite=False):
            p.long.append(LongRow(p.product_id, "description", "", "", m.group(0).strip(), "ai_tops_basis", basis, page))
        break
    models = list(dict.fromkeys(CPU_MODEL_RE.findall(desc)))
    if models and p.set("cpu_model", ", ".join(models), f"p.{page} description", overwrite=False):
        p.long.append(LongRow(p.product_id, "description", "", "", ", ".join(models), "cpu_model", ", ".join(models), page))


# ---------------------------------------------------------------- build
def build_product(raw: RawDatasheet) -> Product:
    p = Product(product_id_from_file(raw.file), raw.file, raw)
    p.set("product_name", raw.title, "p.1 title")
    p.set("description", raw.description, f"p.{raw.description_page} description")
    p.set("source_file", raw.file, "file name")

    for row in raw.rows:
        parsed = parse_attribute(row.attribute, row.value)
        if parsed is None:
            p.unmapped.append((row.attribute, row.value, row.page))
            p.long.append(LongRow(p.product_id, "table", row.spec_type, row.attribute, row.value, None, None, row.page))
            continue
        for column, value in parsed:
            if value is None and row.value.strip():
                p.parse_failures.append((row.attribute, row.value, row.page))
            p.set(column, value, f"p.{row.page} table")
            p.long.append(LongRow(p.product_id, "table", row.spec_type, row.attribute, row.value, column, value, row.page))

    apply_description(p)
    return p


def derive(p: Product, rule: str, column: str, value):
    if p.set(column, value, f"derived: {rule}", overwrite=False):
        p.long.append(LongRow(p.product_id, "derived", "", "", rule, column, value, None))


def derive_identity(p: Product):
    if p.get("manufacturer") is None and p.source_file.upper().startswith("NVIDIA_"):
        derive(p, "first-party NVIDIA datasheet (file name); no Manufacturer row", "manufacturer", "NVIDIA")
    dt = (p.get("device_type") or "").lower()
    if dt:
        derive(p, f"Device Type '{p.get('device_type')}'", "category", CATEGORY_BY_DEVICE_TYPE.get(dt, p.get("device_type")))
    elif p.get("manufacturer") and p.get("manufacturer") != "NVIDIA":
        derive(p, "partner datasheet has no Device Type row; manufacturer is a partner", "category", "Partner System")
        derive(p, "partner datasheet has no Device Type row", "device_type", "System (derived)")
    name, maker = p.get("product_name") or "", p.get("manufacturer") or ""
    display = name if maker.lower() in name.lower() else f"{maker} {name}".strip()
    derive(p, "manufacturer + product name", "display_name", display)


def _norm(s: str) -> str:
    return re.sub(r"[^a-z0-9]", "", (s or "").lower().replace("jetson", ""))


def link_modules(products: list[Product]):
    """Link each kit / system to the catalog row of the module inside it."""
    modules = [m for m in products if m.get("category") == "Module"]
    for p in products:
        if p.get("category") == "Module":
            continue
        target, method = None, None
        if p.get("compute_module"):
            hits = [m for m in modules if _norm(m.get("product_name")) == _norm(p.get("compute_module"))]
            if hits:
                target, method = hits[0], "exact module name"
            else:
                method = f"no datasheet for '{p.get('compute_module')}'"
        elif p.get("module_family"):
            fam = [m for m in modules if m.get("module_family") == p.get("module_family")]
            if p.get("memory_gb") is not None:
                same_mem = [m for m in fam if m.get("memory_gb") == p.get("memory_gb")]
                if len(same_mem) == 1:
                    target, method = same_mem[0], "module family + memory size"
                else:
                    method = f"family '{p.get('module_family')}' with {p.get('memory_gb')} GB: no matching module datasheet"
            elif len(fam) == 1:
                target, method = fam[0], "module family only (single module in family)"
            else:
                method = f"family '{p.get('module_family')}': no single matching module"
        if method:
            derive(p, "module link", "module_link_method", method)
        if target:
            derive(p, f"linked by {method}", "linked_module_id", target.product_id)


def derive_cameras(p: Product):
    if p.get("category") == "Module":
        return
    parts = {c: p.get(c) for c in ("mipi_camera_inputs", "gmsl_camera_inputs", "poe_ports")}
    if any(v is not None for v in parts.values()):
        total = sum(v for v in parts.values() if v is not None)
        used = " + ".join(c for c, v in parts.items() if v is not None)
        derive(p, f"sum of {used}", "camera_inputs_total", total)


def build_catalog(raws: list[RawDatasheet]) -> list[Product]:
    products = [build_product(r) for r in raws]
    for p in products:
        derive_identity(p)
    link_modules(products)
    for p in products:
        derive_cameras(p)
    unknown = {c for p in products for c in p.values} - set(COLUMN_BY_KEY)
    assert not unknown, f"columns missing from schema: {unknown}"
    order = {c: i for i, c in enumerate(CATEGORY_ORDER)}
    products.sort(key=lambda p: (order.get(p.get("category"), 99), -(p.get("ai_tops") or p.get("fp4_tflops") or 0), p.product_id))
    return products
