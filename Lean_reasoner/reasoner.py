"""
reasoner.py — Main orchestrator for hybrid Python↔Lean ontology reasoning.

Combines:
- ABox extraction (Python parses OWL per-frame)
- Candidate filtering (Python pre-filters by TBOX types)
- Lean invocation (Lean does temporal reasoning per candidate)
- Result aggregation (Python collects and reports results)
"""

from __future__ import annotations
import json
import os
import time
from dataclasses import dataclass, field, asdict
from typing import Dict, List, Optional, Any

from Lean_reasoner.abox_extractor import (
    ABoxExtractor, ScenarioData, get_candidates
)
from Lean_reasoner.lean_caller import LeanCaller, RuleMatch


# =====================================================================
# 1. Reasoning Report
# =====================================================================

@dataclass
class QueryResult:
    """Result of evaluating one rule/query."""
    rule_name: str
    description: str
    candidates_count: int
    matches: List[Dict[str, str]] = field(default_factory=list)
    satisfied: bool = False
    duration_sec: float = 0.0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "rule_name": self.rule_name,
            "description": self.description,
            "candidates_checked": self.candidates_count,
            "satisfied": self.satisfied,
            "matches": self.matches,
            "duration_sec": round(self.duration_sec, 3),
        }


@dataclass
class ReasoningReport:
    """Complete reasoning report for a scenario."""
    scenario_path: str
    total_frames: int
    total_individuals: int
    queries_evaluated: int = 0
    satisfied_queries: List[str] = field(default_factory=list)
    query_results: List[QueryResult] = field(default_factory=list)
    total_duration_sec: float = 0.0
    errors: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "scenario_path": self.scenario_path,
            "total_frames": self.total_frames,
            "total_individuals": self.total_individuals,
            "queries_evaluated": self.queries_evaluated,
            "satisfied_queries": self.satisfied_queries,
            "query_results": [q.to_dict() for q in self.query_results],
            "total_duration_sec": round(self.total_duration_sec, 3),
            "errors": self.errors,
        }

    def to_json(self, indent: int = 2) -> str:
        return json.dumps(self.to_dict(), indent=indent, ensure_ascii=False)


# =====================================================================
# 2. Main Reasoner
# =====================================================================

class LeanReasoner:
    """
    Orchestrates hybrid Python↔Lean reasoning over temporal traffic scenarios.

    Workflow:
    1. Parse ABox from OWL files per-frame (Python)
    2. For each TCQ rule:
       a. Pre-filter candidates by TBOX types (Python)
       b. For each candidate tuple, generate minimal .lean and invoke Lean
    3. Aggregate results into a ReasoningReport
    """

    def __init__(self, lean_reasoner_dir: Optional[str] = None,
                 lean_bin: Optional[str] = None,
                 timeout: int = 30,
                 verbose: bool = True):
        self.extractor = ABoxExtractor()
        self.caller = LeanCaller(
            lean_reasoner_dir=lean_reasoner_dir,
            lean_bin=lean_bin,
            timeout=timeout,
        )
        self.verbose = verbose

    def run_reasoning(
        self,
        kbs_path: str,
        queries_dir: Optional[str] = None,
        query_files: Optional[List[str]] = None,
        max_frames: Optional[int] = None,
        output_json: Optional[str] = None,
    ) -> ReasoningReport:
        """
        Run full reasoning pipeline on a temporal scenario.

        Args:
            kbs_path: Path to .kbs file listing OWL frames.
            queries_dir: Directory containing .tcq query files.
            query_files: Individual .tcq file paths (alternative to queries_dir).
            max_frames: Limit number of frames to process.
            output_json: If set, write report to this JSON file.

        Returns:
            ReasoningReport with all results.
        """
        total_start = time.time()

        # Step 1: Extract ABox
        if self.verbose:
            print(f"[*] Loading temporal scenario (KBS): {kbs_path}")

        scenario = self.extractor.extract_scenario(kbs_path, max_frames=max_frames)

        if self.verbose:
            print(f"[+] Loaded scenario: {scenario.total_steps} frames, "
                  f"{len(scenario.all_individuals)} individuals, "
                  f"{len(scenario.all_classes)} classes")

        # Step 2: Load queries
        queries = []
        if queries_dir:
            queries = self.extractor.extract_queries_dir(queries_dir)
            if self.verbose:
                print(f"[+] Loaded {len(queries)} queries from {queries_dir}")
        if query_files:
            for qf in query_files:
                queries.append(self.extractor.extract_query(qf))

        if not queries:
            print("[!] No queries to evaluate")
            return ReasoningReport(
                scenario_path=kbs_path,
                total_frames=scenario.total_steps,
                total_individuals=len(scenario.all_individuals),
            )

        # Step 3: Evaluate each rule
        report = ReasoningReport(
            scenario_path=kbs_path,
            total_frames=scenario.total_steps,
            total_individuals=len(scenario.all_individuals),
            queries_evaluated=len(queries),
        )

        for query in queries:
            if self.verbose:
                print(f"\n{'='*60}")
                print(f"[*] Evaluating rule: {query.name}")
                print(f"    Description: {query.description}")

            rule_start = time.time()

            # Pre-filter candidates by TBOX types
            candidates = get_candidates(scenario, query.name)

            if self.verbose:
                print(f"    Candidates after TBOX filtering: {len(candidates)}")

            if not candidates:
                result = QueryResult(
                    rule_name=query.name,
                    description=query.description,
                    candidates_count=0,
                    satisfied=False,
                    duration_sec=0.0,
                )
                report.query_results.append(result)
                if self.verbose:
                    print(f"  [NO CANDIDATES] Skipping — no individuals match type requirements")
                continue

            # Invoke Lean for each candidate
            matches = self.caller.reason_rule(
                scenario=scenario,
                rule_name=query.name,
                candidates=candidates,
                verbose=self.verbose,
            )

            rule_duration = time.time() - rule_start

            result = QueryResult(
                rule_name=query.name,
                description=query.description,
                candidates_count=len(candidates),
                matches=[m.bindings for m in matches],
                satisfied=len(matches) > 0,
                duration_sec=rule_duration,
            )
            report.query_results.append(result)

            if matches:
                report.satisfied_queries.append(query.name)
                if self.verbose:
                    print(f"  [✓ SATISFIED] {len(matches)} match(es)")
                    for m in matches:
                        bindings_str = ", ".join(f"?{k}={v}" for k, v in m.bindings.items())
                        print(f"      → {bindings_str}")
            else:
                if self.verbose:
                    print(f"  [✗ NOT SATISFIED]")

        report.total_duration_sec = time.time() - total_start

        # Step 4: Output
        if self.verbose:
            print(f"\n{'='*60}")
            print(f"[+] Reasoning complete in {report.total_duration_sec:.2f}s")
            print(f"    Satisfied: {len(report.satisfied_queries)}/{len(queries)}")
            for q in report.satisfied_queries:
                print(f"      ✓ {q}")
            unsatisfied = [q.name for q in queries if q.name not in report.satisfied_queries]
            for q in unsatisfied:
                print(f"      ✗ {q}")

        if output_json:
            os.makedirs(os.path.dirname(output_json) or ".", exist_ok=True)
            with open(output_json, "w", encoding="utf-8") as f:
                f.write(report.to_json())
            if self.verbose:
                print(f"\n[✓] Report saved to: {output_json}")

        return report
