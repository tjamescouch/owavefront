"""Human and Stockfish players. Stockfish picks a classical intent; the lattice decides."""
from __future__ import annotations

import os
import shutil

import chess
import chess.engine


def find_stockfish():
    env = os.environ.get("STOCKFISH")
    if env and os.path.exists(env):
        return env
    for path in (shutil.which("stockfish"), "/usr/games/stockfish", "/usr/bin/stockfish"):
        if path and os.path.exists(path):
            return path
    return None


class HumanPlayer:
    kind = "human"

    def __init__(self, name="Human"):
        self.name = name

    def choose(self, board):
        raise RuntimeError("human moves come from the viewer")

    def close(self):
        pass


class StockfishPlayer:
    kind = "stockfish"

    def __init__(self, name="Stockfish", elo=2000, limit_strength=True, movetime=0.15):
        path = find_stockfish()
        if not path:
            raise RuntimeError("Stockfish is not installed; set STOCKFISH to the binary")
        self.name = name
        self.elo = int(elo)
        self.engine = chess.engine.SimpleEngine.popen_uci(path)
        opts = {}
        if limit_strength:
            opts["UCI_LimitStrength"] = True
            opts["UCI_Elo"] = max(1320, min(3190, self.elo))
        self.engine.configure({k: v for k, v in opts.items() if k in self.engine.options})
        self.limit = chess.engine.Limit(time=movetime)

    def choose(self, board):
        result = self.engine.play(board, self.limit)
        return result.move

    def close(self):
        self.engine.quit()


def make_player(spec):
    """spec: 'human', 'stockfish@2000', or {'kind':..., 'name':..., 'elo':...}."""
    if isinstance(spec, str):
        if spec == "human":
            return HumanPlayer()
        if spec.startswith("stockfish"):
            elo = 2000
            if "@" in spec:
                elo = int(spec.split("@", 1)[1])
            return StockfishPlayer(elo=elo)
        raise ValueError(spec)
    kind = spec.get("kind", "human")
    name = spec.get("name", kind)
    if kind == "human":
        return HumanPlayer(name)
    return StockfishPlayer(name=name, elo=spec.get("elo", 2000),
                           limit_strength=spec.get("limit_strength", True),
                           movetime=spec.get("movetime", 0.15))
