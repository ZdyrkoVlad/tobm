"""
verify.py - Lean 4 Verification Runner.

Executes Lean 4 to typecheck and verify theorems in generated .lean files.
Supports direct CLI execution (`lean <file>`) and optional LeanInteract integration.
"""

from __future__ import annotations
import subprocess
import time
import os
import re
from dataclasses import dataclass, field
from typing import List, Dict, Optional, Any
from pathlib import Path


@dataclass
class VerificationResult:
    success: bool
    returncode: int
    stdout: str
    stderr: str
    proved_theorems: List[str] = field(default_factory=list)
    errors: List[str] = field(default_factory=list)
    duration_sec: float = 0.0

    def summary(self) -> Dict[str, Any]:
        return {
            "success": self.success,
            "returncode": self.returncode,
            "theorems_proved": len(self.proved_theorems),
            "errors_count": len(self.errors),
            "duration_sec": round(self.duration_sec, 3),
        }


class LeanVerifier:
    """Verifies Lean 4 files using local Lean 4 installation or LeanInteract."""

    def __init__(self, lean_bin: Optional[str] = None):
        # Look for lean executable
        self.lean_bin = lean_bin or self._find_lean()

    def _find_lean(self) -> str:
        candidates = [
            os.path.expanduser("~/.elan/bin/lean"),
            "/usr/local/bin/lean",
            "/opt/homebrew/bin/lean",
            "lean"
        ]
        for c in candidates:
            if os.path.exists(c):
                return c
        return "lean"

    def _get_env(self) -> Dict[str, str]:
        env = dict(os.environ)
        lake_lib = Path(__file__).parent / ".lake" / "build" / "lib" / "lean"
        if lake_lib.exists():
            existing = env.get("LEAN_PATH", "")
            env["LEAN_PATH"] = f"{lake_lib}:{existing}" if existing else str(lake_lib)
        return env

    def verify_file(self, lean_file_path: str, timeout: int = 60) -> VerificationResult:
        """Runs the Lean 4 compiler on the given file."""
        if not os.path.exists(lean_file_path):
            return VerificationResult(
                success=False,
                returncode=-1,
                stdout="",
                stderr=f"File not found: {lean_file_path}",
                errors=[f"File not found: {lean_file_path}"]
            )

        # Detect proved theorems from file content
        theorems_in_file = []
        try:
            with open(lean_file_path, "r", encoding="utf-8") as f:
                content = f.read()
                theorems_in_file = re.findall(r"theorem\s+([a-zA-Z0-9_']+)", content)
        except Exception:
            pass

        start_time = time.time()
        try:
            cmd = [self.lean_bin, lean_file_path]
            proc = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                env=self._get_env(),
                timeout=timeout
            )
            elapsed = time.time() - start_time

            errors = []
            if proc.stderr:
                for line in proc.stderr.strip().split("\n"):
                    if "error:" in line.lower():
                        errors.append(line)
            if proc.stdout:
                for line in proc.stdout.strip().split("\n"):
                    if "error:" in line.lower():
                        errors.append(line)

            success = (proc.returncode == 0 and len(errors) == 0)
            proved = theorems_in_file if success else []

            return VerificationResult(
                success=success,
                returncode=proc.returncode,
                stdout=proc.stdout,
                stderr=proc.stderr,
                proved_theorems=proved,
                errors=errors,
                duration_sec=elapsed
            )

        except subprocess.TimeoutExpired:
            return VerificationResult(
                success=False,
                returncode=-1,
                stdout="",
                stderr="Timeout expired during Lean 4 verification",
                errors=["Timeout expired (tactic or proof search hung)"],
                duration_sec=time.time() - start_time
            )
        except Exception as e:
            return VerificationResult(
                success=False,
                returncode=-1,
                stdout="",
                stderr=str(e),
                errors=[str(e)],
                duration_sec=time.time() - start_time
            )

    def verify_code(self, lean_code: str, temp_file_path: str = "/tmp/ontology_verify.lean",
                    timeout: int = 60) -> VerificationResult:
        """Writes code to a temp file and verifies it."""
        try:
            with open(temp_file_path, "w", encoding="utf-8") as f:
                f.write(lean_code)
            return self.verify_file(temp_file_path, timeout=timeout)
        finally:
            if os.path.exists(temp_file_path):
                try:
                    os.remove(temp_file_path)
                except OSError:
                    pass

    def verify_temporal_file(self, lean_file_path: str, timeout: int = 60) -> TemporalVerificationResult:
        """
        Verifies both formal theorems (lean) and model checking output (lean --run).
        """
        start_time = time.time()
        # 1. Verify theorems with lean
        base_res = self.verify_file(lean_file_path, timeout=timeout)
        if not base_res.success:
            return TemporalVerificationResult(
                success=False,
                theorems_proved=[],
                query_matches={},
                stdout=base_res.stdout,
                stderr=base_res.stderr,
                errors=base_res.errors,
                duration_sec=base_res.duration_sec
            )

        # 2. Run model checking execution with lean --run
        try:
            cmd = [self.lean_bin, "--run", lean_file_path]
            proc = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                env=self._get_env(),
                timeout=timeout
            )
            elapsed = time.time() - start_time

            errors = []
            if proc.stderr:
                for line in proc.stderr.strip().split("\n"):
                    if "error:" in line.lower():
                        errors.append(line)

            # Parse query matches
            query_matches: Dict[str, List[Dict[str, str]]] = {}
            current_query = None

            for line in proc.stdout.splitlines():
                line = line.strip()
                m_q = re.match(r"Checking Query:\s+([^\s(]+)", line)
                if m_q:
                    current_query = m_q.group(1)
                    query_matches[current_query] = []
                elif current_query and line.startswith("[MATCH]"):
                    match_str = line[len("[MATCH]"):].strip()
                    # format: ?x=val1, ?v=val2
                    var_dict = {}
                    for part in match_str.split(","):
                        part = part.strip()
                        if "=" in part:
                            k, v = part.split("=", 1)
                            var_dict[k.strip()] = v.strip()
                    if var_dict:
                        query_matches[current_query].append(var_dict)

            return TemporalVerificationResult(
                success=(proc.returncode == 0 and len(errors) == 0),
                theorems_proved=base_res.proved_theorems,
                query_matches=query_matches,
                stdout=proc.stdout,
                stderr=proc.stderr,
                errors=errors,
                duration_sec=elapsed
            )
        except Exception as e:
            return TemporalVerificationResult(
                success=False,
                theorems_proved=base_res.proved_theorems,
                query_matches={},
                stdout=base_res.stdout,
                stderr=str(e),
                errors=[str(e)],
                duration_sec=time.time() - start_time
            )


@dataclass
class TemporalVerificationResult:
    success: bool
    theorems_proved: List[str] = field(default_factory=list)
    query_matches: Dict[str, List[Dict[str, str]]] = field(default_factory=dict)
    stdout: str = ""
    stderr: str = ""
    errors: List[str] = field(default_factory=list)
    duration_sec: float = 0.0

    def summary(self) -> Dict[str, Any]:
        return {
            "success": self.success,
            "theorems_proved": len(self.theorems_proved),
            "queries_evaluated": len(self.query_matches),
            "satisfied_queries": [q for q, matches in self.query_matches.items() if len(matches) > 0],
            "query_matches": self.query_matches,
            "errors_count": len(self.errors),
            "duration_sec": round(self.duration_sec, 3),
        }

