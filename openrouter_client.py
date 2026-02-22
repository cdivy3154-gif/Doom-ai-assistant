"""
Doom AI Assistant - OpenRouter LLM Client
Handles chat completions via OpenRouter API with conversation memory.
Includes automatic fallback to alternative free models on rate limits.
"""

import time
import logging
import requests
from config import Config
from realtime_tools import build_realtime_context

logger = logging.getLogger("doom.openrouter")


class OpenRouterClient:
    """Client for OpenRouter Chat Completions API with multi-model fallback."""

    def __init__(self):
        self.api_key = Config.OPENROUTER_API_KEY
        self.model = Config.OPENROUTER_MODEL
        self.fallback_models = Config.OPENROUTER_FALLBACK_MODELS
        self.conversation_history = []
        self.system_message = {
            "role": "system",
            "content": Config.SYSTEM_PROMPT,
        }

    def _try_model(self, model: str, messages: list) -> dict:
        """Attempt a chat completion with a specific model."""
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "HTTP-Referer": "http://localhost:5000",
            "X-Title": "Doom AI Assistant",
        }

        payload = {
            "model": model,
            "messages": messages,
            "max_tokens": 500,
            "temperature": 0.7,
        }

        response = requests.post(
            Config.OPENROUTER_BASE_URL,
            headers=headers,
            json=payload,
            timeout=45,
        )

        return response

    def chat(self, user_message: str) -> dict:
        """
        Send a message and get AI response with conversation memory.
        Automatically falls back to alternative models on rate limits (429)
        or model errors (404).
        Injects real-time data (weather, news, time, search) when detected.
        """
        # Add user message to history
        self.conversation_history.append({
            "role": "user",
            "content": user_message,
        })

        # Trim conversation history to prevent token overflow
        if len(self.conversation_history) > Config.MAX_CONVERSATION_HISTORY:
            self.conversation_history = self.conversation_history[
                -Config.MAX_CONVERSATION_HISTORY:
            ]

        # Build messages array with system prompt
        messages = [self.system_message]

        # Inject real-time context if the user is asking for live data
        if Config.REALTIME_ENABLED:
            realtime_ctx = build_realtime_context(user_message)
            if realtime_ctx:
                messages.append({
                    "role": "system",
                    "content": realtime_ctx,
                })

        messages += self.conversation_history

        # Try primary model first, then fallbacks
        models_to_try = [self.model] + self.fallback_models

        last_error = ""
        for i, model in enumerate(models_to_try):
            try:
                logger.info("Trying model: %s", model)
                response = self._try_model(model, messages)

                # Rate limited or model not found — try next model
                if response.status_code in (429, 404, 503):
                    last_error = response.text[:200]
                    logger.warning(
                        "Model %s returned %d, trying fallback...",
                        model, response.status_code
                    )
                    if i < len(models_to_try) - 1:
                        time.sleep(0.5)  # Brief pause before retry
                        continue
                    else:
                        # All models failed
                        self.conversation_history.pop()
                        return {
                            "success": False,
                            "response": "",
                            "error": (
                                "All AI models are currently busy. "
                                "Please try again in a moment."
                            ),
                        }

                # Other error
                if response.status_code != 200:
                    logger.error(
                        "OpenRouter API returned %d: %s",
                        response.status_code, response.text[:500]
                    )
                    self.conversation_history.pop()
                    return {
                        "success": False,
                        "response": "",
                        "error": f"AI model error ({response.status_code}): {response.text[:200]}",
                    }

                # Success!
                result = response.json()
                choices = result.get("choices", [])
                if choices:
                    assistant_message = choices[0].get("message", {}).get("content", "")
                    # Clean thinking tags from some models (DeepSeek R1)
                    if "<think>" in assistant_message:
                        import re
                        assistant_message = re.sub(
                            r"<think>.*?</think>", "", assistant_message, flags=re.DOTALL
                        ).strip()

                    self.conversation_history.append({
                        "role": "assistant",
                        "content": assistant_message,
                    })
                    logger.info(
                        "LLM response from %s: %d chars",
                        model, len(assistant_message)
                    )
                    return {
                        "success": True,
                        "response": assistant_message,
                        "model_used": model,
                    }

                self.conversation_history.pop()
                return {
                    "success": False,
                    "response": "",
                    "error": "No response from AI model",
                }

            except requests.exceptions.RequestException as e:
                logger.error("Request error with %s: %s", model, str(e))
                last_error = str(e)
                if i < len(models_to_try) - 1:
                    continue

        # All models failed
        self.conversation_history.pop()
        return {
            "success": False,
            "response": "",
            "error": f"All AI models failed. Last error: {last_error[:150]}",
        }

    def clear_history(self):
        """Clear conversation history."""
        self.conversation_history = []
        logger.info("Conversation history cleared")

    def get_history_length(self) -> int:
        """Get the number of messages in conversation history."""
        return len(self.conversation_history)
