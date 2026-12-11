"""Question -> tool calls -> cited answer, with session memory and BM25 fallback.

The router is rule-based (regex), so it runs with no model and no API. In the product,
the LLM does this parsing step and writes the prose. The tools, memory and search stay
the same, and the numbers still come only from the catalog.

Run interactively:  python -m agent.ask
"""
import re
import threading
from dataclasses import dataclass, field

from agent.memory import Session
from agent.search import BM25, WEAK
from agent import about, glossary
from agent.tools import Catalog

CAT = Catalog()
BM = BM25(CAT.products)
BY_NAME = {p["display_name"]: p for p in CAT.products}


CURRENT = None          # path of the catalog the globals hold (None = default)
LOCK = threading.RLock()
_LOADED = {}


def use_catalog(path):
    """Point the agent at another catalog file (e.g. one just built in the app)."""
    global CAT, BM, BY_NAME, CURRENT
    with LOCK:
        key = str(path) if path else None
        if key not in _LOADED:
            cat = Catalog(path) if path else Catalog()
            _LOADED[key] = (cat, BM25(cat.products), {p["display_name"]: p for p in cat.products})
        CAT, BM, BY_NAME = _LOADED[key]
        CURRENT = key
        return CAT


def ask_with(path, q, session):
    """Answer on a given catalog. The lock makes the switch-and-answer atomic, so one visitor's upload never
    changes another visitor's answers."""
    with LOCK:
        if CURRENT != (str(path) if path else None):
            use_catalog(path)
        return ask(q, session)
SYSTEMS = {"Partner System", "Developer Kit", "Board Kit"}

# --- product names --------------------------------------------------------------
ALIASES = {  # specific mention -> one product
    "NVIDIA IGX T5000": ["igx t5000"],
    "NVIDIA Jetson AGX Thor T5000": ["agx thor t5000", "thor t5000", "jetson t5000", "agx thor", "jetson thor"],
    "NVIDIA Jetson T4000": ["t4000"],
    "NVIDIA Jetson AGX Orin 64GB": ["agx orin 64gb", "agx orin 64 gb"],
    "NVIDIA Jetson AGX Orin Industrial": ["agx orin industrial", "orin industrial"],
    "NVIDIA Jetson AGX Orin 32GB": ["agx orin 32gb", "agx orin 32 gb"],
    "NVIDIA Jetson Orin NX 16GB": ["orin nx 16gb", "orin nx 16 gb", "nx 16gb"],
    "NVIDIA Jetson Orin Nano 8GB": ["orin nano 8gb module", "orin nano 8gb", "orin nano 8 gb", "orin nano module", "nano 8gb"],
    "NVIDIA Jetson AGX Xavier 32GB": ["agx xavier 32gb", "agx xavier"],
    "NVIDIA Jetson Xavier NX 16GB": ["xavier nx 16gb", "xavier nx 16 gb"],
    "NVIDIA Jetson Nano": ["jetson nano"],
    "NVIDIA Jetson TX2": ["tx2"],
    "NVIDIA IGX Thor Developer Kit Mini": ["igx thor developer kit", "igx thor dev kit", "igx thor kit", "igx thor"],
    "NVIDIA Jetson Orin Nano Super Developer Kit": ["orin nano super developer kit", "orin nano developer kit",
                                                    "orin nano dev kit", "orin nano super dev kit", "dev kit", "developer kit"],
    "NVIDIA IGX Orin 700": ["igx orin 700", "igx orin"],
    "Aetina AIB-MN33-S1": ["aib-mn33-s1", "aib-mn33", "aetina"],
    "Neousys NRU-120S": ["nru-120s", "neousys"],
    "Seeed Studio reComputer Industrial J2012": ["recomputer", "j2012", "seeed"],
    "Vecow EAC-2100": ["eac-2100", "vecow"],
    "AI Blox Blox - MX1010-1": ["mx1010", "ai blox", "blox"],
}
FAMILIES = {  # vague mention -> several products: ask which one
    "orin nx": ["NVIDIA Jetson Orin NX 16GB", "Aetina AIB-MN33-S1"],
    "t5000": ["NVIDIA IGX T5000", "NVIDIA Jetson AGX Thor T5000"],
    "agx orin": ["NVIDIA Jetson AGX Orin 64GB", "NVIDIA Jetson AGX Orin 32GB", "NVIDIA Jetson AGX Orin Industrial"],
    "orin nano": ["NVIDIA Jetson Orin Nano 8GB", "NVIDIA Jetson Orin Nano Super Developer Kit"],
    "xavier nx": ["NVIDIA Jetson Xavier NX 16GB", "Seeed Studio reComputer Industrial J2012", "Vecow EAC-2100"],
    "thor": ["NVIDIA Jetson AGX Thor T5000", "NVIDIA IGX Thor Developer Kit Mini"],
    "igx": ["NVIDIA IGX T5000", "NVIDIA IGX Thor Developer Kit Mini", "NVIDIA IGX Orin 700"],
}
FAMILY_NOTE = {"orin nx": "Orin NX 16GB module, or the Orin NX 8GB inside the Aetina AIB-MN33-S1",
               "t5000": "the IGX T5000 (industrial) or the Jetson AGX Thor T5000"}


def find_products(q):
    """Return (products, ambiguous_family). Longest alias wins; matched text is removed."""
    found, text = {}, re.sub(r"\b(\d+)\s?gb\b", r"\1gb", q)
    pairs = [(a, n) for n, al in ALIASES.items() for a in al]
    pairs += [(a[:-2], n) for a, n in pairs if re.search(r"\d+gb$", a)]      # "agx orin 64" also means 64GB
    pairs += [(a.replace("-", ""), n) for a, n in pairs if "-" in a]          # "eac2100" means EAC-2100
    pairs = sorted(set(pairs), key=lambda x: -len(x[0]))
    for alias, name in pairs:
        pat = rf"(?<![\w-]){re.escape(alias)}(?![\w-])"
        if m := re.search(pat, text):
            found.setdefault(name, m.start())
            text = re.sub(pat, lambda x: " " * len(x.group(0)), text)   # keep positions
    found = sorted(found, key=found.get)                                  # order of mention
    for fam in sorted(FAMILIES, key=len, reverse=True):
        if re.search(rf"\b{fam}\b", text):
            sizes = set(re.findall(r"\b(\d+)gb\b", text))
            pick = [n for n in FAMILIES[fam] if any(n.lower().endswith(f" {s}gb") for s in sizes)]
            if len(pick) == 1 and pick[0] not in found:        # "orin nx with 16gb of memory"
                return found + pick, None, re.sub(rf"\b{fam}\b", " " * len(fam), text)
            return found, fam, text
    return found, None, text


# --- attributes -----------------------------------------------------------------
ATTRS = [  # (pattern, columns)
    (r"sparse|dense", ["ai_tops", "ai_tops_basis"]),
    (r"super mode", ["ai_tops", "ai_tops_super", "power_max_w", "power_super_max_w", "memory_bw_gbps", "memory_bw_super_gbps"]),
    (r"\btops\b|ai (performance|compute)|faster", ["ai_tops", "ai_tops_super", "ai_tops_basis", "fp32_tflops"]),
    (r"bandwidth", ["memory_bw_gbps", "memory_bw_super_gbps"]),
    (r"\bmemory\b|\bram\b", ["memory_gb", "memory_type"]),
    (r"\becc\b", ["ecc_memory"]),
    (r"poe (power )?budget|poe power|power per port|total poe", ["poe_budget_w", "poe_standard", "poe_ports"]),
    (r"power draw|power consumption", ["max_power_consumption_w", "power_max_w"]),
    (r"(?<!poe )\bpower\b(?! budget| per port)|watt|\btdp\b", ["power_min_w", "power_max_w", "power_super_max_w"]),
    (r"temperature|\btemps?\b|thermal|°c|ambient|\bhot\b|\bcold", ["operating_temp_min_c", "operating_temp_max_c", "operating_temp_condition",
                                                "module_ttp_max_c", "module_junction_max_c"]),
    (r"\blan\b|ethernet", ["ethernet_ports", "ethernet_max_gbps", "sfp_qsfp_ports", "poe_ports"]),
    (r"poe standard|per port", ["poe_standard", "poe_budget_w", "poe_ports"]),
    (r"gmsl", ["gmsl_camera_inputs"]),
    (r"camera", ["camera_inputs_total", "mipi_camera_inputs", "gmsl_camera_inputs", "poe_ports"]),
    (r"module (is )?inside|which module", ["compute_module", "module_family", "linked_module_id"]),
    (r"bare|ready to use|ready-to-use|device type", ["category", "device_type"]),
    (r"voltage|\d+\s?v\b", ["input_voltage_min_v", "input_voltage_max_v"]),
    (r"connector|form factor|\bpins?\b|pin-|pinout|swap|drop-in|\bfits?\b(?!.{0,40}\b(?:payload|weight|kg|g|limit|allowance|budget|mm|clearance|enclosure|cabinet|upright|height|space)\b)(?<!\bmm of clearance\b)|carrier board", ["form_factor", "pin_compatible_with"]),
    (r"\beol\b|end[- ]of[- ]life|available|lifecycle|still (a )?current|current product|still (sell|sold|selling)|can (we )?(still )?sell|until when|discontinued|still (sold|made|supported)|supported|end of support|obsolete|in production|new designs?|\bcount on", ["lifecycle_status", "lifecycle_until_year"]),
    (r"\bip\d*\b|ip rating|waterproof", ["ip_rating"]),
    (r"fanless|cooling|\bfan\b", ["cooling"]),
    (r"size|dimension|how big", ["length_mm", "width_mm", "height_mm", "weight_g"]),
    (r"\bheight\b|\btall\b|\btaller\b|\bshorter\b|\bclearance\b|\bupright\b", ["height_mm"]),
    (r"\bwidth\b|\bwider\b|\bnarrower\b", ["width_mm"]),
    (r"weight|weigh|how heavy|\bmass\b|\bgrams?\b|\bkg\b", ["weight_g"]),
    (r"jetpack|sdk|ros ?2|deepstream|isaac", ["sdk_support"]),
    (r"shock|vibration|mil-std", ["shock_rating", "vibration_rating", "certifications"]),
    (r"certif|railway|\btrains?\b|\bce\b|\bfcc\b", ["certifications"]),
    (r"functional safety|safety", ["functional_safety"]),
    (r"mounting|din|vesa|wall", ["mounting"]),
    (r"price|cost|\$|go(es)? for\b|sells? for|how much (is|are) (the |a |an )?[a-z]", ["price_usd"]),
    (r"\b[45]g\b|lte|wi-?fi|cellular|wireless", ["cellular", "has_wifi_bt"]),
    (r"canbus|rs-?232|rs-?485|serial|digital i/?o|industrial i/?o", ["has_can", "can_ports", "serial_ports", "dio_channels", "di_channels", "do_channels"]),
    (r"storage|nvme|m\.2|expansion|ssd", ["storage_gb", "m2_slots", "m2_keys", "drive_bays_2_5in"]),
    (r"nvdla", ["nvdla_engines"]),
    (r"\bcpu\b|cuda|tensor|gpu", ["cpu_cores", "cpu_model", "cuda_cores", "tensor_cores", "gpu_architecture", "nvdla_engines"]),
    (r"usb|display|hdmi", ["usb_ports", "has_hdmi", "has_displayport"]),
    (r"humidity", ["humidity_rating"]),
    (r"\bsku\b|part number|accessor", ["part_number"]),
    (r"datasheet|source|which page|where in", ["source_file"]),
]

NOT_IN_DATA = [  # topics the 20 datasheets do not cover at all: (pattern, topic, who can answer it)
    (r"\bstock\b|lead time|deliver(y|ies)\b|ship(ping)? (time|date)|when can (we|i) get", "stock and lead times",
     "Sales can confirm availability"),
    (r"ship(ping)? (cost|price|fee|charge)s?|freight|delivery (cost|charge|fee)s?|customs|import dut", "shipping costs",
     "Sales needs to quote the order"),
    (r"discount|\bbulk\b|volume (price|pricing|order)|quantity (price|pricing|break)|\bmoq\b|minimum order|quote me|"
     r"\bgst\b|\bvat\b|sales tax|incl(uding|\.)? tax|"
     r"\b\d{2,}\s+(?:[\w-]+\s+){0,5}?(units|pcs|pieces|boards|modules|kits|systems|boxes)\b(?=.*\b(price|cost|total|quote|pay)\b)|"
     r"\b(price|cost|total|quote|pay)\b.*\b\d{2,}\s+(?:[\w-]+\s+){0,5}?(units|pcs|pieces|boards|modules|kits|systems|boxes)\b",
     "order pricing (quantities, discounts, taxes such as GST/VAT)", "Sales needs to quote the order"),
    (r"warranty|\brma\b", "warranty / RMA terms", "Sales can confirm the terms"),
    (r"eccn|export control", "export classification (ECCN)", "Sales or compliance can confirm"),
    (r"\bllm\b|fps|benchmark|streams at|inference speed|tokens|faster than real[- ]?time|(in|at) real[- ]?time|"
     r"real[- ]?time (speech|transcri|inference|video|detection|recognition|audio)|transcri|speech (model|recognition)|"
     r"\bmy (\w+ )?model\b",
     "benchmarks (how fast a given model runs)", "we need a benchmark of your model on the target hardware"),
    (r"encode|decode|nvenc|nvdec", "video encode/decode stream counts", "an engineer can confirm from NVIDIA's codec tables"),
    (r"upgrade the ram|upgradeable|upgrade ram", "whether memory is upgradeable", "an engineer can confirm"),
    (r"in production|production use", "whether the developer kit is approved for production", "an engineer can confirm"),
]
OUT_OF_SCOPE = r"hailo|raspberry|coral|qualcomm|intel|amd\b|competitor"


def attrs_in(q):
    cols = []
    for pat, cs in ATTRS:
        if re.search(pat, q):
            cols += [c for c in cs if c not in cols]
    if "poe_budget_w" in cols and not re.search(r"power (draw|consumption)|consum|\btdp\b|the (box|computer|system)'?s? power", q):
        cols = [c for c in cols if c not in ("power_min_w", "power_max_w", "power_super_max_w")]
    return cols


# --- requirements (filters) -----------------------------------------------------
def num(x):
    return float(x.replace(",", ""))


NUMBER_WORDS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9,
                "ten": 10, "eleven": 11, "twelve": 12, "sixteen": 16, "thirty-two": 32, "thirty two": 32, "sixty-four": 64,
                "sixty four": 64, "a couple of": 2, "a pair of": 2, "a dozen": 12, "dozen": 12}


def number_words(q):
    """'four PoE cams' -> '4 PoE cams' (only before a countable word, so 'one of those' stays)."""
    for w, n in sorted(NUMBER_WORDS.items(), key=lambda x: -len(x[0])):
        q = re.sub(rf"\b{w}\b(?= ?(\w+[- ])?(poe|cam|camera|cameras|ports?|mipi|gmsl|usb|ethernet|lan|canbus|can|serial|rs|"
                   rf"inputs?|channels?|gb|gigs?|gigabytes?)\b)", str(n), q)
    return q


def normalise(q):
    """Same meaning, one spelling, so rules see 'four PoE cams' and '4 poe cameras' alike."""
    q = re.sub(r"\s+", " ", q.replace("\u00a0", " ")).strip()
    q = re.sub(r"\bpower[- ]over[- ]ethernet\b|\bpoe\+|\bpoe plus\b", "poe", q)
    q = number_words(q)
    q = re.sub(r"(?<=\d),(?=\d{3}\b)", "", q)                     # "1,250 g" -> "1250 g"
    q = re.sub(r"\b(?:no|not) (?:more|greater|heavier|higher|bigger|larger) than\b|\bnot (?:over|above|exceeding)\b|"
               r"\bmust not exceed\b|\bdoes not exceed\b|\bshould not exceed\b", "at most", q)
    q = re.sub(r"\b(?:no|not) (?:less|fewer|lower|smaller|lighter) than\b|\bnot (?:under|below)\b", "at least", q)
    q = re.sub(r"\((\d+ ?gb)\)", r"\1", q)                                          # "orin nano (8gb)"
    q = re.sub(r"(\d+) ?(?:gigs?|gigabytes?|gb)(?: of (?:memory|ram))?\b", r"\1gb", q)       # "16 gigs of memory"
    q = re.sub(r"\b(nx|nano|agx orin|xavier)[- ]?(4|8|16|32|64)\b(?!gb| ?w\b| ?tops)", r"\1 \2gb", q)   # "nx16", "nano8"
    q = re.sub(r"\bcams?\b|\bcamera\b(?! inputs?| lanes?| interface)", "cameras", q)
    return q


NO_AIRFLOW = (r"\bsealed\b|\bairtight\b|\bunventilated\b|no (?:forced )?(?:airflow|air flow|ventilation|vents?)|"
              r"without (?:any )?(?:airflow|air flow|ventilation)|\bno fans? in the (?:enclosure|cabinet)")


WORD_N = {"a": 1, "an": 1, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6}


def load_list(q):
    """'one 8 W camera plus one 25 W camera' -> [(1, 8.0), (1, 25.0)]; needs at least one watt figure per device."""
    if not re.search(r"\bpoe\b|\bpower\b|\bbudget\b|\bsupply\b|\bdrive\b|\brun\b", q):
        return []
    found = re.findall(r"(?:\b(\d+|a|an|one|two|three|four|five|six)\s*(?:x\s*)?)?(\d+(?:\.\d+)?)\s*-?\s*w(?:atts?)?\s+"
                       r"(?:poe\s+)?(?:ip\s+)?(?:cameras?|devices?|loads?|sensors?|radios?|aps?)\b", q)
    out = []
    for k, w in found:
        k = WORD_N.get(k, None) if k and not k.isdigit() else int(k) if k else 1
        out.append((k or 1, num(w)))
    return out if len(out) >= 2 or (out and out[0][0] > 1) else []


def poe_demand(q):
    """Powered devices in the question -> (count, total W, '2 × 14 W'), or None.
    'N cameras each need W', 'N cameras draw W each', 'N x W', 'one 8 W camera plus one 25 W camera'."""
    dev = r"(?:poe\s*)?(?:ip\s*)?(?:cameras?|devices?|ports?|sensors?|radios?|aps?)"
    m = (re.search(rf"(\d+)\s*(?:x\s*)?{dev}\b.{{0,40}}?\beach\b.{{0,30}}?(\d+(?:\.\d+)?)\s*w\b", q)
         or re.search(rf"(\d+)\s*(?:x\s*)?{dev}\b.{{0,30}}?(\d+(?:\.\d+)?)\s*w(?:atts?)?\s*each\b", q)
         or re.search(r"(\d+)\s*x\s*(\d+(?:\.\d+)?)\s*w\b(?=.{0,30}poe)|poe.{0,40}?(\d+)\s*x\s*(\d+(?:\.\d+)?)\s*w\b", q))
    if m:
        g = [x for x in m.groups() if x]
        n, w = int(g[0]), num(g[1])
        return n, n * w, f"{n} × {w:g} W"
    if loads := load_list(q):
        n, total = sum(k for k, _ in loads), sum(k * w for k, w in loads)
        return n, total, " + ".join(f"{k} × {w:g} W" if k > 1 else f"{w:g} W" for k, w in loads)
    return None


INTERFACES = [  # key, words, count column, name
    ("gmsl", r"gmsl", "gmsl_camera_inputs", "GMSL camera inputs"),
    ("mipi", r"mipi|csi-?2?", "mipi_camera_inputs", "MIPI camera inputs"),
    ("can", r"canbus", "can_ports", "CAN ports"),
    ("serial", r"serial|rs-?232|rs-?485|com", "serial_ports", "serial ports"),
    ("ethernet", r"ethernet|lan|gbe|rj-?45", "ethernet_ports", "Ethernet ports"),
    ("usb", r"usb", "usb_ports", "USB ports"),
    ("dio", r"digital i/?o|dio|gpio", "dio_channels", "digital I/O channels"),
    ("sfp", r"sfp\+?|qsfp", "sfp_qsfp_ports", "SFP/QSFP ports"),
]


def requirements(q):
    """Requirements stated in this question: key -> (label, columns, test)."""
    q = number_words(re.sub(r"\s{2,}", " ", q))      # product names are blanked out: close the gap first
    r = {}
    if m := re.search(r"(strictly (?:under|below|less than)|under|below|less than|at most|max(?:imum)?|limit of|up to|within|without exceeding|must not exceed|≤|<)\s*(?:a\s+)?(?:hard\s+)?\s*(\d+)\s*w\b|(\d+)\s*w\s+(?:(?:module|power)\s+)*(cap|limit|budget|max)", q):
        w = num(m.group(2) or m.group(3))
        if m.group(1) and re.match(r"strictly|less than|<", m.group(1)):
            r["power"] = (f"< {w:g} W (maximum base power)", "power_max_w", lambda v, w=w: v < w)
        else:
            r["power"] = (f"≤ {w:g} W (maximum base power)", "power_max_w", lambda v, w=w: v <= w)
    if m := re.search(r"(strictly (?:under|below|less than|lighter than)|under|below|less than|lighter than|at most|≤|<)\s*(\d+(?:\.\d+)?)\s*(kg|g)\b", q):
        g = num(m.group(2)) * (1000 if m.group(3) == "kg" else 1)
        if re.match(r"strictly|less than|lighter than|under|below|<", m.group(1)):
            r["weight"] = (f"< {g:g} g", "weight_g", lambda v, g=g: v < g)
        else:
            r["weight"] = (f"≤ {g:g} g", "weight_g", lambda v, g=g: v <= g)
    if m := re.search(r"(\d+)\s*(?:\+|or more)?\s*(?:x\s*)?poe\+?(?:[- ](?:powered\s*)?(?:ip\s*)?(?:cameras|ports?|devices))?\b|"
                      r"(\d+)\s*(?:ip\s*)?cameras\s*(?:over|via|with|using|on|through|from)\s*poe|(\d+)\s*ports? of poe", q):
        n = int(m.group(1) or m.group(2) or m.group(3))
        if re.search(r"exactly\s*$", q[:m.start()]):
            r["poe"] = (f"exactly {n} PoE port{'s' * (n != 1)}", "poe_ports", lambda v, n=n: v == n)
        else:
            r["poe"] = (f"≥ {n} PoE ports", "poe_ports", lambda v, n=n: v >= n)
    elif m := re.search(r"(\d+)\s*(?:\+|or more)?\s*(?:cameras|camera inputs?)\b|(?:at least|least)\s*(\d+)\s*(?:cameras|camera inputs?)\b", q):
        n = int(m.group(1) or m.group(2))
        if re.search(r"exactly\s*$", q[:m.start()]):
            r["cameras"] = (f"exactly {n} camera inputs", "camera_inputs_total", lambda v, n=n: v == n)
        elif "input" in m.group(0):           # "4 camera inputs and PoE": two separate conditions
            r["cameras"] = (f"≥ {n} camera inputs", "camera_inputs_total", lambda v, n=n: v >= n)
            if re.search(r"\bpoe\b", q):
                r["poe"] = ("≥ 1 PoE port", "poe_ports", lambda v: v >= 1)
        elif re.search(r"\bpoe\b", q):      # "poe ports for 4 cameras": the cameras are PoE-powered
            r["poe"] = (f"≥ {n} PoE ports", "poe_ports", lambda v, n=n: v >= n)
        else:
            r["cameras"] = (f"≥ {n} cameras", "camera_inputs_total", lambda v, n=n: v >= n)
    if demand := poe_demand(q):
        n, total, parts = demand
        r["poe_budget"] = (f"PoE budget ≥ {total:g} W ({parts})", "poe_budget_w", lambda v, t=total: v >= t)
        r["poe"] = (f"≥ {n} PoE ports", "poe_ports", lambda v, n=n: v >= n)
    if m := re.search(r"(\d+(?:\.\d+)?)\s*(kg|g)\s+(?:payload\s+|weight\s+|mass\s+)?(?:limit|allowance|budget|cap|ceiling|max(?:imum)?)\b", q):
        g = num(m.group(1)) * (1000 if m.group(2) == "kg" else 1)
        r["weight"] = (f"≤ {g:g} g", "weight_g", lambda v, g=g: v <= g)
    if m := re.search(r"\b(?:limit|allowance|budget|cap|ceiling|max(?:imum)?)\s+of\s+(\d+(?:\.\d+)?)\s*(kg|g)\b", q):
        g = num(m.group(1)) * (1000 if m.group(2) == "kg" else 1)
        r["weight"] = (f"≤ {g:g} g", "weight_g", lambda v, g=g: v <= g)
    if m := re.search(r"\bexactly\s*(\d+(?:\.\d+)?)\s*(kg|g)\b", q):
        g = num(m.group(1)) * (1000 if m.group(2) == "kg" else 1)
        r["weight"] = (f"= {g:g} g", "weight_g", lambda v, g=g: v == g)
    if m := re.search(r"(strictly (?:over|above|more than|heavier than)|more than|over|above|heavier than|greater than|at least|>|≥)\s*(\d+(?:\.\d+)?)\s*(kg|g)\b", q):
        g = num(m.group(2)) * (1000 if m.group(3) == "kg" else 1)
        if m.group(1) in ("at least", "≥"):
            r["weight_min"] = (f"≥ {g:g} g", "weight_g", lambda v, g=g: v >= g)
        else:
            r["weight_min"] = (f"> {g:g} g", "weight_g", lambda v, g=g: v > g)
    if m := re.search(r"(at least|minimum of|min\.?|no less than|≥|more than|over|>)\s*(\d+)\s*gb\b(?!\s*/s)|(\d+)\s*gb\s*(?:\+|or more)", q):
        gb = num(m.group(2) or m.group(3))
        if m.group(1) in ("more than", "over", ">"):
            r["memory"] = (f"> {gb:g} GB memory", "memory_gb", lambda v, gb=gb: v > gb)
        else:
            r["memory"] = (f"≥ {gb:g} GB memory", "memory_gb", lambda v, gb=gb: v >= gb)
    if re.search(NO_AIRFLOW, q):
        r["no_airflow"] = ("works without airflow (sealed / no ventilation)", "operating_temp_condition",
                           lambda v: not re.search(r"airflow|fan|ventilat|forced air|heatsink", str(v), re.I))
    if m := re.search(r"(?<![\w-])[−-]\s?(\d+)\s*(?:°\s*c?|c\b|celsius|deg)", q):
        t = -num(m.group(1))
        r["cold"] = (f"runs at {t:g} °C", "operating_temp_min_c", lambda v, t=t: v <= t)
    if m := re.search(r"(?<![−\w-])(\d+)\s*(?:°\s*c?|c\b|celsius)", q):
        t = num(m.group(1))
        if t >= 40:
            r["hot"] = (f"runs at {t:g} °C ambient", "operating_temp_max_c", lambda v, t=t: v >= t)
    vcols = ["input_voltage_min_v", "input_voltage_max_v"]
    either = bool(re.search(r"\beither\b|\bany of\b|\bone of\b", q))
    if m := re.search(r"(?<![\w.])(\d{1,3}(?:\.\d+)?)\s?v?\s*(?:-|to|and)\s*(\d{1,3}(?:\.\d+)?)\s?v(?:dc)?\b", q):
        a, b = sorted((num(m.group(1)), num(m.group(2))))
        if either:
            r["voltage"] = (f"accepts {a:g} V or {b:g} V", vcols,
                            lambda lo, hi, a=a, b=b: lo is not None and hi is not None and (lo <= a <= hi or lo <= b <= hi))
        else:
            r["voltage"] = (f"accepts the whole {a:g}–{b:g} V range", vcols,
                            lambda lo, hi, a=a, b=b: lo is not None and hi is not None and lo <= a and hi >= b)
    elif vs := [num(x) for x in re.findall(r"(?<![\w.])(\d{1,3}(?:\.\d+)?)\s?v(?:dc)?\b", q)]:
        anyof = either or (len(vs) > 1 and re.search(r"\bor\b", q))
        ok = any if anyof else all
        txt = (" or " if anyof else " and ").join(f"{v:g} V" for v in vs)
        r["voltage"] = (f"accepts {txt}", vcols,
                        lambda lo, hi, vs=tuple(vs), ok=ok: lo is not None and hi is not None and ok(lo <= v <= hi for v in vs))
    if m := re.search(r"(at least|minimum of|min\.?|over|more than|above|greater than|≥|>)\s*(\d+)\s*tops|(\d+)\s*\+\s*tops|(\d+)\s*tops or more", q):
        t = num(m.group(2) or m.group(3) or m.group(4))
        if m.group(1) in ("over", "more than", "above", "greater than", ">"):
            r["tops"] = (f"> {t:g} TOPS (base)", "ai_tops", lambda v, t=t: v > t)
        else:
            r["tops"] = (f"≥ {t:g} TOPS (base)", "ai_tops", lambda v, t=t: v >= t)
    if re.search(r"\b5g\b", q) and not re.search(r"\b4g\b|lte|wi-?fi", q):
        r["5g"] = ("5G", "cellular", lambda v: "5g" in str(v).lower())
    if re.search(r"fanless", q):
        r["fanless"] = ("fanless", "cooling", lambda v: str(v).lower() == "fanless")
    for key, word, col, name in INTERFACES:
        if not re.search(rf"\b(?:{word})\b", q):
            continue
        adj = r"(?:independent|separate|dedicated|isolated|native|onboard|physical)\s+"
        unit = r"(?:\s+(?:ports?|inputs?|channels?|interfaces?|connectors?|cameras?|buses))?"
        m = (re.search(rf"(exactly\s+)?(\d+)\s*(?:x\s*)?(?:{adj})*(?:{word})\b{unit}", q)
             or (re.search(rf"(exactly\s+)?(\d+)\s*(?:x\s*)?(?:{adj})*cameras?\b", q) if key in ("gmsl", "mipi") else None)
             or re.search(rf"(?:{word})\b{unit}\s+for\s+(exactly\s+)?(\d+)", q))
        if m:
            n = int(m.group(2))
            if m.group(1):
                r[key] = (f"exactly {n} {name}", col, lambda v, n=n: v == n)
            else:
                r[key] = (f"≥ {n} {name}", col, lambda v, n=n: v >= n)
            if key in ("gmsl", "mipi"):
                r.pop("cameras", None)          # "GMSL inputs for five cameras": the count is GMSL, not the total
        elif key in ("gmsl", "mipi") and not re.search(r"\b(what|how many|count|number of)\b", q):
            r[key] = (f"≥ 1 {name}", col, lambda v: v >= 1)
        elif key == "can":
            r[key] = ("CAN bus", "has_can", lambda v: bool(v))
    # "two PoE cameras and still have two Ethernet ports free": the cameras occupy Ethernet ports too
    if (m := re.search(r"(\d+)\s+(?:\w+\s+)?(?:poe\s+)?(?:ip\s+)?cameras?\b.{0,60}?\b(\d+)\s+(?:\w+\s+)?"
                       r"(?:ethernet|lan|gbe|rj-?45)\s+ports?\s+(?:(?:be|are|is|remain|stay|still)\s+)?(?:left\s+)?(?:free|spare|left|available|unused|open)", q)):
        cams, free = int(m.group(1)), int(m.group(2))
        r["ethernet"] = (f"≥ {cams + free} Ethernet ports ({cams} for the PoE cameras + {free} free)", "ethernet_ports",
                         lambda v, n=cams + free: v >= n)
    # "one Ethernet jack goes to the router; can the other two power a PoE camera each?" /
    # "two PoE cameras plus a separate Ethernet uplink": the reserved port is not available for cameras
    cnt = r"(\d+|a|an|one|two|three|four|five|six)"
    as_n = lambda w: int(w) if w.isdigit() else {"a": 1, "an": 1, **NUMBER_WORDS}.get(w, 1)
    reserved = None
    if m := re.search(rf"{cnt}\s+(?:\w+\s+)?(?:ethernet|lan|gbe|rj-?45)?\s*(?:jack|port|socket)s?\s+(?:goes|go|is|are|will be|"
                      rf"used|reserved|connects?|connected)\b.{{0,40}}?\bother\s+{cnt}\b", q):
        reserved, cams, why = as_n(m.group(1)), as_n(m.group(2)), "already in use"
    elif m := re.search(rf"{cnt}\s+(?:poe\s+)?(?:ip\s+)?cameras?\b.{{0,30}}?\b(?:plus|and|with)\s+{cnt}?\s*(?:separate\s+|dedicated\s+)?"
                        rf"(?:ethernet\s+|lan\s+|network\s+)?(?:uplinks?|router|switch|network connection)", q):
        cams, reserved, why = as_n(m.group(1)), as_n(m.group(2) or "1"), "uplink"
    # A port held back ("reserve one of the two PoE ports for expansion", "keep one PoE port unused for maintenance",
    # "while leaving one PoE port free", "with one PoE port kept spare") is not available for the devices in the question.
    kinds = {"poe": ("poe", "poe_ports", "PoE ports"), **{k: (k, col, name) for k, _, col, name in INTERFACES}}
    port = r"(poe|ethernet|lan|gmsl|mipi|usb|serial|can)\s+(?:ports?|inputs?|jacks?|sockets?)"
    hold_words = r"(?:unused|free|spare|open|empty|idle|available|reserved|in reserve|for (?:maintenance|expansion|future|later|service|debug\w*))"
    held = None                                     # (count word, port kind, span of the phrase)
    # A port that is already taken ("one of the Aetina's two PoE ports is already occupied", "one PoE port is in use")
    # is not available either; it only differs from a held-back port in how the answer words it.
    busy = r"(?:already\s+)?(?:occupied|in use|taken|used up|busy|allocated|plugged in|connected)"
    occupied = False
    if not reserved and (m := re.search(rf"\b{cnt}\s+(?:of\s+(?:(?:the|its|their)\s+)?(?:[\w'’-]+\s+){{0,4}}?)?{port}"
                                        rf"(?:\s+(?:on|of|in)\s+(?:the\s+)?[\w'’ -]{{1,40}}?)?\s+(?:is|are)\s+{busy}\b", q)):
        held, occupied = (m.group(1), m.group(2), m.span()), True
    if held:
        pass
    elif m := (re.search(rf"\b(?:reserve|reserving|reserved|set aside|keep|keeping|kept|hold back|holding back|save|saving|leave|leaving)"
                       rf"\s+{cnt}\s+(?:of\s+(?:the|its)\s+(?:\d+\s+)?)?(?:\w+\s+)?{port}", q)
             or re.search(rf"\b{cnt}\s+{port}\s+(?:(?:kept|left|remaining|staying|to stay|to remain|stays|remains|is|as)\s+)?"
                          rf"(?:as\s+a\s+)?{hold_words}", q)):
        held = (m.group(1), m.group(2), m.span())
    elif h := re.search(rf"\b(?:reserve|reserving|keep|keeping|leave|leaving|set aside|hold back|save)\s+{cnt}\s+"
                        rf"(?:of\s+(?:them|those)\s+)?{hold_words}", q):
        # port named elsewhere: "the Aetina has two PoE ports; if I keep one unused ..." / "two PoE cameras? I'd keep one free"
        if pk := (re.search(port, q) or re.search(r"\b(poe|gmsl|mipi)\s+(?:ip\s+)?cameras?", q)):
            held = (h.group(1), pk.group(1), h.span())
    if held:
        kind = {"lan": "ethernet"}.get(held[1], held[1])
        a, b = held[2]
        rest = q[:a] + " " * (b - a) + q[b:]
        already = (r.get(kind) or ("",))[0].endswith("free)")    # "two PoE cameras and two Ethernet ports free" handled above
        c = re.search(rf"{cnt}\s+(?:more\s+)?(?:\w+\s+)?(?:poe\s+|gmsl\s+|mipi\s+|usb\s+|ip\s+)?(?:cameras?|devices?|sensors?)", rest)
        if c and not already:
            hold, use = as_n(held[0]), as_n(c.group(1))
            key, col, name = kinds[kind]
            why = (f"{hold} already in use + {use} more" if occupied else f"{hold} reserved + {use} in use now")
            r[key] = (f"≥ {hold + use} {name} ({why})", col, lambda v, n=hold + use: v >= n)
            r.pop("cameras", None)
            if kind == "ethernet" and re.search(r"\bpoe\b", c.group(0)):   # PoE cameras on the free Ethernet ports need PoE
                r["poe"] = (f"≥ {use} PoE ports", "poe_ports", lambda v, n=use: v >= n)
    if reserved:
        r["ethernet"] = (f"≥ {cams + reserved} Ethernet ports ({reserved} {why} + {cams} for PoE cameras)", "ethernet_ports",
                         lambda v, n=cams + reserved: v >= n)
        r["poe"] = (f"≥ {cams} PoE ports", "poe_ports", lambda v, n=cams: v >= n)
    eth = r.get("ethernet")
    if reserved:
        pass
    elif not eth and re.search(r"\b(ethernet|lan|gbe|rj-?45)\b", q) and re.search(
            r"\b(every|each|all|both)\b.{0,40}\bpoe\b|\bpoe\b.{0,40}\b(every|each|all|both)\b", q):
        r["poe"] = ("PoE on every Ethernet port", ("poe_ports", "ethernet_ports"),
                    lambda p, e: p is not None and e is not None and p >= e)
    elif eth and re.search(r"\b(every|each|all)\b.{0,40}\bpoe\b|\bpoe\b.{0,25}\b(every|each|all)\b", q):
        n = int(re.search(r"\d+", eth[0]).group())
        r["poe"] = (f"≥ {n} PoE ports (every Ethernet port)", "poe_ports", lambda v, n=n: v >= n)

    # dimensions: clearance / height / width / depth limits
    for col, words, name in (("height_mm", r"(?:vertical |overhead )?(?:clearance|height|headroom)|tall|high", "height"),
                             ("width_mm", r"wide|width", "width"), ("length_mm", r"deep|depth|long|length", "depth")):
        m = (re.search(rf"(\d+(?:\.\d+)?)\s*mm\s+(?:of\s+)?(?:{words})\b", q)
             or re.search(rf"\b(?:{words})\s+(?:limit\s+|clearance\s+)?(?:of|is|=)\s*(\d+(?:\.\d+)?)\s*mm", q))
        if m:
            v = num(m.group(1))
            r[f"dim_{name}"] = (f"{name} ≤ {v:g} mm", col, lambda x, v=v: x <= v)
    if re.search(r"din[- ]?rail", q):
        r["din"] = ("DIN-rail mounting", "mounting", lambda v: "din" in str(v).lower())
    if re.search(r"railway|\btrains?\b|rolling stock|en ?50155", q):
        r["rail"] = ("railway certified (EN 50155)", "certifications", lambda v: "50155" in str(v))

    if m := re.search(r"\bip ?([0-6x])([0-9x])\b", q):
        a, b = m.group(1), m.group(2)
        def ip_ok(v, a=a, b=b):
            d = re.search(r"IP(\d|X)(\d|X)", str(v).upper())
            return bool(d) and all(w == "x" or (h != "X" and int(h) >= int(w)) for w, h in ((a, d.group(1)), (b, d.group(2))))
        r["ip"] = (f"rated IP{a.upper()}{b.upper()} or better", "ip_rating", ip_ok)
    elif re.search(r"waterproof|water-?resistant", q):
        r["ip"] = ("water protection IPx5 or better", "ip_rating",
                   lambda v: bool(re.search(r"IP.([5-9])", str(v).upper())))
    NO = r"\b(?:no|without|non|zero|lacks?|doesn'?t have|does not have)[- ]"
    if re.search(NO + r"poe\b", q):
        r.pop("poe", None)
        r["no_poe"] = ("no PoE", "poe_ports", lambda v: v == 0)
    if re.search(NO + r"(?:5g|cellular)\b", q):
        r.pop("5g", None)
        r["no_5g"] = ("no cellular modem", "cellular", lambda v: str(v).lower() in ("none", "no", "0"))
    if re.search(r"still (sold|available|active)|\bactive\b|not eol|in production", q) and "production use" not in q:
        r["active"] = ("Active (not EOL)", "lifecycle_status", lambda v: v == "Active")
    return r


USE_CASES = {  # use case -> (requirements, category, ranking column, note)
    r"drone|uav|quadcopter": ({"weight": ("≤ 500 g (drone payload, assumption)", "weight_g", lambda v: v <= 500),
                               "camera": ("≥ 1 camera", "camera_inputs_total", lambda v: v >= 1),
                               "radio": ("wireless link (5G/4G or Wi-Fi)", ["cellular", "has_wifi_bt"],
                                         lambda c, w: bool(c) or bool(w)),
                               "notEOL": ("not EOL", "lifecycle_status", lambda v: v != "EOL")},
                              SYSTEMS, "weight_g",
                              "For a drone, weight comes first. The 500 g limit is my assumption: tell me your payload."),
    r"\b(warehouse|mobile|delivery|cleaning|inspection) robots?\b|\b(amr|agv)s?\b|building a robot": ({"notEOL": ("not EOL", "lifecycle_status", lambda v: v != "EOL")},
                       SYSTEMS, "weight_g", "For a mobile robot: cameras, CAN bus, battery voltage, weight."),
}


# --- answer ---------------------------------------------------------------------
@dataclass
class Answer:
    status: str               # answered | partial | not_in_data | clarify | out_of_scope | unrouted
    text: str
    tools: list = field(default_factory=list)
    shortlist: list | None = None
    products: list = field(default_factory=list)


def short(name):
    return name.replace("NVIDIA ", "")


def cite_cell(name, col):
    f = CAT.fact(BY_NAME[name], col)
    if f.value is None:
        return None
    src = f.source if f.source.startswith("derived") else f"{f.file} {f.source.split()[0]}"
    return f"{f.value} [{src}]"


# single values a customer asks for by name: if missing, say so before showing related values
NAMED_VALUES = {"poe_budget_w", "ip_rating", "weight_g", "memory_bw_gbps", "ai_tops_basis", "price_usd", "mtbf_hours"}


def lookup(names, cols, q):
    lines, have, miss = [], 0, 0
    for n in names:
        parts = []
        for c in cols:
            v = cite_cell(n, c)
            if v is not None:
                parts.append(f"{c} = {v}")
        have, miss = have + bool(parts), miss + (not parts)
        if parts and len(cols) > 1 and cols[0] in NAMED_VALUES and cite_cell(n, cols[0]) is None:
            lines.append(f"Not stated in the {short(n)} datasheet: {cols[0]}.")
            miss += 1
        lines.append(f"- {short(n)}: " + ("; ".join(parts) if parts else "not stated in its datasheet"))
    # wrong assumption check, e.g. "has 2 NVDLA engines"
    for m in re.finditer(r"has (\d+) (nvdla|cuda|tensor|cpu)", q):
        col = {"nvdla": "nvdla_engines", "cuda": "cuda_cores", "tensor": "tensor_cores", "cpu": "cpu_cores"}[m.group(2)]
        for n in names:
            actual = BY_NAME[n].get(col)
            if actual is not None and actual != int(m.group(1)):
                lines.insert(0, f"Correction: the datasheet lists {actual} {m.group(2).upper()}, not {m.group(1)}.")
    status = "answered" if miss == 0 else "partial" if have else "not_in_data"
    if "pin_compatible_with" in cols and all(BY_NAME[n].get("pin_compatible_with") is None for n in names):
        lines.append("Pin compatibility is not stated in these datasheets. The same connector does not guarantee "
                     "a drop-in swap (power, I/O and carrier support differ); confirm with the design guide.")
        status = "partial" if status == "answered" else status
    if status == "not_in_data":
        lines.append("Not stated in the datasheets. I won't guess; an engineer can confirm.")
    return status, lines


def across(cols, categories):
    """Attribute asked with no product: list it for every relevant product."""
    names = [p["display_name"] for p in CAT.products if not categories or p["category"] in categories]
    rows, missing = [], []
    for n in names:
        vals = [f"{c}={cite_cell(n, c)}" for c in cols if cite_cell(n, c)]
        if vals:
            rows.append(f"- {short(n)}: " + "; ".join(vals))
        else:
            missing.append(short(n))
    have = len(rows)
    if missing:
        rows.append(f"Not stated in the datasheet ({len(missing)}): {', '.join(missing)}")
    status = "answered" if not missing else "partial" if have else "not_in_data"
    return status, [f"Stated for {have} of {len(names)} products:"] + rows, names


def run_filter(reqs, categories, rank=None, keep=None):
    cons = [(label, cols, test) for label, cols, test in reqs.values()]
    res = [r for r in CAT.filter(cons, category=categories) if keep is None or r[0]["display_name"] in keep]
    passed = [p for p, s, _ in res if s == "pass"]
    if rank:
        passed.sort(key=lambda p: p.get(rank) or 0)
    lines = ["Requirements: " + ", ".join(label for label, _, _ in cons)]
    if keep is not None:
        lines.append(f"Narrowing the previous shortlist ({len(keep)}).")

    def detail(checks):
        return "; ".join(f"{label} {'✓' if st == 'pass' else '✗' if st == 'fail' else '?'} "
                         f"{'/'.join(str(f.value) for f in fs if f.value is not None) or 'not stated'}"
                         for label, st, fs in checks)
    for p, s, checks in res:
        if s in ("pass", "unknown") or not passed:
            eol = " ⚠ EOL: not for new designs" if p.get("lifecycle_status") == "EOL" else ""
            cond = ""
            if reqs.keys() & {"cold", "hot"} and p.get("operating_temp_condition"):
                cond = f"; operating_temp_condition = {cite_cell(p['display_name'], 'operating_temp_condition')}"
            pages = sorted({int(m.group(1)) for _, _, fs in checks for f in fs if f.value is not None
                            for m in [re.match(r"p\.(\d+)", f.source or "")] if m})
            where = (" p." + ",".join(map(str, pages))) if pages else ""
            lines.append(f"- {short(p['display_name'])}: {s.upper()}{eol} ({detail(checks)}{cond}) [{p['source_file']}{where}]")
    unknown = [short(p["display_name"]) for p, s, _ in res if s == "unknown"]
    if unknown:
        lines.append(f"Can't tell (requirement not stated in datasheet): {', '.join(unknown)}")
    if not passed:
        fails = {}
        for p, s, checks in res:
            failed = [label for label, st, _ in checks if st != "pass"]
            if len(failed) == 1:
                fails.setdefault(failed[0], []).append(short(p["display_name"]))
        lines.insert(1, "No product is confirmed to meet every requirement." +
                     ("".join(f" Relax '{k}' and you get: {', '.join(v)}." for k, v in fails.items()) if fails else ""))
    eol = [p for p in passed if p.get("lifecycle_status") == "EOL"]
    if eol and len(eol) < len(passed):
        live = [short(p["display_name"]) for p in passed if p not in eol]
        lines.insert(1, f"Recommend: {', '.join(live)}. Also meets the requirements but EOL: "
                        f"{', '.join(short(p['display_name']) for p in eol)}.")
    elif eol:
        lines.insert(1, "Every match is EOL: ask Sales about a current replacement.")
    status = "answered" if passed else "partial"
    return status, lines, [p["display_name"] for p in passed]


def use_case_answer(session, keep):
    status, lines, passed = run_filter(session.constraints, session.categories, session.rank, keep)
    if session.use_case:
        lines.insert(0, session.note)
        if passed:
            n = passed[0]; b = BY_NAME[n]
            lines.insert(1, f"Recommendation: {short(n)} — {b['weight_g']} g, {b['ai_tops']} TOPS"
                            f"{' (' + str(b['ai_tops_super']) + ' Super)' if b['ai_tops_super'] else ''}, "
                            f"{b['cellular'] or 'no cellular'}, max power consumption "
                            f"{str(b['max_power_consumption_w']) + ' W' if b['max_power_consumption_w'] else 'not stated'}. "
                            f"[{b['source_file']}, p.1–2]")
    return Answer(status, "\n".join(lines), ["filter", "memory"], passed, passed[:1])


SUPERLATIVES = [  # pattern -> (column, highest first?, label)
    (r"lightest|least heavy|lowest weight", "weight_g", False, "weight (g)"),
    (r"heaviest", "weight_g", True, "weight (g)"),
    (r"fastest|beefiest|most capable|top[- ]end|high(est)?[- ]end|highest (\w+ ){0,2}tops|most powerful|most (ai )?(performance|compute|tops)|highest (ai )?(performance|tops)|strongest", "ai_tops", True, "AI TOPS (base)"),
    (r"slowest|least (ai )?(performance|tops)|lowest tops", "ai_tops", False, "AI TOPS (base)"),
    (r"most cameras|most camera inputs", "camera_inputs_total", True, "camera inputs"),
    (r"most (memory|ram)|biggest memory|largest memory", "memory_gb", True, "memory (GB)"),
    (r"most (bandwidth|memory bandwidth)", "memory_bw_gbps", True, "memory bandwidth (GB/s)"),
    (r"most (lan|ethernet)( ports)?", "ethernet_ports", True, "Ethernet ports"),
    (r"most usb", "usb_ports", True, "USB ports"),
    (r"most poe", "poe_ports", True, "PoE ports"),
    (r"lowest power|least power|most power[- ]efficient( module)?$|lowest (watt|wattage)", "power_max_w", False, "max power (W, base mode)"),
    (r"coldest|lowest (operating )?temperature|widest temperature", "operating_temp_min_c", False, "min operating temp (°C)"),
    (r"hottest|highest (operating )?temperature", "operating_temp_max_c", True, "max operating temp (°C)"),
    (r"most storage|biggest storage", "storage_gb", True, "storage (GB)"),
]
BUDGET = r"cheap|cheapest|least expensive|lowest[- ](price|cost)|entry[- ]level|budget|inexpensive|affordable|low[- ]cost|beginner|learning|student|hobby|getting started|starter"


def superlative(q, reqs, cats, pool=None):
    for pat, col, desc, label in SUPERLATIVES:
        if re.search(pat, q):
            return ranked_answer(col, desc, label, reqs, cats, pool)
    return None


def rank_by(q, pool):
    """'rank / sort X by <attribute>': highest first, except weight and power (lowest first)."""
    if not re.search(r"\b(rank|sort|order)\b", q):
        return None
    cols = [c for c in attrs_in(q) if any(isinstance(BY_NAME[n].get(c), (int, float)) and
                                          not isinstance(BY_NAME[n].get(c), bool) for n in pool)]
    if not cols:
        return None
    col = cols[0]
    return ranked_answer(col, col not in ("weight_g", "power_max_w", "power_min_w"), col, {}, None, pool)


def ranked_answer(col, desc, label, reqs, cats, names=None):
    """Rank products by one column. `names` limits it to a family; `reqs` filters first."""
    cons = [(l, c, t) for l, c, t in reqs.values()]
    if cons:
        res = CAT.filter(cons, category=cats)
        candidates = [p for p, st, _ in res if st == "pass" and (not names or p["display_name"] in names)]
    else:
        candidates = [BY_NAME[n] for n in names] if names else \
                     [p for p in CAT.products if not cats or p["category"] in cats]
    ranked = sorted((p for p in candidates if p.get(col) is not None), key=lambda p: p[col], reverse=desc)
    missing = [short(p["display_name"]) for p in candidates if p.get(col) is None]
    scope = ", ".join(short(n) for n in names) if names else ", ".join(sorted(cats)) if cats else "all products"
    lines = [f"Ranked by {label} ({scope}" + (f"; requirements: {', '.join(l for l, _, _ in cons)}" if cons else "") + "):"]
    for i, p in enumerate(ranked[:5], 1):
        lines.append(f"{i}. {short(p['display_name'])}: {cite_cell(p['display_name'], col)}"
                     + (f" (Super: {p['ai_tops_super']})" if col == "ai_tops" and p.get("ai_tops_super") else ""))
    if missing:
        lines.append(f"Not stated, so not ranked ({len(missing)}): {', '.join(missing)}")
    if col == "ai_tops":
        lines.append("Published peak TOPS; the basis (sparse/dense) is stated for few products, so close ranks are not reliable.")
    if not ranked:
        return "not_in_data", lines + ["Not stated by any product in the catalog."], []
    return "answered", lines, [p["display_name"] for p in ranked[:5]]


def budget(q):
    priced = [p for p in CAT.products if p.get("price_usd")]
    lines = [f"Only {len(priced)} of {len(CAT.products)} datasheets state a price:"]
    lines += [f"- {short(p['display_name'])}: ${p['price_usd']:g} [{CAT.fact(p, 'price_usd').file} "
              f"{CAT.fact(p, 'price_usd').source}]" for p in priced]
    kit = BY_NAME.get("NVIDIA Jetson Orin Nano Super Developer Kit")
    if kit and re.search(r"beginner|learning|student|hobby|getting started|starter", q):
        lines.append(f"For learning, the Jetson Orin Nano Super Developer Kit is the ready-to-use starter option: "
                     f"{kit['ai_tops_super']} TOPS (Super mode), {kit['memory_gb']} GB, {kit['power_min_w']}–"
                     f"{kit['power_super_max_w']} W [{kit['source_file']} p.1].")
    lines.append("Other prices are not in the datasheets; Sales can quote them.")
    return "partial", lines, [p["display_name"] for p in priced]


def special(q, names):
    """Calculated answers the columns don't hold directly."""
    if re.search(r"per watt|efficien", q):
        rows = sorted(((p["ai_tops"] / p["power_max_w"], p) for p in CAT.products
                       if p["category"] == "Module" and p["ai_tops"] and p["power_max_w"]), key=lambda x: -x[0])
        return "answered", ["Published peak TOPS ÷ max power of the same (base) mode, modules only:"] + \
            [f"- {short(p['display_name'])}: {r:.1f} TOPS/W ({p['ai_tops']} TOPS / {p['power_max_w']} W) [{p['source_file']} p.1]"
             for r, p in rows] + ["Peak figures, not measured model speed."], [p["display_name"] for _, p in rows]
    if names and re.search(r"replace|replacement|successor|instead of|alternative|what now|migrat\w*|substitut\w*|swap\w* in|retired|no longer (available|sold|made)|what (should|do|can) (i|we) (use|buy|get|move to|switch to|migrate to)|upgrade from|move (on|away) from|swap (it|out)", q):
        p = BY_NAME[names[0]]
        cands = [x for x in CAT.products if x["category"] == p["category"] and x["lifecycle_status"] != "EOL"
                 and x is not p and (x["ai_tops"] or 0) >= (p["ai_tops"] or 0)]
        if p["category"] == "Module":
            cands = [x for x in cands if x["ai_tops"]]
        cands.sort(key=lambda x: x["ai_tops"] or 0)
        return "answered", [f"{short(p['display_name'])}: lifecycle {p['lifecycle_status'] or 'not stated'}, "
                            f"{str(p['ai_tops']) + ' TOPS' if p['ai_tops'] else 'TOPS not stated'}. "
                            "Same category, not EOL, at least as fast:"] + \
            [f"- {short(x['display_name'])}: {x['ai_tops']} TOPS, lifecycle {x['lifecycle_status'] or 'not stated'} "
             + (f"form factor {x['form_factor']} " if x['form_factor'] else "") + f"[{x['source_file']}]" for x in cands[:4]], \
            [x["display_name"] for x in cands[:4]]
    if names and re.search(r"step up|step down|next step|upgrade path", q):
        p = BY_NAME[names[0]]
        mods = sorted((x for x in CAT.products if x["category"] == "Module" and x["ai_tops"]), key=lambda x: x["ai_tops"])
        i = mods.index(p) if p in mods else None
        if i is None:
            return "partial", [f"{short(p['display_name'])} has no TOPS figure to rank on."], None
        out = []
        for j, word in ((i - 1, "down"), (i + 1, "up")):
            if 0 <= j < len(mods):
                x = mods[j]
                same = "same connector" if x["form_factor"] == p["form_factor"] else f"different connector ({x['form_factor'] or 'not stated'})"
                out.append(f"- Step {word}: {short(x['display_name'])}, {x['ai_tops']} TOPS, {same} [{x['source_file']}]")
        return "answered", [f"{short(p['display_name'])}: {p['ai_tops']} TOPS, {p['form_factor']}"] + out, None
    if names and re.search(r"which (boxes|systems|products|kits) use|boxes (with|using)", q):
        out = []
        for n in names:
            pid = BY_NAME[n]["source_file"].lower().replace("_datasheet.pdf", "")
            users = [x for x in CAT.products if x.get("linked_module_id") == pid]
            out.append(f"- {short(n)}: " + (", ".join(
                f"{short(x['display_name'])} (link: {x['module_link_method']}) [{x['source_file']}]" for x in users)
                or "no system in the set links to it"))
        return "answered", out, None
    if re.search(r"how much faster|vs\.?|versus|compare", q) and len(names) >= 2:
        a, b = BY_NAME[names[0]], BY_NAME[names[1]]
        out = []
        for c in ["ai_tops", "ai_tops_super", "fp32_tflops", "memory_gb", "memory_bw_gbps", "cuda_cores", "nvdla_engines",
                  "power_min_w", "power_max_w", "form_factor", "weight_g", "camera_inputs_total", "lifecycle_status"]:
            va, vb = a.get(c), b.get(c)
            if va is None and vb is None:
                continue
            ratio = f" ({va / vb:.2f}×)" if isinstance(va, (int, float)) and isinstance(vb, (int, float)) and vb else ""
            out.append(f"- {c}: {va if va is not None else 'not stated'} vs {vb if vb is not None else 'not stated'}{ratio}")
        out.append(f"Sources: {a['source_file']} p.1–2, {b['source_file']} p.1–2. Ratios are published peaks, not model speed.")
        return "answered", out, None
    return None


def in_catalog(col):
    """One line on how a column looks across the catalog, with citations."""
    vals = [(n, p.get(col)) for n, p in BY_NAME.items() if p.get(col) not in (None, "")]
    if not vals:
        return f"- {col}: not stated in any datasheet"
    nums = [(n, v) for n, v in vals if isinstance(v, (int, float)) and not isinstance(v, bool)]
    if len(nums) == len(vals):
        lo, hi = min(nums, key=lambda x: x[1]), max(nums, key=lambda x: x[1])
        if len(vals) == 1:
            return f"- {col}: only {short(lo[0])} states it: {cite_cell(lo[0], col)}"
        if lo[1] == hi[1]:
            return f"- {col}: {cite_cell(lo[0], col)} for all {len(vals)} products that state it"
        return (f"- {col}: from {cite_cell(lo[0], col)} ({short(lo[0])}) to {cite_cell(hi[0], col)} ({short(hi[0])}); "
                f"stated for {len(vals)} of {len(BY_NAME)}")
    if all(isinstance(v, bool) or str(v).lower() in ("true", "false", "yes", "no") for _, v in vals):
        yes = [short(n) for n, v in vals if str(v).lower() in ("true", "yes")]
        return f"- {col}: {len(yes)} of {len(BY_NAME)} products" + (": " + ", ".join(yes[:6]) + (" …" if len(yes) > 6 else "") if yes else "")
    counts = {}
    for _, v in vals:
        counts[str(v)] = counts.get(str(v), 0) + 1
    top = sorted(counts.items(), key=lambda x: -x[1])[:4]
    return (f"- {col}: " + "; ".join(f"{v[:60]} ({c})" for v, c in top)
            + (f"; +{len(counts) - 4} other values" if len(counts) > 4 else "") + f". Stated for {len(vals)} of {len(BY_NAME)}")


def define(entries):
    if entries == "all":
        return Answer("answered", "I can explain these terms (ask e.g. 'what is TOPS?' or 'why does operating temperature "
                      "matter?'):\n" + ", ".join(t[0] for t in glossary.TERMS), ["glossary"])
    out = []
    for term, _, what, why, cols in entries:
        out += [f"**{term}**: {what}", f"Why it matters: {why}"]
        if cols:
            out += ["In this catalog:"] + [in_catalog(c) for c in cols[:3]]
        out.append("")
    out.append("Definitions are general background, not from the datasheets; the catalog lines are cited.")
    return Answer("answered", "\n".join(out).strip(), ["glossary"])


# --- products that are not in the catalog --------------------------------------
MODEL = r"(?<![\w.-])([a-z]{1,5}-?\d{3,5}[a-z]?(?:-[a-z0-9]{1,3})?)(?![\w-])"     # eac-5000, nru-200, sm8550
NOT_MODEL = r"^(rs|en|iec|iso|ieee|ul|h|cispr|ddr|lpddr|pcie|gen|usb|ip|rj|m|sil|asil)-?\d"  # standards, codecs, ports


def unknown_products(text, family):
    """Model numbers, or family + memory size, that name no product in the catalog."""
    import difflib
    known = {w.replace("-", "") for n, al in ALIASES.items() for a in al + [short(n).lower()] for w in a.split()}
    known |= {w for f in FAMILIES for w in f.split()}
    out = [m for m in re.findall(MODEL, text) if not re.match(NOT_MODEL, m) and m.replace("-", "") not in known]
    if family and (m := re.search(rf"\b{family}\s+(\d+gb)\b", text)):
        out.append(f"{family} {m.group(1)}")
    hits = []
    for u in out:
        names = [a for al in ALIASES.values() for a in al] + [short(n).lower() for n in BY_NAME]
        close = difflib.get_close_matches(u, names, n=3, cutoff=0.5)
        near = sorted({short(n) for n, al in ALIASES.items() for a in al + [short(n).lower()] if a in close})
        prefix = re.match(r"[a-z]+", u).group(0)
        same = sorted({short(n) for n, al in ALIASES.items() if any(a.startswith(prefix) for a in al)})
        if same and len(prefix) >= 2:
            near = same
        if family and u.startswith(family):
            near = [short(n) for n in FAMILIES[family]]
        hits.append((u, near))
    return hits


# --- performance figures: say what a number is before using it -----------------------
QUANTITY = r"\d+(?:\.\d+)?\s*-?\s*(?:gbe|gigabit|gbps|mbps|w|v|vdc|°c|c|tops|tflops|mm|kg|g|gb|tb|ports?|lanes?|inputs?|cameras?|x)\b"
PERF_WORDS = r"\b(fp4|fp8|fp16|fp32|int8|tflops|dense|sparse|sparsity)\b"
RATIO = r"\bdivid|\bratio\b|\btimes (faster|more|the)\b|\b\d+(\.\d+)?x (faster|more|the)\b|speed-?up|how many times"
PERF_COLS = ["fp4_tflops", "fp16_tflops", "fp32_tflops", "fp32_tflops_super", "ai_tops", "ai_tops_super"]
PREC_COL = {"fp4": ["fp4_tflops"], "fp16": ["fp16_tflops"], "fp32": ["fp32_tflops"], "int8": ["ai_tops"], "fp8": []}


def basis_of(name, col):
    """What the source says about one performance figure. None = the datasheet does not say."""
    p = BY_NAME[name]
    text = p.get("ai_tops_basis") or "" if col.startswith("ai_tops") else ""
    prec = {"fp4_tflops": "FP4", "fp16_tflops": "FP16"}.get(col) or ("FP32" if col.startswith("fp32") else None)
    if not prec and (m := re.search(r"INT8|FP8|FP16|FP4", text)):
        prec = m.group(0)
    sp = re.search(r"sparse|dense", text, re.I)
    mode = "Super" if col.endswith("_super") else (m.group(0) if (m := re.search(r"Base|Super|MAXN", text)) else None)
    return {"precision": prec, "sparsity": sp.group(0).lower() if sp else None,
            "unit": "TFLOPS" if "tflops" in col else "TOPS", "mode": mode}


GAP = {"precision": "precision", "sparsity": "dense/sparse basis", "mode": "power mode"}


def and_list(xs):
    xs = list(xs)
    return xs[0] if len(xs) == 1 else ", ".join(xs[:-1]) + " and " + xs[-1]


def describe_figure(name, col):
    """'FP4 TFLOPS; dense vs sparse and power mode not stated'"""
    b = basis_of(name, col)
    said = " ".join(x for x in (b["precision"], b["unit"], b["sparsity"] and f"({b['sparsity']})",
                                b["mode"] and f"{b['mode']} mode") if x)
    unknown = [GAP[k] for k in ("precision", "sparsity", "mode") if not b[k]]
    return f"stated as {said}" + (f"; {and_list(unknown)} not stated" if unknown else "")


def perf_metric(q, names):
    """'dense FP4 TFLOPS of the Thor T5000': give a value only when the source confirms every qualifier asked for."""
    prec = (m.group(1) if (m := re.search(r"\b(fp4|fp8|fp16|fp32|int8)\b", q)) else None)
    sparsity = "dense" if re.search(r"\bdense\b", q) else "sparse" if re.search(r"\bsparse\b", q) else None
    unit = "TFLOPS" if "tflops" in q else "TOPS" if re.search(r"\btops\b", q) else None
    asked = " ".join(x for x in (sparsity, prec and prec.upper(), unit) if x)
    lines, ok, head = [], 0, []
    for n in names:
        cols = PREC_COL.get(prec) if prec else [c for c in PERF_COLS if unit is None or basis_of(n, c)["unit"] == unit]
        col = next((c for c in cols or [] if BY_NAME[n].get(c) is not None), None)
        if col is None:
            stated = [f"{c} = {cite_cell(n, c)}" for c in PERF_COLS if BY_NAME[n].get(c) is not None]
            head.append(f"{short(n)}: no {asked or 'such'} figure in its datasheet")
            lines.append(f"- {short(n)}: no {asked} figure stated. Stated figures: " + ("; ".join(stated) or "none"))
            continue
        b = basis_of(n, col)
        gaps = [w for w, want, have in (("the precision", prec and prec.upper(), b["precision"]),
                                         (f"whether it is {sparsity}", sparsity, b["sparsity"]),
                                         ("the unit", unit, b["unit"])) if want and have != want]
        if not gaps:
            ok += 1
            head.append(f"{short(n)}: {BY_NAME[n][col]:,g} {asked}, as the datasheet states it")
            lines.append(f"- {short(n)}: {col} = {cite_cell(n, col)} ({describe_figure(n, col)})")
        else:
            head.append(f"I can't confirm a {asked} figure for the {short(n)}: its datasheet does not establish "
                        f"{and_list(gaps)}")
            lines.append(f"- {short(n)}: closest stated figure {col} = {cite_cell(n, col)} ({describe_figure(n, col)}). "
                         f"Not confirmed as {asked}.")
    status = "answered" if ok == len(names) else "partial" if ok or lines else "not_in_data"
    return Answer(status, "; ".join(head) + ".\n" + "\n".join(lines), ["perf_basis"], products=names)


CARRIER = (r"(same|shared?|identical|matching) (form[- ]factor|connector|footprint)|interchangeab|drop-in|"
           r"share (a|the|one) carrier|same carrier")


def carrier_compat():
    """'Can two modules with the same form factor share a carrier?': no, not on form factor alone."""
    groups = {}
    for n, p in BY_NAME.items():
        if p["category"] == "Module" and p.get("form_factor"):
            groups.setdefault(p["form_factor"], []).append(n)
    lines = ["Not on form factor alone. A shared form factor means the module fits the same connector and outline, "
             "but no datasheet here establishes pin, power or I/O compatibility for a whole group, so verify the carrier's "
             "pinout, power delivery and I/O against each module's design guide before a swap."]
    for ff, ns in groups.items():
        if len(ns) > 1:
            cites = "; ".join(f"{short(n)} [{BY_NAME[n]['source_file']} {CAT.fact(BY_NAME[n], 'form_factor').source.split()[0]}]"
                              for n in ns)
            lines.append(f"- Same form factor, {ff}: {cites}")
    stated = [n for n in BY_NAME if BY_NAME[n].get("pin_compatible_with")]
    lines += [f"- Stated pin compatibility: {short(n)}: pin_compatible_with = {cite_cell(n, 'pin_compatible_with')}"
              for n in stated] or ["- No datasheet states pin compatibility."]
    lines.append("Even where pin compatibility is stated, check power-supply range, thermal design and which carrier "
                 "interfaces each module actually drives.")
    return Answer("partial", "\n".join(lines), ["carrier"])


def perf_ratio(raw, q, names):
    """'Can I divide Thor's 2,070 by Orin's 275?': say what each number is before saying whether the ratio means anything."""
    numbers = [float(x.replace(",", "")) for x in re.findall(r"\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?", raw)]
    words = [w for w in ("thor", "orin", "xavier", "nano", "igx", "agx", "nx") if re.search(rf"\b{w}\b", q)]
    pool = names or [n for n in BY_NAME if any(re.search(rf"\b{w}\b", n.lower()) for w in words)] or list(BY_NAME)
    figs = []                                       # (number, product, column)
    for x in numbers:
        hits = [(n, c) for n in pool for c in PERF_COLS if BY_NAME[n].get(c) == x]
        hits.sort(key=lambda h: (BY_NAME[h[0]]["category"] != "Module", h[0]))
        if hits:
            figs.append((x, *hits[0]))
    if len(figs) < 2 and len(names) == 2:
        figs = [(BY_NAME[n].get("ai_tops"), n, "ai_tops") for n in names if BY_NAME[n].get("ai_tops")]
    if len(figs) < 2:
        return None
    (x, a, ca), (y, b, cb) = figs[:2]
    ba, bb = basis_of(a, ca), basis_of(b, cb)
    differ = [k for k in ("precision", "unit", "sparsity", "mode") if ba[k] and bb[k] and ba[k] != bb[k]]
    unknown = [k for k in ("precision", "sparsity", "mode") if not ba[k] or not bb[k]]
    same = not differ and not unknown
    if same:
        head = (f"Yes, as a ratio of published peaks: {x:,g} / {y:,g} ≈ {x / y:.1f}×, and both figures share the same basis. "
                "Real throughput still depends on the model, memory bandwidth and software.")
    else:
        why = ([f"they are different measures (the {and_list(differ)} differ)"] if differ else []) + \
              ([f"the datasheets leave the {and_list(GAP[k] for k in unknown)} unstated for at least one of them"] if unknown else [])
        head = (f"No. {x:,g} and {y:,g} alone don't establish a speedup: " + ", and ".join(why) + ".")
    lines = [head,
             f"- {short(a)}: {ca} = {cite_cell(a, ca)} ({describe_figure(a, ca)})",
             f"- {short(b)}: {cb} = {cite_cell(b, cb)} ({describe_figure(b, cb)})"]
    if not same:
        like = [(n, c) for n, c in ((a, "ai_tops"), (b, "ai_tops")) if BY_NAME[n].get(c)]
        if len(like) == 2 and (ca, cb) != ("ai_tops", "ai_tops"):
            r = BY_NAME[a]["ai_tops"] / BY_NAME[b]["ai_tops"]
            lines.append(f"Closest like-for-like pair in the catalog: TOPS {BY_NAME[a]['ai_tops']:,g} vs {BY_NAME[b]['ai_tops']:,g} "
                         f"(≈{r:.1f}×), but that ratio is only valid if both use the same precision and sparsity, "
                         f"which the datasheets do not confirm.")
        lines.append("To compare throughput, benchmark your model on both at the same precision and power mode.")
    return Answer("answered", "\n".join(lines), ["perf_ratio"], products=[a, b])


DIFF = (r"\bdifference\b|\bdiffer by\b|how much (heavier|lighter|more|less|higher|lower|bigger|smaller|taller|shorter|wider)|"
        r"\bgap\b|\bdelta\b|by how (many|much)|which is (shorter|taller|lighter|heavier|wider|narrower)")
UNIT = [("_gbps", "GB/s"), ("_g", "g"), ("_w", "W"), ("_v", "V"), ("_c", "°C"), ("_usd", "USD"), ("_gbps", "GB/s"), ("_gb", "GB"),
        ("_mm", "mm"), ("tops", "TOPS"), ("tflops", "TFLOPS"), ("_super", "")]


def headroom(name, q):
    """'how much payload remains after installing the Seeed in a 2 kg allowance' -> 2000 - 1570 = 430 g."""
    if not re.search(r"\b(remain|remains|remaining|left|leftover|spare|headroom|margin)\b", q):
        return None
    if (m := re.search(r"\b(ethernet|lan|rj-?45)\b.{0,30}\b(remain|left|free|spare)\b.{0,40}?\b(\d+|a|an|one|two|three|four)\s+"
                       r"(?:\w+\s+)?(?:poe\s+)?(?:ip\s+)?(?:cameras?|devices?)", q)):
        w = m.group(3)
        n = int(w) if w.isdigit() else {"a": 1, "an": 1, **NUMBER_WORDS}.get(w, 1)
        eth, poe = BY_NAME[name].get("ethernet_ports"), BY_NAME[name].get("poe_ports")
        if not isinstance(eth, int):
            return None
        left = eth - n
        head = (f"{left} of the {eth} Ethernet ports remain{'s' * (left == 1)} after connecting {n} PoE camera{'s' * (n != 1)}."
                if left >= 0 else f"None: it has only {eth} Ethernet ports for {n} cameras ({-left} short).")
        if isinstance(poe, int) and poe < n:
            head += f" Note that only {poe} of its ports {'supplies' if poe == 1 else 'supply'} PoE, so {n - poe} camera{'s' * (n - poe != 1)} would need an injector."
        lines = [head, f"- {short(name)}: ethernet_ports = {cite_cell(name, 'ethernet_ports')}"]
        if poe is not None:
            lines.append(f"- {short(name)}: poe_ports = {cite_cell(name, 'poe_ports')}")
        return Answer("answered", "\n".join(lines), ["headroom"], products=[name])
    if re.search(r"\bpoe\b", q) and (demand := poe_demand(q)):
        n, total, parts = demand
        budget, ports = BY_NAME[name].get("poe_budget_w"), BY_NAME[name].get("poe_ports")
        if not isinstance(budget, (int, float)):
            return Answer("not_in_data", f"The {short(name)} datasheet doesn't state a total PoE budget, so I can't work out "
                          f"what remains after {parts}.\n- {short(name)}: poe_budget_w not stated", ["headroom"], products=[name])
        left = budget - total
        head = (f"{left:,g} W of the {budget:,g} W total PoE budget remains after {parts} ({total:,g} W)." if left >= 0 else
                f"Nothing remains: {parts} ({total:,g} W) exceeds the {budget:,g} W total PoE budget by {-left:,g} W.")
        if isinstance(ports, int) and ports < n:
            head += f" It also has only {ports} PoE port{'s' * (ports != 1)} for {n} devices."
        lines = [head, f"- {short(name)}: poe_budget_w = {cite_cell(name, 'poe_budget_w')}"]
        if ports is not None:
            lines.append(f"- {short(name)}: poe_ports = {cite_cell(name, 'poe_ports')}")
        return Answer("answered", "\n".join(lines), ["headroom"], products=[name])
    m = re.search(r"(\d+(?:\.\d+)?)\s*(kg|g|w)\b", q)
    if not m:
        return None
    unit = m.group(2)
    col, factor, u = {"kg": ("weight_g", 1000, "g"), "g": ("weight_g", 1, "g"), "w": ("power_max_w", 1, "W")}[unit]
    v = BY_NAME[name].get(col)
    if not isinstance(v, (int, float)):
        return Answer("not_in_data", f"The {short(name)} datasheet doesn't state its {col.split('_')[0]}, so I can't work out "
                      f"what remains.\n- {short(name)}: {col} not stated", ["headroom"], products=[name])
    allowance = num(m.group(1)) * factor
    left = allowance - v
    what = "weight" if col == "weight_g" else "power"
    head = (f"{left:,g} {u} of the {allowance:,g} {u} allowance remains after the {short(name)} ({v:,g} {u})." if left >= 0 else
            f"Nothing remains: the {short(name)} ({v:,g} {u}) exceeds the {allowance:,g} {u} {what} allowance by {-left:,g} {u}.")
    return Answer("answered", head + f"\n- {short(name)}: {col} = {cite_cell(name, col)}", ["headroom"], products=[name])


def difference(names, cols, q=""):
    """'weight difference between Vecow and Seeed': do the subtraction for each stated column, cite both values."""
    from agent.voice import label                   # presentation names only; voice imports this module
    num_ok = lambda v: isinstance(v, (int, float)) and not isinstance(v, bool)
    usable = [c for c in cols if all(num_ok(BY_NAME[n].get(c)) for n in names)][:3]
    if not usable:
        return None
    parts, lines = [], []
    for col in usable:
        a, b = sorted(names, key=lambda n: BY_NAME[n][col])
        va, vb, d = BY_NAME[a][col], BY_NAME[b][col], BY_NAME[b][col] - BY_NAME[a][col]
        unit = next((u for suf, u in UNIT if col.endswith(suf)), "")
        more, less = {"weight_g": ("heavier", "lighter"), "height_mm": ("taller", "shorter"),
                      "width_mm": ("wider", "narrower")}.get(col, ("higher", "lower"))
        what = "" if len(usable) == 1 else f"{label(col)}: "
        if not d:
            parts.append(f"{what}both list {va:,g} {unit}")
        elif re.search(rf"\b{less}\b|\bsmaller\b|\blower\b|\bless\b", q):     # asked from the smaller side
            parts.append(f"{what}the {short(a)} is {d:,g} {unit} {less} than the {short(b)} ({va:,g} vs {vb:,g} {unit})")
        else:
            parts.append(f"{what}the {short(b)} is {d:,g} {unit} {more} than the {short(a)} ({vb:,g} vs {va:,g} {unit})")
        lines += [f"- {short(n)}: {col} = {cite_cell(n, col)}" for n in (b, a)]
    head = "; ".join(parts) + "."
    return Answer("answered", "\n".join([head[0].upper() + head[1:]] + lines), ["difference"], products=list(names))


def ask(q, session: Session):
    raw = q
    q = re.sub(r"\bCAN\b|\b[Cc][Aa][Nn][- ]?[Bb][Uu][Ss]\b", "canbus", q)
    q = normalise(q.lower().replace("–", "-"))
    if re.search(r"\b(start over|reset|new project)\b", q):
        session.reset()
        return Answer("answered", "OK, starting fresh.")
    pre_names, pre_family, _ = find_products(q)
    if not pre_names and not pre_family and (hit := about.answer(q, CAT)):   # questions about the assistant itself
        qid, status, text = hit
        return Answer(status, text, ["about:" + qid])
    if re.search(OUT_OF_SCOPE, q):
        return Answer("out_of_scope", "That product is not in the NVIDIA Marketplace catalog: I only cover the catalog's products, "
                      "so I can't give its specs or compare it. Tell me your requirements and I'll shortlist from the catalog.", ["scope"])
    entries = glossary.match(q)                 # "what is TOPS?": only definition words + terms
    if entries:
        return define(entries)
    names, family, qx = find_products(q)        # qx: question with product names blanked (no "-2100 °C")
    unknown = unknown_products(re.sub(r"\b(\d+)\s?gb\b", r"\1gb", qx), family)
    if unknown:
        lines = []
        for u, near in unknown:
            lines.append(f"'{u.upper() if '-' in u else u}' is not in the NVIDIA Marketplace catalog, so I have no datasheet "
                         "for it and won't guess its specs." + (f" Closest products I do have: {', '.join(near)}." if near else ""))
        lines.append("Ask about one of those, or tell me your requirements and I'll shortlist from the 20 products.")
        return Answer("out_of_scope", "\n".join(lines), ["scope"], products=names)
    follow = bool(re.search(r"\b(those|these|them|it|that one|this one|of those|which one)\b", q))
    if not names and follow and session.products and not re.search(r"\b(those|these|them|of those)\b", q):
        names = list(session.products)

    for pat, topic, who in NOT_IN_DATA:
        if topic.startswith("whether the developer kit") and not (
                re.search(r"dev(eloper)?\s?kits?|devkit", q) or any("Developer Kit" in n for n in names)):
            continue                          # "is the Neousys still in production?" is a lifecycle question
        if re.search(pat, q):
            related = attrs_in(q)
            extra = []
            if names and related:
                _, extra = lookup(names, related, q)
                extra = [l for l in extra if l.startswith("- ") and not l.endswith("not stated in its datasheet")]
                extra = ["Related values that are stated:"] + extra if extra else []
            return Answer("not_in_data", f"Not stated in the datasheets: {topic}. I won't guess; {who}.\n"
                          + "\n".join(extra), ["not_in_data"], products=names)

    if not names and re.search(CARRIER, q) and re.search(r"carrier|swap|interchang|drop-in|share|compatib|replace", q):
        return carrier_compat()
    if re.search(RATIO, q) and (hit := perf_ratio(raw, q, names)):
        return hit
    if names and re.search(PERF_WORDS, q):
        return perf_metric(q, names)

    family_wide = family and not names and re.search(
        r"\b(rank|sort|order|compare|all|both|each|every|list|which (one|of them)|vs\.?|versus)\b|"
        r"\b\w+est\b|\bmost\b|\bleast\b|\bmodules\b|\bboards?\b|\bproducts\b", q)
    if family_wide:
        members = FAMILIES[family]
        if re.search(r"\bmodules\b", q):
            members = [n for n in members if BY_NAME[n]["category"] == "Module"] or members
        sup = superlative(q, {}, None, pool=members) or rank_by(q, members)
        if sup:
            status, lines, ranked = sup
            return Answer(status, "\n".join(lines), ["rank"], ranked, ranked[:1])
        cols = attrs_in(q)
        if cols:
            status, lines = lookup(members, cols, q)
            return Answer(status, "\n".join(lines), ["lookup"], None, members)
        status, lines, _ = special("compare", members[:2]) or ("partial", [], None)
        return Answer(status, "\n".join(lines), ["compare"], None, members)
    if family and not names:
        opts = FAMILY_NOTE.get(family) or " or ".join(short(n) for n in FAMILIES[family])
        return Answer("clarify", f"'{family}' could mean {opts}. Which one?", ["clarify"],
                      products=FAMILIES[family])

    new_reqs = requirements(qx)
    cats_q = ({"Partner System"} if re.search(r"\b(box|boxes)\b", q) else      # ready-made boxes
              SYSTEMS if re.search(r"\b(systems?|kits?)\b", q) else
              {"Module"} if re.search(r"\bmodules?\b", q) else None)
    use_case = next(((pat, uc) for pat, uc in USE_CASES.items() if re.search(pat, q)), None)
    refine = bool(re.search(r"\b(those|these|them|of those|still)\b", q)) and bool(session.shortlist)

    if len(names) == 1 and (hit := headroom(names[0], q)):
        return hit
    if new_reqs and not names:
        # Preserve unparsed engineering conditions in compound shortlist requests.
        clauses = re.split(r"\band\b|,", qx)
        unchecked = [c.strip(" .?!") for c in clauses
                     if re.search(QUANTITY + r"|\b(?:must|required|mandatory|certified)\b", c)
                     and not re.fullmatch(r"\s*(?:(?:both|all) )?(?:mandatory|required)[.!? ]*", c)
                     and not requirements(c)]
        if unchecked:
            return Answer("clarify", "I can check " + ", ".join(v[0] for v in new_reqs.values()) +
                          ". I could not verify this condition: " + "; ".join(unchecked) +
                          ". Please clarify it before I recommend a product.", ["clarify"])
    if not names and re.search(BUDGET, q):
        status, lines, short_ = budget(q)
        return Answer(status, "\n".join(lines), ["budget"], short_, short_[:1])
    if not names:
        cats_sup = cats_q
        sup = superlative(q, new_reqs, cats_sup)
        if sup:
            status, lines, ranked = sup
            return Answer(status, "\n".join(lines), ["rank"], ranked, ranked[:1])
    if names and re.search(r"\b\d+(\.\d+)?\s?x\b|\btimes (faster|more)|claim|is (that|this|it) (right|true|correct|accurate)|"
                           r"really|conflict|disagree|different (number|figure|value)|which (one |number |figure )?is (right|correct)", q):
        found = [(n, f) for n in names for f in CAT.findings(BY_NAME[n])]
        if found:
            lines = ["Checked against the datasheets (Data_Quality sheet):"]
            lines += [f"- {short(n)} [{f['column']}]: {f['finding']}" for n, f in found]
            return Answer("answered", "\n".join(lines), ["data_quality"], None, names)
    sp = special(q, names)
    if sp:
        status, lines, shortlist = sp
        return Answer(status, "\n".join(lines), ["calculate"], shortlist, names)

    cols = attrs_in(qx)
    if use_case:                                    # new use case: start its requirement list
        pat, (reqs, cats, rank, note) = use_case
        session.constraints = {**reqs, **new_reqs}
        session.categories, session.use_case = cats, re.search(pat, q).group(0)
        session.rank, session.note = rank, note
        return use_case_answer(session, None)
    if refine and not names:                        # "which of those ...": narrow the shortlist
        session.constraints.update(new_reqs)
        return use_case_answer(session, set(session.shortlist))
    if names and new_reqs.keys() & {"cold", "hot"} and re.search(
            r"super mode|all ports|full load|under load", q):
        _, evidence = lookup(names, ["operating_temp_min_c", "operating_temp_max_c",
                                     "operating_temp_condition"], q)
        return Answer("partial", "The catalog does not verify that temperature at the requested load or mode. "
                      "Confirm the combined operating conditions with the manufacturer.\n" +
                      "\n".join(evidence), ["thermal_conditions"], products=names)
    if len(names) == 2 and re.search(DIFF, q) and (hit := difference(
            names, cols or (["weight_g"] if re.search(r"heavier|lighter", q) else
                            ["height_mm"] if re.search(r"taller|shorter|height", q) else []), q)):
        return hit
    if names and (cols or new_reqs):                # question about specific product(s)
        cols = cols + [c for _, cs, _ in new_reqs.values() for c in ([cs] if isinstance(cs, str) else cs) if c not in cols]
        status, lines = lookup(names, cols, q)
        from agent.voice import label as plain, fmt  # presentation names only; voice imports this module
        verdict_lines = []
        for key, (label, cs, test) in new_reqs.items():
            for n in names:
                cl = [cs] if isinstance(cs, str) else cs
                vals = [BY_NAME[n].get(c) for c in cl]
                verdict = "not stated" if all(v is None for v in vals) else "yes" if test(*vals) else "no"
                stated = ", ".join(f"{plain(c)} {fmt(c, v)}" for c, v in zip(cl, vals) if v is not None)
                lim = re.search(r"([≥≤<>])\s*([\d,.]+)\s*(W|g|GB|V|TOPS|mm)?", label.split("budget ")[-1])
                nums = [v for v in vals if isinstance(v, (int, float)) and not isinstance(v, bool)]
                if lim and len(nums) == 1 and verdict in ("yes", "no"):
                    gap = abs(nums[0] - num(lim.group(2)))
                    unit = f" {lim.group(3)}" if lim.group(3) else ""
                    if verdict == "no" and gap:
                        stated += f"; {gap:,g}{unit} {'short' if lim.group(1) in '≥>' else 'over the limit'}"
                    elif verdict == "yes" and gap:
                        stated += f"; {gap:,g}{unit} {'to spare' if lim.group(1) in '≥>' else 'under the limit'}"
                    elif verdict == "yes" and lim.group(1) in "≤≥":
                        stated += "; exactly at the limit, no margin"
                cond = BY_NAME[n].get("operating_temp_condition")
                if key in ("hot", "cold") and verdict == "yes" and cond:
                    verdict = "yes, conditional"
                    stated += f", condition: {cond}"
                verdict_lines.append(f"{short(n)} — {label}? {verdict}" + (f" (stated: {stated})" if stated else ""))
                if verdict in ("not stated", "yes, conditional") and status == "answered":
                    status = "partial"          # the requirement itself is not (fully) confirmed
        if any(re.search(r"\? no\b", l) for l in verdict_lines):
            status = "answered"                 # a clear "no" from the datasheet is a full answer
        lines = verdict_lines + lines
        return Answer(status, "\n".join(lines), ["lookup"], None, names)
    if new_reqs:                                    # standalone search: a new topic
        session.constraints, session.use_case, session.rank = dict(new_reqs), None, None
        session.categories = cats_q or (SYSTEMS if new_reqs.keys() & {"poe", "cameras", "gmsl", "mipi", "can", "serial", "ethernet", "usb", "dio", "sfp", "din", "voltage", "rail"} else None)
        status, lines, passed = run_filter(session.constraints, session.categories)
        return Answer(status, "\n".join(lines), ["filter"], passed, passed[:1])
    if cols and not names and session.products and re.search(r"what about|how about|and the|what's the|what is the", q):
        names = list(session.products)
    if names and cols:
        status, lines = lookup(names, cols, q)
        return Answer(status, "\n".join(lines), ["lookup"], None, names)
    if names and len(names) >= 2:
        status, lines, _ = special("compare", names) or ("unrouted", [], None)
        return Answer(status, "\n".join(lines), ["compare"], None, names)
    if names:
        from agent.search import tokens
        generic = {"tell", "about", "spec", "specs", "detail", "details", "info", "overview", "datasheet", "show",
                   "give", "want", "know", "like", "please", "pl", "need", "get", "the", "one", "box", "module",
                   "product", "send", "summary", "describe", "thank", "thanks", "hi", "hey", "jetson", "nvidia"}
        asked = [t for t in tokens(qx) if t not in generic and not t.isdigit()]
        summary_cols = ["category", "ai_tops", "memory_gb", "power_max_w", "lifecycle_status", "source_file"]
        # before saying "not stated", check whether a word names a catalog column (e.g. "temp")
        skip = {"max", "min", "total", "has", "type", "input", "inputs", "port", "ports", "super", "base", "rating"}
        guess = [c for c in CAT.columns if any(len(t) >= 3 and any(part.startswith(t) or (len(part) >= 4 and t.startswith(part))
                 for part in c.split("_") if part not in skip) for t in asked)]
        if guess:
            status, lines = lookup(names, guess, q)
            return Answer(status, "\n".join(lines), ["lookup"], None, names)
        if asked:
            _, lines = lookup(names, summary_cols, q)
            return Answer("not_in_data", f"Not stated in the catalog: '{' '.join(asked)}' for "
                          f"{', '.join(short(n) for n in names)}. I won't guess; an engineer can confirm.\n"
                          "What the datasheet does state:\n" + "\n".join(lines), ["not_in_data"], products=names)
        status, lines = lookup(names, summary_cols, q)
        return Answer(status, "\n".join(lines), ["lookup"], None, names)
    if cols:
        status, lines, _ = across(cols, cats_q)
        return Answer(status, "\n".join(lines), ["list"], None, [])
    if re.search(r"\bbest\b|recommend|what should i|which jetson", q):
        return Answer("clarify", "Happy to narrow it down. What's the use case, your power budget, how many cameras, "
                      "the operating temperature, and do you want a module for your own board or a ready-made box?",
                      ["clarify"])
    from agent.search import tokens
    hits = BM.search(raw)
    words = sorted(set(tokens(raw)) - {"anything", "something", "suited", "good", "use", "need", "want", "looking", "product",
                                         "box", "system", "module", "best", "recommend", "suitable"})
    words = [w for w in words if w not in WEAK and not w.isdigit() and len(w) > 2]
    hits = [(sc, p, [w for w in m if w in words]) for sc, p, m in hits]
    hits = [h for h in hits if h[2]]                   # a hit on "up" or "8" alone is not a match
    matched = sorted({w for _, _, m in hits for w in m})
    missing = [w for w in words if w not in matched]
    if not hits and (not words or len(missing) > 3):   # mostly words with no product meaning: say so, don't guess
        return Answer("unrouted", NOT_UNDERSTOOD)
    note = (f"Not stated in any datasheet: {', '.join(missing)}. " if missing else "")
    if hits:
        return Answer("partial", note + "Keyword search over descriptions and certifications (not a spec filter):\n" +
                      "\n".join(f"- {short(p['display_name'])} (score {s}, matched: {', '.join(m)}) [{p['source_file']}]"
                                for s, p, m in hits) +
                      "\nTell me your requirements (cameras, power, temperature, size) and I'll filter on specs.",
                      ["bm25"], [p["display_name"] for _, p, _ in hits])
    if words:
        return Answer("not_in_data", (note or "Not stated in any datasheet. ") + "I won't guess a fit. Tell me your requirements (cameras, power, "
                      "temperature, size) and I'll filter the catalog on specs.", ["bm25"])
    return Answer("unrouted", NOT_UNDERSTOOD)


NOT_UNDERSTOOD = ("I didn't understand that question, so I won't guess. I can:\n"
                  "- look up or compare specs: 'power of the Orin NX 16GB', 'compare Vecow and Aetina'\n"
                  "- shortlist by requirements: 'fanless, -20 °C, 4 cameras, 24 V'\n"
                  "- explain terms: 'what is TOPS?' or 'glossary'\n"
                  "- answer questions about how I work: accuracy, what I can't answer, a pilot, how I avoid making things up\n"
                  "Could you rephrase?")


def chat(questions, session=None):
    session = session or Session()
    out = []
    for q in questions:
        a = ask(q, session)
        session.remember(q, a)
        out.append((q, a))
    return out, session


if __name__ == "__main__":
    s = Session()
    while True:
        try:
            q = input("\nyou> ")
        except EOFError:
            break
        a = ask(q, s)
        s.remember(q, a)
        print(f"[{a.status} via {', '.join(a.tools) or '-'}]\n{a.text}\n({s.summary()})")
