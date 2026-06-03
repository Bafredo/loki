from __future__ import annotations

import argparse
from pathlib import Path

from .pipeline import run_pipeline


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="loki-recon", description="Run the Loki reconciliation foundation pipeline")
    parser.add_argument("--inventory", type=Path, default=Path("original_inventory.csv"))
    parser.add_argument("--events", type=Path, default=Path("original_events.csv"))
    parser.add_argument("--policy", type=Path, default=Path("original_policy.json"))
    parser.add_argument("--output-dir", type=Path, default=Path("outputs"))
    parser.add_argument("--no-output", action="store_true", help="Run the pipeline without writing files")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    output_dir = None if args.no_output else args.output_dir
    result = run_pipeline(args.inventory, args.events, args.policy, output_dir=output_dir)
    print(
        f"accepted_events={len(result.canonical_events)} rejected_records={len(result.rejected_events)} "
        f"abnormal_records={result.profile['abnormal_record_count']}"
    )
    return 0

