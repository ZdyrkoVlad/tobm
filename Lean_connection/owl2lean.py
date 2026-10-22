#!/usr/bin/env python3
"""
owl2lean.py - Main CLI and Pipeline Orchestrator for OWL to Lean 4 Translation & Verification.

Commands:
  translate: Convert OWL/RDF file to Lean 4 source (.lean)
  verify:    Convert OWL and immediately run Lean 4 typechecker/prover to approve entailments
  batch:     Process a .kbs file (list of snapshot OWL files) in batch
  tbox:      Extract and translate only TBox (classes, relations, subsumptions)
"""

from __future__ import annotations
import argparse
import os
import sys
import json
from pathlib import Path
from typing import Optional, List

# Allow relative and absolute imports
sys.path.insert(0, str(Path(__file__).parent.parent))
try:
    from Lean_connection.owl_parser import OWLParser, load_ontology, OntologyModel
    from Lean_connection.lean_generator import LeanGenerator
    from Lean_connection.query_generator import QueryGenerator
    from Lean_connection.verify import LeanVerifier, VerificationResult
except ImportError:
    from owl_parser import OWLParser, load_ontology, OntologyModel
    from lean_generator import LeanGenerator
    from query_generator import QueryGenerator
    from verify import LeanVerifier, VerificationResult


def cmd_translate(args):
    """Handles the 'translate' subcommand."""
    print(f"[*] Loading ontology: {args.owl_file}")
    if args.scenery:
        print(f"[*] Incorporating scenery TBox: {args.scenery}")

    model = load_ontology(args.owl_file, args.scenery)
    summary = model.summary()
    print(f"[+] Loaded model: {summary['classes']} classes, {summary['subclass_axioms']} subclasses, "
          f"{summary['individuals']} individuals, {summary['property_assertions']} property assertions.")

    generator = LeanGenerator(mode=args.mode, namespace=args.namespace)
    queries = None if args.queries else []
    lean_code = generator.generate(
        model,
        queries=queries,
        max_individuals=args.max_individuals,
        max_facts=args.max_facts
    )

    if args.output:
        out_dir = os.path.dirname(args.output)
        if out_dir and not os.path.exists(out_dir):
            os.makedirs(out_dir, exist_ok=True)
        with open(args.output, "w", encoding="utf-8") as f:
            f.write(lean_code)
        print(f"[✓] Lean 4 code written to: {args.output}")
    else:
        print("\n" + lean_code)


def cmd_verify(args):
    """Handles the 'verify' subcommand."""
    print(f"[*] Loading ontology for verification: {args.owl_file}")
    model = load_ontology(args.owl_file, args.scenery)
    summary = model.summary()
    print(f"[+] Model summary: {summary['classes']} classes, {summary['individuals']} individuals, "
          f"{summary['subclass_axioms']} subclass axioms.")

    generator = LeanGenerator(mode=args.mode, namespace=args.namespace)
    lean_code = generator.generate(
        model,
        queries=None,
        max_individuals=args.max_individuals,
        max_facts=args.max_facts
    )

    out_file = args.output or f"/tmp/{Path(args.owl_file).stem}.lean"
    out_dir = os.path.dirname(out_file)
    if out_dir and not os.path.exists(out_dir):
        os.makedirs(out_dir, exist_ok=True)
    with open(out_file, "w", encoding="utf-8") as f:
        f.write(lean_code)
    print(f"[*] Lean 4 file: {out_file}")

    print("[*] Launching Lean 4 verification kernel...")
    verifier = LeanVerifier()
    res = verifier.verify_file(out_file, timeout=args.timeout)

    print("\n" + "=" * 60)
    print("LEAN 4 VERIFICATION REPORT")
    print("=" * 60)
    if res.success:
        print(f"Status:             ✅ APPROVED / ENTAILMENTS PROVED")
        print(f"Theorems Verified:  {len(res.proved_theorems)}")
        for thm in res.proved_theorems:
            print(f"   • {thm}")
        print(f"Verification Time:  {res.duration_sec:.2f} seconds")
    else:
        print(f"Status:             ❌ VERIFICATION FAILED / UNPROVED")
        print(f"Errors detected:    {len(res.errors)}")
        for err in res.errors:
            print(f"   ! {err}")
        if res.stderr and not res.errors:
            print(f"Details:\n{res.stderr}")
    print("=" * 60 + "\n")

    if args.json_report:
        j_dir = os.path.dirname(args.json_report)
        if j_dir and not os.path.exists(j_dir):
            os.makedirs(j_dir, exist_ok=True)
        report = res.summary()
        report["owl_file"] = args.owl_file
        report["lean_file"] = out_file
        with open(args.json_report, "w", encoding="utf-8") as jf:
            json.dump(report, jf, indent=2)
        print(f"[+] JSON report saved to: {args.json_report}")

    return 0 if res.success else 1


def cmd_batch(args):
    """Handles the 'batch' subcommand for .kbs files."""
    if not os.path.exists(args.kbs_file):
        print(f"Error: KBS file not found: {args.kbs_file}", file=sys.stderr)
        return 1

    kbs_dir = Path(args.kbs_file).parent
    with open(args.kbs_file, "r") as f:
        snapshot_files = [line.strip() for line in f if line.strip().endswith(".owl")]

    if args.limit:
        snapshot_files = snapshot_files[:args.limit]

    out_dir = Path(args.output_dir or (kbs_dir / "lean_output"))
    out_dir.mkdir(parents=True, exist_ok=True)

    print(f"[*] Processing {len(snapshot_files)} snapshot(s) from {args.kbs_file}")
    verifier = LeanVerifier() if args.verify else None
    results = []

    for idx, snap in enumerate(snapshot_files, start=1):
        snap_path = kbs_dir / snap
        out_lean = out_dir / f"{snap_path.stem}.lean"
        print(f"[{idx}/{len(snapshot_files)}] Translating {snap} -> {out_lean.name}")

        model = load_ontology(str(snap_path), args.scenery)
        queries = None if args.verify else []

        gen = LeanGenerator(mode=args.mode)
        code = gen.generate(
            model,
            queries=queries,
            max_individuals=args.max_individuals,
            max_facts=args.max_facts
        )
        with open(out_lean, "w", encoding="utf-8") as f:
            f.write(code)

        if args.verify:
            v_res = verifier.verify_file(str(out_lean))
            status_str = "✅ APPROVED" if v_res.success else "❌ FAILED"
            print(f"      Verification: {status_str} ({v_res.duration_sec:.2f}s)")
            results.append({"file": snap, "success": v_res.success, "time": v_res.duration_sec})

    print(f"\n[✓] Batch translation complete. Generated files in: {out_dir}")
    if args.verify:
        passed = sum(1 for r in results if r["success"])
        print(f"[+] Verification Summary: {passed}/{len(results)} snapshots approved by Lean 4.")
    return 0


def cmd_tbox(args):
    """Translates TBox classes and hierarchies only."""
    print(f"[*] Extracting TBox from: {args.owl_file}")
    model = load_ontology(args.owl_file)
    # Strip individuals and assertions
    model.individuals.clear()
    model.class_assertions.clear()
    model.property_assertions.clear()

    q_gen = QueryGenerator(mode=args.mode)
    queries = q_gen.generate_subsumption_transitivity(model, limit=10)

    gen = LeanGenerator(mode=args.mode, namespace="AutoTBox")
    code = gen.generate(model, queries=queries)

    if args.output:
        out_dir = os.path.dirname(args.output)
        if out_dir and not os.path.exists(out_dir):
            os.makedirs(out_dir, exist_ok=True)
        with open(args.output, "w", encoding="utf-8") as f:
            f.write(code)
        print(f"[✓] TBox Lean 4 formalization written to: {args.output}")
    else:
        print("\n" + code)


def cmd_temporal(args):
    """Handles the 'temporal' subcommand for MTCQ / temporal reasoning."""
    try:
        from Lean_connection.temporal_parser import TCQParser, KBSParser
        from Lean_connection.temporal_lean_generator import TemporalLeanGenerator
    except ImportError:
        from temporal_parser import TCQParser, KBSParser
        from temporal_lean_generator import TemporalLeanGenerator
    import glob

    print(f"[*] Loading temporal scenario (KBS): {args.kbs_file}")
    kbs_parser = KBSParser()
    model = kbs_parser.parse_kbs(args.kbs_file, max_frames=args.max_frames)
    print(f"[+] Loaded scenario: {model.total_steps} time steps, {len(model.individuals)} individuals, "
          f"{len(model.classes)} classes.")

    tcq_parser = TCQParser()
    queries = []
    if args.query:
        if not os.path.exists(args.query):
            print(f"[!] Error: Query file not found: {args.query}")
            return 1
        q = tcq_parser.parse_file(args.query)
        queries.append(q)
        print(f"[+] Loaded 1 query: {q.name} ({q.description})")
    else:
        q_dir = args.queries_dir or "queries"
        if os.path.exists(q_dir):
            q_files = sorted(glob.glob(os.path.join(q_dir, "*.tcq")))
            for qf in q_files:
                q = tcq_parser.parse_file(qf)
                queries.append(q)
            print(f"[+] Loaded {len(queries)} queries from {q_dir}/")
        else:
            print(f"[!] Warning: No query specified and directory {q_dir} not found.")

    generator = TemporalLeanGenerator()
    lean_code = generator.generate(
        model,
        queries=queries,
        max_individuals=args.max_individuals,
        verify_theorems=True
    )

    out_path = args.output or "Lean_connection/output/temporal_scene.lean"
    out_dir = os.path.dirname(out_path)
    if out_dir and not os.path.exists(out_dir):
        os.makedirs(out_dir, exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(lean_code)
    print(f"[✓] Generated temporal Lean 4 formalization: {out_path}")

    if args.verify:
        print(f"[*] Running Lean 4 typechecker & model checking engine...")
        verifier = LeanVerifier()
        t_res = verifier.verify_temporal_file(out_path, timeout=args.timeout)
        print(f"[+] Result: success={t_res.success}, elapsed={round(t_res.duration_sec, 2)}s")
        if t_res.theorems_proved:
            print(f"    Theorems verified by kernel ({len(t_res.theorems_proved)}):")
            for thm in t_res.theorems_proved:
                print(f"      ✓ {thm}")
        print("    Query matches:")
        for q_name, matches in t_res.query_matches.items():
            if matches:
                print(f"      ✓ {q_name}: SATISFIED ({len(matches)} match(es))")
                for m in matches:
                    items = ", ".join(f"{k}={v}" for k, v in m.items())
                    print(f"          → {items}")
            else:
                print(f"      - {q_name}: NOT_SATISFIED")

        if args.json_report:
            report_dir = os.path.dirname(args.json_report)
            if report_dir and not os.path.exists(report_dir):
                os.makedirs(report_dir, exist_ok=True)
            with open(args.json_report, "w", encoding="utf-8") as f:
                json.dump(t_res.summary(), f, indent=2)
            print(f"[✓] Verification report saved to: {args.json_report}")

        return 0 if t_res.success else 1
    return 0


def main():
    parser = argparse.ArgumentParser(
        prog="owl2lean",
        description="OWL to Lean 4 Ontology Translator and Entailment Verifier"
    )
    subparsers = parser.add_subparsers(dest="subcommand", required=True)

    # Subcommand: translate
    p_trans = subparsers.add_parser("translate", help="Translate OWL/RDF file to Lean 4")
    p_trans.add_argument("owl_file", type=str, help="Input OWL file (ABox or TBox)")
    p_trans.add_argument("-s", "--scenery", type=str, help="Optional scenery/TBox OWL file to merge")
    p_trans.add_argument("-o", "--output", type=str, help="Output .lean file path")
    p_trans.add_argument("--mode", choices=["minimal", "mathlib"], default="minimal",
                         help="Lean 4 formalization mode (default: minimal)")
    p_trans.add_argument("--queries", action="store_true", help="Include auto-generated entailment theorems")
    p_trans.add_argument("--max-queries", type=int, default=15, help="Maximum number of theorems to generate")
    p_trans.add_argument("--max-individuals", type=int, default=None, help="Limit number of individuals")
    p_trans.add_argument("--max-facts", type=int, default=None, help="Limit number of ABox facts")
    p_trans.add_argument("--namespace", type=str, default="AutoScenario", help="Lean 4 namespace name")
    p_trans.set_defaults(func=cmd_translate)

    # Subcommand: verify
    p_ver = subparsers.add_parser("verify", help="Translate and verify entailments using Lean 4")
    p_ver.add_argument("owl_file", type=str, help="Input OWL file")
    p_ver.add_argument("-s", "--scenery", type=str, help="Optional scenery/TBox OWL file to merge")
    p_ver.add_argument("-o", "--output", type=str, help="Save generated .lean file to this path")
    p_ver.add_argument("--mode", choices=["minimal", "mathlib"], default="minimal", help="Lean 4 formalization mode")
    p_ver.add_argument("--max-queries", type=int, default=10, help="Number of entailment theorems to prove")
    p_ver.add_argument("--max-individuals", type=int, default=None, help="Limit number of individuals")
    p_ver.add_argument("--max-facts", type=int, default=None, help="Limit number of ABox facts")
    p_ver.add_argument("--namespace", type=str, default="AutoScenario", help="Lean 4 namespace name")
    p_ver.add_argument("--timeout", type=int, default=60, help="Lean 4 timeout in seconds")
    p_ver.add_argument("--json-report", type=str, help="Write verification report to JSON file")
    p_ver.set_defaults(func=cmd_verify)

    # Subcommand: batch
    p_batch = subparsers.add_parser("batch", help="Batch translate and/or verify a .kbs scenario sequence")
    p_batch.add_argument("kbs_file", type=str, help="Input .kbs scenario file")
    p_batch.add_argument("-s", "--scenery", type=str, help="Scenery OWL file to merge with each snapshot")
    p_batch.add_argument("-d", "--output-dir", type=str, help="Output directory for .lean files")
    p_batch.add_argument("--mode", choices=["minimal", "mathlib"], default="minimal", help="Formalization mode")
    p_batch.add_argument("--limit", type=int, default=None, help="Limit number of snapshots to process")
    p_batch.add_argument("--verify", action="store_true", help="Run Lean 4 verification on each file")
    p_batch.add_argument("--max-queries", type=int, default=5, help="Number of theorems per file")
    p_batch.add_argument("--max-individuals", type=int, default=50, help="Limit individuals per snapshot")
    p_batch.add_argument("--max-facts", type=int, default=200, help="Limit facts per snapshot")
    p_batch.set_defaults(func=cmd_batch)

    # Subcommand: tbox
    p_tbox = subparsers.add_parser("tbox", help="Translate only TBox classes and hierarchies")
    p_tbox.add_argument("owl_file", type=str, help="Input OWL ontology file (scenery or TBox)")
    p_tbox.add_argument("-o", "--output", type=str, help="Output .lean file path")
    p_tbox.add_argument("--mode", choices=["minimal", "mathlib"], default="minimal", help="Formalization mode")
    p_tbox.set_defaults(func=cmd_tbox)

    # Subcommand: temporal
    p_temp = subparsers.add_parser("temporal", help="Translate and verify temporal queries (.tcq) over .kbs scenario")
    p_temp.add_argument("kbs_file", type=str, help="Input .kbs scenario file")
    p_temp.add_argument("-q", "--query", type=str, help="Specific .tcq query file to evaluate")
    p_temp.add_argument("--queries-dir", type=str, default="queries", help="Directory with .tcq query files (default: queries)")
    p_temp.add_argument("-o", "--output", type=str, help="Output .lean file path")
    p_temp.add_argument("--verify", action="store_true", help="Run Lean 4 kernel verification and model checking")
    p_temp.add_argument("--max-frames", type=int, default=None, help="Limit number of time frames from .kbs")
    p_temp.add_argument("--max-individuals", type=int, default=100, help="Limit number of individuals")
    p_temp.add_argument("--timeout", type=int, default=120, help="Lean 4 execution timeout in seconds")
    p_temp.add_argument("--json-report", type=str, help="Write verification report to JSON file")
    p_temp.set_defaults(func=cmd_temporal)

    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main() or 0)
