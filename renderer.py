"""Chess board and UI rendering with pygame."""

import pygame
import chess
import math
from typing import Optional

# ──────────────────────────────────────────────────────────────────────────────
# Color palette
# ──────────────────────────────────────────────────────────────────────────────
C_LIGHT_SQ   = (240, 217, 181)
C_DARK_SQ    = (181, 136,  99)
C_HIGHLIGHT  = (205, 210,  60, 180)   # selected square
C_LEGAL_DOT  = (0,   0,   0, 80)     # legal move dots
C_LAST_MOVE  = (170, 162,  58, 160)  # last move highlight
C_HINT       = (100, 200, 100, 160)  # hint highlight
C_CHECK      = (220,  50,  50, 180)  # check highlight
C_BG         = ( 40,  40,  44)       # outer background
C_PANEL_BG   = ( 30,  30,  34)       # right panel
C_TEXT       = (220, 220, 220)
C_TEXT_DIM   = (140, 140, 140)
C_TEXT_GOOD  = (100, 220, 100)
C_TEXT_BAD   = (220, 100, 100)
C_BUTTON     = ( 60,  60,  70)
C_BUTTON_HO  = ( 80,  80,  95)
C_BUTTON_ACT = ( 80, 140,  80)
C_BORDER     = ( 80,  80,  90)

# ──────────────────────────────────────────────────────────────────────────────
# Piece drawing (pure pygame shapes — no external assets needed)
# ──────────────────────────────────────────────────────────────────────────────

def _piece_colors(color: chess.Color):
    if color == chess.WHITE:
        return (255, 255, 255), (60, 60, 60)    # fill, outline
    else:
        return (40, 40, 40), (200, 200, 200)


def _aa_circle(surf, color, center, radius, width=0):
    pygame.draw.circle(surf, color, center, radius, width)


def draw_pawn(surf, color, cx, cy, size):
    fill, outline = _piece_colors(color)
    s = size // 2
    # Head
    pygame.draw.circle(surf, fill,    (cx, cy - s//2), s//3)
    pygame.draw.circle(surf, outline, (cx, cy - s//2), s//3, 2)
    # Body
    body_rect = pygame.Rect(cx - s//4, cy - s//3, s//2, s//2)
    pygame.draw.ellipse(surf, fill,    body_rect)
    pygame.draw.ellipse(surf, outline, body_rect, 2)
    # Base
    base = [
        (cx - s//2, cy + s//3),
        (cx + s//2, cy + s//3),
        (cx + s//3, cy + s//2),
        (cx - s//3, cy + s//2),
    ]
    pygame.draw.polygon(surf, fill,    base)
    pygame.draw.polygon(surf, outline, base, 2)


def draw_rook(surf, color, cx, cy, size):
    fill, outline = _piece_colors(color)
    s = size // 2
    # Column
    col_rect = pygame.Rect(cx - s//3, cy - s//2 + s//4, s*2//3, s*3//4)
    pygame.draw.rect(surf, fill,    col_rect, border_radius=3)
    pygame.draw.rect(surf, outline, col_rect, 2, border_radius=3)
    # Battlements (3 blocks)
    for dx in (-s//3, 0, s//3):
        bt = pygame.Rect(cx + dx - s//6, cy - s//2, s//3, s//4)
        pygame.draw.rect(surf, fill,    bt)
        pygame.draw.rect(surf, outline, bt, 2)
    # Base
    base_rect = pygame.Rect(cx - s//2, cy + s//4, s, s//4)
    pygame.draw.rect(surf, fill,    base_rect, border_radius=2)
    pygame.draw.rect(surf, outline, base_rect, 2, border_radius=2)


def draw_bishop(surf, color, cx, cy, size):
    fill, outline = _piece_colors(color)
    s = size // 2
    # Ball on top
    pygame.draw.circle(surf, fill,    (cx, cy - s//2), s//5)
    pygame.draw.circle(surf, outline, (cx, cy - s//2), s//5, 2)
    # Body (tall narrow ellipse)
    body = [
        (cx,          cy - s//2 + s//5),
        (cx + s//4,   cy - s//4),
        (cx + s//3,   cy + s//4),
        (cx,          cy + s//3),
        (cx - s//3,   cy + s//4),
        (cx - s//4,   cy - s//4),
    ]
    pygame.draw.polygon(surf, fill,    body)
    pygame.draw.polygon(surf, outline, body, 2)
    # Base
    base_rect = pygame.Rect(cx - s//2, cy + s//3, s, s//5)
    pygame.draw.rect(surf, fill,    base_rect, border_radius=2)
    pygame.draw.rect(surf, outline, base_rect, 2, border_radius=2)


def draw_knight(surf, color, cx, cy, size):
    fill, outline = _piece_colors(color)
    s = size // 2
    # Horse head shape (simplified polygon)
    head = [
        (cx - s//4, cy - s//2),
        (cx + s//3, cy - s//2),
        (cx + s//3, cy - s//4),
        (cx + s//2, cy - s//6),
        (cx + s//3, cy + s//4),
        (cx - s//3, cy + s//3),
        (cx - s//3, cy),
        (cx - s//4, cy - s//4),
    ]
    pygame.draw.polygon(surf, fill,    head)
    pygame.draw.polygon(surf, outline, head, 2)
    # Eye
    eye_x, eye_y = cx + s//5, cy - s//3
    pygame.draw.circle(surf, outline, (eye_x, eye_y), max(2, s//8))
    # Base
    base_rect = pygame.Rect(cx - s//2, cy + s//3, s, s//5)
    pygame.draw.rect(surf, fill,    base_rect, border_radius=2)
    pygame.draw.rect(surf, outline, base_rect, 2, border_radius=2)


def draw_queen(surf, color, cx, cy, size):
    fill, outline = _piece_colors(color)
    s = size // 2
    # Crown points (5 points)
    crown_y = cy - s//2
    points = []
    for i in range(5):
        angle = math.pi * (0.1 + 0.2 * i)
        px = cx + int(s * 0.45 * math.cos(angle - math.pi/2))
        py = crown_y + int(s * 0.3 * abs(math.sin(angle)))
        points.append((px, py))
    # Circle on each crown tip
    for px, py in points:
        pygame.draw.circle(surf, fill,    (px, py), max(3, s//6))
        pygame.draw.circle(surf, outline, (px, py), max(3, s//6), 2)
    # Body
    body = [
        (cx - s*2//5, cy + s//3),
        (cx + s*2//5, cy + s//3),
        (cx + s//3,   cy - s//4),
        (cx,          cy - s//3),
        (cx - s//3,   cy - s//4),
    ]
    pygame.draw.polygon(surf, fill,    body)
    pygame.draw.polygon(surf, outline, body, 2)
    # Base
    base_rect = pygame.Rect(cx - s//2, cy + s//3, s, s//5)
    pygame.draw.rect(surf, fill,    base_rect, border_radius=2)
    pygame.draw.rect(surf, outline, base_rect, 2, border_radius=2)


def draw_king(surf, color, cx, cy, size):
    fill, outline = _piece_colors(color)
    s = size // 2
    # Cross on top
    cross_thick = max(3, s//5)
    pygame.draw.rect(surf, fill,    pygame.Rect(cx - cross_thick//2, cy - s//2, cross_thick, s//2))
    pygame.draw.rect(surf, outline, pygame.Rect(cx - cross_thick//2, cy - s//2, cross_thick, s//2), 2)
    pygame.draw.rect(surf, fill,    pygame.Rect(cx - s//3, cy - s//2 + s//5, s*2//3, cross_thick))
    pygame.draw.rect(surf, outline, pygame.Rect(cx - s//3, cy - s//2 + s//5, s*2//3, cross_thick), 2)
    # Body
    body = [
        (cx - s*2//5, cy + s//3),
        (cx + s*2//5, cy + s//3),
        (cx + s//3,   cy - s//5),
        (cx,          cy - s//4),
        (cx - s//3,   cy - s//5),
    ]
    pygame.draw.polygon(surf, fill,    body)
    pygame.draw.polygon(surf, outline, body, 2)
    # Base
    base_rect = pygame.Rect(cx - s//2, cy + s//3, s, s//5)
    pygame.draw.rect(surf, fill,    base_rect, border_radius=2)
    pygame.draw.rect(surf, outline, base_rect, 2, border_radius=2)


PIECE_DRAW_FN = {
    chess.PAWN:   draw_pawn,
    chess.ROOK:   draw_rook,
    chess.KNIGHT: draw_knight,
    chess.BISHOP: draw_bishop,
    chess.QUEEN:  draw_queen,
    chess.KING:   draw_king,
}


# ──────────────────────────────────────────────────────────────────────────────
# Renderer class
# ──────────────────────────────────────────────────────────────────────────────

BOARD_SIZE    = 640    # pixels for 8x8 board
PANEL_WIDTH   = 300    # right panel
MARGIN        = 40     # board margin (for coordinates)
WINDOW_W      = BOARD_SIZE + MARGIN + PANEL_WIDTH + 20
WINDOW_H      = BOARD_SIZE + MARGIN + 80   # +80 for status bar
SQ            = BOARD_SIZE // 8


class Button:
    def __init__(self, rect, label: str, action: str, active: bool = False, color=None):
        self.rect = pygame.Rect(rect)
        self.label = label
        self.action = action
        self.active = active
        self.hovered = False
        self.color = color

    def draw(self, surf, font):
        if self.color:
            bg = self.color
        elif self.active:
            bg = C_BUTTON_ACT
        elif self.hovered:
            bg = C_BUTTON_HO
        else:
            bg = C_BUTTON
        pygame.draw.rect(surf, bg, self.rect, border_radius=6)
        pygame.draw.rect(surf, C_BORDER, self.rect, 1, border_radius=6)
        text_surf = font.render(self.label, True, C_TEXT)
        text_rect = text_surf.get_rect(center=self.rect.center)
        surf.blit(text_surf, text_rect)

    def handle_event(self, event) -> str | None:
        if event.type == pygame.MOUSEMOTION:
            self.hovered = self.rect.collidepoint(event.pos)
        if event.type == pygame.MOUSEBUTTONDOWN and self.rect.collidepoint(event.pos):
            return self.action
        return None


class BoardRenderer:
    def __init__(self, screen: pygame.Surface):
        self.screen = screen
        self.board_surf = pygame.Surface((BOARD_SIZE, BOARD_SIZE))
        self.overlay_surf = pygame.Surface((BOARD_SIZE, BOARD_SIZE), pygame.SRCALPHA)
        self.flipped = False   # True = black's perspective

        self.font_lg  = pygame.font.SysFont("Arial", 18, bold=True)
        self.font_md  = pygame.font.SysFont("Arial", 15)
        self.font_sm  = pygame.font.SysFont("Arial", 13)
        self.font_coord = pygame.font.SysFont("Arial", 13)

        bx = MARGIN
        by = 0
        # Build buttons
        btn_y_start = BOARD_SIZE + MARGIN + 10
        btn_h = 38
        bw = 110
        gap = 12
        buttons_info = [
            ((MARGIN, btn_y_start, bw, btn_h), "New Game", "new_game"),
            ((MARGIN + bw + gap, btn_y_start, bw, btn_h), "Undo Move", "undo"),
            ((MARGIN + 2*(bw+gap), btn_y_start, bw, btn_h), "Get Hint", "hint"),
            ((MARGIN + 3*(bw+gap), btn_y_start, bw, btn_h), "Puzzle Mode", "puzzle_mode"),
            ((MARGIN + 4*(bw+gap), btn_y_start, bw, btn_h), "Voice", "toggle_voice"),
        ]
        self.buttons: list[Button] = [
            Button(r, lbl, act) for r, lbl, act in buttons_info
        ]

        # Level buttons in panel
        px = BOARD_SIZE + MARGIN + 15
        self.level_buttons: list[Button] = [
            Button((px, 120, 80, 28), "Beginner", "level_beginner"),
            Button((px + 88, 120, 90, 28), "Intermediate", "level_intermediate"),
            Button((px, 155, 80, 28), "Expert", "level_expert"),
        ]
        self.puzzle_nav_buttons: list[Button] = [
            Button((px, 120, 90, 28), "< Prev", "puzzle_prev"),
            Button((px + 98, 120, 90, 28), "Next >", "puzzle_next"),
            Button((px, 155, 90, 28), "Random", "puzzle_random"),
            Button((px + 98, 155, 90, 28), "Hint", "puzzle_hint"),
        ]
        self.play_button = Button((px, 200, 80, 28), "Play Mode", "play_mode")
        self.flip_button = Button((px + 88, 200, 80, 28), "Flip Board", "flip_board")

    def board_offset(self):
        return (MARGIN, 0)

    def square_to_screen(self, sq: int) -> tuple[int, int]:
        """Return pixel coords (top-left) of a board square."""
        col = chess.square_file(sq)
        row = chess.square_rank(sq)
        if self.flipped:
            col = 7 - col
            row = 7 - row
        x = MARGIN + col * SQ
        y = (7 - row) * SQ
        return x, y

    def screen_to_square(self, px, py) -> int | None:
        """Convert screen coords to chess square index, or None if off-board."""
        bx, by = MARGIN, 0
        col = (px - bx) // SQ
        row = (py - by) // SQ
        if not (0 <= col < 8 and 0 <= row < 8):
            return None
        if self.flipped:
            col = 7 - col
            row = 7 - row
        file = col
        rank = 7 - row
        return chess.square(file, rank)

    def draw(self, game_state, puzzle_manager=None, voice_enabled=False, voice_listening=False):
        self.screen.fill(C_BG)
        self._draw_board(game_state, puzzle_manager)
        self._draw_coordinates()
        self._draw_panel(game_state, puzzle_manager, voice_enabled)
        self._draw_buttons(game_state, puzzle_manager, voice_enabled, voice_listening)
        pygame.display.flip()

    def _draw_board(self, gs, puzzle_manager):
        board = puzzle_manager.get_puzzle_board() if gs.mode == "puzzle" and puzzle_manager else gs.board
        self.overlay_surf.fill((0, 0, 0, 0))

        for rank in range(8):
            for file in range(8):
                sq = chess.square(file, rank)
                display_col = 7 - file if self.flipped else file
                display_row = rank if self.flipped else 7 - rank
                rx = MARGIN + display_col * SQ
                ry = display_row * SQ
                light = (file + rank) % 2 == 0

                # Base square
                color = C_LIGHT_SQ if light else C_DARK_SQ
                pygame.draw.rect(self.screen, color, (rx, ry, SQ, SQ))

                # Last move highlight
                if gs.last_move and sq in (gs.last_move.from_square, gs.last_move.to_square):
                    s = pygame.Surface((SQ, SQ), pygame.SRCALPHA)
                    s.fill(C_LAST_MOVE)
                    self.screen.blit(s, (rx, ry))

                # Selected square
                if gs.selected_square == sq:
                    s = pygame.Surface((SQ, SQ), pygame.SRCALPHA)
                    s.fill(C_HIGHLIGHT)
                    self.screen.blit(s, (rx, ry))

                # Hint highlight
                if gs.hint_move and sq in (gs.hint_move.from_square, gs.hint_move.to_square):
                    s = pygame.Surface((SQ, SQ), pygame.SRCALPHA)
                    s.fill(C_HINT)
                    self.screen.blit(s, (rx, ry))

                # Check highlight
                if board.is_check():
                    king_sq = board.king(board.turn)
                    if sq == king_sq:
                        s = pygame.Surface((SQ, SQ), pygame.SRCALPHA)
                        s.fill(C_CHECK)
                        self.screen.blit(s, (rx, ry))

                # Legal move dots
                if sq in gs.highlighted_squares:
                    cx_ = rx + SQ // 2
                    cy_ = ry + SQ // 2
                    piece_at = board.piece_at(sq)
                    if piece_at and piece_at.color != board.turn:
                        # Capture — ring
                        pygame.draw.circle(self.screen, (*C_LEGAL_DOT[:3], 120), (cx_, cy_), SQ//2 - 3, 4)
                    else:
                        # Empty — dot
                        pygame.draw.circle(self.screen, (*C_LEGAL_DOT[:3], 100), (cx_, cy_), SQ//6)

                # Draw piece
                piece = board.piece_at(sq)
                if piece:
                    draw_fn = PIECE_DRAW_FN.get(piece.piece_type)
                    if draw_fn:
                        draw_fn(self.screen, piece.color, rx + SQ//2, ry + SQ//2, SQ - 8)

        # Board border
        pygame.draw.rect(self.screen, C_BORDER, (MARGIN, 0, BOARD_SIZE, BOARD_SIZE), 2)

    def _draw_coordinates(self):
        files = "abcdefgh"
        ranks = "87654321"
        if self.flipped:
            files = files[::-1]
            ranks = ranks[::-1]
        for i in range(8):
            # File labels (bottom)
            fl = self.font_coord.render(files[i], True, C_TEXT_DIM)
            self.screen.blit(fl, (MARGIN + i * SQ + SQ//2 - 5, BOARD_SIZE + 4))
            # Rank labels (left)
            rl = self.font_coord.render(ranks[i], True, C_TEXT_DIM)
            self.screen.blit(rl, (MARGIN - 18, i * SQ + SQ//2 - 8))

    def _draw_panel(self, gs, puzzle_manager, voice_enabled):
        px = BOARD_SIZE + MARGIN + 10
        pw = PANEL_WIDTH - 20
        panel_rect = pygame.Rect(BOARD_SIZE + MARGIN, 0, PANEL_WIDTH, BOARD_SIZE + MARGIN)
        pygame.draw.rect(self.screen, C_PANEL_BG, panel_rect)

        y = 12
        # Mode header
        mode_label = "CHESS APP"
        if gs.mode == "puzzle":
            mode_label = "PUZZLE MODE"
        txt = self.font_lg.render(mode_label, True, C_TEXT)
        self.screen.blit(txt, (px, y));  y += 30

        if gs.mode == "puzzle" and puzzle_manager and puzzle_manager.current_puzzle:
            p = puzzle_manager.current_puzzle
            y = self._draw_puzzle_panel(px, y, pw, puzzle_manager, p)
        else:
            y = self._draw_play_panel(px, y, pw, gs, voice_enabled)

    def _draw_play_panel(self, px, y, pw, gs, voice_enabled):
        # Opening name
        opening = gs.opening_name
        if opening:
            txt = self.font_sm.render(opening, True, C_TEXT_DIM)
            self.screen.blit(txt, (px, y)); y += 18
        # Phase
        phase_colors = {"opening": (100, 200, 255), "middlegame": (255, 200, 100), "endgame": (255, 130, 130)}
        phase_c = phase_colors.get(gs.phase, C_TEXT_DIM)
        pt = self.font_sm.render(f"Phase: {gs.phase.capitalize()}", True, phase_c)
        self.screen.blit(pt, (px, y)); y += 22

        # Turn indicator
        if not gs.is_game_over():
            turn_str = "Your turn" if gs.is_player_turn else "AI thinking..."
            turn_c = C_TEXT_GOOD if gs.is_player_turn else C_TEXT_DIM
        else:
            turn_str = "Game over"
            turn_c = C_TEXT_BAD
        tt = self.font_md.render(turn_str, True, turn_c)
        self.screen.blit(tt, (px, y)); y += 22

        # Status
        if gs.status:
            st = self.font_md.render(gs.status, True, C_TEXT_BAD if "checkmate" in gs.status.lower() else C_TEXT)
            self.screen.blit(st, (px, y)); y += 22

        y += 6
        # Last AI comment
        if gs.last_comment:
            words = gs.last_comment.split()
            line = ""
            for w in words:
                if self.font_sm.size(line + w)[0] < pw - 5:
                    line += w + " "
                else:
                    t = self.font_sm.render(line, True, C_TEXT_DIM)
                    self.screen.blit(t, (px, y)); y += 17
                    line = w + " "
            if line:
                t = self.font_sm.render(line, True, C_TEXT_DIM)
                self.screen.blit(t, (px, y)); y += 17

        y += 8
        # Separator
        pygame.draw.line(self.screen, C_BORDER, (px, y), (px + pw, y)); y += 10

        # Level buttons header
        lv = self.font_sm.render("AI Level:", True, C_TEXT_DIM)
        self.screen.blit(lv, (px, y)); y += 22

        # Move history header
        mh_y = 250
        mh_label = self.font_sm.render("Move History:", True, C_TEXT_DIM)
        self.screen.blit(mh_label, (px, mh_y)); mh_y += 18

        # Show last 12 moves
        moves = gs.formatted_move_list()
        start = max(0, len(moves) - 12)
        for i, line in enumerate(moves[start:]):
            c = C_TEXT if i < len(moves) - 1 else (255, 255, 150)
            lt = self.font_sm.render(line, True, c)
            self.screen.blit(lt, (px, mh_y + i * 18))

        return y

    def _draw_puzzle_panel(self, px, y, pw, puzzle_manager, puzzle):
        # Puzzle name
        nm = self.font_md.render(puzzle.name, True, (255, 220, 100))
        self.screen.blit(nm, (px, y)); y += 22
        diff_c = {"beginner": (100, 220, 100), "intermediate": (255, 200, 80), "advanced": (255, 100, 100)}
        dc = self.font_sm.render(f"Difficulty: {puzzle.difficulty.capitalize()} | Theme: {puzzle.theme}", True, diff_c.get(puzzle.difficulty, C_TEXT_DIM))
        self.screen.blit(dc, (px, y)); y += 18

        # Progress
        total = len(puzzle.solution)
        prog_str = f"Move {puzzle_manager.move_index + 1} of {total}"
        pt = self.font_sm.render(prog_str, True, C_TEXT_DIM)
        self.screen.blit(pt, (px, y)); y += 20

        pygame.draw.line(self.screen, C_BORDER, (px, y), (px + pw, y)); y += 8

        # Description (wrapped)
        words = puzzle.description.split()
        line = ""
        for w in words:
            if self.font_sm.size(line + w)[0] < pw - 5:
                line += w + " "
            else:
                t = self.font_sm.render(line, True, C_TEXT)
                self.screen.blit(t, (px, y)); y += 17
                line = w + " "
        if line:
            t = self.font_sm.render(line, True, C_TEXT)
            self.screen.blit(t, (px, y)); y += 17

        y += 8
        # Status
        if puzzle_manager.completed:
            s = self.font_md.render("Puzzle Solved!", True, C_TEXT_GOOD)
            self.screen.blit(s, (px, y)); y += 22
        elif puzzle_manager.failed:
            s = self.font_sm.render("Incorrect — try again!", True, C_TEXT_BAD)
            self.screen.blit(s, (px, y)); y += 22

        y += 4
        # Puzzle number
        pn = self.font_sm.render(f"Puzzle {puzzle_manager.current_index + 1}/{puzzle_manager.total_puzzles}", True, C_TEXT_DIM)
        self.screen.blit(pn, (px, y)); y += 18

        return y

    def _draw_buttons(self, gs, puzzle_manager, voice_enabled, voice_listening):
        # Bottom row buttons
        for btn in self.buttons:
            if btn.action == "toggle_voice":
                btn.active = voice_enabled
                if voice_listening:
                    btn.label = "Listening..."
                    btn.color = (80, 140, 200)
                else:
                    btn.label = "Voice " + ("ON" if voice_enabled else "OFF")
                    btn.color = None
            btn.draw(self.screen, self.font_sm)

        # Panel buttons
        if gs.mode == "puzzle":
            for btn in self.puzzle_nav_buttons:
                btn.draw(self.screen, self.font_sm)
        else:
            for btn in self.level_buttons:
                btn.active = (btn.action == f"level_{gs.ai_level}")
                btn.draw(self.screen, self.font_sm)

        self.play_button.label = "Play Mode" if gs.mode == "puzzle" else "Play Mode"
        self.play_button.draw(self.screen, self.font_sm)
        self.flip_button.draw(self.screen, self.font_sm)

    def handle_button_event(self, event, gs) -> str | None:
        for btn in self.buttons:
            action = btn.handle_event(event)
            if action:
                return action
        if gs.mode == "puzzle":
            for btn in self.puzzle_nav_buttons:
                action = btn.handle_event(event)
                if action:
                    return action
        else:
            for btn in self.level_buttons:
                action = btn.handle_event(event)
                if action:
                    return action
        for btn in [self.play_button, self.flip_button]:
            action = btn.handle_event(event)
            if action:
                return action
        return None

    def show_promotion_dialog(self, color: chess.Color) -> chess.PieceType:
        """Simple promotion selection overlay."""
        pieces = [chess.QUEEN, chess.ROOK, chess.BISHOP, chess.KNIGHT]
        names  = ["Queen", "Rook", "Bishop", "Knight"]
        bw, bh = 120, 50
        total_w = len(pieces) * bw + (len(pieces) - 1) * 10
        start_x = (WINDOW_W - total_w) // 2
        y = WINDOW_H // 2 - bh // 2
        overlay = pygame.Surface((WINDOW_W, WINDOW_H), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 160))
        self.screen.blit(overlay, (0, 0))
        rects = []
        for i, (pt, name) in enumerate(zip(pieces, names)):
            rx = start_x + i * (bw + 10)
            r = pygame.Rect(rx, y, bw, bh)
            rects.append((r, pt))
            pygame.draw.rect(self.screen, C_BUTTON, r, border_radius=8)
            pygame.draw.rect(self.screen, C_BORDER, r, 2, border_radius=8)
            # Draw piece
            PIECE_DRAW_FN[pt](self.screen, color, rx + bw//2, y + bh//2 - 5, 36)
            lbl = self.font_sm.render(name, True, C_TEXT)
            self.screen.blit(lbl, (rx + bw//2 - lbl.get_width()//2, y + bh - 18))
        pygame.display.flip()
        while True:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    return chess.QUEEN
                if event.type == pygame.MOUSEBUTTONDOWN:
                    for r, pt in rects:
                        if r.collidepoint(event.pos):
                            return pt
            pygame.time.wait(30)

    def show_message(self, text: str, duration_ms: int = 2000):
        """Flash a message overlay."""
        overlay = pygame.Surface((WINDOW_W, 60), pygame.SRCALPHA)
        overlay.fill((20, 20, 30, 210))
        msg = self.font_lg.render(text, True, (255, 255, 150))
        overlay.blit(msg, (WINDOW_W//2 - msg.get_width()//2, 15))
        self.screen.blit(overlay, (0, WINDOW_H//2 - 30))
        pygame.display.flip()
        pygame.time.wait(duration_ms)
