"""The Vercel web API: same answers as the agent, stateless chat memory, per-visitor catalogs, upload checks."""
import base64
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

    def test_memory_is_replayed_from_history(self):
        r = self.c.post("/api/ask", json={"history": ["Which boxes work at -20 °C?", "Which of those are fanless?"],
                                          "question": "And which of those is still active?"}).json()
        self.assertIn("Vecow EAC-2100", r["html"])
        self.assertNotIn("J2012: ✅", r["html"])

    def test_ingest_samples_then_ask_on_that_catalog(self):
        b = self.c.post("/api/ingest/samples").json()
        self.assertEqual(b["summary"]["products"], 20)
        self.assertEqual(len(b["catalog"]), 20)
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
