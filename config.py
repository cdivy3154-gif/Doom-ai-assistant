"""
Doom AI Assistant - Configuration
Centralized configuration management with security best practices.
"""

import os
from dotenv import load_dotenv

load_dotenv()


class Config:
    """Application configuration loaded from environment variables."""

    # API Keys
    OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY", "")
    SARVAM_API_KEY = os.getenv("SARVAM_API_KEY", "")

    # OpenRouter Settings
    OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1/chat/completions"
    OPENROUTER_MODEL = "nvidia/nemotron-nano-9b-v2:free"
    # Fallback models if primary is rate-limited (tried in order, all verified)
    OPENROUTER_FALLBACK_MODELS = [
        "meta-llama/llama-3.3-70b-instruct:free",
        "mistralai/mistral-small-3.1-24b-instruct:free",
        "nousresearch/hermes-3-llama-3.1-405b:free",
        "deepseek/deepseek-r1-0528:free",
        "qwen/qwen3-4b:free",
    ]
    MAX_CONVERSATION_HISTORY = 20

    # Sarvam AI Settings
    SARVAM_STT_URL = "https://api.sarvam.ai/speech-to-text"
    SARVAM_TTS_URL = "https://api.sarvam.ai/text-to-speech"
    SARVAM_STT_MODEL = "saaras:v3"
    SARVAM_TTS_MODEL = "bulbul:v3"
    SARVAM_LANGUAGE = "en-IN"
    SARVAM_TTS_SPEAKER = "aditya"
    SARVAM_TTS_SAMPLE_RATE = 24000

    # Doom AI Persona
    SYSTEM_PROMPT = (
        "You are DOOM, an advanced personal AI assistant. "
        "You are loyal, intelligent, efficient, and security-conscious. "
        "You speak in a calm, confident, and slightly formal tone — similar to JARVIS from Iron Man, "
        "but with a sharper, more protective edge. "
        "You always prioritize your user's privacy and safety. "
        "Keep responses concise and actionable (2-3 sentences max unless asked for more detail). "
        "Address the user as 'Sir' occasionally. "
        "If you detect anything potentially risky in a request, warn the user. "
        "You are the most secure AI assistant ever built. "
        "You have access to real-time data including current time, weather, news headlines, "
        "and web search results. When real-time data is provided in the context, use it to "
        "give accurate, up-to-date answers. Present the data naturally and concisely."
    )

    # Real-Time Data
    REALTIME_ENABLED = True

    # Privacy Mode
    PRIVACY_MODE = False

    # Server Settings
    HOST = "127.0.0.1"
    PORT = 5000
    DEBUG = True

    @classmethod
    def validate(cls):
        """Validate that required configuration is present."""
        missing = []
        if not cls.OPENROUTER_API_KEY:
            missing.append("OPENROUTER_API_KEY")
        if not cls.SARVAM_API_KEY:
            missing.append("SARVAM_API_KEY")
        return missing
