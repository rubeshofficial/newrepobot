from pyrogram import filters
from pyrogram.types import InlineKeyboardMarkup, Message

import config
from ShrutixMusic import YouTube, nand
from ShrutixMusic.core.call import Shruti
from ShrutixMusic.misc import db
from ShrutixMusic.utils.database import get_loop
from ShrutixMusic.utils.decorators import AdminRightsCheck
from ShrutixMusic.utils.inline import close_markup, stream_markup
from ShrutixMusic.utils.stream.autoclear import auto_clean
from ShrutixMusic.utils.thumbnails import get_thumb
from config import BANNED_USERS


@nand.on_message(
    filters.command(["skip", "cskip", "next", "cnext"]) & filters.group & ~BANNED_USERS
)
@AdminRightsCheck
async def skip(cli, message: Message, _, chat_id):

    # ─────── ARGUMENT SKIP (/skip 2 etc) ───────
    if len(message.command) > 1:
        loop = await get_loop(chat_id)
        if loop != 0:
            return await message.reply_text(_["admin_8"])

        state = message.text.split(None, 1)[1].strip()
        if not state.isnumeric():
            return await message.reply_text(_["admin_9"])

        state = int(state)
        check = db.get(chat_id) or []

        if not check:
            return await message.reply_text(_["queue_2"])

        count = len(check)
        if count <= 2:
            return await message.reply_text(_["admin_10"])

        max_skip = count - 1
        if not 1 <= state <= max_skip:
            return await message.reply_text(_["admin_11"].format(max_skip))

        for _ in range(state):
            try:
                popped = check.pop(0)
            except:
                return await message.reply_text(_["admin_12"])

            if popped:
                await auto_clean(popped)

            if not check:
                await message.reply_text(
                    _["admin_6"].format(
                        message.from_user.mention,
                        message.chat.title,
                    ),
                    reply_markup=close_markup(_),
                )
                try:
                    await Shruti.stop_stream(chat_id)
                except:
                    pass
                return

    # ─────── NORMAL SKIP (/skip) ───────
    else:
        check = db.get(chat_id) or []
        if not check:
            return await message.reply_text(_["queue_2"])

        try:
            popped = check.pop(0)
            if popped:
                await auto_clean(popped)
        except:
            pass

        if not check:
            await message.reply_text(
                _["admin_6"].format(
                    message.from_user.mention,
                    message.chat.title,
                ),
                reply_markup=close_markup(_),
            )
            try:
                await Shruti.stop_stream(chat_id)
            except:
                pass
            return

    # ─────── NEXT TRACK SAFETY ───────
    if not check or not isinstance(check[0], dict):
        try:
            await Shruti.stop_stream(chat_id)
        except:
            pass
        return await message.reply_text(_["queue_2"])

    data = check[0]

    queued = data.get("file")
    if not isinstance(queued, str):
        try:
            await Shruti.stop_stream(chat_id)
        except:
            pass
        return await message.reply_text(_["queue_2"])

    title = str(data.get("title", "Unknown")).title()
    user = data.get("by", "Unknown")
    streamtype = data.get("streamtype")
    videoid = data.get("vidid")

    status = True if str(streamtype) == "video" else None

    db[chat_id][0]["played"] = 0

    exis = data.get("old_dur")
    if exis:
        db[chat_id][0]["dur"] = exis
        db[chat_id][0]["seconds"] = data.get("old_second")
        db[chat_id][0]["speed_path"] = None
        db[chat_id][0]["speed"] = 1.0

    # ─────── LIVE STREAM ───────
    if queued.startswith("live_"):
        n, link = await YouTube.video(videoid, True)
        if n == 0:
            return await message.reply_text(_["admin_7"].format(title))

        try:
            image = await YouTube.thumbnail(videoid, True)
        except:
            image = None

        try:
            await Shruti.skip_stream(chat_id, link, video=status, image=image)
        except:
            return await message.reply_text(_["call_6"])

        button = stream_markup(_, chat_id)
        img = await get_thumb(videoid)

        run = await message.reply_photo(
            photo=img,
            caption=_["stream_1"].format(
                f"https://t.me/{nand.username}?start=info_{videoid}",
                title[:23],
                data.get("dur"),
                user,
            ),
            reply_markup=InlineKeyboardMarkup(button),
        )

        db[chat_id][0]["mystic"] = run
        db[chat_id][0]["markup"] = "tg"

    # ─────── YOUTUBE DOWNLOAD ───────
    elif queued.startswith("vid_"):
        mystic = await message.reply_text(_["call_7"], disable_web_page_preview=True)

        try:
            file_path, _ = await YouTube.download(
                videoid,
                mystic,
                videoid=True,
                video=status,
            )
        except:
            return await mystic.edit_text(_["call_6"])

        try:
            image = await YouTube.thumbnail(videoid, True)
        except:
            image = None

        try:
            await Shruti.skip_stream(chat_id, file_path, video=status, image=image)
        except:
            return await mystic.edit_text(_["call_6"])

        button = stream_markup(_, chat_id)
        img = await get_thumb(videoid)

        run = await message.reply_photo(
            photo=img,
            caption=_["stream_1"].format(
                f"https://t.me/{nand.username}?start=info_{videoid}",
                title[:23],
                data.get("dur"),
                user,
            ),
            reply_markup=InlineKeyboardMarkup(button),
        )

        db[chat_id][0]["mystic"] = run
        db[chat_id][0]["markup"] = "stream"
        await mystic.delete()

    # ─────── INDEX STREAM ───────
    elif queued.startswith("index_"):
        try:
            await Shruti.skip_stream(chat_id, videoid, video=status)
        except:
            return await message.reply_text(_["call_6"])

        button = stream_markup(_, chat_id)

        run = await message.reply_photo(
            photo=config.STREAM_IMG_URL,
            caption=_["stream_2"].format(user),
            reply_markup=InlineKeyboardMarkup(button),
        )

        db[chat_id][0]["mystic"] = run
        db[chat_id][0]["markup"] = "tg"

    # ─────── TELEGRAM / SOUNDCLOUD / LOCAL ───────
    else:
        image = None
        if videoid not in ["telegram", "soundcloud"]:
            try:
                image = await YouTube.thumbnail(videoid, True)
            except:
                pass

        try:
            await Shruti.skip_stream(chat_id, queued, video=status, image=image)
        except:
            return await message.reply_text(_["call_6"])

        button = stream_markup(_, chat_id)

        if videoid == "telegram":
            photo = (
                config.TELEGRAM_AUDIO_URL
                if str(streamtype) == "audio"
                else config.TELEGRAM_VIDEO_URL
            )
        elif videoid == "soundcloud":
            photo = (
                config.SOUNCLOUD_IMG_URL
                if str(streamtype) == "audio"
                else config.TELEGRAM_VIDEO_URL
            )
        else:
            photo = await get_thumb(videoid)

        run = await message.reply_photo(
            photo=photo,
            caption=_["stream_1"].format(
                config.SUPPORT_CHAT
                if videoid in ["telegram", "soundcloud"]
                else f"https://t.me/{nand.username}?start=info_{videoid}",
                title[:23],
                data.get("dur"),
                user,
            ),
            reply_markup=InlineKeyboardMarkup(button),
        )

        db[chat_id][0]["mystic"] = run
        db[chat_id][0]["markup"] = "stream"
