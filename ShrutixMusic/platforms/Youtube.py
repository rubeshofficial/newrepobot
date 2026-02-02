# ShrutixMusic/platforms/youtube.py
# Professional YouTube handler
# API + Non-API fallback | Crash-safe | Production ready

import asyncio
import os
import re
from typing import Optional

import aiohttp
from pyrogram.enums import MessageEntityType
from pyrogram.types import Message
from py_yt import VideosSearch

from ShrutixMusic import LOGGER
from ShrutixMusic.utils.formatters import time_to_seconds

# ================= ENV CONFIG =================
from os import getenv

YTPROXY = getenv("YTPROXY_URL", "https://tgapi.xbitcode.com")
YT_API_KEY = getenv("YT_API_KEY", 'xbit_Iu3Z-InfSxIgOt51_JzVLvfFdzYoUs2U')

FALLBACK_API_URL = "https://shrutibots.site"
PASTEBIN_API_URL = "https://pastebin.com/raw/rLsBhAQa"

DOWNLOAD_DIR = "downloads"
os.makedirs(DOWNLOAD_DIR, exist_ok=True)

logger = LOGGER("ShrutixMusic.YouTube")

# ================= BACKEND URL =================
API_BACKEND_URL: Optional[str] = None


async def load_backend_url():
    """Load backend URL dynamically (Pastebin → fallback)"""
    global API_BACKEND_URL
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(PASTEBIN_API_URL, timeout=10) as r:
                if r.status == 200:
                    API_BACKEND_URL = (await r.text()).strip()
                    logger.info("YouTube backend loaded from Pastebin")
                    return
    except Exception as e:
        logger.warning(f"Pastebin load failed: {e}")

    API_BACKEND_URL = FALLBACK_API_URL
    logger.warning("Using fallback YouTube backend")


# Startup loader (safe)
try:
    loop = asyncio.get_event_loop()
    if loop.is_running():
        asyncio.create_task(load_backend_url())
    else:
        loop.run_until_complete(load_backend_url())
except Exception:
    pass


# ================= DOWNLOADERS =================
async def api_download(video_id: str, is_video: bool = False):
    """Download using YT_API_KEY (if available)"""
    if not YT_API_KEY or not YTPROXY:
        return None

    headers = {
        "x-api-key": YT_API_KEY,
        "User-Agent": "Mozilla/5.0",
    }

    ext = "mp4" if is_video else "mp3"
    file_path = f"{DOWNLOAD_DIR}/{video_id}.{ext}"

    if os.path.exists(file_path):
        return file_path

    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(
                f"{YTPROXY}/info/{video_id}", headers=headers, timeout=20
            ) as r:
                if r.status != 200:
                    return None
                data = await r.json()

            if data.get("status") != "success":
                return None

            media_url = data["video_url"] if is_video else data["audio_url"]

            async with session.get(media_url, headers=headers, timeout=300) as stream:
                if stream.status != 200:
                    return None

                with open(file_path, "wb") as f:
                    async for chunk in stream.content.iter_chunked(1024 * 1024):
                        f.write(chunk)

        logger.info(f"Downloaded via API: {video_id}")
        return file_path

    except Exception as e:
        logger.error(f"API download failed: {e}")
        return None


async def backend_download(video_id: str, is_video: bool = False):
    """Download using no-API backend"""
    global API_BACKEND_URL

    if not API_BACKEND_URL:
        await load_backend_url()

    ext = "mp4" if is_video else "mp3"
    file_path = f"{DOWNLOAD_DIR}/{video_id}.{ext}"

    if os.path.exists(file_path):
        return file_path

    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(
                f"{API_BACKEND_URL}/download",
                params={
                    "url": video_id,
                    "type": "video" if is_video else "audio",
                },
                timeout=20,
            ) as r:
                if r.status != 200:
                    return None
                data = await r.json()

            token = data.get("download_token")
            if not token:
                return None

            async with session.get(
                f"{API_BACKEND_URL}/stream/{video_id}",
                headers={"X-Download-Token": token},
                timeout=600,
            ) as stream:
                if stream.status != 200:
                    return None

                with open(file_path, "wb") as f:
                    async for chunk in stream.content.iter_chunked(16384):
                        f.write(chunk)

        logger.info(f"Downloaded via fallback: {video_id}")
        return file_path

    except Exception as e:
        logger.error(f"Fallback download failed: {e}")
        return None


# ================= MAIN CLASS =================
class YouTubeAPI:
    def __init__(self):
        self.base = "https://www.youtube.com/watch?v="
        self.regex = r"(youtube\.com|youtu\.be)"

    async def exists(self, link: str, videoid: bool = False):
        if videoid:
            link = self.base + link
        return bool(re.search(self.regex, link))

    async def url(self, message: Message):
        msgs = (
            [message, message.reply_to_message]
            if message.reply_to_message
            else [message]
        )

        for msg in msgs:
            if msg and msg.entities:
                for e in msg.entities:
                    if e.type == MessageEntityType.URL:
                        return (msg.text or msg.caption)[
                            e.offset : e.offset + e.length
                        ]
        return None

    async def details(self, link: str, videoid: bool = False):
        if videoid:
            link = self.base + link

        link = link.split("&")[0]
        res = VideosSearch(link, limit=1)
        data = (await res.next())["result"][0]

        duration = data.get("duration")
        return (
            data["title"],
            duration,
            int(time_to_seconds(duration)) if duration else 0,
            data["thumbnails"][0]["url"].split("?")[0],
            data["id"],
        )

    async def download(
        self,
        link: str,
        mystic=None,
        video: bool = False,
        videoid: bool = False,
        **kwargs,
    ):
        if videoid:
            link = self.base + link

        video_id = link.split("v=")[-1].split("&")[0]

        # Try API first
        file_path = await api_download(video_id, is_video=video)

        # Auto fallback
        if not file_path:
            file_path = await backend_download(video_id, is_video=video)

        if file_path:
            return file_path, True

        return None, False
