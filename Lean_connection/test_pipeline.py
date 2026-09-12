"""
test_pipeline.py - Unit and Integration Tests for Lean_connection.
"""

import os
import sys
import unittest
from pathlib import Path

# Add project root to sys.path
PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from Lean_connection.owl_parser import OWLParser, sanitize_lean_name, OntologyModel, load_ontology
from Lean_connection.lean_generator import LeanGenerator
from Lean_connection.query_generator import QueryGenerator
from Lean_connection.verify import LeanVerifier


class TestSanitize(unittest.TestCase):
    def test_sanitize_lean_name(self):
        self.assertEqual(sanitize_lean_name("http://example.org#Car"), "Car")
        self.assertEqual(sanitize_lean_name("http://example.org/path/Passenger-Car"), "Passenger_Car")
        self.assertEqual(sanitize_lean_name("123street"), "item_123street")
        self.assertEqual(sanitize_lean_name("def"), "auto_def")
        self.assertEqual(sanitize_lean_name("theorem"), "auto_theorem")


class TestParserAndGenerator(unittest.TestCase):
    def setUp(self):
        self.sample_owl = """<?xml version="1.0"?>
        <rdf:RDF xmlns="http://example.org/traffic#"
             xml:base="http://example.org/traffic"
             xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#"
             xmlns:owl="http://www.w3.org/2002/07/owl#"
             xmlns:rdfs="http://www.w3.org/2000/01/rdf-schema#">
            <owl:Ontology rdf:about="http://example.org/traffic"/>
            
            <owl:Class rdf:about="http://example.org/traffic#Entity"/>
            <owl:Class rdf:about="http://example.org/traffic#Vehicle">
                <rdfs:subClassOf rdf:resource="http://example.org/traffic#Entity"/>
            </owl:Class>
            <owl:Class rdf:about="http://example.org/traffic#Car">
                <rdfs:subClassOf rdf:resource="http://example.org/traffic#Vehicle"/>
            </owl:Class>
            
            <owl:ObjectProperty rdf:about="http://example.org/traffic#near"/>
            
            <owl:NamedIndividual rdf:about="http://example.org/traffic#car1">
                <rdf:type rdf:resource="http://example.org/traffic#Car"/>
                <near rdf:resource="http://example.org/traffic#car2"/>
            </owl:NamedIndividual>
            <owl:NamedIndividual rdf:about="http://example.org/traffic#car2">
                <rdf:type rdf:resource="http://example.org/traffic#Vehicle"/>
            </owl:NamedIndividual>
        </rdf:RDF>
        """
        self.test_file = "/tmp/test_sample_ontology.owl"
        with open(self.test_file, "w", encoding="utf-8") as f:
            f.write(self.sample_owl)

    def tearDown(self):
        if os.path.exists(self.test_file):
            os.remove(self.test_file)

    def test_parse_and_generate(self):
        parser = OWLParser()
        parser.parse_file(self.test_file)
        model = parser.build_model()

        # Check classes
        self.assertIn("Car", model.classes)
        self.assertIn("Vehicle", model.classes)
        self.assertIn("Entity", model.classes)

        # Check subclass axioms
        subclasses = [(s.sub_class, s.super_class) for s in model.subclass_axioms]
        self.assertIn(("Car", "Vehicle"), subclasses)
        self.assertIn(("Vehicle", "Entity"), subclasses)

        # Check individuals and properties
        self.assertIn("car1", model.individuals)
        self.assertIn("near", model.object_properties)

        # Generate Lean code
        q_gen = QueryGenerator(mode="minimal")
        queries = q_gen.generate_all_queries(model)
        self.assertTrue(len(queries) > 0)

        generator = LeanGenerator(mode="minimal", namespace="TestTraffic")
        code = generator.generate(model, queries=queries)

        self.assertIn("axiom Car : Ind → Prop", code)
        self.assertIn("axiom Vehicle : Ind → Prop", code)
        self.assertIn("axiom near : Ind → Ind → Prop", code)
        self.assertIn("theorem thm_trans_Car_Entity", code)

        # End-to-end test with Lean 4 verification
        verifier = LeanVerifier()
        v_res = verifier.verify_code(code)
        self.assertTrue(v_res.success, f"Lean 4 verification failed: {v_res.stderr}")
        self.assertGreater(len(v_res.proved_theorems), 0)


class TestRealTobmData(unittest.TestCase):
    def test_parse_tobm_snapshot(self):
        owl_path = PROJECT_ROOT / "data" / "x" / "1" / "x_s0_n1_i_0.owl"
        if not owl_path.exists():
            self.skipTest("TOBM data file not present")

        model = load_ontology(str(owl_path))
        summary = model.summary()
        self.assertGreater(summary["individuals"], 0)
        self.assertGreater(summary["property_assertions"], 0)

        # Generate minimal Lean
        gen = LeanGenerator(mode="minimal")
        code = gen.generate(model, max_facts=50, max_individuals=30)
        self.assertIn("axiom Ind : Type", code)
        self.assertIn("namespace AutoScenario", code)


if __name__ == "__main__":
    unittest.main()
