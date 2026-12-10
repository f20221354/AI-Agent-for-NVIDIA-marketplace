"""Run the ingestion pipeline: datasheet PDFs in, one Excel catalog out.

    python -m ingest --input datasheets --output excel_output/nvidia_marketplace_catalog.xlsx
"""
from __future__ import annotations

import argparse
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

from .catalog import build_catalog
from .excel import write_catalog
from .extract import extract_datasheet
from .quality import Issue, run_checks


def log_path(output: Path) -> Path:
    """excel_output/nvidia_marketplace_catalog.xlsx -> excel_output/nvidia_marketplace_catalog_run_log.txt"""
    output = Path(output)
    return output.with_name(output.stem + "_run_log.txt")


def run(input_dir: Path, output: Path, log=print) -> dict:
    """The whole pipeline, used by the command line and by the app. Returns what it built.
    Every run also writes a plain-text run log next to the Excel file."""
    started, t0, lines = datetime.now(timezone.utc), time.perf_counter(), []
    shown = log

    def log(msg):
        lines.append(msg)
        shown(msg)

    pdfs = sorted(Path(input_dir).glob("*.pdf"))
    if not pdfs:
        raise FileNotFoundError(f"No PDFs found in {input_dir}")
    log(f"1/4 Reading {len(pdfs)} PDFs from {input_dir}/")
    raws = [extract_datasheet(p) for p in pdfs]
    log(f"    {sum(len(r.rows) for r in raws)} spec-table rows extracted")
    unreadable = [r for r in raws if not r.rows]          # no spec table: report it, don't make an empty product
    if unreadable:
        log(f"    {len(unreadable)} file(s) not in the supported layout: {', '.join(r.file for r in unreadable)}")
    log("2/4 Building catalog rows")
    products = build_catalog([r for r in raws if r.rows])
    log("3/4 Running data-quality checks")
    issues = [Issue("error", "extraction", Path(r.file).stem.lower(), "",
                    f"{r.file}: {'; '.join(r.warnings) or 'no spec rows'}. Not added to the catalog.")
              for r in unreadable] + run_checks(products)
    log(f"4/4 Writing {output}")
    summary = write_catalog(products, issues, raws, Path(output), Path(input_dir))
    log(f"Done: {summary['products']} products, {summary['columns']} columns, data-quality findings {summary['issues']}")
    write_run_log(log_path(output), started, time.perf_counter() - t0, input_dir, output, lines, raws, products, issues)
    return {"summary": summary, "raws": raws, "products": products, "issues": issues, "log_file": log_path(output)}


def write_run_log(path, started, seconds, input_dir, output, lines, raws, products, issues):
    by_file = {p.source_file: p for p in products}
    out = ["NVIDIA Marketplace catalog: ingestion run log",
           f"Started (UTC): {started:%Y-%m-%d %H:%M:%S}",
           f"Duration: {seconds:.2f} s",
           f"Input folder: {input_dir}",
           f"Output: {output}",
           "Method: pdfplumber + fixed rules (no language model)", "",
           "== Steps", *lines, "",
           "== Per file (spec rows read -> product, filled columns)"]
    for r in raws:
        p = by_file.get(r.file)
        filled = sum(v is not None for v in p.values.values()) if p else 0
        out.append(f"{r.file}: {len(r.rows)} rows -> " +
                   (f"{p.product_id}, {filled} columns filled" if p else "NOT ADDED (layout not recognised)") +
                   (f"; warnings: {'; '.join(r.warnings)}" if getattr(r, "warnings", None) else ""))
    out += ["", f"== Data-quality findings ({len(issues)})"]
    for sev in ("error", "warning", "info"):
        for i in (i for i in issues if i.severity == sev):
            out.append(f"[{i.severity}] {i.check} | {i.product_id} | {i.column} | {i.finding}")
    Path(path).write_text("\n".join(out) + "\n", encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Datasheet PDFs -> Excel catalog (no LLM).")
    ap.add_argument("--input", type=Path, default=Path("datasheets"), help="folder of datasheet PDFs")
    ap.add_argument("--output", type=Path, default=Path("excel_output/nvidia_marketplace_catalog.xlsx"))
    args = ap.parse_args(argv)

    try:
        res = run(args.input, args.output)
        print(f"Run log: {res['log_file']}")
    except FileNotFoundError as e:
        print(e, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
