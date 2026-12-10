# FAQ priorities (P0–P3)

Builds on [faq_by_persona.md](faq_by_persona.md). Each of the 47 questions gets a priority, so the catalog and the demo focus on what users ask most.

## How priority is assigned

| Priority | Meaning | Rule used |
|---|---|---|
| **P0** | Asked **every day**; the core job | Named directly in the Sales brief ("which product fits a spec", "how two compare", "where a value is in the datasheet") **or** a basic spec every website customer checks first |
| **P1** | Asked **every week**; costly if wrong | A main persona asks it often (forum threads, buying guides) **and** a wrong answer leads to a bad purchase or a board redesign |
| **P2** | Asked **sometimes**; one specific need | Only one persona or one industry asks (railway, mounting, certifications) |
| **P3** | **Rare** or an edge case | Single-product or one-off questions |

> **Assumption:** we have no real ticket or email data, so frequency is **estimated** from (1) the Sales brief, (2) how often the question appears on NVIDIA's forums and in partner buying guides, and (3) the size of the persona (website customers are the main users). → **Validate on the call:** "What are the top 10 questions your engineers answer by email?"

Coverage: ✅ answerable from our PDFs · ⚠️ partly · ❌ not in our PDFs

---

## P0: every day (10 questions)

These are the three question **types** from the Sales brief, applied to the most basic specs.

| # | Question | Type | Persona | Coverage |
|---|---|---|---|---|
| 1 | How many TOPS does module X have? | Lookup | 🛠️💼 | ✅ |
| 2 | What's the power range of module X? | Lookup | 🛠️ | ✅ |
| 3 | How much RAM does X have? | Lookup | all | ✅ |
| 4 | What's the operating temperature range of box X? | Lookup | 🏭💼 | ✅ |
| 5 | Which modules run under 15 W? | Filter | 🛠️ | ✅ |
| 6 | Which boxes work at −20 °C or colder? | Filter | 🏭 | ✅ |
| 7 | How many LAN ports, and what speed? | Lookup | 🏭 | ✅ |
| 8 | Is X a bare module or ready to use? | Lookup | 🎓🏭 | ⚠️ partner PDFs have no "Device Type" row |
| 9 | Which module is inside box X? | Lookup | 🏭💼 | ⚠️ exact module for 3 systems, only the family for 2 |
| 10 | How many cameras can box X take? | Lookup / filter | 🏭💼 | ⚠️ spread across MIPI, GMSL and PoE |

Two composite question types are P0 as well and are built from the rows above: **"Compare X vs. Y"** and **"Where is this value in the datasheet?"** (answered by the page citation on every value).

## P1: every week, and costly if wrong (17 questions)

| # | Question | Persona | Coverage | Why P1 |
|---|---|---|---|---|
| 11 | Are those TOPS sparse or dense? | 🛠️ | ⚠️ | A 2× error in sizing |
| 12 | What is Super mode, and do I get it? | 🛠️🎓 | ⚠️ | May need a carrier/thermal redesign |
| 13 | Is Thor's 2,070 comparable to AGX Orin's 275? | 🛠️💼 | ⚠️ | FP4 vs. INT8: a misleading comparison |
| 14 | Can it run an LLM / how many streams at 30 fps? | 🛠️🎓🏭 | ❌ | Very common today; no benchmarks in our PDFs |
| 15 | What input voltage does box X accept? (24 V vehicle?) | 🏭 | ✅ | Wrong answer = box won't power on |
| 16 | Can I use the dev kit in production? | 🎓🛠️ | ❌ | Many forum threads; warranty and lifecycle risk |
| 17 | How many cameras can **module** X support? | 🛠️ | ❌ | Designers' top question |
| 18 | Can module X run at 70 °C ambient? | 🛠️ | ⚠️ | TTP/junction ≠ ambient: field failures |
| 19 | Which box powers 4 IP cameras over PoE? | 🏭 | ✅ | The only match (Neousys) is EOL |
| 20 | Does it have 4G/5G/Wi-Fi? | 🏭 | ✅ | Remote sites have no wired network |
| 21 | What connector/size is module X? | 🛠️ | ⚠️ | Missing for T4000 and Thor T5000 |
| 22 | Can I swap Orin Nano ↔ Orin NX on my board? | 🛠️🔄 | ⚠️ | Upgrade path: the most common migration |
| 23 | Can I put an Orin module on my Xavier NX / Nano board? | 🔄 | ❌ | Same connector but **not** fully pin-compatible |
| 24 | Is X still available, or EOL? | 💼🔄 | ⚠️ | Quoting an EOL part loses the deal |
| 25 | What replaces my EOL TX2 / Xavier? | 🔄 | ⚠️ | Directly tied to revenue (new design win) |
| 26 | What IP rating (waterproof)? | 🏭 | ⚠️ | Outdoor installs |
| 27 | Is it fanless? | 🏭 | ⚠️ | Dusty factories |

## P2: sometimes, one specific need (16 questions)

| # | Question | Persona | Coverage |
|---|---|---|---|
| 28 | Total power draw of box X? | 🏭 | ⚠️ |
| 29 | Memory bandwidth? | 🛠️ | ✅ |
| 30 | Which carrier boards work with module X? | 🛠️ | ⚠️ |
| 31 | Max temperature at full load? | 🏭 | ⚠️ |
| 32 | Which box supports GMSL (long-cable) cameras? | 🏭 | ✅ |
| 33 | How many video streams can it encode/decode? | 🏭🛠️ | ❌ |
| 34 | PoE standard and power per port? | 🏭 | ⚠️ |
| 35 | AGX Orin Industrial vs. AGX Orin: drop-in? | 🔄🛠️ | ✅ |
| 36 | Box size and weight? | 🏭 | ✅ |
| 37 | Until when is X available? | 🛠️💼 | ❌ |
| 38 | Which JetPack does it support? | 🛠️🏭 | ⚠️ |
| 39 | Shock / vibration / MIL-STD? | 🏭 | ✅ |
| 40 | Railway-certified? | 🏭 | ✅ |
| 41 | Which certifications (CE/FCC)? | 🏭💼 | ✅ |
| 42 | Functional safety? | 🛠️ | ⚠️ |
| 43 | Mounting (DIN rail, wall, VESA)? | 🏭 | ⚠️ |

## P3: rare (4 questions)

| # | Question | Persona | Coverage |
|---|---|---|---|
| 44 | Power of IGX Orin 700? | 🛠️ | ⚠️ |
| 45 | Is the memory ECC? | 🛠️ | ⚠️ |
| 46 | Can I upgrade the RAM? | 🎓 | ❌ |
| 47 | Which exact module is in the 8 GB Vecow? | 💼 | ⚠️ |

---

## Priority × coverage

| Priority | Questions | ✅ Answerable | ⚠️ Partly | ❌ Missing |
|---|---|---|---|---|
| **P0** | 10 | **7 (70%)** | 3 | **0** |
| **P1** | 17 | 3 | **10** | **4** |
| **P2** | 16 | 7 | 7 | 2 |
| **P3** | 4 | 0 | 3 | 1 |
| **Total** | 47 | 17 | 23 | 7 |

## Does it make sense?

**Yes, and the result is useful.**

1. **P0 is safe.** 7 of 10 are fully answerable and none are missing. The 3 partial ones (device type, module inside, camera count) can be fixed by the pipeline: derive the device type, link systems to modules, and add up the camera inputs. → The everyday questions the brief cares about can be answered perfectly.
2. **P1 is where we win or lose.** 14 of 17 are partial or missing. These are also the questions a **generic chatbot gets wrong** (sparse vs. dense, same connector ≠ pin-compatible, TTP ≠ ambient, recommending an EOL part). → This is where the **domain rules in the agent prompt** pay off, and it's the "why us" story.
3. **P1 gaps become questions for Sales.** Camera lanes per module, lifecycle for all products, and "dev kit in production" need data the prospect has and we don't. → Asking for it is a natural next step after the demo.
4. **P2/P3 can be partial.** Niche questions; answer with a citation when the data exists, otherwise say "not in the datasheet".

**Judgment calls to revisit with real data:**
- **#14 "Can it run an LLM?"** might be P0 for beginners in 2026. It's kept at P1 because the PDFs can't answer it anyway.
- **#24 "Is X EOL?"** might be P0 for distributors. It's kept at P1 because the brief doesn't name it.

## Priorities per persona

The global list above blends all users. Each persona's own P0 is different:

| Persona | Their P0 (must be perfect) | Their P1 | Not relevant to them |
|---|---|---|---|
| 🛠️ **Hardware designer** | TOPS (#1), power (#2), RAM (#3), modules under 15 W (#5), sparse vs. dense (#11), module camera count (#17), form factor (#21), Orin Nano ↔ NX swap (#22) | Super mode (#12), Thor vs. Orin (#13), LLM fit (#14), 70 °C ambient (#18), bandwidth (#29), carrier boards (#30) | IP rating, mounting, railway |
| 🏭 **System integrator** | Operating temp (#4), −20 °C filter (#6), LAN ports (#7), module or box (#8), cameras per box (#10), input voltage (#15), 4 PoE cameras (#19) | 4G/5G (#20), IP rating (#26), fanless (#27), module inside (#9), shock (#39), certifications (#41), mounting (#43) | Pin count, sparse vs. dense, form factor |
| 🎓 **Beginner** | Module vs. kit vs. system (#8), RAM (#3), dev kit in production (#16), LLM fit (#14), **price** (new) | TOPS (#1), Super mode (#12) | Certifications, mounting, pin compatibility |
| 🔄 **Upgrader** | Is it EOL? (#24), replacement (#25), Orin Nano ↔ NX swap (#22), Orin on Xavier/Nano board (#23) | Form factor (#21), available until (#37), JetPack (#38), Industrial drop-in (#35) | IP rating, mounting |
| 💼 **Distributor / Sales** | TOPS, power, RAM, temperature (#1–4), module inside (#9), EOL (#24), certifications (#41) | Compare, replacement (#25), available until (#37), **price and lead time** (new) | Deep design details |

### 👔 Director of Applications Engineering: the decision-maker

The Director is on the call to **judge the agent**, not to choose a Jetson product. Their questions are about trust, workload and control. Each one needs a **proof point** in the demo.

| Priority | Director's question | How we prove it in the demo | Covered by our plan? |
|---|---|---|---|
| **P0** | "Is it accurate? Can my team trust its numbers?" | Every answer cites **datasheet + page**; open the PDF live and check one value | ✅ (provenance on every value) |
| **P0** | "What does it do when it doesn't know?" | The "can't answer" demo query: it says so and routes to an engineer, no made-up specs | ✅ (demo query 5) |
| **P0** | "Will it take the repeated questions off my team?" | Show lookup, compare and filter answered in seconds, the three question types from their own pain points | ✅ (demo queries 1–3) |
| **P0** | "Does it really understand our products, or is it a generic chatbot?" | P1 trap questions: sparse vs. dense TOPS, Orin swap pin compatibility, warning about EOL Neousys | ✅ (domain rules) |
| **P1** | "Will it recommend parts we no longer sell (EOL)?" | Recommendation that skips or flags EOL products | ✅ for the 5 products with status |
| **P1** | "How do we add new datasheets? Who maintains it?" | Pipeline runs in one command; new PDF → new catalog row | ✅ (pipeline + README) |
| **P1** | "What happens when datasheets conflict or have gaps?" | Data-quality sheet listing conflicts (e.g. T4000 "4×" claim vs. 2.2× like for like, Neousys 22 vs. 32 TOPS) | ✅ (Data_Quality sheet) |
| **P2** | "Can we see what customers ask?" (analytics, unanswered questions) | Roadmap slide, not in this demo | ❌ (talk track only) |
| **P2** | "Can it hand off to my engineers with context?" | Escalation message in the "can't answer" response | ⚠️ (shown as text) |
| **P2** | "How does it scale to thousands of datasheets?" | Loom 1 / automation plan: generic table parser, layout detection, LLM-assisted QA | ⚠️ (explained, not shown) |

**What their team (applications engineers) asks the agent day to day:** "Where is this value in the datasheet?" → P0, answered by the page citation. Also "Compare these two for a customer" → P0.

**Why this matters:** if the Director doesn't trust the agent, Sales can't sell it. So the demo must make **accuracy and honesty** visible, not just show nice answers.

**New questions found** (they only appear when you think per persona): **price** (beginners, Sales) and **stock / lead time** (Sales, distributors). Neither is in our PDFs, except the $249 dev kit price.

### P0 coverage per persona

| Persona | ✅ | ⚠️ | ❌ | Verdict |
|---|---|---|---|---|
| 🏭 Integrator | 5 | 2 | 0 | **Well served** |
| 💼 Sales / Distributor | 5 | 2 | 0 | **Well served** |
| 🛠️ Designer | 4 | 3 | 1 | Partly served (camera lanes, pin compatibility missing) |
| 🎓 Beginner | 1 | 2 | 2 | Weak (price, production use, LLM fit) |
| 🔄 Upgrader | 0 | 3 | 1 | **Weakest** (lifecycle for 5 of 20 products only) |

### What changes per persona

1. **Demo focus:** the audience is 👔 the **Director** plus 2 💼 **Sales** people. Run the demo as 🏭 **integrator** questions (website customers picking a box) and 💼 **Sales** questions, because our data serves them best and they match the brief's main pain. Then make every answer prove the Director's P0s: **citation, honesty, speed, domain understanding**.
2. **Answer style:** one catalog, but the agent adapts how it answers:
   - 🛠️ Designer: exact numbers, with caveats (basis, Super mode, pin compatibility)
   - 🏭 Integrator: plain language and a fit check against their environment
   - 🎓 Beginner: explain terms, point to the dev kit
   - 🔄 Upgrader: EOL status first, then migration warnings
   - 💼 Sales: short, quotable answer; flag EOL; citation for the customer
3. **Where we're weak:** be honest in the Demo Pack. Upgraders and beginners need lifecycle data, price and design guides from the prospect.
4. **Catalog:** stays **one** catalog. Persona priorities decide which columns get the most validation, not separate catalogs.

## What this means for the demo queries

Pick from the priorities on purpose:

| Demo slot | Draw from | Why |
|---|---|---|
| Lookup | P0 (✅) | Shows exact values plus a page citation: credibility |
| Filter | P0 (✅) | The #1 pain point in the brief |
| Compare | P0 + P1 trap | E.g. Orin Nano vs. Orin NX, including the board-swap question (#22) |
| Recommend | P1 | E.g. the 4 PoE cameras question (#19), where the only match is EOL: shows domain knowledge |
| Can't answer | P1 ❌ | E.g. module camera count (#17): honest, and leads to "share your design guides with us" |
