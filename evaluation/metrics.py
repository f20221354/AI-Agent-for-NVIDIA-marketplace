"""All metrics for the pipeline and the agent, in one place.

Run:  python -m evaluation.metrics      (writes research/metrics.json and research/metrics.md)

Groups
  pipeline   - extraction accuracy (independent pdftotext check), run time, coverage, value sources
  retrieval  - product-set precision/recall/F1 against gold sets computed independently with pandas,
               Hit@1 / MRR for ranking questions, product-name resolution accuracy
  answers    - accuracy per test set (first untuned run vs now), refusal behaviour, clarifications
  grounding  - every "column = value [file p.N]" citation in every answer, checked against the PDF page
  latency    - time per question across every set

Honesty rule: sets the router was tuned on are labelled "seen". Only first runs on held-out sets
estimate performance on new wording; those numbers are recorded in FIRST_RUNS.
"""
import json
import re
import shutil
import statistics
import subprocess
import time
from collections import Counter
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
CATALOG = ROOT / "excel_output" / "nvidia_marketplace_catalog.xlsx"
DATASHEETS = ROOT / "datasheets"
OUT_JSON, OUT_MD = ROOT / "research" / "metrics.json", ROOT / "research" / "metrics.md"

# First runs before any tuning: the honest estimate for unseen wording (see README).
FIRST_RUNS = [
    {"set": "Question map (73, written by me)", "first_run": "69/73", "first_pct": 94.5, "note": "developer-written: optimistic"},
    {"set": "Held-out v1 (30, independent agent)", "first_run": "28/30 by behaviour (24/30 strict)", "first_pct": 93.3,
     "note": "4 strict misses were wording of the check"},
    {"set": "Held-out v2 (40, independent agent)", "first_run": "30/40", "first_pct": 75.0, "note": "best estimate for new wording"},
    {"set": "Business map (31 Director/business questions, written by me)", "first_run": "31/31", "first_pct": 100.0,
     "note": "rules written with these in view: optimistic"},
    {"set": "Held-out Director (40, independent agent)", "first_run": "26/40", "first_pct": 65.0,
     "note": "best estimate for new Director/business wording"},
    {"set": "Rephrasing (60 = 10 questions x 6 wordings, independent agent)", "first_run": "41/60 (strict), 2/10 consistent",
     "first_pct": 68.3, "note": "same question, different words: robustness of the rule-based router"},
]


# ------------------------------------------------------------------ retrieval gold (independent of agent code)
def gold_sets(df):
    box = df["category"] == "Partner System"
    mod = df["category"] == "Module"
    n = lambda c: pd.to_numeric(df[c], errors="coerce")
    s = lambda c: df[c].fillna("").astype(str).str.lower()
    names = lambda mask: set(df.loc[mask.fillna(False), "display_name"])
    return [
        ("Which boxes work at -20 °C?", names(box & (n("operating_temp_min_c") <= -20))),
        ("Which boxes are fanless?", names(box & (s("cooling") == "fanless"))),
        ("Which boxes have 5G?", names(box & s("cellular").str.contains("5g"))),
        ("Give me a box with at least 4 cameras", names(box & (n("camera_inputs_total") >= 4))),
        ("Give me a box with at least 4 cameras that is still active",
         names(box & (n("camera_inputs_total") >= 4) & (df["lifecycle_status"] == "Active"))),
        ("Which box can run off a 48V battery?", names(box & (n("input_voltage_min_v") <= 48) & (n("input_voltage_max_v") >= 48))),
        ("need din rail mounting and 24V DC in",
         names(box & s("mounting").str.contains("din") & (n("input_voltage_min_v") <= 24) & (n("input_voltage_max_v") >= 24))),
        ("Which modules run under 15 W?", names(mod & (n("power_max_w") <= 15))),
        ("Which modules have more than 100 TOPS?", names(mod & (n("ai_tops") > 100))),
        ("Which boxes are railway certified?", names(box & s("certifications").str.contains("50155"))),
        ("Which box takes GMSL cameras?", names(box & (n("gmsl_camera_inputs") > 0))),
        ("Which boxes have CAN bus?", names(box & (df["has_can"] == True))),  # noqa: E712
        ("I need a fanless box that runs at -20 °C, has 5G, takes at least 2 cameras and runs on 24 V.",
         names(box & (s("cooling") == "fanless") & (n("operating_temp_min_c") <= -20) & s("cellular").str.contains("5g")
               & (n("camera_inputs_total") >= 2) & (n("input_voltage_min_v") <= 24) & (n("input_voltage_max_v") >= 24))),
        ("Which boxes need 4 PoE cameras?", names(box & (n("poe_ports") >= 4))),
    ]


def gold_rankings(df):
    """(question, set of acceptable top answers: ties all count)."""
    box, mod = df["category"] == "Partner System", df["category"] == "Module"

    def top(mask, col, highest):
        v = pd.to_numeric(df.loc[mask, col], errors="coerce").dropna()
        best = v.max() if highest else v.min()
        return set(df.loc[v[v == best].index, "display_name"])
    eff = (pd.to_numeric(df["ai_tops"], errors="coerce") / pd.to_numeric(df["power_max_w"], errors="coerce"))[mod]
    return [
        ("which one is the lightest box?", top(box, "weight_g", False)),
        ("which box has the most cameras?", top(box, "camera_inputs_total", True)),
        ("what is the fastest module?", top(mod, "ai_tops", True)),
        ("which module has the most memory?", top(mod, "memory_gb", True)),
        ("which box has the coldest temperature rating?", top(box, "operating_temp_min_c", False)),
        ("Which module has the best AI performance per watt?", set(df.loc[[eff.idxmax()], "display_name"])),
        ("rank the agx orin modules by TOPS", {"NVIDIA Jetson AGX Orin 64GB"}),
    ]


ENTITIES = [  # (how a customer writes it, expected product or "clarify")
    ("agx orin 64", "NVIDIA Jetson AGX Orin 64GB"), ("AGX Orin 32GB", "NVIDIA Jetson AGX Orin 32GB"),
    ("agx orin industrial", "NVIDIA Jetson AGX Orin Industrial"), ("orin nx 16gb", "NVIDIA Jetson Orin NX 16GB"),
    ("orin nano 8gb", "NVIDIA Jetson Orin NX 16GB".replace("NX 16GB", "Nano 8GB")), ("xavier nx 16", "NVIDIA Jetson Xavier NX 16GB"),
    ("agx xavier", "NVIDIA Jetson AGX Xavier 32GB"), ("jetson nano", "NVIDIA Jetson Nano"), ("tx2", "NVIDIA Jetson TX2"),
    ("t4000", "NVIDIA Jetson T4000"), ("agx thor", "NVIDIA Jetson AGX Thor T5000"), ("igx t5000", "NVIDIA IGX T5000"),
    ("igx orin 700", "NVIDIA IGX Orin 700"), ("igx thor dev kit", "NVIDIA IGX Thor Developer Kit Mini"),
    ("orin nano super developer kit", "NVIDIA Jetson Orin Nano Super Developer Kit"),
    ("orin nano super devkit", "NVIDIA Jetson Orin Nano Super Developer Kit"),
    ("the vecow box", "Vecow EAC-2100"), ("vecow eac2100", "Vecow EAC-2100"), ("aetina mn33", "Aetina AIB-MN33-S1"),
    ("nru-120s", "Neousys NRU-120S"), ("seeed recomputer", "Seeed Studio reComputer Industrial J2012"),
    ("j2012", "Seeed Studio reComputer Industrial J2012"), ("ai blox", "AI Blox Blox - MX1010-1"),
    ("t5000", "clarify"), ("agx orin", "clarify"), ("igx", "clarify"), ("orin nx", "clarify"), ("xavier nx", "clarify"),
]


# ------------------------------------------------------------------ helpers
def prf(pred, gold):
    tp = len(pred & gold)
    p = tp / len(pred) if pred else (1.0 if not gold else 0.0)
    r = tp / len(gold) if gold else (1.0 if not pred else 0.0)
    f = 2 * p * r / (p + r) if p + r else 0.0
    return p, r, f


def pct(a, b):
    return round(100 * a / b, 1) if b else None


def norm(t):
    return str(t).strip(",.;:()[]'\"").lower()


class PageText:
    def __init__(self):
        self.ok = shutil.which("pdftotext") is not None
        self.cache = {}

    def words(self, file, page, loose=False):
        """Word counts on a page. loose=True drops punctuation around words ('safety,' -> 'safety')."""
        key = (file, page, loose)
        if key not in self.cache:
            out = subprocess.run(["pdftotext", "-f", str(page), "-l", str(page), "-layout", str(DATASHEETS / file), "-"],
                                 capture_output=True, text=True).stdout
            toks = out.split()
            self.cache[key] = " ".join(norm(t) for t in toks) if loose else Counter(toks)
        return self.cache[key]


CITE = re.compile(r"\b([a-z][a-z0-9_]+) ?= ?([^\[;\n]+?) \[([\w.-]+\.pdf) p\.(\d+)\]")


# ------------------------------------------------------------------ main
def compute(log=print):
    import agent.ask as agent
    from agent.memory import Session
    from ingest.__main__ import run as run_pipeline
    from tests import eval_director, eval_heldout, eval_question_map

    agent.use_catalog(CATALOG)
    df = pd.read_excel(CATALOG, sheet_name="Catalog")
    sources = pd.read_excel(CATALOG, sheet_name="Catalog_Sources")
    long = pd.read_excel(CATALOG, sheet_name="Specs_Long")
    pages = PageText()
    timings, all_answers = [], []

    def ask_turns(turns):
        s = Session()
        a = None
        for t in turns:
            t0 = time.perf_counter()
            a = agent.ask(t, s)
            timings.append((time.perf_counter() - t0) * 1000)
            s.remember(t, a)
            all_answers.append(a.text)
        return a

    m = {"generated": time.strftime("%Y-%m-%d %H:%M")}

    # ---- pipeline
    log("pipeline …")
    tmp = ROOT / "excel_output" / ".metrics_run.xlsx"
    t0 = time.perf_counter()
    res = run_pipeline(DATASHEETS, tmp, log=lambda *_: None)
    run_s = time.perf_counter() - t0
    tmp.unlink(missing_ok=True)
    Path(res["log_file"]).unlink(missing_ok=True)          # the throwaway run's log, not a deliverable
    table = long[long["section"] == "table"]
    verified = mismatched = 0
    if pages.ok:
        for _, r in table.iterrows():
            w = pages.words(r["source_file"], int(r["page"]))
            ok = all(w[t] >= n for t, n in Counter(str(r["raw_value"]).split()).items())
            verified += ok
            mismatched += not ok
    src_kind = Counter()
    for col in sources.columns:
        for v in sources[col].dropna().astype(str):
            src_kind["table" if v.endswith("table") else "description" if v.endswith("description")
                     else "derived" if v.startswith("derived") else "title/other"] += 1
    spec_cols = [c for c in df.columns if c not in ("product_name", "display_name", "description", "source_file")]
    filled = df[spec_cols].notna().sum().sum()
    m["pipeline"] = {
        "pdfs": len(res["raws"]), "products": res["summary"]["products"], "columns": res["summary"]["columns"],
        "spec_rows_extracted": sum(len(r.rows) for r in res["raws"]), "values_with_page": int(len(long)),
        "run_seconds": round(run_s, 2),
        "extraction_check": {"checked": verified + mismatched, "match": verified, "mismatch": mismatched,
                             "accuracy_pct": pct(verified, verified + mismatched),
                             "method": "every table value's words found on the cited page by pdftotext"} if pages.ok
        else {"skipped": "pdftotext not installed"},
        "field_fill_rate_pct": pct(int(filled), len(df) * len(spec_cols)),
        "value_sources": dict(src_kind),
        "data_quality": res["summary"]["issues"],
        "least_filled_columns": {c: int(v) for c, v in df[spec_cols].notna().sum().sort_values().head(8).items()},
    }

    # ---- retrieval: product sets
    log("retrieval …")
    rows = []
    for q, gold in gold_sets(df):
        a = ask_turns([q])
        pred = set(a.shortlist or [])
        p, r, f = prf(pred, gold)
        rows.append({"question": q, "gold": sorted(gold), "returned": sorted(pred), "precision": round(p, 3),
                     "recall": round(r, 3), "f1": round(f, 3), "exact": pred == gold})
    m["retrieval_sets"] = {
        "queries": len(rows),
        "macro_precision": round(statistics.mean(x["precision"] for x in rows), 3),
        "macro_recall": round(statistics.mean(x["recall"] for x in rows), 3),
        "macro_f1": round(statistics.mean(x["f1"] for x in rows), 3),
        "exact_match_pct": pct(sum(x["exact"] for x in rows), len(rows)),
        "gold_method": "pandas filters on the Excel file, written separately from the agent; empty cell = not a match",
        "rows": rows,
    }

    # ---- retrieval: rankings
    rk = []
    for q, ok_top in gold_rankings(df):
        a = ask_turns([q])
        ranked = list(a.shortlist or [])
        rank = next((i + 1 for i, n in enumerate(ranked) if n in ok_top), None)
        rk.append({"question": q, "acceptable_top": sorted(ok_top), "returned_top3": ranked[:3], "rank_of_correct": rank})
    m["retrieval_rankings"] = {
        "queries": len(rk), "hit_at_1_pct": pct(sum(x["rank_of_correct"] == 1 for x in rk), len(rk)),
        "mrr": round(statistics.mean(1 / x["rank_of_correct"] if x["rank_of_correct"] else 0 for x in rk), 3), "rows": rk}

    # ---- retrieval: product-name resolution
    ent = []
    for text, expected in ENTITIES:
        names, family, _ = agent.find_products(text.lower())
        got = "clarify" if family and not names else (names[0] if len(names) == 1 else names or None)
        ent.append({"text": text, "expected": expected, "got": got, "ok": got == expected})
    m["entity_resolution"] = {"cases": len(ent), "accuracy_pct": pct(sum(e["ok"] for e in ent), len(ent)),
                              "misses": [e for e in ent if not e["ok"]]}

    # ---- answer evaluation per set (current, all seen) + behaviour metrics
    log("answer sets …")
    sets = {}
    product, _ = eval_question_map.load_rows()
    qm = []
    for row in product:
        asked, expect = eval_question_map.CASES[row[0]]
        a = ask_turns(asked if isinstance(asked, list) else [asked])
        qm.append({"expected": {"Yes": "answer", "Fixable": "answer", "Gap": "answer", "No": "not_stated"}[row[7]],
                   "label": row[7], "status": a.status,
                   "ok": a.status in eval_question_map.ALLOWED[row[7]] and expect.lower() in a.text.lower()})
    sets["question_map"] = qm
    sets["business_map"] = [{"expected": "not_stated" if can == "No" else "answer", "label": can, "status": a.status, "ok": ok,
                             "id": qid, "asked": q} for qid, q, can, a, ok in eval_director.run_map()]
    for name, items in (("probes", eval_heldout.PROBES),
                        ("heldout_v1", json.loads((ROOT / "tests" / "heldout_v1.json").read_text())),
                        ("heldout_v2", json.loads((ROOT / "tests" / "heldout_v2.json").read_text())),
                        ("heldout_director", json.loads((ROOT / "tests" / "heldout_director.json").read_text())),
                        ("rephrase", json.loads((ROOT / "tests" / "rephrase_set.json").read_text()))):
        out = []
        for it in items:
            a = ask_turns(it["turns"])
            text = a.text.lower()
            ok = (a.status in eval_heldout.STATUS[it["expected"]]
                  and all(x.lower() in text for x in it.get("must_contain", []))
                  and not any(x.lower() in text for x in it.get("must_not_contain", [])))
            out.append({"expected": it["expected"], "category": it.get("category", "probe"), "status": a.status, "ok": ok,
                        "id": it.get("id"), "asked": " → ".join(it["turns"])})
        sets[name] = out
    m["answer_sets"] = {k: {"passed": sum(x["ok"] for x in v), "total": len(v), "pct": pct(sum(x["ok"] for x in v), len(v)),
                            "seen": True} for k, v in sets.items()}
    m["first_runs"] = FIRST_RUNS

    every = [x for v in sets.values() for x in v]
    should_refuse = [x for x in every if x["expected"] in ("not_stated", "out_of_scope")]
    refused = [x for x in every if x["status"] == "not_in_data"]
    m["behaviour"] = {
        "questions": len(every),
        "refusal_recall_pct": pct(sum(x["status"] in ("not_in_data", "partial", "out_of_scope") for x in should_refuse),
                                  len(should_refuse)),
        "refusal_precision_pct": pct(sum(x["expected"] == "not_stated" or x.get("label") in ("Gap", "No") for x in refused),
                                     len(refused)),
        "answered_when_should_refuse": sum(x["status"] == "answered" for x in should_refuse),
        "clarification_requests": sum(x["status"] == "clarify" for x in every),
        "clarify_correct_pct": pct(sum(x["status"] == "clarify" for x in every if x["expected"] == "clarify"),
                                   sum(x["expected"] == "clarify" for x in every)),
        "status_mix": dict(Counter(x["status"] for x in every)),
        "should_refuse_but_did_not": [x for x in should_refuse if x["status"] not in ("not_in_data", "partial", "out_of_scope")],
    }

    # ---- grounding: citations in every answer produced above
    log("grounding …")
    checked = ok_page = ok_text = 0
    bad = []
    for text in all_answers:
        for col, val, file, page in CITE.findall(text):
            checked += 1
            rows_ = long[(long["source_file"] == file) & (long["column"] == col)]
            on_page = rows_[rows_["page"] == int(page)]
            ok_page += not on_page.empty
            if pages.ok and not on_page.empty:
                text = pages.words(file, int(page), loose=True)     # whole page, punctuation-trimmed, lower case
                good = any(all(norm(x) in text for x in str(rv).split()) for rv in on_page["raw_value"])
                ok_text += good
                if not good:
                    bad.append(f"{col}={val} [{file} p.{page}]")
            elif on_page.empty:
                bad.append(f"{col}={val} [{file} p.{page}] (page not in Specs_Long)")
    m["grounding"] = {"citations_checked": checked, "page_matches_catalog_pct": pct(ok_page, checked),
                      "value_found_on_pdf_page_pct": pct(ok_text, checked) if pages.ok else None,
                      "failures": bad[:20]}

    # ---- latency
    m["latency_ms"] = {"questions": len(timings), "p50": round(statistics.median(timings), 1),
                       "p95": round(sorted(timings)[int(0.95 * (len(timings) - 1))], 1), "max": round(max(timings), 1)}
    return m


def to_markdown(m):
    p, rs, rr, er, b, g, lat = (m["pipeline"], m["retrieval_sets"], m["retrieval_rankings"], m["entity_resolution"],
                                m["behaviour"], m["grounding"], m["latency_ms"])
    ex = p["extraction_check"]
    md = [f"# Metrics\n\nGenerated {m['generated']} by `python -m evaluation.metrics`.\n",
          "## Headline\n", "| Metric | Value |", "|---|---|",
          f"| Extraction accuracy (table values on the cited PDF page) | {ex.get('accuracy_pct')}% ({ex.get('match')}/{ex.get('checked')}) |",
          f"| Citation accuracy in answers (value on cited page) | {g['value_found_on_pdf_page_pct']}% of {g['citations_checked']} citations |",
          f"| Retrieval F1 (product sets, {rs['queries']} queries, developer-phrased) | {rs['macro_f1']} (P {rs['macro_precision']}, R {rs['macro_recall']}) |",
          f"| Ranking Hit@1 / MRR ({rr['queries']} queries, developer-phrased) | {rr['hit_at_1_pct']}% / {rr['mrr']} |",
          f"| Product-name resolution (developer-written variants) | {er['accuracy_pct']}% of {er['cases']} |",
          f"| Answered when it should have refused | {b['answered_when_should_refuse']} |",
          f"| **Accuracy on unseen wording (first run, held-out v2)** | **75%** |",
          f"| Latency p50 / p95 (rule-based router; an LLM step adds seconds) | {lat['p50']} / {lat['p95']} ms |",
          "\n**How to read this.** Extraction and citation accuracy are checked against the PDFs by an independent reader, "
          "so they hold for these 20 datasheets. Retrieval scores use gold sets computed separately with pandas, but the "
          "questions were phrased by the developer: they show the data layer returns the right products once a question is "
          "understood, not how well new wording is understood. For that, use the first-run held-out score (75%).",
          "\n## Answer accuracy: first run vs now\n", "| Set | First run (untuned) | Now (seen) |", "|---|---|---|"]
    now = m["answer_sets"]
    key = {"Question map": "question_map", "Held-out v1": "heldout_v1", "Held-out v2": "heldout_v2",
           "Business map": "business_map", "Held-out Director": "heldout_director", "Rephrasing": "rephrase"}
    for fr in m["first_runs"]:
        k = next(v for n, v in key.items() if fr["set"].startswith(n))
        md.append(f"| {fr['set']} | {fr['first_run']} | {now[k]['passed']}/{now[k]['total']} |")
    md += ["\nOnly first runs estimate new wording. 'Now' is after fixes made with those questions in view.\n",
           "## Retrieval: product sets\n", "| Question | Gold | Returned | P | R | F1 |", "|---|---|---|---|---|---|"]
    md += [f"| {x['question']} | {len(x['gold'])} | {len(x['returned'])} | {x['precision']} | {x['recall']} | {x['f1']} |"
           for x in rs["rows"]]
    md += ["\n## Retrieval: rankings\n", "| Question | Correct top | Rank |", "|---|---|---|"]
    md += [f"| {x['question']} | {', '.join(x['acceptable_top'])} | {x['rank_of_correct']} |" for x in rr["rows"]]
    md += ["\n## Product-name resolution misses\n"] + ([f"- '{e['text']}': expected {e['expected']}, got {e['got']}"
                                                        for e in er["misses"]] or ["None."])
    md += ["\n## Behaviour\n", f"```\n{json.dumps(b, indent=2)}\n```",
           "\n## Pipeline\n", f"```\n{json.dumps(p, indent=2)}\n```",
           "\n## Grounding failures\n"] + ([f"- {x}" for x in g["failures"]] or ["None."])
    return "\n".join(md) + "\n"


if __name__ == "__main__":
    m = compute()
    OUT_JSON.write_text(json.dumps(m, indent=2, default=str))
    OUT_MD.write_text(to_markdown(m))
    print(json.dumps({k: m[k] for k in ("retrieval_sets", "retrieval_rankings", "entity_resolution", "behaviour",
                                         "grounding", "latency_ms")}, default=str, indent=1)[:4000])
