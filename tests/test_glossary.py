"""Definition questions go to the glossary; spec questions about products do not."""
import unittest

from agent.ask import ask
from agent.memory import Session


def a(q):
    return ask(q, Session())


class Glossary(unittest.TestCase):
    def test_definitions(self):
        for q, term in [("what is TOPS?", "**TOPS**"), ("why temperature is used", "**Operating temperature**"),
                        ("what does TTP mean", "**TTP"), ("what is CAN bus", "**CAN bus**"),
                        ("why do we need ECC memory", "**ECC memory**"), ("what is a dev kit", "developer kit"),
                        ("explain sparse vs dense TOPS", "**Sparse vs dense**")]:
            r = a(q)
            self.assertEqual(r.tools, ["glossary"], q)
            self.assertIn(term, r.text, q)
            self.assertIn("not from the datasheets", r.text, q)

    def test_catalog_lines_are_cited(self):
        self.assertRegex(a("what is TOPS").text, r"ai_tops: from \S+ \[\S+\.pdf p\.\d+\]")

    def test_no_extra_generic_term(self):
        self.assertNotIn("**Memory (RAM)", a("why do we need ECC memory").text)
        self.assertNotIn("**Operating temperature**", a("what is junction temperature").text)

    def test_spec_questions_not_hijacked(self):
        for q in ["what is the highest TOPS", "what is the TOPS of AGX Orin 64GB",
                  "what is the max temperature of the Jetson AGX Orin Industrial", "which boxes have PoE"]:
            self.assertNotIn("glossary", a(q).tools, q)

    def test_list_all(self):
        self.assertIn("GMSL", a("glossary").text)


if __name__ == "__main__":
    unittest.main()
