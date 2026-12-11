"""Spot checks of the generated catalog against values read by hand from the datasheets.

Run:  python -m unittest discover tests
"""
import subprocess
import unittest
from collections import Counter
from pathlib import Path

from ingest.catalog import build_catalog
from ingest.extract import extract_datasheet
from ingest.quality import run_checks

ROOT = Path(__file__).resolve().parents[1]
DATASHEETS = ROOT / "datasheets"


class CatalogTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raws = [extract_datasheet(p) for p in sorted(DATASHEETS.glob("*.pdf"))]
        cls.products = build_catalog(cls.raws)
        cls.by_id = {p.product_id: p for p in cls.products}
        cls.issues = run_checks(cls.products)

    def v(self, pid, col):
        return self.by_id[pid].get(col)

    def test_counts(self):
        self.assertEqual(len(self.products), 20)
        self.assertEqual(sum(len(r.rows) for r in self.raws), 466)
        cats = Counter(p.get("category") for p in self.products)
        self.assertEqual(cats, {"Module": 12, "Developer Kit": 2, "Board Kit": 1, "Partner System": 5})

    def test_no_unknown_attributes_or_parse_failures(self):
        self.assertFalse([i for i in self.issues if i.severity == "error"])

    def test_performance_base_and_super_kept_apart(self):
        self.assertEqual(self.v("nvidia_jetson_orin_nx_16gb", "ai_tops"), 100)
        self.assertEqual(self.v("nvidia_jetson_orin_nx_16gb", "ai_tops_super"), 157)
        self.assertEqual(self.v("nvidia_jetson_orin_nx_16gb", "power_max_w"), 25)
        self.assertEqual(self.v("nvidia_jetson_orin_nx_16gb", "power_super_max_w"), 40)
        self.assertEqual(self.v("nvidia_jetson_agx_thor_t5000", "ai_tops"), 1035)
        self.assertEqual(self.v("nvidia_jetson_agx_thor_t5000", "fp4_tflops"), 2070)
        self.assertEqual(self.v("nvidia_jetson_agx_orin_32gb", "ai_tops_basis"), "INT8 TOPS (sparse, Base)")

    def test_tops_precision_from_description_without_sparsity(self):
        # "up to 157 INT8 TOPS (Super mode)": the precision is printed, sparse/dense is not.
        nx = self.by_id["nvidia_jetson_orin_nx_16gb"]
        self.assertEqual(nx.get("ai_tops_basis"), "INT8 TOPS")
        self.assertIn("Super-mode figure", nx.sources["ai_tops_basis"])
        self.assertEqual(self.v("nvidia_jetson_orin_nano_8gb", "ai_tops_basis"), "INT8 TOPS")
        self.assertEqual(self.v("nvidia_jetson_agx_orin_industrial", "ai_tops_basis"), "INT8 TOPS")
        self.assertEqual(self.v("nvidia_jetson_agx_orin_64gb", "ai_tops_basis"), "INT8 TOPS (sparse)")
        self.assertIsNone(self.v("vecow_eac_2100", "ai_tops_basis"))   # "(21 TOPS)" names no precision
        dq = [i.finding for i in self.issues if i.column == "ai_tops_basis" and i.check == "portfolio"]
        self.assertTrue(any("Sparse vs. dense stated for 3 of 15" in f for f in dq))

    def test_numbers_with_commas_decimals_and_negatives(self):
        self.assertEqual(self.v("nvidia_igx_orin_700", "ai_tops"), 1705)
        self.assertEqual(self.v("nvidia_jetson_agx_orin_64gb", "memory_bw_gbps"), 204.8)
        self.assertEqual(self.v("nvidia_jetson_tx2", "power_min_w"), 7.5)
        self.assertEqual(self.v("neousys_nru_120s", "weight_g"), 2700)
        self.assertEqual(self.v("aetina_aib_mn33_s1", "operating_temp_min_c"), -25)
        self.assertEqual(self.v("vecow_eac_2100", "input_voltage_max_v"), 50)
        self.assertEqual(self.v("nvidia_igx_thor_developer_kit_mini", "length_mm"), 243.19)
        self.assertEqual(self.v("nvidia_igx_thor_developer_kit_mini", "ethernet_max_gbps"), 25)

    def test_wrapped_rows_rejoined(self):
        self.assertEqual(self.v("neousys_nru_120s", "operating_temp_condition"),
                         "Depends on power mode, Depends on installed peripherals")
        self.assertEqual(self.v("neousys_nru_120s", "certifications"),
                         "CE, FCC Class A, EN 55032, EN 55035, MIL-STD-810G")

    def test_page_two_values_cite_page_two(self):
        self.assertEqual(self.by_id["neousys_nru_120s"].sources["lifecycle_status"], "p.2 table")
        self.assertEqual(self.by_id["neousys_nru_120s"].sources["poe_ports"], "p.1 table")

    def test_derived_fields(self):
        self.assertEqual(self.v("vecow_eac_2100", "category"), "Partner System")
        self.assertEqual(self.v("vecow_eac_2100", "camera_inputs_total"), 6)
        self.assertEqual(self.v("neousys_nru_120s", "linked_module_id"), "nvidia_jetson_agx_xavier_32gb")
        self.assertIsNone(self.v("aetina_aib_mn33_s1", "linked_module_id"))  # no Orin NX 8GB datasheet
        self.assertEqual(self.v("nvidia_jetson_orin_nano_super_developer_kit", "price_usd"), 249)
        self.assertTrue(self.by_id["nvidia_jetson_orin_nano_super_developer_kit"].sources["price_usd"].endswith("description"))

    def test_known_conflicts_are_flagged(self):
        text = " ".join(i.finding for i in self.issues)
        self.assertIn("over 4x AGX Orin AI compute", text)  # T4000 claim vs 2.2x like for like
        self.assertTrue(any(i.product_id == "neousys_nru_120s" and i.column == "ai_tops" for i in self.issues))

    def test_every_table_value_is_on_its_cited_page(self):
        """Independent check with pdftotext (poppler): each word of each value is on the cited page."""
        cache = {}
        for p in self.products:
            for r in p.long:
                if r.section != "table":
                    continue
                key = (p.source_file, r.page)
                if key not in cache:
                    out = subprocess.run(["pdftotext", "-f", str(r.page), "-l", str(r.page), "-layout",
                                          str(DATASHEETS / p.source_file), "-"], capture_output=True, text=True).stdout
                    cache[key] = Counter(out.split())
                words = cache[key]
                for w, n in Counter(r.raw_value.split()).items():
                    self.assertGreaterEqual(words[w], n, f"{p.source_file} p.{r.page}: '{r.raw_value}'")


if __name__ == "__main__":
    unittest.main()
