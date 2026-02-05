from pyrogram import filters
from pyrogram.types import InlineKeyboardMarkup, Message

import config
from ShrutixMusic import YouTube, nand
from ShrutixMusic.core.call import Shruti
from ShrutixMusic.misc import db
from ShrutixMusic.utils.database import get_loop
from ShrutixMusic.utils.decorators import AdminRightsCheck
from ShrutixMusic.utils.decorators.language import language
from ShrutixMusic.utils.inline import close_markup, stream_markup
from ShrutixMusic.utils.stream.autoclear import auto_clean
from ShrutixMusic.utils.thumbnails import get_thumb
from config import BANNED_USERS


@nand.on_message(
    filters.command(["skip", "cskip", "next", "cnext"])
    & filters.group
    & ~BANNED_USERS
)
@language
@AdminRightsCheck
async def skip(client, message: Message, _, chat_id):

    # ────── SKIP WITH COUNT ──────
    if len(message.command) > 1:
        loop = await get_loop(chat_id)
        if loop != 0:
            return await message.reply_text(_["admin_8"])

        state = message.text.split(None, 1)[1].strip()
        if not state.isnumeric():
            return await message.reply_text(_["admin_9"])

        state = int(state)
        check = db.get(chat_id)
        if not check:
            return await message.reply_text(_["queue_2"])

        count = len(check) - 1
        if count < 1:
            return await message.reply_text(_["admin_10"])

        if not 1 <= state <= count:
            return await message.reply_text(_["admin_11"].format(count))

        for _ in range(state):
            try:
                popped = check.pop(0)
                if popped:
                    await auto_clean(popped)
            except:
                return await message.reply_text(_["admin_12"])

        if not check:
            await message.reply_text(
                _["admin_6"].format(
                    message.from_user.mention,
                    message.chat.title,
                ),
                reply_markup=close_markup(_),
            )
            return await Shruti.stop_stream(chat_id)

    # ────── NORMAL SKIP ──────
    else:
        check = db.get(chat_id)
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
            return await Shruti.stop_stream(chat_id)

    # ────── NEXT TRACK HANDLING ──────
    queued = check[0]["file"]
    title = check[0]["title"].title()
    user = check[0]["by"]
    streamtype = check[0]["streamtype"]
    videoid = check[0]["vidid"]
    status = True if str(streamtype) == "video" else None

    db[chat_id][0]["played"] = 0

    old = check[0].get("old_dur")
    if old:
        db[chat_id][0].update(
            {
                "dur": old,
                "seconds": check[0]["old_second"],
                "speed_path": None,
                "speed": 1.0,
            }
        )

    try:
        image = await YouTube.thumbnail(videoid, True)
    except:
        image = None

    try:
        await Shruti.skip_stream(chat_id, queued, video=status, image=image)
    except:
        return await message.reply_text(_["call_6"])

    button = stream_markup(_, chat_id)
    img = await get_thumb(videoid)

    run = await message.reply_photo(
        photo=img,
        caption=_["stream_1"].format(
            f"https://t.me/{nand.username}?start=info_{videoid}",
            title[:23],
            check[0]["dur"],
            user,
        ),
        reply_markup=InlineKeyboardMarkup(button),
    )

    db[chat_id][0]["mystic"] = run
    db[chat_id][0]["markup"] = "stream"
