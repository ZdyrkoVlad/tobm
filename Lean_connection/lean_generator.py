"""
lean_generator.py - Code Generator for Lean 4.

Translates an intermediate OntologyModel into syntactically valid Lean 4 code.
Supports both 'minimal' (no Mathlib needed, self-contained) and 'mathlib' (Set/⊆/∩) modes.
"""

from __future__ import annotations
from typing import List, Optional, Set
from datetime import datetime
from .owl_parser import OntologyModel, ClassInfo, PropertyInfo, IndividualInfo


class LeanGenerator:
    """Generates Lean 4 code from an OntologyModel."""

    def __init__(self, mode: str = "minimal", namespace: Optional[str] = "AutoScenario"):
        if mode not in ("minimal", "mathlib"):
            raise ValueError(f"Mode must be 'minimal' or 'mathlib', got '{mode}'")
        self.mode = mode
        self.namespace = namespace

    def generate(self, model: OntologyModel, queries: Optional[List[str]] = None,
                 max_individuals: Optional[int] = None,
                 max_facts: Optional[int] = None) -> str:
        """
        Renders the entire OntologyModel and optional queries into a Lean 4 source string.
        """
        lines = []

        # 1. Header
        lines.append(f"-- ====================================================================")
        lines.append(f"-- Lean 4 Formalization of Ontology")
        lines.append(f"-- Generated on: {datetime.now().isoformat()}")
        lines.append(f"-- Mode: {self.mode}")
        lines.append(f"-- ====================================================================\n")

        if self.mode == "mathlib":
            lines.append("import Mathlib.Data.Set.Basic\n")

        if self.namespace:
            lines.append(f"namespace {self.namespace}\n")

        # 2. Domain of Discourse
        lines.append("-- Domain of Individuals")
        lines.append("axiom Ind : Type\n")

        # 3. Class Declarations
        lines.append("-- === TBox: Class Concepts ===")
        if not model.classes:
            lines.append("-- (No classes found)")
        for cls_name, info in sorted(model.classes.items()):
            label_comment = f"  -- {info.label}" if info.label else ""
            if self.mode == "minimal":
                lines.append(f"axiom {cls_name} : Ind → Prop{label_comment}")
            else:
                lines.append(f"axiom {cls_name} : Set Ind{label_comment}")
        lines.append("")

        # 4. Object Property Declarations
        lines.append("-- === TBox: Object Properties (Roles) ===")
        if not model.object_properties:
            lines.append("-- (No object properties found)")
        for prop_name, pinfo in sorted(model.object_properties.items()):
            char_comment = ""
            if pinfo.is_transitive:
                char_comment += "  -- Transitive"
            if pinfo.is_symmetric:
                char_comment += "  -- Symmetric"
            lines.append(f"axiom {prop_name} : Ind → Ind → Prop{char_comment}")
        lines.append("")

        # 5. TBox Axioms: Subsumption, Equivalence, Disjointness
        lines.append("-- === TBox Axioms ===")
        ax_count = 0
        for sub in model.subclass_axioms:
            ax_count += 1
            if self.mode == "minimal":
                lines.append(f"axiom ax_sub_{ax_count}_{sub.sub_class}_{sub.super_class} : "
                             f"∀ x : Ind, {sub.sub_class} x → {sub.super_class} x")
            else:
                lines.append(f"axiom ax_sub_{ax_count}_{sub.sub_class}_{sub.super_class} : "
                             f"{sub.sub_class} ⊆ {sub.super_class}")

        for eq in model.equiv_axioms:
            ax_count += 1
            if self.mode == "minimal":
                lines.append(f"axiom ax_eq_{ax_count}_{eq.class_a}_{eq.class_b} : "
                             f"∀ x : Ind, {eq.class_a} x ↔ {eq.class_b} x")
            else:
                lines.append(f"axiom ax_eq_{ax_count}_{eq.class_a}_{eq.class_b} : "
                             f"{eq.class_a} = {eq.class_b}")

        for disj in model.disjoint_axioms:
            ax_count += 1
            if self.mode == "minimal":
                lines.append(f"axiom ax_disj_{ax_count}_{disj.class_a}_{disj.class_b} : "
                             f"∀ x : Ind, ¬ ({disj.class_a} x ∧ {disj.class_b} x)")
            else:
                lines.append(f"axiom ax_disj_{ax_count}_{disj.class_a}_{disj.class_b} : "
                             f"{disj.class_a} ∩ {disj.class_b} = ∅")
        lines.append("")

        # 6. Individuals
        lines.append("-- === ABox: Individuals ===")
        ind_names = sorted(model.individuals.keys())
        if max_individuals is not None and len(ind_names) > max_individuals:
            ind_names = ind_names[:max_individuals]

        if ind_names:
            for ind_name in ind_names:
                lines.append(f"axiom {ind_name} : Ind")
        else:
            lines.append("-- (No individuals defined)")
        lines.append("")

        # 7. ABox Facts: Class Assertions
        lines.append("-- === ABox Facts: Class Assertions ===")
        allowed_inds = set(ind_names)
        emitted_facts = set()
        seen_ca = set()
        for ca in model.class_assertions:
            if ca.individual not in allowed_inds:
                continue
            if ca.class_name not in model.classes:
                continue
            if (ca.individual, ca.class_name) in seen_ca:
                continue
            seen_ca.add((ca.individual, ca.class_name))

            if max_facts is not None and len(emitted_facts) >= max_facts:
                lines.append(f"-- [Truncated remaining facts]")
                break

            fact_name = f"fact_type_{ca.individual}_{ca.class_name}"
            emitted_facts.add(fact_name)
            if self.mode == "minimal":
                lines.append(f"axiom {fact_name} : {ca.class_name} {ca.individual}")
            else:
                lines.append(f"axiom {fact_name} : {ca.individual} ∈ {ca.class_name}")
        lines.append("")

        # 8. ABox Facts: Property Assertions
        lines.append("-- === ABox Facts: Object Property Assertions ===")
        seen_pa = set()
        for pa in model.property_assertions:
            if pa.subject not in allowed_inds or pa.object not in allowed_inds:
                continue
            if pa.property not in model.object_properties:
                continue
            if (pa.property, pa.subject, pa.object) in seen_pa:
                continue
            seen_pa.add((pa.property, pa.subject, pa.object))

            if max_facts is not None and len(emitted_facts) >= max_facts:
                lines.append(f"-- [Truncated remaining facts]")
                break

            fact_name = f"fact_rel_{pa.property}_{pa.subject}_{pa.object}"
            emitted_facts.add(fact_name)
            lines.append(f"axiom {fact_name} : {pa.property} {pa.subject} {pa.object}")
        lines.append("")

        # 9. Entailment Theorems / Queries
        # If queries is None, we can auto-generate queries using only emitted facts!
        actual_queries = queries
        if actual_queries is None:
            from .query_generator import QueryGenerator
            q_gen = QueryGenerator(mode=self.mode)
            actual_queries = q_gen.generate_all_queries(model, allowed_facts=emitted_facts)

        if actual_queries:
            lines.append("-- === Entailment Queries / Theorems ===")
            for q in actual_queries:
                lines.append(q)
                lines.append("")

        if self.namespace:
            lines.append(f"end {self.namespace}\n")

        return "\n".join(lines)
