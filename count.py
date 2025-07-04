import sys

from rdflib import Graph, RDF, OWL, URIRef, Namespace

def count_axioms(owl_file_path):
    # Load the OWL file
    g = Graph()
    g.parse(owl_file_path, format="xml")

    # Define relevant namespaces
    OWL_NS = Namespace("http://www.w3.org/2002/07/owl#")
    RDF_NS = Namespace("http://www.w3.org/1999/02/22-rdf-syntax-ns#")

    # Find all individuals (explicitly declared as owl:NamedIndividual)
    individuals = set(g.subjects(RDF.type, OWL_NS.NamedIndividual))

    axiom_count = 0

    for s in individuals:
        for p, o in g.predicate_objects(subject=s):
            if p == RDF.type and o != OWL_NS.NamedIndividual:
                # Class assertion: A(ind)
                axiom_count += 1
            elif p != RDF.type:
                if isinstance(o, URIRef) and o in individuals:
                    # Object property assertion: r(ind1, ind2)
                    axiom_count += 1
                elif not isinstance(o, URIRef):
                    # Data property assertion: r(ind, value)
                    axiom_count += 1

    return axiom_count


if __name__ == "__main__":
    count = 0
    for file in sys.argv[1:]:
        count += count_axioms(file)
    print(f"Number of axioms: {count}")
