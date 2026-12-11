# Prompted Claude demonstration: the five demo queries

The brief asks for an AI agent prompted with the catalog and its answers to five demo queries. This page records that run. It sits beside the project and is separate from it:

- **Hosted assistant** (https://fde-catalog-demo.vercel.app, and the answers in DEMO_PACK.md section 3): rules-based, deterministic, no model calls.
- **This page:** Claude, prompted with `agent/catalog_agent_prompt.txt` and the generated workbook. Nothing here feeds the pipeline or the web app.

## Run details

- **Date:** 2026-12-11 (started 17:41 local time)
- **Model:** `claude-opus-5-5`, as reported in each run's `modelUsage`. Opus produced every reply (671, 1887, 2303, 3732, 1019 output tokens for Q1–Q5). The CLI also reports a small `claude-haiku-5-5` call per run (29, 34, 25, 22, 25 output tokens). At 22–34 tokens that call can't be the reply; it is a side call the CLI makes on its own.
- **Tool:** `claude` CLI 2.1.329 (Claude Code), print mode, one fresh session per question, 1 turn each, no errors. Total reported cost $3.74.
- **What the answering session saw:** the system prompt from `agent/catalog_agent_prompt.txt`, the workbook text, and one question. No tools, no MCP servers, no settings, skills or slash commands, no session persistence, and an empty temporary working directory outside the repo. The Demo Pack answers, tests, code and this conversation were not supplied.
- **How the workbook was supplied:** Claude can't read the XLSX in this mode, so `research/tools/run_claude_catalog_demo.py` reads `excel_output/nvidia_marketplace_catalog.xlsx` with openpyxl and sends every sheet as text: README, Data_Dictionary (meaning and unit of each column), Catalog joined with Catalog_Sources (each value with its unit and page or derivation), and Specs_Long, Data_Quality and Sources row by row. Empty cells are left out, which the workbook defines as "not stated". The exact text sent is `research/claude_catalog_demo/catalog_input.txt` (153k characters).
- **Raw output:** `research/claude_catalog_demo/q1_raw.json` … `q5_raw.json` (reply, session id, token usage, cost).

### Rerun

```bash
# needs the claude CLI, signed in
PYTHONPATH=. .venv/bin/python research/tools/run_claude_catalog_demo.py
# only rebuild the workbook text, no model call:
PYTHONPATH=. .venv/bin/python research/tools/run_claude_catalog_demo.py --export-only
```

A rerun overwrites the files in `research/claude_catalog_demo/` but not this page, so paste the new replies in and check them again. Wording changes between runs.

## Questions and Claude's replies

Each reply is copied unedited from the `result` field of the raw output and shown as a quote.

### Q1. What is the maximum temperature for the Jetson AGX Orin Industrial, and where does it say so?

> **The only maximum temperature stated for the Jetson AGX Orin Industrial is 85 °C, and it is the module's thermal transfer plate (TTP) limit.** It is not an ambient operating temperature. Source: `NVIDIA_Jetson_AGX_Orin_Industrial_datasheet.pdf`, page 1, spec table, row "Module Max TTP Temperature: 85 °C".
>
> **What this value means**
> - TTP is the module's thermal plate, where your heatsink or cold plate attaches. Your thermal solution must keep that plate at or below 85 °C under your workload and power mode.
> - It does not tell you what air temperature the module can run in. That depends on the carrier board, enclosure and cooling design.
> - For comparison, the standard Jetson AGX Orin 64GB lists 80 °C TTP (`NVIDIA_Jetson_AGX_Orin_64GB_datasheet.pdf`, p.1 table). The Industrial module allows 5 °C more at the plate.
>
> **What I could not verify from the catalog**
> - **Ambient operating temperature range:** not stated. The p.1 description says only "extended temp", with no figures.
> - **Maximum junction temperature:** not stated for this module.
> - **Operating conditions:** the datasheet gives none for the 85 °C figure, such as a power mode. The module's power envelope is 15–75 W (p.1 table).
>
> If the customer needs an ambient rating, it has to come from the complete system or carrier-board datasheet, not this module datasheet. No partner system in this catalog is listed with the AGX Orin Industrial module.

### Q2. Compare the Jetson Orin Nano 8GB with the Jetson Orin NX 16GB.

> # Jetson Orin Nano 8GB vs. Jetson Orin NX 16GB (modules)
>
> **Recommendation:** Choose the **Orin NX 16GB** if you need more AI headroom, 16 GB of memory, or NVDLA offload. It has about 2.3× the published Super-mode TOPS and twice the memory. Choose the **Orin Nano 8GB** if power budget and entry cost come first. Its Super-mode ceiling is 25 W versus 40 W for the NX.
>
> Both modules use the same 260-pin SO-DIMM (69.6 × 45 mm) form factor. The Orin Nano Super Developer Kit datasheet (p.1, description) says its reference carrier is "compatible with all Orin NX/Orin Nano modules." That means one carrier design can support either module, but confirm this for any third-party carrier.
>
> These are **module** specs, not complete-system specs. Sources:
> - `NVIDIA_Jetson_Orin_Nano_8GB_datasheet.pdf`, p.1 table
> - `NVIDIA_Jetson_Orin_NX_16GB_datasheet.pdf`, p.1 table
>
> ## Side-by-side
>
> | Spec | Orin Nano 8GB | Orin NX 16GB |
> |---|---|---|
> | Max AI performance, **base** | 40 TOPS | 100 TOPS |
> | Max AI performance, **Super** | 67 TOPS | 157 TOPS |
> | Max FP32, base | *not stated* | 1.88 TFLOPS |
> | Max FP32, Super | 2.1 TFLOPS | 2.4 TFLOPS |
> | GPU | Ampere, 1,024 CUDA / 32 Tensor cores | Ampere, 1,024 CUDA / 32 Tensor cores |
> | NVDLA engines | **0** | **2** |
> | CPU | 6-core Cortex-A78AE* | 8-core Cortex-A78AE* |
> | Memory | 8 GB LPDDR5 | 16 GB LPDDR5 |
> | Memory bandwidth, base | 68 GB/s | 102 GB/s |
> | Memory bandwidth, Super | 102 GB/s | 102 GB/s |
> | Power envelope, **base** | 7–15 W | 10–25 W |
> | Power envelope, **Super** | 7–25 W | 10–40 W |
> | Module max junction temp | 105 °C | 105 °C |
> | Form factor | 260-pin SO-DIMM (69.6 × 45 mm) | 260-pin SO-DIMM (69.6 × 45 mm) |
>
> *The CPU core type comes from the p.1 description. The core count comes from the p.1 table.
>
> ## Key differences
>
> - **AI compute:** The NX has 2.5× the Nano's TOPS in base mode and about 2.3× in Super mode. Both are published peaks, and neither datasheet states the TOPS basis (precision, sparse vs. dense). Treat the ratio as indicative, not a measured benchmark.
> - **The GPU is the same; the rest of the chip differs.** CUDA and Tensor core counts are identical. The NX's advantage comes from 2 NVDLA engines, 2 more CPU cores, double the memory, and a higher power ceiling.
> - **Super mode narrows the memory gap.** The Nano rises from 68 to 102 GB/s in Super mode, which matches the NX. The NX stays at 102 GB/s in both modes.
> - **FP32 is close in Super mode:** 2.1 TFLOPS for the Nano versus 2.4 TFLOPS for the NX.
>
> ## Things to watch when quoting
>
> - **State the power mode with the number.** Both datasheet descriptions quote the Super-mode power range (Nano 7–25 W, NX 10–40 W), not the base range (Data_Quality notes).
> - **Thermal limits:** 105 °C is a chip junction limit, not an ambient operating rating. Neither module datasheet gives an ambient operating range. That depends on the carrier and enclosure.
>
> ## Could not verify from the catalog
>
> - Nano 8GB base-mode FP32
> - TOPS basis for either module
> - Lifecycle status for either module
> - Module list prices. The $249 figure belongs to the Orin Nano Super *Developer Kit*, not the bare module.

### Q3. I need a fanless box that runs at −20 °C, has 5G, takes at least 2 cameras and runs on 24 V.

> # Recommendation: Vecow EAC-2100
>
> **The Vecow EAC-2100 is the only product in the catalog that verifiably meets all five requirements.** The Aetina AIB-MN33-S1 is a possible alternative, but its datasheet does not state the cooling type, so fanless operation is unconfirmed.
>
> ## Requirement check
>
> | Requirement | **Vecow EAC-2100** | Aetina AIB-MN33-S1 | Seeed reComputer Industrial J2012 |
> |---|---|---|---|
> | Fanless | ✅ Fanless (p.1) | ❓ Not stated | ✅ Fanless (p.1) |
> | Operates at −20 °C | ✅ −20 to 65 °C ambient, depends on power mode (p.1) | ✅ −25 to 80 °C ambient, depends on power mode (p.1) | ✅ −20 to 60 °C ambient, requires airflow (p.1) |
> | 5G | ✅ (p.2) | ✅ (p.2) | ✅ (p.2) |
> | ≥ 2 cameras | ✅ 4× GMSL, plus 2× PoE ports, 802.3at (p.1) | ✅ 2× MIPI CSI, plus 2× PoE ports, 802.3af, 30 W total (p.1) | ✅ 2× MIPI CSI, plus 1× PoE port (p.1) |
> | 24 V input | ✅ 9–50 VDC (p.1) | ✅ 12–24 VDC (p.1) | ✅ 12–24 VDC (p.1) |
> | Lifecycle | **Active** (p.1) | **Active** (p.1) | ⚠️ **EOL** (p.2) |
> | Datasheet | Vecow_EAC_2100_datasheet.pdf | Aetina_AIB_MN33_S1_datasheet.pdf | Seeed_Studio_reComputer_Industrial_J2012_datasheet.pdf |
>
> ## Why the Vecow EAC-2100
> - It meets every requirement and is the only option where all five are confirmed.
> - It has the widest input range. 24 V sits in the middle of 9–50 V, while the Aetina and Seeed boxes top out at exactly 24 V.
> - It has 4 dedicated GMSL inputs, so you can meet the camera requirement without IP cameras.
> - It carries railway certifications: EN50155 and EN50121-3-2 (p.1).
> - Compute: Jetson Xavier NX, 21 TOPS (p.2), 8 GB memory and 16 GB storage (p.1). The TOPS precision basis is not stated.
>
> ## Things to verify with the vendor before quoting
> 1. **Low-temperature margin (Vecow and Seeed):** −20 °C is the exact lower limit for both, with no margin. The Vecow rating depends on power mode, so confirm which power mode is rated at −20 °C.
> 2. **5G modem:** The catalog lists 5G but does not say whether a modem is included or only an M.2 B-key slot is provided (Vecow has a B-key 3052 slot and a SIM slot). Confirm the SKU.
> 3. **Compute module:** The exact module inside the Vecow is not stated. The workbook found no NVIDIA datasheet for an 8 GB Xavier NX, so module-level specs come from the Vecow sheet only.
> 4. **Aetina:** Ask Aetina to confirm the cooling type. If it is fanless, it is a strong option with more compute: Orin NX 8GB, 70 TOPS base and 117 TOPS in Super mode (p.2). Its rating also reaches −25 °C, giving more cold margin.
>
> ## Excluded
> - **Seeed J2012:** It meets the specs on paper but is **EOL**, so it is not recommended for new designs. Its −20 to 60 °C rating also requires airflow, and its description says PoE is optional.
> - **Neousys NRU-120S and AI Blox MX1010-1:** Cellular is 4G/LTE only, not 5G. The NRU-120S is also EOL.
> - **NVIDIA developer kits and modules:** The Orin Nano Super Developer Kit is rated 0 to 35 °C. The modules are not complete boxes.

### Q4. I'm building a warehouse robot with 4 cameras. What should I use?

> # Recommendation for a 4-camera warehouse robot
>
> **Recommendation:** Start with the **Aetina AIB-MN33-S1**. If you need four identical GMSL2 cameras, a battery above 24 V, or MIL-STD shock and vibration ratings, choose the **Vecow EAC-2100** instead.
>
> The right choice depends mostly on your **camera interface**. The catalog only confirms 4+ dedicated camera inputs on these two active systems, and they connect cameras differently:
>
> - **Aetina** has 2× MIPI CSI-2 plus 2× PoE ports. You would need to mix camera types.
> - **Vecow** has 4× GMSL2 plus 2× PoE+ ports. You could use four matched cameras.
>
> ## Side-by-side (complete-system specs)
>
> | Requirement | Aetina AIB-MN33-S1 | Vecow EAC-2100 |
> |---|---|---|
> | Camera inputs | 2 MIPI CSI-2 + 2 PoE = 4 (sum calculated by the catalog, not printed) (p.1) | 4 GMSL2 + 2 PoE = 6 (sum calculated by the catalog) (p.1) |
> | PoE | 802.3af, **30 W total** across 2 ports (p.1) | 802.3at (p.1); total budget not stated |
> | Module inside | Jetson Orin NX 8GB (p.2) | Jetson Xavier NX, 8 GB (p.2) |
> | AI compute (published peak) | 70 TOPS base / **117 TOPS Super mode** (p.2) | 21 TOPS (p.2) |
> | Software | JetPack 6.2 (p.1) | Not stated |
> | DC input | 12–24 V (p.1) | **9–50 V** (p.1) |
> | Max system power | 78 W (p.1) | Not stated |
> | Operating temp (ambient) | −25 to 80 °C, depends on power mode (p.1) | −20 to 65 °C, depends on power mode (p.1) |
> | Shock / vibration | 10 G (IEC 60068-2-27) / 1 Grms (IEC 60068-2-64) (p.2) | MIL-STD-810G Method 516.7 / Method 514.7 Cat. 4 (p.2) |
> | Size / weight | 128 × 96.75 × 27.44 mm, 164 g (p.2) | 106.2 × 150 × 62 mm, 1,300 g (p.1–2) |
> | CAN (motor/BMS bus) | 1 port (p.1) | 1 port (p.1) |
> | Wireless | Wi-Fi/BT, 5G (p.2) | 5G (p.2); Wi-Fi/BT not stated |
> | Cooling | Not stated | Fanless (p.1) |
> | Lifecycle | Active (p.1) | Active (p.1) |
>
> **Sources:**
> - Aetina: `Aetina_AIB_MN33_S1_datasheet.pdf`
> - Vecow: `Vecow_EAC_2100_datasheet.pdf`
>
> ## Why Aetina leads
>
> - It has a newer Orin module and 117 TOPS peak in Super mode.
> - It runs a current JetPack version (6.2).
> - It is small and light, at 164 g.
>
> **Trade-offs:**
> - Two of your four cameras must be PoE (IP) cameras.
> - Both PoE ports share a 30 W budget.
> - The 12–24 V input means a 36/48 V battery pack needs a DC-DC converter.
>
> ## Products excluded
>
> - **Neousys NRU-120S** (4 PoE) and **Seeed reComputer J2012** (3 inputs) are both **EOL**, so they aren't suitable for a new design.
> - **AI Blox MX1010-1:** camera inputs, TOPS and memory are not stated.
> - **Jetson Orin Nano Super Dev Kit ($249):** camera inputs are not stated, and it is rated for only 0–35 °C. It's fine for prototyping, not for deployment.
> - **Bare modules** (Orin NX 16GB, AGX Orin, Jetson T4000/T5000) need a third-party carrier board, and the catalog has no carrier with verified camera inputs for them.
> - **IGX Thor Developer Kit Mini:** it is positioned for robotic safety (safety MCU, 40–130 W), but camera inputs are not stated. Consider it only if you need functional safety.
>
> ## What I could not verify
>
> - **Real performance:** the catalog has no measured benchmarks. The TOPS figures are published peaks, and neither datasheet states their basis (precision, sparse or dense). I can't confirm that either system will run your models on 4 streams at your resolution and frame rate.
> - **Exact compute module:** neither system's module has its own datasheet in the catalog. The Aetina module is Orin NX 8GB; the Vecow module is Xavier NX 8 GB.
> - **MIPI camera count:** I can't confirm whether Aetina's MIPI ports support more than 2 cameras (for example via virtual channels).
> - **Not stated for either system:** IP rating and functional safety.
> - **Vecow PoE:** the per-port and total PoE budget is not stated.
>
> ## To finalize, please confirm
>
> 1. Camera interface and model (MIPI, GMSL2, PoE/GigE or USB), plus resolution and frame rate.
> 2. Battery voltage.
> 3. Whether the robot works alongside people and needs functional safety.
> 4. Your target models, so we can size compute against them.

### Q5. How many cameras can the Jetson Orin NX 16GB module support?

> **I can't answer this from the catalog. The Jetson Orin NX 16GB row does not state a camera count.** Its datasheet entry (NVIDIA_Jetson_Orin_NX_16GB_datasheet.pdf, p.1) has no values for `camera_inputs_total`, `mipi_camera_inputs` or `gmsl_camera_inputs`, and the description doesn't mention cameras. An empty cell means "not stated," not "none," so I can't give you a number.
>
> Also, for a module, the usable camera count depends on the carrier board, which provides the connectors, lane routing and any GMSL or PoE hardware.
>
> **Related information in the catalog (not the 16GB module spec):**
>
> | Product | What it is | Camera-related I/O | Source |
> |---|---|---|---|
> | Aetina AIB-MN33-S1 | Complete system with **Jetson Orin NX 8GB** (not 16GB) | 2 MIPI CSI-2 inputs (4-lane each) and 2 PoE ports (802.3af, 30 W total). The workbook counts these as 4 "camera inputs," but that total is a pipeline estimate, not a datasheet figure. | Aetina_AIB_MN33_S1_datasheet.pdf, p.1 |
> | Jetson Orin Nano Super Developer Kit | Reference carrier, described as "compatible with all Orin NX/Orin Nano modules" | Camera count not stated | NVIDIA_Jetson_Orin_Nano_Super_Developer_Kit_datasheet.pdf, p.1 |
>
> Note that the Aetina system shows what one carrier exposes, and it uses the 8GB module. No 8GB module datasheet is in the catalog (see Data_Quality warning), so it can't be used as proof of what the 16GB module supports.
>
> **For reference, the 16GB module's confirmed specs** (same datasheet, p.1):
> - 100 TOPS in base mode at 10–25 W
> - 157 TOPS in Super mode at 10–40 W
> - 1024 CUDA cores and 32 Tensor cores
> - 16 GB LPDDR5 at 102 GB/s
> - 260-pin SO-DIMM form factor
>
> **Next steps:**
> 1. Check NVIDIA's full Jetson Orin NX module datasheet or design guide for the module's maximum camera and CSI lane capability.
> 2. If the customer is choosing a complete system, tell me the camera type (MIPI, GMSL or PoE/IP) and quantity. I can then check the carriers and partner systems in the catalog against that requirement.

## Reviewer check against the workbook

I checked every number, page and product claim in the five replies against `excel_output/nvidia_marketplace_catalog.xlsx` (Catalog, Catalog_Sources, Specs_Long, Data_Quality). All values, units and page numbers match. Details that look added, such as "GMSL2", "2x 4-lane MIPI CSI-2" and "PoE+", come from the products' description rows in Specs_Long. Claude did not use any source outside the workbook.

The corrections below are the places where a reply says more than the workbook supports.

| Q | Verdict | Correction |
|---|---|---|
| Q1 | Correct | 85 °C TTP, p.1 table; 80 °C for the AGX Orin 64GB; 15–75 W; "extended temp" with no figures. It keeps the TTP limit separate from ambient, as the hosted assistant does. |
| Q2 | One error | It says "neither datasheet states the TOPS basis (precision, sparse vs. dense)". Both p.1 descriptions print **INT8** ("up to 67 INT8 TOPS (Super mode)", "up to 157 INT8 TOPS (Super mode)"); only sparse vs. dense is unstated. The cause is in the workbook: `ai_tops_basis` is empty for both modules and Data_Quality lists them as missing a basis, so Claude followed the column instead of the description. It also recommends the Nano when "entry cost" comes first, but the workbook has no module prices, which the reply itself admits at the end. |
| Q3 | Right pick, one overstatement | Picks the Vecow EAC-2100, like the hosted assistant. The headline says it is "the only product that verifiably meets all five requirements", but its own table shows the Seeed J2012 meeting all five. The Seeed is excluded for being end-of-life, not for failing a requirement, so it should read "the only *active* product". It correctly flags the Seeed's "Fanless" plus "Requires airflow" conflict and the Data_Quality note that its PoE is optional. |
| Q4 | Right pick, one claim too firm | Picks the Aetina AIB-MN33-S1, or the Vecow, like the hosted assistant. The table gives the Vecow's module as "Jetson Xavier NX, 8 GB (p.2)". The workbook has only the family (p.2) and the system's 8 GB memory (p.1), and Data_Quality says its compute module is not stated. Q3 hedged this correctly. It is open that the camera counts (4 and 6) are the pipeline's sum of camera inputs and PoE ports. |
| Q5 | Correct | Declines to give a number, explains that an empty cell means not stated, and points to the carrier board and NVIDIA's design guide. It's the same decision as the hosted assistant. |

**Most important issue:** the Q2 TOPS-basis error. The reply states as fact that something isn't in the datasheet when it is. It comes from a gap in the generated workbook (`ai_tops_basis` isn't filled from description text that gives the precision without sparse/dense), so the hosted assistant reads the same empty column. That gap should be fixed in the pipeline, not in the prompt. *Fixed after this run:* the pipeline now fills `ai_tops_basis` with the printed precision ("INT8 TOPS") for the Orin NX 16GB, Orin Nano 8GB, AGX Orin Industrial, AGX Xavier 32GB and Xavier NX 16GB, notes when it was printed next to the Super-mode figure, and still leaves sparse vs. dense blank where it isn't printed. The replies above are from the earlier workbook and are left unedited.

**Compared with the hosted assistant:** the decisions match on all five (same value in Q1, same picks in Q3 and Q4, same refusal in Q5). Claude adds trade-offs and follow-up questions the rules-based assistant doesn't, such as battery voltage, camera interface and DC-DC conversion. Its errors are in wording that is more confident than the data supports, so its replies need a check like this one before they go to a customer. The hosted assistant gives the same answer every time, and the regression suite checks those answers.
