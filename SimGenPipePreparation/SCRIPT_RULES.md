# Operating Rules for Simulation Scripts (ASD-STE100)

## 1. General

This document gives the operating rules for the scripts in the `SimGenPipePreparation` directory.
All instructions follow the rules of ASD-STE100 (Simplified Technical English).

The directory contains two primary scripts:
- `generate_scene.py`: Generates traffic scenarios and records metadata in a CSV file.
- `export_visuals.py`: Renders static images and animated files from scenario data without a web server.

---

## 2. Prerequisites

Before you run the scripts, make sure that these requirements are met:
1. Open a terminal in the root directory of the project (`tobm`).
2. Make sure that Python 3.10 or newer is installed and active.
3. Make sure that all required Python libraries are available:
   - `owlready2`
   - `matplotlib`
   - `shapely`
   - `Pillow`
   - `sympy`

---

## 3. Rules for `generate_scene.py`

### 3.1 Purpose
Use this script to create traffic scenarios and update the central scenario registry.

### 3.2 Approved Scenario Types
You must select one of these approved scenario types:
- `pedestrian`: Vehicle and pedestrian collision on a straight road.
- `t_bone`: Perpendicular two-vehicle collision at an intersection.
- `head_on`: Frontal two-vehicle collision on a two-lane road.
- `rear_end`: Rear collision with a slower lead vehicle.
- `xcrossing`: Multi-agent 4-way intersection scenario with vehicles, pedestrians, and cyclists.
- `tobm_x`: Stochastic 4-way intersection benchmark.
- `tobm_t`: Stochastic 3-way intersection benchmark.

### 3.3 Operating Procedure
1. Run the script with the required scenario type:
   ```bash
   python3 SimGenPipePreparation/generate_scene.py --type <SCENARIO_TYPE>
   ```

2. Optional: To set a custom name, use the `--name` parameter:
   ```bash
   python3 SimGenPipePreparation/generate_scene.py --type pedestrian --name custom_scene_01
   ```

3. Optional: To set duration and sampling frequency, use `--duration` and `--hertz`:
   ```bash
   python3 SimGenPipePreparation/generate_scene.py --type t_bone --duration 3.0 --hertz 10
   ```

### 3.4 Output Files
The script creates and updates these files:
- Scenario folder: `SimGenPipePreparation/scenes/<SCENARIO_NAME>/`
- Scenario manifest: `<SCENARIO_NAME>.kbs`
- Static scenery ontology: `<SCENARIO_NAME>_scenery.owl`
- Time-series scene ontologies: `<SCENARIO_NAME>_<FRAME_INDEX>.owl`
- Common registry file: `SimGenPipePreparation/scenes/scenarios_summary.csv`

### 3.5 Constraints
- Do not edit `scenarios_summary.csv` manually while the script is running.
- Do not use spaces or special characters in the `--name` argument.

---

## 4. Rules for `export_visuals.py`

### 4.1 Purpose
Use this script to generate visual images, animated GIF files, and overview collages from `.kbs` files.
This script operates in headless mode and does not start an HTTP service.

### 4.2 Operating Procedure
1. To export visuals for a single scenario, provide the path to the `.kbs` file:
   ```bash
   python3 SimGenPipePreparation/export_visuals.py --kbs SimGenPipePreparation/scenes/<NAME>/<NAME>.kbs
   ```

2. To export visuals for a scenario folder, provide the folder path:
   ```bash
   python3 SimGenPipePreparation/export_visuals.py --scenario-dir SimGenPipePreparation/scenes/<NAME>
   ```

3. To export visuals for all generated scenarios in one step, use `--all-scenes`:
   ```bash
   python3 SimGenPipePreparation/export_visuals.py --all-scenes
   ```

### 4.3 Output Files
The script creates a `visuals/` subfolder in the scenario folder:
- `visuals/frames/frame_000.png` ... `frame_NNN.png`: High-resolution top-down images for each frame.
- `visuals/scenario.gif`: Animated sequence of the full scenario.
- `visuals/overview.png`: Side-by-side comparison of the initial frame and the critical collision frame.

### 4.4 Constraints
- Make sure that the `.kbs` file exists before you start visual export.
- Do not remove or rename generated OWL files before visual export is complete.

---

## 5. Standard Command Reference

| Operational Task | Command |
|---|---|
| Generate pedestrian collision | `python3 SimGenPipePreparation/generate_scene.py --type pedestrian` |
| Generate intersection angle collision (T-bone) | `python3 SimGenPipePreparation/generate_scene.py --type t_bone` |
| Generate multi-agent crossing scenario | `python3 SimGenPipePreparation/generate_scene.py --type xcrossing` |
| Generate stochastic T-crossing | `python3 SimGenPipePreparation/generate_scene.py --type tobm_t --scaling 1` |
| Render visuals for one scenario | `python3 SimGenPipePreparation/export_visuals.py --kbs <PATH_TO_KBS>` |
| Render visuals for all scenarios | `python3 SimGenPipePreparation/export_visuals.py --all-scenes` |
