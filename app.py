"""NVIDIA Marketplace catalog app: PDFs in -> Excel out, then ask the catalog.

Run:  streamlit run app.py

A thin wrapper. All logic lives in the pipeline (`ingest.run`, the same code as
`python -m ingest`) and the agent (`agent.ask`). No AI model is used anywhere.
"""
import tempfile
from pathlib import Path

import pandas as pd
import streamlit as st

import json

import hashlib

import agent.ask as agent
from agent.memory import Session
from agent.voice import render
from ingest.__main__ import run as run_pipeline

ROOT = Path(__file__).resolve().parent
# Short fingerprint of the code this process loaded: if it differs from a teammate's, someone is on a stale server.
BUILD = hashlib.sha1(b"".join(p.read_bytes() for p in sorted([*ROOT.glob("agent/*.py"), *ROOT.glob("ingest/*.py"),
                                                              ROOT / "app.py"]))).hexdigest()[:7]
SAMPLES = ROOT / "datasheets"
DEFAULT_CATALOG = ROOT / "output" / "nvidia_marketplace_catalog.xlsx"
KEY_COLUMNS = ["display_name", "category", "ai_tops", "ai_tops_super", "memory_gb", "power_min_w", "power_max_w",
               "operating_temp_min_c", "operating_temp_max_c", "camera_inputs_total", "cellular", "weight_g",
               "lifecycle_status", "source_file"]
EXAMPLES = [
    "What is the maximum temperature for the Jetson AGX Orin Industrial, and where does it say so?",
    "Compare the Orin Nano 8GB with the Orin NX 16GB",
    "I need a fanless box that runs at -20 °C, has 5G, takes at least 2 cameras and runs on 24 V.",
    "I'm building a warehouse robot with 4 cameras — what should I use?",
    "How many cameras can the Jetson Orin NX 16GB module support?",
    "The T4000 says over 4x AGX Orin. Is that right?",
    "What is TOPS, and why does operating temperature matter?",
    "Glossary: which terms can you explain?",
    "What is the difference between GMSL and MIPI cameras?",
    "How did you measure accuracy, and how does it do on questions it has never seen?",
    "Which questions will still come to my team?",
    "What does a pilot look like, and what do you need from us?",
]
STATUS_LABEL = {"answered": "✅ Answered from the catalog", "partial": "🟡 Partly answered: some values not stated",
                "not_in_data": "⛔ Not stated in the datasheets", "clarify": "❓ Needs a clarification",
                "out_of_scope": "🚫 Outside the catalog", "unrouted": "❔ Not understood"}

st.set_page_config(page_title="NVIDIA Marketplace catalog", page_icon="📘", layout="wide")
ss = st.session_state
ss.setdefault("catalog_path", str(DEFAULT_CATALOG))
ss.setdefault("catalog_label", "20 sample datasheets (pre-built)")
ss.setdefault("built", None)
ss.setdefault("chat", [])
ss.setdefault("session", Session())
ss.setdefault("workdir", tempfile.mkdtemp(prefix="catalog_app_"))

st.title("NVIDIA Marketplace product catalog")
st.caption("Datasheet PDFs → one cited Excel catalog → answers with the page for every number. "
           "Rule-based pipeline and agent: no AI model and no outside service is called. "
           f"Build {BUILD}.")

tab_ingest, tab_ask, tab_metrics = st.tabs(["1 · Ingest PDFs → Excel", "2 · Ask the catalog", "3 · Metrics"])

# ---------------------------------------------------------------- tab 1: ingest
with tab_ingest:
    left, right = st.columns([2, 1])
    with left:
        uploads = st.file_uploader("Datasheet PDFs", type="pdf", accept_multiple_files=True,
                                   help="The parser expects the 3-column 'Spec type | Attribute | Value' layout.")
    with right:
        st.write("")
        use_samples = st.button(f"Use the {len(list(SAMPLES.glob('*.pdf')))} sample datasheets", width="stretch")
        go = st.button("Build catalog from uploads", type="primary", disabled=not uploads, width="stretch")

    if use_samples or go:
        run_dir = Path(tempfile.mkdtemp(dir=ss.workdir))
        in_dir = SAMPLES
        if go:
            in_dir = run_dir / "pdfs"
            in_dir.mkdir()
            for f in uploads:
                (in_dir / Path(f.name).name).write_bytes(f.getvalue())
        out = run_dir / "nvidia_marketplace_catalog.xlsx"
        log = []
        with st.status("Running the pipeline…", expanded=True) as box:
            try:
                result = run_pipeline(in_dir, out, log=lambda m: (log.append(m), st.write(m)))
                box.update(label="Catalog built", state="complete", expanded=False)
                ss.built = {"path": str(out), "result": result, "log": log,
                            "label": "uploaded PDFs" if go else "20 sample datasheets"}
                ss.catalog_path, ss.catalog_label = str(out), ss.built["label"]
                ss.chat, ss.session = [], Session()
            except Exception as e:      # show the pipeline's own message, never a broken file
                box.update(label="Pipeline failed", state="error")
                st.error(f"{type(e).__name__}: {e}")

    b = ss.built
    if b:
        res, summary = b["result"], b["result"]["summary"]
        raws, products, issues = res["raws"], res["products"], res["issues"]
        sev = summary["issues"]
        c = st.columns(5)
        c[0].metric("PDFs read", len(raws))
        c[1].metric("Products", summary["products"])
        c[2].metric("Spec rows extracted", sum(len(r.rows) for r in raws))
        c[3].metric("Columns", summary["columns"])
        c[4].metric("Findings (err / warn / info)", f"{sev.get('error', 0)} / {sev.get('warning', 0)} / {sev.get('info', 0)}")

        with open(b["path"], "rb") as fh:
            st.download_button("⬇ Download Excel catalog", fh.read(), file_name="nvidia_marketplace_catalog.xlsx",
                               mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", type="primary")

        st.subheader("Per file")
        files = pd.DataFrame([{"file": r.file, "pages": r.page_count, "title": r.title, "spec rows": len(r.rows),
                               "status": "⚠ " + "; ".join(r.warnings) if r.warnings else "✓ read"} for r in raws])
        st.dataframe(files, hide_index=True, width="stretch")
        bad = [r.file for r in raws if any("layout not recognised" in w for w in r.warnings)]
        if bad:
            st.warning(f"{len(bad)} file(s) are not in the supported datasheet layout and produced no specs: "
                       f"{', '.join(bad)}. See the README section 'What breaks with other layouts'.")

        st.subheader("Catalog (key columns; the Excel file has all of them)")
        cat = pd.DataFrame([p.values for p in products])
        view = cat[[k for k in KEY_COLUMNS if k in cat.columns]].astype(object)
        view = view.map(lambda x: "—" if x is None or x != x else int(x) if isinstance(x, float) and x.is_integer() else x)
        st.dataframe(view, hide_index=True, width="stretch")

        st.subheader("Data quality")
        dq = pd.DataFrame([i.__dict__ for i in issues])
        if not dq.empty:
            pick = st.multiselect("Severity", ["error", "warning", "info"], default=["error", "warning"])
            st.dataframe(dq[dq["severity"].isin(pick)], hide_index=True, width="stretch")
    else:
        st.info("Upload datasheet PDFs, or use the 20 samples, to build the catalog. "
                "The Ask tab already works on the pre-built catalog.")

# ---------------------------------------------------------------- tab 2: ask
with tab_ask:
    top = st.columns([3, 1])
    top[0].caption(f"Answering from: **{ss.catalog_label}** · every value comes with its datasheet and page · "
                   f"memory: {ss.session.summary()}")
    if top[1].button("New conversation", width="stretch"):
        ss.chat, ss.session = [], Session()
        st.rerun()

    if not ss.chat:
        st.write("Try one:")
        cols = st.columns(3)
        for i, ex in enumerate(EXAMPLES):
            if cols[i % 3].button(ex, key=f"ex{i}", width="stretch"):
                ss.pending = ex
                st.rerun()

    for msg in ss.chat:
        role, text, meta = msg[:3]
        with st.chat_message(role):
            if meta:
                st.caption(meta)
            st.markdown(text)
            if len(msg) > 3 and msg[3]:
                with st.expander("Raw catalog output (column = value [file page], as the tests check it)"):
                    st.code(msg[3], language=None, wrap_lines=True)

    question = st.chat_input("Ask about a product, compare, or describe what you need…") or ss.pop("pending", None)
    if question:
        a = agent.ask_with(ss.catalog_path, question, ss.session)   # this visitor's catalog, under a lock
        ss.session.remember(question, a)
        ss.chat.append(("user", question, None))
        # bullets stay a list; any other line becomes its own paragraph (so it doesn't join the last bullet)
        shown = render(question, a)        # direct answer first, then the evidence in plain words
        body = "\n".join(l if l.lstrip().startswith(("- ", "1.", "2.", "3.", "4.", "5.", "6.", "7.", "8.", "9.")) else f"\n{l}\n"
                         for l in shown.splitlines())
        raw = a.text if shown != a.text else None
        ss.chat.append(("assistant", body, f"{STATUS_LABEL.get(a.status, a.status)} · tools: {', '.join(a.tools) or '-'}", raw))
        st.rerun()

# ---------------------------------------------------------------- tab 3: metrics
METRICS = ROOT / "research" / "metrics.json"
with tab_metrics:
    head = st.columns([3, 1])
    head[0].caption("Measured on the 20 sample datasheets by `python -m evaluation.metrics` "
                    "(full report: research/metrics.md).")
    if head[1].button("Recompute metrics", width="stretch"):
        from evaluation.metrics import OUT_MD, compute, to_markdown
        with st.spinner("Running the pipeline, every test set and the citation check…"):
            with agent.LOCK:                   # compute() switches the shared agent to the sample catalog
                m = compute(log=lambda *_: None)
                agent.use_catalog(None)
            METRICS.write_text(json.dumps(m, indent=2, default=str))
            OUT_MD.write_text(to_markdown(m))
        st.rerun()

    if not METRICS.exists():
        st.info("No metrics yet. Click 'Recompute metrics'.")
    else:
        m = json.loads(METRICS.read_text())
        p, g, rs, rr, er, b, lat = (m["pipeline"], m["grounding"], m["retrieval_sets"], m["retrieval_rankings"],
                                    m["entity_resolution"], m["behaviour"], m["latency_ms"])
        ex = p["extraction_check"]
        st.caption(f"Last computed {m['generated']}")

        st.subheader("Trust: are the numbers right?")
        c = st.columns(4)
        c[0].metric("Extraction accuracy", f"{ex.get('accuracy_pct')}%", f"{ex.get('match')}/{ex.get('checked')} table values",
                    delta_color="off", delta_arrow="off", help=ex.get("method"))
        c[1].metric("Citation accuracy in answers", f"{g['value_found_on_pdf_page_pct']}%",
                    f"{g['citations_checked']} citations checked", delta_color="off", delta_arrow="off",
                    help="Each 'column = value [file p.N]' in every answer, found on that PDF page by pdftotext.")
        c[2].metric("Answered when it should refuse", b["answered_when_should_refuse"],
                    f"refusal recall {b['refusal_recall_pct']}%", delta_color="off", delta_arrow="off",
                    help="Questions whose answer is not in the datasheets (or out of scope) that got a confident answer.")
        c[3].metric("Data-quality findings", sum(p["data_quality"].values()),
                    " / ".join(f"{v} {k}" for k, v in p["data_quality"].items()), delta_color="off", delta_arrow="off")

        st.subheader("Understanding questions")
        c = st.columns(4)
        v2 = next(f for f in m["first_runs"] if "v2" in f["set"])
        c[0].metric("Unseen wording (first run)", f"{v2['first_pct']:.0f}%", "held-out v2, 40 questions", delta_color="off", delta_arrow="off",
                    help="The honest estimate for new phrasing: an independent agent wrote these before any tuning.")
        c[1].metric("Retrieval F1", rs["macro_f1"], f"P {rs['macro_precision']} · R {rs['macro_recall']}", delta_color="off", delta_arrow="off",
                    help=rs["gold_method"] + ". Questions phrased by the developer.")
        c[2].metric("Ranking Hit@1 / MRR", f"{rr['hit_at_1_pct']:.0f}% / {rr['mrr']}", f"{rr['queries']} questions",
                    delta_color="off", delta_arrow="off", help="Ties count as correct. Developer-phrased.")
        c[3].metric("Product-name resolution", f"{er['accuracy_pct']}%", f"{er['cases']} name variants", delta_color="off", delta_arrow="off")
        st.warning("Retrieval, ranking and name-resolution questions were phrased by the developer, so they show the data "
                   "layer returns the right products once a question is understood. How well **new** wording is understood "
                   f"is the first-run held-out score: **{v2['first_pct']:.0f}%**. In production an LLM does that step.")

        st.subheader("Answer accuracy: first run vs now")
        now = m["answer_sets"]
        key = {"Question map": "question_map", "Held-out v1": "heldout_v1", "Held-out v2": "heldout_v2",
               "Business map": "business_map", "Held-out Director": "heldout_director", "Rephrasing": "rephrase"}
        rows = []
        for fr in m["first_runs"]:
            k = next(v for n, v in key.items() if fr["set"].startswith(n))
            rows.append({"test set": fr["set"], "first run (untuned)": fr["first_run"],
                         "now (seen, after fixes)": f"{now[k]['passed']}/{now[k]['total']}", "note": fr["note"]})
        st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")

        st.subheader("Pipeline and speed")
        c = st.columns(4)
        c[0].metric("Pipeline run time", f"{p['run_seconds']} s", f"{p['pdfs']} PDFs → {p['products']} products", delta_color="off", delta_arrow="off")
        c[1].metric("Values with file + page", p["values_with_page"], f"{p['spec_rows_extracted']} spec-table rows",
                    delta_color="off", delta_arrow="off")
        c[2].metric("Field fill rate", f"{p['field_fill_rate_pct']}%", "of product × spec cells", delta_color="off", delta_arrow="off",
                    help="Low because modules and boxes publish different specs (e.g. weight only for boxes).")
        c[3].metric("Answer latency p50 / p95", f"{lat['p50']} / {lat['p95']} ms", f"{lat['questions']} questions",
                    delta_color="off", delta_arrow="off", help="Rule-based router; an LLM step would add seconds.")

        with st.expander("Retrieval detail: product sets"):
            st.dataframe(pd.DataFrame([{"question": x["question"], "gold": len(x["gold"]), "returned": len(x["returned"]),
                                        "precision": x["precision"], "recall": x["recall"], "f1": x["f1"]}
                                       for x in rs["rows"]]), hide_index=True, width="stretch")
        with st.expander("Retrieval detail: rankings"):
            st.dataframe(pd.DataFrame([{"question": x["question"], "correct top": ", ".join(x["acceptable_top"]),
                                        "rank of correct": x["rank_of_correct"]} for x in rr["rows"]]),
                         hide_index=True, width="stretch")
        with st.expander("Behaviour: refusals and clarifications"):
            st.json({k: v for k, v in b.items() if k != "should_refuse_but_did_not"})
            if er["misses"]:
                st.write("Name-resolution misses:", er["misses"])
        with st.expander("Pipeline detail: where values come from, least-filled columns"):
            st.json({"value_sources": p["value_sources"], "least_filled_columns": p["least_filled_columns"]})
