"""Chess clock: parse, tick, increment, flag. Pure functions, no match."""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT]

from qchess.clock import commit_ply, halt, parse_clock, result_on_flag, snapshot, start, tick


def test_parse_clock_minutes_and_increment():
    assert parse_clock("10+5") == (600.0, 5.0)
    assert parse_clock("3") == (180.0, 0.0)
    assert parse_clock("0.5+1") == (30.0, 1.0)
    assert parse_clock(None) is None
    assert parse_clock("off") is None
    assert parse_clock("") is None


def test_parse_clock_rejects_non_positive_main():
    try:
        parse_clock("-1+0")
    except ValueError:
        return
    raise AssertionError("expected ValueError")


def test_tick_spends_only_the_running_side():
    clock = start(60, 0, now=0, turn="white")
    clock = tick(clock, now=4)
    assert clock["white"] == 56
    assert clock["black"] == 60
    assert clock["flag"] is None


def test_tick_flags_at_zero():
    clock = start(10, 0, now=0, turn="black")
    clock = tick(clock, now=11)
    assert clock["flag"] == "black"
    assert clock["black"] == 0
    assert clock["running"] is False
    assert result_on_flag("black") == "1-0"
    assert result_on_flag("white") == "0-1"


def test_commit_ply_increments_and_switches():
    clock = start(60, 5, now=0, turn="white")
    clock = commit_ply(clock, now=4, turn_after="black")
    assert clock["white"] == 61  # 60 - 4 + 5
    assert clock["black"] == 60
    assert clock["turn"] == "black"
    assert clock["running"] is True
    clock = tick(clock, now=6)
    assert clock["black"] == 58
    assert clock["white"] == 61


def test_commit_ply_on_game_over_halts():
    clock = start(30, 2, now=0, turn="white")
    clock = commit_ply(clock, now=1, turn_after="black", over=True)
    assert clock["white"] == 31
    assert clock["running"] is False
    later = tick(clock, now=20)
    assert later["white"] == 31
    assert later["black"] == 30


def test_halt_freezes_remaining_time():
    clock = start(20, 0, now=0, turn="white")
    clock = halt(clock, now=5)
    clock = tick(clock, now=50)
    assert clock["white"] == 15
    assert clock["running"] is False


def test_snapshot_reports_running_side_and_flag():
    clock = start(10, 1, now=100, turn="white")
    snap = snapshot(clock, now=103)
    assert snap["white"] == 7
    assert snap["black"] == 10
    assert snap["running"] == "white"
    assert snap["flag"] is None
    assert snap["increment"] == 1
    flagged = snapshot(tick(clock, now=111), now=111)
    assert flagged["flag"] == "white"
    assert flagged["running"] is None
    assert flagged["white"] == 0
