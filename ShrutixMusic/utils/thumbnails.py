import os
import re
import aiofiles
import aiohttp

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont
from py_yt import VideosSearch

from config import YOUTUBE_IMG_URL
from ShrutixMusic.core.dir import CACHE_DIR

# ================= SAFETY =================
os.makedirs(CACHE_DIR, exist_ok=True)

# === Premium Layout & Style Settings === #
CANVAS_SIZE = (1280, 720)
PANEL_W, PANEL_H = 1000, 320
PANEL_X = (CANVAS_SIZE[0] - PANEL_W) // 2
PANEL_Y = (CANVAS_SIZE[1] - PANEL_H) // 2

THUMB_W, THUMB_H = 280, 280
THUMB_X = PANEL_X + 40
THUMB_Y = PANEL_Y + (PANEL_H - THUMB_H) // 2

TEXT_X = THUMB_X + THUMB_W + 40
TITLE_Y = THUMB_Y + 25
ARTIST_Y = TITLE_Y + 70
DURATION_Y = ARTIST_Y + 45
BAR_Y = DURATION_Y + 40

ICONS_W, ICONS_H = 280, 60
ICONS_X = TEXT_X
ICONS_Y = BAR_Y + 35

TRANSPARENCY = 90
CORNER_RADIUS = 40

MAX_TITLE_WIDTH = 580
MAX_ARTIST_WIDTH = 580

PREMIUM_COLORS = {
    "text_primary": (255, 255, 255),
    "text_secondary": (200, 200, 200),
    "text_tertiary": (150, 150, 150),
    "accent_glow": (255, 105, 180, 180),
}

# ================= UTILITIES =================

def trim_to_width(text, font, max_w):
    ellipsis = "…"
    if font.getlength(text) <= max_w:
        return text
    while font.getlength(text + ellipsis) > max_w:
        text = text[:-1]
    return text + ellipsis


def get_dominant_color(image):
    small = image.resize((50, 50)).convert("RGB")
    colors = small.getcolors(2500)
    if not colors:
        return (80, 120, 200)
    colors.sort(key=lambda x: x[0], reverse=True)
    r, g, b = colors[0][1]
    return min(255, int(r * 1.1)), min(255, int(g * 1.1)), min(255, int(b * 1.1))


def create_premium_glass_effect(size, blur_radius=15, transparency=120):
    glass = Image.new("RGBA", size, (255, 255, 255, transparency))
    return glass.filter(ImageFilter.GaussianBlur(blur_radius))


def add_corner_glow(position, size, color, corner_radius, intensity=25):
    w, h = size
    glow = Image.new("RGBA", (w + intensity * 2, h + intensity * 2), (0, 0, 0, 0))
    gdraw = ImageDraw.Draw(glow)
    gdraw.rounded_rectangle(
        (0, 0, glow.size[0], glow.size[1]),
        radius=corner_radius + 10,
        fill=color,
    )
    return glow.filter(ImageFilter.GaussianBlur(15))

# ================= MAIN =================

async def get_thumb(videoid: str) -> str:
    cache_path = os.path.join(CACHE_DIR, f"{videoid}_premium.png")
    if os.path.exists(cache_path):
        return cache_path

    # ---------- YouTube Fetch ----------
    try:
        results = VideosSearch(f"https://www.youtube.com/watch?v={videoid}", limit=1)
        data = (await results.next())["result"][0]

        title = re.sub(r"\W+", " ", data["title"]).title()
        artist = data["channel"]["name"]
        duration = data.get("duration") or "LIVE"
        thumbnail = data["thumbnails"][-1]["url"].split("?")[0]

    except Exception as e:
        print("YT ERROR:", e)
        return YOUTUBE_IMG_URL

    # ---------- Download Thumbnail ----------
    thumb_path = os.path.join(CACHE_DIR, f"thumb_{videoid}.jpg")
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(thumbnail) as resp:
                if resp.status != 200:
                    return YOUTUBE_IMG_URL
                async with aiofiles.open(thumb_path, "wb") as f:
                    await f.write(await resp.read())
    except Exception:
        return YOUTUBE_IMG_URL

    # ---------- Background ----------
    base = Image.open(thumb_path).convert("RGBA").resize(CANVAS_SIZE)
    bg = base.filter(ImageFilter.GaussianBlur(30))
    bg = ImageEnhance.Brightness(bg).enhance(0.5)
    bg = ImageEnhance.Contrast(bg).enhance(1.3)

    glow_rgb = get_dominant_color(base)

    dark_bg = Image.new("RGBA", CANVAS_SIZE, (20, 20, 30, 255))
    dark_bg = Image.alpha_composite(dark_bg, bg)

    # ---------- Glass Panel ----------
    glass = create_premium_glass_effect((PANEL_W, PANEL_H), 20, TRANSPARENCY)
    mask = Image.new("L", (PANEL_W, PANEL_H), 0)
    ImageDraw.Draw(mask).rounded_rectangle(
        (0, 0, PANEL_W, PANEL_H), CORNER_RADIUS, fill=255
    )
    dark_bg.paste(glass, (PANEL_X, PANEL_Y), mask)

    glow = add_corner_glow(
        (PANEL_X, PANEL_Y),
        (PANEL_W, PANEL_H),
        (*glow_rgb, 120),
        CORNER_RADIUS,
        30,
    )
    dark_bg.paste(glow, (PANEL_X - 25, PANEL_Y - 25), glow)

    draw = ImageDraw.Draw(dark_bg)

    # ---------- Fonts ----------
    try:
        title_font = ImageFont.truetype("ShrutixMusic/assets/font2.ttf", 52)
        artist_font = ImageFont.truetype("ShrutixMusic/assets/font.ttf", 32)
        small_font = ImageFont.truetype("ShrutixMusic/assets/font.ttf", 22)
    except:
        title_font = artist_font = small_font = ImageFont.load_default()

    # ---------- Thumbnail ----------
    thumb = Image.open(thumb_path).convert("RGBA").resize((THUMB_W, THUMB_H))
    tmask = Image.new("L", (THUMB_W, THUMB_H), 0)
    ImageDraw.Draw(tmask).rounded_rectangle((0, 0, THUMB_W, THUMB_H), 30, fill=255)
    dark_bg.paste(thumb, (THUMB_X, THUMB_Y), tmask)

    # ---------- Text ----------
    draw.text(
        (TEXT_X, TITLE_Y),
        trim_to_width(title, title_font, MAX_TITLE_WIDTH),
        font=title_font,
        fill=PREMIUM_COLORS["text_primary"],
    )
    draw.text(
        (TEXT_X, ARTIST_Y),
        trim_to_width(artist, artist_font, MAX_ARTIST_WIDTH),
        font=artist_font,
        fill=PREMIUM_COLORS["text_secondary"],
    )
    draw.text(
        (TEXT_X, DURATION_Y),
        f"Duration: {duration}",
        font=small_font,
        fill=PREMIUM_COLORS["text_tertiary"],
    )

    dark_bg.save(cache_path, quality=100, optimize=True)
    os.remove(thumb_path)
    return cache_path
    
