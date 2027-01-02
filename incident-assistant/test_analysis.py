"""Run: uv run python -m unittest"""
import unittest

import pandas as pd

import analysis
import assistant
import sample_data


class AnalysisTest(unittest.TestCase):
    def setUp(self):
        self.data = analysis.normalise(sample_data.build())

    def test_ttr_and_field_names(self):
        raw = pd.DataFrame({"number": ["INC1"], "opened_at": ["2026-01-01 00:00"],
                            "resolved_at": ["2026-01-01 06:00"], "short_description": ["VPN down"]})
        self.assertEqual(analysis.normalise(raw)["ttr_hours"][0], 6)

    def test_missing_column(self):
        with self.assertRaises(ValueError):
            analysis.normalise(pd.DataFrame({"number": ["INC1"]}))

    def test_optional_columns_absent(self):
        raw = pd.DataFrame({"Number": ["INC1"], "Opened": ["2026-01-01"], "Short description": ["x"]})
        data = analysis.normalise(raw)
        self.assertIsNone(analysis.metrics(data)["CSAT (1-5)"])
        self.assertEqual(analysis.recurring(data), [])
        analysis.suggestions(data)

    def test_recurring_and_fix(self):
        top = analysis.recurring(self.data)[0]
        self.assertGreaterEqual(top["Tickets"], 3)
        self.assertNotEqual(top["Recommended fix"], "No resolution notes yet")

    def test_similar(self):
        self.assertIn("VPN", analysis.similar(self.data, "how to fix vpn disconnects")[0]["fix"])

    def test_redact(self):
        text = assistant.redact("mail a.b@x.com from 10.1.2.3 or +91 98765 43210")
        self.assertEqual(text, "mail [email] from [ip] or [number]")


if __name__ == "__main__":
    unittest.main()
