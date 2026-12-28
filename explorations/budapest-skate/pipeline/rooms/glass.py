"""What sticks on the glass or hangs right behind it.  Flat pictures with a share, drawn with Pillow; no brand, name or emblem is a real one."""
import math

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

import prints as P
from thing import flat

F = 6                                                              # everything is drawn this much larger and then made smaller


def sheet(w, h, colour=None):
    im = Image.new("RGBA", (w * F, h * F), (*P.hexa(colour), 255) if colour else (0, 0, 0, 0))
    return im, ImageDraw.Draw(im), im.width, im.height


def done(im):
    """Smaller, with the colour of a covered texel also where little of it is covered."""
    a = np.asarray(im, float)
    a[..., :3] *= a[..., 3:] / 255
    q = a.reshape(im.height // F, F, im.width // F, F, 4).mean((1, 3))
    q[..., :3] /= np.maximum(q[..., 3:] / 255, 1e-3)
    return np.clip(q, 0, 255)


def solid(rgb):
    """A picture without holes."""
    return np.dstack([rgb, np.full(rgb.shape[:2], 255, rgb.dtype)])


# ---- letters: white shares of the first paint, so that each shop has its own colour of them ----
def letters(name, text, w, h, face, density=150):
    @flat(name, w, h, density, paint=True)
    def draw(W, H):
        im, d, a, b = sheet(W, H)
        rows = text.split("\n")
        for i, t in enumerate(rows):
            P.words(d, t, (a * 0.02, b * (i + 0.1) / len(rows), a * 0.98, b * (i + 0.9) / len(rows)), face, (255, 0, 0, 255))
        return done(im)


letters("words_etkezde", "HÁZIAS ÍZEK\nNAPI MENÜ", 0.95, 0.34, "serif")
letters("words_restaurant", "ÉTTEREM · RESTAURANT", 1.3, 0.13, "serif")
letters("words_beer", "SÖR · BOR · PÁLINKA", 1.2, 0.13, "narrow")
letters("words_cafe", "KÁVÉ · TEA · SÜTEMÉNY", 1.3, 0.12, "script")
letters("words_pastry", "TORTÁK\nRÉTES · FAGYLALT", 1.0, 0.32, "script")
letters("words_bakery", "KENYÉR · PÉKSÜTEMÉNY", 1.3, 0.12, "narrow")
letters("words_grocery", "ÉLELMISZER · ITALOK", 1.3, 0.13, "heavy")
letters("words_quick", "GYROS · PIZZA · SALÁTA", 1.3, 0.13, "heavy")
letters("words_meat", "HÚS · HENTESÁRU", 1.1, 0.14, "narrow")
letters("words_hair", "NŐI · FÉRFI · GYERMEK", 1.2, 0.12, "narrow")
letters("words_office", "IRODA · ÜGYFÉLFOGADÁS", 1.2, 0.11, "plain")
letters("words_surgery", "BEJELENTKEZÉS\nRENDELÉSI IDŐ SZERINT", 0.95, 0.24, "plain")
letters("words_tobacco", "SZESZESITALOK\nÜDÍTŐITALOK\nENERGIAITALOK\nÚJSÁG\nKÁVÉ", 0.6, 0.62, "narrow", 120)


# ---- sheets of paper ----
@flat("menu", 0.32, 0.44, 190)
def menu(w, h):
    """The menu of a restaurant in a wooden case."""
    im, d, a, b = sheet(w, h, "#4b2f1c")
    page = Image.fromarray(P.menu(w - 6, h - 7)).resize(((w - 6) * F, (h - 7) * F))
    im.paste(page, (3 * F, 3 * F))
    return done(im)


@flat("menu_day", 0.34, 0.48, 170)
def menu_day(w, h):
    """NAPI MENÜ, written by hand on a sheet."""
    im, d, a, b = sheet(w, h, "#f6f1e2")
    P.words(d, "NAPI", (a * 0.2, b * 0.05, a * 0.8, b * 0.2), "heavy", "#b3282a"), P.words(d, "MENÜ", (a * 0.1, b * 0.2, a * 0.9, b * 0.38), "heavy", "#b3282a")
    P.lines(d, np.random.default_rng(2), a * 0.1, b * 0.45, a * 0.9, b * 0.94, b * 0.075, "#2a2a2e", (0.5, 0.95), 0.36, True)
    return done(im)


@flat("hours", 0.26, 0.34, 190)
def hours(w, h):
    """The hours, white letters on the door."""
    im, d, a, b = sheet(w, h)
    P.words(d, "NYITVA", (a * 0.05, b * 0.02, a * 0.95, b * 0.22), "heavy", "#f4f4f0")
    for i, (x, y) in enumerate((("H-P", "9-18"), ("SZO", "9-14"), ("VAS", "ZÁRVA"))):
        P.words(d, x, (a * 0.05, b * (0.36 + 0.2 * i), a * 0.4, b * (0.49 + 0.2 * i)), "narrow", "#f4f4f0", "lm"), P.words(d, y, (a * 0.45, b * (0.36 + 0.2 * i), a * 0.95, b * (0.49 + 0.2 * i)), "narrow", "#f4f4f0", "rm")
    return done(im)


@flat("stickers", 0.3, 0.42, 170)
def stickers(w, h):
    """What sticks at the edge of a door: cards that are taken, no dogs, a camera, a round one, TOLNI."""
    im, d, a, b = sheet(w, h)
    for i, (x, y, c, e) in enumerate(((0.05, 0.02, "#1f4f9c", "#f2f2f0"), (0.52, 0.02, "#f2f2f0", "#e08a1f"), (0.05, 0.2, "#f2f2f0", "#2c7f4f"), (0.52, 0.2, "#c8352b", "#f2d21c"))):
        d.rounded_rectangle((a * x, b * y, a * (x + 0.42), b * (y + 0.15)), F * 1.5, fill=c), d.rectangle((a * (x + 0.05), b * (y + 0.05), a * (x + 0.37), b * (y + 0.1)), fill=e)
    d.ellipse((a * 0.05, b * 0.42, a * 0.47, b * 0.72), fill="#f4f4f0"), d.ellipse((a * 0.09, b * 0.45, a * 0.43, b * 0.69), outline="#c8231f", width=int(F * 1.6)), d.line((a * 0.14, b * 0.49, a * 0.38, b * 0.66), fill="#c8231f", width=int(F * 1.6))
    d.rectangle((a * 0.18, b * 0.55, a * 0.33, b * 0.6), fill="#22242a")
    d.rectangle((a * 0.55, b * 0.42, a * 0.95, b * 0.72), fill="#2d62a3"), d.rectangle((a * 0.63, b * 0.5, a * 0.8, b * 0.62), fill="#f4f4f0"), d.polygon([(a * 0.8, b * 0.56), (a * 0.9, b * 0.5), (a * 0.9, b * 0.62)], fill="#f4f4f0")
    d.rectangle((a * 0.05, b * 0.8, a * 0.95, b * 0.98), fill="#f4f4f0"), P.words(d, "TOLNI", (a * 0.15, b * 0.83, a * 0.85, b * 0.95), "heavy", "#22242a")
    return done(im)


@flat("card_open", 0.34, 0.2, 170)
def card_open(w, h):
    """The card on a string behind the door: NYITVA."""
    im, d, a, b = sheet(w, h)
    d.line((a * 0.5, 0, a * 0.12, b * 0.32), fill="#d9d5c8", width=F // 2), d.line((a * 0.5, 0, a * 0.88, b * 0.32), fill="#d9d5c8", width=F // 2)
    d.rounded_rectangle((a * 0.02, b * 0.3, a * 0.98, b * 0.98), F * 2, fill="#f4f1e6", outline="#2c7f4f", width=int(F * 1.4)), P.words(d, "NYITVA", (a * 0.12, b * 0.42, a * 0.88, b * 0.86), "heavy", "#2c7f4f")
    return done(im)


@flat("sale", 0.62, 0.84, 95)
def sale(w, h):
    im, d, a, b = sheet(w, h, "#c8231f")
    P.words(d, "AKCIÓ", (a * 0.06, b * 0.08, a * 0.94, b * 0.3), "heavy", "#ffffff"), P.words(d, "-50%", (a * 0.08, b * 0.36, a * 0.92, b * 0.68), "heavy", "#f8d92c")
    P.words(d, "LEÁRAZÁS", (a * 0.08, b * 0.78, a * 0.92, b * 0.92), "heavy", "#ffffff")
    return done(im)


@flat("to_let", 0.8, 0.5, 100)
def to_let(w, h):
    im, d, a, b = sheet(w, h, "#f2891c")
    P.words(d, "KIADÓ", (a * 0.08, b * 0.1, a * 0.92, b * 0.6), "heavy", "#161616"), P.words(d, "ÜZLETHELYISÉG", (a * 0.08, b * 0.68, a * 0.92, b * 0.88), "heavy", "#161616")
    return done(im)


for n, (seed, kind) in enumerate(((3, 0), (12, 1), (25, 2), (31, 4))):
    flat(f"poster_{n}", 0.5, 0.7, 95)(lambda w, h, s=seed, q=kind: solid(P.poster(w, h, s, q)))


def face(d, x, y, r, skin, hair, style):
    """A head in flat colours for the posters of hairdressers and surgeries."""
    if style == 0:
        d.ellipse((x - r * 1.35, y - r * 1.5, x + r * 1.35, y + r * 2.1), fill=hair)
    d.rectangle((x - r * 0.35, y + r * 0.8, x + r * 0.35, y + r * 1.9), fill=skin), d.ellipse((x - r, y - r * 1.2, x + r, y + r * 1.25), fill=skin)
    d.pieslice((x - r * 1.18, y - r * 1.55, x + r * 1.18, y + r * 0.75), 175 if style else 180, 365 if style else 360, fill=hair)
    for s in (-1, 1):
        d.ellipse((x + s * r * 0.4 - r * 0.13, y - r * 0.02, x + s * r * 0.4 + r * 0.13, y + r * 0.14), fill="#241a16")
    d.arc((x - r * 0.35, y + r * 0.35, x + r * 0.35, y + r * 0.8), 20, 160, fill="#a8433f", width=max(1, int(r * 0.12)))


@flat("hair_style", 0.56, 0.76, 100)
def hair_style(w, h):
    """Two heads with a fine cut: the poster at the foot of a hairdresser's window."""
    im, d, a, b = sheet(w, h, "#e9dfd2")
    d.rectangle((a * 0.5, 0, a, b * 0.82), fill="#22242a"), face(d, a * 0.26, b * 0.34, a * 0.14, "#e8bd9c", "#7a3f1e", 0), face(d, a * 0.75, b * 0.36, a * 0.14, "#dba988", "#d9b56a", 1)
    d.polygon([(0, b * 0.82), (a * 0.05, b * 0.62), (a * 0.47, b * 0.62), (a * 0.5, b * 0.82)], fill="#a8433f"), d.polygon([(a * 0.5, b * 0.82), (a * 0.56, b * 0.63), (a * 0.94, b * 0.63), (a, b * 0.82)], fill="#5b7f86")
    P.words(d, "HAJVÁGÁS", (a * 0.08, b * 0.86, a * 0.92, b * 0.96), "narrow", "#22242a")
    return done(im)


@flat("bread_photo", 0.62, 0.84, 95)
def bread_photo(w, h):
    """A large picture of bread, as bakeries stick on their glass."""
    im, d, a, b = sheet(w, h, "#5b3418")
    rng = np.random.default_rng(3)
    for i in range(11):
        x, y, r = a * rng.uniform(0.05, 0.95), b * (0.16 + 0.07 * i), a * rng.uniform(0.2, 0.3)
        c = ["#c98a45", "#b87333", "#dca45f", "#a8622a"][i % 4]
        d.ellipse((x - r, y - r * 0.6, x + r, y + r * 0.6), fill="#3d210f"), d.ellipse((x - r * 0.96, y - r * 0.6, x + r * 0.96, y + r * 0.52), fill=c)
        for q in range(3):
            d.arc((x - r * 0.6 + q * r * 0.35, y - r * 0.5, x + r * 0.1 + q * r * 0.35, y + r * 0.5), 250, 330, fill="#f3dcb0", width=int(F * 1.2))
    d.rectangle((0, b * 0.02, a, b * 0.17), fill="#f3e6c8"), P.words(d, "FRISS KENYÉR", (a * 0.06, b * 0.045, a * 0.94, b * 0.145), "heavy", "#7a3a1c")
    return done(im)


@flat("ice_photo", 0.5, 0.7, 95)
def ice_photo(w, h):
    """FAGYLALT: a cone with three balls."""
    im, d, a, b = sheet(w, h, "#8fd0d6")
    d.polygon([(a * 0.3, b * 0.5), (a * 0.7, b * 0.5), (a * 0.5, b * 0.96)], fill="#d29a55")
    for x, y, c in ((0.36, 0.42, "#f3e3b8"), (0.64, 0.42, "#e58fa0"), (0.5, 0.28, "#6b3b20")):
        d.ellipse((a * x - a * 0.2, b * y - a * 0.2, a * x + a * 0.2, b * y + a * 0.2), fill=c)
    P.words(d, "FAGYLALT", (a * 0.07, b * 0.02, a * 0.93, b * 0.12), "heavy", "#c22b3a")
    return done(im)


# ---- cloths, films, lights ----
@flat("lace", 0.8, 0.5, 105)
def lace(w, h):
    """A half curtain of lace on a rod; joins with itself sideways."""
    y, x = np.mgrid[:h * F, :w * F] / F
    fold = 0.5 + 0.5 * np.cos(x / w * 2 * math.pi * 9 + 0.6 * np.sin(y / h * 3))
    low = h - 5 + 4 * np.abs(np.cos(x / w * math.pi * 8))
    q = np.hypot((x / w * 8 * 5) % 5 - 2.5, (y * 0.42) % 5 - 2.5)
    a = np.where(y < low, 0.62 + 0.25 * fold - 0.3 * (q < 1.1) - 0.18 * ((x * 1.0) % 2 < 0.8), 0)
    band = np.abs(y - (low - 6)) < 1.2
    a = np.where(band & (y < low), 0.95, a) * (y > 3)
    c = np.dstack([np.full_like(a, v) * (0.8 + 0.2 * fold) for v in (244, 240, 228)])
    rod = y <= 2.4
    c[rod], a[rod] = (181, 138, 62), 1.0
    return done(Image.fromarray(np.dstack([c, a * 255]).clip(0, 255).astype(np.uint8), "RGBA"))


@flat("half_curtain", 0.8, 0.5, 80, paint=True)
def half_curtain(w, h):
    """A half curtain of chequered cloth on a rod, in the paints of the shop; joins with itself sideways."""
    y, x = np.mgrid[:h * F, :w * F] / F
    fold = 0.62 + 0.38 * np.cos(x / w * 2 * math.pi * 8)
    n = w / 8
    m = ((np.floor(x / w * 16 + 0.18 * np.sin(x / w * 2 * math.pi * 8)) % 2) + (np.floor(y / (n / 2)) % 2)) / 2
    rgb = np.dstack([255 * m, np.zeros_like(m), 255 * (1 - m) * 0.95]) * fold[..., None]
    rod = y <= 2
    rgb[rod] = (0, 200, 0)
    return done(Image.fromarray(np.dstack([rgb, np.where(y > h - 1.5, 0, 255)]).clip(0, 255).astype(np.uint8), "RGBA"))


@flat("ring_18", 0.62, 0.62, 80)
def ring_18(w, h):
    """The sign on the covered window of a tobacco shop: a ring with 18 in it."""
    im, d, a, b = sheet(w, h)
    d.ellipse((0, 0, a - 1, b - 1), fill="#f2f0ea"), d.ellipse((a * 0.045, b * 0.045, a * 0.955, b * 0.955), fill="#4a2a1c"), d.ellipse((a * 0.13, b * 0.13, a * 0.87, b * 0.87), fill="#f2f0ea"), d.ellipse((a * 0.16, b * 0.16, a * 0.84, b * 0.84), fill="#4a2a1c")
    P.words(d, "18", (a * 0.27, b * 0.3, a * 0.73, b * 0.7), "heavy", "#f2f0ea")
    return done(im)


@flat("led_open", 0.56, 0.22, 110, glow=1.0)
def led_open(w, h):
    """A sign of small lamps: NYITVA."""
    im, d, a, b = sheet(w, h, "#101014")
    d.rounded_rectangle((a * 0.03, b * 0.08, a * 0.97, b * 0.92), F * 3, outline="#2f8fff", width=int(F * 1.3)), P.words(d, "NYITVA", (a * 0.12, b * 0.26, a * 0.88, b * 0.74), "plain", "#ff3a2c")
    return done(im)


@flat("led_frame", 0.5, 0.36, 90, glow=1.0)
def led_frame(w, h):
    """A cross of green light, as pharmacies have it in the window."""
    im, d, a, b = sheet(w, h)
    s = b * 0.31
    x, y = a / 2, b / 2
    for g, c in ((1.0, "#1f9a56"), (0.8, "#062014"), (0.6, "#49e08a"), (0.3, "#0b3a22")):
        q, t = s * 0.5 * (0.35 + 0.65 * g), s * 1.5 * (0.3 + 0.7 * g)
        d.rectangle((x - q, y - t, x + q, y + t), fill=c), d.rectangle((x - t, y - q, x + t, y + q), fill=c)
    return done(im)


@flat("paper_flowers", 0.9, 0.6, 80)
def paper_flowers(w, h):
    """What children glued on the glass: flowers, a sun, birds, a house."""
    im, d, a, b = sheet(w, h)
    for x, y, r, c in ((0.12, 0.62, 0.1, "#d9442f"), (0.34, 0.72, 0.085, "#e6b52c"), (0.56, 0.6, 0.1, "#8a5aa3"), (0.9, 0.7, 0.09, "#2d7fc1")):
        d.rectangle((a * x - F * 0.8, b * y, a * x + F * 0.8, b), fill="#3b9a4a")
        for i in range(6):
            t = i * math.pi / 3
            d.ellipse((a * x + b * r * math.cos(t) - b * r * 0.62, b * y + b * r * math.sin(t) - b * r * 0.62, a * x + b * r * math.cos(t) + b * r * 0.62, b * y + b * r * math.sin(t) + b * r * 0.62), fill=c)
        d.ellipse((a * x - b * r * 0.5, b * y - b * r * 0.5, a * x + b * r * 0.5, b * y + b * r * 0.5), fill="#f4e6a8")
    d.pieslice((a * 0.02, -b * 0.1, a * 0.24, b * 0.28), 0, 360, fill="#f2c832")
    d.rectangle((a * 0.68, b * 0.3, a * 0.84, b * 0.52), fill="#f2efe8"), d.polygon([(a * 0.65, b * 0.31), (a * 0.76, b * 0.12), (a * 0.87, b * 0.31)], fill="#c8352b"), d.rectangle((a * 0.73, b * 0.38, a * 0.78, b * 0.52), fill="#2d7fc1")
    for x, y in ((0.38, 0.2), (0.5, 0.12)):
        d.polygon([(a * x, b * y), (a * (x + 0.09), b * (y + 0.03)), (a * (x + 0.02), b * (y + 0.12))], fill="#2d7fc1"), d.polygon([(a * (x - 0.03), b * (y - 0.05)), (a * (x + 0.04), b * (y + 0.02)), (a * x, b * (y + 0.05))], fill="#8fc4e0")
    return done(im)


@flat("snow", 0.9, 0.34, 80)
def snow(w, h):
    """White frost that a film leaves on the glass of surgeries, with a stripe of small squares at its edge; joins with itself sideways."""
    y, x = np.mgrid[:h * F, :w * F] / F
    a = np.where(y > h * 0.22, 0.86, np.where((x % 6 < 4) & (y > h * 0.06) & (y < h * 0.17), 0.8, 0.0))
    return done(Image.fromarray(np.dstack([np.full_like(a, 226), np.full_like(a, 233), np.full_like(a, 235), a * 255]).astype(np.uint8), "RGBA"))
