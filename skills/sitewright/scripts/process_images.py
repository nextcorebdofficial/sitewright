#!/usr/bin/env python3
"""Cut a flat background out of an image, or make web-sized WebP copies. Needs Pillow.

  process_images.py cutout IN OUT.png [--tolerance 60]
  process_images.py web SRC_DIR OUT_DIR [--max-width 1920] [--quality 82]
"""
import argparse
import sys
from pathlib import Path

try:
    from PIL import Image, ImageChops, ImageDraw, ImageFilter
except ImportError:
    sys.exit("Pillow is required: pip install pillow")

IMAGE_TYPES = {".png", ".jpg", ".jpeg", ".webp"}


def cutout(src, dst, tolerance):
    """Remove the background connected to the border, so same-coloured areas inside the subject stay."""
    if Path(dst).suffix.lower() not in {".png", ".webp"}:
        sys.exit("Output must be .png or .webp to keep transparency.")
    img = Image.open(src).convert("RGBA")
    rgb = img.convert("RGB")
    w, h = rgb.size
    corners = [rgb.getpixel(p) for p in ((0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1))]
    bg = max(set(corners), key=corners.count)
    spread = max(max(abs(a - b) for a, b in zip(c, bg)) for c in corners)
    if spread > tolerance:
        sys.exit(f"Corners differ too much ({spread}); the background is not one flat colour.")

    # 255 where the pixel is close to the background colour.
    diff = ImageChops.difference(rgb, Image.new("RGB", rgb.size, bg))
    r, g, b = diff.split()
    far = ImageChops.lighter(ImageChops.lighter(r, g), b)
    near = far.point(lambda v: 255 if v <= tolerance else 0)

    # Flood from a padded border: only background touching the edge becomes 128.
    padded = Image.new("L", (w + 2, h + 2), 255)
    padded.paste(near, (1, 1))
    ImageDraw.floodfill(padded, (0, 0), 128)
    alpha = padded.crop((1, 1, w + 1, h + 1)).point(lambda v: 0 if v == 128 else 255)

    removed = alpha.histogram()[0] / (w * h)
    if removed < 0.01:
        sys.exit("Nothing was removed; check the background colour or raise --tolerance.")
    if removed > 0.99:
        sys.exit("Almost everything was removed; lower --tolerance or use a background the subject lacks.")

    # Shrink by one pixel to drop the colour fringe, then soften the edge.
    alpha = alpha.filter(ImageFilter.MinFilter(3)).filter(ImageFilter.GaussianBlur(0.6))
    img.putalpha(ImageChops.multiply(alpha, img.getchannel("A")))
    Path(dst).parent.mkdir(parents=True, exist_ok=True)
    img.save(dst)
    print(f"{dst}: background {bg} removed ({removed:.0%} of pixels). Look at the edges before using it.")


def web(src_dir, out_dir, max_width, quality):
    src, out = Path(src_dir), Path(out_dir)
    if not src.is_dir():
        sys.exit(f"Not a folder: {src}")
    out_resolved = out.resolve()
    files = [p for p in sorted(src.rglob("*"))
             if p.suffix.lower() in IMAGE_TYPES and out_resolved not in p.resolve().parents]
    targets = {}
    for p in files:
        target = out / p.relative_to(src).with_suffix(".webp")
        if target in targets:
            sys.exit(f"{targets[target]} and {p} would both write {target}; rename one.")
        targets[target] = p
    for target, p in targets.items():
        if target.resolve() == p.resolve():
            sys.exit(f"Output would overwrite the original: {p}. Use a different output folder.")
        img = Image.open(p)
        has_alpha = img.mode in ("RGBA", "LA") or "transparency" in img.info
        img = img.convert("RGBA" if has_alpha else "RGB")
        if img.width > max_width:
            img = img.resize((max_width, round(img.height * max_width / img.width)), Image.LANCZOS)
        target.parent.mkdir(parents=True, exist_ok=True)
        img.save(target, "WEBP", quality=quality, method=6)
        print(f"{target}  {img.width}x{img.height}  {p.stat().st_size // 1024} KB -> {target.stat().st_size // 1024} KB")
    print(f"{len(targets)} image(s) written.")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("cutout")
    c.add_argument("src")
    c.add_argument("dst")
    c.add_argument("--tolerance", type=int, default=60)
    w = sub.add_parser("web")
    w.add_argument("src")
    w.add_argument("out")
    w.add_argument("--max-width", type=int, default=1920)
    w.add_argument("--quality", type=int, default=82)
    a = ap.parse_args()
    if a.cmd == "cutout":
        cutout(a.src, a.dst, a.tolerance)
    else:
        web(a.src, a.out, a.max_width, a.quality)


if __name__ == "__main__":
    main()
