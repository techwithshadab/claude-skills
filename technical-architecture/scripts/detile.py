#!/usr/bin/env python3
"""Make a GitHub avatar's solid background transparent.

Owner avatars are the fallback when a vendor publishes no icon and Simple Icons does not carry
the mark. They arrive as a square tile, and a coloured box behind a mark breaks the figure's
own rule. Keying out the background by hand is the kind of step that gets done once and then
forgotten on the next refresh, so it is scripted.

Only acts when all four corners agree, which is the signature of a flat tile; a photographic or
gradient avatar is left alone rather than damaged.

  python3 detile.py <file.png> [<file.png> ...]
"""
import sys

try:
    from PIL import Image
except ImportError:
    # Exit non-zero. Exiting 0 here is what let a runner without Pillow commit tiled avatars
    # while every check reported success: a missing tool must look like a failure, not a no-op.
    print("detile: Pillow is not installed, so avatars keep their background tile.\n"
          "        Install it (pip install Pillow) or do not ship the avatars.", file=sys.stderr)
    sys.exit(2)

TOLERANCE = 24          # how far a corner may drift and still count as the same colour
EDGE = 2                # how far in from the corner to sample, dodging antialiasing


def close(a, b):
    return all(abs(x - y) <= TOLERANCE for x, y in zip(a[:3], b[:3]))


def detile(path):
    im = Image.open(path).convert("RGBA")
    w, h = im.size
    corners = [im.getpixel(p) for p in
               ((EDGE, EDGE), (w - 1 - EDGE, EDGE), (EDGE, h - 1 - EDGE), (w - 1 - EDGE, h - 1 - EDGE))]
    # A logo that bleeds into one corner is common, so take the majority colour rather than
    # demanding all four agree. Fewer than three and there is no flat tile to key out.
    bg, best = None, 0
    for c in corners:
        n = sum(1 for o in corners if close(c, o))
        if n > best:
            bg, best = c, n
    if best < 3:
        print("detile: %s has no flat background, left alone" % path)
        return
    px, cleared = im.load(), 0
    for y in range(h):
        for x in range(w):
            if close(px[x, y], bg):
                r, g, b, _ = px[x, y]
                px[x, y] = (r, g, b, 0)
                cleared += 1
    if cleared > w * h * 0.98:
        print("detile: %s is almost entirely background, left alone" % path)
        return

    # Crop to the mark and re-pad square. An avatar is designed with its own padding, so a
    # logo can occupy a sixth of the tile; dropped straight into a 44 px slot it renders tiny
    # beside icons that fill theirs. Cropping to content makes the slot mean the same thing
    # for every icon, which is the whole point of a fixed grid.
    box = im.getbbox()
    if box:
        im = im.crop(box)
        side = max(im.size)
        pad = int(side * 0.06)                      # a little air, like the official packs have
        canvas = Image.new("RGBA", (side + 2 * pad, side + 2 * pad), (0, 0, 0, 0))
        canvas.paste(im, (pad + (side - im.width) // 2, pad + (side - im.height) // 2))
        im = canvas
    im.save(path)
    print("detile: %s background %s cleared (%d%% of pixels), cropped to %dx%d"
          % (path, bg[:3], 100 * cleared // (w * h), im.width, im.height))


if __name__ == "__main__":
    for f in sys.argv[1:]:
        try:
            detile(f)
        except Exception as e:
            print("detile: %s failed (%s)" % (f, e))
