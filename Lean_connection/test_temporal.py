"""
test_temporal.py - Unit and Integration Tests for Temporal Reasoning & MTCQ in Lean 4.
"""

import unittest
import os
import glob
from pathlib import Path

from Lean_connection.temporal_parser import TCQParser, KBSParser, ParsedTCQ, TemporalOntologyModel
from Lean_connection.temporal_lean_generator import TemporalLeanGenerator
from Lean_connection.verify import LeanVerifier


class TestTemporalReasoning(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.repo_root = Path(__file__).parent.parent
        cls.queries_dir = cls.repo_root / "queries"
        cls.pedestrian_kbs = cls.repo_root / "data" / "accident_scenario" / "pedestrian" / "pedestrian.kbs"
        cls.output_dir = Path(__file__).parent / "output"
        cls.output_dir.mkdir(parents=True, exist_ok=True)

    def test_tcq_parser_all_queries(self):
        """Tests that all 4 .tcq files in queries/ can be parsed into valid ASTs."""
        parser = TCQParser()
        tcq_files = sorted(glob.glob(str(self.queries_dir / "*.tcq")))
        self.assertEqual(len(tcq_files), 4, f"Expected 4 .tcq files, found {len(tcq_files)}")

        for fpath in tcq_files:
            q = parser.parse_file(fpath)
            self.assertIsInstance(q, ParsedTCQ)
            self.assertTrue(len(q.name) > 0)
            self.assertIsNotNone(q.formula)
            self.assertTrue(len(q.answer_variables) > 0)

    def test_kbs_parser_pedestrian(self):
        """Tests parsing a temporal KBS file into a TemporalOntologyModel."""
        self.assertTrue(self.pedestrian_kbs.exists(), f"KBS not found: {self.pedestrian_kbs}")
        kbs_parser = KBSParser()
        model = kbs_parser.parse_kbs(str(self.pedestrian_kbs), max_frames=5)
        self.assertIsInstance(model, TemporalOntologyModel)
        self.assertEqual(model.total_steps, 5)
        self.assertTrue(len(model.individuals) > 0)
        self.assertTrue(len(model.classes) > 0)

        # Check types expansion with subclass
        v_types = model.get_individual_types_at("vehicle", 0)
        self.assertIn("Vehicle", v_types)
        self.assertIn("Passenger_Car", v_types)

        p_types = model.get_individual_types_at("vulnerable_pedestrian", 0)
        self.assertIn("Vulnerable_Road_User", p_types)
        self.assertIn("Pedestrian", p_types)

    def test_lean_generator_and_verifier(self):
        """Tests end-to-end Lean 4 generation and formal model checking."""
        tcq_parser = TCQParser()
        q1_path = self.queries_dir / "01_intersecting_vru.tcq"
        q1 = tcq_parser.parse_file(str(q1_path))

        kbs_parser = KBSParser()
        model = kbs_parser.parse_kbs(str(self.pedestrian_kbs))

        generator = TemporalLeanGenerator()
        lean_code = generator.generate(model, queries=[q1], verify_theorems=True)
        self.assertIn("inductive Ind", lean_code)
        self.assertIn("import TemporalRules", lean_code)
        self.assertIn("theorem thm_item_01_intersecting_vru", lean_code)

        lean_file = self.output_dir / "test_pedestrian_temporal.lean"
        with open(lean_file, "w", encoding="utf-8") as f:
            f.write(lean_code)

        verifier = LeanVerifier()
        result = verifier.verify_temporal_file(str(lean_file), timeout=60)

        self.assertTrue(result.success, f"Verification failed with errors: {result.errors}")
        self.assertTrue(len(result.theorems_proved) >= 1)
        self.assertIn("01_intersecting_vru", result.query_matches)

        matches = result.query_matches["01_intersecting_vru"]
        self.assertEqual(len(matches), 1)
        self.assertEqual(matches[0]["?x"], "vehicle")
        self.assertEqual(matches[0]["?v"], "vulnerable_pedestrian")


if __name__ == "__main__":
    unittest.main()
