import math
from pyrogram.types import InlineKeyboardButton
from ShrutixMusic.utils.formatters import time_to_seconds


# ───────────── BASIC PLAY BUTTONS ─────────────
def track_markup(_, videoid, user_id, channel, fplay):
    buttons = [
        [
            InlineKeyboardButton(
                text=_["P_B_1"],
                callback_data=f"MusicStream {videoid}|{user_id}|a|{channel}|{fplay}",
            ),
            InlineKeyboardButton(
                text=_["P_B_2"],
                callback_data=f"MusicStream {videoid}|{user_id}|v|{channel}|{fplay}",
            ),
        ],
    ]
    return buttons


# ───────────── PROGRESS BAR HELPER ─────────────
def build_progress_bar(played, duration, length=12):
    try:
        played_sec = time_to_seconds(played)
        duration_sec = time_to_seconds(duration)
        percent = played_sec / duration_sec
    except:
        percent = 0

    filled = int(length * percent)
    empty = length - filled

    return "▰" * filled + "▱" * empty


# ───────────── STREAM MARKUP WITH TIMER ─────────────
def stream_markup_timer(_, chat_id, played, dur):
    bar = build_progress_bar(played, dur)

    buttons = [
        [
            InlineKeyboardButton("⏮", callback_data=f"ADMIN Replay|{chat_id}"),
            InlineKeyboardButton("⏯", callback_data=f"ADMIN Pause|{chat_id}"),
            InlineKeyboardButton("⏭", callback_data=f"ADMIN Skip|{chat_id}"),
            InlineKeyboardButton("⏹", callback_data=f"ADMIN Stop|{chat_id}"),
        ],
        [
            InlineKeyboardButton(
                text=f"{played}  {bar}  {dur}",
                callback_data="GetTimer",
            )
        ],
    ]
    return buttons


# ───────────── STREAM MARKUP (NO TIMER) ─────────────
def stream_markup(_, chat_id):
    buttons = [
        [
            InlineKeyboardButton("⏮", callback_data=f"ADMIN Replay|{chat_id}"),
            InlineKeyboardButton("⏯", callback_data=f"ADMIN Pause|{chat_id}"),
            InlineKeyboardButton("⏭", callback_data=f"ADMIN Skip|{chat_id}"),
            InlineKeyboardButton("⏹", callback_data=f"ADMIN Stop|{chat_id}"),
        ]
    ]
    return buttons


# ───────────── PLAYLIST MARKUP ─────────────
def playlist_markup(_, videoid, user_id, ptype, channel, fplay):
    buttons = [
        [
            InlineKeyboardButton(
                text=_["P_B_1"],
                callback_data=f"ShrutiPlaylists {videoid}|{user_id}|{ptype}|a|{channel}|{fplay}",
            ),
            InlineKeyboardButton(
                text=_["P_B_2"],
                callback_data=f"ShrutiPlaylists {videoid}|{user_id}|{ptype}|v|{channel}|{fplay}",
            ),
        ],
    ]
    return buttons


# ───────────── LIVE STREAM MARKUP ─────────────
def livestream_markup(_, videoid, user_id, mode, channel, fplay):
    buttons = [
        [
            InlineKeyboardButton(
                text=_["P_B_3"],
                callback_data=f"LiveStream {videoid}|{user_id}|{mode}|{channel}|{fplay}",
            ),
        ]
    ]
    return buttons


# ───────────── SLIDER MARKUP ─────────────
def slider_markup(_, videoid, user_id, query, query_type, channel, fplay):
    query = query[:20]

    buttons = [
        [
            InlineKeyboardButton(
                text=_["P_B_1"],
                callback_data=f"MusicStream {videoid}|{user_id}|a|{channel}|{fplay}",
            ),
            InlineKeyboardButton(
                text=_["P_B_2"],
                callback_data=f"MusicStream {videoid}|{user_id}|v|{channel}|{fplay}",
            ),
        ],
        [
            InlineKeyboardButton(
                text="◁",
                callback_data=f"slider B|{query_type}|{query}|{user_id}|{channel}|{fplay}",
            ),
            InlineKeyboardButton(
                text="▷",
                callback_data=f"slider F|{query_type}|{query}|{user_id}|{channel}|{fplay}",
            ),
        ],
    ]
    return buttons
