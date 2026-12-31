"""Makes the launcher icons of the phone and watch apps from icon.png.

Run from this folder:  python make_icon.py   (needs Pillow and numpy)
The colour behind the picture is ic_launcher_background in each app's values.
"""
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
ART = HERE / "icon.png"
ANDROID = HERE.parents[1] / "android"
DENSITIES = {"mdpi": 1, "hdpi": 1.5, "xhdpi": 2, "xxhdpi": 3, "xxxhdpi": 4}
LANCZOS = Image.Resampling.LANCZOS

BACK = "#1F6F78"
# The picture's colours, and how strong each is in the themed icon.
LEVELS = [("#ff7aa8", 255), ("#90caff", 0), ("#80edeb", 210), ("#ebf0f1", 120), ("#fecb6e", 150), ("#ffe8a6", 60)]


def load():
    im = Image.open(ART).convert("RGBA")
    return im.crop(im.getchannel("A").getbbox())


def mono(im, levels):
    """One colour for themed icons: each of the picture's colours becomes a strength of white."""
    big = im.resize((im.width * 4, im.height * 4), LANCZOS)
    px = np.asarray(big).astype(int)
    colours = np.array([[int(c[i:i + 2], 16) for i in (1, 3, 5)] for c, _ in levels])
    nearest = np.stack([((px[..., :3] - c) ** 2).sum(-1) for c in colours]).argmin(0)
    alpha = np.array([a for _, a in levels])[nearest] * (px[..., 3] / 255)
    out = np.full(px.shape, 255, np.uint8)
    out[..., 3] = alpha.round()
    return Image.fromarray(out).resize(im.size, LANCZOS)


def radius(im):
    """From the middle to the farthest corner of the picture."""
    y, x = np.nonzero(np.asarray(im.getchannel("A")) > 40)
    return np.hypot(x - im.width / 2, y - im.height / 2).max()


def placed(im, side, r):
    """`im` in the middle of a transparent square, within a circle of `r` px."""
    s = r / radius(im)
    w, h = max(1, round(im.width * s)), max(1, round(im.height * s))
    out = Image.new("RGBA", (side, side), (0, 0, 0, 0))
    out.alpha_composite(im.resize((w, h), LANCZOS), ((side - w) // 2, (side - h) // 2))
    return out


def main():
    art = load()
    themed = mono(art, LEVELS)
    # The layers are 108 dp, of which every launcher shows a circle of 66 dp or more.
    for app in ("app", "wear"):
        res = ANDROID / app / "src" / "main" / "res"
        for name, f in DENSITIES.items():
            d = res / f"mipmap-{name}"
            d.mkdir(exist_ok=True, parents=True)
            for layer, im in (("ic_launcher_foreground", art), ("ic_launcher_monochrome", themed)):
                placed(im, round(108 * f), 32 * f).save(d / f"{layer}.png")

    # The watch's tile picker shows a plain picture.
    n = 1024
    disc = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    ImageDraw.Draw(disc).ellipse([0, 0, n - 1, n - 1], fill=BACK)
    disc.alpha_composite(placed(art, n, n * 32 / 72))
    d = ANDROID / "wear" / "src" / "main" / "res" / "drawable-nodpi"
    d.mkdir(exist_ok=True, parents=True)
    disc.resize((400, 400), LANCZOS).save(d / "tile_preview.png")
    print("wrote the phone's and the watch's launcher icons")


if __name__ == "__main__":
    main()
