"""Run the five Demo Pack queries through a fresh, prompted Claude session.

This is a demonstration that sits beside the project, not part of it: the
PDF-to-Excel pipeline and the hosted web app make no model calls. This script
reads the generated workbook, turns every sheet into plain text (values keep
their unit, condition, source file and page), and sends it with one question at
a time to the `claude` CLI. Each question runs in its own session with:

  * the system prompt from agent/catalog_agent_prompt.txt and nothing else,
  * no tools, no MCP servers, no settings, skills or slash commands,
  * an empty working directory outside the repo (no CLAUDE.md, no repo files),
  * no session persistence.

So the answering session sees only the prompt, the workbook text and the
question. Raw CLI output is kept next to the report for audit.

Usage (needs a signed-in `claude` CLI):
    PYTHONPATH=. .venv/bin/python research/tools/run_claude_catalog_demo.py
    ... --export-only   # write the workbook text, call nothing
"""
import argparse, datetime, json, pathlib, subprocess, sys, tempfile

import openpyxl

ROOT = pathlib.Path(__file__).resolve().parents[2]
XLSX = ROOT / "excel_output" / "nvidia_marketplace_catalog.xlsx"
PROMPT = ROOT / "agent" / "catalog_agent_prompt.txt"
OUT = ROOT / "research" / "claude_catalog_demo"
MODEL = "claude-opus-5-5"
KEEP = ("type", "subtype", "is_error", "stop_reason", "num_turns", "session_id", "duration_ms",
        "total_cost_usd", "usage", "modelUsage", "result")

# Exact question texts from DEMO_PACK.md section 3.
QUESTIONS = [
    "What is the maximum temperature for the Jetson AGX Orin Industrial, and where does it say so?",
    "Compare the Jetson Orin Nano 8GB with the Jetson Orin NX 16GB.",
    "I need a fanless box that runs at −20 °C, has 5G, takes at least 2 cameras and runs on 24 V.",
    "I'm building a warehouse robot with 4 cameras. What should I use?",
    "How many cameras can the Jetson Orin NX 16GB module support?",
]


def _s(v):
    return "" if v is None else str(v).strip()


def workbook_text(path=XLSX):
    """Every sheet of the workbook as text. Nothing is summarised or dropped,
    except empty cells (which the workbook defines as 'not stated')."""
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    out = [f"WORKBOOK: {path.name}"]

    out.append("\n### Sheet README")
    out += [_s(r[0]) for r in wb["README"].iter_rows(values_only=True) if _s(r[0])]

    dd = list(wb["Data_Dictionary"].iter_rows(values_only=True))
    meta = {r[0]: (r[2], r[3]) for r in dd[1:] if r[0]}
    out.append("\n### Sheet Data_Dictionary (column | meaning | unit)")
    out += [f"{c} | {_s(m)} | {_s(u)}" for c, (m, u) in meta.items()]

    cat = list(wb["Catalog"].iter_rows(values_only=True))
    src = list(wb["Catalog_Sources"].iter_rows(values_only=True))
    head = cat[0]
    out.append("\n### Sheet Catalog with Catalog_Sources "
               "(one block per product; column = value [unit] (source page/section); "
               "empty cells omitted = not stated)")
    for row, srow in zip(cat[1:], src[1:]):
        rec = dict(zip(head, row))
        out.append(f"\n## {rec['display_name']}  (file: {rec['source_file']})")
        for col, val, s in zip(head, row, srow):
            if _s(val) == "" or col in ("display_name", "source_file"):
                continue
            unit = _s(meta.get(col, ("", ""))[1])
            out.append(f"- {col} = {_s(val)}{' ' + unit if unit else ''}"
                       f"{' (' + _s(s) + ')' if _s(s) else ''}")

    for name in ("Specs_Long", "Data_Quality", "Sources"):
        rows = list(wb[name].iter_rows(values_only=True))
        out.append(f"\n### Sheet {name} (" + " | ".join(_s(h) for h in rows[0]) + ")")
        out += [" | ".join(_s(c) for c in r) for r in rows[1:] if any(c is not None for c in r)]
    return "\n".join(out) + "\n"


def ask(question, context, system):
    msg = ("Catalog data (generated workbook, all sheets):\n\n<catalog>\n" + context +
           "</catalog>\n\nCustomer question: " + question)
    with tempfile.TemporaryDirectory(prefix="claude_catalog_demo_") as cwd:
        cmd = ["claude", "-p", "--model", MODEL, "--system-prompt", system,
               "--tools", "", "--setting-sources", "", "--strict-mcp-config",
               "--disable-slash-commands", "--no-session-persistence",
               "--output-format", "json"]
        r = subprocess.run(cmd, input=msg, capture_output=True, text=True, cwd=cwd, timeout=900)
    if r.returncode != 0:
        raise RuntimeError(f"claude CLI failed ({r.returncode}): {r.stderr[-2000:] or r.stdout[-2000:]}")
    res = json.loads(r.stdout)
    # Keep an audit trail without auth or machine metadata.
    return {k: res.get(k) for k in KEEP}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--export-only", action="store_true")
    args = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    context = workbook_text()
    (OUT / "catalog_input.txt").write_text(context)
    print(f"workbook text: {len(context):,} chars -> {OUT / 'catalog_input.txt'}")
    if args.export_only:
        return
    system = PROMPT.read_text().strip()
    runs = []
    for i, q in enumerate(QUESTIONS, 1):
        print(f"Q{i} ...", flush=True)
        res = ask(q, context, system)
        runs.append({"q": i, "question": q, "cli": res})
        (OUT / f"q{i}_raw.json").write_text(json.dumps(res, indent=2, ensure_ascii=False))
        print(f"  models reported: {list(res.get('modelUsage', {}))}  is_error={res.get('is_error')}")
    (OUT / "run_meta.json").write_text(json.dumps({
        "date": datetime.datetime.now().isoformat(timespec="seconds"),
        "requested_model": MODEL,
        "claude_cli": subprocess.run(["claude", "--version"], capture_output=True, text=True).stdout.strip(),
        "questions": QUESTIONS,
    }, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    sys.exit(main())
