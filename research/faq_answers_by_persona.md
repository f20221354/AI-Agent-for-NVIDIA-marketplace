# FAQ answers by persona (P0 / P1 / P2, with real numbers)

Same answers as [faq_answer_book.md](faq_answer_book.md), regrouped so each persona sees **their own** priorities. Priorities come from [master_question_table.md](master_question_table.md).

Legend: ✅ answerable · ⚠️ partly · ❌ not in our PDFs · n/s = not stated · # = question number in the master table

## Overview

| Persona | Who | P0 questions | P0 coverage (✅ / ⚠️ / ❌) | Verdict | Best demo moment |
|---|---|---|---|---|---|
| 👔 **Director** (buyer on the call) | Runs the team that answers every email | 39 | **22 / 15 / 2** | Strong | Open a PDF and verify a value live; show the Metrics tab (75% on unseen wording); show the money formula |
| 💼 **Sales / Distributor** | Quotes and sells | 10 | **6 / 4 / 0** | Strong | 4 PoE cameras → only match is EOL → replacement |
| 🏭 **Integrator** | Installs AI boxes in factories, trains, outdoors | 7 | **5 / 2 / 0** | Strong | "4 cameras on a train at −20 °C" → Vecow |
| 🛠️ **Designer** | Builds own hardware with a module | 9 | **5 / 3 / 1** | Medium | Orin Nano vs. Orin NX swap; the T4000 "4×" trap |
| 🎓 **Beginner** | Student, startup, evaluator | 5 | **1 / 1 / 3** | Weak | "Cheapest way to start?" → $249 dev kit |
| 🔄 **Upgrader** | Has EOL products in the field | 4 | **0 / 3 / 1** | Weakest | "Seeed J2012 is EOL, what now?" → Aetina, 5.6× TOPS |

---

## 🏭 System integrator: "Which box survives my site and connects my cameras?"

Buys **partner systems** for factories, cities, railways, farms.

### P0 (7): ✅ 5 · ⚠️ 2 · ❌ 0
| # | Question | Answer from the datasheets | |
|---|---|---|---|
| 4 | Operating temperature? | Aetina **−25 to 80 °C** · Neousys **−25 to 70 °C** (EOL) · Vecow **−20 to 65 °C** · AI Blox **−25 to 60 °C** · Seeed **−20 to 60 °C** (EOL) | ✅ |
| 6 | Works at −20 °C or colder? | **All 5**; Aetina, Neousys, AI Blox down to **−25 °C** | ✅ |
| 7 | LAN ports? | Neousys **4** · Vecow **4** · Aetina **3** · Seeed **2** · AI Blox **1** (all 1GbE) | ✅ |
| 8 | Module or ready-to-use box? | **5** ready-to-deploy boxes; the **12** modules need a carrier board | ⚠️ |
| 10 | How many cameras? | Vecow **6** (4 GMSL + 2 PoE) · Aetina **4** (2 MIPI + 2 PoE) · Neousys **4** PoE (EOL) · Seeed **3** (EOL) · AI Blox **1** | ⚠️ |
| 15 | Input voltage / 24 V? | Vecow **9–50 V** · Neousys **8–35 V** · Aetina, Seeed, AI Blox **12–24 V**; all take 24 V | ✅ |
| 19 | Box for 4 PoE cameras? | **Only Neousys** (4× PoE+), and it's **EOL** → Vecow (6 cameras) or Aetina (4) | ✅ |

### P1 (12): ✅ 7 · ⚠️ 4 · ❌ 1
| # | Question | Answer | |
|---|---|---|---|
| 1 | AI performance of each box? | Aetina **70 / 117** (Super) TOPS · Neousys **22** · Seeed **21** · Vecow **21** · AI Blox n/s (0.236 FP32 TFLOPS) | ✅ |
| 3 | Memory? | Neousys **32 GB** · Seeed **16 GB** · Aetina **8 GB** · Vecow **8 GB** · AI Blox n/s | ✅ |
| 9 | Which module is inside? | Aetina **Orin NX 8GB** · Neousys **AGX Xavier 32GB** · Seeed **Xavier NX 16GB** · Vecow, AI Blox: family only | ⚠️ |
| 14 | Can it run an LLM / X streams? | No benchmarks | ❌ |
| 20 | 4G / 5G? | **5G:** Aetina, Seeed, Vecow · **4G:** AI Blox, Neousys | ✅ |
| 26 | IP rating? | AI Blox **IP67** · Seeed **IP40** · 3 n/s | ⚠️ |
| 27 | Fanless? | AI Blox, Seeed, Vecow · Neousys both options · Aetina n/s | ⚠️ |
| 39 | Shock / vibration? | Seeed **50G / 3 Grms** · Aetina **10 G / 1 Grms** · Neousys, Vecow **MIL-STD-810G** · AI Blox EN 60068 | ✅ |
| 41 | Certifications? | Seeed **6** · Neousys **5** · Vecow **4** · Aetina **3** · AI Blox **1** | ✅ |
| 43 | Mounting? | Seeed **4 options** · Vecow wall + DIN rail · Neousys wall | ⚠️ |
| A1 | Can I trust the numbers? | Every value cited with datasheet + page | ✅ |
| A2 | What if it doesn't know? | Says so and routes to an engineer | ✅ |

### P2 (17): ✅ 4 · ⚠️ 10 · ❌ 3
✅ Module power (#2) · GMSL: **Vecow 4** (#32) · size/weight **164 g → 2,700 g** (#36) · railway: **Vecow EN50155** (#40)
⚠️ Super mode: Aetina **70 → 117** (#12) · 70 °C: Aetina **80**, Neousys **70** (#18) · EOL status (#24) · replacements (#25) · system power: Aetina **78 W**, Neousys **30 W** (#28) · full-load temperature (#31) · PoE standard (#34) · JetPack **6.2 / 5.1.3 / 4.4** (#38) · EOL warning (A6) · hand-off (A13)
❌ Encode/decode (#33) · price (#48) · stock (#49)

---

## 🛠️ Hardware designer: "Which module fits my power, compute and board?"

Designs their own carrier board around a **module**.

### P0 (9): ✅ 5 · ⚠️ 3 · ❌ 1
| # | Question | Answer | |
|---|---|---|---|
| 1 | TOPS? | Thor **1,035** · T4000 **600** · AGX Orin 64GB **275** · Industrial **248** · AGX Orin 32GB **200/241** · Orin NX **100/157** · Orin Nano **40/67** · AGX Xavier **32** · Xavier NX **21** | ✅ |
| 2 | Power? | Nano **5–10 W** → Orin Nano **7–15** → Orin NX **10–25** → AGX Orin **15–60** → Thor **40–130 W** | ✅ |
| 3 | Memory? | **4 GB** (Nano) → **128 GB** (Thor) | ✅ |
| 5 | Under 15 W? | **Orin Nano: 40 TOPS at 15 W** (best) · Nano · TX2 (EOL) | ✅ |
| 11 | Sparse or dense TOPS? | Stated for **2 of 17**; sparse ≈ **2×** dense | ⚠️ |
| 17 | Cameras per module? | **0 of 12** datasheets say | ❌ |
| 21 | Connector? | **260-pin:** Nano, Xavier NX, Orin Nano, Orin NX · **699-pin:** AGX Xavier, AGX Orin ×3, IGX T5000 · **400-pin:** TX2 · n/s: T4000, Thor | ⚠️ |
| 22 | Swap Orin Nano ↔ Orin NX? | Same 260-pin; NX = **2.3–2.5× TOPS**, **2× RAM**, **2 vs. 0** NVDLA; board must supply **40 W** | ⚠️ |
| A1 | Can I trust the numbers? | Every value cited | ✅ |

### P1 (9): ✅ 2 · ⚠️ 4 · ❌ 3
| # | Question | Answer | |
|---|---|---|---|
| 12 | Super mode gain? | Orin Nano **+68%** (15 → 25 W) · Orin NX **+57%** (25 → 40 W) · AGX Orin 32GB **+21%** (40 → 60 W) | ⚠️ |
| 13 | Thor vs. AGX Orin? | **3.8×** TOPS · **1.5×** FP32 · **2×** RAM · **1.33×** bandwidth · up to **2.2×** power. T4000's "4×" claim is FP4 vs. INT8 → really **2.2×** | ⚠️ |
| 14 | Can it run an LLM? | No benchmarks; only memory (4–128 GB) and bandwidth (25.6–273 GB/s) | ❌ |
| 16 | Dev kit in production? | Not in the PDFs | ❌ |
| 18 | 70 °C ambient? | Modules give TTP **75–85 °C** / junction **90–115 °C**, not ambient | ⚠️ |
| 23 | Orin on a Xavier / Nano board? | Not in the PDFs | ❌ |
| 29 | Bandwidth? | **25.6 → 273 GB/s** | ✅ |
| 30 | Carrier boards? | Orin Nano dev kit carrier fits **all Orin NX / Nano** | ⚠️ |
| A2 | What if it doesn't know? | Says so | ✅ |

### P2 (16): ✅ 4 · ⚠️ 8 · ❌ 4
✅ LAN: **25GbE** on IGX Thor kit (#7) · AGX Orin Industrial: **−10% TOPS, +5 °C, +15 W** (#35) · size (#36) · **45 data-quality findings** (9 warnings) flagged automatically (A8)
⚠️ Type (#8) · EOL: TX2 (#24) · TX2 → Orin needs a **new carrier** (#25) · JetPack (#38) · functional safety: **3 IGX** products (#42) · ECC: IGX Orin 700 (#45) · EOL warning (A6) · hand-off (A13)
❌ Encode/decode (#33) · available until (#37) · price (#48) · stock (#49)

---

## 💼 Sales / Distributor: "Give me the right product and an exact spec to quote, fast"

### P0 (10): ✅ 6 · ⚠️ 4 · ❌ 0
| # | Question | Answer | |
|---|---|---|---|
| 1 | TOPS? | **21 → 1,035** (full table in #1) | ✅ |
| 2 | Power? | **5 → 130 W** | ✅ |
| 3 | Memory? | **4 → 128 GB** | ✅ |
| 4 | Temperature range? | Widest: Aetina **−25 to 80 °C** | ✅ |
| 9 | Module inside? | Exact for **3 of 5** boxes | ⚠️ |
| 24 | Is it EOL? | **3 EOL** (TX2, Neousys, Seeed) · **2 Active** · **14 unknown** | ⚠️ |
| 41 | Certifications? | Seeed **6** → AI Blox **1** | ✅ |
| A5 | Why us, not the generic bot? | **3 traps**: T4000 "4×" (really 2.2×) · 32 vs. 22 TOPS · only 4-PoE box is EOL | ✅ |
| A6 | Will it suggest EOL parts? | Flags the **3** EOL products | ⚠️ |
| A9 | Will it help us sell more? | **3 EOL products** → replacement leads | ⚠️ |

### P1 (17): ✅ 6 · ⚠️ 7 · ❌ 4
| # | Question | Answer | |
|---|---|---|---|
| 5 | Under 15 W? | Orin Nano **40 TOPS at 15 W** | ✅ |
| 6 | −20 °C? | All 5 boxes | ✅ |
| 7 | LAN ports? | **1–4** per box | ✅ |
| 8 | Module or box? | 12 / 3 / 5 | ⚠️ |
| 10 | Cameras? | Vecow **6** → AI Blox **1** | ⚠️ |
| 11 | Sparse or dense? | **2 of 17** say | ⚠️ |
| 13 | Thor vs. Orin? | **3.8×** TOPS | ⚠️ |
| 19 | 4 PoE cameras? | Neousys only, **EOL** → Vecow / Aetina | ✅ |
| 25 | Replacement? | Seeed → **Aetina (5.6× TOPS)** · Neousys → **Vecow** | ⚠️ |
| 37 | Available until? | Only IGX Orin 700 (**2033**) | ❌ |
| 48 | Price? | **1 of 20** ($249 dev kit) | ❌ |
| 49 | Stock / lead time? | **0 of 20** | ❌ |
| A1 | Trust? | **466** cited values | ✅ |
| A2 | Doesn't know? | Says so | ✅ |
| A4 | Money saved? | Illustrative **~$230K / year** | ⚠️ |
| A10 | Go-live time? | **1 layout** across all 20 PDFs | ⚠️ |
| A12 | Analytics? | Not built | ❌ |

### P2 (21): ✅ 5 · ⚠️ 11 · ❌ 5
✅ Input voltage (#15) · cellular (#20) · bandwidth (#29) · GMSL (#32) · KPIs: **≥95%** accuracy (A11)
⚠️ Super mode (#12) · 70 °C (#18) · connector (#21) · Orin swap (#22) · IP (#26) · fanless (#27) · system power (#28) · carriers (#30) · time saved (A3) · hand-off (A13) · channels (A15)
❌ LLM (#14) · dev kit in production (#16) · module cameras (#17) · Orin on Xavier board (#23) · cost (A16)

---

## 🔄 Upgrader: "My product is EOL. What now, without a redesign?"

### P0 (4): ✅ 0 · ⚠️ 3 · ❌ 1
| # | Question | Answer | |
|---|---|---|---|
| 22 | Swap Orin Nano ↔ Orin NX? | Same 260-pin; needs a **40 W** supply | ⚠️ |
| 23 | Orin on my Xavier / Nano board? | Not in the PDFs | ❌ |
| 24 | Is my product EOL? | **EOL:** TX2, Neousys, Seeed · **14 unknown** | ⚠️ |
| 25 | What replaces it? | Seeed (21 TOPS) → **Aetina 117 TOPS (5.6×)** · Neousys → **Vecow** (6 cameras) · TX2 → **Orin Nano/NX** (new carrier: 400 → 260 pins) | ⚠️ |

### P1 (7): ✅ 3 · ⚠️ 3 · ❌ 1
| # | Question | Answer | |
|---|---|---|---|
| 21 | Connector? | 260 / 699 / 400-pin families | ⚠️ |
| 35 | AGX Orin Industrial drop-in? | **Yes** (pin-compatible): −10% TOPS, +5 °C, +15 W | ✅ |
| 37 | Available until? | Only IGX Orin 700: **2033** | ❌ |
| 38 | JetPack? | Neousys **4.4** and Seeed **5.1.3** (both old) · Aetina **6.2** | ⚠️ |
| A1 | Trust? | Cited | ✅ |
| A2 | Doesn't know? | Says so | ✅ |
| A6 | EOL warning? | **3** flagged | ⚠️ |

### P2 (14): ✅ 4 · ⚠️ 7 · ❌ 3
✅ TOPS, power, memory, under 15 W (#1, #2, #3, #5)
⚠️ Module inside (#9) · sparse/dense (#11) · Super mode (#12) · Thor vs. Orin (#13) · 70 °C (#18) · carriers (#30) · hand-off (A13)
❌ Module cameras (#17) · price (#48) · stock (#49)

**Weakest persona.** Needs the prospect's lifecycle list and migration guides.

---

## 🎓 Beginner: "How do I get started, and what does it cost?"

### P0 (5): ✅ 1 · ⚠️ 1 · ❌ 3
| # | Question | Answer | |
|---|---|---|---|
| 3 | Memory? | Dev kit **8 GB** | ✅ |
| 8 | Module, kit or box? | Start with the **Orin Nano Super Dev Kit** ($249); modules need a carrier board | ⚠️ |
| 14 | Can it run an LLM? | No benchmarks | ❌ |
| 16 | Dev kit in production? | Not in the PDFs (only hint: dev kit rated **0–35 °C**) | ❌ |
| 48 | Price? | Only the dev kit: **$249** | ❌ |

### P1 (2): ✅ 1 · ⚠️ 1
| # | Question | Answer | |
|---|---|---|---|
| 1 | TOPS? | Dev kit **40 / 67** (Super) | ✅ |
| 12 | Super mode? | **+68%** TOPS on the dev kit (software update) | ⚠️ |

### P2 (16): ✅ 7 · ⚠️ 7 · ❌ 2
✅ Power (#2) · under 15 W (#5) · LAN (#7) · cellular (#20) · bandwidth (#29) · trust (A1) · honesty (A2)
⚠️ Module inside (#9) · cameras (#10) · sparse/dense (#11) · Thor vs. Orin (#13) · Orin swap (#22) · carriers (#30) · hand-off (A13)
❌ Module cameras (#17) · RAM upgrade (#46)

**Weak persona.** Needs price list and a "dev kit vs. production" FAQ.

---

## 👔 Director of Applications Engineering: "Can I trust it, and what does it save?"

Buys **the agent**. Their team receives every product question customers can't answer themselves, so their product priority follows the overall priority (all 73 product questions now carry a Director column). They also judge the tool itself: v4 adds **A22–A31** for that. The chat assistant answers all 31 business questions from live numbers (Metrics tab, catalog) and refuses the 3 that only Rapidflare can answer (price, data policy, access).

### P0 (39): ✅ 22 · ⚠️ 15 · ❌ 2
28 product questions (#1–#11, #15, #17, #19, #21, #22, #24, #41, #50–#53, #55, #68–#71, #73), plus:

| # | Question | Answer | |
|---|---|---|---|
| A1 | Can my team trust its numbers? | **597 values**, each with datasheet + page; 501/501 re-found on the page | ✅ |
| A2 | What if it doesn't know? | Says "not stated in the datasheets" and routes to an engineer | ✅ |
| A3 | Time saved? | **2,300 h/year ≈ 1.2 engineers** (illustrative) | ⚠️ |
| A4 | Money saved? | **$172.5K – $287.5K / year** (illustrative) | ⚠️ |
| A5 | Why not the generic chatbot? | **3 traps** in their own datasheets | ✅ |
| A17 | Where is our data stored? | Rapidflare data policy, from Sales | ❌ |
| A18 | How do you stop it making things up? | Catalog only, cited, refuses gaps and unknown products | ✅ |
| A22 | How was accuracy measured? | **75%** first run on 40 unseen questions; **100%** of 392 citations; **0** confident answers where it should refuse | ✅ new |
| A23 | How do my engineers correct it? | Trace by file + page, fix the source, re-run; corrections sheet in pilot | ⚠️ new |
| A24 | Which questions still reach my team? | Camera lanes, benchmarks, price, stock, warranty, export… routed, never guessed | ✅ new |
| A28 | What does a pilot look like? | Full library, 50–100 real questions with answers, one owner | ✅ new |

The 2 ❌: #17 camera lanes per module (in no module datasheet) and A17 data policy.

### P1 (37): ✅ 13 · ⚠️ 16 · ❌ 8
27 product questions, plus EOL recommendations (A6 ⚠️), new datasheets (A7 ✅), conflicts (A8 ✅), go-live (A10 ⚠️), KPIs (A11 ✅), maintenance (A20 ⚠️), revisions and approval (A21 ⚠️), other documents (A25 ⚠️ new), scanned PDFs and new layouts (A26 ✅ new), access and SSO (A27 ❌ new).

### P2 (23): ✅ 9 · ⚠️ 10 · ❌ 4
15 product questions, plus sell more (A9 ⚠️), analytics (A12 ❌), hand-off (A13 ⚠️), scale (A14 ⚠️), leads (A19 ⚠️), competitors (A29 ✅ new), explaining terms (A30 ✅ new), speed (A31 ✅ new).

---|---|---|---|
| A1 | Can my team trust its numbers? | **466 values**, each with datasheet + page | ✅ |
| A2 | What if it doesn't know? | **11 known gaps**; answers "not in the datasheets" | ✅ |
| A3 | Time saved? | Seconds instead of hours; **2,300 h/year ≈ 1.2 engineers** (illustrative) | ⚠️ |
| A4 | Money saved? | **$172.5K – $287.5K / year** (at $75–$125 per hour, illustrative) | ⚠️ |
| A5 | Why not the generic chatbot? | **3 traps** in their own datasheets | ✅ |

### P1 (24): ✅ 6 · ⚠️ 12 · ❌ 6
Product questions **#11–#27, #48, #49** (✅ 3 · ⚠️ 10 · ❌ 6), plus:

| # | Question | Answer | |
|---|---|---|---|
| A6 | EOL recommendations? | **3** flagged · **14 of 20** unknown | ⚠️ |
| A7 | New datasheets? | One command: **20 PDFs → 1 Excel** | ✅ |
| A8 | Conflicts and gaps? | **45** findings (9 warnings, 36 info) from the pipeline | ✅ |
| A10 | Go-live? | **1 layout** today; depends on their library | ⚠️ |
| A11 | Success KPIs? | **≥95%** accuracy · **50%+** handled · answer in **under 10 s** | ✅ |

### P2 (20): ✅ 7 · ⚠️ 10 · ❌ 3
Product questions **#28–#43** (✅ 7 · ⚠️ 7 · ❌ 2), plus sell more (A9 ⚠️), analytics (A12 ❌), hand-off (A13 ⚠️), scale (A14 ⚠️).

---

## What this tells us

1. **The demo audience is our best-served group.** Sales and Integrator have **0 unanswerable P0 questions**; the Director has 2 (camera lanes, which no module datasheet states, and data policy, which Rapidflare owns).
2. **Upgraders and beginners are weak** because the data they need (lifecycle, price, design guides) isn't in these 20 PDFs. That's the "next step" ask.
3. **Best demo moments per persona:** Integrator → train box (Vecow); Sales → EOL catch; Designer → T4000 "4×" trap; Upgrader → Seeed → Aetina 5.6×; Director → verify a value live, show the Metrics tab, then the savings formula.
