import pytest

from scripts import harvest_check

TODAY = "2026-12-06"
RUN_HEADER = "| Date | Run | Claude % | Codex % | Fix rounds | My minutes |\n| --- | --- | --- | --- | --- | --- |\n"
SESSION_HEADER = "\n## Sessions\n\n| Date | Session | Starting overhead (tokens) |\n| --- | --- | --- |\n"


def write_usage(root, *, runs, sessions=""):
    docs = root / "docs"
    docs.mkdir(exist_ok=True)
    (docs / "USAGE.md").write_text(RUN_HEADER + runs + SESSION_HEADER + sessions, encoding="utf-8", newline="\n")


def test_unknown_counts_by_column_and_is_never_logged(tmp_path, capsys):
    log = tmp_path / "docs/learning/alarms.md"
    log.parent.mkdir(parents=True)
    original = b"| Date | Alarm | Subject | Message |\n| --- | --- | --- | --- |\n"
    log.write_bytes(original)
    write_usage(
        tmp_path,
        runs=(
            "| 2026-12-01 | baseline | S 0->10 | 5h 0->10 | 0 | 0 |\n"
            "| 2026-12-02 | missing |   UnKnOwN   |   UNKNOWN  |  unknown   | 0 |\n"
            "| 2026-12-03 | partial | UNKNOWN | n/a | n/a | 0 |\n"
            "| 2026-12-04 | next | S 0->14 | 5h 0->14 | 0 | 0 |\n"
        ),
        sessions=("| 2026-12-02 | a |  unknown  |\n| 2026-12-03 | b |  UNKNOWN  |\n| 2026-12-04 | c |  UnKnOwN  |\n"),
    )
    expected = "UNKNOWN usage cells per column: Claude % 2, Codex % 1, Fix rounds 1, Starting overhead 3 (not alarms)"
    assert harvest_check.check(tmp_path, TODAY) == [expected]
    assert log.read_bytes() == original
    assert harvest_check.main(["--root", str(tmp_path), "--date", TODAY, "--dry-run"]) == 0
    assert capsys.readouterr().out == expected + "\n"

    write_usage(tmp_path, runs="| 2026-12-03 | measured | S 0->10 | n/a | n/a | 0 |\n")
    assert harvest_check.check(tmp_path, TODAY) == []


@pytest.mark.parametrize("minutes", ["unknown", "n/a", "about ten"])
def test_bad_minutes_still_skipped_with_unknown_elsewhere(tmp_path, minutes):
    write_usage(tmp_path, runs=f"| 2026-12-01 | run | unknown | n/a | n/a | {minutes} |\n")
    lines = harvest_check.check(tmp_path, TODAY)
    skipped = (
        f"SKIPPED 1 USAGE.md cell(s) not in the agreed format (no alarm checked): 2026-12-01 run/My minutes '{minutes}'"
    )
    assert [line for line in lines if line.startswith("SKIPPED")] == [skipped]
    assert [line for line in lines if line.startswith("UNKNOWN")] == [
        "UNKNOWN usage cells per column: Claude % 1, Codex % 0, Fix rounds 0, Starting overhead 0 (not alarms)"
    ]
    log = tmp_path / "docs/learning/alarms.md"
    assert log.read_text(encoding="utf-8").splitlines()[-1] == (
        f"| {TODAY} | skipped-cell | 2026-12-01 run/My minutes | '{minutes}' not in the agreed format |"
    )


def test_unknown_must_be_the_whole_cell_and_does_not_expand_na(tmp_path):
    write_usage(
        tmp_path,
        runs="| 2026-12-01 | run | n/a | unknown? | unknown | 0 |\n",
        sessions="| 2026-12-02 | a | n/a |\n",
    )
    lines = harvest_check.check(tmp_path, TODAY, write=False)
    skipped = (
        "SKIPPED 3 USAGE.md cell(s) not in the agreed format (no alarm checked): "
        "2026-12-01 run/Claude % 'n/a'; 2026-12-01 run/Codex % 'unknown?'; 2026-12-02 a/Starting overhead 'n/a'"
    )
    assert [line for line in lines if line.startswith("SKIPPED")] == [skipped]
    assert [line for line in lines if line.startswith("UNKNOWN")] == [
        "UNKNOWN usage cells per column: Claude % 0, Codex % 0, Fix rounds 1, Starting overhead 0 (not alarms)"
    ]
