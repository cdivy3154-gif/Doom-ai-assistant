"""
Doom AI Assistant - Sarvam AI Client
Handles Speech-to-Text (STT) and Text-to-Speech (TTS) via Sarvam AI APIs.
"""

import re
import base64
import logging
import requests
from config import Config

logger = logging.getLogger("doom.sarvam")


class SarvamClient:
    """Client for Sarvam AI Speech APIs."""

    def __init__(self):
        self.api_key = Config.SARVAM_API_KEY
        self.headers = {
            "api-subscription-key": self.api_key,
        }

    def speech_to_text(self, audio_data: bytes, filename: str = "audio.wav") -> dict:
        """
        Convert speech audio to text using Sarvam STT API.

        Args:
            audio_data: Raw audio bytes
            filename: Name of the audio file

        Returns:
            dict with 'transcript' and 'language_code'
        """
        try:
            files = {
                "file": (filename, audio_data, "audio/wav"),
            }
            data = {
                "model": Config.SARVAM_STT_MODEL,
                "language_code": Config.SARVAM_LANGUAGE,
            }

            response = requests.post(
                Config.SARVAM_STT_URL,
                headers=self.headers,
                files=files,
                data=data,
                timeout=30,
            )
            response.raise_for_status()
            result = response.json()

            transcript = result.get("transcript", "")
            logger.info("STT transcription successful: %d chars", len(transcript))

            return {
                "success": True,
                "transcript": transcript,
                "language_code": result.get("language_code", Config.SARVAM_LANGUAGE),
            }

        except requests.exceptions.RequestException as e:
            logger.error("STT API error: %s", str(e))
            return {
                "success": False,
                "transcript": "",
                "error": f"Speech-to-text failed: {str(e)}",
            }

    @staticmethod
    def _clean_for_tts(text: str) -> str:
        """Clean text for TTS — remove markdown, special chars, and truncate."""
        # Remove markdown formatting
        text = re.sub(r'[*_~`#>]', '', text)
        # Remove URLs
        text = re.sub(r'https?://\S+', '', text)
        # Remove code blocks
        text = re.sub(r'```[\s\S]*?```', '', text)
        # Remove excessive whitespace
        text = re.sub(r'\s+', ' ', text).strip()
        # Sarvam TTS has a character limit per chunk (~500 chars)
        if len(text) > 480:
            # Cut at last sentence boundary within limit
            truncated = text[:480]
            last_period = truncated.rfind('.')
            if last_period > 200:
                text = truncated[:last_period + 1]
            else:
                text = truncated + '...'
        return text

    def text_to_speech(self, text: str) -> dict:
        """
        Convert text to speech audio using Sarvam TTS API.
        """
        try:
            # Clean text for TTS compatibility
            clean_text = self._clean_for_tts(text)
            if not clean_text:
                return {"success": False, "audio_base64": "", "error": "No text to speak"}

            logger.info("TTS input: %d chars -> %d chars cleaned", len(text), len(clean_text))

            payload = {
                "inputs": [clean_text],
                "target_language_code": Config.SARVAM_LANGUAGE,
                "model": Config.SARVAM_TTS_MODEL,
                "speaker": Config.SARVAM_TTS_SPEAKER,
                "sample_rate": Config.SARVAM_TTS_SAMPLE_RATE,
            }

            headers = {
                **self.headers,
                "Content-Type": "application/json",
            }

            response = requests.post(
                Config.SARVAM_TTS_URL,
                headers=headers,
                json=payload,
                timeout=30,
            )

            # Log the actual error body for debugging
            if response.status_code != 200:
                logger.error("TTS API %d: %s", response.status_code, response.text[:300])
            response.raise_for_status()
            result = response.json()

            audios = result.get("audios", [])
            if audios:
                logger.info("TTS synthesis successful")
                return {
                    "success": True,
                    "audio_base64": audios[0],
                }

            return {
                "success": False,
                "audio_base64": "",
                "error": "No audio returned from TTS API",
            }

        except requests.exceptions.RequestException as e:
            logger.error("TTS API error: %s", str(e))
            return {
                "success": False,
                "audio_base64": "",
                "error": f"Text-to-speech failed: {str(e)}",
            }
