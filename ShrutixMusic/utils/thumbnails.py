import os
import re
import aiofiles
import aiohttp

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont
from py_yt import VideosSearch

from config import YOUTUBE_IMG_URL
from ShrutixMusic.core.dir import CACHE_DIR

# ───────────── BASIC CONFIG ─────────────
os.makedirs(CACHE_DIR, exist_ok=True)

CANVAS_SIZE = (1280, 720)

PANEL_W, PANEL_H = 1080, 460
PANEL_X = (CANVAS_SIZE[0] - PANEL_W) // 2
PANEL_Y = (CANVAS_SIZE[1] - PANEL_H) // 2

CORNER_RADIUS = 50

MAX_TITLE_WIDTH = 900

TEXT_MAIN = (0, 0, 0)        # BLACK text (important)
TEXT_SUB = (40, 40, 40)

# ───────────── HELPERS ─────────────
def trim_to_width(text, font, max_w):
    if font.getlength(text) <= max_w:
        return text
    while font.getlength(text + "…") > max_w:
        text = text[:-1]
    return text + "…"


def get_theme_color(img):
    img = img.resize((60, 60)).convert("RGB")
    colors = img.getcolors(3600)
    colors.sort(key=lambda x: x[0], reverse=True)
    r, g, b = colors[0][1]
    return (
        min(255, int(r * 1.15)),
        min(255, int(g * 1.15)),
        min(255, int(b * 1.15)),
    )


def glass_panel(size, alpha=160):
    panel = Image.new("RGBA", size, (255, 255, 255, alpha))
    return panel.filter(ImageFilter.GaussianBlur(18))


def neon_border(canvas, rect, radius, color):
    for blur in (45, 25, 12):
        glow = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
        gdraw = ImageDraw.Draw(glow)
        gdraw.rounded_rectangle(
            rect,
            radius=radius,
            outline=(*color, 150),
            width=10,
        )
        glow = glow.filter(ImageFilter.GaussianBlur(blur))
        canvas.alpha_composite(glow)

    draw = ImageDraw.Draw(canvas)
    draw.rounded_rectangle(
        rect,
        radius=radius,
        outline=(*color, 255),
        width=8,
    )

# ───────────── MAIN ─────────────
async def get_thumb(videoid: str) -> str:
    out = os.path.join(CACHE_DIR, f"{videoid}_premium.png")
    if os.path.exists(out):
        return out

    # ───── YT DATA ─────
    try:
        vs = VideosSearch(f"https://www.youtube.com/watch?v={videoid}", limit=1)
        data = (await vs.next())["result"][0]

        title = re.sub(r"\s+", " ", data["title"])
        channel = data["channel"]["name"]
        duration = data.get("duration") or "LIVE"
        thumb_url = data["thumbnails"][-1]["url"].split("?")[0]
    except:
        return YOUTUBE_IMG_URL

    # ───── DOWNLOAD ─────
    thumb_path = os.path.join(CACHE_DIR, f"{videoid}.jpg")
    try:
        async with aiohttp.ClientSession() as s:
            async with s.get(thumb_url) as r:
                async with aiofiles.open(thumb_path, "wb") as f:
                    await f.write(await r.read())
    except:
        return YOUTUBE_IMG_URL

    base = Image.open(thumb_path).convert("RGBA")

    # ───── BACKGROUND (ZOOMED) ─────
    bg = base.resize(CANVAS_SIZE)
    bg = bg.filter(ImageFilter.GaussianBlur(38))
    bg = ImageEnhance.Brightness(bg).enhance(0.55)
    bg = ImageEnhance.Contrast(bg).enhance(1.4)

    theme = get_theme_color(base)

    canvas = Image.new("RGBA", CANVAS_SIZE, (10, 10, 10, 255))
    canvas.alpha_composite(bg)

    # ───── GLASS PANEL ─────
    panel = glass_panel((PANEL_W, PANEL_H))
    mask = Image.new("L", (PANEL_W, PANEL_H), 0)
    ImageDraw.Draw(mask).rounded_rectangle(
        (0, 0, PANEL_W, PANEL_H), CORNER_RADIUS, fill=255
    )
    canvas.paste(panel, (PANEL_X, PANEL_Y), mask)

    # ───── NEON FRAME (AUTO COLOR) ─────
    neon_border(
        canvas,
        (
            PANEL_X - 16,
            PANEL_Y - 16,
            PANEL_X + PANEL_W + 16,
            PANEL_Y + PANEL_H + 16,
        ),
        CORNER_RADIUS + 8,
        theme,
    )

    draw = ImageDraw.Draw(canvas)

    # ───── FONTS ─────
    try:
        title_font = ImageFont.truetype("ShrutixMusic/assets/font2.ttf", 58)
        sub_font = ImageFont.truetype("ShrutixMusic/assets/font.ttf", 30)
    except:
        title_font = sub_font = ImageFont.load_default()

    # ───── CENTER IMAGE (ZOOM CROP) ─────
    zoom = base.resize((PANEL_W - 100, PANEL_H - 160), Image.LANCZOS)
    ix = PANEL_X + 50
    iy = PANEL_Y + 40

    imask = Image.new("L", zoom.size, 0)
    ImageDraw.Draw(imask).rounded_rectangle(
        (0, 0, zoom.size[0], zoom.size[1]), 35, fill=255
    )
    canvas.paste(zoom, (ix, iy), imask)

    # ───── TITLE (BLACK) ─────
    title = trim_to_width(title, title_font, MAX_TITLE_WIDTH)
    tx = CANVAS_SIZE[0] // 2
    ty = PANEL_Y + PANEL_H - 75

    draw.text(
        (tx, ty),
        title,
        font=title_font,
        fill=TEXT_MAIN,
        anchor="mm",
    )

    # ───── SUB INFO ─────
    info = f"YouTube • {duration} • {channel}"
    draw.text(
        (tx, ty + 42),
        info,
        font=sub_font,
        fill=TEXT_SUB,
        anchor="mm",
    )

    # ───── SIGNATURE ─────
    draw.text(
        (CANVAS_SIZE[0] - 20, 18),
        "Dev : @JinWoonHwi",
        font=sub_font,
        fill=theme,
        anchor="ra",
    )

    canvas.save(out, quality=100, optimize=True)

    try:
        os.remove(thumb_path)
    except:
        pass

    return out
