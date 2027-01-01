"""Chess clocks: parse a time control, tick the side to move, increment on a ply.

Times are seconds. Each function returns a new dict and leaves its argument alone,
so a match can keep one clock value and tests can feed in a fake `now`.
"""
from __future__ import annotations


def parse_clock(spec):
    """'10+5' -> (600.0, 5.0) seconds. None, '', 'off' -> None (clocks disabled)."""
    if spec is None:
        return None
    text = str(spec).strip().lower()
    if text in ("", "off", "none", "0"):
        return None
    if "+" in text:
        main, inc = text.split("+", 1)
    else:
        main, inc = text, "0"
    minutes, increment = float(main), float(inc)
    if minutes <= 0 or increment < 0:
        raise ValueError(f"bad clock {spec!r}: use minutes+increment, e.g. 10+5")
    return minutes * 60.0, increment


def start(main, increment, now, turn="white"):
    return {
        "main": float(main),
        "increment": float(increment),
        "white": float(main),
        "black": float(main),
        "turn": turn,
        "running": True,
        "stamp": float(now),
        "flag": None,
    }


def copy_clock(clock):
    return dict(clock)


def tick(clock, now):
    """Spend elapsed time on the running side. Flag that side at zero."""
    out = copy_clock(clock)
    if not out["running"] or out["flag"]:
        out["stamp"] = float(now)
        return out
    elapsed = max(0.0, float(now) - out["stamp"])
    side = out["turn"]
    left = out[side] - elapsed
    if left <= 0:
        out[side] = 0.0
        out["flag"] = side
        out["running"] = False
    else:
        out[side] = left
    out["stamp"] = float(now)
    return out


def commit_ply(clock, now, turn_after, over=False):
    """Tick, add the increment to the side that moved, then run the next side."""
    out = tick(clock, now)
    if out["flag"]:
        return out
    mover = out["turn"]
    out[mover] = out[mover] + out["increment"]
    out["turn"] = turn_after
    out["running"] = not over
    out["stamp"] = float(now)
    return out


def halt(clock, now):
    out = tick(clock, now)
    out["running"] = False
    out["stamp"] = float(now)
    return out


def snapshot(clock, now):
    """Public clock fields after ticking to `now`. Safe to put in /api/state."""
    live = tick(clock, now)
    return {
        "white": live["white"],
        "black": live["black"],
        "increment": live["increment"],
        "running": live["turn"] if live["running"] else None,
        "flag": live["flag"],
    }


def result_on_flag(flag):
    if flag == "white":
        return "0-1"
    if flag == "black":
        return "1-0"
    return None
