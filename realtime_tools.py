"""
Doom AI Assistant - Real-Time Tools
Provides live data (weather, news, search, time) by detecting intent
in user messages and fetching from free public APIs.
"""

import re
import logging
from datetime import datetime

import requests

try:
    from duckduckgo_search import DDGS
    HAS_DDGS = True
except ImportError:
    HAS_DDGS = False

logger = logging.getLogger("doom.realtime")

# ---------------------------------------------------------------------------
# Intent detection
# ---------------------------------------------------------------------------

INTENT_PATTERNS = {
    "time": re.compile(
        r"\b(what\s+time|current\s+time|time\s+now|what\'?s\s+the\s+time|"
        r"date\s+today|today\'?s\s+date|what\s+day|current\s+date|what\s+is\s+today)\b",
        re.IGNORECASE,
    ),
    "weather": re.compile(
        r"\b(weather|temperature|forecast|rain|sunny|cloudy|humidity|"
        r"how\s+hot|how\s+cold|climate)\b",
        re.IGNORECASE,
    ),
    "news": re.compile(
        r"\b(news|headlines|latest\s+events|current\s+events|happening\s+today|"
        r"what\'?s\s+happening|breaking\s+news|recent\s+events|trending)\b",
        re.IGNORECASE,
    ),
    "search": re.compile(
        r"\b(search\s+for|look\s+up|google|find\s+me|search\s+about|"
        r"search\s+the\s+web|tell\s+me\s+about|who\s+is|what\s+is|"
        r"latest\s+on|info\s+on|information\s+about)\b",
        re.IGNORECASE,
    ),
}


def detect_realtime_intent(message: str) -> set:
    """Return a set of detected real-time intents from the user message."""
    intents = set()
    for intent, pattern in INTENT_PATTERNS.items():
        if pattern.search(message):
            intents.add(intent)
    return intents


# ---------------------------------------------------------------------------
# Data fetchers
# ---------------------------------------------------------------------------

def get_current_datetime() -> str:
    """Return a formatted string of the current local date and time."""
    now = datetime.now()
    return (
        f"Current date: {now.strftime('%A, %B %d, %Y')}\n"
        f"Current time: {now.strftime('%I:%M %p')} (local time)\n"
        f"Timezone offset: UTC{now.astimezone().strftime('%z')}"
    )


def _detect_city() -> str:
    """Auto-detect the user's city from their public IP."""
    try:
        resp = requests.get("https://ipapi.co/json/", timeout=5)
        if resp.status_code == 200:
            data = resp.json()
            return data.get("city", "")
    except Exception:
        pass
    return ""


def _extract_city_from_message(message: str) -> str:
    """Try to extract a city name from the message after weather-related phrases."""
    # Patterns like "weather in Mumbai", "temperature in New York"
    match = re.search(
        r"(?:weather|temperature|forecast|climate|rain|humidity)\s+(?:in|at|for|of)\s+([A-Za-z\s]+)",
        message,
        re.IGNORECASE,
    )
    if match:
        return match.group(1).strip()
    return ""


def get_weather(message: str = "") -> str:
    """Fetch current weather data from wttr.in."""
    city = _extract_city_from_message(message) if message else ""
    if not city:
        city = _detect_city()
    if not city:
        city = "auto"  # wttr.in will auto-detect by IP

    try:
        url = f"https://wttr.in/{city}?format=j1"
        resp = requests.get(url, timeout=8, headers={"User-Agent": "DoomAI/1.0"})
        if resp.status_code != 200:
            return f"Could not fetch weather data (HTTP {resp.status_code})."

        data = resp.json()
        current = data.get("current_condition", [{}])[0]
        area = data.get("nearest_area", [{}])[0]

        area_name = area.get("areaName", [{}])[0].get("value", city)
        country = area.get("country", [{}])[0].get("value", "")
        desc = current.get("weatherDesc", [{}])[0].get("value", "N/A")
        temp_c = current.get("temp_C", "?")
        feels_like = current.get("FeelsLikeC", "?")
        humidity = current.get("humidity", "?")
        wind_kmph = current.get("windspeedKmph", "?")

        return (
            f"📍 Location: {area_name}, {country}\n"
            f"🌤 Condition: {desc}\n"
            f"🌡 Temperature: {temp_c}°C (feels like {feels_like}°C)\n"
            f"💧 Humidity: {humidity}%\n"
            f"💨 Wind: {wind_kmph} km/h"
        )

    except Exception as e:
        logger.error("Weather fetch failed: %s", str(e))
        return f"Weather data unavailable: {str(e)}"


def get_news(query: str = "") -> str:
    """Fetch latest news headlines using DuckDuckGo search."""
    if not HAS_DDGS:
        return "News search library not available."

    try:
        with DDGS() as ddgs:
            search_query = query if query else "latest news today"
            results = list(ddgs.news(keywords=search_query, max_results=5))

        if not results:
            return "No recent news articles found."

        lines = ["📰 Latest News Headlines:\n"]
        for i, article in enumerate(results, 1):
            title = article.get("title", "No title")
            source = article.get("source", "Unknown")
            date = article.get("date", "")
            body = article.get("body", "")
            snippet = body[:120] + "..." if len(body) > 120 else body
            lines.append(f"{i}. **{title}** ({source})")
            if snippet:
                lines.append(f"   {snippet}")
            if date:
                lines.append(f"   Published: {date}")
            lines.append("")

        return "\n".join(lines)

    except Exception as e:
        logger.error("News fetch failed: %s", str(e))
        return f"News data unavailable: {str(e)}"


def web_search(query: str) -> str:
    """Search the web using DuckDuckGo and return top results."""
    if not HAS_DDGS:
        # Fallback to DuckDuckGo Instant Answers API
        return _ddg_instant_answer(query)

    try:
        with DDGS() as ddgs:
            results = list(ddgs.text(keywords=query, max_results=5))

        if not results:
            return _ddg_instant_answer(query)

        lines = [f"🔍 Search results for: \"{query}\"\n"]
        for i, r in enumerate(results, 1):
            title = r.get("title", "No title")
            body = r.get("body", "")
            href = r.get("href", "")
            snippet = body[:150] + "..." if len(body) > 150 else body
            lines.append(f"{i}. **{title}**")
            if snippet:
                lines.append(f"   {snippet}")
            if href:
                lines.append(f"   Source: {href}")
            lines.append("")

        return "\n".join(lines)

    except Exception as e:
        logger.error("Web search failed: %s", str(e))
        return _ddg_instant_answer(query)


def _ddg_instant_answer(query: str) -> str:
    """Fallback: use DuckDuckGo Instant Answers API (no library needed)."""
    try:
        resp = requests.get(
            "https://api.duckduckgo.com/",
            params={"q": query, "format": "json", "no_html": 1},
            timeout=8,
        )
        if resp.status_code == 200:
            data = resp.json()
            abstract = data.get("AbstractText", "")
            answer = data.get("Answer", "")
            if abstract:
                return f"🔍 {abstract}"
            if answer:
                return f"🔍 {answer}"
            # Try related topics
            topics = data.get("RelatedTopics", [])[:3]
            if topics:
                lines = [f"🔍 Related info for \"{query}\":\n"]
                for t in topics:
                    text = t.get("Text", "")
                    if text:
                        lines.append(f"• {text[:200]}")
                return "\n".join(lines)
        return f"No instant results found for \"{query}\"."
    except Exception as e:
        logger.error("DDG instant answer failed: %s", str(e))
        return f"Search unavailable: {str(e)}"


def _extract_search_query(message: str) -> str:
    """Extract the actual search query from the user message."""
    # Remove trigger phrases to get the actual query
    cleaned = re.sub(
        r"(?:search\s+(?:for|about|the\s+web\s+for)?|look\s+up|google|"
        r"find\s+me|tell\s+me\s+about|who\s+is|what\s+is|latest\s+on|"
        r"info\s+on|information\s+about)\s*",
        "",
        message,
        flags=re.IGNORECASE,
    ).strip()
    return cleaned if cleaned else message


def _extract_news_topic(message: str) -> str:
    """Extract the news topic from the user message."""
    cleaned = re.sub(
        r"(?:news\s+(?:about|on|for)|headlines\s+(?:about|on|for)|"
        r"latest\s+(?:events|news)\s+(?:about|on|for)|what\'?s\s+happening\s+(?:with|in))\s*",
        "",
        message,
        flags=re.IGNORECASE,
    ).strip()
    # If we stripped everything, return empty (will use default query)
    if cleaned.lower() in (message.lower(), ""):
        return ""
    return cleaned


# ---------------------------------------------------------------------------
# Main orchestrator
# ---------------------------------------------------------------------------

def build_realtime_context(message: str) -> str:
    """
    Detect real-time intents in the user's message, fetch relevant data,
    and return a formatted context string to inject into the LLM prompt.
    Returns empty string if no real-time data is needed.
    """
    intents = detect_realtime_intent(message)
    if not intents:
        return ""

    logger.info("Detected real-time intents: %s", intents)

    context_parts = []

    # Always include current time/date for any real-time query
    context_parts.append(get_current_datetime())

    if "weather" in intents:
        logger.info("Fetching weather data...")
        context_parts.append(get_weather(message))

    if "news" in intents:
        logger.info("Fetching news data...")
        topic = _extract_news_topic(message)
        context_parts.append(get_news(topic))

    if "search" in intents and "news" not in intents:
        logger.info("Performing web search...")
        query = _extract_search_query(message)
        context_parts.append(web_search(query))

    context = "\n\n---\n\n".join(context_parts)
    return (
        "=== REAL-TIME DATA (use this to answer the user's question) ===\n\n"
        + context
        + "\n\n=== END REAL-TIME DATA ==="
    )
