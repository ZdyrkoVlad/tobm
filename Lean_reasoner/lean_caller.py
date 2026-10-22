"""
lean_caller.py — Generate minimal Lean 4 files and invoke Lean as a reasoning oracle.

Core of the hybrid Python↔Lean approach:
- Generates tiny .lean files with only 2-5 individuals (NOT the full ABox)
- Imports pre-compiled TrafficTBox + TrafficRules libraries
- Calls `lean --run` and parses the result
"""

from __future__ import annotations
import os
import re
import subprocess
import tempfile
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Set, Tuple, Optional, Any

from Lean_connection.owl_parser import sanitize_lean_name
from Lean_reasoner.abox_extractor import ScenarioData, FrameData


# =====================================================================
# 1. Result Data Classes
# =====================================================================

@dataclass
class LeanCallResult:
    """Result of a single Lean invocation."""
    satisfied: bool
    rule_name: str
    individuals: List[str]
    lean_output: str = ""
    lean_stderr: str = ""
    duration_sec: float = 0.0
    error: Optional[str] = None


@dataclass
class RuleMatch:
    """A satisfied rule match with bound individuals."""
    rule_name: str
    bindings: Dict[str, str]  # param_name → individual_name
    satisfied: bool = True


# =====================================================================
# 2. Lean Caller
# =====================================================================

# Rule name → (lean function name, parameter names)
RULE_FUNCTIONS: Dict[str, Tuple[str, List[str]]] = {
    "01_intersecting_vru": ("rule_intersecting_vru", ["x", "v"]),
    "02_passing_parking_vehicles": ("rule_passing_parking_vehicles", ["x", "y"]),
    "03_right_turn": ("rule_right_turn", ["x", "l2"]),
    "04_lane_change_no_signal": ("rule_lane_change_no_signal", ["x", "l1", "l2"]),
}


class LeanCaller:
    """Generates minimal Lean 4 files and invokes Lean for reasoning."""

    def __init__(self, lean_reasoner_dir: Optional[str] = None,
                 lean_bin: Optional[str] = None,
                 timeout: int = 30):
        self.lean_reasoner_dir = lean_reasoner_dir or self._find_reasoner_dir()
        self.lean_bin = lean_bin or self._find_lean()
        self.timeout = timeout
        self._ensure_built()

    def _find_reasoner_dir(self) -> str:
        """Find the Lean_reasoner directory."""
        candidates = [
            os.path.join(os.path.dirname(__file__)),
            os.path.join(os.path.dirname(__file__), "..", "Lean_reasoner"),
        ]
        for c in candidates:
            c = os.path.abspath(c)
            if os.path.exists(os.path.join(c, "lakefile.lean")):
                return c
        return os.path.dirname(__file__)

    def _find_lean(self) -> str:
        """Find the lean executable."""
        candidates = [
            os.path.expanduser("~/.elan/bin/lean"),
            "/usr/local/bin/lean",
            "/opt/homebrew/bin/lean",
            "lean",
        ]
        for c in candidates:
            if os.path.exists(c):
                return c
        return "lean"

    def _ensure_built(self):
        """Ensure the Lean library is built via Lake."""
        lake_lib = Path(self.lean_reasoner_dir) / ".lake" / "build" / "lib"
        if not lake_lib.exists():
            lake_bin = os.path.join(os.path.dirname(self.lean_bin), "lake")
            if not os.path.exists(lake_bin):
                lake_bin = "lake"
            try:
                subprocess.run(
                    [lake_bin, "build"],
                    cwd=self.lean_reasoner_dir,
                    capture_output=True,
                    text=True,
                    timeout=120,
                )
            except Exception as e:
                print(f"[WARN] Could not build Lean library: {e}")

    def _get_lean_path(self) -> str:
        """Get LEAN_PATH pointing to the built library."""
        lake_lib = Path(self.lean_reasoner_dir) / ".lake" / "build" / "lib" / "lean"
        return str(lake_lib)

    def _get_env(self) -> Dict[str, str]:
        """Build environment with LEAN_PATH set."""
        env = dict(os.environ)
        lean_path = self._get_lean_path()
        existing = env.get("LEAN_PATH", "")
        env["LEAN_PATH"] = f"{lean_path}:{existing}" if existing else lean_path
        # Ensure lean is in PATH
        elan_bin = os.path.expanduser("~/.elan/bin")
        if elan_bin not in env.get("PATH", ""):
            env["PATH"] = f"{elan_bin}:{env.get('PATH', '')}"
        return env

    # =================================================================
    # 3. Minimal Lean File Generation
    # =================================================================

    def generate_minimal_lean(
        self,
        scenario: ScenarioData,
        rule_name: str,
        candidate_inds: List[str],
    ) -> str:
        """
        Generate a minimal Lean 4 file for evaluating ONE rule with
        ONE set of candidate individuals.

        The generated file contains:
        - Import of TrafficTBox + TrafficRules
        - Minimal Ind inductive type (only candidate + related individuals)
        - has_type / has_rel only for these individuals
        - A single #eval or main that prints SATISFIED/NOT_SATISFIED
        """
        # Determine the rule function and param names
        rule_key = None
        for key in RULE_FUNCTIONS:
            if key in rule_name:
                rule_key = key
                break
        if rule_key is None:
            return f'-- Unknown rule: {rule_name}\ndef main : IO Unit := IO.println "ERROR: Unknown rule"'

        func_name, param_names = RULE_FUNCTIONS[rule_key]

        # Collect all individuals that appear in the scenario data for these candidates
        # This includes related individuals (for existential quantifiers)
        relevant_inds = set(candidate_inds)
        for frame in scenario.frames:
            for subj, prop, obj in frame.relations:
                if subj in relevant_inds or obj in relevant_inds:
                    relevant_inds.add(subj)
                    relevant_inds.add(obj)
            for ind in frame.types:
                if ind in relevant_inds:
                    pass  # already included
                # Include individuals that share relations with candidates
        for frame in scenario.frames:
            for ind in list(frame.types.keys()):
                if ind in candidate_inds:
                    relevant_inds.add(ind)

        # Filter out geometry-only individuals
        relevant_inds = {i for i in relevant_inds
                        if not re.match(r"^geometry\d*$", i.lower())}
        relevant_inds_sorted = sorted(relevant_inds)

        # Build Lean name mapping
        ind_map: Dict[str, str] = {}
        used_names: Set[str] = set()
        for raw in relevant_inds_sorted:
            clean = sanitize_lean_name(raw)
            base = clean
            cnt = 1
            while clean in used_names:
                clean = f"{base}_{cnt}"
                cnt += 1
            used_names.add(clean)
            ind_map[raw] = clean

        # T value
        T_val = max(0, scenario.total_steps - 1)

        lines: List[str] = []

        # Header
        lines.append("import TrafficTBox")
        lines.append("import TrafficRules")
        lines.append("")
        lines.append("set_option maxHeartbeats 800000")
        lines.append("")

        # Inductive type for individuals
        lines.append("inductive Ind")
        for raw in relevant_inds_sorted:
            lines.append(f"  | {ind_map[raw]}")
        lines.append("  deriving DecidableEq, Repr, Inhabited")
        lines.append("")

        # Build TrafficModel
        lines.append("def scenario : TrafficModel Ind where")
        lines.append(f"  T := {T_val}")
        lines.append("  all_individuals := [")
        for raw in relevant_inds_sorted:
            lines.append(f"    Ind.{ind_map[raw]},")
        lines.append("  ]")

        # has_type (direct types only — TBOX handles inheritance)
        lines.append("  has_type c i t := match c, i, t with")
        type_entries: Set[Tuple[str, str, int]] = set()
        for t_idx, frame in enumerate(scenario.frames):
            for raw in relevant_inds_sorted:
                if raw in frame.types:
                    for type_name in frame.types[raw]:
                        if raw in ind_map:
                            type_entries.add((type_name, ind_map[raw], t_idx))

        for type_name, ind_clean, t_idx in sorted(type_entries):
            lines.append(f'    | "{type_name}", Ind.{ind_clean}, {t_idx} => true')
        lines.append("    | _, _, _ => false")

        # has_rel
        lines.append("  has_rel rel s o t := match rel, s, o, t with")
        rel_entries: Set[Tuple[str, str, str, int]] = set()
        for t_idx, frame in enumerate(scenario.frames):
            for subj, prop, obj in frame.relations:
                if subj in ind_map and obj in ind_map:
                    rel_entries.add((prop, ind_map[subj], ind_map[obj], t_idx))

        for prop, s_clean, o_clean, t_idx in sorted(rel_entries):
            lines.append(f'    | "{prop}", Ind.{s_clean}, Ind.{o_clean}, {t_idx} => true')
        lines.append("    | _, _, _, _ => false")
        lines.append("")

        # Main: evaluate the rule
        param_lean_names = [ind_map[c] for c in candidate_inds]
        param_args = " ".join(f"Ind.{n}" for n in param_lean_names)

        lines.append("def main : IO Unit := do")
        lines.append(f"  let result := {func_name} scenario {param_args}")
        lines.append('  IO.println (if result then "SATISFIED" else "NOT_SATISFIED")')
        lines.append("")

        return "\n".join(lines)

    # =================================================================
    # 4. Lean Invocation
    # =================================================================

    def call_lean(self, lean_code: str) -> LeanCallResult:
        """
        Write Lean code to a temp file, run `lean --run`, and parse result.
        """
        # Write to temp file in the Lean_reasoner directory (for imports to work)
        tmp_dir = os.path.join(self.lean_reasoner_dir, ".tmp_eval")
        os.makedirs(tmp_dir, exist_ok=True)

        # Use a unique filename
        tmp_file = os.path.join(tmp_dir, f"eval_{os.getpid()}_{id(lean_code) % 100000}.lean")

        try:
            with open(tmp_file, "w", encoding="utf-8") as f:
                f.write(lean_code)

            start = time.time()
            proc = subprocess.run(
                [self.lean_bin, "--run", tmp_file],
                capture_output=True,
                text=True,
                env=self._get_env(),
                timeout=self.timeout,
            )
            elapsed = time.time() - start

            output = proc.stdout.strip()
            stderr = proc.stderr.strip()

            if proc.returncode != 0:
                return LeanCallResult(
                    satisfied=False,
                    rule_name="",
                    individuals=[],
                    lean_output=output,
                    lean_stderr=stderr,
                    duration_sec=elapsed,
                    error=f"Lean returned exit code {proc.returncode}: {stderr[:500]}",
                )

            satisfied = "SATISFIED" in output and "NOT_SATISFIED" not in output

            return LeanCallResult(
                satisfied=satisfied,
                rule_name="",
                individuals=[],
                lean_output=output,
                lean_stderr=stderr,
                duration_sec=elapsed,
            )

        except subprocess.TimeoutExpired:
            return LeanCallResult(
                satisfied=False,
                rule_name="",
                individuals=[],
                duration_sec=self.timeout,
                error=f"Lean timed out after {self.timeout}s",
            )
        except Exception as e:
            return LeanCallResult(
                satisfied=False,
                rule_name="",
                individuals=[],
                error=str(e),
            )
        finally:
            if os.path.exists(tmp_file):
                try:
                    os.remove(tmp_file)
                except OSError:
                    pass

    def reason_rule(
        self,
        scenario: ScenarioData,
        rule_name: str,
        candidates: List[List[str]],
        verbose: bool = False,
    ) -> List[RuleMatch]:
        """
        Evaluate a rule against all candidate individual tuples.

        For each candidate tuple, generates a minimal .lean file and invokes Lean.
        Returns list of matches (satisfied bindings).
        """
        rule_key = None
        for key in RULE_FUNCTIONS:
            if key in rule_name:
                rule_key = key
                break
        if rule_key is None:
            if verbose:
                print(f"  [SKIP] Unknown rule: {rule_name}")
            return []

        _, param_names = RULE_FUNCTIONS[rule_key]
        matches: List[RuleMatch] = []

        for i, cand in enumerate(candidates):
            if verbose:
                cand_str = ", ".join(f"{p}={c}" for p, c in zip(param_names, cand))
                print(f"  [{i+1}/{len(candidates)}] Checking: {cand_str} ... ", end="", flush=True)

            # Generate minimal Lean file
            lean_code = self.generate_minimal_lean(scenario, rule_name, cand)

            # Call Lean
            result = self.call_lean(lean_code)

            if result.error:
                if verbose:
                    print(f"ERROR: {result.error[:100]}")
                continue

            if verbose:
                status = "SATISFIED ✓" if result.satisfied else "not satisfied"
                print(f"{status} ({result.duration_sec:.2f}s)")

            if result.satisfied:
                bindings = dict(zip(param_names, cand))
                matches.append(RuleMatch(
                    rule_name=rule_name,
                    bindings=bindings,
                ))

        return matches
