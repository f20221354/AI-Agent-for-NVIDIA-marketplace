"""Every question we test with, and the assistant's actual answer, in one Excel file.

Run:  python -m evaluation.export_answers      (writes excel_output/question_answers.xlsx)

Sheets
  README             what each sheet is and how a row is scored
  Summary            pass counts per set
  Question_Map_104   the 104 questions of NVIDIA_Marketplace_Question_Map.pdf: 73 product + 31 Director/business
  Heldout_v1, Heldout_v2, Heldout_Director, Rephrasings, Review_batch_1, Review_batch_2
                     synthetic questions written outside the code (independent agents and external reviews)

Each answer is produced by the same code the web app runs (agent.ask + agent.voice.render), on the pre-built
catalog, and written as plain text plus the raw cited output (column = value [file p.N]). Nothing is edited by hand.
Each row is scored with the rule of its own test script, so the PASS column matches the test results.
"""
import ast
import json
import re
import subprocess
from datetime import datetime, timezone
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from agent.ask import ask, chat
from agent.memory import Session
from agent.voice import render
from tests.eval_director import ALLOWED as DIRECTOR_ALLOWED
from tests.eval_heldout import STATUS
from tests.eval_question_map import ALLOWED as MAP_ALLOWED, CASES

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "excel_output" / "question_answers.xlsx"
TESTS = ROOT / "tests"
PDF_SRC = ROOT / "research" / "tools" / "build_question_pdf.py"


def plain(md):
    """Rendered markdown -> readable cell text."""
    return re.sub(r"\*\*|(?<!\w)_(?=\S)|(?<=\S)_(?!\w)", "", md).strip()


def answer(turns):
    conv, _ = chat(turns)
    a = conv[-1][1]
    return a, plain(render(turns[-1], a))


def pdf_rows():
    tree = ast.parse(PDF_SRC.read_text())
    rows = {n.targets[0].id: ast.literal_eval(n.value) for n in tree.body
            if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", None) in ("PRODUCT", "BUSINESS")}
    return rows["PRODUCT"], rows["BUSINESS"]


def question_map():
    product, business = pdf_rows()
    out = []
    for r in product:
        qid, pdf_q, can = r[0], r[1], r[7]
        asked, fact = CASES[qid]
        turns = asked if isinstance(asked, list) else [asked]
        a, text = answer(turns)
        ok = a.status in MAP_ALLOWED[can] and fact.lower() in a.text.lower()
        out.append(["Product", qid, pdf_q, " → ".join(turns), can, f"status in {sorted(MAP_ALLOWED[can])}; contains '{fact}'",
                    a.status, "PASS" if ok else "FAIL", text, a.text])
    for r in business:
        qid, q, can = r[0], r[1], r[8]
        a = ask(q, Session())
        text = plain(render(q, a))
        ok = a.tools == [f"about:{qid}"] and a.status in DIRECTOR_ALLOWED[can]
        out.append(["Director / business", qid, q, q, can, f"answered by about:{qid}; status in {sorted(DIRECTOR_ALLOWED[can])}",
                    a.status, "PASS" if ok else "FAIL", text, a.text])
    return out


def heldout(file):
    out = []
    for it in json.loads((TESTS / file).read_text()):
        a, text = answer(it["turns"])
        low = a.text.lower()
        ok = (a.status in STATUS[it["expected"]] and all(m.lower() in low for m in it.get("must_contain", []))
              and not any(m.lower() in low for m in it.get("must_not_contain", [])))
        out.append([it["id"], it.get("category", ""), " → ".join(it["turns"]), it["expected"],
                    "; ".join(it.get("must_contain", [])), "; ".join(it.get("must_not_contain", [])), it.get("why", ""),
                    a.status, "PASS" if ok else "FAIL", text, a.text])
    return out


def review(file):
    """External review batches: checked on the rendered reply, as tests/test_api.py does."""
    out = []
    for c in json.loads((TESTS / file).read_text()):
        turns = c["history"] + [c["question"]]
        a, text = answer(turns)
        ok = all(m.replace("**", "") in text for m in c["must_contain"]) and \
            not any(m.replace("**", "") in text for m in c["must_not_contain"])
        out.append([c["case"], " → ".join(turns), "; ".join(c["must_contain"]), "; ".join(c["must_not_contain"]),
                    a.status, "PASS" if ok else "FAIL", text, a.text])
    return out


HEAD_FILL = PatternFill("solid", fgColor="1F2A1A")
PASS_FILL, FAIL_FILL = PatternFill("solid", fgColor="E3F4D7"), PatternFill("solid", fgColor="FBE0DD")


def sheet(wb, title, header, rows, widths):
    ws = wb.create_sheet(title)
    ws.append(header)
    for c in ws[1]:
        c.font, c.fill = Font(bold=True, color="FFFFFF"), HEAD_FILL
        c.alignment = Alignment(vertical="top", wrap_text=True)
    for r in rows:
        ws.append(r)
    grade = header.index("PASS / FAIL") + 1 if "PASS / FAIL" in header else None
    for row in ws.iter_rows(min_row=2):
        for c in row:
            c.alignment = Alignment(vertical="top", wrap_text=True)
        if grade:
            row[grade - 1].fill = PASS_FILL if row[grade - 1].value == "PASS" else FAIL_FILL
    for i, w in enumerate(widths, 1):
        ws.column_dimensions[get_column_letter(i)].width = w
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = ws.dimensions
    return ws


def main():
    started = datetime.now(timezone.utc)
    try:
        commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    except OSError:
        commit = ""
    qm = question_map()
    sets = [("Heldout_v1", "heldout_v1.json", "Held-out v1: 30 questions by an independent agent that never saw the code"),
            ("Heldout_v2", "heldout_v2.json", "Held-out v2: 40 questions by a second independent agent"),
            ("Heldout_Director", "heldout_director.json", "Held-out Director: 40 Director/business questions by an independent agent"),
            ("Rephrasings", "rephrase_set.json", "Rephrasings: 10 questions × 6 wordings by an independent agent")]
    held = [(t, f, d, heldout(f)) for t, f, d in sets]
    reviews = [("Review_batch_1", "review_batch1.json", "External review 1: the 5 priority failures plus 4 that already worked (and 3 variants)"),
               ("Review_batch_2", "review_batch2.json", "External review 2: 20 fresh customer questions, expected answers set from the catalog by the reviewer"),
               ("Review_batch_3", "review_batch3.json", "External review 3: the 5 cases named in the review (of its 16) plus 4 variants of the same rules"),
               ("Review_batch_4", "review_batch4.json", "External review 4: 12 fresh weight and PoE questions (expected answers by the reviewer) plus 3 variants"),
               ("Review_batch_5", "review_batch5.json", "External review 5: 15 fresh questions (interface counts, dimensions, PoE per port) plus 3 variants"),
               ("Review_batch_6", "review_batch6.json", "External review 6: 13 fresh questions (shared Ethernet/PoE ports, counts, shelf depth) plus 3 variants"),
               ("Review_batch_7", "review_batch7.json", "External review 7: 13 fresh questions (reserved/uplink ports, ports remaining, shipping cost) plus 3 variants"),
               ("Review_batch_8", "review_batch8.json", "External review 8: 12 fresh questions (ports reserved for expansion, production/EOL, supply ranges) plus 4 variants"),
               ("Review_batch_9", "review_batch9.json", "External review 9: the reserved-port decision under 8 paraphrases (it flipped on 'keep one unused for maintenance'), the 42 V GMSL selection, and a no-reservation control"),
               ("Review_batch_10", "review_batch10.json", "External review 10: a port already occupied, bulk pricing, and a 38 V GMSL shortlist (with page citations), plus 4 variants"),
               ("Review_batch_11", "review_batch11.json", "External review 11: Quote-ready only when the evidence answers the question (order pricing with GST, model speed), plus variants and controls")]
    revs = [(t, f, d, review(f)) for t, f, d in reviews]

    wb = Workbook()
    ws = wb.active
    ws.title = "README"
    lines = [
        ["NVIDIA Marketplace catalog assistant: questions and actual answers"],
        [f"Generated (UTC): {started:%Y-%m-%d %H:%M}" + (f" · code commit {commit}" if commit else "")],
        ["Every answer below was produced by the same code the web app runs (rule-based router agent/ask.py + "
         "presentation agent/voice.py) on excel_output/nvidia_marketplace_catalog.xlsx. No language model; nothing edited by hand."],
        ["'Answer' is what the user sees in the app. 'Raw cited output' is the same answer as catalog cells: "
         "column = value [datasheet file p.N]."],
        ["Status: answered · partial (some values not stated) · not_in_data (refused: not in the datasheets) · "
         "clarify (asks back) · out_of_scope."],
        ["PASS / FAIL uses each set's own test rule (tests/eval_*.py, tests/test_api.py). See 'How it is scored' per sheet."],
        ["Question_Map_104: the 104 questions of NVIDIA_Marketplace_Question_Map.pdf. Product questions are asked with a "
         "concrete product (the PDF says 'module X'); Director/business questions are asked in the PDF wording."],
        ["The synthetic sets are SEEN now: rules were fixed after their first run. First-run scores (the honest estimate "
         "for new wording) are on the Summary sheet."],
        ["Regenerate: python -m evaluation.export_answers"],
    ]
    for l in lines:
        ws.append(l)
    ws["A1"].font = Font(bold=True, size=14)
    ws.column_dimensions["A"].width = 140
    for row in ws.iter_rows():
        row[0].alignment = Alignment(wrap_text=True, vertical="top")

    first = {"Question_Map_104": "69/73 product (first run)", "Heldout_v1": "28/30 by behaviour (24/30 strict)",
             "Heldout_v2": "30/40", "Heldout_Director": "26/40", "Rephrasings": "41/60",
             "Review_batch_1": "6/20 on the reviewer's own batch (stress test)", "Review_batch_2": "7/20 before, 14/20 after the previous fixes",
             "Review_batch_3": "reviewer's 16 fresh questions: 9 pass, 6 partial, 1 fail (before these fixes)",
             "Review_batch_4": "reviewer's 12 fresh questions: 8 pass, 2 partial, 2 fail (before these fixes)",
             "Review_batch_5": "reviewer's 15 fresh questions: 8 pass, 3 partial, 4 fail (before these fixes)",
             "Review_batch_6": "reviewer's 13 fresh questions: 10 pass, 2 partial, 1 fail (before these fixes)",
             "Review_batch_7": "reviewer's 13 fresh questions: 9 pass, 3 partial, 1 fail (before these fixes)",
             "Review_batch_8": "reviewer's 12 fresh questions: 10 pass, 0 partial, 2 fail (before these fixes)",
             "Review_batch_9": "reviewer's 10 fresh questions: 9 pass, 1 fail (a paraphrase flipped the reserved-port decision); the paraphrase set was added after",
             "Review_batch_10": "persona review: Sales labelled a wrong occupied-port answer and a bulk-price answer quote-ready; Director showed a false EOL warning",
             "Review_batch_11": "persona review: Sales labelled a datasheet name (100 units incl. GST) and a TFLOPS figure (speech model in real time) quote-ready"}
    summary = [["Question_Map_104", "Question Map PDF: 73 product + 31 Director/business", len(qm),
                sum(r[7] == "PASS" for r in qm), first["Question_Map_104"]]]
    summary += [[t, d, len(rows), sum(r[8] == "PASS" for r in rows), first[t]] for t, f, d, rows in held]
    summary += [[t, d, len(rows), sum(r[5] == "PASS" for r in rows), first[t]] for t, f, d, rows in revs]
    total = sum(s[2] for s in summary)
    summary.append(["TOTAL", "", total, sum(s[3] for s in summary), ""])
    for s in summary:
        s.insert(4, f"{100 * s[3] / s[2]:.1f}%")
    sheet(wb, "Summary", ["Sheet", "What it is", "Questions", "Pass now", "Pass %", "First run (before fixes)"], summary,
          [20, 90, 11, 10, 9, 40])

    sheet(wb, "Question_Map_104", ["Type", "#", "Question (PDF wording)", "Asked as", "Can answer? (PDF)", "How it is scored",
                                   "Status", "PASS / FAIL", "Answer (as shown in the app)", "Raw cited output"],
          qm, [16, 6, 40, 45, 12, 34, 12, 10, 90, 70])
    for t, f, d, rows in held:
        sheet(wb, t, ["ID", "Category", "Question (turns →)", "Expected behaviour", "Must contain", "Must not contain",
                      "Why (from the set)", "Status", "PASS / FAIL", "Answer (as shown in the app)", "Raw cited output"],
              rows, [9, 14, 50, 14, 22, 22, 40, 12, 10, 90, 70])
    for t, f, d, rows in revs:
        sheet(wb, t, ["Case", "Question (turns →)", "Must contain", "Must not contain", "Status", "PASS / FAIL",
                      "Answer (as shown in the app)", "Raw cited output"],
              rows, [7, 55, 30, 30, 12, 10, 90, 70])
    OUT.parent.mkdir(exist_ok=True)
    wb.save(OUT)
    print(f"wrote {OUT.relative_to(ROOT)}")
    for s in summary:
        print(f"  {s[0]:<18} {s[3]:>4}/{s[2]:<4} {s[4]}")


if __name__ == "__main__":
    main()
