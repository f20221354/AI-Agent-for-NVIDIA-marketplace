"""Headless test of the Streamlit app (no browser): build the catalog, then ask questions.

Run:  python -m unittest tests.test_app
"""
import unittest
from pathlib import Path

try:
    from streamlit.testing.v1 import AppTest
except ImportError:          # the app's extra requirements are optional for the pipeline
    AppTest = None

APP = str(Path(__file__).resolve().parents[1] / "streamlit_app" / "app.py")


@unittest.skipIf(AppTest is None, "streamlit not installed (pip install -r requirements.txt)")
class AppTestCase(unittest.TestCase):
    def test_ingest_samples_and_download(self):
        at = AppTest.from_file(APP, default_timeout=60).run()
        self.assertFalse(at.exception)
        at.button[0].click().run()                    # "Use the 20 sample datasheets"
        self.assertFalse(at.exception)
        metrics = {m.label: m.value for m in at.metric}
        self.assertEqual(metrics["Products"], "20")
        self.assertEqual(metrics["Spec rows extracted"], "466")
        self.assertEqual(metrics["Findings (err / warn / info)"], "0 / 10 / 42")
        self.assertTrue(Path(at.session_state["built"]["path"]).exists())

    def test_chat_with_memory(self):
        at = AppTest.from_file(APP, default_timeout=60).run()
        at.chat_input[0].set_value("Which boxes work at -20 °C?").run()
        at.chat_input[0].set_value("Which of those are fanless?").run()
        at.chat_input[0].set_value("And which of those is still active?").run()
        self.assertFalse(at.exception)
        msg = at.session_state["chat"][-1]
        raw, shown = msg[3], msg[1]
        self.assertIn("Vecow EAC-2100: PASS", raw)
        self.assertNotIn("Seeed Studio reComputer Industrial J2012: PASS", raw)
        self.assertIn("I'd go with **Vecow EAC-2100**", shown)     # the reply leads with the answer

    def test_metrics_tab_renders(self):
        at = AppTest.from_file(APP, default_timeout=60).run()
        self.assertFalse(at.exception)
        labels = {m.label for m in at.metric}
        self.assertIn("Citation accuracy in answers", labels)
        self.assertIn("Unseen wording (first run)", labels)

    def test_not_stated_is_labelled(self):
        at = AppTest.from_file(APP, default_timeout=60).run()
        at.chat_input[0].set_value("How many cameras can the Jetson Orin NX 16GB module support?").run()
        role, text, meta = at.session_state["chat"][-1][:3]
        self.assertIn("Not stated", meta)
        self.assertIn("not stated", text.lower())


if __name__ == "__main__":
    unittest.main()
