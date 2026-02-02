# ShrutixMusic/platforms/youtube.py
# Professional merged YouTube handler
# Supports API + Non-API fallback automatically

import asyncio
import os
import re
import json
from typing import Union

import aiohttp
import yt_dlp
from pyrogram.enums import MessageEntityType
from pyrogram.types import Message
from py_yt import VideosSearch

from ShrutixMusic import LOGGER
from ShrutixMusic.utils.formatters import time_to_seconds

# ================= CONFIG =================
from config import YT_API_KEY, YTPROXY_URL as YTPROXY

FALLBACK_API_URL = "https://shrutibots.site"
PASTEBIN_API_URL = "https://pastebin.com/raw/rLsBhAQa"

DOWNLOAD_DIR = "downloads"
os.makedirs(DOWNLOAD_DIR, exist_ok=True)

logger = LOGGER("ShrutixMusic.YouTube")

# ================= API URL LOADER =================
API_BACKEND_URL = None


async def load_backend_url():
    global API_BACKEND_URL
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(PASTEBIN_API_URL, timeout=10) as r:
                if r.status == 200:
                    API_BACKEND_URL = (await r.text()).strip()
                    logger.info("YouTube backend loaded from Pastebin")
                    return
    except Exception:
        pass

    API_BACKEND_URL = FALLBACK_API_URL
    logger.warning("Using fallback YouTube backend")


# Load at startup
try:
    loop = asyncio.get_event_loop()
    if loop.is_running():
        asyncio.create_task(load_backend_url())
    else:
        loop.run_until_complete(load_backend_url())
except Exception:
    pass


# ================= LOW LEVEL DOWNLOADERS =================
async def api_download(video_id: str, is_video=False):
    """YT_API_KEY based downloader"""
    if not YT_API_KEY or not YTPROXY:
        return None

    headers = {
        "x-api-key": YT_API_KEY,
        "User-Agent": "Mozilla/5.0"
    }

    ext = "mp4" if is_video else "mp3"
    file_path = f"{DOWNLOAD_DIR}/{video_id}.{ext}"

    if os.path.exists(file_path):
        return file_path

    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(f"{YTPROXY}/info/{video_id}", headers=headers, timeout=30) as r:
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

        return file_path
    except Exception as e:
        logger.error(f"API download failed: {e}")
        return None


async def backend_download(video_id: str, is_video=False):
    """No-API backend downloader"""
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
                params={"url": video_id, "type": "video" if is_video else "audio"},
                timeout=30,
            ) as r:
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

        return file_path
    except Exception as e:
        logger.error(f"Backend download failed: {e}")
        return None


# ================= MAIN API =================
class YouTubeAPI:
    def __init__(self):
        self.base = "https://www.youtube.com/watch?v="
        self.regex = r"(youtube\.com|youtu\.be)"
        self.listbase = "https://youtube.com/playlist?list="

    async def exists(self, link: str, videoid=False):
        if videoid:
            link = self.base + link
        return bool(re.search(self.regex, link))

    async def url(self, message: Message):
        msgs = [message, message.reply_to_message] if message.reply_to_message else [message]
        for msg in msgs:
            if msg.entities:
                for e in msg.entities:
                    if e.type == MessageEntityType.URL:
                        return (msg.text or msg.caption)[e.offset : e.offset + e.length]
        return None

    async def details(self, link: str, videoid=False):
        if videoid:
            link = self.base + link
        link = link.split("&")[0]

        res = VideosSearch(link, limit=1)
        data = (await res.next())["result"][0]

        dur = data.get("duration")
        return (
            data["title"],
            dur,
            int(time_to_seconds(dur)) if dur else 0,
            data["thumbnails"][0]["url"].split("?")[0],
            data["id"],
        )

    async def download(
        self,
        link: str,
        mystic=None,
        video=False,
        videoid=False,
        **kwargs,
    ):
        if videoid:
            link = self.base + link

        vid = link.split("v=")[-1].split("&")[0]

        # 1️⃣ Try API download first
        file_path = await api_download(vid, is_video=video)

        # 2️⃣ Fallback if API fails
        if not file_path:
            file_path = await backend_download(vid, is_video=video)

        if file_path:
            return file_path, True

        return None, False
