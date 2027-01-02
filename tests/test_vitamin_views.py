"""Behavior tests for mesh-derived engineering reference plates."""
import copy
import importlib.util
from pathlib import Path
import tempfile
import unittest

import numpy as np

SPEC = importlib.util.spec_from_file_location("vitamin_views", Path(__file__).resolve().parents[1] / "tools/generate_vitamin_views.py")
v = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(v)


def fixture():
    mesh = dict(type="sample", size="one", bounds=dict(minX=0, maxX=3, minY=0, maxY=4, minZ=0, maxZ=5),
                polygons=[[[0, 0, 0], [3, 0, 0], [0, 4, 5]]])
    recipe = dict(type="sample", size="one", notes=[], dimensions=[dict(key="width", kind="linear", start=[0, 0, 0], end=[3, 0, 0], views=["top", "left"], unit="mm", explanation="width")])
    return mesh, recipe, {"one": {"width": 3}}


class ProjectionTests(unittest.TestCase):
    def test_axes_and_aliases(self):
        point = [2, 3, 4]
        for alias, name in v.ALIASES.items():
            np.testing.assert_allclose(v.project(point, alias), v.project(point, name))
        np.testing.assert_allclose(v.project(point, "top"), [2, 3, 4])
        np.testing.assert_allclose(v.project(point, "front"), [2, 4, -3])
        np.testing.assert_allclose(v.project(point, "left"), [-3, 4, -2])
        for basis in v.BASES.values():
            np.testing.assert_allclose(basis @ basis.T, np.eye(3), atol=1e-15)
        with self.assertRaises(ValueError):
            v.project(point, "unknown")

    def test_anchor_tokens_and_finiteness(self):
        bounds = fixture()[0]["bounds"]
        np.testing.assert_allclose(v.resolve_anchor(["maxX", "midY", "minZ"], bounds), [3, 2, 0])
        for anchor in ([float("nan"), 0, 0], [0, float("inf"), 0], ["wrong", 0, 0], [0, 0]):
            with self.subTest(anchor=anchor), self.assertRaises(ValueError):
                v.resolve_anchor(anchor, bounds)

    def test_end_on_linear_becomes_leader(self):
        mesh, recipe, _ = fixture()
        dim = recipe["dimensions"][0]
        self.assertEqual(v.annotation_mode(dim, mesh["bounds"], "left", 100), "leader")
        self.assertEqual(v.annotation_mode(dim, mesh["bounds"], "top", 100), "linear")
        dim["end"] = [0.001, 0, 0]
        self.assertEqual(v.annotation_mode(dim, mesh["bounds"], "top", 100), "leader")

    def test_derived_extents_not_catalog_keys(self):
        mesh, recipe, catalog = fixture()
        recipe["dimensions"] = []
        dims = v.annotations(recipe, mesh, catalog)
        self.assertEqual([d["value"] for d in dims], [3, 4, 5])
        self.assertTrue(all("key" not in d for d in dims))
        self.assertEqual([d["label"] for d in dims], ["Whole-mesh width (X)", "Whole-mesh depth (Y)", "Whole-mesh height (Z)"])
        for view, expected in (("top", ["width", "depth"]), ("front", ["width", "height"]), ("left", ["depth", "height"])):
            chosen = [d for d in dims if view in d["views"]]
            self.assertEqual([d["label"].split()[1] for d in chosen], expected)
            self.assertTrue(all(v.annotation_mode(d, mesh["bounds"], view, 100) == "linear" for d in chosen))

    def test_every_view_has_truthful_callouts(self):
        mesh, recipe, catalog = fixture()
        dims = v.annotations(recipe, mesh, catalog)
        for view in v.VIEWS:
            self.assertTrue(any(view in dim["views"] for dim in dims))
        fallback = [d for d in dims if d.get("derived")]
        self.assertTrue(fallback)
        self.assertTrue(all("key" not in d for d in fallback))
        self.assertTrue(all(set(d["views"]) <= {"front", "isometric"} for d in fallback))
        self.assertTrue(all("Overall mesh extent" in v.annotation_label(d, mesh["bounds"]) for d in fallback))

    def test_count_label_separates_span_and_prefix(self):
        mesh, recipe, catalog = fixture()
        dim = v.annotations(recipe, mesh, catalog)[0]
        dim.update(value=2, unit="count", prefix="Ignored catalog: ")
        label = v.annotation_label(dim, mesh["bounds"])
        self.assertIn("Ignored catalog: width = 2 count", label)
        self.assertIn("3D span 3 mm", label)


class ValidationTests(unittest.TestCase):
    def test_valid(self):
        self.assertEqual(v.validate(*fixture()).shape, (1, 3, 3))

    def test_missing_invalid_keys(self):
        for value in (None, True, float("nan"), [], "three"):
            mesh, recipe, catalog = fixture()
            catalog["one"]["width"] = value
            with self.subTest(value=value), self.assertRaises(ValueError):
                v.validate(mesh, recipe, catalog)
        mesh, recipe, catalog = fixture()
        del catalog["one"]["width"]
        with self.assertRaises(ValueError):
            v.validate(mesh, recipe, catalog)

    def test_string_leader_parameter(self):
        mesh, recipe, catalog = fixture()
        recipe["dimensions"][0]["kind"] = "leader"
        catalog["one"]["width"] = "M3"
        v.validate(mesh, recipe, catalog)
        dim = v.annotations(recipe, mesh, catalog)[0]
        self.assertIn("M3", v.annotation_label(dim, mesh["bounds"]))

    def test_type_size_mismatch(self):
        for key in ("type", "size"):
            mesh, recipe, catalog = fixture()
            mesh[key] = "other"
            with self.assertRaises(ValueError):
                v.validate(mesh, recipe, catalog)

    def test_missing_mesh(self):
        with tempfile.TemporaryDirectory() as folder, self.assertRaisesRegex(ValueError, "Missing mesh"):
            v.load_inputs(Path(folder), "absent")

    def test_bad_geometry_and_anchors(self):
        mesh, recipe, catalog = fixture()
        for change in ("empty", "nonfinite", "bounds", "anchor"):
            m, r = copy.deepcopy(mesh), copy.deepcopy(recipe)
            if change == "empty":
                m["polygons"] = []
            elif change == "nonfinite":
                m["polygons"][0][0][0] = float("inf")
            elif change == "bounds":
                m["bounds"]["maxX"] = 9
            else:
                r["dimensions"][0]["start"] = [9, 0, 0]
            with self.subTest(change=change), self.assertRaises(ValueError):
                v.validate(m, r, catalog)


class RasterTests(unittest.TestCase):
    def test_flat_and_steep_planar_surfaces_have_no_triangulation_lines(self):
        y, x = np.mgrid[:10, :12]
        for surface in (np.full((10, 12), 5.0), 25*x - 36*y + 2.0):
            self.assertFalse(v.depth_contours(surface, 0.1).any())

    def test_parallel_raised_surfaces_get_visible_depth_edges(self):
        surface = np.zeros((8, 10))
        surface[:, 5:] = 3
        edges = v.depth_contours(surface, 0.1)
        self.assertTrue(edges[:, 4:6].all())
        self.assertFalse(edges[:, :4].any())
        self.assertFalse(edges[:, 6:].any())

    def test_silhouettes_do_not_paint_background(self):
        surface = np.full((7, 7), -np.inf)
        surface[2:5, 2:5] = 1
        edges = v.depth_contours(surface, 0.1)
        self.assertEqual(int(edges.sum()), 8)
        self.assertFalse(edges[3, 3])
        self.assertFalse(edges[~np.isfinite(surface)].any())

    def test_depth_edge_threshold_scales_with_model_units(self):
        surface = np.zeros((8, 10))
        surface[:, 4:] = 2
        np.testing.assert_array_equal(v.depth_contours(surface, 0.1), v.depth_contours(surface/25.4, 0.1/25.4))

    def test_depth_edge_empty_and_invalid_inputs(self):
        for shape in ((0, 0), (1, 1), (1, 5), (5, 1)):
            self.assertEqual(v.depth_contours(np.full(shape, -np.inf), 1).shape, shape)
        for pixel_size in (0, -1, float('nan'), float('inf')):
            with self.subTest(pixel_size=pixel_size), self.assertRaises(ValueError):
                v.depth_contours(np.zeros((2, 2)), pixel_size)

    def test_z_buffer_independent_of_triangle_order(self):
        far = [[0, 0, 0], [10, 0, 0], [0, 10, 0]]
        near = [[0, 0, 1], [10, 0, 4], [0, 10, 1]]
        triangles = np.array([far, near], dtype=float)
        a = np.asarray(v.rasterize(triangles, "top", 5, [100, 150]))
        b = np.asarray(v.rasterize(triangles[::-1], "top", 5, [100, 150]))
        np.testing.assert_array_equal(a, b)
        near_only = np.asarray(v.rasterize(triangles[1:], "top", 5, [100, 150]))
        np.testing.assert_array_equal(a, near_only)
        self.assertTrue(np.any(a[110:150, 100:140] != 255))

    def test_zero_area_triangle_is_skipped(self):
        triangles = np.array([[[0, 0, 0], [1, 0, 0], [2, 0, 0]]], dtype=float)
        self.assertTrue(np.all(np.asarray(v.rasterize(triangles, "top", 5, [100, 150])) == 255))


if __name__ == "__main__":
    unittest.main()
