"""A quantum chess match: each side is human or a Stockfish-backed agent."""
from __future__ import annotations

import time

import chess

from qchess.clock import commit_ply, halt, parse_clock, snapshot, start, tick
from qchess.frames import FrameLog
from qchess.players import make_player
from qchess.quantum import QuantumBoard


class Match:
    def __init__(self, white="human", black="human", seed=1, labels="standard", clock=None):
        self.board = QuantumBoard(seed=seed, labels=labels)
        self.white = make_player(white)
        self.black = make_player(black)
        self.seed = seed
        self.plies = []
        self.animation = None
        self.live = None
        spec = clock if isinstance(clock, dict) else parse_clock(clock)
        if isinstance(clock, dict):
            self.clock = clock
        elif spec:
            self.clock = start(spec[0], spec[1], now=time.monotonic(), turn=self._turn())
        else:
            self.clock = None

    def _turn(self):
        return "white" if self.board.classical.turn == chess.WHITE else "black"

    def current_player(self):
        return self.white if self.board.classical.turn == chess.WHITE else self.black

    def flagged(self):
        return bool(self.clock and self.clock["flag"])

    def sync_clock(self, now=None):
        if not self.clock:
            return
        now = time.monotonic() if now is None else now
        self.clock = tick(self.clock, now)
        if self.clock["flag"] and (self.board.last_event or {}).get("kind") != "flag":
            self.board.last_event = {
                "kind": "flag",
                "side": self.clock["flag"],
                "outcome": "lost on time",
            }

    def clock_state(self, now=None):
        if not self.clock:
            return None
        now = time.monotonic() if now is None else now
        return snapshot(self.clock, now)

    def _require_live(self):
        self.sync_clock()
        if self.flagged():
            raise ValueError("lost on time")
        if self.board.classical.is_game_over():
            raise ValueError("game over")

    def _after_action(self, turn_before, committed):
        if not self.clock:
            return
        now = time.monotonic()
        over = self.board.classical.is_game_over()
        turn_after = self._turn()
        if committed and (turn_after != turn_before or over):
            self.clock = commit_ply(self.clock, now, turn_after, over=over)
        else:
            self.clock = tick(self.clock, now)
        if over and not self.clock["flag"]:
            self.clock = halt(self.clock, now)

    def _record(self, kind, action):
        log = FrameLog(self.board)
        log.grab()
        live = self.live

        def on_step(step, total):
            log.on_step(step, total)
            if live is not None:
                live.publish_board(self.board)

        self.board.on_evolve = on_step
        try:
            event = action()
        finally:
            self.board.on_evolve = None
        log.grab()
        if live is not None:
            live.publish_board(self.board)
        self.animation = log.pack(kind)
        return event

    def play_uci(self, uci):
        self._require_live()
        turn_before = self._turn()
        move = chess.Move.from_uci(uci)
        event = self._record("flight", lambda: self.board.play_intended(move))
        self.plies.append({"uci": uci, "event": event})
        committed = self._turn() != turn_before or self.board.classical.is_game_over()
        self._after_action(turn_before, committed)
        return event

    def split(self, move_a, move_b):
        self._require_live()
        turn_before = self._turn()
        event = self._record("split", lambda: self.board.split_move(move_a, move_b))
        self._after_action(turn_before, committed=False)
        return event

    def measure(self):
        self._require_live()
        turn_before = self._turn()
        event = self._record("measure", self.board.measure_flying)
        committed = self._turn() != turn_before or self.board.classical.is_game_over()
        self._after_action(turn_before, committed)
        return event

    def engine_ply(self):
        player = self.current_player()
        if player.kind == "human":
            return None
        self._require_live()
        move = player.choose(self.board.classical)
        if move is None:
            return None
        return self.play_uci(move.uci())

    def close(self):
        self.white.close()
        self.black.close()
