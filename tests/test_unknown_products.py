"""Product names that are not in the catalog get a refusal, never another product's specs."""
import unittest

from agent.ask import ask
from agent.memory import Session


def a(q):
    return ask(q, Session())


class UnknownProducts(unittest.TestCase):
    def test_refused_with_nearest(self):
        for q, name, near in [("how many cameras can the EAC-5000 take", "EAC-5000", "Vecow EAC-2100"),
                              ("what is the power draw of the vecow eac-5000", "EAC-5000", "Vecow EAC-2100"),
                              ("compare the nru-200 with the nru-120s", "NRU-200", "Neousys NRU-120S"),
                              ("tell me about the orin nano 4gb", "orin nano 4gb", "Jetson Orin Nano 8GB")]:
            r = a(q)
            self.assertEqual(r.status, "out_of_scope", q)
            self.assertIn(f"'{name}' is not in the NVIDIA Marketplace catalog", r.text, q)
            self.assertIn(near, r.text, q)
            self.assertNotIn("[", r.text, q)        # no cited values from some other product

    def test_real_names_still_work(self):
        for q, value in [("vecow eac2100 operating temp range?", "65"), ("what input voltage does the neousys nru120s take", "35"),
                         ("does the nru-120s have rs-232", "serial_ports"), ("which has en50155", "EAC-2100")]:
            r = a(q)
            self.assertNotEqual(r.status, "out_of_scope", q)
            self.assertIn(value, r.text, q)
        self.assertEqual(a("what is the AI TOPS on the T5000?").status, "clarify")


if __name__ == "__main__":
    unittest.main()
