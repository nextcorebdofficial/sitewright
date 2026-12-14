#!/usr/bin/env python3
"""Split one generated product sheet (a grid of pictures) into web-sized WebP files. Needs Pillow.

  slice_sheet.py sheet.png OUT_DIR --cols 3 --rows 2 --names bread,bun,tart,...

One sheet costs one image generation and keeps light and background consistent across products.
"""
import argparse
import sys
from pathlib import Path

try:
    from PIL import Image
except ImportError:
    sys.exit("Pillow is required: pip install pillow")


def widen(cell, new_width):
    """Add background at the sides by stretching the edge columns, so tall items are not cut."""
    pad = (new_width - cell.width) // 2
    canvas = Image.new("RGB", (new_width, cell.height))
    canvas.paste(cell.crop((0, 0, 1, cell.height)).resize((pad, cell.height)), (0, 0))
    rest = new_width - pad - cell.width
    canvas.paste(cell.crop((cell.width - 1, 0, cell.width, cell.height)).resize((rest, cell.height)), (pad + cell.width, 0))
    canvas.paste(cell, (pad, 0))
    return canvas


def slice_sheet(sheet, out, cols, rows, names, aspect=4 / 3, width=640, inset=0.015, contain=False):
    if len(names) != cols * rows:
        raise ValueError(f"need {cols * rows} names, got {len(names)}")
    image = Image.open(sheet).convert("RGB")
    cell_w, cell_h = image.width / cols, image.height / rows
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    written = []
    for i, name in enumerate(names):
        if not name or Path(name).name != name:
            raise ValueError(f"not a plain file name: {name!r}")
        x, y = (i % cols) * cell_w, (i // cols) * cell_h
        # The inset removes the gap lines between cells.
        cell = image.crop((round(x + cell_w * inset), round(y + cell_h * inset),
                           round(x + cell_w * (1 - inset)), round(y + cell_h * (1 - inset))))
        if contain and cell.width / cell.height < aspect:
            cell = widen(cell, round(cell.height * aspect))
        w, h = cell.size
        if w / h > aspect:
            w = round(h * aspect)
        else:
            h = round(w / aspect)
        left, top = (cell.width - w) // 2, (cell.height - h) // 2
        cell = cell.crop((left, top, left + w, top + h))
        path = out / f"{name}.webp"
        cell.resize((width, round(width / aspect)), Image.LANCZOS).save(path, quality=80, method=6)
        written.append(path)
    return written


def ratio(text):
    a, _, b = text.partition(":")
    return float(a) / float(b or 1)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("sheet")
    parser.add_argument("out")
    parser.add_argument("--cols", type=int, required=True)
    parser.add_argument("--rows", type=int, required=True)
    parser.add_argument("--names", required=True, help="comma separated, left to right, top to bottom")
    parser.add_argument("--aspect", type=ratio, default=4 / 3, help="for example 4:3 or 1:1")
    parser.add_argument("--width", type=int, default=640)
    parser.add_argument("--inset", type=float, default=0.015, help="share of each cell trimmed per side")
    parser.add_argument("--contain", action="store_true", help="extend the background sideways instead of cutting tall items")
    a = parser.parse_args(argv)
    try:
        for path in slice_sheet(a.sheet, a.out, a.cols, a.rows, [n.strip() for n in a.names.split(",")],
                                a.aspect, a.width, a.inset, a.contain):
            print(path)
    except (OSError, ValueError) as error:
        sys.exit(str(error))


if __name__ == "__main__":
    main()
