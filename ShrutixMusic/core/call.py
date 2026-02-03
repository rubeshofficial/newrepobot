# ShrutixMusic/core/call.py

import asyncio
import os
from datetime import datetime, timedelta
from typing import Union

from pyrogram import Client
from pyrogram.types import InlineKeyboardMarkup
from pytgcalls import PyTgCalls, StreamType
from pytgcalls.exceptions import AlreadyJoinedError, NoActiveGroupCall, TelegramServerError
from pytgcalls.types import Update
from pytgcalls.types.input_stream import AudioPiped, AudioVideoPiped
from pytgcalls.types.input_stream.quality import HighQualityAudio, MediumQualityVideo
from pytgcalls.types.stream import StreamAudioEnded

import config
from ShrutixMusic import LOGGER, YouTube, nand
from ShrutixMusic.misc import db
from ShrutixMusic.utils.database import (
    add_active_chat,
    add_active_video_chat,
    get_lang,
    get_loop,
    group_assistant,
    is_autoend,
    music_on,
    remove_active_chat,
    remove_active_video_chat,
    set_loop,
)
from ShrutixMusic.utils.exceptions import AssistantErr
from ShrutixMusic.utils.formatters import check_duration, seconds_to_min, speed_converter
from ShrutixMusic.utils.inline.play import stream_markup
from ShrutixMusic.utils.stream.autoclear import auto_clean
from ShrutixMusic.utils.thumbnails import get_thumb
from strings import get_string

autoend = {}
counter = {}


async def _clear_(chat_id: int):
    db[chat_id] = []
    await remove_active_video_chat(chat_id)
    await remove_active_chat(chat_id)


class Call(PyTgCalls):
    def __init__(self):
        self.userbot1 = Client("ShrutiXAss1", config.API_ID, config.API_HASH, session_string=str(config.STRING1))
        self.one = PyTgCalls(self.userbot1, cache_duration=100)

        self.userbot2 = Client("ShrutiXAss2", config.API_ID, config.API_HASH, session_string=str(config.STRING2))
        self.two = PyTgCalls(self.userbot2, cache_duration=100)

        self.userbot3 = Client("ShrutiXAss3", config.API_ID, config.API_HASH, session_string=str(config.STRING3))
        self.three = PyTgCalls(self.userbot3, cache_duration=100)

        self.userbot4 = Client("ShrutiXAss4", config.API_ID, config.API_HASH, session_string=str(config.STRING4))
        self.four = PyTgCalls(self.userbot4, cache_duration=100)

        self.userbot5 = Client("ShrutiXAss5", config.API_ID, config.API_HASH, session_string=str(config.STRING5))
        self.five = PyTgCalls(self.userbot5, cache_duration=100)

    # ───────────────────── CORE STREAM CONTROL ─────────────────────

    async def stop_stream(self, chat_id: int):
        assistant = await group_assistant(self, chat_id)
        try:
            await _clear_(chat_id)
            await assistant.leave_group_call(chat_id)
        except:
            pass

    async def skip_stream(self, chat_id: int, link: str, video=False, image=None):
        assistant = await group_assistant(self, chat_id)
        stream = (
            AudioVideoPiped(link, HighQualityAudio(), MediumQualityVideo())
            if video else AudioPiped(link, HighQualityAudio())
        )
        await assistant.change_stream(chat_id, stream)

    # ───────────────────── AUTO NEXT (FIXED) ─────────────────────

    async def change_stream(self, client, chat_id: int):
        check = db.get(chat_id)

        if not check or not isinstance(check, list):
            await self.stop_stream(chat_id)
            return

        loop = await get_loop(chat_id)

        try:
            if loop == 0:
                popped = check.pop(0)
                if popped:
                    await auto_clean(popped)
            else:
                await set_loop(chat_id, loop - 1)

            if not check:
                await self.stop_stream(chat_id)
                return

        except Exception:
            await self.stop_stream(chat_id)
            return

        # ───────── SAFE QUEUE ACCESS ─────────
        song = check[0]
        queued = song.get("file")

        if not isinstance(queued, str):
            await self.stop_stream(chat_id)
            return

        language = await get_lang(chat_id)
        _ = get_string(language)

        title = song["title"].title()
        user = song["by"]
        original_chat_id = song["chat_id"]
        streamtype = song["streamtype"]
        videoid = song["vidid"]

        video = True if streamtype == "video" else False
        db[chat_id][0]["played"] = 0

        # ───────── STREAM TYPES ─────────

        try:
            if queued.startswith("live_"):
                n, link = await YouTube.video(videoid, True)
                if n == 0:
                    raise AssistantErr("YT_FAIL")

                stream = (
                    AudioVideoPiped(link, HighQualityAudio(), MediumQualityVideo())
                    if video else AudioPiped(link, HighQualityAudio())
                )

            elif queued.startswith("vid_"):
                file_path, _ = await YouTube.download(videoid, None, videoid=True, video=video)
                stream = (
                    AudioVideoPiped(file_path, HighQualityAudio(), MediumQualityVideo())
                    if video else AudioPiped(file_path, HighQualityAudio())
                )

            elif queued.startswith("index_"):
                stream = (
                    AudioVideoPiped(videoid, HighQualityAudio(), MediumQualityVideo())
                    if video else AudioPiped(videoid, HighQualityAudio())
                )

            else:
                stream = (
                    AudioVideoPiped(queued, HighQualityAudio(), MediumQualityVideo())
                    if video else AudioPiped(queued, HighQualityAudio())
                )

            await client.change_stream(chat_id, stream)

        except Exception:
            await nand.send_message(original_chat_id, _["call_6"])
            await self.stop_stream(chat_id)
            return

        # ───────── UI MESSAGE ─────────
        try:
            img = await get_thumb(videoid)
            button = stream_markup(_, chat_id)
            msg = await nand.send_photo(
                chat_id=original_chat_id,
                photo=img,
                caption=_["stream_1"].format(
                    f"https://t.me/{nand.username}?start=info_{videoid}",
                    title[:23],
                    song["dur"],
                    user,
                ),
                reply_markup=InlineKeyboardMarkup(button),
            )
            db[chat_id][0]["mystic"] = msg
            db[chat_id][0]["markup"] = "stream"
        except:
            pass

    # ───────────────────── EVENTS ─────────────────────

    async def decorators(self):
        @self.one.on_stream_end()
        @self.two.on_stream_end()
        @self.three.on_stream_end()
        @self.four.on_stream_end()
        @self.five.on_stream_end()
        async def stream_end_handler(client, update: Update):
            if not isinstance(update, StreamAudioEnded):
                return
            await self.change_stream(client, update.chat_id)


Shruti = Call()
