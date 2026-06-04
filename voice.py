"""Voice interface: text-to-speech and speech-to-text."""

import threading
import queue
import re
import chess

# TTS
try:
    import pyttsx3
    TTS_AVAILABLE = True
except ImportError:
    TTS_AVAILABLE = False

# STT
try:
    import speech_recognition as sr
    STT_AVAILABLE = True
except ImportError:
    STT_AVAILABLE = False

# Map spoken piece names to chess piece types
PIECE_ALIASES = {
    "pawn": chess.PAWN, "pawns": chess.PAWN,
    "knight": chess.KNIGHT, "horse": chess.KNIGHT, "knights": chess.KNIGHT,
    "bishop": chess.BISHOP, "bishops": chess.BISHOP,
    "rook": chess.ROOK, "rooks": chess.ROOK, "castle": chess.ROOK, "castles": chess.ROOK,
    "queen": chess.QUEEN, "queens": chess.QUEEN,
    "king": chess.KING, "kings": chess.KING,
}

FILE_ALIASES = {"a": 0, "b": 1, "c": 2, "d": 3, "e": 4, "f": 5, "g": 6, "h": 7}
FILE_SPOKEN = {
    "alpha": "a", "bravo": "b", "charlie": "c", "delta": "d",
    "echo": "e", "foxtrot": "f", "golf": "g", "hotel": "h",
}


def parse_voice_move(text: str, board: chess.Board) -> str | None:
    """
    Parse a spoken move into UCI notation.
    Accepts: 'e4', 'e2 to e4', 'pawn to e4', 'knight f3', 'castle kingside', etc.
    Returns UCI string or None.
    """
    text = text.lower().strip()
    text = re.sub(r"[,.]", "", text)

    # Castling
    if re.search(r"castle king|castl.*king|short castle|king.?side", text):
        if board.turn == chess.WHITE:
            return "e1g1"
        else:
            return "e8g8"
    if re.search(r"castle queen|castl.*queen|long castle|queen.?side", text):
        if board.turn == chess.WHITE:
            return "e1c1"
        else:
            return "e8c8"

    # Replace spoken NATO alphabet with letters
    for spoken, letter in FILE_SPOKEN.items():
        text = re.sub(r"\b" + spoken + r"\b", letter, text)

    # "resign" or "draw"
    if "resign" in text:
        return "resign"
    if "draw" in text:
        return "draw"
    if "hint" in text:
        return "hint"
    if "undo" in text or "take back" in text:
        return "undo"
    if "new game" in text:
        return "new game"

    # Remove filler words
    text = re.sub(r"\b(to|from|the|a|an|moves?|goes?|plays?|play)\b", " ", text)
    text = re.sub(r"\s+", " ", text).strip()

    # Try to find a square coordinate like e4, d5, etc.
    squares = re.findall(r"[a-h][1-8]", text)
    piece_match = None
    for word in text.split():
        if word in PIECE_ALIASES:
            piece_match = PIECE_ALIASES[word]
            break

    if len(squares) == 2:
        # Direct from-to: "e2 e4"
        try:
            mv = chess.Move.from_uci(squares[0] + squares[1])
            if mv in board.legal_moves:
                return mv.uci()
        except Exception:
            pass

    if len(squares) == 1:
        to_sq = chess.parse_square(squares[0])
        # Find a legal move to that square
        candidates = [m for m in board.legal_moves if m.to_square == to_sq]
        if piece_match:
            candidates = [
                m for m in candidates
                if board.piece_type_at(m.from_square) == piece_match
            ]
        if len(candidates) == 1:
            return candidates[0].uci()

    return None


class VoiceInterface:
    def __init__(self):
        self.tts_engine = None
        self.recognizer = None
        self.microphone = None
        self.listening = False
        self.enabled = False
        self.speech_queue: queue.Queue[str] = queue.Queue()
        self.tts_queue: queue.Queue[str] = queue.Queue()
        self._listen_thread = None
        self._tts_thread = None
        self._init_tts()
        self._init_stt()
        self._start_tts_thread()

    def _init_tts(self):
        if not TTS_AVAILABLE:
            print("[Voice] pyttsx3 not available — TTS disabled.")
            return
        try:
            self.tts_engine = pyttsx3.init()
            self.tts_engine.setProperty("rate", 165)
            self.tts_engine.setProperty("volume", 0.9)
            # Try to set a pleasant voice
            voices = self.tts_engine.getProperty("voices")
            for v in voices:
                if "premium" in v.name.lower() or "samantha" in v.name.lower():
                    self.tts_engine.setProperty("voice", v.id)
                    break
        except Exception as e:
            print(f"[Voice] TTS init error: {e}")
            self.tts_engine = None

    def _init_stt(self):
        if not STT_AVAILABLE:
            print("[Voice] SpeechRecognition not available — STT disabled.")
            return
        try:
            self.recognizer = sr.Recognizer()
            self.recognizer.energy_threshold = 300
            self.recognizer.dynamic_energy_threshold = True
            self.microphone = sr.Microphone()
        except Exception as e:
            print(f"[Voice] STT init error: {e}")
            self.recognizer = None

    def _start_tts_thread(self):
        def tts_worker():
            while True:
                text = self.tts_queue.get()
                if text is None:
                    break
                self._speak_sync(text)
                self.tts_queue.task_done()

        self._tts_thread = threading.Thread(target=tts_worker, daemon=True)
        self._tts_thread.start()

    def _speak_sync(self, text: str):
        if not self.tts_engine:
            return
        try:
            self.tts_engine.say(text)
            self.tts_engine.runAndWait()
        except Exception as e:
            print(f"[Voice] TTS speak error: {e}")

    def speak(self, text: str):
        """Queue text for speech."""
        print(f"[Voice] Speaking: {text}")
        self.tts_queue.put(text)

    @property
    def tts_available(self) -> bool:
        return self.tts_engine is not None

    @property
    def stt_available(self) -> bool:
        return self.recognizer is not None and self.microphone is not None

    def start_listening(self):
        if not self.stt_available or self.listening:
            return
        self.listening = True
        self._listen_thread = threading.Thread(target=self._listen_loop, daemon=True)
        self._listen_thread.start()

    def stop_listening(self):
        self.listening = False

    def _listen_loop(self):
        with self.microphone as source:
            self.recognizer.adjust_for_ambient_noise(source, duration=0.5)
        while self.listening:
            try:
                with self.microphone as source:
                    audio = self.recognizer.listen(source, timeout=2, phrase_time_limit=5)
                text = self.recognizer.recognize_google(audio)
                print(f"[Voice] Heard: {text}")
                self.speech_queue.put(text)
            except sr.WaitTimeoutError:
                pass
            except sr.UnknownValueError:
                pass
            except sr.RequestError as e:
                print(f"[Voice] STT API error: {e}")
            except Exception as e:
                print(f"[Voice] Listen error: {e}")

    def get_speech(self) -> str | None:
        """Non-blocking — returns the latest transcribed text or None."""
        try:
            return self.speech_queue.get_nowait()
        except queue.Empty:
            return None

    def shutdown(self):
        self.stop_listening()
        self.tts_queue.put(None)


def move_to_speech(board: chess.Board, move: chess.Move) -> str:
    """Convert a chess move to a readable spoken string."""
    piece = board.piece_at(move.from_square)
    piece_name = chess.piece_name(piece.piece_type).capitalize() if piece else "Piece"
    from_name = chess.square_name(move.from_square)
    to_name = chess.square_name(move.to_square)

    if board.is_castling(move):
        if chess.square_file(move.to_square) == 6:
            return "Castle kingside"
        else:
            return "Castle queenside"

    captured = board.piece_at(move.to_square)
    if captured:
        cap_name = chess.piece_name(captured.piece_type)
        text = f"{piece_name} takes {cap_name} on {to_name}"
    else:
        text = f"{piece_name} to {to_name}"

    if move.promotion:
        promo_name = chess.piece_name(move.promotion)
        text += f", promotes to {promo_name}"

    return text
