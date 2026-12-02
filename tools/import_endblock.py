"""Import the end-block outlines Mark drew in SolidCraft (``Bronica Trace.sc``).

Mark traced the original insert's end block in SolidCraft (2026-12-02) over
Saburo's body STL of 2026-11-27 and built one end block from it, the
"Spline sideblock +Y", mirrored for the other end. This script reads that
body from the design file and writes its three layers, as (y, z) outlines in
Saburo's own frame, to ``data/end_block_*.csv``:

* ``end_block_plate.csv``: the outer plate (its face towards the door, the
  front edge still at the seat's depth; ``Insert.end_plate`` cuts the relief),
* ``end_block_core.csv``: the core through the end wall's opening (the hole in
  that face where the core joins it),
* ``end_block_flange.csv``: the inner flange (its innermost face).

and prints the X positions of the faces, which ``Mech`` takes over.

The design file is a zip; ``cache/model.json`` and ``cache/bodies.bin`` hold
every body of the evaluated timeline in SolidCraft's tagged binary B-rep
(``SCBREP05``): dicts, lists, strings and float64s with type tags, decoded by
``decode``. The B-rep's edges are lines, non-rational B-splines and circles
(as rational B-splines); each face's outline is its edges sampled (``N``
points each), snapped onto the B-rep's vertices and polygonised.

Frames. The STL Mark imported is Saburo's body in its print pose (``on_bed``
with "-Z": turned 180 degrees about X, lowest point at z = 0, centred), then
turned 90 degrees about Z in his assembly. So a point (X, Y, Z) of his design
is Saburo's (x, y, z) = (Y, X + Y_SHIFT, Z_REAR - Z), with Z_REAR the body's
rear plane (37.7) and Y_SHIFT the centre of the body's Y extent at the time
(0.455). The "+Y" block is Saburo's +X end.

Run from the repository root:
``python tools/import_endblock.py "C:/Users/mmspa/Desktop/bronica/Bronica Trace.sc"``
(any copy of the file will do).
"""

from __future__ import annotations

import json
import struct
import sys
import zipfile
from pathlib import Path

import numpy as np
from shapely.geometry import LineString, Polygon
from shapely.ops import polygonize, unary_union

ROOT = Path(__file__).resolve().parent.parent
BODY = "Spline sideblock +Y"
Z_REAR = 37.7       # Saburo's rear plane when the STL was made (print pose z = 0)
Y_SHIFT = 0.455     # centre of the body's Y extent then (-36.49 .. 37.40)
N = 120             # samples per edge
SIMPLIFY = 0.005    # mm: outline simplification tolerance


def decode(buf: bytes, i: int = 0):
    """One value of SolidCraft's tagged binary serialisation at ``i``."""
    t = buf[i]
    i += 1
    if t == 0x08:                                   # dict: count, then (key, value) pairs
        n, = struct.unpack_from("<I", buf, i)
        i += 4
        out = {}
        for _ in range(n):
            kl, = struct.unpack_from("<I", buf, i)
            i += 4
            key = buf[i:i + kl].decode()
            i += kl
            out[key], i = decode(buf, i)
        return out, i
    if t == 0x07:                                   # list: count, then values
        n, = struct.unpack_from("<I", buf, i)
        i += 4
        out = []
        for _ in range(n):
            v, i = decode(buf, i)
            out.append(v)
        return out, i
    if t == 0x06:                                   # string
        n, = struct.unpack_from("<I", buf, i)
        return buf[i + 4:i + 4 + n].decode("utf-8", "replace"), i + 4 + n
    if t == 0x05:                                   # float64
        return struct.unpack_from("<d", buf, i)[0], i + 8
    if t in (0x03, 0x04):                           # int64 / uint64
        return struct.unpack_from("<q" if t == 0x03 else "<Q", buf, i)[0], i + 8
    if t == 0x00:
        return None, i
    if t in (0x01, 0x02):                           # bool
        return t == 0x02, i
    raise ValueError(f"unknown tag {t:#x} at byte {i - 1}")


def load_body(path: Path, name: str) -> dict:
    """The B-rep solid of body ``name`` as the design's timeline ends."""
    with zipfile.ZipFile(path) as z:
        model = json.loads(z.read("cache/model.json"))
        blob = z.read("cache/bodies.bin")
    bodies = model["model"]["model_bodies"]
    final = {b for b, _ in model["model"]["states"][-1]["bodies"]}
    index = max(b["body"] for b in bodies if b["name"] == name and
                (b["body"] in final or b["body"] == max(x["body"] for x in bodies if x["name"] == name)))
    off, n = model["slices"][index]
    data = blob[off:off + n]
    if data[:8] != b"SCBREP05":
        raise ValueError(f"body {name}: not an SCBREP05 B-rep")
    return decode(data, 8)[0]["solid"]


def _basis(knots: np.ndarray, deg: int, t: float) -> np.ndarray:
    """B-spline basis functions at t (Cox-de Boor; the last span closed)."""
    k = knots
    N0 = np.array([1.0 if (k[i] <= t < k[i + 1]) or (t == k[-1] and k[i] < t <= k[i + 1]) else 0.0
                   for i in range(len(k) - 1)])
    for d in range(1, deg + 1):
        nxt = np.zeros(len(N0) - 1)
        for i in range(len(nxt)):
            a = (t - k[i]) / (k[i + d] - k[i]) * N0[i] if k[i + d] > k[i] else 0.0
            b = (k[i + d + 1] - t) / (k[i + d + 1] - k[i + 1]) * N0[i + 1] if k[i + d + 1] > k[i + 1] else 0.0
            nxt[i] = a + b
        N0 = nxt
    return N0


def sample_edge(edge: dict) -> np.ndarray:
    """``N`` points along a B-rep edge, (N, 3)."""
    c = edge["curve"]
    t0, t1 = edge["interval"]
    if c["kind"] == "line":
        a, b = np.array(c["start"]), np.array(c["end"])
        return np.array([a + (b - a) * t for t in np.linspace(t0, t1, N)])
    if c["kind"] == "spline":
        P, k = np.array(c["points"], float), np.array(c["knots"], float)
        deg = len(k) - len(P) - 1
        return np.array([_basis(k, deg, t) @ P for t in np.linspace(t0, t1, N)])
    nurbs = edge.get("nurbs") or c.get("nurbs")      # circles: as rational B-splines
    H, k = np.array(nurbs["homogeneous"], float), np.array(nurbs["knots"], float)
    deg = len(k) - len(H) - 1
    out = []
    for t in np.linspace(k[0], k[-1], N):
        b = _basis(k, deg, t) * H[:, 3]
        out.append(b @ (H[:, :3] / H[:, 3:4]) / b.sum())
    return np.array(out)


def face_polygons(solid: dict, face: int) -> list[Polygon]:
    """The regions a planar face's loops bound, in Saburo's (y, z), largest first."""
    verts = [np.array(v["point"]) for v in solid["vertices"]]
    lines = []
    for e in solid["edges"]:
        if not any(u["face"] == face for u in e["uses"]):
            continue
        p = sample_edge(e)
        for end in (0, -1):                          # exact ends: the loops close
            p[end] = min((verts[i] for i in e["vertices"]), key=lambda v: np.linalg.norm(v - p[end]))
        yz = np.c_[p[:, 0] + Y_SHIFT, Z_REAR - p[:, 2]]
        lines.append(LineString(np.round(yz, 6)))
    polys = [q.simplify(SIMPLIFY) for q in polygonize(unary_union(lines))]
    return sorted(polys, key=lambda q: -q.area)


def x_faces(solid: dict) -> dict[float, int]:
    """Planar faces square to the block's thickness: Saburo x (Mark's Y) -> face."""
    out = {}
    for i, f in enumerate(solid["faces"]):
        s = f["surface"]
        if s["kind"] == "plane" and abs(abs(np.cross(s["u_axis"], s["v_axis"])[1]) - 1) < 1e-9:
            out[round(s["origin"][1], 4)] = i
    return dict(sorted(out.items()))


def write(name: str, poly: Polygon) -> None:
    pts = np.array(poly.exterior.coords)[:-1]
    if Polygon(pts).exterior.is_ccw is False:
        pts = pts[::-1]
    np.savetxt(ROOT / "data" / f"{name}.csv", pts, delimiter=",", fmt="%.4f", header="y,z", comments="")
    print(f"  data/{name}.csv: {len(pts)} points, y {poly.bounds[0]:.2f}..{poly.bounds[2]:.2f}, "
          f"z {poly.bounds[1]:.2f}..{poly.bounds[3]:.2f}")


def main(path: Path) -> None:
    solid = load_body(path, BODY)
    faces = x_faces(solid)   # {35.5: flange, 36.5: ring, 37.5: plate inside, 39.0: seat step, 43.5: outside}
    xs = list(faces)
    print(f"{BODY}: faces square to X at x = {xs}")
    plate_in = face_polygons(solid, faces[xs[2]])    # the plate's inside: its outline, less the core's footprint
    plate = unary_union(plate_in)                    # holes filled: the plate's full outline
    core = plate_in[1] if len(plate_in) > 1 else None
    flange = face_polygons(solid, faces[xs[0]])[0]
    write("end_block_plate", Polygon(plate.exterior))
    if core is None:
        raise ValueError("no core found on the plate's inside face")
    write("end_block_core", core)
    write("end_block_flange", flange)
    print(f"Mech: flange {xs[0]:g}..{xs[1]:g}, core (slot) {xs[1]:g}..{xs[2]:g}, plate {xs[2]:g}..{xs[-1]:g}"
          f" (seat to {xs[3]:g}) -> end_gap {2 * xs[2]:g}, slot_w {xs[2] - xs[1]:g}, flange_t {xs[1] - xs[0]:g},"
          f" end_plate_out {xs[-1] - xs[2]:g}, end_seat_w {xs[3] - xs[2]:g}")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
