"""TeachGraph command-line interface."""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import cast

from teachgraph import __version__
from teachgraph.compiler import compile_spec
from teachgraph.diagnostics import Diagnostic
from teachgraph.model import Profile
from teachgraph.parser import load_spec
from teachgraph.render import render_artifacts


def _emit(diagnostics: tuple[Diagnostic, ...]) -> None:
    for diagnostic in diagnostics:
        print(diagnostic, file=sys.stderr)


def _check(source: Path, *, strict: bool) -> int:
    parsed = load_spec(source)
    _emit(parsed.diagnostics)
    if parsed.spec is None:
        return 1

    compiled = compile_spec(parsed.spec, "complete")
    _emit(compiled.diagnostics)
    if compiled.guide is None or (strict and compiled.diagnostics):
        return 1

    warning_count = sum(item.severity == "WARNING" for item in compiled.diagnostics)
    suffix = f", {warning_count} warning(s)" if warning_count else ""
    print(f"OK {source}: {len(parsed.spec.rules)} rules, {len(parsed.spec.terms)} terms{suffix}")
    return 0


def _output_error(code: str, path: Path, message: str) -> int:
    _emit((Diagnostic("ERROR", code, "--out", f"{message}: '{path}'."),))
    return 1


def _build(source: Path, output: Path, profile: Profile, *, strict: bool) -> int:
    parsed = load_spec(source)
    _emit(parsed.diagnostics)
    if parsed.spec is None:
        return 1

    compiled = compile_spec(parsed.spec, profile)
    _emit(compiled.diagnostics)
    if compiled.guide is None or (strict and compiled.diagnostics):
        return 1

    artifacts = render_artifacts(compiled.guide)
    try:
        if output.exists():
            if not output.is_dir() or any(output.iterdir()):
                return _output_error(
                    "E_OUTPUT_NOT_EMPTY",
                    output,
                    "Output path must be an absent or empty directory",
                )
        else:
            output.mkdir(parents=True)
        for filename, content in artifacts.items():
            (output / filename).write_text(content, encoding="utf-8", newline="\n")
    except OSError:
        return _output_error("E_OUTPUT_IO", output, "Could not write output directory")

    print(f"Built {len(artifacts)} artifacts in {output}")
    return 0


def _argument_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="teachgraph",
        description="Compile dependency-aware board-game teaching guides.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    subparsers = parser.add_subparsers(dest="command", required=True)

    check = subparsers.add_parser("check", help="validate a rules specification")
    check.add_argument("spec", type=Path, help="UTF-8 TeachGraph JSON file")
    check.add_argument("--strict", action="store_true", help="fail when warnings are present")

    build = subparsers.add_parser("build", help="validate and render teaching artifacts")
    build.add_argument("spec", type=Path, help="UTF-8 TeachGraph JSON file")
    build.add_argument("--out", type=Path, required=True, help="absent or empty output directory")
    build.add_argument(
        "--profile",
        choices=("first-game", "standard", "complete"),
        default="standard",
        help="rule tiers to include (default: standard)",
    )
    build.add_argument("--strict", action="store_true", help="fail when warnings are present")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Run the CLI and return a process exit status."""

    arguments = _argument_parser().parse_args(argv)
    if arguments.command == "check":
        return _check(cast(Path, arguments.spec), strict=cast(bool, arguments.strict))
    return _build(
        cast(Path, arguments.spec),
        cast(Path, arguments.out),
        cast(Profile, arguments.profile),
        strict=cast(bool, arguments.strict),
    )


def entrypoint() -> None:
    """Console-script entry point."""

    raise SystemExit(main())
