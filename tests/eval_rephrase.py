"""Rephrasing robustness: 10 base questions x 6 rephrasings written by a separate agent that never saw the code.

A base question is "consistent" when every rephrasing gets the same correct facts. Reported per base and overall.
First (untuned) run: 41/60 (68%) with the strict check, 2 of 10 questions consistent (42/60 with the original loose check,
which missed a 4-camera answer that ignored "PoE"). Misses: product names written differently
("orin nx sixteen gig", "nx16", "orin nx with 16 gigs of memory"), comparison wording ("side-by-side", "torn
between"), missing synonyms ("beefiest", "least expensive", "migrate", "substitute", "mass", "TDP", "time savings")
and 2 bugs ("delivers" read as a delivery question; "grams" not linked to weight). Fixed with general rules
(normalising names and sizes, synonym lists); the set is now SEEN: 60/60, 10/10 consistent.
Run:  python -m tests.eval_rephrase      (writes research/rephrase_eval.md)
"""
import json
from collections import defaultdict
from pathlib import Path

from agent.voice import render
from tests.eval_heldout import run

ROOT = Path(__file__).resolve().parents[1]
SET = ROOT / "tests" / "rephrase_set.json"
OUT = ROOT / "research" / "rephrase_eval.md"


def main():
    items = json.loads(SET.read_text())
    rows = run(items)
    by = defaultdict(list)
    for r in rows:
        by[r[0]["category"]].append(r)
    total = sum(r[2] for r in rows)
    consistent = sum(all(r[2] for r in rs) for rs in by.values())
    md = [f"# Rephrasing robustness: {total} of {len(rows)} rephrasings answered correctly; "
          f"{consistent} of {len(by)} questions consistent across all rephrasings\n",
          "| Base | Passed | Failing rephrasings |", "|---|---|---|"]
    for base in sorted(by, key=lambda b: int(b[4:])):
        rs = by[base]
        md.append(f"| {base} | {sum(r[2] for r in rs)}/{len(rs)} | "
                  + "<br>".join(f"{r[0]['turns'][0]} → {r[1].status} {r[1].tools}" for r in rs if not r[2]) + " |")
    md.append("\n## Example: one base question, every wording, as shown in the app\n")
    for r in by["base1"]:
        md += [f"**Q: {r[0]['turns'][0]}**\n", render(r[0]["turns"][0], r[1]).split("\n\n**From")[0], ""]
    OUT.write_text("\n".join(md) + "\n", encoding="utf-8")
    for base in sorted(by, key=lambda b: int(b[4:])):
        rs = by[base]
        print(f"{base}: {sum(r[2] for r in rs)}/{len(rs)}")
        for it, a, ok, ok_s, missing, wrong in rs:
            if not ok:
                print(f"   FAIL {it['id']} [{a.status} {a.tools}] missing={missing} :: {it['turns'][0]}")
    print(f"TOTAL {total}/{len(rows)}  consistent {consistent}/{len(by)}")


if __name__ == "__main__":
    main()
