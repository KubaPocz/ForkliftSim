"""Generates the ForkliftSim logo set.

Outputs (paths relative to the project folder):
  SourceArt/Logo/logo_emblem.png      1024x1024 square emblem (transparent corners)
  SourceArt/Logo/logo_full.png        emblem + "FORKLIFT SIM" wordmark (transparent)
  Build/Windows/Application.ico       Windows exe / window icon (16..256 px)
  Content/Splash/Splash.bmp           startup splash screen

Run:  python SourceArt/make_logo.py
"""
import os
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.dirname(HERE)
FONTS = r"C:/Windows/Fonts"

ORANGE = (255, 138, 26)
ORANGE_D = (214, 98, 10)
DARK = (18, 22, 30)
DARK2 = (30, 36, 48)
STEEL = (170, 178, 192)
STEEL_D = (96, 104, 118)
TYRE = (24, 24, 28)
WOOD = (176, 120, 66)
WOOD_D = (128, 84, 44)
BOX = (214, 168, 108)
BOX_D = (178, 132, 78)
WHITE = (242, 242, 247)
YELLOW = (255, 196, 0)

SS = 4  # supersampling factor


def font(name, size):
    return ImageFont.truetype(os.path.join(FONTS, name), size)


def emblem(size=1024):
    S = size * SS
    k = S / 1024.0
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)

    def R(x0, y0, x1, y1, fill, r=0, outline=None, w=0):
        d.rounded_rectangle([x0 * k, y0 * k, x1 * k, y1 * k], radius=r * k, fill=fill,
                            outline=outline, width=int(w * k))

    def C(cx, cy, r, fill):
        d.ellipse([(cx - r) * k, (cy - r) * k, (cx + r) * k, (cy + r) * k], fill=fill)

    def P(pts, fill):
        d.polygon([(x * k, y * k) for x, y in pts], fill=fill)

    # badge
    R(40, 40, 984, 984, DARK, r=190)
    # hazard band (clipped to the badge with a mask)
    band = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    bd = ImageDraw.Draw(band)
    y0, y1 = 830, 940
    bd.rectangle([0, y0 * k, S, y1 * k], fill=TYRE + (255,))
    for x in range(-200, 1200, 90):
        bd.polygon([((x) * k, y1 * k), ((x + 45) * k, y1 * k), ((x + 45 + 110) * k, y0 * k), ((x + 110) * k, y0 * k)],
                   fill=YELLOW + (255,))
    mask = Image.new("L", (S, S), 0)
    ImageDraw.Draw(mask).rounded_rectangle([40 * k, 40 * k, 984 * k, 984 * k], radius=190 * k, fill=255)
    im.paste(band, (0, 0), Image.composite(band, Image.new("RGBA", (S, S)), mask).split()[3])
    d = ImageDraw.Draw(im)
    # floor line
    R(110, 812, 914, 826, DARK2, r=6)

    # ---- mast (behind the carriage)
    R(600, 250, 628, 812, STEEL_D, r=6)
    R(634, 210, 656, 800, STEEL, r=6)
    R(596, 300, 660, 318, STEEL_D, r=4)
    R(596, 560, 660, 578, STEEL_D, r=4)

    # ---- overhead guard / cab cage
    P([(300, 560), (318, 560), (330, 330), (312, 330)], STEEL_D)
    P([(530, 560), (550, 560), (580, 330), (560, 330)], STEEL)
    R(290, 316, 600, 344, STEEL, r=10)
    # seat + steering
    R(352, 470, 410, 560, TYRE, r=14)
    R(340, 520, 440, 560, TYRE, r=12)
    P([(470, 560), (484, 560), (520, 470), (506, 466)], TYRE)
    R(492, 452, 540, 470, TYRE, r=8)

    # ---- body with counterweight
    R(232, 590, 600, 760, ORANGE, r=36)
    R(232, 560, 560, 620, ORANGE, r=30)
    R(200, 600, 300, 760, ORANGE_D, r=40)      # counterweight
    R(260, 640, 540, 652, ORANGE_D, r=6)       # body crease
    # wheels
    for cx in (330, 528):
        C(cx, 752, 72, TYRE)
        C(cx, 752, 34, STEEL_D)
        C(cx, 752, 12, STEEL)

    # ---- carriage + forks
    R(662, 470, 690, 770, ORANGE_D, r=6)
    R(662, 748, 900, 770, STEEL, r=6)          # tine
    R(690, 470, 706, 560, STEEL_D, r=4)        # load backrest
    # ---- pallet on the forks
    R(706, 716, 904, 730, WOOD, r=3)
    for x in (708, 796, 884):
        R(x, 730, x + 20, 748, WOOD_D, r=2)
    # ---- carton stack
    R(716, 600, 806, 716, BOX, r=6)
    R(810, 600, 896, 716, BOX_D, r=6)
    R(740, 486, 870, 596, BOX, r=6)
    R(796, 486, 812, 596, BOX_D)               # tape
    R(750, 600, 770, 716, BOX_D)
    R(845, 600, 862, 716, BOX)

    # badge outline on top
    d.rounded_rectangle([40 * k, 40 * k, 984 * k, 984 * k], radius=190 * k, outline=ORANGE, width=int(26 * k))
    return im.resize((size, size), Image.LANCZOS)


def wordmark(emb_size=512, pad=40):
    em = emblem(emb_size)
    f1 = font("Roboto-Black.ttf", int(emb_size * 0.36))
    f2 = font("Roboto-Medium.ttf", int(emb_size * 0.085))
    t1, t2, kick = "FORKLIFT", "SIM", "SYMULATOR MAGAZYNU"
    tmp = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
    w1 = tmp.textlength(t1, font=f1)
    w2 = tmp.textlength(" " + t2, font=f1)
    W = int(emb_size + pad * 2 + w1 + w2 + pad)
    im = Image.new("RGBA", (W, emb_size), (0, 0, 0, 0))
    im.paste(em, (0, 0), em)
    d = ImageDraw.Draw(im)
    x = emb_size + pad * 2
    base = int(emb_size * 0.70)
    d.text((x + 4, int(emb_size * 0.17)), kick, font=f2, fill=ORANGE)
    d.text((x, base), t1, font=f1, fill=WHITE, anchor="ls")
    d.text((x + w1, base), " " + t2, font=f1, fill=ORANGE, anchor="ls")
    d.rounded_rectangle([x + 4, base + int(emb_size * 0.07), x + 4 + int(emb_size * 0.42), base + int(emb_size * 0.11)],
                        radius=4, fill=ORANGE)
    return im


def splash(W=800, H=400):
    im = Image.new("RGB", (W, H), DARK)
    d = ImageDraw.Draw(im)
    for y in range(H):  # subtle vertical gradient
        t = y / H
        d.line([(0, y), (W, y)], fill=tuple(int(a + (b - a) * t) for a, b in zip(DARK2, DARK)))
    # hazard strip at the bottom
    for x in range(-40, W + 40, 36):
        d.polygon([(x, H), (x + 18, H), (x + 46, H - 22), (x + 28, H - 22)], fill=YELLOW)
    d.rectangle([0, H - 22, W, H - 20], fill=TYRE)
    wm = wordmark(260, 22)
    wm.thumbnail((W - 80, 260), Image.LANCZOS)
    im.paste(wm, ((W - wm.width) // 2, (H - 22 - wm.height) // 2 - 10), wm)
    d.text((W - 16, H - 34), "Wczytywanie...", font=font("Roboto-Regular.ttf", 16), fill=STEEL, anchor="rs")
    return im


def main():
    logo_dir = os.path.join(HERE, "Logo")
    os.makedirs(logo_dir, exist_ok=True)
    em = emblem(1024)
    em.save(os.path.join(logo_dir, "logo_emblem.png"))
    wordmark(512, 40).save(os.path.join(logo_dir, "logo_full.png"))

    ico_dir = os.path.join(PROJ, "Build", "Windows")
    os.makedirs(ico_dir, exist_ok=True)
    em.save(os.path.join(ico_dir, "Application.ico"),
            sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])

    sp_dir = os.path.join(PROJ, "Content", "Splash")
    os.makedirs(sp_dir, exist_ok=True)
    sp = splash()
    sp.save(os.path.join(sp_dir, "Splash.bmp"))
    sp.save(os.path.join(sp_dir, "EdSplash.bmp"))
    sp.save(os.path.join(logo_dir, "splash_preview.png"))
    print("done")


if __name__ == "__main__":
    main()
