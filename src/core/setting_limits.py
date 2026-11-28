"""Allowed ranges of numeric settings. Values come from buttons and from the LLM agent, so they are clamped."""

# the auto-reply template, whether typed in /settings or set by the agent
MAX_AUTO_REPLY_TEXT = 1000

# key -> (min, max)
NUMERIC_RANGES: dict[str, tuple[int, int]] = {
    "auto_reply_cooldown_min": (1, 7 * 24 * 60),  # one minute .. seven days
    "auto_reply_daily_per_peer": (1, 100),
    "auto_reply_daily_total": (1, 1000),
    "reminder_lead_hours": (0, 24 * 30),
    "news_window_hours": (1, 168),
}


def clamp(key: str, value: int) -> int:
    lo, hi = NUMERIC_RANGES[key]
    return max(lo, min(hi, int(value)))


def in_range(key: str, value: int) -> bool:
    lo, hi = NUMERIC_RANGES[key]
    return lo <= int(value) <= hi
