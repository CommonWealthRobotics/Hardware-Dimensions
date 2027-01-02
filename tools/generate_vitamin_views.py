#!/usr/bin/env python3
"""Render orthographic reference plates from exported CAD meshes and reviewed recipes."""
from __future__ import annotations

import argparse
from concurrent.futures import ProcessPoolExecutor
import gzip
import hashlib
import json
import math
from pathlib import Path
import textwrap

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
VIEWS = ("top", "front", "left", "isometric")
BASES = {
    "top": np.array([[1, 0, 0], [0, 1, 0], [0, 0, 1]], dtype=float),
    "front": np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]], dtype=float),
    "left": np.array([[0, -1, 0], [0, 0, 1], [-1, 0, 0]], dtype=float),
    "isometric": np.array([[1/math.sqrt(2), 1/math.sqrt(2), 0],
                            [-1/math.sqrt(6), 1/math.sqrt(6), 2/math.sqrt(6)],
                            [1/math.sqrt(3), -1/math.sqrt(3), 1/math.sqrt(3)]]),
}
ALIASES = {"xy": "top", "xz": "front", "yz": "left", "iso": "isometric"}
BLUE = (27, 99, 166)
INK = (35, 43, 53)
WIDTH, HEIGHT = 1440, 1080


def canonical_view(view):
    view = ALIASES.get(view.lower(), view.lower())
    if view not in VIEWS:
        raise ValueError(f"Unknown view: {view}")
    return view


def project(points, view):
    return np.asarray(points, dtype=float) @ BASES[canonical_view(view)].T


def resolve_anchor(anchor, bounds):
    if not isinstance(anchor, list) or len(anchor) != 3:
        raise ValueError("Anchor must contain three coordinates")
    tokens = dict(bounds)
    tokens.update({f"mid{axis}": (bounds[f"min{axis}"] + bounds[f"max{axis}"])/2
                   for axis in "XYZ"})
    try:
        result = np.array([tokens[v] if isinstance(v, str) else v for v in anchor], dtype=float)
    except (KeyError, TypeError, ValueError) as exc:
        raise ValueError(f"Invalid anchor: {anchor}") from exc
    if not np.isfinite(result).all():
        raise ValueError("Nonfinite anchor")
    return result


def triangulate(polygons):
    triangles = []
    for polygon in polygons:
        vertices = np.asarray(polygon, dtype=float)
        if vertices.ndim != 2 or vertices.shape[1] != 3 or len(vertices) < 3:
            raise ValueError("Invalid mesh polygon")
        if not np.isfinite(vertices).all():
            raise ValueError("Nonfinite mesh coordinate")
        triangles.extend((vertices[0], vertices[i], vertices[i+1])
                         for i in range(1, len(vertices)-1))
    if not triangles:
        raise ValueError("Empty mesh")
    return np.asarray(triangles)


def validate(mesh, recipe, catalog):
    """Reject incompatible inputs before producing any illustrations."""
    if mesh["type"] != recipe["type"] or mesh["size"] != recipe["size"]:
        raise ValueError("Mesh/recipe type-size mismatch")
    size = recipe["size"]
    if size not in catalog or not isinstance(catalog[size], dict):
        raise ValueError(f"Missing catalog size: {size}")
    bounds = mesh["bounds"]
    for axis in "XYZ":
        lo, hi = bounds[f"min{axis}"], bounds[f"max{axis}"]
        if not np.isfinite([lo, hi]).all() or lo > hi:
            raise ValueError("Invalid mesh bounds")
    triangles = triangulate(mesh["polygons"])
    for i, axis in enumerate("XYZ"):
        if not np.allclose([triangles[:, :, i].min(), triangles[:, :, i].max()],
                           [bounds[f"min{axis}"], bounds[f"max{axis}"]], rtol=1e-7, atol=1e-7):
            raise ValueError("Declared bounds differ from mesh")
    for dim in recipe["dimensions"]:
        if dim["key"] not in catalog[size]:
            raise ValueError(f"Missing parameter key: {dim['key']}")
        value = catalog[size][dim["key"]]
        if (isinstance(value, bool) or not isinstance(value, (int, float, str))
                or isinstance(value, (int, float)) and not math.isfinite(value)
                or isinstance(value, str) and (not value or dim["kind"] != "leader")):
            raise ValueError(f"Invalid numeric parameter: {dim['key']}")
        if dim["kind"] not in ("linear", "leader"):
            raise ValueError("Invalid dimension kind")
        if not dim["views"] or any(v not in VIEWS for v in dim["views"]):
            raise ValueError("Invalid annotation views")
        for anchor in [dim["start"]] + ([dim["end"]] if dim["kind"] == "linear" else []):
            point = resolve_anchor(anchor, bounds)
            for i, axis in enumerate("XYZ"):
                if not bounds[f"min{axis}"]-1e-6 <= point[i] <= bounds[f"max{axis}"]+1e-6:
                    raise ValueError(f"Anchor outside mesh: {dim['key']}")
    return triangles


def annotations(recipe, mesh, catalog):
    result = [dict(d, provenance="catalog parameter", value=catalog[recipe["size"]][d["key"]])
              for d in recipe["dimensions"]]
    missing_views = {view for view in VIEWS if not any(view in d["views"] for d in result)}
    for dim in mesh_extent_annotations(mesh):
        views = [view for view in dim["views"] if view in missing_views]
        if views:
            result.append(dict(dim, views=views))
    return result


def mesh_extent_annotations(mesh):
    bounds = mesh["bounds"]
    result = []
    for axis, label, views in (("X", "width", ["top", "front", "isometric"]),
                               ("Y", "depth", ["top", "left", "isometric"]),
                               ("Z", "height", ["front", "left", "isometric"])):
        start = [f"min{a}" for a in "XYZ"]
        end = start.copy()
        end["XYZ".index(axis)] = f"max{axis}"
        result.append(dict(label=f"Whole-mesh {label} ({axis})", kind="linear", start=start,
                           end=end, views=views, unit="mm", value=bounds[f"max{axis}"]-bounds[f"min{axis}"],
                           provenance="derived mesh extent", derived=True, prefix="Overall mesh extent: ", explanation="Reference extent of the exported mesh; not a catalog parameter."))
    return result


def annotation_mode(dim, bounds, view, scale):
    if dim["kind"] == "leader":
        return "leader"
    points = project([resolve_anchor(dim["start"], bounds), resolve_anchor(dim["end"], bounds)], view)
    # Below two pixels opposing arrowheads cannot represent a visible span.
    return "leader" if np.linalg.norm(points[1, :2]-points[0, :2])*scale < 2 else "linear"


def number(value):
    return value if isinstance(value, str) else format(value, ".8g")


def annotation_label(dim, bounds):
    label = dim.get("key", dim.get("label"))
    result = f"{dim.get('prefix', '')}{label} = {number(dim['value'])} {dim['unit']}".rstrip()
    if dim["kind"] == "linear":
        span = np.linalg.norm(resolve_anchor(dim["end"], bounds)-resolve_anchor(dim["start"], bounds))
        result += f"; 3D span {number(span)} mm"
    else:
        result += "; stored parameter"
    return result


def rasterize(triangles, view, scale, offset):
    """Per-pixel orthographic z-buffer; larger eye depth wins regardless of input order."""
    projected = project(triangles, view)
    screen = projected.copy()
    screen[:, :, 0] = projected[:, :, 0]*scale + offset[0]
    screen[:, :, 1] = -projected[:, :, 1]*scale + offset[1]
    canvas = np.full((HEIGHT, WIDTH, 3), 255, dtype=np.uint8)
    depth = np.full((HEIGHT, WIDTH), -np.inf)
    normals = np.cross(projected[:, 1]-projected[:, 0], projected[:, 2]-projected[:, 0])
    lengths = np.linalg.norm(normals, axis=1)
    light = np.array([-0.35, 0.45, 0.82]); light /= np.linalg.norm(light)
    normals /= np.maximum(lengths[:, None], 1e-30)
    shades = np.clip(125 + 95*np.abs(normals @ light), 110, 225).astype(np.uint8)
    low = np.floor(screen[:, :, :2].min(axis=1)).astype(int)
    high = np.ceil(screen[:, :, :2].max(axis=1)).astype(int)
    for tri, lo, hi, shade in zip(screen, low, high, shades):
        x0, y0 = np.maximum(lo, [0, 0]); x1, y1 = np.minimum(hi, [WIDTH-1, HEIGHT-1])
        a, b, c = tri
        denominator = (b[1]-c[1])*(a[0]-c[0])+(c[0]-b[0])*(a[1]-c[1])
        if abs(denominator) < 1e-10 or x1 < x0 or y1 < y0:
            continue
        x, y = np.ogrid[x0:x1+1, y0:y1+1]
        w0 = ((b[1]-c[1])*(x+.5-c[0])+(c[0]-b[0])*(y+.5-c[1]))/denominator
        w1 = ((c[1]-a[1])*(x+.5-c[0])+(a[0]-c[0])*(y+.5-c[1]))/denominator
        w2 = 1-w0-w1
        z = (w0*a[2]+w1*b[2]+w2*c[2]).T
        region = depth[y0:y1+1, x0:x1+1]
        mask = ((w0 >= -1e-9) & (w1 >= -1e-9) & (w2 >= -1e-9)).T & (z > region)
        region[mask] = z[mask]
        canvas[y0:y1+1, x0:x1+1][mask] = shade
    canvas[depth_contours(depth, 1/scale)] = 100
    return Image.fromarray(canvas)


def depth_contours(depth, pixel_size):
    """Visible silhouette/depth breaks; omit coplanar triangulation and constant slopes."""
    if not math.isfinite(pixel_size) or pixel_size <= 0:
        raise ValueError("pixel_size must be finite and positive")
    occupied = np.isfinite(depth)
    edges = np.zeros_like(occupied)
    edges[1:, :] |= occupied[1:, :] & ~occupied[:-1, :]
    edges[:-1, :] |= occupied[:-1, :] & ~occupied[1:, :]
    edges[:, 1:] |= occupied[:, 1:] & ~occupied[:, :-1]
    edges[:, :-1] |= occupied[:, :-1] & ~occupied[:, 1:]
    values = np.where(occupied, depth, 0)
    # One projected pixel is the resolution limit; second differences preserve planar ramps
    if depth.shape[1] > 2:
        valid = occupied[:, :-2] & occupied[:, 1:-1] & occupied[:, 2:]
        curvature = np.abs(values[:, 2:] - 2*values[:, 1:-1] + values[:, :-2])
        edges[:, 1:-1] |= valid & (curvature > pixel_size * (1 + 1e-7))
    if depth.shape[0] > 2:
        valid = occupied[:-2, :] & occupied[1:-1, :] & occupied[2:, :]
        curvature = np.abs(values[2:, :] - 2*values[1:-1, :] + values[:-2, :])
        edges[1:-1, :] |= valid & (curvature > pixel_size * (1 + 1e-7))
    return edges


def font(size):
    return ImageFont.truetype("DejaVuSans.ttf", size)


def arrow(draw, tip, toward):
    tip, toward = np.asarray(tip), np.asarray(toward)
    direction = toward-tip
    length = np.linalg.norm(direction)
    if length < 1e-8:
        return
    direction /= length
    normal = np.array([-direction[1], direction[0]])
    draw.polygon([tuple(tip), tuple(tip+direction*11+normal*4),
                  tuple(tip+direction*11-normal*4)], fill=BLUE)


def render_plate(triangles, mesh, recipe, dims, view, path):
    projected = project(triangles.reshape(-1, 3), view)
    low, high = projected[:, :2].min(axis=0), projected[:, :2].max(axis=0)
    span = high-low
    scale = min(650/max(span[0], 1e-9), 650/max(span[1], 1e-9))
    center = (low+high)/2
    offset = np.array([470-center[0]*scale, 550+center[1]*scale])
    image = rasterize(triangles, view, scale, offset)
    draw = ImageDraw.Draw(image)
    draw.text((42, 30), mesh["type"], font=font(34), fill=INK)
    draw.text((42, 78), f"Representative size: {mesh['size']}   |   {view.upper()}   |   orthographic CAD", font=font(21), fill=INK)
    draw.line((925, 145, 925, 975), fill=(215, 221, 228), width=2)
    draw.text((960, 145), "DIMENSION REFERENCES", font=font(22), fill=BLUE)
    selected = [d for d in dims if view in d["views"]]
    records = []
    step = min(140, 735/max(1, len(selected)))
    for index, dim in enumerate(selected, 1):
        start = resolve_anchor(dim["start"], mesh["bounds"])
        p = project(start, view)
        a = np.array([p[0]*scale+offset[0], -p[1]*scale+offset[1]])
        mode = annotation_mode(dim, mesh["bounds"], view, scale)
        if mode == "linear":
            end = resolve_anchor(dim["end"], mesh["bounds"])
            q = project(end, view)
            b = np.array([q[0]*scale+offset[0], -q[1]*scale+offset[1]])
            delta = b-a
            normal = np.array([-delta[1], delta[0]])/np.linalg.norm(delta)
            if np.dot(normal, (a+b)/2-np.array([470,550])) < 0:
                normal = -normal
            shift = normal*(30+index*14)
            aa, bb = a+shift, b+shift
            draw.line([tuple(a), tuple(aa+normal*7)], fill=BLUE, width=2)
            draw.line([tuple(b), tuple(bb+normal*7)], fill=BLUE, width=2)
            draw.line([tuple(aa), tuple(bb)], fill=BLUE, width=2)
            arrow(draw, aa, bb); arrow(draw, bb, aa)
            handles = [a, b]
            badge = (aa+bb)/2+normal*17
        else:
            # Fixed lanes keep leader labels separate without claiming a projected length.
            badge = np.array([845, 240+(index-1)*min(95, 600/max(1, len(selected)))])
            draw.line([tuple(a), (badge[0]-22, badge[1]), tuple(badge)], fill=BLUE, width=2)
            arrow(draw, a, badge)
            handles = [a]
        for point in handles:
            x, y = point
            draw.ellipse((x-4, y-4, x+4, y+4), fill="white", outline=BLUE, width=2)
        x, y = badge
        draw.ellipse((x-13, y-13, x+13, y+13), fill="white", outline=BLUE, width=2)
        draw.text((x, y), str(index), font=font(15), anchor="mm", fill=BLUE)
        label = annotation_label(dim, mesh["bounds"])
        if mode == "leader" and dim["kind"] == "linear":
            label += "; end-on: leader only"
        lines = textwrap.wrap(label, width=38, break_long_words=True)
        legend_y = 195+(index-1)*step
        draw.text((960, legend_y), str(index), font=font(20), fill=BLUE)
        draw.multiline_text((994, legend_y), "\n".join(lines), font=font(18), spacing=5, fill=INK)
        records.append(dict(dim, number=index, renderedKind=mode, legend=label,
                            resolvedStart=start.tolist(),
                            **({"resolvedEnd": resolve_anchor(dim["end"], mesh["bounds"]).tolist()} if dim["kind"] == "linear" else {})))
    if not selected:
        draw.multiline_text((960, 205), "No reviewed parameter\nanchors for this view.\nSee other views and manifest.", font=font(20), spacing=8, fill=INK)
    draw.text((42, 1000), "Blue: reviewed anchors / reference spans   •   Gray: exported CAD mesh   •   Not to scale", font=font(19), fill=INK)
    draw.text((42, 1030), "Values are catalog parameters; 3D spans are explicitly identified. Explanations and source provenance: documentation/manifest.json", font=font(16), fill=INK)
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path)
    return records


def load_inputs(root, type_name):
    mesh_path = root / "documentation/meshes" / f"{type_name}.json.gz"
    if not mesh_path.is_file():
        raise ValueError(f"Missing mesh: {type_name}")
    with gzip.open(mesh_path, "rt") as stream:
        mesh = json.load(stream)
    recipe_path = root / "documentation/recipes" / f"{type_name}.json"
    recipe = json.loads(recipe_path.read_text())
    catalog_path = root / "json" / f"{type_name}.json"
    catalog = json.loads(catalog_path.read_text())
    if mesh["type"] != type_name:
        raise ValueError("Mesh/type filename mismatch")
    return mesh, recipe, catalog, catalog_path, recipe_path


def generate_type(args):
    root, type_name = args
    mesh, recipe, catalog, catalog_path, recipe_path = load_inputs(root, type_name)
    triangles = validate(mesh, recipe, catalog)
    dims = annotations(recipe, mesh, catalog)
    images, provenance = {}, {}
    for view in VIEWS:
        relative = f"documentation/images/{type_name}/{view}.png"
        provenance[view] = render_plate(triangles, mesh, recipe, dims, view, root / relative)
        images[view] = relative
    for view, relative in images.items():
        with Image.open(root / relative) as image:
            image.verify()
        catalog.setdefault("meta", {})[f"illustration{view.capitalize()}"] = relative
    catalog["meta"]["illustrationSize"] = str(recipe["size"])
    catalog_path.write_text(json.dumps(catalog, indent=2, ensure_ascii=False)+"\n")
    return dict(type=type_name, representative=recipe["size"], size=recipe["size"], bounds=mesh["bounds"],
                images=images, sourceSha256=mesh["sourceSha256"], scriptGit=mesh["scriptGit"],
                scriptFile=mesh["scriptFile"], meshGeneratedAt=mesh["generatedAt"],
                rendererSha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                recipeSha256=hashlib.sha256(recipe_path.read_bytes()).hexdigest(),
                notes=recipe["notes"], annotations=provenance, triangleCount=len(triangles))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--types", nargs="+", help="Only render these catalog types; preserve other manifest entries")
    parser.add_argument("--workers", type=int, default=2)
    parser.add_argument("--validate-only", action="store_true")
    args = parser.parse_args(argv)
    types = args.types or sorted(p.stem for p in (args.root / "documentation/recipes").glob("*.json"))
    if args.validate_only:
        for type_name in types:
            mesh, recipe, catalog, _, _ = load_inputs(args.root, type_name)
            validate(mesh, recipe, catalog)
            print(f"Validated {type_name}", flush=True)
        return
    path = args.root / "documentation/manifest.json"
    existing = json.loads(path.read_text()) if path.exists() else {"schemaVersion": 1, "types": []}
    entries = {entry["type"]: entry for entry in existing["types"]}
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        for entry in pool.map(generate_type, [(args.root, name) for name in types]):
            entries[entry["type"]] = entry
            manifest = dict(schemaVersion=1, renderer="tools/generate_vitamin_views.py", imageSize=[WIDTH, HEIGHT],
                            views={v: BASES[v].tolist() for v in VIEWS},
                            types=[entries[k] for k in sorted(entries)])
            temporary = path.with_suffix(".json.tmp")
            temporary.write_text(json.dumps(manifest, indent=2, ensure_ascii=False)+"\n")
            temporary.replace(path)
            print(f"Rendered {entry['type']}: 4 PNGs, {entry['triangleCount']} triangles", flush=True)


if __name__ == "__main__":
    main()
