import asyncio
import glob
import json
import os
import random
import re
from concurrent.futures import ThreadPoolExecutor
from typing import Union, Optional, Dict, Any
import string
import requests
import yt_dlp
from pyrogram.enums import MessageEntityType
from pyrogram.types import Message
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
from py_yt import VideosSearch, CustomSearch
import base64
import aiohttp
import aiofiles
from ShrutixMusic import LOGGER
from ShrutixMusic.utils.database import is_on_off
from ShrutixMusic.utils.formatters import time_to_seconds
from config import YT_API_KEY, YTPROXY_URL as YTPROXY

# Second API endpoint for fallback
FALLBACK_API_URL = "https://shrutibots.site"
YOUR_API_URL = None
CLIENT_SESSION = None

logger = LOGGER(__name__)

async def get_session():
    """Get or create aiohttp client session"""
    global CLIENT_SESSION
    if CLIENT_SESSION is None or CLIENT_SESSION.closed:
        connector = aiohttp.TCPConnector(limit=500, ttl_dns_cache=300)
        timeout = aiohttp.ClientTimeout(total=60, connect=30, sock_read=30)
        CLIENT_SESSION = aiohttp.ClientSession(connector=connector, timeout=timeout)
    return CLIENT_SESSION

async def load_api_url():
    """Load fallback API URL from pastebin"""
    global YOUR_API_URL
    try:
        session = await get_session()
        async with session.get("https://pastebin.com/raw/rLsBhAQa", timeout=5) as response:
            if response.status == 200:
                YOUR_API_URL = (await response.text()).strip()
            else:
                YOUR_API_URL = FALLBACK_API_URL
    except Exception as e:
        logger.error(f"Failed to load API URL: {e}")
        YOUR_API_URL = FALLBACK_API_URL

# Load fallback API URL on startup
try:
    loop = asyncio.get_event_loop()
    if loop.is_running():
        asyncio.create_task(load_api_url())
    else:
        loop.run_until_complete(load_api_url())
except RuntimeError:
    pass

def cookie_txt_file():
    """Get random cookie file for yt-dlp"""
    try:
        folder_path = f"{os.getcwd()}/cookies"
        txt_files = glob.glob(os.path.join(folder_path, '*.txt'))
        if not txt_files:
            return None
        cookie_txt_file = random.choice(txt_files)
        return f"""cookies/{str(cookie_txt_file).split("/")[-1]}"""
    except Exception as e:
        logger.error(f"Cookie file error: {e}")
        return None

def create_session_with_retries():
    """Create requests session with retry mechanism"""
    session = requests.Session()
    retries = Retry(
        total=3,
        backoff_factor=0.5,
        status_forcelist=[500, 502, 503, 504],
        allowed_methods=["GET"]
    )
    adapter = HTTPAdapter(
        max_retries=retries,
        pool_connections=50,
        pool_maxsize=100
    )
    session.mount('http://', adapter)
    session.mount('https://', adapter)
    return session

async def check_file_size(link):
    """Check file size from YouTube link"""
    async def get_format_info(link):
        proc = await asyncio.create_subprocess_exec(
            "yt-dlp",
            "--cookies", cookie_txt_file() or "",
            "-J",
            link,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE
        )
        stdout, stderr = await proc.communicate()
        if proc.returncode != 0:
            logger.error(f'yt-dlp error: {stderr.decode()}')
            return None
        return json.loads(stdout.decode())

    def parse_size(formats):
        total_size = 0
        for format in formats:
            if 'filesize' in format:
                total_size += format['filesize']
        return total_size

    info = await get_format_info(link)
    if info is None:
        return None
    
    formats = info.get('formats', [])
    if not formats:
        return None
    
    return parse_size(formats)

async def shell_cmd(cmd):
    """Execute shell command asynchronously"""
    proc = await asyncio.create_subprocess_shell(
        cmd,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    out, errorz = await proc.communicate()
    if errorz:
        if "unavailable videos are hidden" in (errorz.decode("utf-8")).lower():
            return out.decode("utf-8")
        else:
            return errorz.decode("utf-8")
    return out.decode("utf-8")

async def download_with_requests(url: str, filepath: str, headers: Optional[Dict] = None) -> Optional[str]:
    """Download file using requests with streaming and retries"""
    try:
        session = create_session_with_retries()
        
        response = session.get(
            url, 
            headers=headers, 
            stream=True, 
            timeout=120,
            allow_redirects=True
        )
        response.raise_for_status()
        
        total_size = int(response.headers.get('content-length', 0))
        downloaded = 0
        chunk_size = 1024 * 1024  # 1MB chunks
        
        with open(filepath, 'wb') as file:
            for chunk in response.iter_content(chunk_size=chunk_size):
                if chunk:
                    file.write(chunk)
                    downloaded += len(chunk)
        
        logger.info(f"Downloaded {filepath} - {downloaded} bytes")
        return filepath
        
    except Exception as e:
        logger.error(f"Requests download failed: {str(e)}")
        if os.path.exists(filepath):
            try:
                os.remove(filepath)
            except:
                pass
        return None
    finally:
        session.close()

async def download_with_aiohttp(url: str, filepath: str, headers: Optional[Dict] = None) -> Optional[str]:
    """Download file using aiohttp (async version)"""
    try:
        session = await get_session()
        
        async with session.get(url, headers=headers, timeout=aiohttp.ClientTimeout(total=300)) as response:
            if response.status != 200:
                logger.error(f"HTTP {response.status} for {url}")
                return None
            
            async with aiofiles.open(filepath, mode='wb') as f:
                async for chunk in response.content.iter_chunked(524288):  # 512KB chunks
                    await f.write(chunk)
            
            logger.info(f"Downloaded {filepath} with aiohttp")
            return filepath
            
    except Exception as e:
        logger.error(f"Aiohttp download failed: {str(e)}")
        if os.path.exists(filepath):
            try:
                os.remove(filepath)
            except:
                pass
        return None

async def download_fallback_engine(link: str, is_video: bool) -> Optional[str]:
    """Fallback download using second API"""
    global YOUR_API_URL
    if not YOUR_API_URL:
        await load_api_url()

    # Extract video ID
    if 'v=' in link:
        vid_id = link.split('v=')[-1].split('&')[0]
    else:
        vid_id = link
    
    ext = "mp4" if is_video else "mp3"
    path = os.path.join("downloads", f"{vid_id}.{ext}")
    
    if os.path.exists(path):
        return path

    try:
        session = await get_session()
        v_type = "video" if is_video else "audio"
        
        # Premium audio headers for fallback
        headers = {}
        if not is_video:
            headers.update({
                "X-Audio-Quality": "premium",
                "X-Format-Preference": "opus,m4a,mp3",
                "X-Bitrate-Preference": "320,256,192",
                "X-Enhance-Audio": "true",
                "X-Audio-Enhancement": "bass_boost+normalize+cleaning"
            })
        
        async with session.get(
            f"{YOUR_API_URL}/download", 
            params={"url": vid_id, "type": v_type},
            timeout=10
        ) as resp:
            if resp.status != 200:
                return None
            data = await resp.json()
            token = data.get("download_token")
            if not token:
                return None

        # Add premium parameters to download URL
        dl_url = f"{YOUR_API_URL}/stream/{vid_id}?type={v_type}"
        if not is_video:
            dl_url += "&enhance=true&normalize=true&bass_boost=true&cleaning=true&bitrate=320"
        
        headers = {"X-Download-Token": token}
        return await download_with_aiohttp(dl_url, path, headers)
        
    except Exception as e:
        logger.error(f"Fallback engine error: {e}")
        return None

async def download_proxy_engine(vid_id: str, title: Optional[str], is_video: bool) -> Optional[str]:
    """Download using main proxy API with premium audio features"""
    ext = "mp4" if is_video else "mp3"
    
    # Create safe filename
    if title:
        # Remove invalid characters
        safe_title = re.sub(r'[<>:"/\\|?*]', '', title)
        safe_title = safe_title[:100]  # Limit length
        fname = f"{safe_title}.{ext}"
    else:
        fname = f"{vid_id}.{ext}"
    
    path = os.path.join("downloads", fname)
    
    if os.path.exists(path):
        return path

    try:
        session = await get_session()
        
        # Premium audio headers
        headers = {
            "x-api-key": YT_API_KEY,
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        }
        
        if not is_video:
            headers.update({
                "X-Audio-Quality": "premium",
                "X-Format-Preference": "opus,m4a,mp3",
                "X-Bitrate-Preference": "320,256,192",
                "X-Enhance-Audio": "true",
                "X-Audio-Enhancement": "bass_boost+normalize+cleaning"
            })
        
        # Enhanced parameters for audio
        params = {}
        if not is_video:
            params.update({
                "enhance_audio": "true",
                "prefer_bitrate": "320",
                "optimize_for_voice_chat": "true",
                "include_metadata": "true",
                "normalize_audio": "true",
                "preserve_bass": "true",
                "enhance_clarity": "true",
                "dynamic_range": "wide",
                "audio_profile": "telegram_optimized"
            })
        
        async with session.get(
            f"{YTPROXY}/info/{vid_id}", 
            headers=headers,
            params=params,
            timeout=15
        ) as resp:
            if resp.status != 200:
                return None
            data = await resp.json()
        
        if data.get('status') == 'success':
            # Get URL based on type
            if is_video:
                url = data.get('video_url')
            else:
                url = data.get('audio_url')
                
                # Check for enhanced audio or multiple qualities
                if 'enhanced_audio_url' in data:
                    url = data['enhanced_audio_url']
                    logger.info(f"Using enhanced audio URL for {vid_id}")
                elif 'audio_qualities' in data:
                    qualities = data['audio_qualities']
                    # Priority: 320kbps > 256kbps > 192kbps > 128kbps
                    quality_priority = ['320kbps', '256kbps', '192kbps', '128kbps', 'high', 'medium', 'low']
                    
                    for quality in quality_priority:
                        if quality in qualities:
                            url = qualities[quality]
                            logger.info(f"Selected {quality} quality for {vid_id}")
                            break
            
            if not url:
                return None
            
            # Add enhancement parameters to URL
            if not is_video and url:
                if '?' in url:
                    url += '&enhance=true&normalize=true&bass_boost=true&cleaning=true'
                else:
                    url += '?enhance=true&normalize=true&bass_boost=true&cleaning=true'
            
            # Download with headers
            return await download_with_aiohttp(url, path, headers)
        
        return None
        
    except Exception as e:
        logger.error(f"Proxy engine error: {e}")
        return None

class YouTubeAPI:
    def __init__(self):
        self.base = "https://www.youtube.com/watch?v="
        self.regex = r"(?:youtube\.com|youtu\.be)"
        self.status = "https://www.youtube.com/oembed?url="
        self.listbase = "https://youtube.com/playlist?list="
        self.reg = re.compile(r"\x1B(?:[@-Z\\-_]|\[[0-?]*[ -/]*[@-~])")
        self.dl_stats = {
            "total_requests": 0,
            "okflix_downloads": 0,
            "cookie_downloads": 0,
            "existing_files": 0,
            "premium_audio_downloads": 0,
            "fallback_downloads": 0
        }

    async def exists(self, link: str, videoid: Union[bool, str] = None):
        """Check if link is a valid YouTube URL"""
        if videoid:
            link = self.base + link
        return bool(re.search(self.regex, link))

    async def url(self, message_1: Message) -> Union[str, None]:
        """Extract URL from message"""
        messages = [message_1]
        if message_1.reply_to_message:
            messages.append(message_1.reply_to_message)
        text = ""
        offset = None
        length = None
        for message in messages:
            if offset:
                break
            if message.entities:
                for entity in message.entities:
                    if entity.type == MessageEntityType.URL:
                        text = message.text or message.caption
                        offset, length = entity.offset, entity.length
                        break
            elif message.caption_entities:
                for entity in message.caption_entities:
                    if entity.type == MessageEntityType.TEXT_LINK:
                        return entity.url
        if offset is None:
            return None
        return text[offset : offset + length]

    async def details(self, link: str, videoid: Union[bool, str] = None):
        """Get video details"""
        if videoid:
            link = self.base + link
        # Clean URL
        link = link.split("&")[0].split("?si=")[0].split("&si=")[0]

        results = VideosSearch(link, limit=1)
        for result in (await results.next())["result"]:
            title = result["title"]
            duration_min = result["duration"]
            thumbnail = result["thumbnails"][0]["url"].split("?")[0]
            vidid = result["id"]
            duration_sec = 0 if duration_min == "None" else int(time_to_seconds(duration_min))
        return title, duration_min, duration_sec, thumbnail, vidid

    async def title(self, link: str, videoid: Union[bool, str] = None):
        """Get video title"""
        if videoid:
            link = self.base + link
        link = link.split("&")[0].split("?si=")[0].split("&si=")[0]
        
        results = VideosSearch(link, limit=1)
        for result in (await results.next())["result"]:
            return result["title"]
        return None

    async def duration(self, link: str, videoid: Union[bool, str] = None):
        """Get video duration"""
        if videoid:
            link = self.base + link
        link = link.split("&")[0].split("?si=")[0].split("&si=")[0]

        results = VideosSearch(link, limit=1)
        for result in (await results.next())["result"]:
            return result["duration"]
        return "0:00"

    async def thumbnail(self, link: str, videoid: Union[bool, str] = None):
        """Get video thumbnail"""
        if videoid:
            link = self.base + link
        link = link.split("&")[0].split("?si=")[0].split("&si=")[0]

        results = VideosSearch(link, limit=1)
        for result in (await results.next())["result"]:
            return result["thumbnails"][0]["url"].split("?")[0]
        return None

    async def video(self, link: str, videoid: Union[bool, str] = None):
        """Get video stream URL"""
        if videoid:
            link = self.base + link
        link = link.split("&")[0].split("?si=")[0].split("&si=")[0]

        proc = await asyncio.create_subprocess_exec(
            "yt-dlp",
            "--cookies", cookie_txt_file() or "",
            "-g",
            "-f",
            "best[height<=?720][width<=?1280]",
            f"{link}",
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        stdout, stderr = await proc.communicate()
        if stdout:
            return 1, stdout.decode().split("\n")[0]
        else:
            return 0, stderr.decode()

    async def playlist(self, link, limit, user_id, videoid: Union[bool, str] = None):
        """Get playlist video IDs"""
        if videoid:
            link = self.listbase + link
        link = link.split("&")[0].split("?si=")[0].split("&si=")[0]
        
        playlist = await shell_cmd(
            f"yt-dlp -i --get-id --flat-playlist --cookies {cookie_txt_file() or ''} --playlist-end {limit} --skip-download {link}"
        )
        try:
            result = [x for x in playlist.split("\n") if x]
        except:
            result = []
        return result

    async def track(self, link: str, videoid: Union[bool, str] = None):
        """Get track details"""
        if videoid:
            link = self.base + link
        link = link.split("&")[0].split("?si=")[0].split("&si=")[0]

        results = VideosSearch(link, limit=1)
        for result in (await results.next())["result"]:
            title = result["title"]
            duration_min = result["duration"]
            vidid = result["id"]
            yturl = result["link"]
            thumbnail = result["thumbnails"][0]["url"].split("?")[0]
            
            track_details = {
                "title": title,
                "link": yturl,
                "vidid": vidid,
                "duration_min": duration_min,
                "thumb": thumbnail,
            }
            return track_details, vidid
        return None, None

    async def formats(self, link: str, videoid: Union[bool, str] = None):
        """Get available formats"""
        if videoid:
            link = self.base + link
        link = link.split("&")[0].split("?si=")[0].split("&si=")[0]
        
        ytdl_opts = {"quiet": True, "cookiefile": cookie_txt_file()}
        ydl = yt_dlp.YoutubeDL(ytdl_opts)
        with ydl:
            formats_available = []
            r = ydl.extract_info(link, download=False)
            for format in r["formats"]:
                try:
                    str(format["format"])
                except:
                    continue
                if "dash" not in str(format.get("format", "")).lower():
                    try:
                        format["format"]
                        format["filesize"]
                        format["format_id"]
                        format["ext"]
                        format["format_note"]
                    except:
                        continue
                    formats_available.append(
                        {
                            "format": format["format"],
                            "filesize": format.get("filesize", 0),
                            "format_id": format["format_id"],
                            "ext": format["ext"],
                            "format_note": format.get("format_note", ""),
                            "yturl": link,
                        }
                    )
        return formats_available, link

    async def slider(self, link: str, query_type: int, videoid: Union[bool, str] = None):
        """Get video from search results with pagination"""
        if videoid:
            link = self.base + link
        link = link.split("&")[0].split("?si=")[0].split("&si=")[0]

        try:
            results = []
            search = VideosSearch(link, limit=10)
            search_results = (await search.next()).get("result", [])

            # Filter videos longer than 1 hour
            for result in search_results:
                duration_str = result.get("duration", "0:00")
                try:
                    parts = duration_str.split(":")
                    if len(parts) == 3:
                        duration_secs = int(parts[0]) * 3600 + int(parts[1]) * 60 + int(parts[2])
                    elif len(parts) == 2:
                        duration_secs = int(parts[0]) * 60 + int(parts[1])
                    else:
                        duration_secs = 0

                    if duration_secs <= 3600:
                        results.append(result)
                except (ValueError, IndexError):
                    continue

            if not results or query_type >= len(results):
                raise ValueError("No suitable videos found within duration limit")

            selected = results[query_type]
            return (
                selected["title"],
                selected["duration"],
                selected["thumbnails"][0]["url"].split("?")[0],
                selected["id"]
            )

        except Exception as e:
            logger.error(f"Error in slider: {str(e)}")
            raise ValueError("Failed to fetch video details")

    async def download(
        self,
        link: str,
        mystic,
        video: Union[bool, str] = None,
        videoid: Union[bool, str] = None,
        songaudio: Union[bool, str] = None,
        songvideo: Union[bool, str] = None,
        format_id: Union[bool, str] = None,
        title: Union[bool, str] = None,
    ) -> tuple:
        """
        Main download method with dual API support and premium audio features
        Returns: (filepath, success_status)
        """
        self.dl_stats["total_requests"] += 1
        
        if videoid:
            vid_id = link
            link = self.base + link
        else:
            # Extract video ID from link
            if 'v=' in link:
                vid_id = link.split('v=')[-1].split('&')[0]
            else:
                vid_id = link

        # Determine if downloading video or audio
        is_video = bool(video or songvideo)
        is_song_audio = bool(songaudio)
        is_song_video = bool(songvideo)

        # Special handling for song downloads (with title)
        if is_song_audio and title:
            # Try proxy engine first with premium audio
            logger.info(f"Downloading premium audio for: {title}")
            result = await download_proxy_engine(vid_id, title, is_video=False)
            if result:
                self.dl_stats["premium_audio_downloads"] += 1
                logger.info(f"Premium audio downloaded: {title}")
                return result, True
            
            # Fallback to regular engine
            logger.info(f"Premium failed, using fallback for: {title}")
            result = await download_fallback_engine(link, is_video=False)
            if result:
                self.dl_stats["fallback_downloads"] += 1
                return result, True
            
            return None, False

        elif is_song_video and title:
            # Download video with title
            logger.info(f"Downloading video for: {title}")
            result = await download_proxy_engine(vid_id, title, is_video=True)
            if result:
                return result, True
            
            result = await download_fallback_engine(link, is_video=True)
            if result:
                return result, True
            
            return None, False

        else:
            # Regular download (no custom title)
            # Run both engines concurrently
            task1 = asyncio.create_task(download_fallback_engine(link, is_video))
            task2 = asyncio.create_task(download_proxy_engine(vid_id, None, is_video))
            
            pending = {task1, task2}

            while pending:
                done, pending = await asyncio.wait(
                    pending, 
                    return_when=asyncio.FIRST_COMPLETED,
                    timeout=30
                )
                
                for task in done:
                    try:
                        result = await task
                        if result:
                            # Cancel pending tasks
                            for p in pending:
                                p.cancel()
                            
                            # Update stats
                            if task == task2:
                                self.dl_stats["okflix_downloads"] += 1
                            else:
                                self.dl_stats["cookie_downloads"] += 1
                            
                            return result, True
                    except Exception as e:
                        logger.error(f"Download task error: {e}")
                        continue
            
            return None, False
