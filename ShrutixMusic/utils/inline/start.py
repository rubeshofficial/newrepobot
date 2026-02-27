from pyrogram.types import InlineKeyboardButton
import config
from ShrutixMusic import nand
from pyrogram.enums import ButtonStyle


# ---------------- GROUP START PANEL ---------------- #

def start_panel(_):
    buttons = [
        [
            InlineKeyboardButton(
                text=_["S_B_1"],
                url=f"https://t.me/{nand.username}?startgroup=true",
            ),
            InlineKeyboardButton(
                text=_["S_B_2"],
                url=config.SUPPORT_CHAT,
            ),
        ],
    ]
    return buttons


# ---------------- PRIVATE START PANEL ---------------- #

def private_panel(_):
    buttons = [
        [
            InlineKeyboardButton(
                text=_["S_B_3"],
                style=ButtonStyle.DANGER,
                url=f"https://t.me/{nand.username}?startgroup=true",
            ),
        ],
        [
            InlineKeyboardButton(
                text=_["S_B_5"],
                style=ButtonStyle.PRIMARY,
                url="https://t.me/Rubesh_official_18",   # same as other repo
            ),
            InlineKeyboardButton(
                text=_["S_B_12"],               # 🌐 Language
                callback_data="LG",
            ),
        ],
        [
            InlineKeyboardButton(
                text=_["S_B_2"],
                url=config.SUPPORT_CHAT,
            ),
            InlineKeyboardButton(
                text=_["S_B_6"],
                style=ButtonStyle.PRIMARY,
                url=config.SUPPORT_CHANNEL,
            ),
        ],
        [
            InlineKeyboardButton(
                text=_["S_B_4"],
                style=ButtonStyle.SUCCESS,
                callback_data="settings_back_helper",
            ),
        ],
    ]
    return buttons
