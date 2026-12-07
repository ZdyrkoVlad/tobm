#!/usr/bin/env python3
"""
SimGenPipePreparation/run_simgen_pipeline.py

Unified CLI runner for the parametric accident and rule-violation pipeline.
Supports generating single scenarios or the full 27-scenario matrix (9 archetypes x 3 modes),
rendering visual outputs (PNG frames, animated GIF, overview collage), and optionally
verifying temporal rules formally in Lean 4 via `--verify-lean`.
"""

import argparse
import logging
import os
import sys
from pathlib import Path
from typing import Any, Dict, List

# Self-healing Python environment bootstrap:
try:
    import pyauto  # noqa: F401
except ImportError:
    conda_py = "/opt/anaconda3/bin/python3"
    if os.path.exists(conda_py) and sys.executable != conda_py:
        os.execv(conda_py, [conda_py] + sys.argv)
    else:
        raise

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from SimGenPipePreparation.export_visuals import export_scenario_visuals
from SimGenPipePreparation.generate_scene import update_csv_registry
from SimGenPipePreparation.parametric_scenarios import (
    ARCHETYPE_SPECS,
    BG_TRAFFIC_LEVELS,
    OUTCOME_MODES,
    generate_parametric_scenario,
    metadata_to_csv_record,
    verify_scenario_with_lean,
)

logger = logging.getLogger("run_simgen_pipeline")


def print_pipeline_summary(records: List[Dict[str, Any]], csv_path: Path, verify_lean: bool) -> None:
    """Prints a clear summary table of all generated scenarios."""
    width = 112
    print("\n" + "=" * width)
    print(f"{'PARAMETRIC SCENARIO PIPELINE SUMMARY':^{width}}")
    print("=" * width)
    print(
        f"{'Scenario Name':<36} | {'Mode':<18} | {'Viol':<5} | {'Crash':<9} | "
        f"{'MinDist':<7} | {'Frames':<6} | {'Lean Status'}"
    )
    print("-" * width)

    for rec in records:
        viol_str = "YES" if rec["has_violation"] else "NO"
        crash_str = f"YES (F{rec['accident_frame']})" if rec["has_accident"] else "NO"
        min_d = f"{rec['min_distance_m']}m" if rec.get("min_distance_m") != "" else "-"
        lean_str = str(rec.get("lean_status", "skipped"))
        print(
            f"{str(rec['scenario_name']):<36} | {str(rec['outcome_mode']):<18} | {viol_str:<5} | "
            f"{crash_str:<9} | {min_d:<7} | {str(rec['total_frames']):<6} | {lean_str}"
        )

    print("=" * width)
    n_safe = sum(1 for r in records if not r["has_violation"] and not r["has_accident"])
    n_viol_only = sum(1 for r in records if r["has_violation"] and not r["has_accident"])
    n_crash = sum(1 for r in records if r["has_accident"])
    print(
        f"Total: {len(records)} | Safe: {n_safe} | Violation (No Crash): {n_viol_only} | "
        f"Violation + Crash: {n_crash}"
    )
    if verify_lean:
        n_ver = sum(1 for r in records if r.get("lean_status") == "verified")
        print(f"Lean 4 Verification: {n_ver}/{len(records)} verified")
    print(f"CSV Registry: {csv_path}")
    print("=" * width + "\n")


def main() -> None:
    parser = argparse.ArgumentParser(
        prog="run_simgen_pipeline.py",
        description="Generate parametric safe, rule-violation, and accident scenarios with visuals and optional Lean 4 verification.",
    )
    parser.add_argument(
        "--archetype", "-a",
        choices=list(ARCHETYPE_SPECS.keys()) + ["all"],
        default="all",
        help="Scenario archetype to generate, or 'all' for all 9 archetypes.",
    )
    parser.add_argument(
        "--mode", "-m",
        choices=list(OUTCOME_MODES) + ["all"],
        default="all",
        help="Outcome mode ('safe', 'violation_no_crash', 'violation_crash', or 'all').",
    )
    parser.add_argument(
        "--name", "-n",
        type=str,
        default=None,
        help="Custom folder/scenario name (only when generating a single scenario).",
    )
    parser.add_argument(
        "--bg-traffic",
        choices=list(BG_TRAFFIC_LEVELS),
        default="low",
        help="Non-interfering background traffic density ('none', 'low', 'medium'). Default: 'low'.",
    )
    parser.add_argument(
        "--duration", "-d",
        type=float,
        default=4.0,
        help="Nominal clip duration in seconds before post-impact freeze truncation. Default: 4.0.",
    )
    parser.add_argument(
        "--hertz", "-hz",
        type=int,
        default=10,
        help="Simulation sampling frequency in Hz. Default: 10.",
    )
    parser.add_argument(
        "--speed1",
        type=float,
        default=None,
        help="Optional custom speed (m/s) for primary actor 1.",
    )
    parser.add_argument(
        "--speed2",
        type=float,
        default=None,
        help="Optional custom speed (m/s) for primary actor 2.",
    )
    parser.add_argument(
        "--no-render",
        action="store_true",
        help="Skip PNG/GIF/overview visual rendering (enabled by default).",
    )
    parser.add_argument(
        "--no-hud",
        action="store_true",
        help="Hide HUD title bar and status badge when rendering visuals.",
    )
    parser.add_argument(
        "--dpi",
        type=int,
        default=150,
        help="Image DPI when rendering visuals. Default: 150.",
    )
    parser.add_argument(
        "--verify-lean",
        action="store_true",
        help="Run formal Lean 4 temporal verification (`Lean_reasoner`) on generated .kbs traces (off by default).",
    )
    parser.add_argument(
        "--lean-verbose",
        action="store_true",
        help="Print detailed per-candidate Lean 4 output when --verify-lean is enabled.",
    )
    parser.add_argument(
        "--output-dir", "-o",
        type=str,
        default=str(PROJECT_ROOT / "SimGenPipePreparation" / "scenes"),
        help="Output base directory for generated scenario folders.",
    )
    parser.add_argument(
        "--csv-file",
        type=str,
        default=None,
        help="Path to central CSV registry (defaults to <output-dir>/scenarios_summary.csv).",
    )

    args = parser.parse_args()
    logging.basicConfig(level=logging.WARNING, format="%(asctime)s %(levelname)s: %(message)s")

    archetypes = list(ARCHETYPE_SPECS.keys()) if args.archetype == "all" else [args.archetype]
    modes = list(OUTCOME_MODES) if args.mode == "all" else [args.mode]

    out_base = Path(args.output_dir).resolve()
    out_base.mkdir(parents=True, exist_ok=True)
    csv_path = Path(args.csv_file).resolve() if args.csv_file else (out_base / "scenarios_summary.csv")

    single_run = len(archetypes) == 1 and len(modes) == 1
    total_jobs = len(archetypes) * len(modes)
    records: List[Dict[str, Any]] = []

    job_idx = 0
    for arch in archetypes:
        for mode in modes:
            job_idx += 1
            sc_name = args.name if (single_run and args.name) else f"{arch}_{mode}"
            sc_dir = out_base / sc_name
            print(f"[{job_idx}/{total_jobs}] Generating {sc_name} (bg={args.bg_traffic}, verify_lean={args.verify_lean})...")

            meta = generate_parametric_scenario(
                archetype=arch,
                mode=mode,
                name=sc_name,
                output_scenario_dir=sc_dir,
                duration=args.duration,
                hertz=args.hertz,
                bg_traffic=args.bg_traffic,
                speed1=args.speed1,
                speed2=args.speed2,
            )

            if args.verify_lean:
                print(f"    • Running Lean 4 formal rule verification on {sc_name}.kbs ...")
                meta = verify_scenario_with_lean(sc_dir, meta, verbose=args.lean_verbose)
                print(f"    • Lean 4 status: {meta['lean_status']} (matched={meta['lean_satisfied_rules']})")

            rec = metadata_to_csv_record(meta)
            update_csv_registry(csv_path, rec)
            records.append(rec)

            if not args.no_render:
                kbs_file = sc_dir / f"{sc_name}.kbs"
                export_scenario_visuals(
                    kbs_path=kbs_file,
                    output_dir=sc_dir / "visuals",
                    hertz=args.hertz,
                    fps=args.hertz,
                    dpi=args.dpi,
                    create_gif=True,
                    create_overview=True,
                    show_hud=not args.no_hud,
                )

    print_pipeline_summary(records, csv_path, verify_lean=args.verify_lean)


if __name__ == "__main__":
    main()
