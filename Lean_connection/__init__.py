"""
Lean_connection - OWL to Lean 4 Ontology Reasoner and Formalization Toolkit.
"""

from .owl_parser import OWLParser, load_ontology, OntologyModel, ClassInfo, PropertyInfo, IndividualInfo
from .lean_generator import LeanGenerator
from .query_generator import QueryGenerator
from .verify import LeanVerifier, VerificationResult

__all__ = [
    "OWLParser",
    "load_ontology",
    "OntologyModel",
    "ClassInfo",
    "PropertyInfo",
    "IndividualInfo",
    "LeanGenerator",
    "QueryGenerator",
    "LeanVerifier",
    "VerificationResult",
]
