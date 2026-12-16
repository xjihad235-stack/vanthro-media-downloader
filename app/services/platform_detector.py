"""Detect which platform a URL belongs to and whether it is supported."""
from __future__ import annotations

from urllib.parse import urlparse

# Map: (domain_substring, platform_label)
_DOMAIN_MAP: dict[str, str] = {
    "facebook.com": "Facebook",
    "fb.watch": "Facebook",
    "m.facebook.com": "Facebook",
    "instagram.com": "Instagram",
    "instagr.am": "Instagram",
    "tiktok.com": "TikTok",
    "vm.tiktok.com": "TikTok",
    "vt.tiktok.com": "TikTok",
    "twitter.com": "X (Twitter)",
    "x.com": "X (Twitter)",
    "t.co": "X (Twitter)",
    "reddit.com": "Reddit",
    "redd.it": "Reddit",
    "threads.net": "Threads",
    "pinterest.com": "Pinterest",
    "pin.it": "Pinterest",
    "snapchat.com": "Snapchat",
    "tumblr.com": "Tumblr",
    "vk.com": "VK",
    "vk.ru": "VK",
    "ok.ru": "OK.ru",
    "odnoklassniki.ru": "OK.ru",
    "youtube.com": "YouTube",
    "youtu.be": "YouTube",
    "music.youtube.com": "YouTube",
    "dailymotion.com": "Dailymotion",
    "dai.ly": "Dailymotion",
    "vimeo.com": "Vimeo",
    "twitch.tv": "Twitch",
    "kick.com": "Kick",
    "rumble.com": "Rumble",
    "bilibili.com": "Bilibili",
    "b23.tv": "Bilibili",
    "streamable.com": "Streamable",
    "ted.com": "TED",
    "archive.org": "Internet Archive",
    "t.me": "Telegram",
    "telegram.me": "Telegram",
    "discord.com": "Discord",
    "cdn.discordapp.com": "Discord",
    "media.discordapp.net": "Discord",
    "soundcloud.com": "SoundCloud",
    "bandcamp.com": "Bandcamp",
    "mixcloud.com": "Mixcloud",
    "audiomack.com": "Audiomack",
}

# Categories used by /api/platforms
PLATFORM_CATEGORIES: dict[str, list[str]] = {
    "Social Media": [
        "Facebook", "Instagram", "TikTok", "X (Twitter)", "Reddit",
        "Threads", "Pinterest", "Snapchat", "Tumblr", "VK", "OK.ru",
    ],
    "Video Platforms": [
        "YouTube", "Dailymotion", "Vimeo", "Twitch", "Kick",
        "Rumble", "Bilibili", "Streamable", "TED", "Internet Archive",
    ],
    "Messaging & Other": ["Telegram", "WhatsApp", "Discord"],
    "Audio & Music": [
        "SoundCloud", "Bandcamp", "Mixcloud", "Audiomack",
    ],
}

# Fallback list (used only when a URL is unknown but yt-dlp may still handle it)
GENERIC_FALLBACK = "Generic (yt-dlp auto-detect)"


def detect_platform(url: str) -> str | None:
    """Return platform label for a URL, or ``None`` if unknown."""
    try:
        host = (urlparse(url).hostname or "").lower()
    except ValueError:
        return None

    if not host:
        return None

    # Try exact suffix matches first, then substring (for subdomains)
    best: tuple[int, str] | None = None
    for domain, label in _DOMAIN_MAP.items():
        if host == domain or host.endswith("." + domain):
            score = len(domain)
            if best is None or score > best[0]:
                best = (score, label)
    if best:
        return best[1]

    # Handle WhatsApp user-supplied files
    if "whatsapp" in host:
        return "WhatsApp"

    return None


def is_supported_platform(platform: str | None) -> bool:
    if platform is None:
        return False
    return platform in {p for group in PLATFORM_CATEGORIES.values() for p in group}


def all_platforms() -> dict[str, list[str]]:
    """Return a structured view used by /api/platforms."""
    return {
        "categories": PLATFORM_CATEGORIES,
        "total_listed": sum(len(v) for v in PLATFORM_CATEGORIES.values()),
        "note": (
            "VANTHRO uses yt-dlp's extractor engine under the hood. "
            "Additional sites supported by yt-dlp may also work even if not listed. "
            "50+ platforms targeted, not guaranteed for every URL."
        ),
        "generic_fallback": GENERIC_FALLBACK,
    }