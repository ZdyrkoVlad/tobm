"""
query_generator.py - Entailment Query and Theorem Generator for Lean 4.

Generates Lean 4 theorems representing DL reasoning tasks:
1. Subsumption transitivity (A ⊑ B ∧ B ⊑ C ⟹ A ⊑ C)
2. Instance classification (a ∈ A ∧ A ⊑ B ⟹ a ∈ B)
3. Disjointness checking (A ⊓ B = ∅ ∧ a ∈ A ⟹ a ∉ B)
4. Domain-specific traffic queries (e.g. spatial assertions between individuals)
"""

from __future__ import annotations
from typing import List, Dict, Set, Tuple, Optional
from .owl_parser import OntologyModel


class QueryGenerator:
    """Generates verifiable Lean 4 theorems from an OntologyModel."""

    def __init__(self, mode: str = "minimal"):
        if mode not in ("minimal", "mathlib"):
            raise ValueError(f"Mode must be 'minimal' or 'mathlib', got '{mode}'")
        self.mode = mode

    def generate_all_queries(self, model: OntologyModel, max_queries: int = 20,
                             allowed_facts: Optional[Set[str]] = None) -> List[str]:
        """Generates a balanced selection of entailment theorems."""
        queries = []
        q1 = self.generate_subsumption_transitivity(model, limit=max(2, max_queries // 3))
        q2 = self.generate_instance_subsumption(model, limit=max(2, max_queries // 3),
                                               allowed_facts=allowed_facts)
        q3 = self.generate_traffic_queries(model, limit=max(2, max_queries // 3),
                                          allowed_facts=allowed_facts)
        queries.extend(q1)
        queries.extend(q2)
        queries.extend(q3)
        return queries[:max_queries]

    def generate_subsumption_transitivity(self, model: OntologyModel, limit: int = 5) -> List[str]:
        """
        Finds pairs of subclass axioms (A ⊑ B) and (B ⊑ C),
        generates theorem (A ⊑ C) with proof.
        """
        parent_map: Dict[str, List[Tuple[int, str]]] = {}
        for idx, sub in enumerate(model.subclass_axioms, start=1):
            parent_map.setdefault(sub.sub_class, []).append((idx, sub.super_class))

        theorems = []
        seen_pairs = set()

        for a, b_list in parent_map.items():
            for ax1_idx, b in b_list:
                if b in parent_map:
                    for ax2_idx, c in parent_map[b]:
                        if a == c or (a, c) in seen_pairs:
                            continue
                        seen_pairs.add((a, c))

                        ax1_name = f"ax_sub_{ax1_idx}_{a}_{b}"
                        ax2_name = f"ax_sub_{ax2_idx}_{b}_{c}"
                        thm_name = f"thm_trans_{a}_{c}"

                        if self.mode == "minimal":
                            thm = (
                                f"-- Subsumption Transitivity: {a} ⊑ {b} and {b} ⊑ {c} entails {a} ⊑ {c}\n"
                                f"theorem {thm_name} : ∀ x : Ind, {a} x → {c} x := by\n"
                                f"  intro x h_a\n"
                                f"  have h_b := {ax1_name} x h_a\n"
                                f"  exact {ax2_name} x h_b"
                            )
                        else:
                            thm = (
                                f"-- Subsumption Transitivity: {a} ⊆ {b} and {b} ⊆ {c} entails {a} ⊆ {c}\n"
                                f"theorem {thm_name} : {a} ⊆ {c} := by\n"
                                f"  intro x h_a\n"
                                f"  exact {ax2_name} ({ax1_name} h_a)"
                            )

                        theorems.append(thm)
                        if len(theorems) >= limit:
                            return theorems

        return theorems

    def generate_instance_subsumption(self, model: OntologyModel, limit: int = 5,
                                      allowed_facts: Optional[Set[str]] = None) -> List[str]:
        """
        If individual ind has type A, and A ⊑ B,
        generates theorem that ind has type B.
        """
        sub_axioms: Dict[str, List[Tuple[int, str]]] = {}
        for idx, sub in enumerate(model.subclass_axioms, start=1):
            sub_axioms.setdefault(sub.sub_class, []).append((idx, sub.super_class))

        theorems = []
        seen = set()

        for ca in model.class_assertions:
            ind = ca.individual
            cls = ca.class_name
            fact_name = f"fact_type_{ind}_{cls}"

            if allowed_facts is not None and fact_name not in allowed_facts:
                continue

            if cls in sub_axioms:
                for ax_idx, sup_cls in sub_axioms[cls]:
                    pair = (ind, sup_cls)
                    if pair in seen:
                        continue
                    seen.add(pair)

                    ax_name = f"ax_sub_{ax_idx}_{cls}_{sup_cls}"
                    thm_name = f"thm_inst_{ind}_{sup_cls}"

                    if self.mode == "minimal":
                        thm = (
                            f"-- Instance Classification: {ind} is {cls}, and {cls} ⊑ {sup_cls}\n"
                            f"theorem {thm_name} : {sup_cls} {ind} := by\n"
                            f"  exact {ax_name} {ind} {fact_name}"
                        )
                    else:
                        thm = (
                            f"-- Instance Classification: {ind} ∈ {cls}, and {cls} ⊆ {sup_cls}\n"
                            f"theorem {thm_name} : {ind} ∈ {sup_cls} := by\n"
                            f"  exact {ax_name} {fact_name}"
                        )

                    theorems.append(thm)
                    if len(theorems) >= limit:
                        return theorems

        return theorems

    def generate_traffic_queries(self, model: OntologyModel, limit: int = 5,
                                 allowed_facts: Optional[Set[str]] = None) -> List[str]:
        """
        Generates theorems checking relation assertions between individuals.
        """
        theorems = []
        for pa in model.property_assertions:
            fact_name = f"fact_rel_{pa.property}_{pa.subject}_{pa.object}"
            if allowed_facts is not None and fact_name not in allowed_facts:
                continue

            if any(k in pa.property.lower() for k in ("proximity", "contains", "intersects", "behind", "left", "near")):
                thm_name = f"thm_assert_{pa.property}_{pa.subject}_{pa.object}"

                thm = (
                    f"-- Relation Assertion Check: {pa.subject} {pa.property} {pa.object}\n"
                    f"theorem {thm_name} : {pa.property} {pa.subject} {pa.object} := by\n"
                    f"  exact {fact_name}"
                )
                theorems.append(thm)
                if len(theorems) >= limit:
                    break

        return theorems
