"""The Vercel web API: same answers as the agent, stateless chat memory, per-visitor catalogs, upload checks."""
import base64
import html
import re
import unittest
from pathlib import Path

try:
    from fastapi.testclient import TestClient
    from api.index import app
except ImportError:                       # fastapi/httpx not installed
    TestClient = None

ROOT = Path(__file__).resolve().parents[1]


@unittest.skipIf(TestClient is None, "fastapi and httpx not installed")
class Api(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c = TestClient(app)

    def test_health_and_examples(self):
        self.assertTrue(self.c.get("/api/health").json()["ok"])
        self.assertGreater(len(self.c.get("/api/examples").json()["examples"]), 5)

    def test_ask_leads_with_answer_and_keeps_raw(self):
        r = self.c.post("/api/ask", json={"question": "Which box powers 4 PoE cameras"}).json()
        self.assertIn("<strong>Neousys NRU-120S</strong>", r["html"])
        self.assertIn("end-of-life", r["html"])
        self.assertIn("Neousys_NRU_120S_datasheet.pdf", r["raw"])   # the checked, cited form is still there

    def test_compound_shortlists_and_operating_conditions(self):
        cases = [
            ("Which modules reach at least 150 TOPS without exceeding a hard 25 W module power cap?",
             "partial", "No product is confirmed"),
            ("Find systems with two MIPI camera ports and two PoE ports, both mandatory.",
             "answered", "Aetina AIB-MN33-S1: PASS (≥ 2 PoE ports ✓ 2; ≥ 2 MIPI camera inputs ✓ 2)"),
            ("Which systems are fanless and support 10 gigabit optical networking?",
             "clarify", "could not verify"),
            ("Does Aetina guarantee 80 °C ambient operation in Super mode with all ports in use?",
             "partial", "does not verify that temperature"),
        ]
        for question, status, expected in cases:
            with self.subTest(question=question):
                answer = self.c.post("/api/ask", json={"question": question}).json()
                self.assertEqual(answer["status"], status)
                self.assertIn(expected, answer["raw"] or answer["html"])

    def test_performance_figures_keep_their_basis(self):
        ask = lambda q: self.c.post("/api/ask", json={"question": q}).json()
        r = ask("What is the Thor T5000's dense FP4 performance in TFLOPS?")
        self.assertEqual(r["status"], "partial")                  # 2,070 FP4 TFLOPS: dense vs sparse never stated
        self.assertIn("can't confirm a dense FP4 TFLOPS figure", r["raw"])
        self.assertNotIn("ai_tops = 1035", r["raw"])
        r = ask("What is the AGX Orin 64GB sparse INT8 TOPS?")       # every qualifier stated: give the number
        self.assertEqual(r["status"], "answered")
        self.assertIn("ai_tops = 275", r["raw"])
        r = ask("Can I divide Thor's 2,070 by Orin's 275 to compare AI throughput?")
        self.assertTrue(r["raw"].startswith("No. 2,070 and 275 alone don't establish a speedup"))
        self.assertIn("fp4_tflops = 2070", r["raw"])
        self.assertIn("INT8 TOPS (sparse)", r["raw"])

    def test_same_form_factor_is_not_pin_compatibility(self):
        r = self.c.post("/api/ask", json={"question": "Can two modules with the same form factor share a carrier board?"}).json()
        self.assertEqual(r["status"], "partial")
        self.assertIn("Not on form factor alone", r["html"])
        self.assertIn("pinout, power delivery and I/O", r["html"])

    def test_review_batch_decisions(self):
        """Second external review: the headline must match the evidence and finish the operation asked for."""
        ask = lambda q: self.c.post("/api/ask", json={"question": q}).json()
        text = lambda r: html.unescape(re.sub(r"<[^>]+>", "", r["html"]))
        cases = [  # question, must appear in the reply, must not appear in the reply
            ("Is the Seeed J2012 rated IP67?", ["No. The", "IP40"], ["Yes"]),
            ("Which systems accept the entire 10–36 V range?", ["Vecow EAC-2100", "whole 10–36 V"], ["Neousys"]),
            ("Which systems run on either 10 V or 36 V?", ["Neousys NRU-120S", "Vecow EAC-2100"], []),
            ("Which active boxes have no PoE?", ["No product in the catalog is confirmed", "AI Blox"],
             ["I'd go with **Aetina", "I'd go with Aetina"]),
            ("Which systems weigh strictly less than 700 g?", ["Aetina AIB-MN33-S1", "< 700 g"], ["AI Blox Blox - MX1010-1: ✅"]),
            ("Which system is second lightest?", ["AI Blox Blox - MX1010-1 is number 2 by weight: 700 g"], []),
            ("What's the weight difference between Vecow and Seeed?", ["270 g heavier"], []),
            ("Which box can run from −25 °C to +75 °C?", ["Aetina AIB-MN33-S1", "Depends on power mode"], []),
            ("What is the TX2's memory bandwidth?", ["59.7"], []),
            ("Is the Neousys NRU-120S still active?", ["EOL"], []),
            ("What is the warranty period of the Aetina box?", ["Not stated"], []),
            ("What is the YOLOv8 latency on the Orin NX 16GB?", ["Not stated"], []),
        ]
        for q, must, must_not in cases:
            with self.subTest(question=q):
                t = text(ask(q))
                for m in must:
                    self.assertIn(m, t)
                for m in must_not:
                    self.assertNotIn(m, t)

    def test_review_batch2_fresh_questions(self):
        """20 fresh questions from the second review, expected answers set from the catalog by the reviewer."""
        import json
        cases = json.loads((Path(__file__).parent / "review_batch2.json").read_text())
        for c in cases:
            with self.subTest(case=c["case"], question=c["question"]):
                r = self.c.post("/api/ask", json={"history": c["history"], "question": c["question"]}).json()
                t = html.unescape(re.sub(r"<[^>]+>", "", r["html"]))
                t_md = t.replace("**", "")
                for m in c["must_contain"]:
                    self.assertTrue(m in t or m.replace("**", "") in t_md, f"missing {m!r} in {t[:300]!r}")
                for m in c["must_not_contain"]:
                    self.assertNotIn(m.replace("**", ""), t_md)

    def test_memory_is_replayed_from_history(self):
        r = self.c.post("/api/ask", json={"history": ["Which boxes work at -20 °C?", "Which of those are fanless?"],
                                          "question": "And which of those is still active?"}).json()
        self.assertIn("Vecow EAC-2100", r["html"])
        self.assertNotIn("J2012: ✅", r["html"])

    def test_ingest_samples_then_ask_on_that_catalog(self):
        b = self.c.post("/api/ingest/samples").json()
        self.assertEqual(b["summary"]["products"], 20)
        self.assertEqual(len(b["catalog"]), 20)
        self.assertIn("ingestion run log", b["run_log"])                 # downloadable run log
        self.assertIn("== Per file", b["run_log"])
        self.assertIn("== Data-quality findings", b["run_log"])
        r = self.c.post("/api/ask", json={"question": "how heavy is the aetina?", "catalog_b64": b["excel_b64"]}).json()
        self.assertIn("164", r["html"])

    def test_upload_one_pdf(self):
        pdf = ROOT / "datasheets" / "Vecow_EAC_2100_datasheet.pdf"
        b = self.c.post("/api/ingest", files=[("files", (pdf.name, pdf.read_bytes(), "application/pdf"))]).json()
        self.assertEqual(b["summary"]["products"], 1)
        r = self.c.post("/api/ask", json={"question": "which boxes are railway certified?", "catalog_b64": b["excel_b64"]}).json()
        self.assertIn("Vecow EAC-2100", r["html"])

    def test_rejects_non_pdf(self):
        r = self.c.post("/api/ingest", files=[("files", ("x.pdf", b"hello", "application/pdf"))])
        self.assertEqual(r.status_code, 400)

    def test_metrics(self):
        self.assertIn("pipeline", self.c.get("/api/metrics").json())

    def test_html_is_escaped(self):
        r = self.c.post("/api/ask", json={"question": "<script>alert(1)</script>"}).json()
        self.assertNotIn("<script>", r["html"])


if __name__ == "__main__":
    unittest.main()
