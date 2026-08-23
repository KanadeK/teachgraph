from __future__ import annotations

import json
from pathlib import Path

import pytest

from teachgraph.cli import main
from teachgraph.render import ARTIFACT_NAMES

ROOT = Path(__file__).resolve().parents[1]
VALID_EXAMPLE = ROOT / "examples" / "lantern-ferry.json"


def test_check_accepts_original_example(capsys: pytest.CaptureFixture[str]) -> None:
    status = main(["check", str(VALID_EXAMPLE)])

    captured = capsys.readouterr()
    assert status == 0
    assert "OK" in captured.out
    assert "12 rules" in captured.out
    assert captured.err == ""


def test_build_writes_exact_artifacts_and_manifest(tmp_path: Path) -> None:
    output = tmp_path / "guide"

    status = main(["build", str(VALID_EXAMPLE), "--out", str(output), "--profile", "first-game"])

    assert status == 0
    assert tuple(sorted(path.name for path in output.iterdir())) == tuple(sorted(ARTIFACT_NAMES))
    manifest = json.loads((output / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["profile"] == "first-game"
    assert "festival_bonus" not in manifest["rule_order"]
    assert "storm_current" not in manifest["rule_order"]


@pytest.mark.parametrize(
    ("fixture", "code"),
    [
        ("invalid-cycle.json", "E_DEPENDENCY_CYCLE"),
        ("invalid-unknown-term.json", "E_UNKNOWN_TERM"),
        ("invalid-tier-dependency.json", "E_TIER_DEPENDENCY"),
    ],
)
def test_check_reports_documented_failure_fixture(
    fixture: str, code: str, capsys: pytest.CaptureFixture[str]
) -> None:
    status = main(["check", str(ROOT / "examples" / fixture)])

    captured = capsys.readouterr()
    assert status == 1
    assert code in captured.err
    assert captured.out == ""


def test_strict_mode_turns_warning_into_failure(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    document = json.loads(VALID_EXAMPLE.read_text(encoding="utf-8"))
    del document["rules"][0]["reminder"]
    source = tmp_path / "warning.json"
    source.write_text(json.dumps(document), encoding="utf-8")

    status = main(["check", str(source), "--strict"])

    captured = capsys.readouterr()
    assert status == 1
    assert "W_NO_REMINDER" in captured.err


def test_build_refuses_to_touch_nonempty_output_directory(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    output = tmp_path / "existing"
    output.mkdir()
    sentinel = output / "keep.txt"
    sentinel.write_text("keep", encoding="utf-8")

    status = main(["build", str(VALID_EXAMPLE), "--out", str(output)])

    captured = capsys.readouterr()
    assert status == 1
    assert "E_OUTPUT_NOT_EMPTY" in captured.err
    assert sentinel.read_text(encoding="utf-8") == "keep"
    assert tuple(output.iterdir()) == (sentinel,)


def test_version_flag_uses_package_version(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as raised:
        main(["--version"])

    assert raised.value.code == 0
    assert capsys.readouterr().out.strip() == "teachgraph 0.1.0"
