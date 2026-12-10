"""Run the ingestion pipeline: datasheet PDFs in, one Excel catalog out.

    python -m ingest --input datasheets --output output/nvidia_marketplace_catalog.xlsx
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .catalog import build_catalog
from .excel import write_catalog
from .extract import extract_datasheet
from .quality import Issue, run_checks


def run(input_dir: Path, output: Path, log=print) -> dict:
    """The whole pipeline, used by the command line and by the app. Returns what it built."""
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
    return {"summary": summary, "raws": raws, "products": products, "issues": issues}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Datasheet PDFs -> Excel catalog (no LLM).")
    ap.add_argument("--input", type=Path, default=Path("datasheets"), help="folder of datasheet PDFs")
    ap.add_argument("--output", type=Path, default=Path("output/nvidia_marketplace_catalog.xlsx"))
    args = ap.parse_args(argv)

    try:
        run(args.input, args.output)
    except FileNotFoundError as e:
        print(e, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
