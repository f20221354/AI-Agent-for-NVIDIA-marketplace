# FAQ answer book: P0, P1, P2 with the real numbers

Every answer below uses the **actual values from the 20 datasheets** (each is 1 page for NVIDIA products and 2 pages for partner systems). This is what the agent should say, so it doubles as the **test set** for checking the agent.

Builds on [master_question_table.md](master_question_table.md).

## The data in numbers

| | |
|---|---|
| Datasheets | **20** PDFs, **25** pages |
| Products | **12** modules · **3** NVIDIA kits · **5** partner systems |
| Spec values extracted | **466** (each with datasheet + page) |
| Different spec attributes | **~77** (e.g. TOPS, PoE ports, IP rating) |
| Catalog fill rate | ~466 of 1,540 cells (**~30%**): most specs apply to only some products |
| AI performance range | **21 → 1,035 TOPS** (49×) |
| Power range | **5 W → 130 W** |
| Memory range | **4 GB → 128 GB** |
| Products marked EOL | **3** (TX2, Neousys NRU-120S, Seeed J2012) |
| Products with no lifecycle status | **14 of 20** |

Legend: ✅ answerable · ⚠️ partly · ❌ not in our PDFs. Personas: 🛠️ Designer · 🏭 Integrator · 🎓 Beginner · 🔄 Upgrader · 💼 Sales · 👔 Director

---

# P0: every day

## Product questions

### #1 How many TOPS does each module have? ✅ (🛠️💼👔)

| Product | Base TOPS | Super mode TOPS | Other AI figure |
|---|---|---|---|
| Jetson AGX Thor T5000 | **1,035** | – | 2,070 FP4 TFLOPS |
| IGX Orin 700 (board kit) | **1,705** (incl. optional dGPU) | – | – |
| Jetson T4000 | **600** | – | 1,200 FP4 TFLOPS |
| Jetson AGX Orin 64GB | **275** | – | – |
| Jetson AGX Orin Industrial | **248** | – | – |
| Jetson AGX Orin 32GB | **200** (INT8 sparse) | **241** | – |
| Jetson Orin NX 16GB | **100** | **157** | – |
| Jetson Orin Nano 8GB | **40** | **67** | – |
| Jetson AGX Xavier 32GB | **32** | – | – |
| Jetson Xavier NX 16GB | **21** | – | – |
| IGX T5000 | not stated | – | 2,070 FP4 TFLOPS |
| Jetson TX2 | not stated | – | 0.666 FP32 TFLOPS (1.33 FP16 in description) |
| Jetson Nano | not stated | – | 0.236 FP32 TFLOPS (472 GFLOPS FP16 in description) |

### #2 What's the power range of each module? ✅ (🛠️💼👔)

| Module | Base | Super mode |
|---|---|---|
| Jetson Nano | **5–10 W** | – |
| Jetson Orin Nano 8GB | **7–15 W** | 7–25 W |
| Jetson TX2 | **7.5–15 W** | – |
| Jetson Xavier NX 16GB | **10–20 W** | – |
| Jetson Orin NX 16GB | **10–25 W** | 10–40 W |
| Jetson AGX Xavier 32GB | **10–30 W** | – |
| Jetson AGX Orin 32GB | **15–40 W** | 15–60 W |
| Jetson AGX Orin 64GB | **15–60 W** | – |
| Jetson AGX Orin Industrial | **15–75 W** | – |
| Jetson T4000 | **40–70 W** | – |
| Jetson AGX Thor T5000 / IGX T5000 | **40–130 W** | – |

### #3 How much memory? ✅ 19 of 20 (🛠️🎓💼👔)

| Memory | Products |
|---|---|
| **4 GB** LPDDR4 | Jetson Nano |
| **8 GB** | TX2 (LPDDR4), Orin Nano 8GB, Orin Nano Super Dev Kit (LPDDR5), Aetina AIB-MN33-S1, Vecow EAC-2100 |
| **16 GB** | Xavier NX 16GB (LPDDR4x), Orin NX 16GB (LPDDR5), Seeed J2012 |
| **32 GB** | AGX Xavier 32GB (LPDDR4x), AGX Orin 32GB (LPDDR5), Neousys NRU-120S |
| **64 GB** | AGX Orin 64GB, AGX Orin Industrial, IGX Orin 700 (LPDDR5, ECC), T4000 (LPDDR5X) |
| **128 GB** LPDDR5X | AGX Thor T5000, IGX T5000, IGX Thor Dev Kit Mini |
| not stated | AI Blox MX1010-1 (its Jetson Nano family module has 4 GB) |

### #4 Operating temperature of each box? ✅ (🏭💼👔)

| Product | Min | Max | Condition |
|---|---|---|---|
| Aetina AIB-MN33-S1 | **−25 °C** | **80 °C** | depends on power mode |
| Neousys NRU-120S | **−25 °C** | **70 °C** | depends on power mode and peripherals |
| Vecow EAC-2100 | **−20 °C** | **65 °C** | depends on power mode |
| AI Blox MX1010-1 | **−25 °C** | **60 °C** | – |
| Seeed reComputer J2012 | **−20 °C** | **60 °C** | requires airflow |
| Orin Nano Super Dev Kit | **0 °C** | **35 °C** | office only |

### #5 Which modules run under 15 W? ✅ (🛠️👔)
- **Jetson Nano:** 5–10 W, 4 GB, 0.236 FP32 TFLOPS
- **Jetson Orin Nano 8GB:** 7–15 W, **40 TOPS** (67 TOPS if you allow 25 W Super mode) ← best choice
- **Jetson TX2:** 7.5–15 W, ⚠️ **EOL**, don't use in new designs

### #6 Which boxes work at −20 °C or colder? ✅ (🏭👔)
All 5 partner systems. **Down to −25 °C:** Aetina, Neousys (EOL), AI Blox. **Down to −20 °C:** Vecow, Seeed (EOL).

### #7 LAN ports and speed? ✅ (🏭👔)

| Product | Ethernet ports | Speed | Of which PoE |
|---|---|---|---|
| Neousys NRU-120S | **4** | 1GbE | **4** (802.3at) |
| Vecow EAC-2100 | **4** | 1GbE | **2** (802.3at) |
| Aetina AIB-MN33-S1 | **3** | 1GbE | **2** (802.3af, 30 W total) |
| Seeed reComputer J2012 | **2** | 1GbE | **1** (802.3af) |
| AI Blox MX1010-1 | **1** | 1GbE | yes (count not stated) |
| IGX Thor Dev Kit Mini | 1 QSFP | **25GbE** | – |
| Orin Nano Super Dev Kit | not stated | 1GbE | – |

### #8 Module, kit or ready-to-use? ⚠️ (🏭🎓👔)
- **12 modules** (need a carrier board): Nano, TX2, Xavier NX 16GB, AGX Xavier 32GB, Orin Nano 8GB, Orin NX 16GB, AGX Orin 32GB / 64GB / Industrial, T4000, AGX Thor T5000, IGX T5000
- **2 developer kits:** Orin Nano Super Dev Kit (**$249**), IGX Thor Dev Kit Mini
- **1 board kit:** IGX Orin 700
- **5 ready-to-deploy systems:** AI Blox, Aetina, Neousys, Seeed, Vecow (⚠️ type derived by the pipeline: these PDFs have no "Device Type" row)

### #9 Which module is inside each box? ⚠️ (💼👔)

| Box | Module inside | Precision |
|---|---|---|
| Aetina AIB-MN33-S1 | **Jetson Orin NX 8GB** | exact |
| Neousys NRU-120S | **Jetson AGX Xavier 32GB** | exact |
| Seeed reComputer J2012 | **Jetson Xavier NX 16GB** | exact |
| Vecow EAC-2100 | Jetson **Xavier NX** family, 8 GB | family only |
| AI Blox MX1010-1 | Jetson **Nano** family | family only |
| Orin Nano Super Dev Kit | Orin Nano 8GB-class (8 GB) | from specs |
| IGX Thor Dev Kit Mini | **IGX T5000** | description |

### #10 How many cameras can each box take? ⚠️ (🏭👔)

| Box | MIPI CSI | GMSL (long cable) | PoE (IP cameras) | Total dedicated |
|---|---|---|---|---|
| Vecow EAC-2100 | – | **4** | **2** | **6** |
| Aetina AIB-MN33-S1 | **2** | – | **2** | **4** |
| Neousys NRU-120S | – | – | **4** | **4** (EOL) |
| Seeed reComputer J2012 | **2** | – | **1** | **3** (EOL) |
| AI Blox MX1010-1 | – | – | yes, 1 port | **1** |

(USB cameras come on top: USB ports are 1 / 4 / 4 / 5 / 6.)

## Business questions (P0)

### A1 "Can my team trust its numbers?" ✅ (👔🛠️)
- **466 values**, every one traced to **datasheet + page**
- Conflicts aren't hidden: they're listed in a Data_Quality sheet (see A8)
- **On the call:** ask any spec, then open the PDF on the cited page and check it live

### A2 "What does it do when it doesn't know?" ✅ (👔)
It says so and routes to an engineer. Our data has **11 known gaps** (price, stock, camera lanes per module…). On each, the agent answers *"not in the datasheets"* instead of guessing.

### A3 "How much time will it save my team?" ⚠️ (👔)
- **Answer time:** from hours/days (email) → **seconds**
- **Coverage:** **70%** of everyday (P0) questions fully answerable today, **100%** once the pipeline derives 3 fields
- **Illustrative:** 5 engineers × 4 h/day × 50% handled × 230 days = **2,300 hours/year ≈ 1.2 engineers**

### A4 "How much money will it save us?" ⚠️ (👔)

| Loaded cost per engineer-hour | Saved per year (2,300 h) |
|---|---|
| $75 | **$172,500** |
| $100 | **$230,000** |
| $125 | **$287,500** |

Formula: `engineers × hours/day × % answered × 230 days × cost/hour`. Placeholders until we get their numbers. **Cost savings only**: revenue upside not counted.

### A5 "Why you, not the generic chatbot?" ✅ (👔💼)
Three real traps in *their own* data that a generic bot falls into:
1. **"T4000 has over 4× AGX Orin AI compute"** (T4000 description). That's 1,200 **FP4** TFLOPS vs. 275 **INT8** TOPS. Like for like it's **600 vs. 275 TOPS = 2.2×**. We show both and explain.
2. **The same AGX Xavier 32GB module is 32 TOPS** in NVIDIA's datasheet but **22 TOPS** ("INT8 dense") in the Neousys datasheet. A generic bot picks one number; we show both with sources.
3. **"Best box for 4 PoE cameras?"** The only exact match (Neousys, 4× PoE) is **EOL**. We flag it and offer Active alternatives.

---

# P1: every week, costly if wrong

## Product questions

### #11 Are the TOPS sparse or dense? ⚠️
Stated for only **2 of 17** products: AGX Orin 32GB = **INT8 sparse**; Neousys = **INT8 dense**. Sparse is about **2×** dense (NVIDIA: AGX Orin 64GB = 275 sparse / 138 dense). The other 15 don't say.

### #12 What does Super mode give me? ⚠️

| Product | TOPS | Power | Other |
|---|---|---|---|
| Orin Nano 8GB | 40 → **67** (**+68%**) | 15 → **25 W** | bandwidth 68 → **102 GB/s** |
| Orin NX 16GB | 100 → **157** (**+57%**) | 25 → **40 W** | FP32 1.88 → **2.4 TFLOPS** |
| AGX Orin 32GB | 200 → **241** (**+21%**) | 40 → **60 W** | – |
| Aetina AIB-MN33-S1 | 70 → **117** (**+67%**) | max **78 W** system | FP32 1.56 → **2.4** |

⚠️ Not in the PDFs: what's needed to enable it (per NVIDIA, a higher power budget, possibly a carrier/thermal redesign, and JetPack 6.2). Aetina ships with **JetPack 6.2**.

### #13 Thor vs. AGX Orin: how much faster? ⚠️

| | AGX Orin 64GB | T4000 | AGX Thor T5000 | Thor vs. Orin |
|---|---|---|---|---|
| INT8 TOPS | 275 | 600 | 1,035 | **3.8×** |
| FP4 TFLOPS | – | 1,200 | 2,070 | not comparable |
| FP32 TFLOPS | 5.3 | 4.7 | 8.064 | **1.5×** |
| Memory | 64 GB | 64 GB | 128 GB | **2×** |
| Bandwidth | 204.8 GB/s | 273 GB/s | 273 GB/s | **1.33×** |
| Power | 15–60 W | 40–70 W | 40–130 W | up to **2.2×** |
| CUDA cores | 2,048 | 1,536 | 2,560 | 1.25× |

### #14 Can it run an LLM / how many streams at 30 fps? ❌
No benchmarks in our PDFs. The agent can give the inputs that matter (memory **4–128 GB**, bandwidth **25.6–273 GB/s**) but must not invent fps or model sizes.

### #15 What input voltage does each box take? ✅

| Box | Input | 24 V vehicle/factory? |
|---|---|---|
| Vecow EAC-2100 | **9–50 V** (widest) | ✅ |
| Neousys NRU-120S | **8–35 V** | ✅ |
| Aetina, Seeed, AI Blox | **12–24 V** | ✅ (at the top of the range) |

### #16 Can I use the dev kit in production? ❌
Not in our PDFs. The one datasheet hint: the Orin Nano Super Dev Kit is rated **0–35 °C** only, versus −25 to 80 °C for the Aetina box built on a production Orin NX module.

### #17 How many cameras can each module support? ❌
No camera lane counts in **any of the 12** module datasheets. → Ask the prospect for design guides.

### #18 Can it run at 70 °C ambient? ⚠️
- **Boxes rated to 70 °C+:** Aetina (**80 °C**, Active), Neousys (**70 °C**, EOL). Vecow 65 °C, AI Blox and Seeed 60 °C fall short.
- **Modules** only give chip/plate limits, which are **not** ambient: TTP 75–85 °C (AGX Orin Industrial highest at **85 °C**), junction 90–115 °C.

### #19 Which box powers 4 PoE cameras? ✅
**Only Neousys NRU-120S** (4× 802.3at PoE+), and it's **EOL**. Active alternatives: **Vecow EAC-2100** (2 PoE + 4 GMSL = 6 cameras) or **Aetina** (2 PoE, 30 W budget + 2 MIPI = 4 cameras).

### #20 4G / 5G / Wi-Fi? ✅

| Box | Cellular | Wi-Fi/BT |
|---|---|---|
| Aetina, Seeed, Vecow | **5G** | Aetina ✅, Seeed ✅, Vecow not stated |
| AI Blox, Neousys | **4G/LTE** | ✅ |

### #21 What connector does each module use? ⚠️

| Connector | Size | Modules |
|---|---|---|
| **260-pin SO-DIMM** | 69.6 × 45 mm | Nano, Xavier NX 16GB, Orin Nano 8GB, Orin NX 16GB |
| **699-pin B2B** | 100 × 87 mm | AGX Xavier 32GB, AGX Orin 32GB / 64GB / Industrial, IGX T5000 |
| **400-pin B2B** | 50 × 87 mm | TX2 |
| not stated | – | T4000, AGX Thor T5000 |

### #22 Orin Nano 8GB vs. Orin NX 16GB: can I swap them? ⚠️

| | Orin Nano 8GB | Orin NX 16GB | Difference |
|---|---|---|---|
| TOPS (base / Super) | 40 / 67 | 100 / 157 | **2.3–2.5×** |
| Memory | 8 GB | 16 GB | **2×** |
| Bandwidth (Super) | 102 GB/s | 102 GB/s | same |
| CPU cores | 6 | 8 | +2 |
| NVDLA engines | **0** | **2** | NX only |
| Power (Super) | 7–25 W | 10–40 W | carrier must supply up to **40 W** |
| Connector | 260-pin SO-DIMM | 260-pin SO-DIMM | same |

The dev kit description says its carrier is "compatible with all Orin NX/Orin Nano modules", so **yes, if your board can supply 40 W**.

### #23 Can an Orin module go on my Xavier NX / Nano board? ❌
Same 260-pin connector, but pin compatibility isn't in our PDFs. The agent must **not** say "same connector = drop-in".

### #24 Which products are EOL? ⚠️

| Status | Products |
|---|---|
| **EOL** | Jetson TX2, Neousys NRU-120S, Seeed reComputer J2012 |
| **Active** | Aetina AIB-MN33-S1, Vecow EAC-2100 |
| **Long-term** | IGX Orin 700: 10-year lifecycle, **until 2033** |
| **Not stated** | the other **14** |

### #25 What replaces my EOL product? ⚠️ (reasoned, not stated)

| EOL product | Suggested replacement | Why | Watch out |
|---|---|---|---|
| **Seeed J2012** (Xavier NX, 21 TOPS) | **Aetina AIB-MN33-S1** | Active, **117 TOPS (5.6×)**, 5G, 2 MIPI, −25 to 80 °C, JetPack 6.2 | 1 fewer USB; IP rating not stated |
| **Neousys NRU-120S** (AGX Xavier, 22 TOPS, 4 PoE) | **Vecow EAC-2100** | Active, 4 LAN, 2 PoE + 4 GMSL, 9–50 V | 2 fewer PoE ports; 21 TOPS |
| **Jetson TX2** (0.666 FP32 TFLOPS) | **Orin Nano 8GB** or **Orin NX 16GB** | 40–157 TOPS, same 7–15 W class (Orin Nano) | 400-pin → 260-pin: **new carrier board** needed |

### #26 IP rating? ⚠️
**AI Blox: IP67** (dustproof, waterproof to 1 m) · **Seeed: IP40** (indoor) · Aetina, Neousys, Vecow: not stated.

### #27 Fanless? ⚠️
**Fanless:** AI Blox, Seeed, Vecow · **Fan or fanless:** Neousys · **Not stated:** Aetina.

### #48 Price? ❌
Only **1 of 20**: Orin Nano Super Dev Kit **$249**.

### #49 Stock / lead time? ❌
**0 of 20.**

## Business questions (P1)

### A6 "Will it recommend parts we no longer sell?" ⚠️
It flags the **3 EOL** products and steers to Active ones. But **14 of 20** have no status, so we need their lifecycle list.

### A7 "How do we add new datasheets?" ✅
One command re-runs the pipeline: **20 PDFs → 1 Excel catalog** in a single run, no manual steps. (Run time to be measured once built.)

### A8 "What if datasheets conflict or have gaps?" ✅
The pipeline checks every build automatically and lists the results in the **Data_Quality** sheet: **45 findings (9 warnings, 36 info)**. The main ones:

| # | Finding | Type |
|---|---|---|
| 1 | T4000: "**over 4×** AGX Orin AI compute" vs. **2.2×** like for like (600 vs. 275 INT8 TOPS; the 4× likely compares FP4 with INT8) | Claim |
| 2 | AGX Xavier 32GB: **32 TOPS** (NVIDIA) vs. **22 TOPS dense** (Neousys NRU-120S) | Cross-document |
| 3 | Orin Nano 8GB and Orin NX 16GB: descriptions quote **Super-mode** power (7–25 W, 10–40 W); tables give base mode (7–15 W, 10–25 W) | Description vs. table |
| 4 | Seeed J2012: description says "PoE opt", table lists **1** PoE port: confirm which SKU | Description vs. table |
| 5 | Aetina (Orin NX 8GB), Vecow (Xavier NX 8GB), IGX Orin 700: no datasheet for the module inside | Gap |
| 6 | AI Blox MX1010-1: no TOPS and no memory stated | Gap |
| 7 | TOPS basis (sparse / dense) stated for only **2 of 15** products with TOPS | Gap |
| 8 | Lifecycle status missing for **14 of 20**; 3 are EOL (TX2, Neousys, Seeed) | Gap |
| 9 | 19 values come from the description, not the table (price, part number, CPU model, functional safety…): each is marked | Info |

Correction to the earlier hand count: Aetina's USB count (4 = 3 Type-A + 1 OTG Type-C) and Seeed's Ethernet count match their tables, so they are not conflicts.

### A9 "Will it help us sell more?" ⚠️
- **3 EOL products** → each EOL question becomes a replacement lead (#25)
- Every recommendation names a product a customer would otherwise have emailed about
- Impact isn't measured yet: propose quote-request rate as a pilot KPI

### A10 "How long to go live?" ⚠️
All 20 datasheets share **1 layout** (title, description, 3-column spec table), so one parser covers them. Time to go live depends on how many layouts their full library has: ask.

### A11 "How do we measure success?" ✅

| KPI | Proposed target |
|---|---|
| Accuracy on a test set of their real questions | **≥ 95%** correct with citation |
| Questions answered without an engineer | baseline → **50%+** |
| Time to first answer | hours/days → **< 10 seconds** |
| "Which product?" emails per week | **down** vs. baseline |

---

# P2: sometimes

## Product questions

| # | Question | Answer from our datasheets | |
|---|---|---|---|
| 28 | Total power draw of a box? | **Aetina 78 W** max, **Neousys 30 W** max; other 3 not stated | ⚠️ |
| 29 | Memory bandwidth? | Nano **25.6** · TX2 / Xavier NX **59.7** · Orin Nano **68** (102 Super) · Orin NX **102** · AGX Xavier **136.5** · AGX Orin (all 3) **204.8** · T4000 / Thor / IGX T5000 **273** GB/s | ✅ |
| 30 | Which carrier boards fit? | Only hint: Orin Nano Super Dev Kit carrier fits **all Orin NX / Orin Nano** modules | ⚠️ |
| 31 | Max temperature at full load? | Aetina, Vecow: "depends on power mode"; Neousys: "+ installed peripherals"; Seeed: "requires airflow" | ⚠️ |
| 32 | Box for GMSL cameras? | **Vecow EAC-2100: 4 GMSL** (Fakra-Z) | ✅ |
| 33 | Encode/decode streams? | Not stated (Thor description: "dual NVDEC/NVENC" only) | ❌ |
| 34 | PoE standard per box? | **802.3at** (PoE+): Neousys ×4, Vecow ×2 · **802.3af**: Aetina ×2 (**30 W** total), Seeed ×1 · AI Blox: not stated | ⚠️ |
| 35 | AGX Orin Industrial vs. AGX Orin 64GB? | Pin-compatible. **248 vs. 275 TOPS** (−10%), TTP **85 vs. 80 °C**, power **15–75 vs. 15–60 W**, FP32 **4.8 vs. 5.3** | ✅ |
| 36 | Size and weight? | Aetina **128×96.75×27.44 mm, 164 g** · AI Blox **115×41×227.2 mm, 700 g** · Vecow **106.2×150×62 mm, 1,300 g** · Seeed **155×159×57 mm, 1,570 g** · Neousys **173×230×66 mm, 2,700 g** · IGX Thor Kit Mini **243.19×112.4×56.88 mm** | ✅ |
| 37 | Available until? | Only **IGX Orin 700: 2033** | ❌ |
| 38 | JetPack version? | Aetina **6.2** · Seeed **5.1.3** · Neousys **4.4**; others not stated | ⚠️ |
| 39 | Shock / vibration? | Seeed **50G** shock, **3 Grms** vibration · Aetina **10 G**, **1 Grms** · Neousys & Vecow **MIL-STD-810G** · AI Blox **EN 60068-2-6/-27** | ✅ |
| 40 | Railway certified? | **Vecow only: EN50155, EN50121-3-2** | ✅ |
| 41 | Certifications? | Seeed **6** (CE, FCC, KC, REACH, RoHS, UKCA) · Neousys **5** (CE, FCC A, EN 55032, EN 55035, MIL-STD-810G) · Vecow **4** · Aetina **3** (CE, FCC A, UKCA) · AI Blox **1** (CE) | ✅ |
| 42 | Functional safety? | IGX Orin 700 (functional safety), IGX T5000 (optional), IGX Thor Dev Kit Mini (safety MCU): descriptions only | ⚠️ |
| 43 | Mounting? | Seeed **4 options** (desktop, DIN rail, wall, VESA) · Vecow wall + DIN rail · Neousys wall · Aetina, AI Blox not stated | ⚠️ |

## Business questions (P2)

| # | Question | Answer | |
|---|---|---|---|
| A12 | Can we see what customers ask? | Not built. Pilot would log every question, including the **11 known gap types** | ❌ |
| A13 | Can it hand off to engineers? | Yes, as a message with the question and what it couldn't find | ⚠️ |
| A14 | Scale to thousands of datasheets? | One layout parser handles **20 of 20** today; new layouts need a new parser or LLM-assisted extraction (outside the pipeline) | ⚠️ |
| A15 | Website and Sales tools? | Same catalog behind both: website chat + internal assistant | ⚠️ |
| A16 | Cost? | Sales handles | ❌ |

---

## Scorecard

| Level | Questions | ✅ | ⚠️ | ❌ |
|---|---|---|---|---|
| P0 product | 10 | 7 | 3 | 0 |
| P0 business | 5 | 3 | 2 | 0 |
| P1 product | 19 | 3 | 10 | 6 |
| P1 business | 6 | 3 | 3 | 0 |
| P2 product | 16 | 7 | 7 | 2 |
| P2 business | 5 | 0 | 3 | 2 |
| **Total (P0–P2)** | **61** | **23** | **28** | **10** |

(P3: 4 more questions, see master table.)
