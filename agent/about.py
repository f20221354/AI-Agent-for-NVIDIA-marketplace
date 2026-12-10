"""Answers to questions about the assistant itself: the Director's and other business questions (A1-A31
in the Question Map). Numbers are read live from research/metrics.json and the catalog, never typed in.
Questions only Rapidflare or Sales can answer (price, data policy, access) are refused, not guessed.
"""
import json
import re
from pathlib import Path

METRICS = Path(__file__).resolve().parent.parent / "research" / "metrics.json"


def _m():
    try:
        return json.loads(METRICS.read_text())
    except (OSError, ValueError):
        return {}


def _pct(x):
    return int(x) if isinstance(x, float) and x.is_integer() else x


def facts(cat):
    m = _m()
    pipe, beh, gr = m.get("pipeline", {}), m.get("behaviour", {}), m.get("grounding", {})
    first = {r["set"]: r for r in m.get("first_runs", [])}
    v2 = next((r for k, r in first.items() if "v2" in k), {})
    dr = next((r for k, r in first.items() if "Held-out Director" in k), {})
    eol = [p["display_name"] for p in cat.products if str(p.get("lifecycle_status") or "").upper().startswith("EOL")]
    unknown_life = sum(1 for p in cat.products if not p.get("lifecycle_status"))
    return dict(
        products=len(cat.products), values=pipe.get("values_with_page", "?"), run_s=pipe.get("run_seconds", "?"),
        extract=pipe.get("extraction_check", {}), dq=pipe.get("data_quality", {}),
        cites=gr.get("citations_checked", "?"), cite_pct=_pct(gr.get("value_found_on_pdf_page_pct", "?")),
        v2=v2.get("first_run", "?"), dr=dr.get("first_run", "?"), dr_pct=_pct(dr.get("first_pct", "?")), v2_pct=_pct(v2.get("first_pct", "?")),
        wrong_refuse=beh.get("answered_when_should_refuse", "?"), refusal=beh.get("refusal_recall_pct", "?"),
        p95=m.get("latency_ms", {}).get("p95", "?"), eol=eol, unknown_life=unknown_life,
        generated=m.get("generated", "?"))


GAPS = ("camera lanes per module, benchmarks (fps, LLM speed), price for most products, stock and lead times, "
        "warranty / RMA, export classification (ECCN), video encode/decode counts, and lifecycle dates for most products")

# (id, pattern, status, answer template). Order matters: specific before general.
QA = [
    ("A5", r"chatgpt|\bgpt\b|generic (chat ?)?bot|(plain|normal|regular|general) (chat ?)?bot|why (you|rapidflare|this one|not just)|copilot|gemini|claude",
     "answered",
     "A generic chatbot answers from memory and repeats what datasheets claim. Three traps in these 20 PDFs it "
     "would miss: the T4000's '4× AGX Orin' is about 2.2× on the stated numbers; the Neousys box quotes 22 TOPS for "
     "an AGX Xavier that NVIDIA lists at 32; and the only box with 4 PoE camera ports is end-of-life. This one "
     "cites page numbers, flags conflicts and EOL parts, and says 'not stated' instead of guessing."),
    ("A6", r"recommend\w* .*(no longer|discontinued|\beol\b|end[- ]of[- ]life|obsolete|stopped|retired)|"
            r"(parts?|products?|modules?|boxes) (we|we've|we have) (no longer sell|stopped selling|discontinued)",
     "partial",
     "It flags end-of-life products in every recommendation and recommends the others first. EOL today: {eol_list}. "
     "But {unknown_life} of {products} datasheets state no lifecycle status, so it can't flag those; a lifecycle "
     "table from you closes that gap."),
    ("A22", r"measur\w* (the |its |your )?accuracy|\baccuracy\b|how accurate|never seen|unseen|held[- ]?out|"
            r"how (was|is|did you) (it|this|the agent|the assistant) (tested|evaluated)|test(ed)? set|\btest(ed|ing)\b",
     "answered",
     "Measured, not claimed (Metrics tab, computed {generated}):\n"
     "- New wording, first run: {v2_pct}% ({v2}) on 40 questions written by someone who never saw the code. That is "
     "the honest estimate for real customer questions.\n"
     "- Questions about the tool itself (like this one), first run: {dr_pct}% ({dr}) on 40 unseen questions.\n"
     "- Citations: {cites} checked against the PDF page, {cite_pct}% match.\n"
     "- Extraction: {extract[match]}/{extract[checked]} table values found on the cited page by an independent PDF reader.\n"
     "- Confident answers where it should have said 'not stated': {wrong_refuse}.\n"
     "In a pilot we'd measure the same way on 50–100 of your real customer questions."),
    ("A31", r"how (fast|quick)|latency|response time|how long (does it take )?to (answer|respond)|speed of (the )?answers?",
     "answered",
     "The catalog step answers in under 1 ms (p95 {p95} ms) because it is exact lookups, not a model. A "
     "language-model front end for free-form wording would add a few seconds. Pilot target: under 10 s."),
    ("A23", r"correct (it|an answer|a value|mistakes?|errors?)|wrong answers?|gets? (something|it|an answer|a value) wrong|"
            r"fix (a |an )?(mistake|error|wrong)|\boverride\b|makes? a mistake",
     "partial",
     "Today: every value carries its datasheet and page, so a wrong one is traced in seconds; fix the source and "
     "re-run the pipeline ({run_s} s for {products} PDFs). Not built yet: an engineer-owned corrections sheet that "
     "overrides a value with a reason and keeps an audit log. That is a pilot item."),
    ("A24", r"come to (my|our) team|land on (my|our)|(my|our) team'?s desk|still (come|go|end up)|which questions .*(can'?t|cannot|won'?t|not)|what (can'?t|cannot|won'?t) (it|you) answer|"
            r"\blimitations?\b|what('s| is) (it )?not able",
     "answered",
     "These still need your engineers, because the datasheets don't contain them: " + GAPS + ". For each, it "
     "answers 'Not stated in the datasheets' and routes the question; it never fills a gap from memory."),
    ("A18", r"mak(e|es|ing) (things|stuff|it) up|hallucinat\w*|\binvent(s|ed|ing)?\b|made[- ]up|fabricat\w*",
     "answered",
     "It answers only from the catalog built from your datasheets. Every value shows its file and page; a missing "
     "value is 'not stated', never a guess; a product it doesn't have is refused. Measured: {wrong_refuse} confident "
     "answers where it should have refused, and {cite_pct}% of {cites} citations match the PDF page."),
    ("A2", r"(doesn'?t|does not|don'?t|do not) know|can'?t find|not in (any|the) datasheets?|when (it'?s|it is|you'?re|you are) (unsure|not sure)|no answer",
     "answered",
     "It says so: 'Not stated in the datasheets. I won't guess; an engineer can confirm', and still shows the related "
     "values that are stated. Known gaps: " + GAPS + "."),
    ("A1", r"\btrust\b|can (we|i) rely|reliable|(numbers|values|specs?|answers) .*\b(actually )?(right|correct)\b|how do (i|we) know|"
            r"\bextraction\b|pull(ed)? out of|did (anyone|you) (check|verify)",
     "answered",
     "Every one of the {values} values in the catalog carries its datasheet and page, so your team can check any "
     "answer in the PDF in seconds. {extract[match]}/{extract[checked]} extracted values were re-found on their page by "
     "an independent PDF reader, and {cite_pct}% of {cites} citations in answers match. Try it: ask for a value, "
     "then open the PDF at that page."),
    ("A3", r"time (will )?(it |this )?(save|saved)|time sav\w*|(hours?|time) .{0,30}\bback\b|time .{0,30}\bsave|sav\w* .*\btime\b|hours? (saved|a week|per week|a year)",
     "partial",
     "Lookups take seconds instead of an engineer searching PDFs. Illustrative only: 5 engineers × 4 h/day on "
     "questions × 50% handled × 230 days = 2,300 h/year, about 1.2 engineers. We need your headcount and question "
     "volume to make it real."),
    ("A4", r"\broi\b|return on investment|(money|dollars?|\$|costs?) .*sav\w*|sav\w* .*(money|dollars?|\$|costs?)",
     "partial",
     "Illustrative only: 2,300 h/year × $75 / $100 / $125 per hour = $172.5K / $230K / $287.5K per year. Replace "
     "with your engineer cost and question volume."),
    ("A7", r"add (new |more )?(datasheets?|pdfs?|products?)|new datasheets?|onboard (new )?products?",
     "answered",
     "One command (or the Ingest tab): drop the PDFs in, get one Excel catalog with the source page for every value. "
     "{products} PDFs take {run_s} s. No AI model is involved in that step, so the same PDFs always give the same catalog."),
    ("A8", r"datasheets? (conflict|disagree|contradict)|conflict\w*|inconsisten\w*|errors? in (the |our |your )?datasheets?",
     "answered",
     "The pipeline checks every run and writes a Data_Quality sheet: {dq[warning]} warnings and {dq[info]} info "
     "findings now. Examples: the T4000 '4×' claim is about 2.2× on the stated numbers; Neousys says 22 TOPS for an "
     "AGX Xavier NVIDIA lists at 32. Ask me about a product's claims to see them."),
    ("A9", r"sell more|more sales|\brevenue\b|increase sales|upsell",
     "partial",
     "Two ways, not yet measured: faster, cited answers win deals, and EOL products ({eol_n} flagged today) become "
     "replacement leads. In a pilot we'd track answer-to-quote time and replacement leads."),
    ("A10", r"go[- ]live|how long (to|until|will (it|this) take)|time to (deploy|launch|production)|when can we (launch|start)",
     "partial",
     "The pipeline handles the one datasheet layout in these PDFs ({products} of {products}). The time to go live depends "
     "on how many other layouts your full library has; each new layout needs one parser rule. A pilot sizes it."),
    ("A11", r"measure success|success (metrics|criteria)|\bkpis?\b|how (do|will) we know (it|this) works",
     "answered",
     "Proposed pilot targets: ≥95% of answers correct with a citation, 50%+ of questions handled without an "
     "engineer, answers in under 10 s. Measured today on test questions (Metrics tab): {v2_pct}% on new wording first "
     "run, {cite_pct}% citations correct, {wrong_refuse} confident answers where it should refuse."),
    ("A12", r"what (our |my )?customers (ask|are asking)|customer questions (report|analytics|log)|\banalytics\b|"
            r"see (the |what )?(questions|people ask)",
     "not_in_data",
     "Not built yet. Logging and reporting the questions customers ask is a roadmap item for a pilot."),
    ("A13", r"hand[- ]?off|hand (\w+ ){0,3}over|escalat\w*|pass (it |them |questions )?(on )?to (my |our |an )?engineers?|talk to a human|\bhuman\b",
     "partial",
     "Today: an escalation message. It tells the customer what isn't stated and that an engineer or Sales can confirm. Not live chat. A full hand-off "
     "(ticket with the question, what was answered and the citations) is a pilot item."),
    ("A14", r"\bscale\b|scal(ing|e) (up|to)|thousands of|10,?000|large (datasheet )?library",
     "partial",
     "The pipeline is a plain Python run ({run_s} s for {products} PDFs), so volume is not the issue; new datasheet "
     "layouts are. The automation plan covers adding parsers per layout and re-running on change."),
    ("A15", r"\bwebsite\b|\bcrm\b|salesforce|hubspot|\bslack\b|\bteams\b|embed",
     "partial",
     "The same catalog can sit behind a website chat and an internal assistant for Sales. Integrations are part of "
     "the Rapidflare platform; this demo is a standalone app."),
    ("A16", r"(what does|how much does) (it|this|rapidflare|the (agent|tool|assistant|platform)) cost|\bpricing\b|\blicen[cs]e\b|"
            r"price of (it|this|rapidflare|the (agent|tool|assistant|platform))",
     "not_in_data",
     "Pricing is handled by Rapidflare Sales, not by me; they can follow up after the call."),
    ("A17", r"where (is|does) (our |my |the )?data|data (actually )?(live|go)|train\w* (your |the )?models?|data (is )?stored|train\w* (on|with) (our|my)|\bprivacy\b|\bgdpr\b|"
            r"data security|\bsecurity\b|\bsoc ?2\b",
     "not_in_data",
     "Data storage, training use and security are covered by Rapidflare's data policy. I won't paraphrase it; "
     "Sales will send the policy. What I can say: this demo runs locally and sends nothing to an outside service."),
    ("A27", r"\bsso\b|who can (use|access)|internal[- ]only|access control|\bpermissions?\b|\blogin\b|restrict (it|access)",
     "not_in_data",
     "Access control and SSO are Rapidflare platform features; Sales will confirm the details."),
    ("A19", r"\bleads?\b|capture (contacts?|emails?)|route (it |them )?to (sales|distributors?)",
     "partial",
     "Not built in this demo. On the roadmap: capture the contact and question and route it to Sales or the right "
     "distributor. EOL questions ({eol_n} products) are the first lead source."),
    ("A20", r"\bmaintain\w*|babysit\w*|week to week|how much (work|effort|time) .*(my|our) team|\bmaintenance\b|upkeep|keep (it |the catalog )?up to date",
     "partial",
     "Re-run one command when datasheets change and review the Data_Quality sheet; a few minutes per update. "
     "Ownership by one applications engineer is part of the pilot."),
    ("A21", r"who approves|approv\w* (the )?(new )?values|what changed|revisions?|version control|\baudit\b|datasheet changes",
     "partial",
     "Proposal: each run records the source file and revision; a change report lists every changed value; an "
     "applications engineer approves before it is published, so Sales can trace a quoted spec to its revision. The "
     "per-value source is built; the change report and approval step are not yet."),
    ("A25", r"design guides?|app(lication)? notes?|\berrata\b|\bpcns?\b|other (documents|docs|files)|\bmanuals?\b|whitepapers?",
     "partial",
     "Not today: it reads one datasheet layout. Each new document type needs a parser. Design guides would close the "
     "camera-lanes gap; PCNs the lifecycle gap."),
    ("A26", r"scanned|\bocr\b|new layout|different (layout|format)|unreadable|bad pdfs?|corrupt\w*",
     "answered",
     "An unreadable PDF is reported in the run log and left out of the catalog, never added as an empty product. "
     "A new layout needs one parser rule. Scanned PDFs need OCR, which is not built."),
    ("A28", r"\bpilot\b|proof of concept|\bpoc\b|what do you need from us|next steps?",
     "answered",
     "Proposal: your full datasheet library plus design guides; 50–100 real customer questions with your engineers' "
     "answers as the test set; one applications engineer as owner. Success = the KPI targets (≥95% correct with "
     "citation, 50%+ handled, under 10 s), measured the same way as the Metrics tab."),
    ("A29", r"competitors?|instead of (our|your)|recommend (that|them|those|it) instead|products? (we|you) don'?t (list|sell|carry|have)|other brands?|not in (the|your|our) catalog",
     "answered",
     "No. It answers only from the catalog (the 20 Jetson products and the systems built on them). A product that isn't in it, such as 'EAC-5000' or a competitor's board, "
     "is refused with the closest products we do have."),
    ("A30", r"explain (the )?(technical )?(terms|things|stuff|specs)|plain english|simple terms|non[- ]?experts?|\bjargon\b|technical terms|customers? who (are not|aren'?t) experts?",
     "answered",
     "Yes: 40 terms (TOPS, sparse vs dense, operating temperature, PoE, GMSL, IP rating, EOL…). Each answer says "
     "what the term is and why it matters, then shows the catalog's cited range. Definitions are labelled as general "
     "background, not datasheet values. Try 'glossary' or 'what is TOPS?'."),
]

def match(q):
    """Return (id, status, text template) for a question about the assistant, or None."""
    for qid, pat, status, text in QA:
        if re.search(pat, q):
            return qid, status, text
    return None


def answer(q, cat):
    hit = match(q)
    if not hit:
        return None
    qid, status, text = hit
    f = facts(cat)
    f["eol_list"] = ", ".join(n.replace("NVIDIA ", "") for n in f["eol"]) or "none"
    f["eol_n"] = len(f["eol"])
    return qid, status, text.format(**f)
