"""Cut a maker's photo out of its ground and crop it to the product. Alpha only: the product's pixels stay as they are.

    python cutout.py <photo> <out.png> [--tol 18] [--floor 0]

A photo that already has transparency keeps it; --floor N also drops what is fainter than N (a baked glow or shadow).
A photo on a plain light ground loses the ground that touches the border (within --tol of its colour) and the
closed pockets of pure ground inside the product (between a chair's legs, behind a temple)."""
import sys
import numpy as np
from PIL import Image, ImageFilter
from scipy import ndimage

args = sys.argv[1:]
opt = {"--tol": 18, "--floor": 0}
for k in list(opt):
    if k in args: i = args.index(k); opt[k] = int(args[i + 1]); del args[i:i + 2]
src, dst = args
im = Image.open(src)
if "A" in im.getbands():
    im = im.convert("RGBA"); a = np.asarray(im)[..., 3].copy()
    if opt["--floor"]: a[a < opt["--floor"]] = 0
    alpha = Image.fromarray(a)
else:
    im = im.convert("RGB"); px = np.asarray(im).astype(np.int16)
    edge = np.concatenate([px[0], px[-1], px[:, 0], px[:, -1]]); ground = np.median(edge, axis=0)
    d = np.abs(px - ground).max(axis=2)
    lab, n = ndimage.label(d <= opt["--tol"])
    border = np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))
    bg = np.isin(lab, border[border > 0])
    area = ndimage.sum(np.ones_like(d), lab, range(1, n + 1)); med = ndimage.median(d, lab, range(1, n + 1))
    pockets = [i + 1 for i in range(n) if (i + 1) not in border and area[i] >= 400 and med[i] <= 3]
    bg |= np.isin(lab, pockets)
    alpha = Image.fromarray((~bg * 255).astype(np.uint8)).filter(ImageFilter.MinFilter(3)).filter(ImageFilter.GaussianBlur(0.7))
    im = im.convert("RGBA")
im.putalpha(alpha)
box = alpha.point(lambda v: 255 if v > 24 else 0).getbbox()
im.crop(box).save(dst)
print(dst, im.crop(box).size, "from", im.size)
