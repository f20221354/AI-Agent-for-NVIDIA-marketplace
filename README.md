# NVIDIA Marketplace catalog: datasheet ingestion

**Live app:** [https://fde-catalog-demo.vercel.app](https://fde-catalog-demo.vercel.app) · **Demo Pack:** [DEMO_PACK.pdf](DEMO_PACK.pdf)

This pipeline reads the 20 Jetson and partner-system datasheets in `datasheets/` and writes one Excel catalog, `excel_output/nvidia_marketplace_catalog.xlsx`. It is plain Python with no LLM, embeddings or other AI model, and every value in the catalog cites the datasheet and page it came from.

## How to run

Requires Python 3.10+ (tested on 3.14).

```bash
python -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python -m ingest --input datasheets --output excel_output/nvidia_marketplace_catalog.xlsx
```

One run takes under a second and prints four steps (extract, build, check, write). Each run also writes a plain-text **run log** next to the Excel file, `excel_output/nvidia_marketplace_catalog_run_log.txt`: start time and duration, the four steps, one line per PDF (spec rows read, product, columns filled, warnings) and every data-quality finding. In the web app, tab 1 (Build the catalog from PDFs) has a **Download run log** button beside the Excel download. To run the tests:

```bash
.venv/bin/python -m unittest discover tests -v
```

One test compares every extracted table value against the page text from `pdftotext` (poppler, `brew install poppler`), which is an independent PDF reader. On the current set, all 501 table values match the page they cite.

## Web app: PDFs → Excel → ask (hosted on Vercel)

The web app has four tabs in order: **1 · Build the catalog from PDFs** (opens first), **2 · Ask a question**, **3 · How well it works** and **4 · Downloads**. A short "how it works" strip at the top explains the three steps (datasheets → Excel catalog → answers) for a first-time visitor, and **▶ How to use this site** plays a 1-minute captioned walkthrough with a US English voice-over (`public/tutorial.mp4`, recorded from the live site; the narration is macOS text-to-speech). A **Dark screen / Light screen** button switches the colours; the choice is remembered in the browser, and with no choice the system setting is used.

**Persona views (Ask tab, "I am:").** The same answer, arranged for the person asking (`agent/persona.py`):

| View | What it adds |
|---|---|
| Applications engineer (default) | Nothing: the full answer with every requirement, margin and page |
| Sales | A quote-ready line with its datasheet sources on top; "don't quote a figure" when the data doesn't cover it |
| Director | "What to watch": end-of-life parts, values the datasheets don't state, conditions on ratings, TTP vs room temperature |
| New to Jetson | Plain-language definitions of up to three spec terms in the answer, from the glossary, labelled as general definitions |

A view only adds text around the answer and never changes a value. Sales shows **Quote-ready** only for a fully answered result whose lead has a value and a datasheet citation, citing only the products the lead recommends; anything partial or hedged gets **Check before quoting** instead. The Director's end-of-life warning reads each named product's lifecycle from the catalog (not the words "EOL" in the text), and the page-citation note says so only when every evidence line has a page. `tests/test_api.py` checks that the engineer answer appears whole in every view, and that the Sales and Director views add no number of their own. Each persona also gets its own suggested questions.

It is a thin layer over the same code as the command line (`ingest.run` and `agent.ask`):

- `public/index.html`: the page (plain HTML and JavaScript, no build step).
- `api/index.py`: a FastAPI app with `/api/ingest`, `/api/ingest/samples`, `/api/ask`, `/api/metrics` and `/api/examples`. On Vercel it runs as one Python function.

Run it locally:

```bash
.venv/bin/pip install -r requirements.txt uvicorn
.venv/bin/uvicorn api.index:app --port 8000     # open http://localhost:8000
```

**"No outside APIs" still holds.** `/api/...` is this project's own Python code answering the page. Nothing calls an AI model or a third-party service; the only network traffic is the page talking to its own server.

**Stateless, so it fits serverless hosting.** With each question the page sends the conversation so far, and the agent replays it (under a millisecond per turn) to rebuild its memory. After an upload, the page keeps the Excel file it got back and sends it with each question. Nothing a visitor uploads is stored, and no visitor sees another's catalog.

**Limits on Vercel:** uploads are capped at 4 MB per run (Vercel allows 4.5 MB per request; one datasheet is about 75 KB). Tab 3 (How well it works) shows the stored numbers; recompute them locally with `python -m evaluation.metrics`.

Deploy: `vercel deploy` from this folder, or import the GitHub repository at vercel.com/new. `vercel.json` routes `/api/*` to the function and serves `public/`.

### Streamlit version (alternative)

`streamlit_app/` holds the same three tabs as a Streamlit app, with its own `requirements.txt`:

```bash
.venv/bin/pip install -r streamlit_app/requirements.txt
.venv/bin/streamlit run streamlit_app/app.py
```

To host it on Streamlit Community Cloud, choose main file `streamlit_app/app.py`; `packages.txt` installs poppler for the Metrics tab's "Recompute" button.

## Metrics

`python -m evaluation.metrics` writes `research/metrics.json` and `research/metrics.md`. The app's **3 · How well it works** tab shows the same numbers, in two groups: **Evaluation: are the answers right?** and **Retrieval: does it find the right products?**

| Group | Metric | Now | How it's measured |
|---|---|---|---|
| Evaluation | Extraction accuracy | 100% (501/501) | Each table value found on its cited page by pdftotext |
| Evaluation | Citation accuracy in answers | 100% (527 citations) | Each `column = value [file p.N]` in every answer, checked against that PDF page |
| Evaluation | Answered when it should refuse | 0 | Questions about missing or out-of-scope data that got a confident answer |
| Evaluation | **Unseen wording, first run** | **75%** (held-out v2) | Independent agent, before any tuning: the honest estimate |
| Evaluation | **Rephrasing, first run** | **68%** (41/60; 2 of 10 questions consistent) | 10 questions × 6 wordings by an independent agent. Now 60/60 after general fixes (name/size normalising, synonyms) |
| Evaluation | **Director / business wording, first run** | **65%** (held-out Director) | 40 questions about the tool itself (trust, ROI, pilot, data policy) plus 6 product traps; independent agent, before tuning |
| Retrieval | Product-set P / R / F1 | 1.0 / 1.0 / 1.0 (14 queries) | Gold sets from separate pandas filters; developer-phrased questions |
| Retrieval | Ranking Hit@1 / MRR | 100% / 1.0 (7 queries) | Ties count as correct; developer-phrased questions |
| Retrieval | Product-name resolution | 96.4% (28 variants) | The miss: "devkit" written as one word |
| Pipeline | Run time · values with page · fill rate | 0.58 s · 603 · 31.0% | Fill rate is low because modules and boxes publish different specs |
| Speed | Answer latency p50 / p95 | 0.4 / 0.7 ms | Rule-based router; an LLM step adds seconds |

The retrieval questions were phrased by the developer. Their perfect scores show the data layer returns the right products once a question is understood. Understanding new wording is measured only by the first-run held-out score.

## Questions and actual answers (`excel_output/question_answers.xlsx`)

```bash
.venv/bin/python -m evaluation.export_answers   # runs every question set, writes excel_output/question_answers.xlsx
```

One workbook with every question we test with and the assistant's **actual** answer, produced by the same code the web app runs (nothing edited by hand). Each row has the question, the status, PASS/FAIL by that set's own test rule, the answer as the app shows it, and the raw cited output (`column = value [file p.N]`).

| Sheet | Questions | Pass |
|---|---|---|
| Question_Map_104 (73 product + 31 Director/business, from `NVIDIA_Marketplace_Question_Map.pdf`) | 104 | 104 |
| Heldout_v1 / Heldout_v2 (independent agents) | 30 / 40 | 30 / 37 |
| Heldout_Director (independent agent) | 40 | 40 |
| Rephrasings (10 questions × 6 wordings) | 60 | 60 |
| Review_batch_1 … 11 (external reviews; batches 3–11 include variants of the same rules) | 12 / 20 / 9 / 15 / 18 / 16 / 16 / 16 / 11 / 8 / 7 | 12 / 20 / 9 / 15 / 18 / 16 / 16 / 16 / 11 / 8 / 7 |
| **Total** | **422** | **419** |

**Read 419/422 as a result on these recorded evaluation sets, not as general customer accuracy.** The synthetic sets are now seen (rules were fixed after their first run); their first-run scores are on the Summary sheet, and the four most recent fresh batches from an external reviewer scored 9 pass / 6 partial / 1 fail, 8 pass / 2 partial / 2 fail, 8 pass / 3 partial / 4 fail, 10 pass / 2 partial / 1 fail, 9 pass / 3 partial / 1 fail 10 pass / 0 partial / 2 fail and 9 pass / 1 fail before their fixes.

**What fell short (worth saying on the Loom).** Every fresh batch found new wordings the rules did not yet cover. In the last one, "one Ethernet jack goes to the router; can the other two power a PoE camera each?" was answered **yes** for the Seeed J2012 even though its own evidence showed 2 Ethernet ports, 1 with PoE. It counted "two ports free" correctly but not the same constraint phrased as a reserved port. That is now fixed and tested, but it shows the limit of a rules-based parser: each new phrasing of a constraint needs a rule, so a pilot should log unanswered or low-confidence questions for review. The next batch found two more of the same kind: a PoE port *reserved for future expansion* was still counted as usable, and "can I count on the Neousys being in production?" was answered as a developer-kit question instead of with its EOL status. Both are fixed and tested. The fresh batches are small and deliberately targeted, so they show where the rules break, not an accuracy rate; before unattended website use, test with real distributor questions. The final review (8.5/10) found the clearest example of this limit: "reserve one PoE port for future expansion" was answered correctly, but "keep one unused for maintenance" approved two cameras on the Aetina. The same purchasing decision flipped with a paraphrase. The reserved-port rule now accepts either word order and the usual words (reserve, keep, leave, unused, free, spare, open, for maintenance), and Review_batch_9 tests eight wordings of that one decision plus a control without any reservation. A follow-up review of the persona views found that "one of the Aetina's two PoE ports is already occupied" was not read as a taken port, so Sales labelled a wrong "yes" quote-ready; occupied/in-use ports now count against the total, bulk and volume pricing is declined as not in the datasheets, and Review_batch_10 covers these. The next review found Sales still labelling evidence that doesn't answer the question: a datasheet name for "100 units including GST" and a TFLOPS figure for "can it run my speech model faster than real time". Order pricing (quantities, discounts, GST/VAT) and model-speed questions now say who can answer ("Sales needs to quote the order", "we need a benchmark of your model on the target hardware"), and a bare datasheet name or evidence row is never labelled quote-ready (Review_batch_11). On the live app, the Downloads tab links this workbook and the Question Map PDF, and **Download this conversation (Excel)** on the Ask tab exports the visitor's own questions and answers.

## Asking the catalog (Part II): a rules-based catalog assistant

Part II is a **rules-based catalog assistant**, not a language model. Fixed rules parse the question, the answer comes only from cited cells of the Excel catalog, and every reply has a status (answered, partial, not in data, clarify, out of scope). Rules it follows that a generic chatbot often breaks:

- **Every stated requirement is shown and checked.** If the question contains a condition it can't evaluate (for example "10 gigabit optical networking"), it asks for clarification instead of recommending on the rest.
- **A performance figure keeps its basis.** "Dense FP4 TFLOPS" is answered only when the datasheet states FP4, dense and TFLOPS; otherwise it names the detail it couldn't verify. Dividing two figures (Thor 2,070 FP4 TFLOPS by Orin 275 INT8 TOPS) is answered with "no" and the precision, sparsity and power mode behind each.
- **Same form factor is not pin compatibility.** It tells the engineer to verify the carrier's pinout, power and I/O.
- **A temperature tied to a power mode or load is flagged**, never confirmed from the general range.


```bash
.venv/bin/python -m agent.ask                 # chat in the terminal (keeps memory across turns)
.venv/bin/python -m agent.run_demo            # the 5 demo queries -> research/demo_query_results.md
.venv/bin/python -m tests.eval_question_map   # all 73 product questions -> research/question_map_eval.md
```

| Module | Job |
|---|---|
| `agent/tools.py` | Exact lookups, comparisons and filters over the Catalog sheet. Every value comes back with its file, page and original wording. A missing value is "unknown", never a pass. |
| `agent/memory.py` | Session memory: the use case, requirements, shortlist and last product, so that follow-ups like "which of those are fanless?" or "what's its power draw?" work. |
| `agent/about.py` | Answers the 31 Director and business questions from the Question Map (trust, accuracy, ROI, pilot, corrections, data policy…) with numbers read live from `research/metrics.json` and the catalog. Price, data policy and access are refused and routed to Rapidflare Sales. `python -m tests.eval_director` scores it. |
| `agent/voice.py` | Presentation for the app: each reply opens with a direct answer (recommendation, top result, main differences), then the evidence in plain words with the datasheet page, then one next step. Templates over the same cited values, no language model; the raw `column = value [file p.N]` output stays in an expander and is what the tests check. |
| `agent/glossary.py` | Plain-language definitions of 40 spec terms (TOPS, sparse vs dense, operating temperature, TTP, PoE, GMSL, IP rating, EOL…): what each is and why it matters for a buyer, followed by the catalog's cited range for that spec. Definitions are labelled as general background, not datasheet values. Try "glossary" or "what is TOPS?". |
| `agent/search.py` | BM25 keyword search (plain Python) over descriptions and certifications, for questions no column answers. It says which words appear in no datasheet. |
| `agent/ask.py` | A rule-based router that turns a question into tool calls. It stands in for the LLM so everything runs offline. In production the LLM does this parsing and writes the prose, and the numbers still come only from the tools. |

**No vector store.** With 20 products and typed columns, exact filters return exactly the products that qualify, with a page citation, and they can prove a gap ("0 of 12 modules state a camera count"). Vector search would add an embedding model and return "similar" text instead. It becomes worth it for thousands of long documents (manuals, design guides), not for 20 spec sheets.

**Results.** These are honest numbers. The router was fixed after each test set had run, so only first runs measure unseen wording.

| Test set | Written by | First run (untuned) | Now |
|---|---|---|---|
| Question map, 73 product questions | me | 69/73 | 73/73 |
| Held-out v1, 30 questions | separate agent, no access to code | 24/30 strict, 28/30 by behaviour | 30/30 |
| Held-out v2, 40 questions | separate agent, after v1 fixes | **30/40** | 37/40 |

Expect about 75–80% on new wordings from the rule-based router, which is why the LLM does this step in production. Every wrong answer found was fixed. The 3 remaining v2 misses give no wrong facts: an unneeded clarifying question, a missing row and an unhelpful out-of-scope reply. Run `python -m tests.eval_question_map` and `python -m tests.eval_heldout`. The results are in `research/question_map_eval.md` and `research/heldout_eval.md`.

### Prompted Claude run of the 5 demo queries (separate from the app)

The brief asks for an AI agent prompted with the catalog. [`research/claude_catalog_demo.md`](research/claude_catalog_demo.md) records Claude Opus 5.5 (`claude-opus-5-5`) answering the five demo queries. It was given only the prompt in `agent/catalog_agent_prompt.txt` and the generated workbook as text, one fresh session per question, with no tools and no repo files. A reviewer check against the workbook sits below the unedited replies. It is a demonstration only: the pipeline and the hosted app make no model calls, and the answers in DEMO_PACK.md come from the hosted rules-based assistant.

```bash
PYTHONPATH=. .venv/bin/python research/tools/run_claude_catalog_demo.py   # needs a signed-in claude CLI
PYTHONPATH=. .venv/bin/python research/tools/run_claude_catalog_demo.py --export-only   # workbook text only, no model call
```

## End-to-end workflow

```mermaid
flowchart LR
    A[20 datasheet PDFs] --> B["extract.py<br/>pdfplumber word positions:<br/>title, description,<br/>3-column spec table, page no."]
    B --> C["schema.py<br/>77 attribute mappings<br/>to typed columns + units<br/>(numbers, ranges, dims, booleans)"]
    C --> D["catalog.py<br/>1. table values<br/>2. description regex (only if table empty)<br/>3. derived rules (category, module link,<br/>camera total, identity)"]
    D --> E["quality.py<br/>automatic checks:<br/>completeness, description vs table,<br/>cross-document, claims, portfolio"]
    D --> F["excel.py"]
    E --> F
    F --> G[("nvidia_marketplace_catalog.xlsx<br/>README, Catalog, Catalog_Sources,<br/>Specs_Long, Data_Quality,<br/>Data_Dictionary, Sources")]
    G --> H["Agent (Part II)<br/>pandas / DuckDB filters<br/>over Catalog + citations"]
```

| Module | Job |
|---|---|
| `ingest/extract.py` | Finds the header row (bold line with "Spec", "Attribute", "Value") and uses the x-positions of its words as column boundaries. Rejoins wrapped lines, skips repeated headers and the "Page N" footer, and records the page of every row. |
| `ingest/schema.py` | Column definitions (key, group, unit, type) and the mapping from each datasheet attribute to one or more columns with a parser. An attribute with no mapping is reported as an error, never dropped silently. |
| `ingest/catalog.py` | Builds one record per product. Value precedence: spec table → description regex (fills gaps only) → derived rule. Links partner systems and kits to the module datasheet they contain. |
| `ingest/quality.py` | Generic checks that run on every build (see "Catalog review" below). |
| `ingest/excel.py` | Writes the workbook. |

## Catalog format and why

The output is a single `.xlsx`, because Sales and the applications engineers already work in Excel, and an agent can load it with pandas in one line.

| Sheet | What it holds | Why |
|---|---|---|
| **Catalog** | One row per product (20) and one column per spec (98). The unit is in the column name (`power_max_w`, `memory_bw_gbps`). | A wide table answers filter questions ("≥ 40 TOPS, ≤ 25 W, −20 °C") with one query. |
| **Catalog_Sources** | Same shape as Catalog. Each cell says where the value came from: `p.1 table`, `p.1 description` or `derived`. | Every number can be traced to a page with a single cell lookup. |
| **Specs_Long** | One row per extracted value (597 rows): product, file, page, section, original attribute, raw text, column and parsed value. | Full audit trail. Keeps the original wording, such as "Depends on power mode". |
| **Data_Quality** | 52 automatic findings (10 warnings, 42 info). | Shows where the data is thin or inconsistent before a customer finds it. |
| **Data_Dictionary** | Every column with its group, unit, meaning, how many products have it, and the source attribute or rule. | Tells a reader or an agent what each column means. |
| **Sources** | The 20 files with their page counts and row counts. | Shows what was ingested. |

Design choices that prevent wrong answers:

- **Base and Super mode are separate columns** (`ai_tops` 100 and `ai_tops_super` 157 for Orin NX 16GB; the same applies to power and memory bandwidth). Mixing them is the most likely way to quote the wrong number.
- **Temperature has three columns**: module thermal transfer plate (`module_ttp_max_c`), junction (`module_junction_max_c`) and system ambient (`operating_temp_*_c`). A module's 85 °C TTP limit is not an 85 °C ambient rating.
- **The TOPS basis is kept** (`ai_tops_basis`: the precision, such as INT8, plus sparse or dense when printed) where the datasheet states it, including a description line such as "up to 157 INT8 TOPS (Super mode)", and FP4 TFLOPS has its own column, so the agent does not compare FP4 with INT8.
- **Partner systems link to their module** (`linked_module_id`, `module_link_method`: exact, family + memory, or family only). The agent can then say which module a box uses and compare its figures with the module datasheet.
- **Text is kept as text.** Values such as "M.2 Key E, Key M" or "CE, FCC Class A" stay readable rather than being split into many boolean columns. Yes/no and count columns are added only where people filter on them (`has_can`, `poe_ports`, `m2_slots`).

## Extraction shortfalls and what would break

**What works on this set.** All 20 PDFs share one layout: a title, a description paragraph, and a 3-column "Spec type | Attribute | Value" table across one or two pages. The extractor relies on that layout, finding the header row by its text and font weight rather than by fixed coordinates.

**Known shortfalls on these 20 files**

- **The description is only partly used.** Regexes pick out price, part number, lifecycle year, "up to N W", fanless, IP rating, functional safety and FP16 GFLOPS, and only where the table is empty. Any other fact that appears only in prose (for example "supports up to 6 cameras" phrased differently) is lost.
- **Counts that are not stated stay empty.** AI Blox says PoE "yes" but gives no port count, so its camera total is blank. The pipeline does not guess.
- **Module links depend on names.** Aetina (Orin NX 8GB), Vecow (Xavier NX 8GB) and IGX Orin 700 have no matching module datasheet in the set, so they stay unlinked and are flagged.
- **Units are assumed per attribute.** The parser expects "W", "GB", "°C" and similar. A datasheet that writes "35000 mW" or "°F" would parse to a wrong number. Unknown or unparsable values are reported as errors.
- **The description regexes assume English** and NVIDIA's phrasing.

**What breaks with other layouts**

| Layout | Effect | Fix without AI |
|---|---|---|
| 2-column table (Attribute, Value) or a different header wording | Header not found; the file reports an extraction error. | Configurable header synonyms; column detection from gaps between word clusters. |
| Ruled or bordered tables, multi-column comparison tables (one column per SKU) | Rows merge or the SKUs mix. | `pdfplumber.extract_tables()` with line detection; one product per value column. |
| Specs as bullet lists or prose (common in partner brochures) | Nothing extracted beyond the description regexes. | A layout-specific parser per vendor template. |
| Scanned PDFs (images) | No text layer, so nothing is extracted. | OCR (Tesseract). Note that OCR is itself a model, which this brief rules out. |
| Rotated pages, footnote markers ("25 W¹"), merged cells | Wrong or polluted values. | Normalisation rules, footnote stripping. |
| New attribute names ("Max. Power" vs. "Maximum Power") | Reported as "unmapped attribute" error. | Add the synonym to `MAPPINGS`. This is a one-line change, and the error makes the gap visible. |

**Where an LLM would help** (outside this pipeline, which must stay model-free)

1. **Attribute mapping for new vendors.** An LLM could suggest which catalog column a new attribute name belongs to, and a human would approve the change to `MAPPINGS`. This happens once per new name, not on every run.
2. **Facts that appear only in prose.** An LLM could read descriptions and brochure text into the same columns, with the sentence quoted as the source and marked `llm` in Catalog_Sources so reviewers can tell it apart.
3. **Unfamiliar layouts.** For a vendor template that no parser handles, an LLM could produce a draft table, which is then validated with the same quality checks.
4. **Answering questions (Part II).** The agent uses the LLM to turn a question into a catalog filter and to explain the result. It should use pandas or DuckDB for the numbers, not RAG over the PDFs, so that answers are exact and cite the page.

**Why not LangExtract here.** [LangExtract](https://github.com/google/langextract) pulls structured fields out of text with an LLM and ties each one to its place in the source. It is a good fit for points 2 and 3 above. It is not used in this pipeline for three reasons:

- The brief rules out a model between the PDFs and the Excel file.
- On this layout the fixed rules are already exact: 501 of 501 table values are checked against their cited page.
- The rules give the same output on every run, offline, in under a second, with no API key.

For brochures, prose-only specs and new layouts, LangExtract would run as a suggestion step. Its values would be marked `llm` in Catalog_Sources, go through the same data-quality checks, and be approved by an engineer before reaching the catalog.

**Why not LangSmith here.** [LangSmith](https://www.langchain.com/langsmith) traces and evaluates LLM apps: it logs each model call and scores outputs against test sets. This version makes no model calls and sends nothing to an outside service, so the evaluation is plain Python instead:

- `evaluation/metrics.py` and `tests/eval_*.py` score the recorded question sets.
- `excel_output/question_answers.xlsx` stores every question's actual answer and its PASS/FAIL result.
- The app's **How well it works** tab shows the same numbers.

Once an LLM reads the questions, a tracing and evaluation tool like LangSmith would log each call and rerun the same question sets before every release.

## Catalog review: what the automatic checks found

These come from `Data_Quality` and are worth knowing before the demo.

1. **The T4000 "over 4× AGX Orin AI compute" claim** is 2.2× when compared like for like: 600 vs. 275 INT8 TOPS for AGX Orin 64GB. The 4× figure most likely compares FP4 (1,200 TFLOPS) with INT8. The agent should quote both numbers with their basis.
2. **Same module, different figure.** Neousys NRU-120S says 22 TOPS (INT8 dense) for the AGX Xavier 32GB inside it; NVIDIA's module datasheet says 32 TOPS. The difference is sparse vs. dense, not an error, but a customer will notice it.
3. **TOPS basis is incomplete.** Of the 15 products that publish TOPS, 8 state the precision (INT8) and only 3 say sparse or dense. Ranking products on raw TOPS across bases can mislead, so the agent should say so when it ranks.
4. **Lifecycle information exists for only 6 of 20 products**: 5 have a status, and IGX Orin 700 says "until 2033". Three products are end-of-life (Jetson TX2, Seeed reComputer J2012 and Neousys NRU-120S). Neousys is the only box with 4 PoE camera ports, so a recommendation for 4 PoE cameras lands on an EOL product.
5. **AI Blox MX1010-1 states neither TOPS nor memory**, so it cannot appear in performance or memory filters.
6. **Super-mode figures in the descriptions.** The Orin Nano and Orin NX descriptions quote Super-mode power ranges that are higher than the table's base figures. Both are kept, in separate columns.
7. **Three products have no module datasheet** for the compute module inside them (Aetina: Orin NX 8GB; Vecow: Xavier NX 8GB; IGX Orin 700). Module-level questions about these products cannot be fully answered.
8. **The description and table agree everywhere else.** USB counts (including OTG ports), Ethernet, memory, temperature and power ranges were checked automatically, and the only remaining note is Seeed's "PoE optional" wording.
9. **Data the set does not contain:** camera lanes (CSI) per module, security features (secure boot, TPM), prices (only the Orin Nano Super Developer Kit states one: $249), and certifications for any module (only the 5 partner systems list them). Questions on these should get "not in the datasheets" rather than a guess.

## Repository layout

```
DEMO_PACK.md / .pdf  demo-call pack: catalog, use cases, 5 queries with answers, Sales questions, assumptions
datasheets/          20 input PDFs
ingest/              pipeline (python -m ingest)
agent/               catalog tools, session memory, BM25 search, router
public/index.html    web page: 1 ingest PDFs -> Excel, 2 ask the catalog, 3 metrics
api/index.py         web API (FastAPI, one Vercel function) over ingest/ and agent/
vercel.json          Vercel routing and function config
streamlit_app/       the same app in Streamlit (alternative host)
evaluation/          all metrics (python -m evaluation.metrics)
tests/               spot checks, pdftotext cross-check, question-map evaluation
excel_output/        all deliverables: nvidia_marketplace_catalog.xlsx (+ _run_log.txt),
                     question_answers.xlsx (422 questions with actual answers),
                     NVIDIA_Marketplace_Question_Map.pdf
research/            persona question map, demo preparation, prompted Claude run (claude_catalog_demo.md)
requirements.txt
```
