import asyncio
import glob
import json
import os
import random
import re
from typing import Union

import requests
import yt_dlp

from pyrogram.enums import MessageEntityType
from pyrogram.types import Message

from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from youtubesearchpython import VideosSearch, CustomSearch

from ShrutixMusic import LOGGER
from ShrutixMusic.utils.formatters import time_to_seconds
from config import YT_API_KEY, YTPROXY_URL as YTPROXY

logger = LOGGER(__name__)


# ================= COOKIE HANDLER =================
def cookie_txt_file():
    try:
        folder = os.path.join(os.getcwd(), "cookies")
        logs = os.path.join(folder, "logs.csv")
        txt_files = glob.glob(os.path.join(folder, "*.txt"))
        if not txt_files:
            return None
        chosen = random.choice(txt_files)
        with open(logs, "a") as f:
            f.write(f"Chosen File: {chosen}\n")
        return chosen
    except Exception:
        return None


# ================= SHELL CMD =================
async def shell_cmd(cmd):
    proc = await asyncio.create_subprocess_shell(
        cmd,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    out, err = await proc.communicate()
    if err:
        err = err.decode().lower()
        if "unavailable videos are hidden" in err:
            return out.decode()
        return err
    return out.decode()


# ================= YOUTUBE API =================
class YouTubeAPI:
    def __init__(self):
        self.base = "https://www.youtube.com/watch?v="
        self.listbase = "https://youtube.com/playlist?list="
        self.regex = r"(youtube\.com|youtu\.be)"

    async def exists(self, link: str, videoid: Union[str, bool] = None):
        if videoid:
            link = self.base + link
        return bool(re.search(self.regex, link))

    async def url(self, message: Message):
        messages = [message]
        if message.reply_to_message:
            messages.append(message.reply_to_message)

        for msg in messages:
            entities = msg.entities or msg.caption_entities
            if not entities:
                continue
            for ent in entities:
                if ent.type == MessageEntityType.URL:
                    text = msg.text or msg.caption
                    return text[ent.offset : ent.offset + ent.length]
                if ent.type == MessageEntityType.TEXT_LINK:
                    return ent.url
        return None

    # ================= BASIC DETAILS =================
    async def details(self, link: str, videoid=False):
        if videoid:
            link = self.base + link

        results = VideosSearch(link, limit=1)
        data = (await results.next()).get("result", [])
        if not data:
            raise ValueError("No results found")

        r = data[0]
        duration_min = r.get("duration")
        duration_sec = int(time_to_seconds(duration_min)) if duration_min else 0

        return (
            r["title"],
            duration_min,
            duration_sec,
            r["thumbnails"][0]["url"].split("?")[0],
            r["id"],
        )

    async def title(self, link, videoid=False):
        return (await self.details(link, videoid))[0]

    async def duration(self, link, videoid=False):
        return (await self.details(link, videoid))[1]

    async def thumbnail(self, link, videoid=False):
        return (await self.details(link, videoid))[3]

    # ================= VIDEO URL =================
    async def video(self, link: str, videoid=False):
        if videoid:
            link = self.base + link

        cmd = [
            "yt-dlp",
            "-g",
            "-f",
            "best[height<=720]",
            link,
        ]

        cookie = cookie_txt_file()
        if cookie:
            cmd.insert(1, "--cookies")
            cmd.insert(2, cookie)

        proc = await asyncio.create_subprocess_exec(
            *cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        out, err = await proc.communicate()
        if out:
            return 1, out.decode().split("\n")[0]
        return 0, err.decode()

    # ================= PLAYLIST =================
    async def playlist(self, link, limit, videoid=False):
        if videoid:
            link = self.listbase + link

        cookie = cookie_txt_file() or ""
        cmd = (
            f"yt-dlp -i --get-id --flat-playlist "
            f"--playlist-end {limit} --skip-download {link}"
        )
        if cookie:
            cmd += f" --cookies {cookie}"

        out = await shell_cmd(cmd)
        return [x for x in out.split("\n") if x]

    # ================= FORMATS =================
    async def formats(self, link, videoid=False):
        if videoid:
            link = self.base + link

        ydl_opts = {"quiet": True}
        cookie = cookie_txt_file()
        if cookie:
            ydl_opts["cookiefile"] = cookie

        ydl = yt_dlp.YoutubeDL(ydl_opts)
        data = ydl.extract_info(link, download=False)

        formats = []
        for f in data.get("formats", []):
            if not f.get("filesize"):
                continue
            formats.append(
                {
                    "format": f.get("format"),
                    "filesize": f.get("filesize"),
                    "format_id": f.get("format_id"),
                    "ext": f.get("ext"),
                    "note": f.get("format_note"),
                    "yturl": link,
                }
            )
        return formats, link

    # ================= DOWNLOAD =================
    async def download(self, link, video=False, songaudio=False, songvideo=False):
        if not YT_API_KEY or not YTPROXY:
            logger.error("YT API KEY or PROXY missing in config")
            return None

        vid_id = link.split("v=")[-1]

        headers = {
            "x-api-key": YT_API_KEY,
            "User-Agent": "Mozilla/5.0",
        }

        session = requests.Session()
        session.mount(
            "https://",
            HTTPAdapter(max_retries=Retry(total=3, backoff_factor=0.3)),
        )

        info = session.get(f"{YTPROXY}/info/{vid_id}", headers=headers).json()
        session.close()

        if info.get("status") != "success":
            return None

        url = (
            info.get("video_url")
            if video or songvideo
            else info.get("audio_url")
        )

        ext = "mp4" if video or songvideo else "mp3"
        path = f"downloads/{vid_id}.{ext}"

        if os.path.exists(path):
            return path, True

        r = requests.get(url, stream=True)
        with open(path, "wb") as f:
            for chunk in r.iter_content(1024 * 1024):
                if chunk:
                    f.write(chunk)

        return path, True
