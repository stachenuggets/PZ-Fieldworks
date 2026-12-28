"""Chemical injector connection and flow selection, including held models.

    blender -b --factory-startup --python-exit-code 1 -P art/injector_action.py
Add -- --render to write a 30 fps sequence to art/cache/injector_anim.
The source model is art/cache/injector_source.blend. Its local +Z is up,
the controls face -Y and the three meshes start in their connected pose.
The body stays fixed. In the B42 clip Prop1 drives the coupling, while
Prop2 carries the body and lever as one fixed object. The artist scene
uses a third mesh so that the rate lever can turn with the hand.
"""
from math import radians, pi, sqrt, sin
from pathlib import Path
import sys
import tempfile
import uuid
from unittest.mock import patch

import bpy
from mathutils import Matrix as M, Vector as V

ART = Path(__file__).resolve().parent
sys.path.insert(0,str(ART))
import service_motion as human
import service_kit as kit
import push
import held
from push import rx, rz, X, Y, Z
from service_motion import ease

OUT = ART.parent/"kit/ChemicalInjector"
SOURCE = ART/"cache/injector_source.blend"
TEXTURE = OUT/"ChemicalInjector.png"
NAME = "Bob_FW_ConnectInjector"
PARTS = ("Body","Connector","Selector")
STEPS = 84
# Operator faces -Y in Blender. Turn the pipe assembly toward the operator.
BASE = V((0,-.785,0))
FACE = rz(pi)
REFLECT = M.Diagonal((1,-1,1))
GRIP = V((-.265,-.162,.335))
PLUG = V((.305,-.294,.205))
KNOB = V((.046,-.160,.292))
SLIDE = .024
LOCK = radians(25)
TURN = radians(-70)
MEDIA = kit.MEDIA


def assembly(t):
    """Insert a keyed brass collar, lock it, then set the valve."""
    stroke = ease(t,.327,.434)
    secure = ease(t,.439,.534)
    select = ease(t,.696,.845)
    coupling = PLUG + Y*SLIDE*(1-stroke)
    swivel = M.Rotation((secure-1)*LOCK,3,-Y)
    dial = rz(TURN*select)
    return [(BASE+FACE@coupling, FACE@swivel),(BASE+FACE@KNOB, FACE@dial)]


def kneel(t):
    """Keep the left boot flat and the right toe and knee seated."""
    lower = ease(t,.013,.236)
    push_in = ease(t,.193,.316)-ease(t,.476,.624)
    adjust = ease(t,.527,.692)
    release = ease(t,.857,.997)
    lean = .385+.760*lower+.064*push_in-.077*adjust-.212*release
    gaze = .442+.554*lower+.126*push_in-.073*release
    hip = V((-.015-.048*push_in+.031*adjust,
             -.064+.113*lower+.012*adjust-.046*release,.78))
    toe = V((-.128,-.314,0))
    ankle = toe-rz(.092)@rx(-1.436)@V((0,.11952,-.11772))
    height = .078
    knee = V((ankle.x-.022,ankle.y+sqrt(.37224**2-.022**2-(ankle.z-height)**2),height))
    pelvis = rx(-.18*lean)@V((-.099,-.0054,0))
    delta = hip+pelvis-knee
    depth = height+sqrt(.4275**2-delta.x**2-delta.y**2)-pelvis.z
    hip.z = hip.z*(1-lower)+depth*lower
    legs = [(1,V((.411,.301,0)),0,None),(-1,toe,.40+1.036*lower,knee)]
    return hip,lean,gaze,legs


def movement(t):
    hip,lean,gaze,legs = kneel(t)
    parts = assembly(t)
    # The left glove braces the padded rail throughout the operation.
    brace = BASE+FACE@GRIP
    left = V((.207,-.286,.839)).lerp(brace,ease(t,.021,.265))
    left += V((.036,.096,.131))*ease(t,.894,.996)
    connector = parts[0][0]
    selector = parts[1][0]+parts[1][1]@V((.030,0,.005))
    right = V((-.206,-.335,.817)).lerp(connector,ease(t,.038,.308))
    # Lift clear of the receiver before crossing the front gauge rail.
    cross = ease(t,.548,.689)
    right = right.lerp(selector,cross)
    right += V((0,.041,.153))*sin(pi*cross)
    right += V((-.106,.122,.138))*ease(t,.857,.982)
    props = [(REFLECT@origin,REFLECT@axes@REFLECT) for origin,axes in parts]
    return hip,lean,gaze,legs,[REFLECT@left,REFLECT@right],props


def pose(t):
    # Reuse the original 45-joint biped's analytical reach constraints.
    # Shorten the knee descent to the first part of the longer action.
    move = movement(t)
    with patch.object(human,"movements",lambda *_:move):
        skeleton = human.pose("ConnectInjector",min(1,t*.416/.236))
    # Pronation follows the bayonet and the selector through their arcs.
    lock = ease(t,.439,.534)-ease(t,.548,.666)
    dial = ease(t,.696,.845)-ease(t,.879,.993)
    wrist = "Bip01_R_Hand"
    skeleton.loc[wrist] = skeleton.loc[wrist]@rx(-LOCK*lock+.88*TURN*dial).to_4x4()
    return skeleton


def write_action():
    samples = []
    for i in range(STEPS+1):
        try:
            samples.append(pose(i/STEPS))
        except ValueError as error:
            raise ValueError(f"Reach failure at sample {i}/{STEPS}") from error
    OUT.mkdir(parents=True,exist_ok=True)
    (ART/"cache").mkdir(exist_ok=True)
    path = OUT/(NAME+".x")
    with tempfile.TemporaryDirectory(dir=ART/"cache") as tmp:
        with patch.object(push,"OUT",Path(tmp)):
            original = "Bob_FW_PushConnectInjector"
            file = Path(tmp)/(original+".x")
            push.export("ConnectInjector",samples)
            artist = list(kit.sample_clip(file))
            # B42's two hand slots cannot articulate the rate lever as well
            # as the entire fixed skid and the sliding quick connector.
            neutral = samples[0].world["Bip01_Prop2"]
            for p in samples:
                p.loc["Bip01_Prop2"] = p.world["Bip01"].inverted()@neutral
            push.export("ConnectInjector",samples)
            data = file.read_text(encoding="ascii").replace(original,NAME)
    path.write_text(data,encoding="ascii",newline="\n")
    runtime = list(kit.sample_clip(path))
    assert len(runtime)==len(artist)
    for i,record in enumerate(runtime):
        for key,mat in record.items():
            if key=="Bip01_Prop2":
                kit.close(mat,runtime[0][key],.00025)
            else:
                kit.close(mat,artist[i][key])
    return artist


def static_part(name,groups):
    """Feed the existing held exporter the exact UVs from the artist meshes."""
    vertices,triangles,samples = [],[],[]
    for obj,offset in groups:
        mesh = obj.data
        mesh.calc_loop_triangles()
        base = len(vertices)
        vertices.extend((v.co+offset)*held.FBX_UNITS_PER_METRE for v in mesh.vertices)
        uv = mesh.uv_layers.active.data
        for face in mesh.loop_triangles:
            triangles.append(tuple(v+base for v in face.vertices))
            samples.extend(uv[i].uv.copy() for i in face.loops)
    combined = bpy.data.meshes.new(name)
    combined.from_pydata(vertices,[],triangles)
    combined.materials.append(groups[0][0].active_material)
    combined.update()
    paint = combined.uv_layers.new(name="Paint")
    for i,pair in enumerate(samples):
        paint.data[i].uv = pair
    record = held.write_part("ChemicalInjector",V(),combined,range(len(triangles)),False,name)
    bpy.data.meshes.remove(combined)
    return [record.replace("model "+name,"model "+name+suffix)
            .replace("WorldItems/FW_ChemicalInjector,","WorldItems/FW_ChemicalInjector"+suffix+",")
            for suffix in ("","_Scuffed","_Rusty")]


def runtime(parts):
    # Both versions use identical hand contacts. The game keeps the valve
    # still when the operator reaches across to it after locking the hose.
    clip = MEDIA/"anims_X/Bob"/(NAME+".x")
    clip.write_bytes((OUT/clip.name).read_bytes())
    uid = uuid.uuid5(uuid.NAMESPACE_URL,"fieldworks/action/ConnectInjector")
    xml = f'''<?xml version="1.0" encoding="utf-8"?>
<animNode>
    <m_Name>FW_ConnectInjector</m_Name>
    <m_AnimName>{NAME}</m_AnimName>
    <m_Looped>false</m_Looped>
    <m_BlendTime>0.10</m_BlendTime>
    <m_BlendOutTime>0.14</m_BlendOutTime>
    <m_SpeedScale>1.0</m_SpeedScale>
    <m_SyncTrackingEnabled>false</m_SyncTrackingEnabled>
    <m_Conditions x_name="{uid}">
        <m_Name>PerformingAction</m_Name>
        <m_Type>STRING</m_Type>
        <m_Value>FW_ConnectInjector</m_Value>
    </m_Conditions>
    <m_SubStateBoneWeights><boneName>Dummy01</boneName></m_SubStateBoneWeights>
    <m_SubStateBoneWeights><boneName>Translation_Data</boneName></m_SubStateBoneWeights>
</animNode>
'''
    node = MEDIA/"AnimSets/player/actions/FW_ConnectInjector.xml"
    node.write_text(xml,encoding="ascii",newline="\n")
    body,connector,selector = parts
    entries = static_part("FW_Service_Connector",[(connector,V())])
    entries += static_part("FW_Service_Selector",[(body,-KNOB),(selector,V())])
    script = MEDIA/"scripts/Fieldworks_InjectorModels.txt"
    script.write_text("module Base\n{\n"+"\n".join(entries)+"}\n",encoding="ascii",newline="\n")



def source_parts(s):
    """Link the authored meshes only long enough to bake their local pivots."""
    names = (*PARTS,"Grip","Plug","Knob")
    with bpy.data.libraries.load(str(SOURCE),link=False) as (src,dst):
        assert all(n in src.objects for n in names), src.objects
        dst.objects = list(names)
    sources = dict(zip(names,dst.objects))
    for o in sources.values():
        s.collection.objects.link(o)
    bpy.context.view_layer.update()
    for marker,expected in zip(("Grip","Plug","Knob"),(GRIP,PLUG,KNOB)):
        actual = sources[marker].matrix_world.translation
        assert (actual-expected).length<.0001,(marker,actual,expected)
    geometry = []
    for part,pivot in zip(PARTS,(V(),PLUG,KNOB)):
        obj = sources[part]
        obj.data.name="Source "+part
        me = obj.data.copy()
        me.transform(M.Translation(-pivot)@obj.matrix_world)
        me.materials.clear()
        me.update()
        geometry.append(me)
    for obj in sources.values():
        bpy.data.objects.remove(obj,do_unlink=True)
    material,image = kit.material(TEXTURE)
    objects = []
    for key,me in zip(PARTS,geometry):
        me.name = key
        me.materials.append(material)
        obj = bpy.data.objects.new(key,me)
        s.collection.objects.link(obj)
        objects.append(obj)
    return objects,image


def validate_contacts(poses):
    errors = []
    for n,pose in enumerate(poses):
        t = n/(len(poses)-1)
        left = pose["Bip01_L_Hand"]@V((0,.102,0))
        right = pose["Bip01_R_Hand"]@V((0,.102,0))
        a = pose["Bip01_Prop1"]@kit.SOCKET
        b = pose["Bip01_Prop2"]@kit.SOCKET
        if .265<=t<=.894:
            errors.append((left-(BASE+FACE@GRIP)).length)
        if .308<=t<=.548:
            errors.append((right-a.translation).length)
        elif .689<=t<=.857:
            errors.append((right-b@V((.030,0,.005))).length)
        for side in ("L","R"):
            toe = "Bip01_"+side+"_Toe0"
            # Keyed 30 Hz poses are planted. Half-tick interpolation follows
            # a short rotational arc between two exactly solved positions.
            assert (pose[toe].translation-poses[0][toe].translation).length<(.00035 if n%2 else .00001)
        if t>.238:
            knee = pose["Bip01_R_Calf"].translation
            assert (knee-poses[-1]["Bip01_R_Calf"].translation).length<.0003
        if n%2==0:
            for m,(center,rot) in zip((a,b),assembly(t)):
                kit.close(m,M.Translation(center)@rot.to_4x4())
    assert max(errors)<.001, max(errors)
    print("Peak hand error",round(1000*max(errors),3),"mm",flush=True)


def layout(s,rig,actor,parts):
    kit.scene_layout(s,rig,actor,parts,True)
    s.timeline_markers.clear()
    for name,n in [("Kneel",1),("Brace",46),("Seat fitting",56),("Lock",75),
                   ("Reach for selector",94),("Set flow",118),("Release",146)]:
        s.timeline_markers.new(name,frame=n)
    focus = V((0,-.49,.62))
    angle = V((-5.3,2.47,3.23))
    s.camera.location = focus+angle
    s.camera.rotation_euler = (-angle).to_track_quat("-Z","Y").to_euler()
    s.camera.data.ortho_scale = 2.19
    s.render.resolution_x = s.render.resolution_y = 768
    s.render.resolution_percentage = 100


def build():
    poses = write_action()
    assert len(poses)==2*STEPS+1
    validate_contacts(poses)
    s,rig,actor = kit.operator_scene("ChemicalInjector",poses)
    rig.animation_data.action.name = NAME
    character = OUT/"ChemicalInjector_Character.fbx"
    equipment = OUT/"ChemicalInjector_Equipment.fbx"
    kit.export(character,[rig,actor])
    parts,image = source_parts(s)
    runtime(parts)
    base = M.Translation(BASE)@FACE.to_4x4()
    motion = [[base,p["Bip01_Prop1"]@kit.SOCKET,p["Bip01_Prop2"]@kit.SOCKET] for p in poses]
    parts[0].matrix_world = base
    for n,world in enumerate(motion,1):
        for obj,mat in zip(parts[1:],world[1:]):
            kit.key(obj,mat,n)
    s.frame_set(1)
    kit.export(equipment,parts)
    for obj,bone in zip(parts[1:],("Bip01_Prop1","Bip01_Prop2")):
        obj.animation_data_clear()
        obj.parent = rig
        obj.parent_type = "BONE"
        obj.parent_bone = bone
        obj.matrix_parent_inverse = M.Identity(4)
        obj.matrix_basis = M.Translation((0,-rig.data.bones[bone].length,0))@kit.SOCKET
    layout(s,rig,actor,parts)
    for n,world in enumerate(motion,1):
        s.frame_set(n)
        for obj,target in zip(parts,world):
            kit.close(obj.matrix_world,target)
    s.frame_set(1)
    image.pack()
    image.filepath = bpy.path.relpath(str(TEXTURE))
    bpy.context.preferences.filepaths.save_version = 0
    bpy.data.orphans_purge(do_recursive=True)
    assert len(bpy.data.actions)==1
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT/"ChemicalInjector.blend"),compress=True)

    s = kit.load_fbx(character)
    rig, = [o for o in s.objects if o.type=="ARMATURE"]
    actor, = [o for o in s.objects if o.type=="MESH"]
    assert len(s.objects)==2 and len(rig.data.bones)==45 and actor.find_armature()==rig
    for n,pose in enumerate(poses,1):
        s.frame_set(n)
        for joint,target in pose.items():
            kit.close(rig.matrix_world@rig.pose.bones[joint].matrix,target,.0003)

    s = kit.load_fbx(equipment)
    assert len(s.objects)==3
    for part in PARTS:
        kit.check_mesh(s.objects[part],TEXTURE)
    for n,world in enumerate(motion,1):
        s.frame_set(n)
        for part,target in zip(PARTS,world):
            kit.close(s.objects[part].matrix_world,target)
    print("PASS",NAME,len(poses),"samples at 60 Hz, 45 bones, 3 parts and atlas",flush=True)


def render(preview=False):
    bpy.ops.wm.open_mainfile(filepath=str(OUT/"ChemicalInjector.blend"))
    s = bpy.context.scene
    pref = bpy.context.preferences.addons["cycles"].preferences
    try:
        pref.compute_device_type = "OPTIX"
        pref.refresh_devices()
        if any(d.type=="OPTIX" for d in pref.devices):
            for dev in pref.devices:
                dev.use = dev.type=="OPTIX"
            s.cycles.device = "GPU"
            s.cycles.denoiser = "OPTIX"
    except (TypeError,RuntimeError):
        pass
    s.cycles.samples = 8 if preview else 20
    s.render.use_persistent_data = True
    folder = ART/"cache"/"injector_anim"
    folder.mkdir(parents=True,exist_ok=True)
    for i in ([1,30,50,66,85] if preview else range(1,STEPS+2)):
        s.frame_set(2*i-1)
        s.render.filepath = str(folder/f"{i:04d}.png")
        bpy.ops.render.render(write_still=True)


if __name__=="__main__":
    args = sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
    if "--render-only" not in args:
        build()
    if "--render" in args or "--render-only" in args or "--preview" in args:
        render("--preview" in args)
