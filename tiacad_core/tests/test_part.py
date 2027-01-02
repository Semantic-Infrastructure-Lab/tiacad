"""
Tests for Part representation class

Tests cover:
1. Basic part creation and metadata
2. Where a part is
3. Part cloning
4. Registry operations
"""

import pytest
import cadquery as cq
from tiacad_core.part import Part, PartRegistry
from tiacad_core.utils.exceptions import InvalidGeometryError


class TestPartBasics:
    """Test basic Part creation and properties"""

    def test_create_simple_part(self):
        """Can create a part with minimal info"""
        box = cq.Workplane('XY').box(10, 10, 10)
        part = Part(name="test_box", geometry=box)

        assert part.name == "test_box"
        assert part.geometry is not None
        assert part.metadata == {}

    def test_part_with_metadata(self):
        """Can store metadata"""
        box = cq.Workplane('XY').box(10, 10, 10)
        part = Part(
            name="box",
            geometry=box,
            metadata={
                'material': 'PLA',
                'color': 'red',
                'infill': 0.2
            }
        )

        assert part.metadata['material'] == 'PLA'
        assert part.metadata['color'] == 'red'
        assert part.metadata['infill'] == 0.2


class TestWhereAPartIs:

    def test_get_center(self):
        """Can get center of geometry"""
        # Box at origin
        box = cq.Workplane('XY').box(10, 10, 10)
        part = Part(name="box", geometry=box)

        center = part.get_center()
        assert len(center) == 3
        assert all(abs(c) < 0.01 for c in center)

    def test_get_bounds(self):
        """Can get bounding box"""
        # Box 10x20x30 at origin
        box = cq.Workplane('XY').box(10, 20, 30)
        part = Part(name="box", geometry=box)

        bounds = part.get_bounds()
        assert 'min' in bounds
        assert 'max' in bounds

        # Box extends ±5 in X, ±10 in Y, ±15 in Z
        min_x, min_y, min_z = bounds['min']
        max_x, max_y, max_z = bounds['max']

        assert abs(min_x - (-5)) < 0.01
        assert abs(max_x - 5) < 0.01
        assert abs(min_y - (-10)) < 0.01
        assert abs(max_y - 10) < 0.01
        assert abs(min_z - (-15)) < 0.01
        assert abs(max_z - 15) < 0.01


    def test_a_part_with_nothing_in_it_is_an_error(self):
        """It used to say the centre of nothing was [0, 0, 0]."""
        part = Part("empty", cq.Workplane("XY").box(1, 1, 1).val())      # a shape, where a Workplane belongs
        with pytest.raises(InvalidGeometryError):
            part.get_center()

    def test_tessellate(self):
        points, triangles = Part("box", cq.Workplane("XY").box(10, 20, 30)).tessellate()
        assert sorted(points) == sorted((x, y, z) for x in (-5, 5) for y in (-10, 10) for z in (-15, 15))
        assert len(triangles) == 12 and all(isinstance(t, tuple) and len(t) == 3 for t in triangles)


    def test_two_solids_that_share_an_edge_stay_two(self):
        """Joined, four triangles would meet at that edge, and no slicer could tell inside from outside."""
        boxes = [cq.Workplane("XY").box(10, 10, 10).translate((x, x, 0)).val() for x in (0, 10)]
        points, triangles = Part("pair", cq.Workplane().add(cq.Compound.makeCompound(boxes))).tessellate()
        assert (len(points), len(triangles)) == (16, 24)


class TestPartCloning:
    """Test part cloning functionality"""

    def test_clone_part(self):
        """Can clone a part"""
        box = cq.Workplane('XY').box(10, 10, 10)
        part1 = Part(name="original", geometry=box, metadata={'color': 'red'})

        part2 = part1.clone('copy')

        assert part2.name == 'copy'
        assert part2.name != part1.name
        assert part2.metadata == part1.metadata
        assert part2.geometry is part1.geometry

    def test_clone_independence(self):
        """Cloned parts are independent"""
        box = cq.Workplane('XY').box(10, 10, 10)
        part1 = Part(name="original", geometry=box)
        part2 = part1.clone('copy')

        # Modify clone
        part2.metadata['modified'] = True

        # Original should be unchanged
        assert 'modified' not in part1.metadata


class TestPartRegistry:
    """Test PartRegistry functionality"""

    def test_create_registry(self):
        """Can create empty registry"""
        registry = PartRegistry()
        assert len(registry) == 0

    def test_add_part(self):
        """Can add parts to registry"""
        registry = PartRegistry()
        box = cq.Workplane('XY').box(10, 10, 10)
        part = Part(name="box", geometry=box)

        registry.add(part)
        assert len(registry) == 1
        assert 'box' in registry

    def test_get_part(self):
        """Can retrieve parts by name"""
        registry = PartRegistry()
        box = cq.Workplane('XY').box(10, 10, 10)
        part = Part(name="box", geometry=box)
        registry.add(part)

        retrieved = registry.get('box')
        assert retrieved.name == 'box'
        assert retrieved is part

    def test_duplicate_name_error(self):
        """Raises error on duplicate name"""
        registry = PartRegistry()
        box1 = cq.Workplane('XY').box(10, 10, 10)
        box2 = cq.Workplane('XY').box(20, 20, 20)

        part1 = Part(name="box", geometry=box1)
        part2 = Part(name="box", geometry=box2)

        registry.add(part1)

        with pytest.raises(ValueError, match="already exists"):
            registry.add(part2)

    def test_get_nonexistent_part(self):
        """Raises helpful error for missing part"""
        registry = PartRegistry()

        with pytest.raises(KeyError, match="not found"):
            registry.get('nonexistent')

    def test_list_parts(self):
        """Can list all part names"""
        registry = PartRegistry()
        box = cq.Workplane('XY').box(10, 10, 10)
        cylinder = cq.Workplane('XY').cylinder(5, 10)

        registry.add(Part(name="box", geometry=box))
        registry.add(Part(name="cylinder", geometry=cylinder))

        parts = registry.list_parts()
        assert len(parts) == 2
        assert 'box' in parts
        assert 'cylinder' in parts

    def test_exists(self):
        """Can check if part exists"""
        registry = PartRegistry()
        box = cq.Workplane('XY').box(10, 10, 10)
        registry.add(Part(name="box", geometry=box))

        assert registry.exists('box')
        assert not registry.exists('cylinder')

    def test_clear(self):
        """Can clear registry"""
        registry = PartRegistry()
        box = cq.Workplane('XY').box(10, 10, 10)
        registry.add(Part(name="box", geometry=box))

        assert len(registry) == 1
        registry.clear()
        assert len(registry) == 0


class TestPartRepresentation:
    """Test string representation"""

    def test_repr(self):
        """Part has useful string representation"""
        box = cq.Workplane('XY').box(10, 10, 10)
        part = Part(name="test_box", geometry=box)

        repr_str = repr(part)
        assert 'test_box' in repr_str
        assert 'Part' in repr_str


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
