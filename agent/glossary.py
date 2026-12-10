"""Plain-language definitions of the spec terms in the catalog.

These are general engineering definitions written by the developer, NOT values from the
datasheets, so answers label them that way. Catalog values that follow them are cited.
Each entry: (term, pattern, what it is, why it matters, catalog columns).
"""
import re

TERMS = [
    ("TOPS", r"\btops\b|tera ?op",
     "Tera Operations Per Second: trillions of simple math operations (usually 8-bit integer, INT8) the chip can do "
     "per second at peak. It is the headline number for AI inference compute.",
     "Higher TOPS means bigger or more AI models and more camera streams at once. It is a peak figure: vendors may quote "
     "it with sparsity (structured zero-skipping, roughly 2× the dense figure) or at lower precision such as FP4, so "
     "compare products on the same basis (see ai_tops_basis). Real speed depends on the model; check benchmarks.",
     ["ai_tops", "ai_tops_basis"]),
    ("Super mode", r"super mode|maxn super|\bsuper\b",
     "A JetPack 6 software update (power mode 'MAXN Super') for Jetson Orin Nano and Orin NX that raises clocks and the power limit, giving "
     "more TOPS and memory bandwidth on the same hardware.",
     "You get more performance without new hardware, at the cost of higher power draw and heat. Some datasheets list both "
     "the base and the Super figures.",
     ["ai_tops_super", "power_super_max_w"]),
    ("TFLOPS / FP32 / FP16 / FP4", r"\btflops\b|\bflops\b|\bfp(4|8|16|32)\b|floating point|precision",
     "Trillions of floating-point operations per second. FP32 is full 32-bit precision; FP16, FP8 and FP4 are smaller "
     "formats that are faster but less precise.",
     "FP32 matters for classic GPU computing and training-style work; FP16/FP8/FP4 for fast AI inference. A smaller format "
     "gives a bigger number, so only compare figures at the same precision.",
     ["fp32_tflops", "fp16_tflops", "fp4_tflops"]),
    ("INT8", r"\bint ?8\b",
     "8-bit integer math, the usual format behind TOPS figures. Models are 'quantized' to INT8 to run faster with little "
     "accuracy loss.",
     "Most TOPS numbers are INT8, so they are not comparable with FP16 or FP32 figures.",
     ["ai_tops_basis"]),
    ("Sparse vs dense", r"\bsparse\b|\bsparsity\b|\bdense\b",
     "Dense TOPS counts every operation. Sparse TOPS assumes the model has been pruned so half the weights are zero and "
     "skipped, which doubles the quoted number.",
     "A sparse figure is about 2× a dense one for the same chip. Always check which basis a datasheet uses before "
     "comparing.",
     ["ai_tops_basis"]),
    ("Operating temperature", r"operating temp\w*|temperature range|\btemp(erature)?s?\b|ambient",
     "The range of surrounding (ambient) air temperature a device is rated to work in, for example −25 °C to 70 °C.",
     "It decides where you can deploy: an office box may be rated 0–50 °C, while outdoor, vehicle, factory or drone "
     "use needs a wide range (industrial is usually −20/−40 °C to 70 °C or more). Outside it, the device may throttle, "
     "shut down or fail early. Check the condition too: many ratings assume airflow or a certain power mode.",
     ["operating_temp_min_c", "operating_temp_max_c", "operating_temp_condition"]),
    ("TTP (thermal transfer plate)", r"\bttp( temp\w*)?\b|thermal transfer plate( temp\w*)?",
     "The metal plate on top of a Jetson module where the heatsink or fan attaches. The datasheet gives the highest "
     "temperature this plate may reach.",
     "Modules don't have an ambient rating of their own: the carrier or box designer must keep the TTP below its limit. "
     "It is what thermal design for a module is measured against.",
     ["module_ttp_max_c"]),
    ("Junction temperature", r"junction( temp\w*)?",
     "The temperature of the silicon chip itself, inside the package.",
     "Above the maximum, the chip throttles or shuts down to protect itself. It is always higher than the ambient or "
     "plate temperature.",
     ["module_junction_max_c"]),
    ("Thermal throttling", r"throttl\w*",
     "When a chip gets too hot it automatically lowers its clock speed to cool down.",
     "A device that throttles delivers less than its rated TOPS, so poor cooling or a hot site cuts real performance.",
     ["cooling", "operating_temp_max_c"]),
    ("Power modes / TDP", r"power mode|\btdp\b|nvpmodel|power (budget|envelope)|\bwatts?\b|\bpower\b",
     "The power a device uses, in watts. Jetson modules have selectable power modes (for example 7 W, 15 W, 25 W) that "
     "trade performance for power and heat. TDP is the heat the cooling must remove at a given mode.",
     "Power decides battery life on drones and robots, the cooling you need, and the power supply. Higher modes give more "
     "TOPS but need more cooling.",
     ["power_min_w", "power_max_w", "max_power_consumption_w"]),
    ("Input voltage", r"input voltage|\bvoltage\b|\bdc[- ]in\b",
     "The range of DC supply voltage a box accepts, for example 9–36 V.",
     "A wide range lets a box run straight from a 12 V or 24 V vehicle battery or a 24 V industrial supply without an "
     "extra converter, and copes with voltage dips when engines start.",
     ["input_voltage_min_v", "input_voltage_max_v"]),
    ("PoE (Power over Ethernet)", r"\bpoe\b|power over ethernet",
     "Sending power and data over the same Ethernet cable. A PoE port can power an IP camera with no separate power "
     "supply. Standards: 802.3af (up to 15.4 W per port), 802.3at / PoE+ (30 W) and 802.3bt (60–90 W).",
     "It cuts cabling for multi-camera sites. Check the total PoE budget: the box may not supply full power to every "
     "port at once.",
     ["poe_ports", "poe_standard", "poe_budget_w"]),
    ("GMSL", r"\bgmsl\d?\b",
     "Gigabit Multimedia Serial Link: a camera link that sends video over a thin coax cable of up to about 15 m, "
     "common in cars and robots.",
     "Use GMSL when cameras sit metres from the computer on a moving, vibrating platform. MIPI cameras need very short "
     "cables; USB and Ethernet cameras add latency.",
     ["gmsl_camera_inputs"]),
    ("MIPI CSI-2", r"\bmipi\b|\bcsi\b",
     "The standard direct camera interface on Jetson boards, using short flat ribbon cables (a few centimetres to about "
     "30 cm).",
     "It gives low latency and low cost for cameras mounted right next to the board, such as on a drone or small robot.",
     ["mipi_camera_inputs"]),
    ("CAN bus", r"canbus|controller area network",
     "Controller Area Network: a rugged two-wire network that vehicles, robots and industrial machines use to connect "
     "motor controllers, sensors and ECUs.",
     "You need it to talk to a vehicle, AGV or machine controller directly.",
     ["has_can", "can_ports"]),
    ("Serial / RS-232 / RS-485, digital I/O", r"rs-?232|rs-?485|\bserial\b|\bdio\b|digital i/?o|\bgpio\b",
     "Older but common industrial connections: serial ports talk to PLCs, meters and sensors; digital I/O lines switch "
     "or read simple on/off signals (relays, buttons, alarms).",
     "Factory and building installs often need them to plug into existing equipment.",
     ["serial_ports", "dio_channels", "di_channels", "do_channels"]),
    ("NVDLA / DLA", r"\bn?vdla\b|\bdla\b|deep learning accelerator",
     "NVIDIA Deep Learning Accelerator: a fixed-function AI engine next to the GPU, built for efficient inference of "
     "common neural network layers.",
     "It can run a model at lower power and leave the GPU free for other work. Not every module has one.",
     ["nvdla_engines"]),
    ("CUDA cores / Tensor cores", r"cuda cores?|tensor cores?|\bcuda\b|\btensor\b",
     "CUDA cores are the GPU's general-purpose parallel processors. Tensor cores are specialised units for the matrix "
     "math in neural networks.",
     "More tensor cores mostly means faster AI; CUDA cores matter for image processing and general GPU code. Numbers only "
     "compare well within the same GPU architecture.",
     ["cuda_cores", "tensor_cores"]),
    ("GPU architecture", r"architecture|\bampere\b|\bblackwell\b",
     "The GPU design generation, for example Ampere (Jetson Orin) or Blackwell (Jetson Thor).",
     "Newer generations do more per watt and support newer number formats such as FP4.",
     ["gpu_architecture"]),
    ("Memory bandwidth", r"bandwidth",
     "How fast data moves between memory and the processor, in GB/s.",
     "Large models, especially LLMs and vision-language models, are often limited by bandwidth more than by TOPS.",
     ["memory_bw_gbps"]),
    ("Memory (RAM) / LPDDR5", r"\bram\b|\bmemory\b|lpddr\d?x?",
     "Working memory shared by the CPU and GPU on Jetson. LPDDR5 is a low-power memory type.",
     "It limits how big a model, and how many at once, fit on the device. It is soldered on the module and cannot be "
     "upgraded.",
     ["memory_gb", "memory_type"]),
    ("ECC memory", r"\becc( memory| ram)?\b|error[- ]correct\w*( memory)?",
     "Error-Correcting Code memory: it detects and fixes single-bit memory errors on the fly.",
     "It matters for safety-critical, medical and long-running unattended systems, where a silent memory error is "
     "unacceptable.",
     ["ecc_memory"]),
    ("IP rating", r"\bip ?rating\b|\bip\d\d\b|ingress protection|waterproof|dustproof",
     "Ingress Protection rating: two digits for protection against dust (first, 0–6) and water (second, 0–9). For "
     "example, IP65 is dust-tight and protected against water jets.",
     "Outdoor, wash-down or dusty sites need a high rating; most indoor boxes have none.",
     ["ip_rating"]),
    ("Shock and vibration ratings, MIL-STD-810", r"\bshock\b|vibration|mil-?std",
     "Tests that show a device survives knocks and continuous shaking, often to the MIL-STD-810 or IEC 60068 standard.",
     "Vehicles, trains, drones and machinery shake constantly; unrated boxes can crack solder joints or loosen "
     "connectors.",
     ["shock_rating", "vibration_rating"]),
    ("Railway certification (EN 50155)", r"en ?50155|en ?45545|railway cert",
     "EN 50155 is the European standard for electronics on rolling stock (temperature, power, shock). EN 45545 covers "
     "fire safety.",
     "Train operators require it before a box can be installed on a train.",
     ["certifications"]),
    ("Certifications (CE, FCC, UL)", r"certif\w*|\bce\b|\bfcc\b|\bul\b",
     "Regulatory marks showing a product meets safety and radio-interference rules: CE (Europe), FCC (USA), UL (safety).",
     "You usually cannot legally sell or deploy a product in a region without them.",
     ["certifications"]),
    ("Functional safety (IEC 61508, ISO 26262, SIL)", r"functional safety|\bsil ?\d?\b|iso ?26262|iec ?61508|\basil\b",
     "Standards that prove a system behaves safely even when parts fail. SIL and ASIL are the safety levels.",
     "Required for medical, industrial machine and automotive uses where a fault could injure someone.",
     ["functional_safety"]),
    ("Fanless / passive cooling", r"fanless|passive cool\w*|active cool\w*|\bcooling\b|heatsink",
     "Fanless (passive) boxes cool through a finned metal case; active cooling uses a fan.",
     "No fan means no moving part to fail and no dust drawn in, which suits dirty or sealed sites. Passive cooling "
     "usually limits the power mode or the maximum temperature.",
     ["cooling"]),
    ("Form factor and pin compatibility", r"form factor|so-?dimm|pin[- ]compatib\w*|\bpinout\b",
     "The physical shape and connector of a module, for example a 260-pin SO-DIMM edge connector. Pin-compatible modules "
     "fit the same carrier board connector.",
     "Pin compatibility lets you change module size later without a new carrier board, but power, I/O and software "
     "support must also match.",
     ["form_factor", "pin_compatible_with"]),
    ("Module vs developer kit vs partner system", r"developer kit|dev ?kit|\bmodule\b|partner system|carrier board|\bcategory\b",
     "A module is the compute card alone (chip, memory, power) and needs a carrier board. A developer kit is a module "
     "on NVIDIA's reference carrier, for prototyping. A partner system is a finished, often rugged box from a partner "
     "with a module inside.",
     "Prototype on a developer kit; deploy on a partner system, or design your own carrier for the module at volume.",
     ["category"]),
    ("M.2 / mPCIe expansion", r"\bm\.?2\b|mpcie|mini ?pcie|\bpcie\b|key [bem]\b",
     "Slots for add-in cards. M.2 key M takes NVMe SSDs, key E takes Wi-Fi/Bluetooth and key B takes cellular modems. "
     "mPCIe is the older version.",
     "Free slots let you add storage, wireless or 4G/5G later without changing the box.",
     ["m2_slots", "m2_keys", "mpcie_slots"]),
    ("NVMe storage", r"\bnvme\b|\bssd\b|\bstorage\b",
     "Fast solid-state storage connected over PCIe, usually as an M.2 card.",
     "It holds the OS, models and recorded video. Fast storage matters for recording many camera streams.",
     ["storage_gb", "m2_keys"]),
    ("Cellular, 4G/5G, SIM", r"\b[45]g\b|\blte\b|cellular|\bsim\b",
     "A mobile-network modem and SIM slot so the device can connect where there is no wired network or Wi-Fi.",
     "Needed for remote sites, vehicles and drones that report back over the mobile network.",
     ["cellular", "has_sim"]),
    ("Ethernet, SFP/QSFP", r"ethernet|\bsfp\b|\bqsfp\b|\blan\b|gbe",
     "Wired network ports. GbE is 1 Gbit/s, 10GbE is 10 Gbit/s; SFP/QSFP are cages for fibre or high-speed modules.",
     "Many IP cameras or high-bandwidth sensors need several ports or 10GbE.",
     ["ethernet_ports", "ethernet_max_gbps", "sfp_qsfp_ports"]),
    ("DIN rail / VESA mounting", r"din ?rail|\bvesa\b|\bmounting\b",
     "DIN rail is the standard metal rail in industrial control cabinets; VESA is the screw pattern on the back of "
     "monitors.",
     "DIN-rail boxes clip into existing cabinets; VESA lets you mount behind a screen.",
     ["mounting"]),
    ("JetPack / SDK", r"jetpack|\bsdk\b|deepstream|isaac|\bros ?2?\b",
     "JetPack is NVIDIA's software bundle for Jetson: Linux OS, drivers, CUDA and AI libraries. DeepStream (video "
     "analytics) and Isaac / ROS 2 (robotics) sit on top.",
     "The JetPack version a box supports decides which models and features you can run, including Super mode.",
     ["sdk_support"]),
    ("Lifecycle / EOL", r"\beol\b|end[- ]of[- ]life|lifecycle|life ?cycle|longevity",
     "End of Life: the date after which a product is no longer made. Lifecycle is how long it is guaranteed available.",
     "Industrial and medical products ship for years, so pick parts with a long lifecycle and avoid EOL ones in new "
     "designs.",
     ["lifecycle_status", "lifecycle_until_year"]),
    ("Edge AI / inference", r"edge ai|\bedge\b|inference|\binferenc\w*",
     "Running a trained AI model on a device near the sensors (at the 'edge') instead of in the cloud. Inference means "
     "using a model; training means creating it.",
     "Edge AI gives low latency, works offline and keeps video private, and Jetson is built for it. Training is usually "
     "done in the cloud or on a workstation.",
     []),
    ("Jetson", r"\bjetson\b",
     "NVIDIA's family of embedded AI computers: modules (Orin Nano, Orin NX, AGX Orin, Thor), developer kits, and partner "
     "systems built on them.",
     "One software stack (JetPack) runs across the family, so code moves from a small module to a larger one.",
     ["product_line"]),
    ("Weight and size", r"\bweight\b|\bdimensions?\b|\bsize\b",
     "The physical mass and dimensions of the product.",
     "On drones and small robots, every gram cuts flight time or payload. In cabinets and vehicles, size decides whether "
     "it fits.",
     ["weight_g", "length_mm"]),
]

GENERIC = {"TOPS", "Power modes / TDP", "Operating temperature", "Memory (RAM) / LPDDR5", "Jetson", "NVMe storage",
           "Certifications (CE, FCC, UL)", "Module vs developer kit vs partner system", "CUDA cores / Tensor cores"}
DEFINE = r"\b(what|whats|define|definition|explain|meaning|means?|stand|stands|why|how)\b"
FILLER = set("""what whats what's is are was does do did mean means meaning of a an the define definition defined explain
explained explanation why how used use uses using important importance matter matters for stand stands in this that
these catalog it its tell me about term terms we i you should care need needed please s difference between and vs versus
or rating ratings spec specs budget jetson nvidia work works help to on with when one ones exactly basically simple simply
words plain bus number numbers value values column columns field fields mentioned see given here our my thing things""".split())
LIST_ALL = r"\bglossary\b|what terms|which terms|definitions|what do (the )?(columns|terms|specs|fields) mean"


def match(q):
    """Return the glossary entries a definition question asks about, or None if it isn't one."""
    q = q.lower().strip()
    if re.search(LIST_ALL, q):
        return "all"
    if not re.search(DEFINE, q):
        return None
    found, rest = [], q
    for entry in sorted(TERMS, key=lambda t: t[0] in GENERIC):   # specific terms first
        if re.search(entry[1], rest):
            found.append(entry)
            rest = re.sub(entry[1], " ", rest)
    if not found:
        return None
    leftover = [w for w in re.findall(r"[a-z0-9']+", rest) if w not in FILLER]
    return found if not leftover else None
