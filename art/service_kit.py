"""Build and round-trip the SprayLine and BagMower emptying artist files.

    blender -b --factory-startup --python-exit-code 1 -P art/service_kit.py

All inputs are in this project. The .x service tracks drive both sides of
each pair. The Blender timelines contain the action once, without extra holds.
"""
from math import pi
from pathlib import Path
import re
from shutil import copyfile
from unittest.mock import patch

import bpy
from io_scene_fbx.encode_bin import FBXElem
from mathutils import Matrix as M, Quaternion, Vector as V

ART = Path(__file__).resolve().parent
MEDIA = ART.parent / "Fieldworks/42/media"
KIT = ART.parent / "kit"
METRES = 1.8
MIRROR = M.Diagonal((1,-1,1,1))
SOCKET = M.Rotation(pi/2,4,"Z")
GRIP = V((0,.122,.537))
EXTRA = {"Transport","Front","Rear"}


def sample_clip(path):
    """Read our DirectX hierarchy. Interpolate local rotations before FK."""
    raw = path.read_text(encoding="ascii")
    parents, stack, tracks = {}, {}, {}
    for head in re.finditer(r"^( *)Frame (\w+) \{",raw,re.M):
        depth = len(head[1])
        stack[depth] = head[2]
        if head[2].startswith("Bip01"):
            parents[head[2]] = stack[depth-1]
    for key,block in re.findall(r" Animation \{\s*\{ (\w+) \}(.*?)\n \}",raw,re.S):
        def values(label):
            content = re.search("AnimationKey "+label+r" \{(.*?)\}",block,re.S)[1]
            return {int(t)//160: [float(x) for x in val.split(",")]
                    for t,val in re.findall(r"(\d+);[34];([^;]+);;",content)}
        rotations = {k:Quaternion((w,-x,-y,-z)).normalized()
                     for k,(w,x,y,z) in values("R").items()}
        tracks[key] = rotations, {k:V(p)*METRES for k,p in values("T").items()}
    last = max(tracks["Bip01"][0])
    for tick in range(2*last+1):
        n = tick//2
        world = {}
        for name,parent in parents.items():
            rot,loc = tracks[name]
            q,p = rot.get(n,rot[0]), loc.get(n,loc[0])
            if tick%2:
                q = q.slerp(rot.get(n+1,rot[0]),.5)
                p = p.lerp(loc.get(n+1,loc[0]),.5)
            m = q.to_matrix().to_4x4()
            m.translation = p
            world[name] = m if parent=="Dummy01" else world[parent]@m
        pose = {k:MIRROR@v@MIRROR@SOCKET.inverted() for k,v in world.items()}
        pose["Dummy01"] = pose["Translation_Data"] = M.Identity(4)
        assert len(pose)==45
        yield pose


def select(objects):
    bpy.ops.object.select_all(action="DESELECT")
    for obj in objects:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = objects[0]


def export(path, objects, animated=True):
    select(objects)
    write_string = FBXElem.add_string_unicode

    def portable(element,value):
        if value==bpy.data.filepath:
            value = bpy.context.scene.name+".blend"
        elif Path(value).is_absolute():
            value = Path(value).name
        write_string(element,value)

    with patch.object(FBXElem,"add_string_unicode",portable):
        status = bpy.ops.export_scene.fbx(
            filepath=str(path), use_selection=True, object_types={"MESH","ARMATURE"},
            path_mode="RELATIVE", axis_forward="-Z", axis_up="Y", global_scale=1,
            apply_unit_scale=True, apply_scale_options="FBX_SCALE_UNITS", use_space_transform=True,
            add_leaf_bones=False, use_armature_deform_only=False, use_mesh_modifiers=False,
            bake_anim=animated, bake_anim_use_all_bones=True, bake_anim_use_all_actions=False,
            bake_anim_use_nla_strips=False, bake_anim_step=1, bake_anim_simplify_factor=0,
            bake_anim_force_startend_keying=True)
    assert status=={"FINISHED"}, path
    assert str(ART.parent).encode() not in path.read_bytes(), path


def key(obj,mat,n):
    prev = obj.rotation_quaternion.copy()
    obj.rotation_mode = "QUATERNION"
    obj.matrix_basis = mat
    if prev.dot(obj.rotation_quaternion)<0:
        obj.rotation_quaternion.negate()
    for channel in ("location","rotation_quaternion"):
        obj.keyframe_insert(channel,frame=n,group=obj.name)


def material(path):
    mat = bpy.data.materials.new(path.stem+" enamel")
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    tex = nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(str(path))
    nodes.active = tex
    shader = nodes["Principled BSDF"]
    shader.inputs["Roughness"].default_value = .58
    mat.node_tree.links.new(tex.outputs["Color"],shader.inputs["Base Color"])
    return mat, tex.image


def service_mesh(part,mat,pivot):
    """Preserve the rigid vertices and the exact atlas samples in the mod."""
    key = "FW_Service_"+part
    lines = (MEDIA/"models_X/Static"/(key+".x")).read_text().splitlines()

    def section(start,sep):
        count = int(lines[start].rstrip(";"))
        return [row.rstrip(",;").split(sep) for row in lines[start+1:start+count+1]]

    start = lines.index("Mesh "+key+" {")+1
    coords = section(start,";")
    points = [V((float(x),-float(y),float(z)))*METRES-pivot for x,y,z in coords]
    faces = section(start+len(coords)+1,",")
    triangles = [(int(c),int(b),int(a[2:])) for a,b,c in faces]
    me = bpy.data.meshes.new(part)
    me.from_pydata(points,[],triangles)
    me.update()
    pairs = section(lines.index("MeshTextureCoords {")+1,";")
    uv = me.uv_layers.new(name="Paint")
    for loop in me.loops:
        u,v = pairs[loop.vertex_index]
        uv.data[loop.index].uv = float(u),1-float(v)
    me.materials.append(mat)
    obj = bpy.data.objects.new(part,me)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def handle_center(mesh):
    # Find the two end rings of the 254 mm padded sleeve by separation.
    rings = {}
    for v in mesh.vertices:
        if v.co.z>.50:
            rings.setdefault(round(v.co.x,5),set()).add(tuple(round(x,6) for x in v.co))
    pairs = []
    for x,points in rings.items():
        end = rings.get(round(x+.254,5),set())
        if len(points)==len(end)==10:
            sample = [V(p) for p in points|end]
            center = sum(sample,V())/20
            if all(abs((p-center).yz.length-.024)<.00001 for p in sample):
                pairs.append(center)
    assert len(pairs)==1, pairs
    return pairs[0]


def load_fbx(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.render.fps = 60
    bpy.ops.import_scene.fbx(filepath=str(path),anim_offset=0,use_image_search=False)
    return s


def check_mesh(obj,texture):
    assert obj.type=="MESH" and obj.data.uv_layers.active
    node = next(t for t in obj.active_material.node_tree.nodes if t.type=="TEX_IMAGE")
    assert node.image and node.image.has_data
    assert Path(bpy.path.abspath(node.image.filepath)).resolve()==texture.resolve()
    assert all(0<=v<=1 for pair in obj.data.uv_layers.active.data for v in pair.uv)


def static_reel(out,texture):
    """The carry model has all three stakes clipped to the storage rack."""
    s = load_fbx(MEDIA/"models_X/WorldItems/FW_SprayLine.fbx")
    s.name = "SprayLine"
    obj, = s.objects
    obj.name = obj.data.name = "SprayLine"
    obj.matrix_world = M.Identity(4)
    obj.data.transform(M.Scale(1/80,4))
    center = handle_center(obj.data)
    obj.data.transform(M.Translation(-center))
    obj.data.update()
    mat,_ = material(texture)
    obj.data.materials.clear()
    obj.data.materials.append(mat)
    bpy.context.view_layer.update()
    path = out/"SprayLine.fbx"
    export(path,[obj],False)
    s = load_fbx(path)
    obj, = s.objects
    assert not bpy.data.actions
    check_mesh(obj,texture)
    close(obj.matrix_world,M.Identity(4))
    assert abs(min(v.co.z for v in obj.data.vertices)+GRIP.z)<.00001
    # Move a temporary copy of the coordinates up so the handle scan can
    # reject the second rack and the feet using the same height criterion.
    obj.data.transform(M.Translation(GRIP))
    assert (handle_center(obj.data)-GRIP).length<.000002
    print("PASS folded SprayLine, grip midpoint and atlas", flush=True)


def operator_scene(name,poses):
    bpy.ops.wm.open_mainfile(filepath=str(ART/"Fieldworks-Pushing.blend"))
    s = bpy.context.scene
    s.name = name
    for obj in list(s.objects):
        if obj.name.startswith(("FW_Held_","FW_Drive_","Mechanism view")):
            bpy.data.objects.remove(obj,do_unlink=True)
    s.timeline_markers.clear()
    s.frame_start,s.frame_end = 1,len(poses)
    s.render.fps = 60
    s.render.filepath = "//renders/"+name+"_"
    s.frame_set(1)
    rig = next(o for o in s.objects if o.type=="ARMATURE")
    rig.animation_data_clear()
    body = [o for o in s.objects if o.type=="MESH" and o.name!="Floor"]
    assert all(o.find_armature()==rig for o in body)
    select(body)
    bpy.ops.object.join()
    actor = bpy.context.object
    actor.name = actor.data.name = "Fieldworks operator"
    rig.name = rig.data.name = name+" rig"
    select([rig])
    bpy.ops.object.mode_set(mode="EDIT")
    bones = rig.data.edit_bones
    for old in EXTRA:
        bones.remove(bones[old])
    for label in ("Dummy01","Translation_Data"):
        b = bones.new(label)
        b.head = (0,0,0)
        b.tail = (0,.1,0)
    bones["Bip01"].parent = bones["Dummy01"]
    bpy.ops.object.mode_set(mode="OBJECT")
    for b in rig.data.bones:
        if b.name not in poses[0]:
            b.name = "Bip01_"+b.name
    rest = {b.name:b.matrix_local.copy() for b in rig.data.bones}
    assert rest.keys()==poses[0].keys()
    assert all(group.name in rig.data.bones for group in actor.vertex_groups)
    for n,pose in enumerate(poses,1):
        for joint,pb in rig.pose.bones.items():
            basis,local = rest[joint],pose[joint]
            if pb.parent:
                p = pb.parent.name
                basis = rest[p].inverted()@basis
                local = pose[p].inverted()@local
            key(pb,basis.inverted()@local,n)
    s.frame_set(1)
    return s,rig,actor


def close(actual,expected,tol=.00008):
    error = max(abs(v) for row in actual-expected for v in row)
    assert error<tol,(error,actual,expected)


def scene_layout(s,rig,actor,parts,spray):
    cam = s.camera = s.objects["Operator view"]
    if spray:
        center,angle,span = (-.13,-.20,.62),(1.8,-5.3,3.1),2.14
        marks = [("Kneel",1),("Pull hose",40),("Press stake",91),("Seated",103)]
    else:
        center,angle,span = (0,-.58,.68),(5.5,-2.7,2.4),2.46
        marks = [("Release",1),("Lift",13),("Tip",36),("Shake",56),("Reattach",86)]
    cam.location = V(center)+V(angle)
    cam.rotation_euler = (-V(angle)).to_track_quat("-Z","Y").to_euler()
    cam.data.ortho_scale = span
    for title,n in marks:
        s.timeline_markers.new(title,frame=n)
    for title,objects in [("Operator",[rig,actor]),("Equipment",parts),
                          ("Studio",[cam,s.objects["Floor"],*[o for o in s.objects if o.type=="LIGHT"]])]:
        collection = bpy.data.collections.new(title)
        s.collection.children.link(collection)
        for o in objects:
            for old in list(o.users_collection):
                old.objects.unlink(o)
            collection.objects.link(o)
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type=="VIEW_3D":
                space = area.spaces.active
                space.shading.color_type = "TEXTURE"
                space.overlay.show_overlays = False
                space.region_3d.view_perspective = "CAMERA"
                space.region_3d.view_camera_zoom = 5
    select([rig])
    bpy.ops.object.select_all(action="DESELECT")


def build(tool,action,models):
    spray = tool=="SprayLine"
    name = tool if spray else tool+"_EmptyBag"
    out = KIT/tool
    out.mkdir(parents=True,exist_ok=True)
    texture = out/(tool+".png")
    source = MEDIA/("textures/WorldItems/FW_"+tool+".png")
    if not texture.exists() or texture.read_bytes()!=source.read_bytes():
        copyfile(source,texture)
    if spray:
        copyfile(MEDIA/"textures/Item_FW_SprayLine.png",out/"SprayLine_Icon.png")
        static_reel(out,texture)
    clip = "Bob_FW_"+action
    path = out/(clip+".x")
    copyfile(MEDIA/"anims_X/Bob"/path.name,path)
    poses = list(sample_clip(path))
    assert len(poses)==(109 if spray else 103)
    s,rig,actor = operator_scene(name,poses)
    rig.animation_data.action.name = clip
    character = out/(name+"_Character.fbx")
    export(character,[rig,actor])
    mat,image = material(texture)
    pivots = [GRIP if spray else V(),V()]
    parts = [service_mesh(label,mat,pivot) for label,pivot in zip(models,pivots)]
    sockets = [("Bip01_Prop"+str(i),SOCKET@M.Translation(pt)) for i,pt in enumerate(pivots,1)]
    motion = [[pose[bone]@offset for bone,offset in sockets] for pose in poses]
    for n,transforms in enumerate(motion,1):
        for obj,world in zip(parts,transforms):
            key(obj,world,n)
    s.frame_set(1)
    equipment = out/(name+"_Equipment.fbx")
    export(equipment,parts)

    # Bake FBX objects independently. Keep live bone links in the editable scene.
    for o,(bone,offset) in zip(parts,sockets):
        o.animation_data_clear()
        o.parent = rig
        o.parent_type = "BONE"
        o.parent_bone = bone
        o.matrix_parent_inverse = M.Identity(4)
        o.matrix_basis = M.Translation((0,-rig.data.bones[bone].length,0))@offset
    scene_layout(s,rig,actor,parts,spray)
    for n,transforms in enumerate(motion,1):
        s.frame_set(n)
        for obj,world in zip(parts,transforms):
            close(obj.matrix_world,world)
    s.frame_set(1)
    image.pack()
    image.filepath = bpy.path.relpath(str(texture))
    bpy.context.preferences.filepaths.save_version = 0
    bpy.data.orphans_purge(do_recursive=True)
    assert len(bpy.data.actions)==1
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(name+".blend")),compress=True)

    s = load_fbx(character)
    rig, = [o for o in s.objects if o.type=="ARMATURE"]
    actor, = [o for o in s.objects if o.type=="MESH"]
    assert len(s.objects)==2 and len(rig.data.bones)==45 and actor.find_armature()==rig
    for n,pose in enumerate(poses,1):
        s.frame_set(n)
        for joint,m in pose.items():
            close(rig.matrix_world@rig.pose.bones[joint].matrix,m,.0003)

    s = load_fbx(equipment)
    assert len(s.objects)==2
    for part in models:
        check_mesh(s.objects[part],texture)
    for n,transforms in enumerate(motion,1):
        s.frame_set(n)
        for part,target in zip(models,transforms):
            close(s.objects[part].matrix_world,target)
    print("PASS",name,len(poses),"samples at 60 Hz, 45 bones, 2 props and atlas",flush=True)


if __name__=="__main__":
    build("SprayLine","SetSprinkler",("Reel","Stake"))
    build("BagMower","EmptyBag",("Mower","Catcher"))
