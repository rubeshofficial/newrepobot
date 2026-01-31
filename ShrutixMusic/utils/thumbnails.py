import os
import re
import aiofiles
import aiohttp
import asyncio

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont
from py_yt import VideosSearch

from config import YOUTUBE_IMG_URL
from ShrutixMusic.core.dir import CACHE_DIR


# ───────────────── CONFIG ─────────────────
os.makedirs(CACHE_DIR, exist_ok=True)

CANVAS_SIZE = (1280, 720)

PANEL_W, PANEL_H = 1000, 420
PANEL_X = (CANVAS_SIZE[0] - PANEL_W) // 2
PANEL_Y = (CANVAS_SIZE[1] - PANEL_H) // 2

CORNER_RADIUS = 45

NEON_COLOR = (255, 0, 180)
NEON_WIDTH = 10

TEXT_COLOR_MAIN = (255, 255, 255)
TEXT_COLOR_SUB = (200, 200, 200)

MAX_TITLE_WIDTH = 800


# ───────────────── HELPERS ─────────────────
def trim_to_width(text, font, max_w):
    ellipsis = "…"
    if font.getlength(text) <= max_w:
        return text
    while font.getlength(text + ellipsis) > max_w:
        text = text[:-1]
    return text + ellipsis


def cinematic_vignette(img):
    w, h = img.size
    vignette = Image.new("L", (w, h), 0)
    draw = ImageDraw.Draw(vignette)
    for i in range(180):
        draw.rectangle([i, i, w - i, h - i], outline=i)
    vignette = vignette.filter(ImageFilter.GaussianBlur(70))
    img.putalpha(vignette)
    return img


def neon_frame(canvas, rect, radius):
    for blur in (35, 22, 12):
        glow = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
        gdraw = ImageDraw.Draw(glow)
        gdraw.rounded_rectangle(
            rect,
            radius=radius,
            outline=(*NEON_COLOR, 140),
            width=NEON_WIDTH,
        )
        glow = glow.filter(ImageFilter.GaussianBlur(blur))
        canvas.alpha_composite(glow)

    draw = ImageDraw.Draw(canvas)
    draw.rounded_rectangle(
        rect,
        radius=radius,
        outline=(*NEON_COLOR, 255),
        width=NEON_WIDTH,
    )


def glass_panel(size, blur=22, alpha=120):
    panel = Image.new("RGBA", size, (255, 255, 255, alpha))
    return panel.filter(ImageFilter.GaussianBlur(blur))


# ───────────────── MAIN ─────────────────
async def get_thumb(videoid: str) -> str:
    cache_path = os.path.join(CACHE_DIR, f"{videoid}_cinematic.png")
    if os.path.exists(cache_path):
        return cache_path

    # ───── FETCH YOUTUBE DATA ─────
    try:
        vs = VideosSearch(f"https://www.youtube.com/watch?v={videoid}", limit=1)
        data = (await vs.next())["result"][0]

        title = re.sub(r"\s+", " ", data["title"])
        channel = data["channel"]["name"]
        duration = data.get("duration") or "LIVE"
        thumb_url = data["thumbnails"][-1]["url"].split("?")[0]

    except Exception:
        return YOUTUBE_IMG_URL

    # ───── DOWNLOAD THUMB ─────
    thumb_path = os.path.join(CACHE_DIR, f"{videoid}.jpg")
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(thumb_url) as r:
                async with aiofiles.open(thumb_path, "wb") as f:
                    await f.write(await r.read())
    except Exception:
        return YOUTUBE_IMG_URL

    base = Image.open(thumb_path).convert("RGBA")

    # ───── BACKGROUND ─────
    bg = base.resize(CANVAS_SIZE).filter(ImageFilter.GaussianBlur(42))
    bg = ImageEnhance.Brightness(bg).enhance(0.45)
    bg = ImageEnhance.Contrast(bg).enhance(1.6)
    bg = cinematic_vignette(bg)

    canvas = Image.new("RGBA", CANVAS_SIZE, (10, 10, 15, 255))
    canvas.alpha_composite(bg)

    # ───── GLASS PANEL ─────
    panel = glass_panel((PANEL_W, PANEL_H))
    mask = Image.new("L", (PANEL_W, PANEL_H), 0)
    ImageDraw.Draw(mask).rounded_rectangle(
        (0, 0, PANEL_W, PANEL_H), CORNER_RADIUS, fill=255
    )
    canvas.paste(panel, (PANEL_X, PANEL_Y), mask)

    # ───── NEON FRAME ─────
    neon_frame(
        canvas,
        (
            PANEL_X - 18,
            PANEL_Y - 18,
            PANEL_X + PANEL_W + 18,
            PANEL_Y + PANEL_H + 18,
        ),
        CORNER_RADIUS + 8,
    )

    draw = ImageDraw.Draw(canvas)

    # ───── FONTS ─────
    try:
        title_font = ImageFont.truetype("ShrutixMusic/assets/font2.ttf", 56)
        sub_font = ImageFont.truetype("ShrutixMusic/assets/font.ttf", 28)
    except:
        title_font = sub_font = ImageFont.load_default()

    # ───── CENTER IMAGE ─────
    img = base.resize((PANEL_W - 80, PANEL_H - 160))
    img_x = PANEL_X + 40
    img_y = PANEL_Y + 40

    imask = Image.new("L", img.size, 0)
    ImageDraw.Draw(imask).rounded_rectangle(
        (0, 0, img.size[0], img.size[1]), 30, fill=255
    )
    canvas.paste(img, (img_x, img_y), imask)

    # ───── TITLE TEXT ─────
    title_text = trim_to_width(title, title_font, MAX_TITLE_WIDTH)
    tx = CANVAS_SIZE[0] // 2
    ty = PANEL_Y + PANEL_H - 85

    shadow = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    sdraw = ImageDraw.Draw(shadow)
    sdraw.text((tx + 2, ty + 2), title_text, font=title_font, fill=(0, 0, 0, 180), anchor="mm")
    shadow = shadow.filter(ImageFilter.GaussianBlur(4))
    canvas.alpha_composite(shadow)

    draw.text(
        (tx, ty),
        title_text,
        font=title_font,
        fill=TEXT_COLOR_MAIN,
        anchor="mm",
    )

    # ───── SUB INFO ─────
    info = f"YouTube • {duration} • {channel}"
    draw.text(
        (tx, ty + 40),
        info,
        font=sub_font,
        fill=TEXT_COLOR_SUB,
        anchor="mm",
    )

    # ───── SIGNATURE ─────
    draw.text(
        (CANVAS_SIZE[0] - 15, 15),
        "Dev : @JinWoonHwi",
        font=sub_font,
        fill=(255, 200, 255),
        anchor="ra",
    )

    canvas.save(cache_path, quality=100, optimize=True)

    try:
        os.remove(thumb_path)
    except:
        pass

    return cache_path
