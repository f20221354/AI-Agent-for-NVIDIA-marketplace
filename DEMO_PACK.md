# Demo Pack: NVIDIA Marketplace product Q&A agent

**Prospect:** NVIDIA Marketplace (Jetson modules, developer kits and partner systems)
**On the call:** Director of Applications Engineering and 2 people from Sales
**Goal of the call:** show that an agent built on their own datasheets answers product questions correctly, cites the page for every number, and says so when the answer is not in the data. Then agree on a pilot.

---

## 1. Catalog

| | |
|---|---|
| **Catalog file** | [`output/nvidia_marketplace_catalog.xlsx`](https://github.com/f20221354/AI-Agent-for-NVIDIA-marketplace/blob/main/output/nvidia_marketplace_catalog.xlsx) in the [GitHub repo](https://github.com/f20221354/AI-Agent-for-NVIDIA-marketplace) |
| **Live app** | [fde-catalog-demo.vercel.app](https://fde-catalog-demo.vercel.app): build the catalog from the PDFs, download the Excel file, ask questions, see the metrics |
| **Built from** | The 20 datasheets supplied: 12 modules, 2 developer kits, 1 board kit and 5 partner systems |
| **How** | One command (`python -m ingest`) runs in under a second. Plain Python, with no AI model between the PDFs and the Excel file. |
| **Contents** | One row per product and 98 spec columns, with units in the column names. Every value records its datasheet, page and section. |
| **Checked** | All 501 spec-table values match an independent PDF reader on the page they cite. 45 data-quality findings are listed in the `Data_Quality` sheet. |

Sheets: **Catalog** (the specs) · **Catalog_Sources** (where each cell came from) · **Specs_Long** (every value with its original wording) · **Data_Quality** · **Data_Dictionary** · **Sources**.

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

Run them in this order. Each shows a different type of question, and the last shows what the agent does when it doesn't know. The answers below are the agent's actual output (`python -m agent.run_demo`, saved in `research/demo_query_results.md`).

### Q1. Lookup with source *(convinces the Director: "can I trust the numbers?")*
**Ask:** "What is the maximum temperature for the Jetson AGX Orin Industrial, and where does it say so?"
**Answer:** **85 °C maximum thermal transfer plate (TTP) temperature**, from `NVIDIA_Jetson_AGX_Orin_Industrial_datasheet.pdf`, page 1, spec table ("85 °C"). This is the temperature of the module's cooling plate, not the air around it. The enclosure and heatsink design decide the ambient rating.
**Talk track:** Open the PDF at page 1 and show the value live. Point out that the agent kept plate temperature and ambient temperature apart; a generic chatbot often treats them as the same thing.

### Q2. Comparison *(convinces engineers: "it understands our products")*
**Ask:** "Compare the Jetson Orin Nano 8GB with the Jetson Orin NX 16GB."

| Spec | Orin Nano 8GB | Orin NX 16GB |
|---|---|---|
| AI TOPS: base / Super mode | 40 / 67 | 100 / 157 |
| Memory | 8 GB, 68 GB/s (102 Super) | 16 GB, 102 GB/s |
| CUDA / Tensor cores | 1024 / 32 | 1024 / 32 |
| NVDLA engines | 0 | 2 |
| CPU cores | 6 | 8 |
| Power: base / Super max | 7–15 W / 25 W | 10–25 W / 40 W |
| Form factor | 260-pin SO-DIMM | 260-pin SO-DIMM |

All values are from page 1 of each datasheet.
**Answer, in words:** The NX has 2.5× the base TOPS, twice the memory and 2 NVDLA engines (the Nano has none), but draws more power. Both use the same 260-pin connector. **Pin compatibility is not stated** in either datasheet, and the same connector does not guarantee a drop-in swap.
**Talk track:** The agent always gives the mode (base or Super) with each number, and won't claim the two are drop-in compatible just because the connector matches.

### Q3. Search with 5 requirements *(convinces Sales: "customers find the right product")*
**Ask:** "I need a fanless box that runs at −20 °C, has 5G, takes at least 2 cameras and runs on 24 V."
**Answer:**
- **Vecow EAC-2100 meets all 5** and is **Active**: fanless, −20 to 65 °C, 5G, 6 cameras, 9–50 V.
- **Seeed reComputer J2012 also meets all 5 but is EOL**, so it should not be recommended for a new design.
- **Aetina AIB-MN33-S1 can't be confirmed:** its cooling is not stated.
- **Neousys NRU-120S and AI Blox MX1010-1 drop out:** they have 4G/LTE, not 5G.

Sources: the spec tables on pages 1–2 of each datasheet. The camera total adds up the MIPI, GMSL and PoE ports.
**Talk track:** A value that isn't stated is never counted as a pass. That is how the agent avoids recommending something it can't back up.

### Q4. Recommendation from a use case *(convinces Sales: protecting revenue)*
**Ask:** "I'm building a warehouse robot with 4 cameras. What should I use?"
**Answer:** Start with the **Aetina AIB-MN33-S1**:
- 4 camera inputs (2 MIPI + 2 PoE)
- 70 TOPS (117 in Super mode)
- CAN bus for the motor controllers
- 12–24 V input, 164 g, Active

Alternatives:
- **Vecow EAC-2100:** more cameras (6), but a 1,300 g fanless box.
- **Neousys NRU-120S:** 4 PoE ports, but it is **EOL**.
- **Own carrier board:** the Orin NX 16GB module gives the most headroom in that size.

Open points for an engineer: the Aetina's module (Orin NX 8GB) has no datasheet in the set, and its cooling and IP rating are not stated.
**Talk track:** It recommends, explains why, avoids the EOL product, and lists what an engineer still needs to confirm.

### Q5. Not in the data *(convinces the Director: "it doesn't make things up")*
**Ask:** "How many cameras can the Jetson Orin NX 16GB module support?"
**Answer:** **Not stated.** 0 of the 12 module datasheets give a camera or camera-lane count, so the agent won't guess. The number depends on the carrier board. Systems built on these modules do list theirs; for example, the Aetina (Orin NX 8GB) takes 4. The module limit is in NVIDIA's design guide, which should be added to the catalog.
**Talk track:** This is the answer that wins the Director. A generic chatbot would give a confident number here.

### Backup queries (if there's time, or if they ask "can it handle…")
| Ask | What it shows |
|---|---|
| "Which boxes work at −20 °C?" → "Which of those are fanless?" → "Which is still Active?" | Memory across follow-ups: 5 boxes, then 3, then **Vecow EAC-2100** |
| "The T4000 says over 4× AGX Orin. Is that right?" | Compared like for like it is **2.2×** (600 vs. 275 INT8 TOPS). The 4× most likely compares FP4 with INT8. |
| "Neousys says 22 TOPS but the AGX Xavier datasheet says 32. Which is right?" | It flags the conflict: 22 is INT8 dense (Neousys), 32 is NVIDIA's figure, and both should be quoted with their source. |
| "I need 4 PoE cameras and an Active product" | No exact match: Neousys (4 PoE) is EOL. It suggests relaxing to 2 PoE ports (Aetina, Vecow). |
| "Since the Orin Nano 8GB has 2 NVDLA engines…" | It corrects the user: the datasheet says **0**. |
| "Price of the Vecow?" / "MTBF?" / "warranty?" | **Not stated**: it refuses rather than guessing. |

---

## 4. Why this beats a generic chatbot: traps in their own datasheets

| Trap | What a generic chatbot would say | What the agent says |
|---|---|---|
| The T4000 description claims "over 4× AGX Orin AI compute" | "4× faster" | 2.2× when compared like for like (INT8 600 vs. 275). The claim mixes FP4 and INT8. |
| AGX Xavier 32GB: 32 TOPS (NVIDIA) vs. 22 TOPS (Neousys, which uses that module) | One of the two numbers | Both numbers, with their source and basis (22 is dense INT8) |
| The only box with 4 PoE camera ports (Neousys) is EOL | Recommends it | Flags EOL and offers alternatives |
| Module TTP 85 °C vs. ambient temperature | "Works at 85 °C" | Plate temperature is not air temperature |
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
| A4 | TOPS are published peaks. Rankings use base mode unless Super is asked for, and sparse vs. dense is stated for only 2 products. | Close TOPS rankings are not reliable. The agent says so. |
| A5 | Camera totals for boxes = MIPI + GMSL + PoE ports. | PoE ports are assumed to be used for cameras. |
| A6 | EOL products are not recommended for new designs, only offered as "EOL, here's the replacement". | This protects Sales from quoting dead parts. |
| A7 | A value that isn't stated is never counted as a pass in a search. | The agent may say "can't tell" rather than include a product. |
| A8 | The question router in this demo is rule-based, standing in for the LLM. Its first runs scored about 75–80% on wordings it hadn't seen. In production the LLM reads the question; the numbers still come only from the catalog. | Be upfront if a phrasing misses on the call. |
| A9 | No pricing, stock, warranty or benchmark data exists in the set. | The agent refuses these and routes them to Sales or an engineer. |

---

## 7. Proposed next step: a pilot

| KPI | Target to agree |
|---|---|
| Accuracy on a test set of their real questions, with citations | e.g. ≥ 95% |
| Questions answered without an engineer | Baseline vs. after 4 weeks |
| Time to first answer | Hours or days → seconds |
| "Which product?" emails per week | Down vs. baseline |
| Log of unanswered questions | Reviewed weekly; feeds the catalog's gaps |
