"""Check the injector's game motion and its higher-detail artist scene.

    python tools/check_injector_motion.py
    blender -b --factory-startup --python-exit-code 1 -P tools/check_injector_motion.py

verify() reads the two-prop runtime files through Assimp. The Blender check
independently opens the saved three-piece scene and reimports both FBXs.
"""
from math import atan2, degrees
from pathlib import Path
import re
import sys
from xml.etree import ElementTree as ET

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
KIT = ROOT / "kit/ChemicalInjector"
MEDIA = ROOT / "Fieldworks/42/media"
ACTION = "FW_ConnectInjector"
CLIP = "Bob_"+ACTION
PROPS = ("FW_Service_Connector","FW_Service_Selector")


def check(ok, detail):
    if not ok:
        raise ValueError("Injector motion: "+detail)


def static_model(name,script):
    import assimp_py as ai
    for finish in ("","_Scuffed","_Rusty"):
        model = re.findall(r"\bmodel\s+"+name+finish+r"\s*\{([^}]*)\}",script)
        check(len(model)==1,name+finish+" missing or duplicated")
        fields = dict(re.findall(r"(\w+)\s*=\s*([^,\s]+)",model[0]))
        atlas = "WorldItems/FW_ChemicalInjector"+finish
        check(fields.get("mesh")=="Static/"+name and fields.get("texture")==atlas
              and fields.get("scale")=="1.0",name+finish+" mesh, scale or texture")
        check((MEDIA/"textures"/(atlas+".png")).is_file(),atlas+" missing")
    flags = (ai.Process_Triangulate | ai.Process_ValidateDataStructure |
             ai.Process_MakeLeftHanded | ai.Process_JoinIdenticalVertices)
    scene = ai.import_file(str(MEDIA/"models_X/Static"/(name+".x")),flags)
    mesh, = scene.meshes
    xyz = np.array(mesh.vertices).reshape(-1,3)*1.8
    tri = np.asarray(mesh.indices).reshape(-1,3)
    normals = np.asarray(mesh.normals).reshape(-1,3)
    uv = np.asarray(mesh.texcoords[0]).reshape(-1,2)
    check(np.allclose(scene.root_node.transformation,np.eye(4)),name+" parent transform")
    check(0<len(tri)<12000 and len(xyz)<65536 and np.isfinite(xyz).all(),name+" geometry")
    check(len(uv)==len(xyz) and (uv>=0).all() and (uv<=1).all(),name+" UV range")
    a,b,c = xyz[tri].transpose(1,0,2)
    dots = (np.cross(b-a,c-a)[:,None,:]*normals[tri]).sum(axis=-1)
    check((dots<0).all(),name+" winding or degenerate triangle")
    return xyz


def contacts(data,connector,body):
    # Coordinates in metres, X to operator's left, Y forward, Z up.
    a,b = data["Prop1"],data["Prop2"]
    plug = np.array([-.305,.491,.205])
    knob = np.array([-.046,.625,.292])
    brace = np.array([.265,.623,.335])
    check(np.allclose(b,b[0],atol=.00001),"fixed skid moves with valve")
    check(np.allclose(b[0,:3,3],knob,atol=.00001),"valve axis")
    check(np.allclose(a[-1,:3,3],plug,atol=.00001),"fitting endpoint")
    check(np.allclose(a[0,:3,3],plug+[0,.024,0],atol=.00001),"24 mm stroke")
    check(np.all(np.diff(a[:,1,3])<.00001) and
          np.allclose(a[37:,:3,3],plug,atol=.00001),"lock before seating")
    turn = a[0,:3,:3].T@a[-1,:3,:3]
    check(abs(degrees(atan2(turn[2,0],turn[0,0]))-25)<.01,"25 degree bayonet lock")
    check(np.allclose(a[45:],a[-1],atol=.00001),"coupling drifts after locking")
    check(np.linalg.norm(connector,axis=1).min()<.04,"fitting origin separated")
    placed = body@b[0,:3,:3].T+knob
    check(abs(placed[:,2].min())<.0001,"skid fails to meet ground")
    for point,limit in ((brace,.08),(plug,.04),(knob,.03)):
        check(np.linalg.norm(placed-point,axis=1).min()<limit,"control disconnected")
    for side in ("L","R"):
        toes = data[side+"_Toe0"][:,:3,3]
        check(np.allclose(toes,toes[0],atol=.00001) and abs(toes[0,2])<.00001,"foot slide")
    knee = data["R_Calf"][21:,:3,3]
    check(np.allclose(knee,knee[0],atol=.0001) and abs(knee[0,2]-.078)<.0001,"knee drift")
    left,right = (data[side+"_Hand"][:,:3,:]@np.array([.102,0,0,1]) for side in ("L","R"))
    check(np.allclose(left[23:76],brace,atol=.0001),"grip lost")
    check(np.allclose(right[26:47],a[26:47,:3,3],atol=.0001),"coupling contact")
    arc = right[58:72]-knob
    check(np.allclose(np.linalg.norm(arc[:,:2],axis=1),.03,atol=.0001)
          and np.allclose(arc[:,2],.005,atol=.0001),"hand leaves dial")
    sweep = np.degrees(np.ptp(np.unwrap(np.arctan2(arc[:,1],arc[:,0]))))
    check(abs(sweep-70)<.12,"hand sweep at static valve")


def verify():
    from check_service import decoded
    xml = ET.parse(MEDIA/"AnimSets/player/actions"/(ACTION+".xml"))
    expected = {"m_Name":ACTION,"m_AnimName":CLIP,"m_Looped":"false","m_SpeedScale":"1.0",
                "m_Conditions/m_Name":"PerformingAction","m_Conditions/m_Value":ACTION}
    for key,value in expected.items():
        check(xml.findtext(key)==value,"XML "+key)
    lua = (MEDIA/"lua/shared/Fieldworks_Action.lua").read_text(encoding="utf8")
    binding = r'"\s*,\s*"'.join((ACTION,*PROPS))
    check(re.search(r'"'+binding+r'"',lua),"Lua clip and hand order")
    script = (MEDIA/"scripts/Fieldworks_InjectorModels.txt").read_text()
    check(re.search(r"\bmodule\s+Base\b",script),"model module")
    connector,body = [static_model(name,script) for name in PROPS]
    path = MEDIA/"anims_X/Bob"/(CLIP+".x")
    check(path.read_bytes()==(KIT/path.name).read_bytes(),"kit/game clip mismatch")
    check((MEDIA/"textures/WorldItems/FW_ChemicalInjector.png").read_bytes()==
          (KIT/"ChemicalInjector.png").read_bytes(),"kit/game atlas mismatch")
    for left_handed in (False,True):
        contacts(decoded("ConnectInjector",85,left_handed),connector,body)
    print("PASS injector runtime: 85 keys, both hands, 24 mm coupling, 25 degree lock, fixed skid and six model bindings")


def verify_blender():
    import bpy
    from mathutils import Vector
    bpy.ops.wm.open_mainfile(filepath=str(KIT/"ChemicalInjector.blend"))
    s = bpy.context.scene
    check((s.frame_start,s.frame_end,s.render.fps)==(1,169,60),"artist frame range")
    check(len(bpy.data.actions)==1 and bpy.data.actions[0].name==CLIP,"artist animation")
    atlas, = [i for i in bpy.data.images if i.filepath=="//ChemicalInjector.png"]
    check(atlas.packed_file and bytes(atlas.packed_file.data)==(KIT/"ChemicalInjector.png").read_bytes(),
          "packed texture mismatch")
    rig, = [o for o in s.objects if o.type=="ARMATURE"]
    names = ("Body","Connector","Selector")
    body,plug,dial = [s.objects[k] for k in names]
    check(plug.parent_bone=="Bip01_Prop1" and dial.parent_bone=="Bip01_Prop2","artist sockets")
    parts,bones = [],[]
    for n in range(1,170):
        s.frame_set(n)
        parts.append({name:s.objects[name].matrix_world.copy() for name in names})
        bones.append({b.name:rig.matrix_world@b.matrix for b in rig.pose.bones})
        if 117<=n<=144:
            hand = bones[-1]["Bip01_R_Hand"]@Vector((0,.102,0))
            check((hand-dial.matrix_world@Vector((.03,0,.005))).length<.0005,"hand on moving lever")
    delta = parts[0]["Selector"].inverted()@parts[-1]["Selector"]
    check(abs(degrees(atan2(delta[1][0],delta[0][0]))+70)<.01,"artist lever sweep")
    for role,frames in (("Equipment",parts),("Character",bones)):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        s = bpy.context.scene
        s.render.fps = 60
        bpy.ops.import_scene.fbx(filepath=str(KIT/("ChemicalInjector_"+role+".fbx")),
                                 anim_offset=0,use_image_search=False)
        if role=="Character":
            rig, = [o for o in s.objects if o.type=="ARMATURE"]
            check(len(s.objects)==2 and len(rig.data.bones)==45,"actor-only FBX")
        else:
            check(set(s.objects.keys())==set(names),"equipment-only FBX")
        for n,expected in enumerate(frames,1):
            s.frame_set(n)
            for key,mat in expected.items():
                actual = (s.objects[key].matrix_world if role=="Equipment"
                          else rig.matrix_world@rig.pose.bones[key].matrix)
                check(max(abs(v) for row in actual-mat for v in row)<.0003,f"{key} frame {n}")
    print("PASS injector artist scene: 169 frames, actor and equipment FBXs, packed atlas, 70 degree lever sweep")


if __name__=="__main__":
    verify_blender() if "bpy" in sys.modules else verify()
