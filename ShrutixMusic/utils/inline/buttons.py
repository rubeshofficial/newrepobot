from pyrogram.types import InlineKeyboardButton
from ShrutixMusic.utils.formatters import time_to_seconds


def build_progress_bar(played, duration, size=14):
    try:
        played_sec = time_to_seconds(played)
        duration_sec = time_to_seconds(duration)
        percent = played_sec / duration_sec if duration_sec else 0
    except:
        percent = 0

    pos = max(0, min(int(percent * size), size - 1))
    return "━" * pos + "◉" + "─" * (size - pos - 1)


def stream_markup_timer(_, chat_id, played, duration):
    bar = build_progress_bar(played, duration)
    timer = f"{played} {bar} {duration}"

    return [
        [
            InlineKeyboardButton("⏮", callback_data=f"ADMIN Replay|{chat_id}"),
            InlineKeyboardButton("⏯", callback_data=f"ADMIN Pause|{chat_id}"),
            InlineKeyboardButton("⏭", callback_data=f"ADMIN Skip|{chat_id}"),
            InlineKeyboardButton("⏹", callback_data=f"ADMIN Stop|{chat_id}"),
        ],
        [
            InlineKeyboardButton(timer, callback_data="GetTimer")
        ],
    ]
  
