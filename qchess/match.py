"""A quantum chess match: each side is human or a Stockfish-backed agent."""
from __future__ import annotations

import chess

from qchess.players import make_player
from qchess.quantum import QuantumBoard


class Match:
    def __init__(self, white="human", black="human", seed=1, labels="standard"):
        self.board = QuantumBoard(seed=seed, labels=labels)
        self.white = make_player(white)
        self.black = make_player(black)
        self.seed = seed
        self.plies = []

    def current_player(self):
        return self.white if self.board.classical.turn == chess.WHITE else self.black

    def play_uci(self, uci):
        move = chess.Move.from_uci(uci)
        event = self.board.play_intended(move)
        self.plies.append({"uci": uci, "event": event})
        return event

    def engine_ply(self):
        player = self.current_player()
        if player.kind == "human":
            return None
        move = player.choose(self.board.classical)
        if move is None:
            return None
        return self.play_uci(move.uci())

    def close(self):
        self.white.close()
        self.black.close()
