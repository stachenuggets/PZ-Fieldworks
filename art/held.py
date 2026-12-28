"""Build the five chassis and five separate rotating assemblies.

Run from the source directory:
    blender -b --factory-startup --python-exit-code 1 -P art/held.py
    python art/held.py --verify

The second command needs assimp_py and numpy. Both commands use only the
project's own FBXs and handle coordinates. No game or extracted assets needed.
"""
import json
import sys
from pathlib import Path

ART = Path(__file__).resolve().parent
sys.path.insert(0,str(ART))
from mechanics import AXLES, SUPPORTS
MEDIA = ART.parent / "Fieldworks" / "42" / "media"
IN = MEDIA / "models_X" / "WorldItems"
OUT = MEDIA / "models_X" / "Static"
SCRIPT = MEDIA / "scripts" / "Fieldworks_Held.txt"
HANDLES = json.loads((ART / "handles.json").read_text(encoding="utf8"))
METRES_PER_RIG_UNIT = 1.8
FBX_UNITS_PER_METRE = 80.0


def xyz(a, b, c):
    return f"{a:.8f};{b:.8f};{c:.8f};"


def sequence(entries):
    return f"{len(entries)};\n" + ",\n".join(entries) + ";\n"


def build(kind, grips):
    import bpy

    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=str(IN / f"FW_{kind}.fbx"), use_image_search=False)
    obj, = bpy.context.scene.objects
    mesh = obj.data
    # Build.py records authored part membership before the single-mesh
    # ground item is flattened. Recover it here without spatial guessing.
    info=json.loads((ART/'counts.json').read_text())[kind]
    tags=[]
    groups={n:[] for n in ['Frame',*SUPPORTS.get(kind,{}),'Drive']}
    for tag,stop in info['parts']:
        tags.extend([tag]*(stop-len(tags)))
    assert len(tags)==len(mesh.vertices)
    for poly in mesh.polygons:
        part={tags[v] for v in poly.vertices}
        assert len(part)==1,(kind,poly.index,part)
        groups[part.pop()].append(poly.index)
    assert all(groups.values()),kind
    held=[p for tag,ids in groups.items() if tag!='Drive' for p in ids]
    # Record runs in original face order for an independent round-trip check.
    runs=[]
    for p in mesh.polygons:
        tag=tags[p.vertices[0]]
        if not runs or runs[-1][0]!=tag:
            runs.append([tag,0])
        runs[-1][1]+=1
    meta=dict(counts={tag:len(ids) for tag,ids in groups.items()},runs=runs)
    result=write_part(kind,grips,mesh,held,False)+write_part(kind,grips,mesh,groups['Drive'],True)
    if kind in SUPPORTS:
        from wheel_poses import generate
        generate(kind,grips,mesh,groups,held,write_part)
    return result, meta


def write_part(kind,grips,mesh,face_ids,rotor,variant=None):
    assert len(mesh.materials) == len(mesh.uv_layers) == 1
    uv = mesh.uv_layers.active.data
    _, rear, height = grips
    name = variant or ("FW_Drive_" if rotor else "FW_Held_") + kind
    if rotor:
        forward, height, _ = AXLES[kind]
        rear -= forward
    points, texcoords, normals, faces, face_normals = [], [], [], [], []
    point_ids, normal_ids = {}, {}

    # One .x vertex per position/UV pair. The artist may revise the paint
    # atlas without altering the grip placement or the animation tracks.
    for index in face_ids:
        poly=mesh.polygons[index]
        assert poly.loop_total == 3
        nx, ny, nz = poly.normal
        normal = xyz(nx, -ny, nz)
        if normal not in normal_ids:
            normal_ids[normal] = len(normals)
            normals.append(normal)
        ni = normal_ids[normal]
        indices = []
        # The authored tools face -Y in Blender. Reflect Y around the grip
        # midpoint and reverse the winding to keep the visible faces outside.
        for loop in reversed(list(poly.loop_indices)):
            vi = mesh.loops[loop].vertex_index
            u, v = uv[loop].uv
            key = (vi, u, v)
            if key not in point_ids:
                point_ids[key] = len(points)
                x, y, z = mesh.vertices[vi].co / FBX_UNITS_PER_METRE
                points.append(xyz(x / METRES_PER_RIG_UNIT,
                                  (rear - y) / METRES_PER_RIG_UNIT,
                                  (z - height) / METRES_PER_RIG_UNIT))
                # DirectX V is top-down. Assimp converts on import.
                texcoords.append(f"{u:.8f};{1-v:.8f};")
            indices.append(str(point_ids[key]))
        faces.append("3;" + ",".join(indices) + ";")
        face_normals.append(f"3;{ni},{ni},{ni};")

    assert 0 < len(points) < 65536
    content = (
        "xof 0303txt 0032\n\n"
        f"Frame {name} {{\n"
        "FrameTransformMatrix {\n"
        "1.0,0.0,0.0,0.0,0.0,1.0,0.0,0.0,0.0,0.0,1.0,0.0,0.0,0.0,0.0,1.0;;\n"
        "}\n"
        f"Mesh {name} {{\n"
        + sequence(points) + sequence(faces)
        + "MeshNormals {\n" + sequence(normals) + sequence(face_normals) + "}\n"
        + "MeshMaterialList {\n1;\n" + sequence(["0"] * len(faces))
        + "Material Paint {\n1.0;1.0;1.0;1.0;;\n8.0;\n0.0;0.0;0.0;;\n0.0;0.0;0.0;;\n"
        + f'TextureFilename {{ "FW_{kind}.png"; }}\n'
        + "}\n}\n"
        + "MeshTextureCoords {\n" + sequence(texcoords) + "}\n}\n}\n"
    )
    (OUT / (name + ".x")).write_text(content, encoding="ascii", newline="\n")
    print("Built", name, len(points), "vertices", len(faces), "triangles", flush=True)
    return (f"    model {name}\n"
            "    {\n"
            f"        mesh = Static/{name},\n"
            f"        texture = WorldItems/FW_{kind},\n"
            "        scale = 1.0,\n"
            "    }\n")


def verify(kind, grips):
    import assimp_py as ai
    import numpy as np

    # Match the B42 static-mesh pipeline. With MAKE_LEFT_HANDED the .x
    # loader preserves file XYZ and returns the opposite winding, which the
    # game's static renderer reverses again when it uploads element indices.
    flags = (ai.Process_FindInstances | ai.Process_MakeLeftHanded |
             ai.Process_LimitBoneWeights | ai.Process_Triangulate |
             ai.Process_OptimizeMeshes | ai.Process_RemoveRedundantMaterials |
             ai.Process_JoinIdenticalVertices)
    world = ai.import_file(str(IN / f"FW_{kind}.fbx"), flags)
    source, = world.meshes
    assert (MEDIA / "textures/WorldItems" / f"FW_{kind}.png").is_file()
    w = np.asarray(source.indices).reshape(-1, 3)
    # For FBX this Assimp flag also reflects the Z axis. Convert both
    # meshes back into authored metres and compare every triangle corner.
    half, rear, height = grips
    expected = np.asarray(source.vertices).reshape(-1, 3)[w] / FBX_UNITS_PER_METRE
    expected = expected * [1, -1, -1] + [0, rear, -height]
    meta=json.loads((ART/'parts.json').read_text())[kind]
    tags=np.array([tag for tag,num in meta['runs'] for _ in range(num)])
    actual=np.empty_like(expected)
    assert len(tags)==source.num_faces
    assert set(tags)=={'Frame','Drive',*SUPPORTS.get(kind,{})}
    for model,parts in [('Held',['Frame',*SUPPORTS.get(kind,{})]),('Drive',['Drive'])]:
        held=ai.import_file(str(OUT/f'FW_{model}_{kind}.x'),flags)
        prop,=held.meshes
        assert np.allclose(held.root_node.transformation, np.eye(4))
        ids=np.concatenate([np.flatnonzero(tags==part) for part in parts])
        assert 0<prop.num_faces==len(ids)
        assert prop.num_vertices<65536
        p=np.asarray(prop.indices).reshape(-1,3)
        vertices=np.asarray(prop.vertices).reshape(-1,3)[p]*METRES_PER_RIG_UNIT
        if model=='Drive':
            forward,z,_=AXLES[kind]
            vertices=vertices+[0,forward,z-height]
        actual[ids]=vertices
        np.testing.assert_allclose(np.asarray(prop.texcoords[0]).reshape(-1,2)[p],
                                   np.asarray(source.texcoords[0]).reshape(-1,2)[w[ids]],atol=1e-6)
        cross=np.cross(vertices[:,1]-vertices[:,0],vertices[:,2]-vertices[:,0])
        normals=np.asarray(prop.normals).reshape(-1,3)[p]
        assert np.all((cross[:,None,:]*normals).sum(axis=2)<0),"incorrect face winding"
    np.testing.assert_allclose(actual,expected,atol=2e-6)
    assert abs(actual[:, :, 2].min() + height) < 2e-6
    assert actual[:, :, 1].max() > .9 and actual[:, :, 1].min() < 0
    for x in (-half, half):
        # Both centered hand positions must be surrounded by a grip.
        lo = actual.min(axis=1)-[x, 0, 0]
        hi = actual.max(axis=1)-[x, 0, 0]
        assert np.any(np.all((lo < .032) & (hi > -.032), axis=1)), "grip missing"
    print(f"PASS {kind}  {source.num_faces} triangles  {height:.4f} m grip height", flush=True)


if __name__ == "__main__":
    if "--verify" in sys.argv:
        for kind, grips in HANDLES.items():
            verify(kind, grips)
    else:
        OUT.mkdir(parents=True, exist_ok=True)
        entries,layout=[],{}
        for kind,grips in HANDLES.items():
            entry,layout[kind]=build(kind,grips)
            entries.append(entry)
        (ART/'parts.json').write_text(json.dumps(layout,indent=2)+'\n')
        SCRIPT.write_text("module Base\n{\n" + "\n".join(entries) + "}\n",
                          encoding="ascii", newline="\n")
