#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
#
# Saburo: preview renders.
# Copyright (C) 2026 Mark Span
"""
Quick-look PNGs of the Saburo model, for checking a change by eye.

* ``out/preview_iso.png``: shaded rear three-quarter view of every part, the
  steel rods, the felt and the dummy cassette, body translucent.
* ``out/preview_section.png``: three XZ sections: through the film path
  (y = 0, with the computed film line in green), through the capstan gear
  and detent wheel (gear side) and through the hinge side, with the shell
  and cover obstacle in red.
* ``out/preview_endplate.png``: the +X end plate with the cassette's cap on
  it, cut through the inner flange (inside the door, with the door's sheet
  swinging open), through the core (in the slot, with the door's end lip
  swinging in its own plane) and through the outer plate (against the traced
  original end frame and cover).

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
from shapely.geometry import box as rectangle

import cadquery as cq
from saburo import PRINT_UP, Insert, Layout, Params, print_overhangs, profile_polygon

OUT = Path(__file__).with_name("out")
DEFAULT_COLOUR, FELT_COLOUR = "#e08a2c", "#2ca02c"     # printed mechanism parts; every piece of felt
COLOURS = {"body": "#5b6170", "pressure_plate": "#222222", "bow_spring": "#d35400", "bow_spring_2": "#d35400",
           "plate_carrier": "#888888", "cap_cassette": "#7f8c8d", "cap_takeup": "#7f8c8d",
           **dict.fromkeys(("rod_A", "rod_B", "rod_C", "rod_D", "rod_E"), "#b8c4ce"),
           "DUMMY_cassette": "#3a7bd5", "DUMMY_takeup_full": "#9fc5ff", "DUMMY_shell_cover": "#c0392b",
           "DUMMY_door_springs": "#e84393", "DUMMY_hinge_space": "#f1c40f", "DUMMY_dark_slide": "#16a085",
           "DUMMY_latches": "#8e44ad"}
X_LIM = (-62, 62)                               # the spools stand out past the back's ends
TESSELLATION = (0.05, 0.3)                      # linear (mm) and angular (rad) tolerance
PLATE_CUT_X = 40.0                              # through the +X outer plate, past the door's end
SHOWN_SWING_DEG = 27.0                          # the opening door is drawn up to here


def colour_of(name: str) -> str:
    """The colour in the pictures of a part, a rod, a piece of felt or a dummy."""
    return FELT_COLOUR if name.startswith("felt_") else COLOURS.get(name, DEFAULT_COLOUR)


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
        if name in ("DUMMY_shell_cover", "DUMMY_takeup_full", "DUMMY_dark_slide", "DUMMY_door_springs"):
            continue
        base = np.array(matplotlib.colors.to_rgb(colour_of(name)))
        shade = 0.45 + 0.55 * np.clip(m.face_normals @ light, 0, 1)      # Lambert, with ambient
        rgb = np.clip(base[None, :] * shade[:, None], 0, 1)
        alpha = {"body": 0.3, "DUMMY_hinge_space": 0.15, "DUMMY_latches": 0.3, "cap_cassette": 0.25,
                 "cap_takeup": 0.25}.get(name, 1.0)
        ax.add_collection3d(Poly3DCollection(m.triangles, facecolors=np.c_[rgb, np.full(len(rgb), alpha)],
                                             linewidths=0))
    ax.set_xlim(*X_LIM)
    ax.set_ylim(-48, 48)
    ax.set_zlim(-2, 46)
    ax.set_box_aspect((X_LIM[1] - X_LIM[0], 96, 48))
    ax.view_init(elev=35, azim=-60)
    ax.set_xlabel("X film path")
    ax.set_ylabel("Y")
    ax.set_zlabel("Z rear")
    ax.set_title("Saburo v2, rear 3/4 view (body and caps translucent, blue = dummy cassette, green = felt,\n"
                 "yellow = room for the hinge, purple = room for the back's latches)")
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def render_sections(meshes: dict[str, trimesh.Trimesh], layout: Layout, path: Path) -> None:
    """Three XZ sections: the film path at y = 0, the capstan gear and
    detent wheel on the gear side, and the hinge side just past the hinge
    line, where only the end plates may be."""
    y_gears = layout.gear_side * (layout.gear_y0 + 0.75)
    y_hinge = layout.hinge_line_y + 2.0
    cuts = ((0.0, "film path, y = 0"), (y_gears, f"capstan gear and detent wheel, y = {y_gears:.1f}"),
            (y_hinge, f"hinge side, y = {y_hinge:.1f}"))
    fig, axs = plt.subplots(3, 1, figsize=(11, 14), dpi=120)
    for ax, (y, title) in zip(axs, cuts, strict=True):
        for name, m in meshes.items():
            sec = m.section(plane_origin=(0, y, 0), plane_normal=(0, 1, 0))
            if sec is None:
                continue
            alpha = {"DUMMY_shell_cover": 0.25, "DUMMY_takeup_full": 0.45, "DUMMY_hinge_space": 0.3,
                     "DUMMY_dark_slide": 0.3, "cap_cassette": 0.6, "cap_takeup": 0.6}.get(name, 0.9)
            for loop in sec.discrete:
                ax.fill(loop[:, 0], loop[:, 2], color=colour_of(name), alpha=alpha, lw=0.3, ec="k")
        if y == 0.0:
            film, _ = layout.film_path()
            ax.plot([q[0] for q in film], [q[1] for q in film], c="lime", lw=1.4)
        ax.axhline(0, c="grey", lw=0.5, ls=":")                            # film plane
        ax.set_aspect("equal")
        ax.set_xlim(*X_LIM)
        ax.set_ylim(-6, 46)
        ax.set_title(f"XZ section, {title}\n(green: film, and felt at the ends; red: shell and cover; pink: the door's "
                     "leaf springs; yellow: room for the hinge; teal: dark-slide handle)")
        ax.set_xlabel("X (mm)   take-up  <-  aperture  ->  cassette")
        ax.set_ylabel("Z behind film plane (mm)")
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def _outline(ax, pts, **style) -> None:
    """Draw a closed (y, z) polygon."""
    a = np.asarray(pts)
    ax.plot(np.r_[a[:, 0], a[0, 0]], np.r_[a[:, 1], a[0, 1]], **style)


def _shapes(geom) -> list:
    """The polygons of a shapely result, for plotting."""
    return [g for g in getattr(geom, "geoms", [geom]) if g.geom_type == "Polygon" and g.area > 0.01]


def render_end_plate(meshes: dict[str, trimesh.Trimesh], ins: Insert, path: Path) -> None:
    """Three YZ sections of the +X end plate and the cassette's cap on it.

    Left, through the inner flange: the door's sheet, closed and turned open
    every few degrees; flange and lid must stay clear of all of them. Middle,
    through the core and the cap's tongue in the slot: the end wall that sits
    in the slot (frame's end wall below, door's lip above), the lip turning
    open and, dashed, how low its edge may be (``Shell.cover_lip_in``). Right,
    through the outer plate: the original insert's traced end frame and the
    cover's outer trace, for size.
    """
    L, s = ins.L, ins.p.shell
    _, lip = ins.door_section()
    _, lowest_lip = ins.door_section(lip_in=s.cover_lip_in)
    _, sheet = ins.door_wall_section()
    cuts = ((L.end_inner_x + L.slot_x0) / 2, (L.slot_x0 + L.slot_x1) / 2, PLATE_CUT_X)
    fig, axes = plt.subplots(1, 3, figsize=(20, 7), dpi=110)
    for ax, x in zip(axes, cuts, strict=True):
        for name, colour in (("body", COLOURS["body"]), ("cap_cassette", DEFAULT_COLOUR)):
            for loop in meshes[name].section(plane_origin=(x, 0, 0), plane_normal=(1, 0, 0)).discrete:
                ax.fill(loop[:, 1], loop[:, 2], color=colour, alpha=0.8, lw=0.3, ec="k")
        ax.set_aspect("equal")
        ax.grid(alpha=0.3)
        ax.set_xlabel("Y (mm)")
        ax.set_ylabel("Z behind rail A (mm)")
        ax.set_xlim(-42, 44)
        ax.set_ylim(-6, 66)
    for ax, moving, name in ((axes[0], sheet, "door sheet"), (axes[1], lip, "door end lip")):
        for i, poly in enumerate(_shapes(moving)):
            for angle, q in ins.door_swing(poly, 3.0).items():
                if 0 < angle <= SHOWN_SWING_DEG:
                    ax.plot(*q.exterior.xy, c="tab:green", lw=0.3)
            _outline(ax, list(poly.exterior.coords), c="tab:blue", lw=1.2,
                     label=f"{name}, closed (green: opening)" if i == 0 else None)
        ax.axhline(s.end_rest_z, c="0.4", lw=0.8, ls=":")
    for i, poly in enumerate(_shapes(lowest_lip)):
        _outline(axes[1], list(poly.exterior.coords), c="tab:blue", lw=0.9, ls="--",
                 label="the lip, as low as the readings have it" if i == 0 else None)
    (lo, hi), room = L.frame_end_y, s.corner_room
    wall = L.end_wall(+1).intersection(rectangle(lo - room, s.end_rest_z, hi + room, L.rear_z))
    axes[1].fill(*wall.exterior.xy, color="tab:red", alpha=0.35, label="frame's end wall (in the slot)")
    axes[0].set_title(f"x = {cuts[0]:.2f}: inner flange, inside the door")
    axes[1].set_title(f"x = {cuts[1]:.2f}: core and cap (orange), in the slot with the end wall")
    axes[0].legend(loc="upper center", fontsize=7)
    axes[1].legend(loc="upper center", fontsize=7)
    ax = axes[2]
    frame = [(y + s.cover_centre_y, z) for y, z in profile_polygon("frame_original", 40.0, 0.0)]
    _outline(ax, frame, c="tab:red", lw=1.2, ls="--", label="original end frame (traced)")
    _outline(ax, profile_polygon("cover_outer", 40.0, 0.0), c="tab:orange", lw=1.0, label="cover outer (traced)")
    ax.axhline(s.end_rest_z, c="0.4", lw=0.8, ls=":", label=f"shell surface M2 (z = {s.end_rest_z:g})")
    ax.set_title(f"x = {PLATE_CUT_X:g}: outer plate, past the door's end")
    ax.legend(loc="upper center", fontsize=7)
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
    ax.set_xlim(*X_LIM)
    ax.set_ylim(-45, 40)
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
    parts = {**ins.assembled_parts(), **ins.hardware(), **ins.felt(), **ins.dummies()}
    meshes = {k: tessellate(v) for k, v in parts.items()}
    OUT.mkdir(exist_ok=True)
    render_iso(meshes, OUT / "preview_iso.png")
    render_sections(meshes, Layout(p), OUT / "preview_section.png")
    render_end_plate(meshes, ins, OUT / "preview_endplate.png")
    render_print(meshes["body"], parts["body"].val(), OUT / "preview_print.png")
    print(f"wrote {OUT}/preview_*.png")


if __name__ == "__main__":
    main()
