"""Verify all shipped world items without running the exporter or the game.

From the project root:
    blender -b --factory-startup --python-exit-code 1 -P tools/check_meshes.py
"""
from pathlib import Path

import bmesh
import bpy
import numpy as np


MEDIA = Path(__file__).resolve().parents[1] / "Fieldworks" / "42" / "media"
# Independent, approximate design dimensions in metres, ordered X, Y, Z.
# This catches e.g. swapped length and height even after a clean rebuild.
SIZES = {
    "FW_PowerTiller": (0.71, 1.18, 1.03),
    "FW_BagMower": (0.63, 1.41, 0.98),
    "FW_BedRoller": (0.72, 1.31, 1.03),
    "FW_RowDibbler": (0.43, 1.54, 1.12),
    "FW_WheelHoe": (0.56, 1.62, 1.01),
    "FW_ChemicalInjector": (.798,.637,.493),
    "FW_SprayLine": (0.76, 0.52, 0.56),
}


def check(condition, message):
    if not condition:
        raise ValueError(message)


def check_transform(obj, expected):
    # FBX stores the 1/12 world-item node and Blender converts centimetres
    # back to metres on import. A correct export round-trips to Z up.
    transform = np.diag([1 / 1200] * 3 + [1])
    check(np.allclose(obj.matrix_world, transform, atol=1e-8),
          "unexpected node scale, axis conversion or translation")
    points = np.array([v.co[:] for v in obj.data.vertices]) / 80
    check(np.isfinite(points).all(), "non-finite vertex coordinates")
    low, high = points.min(axis=0), points.max(axis=0)
    dims = high - low
    check(np.allclose(dims, expected, rtol=0.06),
          f"measured {dims.round(4)} m, expected about {expected} m")
    check(abs(low[2]) <= 0.001, f"base is {low[2]:.5f} m from the ground")
    check(np.allclose((low + high)[:2] / 2, 0, atol=0.001), "off-centre origin")
    return dims


def check_topology(mesh):
    check(0 < len(mesh.polygons) < 12000, "empty mesh or over triangle budget")
    check(all(p.loop_total == 3 and p.area > 1e-10 for p in mesh.polygons),
          "degenerate face or untriangulated geometry")
    bm = bmesh.new()
    try:
        bm.from_mesh(mesh)
        check(all(v.is_manifold for v in bm.verts), "non-manifold or loose vertex")
        check(all(e.is_manifold and e.is_contiguous for e in bm.edges),
              "open edge or inconsistent winding")
        check(bm.calc_volume(signed=True) > 0, "non-positive signed volume")
    finally:
        bm.free()


def check_atlas(mesh, path):
    check(len(mesh.materials) == 1 and mesh.materials[0], "expected one material")
    material = mesh.materials[0]
    images = [node.image for node in material.node_tree.nodes
              if node.type == "TEX_IMAGE" and node.image]
    check(len(images) == 1 and Path(images[0].filepath).name == path.name,
          f"material must reference {path.name}")
    # Project Zomboid resolves textures separately from the model directory.
    image = bpy.data.images.load(str(path), check_existing=False)
    w, h = image.size
    check(image.file_format == "PNG" and w > 0 and h > 0, "invalid PNG atlas")
    check(w & (w - 1) == 0 and h & (h - 1) == 0, "atlas should be power-of-two")
    pixels = np.empty(len(image.pixels), dtype=np.float32)
    image.pixels.foreach_get(pixels)
    rgb = pixels.reshape(h, w, 4)[:, :, :3]


    check(len(mesh.uv_layers) == 1, "expected one UV layer")
    uv = np.array([loop.uv[:] for loop in mesh.uv_layers.active.data]).reshape(-1, 3, 2)
    check(((uv > 0) & (uv < 1)).all(), "UV outside the atlas interior")
    a, b = uv[:, 1] - uv[:, 0], uv[:, 2] - uv[:, 0]
    check((abs(a[:, 0]*b[:, 1] - a[:, 1]*b[:, 0]) > 1e-10).all(), "collapsed UV triangle")
    if path.stem=="FW_ChemicalInjector":
        check((w,h)==(1024,1024),"CI-4 atlas size")
        coords=np.floor(uv*[8,-8]+[0,8]).astype(int)
        tiles=coords[:,:,1]*8+coords[:,:,0]
        tiles[(tiles>=24)&(tiles<=28)]=24
        check((tiles==tiles[:,:1]).all(),"triangle crosses injector decal")
        check({16,17,18,19,20,24}<=set(tiles.flatten()),"missing jug labels or dial")
        return w,h,len(np.unique(tiles))
    check(np.all(rgb[:, -1].sum(axis=1) > rgb[:, 0].sum(axis=1)),
          "missing horizontal shading ramp")
    # Recover the palette bands from actual pixels to catch texture mix-ups
    # and triangles sampling across two colours, without reading build metadata.
    jumps = np.any(rgb[1:] != rgb[:-1], axis=(1, 2))
    bands = np.cumsum(np.r_[0, jumps])
    sampled = bands[(uv[:, :, 1] * h).astype(int)]
    check(bands[-1] > 0 and np.unique(sampled).size == bands[-1] + 1,
          "empty or unused palette bands")
    check((sampled == sampled[:, :1]).all(), "triangle crosses palette bands")
    return w, h, bands[-1] + 1


def verify(name, size):
    fbx = MEDIA / "models_X" / "WorldItems" / (name + ".fbx")
    png = MEDIA / "textures" / "WorldItems" / (name + ".png")
    for path in (fbx, png):
        check(path.is_file(), f"missing {path.name}")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=str(fbx), use_image_search=False)
    objects = list(bpy.context.scene.objects)
    check(len(objects) == 1 and objects[0].type == "MESH", "expected one static mesh")
    obj = objects[0]
    check(obj.name == name, f"incorrect node name {obj.name}")
    check_topology(obj.data)
    dims = check_transform(obj, size)
    width, height, bands = check_atlas(obj.data, png)
    dimensions = " x ".join(f"{d:.3f}" for d in dims)
    print(f"PASS {name}  {len(obj.data.polygons)} tris  {dimensions} m  "
          f"{width}x{height} PNG  {bands} swatches", flush=True)


if __name__ == "__main__":
    failures = []
    for asset, dimensions in SIZES.items():
        try:
            verify(asset, dimensions)
        except Exception as error:
            failures.append(f"{asset}  {error}")
    if failures:
        raise RuntimeError("World-item verification failed\n" + "\n".join(failures))
    print(f"Verified all {len(SIZES)} Fieldworks world items.")
