import unittest

try:
    from .parser import parse_bulletin
except ImportError:  # Support direct execution: python backend/test_parser.py
    from parser import parse_bulletin


class ParserTest(unittest.TestCase):
    def test_extracts_hazard_and_verbatim_evidence(self):
        source = "Cold day conditions are likely over Punjab on 15 January. Action suggested: Keep updated with latest weather reports."
        result = parse_bulletin(source, "2026-01-15")
        self.assertEqual(result["warnings"][0]["hazard"], "cold_day")
        self.assertEqual(result["warnings"][0]["region"], "Punjab")
        for record in result["warnings"] + result["actions"]:
            self.assertIn(record["source_sentence"], source)

    def test_drops_non_action_warning_from_cards(self):
        result = parse_bulletin("Dense fog likely over Bihar.", "2026-01-01")
        self.assertEqual(len(result["warnings"]), 1)
        self.assertEqual(result["actions"], [])

    def test_deduplicates_and_maps_two_action_sections_by_hazard(self):
        source = """Cold day conditions likely over Uttar Pradesh.\nCold day conditions likely over Uttar Pradesh.\nDense fog conditions likely over Bihar.\nAction suggested:\n❖ Transport and Aviation:\n• Use fog lights during driving.\n\nImpact expected due to Cold Day conditions\nAction suggested:\n❖ Wear several layers of loose fitting, light weight; warm woollen clothing.\n• Maintain ventilation while using Heaters to avoid inhaling toxic fumes.\n• Extreme care needed for vulnerable people.\n"""
        result = parse_bulletin(source, "2026-12-20")
        self.assertEqual(len(result["warnings"]), 2)
        self.assertEqual({r["region"] for r in result["regions"]}, {"Uttar Pradesh", "Bihar"})
        fog = [a for a in result["actions"] if a["hazard"] == "dense_fog"]
        cold = [a for a in result["actions"] if a["hazard"] == "cold_day"]
        self.assertEqual([a["source_sentence"] for a in fog], ["Use fog lights during driving."])
        self.assertEqual(len(cold), 3)
        self.assertTrue(all(a["text_hi"] for a in result["actions"]))
        self.assertTrue(all(a["source_sentence"] in source for a in result["actions"]))


if __name__ == "__main__":
    unittest.main()
