# ♟️ Chess App

A Python chess app with an AI opponent, opening theory, puzzles, and voice support.

## Features

- Play against an AI opponent
- Learn chess openings
- Solve puzzles
- Voice commands and text-to-speech feedback

---

## Requirements

- Python 3.9 or higher
- Microphone (for voice features)
- Speakers or headphones

---

## Installation

### 🪟 Windows

1. **Install Python** (if not already installed):
   - Download from [python.org/downloads](https://www.python.org/downloads/)
   - During install, check **"Add Python to PATH"**

2. **Clone the repo:**
   ```
   git clone https://github.com/YoshaNir/chess-app.git
   cd chess-app
   ```

3. **Install dependencies:**
   ```
   pip install -r requirements.txt
   ```

4. **Run the app:**
   ```
   python main.py
   ```

> All libraries install cleanly on Windows with no extra steps.

---

### 🍎 macOS

1. **Install Python** (if not already installed):
   ```bash
   brew install python
   ```
   > Don't have Homebrew? Install it from [brew.sh](https://brew.sh)

2. **Install PortAudio** (required by PyAudio for voice):
   ```bash
   brew install portaudio
   ```

3. **Clone the repo:**
   ```bash
   git clone https://github.com/YoshaNir/chess-app.git
   cd chess-app
   ```

4. **Create a virtual environment and install dependencies:**
   ```bash
   python3 -m venv venv
   source venv/bin/activate
   pip install -r requirements.txt
   ```

5. **Run the app:**
   ```bash
   python main.py
   ```

> **Microphone permission:** macOS will ask for microphone access the first time voice is used — click Allow.

---

### 🐧 Linux (Ubuntu / Debian)

1. **Install system dependencies:**
   ```bash
   sudo apt update
   sudo apt install python3 python3-pip python3-venv portaudio19-dev espeak
   ```

2. **Clone the repo:**
   ```bash
   git clone https://github.com/YoshaNir/chess-app.git
   cd chess-app
   ```

3. **Create a virtual environment and install dependencies:**
   ```bash
   python3 -m venv venv
   source venv/bin/activate
   pip install -r requirements.txt
   ```

4. **Run the app:**
   ```bash
   python main.py
   ```

> **Fedora / RHEL:** replace the `apt` command with:
> `sudo dnf install python3 python3-pip portaudio-devel espeak`

---

## Troubleshooting

| Problem | Fix |
|---|---|
| `PyAudio` install fails on macOS | Run `brew install portaudio` first |
| `PyAudio` install fails on Linux | Run `sudo apt install portaudio19-dev` first |
| No sound / voice on Linux | Install `espeak`: `sudo apt install espeak` |
| `pygame` display error on Linux | Install: `sudo apt install python3-pygame` |
