#!/usr/bin/env python3
"""Long-form YouTube thumbnail, 1280x720, in the style of @basketballreach (spec: references/thumbnail-spec.md).

Look: player(s) in full colour, sharp and "3D" (clarity + contrast + saturation, soft shadow behind),
cut out cleanly, faces BIG (head-to-chest), over a dark, desaturated, blurred arena. No text.

Two modes
  splash  one photo: keep the real arena, turn it black & white + dark + soft, keep the player in colour.
          python lf_thumb.py splash photo.jpg out.jpg [--box l,t,r,b] [--keep 0.62] [--cx 0.5]
  group   2-5 players side by side, the middle one is the hero (bigger, in front).
          python lf_thumb.py group out.jpg p1.jpg p2.jpg p3.jpg [--bg arena.jpg] [--box1 l,t,r,b ...]

Inputs are full-resolution photos (agency/press photos, >= 1500 px tall). Never video frames.
  --box l,t,r,b   fractions of the photo around ONE player (head to waist is enough). Without it the
                  biggest person in the photo is used.
  --keep          how much of the player's height shows, from the top of the head (0.55 = head to
                  chest, 0.75 = to the waist). Default 0.62.
  --cx            horizontal position of the face in the frame (0.5 centre, 0.62 a bit right).
  --model         rembg model, default birefnet-portrait (best hair and edges).
Writes out.jpg plus out_check.jpg (the 2:3-ish mobile crop and a 320 px preview side by side).
"""
import argparse
import os
import sys

import numpy as np
from PIL import Image, ImageEnhance, ImageFilter, ImageOps

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from shorts_cutout import fill_holes, largest_blob  # noqa: E402

W, H = 1280, 720
K = 2                      # work at 2x, downscale at the end (cleaner edges)
WW, WH = W * K, H * K
_sess = {}


def session(model):
    if model not in _sess:
        from rembg import new_session
        _sess[model] = new_session(model)
    return _sess[model]


def mask_of(im, model):
    from rembg import remove
    a = remove(im, session=session(model), post_process_mask=True, only_mask=True)
    a = fill_holes(largest_blob(a))
    # pull the edge in a little: the outermost mask pixels carry the bright arena behind (white halo)
    a = a.filter(ImageFilter.MinFilter(5))
    return a.filter(ImageFilter.GaussianBlur(1.2))


def crop_box(im, box):
    if not box:
        return im
    l, t, r, b = (float(v) for v in box.split(","))
    return im.crop((int(l * im.width), int(t * im.height), int(r * im.width), int(b * im.height)))


def pop(im, k=1.0):
    """The 'agency photo' finish: local contrast (clarity), crisp detail, richer colour."""
    im = im.filter(ImageFilter.UnsharpMask(radius=10 * k, percent=45, threshold=2))   # clarity
    im = im.filter(ImageFilter.UnsharpMask(radius=1.6 * k, percent=120, threshold=2))  # detail
    im = ImageEnhance.Contrast(im).enhance(1.10)
    return ImageEnhance.Color(im).enhance(1.18)


def arena(im, size, dark=0.62, blur=6):
    """Black & white, darker, softer, vignetted background."""
    bg = ImageOps.fit(im.convert("RGB"), size, Image.LANCZOS)
    bg = ImageOps.grayscale(bg).filter(ImageFilter.GaussianBlur(blur * K))
    bg = ImageEnhance.Contrast(bg).enhance(1.15)
    bg = ImageEnhance.Brightness(bg).enhance(dark).convert("RGB")
    return vignette(bg)


def knock_out(im, alpha, grow=41):
    """Remove the player from the background plate (else the blurred white jersey glows around him):
    fill a grown mask with the plate's own dark tone before it gets blurred."""
    m = alpha.filter(ImageFilter.MaxFilter(grow))
    arr = np.asarray(im).astype(np.float32)
    keep = np.asarray(m) < 32
    tone = np.median(arr[keep], axis=0) if keep.any() else np.zeros(3)
    fill = Image.new("RGB", im.size, tuple(int(v) for v in tone))
    return Image.composite(fill, im, m.filter(ImageFilter.GaussianBlur(grow / 2)))


def vignette(im, strength=0.55):
    w, h = im.size
    y, x = np.ogrid[:h, :w]
    d = np.sqrt(((x - w / 2) / (w / 2)) ** 2 + ((y - h / 2) / (h / 2)) ** 2) / 1.42
    v = 1 - strength * np.clip(d, 0, 1) ** 1.8
    a = np.asarray(im).astype(np.float32) * v[..., None]
    return Image.fromarray(a.clip(0, 255).astype("uint8"))


def shadow(alpha, blur=28, opacity=0.75):
    a = alpha.filter(ImageFilter.GaussianBlur(blur * K)).point(lambda v: int(v * opacity))
    s = Image.new("RGBA", alpha.size, (0, 0, 0, 0))
    s.putalpha(a)
    return s


def frame_window(alpha, keep, cx, fill=0.98, aspect=W / H):
    """Window (in image px) that shows the top `keep` of the person, face at cx, filling the height."""
    a = np.asarray(alpha) > 128
    ys, xs = np.nonzero(a)
    top, bot = ys.min(), ys.max()
    vis = (bot - top) * keep
    head = a[top:int(top + (bot - top) * 0.22)]
    hx = np.nonzero(head)[1].mean()
    wh = vis / fill
    ww = wh * aspect
    t = top - wh * 0.03
    l = hx - ww * cx
    return l, t, l + ww, t + wh


def check_head(im, alpha, name):
    """Warn when the face is low-res or out of focus: the two things that kill this style."""
    arr = np.asarray(alpha) > 128
    ys, xs = np.nonzero(arr)
    top, bot = ys.min(), ys.max()
    hb = int(top + (bot - top) * 0.22)
    cols = np.nonzero(arr[top:hb].any(axis=0))[0]
    head = im.crop((int(cols.min()), int(top), int(cols.max()) + 1, hb))
    g = ImageOps.grayscale(head)
    g = g.resize((max(1, round(g.width * 600 / g.height)), 600), Image.LANCZOS)
    lap = np.asarray(g.filter(ImageFilter.Kernel((3, 3), [0, 1, 0, 1, -4, 1, 0, 1, 0], 1, 128)), np.float32)
    sharp = float(lap.var())
    warn = []
    if head.height < 350:
        warn.append(f"head only {head.height} px tall in the photo: find a bigger photo (>= 350 px)")
    if sharp < 150:
        warn.append(f"face looks soft (sharpness {sharp:.0f} < 150): find an in-focus photo")
    print(f"  {name}: head {head.height} px, sharpness {sharp:.0f}")
    for w in warn:
        print(f"    ! {w}")


def cut(im, box, model):
    """Photo -> (RGB crop, alpha) around one player."""
    im = crop_box(im.convert("RGB"), box)
    small = im.copy()
    small.thumbnail((2048, 2048), Image.LANCZOS)
    a = mask_of(small, model).resize(im.size, Image.LANCZOS)
    return im, a


def splash(a):
    src = Image.open(a.photo).convert("RGB")
    im, crop_alpha = cut(src, a.box, a.model)
    check_head(im, crop_alpha, os.path.basename(a.photo))
    # the mask lives in full-photo coordinates, so the window can show the real arena around the box
    bx, by = 0, 0
    if a.box:
        l0, t0 = (float(v) for v in a.box.split(",")[:2])
        bx, by = int(l0 * src.width), int(t0 * src.height)
    alpha = Image.new("L", src.size, 0)
    alpha.paste(crop_alpha, (bx, by))
    l, t, r, b = frame_window(alpha, a.keep, a.cx)
    win = (int(l), int(t), int(r), int(b))
    # outside the photo: black (the vignette hides it); inside: the real photo
    pad = Image.new("RGB", (win[2] - win[0], win[3] - win[1]), (0, 0, 0))
    pad.paste(src, (-win[0], -win[1]))
    pal = Image.new("L", pad.size, 0)
    pal.paste(alpha, (-win[0], -win[1]))
    fg = pad.resize((WW, WH), Image.LANCZOS)
    fa = pal.resize((WW, WH), Image.LANCZOS)
    # background: the photo itself (outside the window too) so the arena stays real
    canvas = arena(knock_out(pad, pal), (WW, WH)).convert("RGBA")
    canvas.alpha_composite(shadow(fa))
    subj = pop(fg, K)
    subj.putalpha(fa)
    canvas.alpha_composite(subj)
    finish(canvas, a.out, [fa])


def group(a):
    photos = a.photos
    boxes = [getattr(a, f"box{i + 1}", None) for i in range(len(photos))]
    n = len(photos)
    if not 2 <= n <= 5:
        sys.exit("group takes 2-5 photos")
    hero = n // 2
    layout = {2: [(0.28, 1.0), (0.72, 1.0)],
              3: [(0.18, 0.86), (0.50, 1.0), (0.82, 0.86)],
              4: [(0.12, 0.80), (0.38, 0.95), (0.62, 0.95), (0.88, 0.80)],
              5: [(0.10, 0.76), (0.30, 0.88), (0.50, 1.0), (0.70, 0.88), (0.90, 0.76)]}[n]
    bgsrc = Image.open(a.bg or photos[hero]).convert("RGB")
    canvas = arena(bgsrc, (WW, WH), dark=0.45, blur=12).convert("RGBA")
    # draw back to front: outermost first, hero last
    order = sorted(range(n), key=lambda i: layout[i][1])
    alphas = []
    for i in order:
        x, s = layout[i]
        p = Image.open(photos[i])
        if p.mode == "RGBA":
            im, al = p.convert("RGB"), p.getchannel("A")
        else:
            im, al = cut(p, boxes[i], a.model)
        check_head(im, al, os.path.basename(photos[i]))
        arr = np.asarray(al) > 128
        ys, xs = np.nonzero(arr)
        top, bot = ys.min(), ys.max()
        head = arr[top:int(top + (bot - top) * 0.22)]
        hx = np.nonzero(head)[1].mean()
        vis = (bot - top) * a.keep
        target = WH * 0.97 * s            # visible part (head -> keep) height on the canvas
        k = target / vis
        im2 = im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS)
        al2 = al.resize(im2.size, Image.LANCZOS)
        ox = int(x * WW - hx * k)
        oy = int(WH - target - top * k + WH * 0.03 * (1 - s) * 4)
        layer_a = Image.new("L", (WW, WH), 0)
        layer_a.paste(al2, (ox, oy))
        layer = Image.new("RGB", (WW, WH))
        layer.paste(pop(im2, K), (ox, oy))
        canvas.alpha_composite(shadow(layer_a, blur=22, opacity=0.85))
        lr = layer.convert("RGBA")
        lr.putalpha(layer_a)
        canvas.alpha_composite(lr)
        alphas.append(layer_a)
    finish(canvas, a.out, alphas)


def finish(canvas, out, alphas):
    im = canvas.convert("RGB").resize((W, H), Image.LANCZOS)
    im = im.filter(ImageFilter.UnsharpMask(radius=0.8, percent=60, threshold=1))
    im.save(out, quality=95)
    cover = max(float((np.asarray(x) > 128).mean()) for x in alphas)
    # preview: how it reads at the size YouTube shows it in search/home (320x180) and on mobile (~168x94)
    prev = Image.new("RGB", (W + 20 + 320, H), (30, 30, 30))
    prev.paste(im, (0, 0))
    prev.paste(im.resize((320, 180), Image.LANCZOS), (W + 20, 0))
    prev.paste(im.resize((168, 94), Image.LANCZOS), (W + 20, 200))
    prev.save(os.path.splitext(out)[0] + "_check.jpg", quality=90)
    print(f"{out}  hero covers {cover:.0%} of the frame" + ("  ! under 30 %: crop tighter (--keep lower)" if cover < 0.30 else ""))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="mode", required=True)
    s = sub.add_parser("splash")
    s.add_argument("photo"); s.add_argument("out")
    s.add_argument("--box"); s.add_argument("--keep", type=float, default=0.62)
    s.add_argument("--cx", type=float, default=0.5)
    s.add_argument("--model", default="birefnet-portrait")
    g = sub.add_parser("group")
    g.add_argument("out"); g.add_argument("photos", nargs="+")
    g.add_argument("--bg"); g.add_argument("--keep", type=float, default=0.55)
    g.add_argument("--model", default="birefnet-portrait")
    for i in range(1, 6):
        g.add_argument(f"--box{i}")
    a = ap.parse_args()
    splash(a) if a.mode == "splash" else group(a)


if __name__ == "__main__":
    main()
