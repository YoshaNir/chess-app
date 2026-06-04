"""Chess game state manager."""

import chess
import chess.pgn
import io
from dataclasses import dataclass, field
from typing import Optional
from openings import get_opening_name, get_game_phase

@dataclass
class MoveRecord:
    move: chess.Move
    san: str
    comment: str = ""

@dataclass
class GameState:
    board: chess.Board = field(default_factory=chess.Board)
    move_history: list[MoveRecord] = field(default_factory=list)
    player_color: chess.Color = chess.WHITE   # human plays this color
    ai_level: str = "intermediate"            # beginner / intermediate / expert
    mode: str = "play"                        # play / puzzle / analysis
    status: str = ""
    last_comment: str = ""
    selected_square: Optional[int] = None
    highlighted_squares: set[int] = field(default_factory=set)
    last_move: Optional[chess.Move] = None
    hint_move: Optional[chess.Move] = None

    def reset(self):
        self.board = chess.Board()
        self.move_history.clear()
        self.status = ""
        self.last_comment = ""
        self.selected_square = None
        self.highlighted_squares.clear()
        self.last_move = None
        self.hint_move = None

    @property
    def opening_name(self) -> str:
        return get_opening_name(self.board)

    @property
    def phase(self) -> str:
        return get_game_phase(self.board)

    @property
    def is_player_turn(self) -> bool:
        return self.board.turn == self.player_color

    @property
    def move_number(self) -> int:
        return self.board.fullmove_number

    def push_move(self, move: chess.Move, comment: str = "") -> bool:
        """Push a validated legal move onto the board."""
        if move not in self.board.legal_moves:
            return False
        san = self.board.san(move)
        self.board.push(move)
        self.move_history.append(MoveRecord(move=move, san=san, comment=comment))
        self.last_move = move
        self.last_comment = comment
        self.selected_square = None
        self.highlighted_squares.clear()
        self.hint_move = None
        self._update_status()
        return True

    def undo_move(self) -> bool:
        if len(self.board.move_stack) < 2:
            return False
        # Undo two moves (AI + player)
        self.board.pop()
        if self.move_history:
            self.move_history.pop()
        self.board.pop()
        if self.move_history:
            self.move_history.pop()
        self.last_move = self.board.peek() if self.board.move_stack else None
        self._update_status()
        return True

    def _update_status(self):
        b = self.board
        if b.is_checkmate():
            winner = "White" if b.turn == chess.BLACK else "Black"
            self.status = f"Checkmate! {winner} wins."
        elif b.is_stalemate():
            self.status = "Stalemate — it's a draw."
        elif b.is_insufficient_material():
            self.status = "Draw — insufficient material."
        elif b.is_seventyfive_moves():
            self.status = "Draw — 75-move rule."
        elif b.is_fivefold_repetition():
            self.status = "Draw — fivefold repetition."
        elif b.is_check():
            self.status = "Check!"
        else:
            self.status = ""

    def is_game_over(self) -> bool:
        return self.board.is_game_over()

    def legal_moves_from(self, square: int) -> list[chess.Move]:
        return [m for m in self.board.legal_moves if m.from_square == square]

    def select_square(self, square: int):
        """Handle square selection for piece movement."""
        piece = self.board.piece_at(square)

        if self.selected_square is not None:
            # Try to make the move
            move = chess.Move(self.selected_square, square)
            # Check promotion
            if (
                piece is None or piece.color != self.board.turn
            ):
                # Try normal move
                if move in self.board.legal_moves:
                    return move
                # Try promotion
                promo_move = chess.Move(self.selected_square, square, promotion=chess.QUEEN)
                if promo_move in self.board.legal_moves:
                    return promo_move
            # Reselect if clicking own piece
            if piece and piece.color == self.board.turn:
                self.selected_square = square
                self.highlighted_squares = {m.to_square for m in self.legal_moves_from(square)}
                return None
            # Deselect
            self.selected_square = None
            self.highlighted_squares.clear()
            return None

        # Select if own piece
        if piece and piece.color == self.board.turn:
            self.selected_square = square
            self.highlighted_squares = {m.to_square for m in self.legal_moves_from(square)}
        return None

    def to_pgn(self) -> str:
        game = chess.pgn.Game()
        game.headers["Event"] = "Chess App"
        game.headers["White"] = "Human" if self.player_color == chess.WHITE else "AI"
        game.headers["Black"] = "AI" if self.player_color == chess.WHITE else "Human"
        node = game
        b = chess.Board()
        for rec in self.move_history:
            node = node.add_variation(rec.move)
            if rec.comment:
                node.comment = rec.comment
            b.push(rec.move)
        return str(game)

    def formatted_move_list(self) -> list[str]:
        """Return formatted move list for display: ['1. e4 e5', '2. Nf3 Nc6', ...]"""
        lines = []
        for i in range(0, len(self.move_history), 2):
            num = i // 2 + 1
            white = self.move_history[i].san if i < len(self.move_history) else ""
            black = self.move_history[i+1].san if i+1 < len(self.move_history) else ""
            lines.append(f"{num}. {white} {black}".strip())
        return lines
