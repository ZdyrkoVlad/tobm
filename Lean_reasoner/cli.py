"""
cli.py — CLI entry point for the Lean_reasoner hybrid ontology reasoner.

Usage:
    python -m Lean_reasoner.cli reason <kbs_file> --queries-dir <dir> [--output <json>]
    python -m Lean_reasoner.cli reason <kbs_file> --query <tcq_file> [--output <json>]
    python -m Lean_reasoner.cli generate <kbs_file> --rule <rule_name> --inds <ind1> <ind2>
"""

from __future__ import annotations
import argparse
import os
import sys

# Add parent to path for imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))


def cmd_reason(args: argparse.Namespace):
    """Run full reasoning pipeline."""
    from Lean_reasoner.reasoner import LeanReasoner

    reasoner = LeanReasoner(
        timeout=args.timeout,
        verbose=not args.quiet,
    )

    query_files = [args.query] if args.query else None
    queries_dir = args.queries_dir

    if not query_files and not queries_dir:
        # Default to queries/ directory
        default_dir = os.path.join(os.path.dirname(__file__), "..", "queries")
        if os.path.isdir(default_dir):
            queries_dir = default_dir
        else:
            print("[ERROR] No queries specified. Use --queries-dir or --query.")
            sys.exit(1)

    report = reasoner.run_reasoning(
        kbs_path=args.kbs_file,
        queries_dir=queries_dir,
        query_files=query_files,
        max_frames=args.max_frames,
        output_json=args.output,
    )

    # Exit code: 0 if any rule satisfied, 1 if none
    sys.exit(0 if report.satisfied_queries else 1)


def cmd_generate(args: argparse.Namespace):
    """Generate a minimal Lean file for inspection (does not run it)."""
    from Lean_reasoner.abox_extractor import ABoxExtractor
    from Lean_reasoner.lean_caller import LeanCaller

    extractor = ABoxExtractor()
    caller = LeanCaller()

    scenario = extractor.extract_scenario(args.kbs_file, max_frames=args.max_frames)

    lean_code = caller.generate_minimal_lean(
        scenario=scenario,
        rule_name=args.rule,
        candidate_inds=args.inds,
    )

    if args.output:
        with open(args.output, "w", encoding="utf-8") as f:
            f.write(lean_code)
        print(f"[✓] Generated Lean file: {args.output}")
    else:
        print(lean_code)


def main():
    parser = argparse.ArgumentParser(
        prog="Lean_reasoner",
        description="Hybrid Python↔Lean ontology reasoner for A.U.T.O. traffic ontology"
    )
    subparsers = parser.add_subparsers(dest="command", help="Command to run")

    # --- reason ---
    p_reason = subparsers.add_parser("reason", help="Run reasoning over a scenario")
    p_reason.add_argument("kbs_file", help="Path to .kbs file")
    p_reason.add_argument("--queries-dir", help="Directory with .tcq files")
    p_reason.add_argument("--query", help="Single .tcq file path")
    p_reason.add_argument("--output", "-o", help="Output JSON report path")
    p_reason.add_argument("--max-frames", type=int, help="Limit number of frames")
    p_reason.add_argument("--timeout", type=int, default=30, help="Lean timeout per call (sec)")
    p_reason.add_argument("--quiet", "-q", action="store_true", help="Suppress verbose output")
    p_reason.set_defaults(func=cmd_reason)

    # --- generate ---
    p_gen = subparsers.add_parser("generate", help="Generate a minimal Lean file for inspection")
    p_gen.add_argument("kbs_file", help="Path to .kbs file")
    p_gen.add_argument("--rule", required=True, help="Rule name (e.g. 01_intersecting_vru)")
    p_gen.add_argument("--inds", nargs="+", required=True, help="Individual names")
    p_gen.add_argument("--output", "-o", help="Output Lean file path")
    p_gen.add_argument("--max-frames", type=int, help="Limit number of frames")
    p_gen.set_defaults(func=cmd_generate)

    args = parser.parse_args()
    if not args.command:
        parser.print_help()
        sys.exit(1)

    args.func(args)


if __name__ == "__main__":
    main()
