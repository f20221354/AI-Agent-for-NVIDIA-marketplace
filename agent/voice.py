"""Presentation: turn the agent's raw, cited output into a chat reply that reads like an assistant wrote it.

Raw output (what the tests and the citation check read):   power_max_w = 25 [NVIDIA_Jetson_Orin_NX_16GB_datasheet.pdf p.1]
Rendered reply (what a person reads):  a direct answer first, then the evidence in plain words with the page.

Template-based, no language model: every number in the reply comes from the same cited catalog values.
"""
import re

import agent.ask as A

LABEL = {  # column -> (plain label, unit)
    "ai_tops": ("AI performance", "TOPS"), "ai_tops_super": ("AI performance in Super mode", "TOPS"),
    "ai_tops_basis": ("TOPS basis", ""), "fp32_tflops": ("FP32 compute", "TFLOPS"), "fp16_tflops": ("FP16 compute", "TFLOPS"),
    "fp4_tflops": ("FP4 compute", "TFLOPS"), "fp32_tflops_super": ("FP32 compute in Super mode", "TFLOPS"),
    "memory_gb": ("memory", "GB"), "memory_type": ("memory type", ""), "ecc_memory": ("ECC memory", ""),
    "memory_bw_gbps": ("memory bandwidth", "GB/s"), "memory_bw_super_gbps": ("memory bandwidth in Super mode", "GB/s"),
    "power_min_w": ("lowest power mode", "W"), "power_max_w": ("highest power mode", "W"),
    "power_super_max_w": ("Super mode power", "W"), "power_super_min_w": ("lowest Super mode power", "W"),
    "max_power_consumption_w": ("maximum power draw", "W"),
    "input_voltage_min_v": ("minimum input voltage", "V"), "input_voltage_max_v": ("maximum input voltage", "V"),
    "operating_temp_min_c": ("lowest operating temperature", "°C"), "operating_temp_max_c": ("highest operating temperature", "°C"),
    "operating_temp_condition": ("temperature condition", ""), "module_ttp_max_c": ("max TTP temperature", "°C"),
    "module_junction_max_c": ("max junction temperature", "°C"),
    "camera_inputs_total": ("camera inputs", ""), "mipi_camera_inputs": ("MIPI camera inputs", ""),
    "gmsl_camera_inputs": ("GMSL camera inputs", ""), "poe_ports": ("PoE ports", ""), "poe_standard": ("PoE standard", ""),
    "poe_budget_w": ("total PoE budget", "W"), "ethernet_ports": ("Ethernet ports", ""),
    "ethernet_max_gbps": ("fastest Ethernet", "Gbit/s"), "sfp_qsfp_ports": ("SFP/QSFP ports", ""),
    "weight_g": ("weight", "g"), "length_mm": ("length", "mm"), "width_mm": ("width", "mm"), "height_mm": ("height", "mm"),
    "price_usd": ("price", "$"), "lifecycle_status": ("lifecycle", ""), "lifecycle_until_year": ("available until", ""),
    "cooling": ("cooling", ""), "cellular": ("cellular", ""), "has_wifi_bt": ("Wi-Fi/Bluetooth", ""),
    "ip_rating": ("IP rating", ""), "certifications": ("certifications", ""), "form_factor": ("form factor", ""),
    "pin_compatible_with": ("pin-compatible with", ""), "category": ("type", ""), "device_type": ("device type", ""),
    "cpu_cores": ("CPU cores", ""), "cpu_model": ("CPU", ""), "cuda_cores": ("CUDA cores", ""), "tensor_cores": ("Tensor cores", ""),
    "nvdla_engines": ("DLA engines", ""), "gpu_architecture": ("GPU architecture", ""), "storage_gb": ("storage", "GB"),
    "m2_slots": ("M.2 slots", ""), "m2_keys": ("M.2 keys", ""), "drive_bays_2_5in": ("2.5-inch drive bays", ""),
    "has_can": ("CAN bus", ""), "can_ports": ("CAN ports", ""), "serial_ports": ("serial ports", ""),
    "dio_channels": ("digital I/O channels", ""), "di_channels": ("digital inputs", ""), "do_channels": ("digital outputs", ""),
    "usb_ports": ("USB ports", ""), "has_hdmi": ("HDMI", ""), "has_displayport": ("DisplayPort", ""),
    "sdk_support": ("software", ""), "mounting": ("mounting", ""), "functional_safety": ("functional safety", ""),
    "shock_rating": ("shock rating", ""), "vibration_rating": ("vibration rating", ""), "humidity_rating": ("humidity", ""),
    "compute_module": ("module inside", ""), "module_family": ("module family", ""), "linked_module_id": ("linked module", ""),
    "part_number": ("part number", ""), "source_file": ("datasheet", ""),
}
FACT = re.compile(r"\b([a-z][a-z0-9_]+) ?= ?([^\[;\n]+?) \[([^\]]+)\]")
FILE = re.compile(r"\[([\w.-]+\.pdf)(?: p\.(\d+))?[^\]]*\]")


def cap(s):
    return s[:1].upper() + s[1:]


def label(col):
    return LABEL.get(col, (col.replace("_", " "), ""))[0]


def fmt(col, val):
    unit = LABEL.get(col, ("", ""))[1]
    v = f"{val:g}" if isinstance(val, float) else str(val).strip()
    if v in ("True", "False"):
        return "yes" if v == "True" else "no"
    if unit == "$":
        return f"${v}"
    if unit and re.fullmatch(r"[-−]?\d+(\.\d+)?", v):
        return f"{v} {unit}" if unit not in ("°C",) else f"{v} °C"
    return v


def pretty_file(f):
    name = next((A.short(p["display_name"]) for p in A.CAT.products if p.get("source_file") == f), None)
    return name or re.sub(r"_datasheet\.pdf$|\.pdf$", "", f).replace("NVIDIA_", "").replace("_", " ")


def source(cite):
    """'Neousys_NRU_120S_datasheet.pdf p.1' -> 'Neousys NRU 120S, p.1'; 'derived: sum of a + b' -> 'calculated'."""
    if cite.startswith("derived"):
        return "calculated from " + " + ".join(label(c) for c in re.findall(r"[a-z][a-z0-9_]+_[a-z0-9_]+", cite)) \
            if re.search(r"[a-z]+_[a-z]+", cite) else "calculated"
    m = re.match(r"([\w.-]+\.pdf)(?: p\.(\d+))?", cite)
    if not m:
        return cite
    name = pretty_file(m.group(1)) + " datasheet"
    return f"{name}, p.{m.group(2)}" if m.group(2) else name


def facts_of(line):
    return [(c, v.strip(), cite) for c, v, cite in FACT.findall(line)]


def humanize_line(line):
    """One raw line -> plain words, with its sources gathered at the end."""
    srcs = []

    def fact(m):
        c, v, cite = m.group(1), m.group(2).strip(), m.group(3)
        s = source(cite)
        if s.startswith("calculated"):
            return f"{label(c)}: {fmt(c, v)} ({s})"
        srcs.append(s)
        return f"{label(c)}: {fmt(c, v)}"

    out = FACT.sub(fact, line)

    def file_ref(m):
        srcs.append(source(m.group(0)[1:-1]))
        return ""
    out = FILE.sub(file_ref, out)
    out = re.sub(r"^- ([a-z][a-z0-9_]+): ", lambda m: f"- {cap(label(m.group(1)))}: ", out)   # compare rows
    out = (out.replace(": PASS ⚠ EOL: not for new designs", ": ⚠️ meets them, but end-of-life")
              .replace(": PASS", ": ✅ meets them").replace(": FAIL", ": ❌ doesn't meet them")
              .replace(" ✓ ", " ✓ ").replace("Not stated in the datasheet (", "Not stated in the datasheet for ("))
    out = re.sub(r"[\w.-]+\.pdf", lambda m: pretty_file(m.group(0)), out)          # bare file names in prose
    out = re.sub(r"\s+([;,.)])", r"\1", re.sub(r"[ \t]{2,}", " ", out)).rstrip(" ;")
    uniq = list(dict.fromkeys(srcs))
    if uniq and out.lstrip().startswith(("-", "1", "2", "3", "4", "5", "6", "7", "8", "9")):
        out += f"  · _{'; '.join(uniq)}_"
    return out


def num(v):
    try:
        return float(str(v).replace("$", "").replace(",", ""))
    except ValueError:
        return None


def is_eol(name):
    return (A.BY_NAME.get(name) or {}).get("lifecycle_status") == "EOL"


def lead(q, a):
    """The direct answer, in one or two sentences."""
    text, tools = a.text, a.tools
    first = text.splitlines()[0] if text else ""
    t = tools[0] if tools else ""
    sl = a.shortlist or []

    if t in ("perf_basis", "perf_ratio", "carrier", "difference", "headroom"):   # the handler already wrote the direct answer as line 1
        return first
    if t == "filter":
        reqs = next((l.split(":", 1)[1].strip() for l in text.splitlines() if l.startswith("Requirements:")), "your requirements")
        live = [n for n in sl if not is_eol(n)]
        eol = [A.short(n) for n in sl if is_eol(n)]
        if not sl:
            return f"No product in the catalog is confirmed to meet all checked requirements ({reqs}). Below is what comes closest."
        if not live:
            s = (f"Only the **{', '.join(eol)}** meets your requirement ({reqs}), and it's **end-of-life**, so I wouldn't "
                 f"quote it for a new design." if len(eol) == 1 else
                 f"Only {', '.join(eol)} meet your requirements ({reqs}), and all are end-of-life.")
            m = re.search(r"≥ (\d+) PoE ports", reqs)
            if m:   # suggest current boxes that take that many cameras another way
                n = int(m.group(1))
                alt = [p for p in A.CAT.products if p["category"] in A.SYSTEMS and (p.get("camera_inputs_total") or 0) >= n
                       and p.get("lifecycle_status") != "EOL"]
                if alt:
                    s += (" If the cameras don't have to be PoE-powered, these current boxes take " f"{n}+ cameras: " +
                          ", ".join(f"**{A.short(p['display_name'])}** ({p['camera_inputs_total']} camera inputs, "
                                    f"{p.get('poe_ports') or 0} of them PoE)" for p in alt) + ".")
            return s
        s = (f"{len(sl)} products meet the checked requirements ({reqs})." if len(sl) > 1 else
             f"One product meets the checked requirements ({reqs}).")
        s += f" I'd go with **{A.short(live[0])}**" + (f" (or {', '.join(A.short(n) for n in live[1:3])})" if len(live) > 1 else "") + "."
        cond = (A.BY_NAME.get(live[0]) or {}).get("operating_temp_condition")
        if cond and "operating_temp_condition" in text:     # a temperature was asked: say when the rating applies
            s += (f" Its temperature rating comes with a datasheet condition (\"{cond}\"), "
                  "so confirm the power mode and load before quoting it.")
        if eol:
            s += f" {', '.join(eol)} also qualif{'ies' if len(eol) == 1 else 'y'} but {'is' if len(eol) == 1 else 'are'} end-of-life, so avoid for new designs."
        return s

    if t == "rank":
        m = re.match(r"Ranked by (.+?) \((.+)\):", first)
        o = re.search(r"\b(second|2nd|third|3rd|fourth|4th|fifth|5th)\b", q.lower())
        k = {"second": 2, "2nd": 2, "third": 3, "3rd": 3, "fourth": 4, "4th": 4, "fifth": 5, "5th": 5}[o.group(1)] if o else 1
        row = next((l for l in text.splitlines() if l.startswith(f"{k}. ")), "")
        mm = re.match(rf"{k}\. ([^:]+): ([^\[]+)", row)
        if m and mm:
            u = re.search(r"\((g|W|V|°C|GB|mm)\)", first)
            unit = " TOPS" if "TOPS" in m.group(1) and "TOPS" not in mm.group(2) else f" {u.group(1)}" if u else ""
            what = re.sub(r"\s*\(.*\)", "", m.group(1))
            if k > 1:
                return f"**{mm.group(1).strip()}** is number {k} by {what}: {mm.group(2).strip()}{unit}."
            return f"**{mm.group(1).strip()}** comes out on top for {what}: {mm.group(2).strip()}{unit}."
        if o:
            return f"Fewer than {k} products state this, so there is no number {k}."

    if t == "budget" and sl:
        price = A.BY_NAME[sl[0]].get("price_usd")
        return (f"The cheapest way to start is the **{A.short(sl[0])}** at ${price:g}." if price else
                f"**{A.short(sl[0])}** is the best place to start.") + " It's the only product whose datasheet states a price."

    if t in ("calculate", "compare") and len(a.products) == 2 and " vs " in text:          # compare
        a1, b1 = (A.short(n) for n in a.products)
        diffs, same = [], []
        for l in text.splitlines():
            m = re.match(r"- ([a-z][a-z0-9_]+): (.+?) vs (.+?)(?: \((.+)×\))?$", l)
            if not m:
                continue
            c, x, y = m.group(1), m.group(2), m.group(3)
            if x == y:
                same.append(c)
            elif num(x) and num(y):
                diffs.append((abs(num(x) - num(y)) / max(num(x), num(y)), c, x, y))
        diffs.sort(reverse=True)
        s = f"Main differences between **{a1}** and **{b1}**: " + "; ".join(
            f"{label(c)} {fmt(c, x)} vs {fmt(c, y)}" for _, c, x, y in diffs[:3]) + "."
        if "form_factor" in same:
            s += " Both list the same form factor. Confirm pinout, power and I/O support in the carrier design guide before a swap."
        return s

    if t == "calculate" and "Same category, not EOL" in text and sl:
        p, c = A.BY_NAME[a.products[0]] if a.products else {}, A.BY_NAME[sl[0]]
        return (f"The **{A.short(c['display_name'])}** is the closest current replacement for the "
                f"{A.short(a.products[0]) if a.products else 'product'}: "
                + (f"the same {c['ai_tops']:g} TOPS" if p.get('ai_tops') == c['ai_tops'] else
                   f"{c['ai_tops']:g} TOPS" + (f" vs {p['ai_tops']:g}" if p.get('ai_tops') else ""))
                + ", and it's not end-of-life."
                + (f" Other options: {', '.join(A.short(n) for n in sl[1:3])}." if len(sl) > 1 else ""))

    if t == "calculate" and "TOPS/W" in text:
        m = re.search(r"^- ([^:]+): ([\d.]+ TOPS/W)", text, re.M)
        if m:
            return f"**{m.group(1)}** gives the most AI performance per watt: {m.group(2)} at its highest base power mode."

    if t == "lookup" and a.products:
        if a.status == "not_in_data":
            return f"The {' and '.join(A.short(n) for n in a.products)} datasheet{'s don' if len(a.products) > 1 else ' doesn'}'t state that."
        verdicts = re.findall(r"^(.+?) — (.+)\? (yes, conditional|yes|no|not stated)(?: \(stated: (.+)\))?$", text, re.M)
        if verdicts:                                 # the verdict comes first, and one failed part makes it a "no"
            out = []
            for n in dict.fromkeys(v[0] for v in verdicts):
                mine = [(r, v, st) for p_, r, v, st in verdicts if p_ == n]
                no = [f"\"{r}\"" + (f" (it lists {st})" if st else "") for r, v, st in mine if v == "no"]
                unk = [f"\"{r}\"" for r, v, st in mine if v == "not stated"]
                cond = [(r, st) for r, v, st in mine if v == "yes, conditional"]
                ok = [f"\"{r}\"" + (" (exactly at the limit, no margin)" if st and "no margin" in st else "")
                      for r, v, st in mine if v.startswith("yes")]
                if no:
                    s_ = f"No. The **{n}** datasheet does not support " + " or ".join(no) + "."
                    if ok:
                        s_ += f" It does meet {' and '.join(ok)}, but every part of the request has to hold."
                elif unk:
                    s_ = (f"I can't confirm it: the **{n}** datasheet doesn't state {' or '.join(unk)}."
                          + (f" It does meet {' and '.join(ok)}." if ok else "") + " The related values are below.")
                elif cond:
                    c_ = cond[0][1].split("condition: ")[-1]
                    s_ = (f"Only with a condition. The **{n}** datasheet range covers {' and '.join(ok)}, but it states "
                          f"\"{c_}\", so confirm that before quoting it.")
                else:
                    s_ = f"Yes: the **{n}** datasheet confirms {' and '.join(ok)}."
                out.append(s_)
            return " ".join(out)
        if m := re.search(r"^Not stated in the (.+?) datasheet: ([a-z0-9_]+)\.$", text, re.M):
            return (f"The **{m.group(1)}** datasheet doesn't state its {label(m.group(2))}, so I won't put a number on it. "
                    "The related values it does state are below.")
        if len(a.products) == 1:
            fs = [(c, v) for l in text.splitlines() for c, v, _ in facts_of(l) if c != "source_file"]
            if fs and not first.startswith(("Correction", "Pin")):
                return f"According to its datasheet, the **{A.short(a.products[0])}** " + sentence(fs) + "."
        return None

    if t == "list":
        m = re.match(r"Stated for (\d+) of (\d+) products", first)
        if m:
            per = {}
            for l in text.splitlines():
                n = re.match(r"- ([^:]+):", l)
                for c, v, _ in facts_of(l):
                    if num(v) is not None and n:
                        per.setdefault(c, []).append((num(v), n.group(1)))
            bits = []
            for c, vs in list(per.items())[:2]:
                lo, hi = min(vs), max(vs)
                if lo[0] != hi[0]:
                    bits.append(f"{label(c)} ranges from {fmt(c, lo[0])} ({lo[1]}) to {fmt(c, hi[0])} ({hi[1]})")
            s = f"{m.group(1)} of {m.group(2)} products state this."
            return s + (" " + cap("; ".join(bits)) + "." if bits else "")
    return None


PAIRS = [("power_min_w", "power_max_w", "runs from {a} to {b} W"),
         ("operating_temp_min_c", "operating_temp_max_c", "operates from {a} °C to {b} °C"),
         ("input_voltage_min_v", "input_voltage_max_v", "accepts {a}–{b} V input")]
PHRASE = {"ai_tops": "delivers {v} TOPS", "ai_tops_super": "reaches {v} TOPS in Super mode",
          "power_super_max_w": "goes up to {v} W in Super mode", "memory_gb": "has {v} GB of memory", "weight_g": "weighs {v} g",
          "price_usd": "costs ${v}", "lifecycle_status": "is listed as {v}", "max_power_consumption_w": "draws up to {v} W",
          "camera_inputs_total": "takes {v} cameras", "poe_ports": "has {v} PoE ports", "gmsl_camera_inputs": "has {v} GMSL camera inputs", "mipi_camera_inputs": "has {v} MIPI camera inputs",
          "ethernet_ports": "has {v} Ethernet ports", "can_ports": "has {v} CAN ports", "serial_ports": "has {v} serial ports",
          "usb_ports": "has {v} USB ports", "cooling": "is {v}",
          }


def sentence(fs):
    d = dict(fs)
    parts, used = [], set()
    for a_, b_, tpl in PAIRS:
        if a_ in d and b_ in d:
            parts.append(tpl.format(a=d[a_], b=d[b_])); used |= {a_, b_}
    cond = d.get("operating_temp_condition")
    if cond:
        used.add("operating_temp_condition")
        parts = [p_ + f" ({cond[:1].lower() + cond[1:]})" if p_.startswith("operates") else p_ for p_ in parts]
    for c, v in fs:
        if c in used:
            continue
        used.add(c)
        parts.append(PHRASE[c].format(v=v if c != "lifecycle_status" or v != "EOL" else "end-of-life (EOL)")
                     if c in PHRASE else f"has {label(c)} {fmt(c, v)}")
    parts = parts[:5]
    return parts[0] if len(parts) == 1 else ", ".join(parts[:-1]) + " and " + parts[-1]


NEXT = {
    "filter": "Want me to compare the top two, or add a requirement (fanless, temperature, 5G, power)?",
    "lookup": "I can compare it with another product or check it against your requirements.",
    "rank": "Want this limited to modules or boxes, or ranked per watt instead?",
    "perf_basis": "Want the other performance figures for it, or a comparison on the same basis?",
    "perf_ratio": "Want a side-by-side of the stated figures, memory bandwidth and power for both?",
    "budget": "Tell me what you want to build and I'll check whether the starter kit is enough.",
}


def render(q, a):
    """Markdown for the chat: direct answer, then the evidence in plain words, then one next step."""
    t = a.tools[0] if a.tools else ""
    if t.startswith("about:") or t in ("glossary", "clarify", "scope") or a.status in ("unrouted", "clarify", "out_of_scope"):
        return a.text                                    # already written as prose
    head = lead(q, a)
    if head and t in ("calculate", "compare") and " vs " in a.text and len(a.products) == 2:
        num_fix = lambda l: re.sub(r"^- ([a-z][a-z0-9_]+): (.+?) vs (.+?)( \(.+×\))?$",
                                   lambda m: f"- {cap(label(m.group(1)))}: {fmt(m.group(1), m.group(2))} vs "
                                             f"{fmt(m.group(1), m.group(3))}", l)
        body = [num_fix(l) for l in a.text.splitlines()]
        body = [humanize_line(l) if not l.startswith("- ") else l for l in body]
    else:
        body = [humanize_line(l) for l in a.text.splitlines()[t in ("perf_basis", "perf_ratio", "carrier", "difference", "headroom"):]
                if not (head and l.startswith(("Requirements:", "Recommend:", "Every match is EOL")))]
    out = []
    if head:
        out += [head, "", "**From the datasheets:**"]
    out += body
    live = [n for n in (a.shortlist or []) if not is_eol(n)]
    if head and t in NEXT and a.status != "not_in_data" and not (t == "filter" and not live):
        nxt = NEXT[t] if not (t == "filter" and len(live) == 1) else \
            f"Want me to check the {A.short(live[0])} against more requirements, or explain any of these specs?"
        out += ["", f"_{nxt}_"]
    return "\n".join(out)
