"""Run every product question from the question map through the agent and score it.

Run:  python -m tests.eval_question_map      (writes research/question_map_eval.md)

Each question from NVIDIA_Marketplace_Question_Map.pdf is phrased with a concrete product
(the PDF says "module X"). A question passes when:
  1. the agent's behaviour fits the PDF's "can answer" label
       Yes     -> answered
       Fixable -> answered, partial or asks back
       Gap     -> answered, partial or "not in the datasheets"
       No      -> "not in the datasheets", out of scope, or partial with the little that is stated
  2. the reply contains the key fact we expect (a number, a product or the right refusal).
Business questions (A1–A21) are for the presenter, not the catalog agent, so they are listed, not run.
"""
import ast
from pathlib import Path

from agent.ask import chat

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "research" / "tools" / "build_question_pdf.py"
OUT = ROOT / "research" / "question_map_eval.md"

# id -> (concrete question(s), text the reply must contain)
CASES = {
    "1": ("How many TOPS does the Jetson AGX Orin 64GB have?", "275"),
    "2": ("What is the power range of the Jetson Orin NX 16GB?", "power_max_w = 25"),
    "3": ("How much memory does the Jetson Xavier NX 16GB have?", "memory_gb = 16"),
    "4": ("What is the operating temperature of the Vecow EAC-2100?", "-20"),
    "5": ("Which modules run under 15 W?", "Orin Nano 8GB"),
    "6": ("Which boxes work at -20 °C or colder?", "Vecow"),
    "7": ("How many LAN ports does the Neousys NRU-120S have, and what speed?", "ethernet_ports = 4"),
    "8": ("Is the Jetson Orin NX 16GB a bare module or ready to use?", "Module"),
    "9": ("Which module is inside the Seeed reComputer J2012?", "Xavier NX"),
    "10": ("How many cameras can the Vecow EAC-2100 take?", "camera_inputs_total = 6"),
    "11": ("Are the TOPS of the Jetson AGX Orin 32GB sparse or dense?", "sparse"),
    "12": ("What does Super mode give me on the Orin NX 16GB?", "157"),
    "13": ("Jetson AGX Thor vs AGX Orin 64GB: how much faster?", "3.76"),
    "14": ("Can the AGX Orin 64GB run an LLM at 30 fps?", "not stated"),
    "15": ("What input voltage does the Aetina take? Does it run on 24 V?", "yes"),
    "16": ("Can I use the Orin Nano dev kit in production?", "not stated"),
    "17": ("How many cameras can the Jetson Orin NX 16GB module support?", "not stated"),
    "18": ("Can the Aetina run at 70 °C ambient?", "80"),
    "19": ("Which box powers 4 PoE cameras?", "Neousys"),
    "20": ("Which boxes have 4G / 5G / Wi-Fi?", "5G"),
    "21": ("Which connector does the Jetson Orin Nano 8GB use?", "260-pin"),
    "22": ("Can I swap the Orin Nano 8GB for the Orin NX 16GB on my board?", "260-pin"),
    "23": ("Will an Orin module fit on my Xavier NX 16GB board?", "not stated"),
    "24": ("Is the Jetson TX2 still available or EOL?", "EOL"),
    "25": ("What replaces my Seeed reComputer J2012?", "Aetina"),
    "26": ("What is the IP rating of the AI Blox?", "IP67"),
    "27": ("Is the Aetina fanless?", "not stated"),
    "28": ("What is the total power draw of the Neousys NRU-120S?", "30"),
    "29": ("What is the memory bandwidth of the Jetson AGX Orin 64GB?", "204.8"),
    "30": ("Which carrier boards fit the Orin NX 16GB?", "260-pin"),
    "31": ("What is the max temperature of the Vecow at full load?", "65"),
    "32": ("Which box takes GMSL cameras?", "Vecow"),
    "33": ("How many video encode/decode streams does the AGX Thor support?", "not stated"),
    "34": ("What PoE standard and power per port does the Vecow have?", "802.3at"),
    "35": ("Is the AGX Orin Industrial a drop-in for the AGX Orin 64GB?", "AGX Orin"),
    "36": ("What is the size and weight of the Aetina?", "164"),
    "37": ("Until when will the products be available?", "2033"),   # general question, as in the PDF
    "38": ("Which JetPack version does the Seeed reComputer run?", "5.1.3"),
    "39": ("What shock and vibration rating does the Seeed J2012 have?", "50"),
    "40": ("Which boxes are railway certified?", "Vecow"),
    "41": ("What certifications does the Aetina have?", "CE"),
    "42": ("Which products have functional safety?", "IGX"),
    "43": ("What mounting options does the Seeed have?", "DIN"),
    "44": ("What is the power of the IGX Orin 700?", "125"),
    "45": ("Is the memory of the IGX Orin 700 ECC?", "True"),
    "46": ("Can I upgrade the RAM on the Vecow?", "not stated"),
    "47": ("Which module is in the 8 GB Vecow?", "Xavier NX"),
    "48": ("What is the price of the Aetina?", "not stated"),
    "49": ("Is the Vecow in stock and what is the lead time?", "not stated"),
    "50": ("I need a fanless box that runs at -20 °C, has 5G, takes at least 2 cameras and runs on 24 V.", "Vecow"),
    "51": ("I'm building a warehouse robot with 4 cameras — what should I use?", "Aetina"),
    "52": ("Compare the Orin Nano 8GB with the Orin NX 16GB", "157"),
    "53": ("Where in the datasheet is the max temperature of the AGX Orin Industrial?", "85"),
    "54": ("What's the best Jetson?", "use case"),
    "55": ("Which boxes have CAN bus, RS-232/485 or digital I/O?", "Vecow"),
    "56": ("Which module has the best AI performance per watt?", "T4000"),
    "57": ("What's the next step up from the Orin Nano 8GB?", "Orin NX 16GB"),
    "58": ("Which boxes use the Jetson AGX Xavier?", "Neousys"),
    "59": ("What storage and M.2 expansion does the Aetina have?", "128"),
    "60": ("How many CUDA and tensor cores does the Jetson AGX Thor T5000 have?", "2560"),
    "61": ("How does Jetson compare with Hailo or Raspberry Pi?", "only cover"),
    "62": ("Does the Aetina support ROS 2, DeepStream or Isaac?", "6.2"),
    "63": ("Send me the datasheet for the Vecow", "Vecow_EAC_2100_datasheet.pdf"),
    "64": ("How many USB ports and display outputs does the Vecow have?", "usb_ports = 6"),
    "65": ("What is the humidity rating of the Aetina?", "95"),
    "66": ("What warranty does the Aetina have?", "not stated"),
    "67": ("What is the ECCN of the Jetson T4000?", "not stated"),
    "68": ("I have a hard 25 W limit: which modules qualify?", "Orin NX 16GB"),
    "69": ("I need 4 PoE cameras and an active product: which requirement should I relax?", "Relax"),
    "70": ("What exact SKU should I quote for the IGX T5000?", "900-23834"),
    "71": (["Which boxes work at -20 °C?", "Which of those are fanless?", "And which of those is still active?"], "Vecow"),
    "72": ("Since the Orin Nano 8GB has 2 NVDLA engines, can I run a second model on them?", "Correction"),
    "73": (["What's the TOPS of the Orin NX?"], "Which one"),
}
ALLOWED = {"Yes": {"answered"}, "Fixable": {"answered", "partial", "clarify"},
           "Gap": {"answered", "partial", "not_in_data"}, "No": {"not_in_data", "out_of_scope", "partial"}}


def load_rows():
    tree = ast.parse(SRC.read_text())
    rows = {}
    for node in tree.body:
        if isinstance(node, ast.Assign) and getattr(node.targets[0], "id", None) in ("PRODUCT", "BUSINESS"):
            rows[node.targets[0].id] = ast.literal_eval(node.value)
    return rows["PRODUCT"], rows["BUSINESS"]


def main():
    product, business = load_rows()
    results = []
    for row in product:
        qid, question, can = row[0], row[1], row[7]
        asked, expect = CASES[qid]
        turns = asked if isinstance(asked, list) else [asked]
        conv, _ = chat(turns)
        last = conv[-1][1]
        ok_status = last.status in ALLOWED[can]
        ok_fact = expect.lower() in last.text.lower()
        results.append((qid, question, can, turns, last, ok_status, ok_fact))

    passed = [r for r in results if r[5] and r[6]]
    statuses = {}
    for r in results:
        statuses[r[4].status] = statuses.get(r[4].status, 0) + 1
    by_label = {}
    for r in results:
        t = by_label.setdefault(r[2], [0, 0])
        t[0] += r[5] and r[6]
        t[1] += 1

    md = ["# Question map evaluation\n",
          f"Generated by `python -m tests.eval_question_map`. All {len(results)} product questions from "
          "`NVIDIA_Marketplace_Question_Map.pdf`, each asked with a concrete product, through `agent/ask.py` "
          "(catalog tools + session memory + BM25, rule-based router, no model).\n",
          f"**Passed: {len(passed)} of {len(results)}** (behaviour fits the PDF label and the reply contains the expected fact).\n",
          "| PDF label | Passed |\n|---|---|"] + \
         [f"| {k} | {v[0]} of {v[1]} |" for k, v in sorted(by_label.items())] + \
         ["\n| Agent behaviour | Questions |\n|---|---|"] + \
         [f"| {k} | {v} |" for k, v in sorted(statuses.items(), key=lambda x: -x[1])] + \
         ["\n## Every question\n", "| # | Asked | PDF label | Agent | Tools | Fact | Result |", "|---|---|---|---|---|---|---|"]
    for qid, question, can, turns, a, s_ok, f_ok in results:
        md.append(f"| {qid} | {' → '.join(turns)} | {can} | {a.status} | {', '.join(a.tools)} | "
                  f"`{CASES[qid][1]}` {'✓' if f_ok else '✗'} | {'✅' if s_ok and f_ok else '❌'} |")
    fails = [r for r in results if not (r[5] and r[6])]
    if fails:
        md.append("\n## Failures (full reply)\n")
        for qid, question, can, turns, a, s_ok, f_ok in fails:
            md.append(f"### #{qid} {question}\nAsked: {' → '.join(turns)}  \nExpected label {can}, got `{a.status}`; "
                      f"expected text `{CASES[qid][1]}`.\n```\n{a.text}\n```")
    md.append("\n## Business questions (not run)\n")
    md.append("These are answered by the presenter or Sales, not by the catalog agent. "
              "A1, A2, A8 and A18 are shown live through the agent's citations, refusals and the Data_Quality sheet.\n")
    md.append("| # | Question | PDF label |\n|---|---|---|")
    md += [f"| {b[0]} | {b[1]} | {b[8]} |" for b in business]
    OUT.write_text("\n".join(md) + "\n")
    print(f"passed {len(passed)} of {len(results)}; by label {by_label}; statuses {statuses}")
    for qid, question, can, turns, a, s_ok, f_ok in fails:
        print(f"  FAIL #{qid} [{can} -> {a.status}, fact {'ok' if f_ok else 'missing'}] {turns[-1]}")


if __name__ == "__main__":
    main()
