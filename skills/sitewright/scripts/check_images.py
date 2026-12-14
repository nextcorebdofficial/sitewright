#!/usr/bin/env python3
"""Inventory images and catch the usual problems. Needs Pillow.

  check_images.py DIR                  table: size, transparency, weight, warnings
  check_images.py layers DIR [--out F] verify layers share a canvas and stack them into one preview
"""
import argparse
import sys
from pathlib import Path

try:
    from PIL import Image
except ImportError:
    sys.exit("Pillow is required: pip install pillow")

IMAGE_TYPES = {".png", ".jpg", ".jpeg", ".webp", ".gif"}


def transparency(img):
    rgba = img.convert("RGBA")
    hist = rgba.getchannel("A").histogram()
    return hist[0] / (rgba.width * rgba.height)


def painted_checkerboard(img):
    """True when the top-left area alternates between two light greys, i.e. a fake transparency grid."""
    if transparency(img) > 0:
        return False
    w = min(128, img.width)
    h = min(128, img.height)
    patch = img.convert("RGB").crop((0, 0, w, h))
    greys = {}
    pixels = [patch.getpixel((x, y)) for y in range(h) for x in range(w)]
    for r, g, b in pixels:
        if max(r, g, b) - min(r, g, b) <= 6 and r >= 180:
            key = round(r / 8)
            greys[key] = greys.get(key, 0) + 1
    top = sorted(greys.items(), key=lambda kv: kv[1], reverse=True)[:2]
    if len(top) < 2:
        return False
    (k1, n1), (k2, n2) = top
    if abs(k1 - k2) < 2 or min(n1, n2) / len(pixels) < 0.3:
        return False
    # A checkerboard flips many times along a row; a two-tone split flips once.
    row = [round(patch.getpixel((x, 2))[0] / 8) for x in range(w)]
    light = [abs(v - max(k1, k2)) <= 1 for v in row]
    return sum(a != b for a, b in zip(light, light[1:])) >= 4


def images(folder):
    root = Path(folder)
    if not root.is_dir():
        sys.exit(f"Not a folder: {root}")
    found = sorted(p for p in root.rglob("*") if p.suffix.lower() in IMAGE_TYPES)
    if not found:
        sys.exit(f"No images in {root}")
    return root, found


def inventory(folder):
    root, found = images(folder)
    problems = 0
    print("| file | size | transparent | KB | warnings |")
    print("|---|---|---|---|---|")
    for p in found:
        warnings = []
        try:
            img = Image.open(p)
            img.load()
        except OSError as e:
            print(f"| {p.relative_to(root).as_posix()} | - | - | - | unreadable: {e} |")
            problems += 1
            continue
        clear = transparency(img)
        kb = p.stat().st_size // 1024
        if painted_checkerboard(img):
            warnings.append("painted checkerboard, not real transparency")
        if kb > 500:
            warnings.append("heavy for web")
        if " " in p.name or not p.name.isascii():
            warnings.append("rename: spaces or non-ASCII")
        problems += bool(warnings)
        print(f"| {p.relative_to(root).as_posix()} | {img.width}x{img.height} | {clear:.0%} | {kb} | {'; '.join(warnings)} |")
    print(f"\n{len(found)} image(s), {problems} with warnings.")
    return 0


def layers(folder, out):
    root, found = images(folder)
    out_path = Path(out) if out else root.parent / f"{root.name}-composite.png"
    found = [p for p in found if p.resolve() != out_path.resolve()]
    if not found:
        sys.exit("No layer images found.")
    loaded = [(p, Image.open(p).convert("RGBA")) for p in found]
    sizes = {img.size for _, img in loaded}
    failed = False
    for p, img in loaded:
        clear = transparency(img)
        box = img.getchannel("A").getbbox()
        note = ""
        if clear == 0:
            note, failed = "FAIL opaque (no transparency)", True
        elif box is None:
            note, failed = "FAIL empty", True
        print(f"{p.name}: {img.width}x{img.height}, content box {box} {note}")
    if len(sizes) > 1:
        print(f"FAIL canvas sizes differ: {sorted(sizes)}")
        return 1
    canvas = Image.new("RGBA", loaded[0][1].size, (0, 0, 0, 0))
    for _, img in loaded:  # filename order: 01 is the bottom layer
        canvas.alpha_composite(img)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_path)
    print(f"Composite written to {out_path}. Compare it with the original: matching size does not prove alignment.")
    return 1 if failed else 0


def main():
    args = sys.argv[1:]
    if args[:1] == ["layers"]:
        ap = argparse.ArgumentParser(prog="check_images.py layers")
        ap.add_argument("folder")
        ap.add_argument("--out")
        a = ap.parse_args(args[1:])
        sys.exit(layers(a.folder, a.out))
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("folder")
    sys.exit(inventory(ap.parse_args(args).folder))


if __name__ == "__main__":
    main()
