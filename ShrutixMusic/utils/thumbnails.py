import os
import re
import io
import random
import aiofiles
import aiohttp
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont
from unidecode import unidecode
from py_yt import VideosSearch

from ShrutixMusic import nand
from config import YOUTUBE_IMG_URL
from ShrutixMusic.core.dir import CACHE_DIR   # ✅ TgMusic → ShrutixMusic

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

# ================= HELPERS ================= #
def trim_to_width(text, font, max_w):
    ellipsis = "…"
    try:
        if font.getlength(text) <= max_w:
            return text
        for i in range(len(text) - 1, 0, -1):
            if font.getlength(text[:i] + ellipsis) <= max_w:
                return text[:i] + ellipsis
    except:
        pass
    return ellipsis

def get_dominant_color(image):
    img = image.resize((50, 50)).convert("RGB")
    colors = img.getcolors(2500)
    if not colors:
        return (255, 105, 180)
    colors.sort(key=lambda x: x[0], reverse=True)
    r, g, b = colors[0][1]
    return (min(int(r*1.1),255), min(int(g*1.1),255), min(int(b*1.1),255))

def create_glass_panel(size, blur_radius=25, alpha=120):
    panel = Image.new("RGBA", size, (255, 255, 255, alpha))
    return panel.filter(ImageFilter.GaussianBlur(blur_radius))

def add_corner_glow(size):
    colors = [
        (255,0,0,150),(0,255,0,150),(0,0,255,150),
        (255,105,180,150),(255,255,0,150),
        (0,255,255,150),(180,0,255,150)
    ]
    glow = Image.new("RGBA", (size[0]+100, size[1]+100), (0,0,0,0))
    for c in random.sample(colors, 4):
        layer = Image.new("RGBA", size, c)
        layer = layer.filter(ImageFilter.GaussianBlur(80))
        glow.paste(layer, (50,50), layer)
    return glow

def add_radial_shine(size, intensity=80):
    shine = Image.new("RGBA", size, (0,0,0,0))
    draw = ImageDraw.Draw(shine)
    max_r = max(size)//2
    for i in range(max_r):
        alpha = int(intensity * (1 - i/max_r))
        draw.ellipse(
            [size[0]//2-i, size[1]//2-i, size[0]//2+i, size[1]//2+i],
            fill=(255,255,255,alpha)
        )
    return shine

# ================= MAIN ================= #
async def get_thumb(videoid: str) -> str:
    cache_path = os.path.join(CACHE_DIR, f"{videoid}_premium.png")
    if os.path.exists(cache_path):
        return cache_path

    try:
        yt = VideosSearch(f"https://www.youtube.com/watch?v={videoid}", limit=1)
        data = (await yt.next())["result"][0]

        title = re.sub(r"\W+", " ", data.get("title","Unknown")).title()
        duration = data.get("duration","0:00")
        channel = data.get("channel",{}).get("name","Unknown Channel")
        thumb_url = data["thumbnails"][0]["url"].split("?")[0]

        async with aiohttp.ClientSession() as session:
            async with session.get(thumb_url) as r:
                if r.status != 200:
                    return YOUTUBE_IMG_URL
                raw = await r.read()

        img = Image.open(io.BytesIO(raw)).convert("RGBA")

        # --- Background ---
        img = img.resize(CANVAS_SIZE)
        bg = img.filter(ImageFilter.GaussianBlur(30))
        bg = ImageEnhance.Brightness(bg).enhance(0.5)
        bg = ImageEnhance.Contrast(bg).enhance(1.2)

        # --- Glass Panel ---
        panel = create_glass_panel((PANEL_W, PANEL_H), alpha=TRANSPARENCY)
        mask = Image.new("L", (PANEL_W, PANEL_H), 0)
        ImageDraw.Draw(mask).rounded_rectangle(
            (0,0,PANEL_W,PANEL_H), CORNER_RADIUS, fill=255
        )
        bg.paste(panel, (PANEL_X, PANEL_Y), mask)

        # --- Corner Glow ---
        glow = add_corner_glow((PANEL_W, PANEL_H))
        bg.paste(glow, (PANEL_X-50, PANEL_Y-50), glow)

        # --- Radial Shine ---
        bg = Image.alpha_composite(bg, add_radial_shine(CANVAS_SIZE))

        # --- Thumbnail + Glow ---
        dominant = get_dominant_color(img)
        thumb = img.resize((THUMB_W, THUMB_H))
        tmask = Image.new("L", (THUMB_W, THUMB_H), 0)
        ImageDraw.Draw(tmask).rounded_rectangle((0,0,THUMB_W,THUMB_H),40,fill=255)
        tglow = Image.new("RGBA", (THUMB_W+50, THUMB_H+50), (*dominant,120))
        tglow = tglow.filter(ImageFilter.GaussianBlur(25))
        bg.paste(tglow,(THUMB_X-25,THUMB_Y-25),tglow)
        bg.paste(thumb,(THUMB_X,THUMB_Y),tmask)

        draw = ImageDraw.Draw(bg)

        # --- Fonts ---
        try:
            title_f = ImageFont.truetype("ShrutixMusic/assets/font2.ttf",60)
            artist_f = ImageFont.truetype("ShrutixMusic/assets/font.ttf",40)
            small_f = ImageFont.truetype("ShrutixMusic/assets/font.ttf",32)
        except:
            title_f = artist_f = small_f = ImageFont.load_default()

        # --- Text ---
        draw.text((TEXT_X,TITLE_Y),
            trim_to_width(unidecode(title), title_f, MAX_TITLE_WIDTH),
            font=title_f, fill=(0,0,0))
        draw.text((TEXT_X,ARTIST_Y), channel, font=artist_f, fill=(0,0,0))
        draw.text((TEXT_X,DURATION_Y), f"Duration: {duration}", font=small_f, fill=(0,0,0))

        # --- Progress Bar ---
        bar_len = 600
        draw.rounded_rectangle(
            (TEXT_X,BAR_Y,TEXT_X+bar_len,BAR_Y+8),5,fill=(60,60,70,200))
        draw.rounded_rectangle(
            (TEXT_X,BAR_Y,TEXT_X+300,BAR_Y+8),5,fill=dominant)
        draw.text((TEXT_X,BAR_Y+15),"0:00",font=small_f,fill=(0,0,0))
        draw.text((TEXT_X+bar_len-80,BAR_Y+15),duration,font=small_f,fill=(0,0,0))

        # --- Play Icon ---
        icons = "ShrutixMusic/assets/controls.png"
        if os.path.exists(icons):
            ic = Image.open(icons).convert("RGBA").resize((ICONS_W,ICONS_H))
            r,g,b,a = ic.split()
            glow_i = Image.new("RGBA", ic.size, (*dominant,180))
            glow_i.putalpha(a)
            glow_i = glow_i.filter(ImageFilter.GaussianBlur(15))
            bg.paste(glow_i,(ICONS_X-10,ICONS_Y-10),glow_i)
            bg.paste(ic,(ICONS_X,ICONS_Y),ic)

        # --- Signature ---
        sig = f"♫ {nand.name}"
        draw.text((50,CANVAS_SIZE[1]-60),sig,font=small_f,fill="white")

        await aiofiles.os.makedirs(CACHE_DIR, exist_ok=True)
        bg.save(cache_path, quality=100, optimize=True)
        return cache_path

    except Exception as e:
        print("Thumbnail Error:", e)
        return YOUTUBE_IMG_URL
