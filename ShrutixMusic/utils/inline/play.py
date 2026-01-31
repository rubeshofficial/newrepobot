from pyrogram.types import InlineKeyboardButton
from ShrutixMusic.utils.formatters import time_to_seconds


# ───────────── BASIC PLAY BUTTONS ─────────────
def track_markup(_, videoid, user_id, channel, fplay):
    return [[
        InlineKeyboardButton(
            text=_["P_B_1"],
            callback_data=f"MusicStream {videoid}|{user_id}|a|{channel}|{fplay}",
        ),
        InlineKeyboardButton(
            text=_["P_B_2"],
            callback_data=f"MusicStream {videoid}|{user_id}|v|{channel}|{fplay}",
        ),
    ]]


# ───────────── SHORT PREMIUM PROGRESS BAR ─────────────
def build_progress_bar(played, duration, size=7):
    try:
        played_sec = time_to_seconds(played)
        duration_sec = time_to_seconds(duration)
        percent = played_sec / duration_sec
    except:
        percent = 0

    pos = int(percent * size)
    bar = ""

    for i in range(size):
        if i == pos:
            bar += "●"
        elif i < pos:
            bar += "▮"
        else:
            bar += "▯"

    return bar


# ───────────── STREAM MARKUP WITH TIMER ─────────────
def stream_markup_timer(_, chat_id, played, dur):
    bar = build_progress_bar(played, dur)

    return [
        [
            InlineKeyboardButton("⏮", callback_data=f"ADMIN Replay|{chat_id}"),
            InlineKeyboardButton("⏯", callback_data=f"ADMIN Pause|{chat_id}"),
            InlineKeyboardButton("⏭", callback_data=f"ADMIN Skip|{chat_id}"),
            InlineKeyboardButton("⏹", callback_data=f"ADMIN Stop|{chat_id}"),
        ],
        [
            InlineKeyboardButton(
                text=bar,
                callback_data="GetTimer",
            )
        ],
    ]


# ───────────── STREAM MARKUP (NO TIMER) ─────────────
def stream_markup(_, chat_id):
    return [[
        InlineKeyboardButton("⏮", callback_data=f"ADMIN Replay|{chat_id}"),
        InlineKeyboardButton("⏯", callback_data=f"ADMIN Pause|{chat_id}"),
        InlineKeyboardButton("⏭", callback_data=f"ADMIN Skip|{chat_id}"),
        InlineKeyboardButton("⏹", callback_data=f"ADMIN Stop|{chat_id}"),
    ]]


# ───────────── PLAYLIST MARKUP ─────────────
def playlist_markup(_, videoid, user_id, ptype, channel, fplay):
    return [[
        InlineKeyboardButton(
            text=_["P_B_1"],
            callback_data=f"ShrutiPlaylists {videoid}|{user_id}|{ptype}|a|{channel}|{fplay}",
        ),
        InlineKeyboardButton(
            text=_["P_B_2"],
            callback_data=f"ShrutiPlaylists {videoid}|{user_id}|{ptype}|v|{channel}|{fplay}",
        ),
    ]]


# ───────────── LIVE STREAM MARKUP ─────────────
def livestream_markup(_, videoid, user_id, mode, channel, fplay):
    return [[
        InlineKeyboardButton(
            text=_["P_B_3"],
            callback_data=f"LiveStream {videoid}|{user_id}|{mode}|{channel}|{fplay}",
        ),
    ]]


# ───────────── SLIDER MARKUP ─────────────
def slider_markup(_, videoid, user_id, query, query_type, channel, fplay):
    query = query[:20]

    return [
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
