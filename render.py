#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
#
# Saburo: preview renders.
# Copyright (C) 2026 Mark Span
"""
Quick-look PNGs of the Saburo model, for checking a change by eye.

* ``out/preview_iso.png``: shaded rear three-quarter view of every part and
  the dummy cassette, body translucent.
* ``out/preview_section.png``: two XZ sections, one through the film path
  (y = 0, with the computed film line in green) and one through both knob
  shafts (the advance axis), with the shell and cover obstacle in red.
* ``out/preview_endplate.png``: the +X end plate cut through its plug (inside
  the door, with the door swinging open about either hinge) and through the
  plate (against the traced original end frame and cover).

The views are matplotlib renderings of tessellated parts: good enough to see
layout and clearances, not photorealistic. Exact numbers come from
``python saburo.py`` (``out/report.json``).

Usage: ``python render.py``
"""
from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import trimesh
from matplotlib.collections import PolyCollection
from mpl_toolkits.mplot3d.art3d import Poly3DCollection

import cadquery as cq
from saburo import PRINT_UP, Insert, Layout, Params, print_overhangs, profile_polygon

OUT = Path(__file__).with_name("out")
DEFAULT_COLOUR = "#e08a2c"                      # printed mechanism parts
COLOURS = {"body": "#5b6170", "pressure_plate": "#222222", "plate_carrier": "#888888",
           "DUMMY_cassette": "#3a7bd5", "DUMMY_takeup_full": "#9fc5ff", "DUMMY_shell_cover": "#c0392b"}
TESSELLATION = (0.05, 0.3)                      # linear (mm) and angular (rad) tolerance
PLUG_CUT_X = 36.0                               # through the +X plug, inside the door
PLATE_CUT_X = 40.0                              # through the +X plate, past the door's end


def tessellate(wp: cq.Workplane) -> trimesh.Trimesh:
    """Triangle mesh of a part, for shading and fast planar sections."""
    vertices, faces = wp.val().tessellate(*TESSELLATION)
    return trimesh.Trimesh([(q.x, q.y, q.z) for q in vertices], faces, process=True)


def render_iso(meshes: dict[str, trimesh.Trimesh], path: Path) -> None:
    """Shaded rear 3/4 view. The shell/cover obstacle and the full take-up
    roll are left out so the mechanism stays visible."""
    fig = plt.figure(figsize=(11, 8), dpi=130)
    ax = fig.add_subplot(111, projection="3d")
    light = np.array([0.4, -0.5, 0.8])
    light /= np.linalg.norm(light)
    for name, m in meshes.items():
        if name in ("DUMMY_shell_cover", "DUMMY_takeup_full"):
            continue
        base = np.array(matplotlib.colors.to_rgb(COLOURS.get(name, DEFAULT_COLOUR)))
        shade = 0.45 + 0.55 * np.clip(m.face_normals @ light, 0, 1)      # Lambert, with ambient
        rgb = np.clip(base[None, :] * shade[:, None], 0, 1)
        alpha = 0.3 if name == "body" else 1.0
        ax.add_collection3d(Poly3DCollection(m.triangles, facecolors=np.c_[rgb, np.full(len(rgb), alpha)],
                                             linewidths=0))
    ax.set_xlim(-48, 48)
    ax.set_ylim(-48, 48)
    ax.set_zlim(-2, 46)
    ax.set_box_aspect((96, 96, 48))
    ax.view_init(elev=35, azim=-60)
    ax.set_xlabel("X film path")
    ax.set_ylabel("Y")
    ax.set_zlabel("Z rear")
    ax.set_title("Saburo v1, rear 3/4 view (body translucent, blue = dummy cassette)")
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def render_sections(meshes: dict[str, trimesh.Trimesh], layout: Layout, path: Path) -> None:
    """Two XZ sections: the film path at y = 0 and the gear trains on the
    advance axis (the rewind axis is 0.14 mm away, so it shows too)."""
    y_gears = layout.advance_axis[0]
    cuts = ((0.0, "film path, y = 0"), (y_gears, f"gear trains, y = {y_gears:.0f}"))
    fig, axs = plt.subplots(2, 1, figsize=(11, 10), dpi=130)
    for ax, (y, title) in zip(axs, cuts, strict=True):
        for name, m in meshes.items():
            sec = m.section(plane_origin=(0, y, 0), plane_normal=(0, 1, 0))
            if sec is None:
                continue
            alpha = 0.25 if name == "DUMMY_shell_cover" else (0.45 if name == "DUMMY_takeup_full" else 0.9)
            for loop in sec.discrete:
                ax.fill(loop[:, 0], loop[:, 2], color=COLOURS.get(name, DEFAULT_COLOUR), alpha=alpha, lw=0.3, ec="k")
        if y == 0.0:
            film, _ = layout.film_path()
            ax.plot([q[0] for q in film], [q[1] for q in film], c="lime", lw=1.4)
        ax.axhline(0, c="grey", lw=0.5, ls=":")                            # film plane
        ax.set_aspect("equal")
        ax.set_xlim(-48, 48)
        ax.set_ylim(-3, 46)
        ax.set_title(f"XZ section, {title} (green: film; red: shell and cover)")
        ax.set_xlabel("X (mm)   take-up  <-  aperture  ->  cassette")
        ax.set_ylabel("Z behind film plane (mm)")
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def _outline(ax, pts, **style) -> None:
    """Draw a closed (y, z) polygon."""
    a = np.asarray(pts)
    ax.plot(np.r_[a[:, 0], a[0, 0]], np.r_[a[:, 1], a[0, 1]], **style)


def render_end_plate(body: trimesh.Trimesh, ins: Insert, path: Path) -> None:
    """Two YZ sections of the +X end plate.

    Left, through the plug: the door's inside, its sheet turned open every
    few degrees about either hinge, and the plug, which must stay clear of
    all of them. Right, through the plate: the original insert's traced end
    frame and the cover's outer trace, for size.
    """
    fig, axes = plt.subplots(1, 2, figsize=(14, 7), dpi=130)
    _, sheet = ins.door_section()
    s = ins.p.shell
    for ax, x in zip(axes, (PLUG_CUT_X, PLATE_CUT_X), strict=True):
        sec = body.section(plane_origin=(x, 0, 0), plane_normal=(1, 0, 0))
        for loop in sec.discrete:
            ax.fill(loop[:, 1], loop[:, 2], color=COLOURS["body"], alpha=0.8, lw=0.3, ec="k")
        ax.set_aspect("equal")
        ax.grid(alpha=0.3)
        ax.set_xlabel("Y (mm)")
        ax.set_ylabel("Z behind film plane (mm)")
    ax = axes[0]
    for side, colour in ((1, "tab:green"), (-1, "tab:purple")):
        for i, q in enumerate(ins.door_swing(sheet, side, 3.0)[:10]):
            ax.plot(*q.exterior.xy, c=colour, lw=0.4, label=f"door opening, hinge {'+' if side > 0 else '-'}Y"
                    if i == 1 else None)
    _outline(ax, list(sheet.exterior.coords), c="tab:blue", lw=1.2, label=f"door end, closed ({s.cover_t} sheet)")
    ax.set_title(f"x = {PLUG_CUT_X:g}: plug inside the door")
    ax.legend(loc="lower center", fontsize=8)
    ax = axes[1]
    frame = [(y + s.cover_centre_y, z) for y, z in profile_polygon("frame_original", 40.0, 0.0)]
    _outline(ax, frame, c="tab:red", lw=1.2, ls="--", label="original end frame (traced)")
    _outline(ax, profile_polygon("cover_outer", 40.0, 0.0), c="tab:orange", lw=1.0, label="cover outer (traced)")
    ax.set_title(f"x = {PLATE_CUT_X:g}: plate past the door's end")
    ax.legend(loc="lower center", fontsize=8)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def render_print(body: trimesh.Trimesh, solid: cq.Shape, path: Path) -> None:
    """Plan of the body as it prints, rear plane on the bed, seen through
    from above. Red: what needs support (``saburo.print_overhangs``: faces
    steeper than 45 degrees off the bed; round holes arch over and are left
    out), labelled with its height above the bed."""
    up = np.array(PRINT_UP)
    bed = (body.vertices @ up).min()
    fig, ax = plt.subplots(figsize=(11, 9), dpi=130)
    ax.add_collection(PolyCollection(body.triangles[..., :2], facecolors="0.85", edgecolors="none"))
    for _, tri in print_overhangs(solid):
        ax.add_collection(PolyCollection(tri[..., :2], facecolors="tab:red", edgecolors="none"))
        area = np.linalg.norm(np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]), axis=1).sum() / 2
        if area >= 5.0:
            (x0, y0), (x1, y1) = tri[..., :2].reshape(-1, 2).min(0), tri[..., :2].reshape(-1, 2).max(0)
            h = float(np.mean(tri.reshape(-1, 3) @ up) - bed)
            ax.annotate(f"{h:.0f}", ((x0 + x1) / 2, (y0 + y1) / 2), fontsize=7, ha="center", va="center",
                        bbox={"boxstyle": "round,pad=0.15", "fc": "white", "ec": "tab:red", "lw": 0.5})
    ax.set_xlim(-46, 46)
    ax.set_ylim(-40, 40)
    ax.set_aspect("equal")
    ax.grid(alpha=0.3)
    ax.set_xlabel("X (mm)")
    ax.set_ylabel("Y (mm)")
    ax.set_title("Body as printed, rear plane on the bed, seen through from above.\n"
                 "Red: needs support (round holes arch over); labels: height above the bed, mm")
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def main() -> None:
    """Tessellate the parts once and write the four preview images."""
    p = Params()
    ins = Insert(p)
    parts = {k: v for k, v in {**ins.printed_parts(), **ins.dummies()}.items() if k != "fork_test"}
    meshes = {k: tessellate(v) for k, v in parts.items()}
    OUT.mkdir(exist_ok=True)
    render_iso(meshes, OUT / "preview_iso.png")
    render_sections(meshes, Layout(p), OUT / "preview_section.png")
    render_end_plate(meshes["body"], ins, OUT / "preview_endplate.png")
    render_print(meshes["body"], parts["body"].val(), OUT / "preview_print.png")
    print(f"wrote {OUT}/preview_*.png")


if __name__ == "__main__":
    main()
