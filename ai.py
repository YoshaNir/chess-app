"""Chess AI engine with opening/middlegame/endgame awareness."""

import chess
import random
import time
from openings import get_game_phase

# ──────────────────────────────────────────────────────────────────────────────
# Material values (centipawns)
# ──────────────────────────────────────────────────────────────────────────────
PIECE_VALUES = {
    chess.PAWN: 100,
    chess.KNIGHT: 320,
    chess.BISHOP: 330,
    chess.ROOK: 500,
    chess.QUEEN: 900,
    chess.KING: 20_000,
}

# ──────────────────────────────────────────────────────────────────────────────
# Piece-square tables (white's perspective, a1=0 .. h8=63, rank order: 8→1)
# ──────────────────────────────────────────────────────────────────────────────
def _mirror(table):
    """Flip table so it applies to black (rank 1 becomes rank 8)."""
    rows = [table[i*8:(i+1)*8] for i in range(8)]
    return [v for row in reversed(rows) for v in row]

PAWN_MG = [
    0,  0,  0,  0,  0,  0,  0,  0,
    5, 10, 10,-20,-20, 10, 10,  5,
    5, -5,-10,  0,  0,-10, -5,  5,
    0,  0,  0, 20, 20,  0,  0,  0,
    5,  5, 10, 25, 25, 10,  5,  5,
   10, 10, 20, 30, 30, 20, 10, 10,
   50, 50, 50, 50, 50, 50, 50, 50,
    0,  0,  0,  0,  0,  0,  0,  0,
]

KNIGHT_MG = [
  -50,-40,-30,-30,-30,-30,-40,-50,
  -40,-20,  0,  5,  5,  0,-20,-40,
  -30,  5, 10, 15, 15, 10,  5,-30,
  -30,  0, 15, 20, 20, 15,  0,-30,
  -30,  5, 15, 20, 20, 15,  5,-30,
  -30,  0, 10, 15, 15, 10,  0,-30,
  -40,-20,  0,  0,  0,  0,-20,-40,
  -50,-40,-30,-30,-30,-30,-40,-50,
]

BISHOP_MG = [
  -20,-10,-10,-10,-10,-10,-10,-20,
  -10,  5,  0,  0,  0,  0,  5,-10,
  -10, 10, 10, 10, 10, 10, 10,-10,
  -10,  0, 10, 10, 10, 10,  0,-10,
  -10,  5,  5, 10, 10,  5,  5,-10,
  -10,  0,  5, 10, 10,  5,  0,-10,
  -10,  0,  0,  0,  0,  0,  0,-10,
  -20,-10,-10,-10,-10,-10,-10,-20,
]

ROOK_MG = [
   0,  0,  0,  5,  5,  0,  0,  0,
  -5,  0,  0,  0,  0,  0,  0, -5,
  -5,  0,  0,  0,  0,  0,  0, -5,
  -5,  0,  0,  0,  0,  0,  0, -5,
  -5,  0,  0,  0,  0,  0,  0, -5,
  -5,  0,  0,  0,  0,  0,  0, -5,
   5, 10, 10, 10, 10, 10, 10,  5,
   0,  0,  0,  0,  0,  0,  0,  0,
]

QUEEN_MG = [
  -20,-10,-10, -5, -5,-10,-10,-20,
  -10,  0,  5,  0,  0,  0,  0,-10,
  -10,  5,  5,  5,  5,  5,  0,-10,
    0,  0,  5,  5,  5,  5,  0, -5,
   -5,  0,  5,  5,  5,  5,  0, -5,
  -10,  0,  5,  5,  5,  5,  0,-10,
  -10,  0,  0,  0,  0,  0,  0,-10,
  -20,-10,-10, -5, -5,-10,-10,-20,
]

KING_MG = [
   20, 30, 10,  0,  0, 10, 30, 20,
   20, 20,  0,  0,  0,  0, 20, 20,
  -10,-20,-20,-20,-20,-20,-20,-10,
  -20,-30,-30,-40,-40,-30,-30,-20,
  -30,-40,-40,-50,-50,-40,-40,-30,
  -30,-40,-40,-50,-50,-40,-40,-30,
  -30,-40,-40,-50,-50,-40,-40,-30,
  -30,-40,-40,-50,-50,-40,-40,-30,
]

KING_EG = [
  -50,-30,-30,-30,-30,-30,-30,-50,
  -30,-30,  0,  0,  0,  0,-30,-30,
  -30,-10, 20, 30, 30, 20,-10,-30,
  -30,-10, 30, 40, 40, 30,-10,-30,
  -30,-10, 30, 40, 40, 30,-10,-30,
  -30,-10, 20, 30, 30, 20,-10,-30,
  -30,-20,-10,  0,  0,-10,-20,-30,
  -50,-40,-30,-20,-20,-30,-40,-50,
]

# Build lookup: (piece_type, color, endgame) -> list[64]
PST: dict[tuple, list] = {}
for _pt, _table in [
    (chess.PAWN, PAWN_MG),
    (chess.KNIGHT, KNIGHT_MG),
    (chess.BISHOP, BISHOP_MG),
    (chess.ROOK, ROOK_MG),
    (chess.QUEEN, QUEEN_MG),
]:
    PST[(_pt, chess.WHITE, False)] = _table
    PST[(_pt, chess.BLACK, False)] = _mirror(_table)
    PST[(_pt, chess.WHITE, True)] = _table
    PST[(_pt, chess.BLACK, True)] = _mirror(_table)

PST[(chess.KING, chess.WHITE, False)] = KING_MG
PST[(chess.KING, chess.BLACK, False)] = _mirror(KING_MG)
PST[(chess.KING, chess.WHITE, True)]  = KING_EG
PST[(chess.KING, chess.BLACK, True)]  = _mirror(KING_EG)


# ──────────────────────────────────────────────────────────────────────────────
# Evaluation
# ──────────────────────────────────────────────────────────────────────────────

def _is_endgame(board: chess.Board) -> bool:
    queens = len(board.pieces(chess.QUEEN, chess.WHITE)) + len(board.pieces(chess.QUEEN, chess.BLACK))
    if queens == 0:
        return True
    rooks = len(board.pieces(chess.ROOK, chess.WHITE)) + len(board.pieces(chess.ROOK, chess.BLACK))
    if queens <= 2 and rooks <= 2:
        total_minor = sum(
            len(board.pieces(pt, c))
            for pt in (chess.BISHOP, chess.KNIGHT)
            for c in (chess.WHITE, chess.BLACK)
        )
        if total_minor <= 2:
            return True
    return False


def evaluate(board: chess.Board) -> int:
    """Static evaluation from White's perspective (centipawns)."""
    if board.is_checkmate():
        return -100_000 if board.turn == chess.WHITE else 100_000
    if board.is_stalemate() or board.is_insufficient_material():
        return 0

    endgame = _is_endgame(board)
    score = 0

    for sq in chess.SQUARES:
        piece = board.piece_at(sq)
        if piece is None:
            continue
        val = PIECE_VALUES[piece.piece_type]
        pst_val = PST.get((piece.piece_type, piece.color, endgame), [0]*64)[sq]
        total = val + pst_val
        if piece.color == chess.WHITE:
            score += total
        else:
            score -= total

    # Mobility bonus
    if board.turn == chess.WHITE:
        white_moves = len(list(board.legal_moves))
        board.push(chess.Move.null())
        black_moves = len(list(board.legal_moves)) if not board.is_check() else 0
        board.pop()
    else:
        black_moves = len(list(board.legal_moves))
        board.push(chess.Move.null())
        white_moves = len(list(board.legal_moves)) if not board.is_check() else 0
        board.pop()

    score += (white_moves - black_moves) * 5

    # Doubled pawns penalty
    for file in range(8):
        wp = len(board.pieces(chess.PAWN, chess.WHITE) & chess.BB_FILES[file])
        bp = len(board.pieces(chess.PAWN, chess.BLACK) & chess.BB_FILES[file])
        if wp > 1:
            score -= (wp - 1) * 20
        if bp > 1:
            score += (bp - 1) * 20

    # Passed pawn bonus
    for sq in board.pieces(chess.PAWN, chess.WHITE):
        rank = chess.square_rank(sq)
        file = chess.square_file(sq)
        blockers = False
        for r in range(rank + 1, 8):
            for f in range(max(0, file - 1), min(8, file + 2)):
                if board.piece_at(chess.square(f, r)) == chess.Piece(chess.PAWN, chess.BLACK):
                    blockers = True
                    break
        if not blockers:
            score += rank * 10

    for sq in board.pieces(chess.PAWN, chess.BLACK):
        rank = chess.square_rank(sq)
        file = chess.square_file(sq)
        blockers = False
        for r in range(rank - 1, -1, -1):
            for f in range(max(0, file - 1), min(8, file + 2)):
                if board.piece_at(chess.square(f, r)) == chess.Piece(chess.PAWN, chess.WHITE):
                    blockers = True
                    break
        if not blockers:
            score -= (7 - rank) * 10

    return score


# ──────────────────────────────────────────────────────────────────────────────
# Move ordering
# ──────────────────────────────────────────────────────────────────────────────

def _mvv_lva(board: chess.Board, move: chess.Move) -> int:
    """Most valuable victim, least valuable aggressor score."""
    if not board.is_capture(move):
        return 0
    victim = board.piece_type_at(move.to_square) or chess.PAWN
    aggressor = board.piece_type_at(move.from_square) or chess.PAWN
    return PIECE_VALUES[victim] * 10 - PIECE_VALUES[aggressor]


def _order_moves(board: chess.Board, moves):
    """Sort moves: captures first (MVV-LVA), then checks, then others."""
    def score(m):
        s = _mvv_lva(board, m)
        board.push(m)
        if board.is_check():
            s += 50
        board.pop()
        if m.promotion:
            s += PIECE_VALUES.get(m.promotion, 0)
        return s

    return sorted(moves, key=score, reverse=True)


# ──────────────────────────────────────────────────────────────────────────────
# Alpha-beta search
# ──────────────────────────────────────────────────────────────────────────────

def _alphabeta(board: chess.Board, depth: int, alpha: int, beta: int, maximizing: bool) -> int:
    if depth == 0 or board.is_game_over():
        return evaluate(board)

    moves = _order_moves(board, list(board.legal_moves))

    if maximizing:
        best = -10_000_000
        for move in moves:
            board.push(move)
            val = _alphabeta(board, depth - 1, alpha, beta, False)
            board.pop()
            best = max(best, val)
            alpha = max(alpha, best)
            if beta <= alpha:
                break
        return best
    else:
        best = 10_000_000
        for move in moves:
            board.push(move)
            val = _alphabeta(board, depth - 1, alpha, beta, True)
            board.pop()
            best = min(best, val)
            beta = min(beta, best)
            if beta <= alpha:
                break
        return best


# ──────────────────────────────────────────────────────────────────────────────
# Opening book (first few moves, randomised for variety)
# ──────────────────────────────────────────────────────────────────────────────

_OPENING_RESPONSES: dict[str, list[str]] = {
    # After 1. e4
    "e2e4": ["e7e5", "c7c5", "e7e6", "c7c6"],
    # After 1. d4
    "d2d4": ["d7d5", "g8f6", "f7f5"],
    # After 1. c4
    "c2c4": ["e7e5", "c7c5", "g8f6"],
    # After 1. g1f3
    "g1f3": ["d7d5", "g8f6", "c7c5"],
    # After 1.e4 e5
    "e2e4 e7e5": ["g1f3", "f2f4", "d2d4"],
    # After 1.e4 c5
    "e2e4 c7c5": ["g1f3", "b1c3", "c2c3"],
    # After 1.d4 d5 2.c4
    "d2d4 d7d5 c2c4": ["e7e6", "c7c6", "d5c4"],
    # After 1.e4 e5 2.Nf3
    "e2e4 e7e5 g1f3": ["b8c6", "g8f6", "d7d6"],
    # After 1.e4 e5 2.Nf3 Nc6 3.Bb5
    "e2e4 e7e5 g1f3 b8c6 f1b5": ["a7a6", "g8f6", "f8c5"],
}


def _get_book_move(board: chess.Board) -> chess.Move | None:
    moves_so_far = " ".join(m.uci() for m in board.move_stack)
    for key, responses in _OPENING_RESPONSES.items():
        if moves_so_far.endswith(key) or moves_so_far == key:
            for uci in random.sample(responses, len(responses)):
                try:
                    mv = chess.Move.from_uci(uci)
                    if mv in board.legal_moves:
                        return mv
                except Exception:
                    pass
    return None


# ──────────────────────────────────────────────────────────────────────────────
# Public API
# ──────────────────────────────────────────────────────────────────────────────

DEPTH_BY_LEVEL = {
    "beginner": 2,
    "intermediate": 3,
    "expert": 5,
}


def get_best_move(
    board: chess.Board,
    level: str = "intermediate",
    time_limit: float = 5.0,
) -> tuple[chess.Move | None, str]:
    """
    Return (best_move, commentary).
    commentary is a short human-readable note about the move.
    """
    if board.is_game_over():
        return None, "Game is over."

    legal = list(board.legal_moves)
    if not legal:
        return None, "No legal moves."

    # Try opening book first
    phase = get_game_phase(board)
    if phase == "opening":
        book_move = _get_book_move(board)
        if book_move:
            return book_move, _opening_comment(board, book_move)

    depth = DEPTH_BY_LEVEL.get(level, 3)

    # Beginner: occasionally make a random move
    if level == "beginner" and random.random() < 0.25:
        return random.choice(legal), "Hmm, let me try this..."

    # Search
    start = time.time()
    best_move = None
    best_val = -10_000_000 if board.turn == chess.WHITE else 10_000_000
    maximizing = board.turn == chess.WHITE

    ordered = _order_moves(board, legal)
    for move in ordered:
        if time.time() - start > time_limit:
            break
        board.push(move)
        val = _alphabeta(board, depth - 1, -10_000_000, 10_000_000, not maximizing)
        board.pop()
        if maximizing and val > best_val:
            best_val = val
            best_move = move
        elif not maximizing and val < best_val:
            best_val = val
            best_move = move

    if best_move is None:
        best_move = random.choice(legal)

    comment = _move_comment(board, best_move, best_val, phase)
    return best_move, comment


def _opening_comment(board: chess.Board, move: chess.Move) -> str:
    comments = [
        "Following opening principles.",
        "Developing pieces to active squares.",
        "Controlling the center.",
        "Preparing to castle.",
        "A solid opening move.",
    ]
    return random.choice(comments)


def _move_comment(board: chess.Board, move: chess.Move, score: int, phase: str) -> str:
    if board.is_capture(move):
        victim = board.piece_type_at(move.to_square)
        if victim == chess.QUEEN:
            return "Winning the queen!"
        if victim == chess.ROOK:
            return "Taking the rook — gaining material advantage."
        return "Capturing a piece."
    board.push(move)
    is_check = board.is_check()
    board.pop()
    if is_check:
        return "Check! Keep your king safe."
    if move.promotion:
        return "Promoting the pawn!"
    if phase == "endgame":
        return "Activating the king and pushing pawns."
    if phase == "opening":
        return random.choice([
            "Developing pieces.",
            "Controlling the center.",
            "Preparing to castle.",
        ])
    if abs(score) > 200:
        return "Improving my position significantly."
    return random.choice([
        "Improving piece coordination.",
        "Creating pressure.",
        "Looking for tactics.",
        "Strengthening the position.",
    ])


def get_hint(board: chess.Board, level: str = "intermediate") -> tuple[chess.Move | None, str]:
    """Return a hint move and explanation."""
    move, comment = get_best_move(board, level)
    if move is None:
        return None, "No hint available."
    piece = board.piece_at(move.from_square)
    piece_name = chess.piece_name(piece.piece_type).capitalize() if piece else "Piece"
    from_sq = chess.square_name(move.from_square)
    to_sq = chess.square_name(move.to_square)
    hint_text = f"Consider moving the {piece_name} from {from_sq} to {to_sq}. {comment}"
    return move, hint_text
