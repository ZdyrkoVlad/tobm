"""
owl_parser.py - OWL and RDF Ontology Parser for Lean 4 Translation.

Extracts TBox (classes, hierarchies, disjoints) and ABox (individuals, types, relations)
from OWL2 / RDF/XML / Turtle ontologies into an intermediate OntologyModel.
"""

from __future__ import annotations
import re
import os
from dataclasses import dataclass, field
from typing import Dict, List, Set, Optional, Tuple, Any

try:
    import rdflib
    from rdflib import RDF, RDFS, OWL, URIRef, Literal, BNode
except ImportError:
    rdflib = None

# Reserved keywords in Lean 4
LEAN4_KEYWORDS = {
    "def", "theorem", "axiom", "variable", "import", "where", "by", "if",
    "then", "else", "open", "inductive", "class", "structure", "namespace",
    "section", "end", "have", "show", "let", "match", "with", "fun", "example",
    "lemma", "instance", "abbrev", "opaque", "mutual", "notation", "macro",
    "syntax", "set_option", "attribute", "Type", "Prop", "Sort", "Set", "List",
    "True", "False", "Not", "And", "Or", "Iff", "Eq", "true", "false"
}


def sanitize_lean_name(raw: str, prefix_if_digit: str = "item_") -> str:
    """
    Converts an IRI, label, or fragment into a valid Lean 4 identifier.
    Lean 4 identifiers: [a-zA-Z_][a-zA-Z0-9_']*
    """
    if not raw:
        return "unnamed"

    # Extract fragment after '#' or last '/'
    if "#" in raw:
        name = raw.split("#")[-1]
    elif "/" in raw:
        name = raw.split("/")[-1]
    else:
        name = raw

    # Replace invalid characters with underscore
    clean = re.sub(r"[^a-zA-Z0-9_]", "_", name)
    # Collapse multiple consecutive underscores
    clean = re.sub(r"_+", "_", clean).strip("_")

    if not clean:
        clean = "item"

    # Must not start with a digit
    if clean[0].isdigit():
        clean = f"{prefix_if_digit}{clean}"

    # If matches reserved Lean keyword, append an underscore or prefix
    if clean in LEAN4_KEYWORDS:
        clean = f"auto_{clean}"

    return clean


@dataclass
class ClassInfo:
    iri: str
    name: str
    label: Optional[str] = None
    parents: List[str] = field(default_factory=list)
    disjoints: List[str] = field(default_factory=list)
    equivalents: List[str] = field(default_factory=list)


@dataclass
class IndividualInfo:
    iri: str
    name: str
    types: List[str] = field(default_factory=list)


@dataclass
class PropertyInfo:
    iri: str
    name: str
    domain: Optional[str] = None
    range: Optional[str] = None
    is_transitive: bool = False
    is_symmetric: bool = False


@dataclass
class SubClassAxiom:
    sub_class: str
    super_class: str


@dataclass
class EquivAxiom:
    class_a: str
    class_b: str


@dataclass
class DisjointAxiom:
    class_a: str
    class_b: str


@dataclass
class ClassAssertion:
    individual: str
    class_name: str


@dataclass
class PropertyAssertion:
    subject: str
    property: str
    object: str


@dataclass
class OntologyModel:
    """Intermediate model for an ontology."""
    ontology_iri: str = ""
    classes: Dict[str, ClassInfo] = field(default_factory=dict)
    individuals: Dict[str, IndividualInfo] = field(default_factory=dict)
    object_properties: Dict[str, PropertyInfo] = field(default_factory=dict)
    subclass_axioms: List[SubClassAxiom] = field(default_factory=list)
    equiv_axioms: List[EquivAxiom] = field(default_factory=list)
    disjoint_axioms: List[DisjointAxiom] = field(default_factory=list)
    class_assertions: List[ClassAssertion] = field(default_factory=list)
    property_assertions: List[PropertyAssertion] = field(default_factory=list)

    def summary(self) -> Dict[str, int]:
        return {
            "classes": len(self.classes),
            "individuals": len(self.individuals),
            "object_properties": len(self.object_properties),
            "subclass_axioms": len(self.subclass_axioms),
            "equiv_axioms": len(self.equiv_axioms),
            "disjoint_axioms": len(self.disjoint_axioms),
            "class_assertions": len(self.class_assertions),
            "property_assertions": len(self.property_assertions),
        }

    def filter_subgraph(self, max_individuals: Optional[int] = None,
                         important_properties: Optional[Set[str]] = None) -> OntologyModel:
        """
        Returns a filtered model (e.g. for creating compact Lean 4 files).
        """
        if max_individuals is None and important_properties is None:
            return self

        keep_ind_names = set(self.individuals.keys())
        if max_individuals is not None and len(keep_ind_names) > max_individuals:
            keep_ind_names = set(list(keep_ind_names)[:max_individuals])

        new_individuals = {k: v for k, v in self.individuals.items() if k in keep_ind_names}
        new_class_assertions = [
            ca for ca in self.class_assertions if ca.individual in keep_ind_names
        ]
        
        new_property_assertions = []
        for pa in self.property_assertions:
            if pa.subject in keep_ind_names and pa.object in keep_ind_names:
                if important_properties is None or pa.property in important_properties:
                    new_property_assertions.append(pa)

        used_props = {pa.property for pa in new_property_assertions}
        new_properties = {k: v for k, v in self.object_properties.items() if k in used_props}

        return OntologyModel(
            ontology_iri=self.ontology_iri,
            classes=dict(self.classes),
            individuals=new_individuals,
            object_properties=new_properties,
            subclass_axioms=list(self.subclass_axioms),
            equiv_axioms=list(self.equiv_axioms),
            disjoint_axioms=list(self.disjoint_axioms),
            class_assertions=new_class_assertions,
            property_assertions=new_property_assertions,
        )


class OWLParser:
    """Parses OWL/RDF files into an intermediate OntologyModel."""

    IGNORE_PREDICATES = {
        str(RDF.type),
        str(RDFS.subClassOf),
        str(RDFS.subPropertyOf),
        str(RDFS.domain),
        str(RDFS.range),
        str(RDFS.label),
        str(RDFS.comment),
        str(OWL.disjointWith),
        str(OWL.equivalentClass),
        str(OWL.imports),
    }

    IGNORE_CLASSES = {
        str(OWL.Thing),
        str(OWL.Nothing),
        str(OWL.NamedIndividual),
        str(OWL.Ontology),
        str(RDFS.Resource),
        str(RDFS.Class),
        str(OWL.Class),
    }

    def __init__(self):
        if rdflib is None:
            raise RuntimeError("rdflib is required. Install with: pip install rdflib")
        self.graph = rdflib.Graph()

    def parse_files(self, paths: List[str]) -> OntologyModel:
        """Loads and parses one or more OWL/RDF files into a single OntologyModel."""
        for p in paths:
            if not os.path.exists(p):
                raise FileNotFoundError(f"Ontology file not found: {p}")
            self.parse_file(p)
        return self.build_model()

    def parse_file(self, path: str) -> None:
        """Parses a single file into the internal graph."""
        # Detect format based on extension
        fmt = "xml"
        if path.endswith(".ttl"):
            fmt = "turtle"
        elif path.endswith(".nt"):
            fmt = "nt"
        elif path.endswith(".n3"):
            fmt = "n3"

        self.graph.parse(path, format=fmt)

    def build_model(self) -> OntologyModel:
        model = OntologyModel()

        # 1. Ontology IRI
        for s in self.graph.subjects(RDF.type, OWL.Ontology):
            if isinstance(s, URIRef):
                model.ontology_iri = str(s)
                break

        # 2. Extract Classes
        class_iris: Set[str] = set()
        for s in self.graph.subjects(RDF.type, OWL.Class):
            if isinstance(s, URIRef) and str(s) not in self.IGNORE_CLASSES:
                class_iris.add(str(s))
        for s in self.graph.subjects(RDF.type, RDFS.Class):
            if isinstance(s, URIRef) and str(s) not in self.IGNORE_CLASSES:
                class_iris.add(str(s))

        # Also find classes used as types of individuals or targets of subClassOf
        for _, _, o in self.graph.triples((None, RDF.type, None)):
            if isinstance(o, URIRef) and str(o) not in self.IGNORE_CLASSES:
                class_iris.add(str(o))
        for _, _, o in self.graph.triples((None, RDFS.subClassOf, None)):
            if isinstance(o, URIRef) and str(o) not in self.IGNORE_CLASSES:
                class_iris.add(str(o))
        for s, _, _ in self.graph.triples((None, RDFS.subClassOf, None)):
            if isinstance(s, URIRef) and str(s) not in self.IGNORE_CLASSES:
                class_iris.add(str(s))

        for c_iri in class_iris:
            name = sanitize_lean_name(c_iri)
            # Label
            label = None
            for l in self.graph.objects(URIRef(c_iri), RDFS.label):
                label = str(l)
                break
            model.classes[name] = ClassInfo(iri=c_iri, name=name, label=label)

        # 3. SubClassOf Axioms
        seen_subclass = set()
        for s, _, o in self.graph.triples((None, RDFS.subClassOf, None)):
            if isinstance(s, URIRef) and isinstance(o, URIRef):
                s_iri, o_iri = str(s), str(o)
                if s_iri not in self.IGNORE_CLASSES and o_iri not in self.IGNORE_CLASSES:
                    sub_name = sanitize_lean_name(s_iri)
                    sup_name = sanitize_lean_name(o_iri)
                    if sub_name != sup_name and (sub_name, sup_name) not in seen_subclass:
                        seen_subclass.add((sub_name, sup_name))
                        model.subclass_axioms.append(SubClassAxiom(sub_name, sup_name))
                        if sub_name in model.classes:
                            model.classes[sub_name].parents.append(sup_name)

        # 4. EquivalentClasses Axioms
        seen_equiv = set()
        for s, _, o in self.graph.triples((None, OWL.equivalentClass, None)):
            if isinstance(s, URIRef) and isinstance(o, URIRef):
                ca = sanitize_lean_name(str(s))
                cb = sanitize_lean_name(str(o))
                if ca != cb and tuple(sorted((ca, cb))) not in seen_equiv:
                    seen_equiv.add(tuple(sorted((ca, cb))))
                    model.equiv_axioms.append(EquivAxiom(ca, cb))

        # 5. DisjointClasses Axioms
        seen_disjoint = set()
        for s, _, o in self.graph.triples((None, OWL.disjointWith, None)):
            if isinstance(s, URIRef) and isinstance(o, URIRef):
                ca = sanitize_lean_name(str(s))
                cb = sanitize_lean_name(str(o))
                if ca != cb and tuple(sorted((ca, cb))) not in seen_disjoint:
                    seen_disjoint.add(tuple(sorted((ca, cb))))
                    model.disjoint_axioms.append(DisjointAxiom(ca, cb))

        # 6. Object Properties
        for s in self.graph.subjects(RDF.type, OWL.ObjectProperty):
            if isinstance(s, URIRef):
                p_iri = str(s)
                p_name = sanitize_lean_name(p_iri)
                is_trans = (s, RDF.type, OWL.TransitiveProperty) in self.graph
                is_symm = (s, RDF.type, OWL.SymmetricProperty) in self.graph
                model.object_properties[p_name] = PropertyInfo(
                    iri=p_iri,
                    name=p_name,
                    is_transitive=is_trans,
                    is_symmetric=is_symm
                )

        # 7. Individuals and Class Assertions
        ind_iris: Set[str] = set()
        for s in self.graph.subjects(RDF.type, OWL.NamedIndividual):
            if isinstance(s, URIRef):
                ind_iris.add(str(s))

        # Also find individuals from property assertions
        for s, p, o in self.graph:
            if isinstance(s, URIRef) and isinstance(o, URIRef) and str(p) not in self.IGNORE_PREDICATES:
                if str(s) not in class_iris and not str(s).startswith(str(OWL)):
                    ind_iris.add(str(s))
                if str(o) not in class_iris and not str(o).startswith(str(OWL)):
                    ind_iris.add(str(o))

        for ind_iri in ind_iris:
            ind_name = sanitize_lean_name(ind_iri)
            types = []
            for _, _, t in self.graph.triples((URIRef(ind_iri), RDF.type, None)):
                if isinstance(t, URIRef) and str(t) not in self.IGNORE_CLASSES:
                    t_name = sanitize_lean_name(str(t))
                    types.append(t_name)
                    model.class_assertions.append(ClassAssertion(ind_name, t_name))
            model.individuals[ind_name] = IndividualInfo(
                iri=ind_iri,
                name=ind_name,
                types=types
            )

        # 8. Property Assertions
        seen_prop_assertions = set()
        for s, p, o in self.graph:
            p_str = str(p)
            if p_str in self.IGNORE_PREDICATES or not isinstance(s, URIRef) or not isinstance(o, URIRef):
                continue
            if isinstance(o, BNode) or isinstance(s, BNode):
                continue

            s_name = sanitize_lean_name(str(s))
            o_name = sanitize_lean_name(str(o))
            p_name = sanitize_lean_name(p_str)

            # Register property if not already seen
            if p_name not in model.object_properties:
                model.object_properties[p_name] = PropertyInfo(
                    iri=p_str,
                    name=p_name
                )

            # Ensure both individuals exist
            if s_name not in model.individuals:
                model.individuals[s_name] = IndividualInfo(iri=str(s), name=s_name)
            if o_name not in model.individuals:
                model.individuals[o_name] = IndividualInfo(iri=str(o), name=o_name)

            key = (s_name, p_name, o_name)
            if key not in seen_prop_assertions:
                seen_prop_assertions.add(key)
                model.property_assertions.append(PropertyAssertion(s_name, p_name, o_name))

        return model


def load_ontology(file_path: str, scenery_path: Optional[str] = None) -> OntologyModel:
    """Helper to parse one file or snapshot + scenery."""
    parser = OWLParser()
    paths = []
    if scenery_path and os.path.exists(scenery_path):
        paths.append(scenery_path)
    paths.append(file_path)
    return parser.parse_files(paths)
