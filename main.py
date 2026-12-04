#!/usr/bin/env python3
"""Sum up Friday 4 December 2026's world news in one image.

Draws a newspaper-style front page with Pillow and writes it to
/output/entry.png. The program is deterministic: no network, no
randomness, no clock. It only reads the fonts shipped beside it.
"""

import base64
import os

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))


def _ensure_fonts():
    """Decode the bundled base64 fonts the first time the program runs.

    The repository ships the fonts as .b64 text so the program is
    self-contained on a machine without them. If decoding fails (a
    read-only checkout, for instance) the font loader below falls back
    to system paths and then to Pillow's built-in font.
    """
    for name in ("DejaVuSans.ttf", "DejaVuSans-Bold.ttf",
                 "DejaVuSerif-Bold.ttf"):
        ttf = os.path.join(HERE, "fonts", name)
        b64 = ttf + ".b64"
        if not os.path.exists(ttf) and os.path.exists(b64):
            try:
                with open(b64, "rb") as src:
                    data = base64.b64decode(src.read())
                with open(ttf, "wb") as dst:
                    dst.write(data)
            except OSError:
                pass


_ensure_fonts()

W, H = 1600, 2000
MARGIN = 64

PAPER = (247, 243, 234)      # warm newsprint
PANEL = (255, 255, 255)      # white story cards
INK = (20, 33, 61)           # deep navy
RED = (193, 39, 45)          # headline red
GOLD = (198, 142, 38)        # accent gold
TEAL = (31, 122, 110)        # accent teal
GREY = (92, 96, 110)         # secondary text
LINE = (205, 198, 182)       # hairline rules
NAVY_BG = (24, 40, 72)       # dark art panels


def font(name, size):
    """Load a bundled font, falling back to system paths, then default."""
    for path in (
        os.path.join(HERE, "fonts", name),
        os.path.join("/usr/share/fonts/truetype/dejavu", name),
        os.path.join("/usr/share/fonts/truetype/liberation", name),
    ):
        if os.path.exists(path):
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


F_SERIF = "DejaVuSerif-Bold.ttf"
F_SANS_B = "DejaVuSans-Bold.ttf"
F_SANS = "DejaVuSans.ttf"

def fit_font(name, text, size, max_w):
    """Largest size at or below `size` that fits `text` in `max_w`."""
    while size > 20:
        fnt = font(name, size)
        if ImageDraw.Draw(Image.new("RGB", (8, 8))).textlength(text, font=fnt) <= max_w:
            return fnt
        size -= 4
    return font(name, 20)


f_masthead = None  # fitted per text in build()
f_kicker = font(F_SANS_B, 30)
f_hero_head = font(F_SERIF, 62)
f_hero_body = font(F_SANS, 31)
f_head = font(F_SERIF, 44)
f_body = font(F_SANS, 29)
f_small_head = font(F_SERIF, 36)
f_small_body = font(F_SANS, 26)
f_ticker = font(F_SANS, 27)
f_footer = font(F_SANS_B, 26)


def wrap(draw, text, fnt, max_w):
    """Greedy word wrap measured with the real font."""
    lines, cur = [], ""
    for word in text.split():
        trial = (cur + " " + word).strip()
        if draw.textlength(trial, font=fnt) <= max_w:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def text_block(draw, x, y, lines, fnt, fill, leading):
    """Draw lines, return the y just below the last one."""
    for line in lines:
        draw.text((x, y), line, font=fnt, fill=fill)
        y += leading
    return y


def panel(draw, box, fill=PANEL, outline=LINE, width=2, radius=18):
    draw.rounded_rectangle(box, radius=radius, fill=fill,
                           outline=outline, width=width)


def draw_chip(draw, x, y, w, h):
    """A stylised AI chip on a dark panel."""
    draw.rounded_rectangle([x, y, x + w, y + h], radius=22, fill=NAVY_BG)
    # circuit traces
    for i in range(5):
        yy = y + 36 + i * 34
        draw.line([(x + 26, yy), (x + w - 26, yy)], fill=(52, 74, 116), width=3)
    cx, cy = x + w // 2, y + h // 2
    chip = 190
    # pins
    for i in range(4):
        px = cx - 66 + i * 44
        draw.rectangle([px, cy - chip // 2 - 26, px + 16, cy - chip // 2 - 6],
                       fill=GOLD)
        draw.rectangle([px, cy + chip // 2 + 6, px + 16, cy + chip // 2 + 26],
                       fill=GOLD)
        py = cy - 66 + i * 44
        draw.rectangle([cx - chip // 2 - 26, py, cx - chip // 2 - 6, py + 16],
                       fill=GOLD)
        draw.rectangle([cx + chip // 2 + 6, py, cx + chip // 2 + 26, py + 16],
                       fill=GOLD)
    draw.rounded_rectangle([cx - chip // 2, cy - chip // 2,
                            cx + chip // 2, cy + chip // 2],
                           radius=14, fill=(36, 56, 96),
                           outline=GOLD, width=5)
    draw.text((cx, cy - 8), "AI", font=font(F_SANS_B, 72),
              fill=(255, 255, 255), anchor="mm")
    draw.text((cx, cy + 52), "CHIP", font=font(F_SANS_B, 26),
              fill=GOLD, anchor="mm")


def draw_burst(draw, x, y, w, h):
    """Explosion burst for the Ukraine panel."""
    draw.rounded_rectangle([x, y, x + w, y + h], radius=22, fill=(46, 30, 30))
    cx, cy = x + w // 2, y + h // 2
    for r, col in ((68, (193, 39, 45)), (48, (226, 110, 44)), (30, (245, 196, 66))):
        pts = []
        import math
        for k in range(24):
            ang = k * math.pi / 12
            rr = r if k % 2 == 0 else r * 0.45
            pts.append((cx + rr * math.cos(ang), cy + rr * math.sin(ang)))
        draw.polygon(pts, fill=col)


def draw_globe(draw, x, y, w, h):
    """Globe for the Gaza panel."""
    draw.rounded_rectangle([x, y, x + w, y + h], radius=22, fill=(18, 52, 50))
    cx, cy = x + w // 2, y + h // 2
    r = min(66, h // 2 - 6)
    draw.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(120, 200, 185),
                 width=5)
    draw.ellipse([cx - r // 2, cy - r, cx + r // 2, cy + r],
                 outline=(120, 200, 185), width=4)
    draw.line([(cx - r, cy), (cx + r, cy)], fill=(120, 200, 185), width=4)
    draw.arc([cx - r, cy - r // 2, cx + r, cy + r // 2], 200, 340,
             fill=(120, 200, 185), width=4)
    draw.arc([cx - r, cy - r // 2, cx + r, cy + r // 2], 20, 160,
             fill=(120, 200, 185), width=4)


def draw_thermo(draw, x, y, w, h):
    """Thermometer for the El Nino panel, sized to fit its box."""
    draw.rounded_rectangle([x, y, x + w, y + h], radius=22, fill=(58, 32, 22))
    cx = x + w // 2
    top, bot = y + 8, y + h - 8
    bulb_cy = bot - 28
    draw.rounded_rectangle([cx - 14, top, cx + 14, bulb_cy + 6], radius=14,
                           fill=(255, 255, 255))
    draw.ellipse([cx - 34, bulb_cy - 28, cx + 34, bulb_cy + 28],
                 fill=(255, 255, 255))
    draw.rounded_rectangle([cx - 6, top + 18, cx + 6, bulb_cy + 6], radius=6,
                           fill=RED)
    draw.ellipse([cx - 24, bulb_cy - 18, cx + 24, bulb_cy + 18], fill=RED)
    for i in range(3):
        yy = top + 12 + i * 22
        draw.line([(cx + 21, yy), (cx + 34, yy)], fill=(255, 255, 255), width=4)


def draw_route(draw, x, y, w, h):
    """Journey dots for the Kim panel."""
    draw.rounded_rectangle([x, y, x + w, y + h], radius=22, fill=(32, 44, 66))
    cx, cy = x + w // 2, y + h // 2
    draw.ellipse([cx - 82, cy - 17, cx - 48, cy + 17], fill=GOLD)
    draw.ellipse([cx + 48, cy - 17, cx + 82, cy + 17], fill=RED)
    for i in range(5):
        xx = cx - 38 + i * 18
        draw.ellipse([xx, cy - 7, xx + 14, cy + 7], fill=(140, 150, 175))


def draw_medal(draw, x, y, w, h):
    """Medal for the Nobel panel, sized to fit its box."""
    draw.rounded_rectangle([x, y, x + w, y + h], radius=22, fill=(52, 44, 18))
    cx = x + w // 2
    med_cy = y + h - 46
    draw.polygon([(cx - 32, y + 6), (cx - 6, y + 6), (cx - 13, med_cy - 40),
                  (cx - 39, med_cy - 40)], fill=RED)
    draw.polygon([(cx + 32, y + 6), (cx + 6, y + 6), (cx + 13, med_cy - 40),
                  (cx + 39, med_cy - 40)], fill=(120, 30, 36))
    draw.ellipse([cx - 46, med_cy - 46, cx + 46, med_cy + 46], fill=GOLD,
                 outline=(255, 255, 255), width=4)
    draw.text((cx, med_cy), "N", font=font(F_SERIF, 52), fill=(52, 44, 18),
              anchor="mm")


def build():
    img = Image.new("RGB", (W, H), PAPER)
    d = ImageDraw.Draw(img)

    # ---- masthead ------------------------------------------------------
    y = 56
    d.text((W // 2, y), "THE WORLD IN ONE IMAGE", font=f_kicker, fill=RED,
           anchor="ma")
    y += 52
    f_masthead = fit_font(F_SERIF, "Friday, December 4, 2026", 118,
                          W - 2 * MARGIN - 20)
    d.text((W // 2, y), "Friday, December 4, 2026", font=f_masthead,
           fill=INK, anchor="ma")
    y += 138
    d.rectangle([MARGIN, y, W - MARGIN, y + 5], fill=RED)
    y += 26

    # ---- hero: Nvidia chips -------------------------------------------
    hero = [MARGIN, y, W - MARGIN, y + 500]
    panel(d, hero)
    draw_chip(d, hero[0] + 28, hero[1] + 28, 430, 444)
    tx = hero[0] + 500
    ty = hero[1] + 42
    d.text((tx, ty), "TOP STORY  •  WASHINGTON", font=f_kicker, fill=RED)
    ty += 52
    ty = text_block(d, tx, ty, wrap(d, "Nvidia chief admits AI chips were smuggled to China",
                                    f_hero_head, 880), f_hero_head, INK, 74)
    ty += 14
    text_block(d, tx, ty, wrap(
        d, "Jensen Huang told the Senate that the company's most powerful "
           "chips reached China despite export controls, in a bruising "
           "hearing that also aired his affair with the head of a firm "
           "accused in the smuggling.",
        f_hero_body, 880), f_hero_body, GREY, 42)
    y = hero[3] + 28

    # ---- row 2: Ukraine + Gaza ----------------------------------------
    # Headline flows beside the icon; the body starts below whichever
    # ends lower, so a three-line headline never collides with it.
    f_head2 = font(F_SERIF, 40)
    row2_h = 432
    left = [MARGIN, y, W // 2 - 14, y + row2_h]
    right = [W // 2 + 14, y, W - MARGIN, y + row2_h]
    panel(d, left)
    panel(d, right)
    draw_burst(d, left[0] + 24, left[1] + 24, 210, 140)
    d.text((left[0] + 258, left[1] + 36), "WAR IN UKRAINE", font=f_kicker,
           fill=RED)
    hy = text_block(d, left[0] + 258, left[1] + 84,
                    wrap(d, "Russian strikes kill 24 across Ukraine", f_head2,
                         420), f_head2, INK, 48)
    text_block(d, left[0] + 28, max(left[1] + 200, hy + 16), wrap(
        d, "Missiles hit a Kyiv shopping centre and damaged Germany's "
           "embassy. Berlin will rush more IRIS-T missiles; Washington "
           "says Moscow is 'not serious' about peace.",
        f_body, 660), f_body, GREY, 38)
    draw_globe(d, right[0] + 24, right[1] + 24, 210, 140)
    d.text((right[0] + 258, right[1] + 36), "MIDDLE EAST", font=f_kicker,
           fill=TEAL)
    hy = text_block(d, right[0] + 258, right[1] + 84,
                    wrap(d, "500 troops bound for Gaza within 60 days", f_head2,
                         420), f_head2, INK, 48)
    text_block(d, right[0] + 28, max(right[1] + 200, hy + 16), wrap(
        d, "The U.S.-led international force will deploy to support "
           "demilitarisation of the strip, its commander told reporters "
           "on Thursday.",
        f_body, 660), f_body, GREY, 38)
    y = left[3] + 28

    # ---- row 3: Kim / El Nino / Nobel ----------------------------------
    f_small_head = font(F_SERIF, 34)
    f_small_body = font(F_SANS, 25)
    row3_h = 400
    col_w = (W - 2 * MARGIN - 2 * 28) // 3
    third = []
    for i, (kicker, head, body, icon, col) in enumerate([
        ("ASIA", "Kim returns home after China visit",
         "North Korea's leader rode home by special train after days of "
         "meetings in Beijing.", draw_route, RED),
        ("CLIMATE", "Strongest El Niño on record to persist",
         "The UN warns the record-breaking warming will run well into "
         "next year.", draw_thermo, (226, 110, 44)),
        ("THE NOBEL ROW", "Trump cheers Nobel chair's ouster",
         "Norway's lawmakers rejected the Peace Prize chief's new term; "
         "Trump calls the award 'political'.", draw_medal, GOLD),
    ]):
        x0 = MARGIN + i * (col_w + 28)
        box = [x0, y, x0 + col_w, y + row3_h]
        panel(d, box)
        icon(d, x0 + 22, y + 20, col_w - 44, 120)
        ty = y + 156
        d.text((x0 + 24, ty), kicker, font=f_kicker, fill=col)
        ty += 42
        ty = text_block(d, x0 + 24, ty, wrap(d, head, f_small_head, col_w - 48),
                        f_small_head, INK, 42)
        ty += 8
        text_block(d, x0 + 24, ty, wrap(d, body, f_small_body, col_w - 48),
                   f_small_body, GREY, 31)
        third.append(box)
    y = third[0][3] + 28

    # ---- ticker: also today --------------------------------------------
    d.text((MARGIN, y), "ALSO TODAY", font=f_kicker, fill=RED)
    y += 46
    d.rectangle([MARGIN, y, W - MARGIN, y + 2], fill=LINE)
    y += 18
    ticker = (
        "EU accuses Meta of failing users over scam ads   •   Billionaires "
        "top 3,000 as wealth nears $20 trillion   •   India passes women's "
        "reservation bills   •   Nepal declares 3,915 flood missing dead   •   "
        "UK to ban schools and hospitals from paying ransoms"
    )
    y = text_block(d, MARGIN, y, wrap(d, ticker, f_ticker, W - 2 * MARGIN),
                   f_ticker, INK, 38)
    y += 26
    d.rectangle([MARGIN, y, W - MARGIN, y + 2], fill=LINE)
    y += 24
    d.text((W // 2, y), "4 DECEMBER 2026  —  THE WORLD IN ONE IMAGE",
           font=f_footer, fill=GREY, anchor="ma")

    out = os.environ.get("OUTPUT_PATH", "/output/entry.png")
    try:
        os.makedirs(os.path.dirname(out), exist_ok=True)
        img.save(out, "PNG")
    except OSError:
        out = os.path.join(HERE, "output", "entry.png")
        os.makedirs(os.path.dirname(out), exist_ok=True)
        img.save(out, "PNG")
    print(f"wrote {out} ({W}x{H})")


if __name__ == "__main__":
    build()
