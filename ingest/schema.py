"""Step 2: the catalog schema. Maps every datasheet attribute to catalog column(s) and a parser.

Each column keeps one unit (in its name) so the agent can filter with exact numbers.
Base and Super-mode values are separate columns, never mixed.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

# ---------------------------------------------------------------- parsers
NUM = r"-?\d[\d,]*(?:\.\d+)?"


def _num(text: str) -> float | int | None:
    m = re.search(NUM, text.replace("−", "-"))
    if not m:
        return None
    v = float(m.group().replace(",", ""))
    return int(v) if v.is_integer() else v


def parse_number(text: str):
    return _num(text)


def parse_range(text: str):
    """'15–40 W' -> (15, 40); '-25 to 80' -> (-25, 80); a single number -> (n, n)."""
    t = text.replace("−", "-")
    m = re.search(rf"({NUM})\s*(?:–|—|to|~|-(?=\s*\d))\s*({NUM})", t)
    if m:
        return _num(m.group(1)), _num(m.group(2))
    n = _num(t)
    return (n, n) if n is not None else (None, None)


def parse_dims(text: str):
    """'243.19 × 112.4 × 56.88 mm' -> (243.19, 112.4, 56.88)."""
    parts = [p for p in re.split(r"\s*[×x]\s*", text.replace("mm", "")) if p.strip()]
    nums = [_num(p) for p in parts]
    return tuple(nums) if len(nums) == 3 and None not in nums else (None, None, None)


def parse_bool(text: str):
    t = text.strip().lower()
    return True if t == "yes" else False if t == "no" else None


def parse_gbe(text: str):
    m = re.search(r"(\d+)\s*G(?:b)?E", text)
    return int(m.group(1)) if m else None


def parse_text(text: str):
    return text.strip() or None


# ---------------------------------------------------------------- schema
@dataclass(frozen=True)
class Column:
    key: str        # column name in the Catalog sheet
    group: str      # column group, for ordering and the data dictionary
    label: str      # plain-English label
    unit: str = ""
    kind: str = "text"  # text | number | bool


@dataclass(frozen=True)
class Mapping:
    attribute: str                 # attribute name exactly as printed in the datasheet
    columns: tuple[str, ...]       # catalog column(s) it fills
    parser: str                    # number | range | dims | bool | gbe | text


C = Column
COLUMNS: list[Column] = [
    # identity
    C("product_id", "Identity", "Product ID (from file name)"),
    C("product_name", "Identity", "Product name (datasheet title)"),
    C("display_name", "Identity", "Manufacturer + product name"),
    C("manufacturer", "Identity", "Manufacturer"),
    C("category", "Identity", "Category: Module / Developer Kit / Board Kit / Partner System"),
    C("device_type", "Identity", "Device type as printed (or derived)"),
    C("product_line", "Identity", "Product line"),
    C("lifecycle_status", "Identity", "Lifecycle status (Active / EOL)"),
    C("lifecycle_until_year", "Identity", "Supported until (year)", "year", "number"),
    C("part_number", "Identity", "Part number"),
    C("price_usd", "Identity", "List price", "USD", "number"),
    # compatibility
    C("platform", "Compatibility", "Compute platform"),
    C("module_family", "Compatibility", "Jetson / IGX module family"),
    C("compute_module", "Compatibility", "Module inside (as printed)"),
    C("linked_module_id", "Compatibility", "Catalog row of the module inside"),
    C("module_link_method", "Compatibility", "How the module link was made"),
    C("pin_compatible_with", "Compatibility", "Pin-compatible with (from description)"),
    # performance
    C("ai_tops", "Performance", "Max AI performance, base mode", "TOPS", "number"),
    C("ai_tops_super", "Performance", "Max AI performance, Super mode", "TOPS", "number"),
    C("ai_tops_basis", "Performance", "How TOPS is measured (precision / sparsity)"),
    C("fp4_tflops", "Performance", "Max FP4 AI performance", "TFLOPS", "number"),
    C("fp16_tflops", "Performance", "FP16 performance (from description)", "TFLOPS", "number"),
    C("fp32_tflops", "Performance", "Max FP32, base mode", "TFLOPS", "number"),
    C("fp32_tflops_super", "Performance", "Max FP32, Super mode", "TFLOPS", "number"),
    # compute
    C("gpu_architecture", "Compute", "GPU architecture"),
    C("cuda_cores", "Compute", "GPU CUDA cores", "", "number"),
    C("tensor_cores", "Compute", "Tensor cores", "", "number"),
    C("nvdla_engines", "Compute", "NVDLA engines", "", "number"),
    C("cpu_cores", "Compute", "CPU cores", "", "number"),
    C("cpu_model", "Compute", "CPU core type (from description)"),
    # memory & storage
    C("memory_gb", "Memory", "Memory", "GB", "number"),
    C("memory_type", "Memory", "Memory type"),
    C("ecc_memory", "Memory", "ECC memory (from description)", "", "bool"),
    C("memory_bw_gbps", "Memory", "Memory bandwidth, base mode", "GB/s", "number"),
    C("memory_bw_super_gbps", "Memory", "Memory bandwidth, Super mode", "GB/s", "number"),
    C("storage_gb", "Storage", "Onboard storage", "GB", "number"),
    C("drive_bays_2_5in", "Storage", '2.5" drive bays', "", "number"),
    # power
    C("power_min_w", "Power", "Power envelope min, base mode", "W", "number"),
    C("power_max_w", "Power", "Power envelope max, base mode", "W", "number"),
    C("power_super_min_w", "Power", "Power envelope min, Super mode", "W", "number"),
    C("power_super_max_w", "Power", "Power envelope max, Super mode", "W", "number"),
    C("max_power_consumption_w", "Power", "System max power consumption", "W", "number"),
    C("input_voltage_min_v", "Power", "DC input voltage min", "V", "number"),
    C("input_voltage_max_v", "Power", "DC input voltage max", "V", "number"),
    C("poe_standard", "Power", "PoE standard"),
    C("poe_budget_w", "Power", "PoE total power budget", "W", "number"),
    # thermal
    C("module_ttp_max_c", "Thermal", "Module max TTP (thermal plate) temperature", "°C", "number"),
    C("module_junction_max_c", "Thermal", "Module max junction temperature", "°C", "number"),
    C("operating_temp_min_c", "Thermal", "Device operating temperature min (ambient)", "°C", "number"),
    C("operating_temp_max_c", "Thermal", "Device operating temperature max (ambient)", "°C", "number"),
    C("operating_temp_condition", "Thermal", "Operating temperature condition"),
    C("cooling", "Thermal", "Cooling"),
    # mechanical
    C("form_factor", "Mechanical", "Module connector / form factor"),
    C("length_mm", "Mechanical", "Length", "mm", "number"),
    C("width_mm", "Mechanical", "Width", "mm", "number"),
    C("height_mm", "Mechanical", "Height", "mm", "number"),
    C("weight_g", "Mechanical", "Weight", "g", "number"),
    C("ip_rating", "Mechanical", "IP rating"),
    C("shock_rating", "Mechanical", "Shock rating"),
    C("vibration_rating", "Mechanical", "Vibration rating"),
    C("mounting", "Mechanical", "Mounting options"),
    C("humidity_rating", "Mechanical", "Humidity rating"),
    # cameras & I/O
    C("camera_inputs_total", "Cameras", "Dedicated camera inputs (MIPI + GMSL + PoE ports)", "", "number"),
    C("mipi_camera_inputs", "Cameras", "MIPI CSI camera inputs", "", "number"),
    C("gmsl_camera_inputs", "Cameras", "GMSL camera inputs", "", "number"),
    C("ethernet_ports", "I/O", "Ethernet ports", "", "number"),
    C("ethernet_max_gbps", "I/O", "Max Ethernet speed", "Gbps", "number"),
    C("sfp_qsfp_ports", "I/O", "SFP/QSFP ports", "", "number"),
    C("has_poe", "I/O", "PoE", "", "bool"),
    C("poe_ports", "I/O", "PoE ports", "", "number"),
    C("usb_ports", "I/O", "USB ports", "", "number"),
    C("has_hdmi", "I/O", "HDMI", "", "bool"),
    C("has_displayport", "I/O", "DisplayPort", "", "bool"),
    C("has_can", "I/O", "CAN bus", "", "bool"),
    C("can_ports", "I/O", "CAN ports", "", "number"),
    C("has_serial", "I/O", "Serial COM (RS-232/422/485)", "", "bool"),
    C("serial_ports", "I/O", "Serial ports", "", "number"),
    C("has_digital_io", "I/O", "Digital I/O", "", "bool"),
    C("dio_channels", "I/O", "Digital I/O channels (total)", "", "number"),
    C("di_channels", "I/O", "Digital input channels", "", "number"),
    C("do_channels", "I/O", "Digital output channels", "", "number"),
    C("has_m2", "I/O", "M.2 slot", "", "bool"),
    C("m2_slots", "I/O", "M.2 slots", "", "number"),
    C("m2_keys", "I/O", "M.2 keys / sizes"),
    C("has_mpcie", "I/O", "mini-PCIe", "", "bool"),
    C("mpcie_slots", "I/O", "mini-PCIe slots", "", "number"),
    C("pcie_gen", "I/O", "PCIe max generation", "", "number"),
    C("has_sim", "I/O", "SIM slot", "", "bool"),
    C("has_sd_card", "I/O", "SD/TF card slot", "", "bool"),
    # connectivity, software, compliance
    C("cellular", "Connectivity", "Cellular"),
    C("has_wifi_bt", "Connectivity", "Wi-Fi / Bluetooth", "", "bool"),
    C("sdk_support", "Software", "SDK support"),
    C("certifications", "Compliance", "Certifications"),
    C("functional_safety", "Compliance", "Functional safety (from description)"),
    C("application_domains", "Compliance", "Application domains"),
    C("marketplace_listings", "Ecosystem", "Marketplace listings"),
    C("partner_programs", "Ecosystem", "Partner programs"),
    # text
    C("description", "Text", "Datasheet description (verbatim)"),
    C("source_file", "Source", "Datasheet file"),
]
COLUMN_BY_KEY = {c.key: c for c in COLUMNS}

M = Mapping
MAPPINGS: list[Mapping] = [
    M("Device Type", ("device_type",), "text"),
    M("Manufacturer", ("manufacturer",), "text"),
    M("Product Line", ("product_line",), "text"),
    M("Lifecycle Status", ("lifecycle_status",), "text"),
    M("Compute Platforms", ("platform",), "text"),
    M("Compute Module Families", ("module_family",), "text"),
    M("Compute Modules", ("compute_module",), "text"),
    M("Max AI Performance (TOPS)", ("ai_tops",), "number"),
    M("Max AI Performance, Super mode (TOPS)", ("ai_tops_super",), "number"),
    M("AI Performance Basis", ("ai_tops_basis",), "text"),
    M("Max FP4 AI Performance (TFLOPS)", ("fp4_tflops",), "number"),
    M("Max FP32 TFLOPS", ("fp32_tflops",), "number"),
    M("Max FP32 TFLOPS, Super mode", ("fp32_tflops_super",), "number"),
    M("GPU Architecture", ("gpu_architecture",), "text"),
    M("GPU CUDA Cores", ("cuda_cores",), "number"),
    M("Tensor Cores", ("tensor_cores",), "number"),
    M("NVDLA Engines", ("nvdla_engines",), "number"),
    M("CPU Cores", ("cpu_cores",), "number"),
    M("Memory", ("memory_gb",), "number"),
    M("Memory Type", ("memory_type",), "text"),
    M("Memory Bandwidth (GB/s)", ("memory_bw_gbps",), "number"),
    M("Memory Bandwidth, Super mode (GB/s)", ("memory_bw_super_gbps",), "number"),
    M("Onboard Storage", ("storage_gb",), "number"),
    M('2.5" Drive Bays', ("drive_bays_2_5in",), "number"),
    M("Power Envelope", ("power_min_w", "power_max_w"), "range"),
    M("Power Envelope, Super mode", ("power_super_min_w", "power_super_max_w"), "range"),
    M("Max Power Consumption", ("max_power_consumption_w",), "number"),
    M("Power Input", ("input_voltage_min_v", "input_voltage_max_v"), "range"),
    M("PoE Standard", ("poe_standard",), "text"),
    M("PoE Total Power Budget (W)", ("poe_budget_w",), "number"),
    M("Module Max TTP Temperature", ("module_ttp_max_c",), "number"),
    M("Module Max Junction Temperature", ("module_junction_max_c",), "number"),
    M("Min Operating Temp (device)", ("operating_temp_min_c",), "number"),
    M("Max Operating Temp (device)", ("operating_temp_max_c",), "number"),
    M("Operating Temp Condition", ("operating_temp_condition",), "text"),
    M("Cooling", ("cooling",), "text"),
    M("Form Factor", ("form_factor",), "text"),
    M("Dimensions", ("length_mm", "width_mm", "height_mm"), "dims"),
    M("Weight", ("weight_g",), "number"),
    M("IP Rating", ("ip_rating",), "text"),
    M("Shock Rating", ("shock_rating",), "text"),
    M("Vibration Rating", ("vibration_rating",), "text"),
    M("Mounting Type", ("mounting",), "text"),
    M("Humidity Rating", ("humidity_rating",), "text"),
    M("MIPI Camera Inputs", ("mipi_camera_inputs",), "number"),
    M("GMSL Camera Inputs", ("gmsl_camera_inputs",), "number"),
    M("Ethernet Ports", ("ethernet_ports",), "number"),
    M("Max Ethernet Speed", ("ethernet_max_gbps",), "gbe"),
    M("SFP/QSFP Ports", ("sfp_qsfp_ports",), "number"),
    M("PoE", ("has_poe",), "bool"),
    M("PoE Port Count", ("poe_ports",), "number"),
    M("USB Ports", ("usb_ports",), "number"),
    M("HDMI", ("has_hdmi",), "bool"),
    M("DisplayPort", ("has_displayport",), "bool"),
    M("CAN Bus", ("has_can",), "bool"),
    M("CAN Port Count", ("can_ports",), "number"),
    M("Serial COM", ("has_serial",), "bool"),
    M("Serial Port Count", ("serial_ports",), "number"),
    M("Digital IO", ("has_digital_io",), "bool"),
    M("Digital I/O Channels (Total)", ("dio_channels",), "number"),
    M("Digital Input Channels", ("di_channels",), "number"),
    M("Digital Output Channels", ("do_channels",), "number"),
    M("M.2 Slot", ("has_m2",), "bool"),
    M("M.2 Slot Count", ("m2_slots",), "number"),
    M("M.2 Slots (Key / Size)", ("m2_keys",), "text"),
    M("mPCIe", ("has_mpcie",), "bool"),
    M("Mini-PCIe Slot Count", ("mpcie_slots",), "number"),
    M("PCIe Max Generation", ("pcie_gen",), "number"),
    M("SIM Slot", ("has_sim",), "bool"),
    M("SD/TF Card", ("has_sd_card",), "bool"),
    M("Cellular", ("cellular",), "text"),
    M("WiFi/Bluetooth", ("has_wifi_bt",), "bool"),
    M("SDK Support", ("sdk_support",), "text"),
    M("Certifications", ("certifications",), "text"),
    M("Application Domains", ("application_domains",), "text"),
    M("Marketplace Listings", ("marketplace_listings",), "text"),
    M("Partner Programs", ("partner_programs",), "text"),
]
MAPPING_BY_ATTRIBUTE = {m.attribute: m for m in MAPPINGS}

PARSERS = {
    "number": lambda t: (parse_number(t),),
    "range": parse_range,
    "dims": parse_dims,
    "bool": lambda t: (parse_bool(t),),
    "gbe": lambda t: (parse_gbe(t),),
    "text": lambda t: (parse_text(t),),
}


def parse_attribute(attribute: str, raw: str):
    """Return [(column, value)] for one datasheet row, or None if the attribute is unknown."""
    m = MAPPING_BY_ATTRIBUTE.get(attribute)
    if m is None:
        return None
    values = PARSERS[m.parser](raw)
    return list(zip(m.columns, values))
