import os, io, random
import aiofiles, aiohttp
import re
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

from ShrutixMusic.logging import LOGGER
from ShrutixMusic.core.dir import CACHE_DIR
from unidecode import unidecode
from py_yt import VideosSearch

from ShrutixMusic import nand

log = LOGGER("Thumbnail")

# === Premium Layout & Style === #
CANVAS_SIZE = (1920, 1080)

PANEL_W, PANEL_H = 1500, 450
PANEL_X = (CANVAS_SIZE[0] - PANEL_W) // 2
PANEL_Y = (CANVAS_SIZE[1] - PANEL_H) // 2

THUMB_W, THUMB_H = 400, 400
THUMB_X = PANEL_X + 50
THUMB_Y = PANEL_Y + (PANEL_H - THUMB_H) // 2

TEXT_X = THUMB_X + THUMB_W + 50
TITLE_Y = THUMB_Y + 20
ARTIST_Y = TITLE_Y + 90
DURATION_Y = ARTIST_Y + 50
BAR_Y = DURATION_Y + 50

ICONS_W, ICONS_H = 350, 80
ICONS_X = TEXT_X
ICONS_Y = BAR_Y + 50

CORNER_RADIUS = 50
TRANSPARENCY = 90
MAX_TITLE_WIDTH = 700


# ---------- HELPERS ----------
def trim_to_width(text, font, max_w):
    ellipsis = "…"
    if font.getlength(text) <= max_w:
        return text
    for i in range(len(text), 0, -1):
        if font.getlength(text[:i] + ellipsis) <= max_w:
            return text[:i] + ellipsis
    return ellipsis


def get_dominant_color(img):
    img = img.resize((50, 50)).convert("RGB")
    colors = img.getcolors(2500)
    if not colors:
        return (80, 120, 200)
    r, g, b = max(colors, key=lambda x: x[0])[1]
    return (min(int(r * 1.1), 255), min(int(g * 1.1), 255), min(int(b * 1.1), 255))


def create_glass_panel(size, blur_radius=25, alpha=120):
    panel = Image.new("RGBA", size, (255, 255, 255, alpha))
    return panel.filter(ImageFilter.GaussianBlur(blur_radius))


def add_corner_glow(size):
    colors = random.sample([
        (255, 0, 0, 150),
        (0, 255, 0, 150),
        (0, 0, 255, 150),
        (255, 105, 180, 150),
        (255, 255, 0, 150),
        (0, 255, 255, 150),
        (180, 0, 255, 150),
    ], 4)

    glow = Image.new("RGBA", (size[0] + 100, size[1] + 100), (0, 0, 0, 0))
    for c in colors:
        layer = Image.new("RGBA", size, c)
        layer = layer.filter(ImageFilter.GaussianBlur(80))
        glow.paste(layer, (50, 50), layer)
    return glow


def add_radial_shine(size, intensity=80):
    shine = Image.new("RGBA", size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(shine)
    max_r = max(size) // 2
    for i in range(max_r):
        alpha = int(intensity * (1 - i / max_r))
        draw.ellipse(
            [size[0]//2-i, size[1]//2-i, size[0]//2+i, size[1]//2+i],
            fill=(255, 255, 255, alpha)
        )
    return shine


# ---------- MAIN ----------
async def get_thumb(song) -> str:
    cache_path = os.path.join(CACHE_DIR, f"{song.track_id}_premium.png")
    if os.path.exists(cache_path):
        return cache_path

    thumb_img = await fetch_image(song.thumbnail)
    if not thumb_img:
        log.warning("Thumbnail image not found")
        return ""

    # --- Background ---
    bg_img = thumb_img.resize(CANVAS_SIZE)
    bg = bg_img.filter(ImageFilter.GaussianBlur(30))
    bg = ImageEnhance.Brightness(bg).enhance(0.5)
    bg = ImageEnhance.Contrast(bg).enhance(1.2)

    # --- Glass Panel ---
    panel = create_glass_panel((PANEL_W, PANEL_H), alpha=TRANSPARENCY)
    mask = Image.new("L", (PANEL_W, PANEL_H), 0)
    ImageDraw.Draw(mask).rounded_rectangle(
        (0, 0, PANEL_W, PANEL_H), CORNER_RADIUS, fill=255
    )
    bg.paste(panel, (PANEL_X, PANEL_Y), mask)

    # --- Corner Glow ---
    glow = add_corner_glow((PANEL_W, PANEL_H))
    bg.paste(glow, (PANEL_X - 50, PANEL_Y - 50), glow)

    # --- Radial Shine ---
    bg = Image.alpha_composite(bg, add_radial_shine(CANVAS_SIZE))

    # --- Thumbnail + Glow ---
    dominant = get_dominant_color(thumb_img)
    thumb = thumb_img.resize((THUMB_W, THUMB_H))

    tmask = Image.new("L", (THUMB_W, THUMB_H), 0)
    ImageDraw.Draw(tmask).rounded_rectangle((0, 0, THUMB_W, THUMB_H), 40, fill=255)

    tglow = Image.new("RGBA", (THUMB_W + 50, THUMB_H + 50), (*dominant, 120))
    tglow = tglow.filter(ImageFilter.GaussianBlur(25))

    bg.paste(tglow, (THUMB_X - 25, THUMB_Y - 25), tglow)
    bg.paste(thumb, (THUMB_X, THUMB_Y), tmask)

    draw = ImageDraw.Draw(bg)

    # --- Fonts ---
    try:
        title_font = ImageFont.truetype("ShrutixMusic/assets/font2.ttf", 60)
        artist_font = ImageFont.truetype("ShrutixMusic/assets/font.ttf", 40)
        small_font = ImageFont.truetype("ShrutixMusic/assets/font.ttf", 32)
    except:
        title_font = artist_font = small_font = ImageFont.load_default()

    draw.text(
        (TEXT_X, TITLE_Y),
        trim_to_width(song.name, title_font, MAX_TITLE_WIDTH),
        font=title_font, fill=(0, 0, 0)
    )
    draw.text((TEXT_X, ARTIST_Y), song.artist or "Unknown", font=artist_font, fill=(0, 0, 0))
    draw.text(
        (TEXT_X, DURATION_Y),
        f"Duration: {song.duration or '0:00'}",
        font=small_font, fill=(0, 0, 0)
    )

    # --- Progress Bar ---
    bar_len = 600
    draw.rounded_rectangle(
        (TEXT_X, BAR_Y, TEXT_X + bar_len, BAR_Y + 8),
        5, fill=(60, 60, 70, 200)
    )
    draw.rounded_rectangle(
        (TEXT_X, BAR_Y, TEXT_X + 300, BAR_Y + 8),
        5, fill=dominant
    )

    # --- Play Icons (NOT MISSED ❤️) ---
    icons_path = "ShrutixMusic/assets/controls.png"
    if os.path.exists(icons_path):
        ic = Image.open(icons_path).convert("RGBA").resize((ICONS_W, ICONS_H), Image.LANCZOS)
        r, g, b, a = ic.split()
        glow_i = Image.new("RGBA", ic.size, (*dominant, 180))
        glow_i.putalpha(a)
        glow_i = glow_i.filter(ImageFilter.GaussianBlur(15))
        bg.paste(glow_i, (ICONS_X - 10, ICONS_Y - 10), glow_i)
        bg.paste(ic, (ICONS_X, ICONS_Y), ic)

    # --- Signature ---
    sig = "Dev: @SunsetOfMe"
    draw.text((60, CANVAS_SIZE[1] - 60), sig, font=small_font, fill="white")

    await aiofiles.os.makedirs(CACHE_DIR, exist_ok=True)
    bg.save(cache_path, quality=100, optimize=True)
    return cache_path


# ---------- IMAGE FETCH ----------
async def fetch_image(url: str):
    if not url:
        return None
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(url) as r:
                if r.status == 200:
                    data = await r.read()
                    return Image.open(io.BytesIO(data)).convert("RGBA")
    except Exception as e:
        log.error(f"Fetch image failed: {e}")
        return None
