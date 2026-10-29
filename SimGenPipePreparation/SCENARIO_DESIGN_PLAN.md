# Scenario Generation Audit & Design Plan (`SimGenPipePreparation`)

This document records:
1. **What exists right now** in `SimGenPipePreparation` (audit of current accident and rule-violation scenario methods).
2. **Our agreed design plan** (`Q1`–`Q13`) for the upgraded parametric scenario generation pipeline.

---

## Part 1: Current Scenario Construction Audit

Currently, `generate_scene.py` and `batch_generate.py` generate `.kbs`/`.owl` files, export visuals via `export_visuals.py`, and log runs in `scenes/scenarios_summary.csv` using two separate engines:
- **Deterministic engine** (`scripts/generate_deterministic_accident.py` + `scripts/sim_models/accident_model.py`): Straight-line constant-speed motion only (`translate`); no steering, turning, or braking.
- **Stochastic TOBM engine** (`src/tobm/scenarios/tcrossing.py`, `xcrossing.py`): Random spawns with state-machine drivers, cyclists, and pedestrians.

### Current Methods Table

| `--type` in `generate_scene.py` | Engine & Source | Road & Actors | How **Accident** Is Built | How **Rule Violation** Is Built | Current Status & Limitations |
|---|---|---|---|---|---|
| **`pedestrian`** *(Euro NCAP CPNA)* | Deterministic (`setup_pedestrian_scenario`) | 1 urban road + walkways; 1 car, 1 pedestrian | Car (`+x`) and pedestrian (`+y`) move at constant speed until polygons overlap | Car fails to yield to crossing pedestrian (`01_intersecting_vru`) | **Crash works** (frame 7–9). Straight-line motion only; no zebra crosswalk or signals. |
| **`t_bone`** *(NHTSA TYP-30)* | Deterministic (`setup_tbone_scenario`) | 2 bare crossing roads; 2 cars | Eastbound and Northbound cars drive straight into `(40, 25)` | None in ontology — bare `Road` has no stop lines, signs, or lights | **Speed mismatch bug:** Fixed 15 m start distance caused `14 vs 7 m/s` (`batch_tbone_perpendicular_unbalanced`) to miss (`has_accident=False`). |
| **`head_on`** *(NHTSA TYP-01)* | Deterministic (`setup_head_on_scenario`) | 1 two-lane road; 2 cars | Both cars start in the same lane (`y=5`) driving toward each other | Wrong-way driving (not checked in Lean yet) | **Crash works** (frame 11), but cars spawn already in the wrong lane—no overtaking maneuver. |
| **`rear_end`** *(Euro NCAP CCRm)* | Deterministic (`setup_rear_end_scenario`) | 1 two-lane road; 2 cars | Fast rear car (`12–15 m/s`) hits slow front car (`1–3 m/s`) | Unsafe following distance / tailgating (not checked in Lean yet) | **Crash works** (frame 9–10), but "sudden brake" starts front car at constant `1 m/s` (no real braking). |
| **`xcrossing`** *(Multi-Agent)* | Deterministic on X-Crossing map (`setup_xcrossing_scenario`) | 4-way crossing (`Broken_Light_Sign`); 5 cars, 12 peds, 3 bikes | `car1_east` and `car2_north` drive straight into center and crash | Broken lights create a right-of-way conflict (not checked in Lean yet) | **Crash works** (frame 8) on rich map, but all 20 actors move in straight lines—ignoring turns, lanes, and walkways. |
| **`tobm_t`** *(Stochastic T-Crossing)* | Stochastic (`TCrossing`) | 3-way crossing, zebra crosswalk, bike lanes, parked car | Only by chance if driver yielding fails (`--accidents`) | 1. `TCrossingBicyclist` rides across zebra crosswalk without yielding.<br>2. `Driver` skips turn signal 97% of the time.<br>3. Passing parked car (`02_passing_parking_vehicles`). | **0 crashes in all 22 CSV runs** (short `2–3 s` runs at `2–4 m/s` never collided). Rule violations are not logged. |
| **`tobm_x`** *(Stochastic X-Crossing)* | Stochastic (`XCrossing`) | 4-way crossing, wait lines, `Broken_Light_Sign` | Only by chance if yielding fails (`--accidents`) | Turning without signal (97% chance); driving through broken traffic lights | **0 crashes in all 22 CSV runs** (`stoch_x_seed*_acc` all ended with `has_accident=False`). |
| *In `SCENARIOS_TAXONOMY.md` only* | **Not implemented yet** | — | **`CBNA`** (Car-to-Bicyclist) & **`TYP-32`** (Left Turn Across Path) | Failing to yield during a left turn or to a bike lane | Listed in taxonomy documentation, **no generator code yet**. |

### Key Gaps Identified
1. **`Lean_reasoner` is not connected yet**: `scenarios_summary.csv` only checks polygon overlap (`scene.has_accident()`) and records no rule violations.
2. **Signals and lights are invisible in rendered images**: A.U.T.O. has OWL classes for `Red_Light`, `Green_Light`, `Left_Turn_Signal`, `Right_Turn_Signal`, and `Brake_Light`, but `export_visuals.py` does not draw them yet.
3. **No separation between crash and non-crash rule violations**: Deterministic runs only aim for crashes, while stochastic runs produce no crashes and unlabeled rule breaks.

---

## Part 2: Approved Design Specification (`Q1`–`Q13`)

### 1. Pipeline Architecture

```mermaid
flowchart LR
    CLI["CLI Runner (run_simgen_pipeline.py)"] --> GEN["Parametric Scenario Builder (parametric_scenarios.py)"]
    GEN --> OWL["OWL + KBS Trace (*.kbs, *_scenery.owl, *_i.owl)"]
    OWL --> VIS["Visual Exporter (export_visuals.py)"]
    OWL -. "--verify-lean (optional)" .-> LEAN["Formal Checker (Lean_reasoner)"]
    VIS --> PACK["Scenario Package (frames/, scenario.gif, overview.png)"]
    GEN --> META["Ground Truth (metadata.json + scenarios_summary.csv)"]
    LEAN -. "updates lean_status" .-> META
```

- **Target consumers (`Q1`)**: Paired dataset for **both** Vision-Language Models (`PNG` + `GIF`) and formal ontology reasoners (`.kbs` + `.owl` + `metadata.json`).
- **Optional Lean 4 flag (`Q5`, `Q10`)**: Fast mode by default (`lean_status = "skipped"`). Pass `--verify-lean` to run formal verification via `Lean_reasoner`.

---

### 2. The 9 Scenario Archetypes × 3 Outcome Modes (`Q2`, `Q4`, `Q6`)

Every archetype supports `--mode {safe,violation_no_crash,violation_crash}`:
1. **`safe`**: Compliant behavior, no rule violation, no collision.
2. **`violation_no_crash`**: Target actor breaks a traffic rule (near-miss or pure violation) without physical contact.
3. **`violation_crash`**: Target actor breaks a traffic rule and causes a collision.

| # | Archetype ID | Group | Scenery / Map | Rule Broken & Formal Rule ID | Safe Variant | Violation (No Crash) | Violation (Crash) |
|---|---|---|---|---|---|---|---|
| 1 | `priority_right` | Right-of-Way | 4-way X-crossing (`Broken_Light_Sign`) | Fails to yield to vehicle from the right (`05_priority_to_right`) | Left car yields before center | Left car cuts through center just ahead of right car | Left car hits right car in intersection |
| 2 | `ltap` | Right-of-Way | 4-way X-crossing | Left-turning car cuts across oncoming straight car (`06_left_turn_across_path`) | Turning car waits for oncoming car | Turning car cuts across oncoming car's path (near-miss) | Turning car collides with oncoming car |
| 3 | `pedestrian_crosswalk` | VRU | Urban road + `Pedestrian_Crossing` | Car fails to yield to pedestrian on zebra crosswalk (`01_intersecting_vru` / `07_crosswalk_no_yield`) | Car brakes and stops before crosswalk | Car drives over crosswalk right in front of pedestrian | Car hits pedestrian on crosswalk |
| 4 | `cyclist_turning` | VRU | Urban road / T-crossing + `Bikeway_Lane` | Right-turning car cuts across straight cyclist (`08_turning_across_bike_lane`) | Car yields to cyclist before turning right | Car turns right across bike lane just ahead of cyclist | Right-turning car hits cyclist |
| 5 | `cyclist_crosswalk` | VRU | 3-way T-crossing + `Pedestrian_Crossing` | Cyclist rides across zebra crosswalk without yielding (`07_crosswalk_no_yield`) | Cyclist slows/yields to pedestrian | Cyclist rides across crosswalk close to pedestrian | Cyclist collides with pedestrian on crosswalk |
| 6 | `red_light` | Signals & Signs | 4-way X-crossing (`Red_Light` / `Green_Light` + `Wait_Line`) | Car crosses `Wait_Line` into intersection during `Red_Light` (`09_red_light_violation`) | Car stops behind `Wait_Line` on red | Car runs red light through empty/clearing crossing | Car runs red light and hits green-light cross traffic |
| 7 | `no_turn_signal` | Signals & Signs | 2-lane multi-lane road | Car changes lanes without `Left_Turn_Signal` / `Right_Turn_Signal` (`04_lane_change_no_signal`) | Car activates turn signal, then changes lane safely | Car changes lane without turn signal (no collision) | Car cuts into adjacent lane without signal and sideswipes car |
| 8 | `overtaking_oncoming` | Lane & Following | 2-lane road + parked/slow obstacle | Car crosses center line into oncoming lane (`10_wrong_way_overtaking`) | Car waits until oncoming car passes, then overtakes | Car overtakes across center line, forcing close pass with oncoming car | Car overtakes into oncoming car (head-on crash) |
| 9 | `rear_end_braking` | Lane & Following | Straight 2-lane road | Tailgating car fails to keep safe distance when front car brakes (`11_unsafe_following_rear_end`) | Rear car keeps safe distance and brakes smoothly | Rear car tailgates closely and brakes late (near-miss) | Front car brakes (`Brake_Light` on) and rear car hits it |

---

### 3. Kinematics, Timing & Background Traffic (`Q3`, `Q8`, `Q12`)

- **Clip timing**: `4.0 s` at `10 Hz` (`~40` frames), giving `~2.5 s` of clear approach before the conflict.
- **Backward-computed start poses**: Start positions are computed backward from the conflict point using each actor's speed profile so collisions and near-misses work reliably at any speed.
- **Post-impact freeze**: When a crash occurs (`violation_crash`), collided actors freeze (`speed = 0`) at contact for `~0.5 s` (`5` frames) rather than passing through each other or cutting off abruptly.
- **Background traffic (`--bg-traffic {none,low,medium}`, default `low`)**: Spawns safe, non-interfering cars and pedestrians on non-conflicting lanes and walkways.

---

### 4. Visual Rendering & HUD Badge (`Q7`, `Q11`)

Update `export_visuals.py` to draw:
1. **Traffic light state colors**: Red (`Red_Light`), green (`Green_Light`), amber (`Red_Amber_Light`), or gray with `×` (`Broken_Light_Sign`).
2. **Car turn signals & brake lights**: Orange blinker dots on the front-left / front-right corner (`Left_Turn_Signal` / `Right_Turn_Signal`) and red brake-light dots on rear corners (`Brake_Light` or strong deceleration).
3. **3-state HUD badge (visible by default)**:
   - Green `[NORMAL FLOW]`
   - Orange `[RULE VIOLATION]` (active violation without crash)
   - Red `[COLLISION DETECTED]` (crash frame and post-impact freeze)
   - Optional `--no-hud` flag to export raw frames without HUD overlays.

---

### 5. Ground-Truth Metadata & File Layout (`Q9`, `Q13`)

- Per-scenario `metadata.json` + matching columns in `scenes/scenarios_summary.csv`:
  - `outcome_mode` (`safe` | `violation_no_crash` | `violation_crash`)
  - `has_violation`, `violation_frames`, `violated_rules`
  - `violating_actors`, `victim_actors`
  - `has_accident`, `accident_frame`, `min_distance_m`
  - `bg_traffic`, `lean_status` (`skipped` | `verified` | `mismatch` | `error`), `lean_satisfied_rules`
- New modules placed in `SimGenPipePreparation/` (`parametric_scenarios.py`, `run_simgen_pipeline.py`), keeping `generate_scene.py` and `batch_generate.py` compatible, with extended formal rules in `Lean_reasoner/` and `queries/`.
