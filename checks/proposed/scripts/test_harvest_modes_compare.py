import importlib.util
import os
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
spec = importlib.util.spec_from_file_location("harvest_check", ROOT / "scripts" / "harvest_check.py")
hc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(hc)

TODAY = "2026-12-06"
START = "<!-- mode-comparison:start -->"
END = "<!-- mode-comparison:end -->"
NOTICE = "MODE COMPARISON: 3 PRs in each mode: propose which mode fits which kind of task (docs/learning/routing.md)"


@pytest.fixture
def learning(tmp_path):
    path = tmp_path / "docs" / "learning"
    path.mkdir(parents=True)
    return path


def write_usage(learning, usage):
    (learning.parent / "USAGE.md").write_text(usage, encoding="utf-8", newline="\n")


def write_counts(learning, normal_count, budget_count=3):
    usage = "| Date | Run | Mode | Claude % | Codex % | My minutes | Fix rounds |\n| --- | --- | --- | --- | --- | --- | --- |\n"
    for mode, count in (("budget", budget_count), ("normal", normal_count)):
        usage += "".join(f"| 2026-12-01 | {mode}-{i} | {mode} | S 0→10 | n/a | 0 | n/a |\n" for i in range(count))
    write_usage(learning, usage)


def test_budget_row_reports_bad_my_minutes(tmp_path, learning):
    write_usage(
        learning,
        "| Date | Run | Mode | Claude % | Codex % | My minutes | Fix rounds | Gate failures | Vibe findings |\n"
        "| --- | --- | --- | --- | --- | --- | --- | --- | --- |\n"
        "| 2026-12-01 | b1 | budget | S 0→10 | n/a | unknown | 0 | ? | ? |\n",
    )

    assert hc.check(tmp_path, TODAY) == [
        "SKIPPED 1 USAGE.md cell(s) not in the agreed format (no alarm checked): 2026-12-01 b1/My minutes 'unknown'"
    ]


@pytest.mark.parametrize("newline", ["\n", "\r\n"], ids=["lf", "crlf"])
def test_mode_table_averages_and_preserves_surrounding_bytes(tmp_path, learning, newline):
    write_usage(
        learning,
        "| Date | Run | Mode | Claude % (session) | Codex % (5h) | My minutes | Fix rounds | "
        "Gate failures | Vibe findings |\n"
        "| --- | --- | --- | --- | --- | --- | --- | --- | --- |\n"
        "| 2026-12-01 | b1 | Budget | T 60M, €6.69, €99 | T 430k | 2 | c1 2, c2 1 | 0 | 1 |\n"
        "| 2026-12-01 | b2 | BUDGET | T 59.6M | 5h 0→10 | 3 | 2 | 1 | 3 |\n"
        "| 2026-12-01 | n1 | NORMAL | S 0→10 | n/a | ? | c1 2, c2 x | 0 | ? |\n"
        "| 2026-12-01 | other | pilot | S 0→10 | n/a | 3 | 0 | 1 | 2 |\n"
        "\n| Date | Run | Mode |\n| --- | --- | --- |\n"
        "| 2026-12-02 | later-table | normal |\n",
    )
    routing = learning / "routing.md"
    before = f"# Routing €{newline}{newline}{START}{newline}".encode()
    after = f"{END}{newline}{newline}# Notes{newline}Keep this line".encode()
    routing.write_bytes(before + f"old comparison{newline}".encode() + after)

    skipped = (
        "SKIPPED 3 USAGE.md cell(s) not in the agreed format (no alarm checked): "
        "2026-12-01 b1/Codex % 'T 430k'; 2026-12-01 n1/Fix rounds 'c1 2, c2 x'; 2026-12-01 n1/My minutes '?'"
    )
    assert hc.check(tmp_path, TODAY) == [skipped]
    comparison = (
        "| Mode | PRs | Claude tokens | Euros | Codex tokens | My minutes | Fix rounds | Gate failures | Vibe findings |\n"
        "| --- | --- | --- | --- | --- | --- | --- | --- | --- |\n"
        "| budget | 2 | 59.80M | €6.69 (n=1) | 0.43M (n=1) | 2.5 | 2.5 | 0.5 | 2 |\n"
        "| normal | 1 | n/a | n/a | n/a | n/a | n/a | 0 | n/a |\n"
    )
    assert routing.read_bytes() == before + comparison.replace("\n", newline).encode() + after
    os.utime(routing, (1_000_000_000, 1_000_000_000))
    original_mtime = routing.stat().st_mtime_ns
    assert hc.check(tmp_path, TODAY) == []
    assert routing.stat().st_mtime_ns == original_mtime


def test_mode_table_rounds_average_to_one_decimal(tmp_path, learning):
    write_usage(
        learning,
        "| Date | Run | Mode | Claude % | Codex % | My minutes | Fix rounds |\n"
        "| --- | --- | --- | --- | --- | --- | --- |\n"
        "| 2026-12-01 | b1 | budget | S 0→10 | n/a | 1 | n/a |\n"
        "| 2026-12-01 | b2 | budget | S 0→10 | n/a | 1.5 | n/a |\n",
    )
    routing = learning / "routing.md"
    routing.write_text(f"{START}\n{END}\n", encoding="utf-8", newline="\n")

    assert hc.check(tmp_path, TODAY) == []
    budget, _ = hc.table(routing.read_text(encoding="utf-8"), "Mode")
    assert budget["My minutes"] == "1.2"


@pytest.mark.parametrize(
    "routing_text", ["No markers\n", f"{START}\n", f"{END}\n{START}\n", f"inline {START}\n{END}\n"]
)
def test_routing_requires_ordered_marker_lines(tmp_path, learning, routing_text):
    write_counts(learning, normal_count=2)
    routing = learning / "routing.md"
    routing.write_text(routing_text, encoding="utf-8", newline="\n")

    assert hc.check(tmp_path, TODAY) == []
    assert routing.read_bytes() == routing_text.encode()
    assert not (learning / "alarms.md").exists()


def test_both_modes_get_a_row_when_only_one_has_data(tmp_path, learning):
    write_counts(learning, normal_count=0)
    routing = learning / "routing.md"
    routing.write_text(f"{START}\n{END}\n", encoding="utf-8", newline="\n")

    assert hc.check(tmp_path, TODAY) == []
    assert routing.read_text(encoding="utf-8").splitlines()[3:5] == [
        "| budget | 3 | n/a | n/a | n/a | 0 | n/a | n/a | n/a |",
        "| normal | 0 | n/a | n/a | n/a | n/a | n/a | n/a | n/a |",
    ]


def test_dry_run_reports_threshold_without_writing(tmp_path, learning):
    write_counts(learning, normal_count=3)
    routing = learning / "routing.md"
    original = f"{START}\nold comparison\n{END}\n"
    routing.write_text(original, encoding="utf-8", newline="\n")

    assert hc.check(tmp_path, TODAY, write=False) == [NOTICE]
    assert routing.read_bytes() == original.encode()
    assert not (learning / "alarms.md").exists()


@pytest.mark.parametrize("budget_count", [0, 1, 2])
def test_threshold_requires_three_budget_rows(tmp_path, learning, budget_count):
    write_counts(learning, normal_count=3, budget_count=budget_count)

    assert hc.check(tmp_path, TODAY) == []


def test_threshold_fires_once_without_routing_file(tmp_path, learning):
    learning.rmdir()
    write_counts(learning, normal_count=2)
    alarms = learning / "alarms.md"
    assert hc.check(tmp_path, TODAY) == []
    assert not alarms.exists()

    write_counts(learning, normal_count=3)
    assert hc.check(tmp_path, TODAY) == [NOTICE]
    assert hc.check(tmp_path, "2026-12-07") == []
    assert not (learning / "routing.md").exists()
    expected_row = (
        "| 2026-12-06 | mode-comparison | 3-per-mode | 3 PRs in each mode: propose which mode fits which kind of task "
        "(docs/learning/routing.md) |"
    )
    lines = alarms.read_text(encoding="utf-8").splitlines()
    assert [line for line in lines if "| mode-comparison |" in line] == [expected_row]
