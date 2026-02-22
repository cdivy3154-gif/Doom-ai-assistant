"""
Doom AI Assistant - Flask Server
Main server handling voice-to-voice AI pipeline.
Binds to localhost only for maximum security.
"""

import os
import io
import logging
import tempfile
from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
from config import Config
from sanitizer import InputSanitizer
from sarvam_client import SarvamClient
from openrouter_client import OpenRouterClient

# Try to import pydub for audio conversion (WebM → WAV)
try:
    from pydub import AudioSegment
    # Use ffmpeg bundled with imageio-ffmpeg if system ffmpeg not found
    try:
        import imageio_ffmpeg
        AudioSegment.converter = imageio_ffmpeg.get_ffmpeg_exe()
    except ImportError:
        pass
    HAS_PYDUB = True
except ImportError:
    HAS_PYDUB = False

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="[DOOM] %(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger("doom.server")

# Initialize Flask app
app = Flask(__name__, static_folder="static", static_url_path="")
CORS(app)

# Initialize components
sanitizer = InputSanitizer()
sarvam = SarvamClient()
openrouter = OpenRouterClient()

# Privacy mode state
privacy_mode = False


def convert_audio_to_wav(audio_data: bytes, filename: str) -> tuple:
    """Convert audio to WAV format for Sarvam STT compatibility."""
    if filename.lower().endswith('.wav'):
        return audio_data, "audio.wav"

    if not HAS_PYDUB:
        logger.warning("pydub not available, sending raw audio to STT")
        return audio_data, filename

    try:
        ext = filename.rsplit('.', 1)[-1].lower() if '.' in filename else 'webm'
        format_map = {
            'webm': 'webm', 'ogg': 'ogg', 'mp3': 'mp3',
            'mp4': 'mp4', 'm4a': 'mp4', 'flac': 'flac',
        }
        fmt = format_map.get(ext, 'webm')

        audio = AudioSegment.from_file(io.BytesIO(audio_data), format=fmt)
        wav_buffer = io.BytesIO()
        audio.export(wav_buffer, format="wav")
        wav_data = wav_buffer.getvalue()
        logger.info("Converted %s to WAV: %d -> %d bytes", fmt, len(audio_data), len(wav_data))
        return wav_data, "audio.wav"
    except Exception as e:
        logger.error("Audio conversion failed: %s. Sending raw audio.", str(e))
        return audio_data, filename


@app.route("/")
def serve_index():
    """Serve the main Doom AI interface."""
    return send_from_directory(app.static_folder, "index.html")


@app.route("/api/health", methods=["GET"])
def health_check():
    """Health check endpoint."""
    missing_keys = Config.validate()
    return jsonify({
        "status": "online",
        "assistant": "DOOM",
        "privacy_mode": privacy_mode,
        "api_keys_configured": len(missing_keys) == 0,
        "missing_keys": missing_keys,
        "conversation_length": openrouter.get_history_length(),
    })


@app.route("/api/chat", methods=["POST"])
def chat():
    """
    Main voice-to-voice chat endpoint.
    Pipeline: Audio → Convert → STT → Sanitize → LLM → TTS → Response
    """
    global privacy_mode

    if privacy_mode:
        return jsonify({
            "success": False,
            "error": "Privacy Mode is active. Disable it to use voice features.",
            "privacy_mode": True,
        }), 403

    if "audio" not in request.files:
        return jsonify({"success": False, "error": "No audio file provided"}), 400

    audio_file = request.files["audio"]
    audio_data = audio_file.read()

    if len(audio_data) == 0:
        return jsonify({"success": False, "error": "Empty audio file"}), 400

    logger.info("Received audio: %d bytes, filename: %s", len(audio_data), audio_file.filename)

    # Step 1: Convert audio to WAV (browsers record WebM)
    wav_data, wav_filename = convert_audio_to_wav(
        audio_data, audio_file.filename or "recording.webm"
    )

    # Step 2: Speech-to-Text
    stt_result = sarvam.speech_to_text(wav_data, wav_filename)
    if not stt_result["success"]:
        return jsonify({
            "success": False,
            "error": stt_result.get("error", "Speech recognition failed"),
            "step": "stt",
        }), 500

    user_text = stt_result["transcript"]
    if not user_text.strip():
        return jsonify({
            "success": False,
            "error": "Could not understand the audio. Please try again.",
            "step": "stt",
        }), 400

    logger.info("Transcribed: %s", user_text[:100])

    # Step 3: Sanitize input
    sanitize_result = sanitizer.sanitize(user_text)
    cleaned_text = sanitize_result["cleaned_text"]
    warnings = sanitize_result["warnings"]

    if sanitize_result["redacted_count"] > 0:
        logger.info("Sanitized %d sensitive items", sanitize_result["redacted_count"])

    # Step 4: LLM Processing
    llm_result = openrouter.chat(cleaned_text)
    if not llm_result["success"]:
        return jsonify({
            "success": False,
            "error": llm_result.get("error", "AI processing failed"),
            "step": "llm",
            "user_text": user_text,
        }), 500

    ai_response = llm_result["response"]
    logger.info("AI response: %s", ai_response[:100])

    # Step 5: Text-to-Speech
    tts_result = sarvam.text_to_speech(ai_response)
    if not tts_result["success"]:
        # Still return text response even if TTS fails
        return jsonify({
            "success": True,
            "user_text": user_text,
            "ai_response": ai_response,
            "audio_base64": "",
            "tts_error": tts_result.get("error", "TTS failed"),
            "warnings": warnings,
        })

    return jsonify({
        "success": True,
        "user_text": user_text,
        "ai_response": ai_response,
        "audio_base64": tts_result["audio_base64"],
        "warnings": warnings,
    })


@app.route("/api/text-chat", methods=["POST"])
def text_chat():
    """Text-only chat endpoint (typing mode)."""
    global privacy_mode

    if privacy_mode:
        return jsonify({
            "success": False,
            "error": "Privacy Mode is active.",
            "privacy_mode": True,
        }), 403

    data = request.get_json()
    if not data or "message" not in data:
        return jsonify({"success": False, "error": "No message provided"}), 400

    user_text = data["message"].strip()
    if not user_text:
        return jsonify({"success": False, "error": "Empty message"}), 400

    # Sanitize
    sanitize_result = sanitizer.sanitize(user_text)
    cleaned_text = sanitize_result["cleaned_text"]
    warnings = sanitize_result["warnings"]

    # LLM
    llm_result = openrouter.chat(cleaned_text)
    if not llm_result["success"]:
        return jsonify({
            "success": False,
            "error": llm_result.get("error", "AI processing failed"),
        }), 500

    ai_response = llm_result["response"]

    # TTS (non-blocking — still return text if TTS fails)
    tts_result = sarvam.text_to_speech(ai_response)

    return jsonify({
        "success": True,
        "user_text": user_text,
        "ai_response": ai_response,
        "audio_base64": tts_result.get("audio_base64", "") if tts_result["success"] else "",
        "warnings": warnings,
    })


@app.route("/api/privacy-mode", methods=["POST"])
def toggle_privacy_mode():
    """Toggle privacy mode on/off."""
    global privacy_mode
    data = request.get_json() or {}
    privacy_mode = data.get("enabled", not privacy_mode)
    logger.info("Privacy mode: %s", "ENABLED" if privacy_mode else "DISABLED")
    return jsonify({
        "success": True,
        "privacy_mode": privacy_mode,
        "message": (
            "Privacy Mode ENABLED — All external API calls are blocked. "
            "Your data stays completely local."
            if privacy_mode
            else "Privacy Mode DISABLED — Voice features are now active."
        ),
    })


@app.route("/api/clear-history", methods=["POST"])
def clear_history():
    """Clear conversation history."""
    openrouter.clear_history()
    return jsonify({
        "success": True,
        "message": "Conversation history cleared, Sir.",
    })


if __name__ == "__main__":
    # Validate configuration
    missing = Config.validate()
    if missing:
        logger.warning(
            "Missing API keys: %s. Add them to your .env file.", ", ".join(missing)
        )
        logger.warning("The server will start but API calls will fail.")

    if HAS_PYDUB:
        logger.info("Audio conversion: pydub loaded (WebM → WAV)")
    else:
        logger.warning("pydub not found — voice may not work with some browsers")

    logger.info("=" * 50)
    logger.info("  DOOM AI ASSISTANT — Online")
    logger.info("  Model: %s", Config.OPENROUTER_MODEL)
    logger.info("  Binding to %s:%s (localhost only)", Config.HOST, Config.PORT)
    logger.info("  Privacy Mode: %s", "ON" if privacy_mode else "OFF")
    logger.info("=" * 50)

    app.run(
        host=Config.HOST,
        port=Config.PORT,
        debug=Config.DEBUG,
    )
