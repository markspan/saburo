"""Digitise a pen tracing photographed next to two steel rulers.

Turns ``data/tracings/original_end_frame.jpg`` (the 220 insert stood on its
end frame, pressure plate face on the paper edge, outline traced in blue
ballpoint, 2026-11-26) into ``data/frame_original.csv``: rows of
(z, y_min, y_max), the same format as the cover profiles, so
``saburo.profile_polygon`` reads it.

Method, all in photo pixels first:

1. Blue ink: pixels clearly bluer than red and green.
2. Paper edge: per photo row, the first green (cutting mat) pixel right of
   the paper; a straight line fitted through those is z = 0.
3. Scale: the 50 and 100 mm marks on each ruler (read off the photo by eye,
   ``SCALE_MARKS``). The horizontal ruler scales z, the vertical one y.
4. Every ink pixel gets z = distance behind the paper edge and y = position
   along it. The ink is binned in z rows of ``ROW`` mm; the outermost ink in
   each row is the outline. The arrow drawn beside the outline is masked out.
5. The ballpoint's line runs outside the part: the outline polygon is shrunk
   by ``PEN_R`` (ASSUMED half the tip's offset) and resampled into rows.
6. y is centred on the outline's mid-width, so the model can place the frame
   on the cover centre.

Run from the repository root:  ``python tools/digitise_tracing.py``.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image
from shapely.geometry import LineString, Polygon

ROOT = Path(__file__).resolve().parent.parent
PHOTO = ROOT / "data" / "tracings" / "original_end_frame.jpg"
OUT = ROOT / "data" / "frame_original.csv"

# Ruler marks read off the photo: (pixel at 50 mm, pixel at 100 mm).
SCALE_MARKS = {"z": (840.0, 1629.0),   # horizontal ruler, photo x
               "y": (1405.0, 622.0)}   # vertical ruler, photo y
ARROW_MASK_Y = 600     # px: ink above this photo row is the drawn arrow
PEN_R = 0.4            # mm: ASSUMED offset of the pen line outside the part
ROW = 0.5              # mm: row pitch of the output, as the cover profiles
MIN_ROW_PX = 3         # ink pixels needed for a row to count


def px_per_mm(axis: str) -> float:
    """Scale along one photo axis from its ruler's 50 and 100 mm marks."""
    a, b = SCALE_MARKS[axis]
    return abs(b - a) / 50.0


def blue_ink(rgb: np.ndarray) -> np.ndarray:
    """(N, 2) photo (x, y) of the ballpoint ink."""
    r, g, b = (rgb[..., i].astype(int) for i in range(3))
    mask = (b - r > 40) & (b - g > 30) & (b > 100)
    ys, xs = np.nonzero(mask)
    keep = ys > ARROW_MASK_Y
    return np.c_[xs[keep], ys[keep]].astype(float)


def paper_edge(rgb: np.ndarray, y_range: tuple[int, int]) -> np.poly1d:
    """Photo x of the paper edge as a function of photo y (fitted line)."""
    r, g, b = (rgb[..., i].astype(int) for i in range(3))
    mat = (g - r > 40) & (g - b > -10) & (g > 80)
    ys = np.arange(*y_range, 10)
    xs = []
    for y in ys:
        row = mat[y, 900:1100]
        xs.append(900 + int(np.argmax(row)))
    return np.poly1d(np.polyfit(ys, xs, 1))


def outline_rows(ink_mm: np.ndarray) -> np.ndarray:
    """Outermost ink per z row: (z, y_min, y_max)."""
    z, y = ink_mm[:, 0], ink_mm[:, 1]
    rows = []
    for z0 in np.arange(0.0, z.max(), ROW):
        sel = (z >= z0) & (z < z0 + ROW)
        if sel.sum() >= MIN_ROW_PX:
            rows.append((z0 + ROW / 2, y[sel].min(), y[sel].max()))
    return np.array(rows)


def shrink(rows: np.ndarray, d: float) -> np.ndarray:
    """Shrink the outline by d (pen offset) and resample it into rows."""
    left = list(zip(rows[:, 1], rows[:, 0], strict=True))
    right = list(zip(rows[:, 2], rows[:, 0], strict=True))[::-1]
    poly = Polygon(left + right).buffer(-d, join_style="mitre")
    y0, z0, y1, z1 = poly.bounds
    out = []
    for z in np.arange(np.ceil(z0 / ROW) * ROW, z1, ROW):
        cut = poly.intersection(LineString([(y0 - 1, z), (y1 + 1, z)]))
        if not cut.is_empty:
            out.append((z, cut.bounds[0], cut.bounds[2]))
    return np.array(out)


def main() -> None:
    """Digitise the photo and write the profile CSV."""
    rgb = np.asarray(Image.open(PHOTO).convert("RGB"))
    ink = blue_ink(rgb)
    edge = paper_edge(rgb, (300, 1800))
    sz, sy = px_per_mm("z"), px_per_mm("y")
    # z: behind the paper edge, perpendicular to it (the edge is nearly vertical)
    tilt = np.arctan(edge.coeffs[0])
    z = (edge(ink[:, 1]) - ink[:, 0]) * np.cos(tilt) / sz
    y = ink[:, 1] / sy
    rows = outline_rows(np.c_[z, y])
    # the deepest rows are the back line seen edge-on; keep rows that span
    # most of the width (corners included)
    width = rows[:, 2] - rows[:, 1]
    rows = rows[width > 0.5 * width.max()]
    rows = shrink(rows, PEN_R)
    mid = np.median((rows[:, 1] + rows[:, 2]) / 2)
    rows[:, 1:] -= mid
    header = ("z_behind_film_plane_mm,y_min_mm,y_max_mm (original 220 insert end frame, "
              f"tools/digitise_tracing.py; pen offset {PEN_R} removed; y about the frame centre)")
    np.savetxt(OUT, rows, fmt="%.2f", delimiter=",", header=header)
    print(f"{OUT.name}: {len(rows)} rows, z {rows[0, 0]:.1f}..{rows[-1, 0]:.1f}, "
          f"width {np.max(rows[:, 2] - rows[:, 1]):.1f}, paper-edge tilt {np.degrees(tilt):.2f} deg")


if __name__ == "__main__":
    main()
