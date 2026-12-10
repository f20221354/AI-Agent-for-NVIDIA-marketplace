# Customer FAQs vs. what our 20 datasheets can answer

Purpose: before designing the catalog, list the real questions NVIDIA Marketplace's users ask, by persona and by spec, and check each one against what the 20 PDFs actually contain. Questions are drawn from the NVIDIA Jetson FAQ, NVIDIA developer forums and partner buying guides (sources at the end).

Legend: ✅ answerable from our PDFs · ⚠️ partly answerable / needs care · ❌ not in our PDFs

Personas: 🛠️ Hardware designer · 🏭 System integrator / deployer · 🎓 Beginner / evaluator · 🔄 Upgrader (existing product) · 💼 Distributor / internal Sales

---

## Part 1 — Module vs. Developer Kit vs. Partner System

All three contain the same Jetson chip; the difference is how much is built around it.

| | Module (SoM) | Developer Kit | Partner System |
|---|---|---|---|
| What you get | Bare compute board: CPU, GPU, memory, storage. No ports, only a pin connector | A module on NVIDIA's reference carrier board, with ports | A complete computer in a rugged case, built by a partner (Seeed, Vecow, Aetina, Neousys, AI Blox) |
| Works out of the box? | No: needs a carrier board | Yes, on a desk | Yes, in the field |
| Meant for | Production inside your own hardware | Prototyping and software development | Deployment without designing hardware |
| Production use? | ✅ Yes: production modules carry a lifecycle and a transferable warranty | ❌ No: per NVIDIA, kits use a non-production module, have no published lifecycle, and the warranty is not transferable to end customers | ✅ Yes: uses a production module |
| Who buys it | 🛠️ Hardware designers (drones, robots, OEM products) | 🎓 Beginners and 🛠️ designers prototyping | 🏭 Integrators (factories, cities, railways) |
| Key specs | TOPS, power, memory, form factor, temperature | Same as its module plus basic I/O and price | I/O, cameras, PoE, temperature range, IP rating, shock, certifications, mounting |
| In our PDFs | 12 | 3 | 5 |

**Typical journey:** start with a **dev kit** → write and test software → then either design a custom carrier board for a **module**, or buy a ready-made **partner system** with the same module inside.

**"Which one do I need?" in one question:**
- *Building your own electronics product?* → **Module**
- *Learning or prototyping?* → **Developer Kit**
- *Need a box to install in a factory, vehicle or outdoors?* → **Partner System**

---

## Part 2 — The personas

| Persona | Example | Main question | Products they look at |
|---|---|---|---|
| 🛠️ Hardware designer | Drone / robot / camera OEM | "Which module fits my power, compute and board?" | Modules |
| 🏭 System integrator | Installs AI cameras in factories, cities, trains | "Which box survives my environment and connects my cameras?" | Partner systems |
| 🎓 Beginner / evaluator | Student, startup, researcher | "How do I get started, and what's the cheapest option?" | Dev kits |
| 🔄 Upgrader | Has TX2 / Xavier products in the field | "Is my part EOL, and what can replace it without a redesign?" | Modules + lifecycle |
| 💼 Distributor / Sales | Reseller or internal rep | "Give me the exact spec and the right product to quote, fast" | Everything |
| 👔 Director of Applications Engineering (**the buyer on the call**) | Leads the team that answers every email today | "Can I trust this to answer for my team, and will it actually take work off them?" | Judges the agent, not individual products |

> The Director is different from the other personas: they don't buy Jetson products, they **buy the agent**. Their team (applications engineers) are also internal users, asking "where is this value in the datasheet?" all day.

---

## Part 3 — FAQs for the top 10 specs, checked against our data

### 1. AI performance (TOPS / TFLOPS)

| Question | Persona | In data? | What our PDFs say / the gap |
|---|---|---|---|
| How many TOPS does module X have? | 🛠️💼 | ✅ | Given for 17 of 20. Missing for Jetson Nano, TX2 (only FP32), IGX T5000 (only FP4) |
| Are those TOPS sparse or dense? | 🛠️ | ⚠️ | Basis stated only for AGX Orin 32GB ("INT8 sparse") and Neousys ("INT8 dense"). Per NVIDIA forums, sparse = 2× dense (AGX Orin 64GB: 275 sparse / 138 dense). Catalog needs a `tops_basis` column |
| What is Super mode? Do I get it? | 🛠️🎓 | ⚠️ | Super-mode values given (Orin Nano 40→67, Orin NX 100→157, AGX Orin 32GB 200→241). Requirements are NOT given: per NVIDIA, it needs a higher power budget and possibly a carrier/thermal redesign; on the dev kit it is a software update (JetPack 6.2) |
| Is Thor's 2,070 comparable to AGX Orin's 275? | 🛠️💼 | ⚠️ | No: 2,070 is FP4 TFLOPS. Thor also lists 1,035 TOPS, which is the like-for-like figure. Keep TOPS and FP4 in separate columns |
| Can it run an LLM / how many streams at 30 fps? | 🛠️🎓🏭 | ❌ | No benchmarks in our PDFs. Memory and bandwidth help reason about it, but the agent must not invent fps numbers |

### 2. Power

| Question | Persona | In data? | What our PDFs say / the gap |
|---|---|---|---|
| What's the power range of module X? | 🛠️ | ✅ | Power envelope given for all 12 modules (5–10 W Nano … 40–130 W Thor) |
| Which modules can run under 15 W (battery)? | 🛠️ | ✅ | Filter: Nano (5–10), TX2 (7.5–15, EOL), Orin Nano (7–15 base) |
| What input voltage does box X accept? Can it run from a 24 V vehicle battery? | 🏭 | ✅ | All 5 systems: AI Blox / Aetina / Seeed 12–24 V, Neousys 8–35 V, Vecow 9–50 V. All cover 24 V |
| What's the total power draw of box X? | 🏭 | ⚠️ | Only Aetina (78 W, likely including PoE budget) and Neousys (30 W) |
| Power of IGX Orin 700? | 🛠️ | ⚠️ | No table row; only the description says "up to 125 W without dGPU" |

### 3. Memory

| Question | Persona | In data? | What our PDFs say / the gap |
|---|---|---|---|
| How much RAM does X have? | all | ✅ | All 20 (4 GB Nano … 128 GB Thor) |
| What's the memory bandwidth? (matters for LLMs) | 🛠️ | ✅ | All modules and 2 kits; not for systems or IGX Orin 700 |
| Is the memory ECC? | 🛠️ | ⚠️ | Only IGX Orin 700 (description: "LPDDR5 with ECC") |
| Can I upgrade the RAM? | 🎓 | ❌ | Not stated (it's soldered on the module, so no, but not in our PDFs) |
| Which exact module is in the 8 GB Vecow? | 💼 | ⚠️ | Vecow lists family "Xavier NX" + 8 GB, but we have no Xavier NX 8GB datasheet, so it can't be linked |

### 4. Device type (module / kit / system)

| Question | Persona | In data? | What our PDFs say / the gap |
|---|---|---|---|
| Is X a bare module or ready to use? | 🎓🏭 | ⚠️ | NVIDIA PDFs have a "Device Type" row; **partner PDFs don't**, so the pipeline must derive "System" from manufacturer ≠ NVIDIA |
| Which module is inside box X? | 🏭💼 | ⚠️ | Exact module for Aetina (Orin NX 8GB), Neousys (AGX Xavier 32GB), Seeed (Xavier NX 16GB); only the family for AI Blox (Jetson Nano) and Vecow (Xavier NX) |
| Can I use the dev kit in production? | 🎓🛠️ | ❌ | Not in our PDFs. Per NVIDIA: no (non-production module, no lifecycle, warranty not transferable) |
| What carrier boards work with module X? | 🛠️ | ⚠️ | Only one hint: the Orin Nano Super Dev Kit carrier is "compatible with all Orin NX/Orin Nano modules" (description) |

### 5. Operating temperature

| Question | Persona | In data? | What our PDFs say / the gap |
|---|---|---|---|
| What's the operating range of box X? | 🏭💼 | ✅ | All 5 systems + Orin Nano dev kit (0–35 °C, office only) |
| Which boxes work at −20 °C or colder? | 🏭 | ✅ | All 5: AI Blox, Aetina, Neousys (−25 °C), Seeed, Vecow (−20 °C) |
| Can module X run at 70 °C ambient (e.g. outdoor traffic camera)? | 🛠️ | ⚠️ | Modules give **TTP or junction** temperature, not ambient. Real forum question. The agent must explain the difference, not convert. Nano, IGX T5000 have no temperature at all |
| Max temperature at full load? | 🏭 | ⚠️ | Aetina, Neousys, Vecow: "depends on power mode"; Seeed: "requires airflow". Conditions captured as text only |

### 6. Camera inputs

| Question | Persona | In data? | What our PDFs say / the gap |
|---|---|---|---|
| How many cameras can box X take? | 🏭💼 | ⚠️ | MIPI: Aetina 2, Seeed 2. GMSL: Vecow 4. PoE: Neousys 4, Aetina 2, Vecow 2, Seeed 1, AI Blox "yes" (no count). Camera count = sum of different interfaces, which needs explaining |
| How many cameras can **module** X support? | 🛠️ | ❌ | **Biggest gap.** No CSI lane counts in any module PDF. Per NVIDIA docs: AGX Orin 6 without aggregator, up to 16 virtual channels with ISP; Orin Nano 4× 2-lane or 2× 4-lane |
| Which box supports long-cable automotive cameras (GMSL)? | 🏭 | ✅ | Vecow EAC-2100 only (4 GMSL) |
| How many video streams can it encode/decode? | 🏭🛠️ | ❌ | Not in our PDFs (Thor description only says "dual NVDEC/NVENC") |

### 7. Ethernet / PoE / connectivity

| Question | Persona | In data? | What our PDFs say / the gap |
|---|---|---|---|
| How many LAN ports, and what speed? | 🏭 | ✅ | Systems: 1–4 ports, all 1GbE. IGX Thor Dev Kit Mini: 25GbE QSFP. Modules: ❌ (Thor description mentions 25GbE) |
| Which box powers 4 IP cameras over PoE? | 🏭 | ✅ | Only Neousys NRU-120S (4× 802.3at), **but it's EOL**. Good demo moment |
| PoE standard and power per port? | 🏭 | ⚠️ | Standard given (af / at). Total budget only for Aetina (30 W) |
| Does it have 4G/5G/Wi-Fi? | 🏭 | ✅ | Cellular for all 5 systems (AI Blox, Neousys 4G; Aetina, Seeed, Vecow 5G) |

### 8. Form factor / compatibility

| Question | Persona | In data? | What our PDFs say / the gap |
|---|---|---|---|
| What connector/size is module X? | 🛠️ | ⚠️ | Given for 10 of 12 modules. **Missing for T4000 and Jetson AGX Thor T5000** (IGX T5000 description says it is form- and pin-compatible with Jetson T5000, 699-pin B2B: a cross-document inference) |
| Can I swap Orin Nano for Orin NX on my board? | 🛠️🔄 | ⚠️ | Same 260-pin form factor in our data; dev kit description says its carrier fits both. NVIDIA staff confirm pin-compatibility |
| Can I put an Orin module on my Xavier NX / Nano board? | 🔄 | ❌ | **Trap:** same 260-pin form factor, but per NVIDIA forums **not fully pin-compatible**. The agent must not say "same connector = drop-in" |
| AGX Orin Industrial vs. AGX Orin: drop-in? | 🔄🛠️ | ✅ | Description: "pin-compatible with AGX Orin" |
| Box size and weight? | 🏭 | ✅ | All 5 systems + IGX Thor Dev Kit Mini |

### 9. Lifecycle

| Question | Persona | In data? | What our PDFs say / the gap |
|---|---|---|---|
| Is X still available or EOL? | 💼🔄 | ⚠️ | Only 5 of 20 have a status: **EOL** for TX2, Neousys, Seeed; **Active** for Aetina, Vecow. IGX Orin 700: lifecycle to 2033 (description). 14 unknown |
| Until when is X available? | 🛠️💼 | ❌ | Not in our PDFs (except IGX Orin 700). NVIDIA's lifecycle page lists e.g. AGX Orin to Jan 2032, T4000 to Jan 2036, Xavier NX 16GB to Jan 2026 (sources disagree, so verify) |
| What replaces my EOL TX2 / Xavier? | 🔄 | ⚠️ | Agent can reason from family + form factor, but no explicit "replacement" field. TX2 (400-pin) → Orin needs a new carrier board |
| Which JetPack does it support? | 🛠️🏭 | ⚠️ | 3 systems only: Aetina 6.2, Seeed 5.1.3, Neousys 4.4. Per NVIDIA, JetPack 5 reaches EOL in Q3 2026 and JetPack 4 in Nov 2024, so the software on Seeed and Neousys is also end-of-life |

> ⚠️ **Conflict to raise with Sales:** Vecow EAC-2100 says **Active**, but it's built on Xavier NX, which NVIDIA's lifecycle page lists as available only until Jan 2026.

### 10. Ruggedness

| Question | Persona | In data? | What our PDFs say / the gap |
|---|---|---|---|
| Is it waterproof / what IP rating? | 🏭 | ⚠️ | Only AI Blox (IP67) and Seeed (IP40). Other 3 systems not stated |
| Is it fanless? | 🏭 | ⚠️ | AI Blox, Seeed, Vecow: fanless. Neousys: fan/fanless. Aetina: not stated |
| Shock / vibration / MIL-STD? | 🏭 | ✅ | All 5 systems (Neousys, Vecow: MIL-STD-810G) |
| Railway-certified? | 🏭 | ✅ | Vecow only: EN50155, EN50121-3-2 |
| Which certifications (CE/FCC)? | 🏭💼 | ✅ | All 5 systems. ❌ for NVIDIA modules/kits |
| Functional safety (for robots near people)? | 🛠️ | ⚠️ | Only in IGX descriptions (IGX Orin 700, IGX T5000, safety MCU in IGX Thor Dev Kit Mini) |
| Mounting (DIN rail, wall, VESA)? | 🏭 | ⚠️ | Neousys, Seeed, Vecow only |

---

## Part 4 — Coverage summary

| | ✅ Answerable | ⚠️ Partial | ❌ Not in data | Total |
|---|---|---|---|---|
| Questions | 17 | 23 | 7 | 47 |

**By persona:**
- 🏭 **Integrator:** best covered. The partner PDFs are rich in I/O, temperature and ruggedness.
- 💼 **Sales/Distributor:** well covered for lookups; weak on lifecycle and price.
- 🛠️ **Hardware designer:** good for compute and power; **weak on I/O, camera lanes and pin compatibility**, which are the questions they ask most.
- 🔄 **Upgrader:** weakest. Lifecycle is known for only 5 of 20 products, with no replacement mapping.
- 🎓 **Beginner:** one dev kit with a price ($249); "can I use it in production" is not answerable from the PDFs.

---

## Part 5 — What this means for the project

**1. Catalog columns that must exist** (driven by the FAQs above):
- `device_type` (derived for partner systems), `manufacturer`, `compute_module`, `module_family`
- `tops_base`, `tops_super`, `tops_basis`, `fp4_tflops`, `fp32_tflops`: never one mixed "AI performance" column
- `power_min_w`, `power_max_w`, `power_max_super_w`, `power_input_v_min/max`
- `temp_module_ttp_c`, `temp_module_junction_c`, `temp_operating_min_c/max_c`: three separate temperature concepts
- `mipi_cameras`, `gmsl_cameras`, `poe_ports`, `poe_standard`, `ethernet_ports`, `ethernet_max_speed`
- `form_factor`, `lifecycle_status`, `ip_rating`, `cooling`, `certifications`, `jetpack`
- For every value: `source_pdf`, `page`. Plus a flag when a value came from the description rather than the table

**2. The agent needs two layers of knowledge:**
- **Catalog (facts):** exact values with citations. The only source for numbers.
- **Domain notes (rules), in the agent prompt:** sparse = 2× dense; FP4 ≠ TOPS; TTP/junction ≠ ambient; same form factor ≠ pin-compatible; dev kits are not for production; EOL products should not be recommended for new designs. These stop the agent making the mistakes a generic chatbot would.

**3. Strong demo-query candidates** (each exposes a trap a generic chatbot would fall into):
- *Filter:* "Which modules give at least 100 TOPS at 40 W or less?" (needs base vs. Super handling)
- *Compare:* "Orin Nano 8GB vs. Orin NX 16GB: can I swap one for the other on my board?"
- *Recommend:* "4 cameras on a train, −20 °C, what should I use?" → Vecow (GMSL, EN50155)
- *Recommend with a twist:* "Box that powers 4 PoE cameras" → the only match (Neousys) is EOL; say so and offer alternatives
- *Can't answer:* "How many MIPI cameras can the Orin NX module support?" or "Price and lead time of T4000?"

**4. Questions for the Sales rep:**
1. Do they have lifecycle status for all products, and how should EOL products be handled (hide, warn, or suggest a replacement)?
2. Do they have pricing and stock data the agent may quote?
3. Are module design guides (camera lanes, I/O, pin compatibility) available? Designers' top questions aren't in these 20 PDFs.
4. May the agent use general NVIDIA knowledge (e.g. the lifecycle page), or only their documents?
5. Is the Vecow EAC-2100 really Active given Xavier NX's lifecycle?
6. Which persona matters most on the website: designers or integrators?

**5. Assumptions (until Sales answers):**
- An empty cell means "not stated", never "No".
- Datasheet values are correct as published; conflicts are flagged, not resolved.
- TOPS without a stated basis are as NVIDIA markets them (usually INT8 sparse for Orin).
- Partner systems inherit compute specs from their named module.

---

## Sources
- [NVIDIA Jetson FAQ](https://developer.nvidia.com/embedded/faq)
- [NVIDIA forum: Why can't one use the developer kits for production use?](https://forums.developer.nvidia.com/t/why-cant-one-use-the-developer-kits-for-production-use/79063)
- [NVIDIA forum: Orin production device vs. Developer Kit](https://forums.developer.nvidia.com/t/nvidia-jetson-orin-production-device-vs-nividia-jetson-orin-developer-kit/291688)
- [NVIDIA blog: JetPack 6.2 brings Super Mode to Orin Nano and Orin NX](https://developer.nvidia.com/blog/nvidia-jetpack-6-2-brings-super-mode-to-nvidia-jetson-orin-nano-and-jetson-orin-nx-modules)
- [NVIDIA forum: Jetson Orin Devkits — TOPS (sparse vs. dense)](https://forums.developer.nvidia.com/t/jetson-orin-devkits-tops/214639)
- [NVIDIA forum: Hardware compatibility (Orin vs. Xavier NX)](https://forums.developer.nvidia.com/t/hardware-compatibility/253758)
- [NVIDIA forum: Orin NX and Orin Nano SOM IO mapping compatibility](https://forums.developer.nvidia.com/t/request-for-confirmation-is-jetson-orin-nx-and-orin-nano-som-io-mapping-compatible/378371)
- [NVIDIA forum: Jetson Nano compatibility with Orin Nano](https://forums.developer.nvidia.com/t/jetson-nano-compatibility-with-jetson-orin-nano/261132)
- [NVIDIA Jetson Product Lifecycle](https://www.developer.nvidia.com/embedded/lifecycle)
- [NVIDIA forum: JetPack 5 End-of-Life notice](https://forums.developer.nvidia.com/t/jetpack-5-upcoming-end-of-life-notice/357716)
- [Connect Tech: Jetson Xavier EOL migration guide](https://connecttech.com/jetson-xavier-eol-migration-guide/)
- [NVIDIA forum: Maximum number of cameras on AGX Orin](https://forums.developer.nvidia.com/t/maximum-number-of-cameras-supported-in-jetson-agx-orin/262675)
- [NVIDIA forum: 8 MIPI cameras on Orin Nano Dev Kit](https://forums.developer.nvidia.com/t/can-i-connect-8-mipi-csi-cameras-on-jetson-orin-nano-dev-kit/280393)
- [NVIDIA forum: Operating temperature for Orin NX in an outdoor traffic camera](https://forums.developer.nvidia.com/t/inquiry-about-acceptable-operating-temperature-for-jetson-orin-nx-in-outdoor-traffic-camera-application/374037)
- [Premio: JCO Series rugged Jetson buying guide](https://premioinc.com/blogs/blog/a-rugged-edge-buying-guide-jco-series-nvidia-jetson-rugged-ai-edge-computers)
- [Seeed Studio: Jetson product selection guide](https://wiki.seeedstudio.com/jetson-product-selection-guide/)
- [NVIDIA Jetson ruggedized systems](https://developer.nvidia.com/embedded/jetson/jetson-ruggedized-systems)
