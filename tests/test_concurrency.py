"""Two visitors on different catalogs in one process: each must get answers from their own catalog."""
import shutil
import tempfile
import threading
import unittest
from pathlib import Path

import openpyxl

import agent.ask as agent
from agent.memory import Session

ROOT = Path(__file__).resolve().parents[1]
DEFAULT = ROOT / "excel_output" / "nvidia_marketplace_catalog.xlsx"


class TwoVisitors(unittest.TestCase):
    def test_catalogs_do_not_leak(self):
        # visitor B's catalog: the same file with the Aetina weight changed to 999
        tmp = Path(tempfile.mkdtemp()) / "b.xlsx"
        shutil.copy(DEFAULT, tmp)
        wb = openpyxl.load_workbook(tmp)
        ws = wb["Catalog"]
        head = [c.value for c in ws[1]]
        for row in ws.iter_rows(min_row=2):
            if row[head.index("display_name")].value == "Aetina AIB-MN33-S1":
                row[head.index("weight_g")].value = 999
        wb.save(tmp)
        q = "how heavy is the aetina?"
        errors = []

        def visitor(path, want):
            for _ in range(30):
                text = agent.ask_with(path, q, Session()).text
                if want not in text:
                    errors.append((path, text[:80]))

        ts = [threading.Thread(target=visitor, args=(str(DEFAULT), "164")),
              threading.Thread(target=visitor, args=(str(tmp), "999"))]
        [t.start() for t in ts]
        [t.join() for t in ts]
        self.assertEqual(errors, [])


if __name__ == "__main__":
    unittest.main()
