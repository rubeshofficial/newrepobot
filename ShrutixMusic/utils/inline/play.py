import math
from pyrogram.types import InlineKeyboardButton
from ShrutixMusic.utils.formatters import time_to_seconds


# ================= TRACK PLAY ================= #
def track_markup(_, videoid, user_id, channel, fplay):
    return [
        [
            InlineKeyboardButton(
                text="🎧 Audio",
                callback_data=f"MusicStream {videoid}|{user_id}|a|{channel}|{fplay}",
            ),
            InlineKeyboardButton(
                text="🎬 Video",
                callback_data=f"MusicStream {videoid}|{user_id}|v|{channel}|{fplay}",
            ),
        ]
    ]


# ================= TIMER BAR ================= #
def stream_markup_timer(_, chat_id, played, dur):
    played_sec = time_to_seconds(played)
    duration_sec = time_to_seconds(dur)
    percentage = (played_sec / duration_sec) * 100 if duration_sec else 0
    pos = min(10, max(0, math.floor(percentage / 10)))

    bar = "▰" * pos + "▱" * (10 - pos)

    return [
        [
            InlineKeyboardButton("⏮️", callback_data=f"ADMIN Replay|{chat_id}"),
            InlineKeyboardButton("⏯️", callback_data=f"ADMIN Pause|{chat_id}"),
            InlineKeyboardButton("⏭️", callback_data=f"ADMIN Skip|{chat_id}"),
        ],
        [
            InlineKeyboardButton("⏹️ Stop", callback_data=f"ADMIN Stop|{chat_id}"),
        ],
        [
            InlineKeyboardButton(
                text=f"{played}  {bar}  {dur}",
                callback_data="GetTimer",
            )
        ],
    ]


# ================= BASIC STREAM ================= #
def stream_markup(_, chat_id):
    return [
        [
            InlineKeyboardButton("⏮️", callback_data=f"ADMIN Replay|{chat_id}"),
            InlineKeyboardButton("⏯️", callback_data=f"ADMIN Pause|{chat_id}"),
            InlineKeyboardButton("⏭️", callback_data=f"ADMIN Skip|{chat_id}"),
        ],
        [
            InlineKeyboardButton("⏹️ Stop", callback_data=f"ADMIN Stop|{chat_id}"),
        ],
    ]


# ================= PLAYLIST ================= #
def playlist_markup(_, videoid, user_id, ptype, channel, fplay):
    return [
        [
            InlineKeyboardButton(
                text="🎶 Playlist Audio",
                callback_data=f"ShrutiPlaylists {videoid}|{user_id}|{ptype}|a|{channel}|{fplay}",
            ),
            InlineKeyboardButton(
                text="🎥 Playlist Video",
                callback_data=f"ShrutiPlaylists {videoid}|{user_id}|{ptype}|v|{channel}|{fplay}",
            ),
        ]
    ]


# ================= LIVE STREAM ================= #
def livestream_markup(_, videoid, user_id, mode, channel, fplay):
    return [
        [
            InlineKeyboardButton(
                text="🔴 Start Live",
                callback_data=f"LiveStream {videoid}|{user_id}|{mode}|{channel}|{fplay}",
            )
        ]
    ]


# ================= SLIDER ================= #
def slider_markup(_, videoid, user_id, query, query_type, channel, fplay):
    query = query[:20]
    return [
        [
            InlineKeyboardButton(
                "🎧 Audio",
                callback_data=f"MusicStream {videoid}|{user_id}|a|{channel}|{fplay}",
            ),
            InlineKeyboardButton(
                "🎬 Video",
                callback_data=f"MusicStream {videoid}|{user_id}|v|{channel}|{fplay}",
            ),
        ],
        [
            InlineKeyboardButton(
                "⏪",
                callback_data=f"slider B|{query_type}|{query}|{user_id}|{channel}|{fplay}",
            ),
            InlineKeyboardButton(
                "⏩",
                callback_data=f"slider F|{query_type}|{query}|{user_id}|{channel}|{fplay}",
            ),
        ],
    ]
