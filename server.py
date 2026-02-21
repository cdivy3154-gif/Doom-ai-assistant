"""
Doom AI Assistant - Flask Server
Main server handling voice-to-voice AI pipeline.
Binds to localhost only for maximum security.
"""

import os
import logging
import tempfile
from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
from config import Config
from sanitizer import InputSanitizer
from sarvam_client import SarvamClient
from openrouter_client import OpenRouterClient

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
    Accepts audio file, returns AI response with TTS audio.

    Pipeline: Audio → STT → Sanitize → LLM → TTS → Response
    """
    global privacy_mode

    # Check privacy mode
    if privacy_mode:
        return jsonify({
            "success": False,
            "error": "Privacy Mode is active. External API calls are disabled. "
                     "Disable Privacy Mode to use voice features.",
            "privacy_mode": True,
        }), 403

    # Check for audio file
    if "audio" not in request.files:
        return jsonify({
            "success": False,
            "error": "No audio file provided",
        }), 400

    audio_file = request.files["audio"]
    audio_data = audio_file.read()

    if len(audio_data) == 0:
        return jsonify({
            "success": False,
            "error": "Empty audio file",
        }), 400

    logger.info("Received audio: %d bytes", len(audio_data))

    # Step 1: Speech-to-Text
    stt_result = sarvam.speech_to_text(audio_data, audio_file.filename or "audio.wav")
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

    # Step 2: Sanitize input
    sanitize_result = sanitizer.sanitize(user_text)
    cleaned_text = sanitize_result["cleaned_text"]
    warnings = sanitize_result["warnings"]

    if sanitize_result["redacted_count"] > 0:
        logger.info(
            "Sanitized %d sensitive items from input",
            sanitize_result["redacted_count"],
        )

    # Step 3: LLM Processing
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

    # Step 4: Text-to-Speech
    tts_result = sarvam.text_to_speech(ai_response)
    if not tts_result["success"]:
        # Still return the text response even if TTS fails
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
    """
    Text-only chat endpoint (fallback / typing mode).
    Accepts JSON with 'message', returns AI response with optional TTS.
    """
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

    # TTS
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

    logger.info("=" * 50)
    logger.info("  DOOM AI ASSISTANT — Online")
    logger.info("  Binding to %s:%s (localhost only)", Config.HOST, Config.PORT)
    logger.info("  Privacy Mode: %s", "ON" if privacy_mode else "OFF")
    logger.info("=" * 50)

    app.run(
        host=Config.HOST,
        port=Config.PORT,
        debug=Config.DEBUG,
    )
