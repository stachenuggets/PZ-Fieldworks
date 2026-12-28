"""Rebuild the editable collection, game meshes, atlases and isolated product renders.
blender -b --factory-startup --python-exit-code 1 -P art/build.py
Pass -- --fast to skip the six Cycles renders.
"""
import math
import sys
import json
import struct
import zlib
from pathlib import Path
from unittest.mock import patch

import bpy
import bmesh
from mathutils import Vector
from io_scene_fbx.encode_bin import FBXElem

ART = Path(__file__).resolve().parent
MEDIA = ART.parent / "Fieldworks/42/media"
CACHE = ART / "cache"
CACHE.mkdir(exist_ok=True)
sys.path.insert(0, str(ART))
import fwgeom
from mechanics import assembly
from powered import PowerTiller, BagMower
from manual import BedRoller, RowDibbler, WheelHoe, SprayLine

bpy.ops.wm.read_factory_settings(use_empty=True)
s = bpy.context.scene
s.unit_settings.system = "METRIC"
s.world = bpy.data.worlds.new("Daylight")
s.world.use_nodes = True
bg = s.world.node_tree.nodes["Background"]
bg.inputs[0].default_value = (.84, .87, .94, 1)
bg.inputs[1].default_value = .52
s.render.engine = "CYCLES"
s.cycles.samples = 16
s.cycles.max_bounces = 4
s.cycles.use_denoising = True
s.view_settings.view_transform = "AgX"
s.view_settings.look = "AgX - Medium High Contrast"
s.render.film_transparent = True
s.render.resolution_x = s.render.resolution_y = 900
s.render.resolution_percentage = 100
s.render.image_settings.file_format = "PNG"
s.render.image_settings.color_mode = "RGBA"
s.render.use_stamp = False
studio = bpy.data.collections.new("Studio")
s.collection.children.link(studio)
cam = bpy.data.objects.new("Catalogue camera", bpy.data.cameras.new("Catalogue"))
studio.objects.link(cam)
s.camera = cam
cam.data.type = "ORTHO"
delta = Vector((5.4, -5.6, 3.65))
rotation = (-delta).to_track_quat("-Z", "Y")
cam.rotation_euler = rotation.to_euler()
for name, pt, energy, color in [
        ("Softbox", (-3, -4, 5), 490, (1, .92, .8)),
        ("Fill", (3.5, -1, 3), 300, (.87, .94, 1)),
        ("Edge", (1.5, 3.5, 4), 570, (1, .97, .85))]:
    light = bpy.data.lights.new(name, "AREA")
    light.energy, light.color, light.shape, light.size = energy, color, "DISK", 3.2
    ob = bpy.data.objects.new(name, light)
    studio.objects.link(ob)
    ob.location = pt
    ob.rotation_euler = (-Vector(pt)).to_track_quat("-Z", "Y").to_euler()


def chunk(tag, data):
    return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data))


def atlas(colors, path):
    # Discrete swatches with a horizontal shading ramp. Repeat vertically for mip padding.
    w, h = 256, 512
    rows = []
    for color in reversed(colors):
        rgb = fwgeom.rgb(color)
        rows.append(bytes(min(255, round(255 * c * (.46 + .86*x/(w-1))))
                          for x in range(w) for c in rgb))
    pixels = b"".join(b"\0"+rows[y*len(rows)//h] for y in range(h))
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w,h,8,2,0,0,0))
                     + chunk(b"IDAT", zlib.compress(pixels, 9)) + chunk(b"IEND", b""))


def export(group):
    name = "FW_" + group.name
    fbx = MEDIA / "models_X/WorldItems" / (name+".fbx")
    png = MEDIA / "textures/WorldItems" / (name+".png")
    fbx.parent.mkdir(parents=True, exist_ok=True)
    png.parent.mkdir(parents=True, exist_ok=True)
    colors, verts, faces, swatches = [], [], [], []
    parts=[]
    for ob in group.objects:
        if ob.type != "MESH":
            continue  # Lettering on the high resolution casts only.
        material = ob.active_material["paint"]
        if material not in colors:
            colors.append(material)
        me = ob.data
        base = len(verts)
        verts.extend(ob.matrix_world @ v.co for v in me.vertices)
        tag=assembly(group.name,ob)
        if not parts or parts[-1][0]!=tag:
            parts.append([tag, len(verts)])
        else:
            parts[-1][1]=len(verts)
        faces.extend(tuple(i+base for i in p.vertices) for p in me.polygons)
        swatches.extend([colors.index(material)] * len(me.polygons))
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    assert not mesh.validate()
    mesh.update()
    bm = bmesh.new()
    bm.from_mesh(mesh)
    assert all(e.is_manifold for e in bm.edges)
    assert all(f.calc_area() > 1e-12 for f in bm.faces)
    bm.free()
    assert len(colors) <= 32
    atlas(colors, png)
    uv = mesh.uv_layers.new(name="UVMap")
    key = Vector((-.28,-.45,1)).normalized()
    for poly, swatch in zip(mesh.polygons, swatches):
        # Per-face planar UVs share a swatch. Pre-shade lower faces and recesses.
        normal = poly.normal
        level = .51 + .32 * key.dot(normal) - .065 * max(0, 1-poly.center.z/.16)
        axis = normal.to_track_quat("Z", "Y").inverted()
        xy = [axis @ (verts[i]-poly.center) for i in poly.vertices]
        size = max(max(abs(p.x), abs(p.y)) for p in xy)
        for loop, pt in zip(poly.loop_indices, xy):
            uv.data[loop].uv = (level + .072 * pt.x/size, (swatch+.5+.22*pt.y/size)/len(colors))
    low = Vector([min(v[i] for v in verts) for i in range(3)])
    high = Vector([max(v[i] for v in verts) for i in range(3)])
    origin = (low + high) * .5
    origin.z = low.z
    for v in mesh.vertices:
        v.co = (v.co - origin) * 80
    mesh.update()
    mesh.calc_loop_triangles()
    assert len(mesh.loop_triangles) < 12000
    target = bpy.data.objects.new(name, mesh)
    s.collection.objects.link(target)
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    image = bpy.data.images.load(str(png))
    node = mat.node_tree.nodes.new("ShaderNodeTexImage")
    node.image = image
    mat.node_tree.links.new(node.outputs[0],mat.node_tree.nodes["Principled BSDF"].inputs[0])
    mesh.materials.append(mat)
    bpy.ops.object.select_all(action="DESELECT")
    target.select_set(True)
    bpy.context.view_layer.objects.active = target
    target.scale = (1/12,)*3
    original = FBXElem.add_string_unicode

    def relative(elem, value):
        if isinstance(value, str) and Path(value).is_absolute():
            value = Path(value).name
        original(elem, value)

    with patch.object(FBXElem, "add_string_unicode", relative):
        bpy.ops.export_scene.fbx(filepath=str(fbx), use_selection=True, object_types={"MESH"},
            global_scale=.01, apply_unit_scale=True, axis_forward="-Z", axis_up="Y",
            use_triangles=True, bake_anim=False, path_mode="STRIP", use_mesh_modifiers=False,
            mesh_smooth_type="FACE", colors_type="NONE")
    report = dict(meshes=len(group.objects), triangles=len(mesh.loop_triangles), colors=len(colors),parts=parts,
                  dimensions_m=[round(x,4) for x in high-low])
    bpy.data.objects.remove(target, do_unlink=True)
    bpy.data.meshes.remove(mesh)
    bpy.data.materials.remove(mat)
    bpy.data.images.remove(image)
    print("Game model", name, report, flush=True)
    return report


def frame(points, aspect=1):
    projected = [rotation.inverted() @ pt for pt in points]
    a = Vector([min(v[i] for v in projected) for i in range(3)])
    b = Vector([max(v[i] for v in projected) for i in range(3)])
    cam.location = rotation @ ((b+a)*.5) + delta
    cam.data.ortho_scale = 1.085 * max(b.x-a.x, (b.y-a.y)*aspect)


groups, report = [], {}
for fn in (PowerTiller, BagMower, SprayLine, BedRoller, RowDibbler, WheelHoe):
    group = fwgeom.GROUP = bpy.data.collections.new(fn.__name__)
    s.collection.children.link(group)
    fn()
    bpy.context.view_layer.update()
    pts = [o.matrix_world @ v.co for o in group.objects if o.type=="MESH" for v in o.data.vertices]
    report[group.name] = export(group)
    frame(pts)
    if "--fast" not in sys.argv:
        s.render.filepath = str(CACHE / (group.name+".png"))
        bpy.ops.render.render(write_still=True)
    groups.append(group)
    group.hide_render = True

(ART / "counts.json").write_text(json.dumps(report, indent=2)+"\n",encoding="utf8")
right = rotation @ Vector((1,0,0))
away = Vector((-right.y,right.x,0))
for index, group in enumerate(groups):
    group.hide_render = False
    offset = right*((index%3-1)*1.83) + away*((.5-index//3)*3.75)
    for obj in group.objects:
        obj.location += offset
bpy.context.view_layer.update()
s.render.resolution_x, s.render.resolution_y = 2400, 1440
frame([o.matrix_world@v.co for g in groups for o in g.objects if o.type=="MESH" for v in o.data.vertices], 5/3)
s.render.filepath = "//cache/Lineup.png"
s.cycles.samples = 32
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type == "VIEW_3D":
            space = area.spaces.active
            space.shading.color_type = "MATERIAL"
            space.shading.show_cavity = True
            space.overlay.show_overlays = False
            space.region_3d.view_perspective = "CAMERA"
            space.region_3d.view_camera_zoom = 8
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(ART/"Fieldworks.blend"), compress=True)
