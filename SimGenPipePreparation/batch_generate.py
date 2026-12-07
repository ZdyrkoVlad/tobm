#!/usr/bin/env python3
"""
SimGenPipePreparation/batch_generate.py

Batch generation tool for creating a diverse dataset of traffic scenarios.
Systematically varies scenario archetypes, velocities, participant densities,
traffic light conditions, and random seeds.

Optionally renders visual frames, animated GIFs, and overview collages.
Maintains and updates the centralized registry:
`SimGenPipePreparation/scenes/scenarios_summary.csv`.
"""

import os
import sys
from pathlib import Path

# Self-healing Python environment bootstrap:
# If current interpreter cannot import pyauto, automatically switch to Anaconda Python where packages are installed.
try:
    import pyauto
    from pyauto import auto
except ImportError:
    conda_py = "/opt/anaconda3/bin/python3"
    if os.path.exists(conda_py) and sys.executable != conda_py:
        os.execv(conda_py, [conda_py] + sys.argv)
    else:
        sys.stderr.write(
            "\n[ERROR] Failed to import 'pyauto'.\n"
            "This usually happens because the Conda environment is not activated in your terminal.\n"
            f"Current Python interpreter: {sys.executable}\n\n"
            "Please activate the Conda environment:\n"
            "    conda activate base\n"
            "    python3 " + " ".join(sys.argv) + "\n\n"
            "Or run directly with Anaconda Python:\n"
            "    /opt/anaconda3/bin/python3 " + " ".join(sys.argv) + "\n\n"
        )
        sys.exit(1)

import argparse
import logging
from typing import List, Dict, Any

# Ensure project root is in sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from SimGenPipePreparation.generate_scene import (
    run_deterministic_generation,
    run_tobm_generation,
    update_csv_registry,
    CSV_COLUMNS
)
from SimGenPipePreparation.parametric_scenarios import (
    ARCHETYPE_SPECS,
    OUTCOME_MODES,
    BG_TRAFFIC_LEVELS,
    generate_parametric_scenario,
    verify_scenario_with_lean,
    metadata_to_csv_record,
)
from SimGenPipePreparation.export_visuals import export_scenario_visuals

logger = logging.getLogger("batch_generate")

# Predefined diverse scenario matrix
SCENARIO_MATRIX = [
    # 1. Vulnerable Road User (VRU) Collisions - Euro NCAP CPNA / CPFA
    {
        "name": "batch_pedestrian_standard",
        "type": "pedestrian",
        "duration": 2.0,
        "hertz": 10,
        "speed1": 12.0,  # Car speed (m/s)
        "speed2": 2.0,   # Pedestrian speed (m/s)
        "description": "Standard vehicle-to-pedestrian crossing conflict (Euro NCAP CPNA)"
    },
    {
        "name": "batch_pedestrian_high_speed",
        "type": "pedestrian",
        "duration": 1.5,
        "hertz": 10,
        "speed1": 16.0,  # Fast vehicle
        "speed2": 2.5,   # Running pedestrian
        "description": "High-speed vehicle collision with running pedestrian"
    },
    # 2. Intersection Crossing Collisions - NHTSA TYP-30 Angle (T-bone)
    {
        "name": "batch_tbone_perpendicular_balanced",
        "type": "t_bone",
        "duration": 2.0,
        "hertz": 10,
        "speed1": 10.0,
        "speed2": 10.0,
        "description": "Perpendicular intersection collision with balanced speeds (10 m/s each)"
    },
    {
        "name": "batch_tbone_perpendicular_unbalanced",
        "type": "t_bone",
        "duration": 2.0,
        "hertz": 10,
        "speed1": 14.0,  # Fast Eastbound
        "speed2": 7.0,   # Slower Northbound
        "description": "Perpendicular collision: fast vehicle striking slower crossing vehicle"
    },
    # 3. Frontal Impact - NHTSA TYP-01 Head-On
    {
        "name": "batch_head_on_moderate",
        "type": "head_on",
        "duration": 2.0,
        "hertz": 10,
        "speed1": 10.0,
        "speed2": 10.0,
        "description": "Head-on two-vehicle collision on two-lane undivided road"
    },
    # 4. Rear-End Collisions - Euro NCAP CCRm / CCRs
    {
        "name": "batch_rear_end_tailgating",
        "type": "rear_end",
        "duration": 2.0,
        "hertz": 10,
        "speed1": 3.0,   # Lead vehicle slow
        "speed2": 15.0,  # Rear vehicle fast
        "description": "High delta-v rear impact into slow vehicle"
    },
    {
        "name": "batch_rear_end_sudden_brake",
        "type": "rear_end",
        "duration": 2.0,
        "hertz": 10,
        "speed1": 1.0,   # Lead vehicle near standstill
        "speed2": 12.0,  # Rear vehicle approaching
        "description": "Rear impact into stopped/decelerating lead vehicle"
    },
    # 5. Stochastic Benchmarks - TOBM T-Crossing (Pedestrians, Cyclists, Parking)
    {
        "name": "batch_tobm_tcrossing_safe_s0",
        "type": "tobm_t",
        "duration": 3.0,
        "hertz": 10,
        "scaling": 1,
        "seed": 0,
        "accidents": False,
        "description": "Stochastic 3-way intersection with cyclists and crosswalk (Accident-free, Seed 0)"
    },
    {
        "name": "batch_tobm_tcrossing_accident_s1",
        "type": "tobm_t",
        "duration": 3.0,
        "hertz": 10,
        "scaling": 1,
        "seed": 1,
        "accidents": True,
        "description": "Stochastic 3-way intersection with VRU yielding conflict (Accident enabled, Seed 1)"
    },
    # 6. Stochastic Benchmarks - TOBM X-Crossing (4-way, Dysfunctional Lights)
    {
        "name": "batch_tobm_xcrossing_safe_s0",
        "type": "tobm_x",
        "duration": 3.0,
        "hertz": 10,
        "scaling": 1,
        "seed": 0,
        "accidents": False,
        "description": "Stochastic 4-way intersection with broken lights (Accident-free, Seed 0)"
    },
    {
        "name": "batch_tobm_xcrossing_accident_s2",
        "type": "tobm_x",
        "duration": 3.0,
        "hertz": 10,
        "scaling": 1,
        "seed": 2,
        "accidents": True,
        "description": "Stochastic 4-way intersection conflict under broken lights (Accident enabled, Seed 2)"
    }
]


def build_parametric_matrix(archetypes: List[str] = None, bg_traffic: str = "low") -> List[Dict[str, Any]]:
    """Builds the 9 x 3 parametric scenario matrix (27 scenarios by default)."""
    archs = archetypes or list(ARCHETYPE_SPECS.keys())
    matrix: List[Dict[str, Any]] = []
    for arch in archs:
        spec = ARCHETYPE_SPECS[arch]
        for mode in OUTCOME_MODES:
            matrix.append({
                "name": f"{arch}_{mode}",
                "type": arch,
                "mode": mode,
                "bg_traffic": bg_traffic,
                "duration": 4.0,
                "hertz": 10,
                "description": f"{spec['description']} [mode={mode}]",
            })
    return matrix


def generate_batch(scenarios: List[Dict[str, Any]],
                   output_base_dir: Path,
                   csv_path: Path,
                   render_visuals: bool = True,
                   dpi: int = 150,
                   show_hud: bool = True,
                   verify_lean: bool = False) -> List[Dict[str, Any]]:
    """
    Executes batch generation across all scenarios in the provided list.
    """
    output_base_dir.mkdir(parents=True, exist_ok=True)
    results = []

    print("\n" + "=" * 70)
    print(f"[*] STARTING BATCH SCENARIO GENERATION")
    print(f"[*] Total scenarios in queue: {len(scenarios)}")
    print(f"[*] Target Directory:        {output_base_dir}")
    print(f"[*] Central Registry CSV:    {csv_path}")
    print(f"[*] Render Visuals:          {'ENABLED' if render_visuals else 'DISABLED'}")
    print(f"[*] Lean 4 Verification:     {'ENABLED' if verify_lean else 'SKIPPED'}")
    print("=" * 70 + "\n")

    for idx, sc_cfg in enumerate(scenarios, 1):
        sc_name = sc_cfg["name"]
        sc_type = sc_cfg["type"]
        duration = sc_cfg.get("duration", 4.0 if sc_type in ARCHETYPE_SPECS else 2.0)
        hertz = sc_cfg.get("hertz", 10)
        scenario_dir = output_base_dir / sc_name
        scenario_dir.mkdir(parents=True, exist_ok=True)

        print(f"[{idx}/{len(scenarios)}] Processing: {sc_name} (Type: {sc_type})")
        print(f"    • Description: {sc_cfg.get('description', '')}")

        try:
            if sc_type in ARCHETYPE_SPECS:
                meta = generate_parametric_scenario(
                    archetype=sc_type,
                    mode=sc_cfg.get("mode", "violation_crash"),
                    name=sc_name,
                    output_scenario_dir=scenario_dir,
                    duration=duration,
                    hertz=hertz,
                    bg_traffic=sc_cfg.get("bg_traffic", "low"),
                    speed1=sc_cfg.get("speed1"),
                    speed2=sc_cfg.get("speed2"),
                )
                if verify_lean:
                    print(f"    • Verifying with Lean 4...")
                    meta = verify_scenario_with_lean(scenario_dir, meta)
                record = metadata_to_csv_record(meta)
            elif sc_type.startswith("tobm_"):
                scaling = sc_cfg.get("scaling", 1)
                seed = sc_cfg.get("seed", 0)
                accidents = sc_cfg.get("accidents", False)
                record = run_tobm_generation(
                    scenario_type=sc_type,
                    name=sc_name,
                    duration=duration,
                    hertz=hertz,
                    scaling=scaling,
                    seed=seed,
                    accidents=accidents,
                    output_scenario_dir=scenario_dir
                )
            else:
                speed1 = sc_cfg.get("speed1")
                speed2 = sc_cfg.get("speed2")
                record = run_deterministic_generation(
                    scenario_type=sc_type,
                    name=sc_name,
                    duration=duration,
                    hertz=hertz,
                    output_scenario_dir=scenario_dir,
                    speed1=speed1,
                    speed2=speed2,
                    stop_at_accident=True
                )

            # Update CSV registry
            update_csv_registry(csv_path, record)

            # Render Visuals if requested
            if render_visuals:
                kbs_path = scenario_dir / f"{sc_name}.kbs"
                if kbs_path.exists():
                    print(f"    • Rendering visuals (PNG frames, GIF, overview)...")
                    export_scenario_visuals(
                        kbs_path=kbs_path,
                        output_dir=scenario_dir / "visuals",
                        hertz=hertz,
                        fps=hertz,
                        dpi=dpi,
                        create_gif=True,
                        create_overview=True,
                        show_hud=show_hud,
                    )

            results.append(record)
            print(f"    [✓] Completed: {sc_name} | Frames: {record['total_frames']} | Collision: {'YES' if record['has_accident'] else 'NO'}\n")

        except Exception as e:
            logger.error(f"Failed to generate {sc_name}: {e}", exc_info=True)
            print(f"    [X] ERROR generating {sc_name}: {e}\n")

    return results


def print_batch_summary(results: List[Dict[str, Any]], csv_path: Path):
    """
    Prints a formatted summary table of all generated scenarios.
    """
    print("\n" + "=" * 90)
    print(f"{'BATCH GENERATION SUMMARY TABLE':^90}")
    print("=" * 90)
    print(f"{'Scenario Name':<34} | {'Type':<12} | {'Roads':<5} | {'Veh':<4} | {'Ped':<4} | {'Accident':<8} | {'Frames'}")
    print("-" * 90)

    accidents_count = 0
    safe_count = 0

    for r in results:
        is_acc = r["has_accident"]
        if is_acc:
            accidents_count += 1
            acc_str = f"💥 YES (F{r['accident_frame']})"
        else:
            safe_count += 1
            acc_str = "🟢 NO"

        print(f"{r['scenario_name']:<34} | {r['intersection_type']:<12} | {r['num_roads']:<5} | "
              f"{r['num_vehicles']:<4} | {r['num_pedestrians']:<4} | {acc_str:<12} | {r['total_frames']}")

    print("=" * 90)
    print(f"Total Generated: {len(results)} | Collisions/Accidents: {accidents_count} | Safe Scenarios: {safe_count}")
    print(f"Registry Updated: {csv_path}")
    print("=" * 90 + "\n")


def main():
    parser = argparse.ArgumentParser(
        prog="batch_generate.py",
        description="Batch generate diverse traffic scenarios and catalog results into CSV registry."
    )
    parser.add_argument(
        "--preset",
        choices=["parametric", "parametric_fast", "all", "deterministic", "tobm", "fast"],
        default="parametric",
        help="Preset scenario matrix: 'parametric' (all 27 = 9x3 scenarios), 'parametric_fast' (9 scenarios), 'all' (legacy 11), 'deterministic', 'tobm', 'fast'."
    )
    parser.add_argument(
        "--bg-traffic",
        choices=list(BG_TRAFFIC_LEVELS),
        default="low",
        help="Background traffic level for parametric scenarios ('none', 'low', 'medium'). Default: 'low'."
    )
    parser.add_argument(
        "--limit", "-l",
        type=int,
        default=None,
        help="Limit number of scenarios to generate."
    )
    parser.add_argument(
        "--render", "-r",
        action="store_true",
        help="Automatically render PNG frames, animated GIF, and overview collage for each scenario."
    )
    parser.add_argument(
        "--no-hud",
        action="store_true",
        help="Hide top title bar and status badge when rendering visuals."
    )
    parser.add_argument(
        "--verify-lean",
        action="store_true",
        help="Run formal Lean 4 temporal verification (`Lean_reasoner`) on parametric scenarios."
    )
    parser.add_argument(
        "--dpi",
        type=int,
        default=150,
        help="DPI resolution for rendered frames (default: 150)."
    )
    parser.add_argument(
        "--output-dir", "-o",
        type=str,
        default=str(PROJECT_ROOT / "SimGenPipePreparation" / "scenes"),
        help="Destination directory for scenes."
    )
    parser.add_argument(
        "--csv-file",
        type=str,
        default=None,
        help="Path to centralized CSV registry (defaults to <output-dir>/scenarios_summary.csv)."
    )

    args = parser.parse_args()
    logging.basicConfig(level=logging.WARNING, format="%(asctime)s %(levelname)s: %(message)s")

    # Filter preset
    if args.preset == "parametric":
        scenarios = build_parametric_matrix(bg_traffic=args.bg_traffic)
    elif args.preset == "parametric_fast":
        scenarios = build_parametric_matrix(
            archetypes=["red_light", "pedestrian_crosswalk", "no_turn_signal"],
            bg_traffic=args.bg_traffic,
        )
    elif args.preset == "deterministic":
        scenarios = [s for s in SCENARIO_MATRIX if not s["type"].startswith("tobm_")]
    elif args.preset == "tobm":
        scenarios = [s for s in SCENARIO_MATRIX if s["type"].startswith("tobm_")]
    elif args.preset == "fast":
        scenarios = [
            SCENARIO_MATRIX[0],
            SCENARIO_MATRIX[2],
            SCENARIO_MATRIX[5],
            SCENARIO_MATRIX[7],
        ]
    else:
        scenarios = SCENARIO_MATRIX

    if args.limit:
        scenarios = scenarios[:args.limit]

    out_base_dir = Path(args.output_dir).resolve()
    csv_file = Path(args.csv_file).resolve() if args.csv_file else out_base_dir / "scenarios_summary.csv"

    results = generate_batch(
        scenarios=scenarios,
        output_base_dir=out_base_dir,
        csv_path=csv_file,
        render_visuals=args.render,
        dpi=args.dpi,
        show_hud=not args.no_hud,
        verify_lean=args.verify_lean,
    )

    print_batch_summary(results, csv_file)


if __name__ == "__main__":
    main()
