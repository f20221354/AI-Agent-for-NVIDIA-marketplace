# Demo Pack: NVIDIA Marketplace catalog assistant (rules-based)

**Prospect:** NVIDIA Marketplace (Jetson modules, developer kits and partner systems)
**Live app:** https://fde-catalog-demo.vercel.app
**On the call:** Director of Applications Engineering and 2 people from Sales
**What we show:** a **rules-based catalog assistant** (Part II). It reads the Excel catalog built from their datasheets, parses each question with fixed rules (no language model), and answers only from cited catalog values. In production, an LLM would take over the parsing and wording; the numbers would still come only from the cited catalog.
**Goal of the call:** show that an assistant built on their own datasheets answers product questions correctly, cites the page for every number, and says so when the answer is not in the data. Then agree on a pilot.

---

## 1. Catalog

| | |
|---|---|
| **Catalog file** | [`excel_output/nvidia_marketplace_catalog.xlsx`](https://github.com/f20221354/AI-Agent-for-NVIDIA-marketplace/blob/main/excel_output/nvidia_marketplace_catalog.xlsx) in the [GitHub repo](https://github.com/f20221354/AI-Agent-for-NVIDIA-marketplace) |
| **Live app** | [fde-catalog-demo.vercel.app](https://fde-catalog-demo.vercel.app): build the catalog from the PDFs, download the Excel file, ask questions, see the metrics |
| **All outputs** | The [`excel_output/`](https://github.com/f20221354/AI-Agent-for-NVIDIA-marketplace/tree/main/excel_output) folder: the catalog, its run log, `question_answers.xlsx` and the Question Map PDF |
| **Questions and actual answers** | `excel_output/question_answers.xlsx`: the 104 Question Map questions (73 product + 31 Director) and 303 synthetic questions, each with the assistant's actual answer, status and PASS/FAIL. **419 of 422 pass on these recorded evaluation sets**; the 3 misses are known and listed. Say it that way: it is not a general accuracy figure (the four latest fresh batches from an external reviewer were 9/6/1, 8/2/2, 8/3/4, 10/2/1, 9/3/1, 10/0/2 and 9/0/1 pass/partial/fail before fixes) |
| **Downloads in the live app** | Excel catalog and run log (tab 1, Build the catalog from PDFs); the Q&A workbook and the Question Map PDF (tab 4, Downloads); **Download this conversation (Excel)** for whatever was asked during the call (tab 2, Ask a question) |
| **Persona views** | On the Ask tab, "I am:" switches between Applications engineer, Sales (a quote-ready line with its sources on top), Director (what to watch: EOL, unstated values, conditions) and New to Jetson (plain definitions of the terms used). The numbers and citations are identical in every view |
| **How to use the site** | **▶ How to use this site (1 min)** at the top plays a captioned walkthrough |
| **Built from** | The 20 datasheets supplied: 12 modules, 2 developer kits, 1 board kit and 5 partner systems |
| **How** | One command (`python -m ingest`) runs in under a second. Plain Python, with no AI model between the PDFs and the Excel file. |
| **Contents** | One row per product and 98 spec columns, with units in the column names. Every value records its datasheet, page and section. |
| **Checked** | All 501 spec-table values match an independent PDF reader on the page they cite. 52 data-quality findings are listed in the `Data_Quality` sheet. |

Sheets: **Catalog** (the specs) · **Catalog_Sources** (where each cell came from) · **Specs_Long** (every value with its original wording) · **Data_Quality** · **Data_Dictionary** · **Sources**.

### Metrics

| Evaluation: are the answers right? | |
|---|---|
| Extraction accuracy | 100% (501/501 table values found on the cited page) |
| Citation accuracy in answers | 100% (527 citations checked) |
| Answered when it should refuse | 0 (refusal recall 100%) |
| Data-quality findings | 52 (10 warning, 42 info) |
| Unseen wording, first run | 75% (held-out v2, 40 questions): the honest estimate for new phrasing |

| Retrieval: does it find the right products? | |
|---|---|
| Retrieval F1 | 1.0 (precision 1.0, recall 1.0; 14 questions, gold sets from separate pandas filters) |
| Ranking Hit@1 / MRR | 100% / 1.0 (7 questions) |
| Product-name resolution | 96.4% (28 name variants) |

The retrieval questions were phrased by the developer, so they show the data layer returns the right products once a question is understood. Understanding new wording is the 75% above. The same numbers are on the live app, tab 3 "How well it works"; recompute them with `python -m evaluation.metrics`.

---

## 2. Use cases

| # | Who | Today | With the agent | What they gain |
|---|---|---|---|---|
| U1 | **Applications engineers** (the Director's team) | They spend most of the day answering repeated spec questions by email | Lookups, comparisons and filters are answered instantly, with the page cited | Engineer time goes back to design-ins and key accounts |
| U2 | **Website customers** (engineers, integrators, beginners) | Filters don't match how they think ("I need a box for 4 cameras on a forklift"), so they email | They describe the need and get a shortlist that explains why each product fits | Fewer "which product?" emails; more quote requests |
| U3 | **Sales and distributors** | They wait for an engineer before quoting | Cited answers they can paste into a quote, 24/7 | Faster quotes, fewer deals lost to waiting |
| U4 | **Sales, on end-of-life parts** | EOL products still get recommended or quoted | EOL products are flagged and a current replacement is offered | A lost part becomes a new design win |
| U5 | **The Director** (risk owner) | Worried a generic chatbot will show wrong specs under their brand | Every number is cited, gaps are refused, and conflicts between datasheets are flagged | Accuracy they can check and trust |

**Illustrative value (placeholders, to replace with their numbers):**
- **Hours:** 5 engineers × 4 h/day on repeated questions × 50% answered by the agent × 230 days = **2,300 hours/year ≈ 1.2 engineers**.
- **Money:** at $75 / $100 / $125 per loaded hour, that is **$172.5K / $230K / $287.5K per year**.
- This counts cost savings only. Revenue from U2–U4 comes on top.

---

## 3. The 5 demo queries

Run them in this order. Each shows a different type of question, and the last shows what the assistant does when it doesn't know.

**The answers below are copied unedited from the live web app** (https://fde-catalog-demo.vercel.app, tab "2 · Ask a question", which calls `/api/ask`), captured on 10 December 2026. Anything that is not in the assistant's reply is under **Say**: that is context the presenter adds, not something the assistant claims.

**Prompted Claude run.** The same five questions were also run through Claude Opus 5.5 (`claude-opus-5-5`), one fresh session per question, with no tools and no repo files. It got only this prompt (`agent/catalog_agent_prompt.txt`), the generated workbook as text, and the question:

> You are an applications engineering assistant for NVIDIA Marketplace customers and Sales. Answer from the supplied catalog. Start with the customer's decision, then give the supporting values, units, operating conditions, datasheet filename, and page where available. For a shortlist, check every stated requirement against each recommended product. If a required value is missing, say what you could not verify. Distinguish module specs from complete-system specs, base from Super mode, and measured benchmarks from peak compute. Cite only sources present in the workbook.

To rerun it, sign in to the `claude` CLI and run `PYTHONPATH=. .venv/bin/python research/tools/run_claude_catalog_demo.py`. Claude's unedited replies and a reviewer check against the workbook are at [https://github.com/f20221354/AI-Agent-for-NVIDIA-marketplace/blob/main/research/claude_catalog_demo.md](https://github.com/f20221354/AI-Agent-for-NVIDIA-marketplace/blob/main/research/claude_catalog_demo.md). Its decisions matched the hosted assistant on all five questions. The main error (Q2 said the TOPS precision wasn't stated) came from a gap in the workbook, which is now fixed in the pipeline. That page also lists two smaller overstatements, in Q3 and Q4.

Every answer in this section is from the hosted rules-based assistant, not from Claude.

### Q1. Lookup with source *(convinces the Director: "can I trust the numbers?")*
**Ask:** "What is the maximum temperature for the Jetson AGX Orin Industrial, and where does it say so?"

> According to its datasheet, the **Jetson AGX Orin Industrial** has max TTP temperature 85 °C.
>
> **From the datasheets:**
> - Jetson AGX Orin Industrial: max TTP temperature: 85 °C  · _Jetson AGX Orin Industrial datasheet, p.1_
>
> _I can compare it with another product or check it against your requirements._

**Say:** Open the PDF at page 1 and show the 85 °C live. Then add: TTP is the module's thermal transfer plate, not the air around it; the enclosure and heatsink decide the ambient rating. The assistant reports the spec under its own name and doesn't turn it into an ambient rating.

### Q2. Comparison *(convinces engineers: "it understands our products")*
**Ask:** "Compare the Jetson Orin Nano 8GB with the Jetson Orin NX 16GB."

> Main differences between **Jetson Orin Nano 8GB** and **Jetson Orin NX 16GB**: AI performance 40 TOPS vs 100 TOPS; AI performance in Super mode 67 TOPS vs 157 TOPS; memory 8 GB vs 16 GB. Both list the same form factor. Confirm pinout, power and I/O support in the carrier design guide before a swap.
>
> **From the datasheets:**
> - AI performance: 40 TOPS vs 100 TOPS
> - AI performance in Super mode: 67 TOPS vs 157 TOPS
> - FP32 compute: not stated vs 1.88 TFLOPS
> - Memory: 8 GB vs 16 GB
> - Memory bandwidth: 68 GB/s vs 102 GB/s
> - CUDA cores: 1024 vs 1024
> - DLA engines: 0 vs 2
> - Lowest power mode: 7 W vs 10 W
> - Highest power mode: 15 W vs 25 W
> - Form factor: 260-pin SO-DIMM (69.6x45mm) vs 260-pin SO-DIMM (69.6x45mm)
> Sources: Jetson Orin Nano 8GB p.1–2, Jetson Orin NX 16GB p.1–2. Ratios are published peaks, not model speed.

**Say:** Every number carries its mode (base or Super). Point at the last sentence: same form factor is not treated as a drop-in swap; it tells the engineer to confirm pinout, power and I/O.

### Q3. Search with 5 requirements *(convinces Sales: "customers find the right product")*
**Ask:** "I need a fanless box that runs at −20 °C, has 5G, takes at least 2 cameras and runs on 24 V."

> 2 products meet the checked requirements (≥ 2 cameras, runs at -20 °C, accepts 24 V, 5G, fanless). I'd go with **Vecow EAC-2100**. Its temperature rating comes with a datasheet condition ("Depends on power mode"), so confirm the power mode and load before quoting it. Seeed Studio reComputer Industrial J2012 also qualifies but is end-of-life, so avoid for new designs.
>
> **From the datasheets:**
> - Seeed Studio reComputer Industrial J2012: ⚠️ meets them, but end-of-life (≥ 2 cameras ✓ 3; runs at -20 °C ✓ -20; accepts 24 V ✓ 12/24; 5G ✓ 5G; fanless ✓ Fanless; temperature condition: Requires airflow)  · _Seeed Studio reComputer Industrial J2012 datasheet, p.1; Seeed Studio reComputer Industrial J2012 datasheet_
> - Vecow EAC-2100: ✅ meets them (≥ 2 cameras ✓ 6; runs at -20 °C ✓ -20; accepts 24 V ✓ 9/50; 5G ✓ 5G; fanless ✓ Fanless; temperature condition: Depends on power mode)  · _Vecow EAC-2100 datasheet, p.1; Vecow EAC-2100 datasheet_
> - Aetina AIB-MN33-S1: UNKNOWN (≥ 2 cameras ✓ 4; runs at -20 °C ✓ -25; accepts 24 V ✓ 12/24; 5G ✓ 5G; fanless ? not stated; temperature condition: Depends on power mode)  · _Aetina AIB-MN33-S1 datasheet, p.1; Aetina AIB-MN33-S1 datasheet_
> Can't tell (requirement not stated in datasheet): Aetina AIB-MN33-S1
>
> _Want me to check the Vecow EAC-2100 against more requirements, or explain any of these specs?_

**Say:** A value that isn't stated is never counted as a pass: the Aetina stays UNKNOWN because its cooling is not stated. The EOL Seeed box qualifies but is not recommended.

### Q4. Recommendation from a use case *(convinces Sales: protecting revenue)*
**Ask:** "I'm building a warehouse robot with 4 cameras. What should I use?"

> 2 products meet the checked requirements (not EOL, ≥ 4 cameras). I'd go with **Aetina AIB-MN33-S1** (or Vecow EAC-2100).
>
> **From the datasheets:**
> For a mobile robot: cameras, CAN bus, battery voltage, weight.
> Recommendation: Aetina AIB-MN33-S1 — 164 g, 70 TOPS (117 Super), 5G, max power consumption 78 W.
> - Aetina AIB-MN33-S1: ✅ meets them (not EOL ✓ Active; ≥ 4 cameras ✓ 4)  · _Aetina AIB-MN33-S1 datasheet_
> - Vecow EAC-2100: ✅ meets them (not EOL ✓ Active; ≥ 4 cameras ✓ 6)  · _Vecow EAC-2100 datasheet_
> - IGX Thor Developer Kit Mini: UNKNOWN (not EOL ? not stated; ≥ 4 cameras ? not stated)  · _IGX Thor Developer Kit Mini datasheet_
> - Jetson Orin Nano Super Developer Kit: UNKNOWN (not EOL ? not stated; ≥ 4 cameras ? not stated)  · _Jetson Orin Nano Super Developer Kit datasheet_
> - IGX Orin 700: UNKNOWN (not EOL ? not stated; ≥ 4 cameras ? not stated)  · _IGX Orin 700 datasheet_
> - AI Blox Blox - MX1010-1: UNKNOWN (not EOL ? not stated; ≥ 4 cameras ? not stated)  · _AI Blox Blox - MX1010-1 datasheet_
> Can't tell (requirement not stated in datasheet): IGX Thor Developer Kit Mini, Jetson Orin Nano Super Developer Kit, IGX Orin 700, AI Blox Blox - MX1010-1
>
> _Want me to compare the top two, or add a requirement (fanless, temperature, 5G, power)?_

**Say:** It recommends, says why, and lists what it couldn't check (UNKNOWN rows). Then add what an engineer would ask next: CAN bus and 12–24 V input for the motor side, and the Aetina's module (Orin NX 8GB) has no datasheet in this set. Follow up live with "Which of those has CAN bus?" to show memory.

### Q5. Not in the data *(convinces the Director: "it doesn't make things up")*
**Ask:** "How many cameras can the Jetson Orin NX 16GB module support?"

> The Jetson Orin NX 16GB datasheet doesn't state that.
>
> **From the datasheets:**
> - Jetson Orin NX 16GB: not stated in its datasheet
> Not stated in the datasheets. I won't guess; an engineer can confirm.

**Say:** No module datasheet in the set gives a camera count; it depends on the carrier board and is in NVIDIA's design guide, which would be added to the catalog in a pilot. A generic chatbot would give a confident number here.

### Closing move: their workflow end to end
**Ask:** "I need exactly two PoE ports and a 30 V input." → it selects the **Vecow EAC-2100** and shows both checks (exactly 2 PoE ✓, 30 V within 9–50 V ✓). Then click **Download this conversation (Excel)**.
**Say:** "This is the workflow: a customer asks a selection question, sees why the product qualifies, and Sales forwards the evidence, with datasheet pages, to an engineer."

### Engineer's pair: a decision, the margin, and the page *(suggested by the external reviewer)*
**Ask:** "Can the Aetina use two 12 W PoE cameras and a third 2 W PoE camera without an external switch?" → **"No."** 26 W fits the 30 W budget, but three cameras need three PoE ports and it has two. The reviewer's pick for the prospect.
**Ask:** "Does Vecow have enough GMSL inputs for four cameras?" → **"Yes"**, exactly at the limit (4 GMSL inputs). Then "…for five cameras?" → **"No."** 1 short.
**Ask:** "Does the Vecow EAC-2100 fit upright with 60 mm of vertical clearance?" → **"No."** 62 mm tall: 2 mm over, citing datasheet p.2.
**Ask:** "Can I connect two PoE cameras and still have two Ethernet ports free on the Vecow EAC-2100?" → **"Yes"** (4 ports, exactly at the limit). Change one word: "…three Ethernet ports free?" → **"No."** 1 short.
**Say:** "The customer gets a decision, the margin, and the page to check it on. Change one requirement and the decision changes with it."
**If asked "what fell short?":** a fresh reviewer question, "one Ethernet jack goes to the router; can the other two power a PoE camera each?", was answered *yes* for the Seeed J2012 (2 Ethernet ports, 1 PoE). Later ones: a PoE port reserved for future expansion was still counted as usable, and "can I count on the Neousys being in production?" got a developer-kit answer instead of "EOL". The last review found the same decision flipping with a paraphrase: "reserve one PoE port for expansion" was right, "keep one unused for maintenance" approved two cameras on the Aetina. All are fixed and in the tests now (eight wordings of that one decision), and they are why a pilot logs unanswered questions and is tested with real distributor questions before unattended use: a rules-based parser needs a rule for each new way of stating a constraint.

### Backup queries (if there's time, or if they ask "can it handle…")
Replies to these were also checked on the live app on 10 December 2026.

| Ask | What the assistant does |
|---|---|
| "Which boxes work at −20 °C?" → "Which of those are fanless?" → "Which is still Active?" | Memory across follow-ups: the shortlist narrows to the **Vecow EAC-2100** |
| "The T4000 says over 4× AGX Orin. Is that right?" | Like for like it is **2.2×** (600 vs. 275 TOPS); the 4× most likely compares FP4 TFLOPS with INT8 TOPS |
| "What is the Thor T5000's dense FP4 performance in TFLOPS?" | **Won't confirm it.** The datasheet gives 2,070 FP4 TFLOPS but never says dense or sparse, so it shows that figure as "not confirmed as dense" |
| "Can I divide Thor's 2,070 by Orin's 275 to compare AI throughput?" | **"No."** 2,070 is FP4 TFLOPS (sparsity and power mode not stated), 275 is INT8 TOPS (sparse); different measures. Suggests benchmarking at the same precision and power mode |
| "I need two MIPI camera inputs and two PoE ports." | **Aetina AIB-MN33-S1**, with both checks shown separately (2 MIPI ✓, 2 PoE ✓); products that don't state MIPI stay UNKNOWN |
| "Can two modules with the same form factor share a carrier board?" | **"Not on form factor alone."** Lists the modules per connector and the one stated pin-compatibility claim; tells the engineer to verify pinout, power and I/O |
| "Which systems are fanless and support 10 gigabit optical networking?" | Asks for clarification: it can check fanless but not the 10-gigabit optical condition, so it won't recommend on half the requirements |
| "Is the Seeed J2012 rated IP67?" | **"No."** The datasheet lists IP40 |
| "Which systems accept the entire 10–36 V range?" | Checks both ends: only the **Vecow EAC-2100** (9–50 V). "Either 10 V or 36 V" also accepts the EOL Neousys (8–35 V) |
| "Which active boxes have no PoE?" | None confirmed: Aetina and Vecow have PoE; the AI Blox doesn't state PoE, so it stays unknown |
| "Which system is second lightest?" / "Weight difference between Vecow and Seeed?" | **AI Blox, 700 g** / **Seeed is 270 g heavier** (1,570 vs 1,300 g) |
| "Which box can run from −25 °C to +75 °C?" | **Aetina**, with the datasheet condition "depends on power mode" in the recommendation |
| "Can the Seeed J2012 run at 55 °C in a sealed enclosure with no airflow?" | **"No."** 55 °C is inside its range, but the datasheet's condition is "requires airflow", and every part of the request has to hold |
| "Two cameras each need 18 W of PoE. Is the Aetina's budget sufficient?" | **"No."** 2 × 18 W = 36 W against a 30 W PoE budget, even though it has the 2 ports |
| "I have 48 V available. Which partner box weighs no more than 1 kg and accepts my supply?" | **No confirmed match**: "no more than 1 kg" is read as ≤ 1,000 g; the light boxes take only 12–24 V and the Vecow weighs 1,300 g |
| "Can the Aetina power one 8 W camera plus one 25 W camera?" | **"No."** 33 W needed against a 30 W PoE budget: 3 W short |
| "How much payload remains after installing the Seeed J2012 in a 2 kg allowance?" | **430 g** remains (2,000 − 1,570 g) |
| "Which partner boxes take 35 V and weigh no more than 1.3 kg?" → then "…less than 1.3 kg?" | **Vecow** (exactly 1,300 g) → **no product qualifies**. One word changes the answer, and the assistant follows it |
| "Two PoE cameras draw 14 W each. How much PoE budget remains on the Aetina?" | **2 W** of the 30 W budget |
| "Does a Vecow EAC-2100 fit a 1,250 g payload limit?" | **"No."** 1,300 g: 50 g over the limit |
| "Does Vecow have enough GMSL inputs for five cameras?" | **"No."** 4 GMSL inputs: 1 short (three cameras → "Yes") |
| "Can you confirm two independent CAN ports on the Aetina AIB-MN33-S1?" | **"No."** 1 CAN port: 1 short |
| "My enclosure has 55 mm of vertical clearance. Will the Seeed J2012 fit upright?" | **"No."** 57 mm tall: 2 mm over. "Which is shorter, the Neousys or the Seeed?" → Seeed, by 9 mm (57 vs 66 mm) |
| "Can I connect two PoE cameras and still have two Ethernet ports free on the Aetina?" | **"No."** The cameras use 2 of its 3 Ethernet ports, so 4 are needed: 1 short. With one port free → **"Yes"**, exactly at the limit |
| "On the Seeed J2012, one Ethernet jack goes to the router. Can the other two power a PoE camera each?" | **"No."** Needs 3 Ethernet ports (1 in use + 2), it has 2; and 1 PoE port, not 2. Same question for the Aetina → **"Yes"** |
| "If I reserve one of the two PoE ports on the Aetina for future expansion, can I connect two PoE cameras right now?" | **"No."** Needs 3 PoE ports (1 reserved + 2 now), it has 2 |
| "Can the Aetina power two PoE cameras if I keep one PoE port unused for maintenance?" | **"No."** Same as "reserve one for expansion": 3 PoE ports needed, it has 2 |
| "Which active partner box accepts 42 V and can directly connect four GMSL cameras?" | **Vecow EAC-2100**, with evidence for all three requirements (the reviewer's strongest selection answer) |
| "Can I order a Neousys NRU-120S for a new design and count on it being in production?" | **"No."** Listed as EOL |
| "How many Ethernet ports remain on the Seeed J2012 after connecting one PoE camera?" | **1 of the 2** |
| "What is the confirmed shipping cost to Pune for an Aetina?" | **Not stated** (shipping costs): it won't guess |
| "Does the Seeed J2012 provide PoE on both of its Ethernet ports?" | **"No."** PoE ports 1, Ethernet ports 2 |
| "We need four Ethernet ports, and every one must supply PoE. Does the Vecow qualify?" | **"No."** 4 Ethernet ports, but only 2 supply PoE: 2 short |
| "Does the Vecow fit a payload limit of 1.30 kg exactly?" | **"Yes"**, 1,300 g: exactly at the limit, no margin |
| "What maximum PoE budget in watts does the Vecow datasheet state?" | Says the budget **isn't stated** and won't substitute the port count or PoE standard |
| "Since the Orin Nano 8GB has 2 NVDLA engines…" | Corrects the user: the datasheet says **0** |
| "Price of the Vecow?" / "MTBF?" / "warranty?" | **Not stated**: it refuses rather than guessing |

---

## 4. Why this beats a generic chatbot: traps in their own datasheets

| Trap | What a generic chatbot would say | What the assistant says (live app) |
|---|---|---|
| The T4000 description claims "over 4× AGX Orin AI compute" | "4× faster" | About 2.2× on the stated TOPS (600 vs. 275). The 4× most likely compares FP4 TFLOPS with INT8 TOPS; the T4000's TOPS basis is not stated, so it says "published peaks only". |
| AGX Xavier 32GB: 32 TOPS (NVIDIA) vs. 22 TOPS (Neousys, which uses that module) | One of the two numbers | Both numbers, with their source and basis (22 is dense INT8) |
| The only box with 4 PoE camera ports (Neousys) is EOL | Recommends it | Flags EOL and offers alternatives |
| Module TTP 85 °C vs. ambient temperature | "Works at 85 °C" | Asked about 85 °C ambient, it says the datasheet doesn't confirm that and shows the 85 °C max TTP (plate) temperature instead |
| Base vs. Super mode (Orin NX: 100 vs. 157 TOPS, 25 vs. 40 W) | Mixes them | Gives the mode with every number |

---

## 5. Questions for Sales (before the call)

**About the business**
1. How many applications engineers do they have, roughly how many questions a week, and what is the loaded cost per hour? (This replaces the placeholder ROI.)
2. Where do questions arrive today: email, website form, distributor portal?
3. What does a website visitor do when they can't find a product: email, call, or leave?
4. Do they have a target, e.g. "cut email volume by X%"?
5. Who signs off after the Director: Sales leadership, IT, the web team?
6. **Data security:** where is their data stored, and is it used to train models? We need Rapidflare's official answer before the call.

**About the data** (gaps the pipeline found)

7. **Library size:** how many datasheets do they have in total, and in how many different layouts? (All 20 here share one layout.)
8. **Lifecycle:** status is missing for 14 of 20 products. Is there a lifecycle list we can ingest?
9. **Prices:** only 1 of 20 datasheets has a price (Orin Nano Super Developer Kit, $249). Should the agent quote prices, or hand off to Sales?
10. **EOL but still listed:** Seeed J2012 and Neousys NRU-120S are EOL but still listed on marketplaces. Should the agent still show them?
11. **Missing module datasheets:** Orin NX 8GB (inside the Aetina) and Xavier NX 8GB (inside the Vecow). Can we add those datasheets, and the camera-lane data from NVIDIA's design guides?
12. **Odd values to confirm:**
    - Does the Aetina's 78 W include its 30 W PoE budget?
    - The AI Blox dimensions (115 × 41 × 227 mm) look swapped.
    - The Seeed is "fanless" but says it "requires airflow".
    - The IGX Orin 700's 1,705 TOPS assumes the optional GPU, but its 125 W is the figure without it.
13. **Positioning:** should IGX be presented for medical use? None of the 20 datasheets mention medical.

---

## 6. Assumptions

| # | Assumption | Why it matters |
|---|---|---|
| A1 | The datasheets are correct as published. Conflicts are flagged, not resolved. | The agent cites; it doesn't overrule. |
| A2 | The 20 PDFs represent their library. | Other layouts need parser work. The README lists what breaks. |
| A3 | ROI figures are placeholders: 5 engineers, 4 h/day, 50% answered, $100/h. | Replace them with the answers to questions 1–4. |
| A4 | TOPS are published peaks. Rankings use base mode unless Super is asked for, and sparse vs. dense is stated for only 3 products. | Close TOPS rankings are not reliable. The agent says so. |
| A5 | Camera totals for boxes = MIPI + GMSL + PoE ports. | PoE ports are assumed to be used for cameras. |
| A6 | EOL products are not recommended for new designs, only offered as "EOL, here's the replacement". | This protects Sales from quoting dead parts. |
| A7 | A value that isn't stated is never counted as a pass in a search. | The agent may say "can't tell" rather than include a product. |
| A8 | The question router in this demo is rule-based, standing in for the LLM. Its first runs scored about 75–80% on wordings it hadn't seen. In production the LLM reads the question; the numbers still come only from the catalog. | Be upfront if a phrasing misses on the call. |
| A9 | No pricing, stock, warranty or benchmark data exists in the set. | The agent refuses these and routes them to Sales or an engineer. |
| A10 | Extraction stays model-free, so LLM tools like LangExtract are not used. On this layout the fixed rules are exact (501/501) and give the same output every run. | For brochures, prose-only specs and new layouts, LangExtract would only suggest values. They would be marked `llm`, checked, and approved by an engineer before reaching the catalog. |

---

## 7. Proposed next step: a pilot

| KPI | Target to agree |
|---|---|
| Accuracy on a test set of their real questions, with citations | e.g. ≥ 95% |
| Questions answered without an engineer | Baseline vs. after 4 weeks |
| Time to first answer | Hours or days → seconds |
| "Which product?" emails per week | Down vs. baseline |
| Log of unanswered questions | Reviewed weekly; feeds the catalog's gaps |
