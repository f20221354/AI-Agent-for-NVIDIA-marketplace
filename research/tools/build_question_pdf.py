"""Build the Question Map PDF (v2) and the matching master markdown table from ONE data list."""
import html, subprocess
from pathlib import Path

OUT_DIR = Path(__file__).resolve().parents[1]   # research/
HTML = OUT_DIR / "question_map.html"
PDF = OUT_DIR / "NVIDIA_Marketplace_Question_Map.pdf"
MD = OUT_DIR / "master_question_table.md"
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"

RANK = {"P0": 0, "P1": 1, "P2": 2, "P3": 3, "–": 9}
LVL = ["P0", "P1", "P2", "P3"]

def demote(p):  # secondary personas count one level lower
    return "–" if p == "–" else LVL[min(RANK[p] + 1, 3)]

def overall_product(d, i, b, u, s):
    """Overall = highest priority among Designer, Integrator, Sales; Beginner and Upgrader one level lower."""
    cands = [d, i, s, demote(b), demote(u)]
    return min((c for c in cands if c != "–"), key=RANK.get)

def overall_business(s, dr):
    """Business questions: highest of Director and Sales (the buyers)."""
    return min((c for c in (s, dr) if c != "–"), key=RANK.get)

# Product rows: (id, question, Designer, Integrator, Beginner, Upgrader, Sales, can, source, answer)
# can: Yes | Fixable | Gap | No
PRODUCT = [
 ("1","How many TOPS does module X have?","P0","P1","P1","P2","P0","Yes","Table","Thor T5000 1,035 · T4000 600 · AGX Orin 64GB 275 · AGX Orin Industrial 248 · AGX Orin 32GB 200 (241 Super) · Orin NX 16GB 100 (157 Super) · Orin Nano 8GB 40 (67 Super) · AGX Xavier 32 · Xavier NX 21 · IGX Orin 700 1,705 with optional dGPU. Not stated: Nano, TX2, IGX T5000"),
 ("2","Power range of module X?","P0","P2","P2","P2","P0","Yes","Table","Nano 5–10 W · Orin Nano 7–15 W (25 Super) · TX2 7.5–15 W · Xavier NX 10–20 W · Orin NX 10–25 W (40 Super) · AGX Xavier 10–30 W · AGX Orin 32GB 15–40 W (60 Super) · AGX Orin 64GB 15–60 W · Industrial 15–75 W · T4000 40–70 W · Thor T5000 / IGX T5000 40–130 W"),
 ("3","How much memory?","P0","P1","P0","P2","P0","Yes","Table","19 of 20. 4 GB Nano · 8 GB TX2, Orin Nano, dev kit, Aetina, Vecow · 16 GB Xavier NX, Orin NX, Seeed · 32 GB AGX Xavier, AGX Orin 32GB, Neousys · 64 GB AGX Orin 64GB, Industrial, IGX Orin 700, T4000 · 128 GB Thor T5000, IGX T5000, IGX Thor kit. AI Blox not stated"),
 ("4","Operating temperature of box X?","–","P0","–","–","P0","Yes","Table","Aetina −25 to 80 °C · Neousys −25 to 70 °C · Vecow −20 to 65 °C · AI Blox −25 to 60 °C · Seeed −20 to 60 °C · Orin Nano dev kit 0 to 35 °C"),
 ("5","Which modules run under 15 W?","P0","–","P2","P2","P1","Yes","Table","Orin Nano 8GB: 40 TOPS at 15 W (best) · Nano 5–10 W · TX2 7.5–15 W but EOL"),
 ("6","Which boxes work at −20 °C or colder?","–","P0","–","–","P1","Yes","Table","All 5 systems; Aetina, Neousys, AI Blox go to −25 °C"),
 ("7","How many LAN ports, what speed?","P2","P0","P2","–","P1","Yes","Table","Neousys 4 (4 PoE) · Vecow 4 (2 PoE) · Aetina 3 (2 PoE) · Seeed 2 (1 PoE) · AI Blox 1 — all 1GbE · IGX Thor kit 25GbE QSFP"),
 ("8","Bare module or ready to use?","P2","P0","P0","–","P1","Fixable","Table + derived","12 modules (need a carrier board) · 2 developer kits · 1 board kit · 5 ready systems. Partner PDFs have no device-type row: the pipeline derives it"),
 ("9","Which module is inside box X?","–","P1","P2","P2","P0","Fixable","Table","Aetina: Orin NX 8GB · Neousys: AGX Xavier 32GB · Seeed: Xavier NX 16GB · Vecow: Xavier NX family (8 GB) · AI Blox: Jetson Nano family. Pipeline links each box to its module row"),
 ("10","How many cameras can box X take?","–","P0","P2","–","P1","Fixable","Calculated","Vecow 6 (4 GMSL + 2 PoE) · Aetina 4 (2 MIPI + 2 PoE) · Neousys 4 PoE · Seeed 3 (2 MIPI + 1 PoE) · AI Blox 1. Pipeline sums the interfaces"),
 ("11","Are the TOPS sparse or dense?","P0","–","P2","P2","P1","Gap","Table + external","Stated for 2 of 17: AGX Orin 32GB INT8 sparse, Neousys INT8 dense. 'Sparse ≈ 2× dense' comes from NVIDIA forums, not the datasheets"),
 ("12","What does Super mode give me?","P1","P2","P1","P2","P2","Gap","Table","Orin Nano 40→67 TOPS (+68%), 15→25 W · Orin NX 100→157 (+57%), 25→40 W · AGX Orin 32GB 200→241 (+21%), 40→60 W · Aetina 70→117. How to enable it: not stated"),
 ("13","Thor vs. AGX Orin: how much faster?","P1","–","P2","P2","P1","Fixable","Calculated","Published peaks only, not real model speed: Thor T5000 vs AGX Orin 64GB 3.8× peak TOPS, 1.5× FP32, 2× memory, 1.33× bandwidth, up to 2.2× power. Peaks differ in precision, sparsity and power basis. T4000's 'over 4×' claim is FP4 vs INT8; like for like 2.2× peak"),
 ("14","Can it run an LLM / X streams at 30 fps?","P1","P1","P0","–","P2","No","—","No benchmarks. Only memory (4–128 GB) and bandwidth (25.6–273 GB/s)"),
 ("15","Input voltage? Runs on 24 V?","–","P0","–","–","P2","Yes","Table","Vecow 9–50 V · Neousys 8–35 V · Aetina, Seeed, AI Blox 12–24 V. All accept 24 V"),
 ("16","Can I use the dev kit in production?","P1","–","P0","–","P2","No","—","Not stated. Only hint: dev kit rated 0–35 °C"),
 ("17","How many cameras can module X support?","P0","–","P2","P2","P2","No","—","0 of 12 module datasheets give camera lanes"),
 ("18","Can it run at 70 °C ambient?","P1","P2","–","P2","P2","Gap","Table","Boxes: Aetina 80 °C, Neousys 70 °C (EOL). Modules give TTP 75–85 °C / junction 90–115 °C, which is not ambient"),
 ("19","Which box powers 4 PoE cameras?","–","P0","–","–","P1","Yes","Table","Only Neousys NRU-120S (4× 802.3at) — EOL → Vecow (6 cameras) or Aetina (4)"),
 ("20","4G / 5G / Wi-Fi?","–","P1","P2","–","P2","Yes","Table","5G: Aetina, Seeed, Vecow · 4G/LTE: AI Blox, Neousys · Wi-Fi/BT: all except Vecow (not stated)"),
 ("21","Which connector does module X use?","P0","–","–","P1","P2","Gap","Table","260-pin SO-DIMM: Nano, Xavier NX, Orin Nano, Orin NX · 699-pin B2B: AGX Xavier, AGX Orin ×3, IGX T5000 · 400-pin: TX2 · not stated: T4000, Thor T5000"),
 ("22","Swap Orin Nano ↔ Orin NX on my board?","P0","–","P2","P0","P2","Gap","Table + description","Same 260-pin. NX: 2.3–2.5× TOPS, 2× memory, 2 vs 0 NVDLA; board must supply 40 W. Dev kit description: its carrier fits both. Full pin compatibility not stated"),
 ("23","Orin module on my Xavier NX / Nano board?","P1","–","–","P0","P2","No","—","Pin compatibility not stated. Same connector does NOT mean drop-in"),
 ("24","Is X still available or EOL?","P2","P2","–","P0","P0","Gap","Table + description","EOL: TX2, Neousys, Seeed · Active: Aetina, Vecow · IGX Orin 700 until 2033 · 14 not stated"),
 ("25","What replaces my EOL product?","P2","P2","–","P0","P1","Fixable","Reasoned","Seeed (21 TOPS) → Aetina (117 TOPS, 5.6×) · Neousys → Vecow · TX2 → Orin Nano/NX (new carrier: 400 → 260 pins). Agent reasoning, not stated in any datasheet"),
 ("26","IP rating / waterproof?","–","P1","–","–","P2","Gap","Table","AI Blox IP67 · Seeed IP40 · 3 not stated"),
 ("27","Is it fanless?","–","P1","–","–","P2","Gap","Table","AI Blox, Seeed, Vecow fanless · Neousys fan/fanless · Aetina not stated"),
 ("28","Total power draw of box X?","–","P2","–","–","P2","Gap","Table","Aetina 78 W · Neousys 30 W · 3 not stated"),
 ("29","Memory bandwidth?","P1","–","P2","–","P2","Yes","Table","Nano 25.6 · TX2, Xavier NX 59.7 · Orin Nano 68 (102 Super) · Orin NX 102 · AGX Xavier 136.5 · AGX Orin 204.8 · T4000, Thor, IGX T5000 273 GB/s"),
 ("30","Which carrier boards fit module X?","P1","–","P2","P2","P2","Gap","Description","Only hint: Orin Nano dev kit carrier fits all Orin NX / Orin Nano modules"),
 ("31","Max temperature at full load?","–","P2","–","–","–","Gap","Table","Aetina, Vecow: depends on power mode · Neousys: + installed peripherals · Seeed: requires airflow"),
 ("32","Which box takes GMSL cameras?","–","P2","–","–","P2","Yes","Table","Vecow EAC-2100: 4 GMSL"),
 ("33","Video encode/decode streams?","P2","P2","–","–","–","No","Description","Not stated (Thor description: dual NVDEC/NVENC only)"),
 ("34","PoE standard and power per port?","–","P2","–","–","–","Gap","Table","802.3at: Neousys ×4, Vecow ×2 · 802.3af: Aetina ×2 (30 W total), Seeed ×1 · AI Blox not stated"),
 ("35","AGX Orin Industrial drop-in for AGX Orin?","P2","–","–","P1","–","Yes","Table + description","Pin-compatible (description). 248 vs 275 TOPS · TTP 85 vs 80 °C · 15–75 vs 15–60 W"),
 ("36","Box size and weight?","P2","P2","–","–","–","Yes","Table","Aetina 164 g · AI Blox 700 g · Vecow 1,300 g · Seeed 1,570 g · Neousys 2,700 g"),
 ("37","Available until when?","P2","–","–","P1","P1","No","Description","Only IGX Orin 700 (2033)"),
 ("38","Which JetPack version?","P2","P2","–","P1","–","Gap","Table","Aetina 6.2 · Seeed 5.1.3 · Neousys 4.4 · others not stated"),
 ("39","Shock / vibration / MIL-STD?","–","P1","–","–","–","Yes","Table","Seeed 50G / 3 Grms · Aetina 10 G / 1 Grms · Neousys, Vecow MIL-STD-810G · AI Blox EN 60068"),
 ("40","Railway certified?","–","P2","–","–","–","Yes","Table","Vecow only: EN50155, EN50121-3-2"),
 ("41","Certifications (CE / FCC)?","–","P1","–","–","P0","Yes","Table","Seeed 6 · Neousys 5 · Vecow 4 · Aetina 3 · AI Blox 1 (CE)"),
 ("42","Functional safety?","P2","–","–","–","–","Gap","Description","IGX Orin 700, IGX T5000 (optional), IGX Thor kit (safety MCU) — descriptions only"),
 ("43","Mounting (DIN rail / wall / VESA)?","–","P1","–","–","–","Gap","Table","Seeed desktop, DIN, wall, VESA · Vecow wall, DIN · Neousys wall · 2 not stated"),
 ("44","Power of IGX Orin 700?","P3","–","–","–","–","Fixable","Description","Description only: up to 125 W without dGPU. Pipeline should extract description facts"),
 ("45","Is the memory ECC?","P2","–","–","–","–","Gap","Description","IGX Orin 700 only"),
 ("46","Can I upgrade the RAM?","–","–","P2","–","–","No","—","Not stated"),
 ("47","Which module is in the 8 GB Vecow?","–","–","–","–","P3","Gap","Table","Xavier NX family only; no Xavier NX 8GB datasheet"),
 ("48","Price?","P2","P2","P0","P2","P1","No","Description","1 of 20: Orin Nano Super Developer Kit $249"),
 ("49","Stock / lead time?","P2","P2","–","P2","P1","No","—","0 of 20"),
 # ---- added in v2: how users really ask
 ("50","Several requirements at once: fanless, −20 °C, 5G, 2+ cameras, 24 V?","P1","P0","P2","P2","P0","Yes","Table","Vecow EAC-2100 meets all 5 (fanless, −20 to 65 °C, 5G, 6 cameras, 9–50 V) · Seeed J2012 meets all 5 but is EOL · Aetina drops out: cooling not stated"),
 ("51","I'm building a warehouse robot with 4 cameras — what should I use?","P0","P0","P0","P1","P1","Fixable","Reasoned","Ready box: Aetina AIB-MN33-S1 — 117 TOPS (Super), 4 cameras (2 MIPI + 2 PoE), CAN bus, 12–24 V, 164 g, Active. Own hardware: Orin NX 16GB module (157 TOPS, 10–40 W)"),
 ("52","Compare product X vs. product Y","P0","P1","P1","P1","P0","Yes","Table","Side by side from the same columns, e.g. Orin Nano 8GB vs Orin NX 16GB: 67 vs 157 TOPS, 8 vs 16 GB, 0 vs 2 NVDLA, same 260-pin connector"),
 ("53","Where in the datasheet is this value?","P2","P2","P2","P2","P0","Yes","Table","Every value carries file + page, e.g. AGX Orin Industrial TTP 85 °C → NVIDIA_Jetson_AGX_Orin_Industrial_datasheet.pdf, page 1"),
 ("54","What's the best Jetson? (vague)","P2","P1","P0","–","P1","Fixable","Agent behaviour","Asks back: use case, power budget, cameras, environment, module or ready box — then filters the catalog"),
 ("55","Industrial I/O: CAN bus, RS-232/485, digital I/O?","P2","P0","–","–","P1","Yes","Table","CAN: all 5 boxes (1 port) · Serial: Vecow 2, Aetina 1, Neousys 1, Seeed 1, AI Blox not stated · Digital I/O: AI Blox 12, Seeed 8 (4 in / 4 out), Aetina 7, Neousys 7 (3 in / 4 out)"),
 ("56","Best AI performance per watt?","P1","–","P2","–","P2","Yes","Calculated","Published peak TOPS ÷ max power, base mode: T4000 8.6 · Thor T5000 8.0 · AGX Orin 32GB 5.0 · AGX Orin 64GB 4.6 · Orin NX 4.0 · Industrial 3.3 · Orin Nano 2.7 · AGX Xavier 1.1 · Xavier NX 1.1 (Super mode: AGX Orin 32GB 4.0 · Orin NX 3.9 · Orin Nano 2.7). Bases differ (sparse/dense), so this is not measured efficiency"),
 ("57","What's the next step up / down from module X?","P1","–","P2","P1","P1","Fixable","Reasoned","Orin Nano 8GB (67) → Orin NX 16GB (157, same connector) → AGX Orin 32GB / 64GB (241 / 275, 699-pin) → T4000 (600) → Thor T5000 (1,035)"),
 ("58","Which boxes use module X?","P2","P1","–","P2","P1","Yes","Table","Orin NX: Aetina · AGX Xavier: Neousys · Xavier NX: Seeed, Vecow · Nano: AI Blox · Orin Nano: dev kit · IGX T5000: IGX Thor kit"),
 ("59","Storage and expansion (NVMe, M.2)?","P2","P1","P2","–","P2","Yes","Table","Onboard: Aetina 128 GB, Seeed 128 GB, Neousys 32 GB (+ 2× 2.5\" bays), AI Blox 16 GB, Vecow 16 GB · M.2 slots: Aetina 3, Vecow 3, Seeed 2, Neousys 1, AI Blox yes · SD card: AI Blox, Vecow"),
 ("60","CPU / CUDA / Tensor cores, GPU generation?","P1","–","P2","P2","P2","Yes","Table","CUDA 128 (Nano) → 2,560 (Thor) · CPU 4 → 14 cores · Tensor 0 (Nano, TX2) → 64 · GPU: Maxwell, Pascal, Volta, Ampere, Blackwell"),
 ("61","Jetson vs. Hailo / Raspberry Pi? (competitor)","P2","P2","P1","–","P1","No","Agent behaviour","Not in the catalog. Agent stays on NVIDIA Marketplace products and offers a catalog-based shortlist instead"),
 ("62","Which SDKs: ROS 2, DeepStream, Isaac?","P1","P2","P1","P2","P2","Gap","Table","Only JetPack for 3 boxes (Aetina 6.2, Seeed 5.1.3, Neousys 4.4). ROS 2 / DeepStream / Isaac not stated"),
 ("63","Send me the datasheet","P2","P2","P2","P2","P1","Yes","Source file","Links the source PDF and page for every product"),
 ("64","USB and display outputs?","P2","P2","P2","–","P2","Yes","Table","USB: Vecow 6 · Seeed 5 · Aetina 4 · Neousys 4 · AI Blox 1 · HDMI: AI Blox, Aetina, Seeed, Vecow · DisplayPort: Neousys, Vecow"),
 ("65","Humidity rating?","–","P2","–","–","–","Yes","Table","Aetina, Seeed 95% @ 40 °C · Vecow 5–95% · Neousys 10–90% (non-condensing) · AI Blox not stated"),
 ("66","Warranty / RMA?","P2","P2","P2","P2","P2","No","—","Not stated in any datasheet"),
 ("67","Export control (ECCN)?","–","–","–","–","P2","No","—","Not stated in any datasheet"),
 ("68","Hard 25 W limit: which modules qualify, and what performance is documented at that power setting?","P0","P2","P2","P2","P1","Yes","Table","Same mode for power and TOPS: Orin NX 16GB 100 TOPS (standard, 10–25 W) — NOT 157, which is Super mode up to 40 W · Orin Nano 8GB 67 TOPS (Super, 7–25 W) · Xavier NX 21 TOPS (10–20 W) · Nano, TX2 (EOL) also fit. AGX Xavier (10–30 W) and AGX Orin (15–40/60 W) can run lower, but no performance at 25 W is documented"),
 ("69","No system meets every requirement: which one would I need to relax?","P2","P0","P2","–","P0","Fixable","Reasoned","Example: 4 PoE cameras, Active product → no exact match (Neousys has 4 PoE but is EOL). Relax the camera interface → Vecow (2 PoE + 4 GMSL, Active) · relax the camera count → Aetina (2 PoE + 2 MIPI, Active) · relax 'Active' → Neousys (EOL)"),
 ("70","What exact SKU should I quote, and which accessories or options are included?","P2","P1","–","P2","P0","Gap","Description","Part numbers only for IGX T5000 (900-23834-0080-000) and Jetson T5000 (900-13834-0080-001, from the IGX T5000 description). Options only as text: Aetina includes 128 GB NVMe; Seeed PoE is optional. Vecow and AI Blox name only a module family. Agent lists what Sales must confirm"),
 ("71","Follow-up chain: 'Which boxes work at −20 °C?' → 'Which of those are fanless?' → 'And which is still Active?'","P2","P0","P2","–","P1","Fixable","Table + agent behaviour","Tests conversation memory. Step 1: all 5 boxes · Step 2: AI Blox, Seeed, Vecow (Neousys fan/fanless, Aetina not stated) · Step 3: Vecow EAC-2100 (Active); Seeed is EOL; AI Blox status not stated"),
 ("72","Wrong assumption: 'Since the Orin Nano 8GB has 2 NVDLA engines, can I run a second model on them?'","P1","P2","P1","P2","P2","Yes","Table","Tests that the agent corrects the user: the Orin Nano 8GB datasheet lists 0 NVDLA engines. Orin NX 16GB has 2. A generic chatbot tends to accept the premise"),
 ("73","Confusing names: 'What's the TOPS of the Orin NX?' / 'Send me the T5000 specs'","P1","P1","P1","P2","P0","Fixable","Table + description","Tests that the agent asks which one. Orin NX 16GB module: 100 / 157 TOPS · Orin NX 8GB inside Aetina: 70 / 117 TOPS (no 8GB module datasheet) · Jetson AGX Thor T5000: 1,035 TOPS, P/N 900-13834-0080-001 · IGX T5000: functional-safety SKU, P/N 900-23834-0080-000, no TOPS figure"),
]

# Business rows: (id, question, Designer, Integrator, Beginner, Upgrader, Sales, Director, can, source, answer)
BUSINESS = [
 ("A1","Can my team trust its numbers?","P0","P1","P2","P1","P1","P0","Yes","Demo","466 values, each with datasheet + page. Verify one live in the PDF"),
 ("A2","What does it do when it doesn't know?","P1","P1","P2","P1","P1","P0","Yes","Demo","Known gaps (price, stock, camera lanes…): says 'not in the datasheets' and routes to an engineer"),
 ("A3","How much time will it save my team?","–","–","–","–","P2","P0","Gap","Illustrative","Seconds instead of hours. Illustrative: 5 engineers × 4 h × 50% × 230 days = 2,300 h/yr ≈ 1.2 engineers"),
 ("A4","How much money will it save us?","–","–","–","–","P1","P0","Gap","Illustrative","$172.5K / $230K / $287.5K per year at $75 / $100 / $125 per hour. Needs their headcount, volume, cost"),
 ("A5","Why you, not the generic chatbot?","–","–","–","–","P0","P0","Yes","Table","3 traps in their datasheets: T4000 '4×' is really 2.2× · AGX Xavier 32 vs 22 TOPS · only 4-PoE box is EOL"),
 ("A6","Will it recommend parts we no longer sell?","P2","P2","–","P1","P0","P1","Gap","Table","Flags 3 EOL products; 14 of 20 have no lifecycle status"),
 ("A7","How do we add new datasheets?","–","–","–","–","–","P1","Yes","Plan","One command: 20 PDFs → 1 Excel catalog"),
 ("A8","What if datasheets conflict or have gaps?","P2","–","–","–","–","P1","Yes","Plan","Data_Quality sheet: 45 automatic findings (9 warnings, 36 info), e.g. T4000 4x claim = 2.2x, Neousys 22 vs 32 TOPS"),
 ("A9","Will it help us sell more?","–","–","–","–","P0","P2","Gap","Plan","3 EOL products become replacement leads; impact not measured yet"),
 ("A10","How long to go live?","–","–","–","–","P1","P1","Gap","Plan","1 layout across 20 of 20 PDFs; depends on their full library"),
 ("A11","How do we measure success?","–","–","–","–","P2","P1","Yes","Plan","Pilot targets: ≥95% accuracy with citation · 50%+ handled without an engineer · answers in under 10 s. Already measured today in the app's Metrics tab (see A22)"),
 ("A12","Can we see what customers ask?","–","–","–","–","P1","P2","No","—","Not built; roadmap"),
 ("A13","Can it hand off to my engineers?","P2","P2","P2","P2","P2","P2","Fixable","Plan","Escalation message today; full hand-off in a pilot"),
 ("A14","Will it scale to thousands of datasheets?","–","–","–","–","–","P2","Fixable","Plan","Explained in the automation plan, not shown"),
 ("A15","Website and Sales tools?","–","–","–","–","P2","–","Fixable","Plan","Same catalog behind website chat and internal assistant"),
 ("A16","What does it cost?","–","–","–","–","P2","–","No","—","Sales handles"),
 # ---- added in v2
 ("A17","Where is our data stored? Is it used to train models?","–","–","–","–","P1","P0","No","Policy","Rapidflare security and data policy, not an FDE answer. Get it from Sales before the call"),
 ("A18","How do you stop it making things up?","P1","P1","P2","P1","P1","P0","Yes","Demo","Answers only from the catalog, cites datasheet + page for every value, says 'not in the datasheets' for gaps, never fills a gap from memory"),
 ("A19","Can it capture leads and pass them to Sales / distributors?","–","–","–","–","P1","P2","Fixable","Plan","Roadmap: capture contact + question and route to Sales or the right distributor"),
 ("A20","How much work is it for my team to maintain?","–","–","–","–","–","P1","Fixable","Plan","Re-run one command when datasheets change; review the Data_Quality sheet"),
 ("A21","When a datasheet changes, who approves the new values, and can we see what changed?","–","–","–","–","P1","P1","Fixable","Plan","Proposal: each run records source file + revision; a change report lists every changed value; an applications-engineering owner approves before publishing, so Sales can trace a quoted spec to its revision. Owner to agree with the Director"),
 # ---- added in v4: the Director evaluating the tool itself
 ("A22","How did you measure accuracy, and how does it do on questions it has never seen?","–","–","–","–","P1","P0","Yes","Demo","Metrics tab: 75% correct on the first run of 40 questions written by someone who never saw the code; 0 confident answers where it should refuse; 100% of 392 citations match their PDF page; 501/501 extracted values found on the cited page"),
 ("A23","When it gets something wrong, how do my engineers correct it?","–","–","–","–","P2","P0","Fixable","Plan","Today: every value shows its file and page, so a wrong one is traced in seconds; fix the source and re-run (under 1 s). Pilot: an engineer-owned corrections sheet that overrides a value with a reason, logged for audit"),
 ("A24","Which questions will still come to my team?","–","–","–","–","P1","P0","Yes","Demo","The 'No' list below (camera lanes, benchmarks, price, stock, warranty, export…). The agent says 'not stated in the datasheets' and routes them; it never guesses"),
 ("A25","Can it read our other documents: design guides, app notes, errata, PCNs?","P1","P2","–","P1","–","P1","Fixable","Plan","Not today: one datasheet layout (20 of 20). Each new document type needs a parser; design guides close the camera-lanes gap (#17), PCNs the lifecycle gap"),
 ("A26","What happens with a scanned PDF or a datasheet in a new layout?","–","–","–","–","–","P1","Yes","Demo","An unreadable PDF is reported in the run log and left out of the catalog, never added as an empty product. A new layout needs one parser rule. Scanned PDFs need OCR, which is not built"),
 ("A27","Who can use it, and can we keep it internal-only?","–","–","–","–","P2","P1","No","Policy","Access control and SSO are Rapidflare platform features; confirm with Sales before the call"),
 ("A28","What does a pilot look like, and what do you need from us?","–","–","–","–","P1","P0","Yes","Plan","Proposal: their full datasheet library + design guides, 50–100 real customer questions with their engineers' answers as the test set, one applications engineer as owner; success = the A11 targets"),
 ("A29","Will it recommend a competitor or a product we don't list?","–","–","–","–","P1","P2","Yes","Demo","No. It answers only from the catalog; a name not in it (e.g. 'EAC-5000') is refused with the closest real products"),
 ("A30","Can it explain terms to customers who aren't experts (TOPS, IP rating, PoE)?","P2","P2","P1","–","P1","P2","Yes","Demo","40 terms: what each is and why it matters, plus the catalog's cited range. Definitions are labelled as general background, not datasheet values"),
 ("A31","How fast does it answer?","–","–","P2","–","P2","P2","Yes","Demo","Catalog step under 1 ms (p95 0.2 ms); a language-model front end would add a few seconds. Target under 10 s"),
]

P = [dict(id=r[0], q=r[1], pri=list(r[2:7]) + [overall_product(*r[2:7])], can=r[7], src=r[8], ans=r[9], ov=overall_product(*r[2:7]))
     for r in PRODUCT]   # Director: their team gets every product question, so it follows the overall priority
B = [dict(id=r[0], q=r[1], pri=list(r[2:8]), can=r[8], src=r[9], ans=r[10], ov=overall_business(r[6], r[7])) for r in BUSINESS]
CUST = ["Designer", "Integrator", "Beginner", "Upgrader", "Sales"]
LABEL = {"Yes": "Yes", "Fixable": "Partly – fixable", "Gap": "Partly – data gap", "No": "No"}
KEYS = ["Yes", "Fixable", "Gap", "No"]

def cnt(rows):
    c = {k: 0 for k in KEYS}
    for r in rows: c[r["can"]] += 1
    return c

def fmt(rows):
    c = cnt(rows)
    return f"{len(rows)} → {c['Yes']} / {c['Fixable']} / {c['Gap']} / {c['No']}" if rows else "–"

def table(rows, business=False):
    pers = CUST + ["Director"]
    h = "<table><thead><tr><th>#</th><th class='q'>Question</th>" + "".join(f"<th class='p'>{p}</th>" for p in pers) + "<th>Can answer?</th><th>Source</th><th class='a'>Answer</th></tr></thead><tbody>"
    for r in rows:
        cells = "".join(f"<td class='p {v.lower() if v != '–' else 'na'}'>{v}</td>" for v in r["pri"])
        new = " <span class='new'>new</span>" if (r["id"].lstrip("A").isdigit() and ((not r["id"].startswith("A") and int(r["id"]) >= 50) or (r["id"].startswith("A") and int(r["id"][1:]) >= 17))) else ""
        h += (f"<tr><td>{r['id']}</td><td class='q'>{html.escape(r['q'])}{new}</td>{cells}"
              f"<td><span class='badge {r['can'].lower()}'>{LABEL[r['can']]}</span></td><td class='src'>{r['src']}</td><td class='a'>{html.escape(r['ans'])}</td></tr>")
    return h + "</tbody></table>"

def by_level(rows, lvl):
    return sorted([r for r in rows if r["ov"] == lvl], key=lambda r: int(r["id"].lstrip("A")))

p0, b0 = by_level(P, "P0"), by_level(B, "P0")
cp0, cb0 = cnt(p0), cnt(b0)
NOS = [r for r in P + B if r["can"] == "No"]
NEED = {"14":"Benchmark data or performance guides","16":"Their policy text / FAQ","17":"Module design guides (camera lanes)","23":"Interface comparison / migration notes",
        "48":"Price list, and permission to show it","49":"Inventory feed","33":"Full NVIDIA module datasheets","37":"Lifecycle table","46":"Full module datasheets",
        "61":"Nothing: by design the agent stays in its catalog","66":"Warranty terms","67":"Export classification list","A12":"Built during a pilot","A16":"Sales, not the FDE","A17":"Rapidflare security / data policy from Sales",
        "A27":"Rapidflare access-control / SSO details from Sales"}

def level_summary():
    out = "<table class='score'><thead><tr><th>Level</th><th>Product questions</th><th>Business questions</th><th>All questions</th></tr></thead><tbody>"
    for lvl in LVL:
        out += f"<tr><td><b>{lvl}</b></td><td>{fmt(by_level(P, lvl))}</td><td>{fmt(by_level(B, lvl))}</td><td><b>{fmt(by_level(P, lvl) + by_level(B, lvl))}</b></td></tr>"
    return out + f"<tr><td><b>Total</b></td><td><b>{fmt(P)}</b></td><td><b>{fmt(B)}</b></td><td><b>{fmt(P + B)}</b></td></tr></tbody></table>"

def persona_score():
    out = "<table class='score'><thead><tr><th>Persona</th>" + "".join(f"<th>{l}</th>" for l in ["P0", "P1", "P2"]) + "</tr></thead><tbody>"
    for i, p in enumerate(CUST + ["Director"]):
        rows = P + B
        out += f"<tr><td><b>{p}</b></td>" + "".join(f"<td>{fmt([r for r in rows if r['pri'][i] == l])}</td>" for l in ["P0", "P1", "P2"]) + "</tr>"
    return out + "</tbody></table>"

css = """
@page { size: A4 landscape; margin: 10mm; }
body { font-family: -apple-system, Helvetica, Arial, sans-serif; font-size: 8.2pt; color:#1a1a1a; }
h1 { font-size: 17pt; margin: 0 0 2px; } .sub { color:#555; margin-bottom:8px; }
h2 { font-size: 12pt; margin: 14px 0 5px; border-bottom: 2px solid #76b900; padding-bottom: 2px; }
p { margin: 3px 0 5px; }
table { width:100%; border-collapse: collapse; margin-bottom: 6px; }
tr { page-break-inside: avoid; }
th { background:#222; color:#fff; font-weight:600; padding:4px 4px; text-align:left; font-size:7.6pt; }
td { border-bottom: 1px solid #ddd; padding: 3px 4px; vertical-align: top; }
td.q { width: 16%; font-weight: 600; } td.a { width: 38%; } td.src { width: 7%; color:#555; font-size:7.4pt; }
td.p, th.p { text-align:center; width: 4.6%; }
td.p0 { background:#fde2e1; font-weight:700; } td.p1 { background:#fff0d6; } td.p2 { background:#f1f6e4; } td.p3 { background:#f3f3f3; } td.na { color:#bbb; }
.badge { padding: 1px 5px; border-radius: 8px; font-weight:700; font-size:7.3pt; white-space:nowrap; }
.badge.yes { background:#d8f0c8; color:#2d6a0f; } .badge.fixable { background:#dbe9fb; color:#1d4f91; } .badge.gap { background:#fff0c2; color:#7a5600; } .badge.no { background:#f8d3d3; color:#9b1c1c; }
.new { background:#76b900; color:#fff; font-size:6.6pt; padding:0 4px; border-radius:6px; font-weight:700; }
table.score td, table.score th { text-align:left; } table.score { width: 78%; }
.note { color:#555; font-size:7.8pt; }
.box { background:#f6f8f2; border-left: 4px solid #76b900; padding: 6px 10px; margin: 6px 0; }
"""

body = f"""
<h1>NVIDIA Marketplace — Question Map by Persona (P0–P3)</h1>
<div class='sub'>Demo prep for the Rapidflare agent · <b>{len(P) + len(B)} questions in total</b> = {len(P)} product questions + {len(B)} business questions · 6 personas · answers from the 20 datasheets · 10 Dec 2026 · v4</div>

<div class='box'><b>Bottom line:</b> of the {len(p0)} everyday (P0) product questions, {cp0['Yes']} are fully answerable from the datasheets and {cp0['Fixable']} more once the pipeline and agent rules are in place.
{cp0['Gap']} are partly answerable because some products leave the value out, and {cp0['No']} cannot be answered: <b>camera lanes per module</b>, the designers' top question, is in none of the 12 module datasheets.
Of the {len(b0)} P0 business questions, {cb0['Yes']} are answerable today; the money figures need the prospect's numbers, and <b>data security</b> needs Rapidflare's policy before the call.
Every gap is data the prospect or Rapidflare owns.</div>

<p><b>Priority:</b> P0 every day · P1 every week, costly if wrong · P2 sometimes · P3 rare · – not relevant to that persona.<br>
<b>Overall priority rule:</b> product questions take the highest priority among Designer, Integrator and Sales, with Beginner and Upgrader counted one level lower (smaller groups). Business questions take the highest of Director and Sales (the buyers).<br>
<b>Can answer?</b> <span class='badge yes'>Yes</span> fully from the datasheets ·
<span class='badge fixable'>Partly – fixable</span> complete once the pipeline derives it or the agent reasons over the catalog ·
<span class='badge gap'>Partly – data gap</span> some products leave the value out ·
<span class='badge no'>No</span> not in the datasheets.<br>
<b>Source:</b> Table = datasheet spec table · Description = datasheet intro paragraph · Calculated = computed from datasheet values · Reasoned = agent reasoning, not stated in any datasheet · External = knowledge from outside the datasheets · Illustrative = placeholder numbers · Demo / Plan / Policy = answered by the demo, the pipeline plan or Rapidflare policy.</p>
<p class='note'>Personas: Designer (builds own hardware with a module) · Integrator (installs ready AI boxes) · Beginner (student / startup) · Upgrader (has EOL products) · Sales (reps and distributors) · Director (Director of Applications Engineering, the buyer on the call; their team receives every product question, so their product priority follows the overall rule, and they rate the business questions directly). Frequencies are estimates from the Sales brief, NVIDIA forums and partner buying guides — validate on the call. <span class='new'>new</span> marks questions added in v2–v4 (v4 adds A22–A31: the Director evaluating the tool itself).</p>

<h2>Scorecard</h2>
<p class='note'>Format: questions → yes / partly–fixable / partly–data gap / no.</p>
{level_summary()}
{persona_score()}

<h2>P0 product questions — every day ({len(p0)})</h2>{table(p0)}
<h2>P1 product questions — every week, costly if wrong ({len(by_level(P,'P1'))})</h2>{table(by_level(P,'P1'))}
<h2>P2 product questions — sometimes ({len(by_level(P,'P2'))})</h2>{table(by_level(P,'P2'))}
<h2>P3 product questions — rare ({len(by_level(P,'P3'))})</h2>{table(by_level(P,'P3'))}
<h2>Agent and business questions ({len(B)}): what the Director asks</h2>
<p>Asked by the people on the call. Answered by the demo, the pipeline plan and Rapidflare policy, not the catalog. Money figures are illustrative until Sales provides headcount, question volume and engineer cost.</p>
{table(sorted(B, key=lambda r: (RANK[r['ov']], int(r['id'][1:]))), business=True)}

<h2>What we cannot answer ({len(NOS)}) — and what closes each gap</h2>
<table class='score'><thead><tr><th>#</th><th>Question</th><th>Overall</th><th>What closes the gap</th></tr></thead><tbody>
{''.join(f"<tr><td>{r['id']}</td><td>{html.escape(r['q'])}</td><td>{r['ov']}</td><td>{NEED[r['id']]}</td></tr>" for r in sorted(NOS, key=lambda r: RANK[r['ov']]))}
</tbody></table>
"""

HTML.write_text(f"<!DOCTYPE html><html><head><meta charset='utf-8'><title>Question Map</title><style>{css}</style></head><body>{body}</body></html>", encoding="utf-8")
r = subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--no-pdf-header-footer", f"--print-to-pdf={PDF}", HTML.as_uri()], capture_output=True, text=True, timeout=120)
HTML.unlink()

# ---- matching markdown master table
def md_rows(rows, business=False):
    pers = CUST + ["Director"]
    out = "| # | Question | " + " | ".join(pers) + " | Overall | Can answer? | Source | Answer |\n|" + "---|" * (len(pers) + 6) + "\n"
    for r in rows:
        out += f"| {r['id']} | {r['q']} | " + " | ".join(r["pri"]) + f" | **{r['ov']}** | {LABEL[r['can']]} | {r['src']} | {r['ans']} |\n"
    return out

md = ["# Master question table (v4)\n", "Generated from the same data as `NVIDIA_Marketplace_Question_Map.pdf`. Overall priority: product = highest of Designer, Integrator, Sales, with Beginner and Upgrader one level lower; business = highest of Director and Sales.\n"]
for lvl in LVL:
    md.append(f"\n## {lvl} product questions\n\n" + md_rows(by_level(P, lvl)))
md.append("\n## Agent and business questions\n\n" + md_rows(sorted(B, key=lambda r: (RANK[r['ov']], int(r['id'][1:]))), business=True))
MD.write_text("".join(md), encoding="utf-8")

print("pdf rc", r.returncode, PDF.stat().st_size)
print("P0 product", fmt(p0), "| P0 business", fmt(b0))
for lvl in LVL: print(lvl, "product", fmt(by_level(P, lvl)), "business", fmt(by_level(B, lvl)))
print("total product", fmt(P), "business", fmt(B), "No:", len(NOS))
