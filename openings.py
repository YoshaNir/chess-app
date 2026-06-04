"""Opening recognition and commentary."""

import chess

# Map of move sequences (tuple of UCI strings) -> opening name
OPENING_BOOK: dict[tuple, str] = {
    ("e2e4",): "King's Pawn Opening",
    ("d2d4",): "Queen's Pawn Opening",
    ("c2c4",): "English Opening",
    ("g1f3",): "Réti Opening",
    ("e2e4", "e7e5"): "Open Game",
    ("e2e4", "c7c5"): "Sicilian Defense",
    ("e2e4", "e7e6"): "French Defense",
    ("e2e4", "c7c6"): "Caro-Kann Defense",
    ("e2e4", "d7d5"): "Scandinavian Defense",
    ("e2e4", "g8f6"): "Alekhine's Defense",
    ("e2e4", "d7d6"): "Pirc Defense",
    ("d2d4", "d7d5"): "Closed Game",
    ("d2d4", "g8f6"): "Indian Defense",
    ("d2d4", "d7d5", "c2c4"): "Queen's Gambit",
    ("d2d4", "g8f6", "c2c4"): "Indian Game",
    ("e2e4", "e7e5", "g1f3"): "King's Knight Opening",
    ("e2e4", "e7e5", "f2f4"): "King's Gambit",
    ("e2e4", "e7e5", "d2d4"): "Center Game",
    ("e2e4", "c7c5", "g1f3"): "Open Sicilian",
    ("e2e4", "c7c5", "b1c3"): "Closed Sicilian",
    ("e2e4", "e7e5", "g1f3", "b8c6"): "Three Knights Opening",
    ("e2e4", "e7e5", "g1f3", "g8f6"): "Petrov's Defense",
    ("e2e4", "e7e5", "g1f3", "b8c6", "f1b5"): "Ruy López (Spanish Game)",
    ("e2e4", "e7e5", "g1f3", "b8c6", "f1c4"): "Italian Game",
    ("e2e4", "e7e5", "g1f3", "b8c6", "d2d4"): "Scotch Game",
    ("e2e4", "e7e5", "g1f3", "b8c6", "f1c4", "g8f6"): "Two Knights Defense",
    ("e2e4", "e7e5", "g1f3", "b8c6", "f1c4", "f8c5"): "Giuoco Piano",
    ("d2d4", "d7d5", "c2c4", "e7e6"): "Queen's Gambit Declined",
    ("d2d4", "d7d5", "c2c4", "d5c4"): "Queen's Gambit Accepted",
    ("d2d4", "g8f6", "c2c4", "g7g6"): "King's Indian Defense",
    ("d2d4", "g8f6", "c2c4", "e7e6"): "Nimzo-Indian / Queen's Indian",
    ("d2d4", "g8f6", "c2c4", "c7c5"): "Benoni Defense",
    ("e2e4", "c7c5", "g1f3", "d7d6"): "Sicilian - Najdorf variation basis",
    ("e2e4", "c7c5", "g1f3", "b8c6"): "Sicilian - Classical variation basis",
    ("e2e4", "e7e6", "d2d4", "d7d5"): "French Defense - Main Line",
    ("e2e4", "c7c6", "d2d4", "d7d5"): "Caro-Kann - Main Line",
}

OPENING_TIPS = {
    "opening": [
        "Control the center with pawns and pieces.",
        "Develop your knights before bishops.",
        "Castle early to protect your king.",
        "Don't move the same piece twice in the opening.",
        "Connect your rooks after castling.",
    ],
    "middlegame": [
        "Look for tactics: forks, pins, and skewers.",
        "Improve your worst-placed piece.",
        "Create weaknesses in your opponent's position.",
        "Coordinate your pieces for an attack.",
        "Consider pawn breaks to open lines.",
    ],
    "endgame": [
        "Activate your king — it becomes a strong piece in the endgame.",
        "Passed pawns must be pushed!",
        "Rooks belong behind passed pawns.",
        "The opposition is key in king and pawn endgames.",
        "Two bishops vs bishop and knight often favors the two bishops.",
    ],
}


def get_opening_name(board: chess.Board) -> str:
    """Return the opening name for the current position."""
    moves = tuple(m.uci() for m in board.move_stack)
    best_match = ""
    for length in range(len(moves), 0, -1):
        key = moves[:length]
        if key in OPENING_BOOK:
            best_match = OPENING_BOOK[key]
            break
    return best_match


def get_game_phase(board: chess.Board) -> str:
    """Detect the current game phase."""
    # Count total material (excluding kings and pawns)
    piece_count = len(board.pieces(chess.QUEEN, chess.WHITE)) + len(board.pieces(chess.QUEEN, chess.BLACK))
    minor_count = sum(
        len(board.pieces(pt, c))
        for pt in (chess.ROOK, chess.BISHOP, chess.KNIGHT)
        for c in (chess.WHITE, chess.BLACK)
    )
    total_moves = len(list(board.move_stack))

    if total_moves < 10 and minor_count >= 8:
        return "opening"
    elif piece_count == 0 and minor_count <= 4:
        return "endgame"
    else:
        return "middlegame"


def get_phase_tip(phase: str) -> str:
    import random
    tips = OPENING_TIPS.get(phase, OPENING_TIPS["middlegame"])
    return random.choice(tips)
