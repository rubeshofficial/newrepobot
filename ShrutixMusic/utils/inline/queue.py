from typing import Union
from pyrogram.types import InlineKeyboardButton, InlineKeyboardMarkup


def queue_markup(
    _,
    DURATION,
    CPLAY,
    videoid,
    played: Union[bool, int] = None,
    dur: Union[bool, int] = None,
):
    # When duration is unknown
    not_dur = [
        [
            InlineKeyboardButton(
                text="📜 View Queue",
                callback_data=f"GetQueued {CPLAY}|{videoid}",
            ),
        ]
    ]

    # When duration is available
    dur = [
        [
            InlineKeyboardButton(
                text=f"⏳ {played} ▰▰▱▱▱ {dur}",
                callback_data="GetTimer",
            )
        ],
        [
            InlineKeyboardButton(
                text="📜 View Queue",
                callback_data=f"GetQueued {CPLAY}|{videoid}",
            ),
        ],
    ]

    return InlineKeyboardMarkup(not_dur if DURATION == "Unknown" else dur)


def queue_back_markup(_, CPLAY):
    return InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton(
                    text="⬅ Back to Player",
                    callback_data=f"queue_back_timer {CPLAY}",
                ),
            ]
        ]
    )


def aq_markup(_, chat_id):
    return [
        [
            InlineKeyboardButton("⏯ Resume", callback_data=f"ADMIN Resume|{chat_id}"),
            InlineKeyboardButton("⏸ Pause", callback_data=f"ADMIN Pause|{chat_id}"),
        ],
        [
            InlineKeyboardButton("⏭ Skip", callback_data=f"ADMIN Skip|{chat_id}"),
            InlineKeyboardButton("⏹ Stop", callback_data=f"ADMIN Stop|{chat_id}"),
        ],
    ]
