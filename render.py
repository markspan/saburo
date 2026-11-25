#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Preview renders for Saburo v1: shaded iso view, XZ sections with the film
path, and an end view of the end plate against the traced cover profile."""
import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import trimesh
from mpl_toolkits.mplot3d.art3d import Poly3DCollection

from saburo import Insert, Layout, Params, profile_polygon

OUT = Path(__file__).with_name("out")
p = Params(); ins = Insert(p); L = Layout(p)
parts = {**ins.printed_parts(), **ins.dummies()}
parts.pop("fork_test")
COL = {"body": "#5b6170", "pressure_plate": "#222222", "plate_carrier": "#888888",
       "DUMMY_cassette": "#3a7bd5", "DUMMY_takeup_full": "#9fc5ff", "DUMMY_shell_cover": "#c0392b"}


def mesh(wp):
    v, f = wp.val().tessellate(0.05, 0.3)
    return trimesh.Trimesh([(q.x, q.y, q.z) for q in v], f, process=True)


meshes = {k: mesh(v) for k, v in parts.items()}

# ---- iso view -------------------------------------------------------------------
fig = plt.figure(figsize=(11, 8), dpi=130)
ax = fig.add_subplot(111, projection="3d")
light = np.array([0.4, -0.5, 0.8]); light /= np.linalg.norm(light)
for name, m in meshes.items():
    if name.startswith("DUMMY_shell") or name == "DUMMY_takeup_full":
        continue
    base = np.array(matplotlib.colors.to_rgb(COL.get(name, "#e08a2c")))
    shade = 0.45 + 0.55 * np.clip(m.face_normals @ light, 0, 1)
    cols = np.clip(base[None, :] * shade[:, None], 0, 1)
    alpha = 0.3 if name == "body" else 1.0
    ax.add_collection3d(Poly3DCollection(m.triangles, facecolors=np.c_[cols, np.full(len(cols), alpha)], linewidths=0))
ax.set_xlim(-48, 48); ax.set_ylim(-48, 48); ax.set_zlim(-2, 46); ax.set_box_aspect((96, 96, 48))
ax.view_init(elev=35, azim=-60)
ax.set_xlabel("X film path"); ax.set_ylabel("Y"); ax.set_zlabel("Z rear")
ax.set_title("Saburo v1, rear 3/4 view (body translucent, blue = dummy cassette)")
fig.tight_layout(); fig.savefig(OUT / "preview_iso.png"); plt.close(fig)

# ---- XZ sections ------------------------------------------------------------------
rx, rz = L.roller_c
r = p.mech.roller_r + p.film.thickness / 2
fig, axs = plt.subplots(2, 1, figsize=(11, 10), dpi=130)
for ax, y, title in zip(axs, (0.0, -22.0), ("film path, y = 0", "gear trains, y = -22")):
    for name, m in meshes.items():
        sec = m.section(plane_origin=(0, y, 0), plane_normal=(0, 1, 0))
        if sec is None:
            continue
        for ent in sec.discrete:
            ax.fill(ent[:, 0], ent[:, 2], color=COL.get(name, "#e08a2c"),
                    alpha=0.25 if name.startswith("DUMMY_shell") else (0.45 if name.startswith("DUMMY_t") else 0.9),
                    lw=0.3, ec="k")
    if y == 0.0:
        th_r = np.linspace(-math.pi / 2, math.pi / 2, 30)
        th_l = np.linspace(math.pi / 2, 3 * math.pi / 2, 30)
        g = dict(c="lime", lw=1.4)
        ax.plot([-rx, rx], [0.065, 0.065], **g)
        ax.plot(rx + r * np.cos(th_r), rz + r * np.sin(th_r), **g)
        ax.plot(-rx + r * np.cos(th_l), rz + r * np.sin(th_l), **g)
        ax.plot([rx, p.mech.cassette_x + 9], [L.back_run_z, L.back_run_z + 2.5], **g)
        ax.plot([-rx, p.mech.takeup_x - 4], [L.back_run_z, p.mech.takeup_z - p.mech.takeup_core_r], **g)
    ax.axhline(0, c="grey", lw=0.5, ls=":")
    ax.set_aspect("equal"); ax.set_xlim(-48, 48); ax.set_ylim(-3, 46)
    ax.set_title(f"XZ section, {title} (green: film; red: shell and cover)")
    ax.set_xlabel("X (mm)   take-up  <-  aperture  ->  cassette"); ax.set_ylabel("Z behind film plane (mm)")
fig.tight_layout(); fig.savefig(OUT / "preview_section.png"); plt.close(fig)

# ---- end view: end plate vs traced cover -------------------------------------------
fig, ax = plt.subplots(figsize=(7, 7), dpi=130)
sec = meshes["body"].section(plane_origin=(36.0, 0, 0), plane_normal=(1, 0, 0))
for ent in sec.discrete:
    ax.fill(ent[:, 1], ent[:, 2], color="#5b6170", alpha=0.8, lw=0.3, ec="k", label=None)
for name, c in (("cover_outer", "tab:red"), ("cover_inner", "tab:orange")):
    poly = np.array(profile_polygon(name, 40.0, 0.0))
    ax.plot(np.r_[poly[:, 0], poly[0, 0]], np.r_[poly[:, 1], poly[0, 1]], c=c, lw=1.2, label=name.replace("_", " ") + " (traced)")
ax.set_aspect("equal"); ax.grid(alpha=.3); ax.legend(loc="lower center")
ax.set_xlabel("Y (mm)"); ax.set_ylabel("Z behind film plane (mm)")
ax.set_title("End plate section at x = 36 (in the groove zone) vs traced cover")
fig.tight_layout(); fig.savefig(OUT / "preview_endplate.png"); plt.close(fig)
print("ok")
