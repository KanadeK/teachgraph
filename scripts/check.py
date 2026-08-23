"""Run the complete local and CI release gate."""

from __future__ import annotations

import json
import os
import shlex
import subprocess
import sys
import tarfile
import tempfile
import zipfile
from pathlib import Path

from teachgraph import __version__
from teachgraph.render import ARTIFACT_NAMES

ROOT = Path(__file__).resolve().parents[1]
VALID_EXAMPLE = ROOT / "examples" / "lantern-ferry.json"
INVALID_EXAMPLES = {
    "invalid-cycle.json": "E_DEPENDENCY_CYCLE",
    "invalid-unknown-term.json": "E_UNKNOWN_TERM",
    "invalid-tier-dependency.json": "E_TIER_DEPENDENCY",
}


def run(*command: str) -> None:
    print(f"+ {shlex.join(command)}", flush=True)
    subprocess.run(command, cwd=ROOT, check=True)


def expect_failure(command: list[str], expected_code: str) -> None:
    print(f"+ {shlex.join(command)}  # expect {expected_code}", flush=True)
    completed = subprocess.run(command, cwd=ROOT, text=True, capture_output=True, check=False)
    if completed.returncode != 1 or expected_code not in completed.stderr:
        raise RuntimeError(
            f"expected exit 1 with {expected_code}; got {completed.returncode}: "
            f"{completed.stderr.strip()}"
        )


def main() -> int:
    run("uv", "lock", "--check")
    run("uv", "run", "--no-sync", "ruff", "format", "--check", "src", "tests", "scripts")
    run("uv", "run", "--no-sync", "ruff", "check", "src", "tests", "scripts")
    run("uv", "run", "--no-sync", "mypy", "src")
    with tempfile.TemporaryDirectory(prefix="teachgraph-pytest-") as pytest_directory:
        run(
            "uv",
            "run",
            "--no-sync",
            "pytest",
            "--basetemp",
            pytest_directory,
            "--cov=teachgraph",
            "--cov-branch",
            "--cov-report=term-missing",
        )
    run(sys.executable, "-m", "teachgraph", "check", str(VALID_EXAMPLE), "--strict")
    for filename, code in INVALID_EXAMPLES.items():
        expect_failure(
            [sys.executable, "-m", "teachgraph", "check", str(ROOT / "examples" / filename)],
            code,
        )

    with tempfile.TemporaryDirectory(prefix="teachgraph-check-") as raw_directory:
        temporary = Path(raw_directory)
        built_directories: dict[str, Path] = {}
        for profile in ("first-game", "standard", "complete"):
            output = temporary / profile
            run(
                sys.executable,
                "-m",
                "teachgraph",
                "build",
                str(VALID_EXAMPLE),
                "--out",
                str(output),
                "--profile",
                profile,
                "--strict",
            )
            if tuple(sorted(path.name for path in output.iterdir())) != tuple(
                sorted(ARTIFACT_NAMES)
            ):
                raise RuntimeError(f"{profile}: artifact set does not match the public contract")
            manifest = json.loads((output / "manifest.json").read_text(encoding="utf-8"))
            if manifest["profile"] != profile:
                raise RuntimeError(f"{profile}: manifest recorded the wrong profile")
            built_directories[profile] = output

        repeat = temporary / "standard-repeat"
        run(
            sys.executable,
            "-m",
            "teachgraph",
            "build",
            str(VALID_EXAMPLE),
            "--out",
            str(repeat),
            "--profile",
            "standard",
            "--strict",
        )
        for filename in ARTIFACT_NAMES:
            if (built_directories["standard"] / filename).read_bytes() != (
                repeat / filename
            ).read_bytes():
                raise RuntimeError(f"{filename}: repeated build was not deterministic")

        packages = temporary / "packages"
        run("uv", "build", "--out-dir", str(packages))
        wheel = packages / f"teachgraph-{__version__}-py3-none-any.whl"
        source = packages / f"teachgraph-{__version__}.tar.gz"
        if not wheel.is_file() or not source.is_file():
            raise RuntimeError("uv build did not create the expected wheel and source archive")

        with zipfile.ZipFile(wheel) as archive:
            if "teachgraph/cli.py" not in archive.namelist():
                raise RuntimeError("wheel does not contain teachgraph/cli.py")
        with tarfile.open(source, "r:gz") as archive:
            suffixes = {Path(name).as_posix() for name in archive.getnames()}
            expected_suffix = f"teachgraph-{__version__}/src/teachgraph/parser.py"
            if expected_suffix not in suffixes:
                raise RuntimeError("source archive does not contain the parser")

        environment = temporary / "wheel-smoke"
        run("uv", "venv", "--python", sys.executable, str(environment))
        python = environment / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
        console = environment / ("Scripts/teachgraph.exe" if os.name == "nt" else "bin/teachgraph")
        run("uv", "pip", "install", "--offline", "--python", str(python), str(wheel))
        run(str(console), "--version")
        run(str(console), "check", str(VALID_EXAMPLE), "--strict")
        installed_output = temporary / "installed-output"
        run(
            str(console),
            "build",
            str(VALID_EXAMPLE),
            "--out",
            str(installed_output),
            "--profile",
            "complete",
            "--strict",
        )
        installed_manifest = json.loads(
            (installed_output / "manifest.json").read_text(encoding="utf-8")
        )
        if installed_manifest["compiler"]["version"] != __version__:
            raise RuntimeError("installed wheel emitted the wrong compiler version")

    print(f"TeachGraph {__version__} release gate: PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
