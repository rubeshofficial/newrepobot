# ShrutixMusic/utils/play.py

from pyrogram import Client
from pyrogram.types import InlineKeyboardMarkup
from ShrutixMusic.utils.formatters import time_to_seconds
from ShrutixMusic.utils.inline.buttons import stream_markup_timer

# ───────────── FORMAT PROGRESS BAR ─────────────
def build_progress_bar(played, duration, size=12):
    try:
        played_sec = time_to_seconds(played)
        duration_sec = time_to_seconds(duration)

        if duration_sec == 0:
            return "◉" + "─" * (size - 1)

        percent = played_sec / duration_sec
    except:
        percent = 0

    pos = int(percent * size)
    pos = max(0, min(pos, size - 1))

    return "━" * pos + "◉" + "─" * (size - pos - 1)


# ───────────── SINGLE LINE TIMER UI ─────────────
def build_timer_line(played, duration):
    bar = build_progress_bar(played, duration, size=12)
    return f"`{played} {bar} {duration}`"


# ───────────── NOW PLAYING TEXT ─────────────
def now_playing_text(title, played, duration, requester):
    timer_line = build_timer_line(played, duration)

    return (
        f"🎧 **Now Playing**\n\n"
        f"**🎵 Title:** {title}\n"
        f"**👤 Requested by:** {requester}\n\n"
        f"{timer_line}"
    )


# ───────────── UPDATE PLAYER MESSAGE ─────────────
async def update_player(
    client: Client,
    chat_id: int,
    message_id: int,
    title: str,
    played: str,
    duration: str,
    requester: str,
):
    text = now_playing_text(title, played, duration, requester)

    markup = InlineKeyboardMarkup(
        stream_markup_timer(
            None,
            chat_id,
            played,
            duration,
        )
    )

    try:
        await client.edit_message_text(
            chat_id=chat_id,
            message_id=message_id,
            text=text,
            reply_markup=markup,
            disable_web_page_preview=True,
        )
    except:
        pass


# ───────────── INITIAL PLAY MESSAGE ─────────────
async def send_player(
    client: Client,
    chat_id: int,
    title: str,
    duration: str,
    requester: str,
):
    played = "00:00"
    text = now_playing_text(title, played, duration, requester)

    markup = InlineKeyboardMarkup(
        stream_markup_timer(
            None,
            chat_id,
            played,
            duration,
        )
    )

    return await client.send_message(
        chat_id,
        text=text,
        reply_markup=markup,
        disable_web_page_preview=True,
    )
