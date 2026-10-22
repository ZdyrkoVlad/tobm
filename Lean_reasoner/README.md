# Lean Reasoner

A hybrid Python ↔ Lean 4 ontology reasoner for the A.U.T.O. traffic ontology benchmark (TOBM).

This module uses Lean 4 as a formal reasoning kernel to evaluate temporal safety rules over traffic scenarios, while relying on Python to orchestrate the ABox data frame-by-frame. This avoids copying the entire ontology into Lean, instead passing only minimal subsets of 2-5 individuals directly relevant to the rule candidates.

## Directory Structure

* `TrafficTBox.lean` — Decidable definitions for the traffic ontology class hierarchy (`isSubclassOf`, `hasTypeWithInheritance`).
* `TrafficRules.lean` — LTLf temporal operators and four benchmark traffic safety rules.
* `abox_extractor.py` — Parses OWL ABox per frame and provides TBOX-aware candidate filtering.
* `lean_caller.py` — Generates minimal `.lean` files containing only relevant candidates and invokes `lean --run`.
* `reasoner.py` — The main orchestrator connecting Python and Lean.
* `cli.py` — Command Line Interface.

## Usage

You can use the CLI to run the reasoner pipeline or to inspect the generated Lean code.

### 1. Run the Full Reasoning Pipeline

Evaluate all queries against a `.kbs` scenario and generate a JSON report:

```bash
python -m Lean_reasoner.cli reason <path_to_kbs> --queries-dir <path_to_queries> --output <output_json>
```

Example for the pedestrian scenario:

```bash
python -m Lean_reasoner.cli reason data/accident_scenario/pedestrian/pedestrian.kbs --queries-dir queries/ --output Lean_reasoner/output/pedestrian_results.json
```

**Options**:
* `--query <file>`: Evaluate a single `.tcq` query file instead of a directory.
* `--max-frames <int>`: Limit the number of frames processed (useful for quick testing).
* `--timeout <int>`: Lean evaluation timeout per call in seconds (default: 30).
* `--quiet` / `-q`: Suppress verbose output.

### 2. Inspect Generated Lean Files

To see what Lean code Python generates for a specific rule and set of candidates without actually running the reasoning engine:

```bash
python -m Lean_reasoner.cli generate <path_to_kbs> --rule <rule_name> --inds <ind1> <ind2> ... --output <output_lean_file>
```

Example:

```bash
python -m Lean_reasoner.cli generate data/accident_scenario/pedestrian/pedestrian.kbs --rule 01_intersecting_vru --inds vehicle vulnerable_pedestrian --output Lean_reasoner/output/test_generate.lean
```

## How It Works

1. **Parse**: Python uses `owl_parser` to load `.kbs` (temporal frames).
2. **Pre-filter**: For each rule, Python checks which individuals match the required parameter types based on `TrafficTBox` definitions.
3. **Generate**: Python creates a minimal `.lean` file. Instead of all individuals, the generated file only defines the candidate individuals and anything they interact with.
4. **Evaluate**: Python calls `lean --run` and parses the output for `SATISFIED` or `NOT_SATISFIED`.
5. **Report**: Results are aggregated and saved to JSON.
