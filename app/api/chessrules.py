"""Chess rules for the server: python-chess (https://python-chess.readthedocs.io) decides which
moves are legal and how a game ends. The browser never checks a rule itself: it gets the
position, the moves in SAN and the legal moves of the side to move from here.

Moves travel as UCI ("e2e4", "e7e8q" with the promotion piece). Draws by threefold repetition
and the fifty-move rule end the game at once (nobody has to claim them), as do stalemate and
insufficient material.
"""

import chess

from errors import ApiError

COLORS = ("white", "black")
_REASONS = {
    chess.Termination.CHECKMATE: "checkmate",
    chess.Termination.STALEMATE: "stalemate",
    chess.Termination.INSUFFICIENT_MATERIAL: "insufficient",
    chess.Termination.SEVENTYFIVE_MOVES: "fifty",
    chess.Termination.FIFTY_MOVES: "fifty",
    chess.Termination.FIVEFOLD_REPETITION: "repetition",
    chess.Termination.THREEFOLD_REPETITION: "repetition",
}

WIN = {"white": "1-0", "black": "0-1"}
DRAW = "1/2-1/2"


def other(color: str) -> str:
    return "black" if color == "white" else "white"


def _side(color: str) -> chess.Color:
    return chess.WHITE if color == "white" else chess.BLACK


class Position:
    """A game from the start position (or `fen`, for the puzzles) through a list of UCI moves."""

    def __init__(self, moves: list[str] | tuple[str, ...] = (), fen: str | None = None):
        self.board = chess.Board(fen) if fen else chess.Board()
        self.uci: list[str] = []
        self.san: list[str] = []
        for move in moves:
            self.push(move)

    @property
    def ply(self) -> int:
        return len(self.uci)

    @property
    def turn(self) -> str:
        return "white" if self.board.turn == chess.WHITE else "black"

    def push(self, uci: str) -> str:
        """Plays a move of the side to move; ApiError if it is not legal. Returns its SAN."""
        try:
            move = chess.Move.from_uci(str(uci))
        except ValueError:
            raise ApiError(400, "Diesen Zug gibt es nicht.") from None
        if not self.board.is_legal(move):
            if self.board.is_legal(chess.Move(move.from_square, move.to_square, chess.QUEEN)) and not move.promotion:
                raise ApiError(400, "Wähle, wozu der Bauer wird.")
            raise ApiError(400, "Dieser Zug ist nicht erlaubt.")
        san = self.board.san(move)
        self.board.push(move)
        self.uci.append(move.uci())
        self.san.append(san)
        return san

    def legal(self) -> list[str]:
        return [move.uci() for move in self.board.legal_moves]

    def outcome(self) -> tuple[str, str] | None:
        """(result, reason) once the position ends the game, otherwise None."""
        outcome = self.board.outcome(claim_draw=True)
        if outcome is None:
            return None
        return outcome.result(), _REASONS[outcome.termination]

    def timeout(self, color: str) -> tuple[str, str]:
        """`color` ran out of time: they lose, unless the opponent cannot mate at all (FIDE 6.9)."""
        if self.board.has_insufficient_material(_side(other(color))):
            return DRAW, "timeout-draw"
        return WIN[other(color)], "timeout"

    def view(self, legal: bool) -> dict:
        board = self.board
        return {
            "fen": board.fen(),
            "ply": self.ply,
            "turn": self.turn,
            "san": self.san,
            "uci": self.uci,
            "check": board.is_check(),
            "legal": self.legal() if legal else [],
        }


def score(result: str, color: str) -> float:
    """1, ½ or 0 for `color`."""
    if result == DRAW:
        return 0.5
    return 1.0 if result == WIN[color] else 0.0
