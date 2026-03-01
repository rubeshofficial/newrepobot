import os
import re
import aiofiles
import aiohttp
from PIL import (
    Image, ImageDraw, ImageEnhance,
    ImageFilter, ImageFont
)
from py_yt import VideosSearch

from config import YOUTUBE_IMG_URL
from ShrutixMusic.core.dir import CACHE_DIR

# ================= BASIC =================
os.makedirs(CACHE_DIR, exist_ok=True)
CANVAS_SIZE = (1280, 720)  # ⚠️ DO NOT CHANGE

# ================= LAYOUT =================
PANEL_W, PANEL_H = 1040, 360
PANEL_X = (1280 - PANEL_W) // 2
PANEL_Y = (720 - PANEL_H) // 2

THUMB_W, THUMB_H = 300, 300
THUMB_X = PANEL_X + 40
THUMB_Y = PANEL_Y + 30

TEXT_X = THUMB_X + THUMB_W + 40
TITLE_Y = THUMB_Y + 25
ARTIST_Y = TITLE_Y + 70
DURATION_Y = ARTIST_Y + 45
ICON_Y = DURATION_Y + 45

CORNER_RADIUS = 36
MAX_TITLE_WIDTH = 560
MAX_ARTIST_WIDTH = 560

# ================= COLORS =================
COLORS = {
    "panel": (20, 20, 28, 185),
    "title": (255, 255, 255),
    "artist": (200, 200, 210),
    "duration": (170, 170, 180),
    "signature": (255, 215, 0),
}

# ================= HELPERS =================
def trim_text(text, font, max_width):
    if font.getlength(text) <= max_width:
        return text
    while font.getlength(text + "…") > max_width:
        text = text[:-1]
    return text + "…"


def glass_panel(size):
    panel = Image.new("RGBA", size, COLORS["panel"])
    return panel.filter(ImageFilter.GaussianBlur(6))


# ================= MAIN =================
async def get_thumb(videoid: str) -> str:
    cache = os.path.join(CACHE_DIR, f"{videoid}_pro.png")
    if os.path.exists(cache):
        return cache

    # ---------- FETCH YOUTUBE ----------
    try:
        vs = VideosSearch(f"https://www.youtube.com/watch?v={videoid}", limit=1)
        data = (await vs.next())["result"][0]

        title = re.sub(r"\s+", " ", data["title"]).strip()
        artist = data["channel"]["name"]
        duration = data.get("duration") or "LIVE"
        thumb_url = data["thumbnails"][-1]["url"].split("?")[0]
    except Exception:
        return YOUTUBE_IMG_URL

    # ---------- DOWNLOAD THUMB ----------
    thumb_file = os.path.join(CACHE_DIR, f"{videoid}.jpg")
    try:
        async with aiohttp.ClientSession() as s:
            async with s.get(thumb_url, timeout=6) as r:
                async with aiofiles.open(thumb_file, "wb") as f:
                    await f.write(await r.read())
    except Exception:
        return YOUTUBE_IMG_URL

    base = Image.open(thumb_file).convert("RGBA")

    # ---------- BACKGROUND ----------
    bg = base.resize(CANVAS_SIZE, Image.BILINEAR)
    bg = ImageEnhance.Brightness(bg).enhance(0.55)
    bg = bg.filter(ImageFilter.GaussianBlur(10))  # RAM SAFE

    canvas = Image.new("RGBA", CANVAS_SIZE)
    canvas.alpha_composite(bg)

    # ---------- GLASS PANEL ----------
    panel = glass_panel((PANEL_W, PANEL_H))
    mask = Image.new("L", (PANEL_W, PANEL_H), 0)
    ImageDraw.Draw(mask).rounded_rectangle(
        (0, 0, PANEL_W, PANEL_H),
        CORNER_RADIUS,
        fill=255
    )
    canvas.paste(panel, (PANEL_X, PANEL_Y), mask)

    draw = ImageDraw.Draw(canvas)

    # ---------- FONTS ----------
    try:
        title_font = ImageFont.truetype("ShrutixMusic/assets/font2.ttf", 54)
        artist_font = ImageFont.truetype("ShrutixMusic/assets/font.ttf", 32)
        small_font = ImageFont.truetype("ShrutixMusic/assets/font.ttf", 24)
    except:
        title_font = artist_font = small_font = ImageFont.load_default()

    # ---------- THUMB ----------
    thumb = base.resize((THUMB_W, THUMB_H), Image.LANCZOS)
    tmask = Image.new("L", (THUMB_W, THUMB_H), 0)
    ImageDraw.Draw(tmask).rounded_rectangle(
        (0, 0, THUMB_W, THUMB_H),
        26,
        fill=255
    )
    canvas.paste(thumb, (THUMB_X, THUMB_Y), tmask)

    # ---------- TEXT ----------
    draw.text(
        (TEXT_X, TITLE_Y),
        trim_text(title, title_font, MAX_TITLE_WIDTH),
        font=title_font,
        fill=COLORS["title"]
    )

    draw.text(
        (TEXT_X, ARTIST_Y),
        trim_text(artist, artist_font, MAX_ARTIST_WIDTH),
        font=artist_font,
        fill=COLORS["artist"]
    )

    draw.text(
        (TEXT_X, DURATION_Y),
        f"⏱ {duration}",
        font=small_font,
        fill=COLORS["duration"]
    )

    # ---------- PLAY ICON (PERFECT RATIO) ----------
    icon_path = "ShrutixMusic/assets/play_icons.png"
    if os.path.isfile(icon_path):
        ic = Image.open(icon_path).convert("RGBA")

        TARGET_H = 58
        ratio = ic.width / ic.height
        new_w = int(TARGET_H * ratio)
        ic = ic.resize((new_w, TARGET_H), Image.LANCZOS)

        shadow = Image.new("RGBA", (new_w + 8, TARGET_H + 8), (0, 0, 0, 0))
        sd = ImageDraw.Draw(shadow)
        sd.rounded_rectangle(
            (4, 4, new_w + 4, TARGET_H + 4),
            radius=18,
            fill=(0, 0, 0, 120)
        )
        shadow = shadow.filter(ImageFilter.GaussianBlur(6))

        canvas.alpha_composite(shadow, (TEXT_X - 4, ICON_Y - 2))
        canvas.alpha_composite(ic, (TEXT_X, ICON_Y))

        ic.close()
        shadow.close()

    # ---------- SIGNATURE ----------
    draw.text(
        (40, 680),
        "Dev: @MUSIC_BOT_WORLD",
        font=small_font,
        fill=COLORS["signature"]
    )

    # ---------- SAVE ----------
    canvas.save(cache, quality=95, optimize=True)

    # ---------- CLEANUP (VERY IMPORTANT) ----------
    base.close()
    bg.close()
    panel.close()
    canvas.close()
    thumb.close()

    try:
        os.remove(thumb_file)
    except:
        pass

    # ---------- CACHE LIMIT ----------
    files = sorted(
        [os.path.join(CACHE_DIR, f) for f in os.listdir(CACHE_DIR)],
        key=os.path.getmtime
    )
    for f in files[:-20]:
        try:
            os.remove(f)
        except:
            pass

    return cache
