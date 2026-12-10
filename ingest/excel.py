"""Step 5: write the one Excel catalog.

Sheets:
  README           how to read the workbook
  Catalog          one row per product, one column per spec (exact values, units in column names)
  Catalog_Sources  same shape as Catalog: where each value came from (page + table / description / derived)
  Specs_Long       every extracted value, one per row, with datasheet file and page
  Data_Quality     automatic findings: conflicts, gaps, unlinked modules, claims to check
  Data_Dictionary  what each column means, its unit and how many products have it
  Sources          the input files
"""
from __future__ import annotations

from collections import Counter
from datetime import datetime
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from .catalog import CATEGORY_ORDER, Product
from .quality import Issue
from .schema import COLUMNS, MAPPINGS

HEADER_FILL = PatternFill("solid", fgColor="222222")
HEADER_FONT = Font(bold=True, color="FFFFFF")
GROUP_FILLS = ["E8F1D4", "FFFFFF"]
SEVERITY_FILL = {"error": "F8D3D3", "warning": "FFF0C2", "info": "E8EEF7"}


def _header(ws, headers: list[str], widths: dict[int, int] | None = None, freeze: str = "B2"):
    ws.append(headers)
    for cell in ws[1]:
        cell.fill, cell.font = HEADER_FILL, HEADER_FONT
        cell.alignment = Alignment(vertical="top", wrap_text=True)
    ws.freeze_panes = freeze
    ws.auto_filter.ref = f"A1:{get_column_letter(len(headers))}1"
    for i, h in enumerate(headers, start=1):
        ws.column_dimensions[get_column_letter(i)].width = (widths or {}).get(i, max(12, min(len(h) + 2, 28)))


def _used_columns(products: list[Product]) -> list:
    return [c for c in COLUMNS if any(p.get(c.key) is not None for p in products)]


def write_catalog(products: list[Product], issues: list[Issue], raws, output: Path, input_dir: Path):
    wb = Workbook()
    cols = _used_columns(products)

    # ---- Catalog + Catalog_Sources (same shape)
    ws = wb.active
    ws.title = "Catalog"
    src = wb.create_sheet("Catalog_Sources")
    widths = {i + 1: 60 for i, c in enumerate(cols) if c.key == "description"}
    for sheet in (ws, src):
        _header(sheet, [c.key for c in cols], widths, freeze="D2")
    group_of = {}
    shade, last = 0, None
    for i, c in enumerate(cols, start=1):
        if c.group != last:
            shade, last = 1 - shade, c.group
        group_of[i] = GROUP_FILLS[shade]
    for p in products:
        ws.append([p.get(c.key) for c in cols])
        src.append([p.sources.get(c.key) if p.get(c.key) is not None else None for c in cols])
    for sheet in (ws, src):
        for row in sheet.iter_rows(min_row=2):
            for cell in row:
                cell.fill = PatternFill("solid", fgColor=group_of[cell.column])
                cell.alignment = Alignment(vertical="top")

    # ---- Specs_Long
    lg = wb.create_sheet("Specs_Long")
    _header(lg, ["product_id", "display_name", "section", "spec_type", "attribute", "raw_value",
                 "column", "value", "unit", "source_file", "page"],
            {2: 34, 5: 34, 6: 40, 7: 24, 8: 18, 10: 52}, freeze="C2")
    unit = {c.key: c.unit for c in COLUMNS}
    for p in products:
        for r in p.long:
            lg.append([p.product_id, p.get("display_name"), r.section, r.spec_type, r.attribute, r.raw_value,
                       r.column, r.value if not isinstance(r.value, bool) else str(r.value),
                       unit.get(r.column, ""), p.source_file, r.page])

    # ---- Data_Quality
    dq = wb.create_sheet("Data_Quality")
    _header(dq, ["severity", "check", "product_id", "column", "finding"], {2: 22, 3: 40, 4: 26, 5: 120}, freeze="A2")
    for i in issues:
        dq.append([i.severity, i.check, i.product_id, i.column, i.finding])
        dq.cell(dq.max_row, 1).fill = PatternFill("solid", fgColor=SEVERITY_FILL[i.severity])
        dq.cell(dq.max_row, 5).alignment = Alignment(wrap_text=True, vertical="top")

    # ---- Data_Dictionary
    dd = wb.create_sheet("Data_Dictionary")
    _header(dd, ["column", "group", "meaning", "unit", "type", "products with a value"] +
            [f"{c} (of {sum(1 for p in products if p.get('category') == c)})" for c in CATEGORY_ORDER] +
            ["from datasheet attribute / rule"], {1: 26, 3: 48, 12: 60}, freeze="B2")
    from_attr: dict[str, list[str]] = {}
    for m in MAPPINGS:
        for k in m.columns:
            from_attr.setdefault(k, []).append(f"'{m.attribute}'")
    rules: dict[str, str] = {}
    for p in products:
        for k, s in p.sources.items():
            if s.startswith("derived") or "description" in s:
                rules.setdefault(k, "derived by rule" if s.startswith("derived") else "regex on description")
    for c in cols:
        filled = [p for p in products if p.get(c.key) is not None]
        by_cat = Counter(p.get("category") for p in filled)
        origin = ", ".join(from_attr.get(c.key, [])) or rules.get(c.key, "file / title")
        dd.append([c.key, c.group, c.label, c.unit, c.kind, len(filled)] + [by_cat.get(cat, 0) for cat in CATEGORY_ORDER] + [origin])

    # ---- Sources
    so = wb.create_sheet("Sources")
    _header(so, ["source_file", "product_id", "pages", "table_rows", "values_in_catalog", "extraction_warnings"], {1: 58, 2: 44, 6: 50})
    for p in products:
        so.append([p.source_file, p.product_id, p.raw.page_count, len(p.raw.rows),
                   sum(1 for k, v in p.values.items() if v is not None), "; ".join(p.raw.warnings) or "none"])

    # ---- README (first sheet)
    rd = wb.create_sheet("README", 0)
    sev = Counter(i.severity for i in issues)
    lines = [
        ("NVIDIA Marketplace product catalog", True),
        (f"Generated {datetime.now():%Y-%m-%d %H:%M} from {len(raws)} datasheets in '{input_dir.name}/' by the Rapidflare ingestion pipeline (no LLM or AI model used).", False),
        (f"{len(products)} products · {len(cols)} columns · {sum(len(p.raw.rows) for p in products)} spec-table values · "
         f"Data_Quality: {sev.get('error', 0)} errors, {sev.get('warning', 0)} warnings, {sev.get('info', 0)} notes.", False),
        ("", False),
        ("Sheets", True),
        ("Catalog — one row per product; one column per spec, unit in the column name (e.g. power_max_w). Filter and compare here.", False),
        ("Catalog_Sources — same rows and columns as Catalog: the page and section each value came from. The file is in the source_file column.", False),
        ("Specs_Long — every value exactly as printed, with datasheet file and page, plus values taken from descriptions and derived values.", False),
        ("Data_Quality — automatic findings: datasheet conflicts, missing key specs, unlinked modules, marketing claims to check.", False),
        ("Data_Dictionary — what each column means, its unit, and how many products of each category have it.", False),
        ("Sources — input files, pages and how many values each produced.", False),
        ("", False),
        ("How to read values", True),
        ("Empty cell = not stated in the datasheet. It never means 'No'.", False),
        ("Base and Super-mode values are separate columns (ai_tops vs ai_tops_super, power_max_w vs power_super_max_w). Always quote the mode.", False),
        ("Temperatures: module_ttp_max_c / module_junction_max_c are chip limits; operating_temp_*_c is the air around a device. They are not comparable.", False),
        ("TOPS figures are published peaks; their basis (precision, sparse vs dense) is in ai_tops_basis where stated. Do not rank across different bases.", False),
        ("Sources: 'p.N table' = spec table on page N · 'p.N description' = intro paragraph on page N · 'derived: …' = rule applied by the pipeline.", False),
    ]
    rd.column_dimensions["A"].width = 150
    for text, bold in lines:
        rd.append([text])
        rd.cell(rd.max_row, 1).font = Font(bold=bold, size=14 if rd.max_row == 1 else 11)

    output.parent.mkdir(parents=True, exist_ok=True)
    wb.save(output)
    return {"products": len(products), "columns": len(cols), "issues": dict(sev)}
