"""Chess puzzle database and puzzle manager."""

import chess
from dataclasses import dataclass
from typing import Optional

@dataclass
class Puzzle:
    name: str
    fen: str
    solution: list[str]   # UCI moves
    description: str
    difficulty: str       # beginner / intermediate / advanced
    theme: str


PUZZLES: list[Puzzle] = [
    Puzzle(
        name="Scholar's Mate Threat",
        fen="r1bqkb1r/pppp1ppp/2n2n2/4p3/2B1P3/5N2/PPPP1PPP/RNBQK2R w KQkq - 4 4",
        solution=["d1e2"],
        description="White defends against the Scholar's Mate and develops the queen.",
        difficulty="beginner",
        theme="defense",
    ),
    Puzzle(
        name="Back Rank Mate",
        fen="6k1/5ppp/8/8/8/8/8/R5K1 w - - 0 1",
        solution=["a1a8"],
        description="White delivers a back rank checkmate in one move.",
        difficulty="beginner",
        theme="checkmate",
    ),
    Puzzle(
        name="Queen Fork",
        fen="r3k2r/ppp2ppp/2np1n2/2b1p1B1/2B1P1b1/2NP1N2/PPP2PPP/R2QK2R w KQkq - 4 8",
        solution=["d1a4"],
        description="White finds a queen fork attacking the king and rook.",
        difficulty="beginner",
        theme="fork",
    ),
    Puzzle(
        name="Knight Fork",
        fen="r1bqkb1r/ppp2ppp/2np1n2/4p3/3PP3/2N5/PPP2PPP/R1BQKBNR w KQkq - 2 5",
        solution=["c3d5"],
        description="White's knight forks the queen and rook.",
        difficulty="beginner",
        theme="fork",
    ),
    Puzzle(
        name="Pin Exploitation",
        fen="r1bq1rk1/ppp1bppp/2np1n2/4p3/2B1P3/3P1N2/PPP2PPP/RNBQR1K1 w - - 0 8",
        solution=["c4f7"],
        description="White exploits the pin on the f7 pawn.",
        difficulty="intermediate",
        theme="pin",
    ),
    Puzzle(
        name="Smothered Mate",
        fen="6rk/6pp/7N/8/8/8/8/7K w - - 0 1",
        solution=["h6f7"],
        description="White delivers a smothered mate — the knight gives checkmate while the king is hemmed in by its own pieces.",
        difficulty="intermediate",
        theme="checkmate",
    ),
    Puzzle(
        name="Discovered Attack",
        fen="r2qkb1r/ppp2ppp/2np1n2/4p3/2B1P1b1/2NP1N2/PPP2PPP/R1BQK2R w KQkq - 0 7",
        solution=["f3e5"],
        description="White plays a discovered attack, winning material.",
        difficulty="intermediate",
        theme="discovered_attack",
    ),
    Puzzle(
        name="Anastasia's Mate",
        fen="r3k2r/ppp2Npp/1b6/3bP3/3p4/Q7/P4PPP/R1B1KB1R w KQkq - 2 15",
        solution=["a3h3"],
        description="White sets up Anastasia's Mate pattern with queen and knight.",
        difficulty="intermediate",
        theme="checkmate",
    ),
    Puzzle(
        name="Windmill",
        fen="r4rk1/pp3ppp/2p5/8/3P4/2P3R1/PP4PP/5RK1 w - - 0 1",
        solution=["g3g7"],
        description="White uses a windmill tactic to win material with the rook.",
        difficulty="advanced",
        theme="windmill",
    ),
    Puzzle(
        name="Greco Sacrifice",
        fen="r1bqk2r/pppp1ppp/2n5/2b1p3/2B1P3/5N2/PPPP1PPP/RNBQ1RK1 w kq - 0 5",
        solution=["f3g5"],
        description="White plays the Greco sacrifice — find the best continuation.",
        difficulty="advanced",
        theme="sacrifice",
    ),
    Puzzle(
        name="Ladder Mate",
        fen="6k1/8/8/8/8/8/8/RR4K1 w - - 0 1",
        solution=["b1b8"],
        description="White delivers a ladder mate (two rooks).",
        difficulty="beginner",
        theme="checkmate",
    ),
    Puzzle(
        name="Opera Game Finish",
        fen="3rk2r/ppp2ppp/2n5/3p4/1b6/2N3Pb/PPP2n1P/R1BQ1RK1 b kq - 0 1",
        solution=["d8d1"],
        description="Black sacrifices the rook to deliver a brilliant checkmate (based on the Opera Game).",
        difficulty="advanced",
        theme="sacrifice",
    ),
    Puzzle(
        name="Simple Endgame",
        fen="8/8/8/8/8/8/4K3/4k3 w - - 0 1",
        solution=["e2d3"],
        description="White takes the opposition to win this king endgame.",
        difficulty="beginner",
        theme="endgame",
    ),
    Puzzle(
        name="Rook vs Pawn",
        fen="8/8/8/8/8/p7/8/R1K5 w - - 0 1",
        solution=["a1a3"],
        description="White stops the passed pawn with the rook.",
        difficulty="beginner",
        theme="endgame",
    ),
    Puzzle(
        name="Zugzwang",
        fen="8/8/8/8/8/1k6/1p6/1K6 b - - 0 1",
        solution=["b3a3"],
        description="Black puts White in zugzwang — any White move loses.",
        difficulty="intermediate",
        theme="endgame",
    ),
]


class PuzzleManager:
    def __init__(self):
        self.puzzles = PUZZLES
        self.current_puzzle: Optional[Puzzle] = None
        self.current_index = 0
        self.move_index = 0
        self.completed = False
        self.failed = False
        self.hints_used = 0

    def load_puzzle(self, index: int) -> Optional[Puzzle]:
        if 0 <= index < len(self.puzzles):
            self.current_index = index
            self.current_puzzle = self.puzzles[index]
            self.move_index = 0
            self.completed = False
            self.failed = False
            self.hints_used = 0
            return self.current_puzzle
        return None

    def next_puzzle(self) -> Optional[Puzzle]:
        return self.load_puzzle((self.current_index + 1) % len(self.puzzles))

    def prev_puzzle(self) -> Optional[Puzzle]:
        return self.load_puzzle((self.current_index - 1) % len(self.puzzles))

    def random_puzzle(self, difficulty: Optional[str] = None) -> Optional[Puzzle]:
        import random
        pool = self.puzzles
        if difficulty:
            pool = [p for p in self.puzzles if p.difficulty == difficulty]
        if not pool:
            pool = self.puzzles
        idx = self.puzzles.index(random.choice(pool))
        return self.load_puzzle(idx)

    def check_move(self, uci_move: str) -> tuple[bool, str]:
        """Returns (is_correct, message)."""
        if not self.current_puzzle or self.completed:
            return False, "No active puzzle."
        expected = self.current_puzzle.solution[self.move_index]
        if uci_move == expected:
            self.move_index += 1
            if self.move_index >= len(self.current_puzzle.solution):
                self.completed = True
                return True, "Puzzle solved! Excellent work!"
            return True, "Correct! Keep going..."
        else:
            self.failed = True
            return False, f"Not quite. Try again."

    def get_hint(self) -> str:
        if not self.current_puzzle:
            return "No active puzzle."
        self.hints_used += 1
        move = self.current_puzzle.solution[self.move_index]
        board = chess.Board(self.current_puzzle.fen)
        # Apply previous moves
        for i in range(self.move_index):
            board.push_uci(self.current_puzzle.solution[i])
        mv = chess.Move.from_uci(move)
        piece = board.piece_at(mv.from_square)
        piece_name = chess.piece_name(piece.piece_type).capitalize() if piece else "Piece"
        from_sq = chess.square_name(mv.from_square)
        if self.hints_used == 1:
            return f"Hint: Look at what the {piece_name} on {from_sq} can do."
        else:
            to_sq = chess.square_name(mv.to_square)
            return f"Hint: Move the {piece_name} from {from_sq} to {to_sq}."

    def get_puzzle_board(self) -> Optional[chess.Board]:
        if not self.current_puzzle:
            return None
        board = chess.Board(self.current_puzzle.fen)
        for i in range(self.move_index):
            board.push_uci(self.current_puzzle.solution[i])
        return board

    @property
    def total_puzzles(self) -> int:
        return len(self.puzzles)
