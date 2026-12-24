# SPDX-License-Identifier: GPL-3.0-or-later
"""Checks of the files the model writes: an STL holds the parts it was
given, each where it is, and writing it leaves the parts alone."""
import pytest
import trimesh
from OCP.BRepTools import BRepTools

from saburo import Insert, Params, export_stl


def test_one_stl_holds_every_part_where_it_goes(tmp_path):
    """Parts written to one STL, like the insert put together in
    ``out/saburo_assembled.stl``, come back as separate bodies at their
    places: here the guide rails, the bent bow springs and the rods."""
    ins = Insert(Params())
    parts = {**ins.in_place({"pano_rail": ins.pano_rail()}), **ins.hardware()}
    export_stl(tmp_path / "some.stl", *parts.values())
    bodies = list(trimesh.load(tmp_path / "some.stl").split(only_watertight=False))
    assert len(bodies) == len(parts) == 2 + 2 + 5
    for name, wp in parts.items():
        bb = wp.val().BoundingBox()
        box = [bb.xmin, bb.ymin, bb.zmin, bb.xmax, bb.ymax, bb.zmax]
        assert any(body.bounds.ravel() == pytest.approx(box, abs=0.05) for body in bodies), name


def test_writing_an_stl_leaves_no_mesh_on_the_part(tmp_path):
    """The checks mesh the parts themselves, so what they measure must not
    depend on which files were written before them."""
    rod = Insert(Params()).hardware()["rod_A"]
    export_stl(tmp_path / "rod.stl", rod)
    assert not BRepTools.Triangulation_s(rod.val().wrapped, 1.0)
