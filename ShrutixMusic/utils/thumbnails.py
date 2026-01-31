import os
import re
import aiofiles
import aiohttp
import asyncio

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont
from py_yt import VideosSearch

from config import YOUTUBE_IMG_URL
from ShrutixMusic.core.dir import CACHE_DIR

# ================= SAFETY =================
os.makedirs(CACHE_DIR, exist_ok=True)

# ================= LAYOUT =================
CANVAS_SIZE = (1280, 720)

PANEL_W, PANEL_H = 1000, 320
PANEL_X = (CANVAS_SIZE[0] - PANEL_W) // 2
PANEL_Y = (CANVAS_SIZE[1] - PANEL_H) // 2

THUMB_W, THUMB_H = 280, 280
THUMB_X = PANEL_X + 40
THUMB_Y = PANEL_Y + (PANEL_H - THUMB_H) // 2

TEXT_X = THUMB_X + THUMB_W + 40
TITLE_Y = THUMB_Y + 20
ARTIST_Y = TITLE_Y + 65
DURATION_Y = ARTIST_Y + 42
BAR_Y = DURATION_Y + 38

ICONS_W, ICONS_H = 280, 60
ICONS_X = TEXT_X
ICONS_Y = BAR_Y + 30

CORNER_RADIUS = 40
TRANSPARENCY = 90

MAX_TITLE_WIDTH = 580
MAX_ARTIST_WIDTH = 580

PREMIUM_COLORS = {
    "title_black": (0, 0, 0),
    "text_secondary": (50, 50, 50),
    "accent_glow": (255, 105, 180, 180),
}

# ================= HELPERS =================

def trim_to_width(text, font, max_w):
    ellipsis = "…"
    if font.getlength(text) <= max_w:
        return text
    while font.getlength(text + ellipsis) > max_w:
        text = text[:-1]
    return text + ellipsis


def get_dominant_color(img):
    img = img.resize((40, 40)).convert("RGB")
    colors = img.getcolors(1600)
    if not colors:
        return (120, 90, 200)
    colors.sort(key=lambda x: x[0], reverse=True)
    r, g, b = colors[0][1]
    return (
        min(255, int(r * 1.15)),
        min(255, int(g * 1.15)),
        min(255, int(b * 1.15)),
    )


def glass_panel(size, blur=18, alpha=120):
    glass = Image.new("RGBA", size, (255, 255, 255, alpha))
    return glass.filter(ImageFilter.GaussianBlur(blur))


def gradient_overlay(size, color):
    overlay = Image.new("RGBA", size)
    draw = ImageDraw.Draw(overlay)
    for y in range(size[1]):
        a = int(80 * (y / size[1]))
        draw.line([(0, y), (size[0], y)], fill=(*color, a))
    return overlay

# ================= MAIN =================

async def get_thumb(videoid: str) -> str:
    cache_path = os.path.join(CACHE_DIR, f"{videoid}_premium.png")
    if os.path.exists(cache_path):
        return cache_path

    # ---------- YT FETCH ----------
    try:
        vs = VideosSearch(f"https://www.youtube.com/watch?v={videoid}", limit=1)
        data = (await vs.next())["result"][0]

        title = re.sub(r"\W+", " ", data["title"]).title()
        artist = data["channel"]["name"]
        duration = data.get("duration") or "LIVE"
        thumbnail = data["thumbnails"][-1]["url"].split("?")[0]

    except Exception:
        return YOUTUBE_IMG_URL

    # ---------- FAST DOWNLOAD ----------
    thumb_path = os.path.join(CACHE_DIR, f"thumb_{videoid}.jpg")
    timeout = aiohttp.ClientTimeout(total=8)

    try:
        async with aiohttp.ClientSession(timeout=timeout) as session:
            async with session.get(thumbnail) as resp:
                if resp.status != 200:
                    return YOUTUBE_IMG_URL
                async with aiofiles.open(thumb_path, "wb") as f:
                    await f.write(await resp.read())
    except Exception:
        return YOUTUBE_IMG_URL

    # ---------- BACKGROUND ----------
    base = Image.open(thumb_path).convert("RGBA")
    bg = base.resize(CANVAS_SIZE).filter(ImageFilter.GaussianBlur(32))
    bg = ImageEnhance.Brightness(bg).enhance(0.55)
    bg = ImageEnhance.Contrast(bg).enhance(1.4)

    dom_color = get_dominant_color(base)
    bg = Image.alpha_composite(bg, gradient_overlay(CANVAS_SIZE, dom_color))

    canvas = Image.new("RGBA", CANVAS_SIZE, (15, 15, 20, 255))
    canvas = Image.alpha_composite(canvas, bg)

    # ---------- GLASS PANEL ----------
    panel = glass_panel((PANEL_W, PANEL_H), 20, TRANSPARENCY)
    mask = Image.new("L", (PANEL_W, PANEL_H), 0)
    ImageDraw.Draw(mask).rounded_rectangle(
        (0, 0, PANEL_W, PANEL_H), CORNER_RADIUS, fill=255
    )
    canvas.paste(panel, (PANEL_X, PANEL_Y), mask)

    draw = ImageDraw.Draw(canvas)

    # ---------- FONTS ----------
    try:
        title_font = ImageFont.truetype("ShrutixMusic/assets/font2.ttf", 52)
        artist_font = ImageFont.truetype("ShrutixMusic/assets/font.ttf", 32)
        small_font = ImageFont.truetype("ShrutixMusic/assets/font.ttf", 22)
    except:
        title_font = artist_font = small_font = ImageFont.load_default()

    # ---------- THUMB ----------
    thumb = base.resize((THUMB_W, THUMB_H), Image.LANCZOS)
    tmask = Image.new("L", (THUMB_W, THUMB_H), 0)
    ImageDraw.Draw(tmask).rounded_rectangle((0, 0, THUMB_W, THUMB_H), 30, fill=255)
    canvas.paste(thumb, (THUMB_X, THUMB_Y), tmask)

    # ---------- TEXT ----------
    draw.text(
        (TEXT_X, TITLE_Y),
        trim_to_width(title, title_font, MAX_TITLE_WIDTH),
        font=title_font,
        fill=PREMIUM_COLORS["title_black"],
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
        fill=PREMIUM_COLORS["title_black"],
    )

    # ---------- PLAY ICONS ----------
    icons_path = "ShrutixMusic/assets/play_icons.png"
    if os.path.isfile(icons_path):
        try:
            ic = Image.open(icons_path).convert("RGBA").resize((ICONS_W, ICONS_H))
            r, g, b, a = ic.split()

            glow = Image.new("RGBA", ic.size, PREMIUM_COLORS["accent_glow"])
            glow.putalpha(a)
            glow = glow.filter(ImageFilter.GaussianBlur(10))
            canvas.paste(glow, (ICONS_X - 8, ICONS_Y - 8), glow)

            white = Image.new("RGBA", ic.size, (255, 255, 255, 255))
            white.putalpha(a)
            canvas.paste(white, (ICONS_X, ICONS_Y), white)

            canvas.paste(ic, (ICONS_X, ICONS_Y), ic)
        except:
            pass

    # ---------- SIGNATURE ----------
    sig_bg = Image.new("RGBA", (220, 35), (0, 0, 0, 120))
    sig_bg = sig_bg.filter(ImageFilter.GaussianBlur(6))
    canvas.paste(sig_bg, (35, CANVAS_SIZE[1] - 50), sig_bg)

    draw.text(
        (50, CANVAS_SIZE[1] - 45),
        "Dev: @JinWoonHwi",
        font=small_font,
        fill=(255, 255, 255),
    )

    # ---------- SAVE ----------
    canvas.save(cache_path, quality=100, optimize=True)
    try:
        os.remove(thumb_path)
    except:
        pass

    return cache_path
