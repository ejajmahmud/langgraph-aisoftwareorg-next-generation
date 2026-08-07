"""
telegram_bot/sender.py
─────────────────────
Synchronous + async helpers for sending messages to Telegram.
All agents call `send_message()` / `send_message_sync()` to post updates.
"""
import asyncio
import logging
import aiohttp
import requests

import config

logger = logging.getLogger(__name__)

TELEGRAM_API = f"https://api.telegram.org/bot{config.TELEGRAM_BOT_TOKEN}"


def _strip_html_tags(text: str) -> str:
    """Replace <b>/<b> bold markers with ** and strip all other HTML tags."""
    import re
    text = re.sub(r"<b>(.*?)</b>", r"**\1**", text, flags=re.DOTALL)
    text = re.sub(r"<i>(.*?)</i>", r"_\1_", text, flags=re.DOTALL)
    text = re.sub(r"<code>(.*?)</code>", r"`\1`", text, flags=re.DOTALL)
    text = re.sub(r"<[^>]+>", "", text)  # strip any remaining tags
    return text


# ── Async version (used inside async contexts) ────────────────────────────────
async def send_message_async(text: str, chat_id: str | None = None) -> None:
    """Send a plain-text message to Telegram (async)."""
    if config.DRY_RUN:
        print(f"[DRY-RUN Telegram] {text}")
        return

    cid = chat_id or config.TELEGRAM_CHAT_ID
    url = f"{TELEGRAM_API}/sendMessage"
    payload = {"chat_id": cid, "text": _strip_html_tags(text)}

    try:
        async with aiohttp.ClientSession() as session:
            async with session.post(url, json=payload, timeout=aiohttp.ClientTimeout(total=10)) as resp:
                if resp.status != 200:
                    body = await resp.text()
                    logger.warning("Telegram sendMessage failed: %s — %s", resp.status, body)
    except Exception as exc:
        logger.error("Telegram send error: %s", exc)


# ── Sync version (used by agents that aren't async) ───────────────────────────
def send_message(text: str, chat_id: str | None = None) -> None:
    """Send a plain-text message to Telegram (sync via requests)."""
    if config.DRY_RUN:
        print(f"[DRY-RUN Telegram] {text}")
        return

    cid = chat_id or config.TELEGRAM_CHAT_ID
    url = f"{TELEGRAM_API}/sendMessage"
    payload = {"chat_id": cid, "text": _strip_html_tags(text)}

    try:
        resp = requests.post(url, json=payload, timeout=10)
        if resp.status_code != 200:
            logger.warning("Telegram sendMessage failed: %s — %s", resp.status_code, resp.text)
    except Exception as exc:
        logger.error("Telegram send error: %s", exc)
