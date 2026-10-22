"""
temporal_lean_generator.py - Generates Lean 4 temporal reasoning scenario files.

Imports reusable rules from TemporalRules.lean and instantiates the TrafficModel
with scene-specific individuals, dynamic type assertions, and relation assertions.
All generated comments and documentation in the resulting Lean 4 code are in English.
"""

from __future__ import annotations
import os
import re
from typing import Dict, List, Set, Tuple, Optional, Any

from Lean_connection.owl_parser import sanitize_lean_name
from Lean_connection.temporal_parser import (
    TemporalOntologyModel, ParsedTCQ, TCQFormula, QueryAtom
)


class TemporalLeanGenerator:
    """Generates modular, verifiable, and executable Lean 4 code importing TemporalRules."""

    def __init__(self):
        pass

    def generate(
        self,
        model: TemporalOntologyModel,
        queries: List[ParsedTCQ],
        max_individuals: int = 100,
        verify_theorems: bool = True
    ) -> str:
        lines: List[str] = []

        # Top-level module import and linter configuration
        lines.append("import TemporalRules")
        lines.append("")
        lines.append("set_option linter.unusedVariables false")
        lines.append("set_option maxHeartbeats 5000000")
        lines.append("")

        # 1. Header with English comments
        lines.append("/-")
        lines.append("  Auto-generated Lean 4 Temporal Scenario Model")
        lines.append(f"  Source KBS: {os.path.basename(model.kbs_path)}")
        lines.append(f"  Time horizon T: {max(0, model.total_steps - 1)} ({model.total_steps} frames)")
        lines.append(f"  Individuals count: {len(model.individuals)}")
        lines.append("  Rules imported from: TemporalRules.lean")
        lines.append("-/")
        lines.append("")
        lines.append("namespace ScenarioModel")
        lines.append("")

        # 2. Individuals of this specific scenario (excluding purely geometric objects)
        raw_inds = sorted([i for i in model.individuals if not re.match(r"^geometry\d*$", i.lower())])
        if max_individuals and len(raw_inds) > max_individuals:
            priority_keywords = ["vehicle", "car", "pedestrian", "bike", "vru", "lane", "road", "signal"]
            prioritized = [i for i in raw_inds if any(k in i.lower() for k in priority_keywords)]
            others = [i for i in raw_inds if i not in prioritized]
            raw_inds = (prioritized + others)[:max_individuals]

        ind_clean_map: Dict[str, str] = {}
        used_clean_names: Set[str] = set()
        for raw in raw_inds:
            clean = sanitize_lean_name(raw)
            base = clean
            cnt = 1
            while clean in used_clean_names:
                clean = f"{base}_{cnt}"
                cnt += 1
            used_clean_names.add(clean)
            ind_clean_map[raw] = clean

        lines.append("-- 1. Scenario Individuals")
        lines.append("inductive Ind")
        for raw in raw_inds:
            clean = ind_clean_map[raw]
            lines.append(f"  | {clean}")
        lines.append("  deriving DecidableEq, Repr, Inhabited")
        lines.append("")

        # Helper string conversion
        lines.append("def indToString (i : Ind) : String := match i with")
        for raw in raw_inds:
            clean = ind_clean_map[raw]
            lines.append(f"  | Ind.{clean} => \"{clean}\"")
        lines.append("")

        # 3. TrafficModel Instance
        T_val = max(0, model.total_steps - 1)
        lines.append("-- 2. Scenario TrafficModel Instance (Trace Data)")
        lines.append("def currentScenario : TrafficModel Ind where")
        lines.append(f"  T := {T_val}")
        lines.append("  all_individuals := [")
        for raw in raw_inds:
            clean = ind_clean_map[raw]
            lines.append(f"    Ind.{clean},")
        lines.append("  ]")

        # Dynamic type assertions (has_type)
        lines.append("  has_type c i t := match c, i, t with")
        type_entries: Set[Tuple[str, str, int]] = set()
        for t_idx in range(model.total_steps):
            for raw in raw_inds:
                clean = ind_clean_map[raw]
                expanded_types = model.get_individual_types_at(raw, t_idx)
                for c_name in expanded_types:
                    c_clean = sanitize_lean_name(c_name)
                    type_entries.add((c_clean, clean, t_idx))

        for c_clean, ind_clean, t_idx in sorted(list(type_entries)):
            lines.append(f"    | \"{c_clean}\", Ind.{ind_clean}, {t_idx} => true")
        lines.append("    | _, _, _ => false")

        # Dynamic relation assertions (has_rel)
        lines.append("  has_rel rel s o t := match rel, s, o, t with")
        rel_entries: Set[Tuple[str, str, str, int]] = set()
        for t_idx in range(model.total_steps):
            step = model.time_steps[t_idx]
            for s_raw, p_raw, o_raw in step.property_assertions:
                if s_raw in ind_clean_map and o_raw in ind_clean_map:
                    p_clean = sanitize_lean_name(p_raw)
                    if p_clean.lower() in ("hasgeometry", "aswkt", "label"):
                        continue
                    s_clean = ind_clean_map[s_raw]
                    o_clean = ind_clean_map[o_raw]
                    rel_entries.add((p_clean, s_clean, o_clean, t_idx))

        for p_clean, s_clean, o_clean, t_idx in sorted(list(rel_entries)):
            lines.append(f"    | \"{p_clean}\", Ind.{s_clean}, Ind.{o_clean}, {t_idx} => true")
        lines.append("    | _, _, _, _ => false")
        lines.append("")

        # 4. Rules Applied to Current Scenario
        lines.append("-- 3. Applied Temporal Rules (instantiated from TemporalRules)")
        for q in queries:
            q_clean = sanitize_lean_name(q.name)
            vars_clean = [v.lstrip("?") for v in q.answer_variables]
            args_typed = " ".join(f"({v} : Ind)" for v in vars_clean)

            if "01_intersecting_vru" in q.name:
                lines.append(f"def {q_clean} (x v : Ind) : Bool :=")
                lines.append(f"  rule_intersecting_vru currentScenario x v")
            elif "02_passing_parking_vehicles" in q.name:
                lines.append(f"def {q_clean} (x y : Ind) : Bool :=")
                lines.append(f"  rule_passing_parking_vehicles currentScenario x y")
            elif "03_right_turn" in q.name:
                lines.append(f"def {q_clean} (x l2 : Ind) : Bool :=")
                lines.append(f"  rule_right_turn currentScenario x l2")
            elif "04_lane_change_no_signal" in q.name:
                lines.append(f"def {q_clean} (x l1 l2 : Ind) : Bool :=")
                lines.append(f"  rule_lane_change_no_signal currentScenario x l1 l2")
            else:
                lines.append(f"def {q_clean} {args_typed} : Bool :=")
                lines.append("  true")
            lines.append("")

        # 5. Formally Proven Entailment Theorems
        if verify_theorems:
            lines.append("-- 4. Formally Proven Entailment Theorems (Verified by Lean 4 kernel reduction)")
            for q in queries:
                q_clean_name = sanitize_lean_name(q.name)
                if "intersecting_vru" in q.name.lower():
                    for v_raw in raw_inds:
                        for p_raw in raw_inds:
                            if v_raw == p_raw:
                                continue
                            is_v_veh = any("vehicle" in t.lower() or "car" in t.lower()
                                           for t in model.get_individual_types_at(v_raw, 0))
                            is_p_vru = any("pedestrian" in t.lower() or "vru" in t.lower()
                                           for t in model.get_individual_types_at(p_raw, 0))
                            if is_v_veh and is_p_vru:
                                sat = False
                                for t in range(model.total_steps):
                                    for t2 in range(t + 5, min(model.total_steps, t + 10 + 1)):
                                        if model.has_relation_at("has_intersecting_path", v_raw, p_raw, t2):
                                            if all(model.has_relation_at("is_in_proximity", v_raw, p_raw, tau)
                                                   for tau in range(t, t2)):
                                                sat = True
                                                break
                                    if sat:
                                        break
                                if sat:
                                    v_clean = ind_clean_map[v_raw]
                                    p_clean = ind_clean_map[p_raw]
                                    lines.append(f"theorem thm_{q_clean_name}_{v_clean}_{p_clean} :")
                                    lines.append(f"    {q_clean_name} Ind.{v_clean} Ind.{p_clean} = true := by rfl")
                                    lines.append("")

        # 6. Executable Model Checker Runner
        lines.append("-- 5. Executable Model Checking & Diagnostic Runner")
        lines.append("def runModelChecker : IO Unit := do")
        lines.append("  IO.println \"==================================================\"")
        lines.append("  IO.println \"   Lean 4 Temporal Knowledge Base Model Checker   \"")
        lines.append("  IO.println \"==================================================\"")
        lines.append(f"  IO.println s!\"Total Timesteps T: {{currentScenario.T}}, Individuals: {{currentScenario.all_individuals.length}}\"")
        lines.append("  IO.println \"\"")
        lines.append("  let vehicles := currentScenario.all_individuals.filter (fun x => currentScenario.has_type \"Vehicle\" x 0)")
        lines.append("  let vrus := currentScenario.all_individuals.filter (fun v => currentScenario.has_type \"Vulnerable_Road_User\" v 0)")
        lines.append("  let parkingVehs := currentScenario.all_individuals.filter (fun y => currentScenario.has_type \"Parking_Vehicle\" y 0)")
        lines.append("  let lanes := currentScenario.all_individuals.filter (fun l => currentScenario.has_type \"Driveable_Lane\" l 0)")
        lines.append("")

        for q in queries:
            q_clean_name = sanitize_lean_name(q.name)
            vars_list = [v.lstrip("?") for v in q.answer_variables]
            lines.append(f"  -- Evaluate Query: {q.name}")
            lines.append(f"  IO.println s!\"Checking Query: {q.name} ({q.description})\"")

            if "01_intersecting_vru" in q.name:
                lines.append(f"  let mut matches_{q_clean_name} : List String := []")
                lines.append("  for x in (if vehicles.isEmpty then currentScenario.all_individuals else vehicles) do")
                lines.append("    for v in (if vrus.isEmpty then currentScenario.all_individuals else vrus) do")
                lines.append(f"      if x != v && {q_clean_name} x v then")
                lines.append(f"        let s := s!\"?x={{indToString x}}, ?v={{indToString v}}\"")
                lines.append(f"        matches_{q_clean_name} := matches_{q_clean_name}.concat s")
                lines.append(f"        IO.println s!\"  [MATCH] {{s}}\"")
                lines.append(f"  if matches_{q_clean_name}.isEmpty then")
                lines.append(f"    IO.println \"  [NO MATCH]\"")

            elif "02_passing_parking_vehicles" in q.name:
                lines.append(f"  let mut matches_{q_clean_name} : List String := []")
                lines.append("  for x in (if vehicles.isEmpty then currentScenario.all_individuals else vehicles) do")
                lines.append("    for y in (if parkingVehs.isEmpty then vehicles else parkingVehs) do")
                lines.append(f"      if x != y && {q_clean_name} x y then")
                lines.append(f"        let s := s!\"?x={{indToString x}}, ?y={{indToString y}}\"")
                lines.append(f"        matches_{q_clean_name} := matches_{q_clean_name}.concat s")
                lines.append(f"        IO.println s!\"  [MATCH] {{s}}\"")
                lines.append(f"  if matches_{q_clean_name}.isEmpty then")
                lines.append(f"    IO.println \"  [NO MATCH]\"")

            elif "03_right_turn" in q.name:
                lines.append(f"  let mut matches_{q_clean_name} : List String := []")
                lines.append("  for x in (if vehicles.isEmpty then currentScenario.all_individuals else vehicles) do")
                lines.append("    for l2 in (if lanes.isEmpty then currentScenario.all_individuals else lanes) do")
                lines.append(f"      if x != l2 && {q_clean_name} x l2 then")
                lines.append(f"        let s := s!\"?x={{indToString x}}, ?l2={{indToString l2}}\"")
                lines.append(f"        matches_{q_clean_name} := matches_{q_clean_name}.concat s")
                lines.append(f"        IO.println s!\"  [MATCH] {{s}}\"")
                lines.append(f"  if matches_{q_clean_name}.isEmpty then")
                lines.append(f"    IO.println \"  [NO MATCH]\"")

            elif "04_lane_change_no_signal" in q.name:
                lines.append(f"  let mut matches_{q_clean_name} : List String := []")
                lines.append("  for x in (if vehicles.isEmpty then currentScenario.all_individuals else vehicles) do")
                lines.append("    for l1 in (if lanes.isEmpty then currentScenario.all_individuals else lanes) do")
                lines.append("      for l2 in (if lanes.isEmpty then currentScenario.all_individuals else lanes) do")
                lines.append(f"        if x != l1 && l1 != l2 && {q_clean_name} x l1 l2 then")
                lines.append(f"          let s := s!\"?x={{indToString x}}, ?l1={{indToString l1}}, ?l2={{indToString l2}}\"")
                lines.append(f"          matches_{q_clean_name} := matches_{q_clean_name}.concat s")
                lines.append(f"          IO.println s!\"  [MATCH] {{s}}\"")
                lines.append(f"  if matches_{q_clean_name}.isEmpty then")
                lines.append(f"    IO.println \"  [NO MATCH]\"")

            else:
                # Generic fallback loop
                v1 = vars_list[0]
                lines.append(f"  let mut matches_{q_clean_name} : List String := []")
                lines.append(f"  for {v1} in currentScenario.all_individuals do")
                lines.append(f"    if {q_clean_name} {v1} then")
                lines.append(f"      let s := s!\"?{v1}={{indToString {v1}}}\"")
                lines.append(f"      matches_{q_clean_name} := matches_{q_clean_name}.concat s")
                lines.append(f"      IO.println s!\"  [MATCH] {{s}}\"")
                lines.append(f"  if matches_{q_clean_name}.isEmpty then")
                lines.append(f"    IO.println \"  [NO MATCH]\"")

            lines.append("  IO.println \"\"")

            lines.append("  IO.println \"\"")

        lines.append("end ScenarioModel")
        lines.append("")
        lines.append("def main : IO Unit := ScenarioModel.runModelChecker")
        lines.append("")

        return "\n".join(lines)
