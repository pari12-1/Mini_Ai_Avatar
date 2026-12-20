"""
router_service.py

Decides whether a user question requires
live internet information or not.
"""

import re

LIVE_KEYWORDS = [

    # Time related
    "today",
    "latest",
    "current",
    "now",
    "recent",
    "breaking",

    # Weather
    "weather",
    "temperature",
    "rain",
    "forecast",

    # News
    "news",
    "headline",
    "politics",
    "political",

    # Finance
    "stock",
    "share price",
    "bitcoin",
    "crypto",
    "gold rate",
    "silver price",
    "market",

    # Sports
    "score",
    "match",
    "ipl",
    "football",
    "cricket",
    "fifa",
    "nba",

    # General live data
    "traffic",
    "flight",
    "earthquake",
    "election"
]

LIVE_PATTERN = re.compile(
    r"\b(?:" + "|".join(re.escape(keyword) for keyword in LIVE_KEYWORDS) + r")\b",
    re.IGNORECASE,
)


def needs_web_search(question: str) -> bool:
    return bool(LIVE_PATTERN.search(question))
