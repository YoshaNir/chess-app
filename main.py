#!/usr/bin/env python3
"""
Chess App — play chess, solve puzzles, and interact by voice.
"""

import sys
import threading
import pygame
import chess

from game import GameState
from renderer import BoardRenderer, WINDOW_W, WINDOW_H, SQ, MARGIN
from ai import get_best_move, get_hint
from voice import VoiceInterface, parse_voice_move, move_to_speech
from puzzles import PuzzleManager
from openings import get_phase_tip


def run_ai(game_state: GameState, result_holder: list):
    """Run AI search in background thread."""
    board_copy = game_state.board.copy()
    move, comment = get_best_move(board_copy, level=game_state.ai_level)
    result_holder.clear()
    result_holder.append((move, comment))


def main():
    pygame.init()
    pygame.display.set_caption("Chess App — Play, Learn & Talk Chess")
    screen = pygame.display.set_mode((WINDOW_W, WINDOW_H))
    clock = pygame.time.Clock()

    game_state = GameState()
    renderer   = BoardRenderer(screen)
    voice      = VoiceInterface()
    puzzles    = PuzzleManager()
    puzzles.load_puzzle(0)

    ai_result: list = []
    ai_thread: threading.Thread | None = None
    voice_enabled = False
    thinking_overlay = False

    # Welcome message
    if voice.tts_available:
        voice.speak("Welcome to Chess App! I'm ready to play. You are White. Good luck!")

    def start_ai_thinking():
        nonlocal ai_thread, thinking_overlay
        ai_result.clear()
        ai_thread = threading.Thread(target=run_ai, args=(game_state, ai_result), daemon=True)
        ai_thread.start()
        thinking_overlay = True

    def apply_ai_move():
        nonlocal ai_thread, thinking_overlay
        if not ai_result:
            return
        move, comment = ai_result[0]
        ai_result.clear()
        ai_thread = None
        thinking_overlay = False
        if move and move in game_state.board.legal_moves:
            spoken = move_to_speech(game_state.board, move)
            game_state.push_move(move, comment)
            if voice_enabled and voice.tts_available:
                voice.speak(f"I play {spoken}. {comment}")
            if game_state.is_game_over():
                handle_game_over()

    def handle_game_over():
        status = game_state.status
        if voice_enabled and voice.tts_available:
            voice.speak(status)
        renderer.show_message(status, 3000)

    def handle_player_move(move: chess.Move):
        if move not in game_state.board.legal_moves:
            return
        # Check if pawn promotion
        piece = game_state.board.piece_at(move.from_square)
        if piece and piece.piece_type == chess.PAWN:
            rank = chess.square_rank(move.to_square)
            if (piece.color == chess.WHITE and rank == 7) or (piece.color == chess.BLACK and rank == 0):
                promo = renderer.show_promotion_dialog(piece.color)
                move = chess.Move(move.from_square, move.to_square, promotion=promo)
        spoken = move_to_speech(game_state.board, move)
        game_state.push_move(move)
        if voice_enabled and voice.tts_available:
            voice.speak(f"You played {spoken}.")
        if game_state.is_game_over():
            handle_game_over()
            return
        # AI responds
        if not game_state.is_player_turn:
            start_ai_thinking()

    def handle_puzzle_click(square: int):
        if puzzles.current_puzzle is None or puzzles.completed:
            return
        board = puzzles.get_puzzle_board()
        if board is None:
            return
        piece = board.piece_at(square)
        if game_state.selected_square is None:
            if piece and piece.color == board.turn:
                game_state.selected_square = square
                game_state.highlighted_squares = {
                    m.to_square for m in board.legal_moves if m.from_square == square
                }
        else:
            move = chess.Move(game_state.selected_square, square)
            promo_move = chess.Move(game_state.selected_square, square, promotion=chess.QUEEN)
            uci = None
            if move in board.legal_moves:
                uci = move.uci()
            elif promo_move in board.legal_moves:
                uci = promo_move.uci()
            game_state.selected_square = None
            game_state.highlighted_squares.clear()
            if uci:
                correct, msg = puzzles.check_move(uci)
                game_state.last_comment = msg
                if correct:
                    if voice_enabled and voice.tts_available:
                        voice.speak(msg)
                    if puzzles.completed:
                        renderer.show_message("Puzzle Solved!", 2000)
                else:
                    if voice_enabled and voice.tts_available:
                        voice.speak("Not quite. Try again.")
                    renderer.show_message("Incorrect move — try again!", 1500)
                # After a correct puzzle move, apply opponent's response if any
                if correct and not puzzles.completed:
                    # Apply the next solution move as opponent
                    next_board = puzzles.get_puzzle_board()
                    if next_board and puzzles.move_index < len(puzzles.current_puzzle.solution):
                        opp_uci = puzzles.current_puzzle.solution[puzzles.move_index]
                        opp_move = chess.Move.from_uci(opp_uci)
                        opp_spoken = move_to_speech(next_board, opp_move)
                        puzzles.check_move(opp_uci)
                        game_state.last_move = opp_move
                        if voice_enabled and voice.tts_available:
                            voice.speak(f"Opponent plays {opp_spoken}.")
            else:
                # reselect
                if piece and piece.color == board.turn:
                    game_state.selected_square = square
                    game_state.highlighted_squares = {
                        m.to_square for m in board.legal_moves if m.from_square == square
                    }

    running = True
    while running:
        clock.tick(60)

        # Poll AI result
        if ai_thread and not ai_thread.is_alive():
            apply_ai_move()

        # Poll voice input
        if voice_enabled:
            speech = voice.get_speech()
            if speech:
                if game_state.mode == "play":
                    command = parse_voice_move(speech, game_state.board)
                    if command == "undo":
                        game_state.undo_move()
                        game_state.last_comment = "Move undone."
                    elif command == "hint":
                        move, hint_text = get_hint(game_state.board, game_state.ai_level)
                        game_state.hint_move = move
                        game_state.last_comment = hint_text
                        if voice.tts_available:
                            voice.speak(hint_text)
                    elif command == "new game":
                        game_state.reset()
                        game_state.last_comment = "New game started. Good luck!"
                        if voice.tts_available:
                            voice.speak("New game! You're playing White.")
                    elif command and len(command) == 4 and game_state.is_player_turn:
                        try:
                            mv = chess.Move.from_uci(command)
                            if mv in game_state.board.legal_moves:
                                handle_player_move(mv)
                        except Exception:
                            pass
                    else:
                        if voice.tts_available:
                            voice.speak("I didn't catch that move. Try saying something like: pawn to e4.")

        # Events
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_n:
                    game_state.reset()
                    game_state.last_comment = "New game!"
                    if voice_enabled and voice.tts_available:
                        voice.speak("New game started!")
                elif event.key == pygame.K_u:
                    if game_state.mode == "play":
                        ok = game_state.undo_move()
                        game_state.last_comment = "Move undone." if ok else "Nothing to undo."
                elif event.key == pygame.K_h:
                    if game_state.mode == "play":
                        move, hint_text = get_hint(game_state.board, game_state.ai_level)
                        game_state.hint_move = move
                        game_state.last_comment = hint_text
                        if voice_enabled and voice.tts_available:
                            voice.speak(hint_text)
                elif event.key == pygame.K_v:
                    voice_enabled = not voice_enabled
                    if voice_enabled:
                        voice.start_listening()
                        if voice.tts_available:
                            voice.speak("Voice activated. I'm listening.")
                    else:
                        voice.stop_listening()
                elif event.key == pygame.K_f:
                    renderer.flipped = not renderer.flipped
                elif event.key == pygame.K_t:
                    tip = get_phase_tip(game_state.phase)
                    game_state.last_comment = tip
                    if voice_enabled and voice.tts_available:
                        voice.speak(tip)
                elif event.key == pygame.K_q:
                    running = False

            # Button handling
            action = renderer.handle_button_event(event, game_state)
            if action:
                if action == "new_game":
                    game_state.reset()
                    game_state.mode = "play"
                    game_state.last_comment = "New game! Good luck."
                    if voice_enabled and voice.tts_available:
                        voice.speak("New game started! You play White.")
                elif action == "undo":
                    if game_state.mode == "play":
                        ok = game_state.undo_move()
                        game_state.last_comment = "Move undone." if ok else "Nothing to undo."
                elif action == "hint":
                    if game_state.mode == "play":
                        move, hint_text = get_hint(game_state.board, game_state.ai_level)
                        game_state.hint_move = move
                        game_state.last_comment = hint_text
                        if voice_enabled and voice.tts_available:
                            voice.speak(hint_text)
                elif action == "puzzle_mode":
                    game_state.mode = "puzzle"
                    game_state.selected_square = None
                    game_state.highlighted_squares.clear()
                    game_state.last_comment = f"Puzzle: {puzzles.current_puzzle.name}" if puzzles.current_puzzle else ""
                    if voice_enabled and voice.tts_available:
                        voice.speak("Puzzle mode. " + (puzzles.current_puzzle.description if puzzles.current_puzzle else ""))
                elif action == "play_mode":
                    game_state.mode = "play"
                    game_state.selected_square = None
                    game_state.highlighted_squares.clear()
                elif action == "toggle_voice":
                    voice_enabled = not voice_enabled
                    if voice_enabled:
                        voice.start_listening()
                        if voice.tts_available:
                            voice.speak("Voice enabled.")
                    else:
                        voice.stop_listening()
                elif action == "flip_board":
                    renderer.flipped = not renderer.flipped
                elif action.startswith("level_"):
                    level = action.split("_", 1)[1]
                    game_state.ai_level = level
                    game_state.last_comment = f"AI level set to {level.capitalize()}."
                    if voice_enabled and voice.tts_available:
                        voice.speak(f"Difficulty set to {level}.")
                elif action == "puzzle_prev":
                    p = puzzles.prev_puzzle()
                    game_state.selected_square = None
                    game_state.highlighted_squares.clear()
                    game_state.last_move = None
                    game_state.last_comment = p.name if p else ""
                    if voice_enabled and voice.tts_available and p:
                        voice.speak(p.description)
                elif action == "puzzle_next":
                    p = puzzles.next_puzzle()
                    game_state.selected_square = None
                    game_state.highlighted_squares.clear()
                    game_state.last_move = None
                    game_state.last_comment = p.name if p else ""
                    if voice_enabled and voice.tts_available and p:
                        voice.speak(p.description)
                elif action == "puzzle_random":
                    p = puzzles.random_puzzle()
                    game_state.selected_square = None
                    game_state.highlighted_squares.clear()
                    game_state.last_move = None
                    game_state.last_comment = p.name if p else ""
                    if voice_enabled and voice.tts_available and p:
                        voice.speak(p.description)
                elif action == "puzzle_hint":
                    hint = puzzles.get_hint()
                    game_state.last_comment = hint
                    if voice_enabled and voice.tts_available:
                        voice.speak(hint)

            # Board click
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                mx, my = event.pos
                sq = renderer.screen_to_square(mx, my)
                if sq is not None:
                    if game_state.mode == "puzzle":
                        handle_puzzle_click(sq)
                    elif game_state.mode == "play" and game_state.is_player_turn and not thinking_overlay:
                        move = game_state.select_square(sq)
                        if move:
                            handle_player_move(move)

        # Render
        board_for_render = game_state
        renderer.draw(
            game_state,
            puzzle_manager=puzzles if game_state.mode == "puzzle" else None,
            voice_enabled=voice_enabled,
            voice_listening=voice_enabled and voice.stt_available,
        )

        # Thinking overlay
        if thinking_overlay:
            s = pygame.Surface((BOARD_SIZE := 640, 36), pygame.SRCALPHA)
            s.fill((20, 20, 30, 200))
            msg = renderer.font_md.render("AI is thinking...", True, (255, 220, 80))
            s.blit(msg, (MARGIN + 10, 8))
            screen.blit(s, (0, WINDOW_H - 80))
            pygame.display.flip()

    voice.shutdown()
    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()
