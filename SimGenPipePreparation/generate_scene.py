#!/usr/bin/env python3
"""
SimGenPipePreparation/generate_scene.py

Script for generating and cataloging traffic scenarios (including accident/critical cases)
using existing project tools (tobm, pyauto, scripts.generate_deterministic_accident).

Saves scenario files into `SimGenPipePreparation/scenes/<scenario_name>/`
and maintains a unified registry in `SimGenPipePreparation/scenes/scenarios_summary.csv`.
"""

import os
import sys
import csv
import shutil
import argparse
import logging
from datetime import datetime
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

# Add project root and scripts directory to sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = PROJECT_ROOT / "scripts"
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from pyauto.models.scenario import Scenario

# Import established archetypes from existing script
try:
    from scripts.generate_deterministic_accident import (
        setup_head_on_scenario,
        setup_rear_end_scenario,
        setup_pedestrian_scenario,
        setup_tbone_scenario,
        setup_xcrossing_scenario
    )
except ImportError:
    from generate_deterministic_accident import (
        setup_head_on_scenario,
        setup_rear_end_scenario,
        setup_pedestrian_scenario,
        setup_tbone_scenario,
        setup_xcrossing_scenario
    )

from tobm.scenarios.xcrossing import XCrossing
from tobm.scenarios.tcrossing import TCrossing
from SimGenPipePreparation.parametric_scenarios import (
    ARCHETYPE_SPECS,
    OUTCOME_MODES,
    BG_TRAFFIC_LEVELS,
    generate_parametric_scenario,
    verify_scenario_with_lean,
    metadata_to_csv_record,
)
from SimGenPipePreparation.export_visuals import export_scenario_visuals

logger = logging.getLogger("generate_scene")

CSV_COLUMNS = [
    "scenario_name",
    "archetype",
    "outcome_mode",
    "standard_designation",
    "intersection_type",
    "num_roads",
    "num_vehicles",
    "num_pedestrians",
    "num_bicycles",
    "bg_traffic",
    "has_violation",
    "violation_frames",
    "violated_rules",
    "violating_actors",
    "victim_actors",
    "has_accident",
    "accident_frame",
    "min_distance_m",
    "collision_type",
    "traffic_light_state",
    "duration_sec",
    "frequency_hz",
    "total_frames",
    "lean_status",
    "lean_satisfied_rules",
    "kbs_path",
    "created_at",
]

SCENARIO_METADATA_DEFAULTS = {
    "pedestrian": {
        "standard_designation": "EURO-NCAP: CPNA",
        "intersection_type": "straight_urban_road",
        "num_roads": 1,
        "collision_type": "car_pedestrian",
        "traffic_light_state": "none"
    },
    "t_bone": {
        "standard_designation": "NHTSA: TYP-30 Angle",
        "intersection_type": "2_road_perpendicular_crossing",
        "num_roads": 2,
        "collision_type": "t_bone_angle",
        "traffic_light_state": "none"
    },
    "head_on": {
        "standard_designation": "NHTSA: TYP-01 Frontal",
        "intersection_type": "straight_2lane_road",
        "num_roads": 1,
        "collision_type": "head_on_frontal",
        "traffic_light_state": "none"
    },
    "rear_end": {
        "standard_designation": "EURO-NCAP: CCRm",
        "intersection_type": "straight_road",
        "num_roads": 1,
        "collision_type": "rear_end",
        "traffic_light_state": "none"
    },
    "xcrossing": {
        "standard_designation": "TOBM: X-CROSS (Deterministic)",
        "intersection_type": "x-crossing",
        "num_roads": 4,
        "collision_type": "intersection_conflict",
        "traffic_light_state": "broken_light"
    },
    "tobm_x": {
        "standard_designation": "TOBM: X-CROSS (Stochastic)",
        "intersection_type": "x-crossing",
        "num_roads": 4,
        "collision_type": "urban_crossing_traffic",
        "traffic_light_state": "broken_light"
    },
    "tobm_t": {
        "standard_designation": "TOBM: T-CROSS (Stochastic)",
        "intersection_type": "t-crossing",
        "num_roads": 3,
        "collision_type": "vru_yielding_conflict",
        "traffic_light_state": "none"
    }
}


def update_csv_registry(csv_path: Path, record: dict):
    """
    Appends or updates a scenario record in the common CSV registry file.
    """
    csv_path.parent.mkdir(parents=True, exist_ok=True)
    rows = []
    updated = False

    if csv_path.exists():
        with open(csv_path, mode="r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row in reader:
                if row.get("scenario_name") == record["scenario_name"]:
                    rows.append(record)
                    updated = True
                else:
                    rows.append(row)

    if not updated:
        rows.append(record)

    with open(csv_path, mode="w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=CSV_COLUMNS, extrasaction="ignore", restval="")
        writer.writeheader()
        writer.writerows(rows)


def run_deterministic_generation(scenario_type: str,
                                 name: str,
                                 duration: float,
                                 hertz: int,
                                 output_scenario_dir: Path,
                                 stop_at_accident: bool = True,
                                 speed1: float = None,
                                 speed2: float = None) -> dict:
    """
    Generates a deterministic accident scenario based on pre-configured archetypes.
    """
    delta_t = round(1.0 / hertz, 3)

    if scenario_type == "pedestrian":
        s1 = speed1 if speed1 is not None else 12.0
        s2 = speed2 if speed2 is not None else 2.0
        sc, participants = setup_pedestrian_scenario(sc_name=name, car_speed=s1, ped_speed=s2)
        num_veh = 1
        num_ped = 1
        num_bike = 0
    elif scenario_type == "t_bone":
        s1 = speed1 if speed1 is not None else 10.0
        s2 = speed2 if speed2 is not None else 10.0
        sc, participants = setup_tbone_scenario(sc_name=name, speed1=s1, speed2=s2)
        num_veh = 2
        num_ped = 0
        num_bike = 0
    elif scenario_type == "head_on":
        s1 = speed1 if speed1 is not None else 10.0
        s2 = speed2 if speed2 is not None else 10.0
        sc, participants = setup_head_on_scenario(sc_name=name, speed1=s1, speed2=s2)
        num_veh = 2
        num_ped = 0
        num_bike = 0
    elif scenario_type == "rear_end":
        s1 = speed1 if speed1 is not None else 3.0
        s2 = speed2 if speed2 is not None else 15.0
        sc, participants = setup_rear_end_scenario(sc_name=name, lead_speed=s1, rear_speed=s2)
        num_veh = 2
        num_ped = 0
        num_bike = 0
    elif scenario_type == "xcrossing":
        s1 = speed1 if speed1 is not None else 10.0
        s2 = speed2 if speed2 is not None else 10.0
        sc, participants = setup_xcrossing_scenario(sc_name=name, speed1=s1, speed2=s2)
        num_veh = 5
        num_ped = 12
        num_bike = 3
    else:
        raise ValueError(f"Unknown deterministic scenario type: {scenario_type}")

    # Run discrete-time simulation
    accident_detected = sc.simulate(duration=duration, delta_t=delta_t, stop_at_accidents=stop_at_accident)

    # Identify exact collision frame index
    collision_frame = -1
    for idx, scene in enumerate(sc):
        if scene.has_accident():
            collision_frame = idx
            break

    # Enrich with spatial predicates
    sc.augment()

    # Save OWL ABoxes and .kbs manifest
    save_file = str(output_scenario_dir / f"{name}.owl")
    kbs_file = str(output_scenario_dir / f"{name}.kbs")
    scenery_file = str(output_scenario_dir / f"{name}_scenery.owl")
    sc.save_abox(save_file, kbs_file_name=kbs_file, scenery_file_name=scenery_file)

    meta = SCENARIO_METADATA_DEFAULTS[scenario_type]
    record = {
        "scenario_name": name,
        "standard_designation": meta["standard_designation"],
        "intersection_type": meta["intersection_type"],
        "num_roads": meta["num_roads"],
        "num_vehicles": num_veh,
        "num_pedestrians": num_ped,
        "num_bicycles": num_bike,
        "has_accident": bool(accident_detected),
        "accident_frame": collision_frame if collision_frame >= 0 else None,
        "collision_type": meta["collision_type"] if accident_detected else "none",
        "traffic_light_state": meta["traffic_light_state"],
        "duration_sec": duration,
        "frequency_hz": hertz,
        "total_frames": len(sc),
        "kbs_path": str(Path(kbs_file).relative_to(PROJECT_ROOT)),
        "created_at": datetime.now().isoformat()
    }
    return record


def run_tobm_generation(scenario_type: str,
                        name: str,
                        duration: float,
                        hertz: int,
                        scaling: int,
                        seed: int,
                        accidents: bool,
                        output_scenario_dir: Path) -> dict:
    """
    Generates a stochastic TOBM benchmark scenario (x-crossing or t-crossing).
    """
    delta_t = round(1.0 / hertz, 3)
    save_file = str(output_scenario_dir / f"{name}.owl")
    kbs_file = str(output_scenario_dir / f"{name}.kbs")
    scenery_file = str(output_scenario_dir / f"{name}_scenery.owl")

    if scenario_type == "tobm_x":
        bm = XCrossing(
            file=save_file,
            duration=duration,
            delta_t=delta_t,
            seed=seed,
            scaling_factor=scaling,
            to_augment=True
        )
        meta = SCENARIO_METADATA_DEFAULTS["tobm_x"]
        num_veh = scaling * 2
        num_ped = scaling
        num_bike = 0
    elif scenario_type == "tobm_t":
        bm = TCrossing(
            file=save_file,
            duration=duration,
            delta_t=delta_t,
            seed=seed,
            scaling_factor=scaling,
            to_augment=True
        )
        meta = SCENARIO_METADATA_DEFAULTS["tobm_t"]
        num_veh = scaling * 2
        num_ped = scaling
        num_bike = scaling
    else:
        raise ValueError(f"Unknown TOBM scenario type: {scenario_type}")

    # Generate benchmark scenario
    accident = bm.generate(
        save_on_accident=accidents,
        kbs_file_name=kbs_file,
        scenery_file_name=scenery_file,
        save_geometries=True
    )

    collision_frame = -1
    for idx, scene in enumerate(bm):
        if scene.has_accident():
            collision_frame = idx
            break

    record = {
        "scenario_name": name,
        "standard_designation": meta["standard_designation"],
        "intersection_type": meta["intersection_type"],
        "num_roads": meta["num_roads"],
        "num_vehicles": num_veh,
        "num_pedestrians": num_ped,
        "num_bicycles": num_bike,
        "has_accident": bool(accident),
        "accident_frame": collision_frame if collision_frame >= 0 else None,
        "collision_type": meta["collision_type"] if accident else "none",
        "traffic_light_state": meta["traffic_light_state"],
        "duration_sec": duration,
        "frequency_hz": hertz,
        "total_frames": len(bm),
        "kbs_path": str(Path(kbs_file).relative_to(PROJECT_ROOT)),
        "created_at": datetime.now().isoformat()
    }
    return record


def main():
    legacy_types = ["pedestrian", "t_bone", "head_on", "rear_end", "xcrossing", "tobm_x", "tobm_t"]
    parametric_types = list(ARCHETYPE_SPECS.keys())

    parser = argparse.ArgumentParser(
        prog="generate_scene.py",
        description="Generate traffic scenarios and update the common CSV registry."
    )
    parser.add_argument(
        "--type", "-t",
        choices=parametric_types + legacy_types,
        default="priority_right",
        help="Scenario archetype (9 parametric archetypes or legacy types)."
    )
    parser.add_argument(
        "--mode", "-m",
        choices=list(OUTCOME_MODES),
        default="violation_crash",
        help="Outcome mode for parametric archetypes ('safe', 'violation_no_crash', 'violation_crash')."
    )
    parser.add_argument(
        "--bg-traffic",
        choices=list(BG_TRAFFIC_LEVELS),
        default="low",
        help="Non-interfering background traffic level ('none', 'low', 'medium'). Default: 'low'."
    )
    parser.add_argument(
        "--name", "-n",
        type=str,
        default=None,
        help="Unique scenario name. If omitted, automatically generated."
    )
    parser.add_argument(
        "--duration", "-d",
        type=float,
        default=None,
        help="Simulation duration in seconds (defaults to 4.0s for parametric, 2.0s legacy, 5.0s TOBM)."
    )
    parser.add_argument(
        "--hertz", "-hz",
        type=int,
        default=10,
        help="Simulation frequency in Hertz. Default: 10."
    )
    parser.add_argument(
        "--speed1",
        type=float,
        default=None,
        help="Optional custom speed (m/s) for primary actor 1."
    )
    parser.add_argument(
        "--speed2",
        type=float,
        default=None,
        help="Optional custom speed (m/s) for primary actor 2."
    )
    parser.add_argument(
        "--scaling", "-s",
        type=int,
        default=1,
        help="Traffic scaling factor (for tobm_x / tobm_t)."
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=0,
        help="Random seed for pseudo-random number generator."
    )
    parser.add_argument(
        "--accidents", "-a",
        action="store_true",
        help="Allow saving accident scenarios in TOBM (default: re-simulates until accident-free)."
    )
    parser.add_argument(
        "--no-stop",
        action="store_true",
        help="Do not stop simulation after collision occurs (for legacy deterministic scenarios)."
    )
    parser.add_argument(
        "--render", "-r",
        action="store_true",
        help="Render PNG frames, animated GIF, and overview collage after generation."
    )
    parser.add_argument(
        "--no-hud",
        action="store_true",
        help="Hide top title and status badge when rendering visuals."
    )
    parser.add_argument(
        "--verify-lean",
        action="store_true",
        help="Run formal Lean 4 temporal verification (`Lean_reasoner`) on generated .kbs trace."
    )
    parser.add_argument(
        "--output-dir", "-o",
        type=str,
        default=str(PROJECT_ROOT / "SimGenPipePreparation" / "scenes"),
        help="Output directory for generated scenarios."
    )
    parser.add_argument(
        "--csv-file",
        type=str,
        default=None,
        help="Path to common CSV registry file (defaults to <output-dir>/scenarios_summary.csv)."
    )

    args = parser.parse_args()

    is_parametric = args.type in ARCHETYPE_SPECS
    timestamp_str = datetime.now().strftime("%Y%m%d_%H%M%S")
    if args.name:
        scenario_name = args.name
    elif is_parametric:
        scenario_name = f"{args.type}_{args.mode}"
    else:
        scenario_name = f"scene_{args.type}_{timestamp_str}"

    out_base_dir = Path(args.output_dir).resolve()
    scenario_dir = out_base_dir / scenario_name
    scenario_dir.mkdir(parents=True, exist_ok=True)

    csv_path = Path(args.csv_file).resolve() if args.csv_file else out_base_dir / "scenarios_summary.csv"

    if args.duration is not None:
        duration = args.duration
    elif is_parametric:
        duration = 4.0
    else:
        duration = 5.0 if args.type.startswith("tobm_") else 2.0

    print(f"\n" + "=" * 65)
    print(f"[*] GENERATING SCENARIO: {scenario_name}")
    print(f"[*] Type: {args.type} | Mode: {args.mode if is_parametric else 'legacy'} | Duration: {duration}s | Rate: {args.hertz}Hz")
    print(f"[*] Target Directory: {scenario_dir}")
    print(f"=" * 65)

    if is_parametric:
        meta = generate_parametric_scenario(
            archetype=args.type,
            mode=args.mode,
            name=scenario_name,
            output_scenario_dir=scenario_dir,
            duration=duration,
            hertz=args.hertz,
            bg_traffic=args.bg_traffic,
            speed1=args.speed1,
            speed2=args.speed2,
        )
        if args.verify_lean:
            print(f"[*] Verifying scenario rules formally with Lean 4 ...")
            meta = verify_scenario_with_lean(scenario_dir, meta)
        record = metadata_to_csv_record(meta)
    elif args.type.startswith("tobm_"):
        record = run_tobm_generation(
            scenario_type=args.type,
            name=scenario_name,
            duration=duration,
            hertz=args.hertz,
            scaling=args.scaling,
            seed=args.seed,
            accidents=args.accidents,
            output_scenario_dir=scenario_dir
        )
    else:
        record = run_deterministic_generation(
            scenario_type=args.type,
            name=scenario_name,
            duration=duration,
            hertz=args.hertz,
            output_scenario_dir=scenario_dir,
            stop_at_accident=not args.no_stop,
            speed1=args.speed1,
            speed2=args.speed2,
        )

    # Update CSV registry
    update_csv_registry(csv_path, record)

    if args.render:
        kbs_file = scenario_dir / f"{scenario_name}.kbs"
        if kbs_file.exists():
            export_scenario_visuals(
                kbs_path=kbs_file,
                output_dir=scenario_dir / "visuals",
                hertz=args.hertz,
                fps=args.hertz,
                show_hud=not args.no_hud,
            )

    print(f"\n[✓] Scenario generated and registered successfully:")
    print(f"    • Scenario Name:     {record['scenario_name']}")
    print(f"    • Standard Type:     {record['standard_designation']}")
    if record.get("outcome_mode"):
        print(f"    • Outcome Mode:      {record['outcome_mode']}")
        print(f"    • Rule Violation:    {'⚠️ YES (' + str(record.get('violated_rules', '')) + ')' if record.get('has_violation') else '✅ NO'}")
    print(f"    • Collision (Crash): {'💥 YES' if record['has_accident'] else '❌ NO'}")
    if record['has_accident']:
        print(f"    • Collision Frame:   {record['accident_frame']}")
    if record.get("lean_status") and record.get("lean_status") != "skipped":
        print(f"    • Lean 4 Status:     {record['lean_status']} ({record.get('lean_satisfied_rules', '')})")
    print(f"    • Total Frames:      {record['total_frames']}")
    print(f"    • KBS Manifest:      {record['kbs_path']}")
    print(f"    • Registry Updated:  {csv_path}")
    print("=" * 65 + "\n")


if __name__ == "__main__":
    main()
