# ShrutixMusic/plugins/bot/help.py

from typing import Union

from pyrogram import filters, types
from pyrogram.errors import MessageNotModified
from pyrogram.types import InlineKeyboardMarkup, Message

from ShrutixMusic import nand
from ShrutixMusic.utils import help_pannel
from ShrutixMusic.utils.database import get_lang
from ShrutixMusic.utils.decorators.language import LanguageStart, languageCB
from ShrutixMusic.utils.inline.help import help_back_markup, private_help_panel
from config import BANNED_USERS, START_IMG_URL, SUPPORT_CHAT
from strings import get_string, helpers


# ---------------- PRIVATE HELP ---------------- #

@nand.on_message(filters.command(["help"]) & filters.private & ~BANNED_USERS)
async def helper_private_msg(client: nand, message: Message):
    """Private help via message"""
    try:
        await message.delete()
    except:
        pass

    language = await get_lang(message.chat.id)
    _ = get_string(language)
    keyboard = help_pannel(_)  # ✅ removed private=True

    await message.reply_photo(
        photo=START_IMG_URL,
        caption=helpers.HELP_1,
        reply_markup=keyboard,
        disable_web_page_preview=True,
    )


@nand.on_callback_query(filters.regex("settings_back_helper") & ~BANNED_USERS)
async def helper_private_back(client: nand, query: types.CallbackQuery):
    """Back button in private help"""
    try:
        await query.answer()
    except:
        pass

    language = await get_lang(query.message.chat.id)
    _ = get_string(language)
    keyboard = help_pannel(_)  # ✅ removed private=True

    try:
        await query.edit_message_text(
            helpers.HELP_1,
            reply_markup=keyboard,
            disable_web_page_preview=True,
        )
    except MessageNotModified:
        pass


# ---------------- GROUP HELP ---------------- #

@nand.on_message(filters.command(["help"]) & filters.group & ~BANNED_USERS)
@LanguageStart
async def helper_group(client: nand, message: Message, _):
    """Help in group chats"""
    keyboard = private_help_panel(_)
    await message.reply_text(
        helpers.HELP_2,
        reply_markup=InlineKeyboardMarkup(keyboard),
        disable_web_page_preview=True,
    )


# ---------------- HELP CALLBACK ---------------- #

@nand.on_callback_query(filters.regex("^help_callback") & ~BANNED_USERS)
@languageCB
async def helper_cb(client: nand, query: types.CallbackQuery, _):
    """Callback handler for all help buttons including back"""
    try:
        await query.answer()
    except:
        pass

    callback_data = query.data.strip()
    parts = callback_data.split(None, 1)

    if len(parts) < 2:
        return

    cb_key = parts[1]

    # Handle back button
    if cb_key in ["back", "hb0", "main"]:
        keyboard = help_pannel(_)  # ✅ removed private=True
        try:
            await query.edit_message_text(
                helpers.HELP_1,
                reply_markup=keyboard,
                disable_web_page_preview=True,
            )
        except MessageNotModified:
            pass
        return

    # Handle normal help sections
    HELP_MAP = {
        "hb1": helpers.HELP_1,
        "hb2": helpers.HELP_2,
        "hb3": helpers.HELP_3,
        "hb4": helpers.HELP_4,
        "hb5": helpers.HELP_5,
        "hb6": helpers.HELP_6,
        "hb7": helpers.HELP_7,
        "hb8": helpers.HELP_8,
        "hb9": helpers.HELP_9,
        "hb10": helpers.HELP_10,
        "hb11": helpers.HELP_11,
        "hb12": helpers.HELP_12,
        "hb13": helpers.HELP_13,
        "hb14": helpers.HELP_14,
        "hb15": helpers.HELP_15,
    }

    text = HELP_MAP.get(cb_key)
    if not text:
        return

    keyboard = help_back_markup(_)
    try:
        await query.edit_message_text(
            text,
            reply_markup=keyboard,
            disable_web_page_preview=True,
        )
    except MessageNotModified:
        pass
