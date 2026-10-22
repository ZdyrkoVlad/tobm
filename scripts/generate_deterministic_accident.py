#!/usr/bin/env python3
"""
generate_deterministic_accident.py - Generator for deterministic accident scenarios.

Supports multiple crash archetypes:
1. head_on: Head-on collision between two passenger cars.
2. rear_end: Rear-end collision (tailgating / high-speed impact from behind).
3. pedestrian: Vehicle hitting a crossing pedestrian.
4. t_bone: Perpendicular intersection collision (T-bone).

Outputs OWL2 ABoxes and .kbs files, with optional Lean 4 formal verification.
"""

import os
import sys
import math
import argparse
import logging
from pathlib import Path

# Ensure project root and scripts are in sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from pyauto import auto
from pyauto.models.scenario import Scenario
from pyauto.models.scenery import Scenery

logger = logging.getLogger("accident_generator")


def setup_head_on_scenario(sc_name: str = "Head-on Collision", speed1: float = 10.0, speed2: float = 10.0):
    """
    Creates a two-lane straight road with two vehicles driving towards each other in the same lane.
    """
    # 1. Scenery
    statics = Scenery(name="Head-on Scenery")
    l1_core = statics.ontology(auto.Ontology.L1_Core)
    road = l1_core.Road()
    road.set_geometry(0, 5, 80, 10)
    road.cross_section((l1_core.Lane, 0.5), (l1_core.Lane, 0.5))

    # 2. Scenario
    sc = Scenario(1, scenery=statics, name=sc_name, more_extras=["sim_models.accident_model"], load_cp=True)
    sc.set_scenery(statics)

    l4_de = sc[0].ontology(auto.Ontology.L4_DE)

    # Car 1: starts at x=10, drives right (+x)
    car1 = l4_de.Passenger_Car("car1")
    car1.set_geometry(10, 5, length=4.5, width=2.0)
    car1.set_velocity(speed1, 0)
    car1.has_speed = speed1
    car1.has_yaw = 0
    car1.has_height = 1.5

    # Car 2: starts at x=35, drives left (-x) towards Car 1
    car2 = l4_de.Passenger_Car("car2")
    car2.set_geometry(35, 5, length=4.5, width=2.0)
    car2.set_velocity(-speed2, 0)
    car2.has_speed = speed2
    car2.has_yaw = 180
    car2.has_height = 1.5

    return sc, [car1, car2]


def setup_rear_end_scenario(sc_name: str = "Rear-end Collision", lead_speed: float = 3.0, rear_speed: float = 15.0):
    """
    Creates a straight road where a faster rear vehicle collides into the back of a slow/braking lead vehicle.
    """
    statics = Scenery(name="Rear-end Scenery")
    l1_core = statics.ontology(auto.Ontology.L1_Core)
    road = l1_core.Road()
    road.set_geometry(0, 5, 100, 10)
    road.cross_section((l1_core.Lane, 0.5), (l1_core.Lane, 0.5))

    sc = Scenario(1, scenery=statics, name=sc_name, more_extras=["sim_models.accident_model"], load_cp=True)
    sc.set_scenery(statics)

    l4_de = sc[0].ontology(auto.Ontology.L4_DE)

    # Lead car: at x=25, driving right at low speed
    lead_car = l4_de.Passenger_Car("lead_car")
    lead_car.set_geometry(25, 5, length=4.5, width=2.0)
    lead_car.set_velocity(lead_speed, 0)
    lead_car.has_speed = lead_speed
    lead_car.has_yaw = 0
    lead_car.has_height = 1.5

    # Following car: at x=10, driving right at high speed
    rear_car = l4_de.Passenger_Car("rear_car")
    rear_car.set_geometry(10, 5, length=4.5, width=2.0)
    rear_car.set_velocity(rear_speed, 0)
    rear_car.has_speed = rear_speed
    rear_car.has_yaw = 0
    rear_car.has_height = 1.5

    return sc, [rear_car, lead_car]


def setup_pedestrian_scenario(sc_name: str = "Pedestrian Collision", car_speed: float = 12.0, ped_speed: float = 2.0):
    """
    Creates a road where a vehicle hits a pedestrian crossing the roadway.
    """
    statics = Scenery(name="Pedestrian Accident Scenery")
    l1_core = statics.ontology(auto.Ontology.L1_Core)
    l1_de = statics.ontology(auto.Ontology.L1_DE)

    road = l1_de.Urban_Road()
    road.set_geometry(0, 5, 80, 10)
    road.cross_section((l1_de.Walkway, 0.2), (l1_core.Driveable_Lane, 0.6), (l1_de.Walkway, 0.2))

    sc = Scenario(1, scenery=statics, name=sc_name, more_extras=["sim_models.accident_model"], load_cp=True)
    sc.set_scenery(statics)

    l4_de = sc[0].ontology(auto.Ontology.L4_DE)
    l4_co = sc[0].ontology(auto.Ontology.L4_Core)

    # Vehicle driving along lane (y=5)
    car = l4_de.Passenger_Car("vehicle")
    car.set_geometry(8, 5, length=4.5, width=2.0)
    car.set_velocity(car_speed, 0)
    car.has_speed = car_speed
    car.has_yaw = 0
    car.has_height = 1.5

    # Pedestrian crossing from walkway (y=1) towards y=9 at x=20
    ped = l4_co.Pedestrian("vulnerable_pedestrian")
    ped.set_geometry(20, 2, length=0.6, width=0.6)
    ped.set_velocity(0, ped_speed)
    ped.has_speed = ped_speed
    ped.has_yaw = 90
    ped.has_height = 1.75

    return sc, [car, ped]


def setup_tbone_scenario(sc_name: str = "T-bone Collision", speed1: float = 10.0, speed2: float = 10.0):
    """
    Creates an intersection where two perpendicular vehicles collide.
    """
    statics = Scenery(name="Intersection Scenery")
    l1_core = statics.ontology(auto.Ontology.L1_Core)

    # East-West road
    road_ew = l1_core.Road()
    road_ew.set_geometry(0, 25, 80, 10)
    road_ew.cross_section((l1_core.Lane, 0.5), (l1_core.Lane, 0.5))

    # North-South road
    road_ns = l1_core.Road()
    road_ns.set_geometry(40, 0, 10, 60)
    road_ns.cross_section((l1_core.Lane, 0.5), (l1_core.Lane, 0.5))

    sc = Scenario(1, scenery=statics, name=sc_name, more_extras=["sim_models.accident_model"], load_cp=True)
    sc.set_scenery(statics)

    l4_de = sc[0].ontology(auto.Ontology.L4_DE)

    # Car 1: travels East along y=25 from x=25 towards intersection at x=40
    car1 = l4_de.Passenger_Car("car_eastbound")
    car1.set_geometry(25, 25, length=4.5, width=2.0)
    car1.set_velocity(speed1, 0)
    car1.has_speed = speed1
    car1.has_yaw = 0
    car1.has_height = 1.5

    # Car 2: travels North along x=40 from y=10 towards intersection at y=25
    car2 = l4_de.Passenger_Car("car_northbound")
    car2.set_geometry(40, 10, length=4.5, width=2.0)
    car2.set_velocity(0, speed2)
    car2.has_speed = speed2
    car2.has_yaw = 90
    car2.has_height = 1.5

    return sc, [car1, car2]


def setup_xcrossing_scenario(sc_name: str = "X-Crossing Multi-Agent Accident", speed1: float = 10.0, speed2: float = 10.0):
    """
    Creates an X-crossing intersection collision scenario featuring:
    - At least 5 passenger cars (Car 1 and Car 2 colliding in intersection, plus 3 traffic cars)
    - 12 pedestrians (a dozen) distributed on walkways and pedestrian fords
    - 3 bicyclists on road lanes
    """
    from tobm.scenarios.xcrossing import XCrossing
    xc = XCrossing("/tmp/xc_dummy", duration=1, delta_t=0.1)
    statics = xc._create_scenery()
    statics._name = "X-Crossing Scenery"

    sc = Scenario(1, scenery=statics, name=sc_name, more_extras=["sim_models.accident_model"], load_cp=True)
    sc.set_scenery(statics)

    l4_de = sc[0].ontology(auto.Ontology.L4_DE)
    l4_co = sc[0].ontology(auto.Ontology.L4_Core)

    participants = []

    # 1. Primary colliding vehicle (Eastbound from West arm)
    car1 = l4_de.Passenger_Car("car1_east")
    car1.set_geometry(-20, -2.25, length=4.5, width=2.0)
    car1.set_velocity(speed1, 0)
    car1.has_speed = speed1
    car1.has_yaw = 0
    car1.has_height = 1.5
    participants.append(car1)

    # 2. Secondary colliding vehicle (Northbound from South arm)
    car2 = l4_de.Passenger_Car("car2_north")
    car2.set_geometry(-2.25, -20, length=4.5, width=2.0)
    car2.set_velocity(0, speed2)
    car2.has_speed = speed2
    car2.has_yaw = 90
    car2.has_height = 1.5
    participants.append(car2)

    # 3. Third vehicle (Westbound in East arm)
    car3 = l4_de.Passenger_Car("car3_west")
    car3.set_geometry(35, 2.25, length=4.5, width=2.0)
    car3.set_velocity(-6.0, 0)
    car3.has_speed = 6.0
    car3.has_yaw = 180
    car3.has_height = 1.5
    participants.append(car3)

    # 4. Fourth vehicle (Southbound in North arm)
    car4 = l4_de.Passenger_Car("car4_south")
    car4.set_geometry(2.25, 35, length=4.5, width=2.0)
    car4.set_velocity(0, -5.0)
    car4.has_speed = 5.0
    car4.has_yaw = 270
    car4.has_height = 1.5
    participants.append(car4)

    # 5. Fifth vehicle (Eastbound tailgater / follower behind car1)
    car5 = l4_de.Passenger_Car("car5_tail")
    car5.set_geometry(-45, -2.25, length=4.5, width=2.0)
    car5.set_velocity(7.0, 0)
    car5.has_speed = 7.0
    car5.has_yaw = 0
    car5.has_height = 1.5
    participants.append(car5)

    # 6. A dozen (12) pedestrians
    ped_coords = [
        (-12.0, -8.75, 0.0, 0.8, 90),
        (-12.0, 8.75, 0.0, -0.8, 270),
        (-25.0, 8.75, 1.0, 0.0, 0),
        (-8.75, -12.0, 0.8, 0.0, 0),
        (8.75, -12.0, -0.8, 0.0, 180),
        (8.75, -25.0, 0.0, 1.0, 90),
        (12.0, -8.75, 0.0, 0.8, 90),
        (12.0, 8.75, 0.0, -0.8, 270),
        (25.0, -8.75, -1.0, 0.0, 180),
        (-8.75, 12.0, 0.8, 0.0, 0),
        (8.75, 12.0, -0.8, 0.0, 180),
        (-8.75, 25.0, 0.0, -1.0, 270),
    ]
    for i, (x, y, vx, vy, yaw) in enumerate(ped_coords, start=1):
        ped = l4_co.Pedestrian(f"pedestrian_{i}")
        ped.set_geometry(x, y, length=0.6, width=0.6)
        ped.set_velocity(vx, vy)
        ped.has_speed = (vx**2 + vy**2)**0.5
        ped.has_yaw = yaw
        ped.has_height = 1.75
        participants.append(ped)

    # 7. 3 Bicyclists (Bicycle + Bicyclist)
    bike_coords = [
        (-30.0, -5.75, 4.5, 0.0, 0),
        (30.0, 5.75, -4.0, 0.0, 180),
        (-5.75, 28.0, 0.0, -4.0, 270),
    ]
    for i, (x, y, vx, vy, yaw) in enumerate(bike_coords, start=1):
        bike = l4_de.Bicycle(f"bicycle_{i}")
        bike.set_geometry(x, y, length=1.8, width=0.6)
        bike.set_velocity(vx, vy)
        bike.has_speed = (vx**2 + vy**2)**0.5
        bike.has_yaw = yaw
        bike.has_height = 1.5
        participants.append(bike)

        cyclist = l4_de.Bicyclist(f"bicyclist_{i}")
        cyclist.drives = [bike]
        cyclist.has_height = None
        participants.append(cyclist)

    return sc, participants


def run_scenario(scenario_type: str = "head_on",
                 duration: float = 2.0,
                 hertz: int = 10,
                 stop_at_accident: bool = True,
                 to_augment: bool = True,
                 output_dir: str = "data/accident_scenario",
                 speed1: float = None,
                 speed2: float = None,
                 verify_lean: bool = False):
    """
    Executes the deterministic scenario, detects collisions, saves OWL files, and optionally runs Lean 4.
    """
    delta_t = round(1.0 / hertz, 3)
    out_path = Path(output_dir)
    out_path.mkdir(parents=True, exist_ok=True)

    print(f"\n============================================================")
    print(f"[*] Initializing Deterministic Accident Scenario: {scenario_type.upper()}")
    print(f"[*] Configuration: duration={duration}s, rate={hertz}Hz (Δt={delta_t}s), stop_at_accident={stop_at_accident}")
    print(f"============================================================")

    # Setup scenario by type
    if scenario_type == "head_on":
        s1 = speed1 if speed1 is not None else 10.0
        s2 = speed2 if speed2 is not None else 10.0
        sc, participants = setup_head_on_scenario(speed1=s1, speed2=s2)
    elif scenario_type == "rear_end":
        s1 = speed1 if speed1 is not None else 3.0
        s2 = speed2 if speed2 is not None else 15.0
        sc, participants = setup_rear_end_scenario(lead_speed=s1, rear_speed=s2)
    elif scenario_type == "pedestrian":
        s1 = speed1 if speed1 is not None else 12.0
        s2 = speed2 if speed2 is not None else 2.0
        sc, participants = setup_pedestrian_scenario(car_speed=s1, ped_speed=s2)
    elif scenario_type == "t_bone":
        s1 = speed1 if speed1 is not None else 10.0
        s2 = speed2 if speed2 is not None else 10.0
        sc, participants = setup_tbone_scenario(speed1=s1, speed2=s2)
    elif scenario_type == "xcrossing":
        s1 = speed1 if speed1 is not None else 10.0
        s2 = speed2 if speed2 is not None else 10.0
        sc, participants = setup_xcrossing_scenario(speed1=s1, speed2=s2)
    else:
        raise ValueError(f"Unknown scenario type: {scenario_type}")


    print(f"[+] Participants created: {[p.name for p in participants]}")
    print(f"[+] Initial scene collision status: {sc[0].has_accident()}")

    # Simulate
    print(f"[*] Running simulation...")
    accident_detected = sc.simulate(duration=duration, delta_t=delta_t, stop_at_accidents=stop_at_accident)

    total_scenes = len(sc)
    print(f"[+] Simulation completed. Total scenes generated: {total_scenes}")
    print(f"[!] Collision occurred: {'💥 YES' if accident_detected else '❌ NO'}")

    collision_scene_idx = None
    for idx, scene in enumerate(sc):
        is_acc = scene.has_accident()
        t_sec = round(scene._timestamp, 2)
        status = "💥 COLLISION DETECTED" if is_acc else "OK"
        print(f"    • Scene {idx:02d} (t={t_sec:4.2f}s): {status}")
        if is_acc and collision_scene_idx is None:
            collision_scene_idx = idx

    # Augment
    if to_augment:
        print(f"[*] Augmenting scenes with semantic predicates (spatial relations, speeds)...")
        sc.augment()
        print(f"[✓] Augmentation completed.")

    # Save ABoxes
    base_filename = f"{scenario_type}"
    save_file = str(out_path / f"{base_filename}.owl")
    print(f"[*] Saving OWL ABoxes and .kbs file to: {out_path}")
    sc.save_abox(save_file)
    print(f"[✓] Saved files:")
    saved_files = sorted(out_path.glob(f"{base_filename}*"))
    for sf in saved_files:
        print(f"    - {sf.name} ({sf.stat().st_size} bytes)")

    # Formal Verification with Lean 4
    if verify_lean:
        print(f"\n------------------------------------------------------------")
        print(f"[*] Running Lean 4 Formal Verification on Collision Scene...")
        print(f"------------------------------------------------------------")
        target_scene_idx = collision_scene_idx if collision_scene_idx is not None else (total_scenes - 1)
        target_owl = out_path / f"{base_filename}_{target_scene_idx}.owl"
        scenery_owl = out_path / f"{base_filename}_scenery.owl"

        from Lean_connection.owl_parser import OWLParser
        from Lean_connection.lean_generator import LeanGenerator
        from Lean_connection.query_generator import QueryGenerator
        from Lean_connection.verify import LeanVerifier

        parser = OWLParser()
        parser.parse_file(str(target_owl))
        if scenery_owl.exists():
            parser.parse_file(str(scenery_owl))
        model = parser.build_model()

        print(f"[+] Intermediate model extracted: {len(model.classes)} classes, {len(model.individuals)} individuals, {len(model.property_assertions)} assertions.")

        lgen = LeanGenerator(mode="minimal", namespace=f"Accident_{scenario_type}")
        lean_code = lgen.generate(model, queries=None, max_facts=100, max_individuals=50)

        lean_out_file = out_path / f"{base_filename}_{target_scene_idx}.lean"
        lean_out_file.write_text(lean_code, encoding="utf-8")
        print(f"[+] Generated Lean 4 code saved to: {lean_out_file}")

        verifier = LeanVerifier()
        result = verifier.verify_code(lean_code)
        print(result.summary())

    print(f"\n[✓] Deterministic accident scenario workflow completed successfully!\n")
    return sc, accident_detected


def main():
    parser = argparse.ArgumentParser(
        prog="generate_deterministic_accident.py",
        description="Generate deterministic accident scenarios (head-on, rear-end, pedestrian, t-bone) using pyauto."
    )
    parser.add_argument("--type", "-t", choices=["head_on", "rear_end", "pedestrian", "t_bone", "xcrossing"],
                        default="head_on", help="Type of collision scenario to generate.")
    parser.add_argument("--output", "-o", default="data/accident_scenario",
                        help="Output directory to save generated OWL files and .kbs file.")
    parser.add_argument("--duration", "-d", type=float, default=2.0,
                        help="Duration of the scenario in seconds.")
    parser.add_argument("--hertz", "-hz", type=int, default=10,
                        help="Sampling frequency in Hertz (scenes per second).")
    parser.add_argument("--no-stop", action="store_true",
                        help="Do not stop simulation upon collision (simulate full duration).")
    parser.add_argument("--no-augment", action="store_true",
                        help="Skip semantic augmentation.")
    parser.add_argument("--speed1", type=float, default=None,
                        help="Speed of primary participant in m/s.")
    parser.add_argument("--speed2", type=float, default=None,
                        help="Speed of secondary participant in m/s.")
    parser.add_argument("--verify-lean", action="store_true",
                        help="Verify collision scene entailments formally using the Lean 4 kernel.")

    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s: %(message)s")

    run_scenario(
        scenario_type=args.type,
        duration=args.duration,
        hertz=args.hertz,
        stop_at_accident=not args.no_stop,
        to_augment=not args.no_augment,
        output_dir=args.output,
        speed1=args.speed1,
        speed2=args.speed2,
        verify_lean=args.verify_lean
    )


if __name__ == "__main__":
    main()
