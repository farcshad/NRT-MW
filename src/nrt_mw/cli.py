"""Command-line interface for generation, audit, and paired rendering."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Sequence

from .audit import audit_file
from .conditions import CONDITIONS, render_condition
from .generation import generate_dataset, read_jsonl, write_jsonl
from .schemas.convergence import SCHEMA_ID


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="nrt-mw")
    subparsers = parser.add_subparsers(dest="command", required=True)

    generate = subparsers.add_parser("generate", help="generate canonical JSONL")
    generate.add_argument("--schema", choices=("convergence",), default="convergence")
    generate.add_argument("--count", type=int, required=True)
    generate.add_argument("--seed", type=int, required=True)
    generate.add_argument("--output", type=Path, required=True)

    audit = subparsers.add_parser("audit", help="audit canonical JSONL")
    audit.add_argument("dataset", type=Path)
    audit.add_argument("--output", type=Path)

    render = subparsers.add_parser("render", help="render an experimental condition")
    render.add_argument("dataset", type=Path)
    render.add_argument("--condition", choices=CONDITIONS, required=True)
    render.add_argument("--output", type=Path, required=True)
    return parser


def _write_rendered(dataset: Path, condition: str, output: Path) -> Path:
    episodes = read_jsonl(dataset)
    if output.suffix.lower() != ".jsonl":
        output.mkdir(parents=True, exist_ok=True)
        destination = output / f"{condition}.jsonl"
    else:
        output.parent.mkdir(parents=True, exist_ok=True)
        destination = output
    with destination.open("w", encoding="utf-8") as handle:
        for episode in episodes:
            record = render_condition(episode, condition)  # type: ignore[arg-type]
            handle.write(json.dumps(record, sort_keys=True) + "\n")
    return destination


def main(argv: Sequence[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    if args.command == "generate":
        episodes, stats = generate_dataset(args.count, args.seed)
        write_jsonl(episodes, args.output, stats)
        print(
            json.dumps(
                {
                    "schema": SCHEMA_ID,
                    "output": str(args.output),
                    "generation": stats.to_dict(),
                },
                indent=2,
                sort_keys=True,
            )
        )
        return 0
    if args.command == "audit":
        report = audit_file(args.dataset)
        rendered = json.dumps(report.to_dict(), indent=2, sort_keys=True) + "\n"
        if args.output:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(rendered, encoding="utf-8")
        print(rendered, end="")
        return 0 if report.ok else 1
    if args.command == "render":
        destination = _write_rendered(
            args.dataset, args.condition, args.output
        )
        print(json.dumps({"output": str(destination)}, indent=2))
        return 0
    raise AssertionError("unreachable")


if __name__ == "__main__":
    sys.exit(main())
