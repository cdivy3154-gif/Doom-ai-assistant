<p align="center">
  <h1 align="center">🤖 DOOM AI Assistant</h1>
  <p align="center">
    <em>A voice-powered personal AI assistant with real-time intelligence, privacy-first design, and a JARVIS-inspired personality.</em>
  </p>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.8+-blue?logo=python&logoColor=white" alt="Python">
  <img src="https://img.shields.io/badge/Flask-Server-black?logo=flask" alt="Flask">
  <img src="https://img.shields.io/badge/AI-OpenRouter-purple" alt="OpenRouter">
  <img src="https://img.shields.io/badge/Voice-Sarvam_AI-green" alt="Sarvam AI">
  <img src="https://img.shields.io/badge/License-MIT-yellow" alt="License">
</p>

---

## ✨ Features

| Feature | Description |
|---------|-------------|
| 🎤 **Voice Chat** | Full voice-to-voice pipeline — speak naturally and hear DOOM respond |
| ⌨️ **Text Chat** | Type your queries when you prefer text input |
| 🧠 **Multi-Model AI** | Powered by OpenRouter with automatic fallback across 6 free LLM models |
| 🔒 **Privacy Mode** | One-click toggle that blocks all external API calls — your data stays local |
| 🛡️ **PII Sanitizer** | Automatically redacts emails, phone numbers, credit cards, Aadhaar, PAN, SSNs, passwords, and API keys before they reach any external API |
| 🌤️ **Live Weather** | Real-time weather data via wttr.in with auto-detected or specified location |
| 📰 **News Headlines** | Latest news via DuckDuckGo with topic-specific filtering |
| 🔍 **Web Search** | Instant web search powered by DuckDuckGo |
| 🕐 **Time & Date** | Current local date, time, and timezone information |
| 💬 **Conversation Memory** | Maintains context across messages (up to 20 messages) |

---

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────┐
│                  Browser (Frontend)                 │
│          index.html + app.js + styles.css           │
└──────────────────────┬──────────────────────────────┘
                       │  HTTP API
┌──────────────────────▼──────────────────────────────┐
│                 Flask Server (server.py)             │
│                                                     │
│  Audio → Convert → STT → Sanitize → LLM → TTS      │
│                                                     │
│  ┌──────────┐ ┌──────────────┐ ┌──────────────────┐ │
│  │Sanitizer │ │ Sarvam Client│ │ OpenRouter Client │ │
│  │(PII scan)│ │ (STT + TTS)  │ │ (LLM + fallback) │ │
│  └──────────┘ └──────────────┘ └────────┬─────────┘ │
│                                         │           │
│                              ┌──────────▼─────────┐ │
│                              │  Real-Time Tools   │ │
│                              │ Weather/News/Search │ │
│                              └────────────────────┘ │
└─────────────────────────────────────────────────────┘
```

---

## 📁 Project Structure

```
Doom-ai-assistant/
├── server.py              # Flask server & API routes
├── config.py              # Centralized configuration & environment variables
├── openrouter_client.py   # LLM client with multi-model fallback
├── sarvam_client.py       # Sarvam AI STT/TTS client
├── sanitizer.py           # PII detection & redaction engine
├── realtime_tools.py      # Weather, news, search & time tools
├── requirements.txt       # Python dependencies
├── .env.example           # Environment variable template
├── .env                   # Your API keys (git-ignored)
├── .gitignore             # Git ignore rules
└── static/
    ├── index.html         # Main UI page
    ├── app.js             # Frontend logic (voice recording, API calls)
    └── styles.css         # Styling & animations
```

---

## 🚀 Getting Started

### Prerequisites

- **Python 3.8+**
- **API Keys** (both free to obtain):
  - [OpenRouter API Key](https://openrouter.ai/keys) — for AI chat completions
  - [Sarvam AI API Key](https://www.sarvam.ai/) — for speech-to-text & text-to-speech

### Installation

1. **Clone the repository**
   ```bash
   git clone https://github.com/cdivy3154-gif/Doom-ai-assistant.git
   cd Doom-ai-assistant
   ```

2. **Create a virtual environment** (recommended)
   ```bash
   python -m venv venv

   # Windows
   venv\Scripts\activate

   # macOS/Linux
   source venv/bin/activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Set up environment variables**
   ```bash
   cp .env.example .env
   ```
   Open `.env` and add your API keys:
   ```env
   OPENROUTER_API_KEY=your_openrouter_api_key_here
   SARVAM_API_KEY=your_sarvam_api_key_here
   ```

5. **Run the server**
   ```bash
   python server.py
   ```

6. **Open in browser**
   ```
   http://127.0.0.1:5000
   ```

---

## 🔌 API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET`  | `/` | Serves the main UI |
| `GET`  | `/api/health` | Health check & system status |
| `POST` | `/api/chat` | Voice chat (audio file → AI response + audio) |
| `POST` | `/api/text-chat` | Text chat (JSON message → AI response + audio) |
| `POST` | `/api/privacy-mode` | Toggle privacy mode on/off |
| `POST` | `/api/clear-history` | Clear conversation history |

---

## 🧠 AI Models

DOOM uses **OpenRouter** to access free LLM models with automatic fallback:

| Priority | Model |
|----------|-------|
| 1 (Primary) | `nvidia/nemotron-nano-9b-v2:free` |
| 2 | `meta-llama/llama-3.3-70b-instruct:free` |
| 3 | `mistralai/mistral-small-3.1-24b-instruct:free` |
| 4 | `nousresearch/hermes-3-llama-3.1-405b:free` |
| 5 | `deepseek/deepseek-r1-0528:free` |
| 6 | `qwen/qwen3-4b:free` |

If a model returns a 429 (rate limit), 404, or 503 error, DOOM automatically tries the next model in the list.

---

## 🛡️ Security & Privacy

DOOM is designed with **security as a core principle**:

- **PII Auto-Redaction** — Emails, phone numbers, credit cards, Aadhaar numbers, PAN cards, SSNs, passwords, and API keys are automatically scrubbed before reaching any external API.
- **Privacy Mode** — Instantly blocks all outbound API calls. When enabled, no data leaves your machine.
- **Localhost Binding** — The server binds to `127.0.0.1` only, preventing external network access.
- **No Data Storage** — Conversation history is kept in-memory only and cleared on server restart.

---

## 🌐 Real-Time Data

DOOM automatically detects when you ask about live information and fetches it:

- **"What's the weather in Mumbai?"** → Fetches from wttr.in
- **"Latest news about technology"** → Searches DuckDuckGo News
- **"Search for Python 3.13 features"** → Runs a DuckDuckGo web search
- **"What time is it?"** → Returns local date, time, and timezone

---

## ⚙️ Configuration

All settings are centralized in `config.py` and can be overridden via environment variables:

| Setting | Default | Description |
|---------|---------|-------------|
| `HOST` | `127.0.0.1` | Server bind address |
| `PORT` | `5000` | Server port |
| `DEBUG` | `True` | Flask debug mode |
| `MAX_CONVERSATION_HISTORY` | `20` | Max messages kept in memory |
| `REALTIME_ENABLED` | `True` | Enable/disable real-time data tools |
| `SARVAM_LANGUAGE` | `en-IN` | Speech recognition language |
| `SARVAM_TTS_SPEAKER` | `aditya` | TTS voice selection |

---

## 🤝 Contributing

Contributions are welcome! Feel free to:

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

---


---

<p align="center">
  <em>Built with 🔥 by the DOOM team</em>
</p>
