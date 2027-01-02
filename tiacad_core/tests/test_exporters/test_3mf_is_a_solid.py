"""Every 3MF file holds closed solids.

The tests of the exporter looked at its materials and its error messages, and read nothing back, so nobody saw that every file it wrote
was full of open edges. Here each example is written, then read by the 3MF consortium's own library.
"""

from pathlib import Path

import lib3mf
import pytest

from tiacad_core.loader import load_model

ROOT = Path(__file__).parents[3]
MODELS = sorted([*(ROOT / "examples").rglob("*.tiacad")])


def _volume(mesh):
    """The volume the triangles enclose; wrong, or negative, if any faces inward."""
    points = [v.Coordinates for v in mesh.GetVertices()]
    total = 0.0
    for triangle in mesh.GetTriangleIndices():
        (ax, ay, az), (bx, by, bz), (cx, cy, cz) = (points[i] for i in triangle.Indices)
        total += ax * (by * cz - bz * cy) - ay * (bx * cz - bz * cx) + az * (bx * cy - by * cx)
    return total / 6


def test_there_are_models_to_check():
    assert len(MODELS) > 50


@pytest.mark.parametrize("path", MODELS, ids=lambda p: p.stem)
def test_every_example_is_closed(path, tmp_path):
    doc = load_model(path)
    if not doc.parts.list_parts():
        return                      # only numbers, for other models to use()
    doc.export_3mf(str(tmp_path / "m.3mf"))

    model = lib3mf.Wrapper().CreateModel()
    model.QueryReader("3mf").ReadFromFile(str(tmp_path / "m.3mf"))
    meshes, found = model.GetMeshObjects(), []
    while meshes.MoveNext():
        mesh = meshes.GetCurrentMeshObject()
        found.append(mesh.GetName())
        assert mesh.IsManifoldAndOriented(), f"{mesh.GetName()} has open edges"
        assert _volume(mesh) == pytest.approx(doc.get_part(mesh.GetName()).geometry.val().Volume(), rel=0.003)
    assert sorted(found) == sorted(doc.export_config["exports"])


def test_build_says_so_when_a_piece_is_open(tmp_path, monkeypatch, capsys):
    from tiacad_core.cli import main
    from tiacad_core.part import Part
    source = tmp_path / "m.tiacad"
    source.write_text("block = box(width=5, depth=5, height=5)\nexport(block)\n")

    assert main(["build", str(source)]) == 0
    assert "not a closed solid" not in capsys.readouterr().out

    whole = Part.tessellate
    monkeypatch.setattr(Part, "tessellate", lambda part, tolerance=0.1: (whole(part)[0], whole(part)[1][:-1]))
    assert main(["build", str(source)]) == 0
    assert "block is not a closed solid in m.3mf" in capsys.readouterr().out
