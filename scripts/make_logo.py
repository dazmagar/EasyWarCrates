"""Draw the project logo.

    .venv/Scripts/python.exe scripts/make_logo.py

CurseForge wants 1:1, at least 400x400, and refuses a solid or gradient colour,
a game logo or a trademarked asset. So this is drawn from what the addon
actually does -- a crate under a parachute and the spot it is predicted to land
on -- in the colours the addon already uses on screen.

Rendered at 4x and downsampled, which is the cheap way to get clean edges out
of PIL without antialiased drawing primitives.
"""

import pathlib

from PIL import Image, ImageDraw

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "assets" / "ewc-logo.png"
SIZE = 512
SS = 4  # supersampling factor

# Straight off the addon's own output.
BG_OUTER = (22, 26, 34)
BG_INNER = (32, 38, 50)
TEAL = (51, 221, 170)  # the [EWC] prefix
AMBER = (255, 209, 0)  # countdowns
AMBER_DARK = (196, 156, 0)
GREEN = (51, 255, 153)  # a confirmed call
SHROUD = (120, 200, 180)


def draw(size: int) -> Image.Image:
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    u = size / 100.0  # one percent of the canvas, so the layout reads in percent

    def box(x0, y0, x1, y1, **kw):
        d.rectangle([x0 * u, y0 * u, x1 * u, y1 * u], **kw)

    # Rounded field. Two tones rather than one, because a single flat colour is
    # what the rules refuse and a gradient is what they refuse next.
    d.rounded_rectangle([0, 0, size, size], radius=18 * u, fill=BG_OUTER)
    d.rounded_rectangle([4 * u, 4 * u, size - 4 * u, size - 4 * u], radius=15 * u, fill=BG_INNER)

    # Canopy: a half ellipse, its gores radiating from the centre of the rim so
    # they read as seams rather than as slots cut in a bar.
    import math

    d.pieslice([14 * u, 12 * u, 86 * u, 56 * u], start=180, end=360, fill=TEAL)
    hub_x, hub_y = 50 * u, 34 * u
    for deg in (200, 225, 250, 290, 315, 340):
        r = math.radians(deg)
        d.line(
            [(hub_x, hub_y), (hub_x + 36 * u * math.cos(r), hub_y + 22 * u * math.sin(r))],
            fill=BG_INNER,
            width=int(1.5 * u),
        )

    # Shrouds, meeting above the crate.
    for x in (17, 33, 67, 83):
        d.line([(x * u, 33 * u), (50 * u, 59 * u)], fill=SHROUD, width=int(1.2 * u))

    # The crate, with its strap.
    box(36, 57, 64, 80, fill=AMBER)
    box(36, 57, 64, 62, fill=AMBER_DARK)
    d.line([(50 * u, 57 * u), (50 * u, 80 * u)], fill=AMBER_DARK, width=int(2.2 * u))
    d.line([(36 * u, 68.5 * u), (64 * u, 68.5 * u)], fill=AMBER_DARK, width=int(2.2 * u))

    # Where it is going: the call this addon exists to make. A reticle rather
    # than a ring with a dot in it, which at small sizes read as an eye.
    cx, cy, rx, ry = 50 * u, 90 * u, 10.5 * u, 5 * u
    d.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], outline=GREEN, width=int(1.6 * u))
    tick = 3.5 * u
    d.line([(cx - rx - tick, cy), (cx - rx + tick * 0.4, cy)], fill=GREEN, width=int(1.6 * u))
    d.line([(cx + rx - tick * 0.4, cy), (cx + rx + tick, cy)], fill=GREEN, width=int(1.6 * u))
    d.line([(cx, cy - ry - tick * 0.7), (cx, cy - ry + tick * 0.3)], fill=GREEN, width=int(1.6 * u))
    d.line([(cx, cy + ry - tick * 0.3), (cx, cy + ry + tick * 0.7)], fill=GREEN, width=int(1.6 * u))
    d.ellipse([cx - 1.8 * u, cy - 1.8 * u, cx + 1.8 * u, cy + 1.8 * u], fill=GREEN)
    return img


def main() -> int:
    big = draw(SIZE * SS)
    img = big.resize((SIZE, SIZE), Image.LANCZOS)
    OUT.parent.mkdir(exist_ok=True)
    img.save(OUT)

    # Read it back rather than trust the save.
    with Image.open(OUT) as got:
        w, h = got.size
        colours = len(got.convert("RGB").getcolors(maxcolors=1 << 20) or [])
    print(f"{OUT.relative_to(ROOT)}  {w}x{h}  {OUT.stat().st_size / 1024:.0f} KB")
    problems = []
    if w != h:
        problems.append(f"not square: {w}x{h}")
    if w < 400:
        problems.append(f"smaller than CurseForge's 400 minimum: {w}")
    if colours < 50:
        problems.append(f"only {colours} colours -- reads as a flat fill")
    for p in problems:
        print("  PROBLEM  " + p)
    if problems:
        return 1
    print(f"  square, {w}px, {colours} distinct colours")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
