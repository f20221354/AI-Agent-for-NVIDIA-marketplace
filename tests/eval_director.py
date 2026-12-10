"""Director and business questions: questions about the assistant itself (A1-A31 in the Question Map).

Two sets, reported separately:
  map      - the 31 business questions in the Question Map PDF wording. SEEN: the rules were written with them
             in view, so this checks that each one reaches its own answer (tool about:A<n>) with the right status.
  heldout  - tests/heldout_director.json: 40 questions written by a separate agent that never saw the code,
             including 6 product questions that sound business-like and must NOT be answered as about-the-assistant.
             First (untuned) run: 26/40 (65%). Misses were unmatched wording ("babysitting", "land on my team's
             desk", "where does our data live"), 2 ordering bugs ("generic chatbot would get it wrong" went to the
             corrections answer) and 2 product-side gaps ("what does it go for" = price, "still a current product" =
             lifecycle). Fixed with general rules; the set is now SEEN. Honest estimate for new Director wording: ~65%.

Run:  python -m tests.eval_director      (writes research/director_eval.md)
"""
import ast
import json
from pathlib import Path

from agent.ask import ask, chat
from agent.memory import Session
from tests.eval_heldout import STATUS, run

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "research" / "director_eval.md"
HELDOUT = ROOT / "tests" / "heldout_director.json"
ALLOWED = {"Yes": {"answered"}, "Fixable": {"partial", "answered"}, "Gap": {"partial", "answered"}, "No": {"not_in_data"}}


def business_rows():
    tree = ast.parse((ROOT / "research" / "tools" / "build_question_pdf.py").read_text())
    node = next(n for n in tree.body if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", None) == "BUSINESS")
    return ast.literal_eval(node.value)


def run_map():
    out = []
    for r in business_rows():
        qid, q, can = r[0], r[1], r[8]
        a = ask(q, Session())
        ok = a.tools == [f"about:{qid}"] and a.status in ALLOWED[can]
        out.append((qid, q, can, a, ok))
    return out


def main():
    md = ["# Director and business questions\n", __doc__.split("\n\n")[1], ""]
    m = run_map()
    n = sum(x[4] for x in m)
    md += [f"\n## Question Map wording (seen): {n} of {len(m)}\n", "| # | Question | Can answer? | Agent | Routed to | OK |",
           "|---|---|---|---|---|---|"]
    md += [f"| {qid} | {q} | {can} | {a.status} | {', '.join(a.tools)} | {'✓' if ok else '✗'} |" for qid, q, can, a, ok in m]
    line = f"map {n}/{len(m)}"
    if HELDOUT.exists():
        rows = run(json.loads(HELDOUT.read_text()))
        h = sum(r[2] for r in rows)
        line += f"  heldout {h}/{len(rows)}"
        md += [f"\n## Held-out (independent agent): {h} of {len(rows)}\n", "| # | Topic | Asked | Expected | Agent | Routed to | OK |",
               "|---|---|---|---|---|---|---|"]
        for it, a, ok, ok_s, missing, wrong in rows:
            md.append(f"| {it['id']} | {it.get('category')} | {' → '.join(it['turns'])} | {it['expected']} | {a.status} | "
                      f"{', '.join(a.tools)} | {'✓' if ok else '✗ ' + ('; '.join(filter(None, ['' if ok_s else 'status', f'missing {missing}' if missing else '', f'said {wrong}' if wrong else ''])))} |")
            if not ok:
                print(f"  FAIL {it['id']} [{it.get('category')}: {it['expected']} -> {a.status} {a.tools}] missing={missing} :: {' → '.join(it['turns'])}")
    for qid, q, can, a, ok in m:
        if not ok:
            print(f"  map FAIL {qid} [{can} -> {a.status} {a.tools}] :: {q}")
    OUT.write_text("\n".join(md) + "\n", encoding="utf-8")
    print(line)


if __name__ == "__main__":
    main()
