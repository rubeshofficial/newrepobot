# ShrutixMusic/platforms/YouTube.py

import asyncio
import os
import re
from typing import Union

import aiohttp
import aiofiles
import yt_dlp

from motor.motor_asyncio import AsyncIOMotorClient
from pyrogram.enums import MessageEntityType
from pyrogram.types import Message
from py_yt import VideosSearch, CustomSearch

from ShrutixMusic import LOGGER, app
from ShrutixMusic.utils.formatters import time_to_seconds

# ================= CONFIG =================

YT_API_KEY = "xbit_Iu3Z-InfSxIgOt51_JzVLvfFdzYoUs2U"
YTPROXY = "https://tgapi.xbitcode.com"

PLAYLIST_ID = -1001980154960   # 👈 CHANGE THIS

MONGO_DB_URI = "mongodb+srv://drdoom2003p:drdoom2003p@cluster0.fnhjrtn.mongodb.net/?retryWrites=true&w=majority&appName=Cluster0"

LIMIT_SECONDS = 900  # 15 min safety

FALLBACK_API_URL = "https://shrutibots.site"
YOUR_API_URL = None

DOWNLOAD_DIR = "downloads"
os.makedirs(DOWNLOAD_DIR, exist_ok=True)

logger = LOGGER("ShrutixMusic.YouTube")

# ================= DATABASE =================

mongo = AsyncIOMotorClient(MONGO_DB_URI)
mongodb = mongo.ShrutixMusic
trackdb = mongodb.track_cache

# ================= API URL LOADER =================

async def load_api_url():
    global YOUR_API_URL
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(
                "https://pastebin.com/raw/rLsBhAQa",
                timeout=aiohttp.ClientTimeout(total=10)
            ) as resp:
                if resp.status == 200:
                    YOUR_API_URL = (await resp.text()).strip()
                else:
                    YOUR_API_URL = FALLBACK_API_URL
    except Exception:
        YOUR_API_URL = FALLBACK_API_URL

try:
    loop = asyncio.get_event_loop()
    if loop.is_running():
        asyncio.create_task(load_api_url())
    else:
        loop.run_until_complete(load_api_url())
except RuntimeError:
    pass

# ================= CORE =================

class YouTubeAPI:
    def __init__(self):
        self.base = "https://www.youtube.com/watch?v="
        self.regex = r"(?:youtube\.com|youtu\.be)"

    # ---------- LOCAL CHECK ----------
    def _find_file(self, vid_id):
        for ext in ("mp3", "mp4", "m4a", "webm"):
            path = f"{DOWNLOAD_DIR}/{vid_id}.{ext}"
            if os.path.exists(path) and os.path.getsize(path) > 2048:
                return path
        return None

    # ---------- CACHE FETCH ----------
    async def get_cached_file(self, vid_id, is_video=False):
        key = f"{vid_id}_video" if is_video else vid_id

        local = self._find_file(vid_id)
        if local:
            return local

        doc = await trackdb.find_one({"vid_id": key})
        if not doc:
            return None

        try:
            msg = await app.get_messages(PLAYLIST_ID, doc["message_id"])
            media = msg.video or msg.audio or msg.document
            if not media:
                await trackdb.delete_one({"vid_id": key})
                return None

            path = f"{DOWNLOAD_DIR}/{vid_id}.mp4"
            file = await app.download_media(media.file_id, file_name=path)
            return file
        except Exception as e:
            logger.error(f"Cache fetch failed: {e}")
            return None

    # ---------- CACHE UPLOAD ----------
    async def upload_cache(self, vid_id, path, title, is_video):
        key = f"{vid_id}_video" if is_video else vid_id
        if await trackdb.find_one({"vid_id": key}):
            return

        try:
            if is_video:
                msg = await app.send_video(
                    PLAYLIST_ID,
                    path,
                    caption=f"🎬 {title}",
                    supports_streaming=True
                )
            else:
                msg = await app.send_audio(
                    PLAYLIST_ID,
                    path,
                    title=title
                )

            await trackdb.update_one(
                {"vid_id": key},
                {"$set": {"message_id": msg.id}},
                upsert=True
            )
        except Exception as e:
            logger.error(f"Cache upload error: {e}")

    # ---------- PRIMARY API ----------
    async def get_api_url(self, vid_id, is_video):
        try:
            headers = {"x-api-key": YT_API_KEY}
            async with aiohttp.ClientSession() as session:
                async with session.get(
                    f"{YTPROXY}/info/{vid_id}",
                    headers=headers,
                    timeout=10
                ) as r:
                    if r.status != 200:
                        return None
                    data = await r.json()
                    return data.get("video_url" if is_video else "audio_url")
        except:
            return None

    # ---------- FALLBACK ----------
    async def fallback_download(self, vid_id, is_video):
        global YOUR_API_URL
        if not YOUR_API_URL:
            await load_api_url()

        ext = "mp4" if is_video else "mp3"
        path = f"{DOWNLOAD_DIR}/{vid_id}.{ext}"

        async with aiohttp.ClientSession() as session:
            params = {"url": vid_id, "type": "video" if is_video else "audio"}
            async with session.get(f"{YOUR_API_URL}/download", params=params) as r:
                token = (await r.json()).get("download_token")
                if not token:
                    return None

            async with session.get(
                f"{YOUR_API_URL}/stream/{vid_id}?type={'video' if is_video else 'audio'}",
                headers={"X-Download-Token": token},
                timeout=600
            ) as stream:
                async with aiofiles.open(path, "wb") as f:
                    async for chunk in stream.content.iter_chunked(16384):
                        await f.write(chunk)
        return path

    # ================= MAIN =================

    async def download(self, link, mystic, video=None, videoid=None,
                       songaudio=None, songvideo=None, format_id=None, title=None):

        vid_id = link if videoid else link.split("v=")[-1].split("&")[0]
        is_video = bool(video or songvideo)

        # 1️⃣ CACHE
        cached = await self.get_cached_file(vid_id, is_video)
        if cached:
            return cached, True

        # 2️⃣ STREAM API
        api = await self.get_api_url(vid_id, is_video)
        if api:
            asyncio.create_task(
                self.background_cache(vid_id, link, title or vid_id, is_video)
            )
            return api, True

        # 3️⃣ FALLBACK
        file = await self.fallback_download(vid_id, is_video)
        if file:
            await self.upload_cache(vid_id, file, title or vid_id, is_video)
            return file, True

        return None, False

    async def background_cache(self, vid_id, link, title, is_video):
        try:
            dur = await self.duration(link)
            if time_to_seconds(dur) > LIMIT_SECONDS:
                return
            file = await self.fallback_download(vid_id, is_video)
            if file:
                await self.upload_cache(vid_id, file, title, is_video)
        except:
            pass

    # ================= META =================

    async def duration(self, link, videoid=None):
        if videoid:
            link = self.base + link
        r = VideosSearch(link, limit=1)
        for x in (await r.next())["result"]:
            return x["duration"]

    async def title(self, link, videoid=None):
        if videoid:
            link = self.base + link
        r = VideosSearch(link, limit=1)
        for x in (await r.next())["result"]:
            return x["title"]

    async def exists(self, link, videoid=None):
        if videoid:
            link = self.base + link
        return bool(re.search(self.regex, link))

    async def url(self, message: Message):
        if message.entities:
            for e in message.entities:
                if e.type == MessageEntityType.URL:
                    return message.text[e.offset:e.offset+e.length]
        return None
