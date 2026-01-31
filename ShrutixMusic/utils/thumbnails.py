import os, io, random
import aiofiles, aiohttp
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

from ShrutixMusic.logging import LOGGER
from ShrutixMusic.core.dir import CACHE_DIR

log = LOGGER("Thumbnail")

# ================= LAYOUT =================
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


# ================= HELPERS =================
def safe_text(text):
    if not text:
        return "Unknown"
    return str(text)


def text_width(font, text):
    text = safe_text(text)
    bbox = font.getbbox(text)
    return bbox[2] - bbox[0]


def trim_to_width(text, font, max_w):
    text = safe_text(text)
    ellipsis = "…"
    if text_width(font, text) <= max_w:
        return text
    for i in range(len(text), 0, -1):
        t = text[:i] + ellipsis
        if text_width(font, t) <= max_w:
            return t
    return ellipsis


def get_dominant_color(img):
    img = img.resize((50, 50)).convert("RGB")
    colors = img.getcolors(2500)
    if not colors:
        return (120, 120, 200)
    r, g, b = max(colors, key=lambda x: x[0])[1]
    return min(r + 20, 255), min(g + 20, 255), min(b + 20, 255)


def create_glass_panel(size, alpha):
    panel = Image.new("RGBA", size, (255, 255, 255, alpha))
    return panel.filter(ImageFilter.GaussianBlur(25))


def add_corner_glow(size):
    colors = random.sample([
        (255, 0, 0, 140),
        (255, 105, 180, 140),
        (0, 255, 255, 140),
        (180, 0, 255, 140),
    ], 4)

    glow = Image.new("RGBA", (size[0] + 100, size[1] + 100), (0, 0, 0, 0))
    for c in colors:
        layer = Image.new("RGBA", size, c)
        layer = layer.filter(ImageFilter.GaussianBlur(80))
        glow.paste(layer, (50, 50), layer)
    return glow


def add_radial_shine(size):
    shine = Image.new("RGBA", size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(shine)
    r = max(size) // 2
    for i in range(r):
        a = int(60 * (1 - i / r))
        draw.ellipse(
            [size[0]//2-i, size[1]//2-i, size[0]//2+i, size[1]//2+i],
            fill=(255, 255, 255, a)
        )
    return shine


# ================= MAIN =================
async def get_thumb(song) -> str:
    try:
        track_id = getattr(song, "track_id", None) or getattr(song, "id", None) or random.randint(10000, 99999)
        cache_path = os.path.join(CACHE_DIR, f"{track_id}.png")

        if os.path.exists(cache_path):
            return cache_path

        thumb_img = await fetch_image(getattr(song, "thumbnail", None))
        if not thumb_img:
            return ""

        thumb_img = thumb_img.convert("RGBA")

        # ---- Background
        bg = thumb_img.resize((960, 540))
        bg = bg.filter(ImageFilter.GaussianBlur(25))
        bg = bg.resize(CANVAS_SIZE, Image.LANCZOS).convert("RGBA")
        bg = ImageEnhance.Brightness(bg).enhance(0.55)
        bg = ImageEnhance.Contrast(bg).enhance(1.2)

        # ---- Glass Panel
        panel = create_glass_panel((PANEL_W, PANEL_H), TRANSPARENCY)
        mask = Image.new("L", (PANEL_W, PANEL_H), 0)
        ImageDraw.Draw(mask).rounded_rectangle((0, 0, PANEL_W, PANEL_H), CORNER_RADIUS, fill=255)
        bg.paste(panel, (PANEL_X, PANEL_Y), mask)

        # ---- Effects (SAFE)
        corner_glow = add_corner_glow((PANEL_W, PANEL_H))
        bg.paste(corner_glow, (PANEL_X - 50, PANEL_Y - 50), corner_glow)
        bg = Image.alpha_composite(bg, add_radial_shine(CANVAS_SIZE))

        # ---- Thumbnail
        dominant = get_dominant_color(thumb_img)
        thumb = thumb_img.resize((THUMB_W, THUMB_H))
        tmask = Image.new("L", (THUMB_W, THUMB_H), 0)
        ImageDraw.Draw(tmask).rounded_rectangle((0, 0, THUMB_W, THUMB_H), 40, fill=255)

        glow = Image.new("RGBA", (THUMB_W + 40, THUMB_H + 40), (*dominant, 120))
        glow = glow.filter(ImageFilter.GaussianBlur(25))
        bg.paste(glow, (THUMB_X - 20, THUMB_Y - 20), glow)
        bg.paste(thumb, (THUMB_X, THUMB_Y), tmask)

        draw = ImageDraw.Draw(bg)

        # ---- Fonts
        try:
            title_font = ImageFont.truetype("ShrutixMusic/assets/font2.ttf", 60)
            artist_font = ImageFont.truetype("ShrutixMusic/assets/font.ttf", 40)
            small_font = ImageFont.truetype("ShrutixMusic/assets/font.ttf", 32)
        except:
            title_font = artist_font = small_font = ImageFont.load_default()

        title = trim_to_width(getattr(song, "name", None), title_font, MAX_TITLE_WIDTH)
        artist = safe_text(getattr(song, "artist", None))
        duration = safe_text(getattr(song, "duration", None))

        draw.text((TEXT_X, TITLE_Y), title, font=title_font, fill=(0, 0, 0))
        draw.text((TEXT_X, ARTIST_Y), artist, font=artist_font, fill=(0, 0, 0))
        draw.text((TEXT_X, DURATION_Y), f"Duration: {duration}", font=small_font, fill=(0, 0, 0))

        # ---- Progress Bar
        draw.rounded_rectangle((TEXT_X, BAR_Y, TEXT_X + 600, BAR_Y + 8), 5, fill=(60, 60, 70, 200))
        draw.rounded_rectangle((TEXT_X, BAR_Y, TEXT_X + 300, BAR_Y + 8), 5, fill=dominant)

        # ---- Icons
        icons = "ShrutixMusic/assets/controls.png"
        if os.path.exists(icons):
            ic = Image.open(icons).convert("RGBA").resize((ICONS_W, ICONS_H), Image.LANCZOS)
            bg.paste(ic, (ICONS_X, ICONS_Y), ic)

        # ---- Signature
        draw.text((60, CANVAS_SIZE[1] - 60), "Dev: @SunsetOfMe", font=small_font, fill="white")

        await aiofiles.os.makedirs(CACHE_DIR, exist_ok=True)
        bg.save(cache_path, "PNG", optimize=True)
        return cache_path

    except Exception as e:
        log.error(f"Thumbnail error: {e}")
        return ""


# ================= FETCH IMAGE =================
async def fetch_image(url):
    if not url:
        return None
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(url) as r:
                if r.status == 200:
                    return Image.open(io.BytesIO(await r.read()))
    except Exception as e:
        log.error(f"Fetch image failed: {e}")
    return None
