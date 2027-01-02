# CAD parameter reference plates

Each illustrated type has four **1440 × 1080** PNGs under `images/<type>/` and one representative catalog size. These images are generated from the actual exported CAD polygons in `meshes/<type>.json.gz`, not from bounding-box substitutes. `manifest.json` records image paths, the representative size, bounds, script identity/source hash, recipe hash, source notes, and per-view resolved annotation provenance.

## Generate and validate

Run from the Hardware-Dimensions repository root with the existing Python environment containing NumPy and Pillow:

```sh
python tools/generate_vitamin_views.py --validate-only
python tools/generate_vitamin_views.py --workers 4
python tools/generate_vitamin_views.py --types capScrew smallKatElectronics --workers 2
python -m unittest discover -s tests -p test_vitamin_views.py -v
```

`--types` supports incremental rendering and preserves other manifest entries. `--root PATH` selects an alternate repository root. Each completed type is persisted to the manifest; its catalog receives `meta.illustrationTop`, `meta.illustrationFront`, `meta.illustrationLeft`, `meta.illustrationIsometric` and `meta.illustrationSize` only after all four PNGs are written and verified. Paths are relative to this repository. Existing parameter values and descriptions are preserved. Recipes are read-only inputs.

The mesh exporter is `tools/export_vitamin_meshes.groovy`; exporting/updating geometry is a separate step. This renderer never downloads CAD or evaluates scripts.

## Conventions and limits

- Top looks from +Z with X right and Y up; front looks from −Y with X right and Z up; left looks from −X with −Y right and Z up. Isometric uses right `(1,1,0)/√2`, up `(−1,1,2)/√6`, eye depth `(1,−1,1)/√3`.
- Rendering triangulates convex CAD polygons with a vertex fan, projects all mesh vertices, and uses a per-pixel orthographic z-buffer. Larger eye depth wins independently of polygon order. Zero-area projected triangles are skipped. Flat, two-sided gray shading reveals CAD facets. Visible silhouettes and depth breaks are outlined so raised features remain readable in top/front views, even when their surfaces have the same shade. Second depth differences suppress coplanar triangle seams and constant slopes; the detection threshold is one projected pixel in model units, making the resolution limit consistent across differently sized models. There are no hidden lines, perspective, textures, or cast shadows. The polygon-fan assumption is appropriate for exported convex CSG polygons/STL triangles, not arbitrary concave polygons.
- Blue round handles mark recipe anchors. Opposed arrows show a projected reference span; each linear legend explicitly identifies its **3D span in mm** separately from its stored parameter, including counts. Labels retain raw parameter keys and recipe prefixes. Leaders report stored parameters without asserting a physical length. A span shorter than two display pixels becomes a leader, explicitly marked end-on, rather than an invented length.
- Plates are not to scale. Drawing units are mm; catalog units are shown separately. Full explanations and modeling limitations are in the companion manifest. Source notes are preserved verbatim and can describe earlier source-review stages.
- Parameter annotation selection follows the reviewed recipe's `views` exactly. A view without reviewed anchors receives visible whole-mesh extent callouts labeled **Overall mesh extent** and recorded with `derived: true`. Every view has dimension handles; some have one reviewed callout and others have up to seven. No parameter keys are fabricated to fill space.
- The empty `smallKatElectronics` recipe receives explicitly labeled **whole-mesh width (X), depth (Y), and height (Z)** reference extents. Their manifest provenance is `derived mesh extent` with `derived: true`; they do not have catalog parameter keys and are not added to catalog metadata as parameters.
- Placement is deterministic: numbered handles, offset extension lines, and a right-hand legend. Crowded anchors or short physical spans can still overlap on complex geometry; these plates are reference illustrations rather than automatically drafted manufacturing drawings.
- The largest current mesh has 219,630 triangles. Four workers rendered all 208 images in approximately 45 seconds on the development machine; memory and runtime depend on mesh sizes and parallelism.
