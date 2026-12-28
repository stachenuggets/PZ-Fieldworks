"""Walking hold for the Power Tiller: one-piece held model, clips and pose rules.

    blender -b --factory-startup --python-exit-code 1 -P art/walk.py

The upper body and tool come from here. The legs stay the game's own, so the
operator walks, turns and crouches normally behind the handles.
"""
from collections import namedtuple
from pathlib import Path
from xml.etree import ElementTree as ET
import json, sys, uuid
sys.path.insert(0,str(Path(__file__).resolve().parent))
import bpy
import push, held
from math import pi
from mathutils import Matrix, Vector
from mechanics import SUPPORTS

KIND="PowerTiller"
MASK="fw_tiller_holding"
MEDIA=push.ROOT/"Fieldworks/42/media"
# frames, reach (m), hip height, lean of the lower and upper spine, shoulder
# sway, breathing, and signed tine turns per loop.
Carry=namedtuple("Carry","steps reach hip spine chest sway breath turns")
CLIPS={
    "Hold":  Carry(60,.430,.505,.04,.36,0,.012,-6),
    "Walk":  Carry(20,.430,.500,.04,.38,.045,.010,-2),
    "Crouch":Carry(60,.430,.455,.30,.42,.010,.012,-6),
}
MOVING=("ismoving",True)
SNEAK=("sneaking",True)
# node name: clip and extra conditions. The plain hold matches everything else.
NODES={
    "holding":("Hold",()),
    "walk":("Walk",(MOVING,("sneaking",False))),
    "sneak":("Crouch",(SNEAK,)),
}
# The hips and lower spine are set without their children, which are the legs.
BONES=(("Bip01",False),("Bip01_Pelvis",False),("Bip01_Spine",False),("Bip01_Spine1",True),
       ("Bip01_L_Clavicle",True),("Bip01_R_Clavicle",True),("Bip01_Prop1",True),("Bip01_Prop2",True))


def put(parent,tag,text):
    ET.SubElement(parent,tag).text=str(text)


def condition(root,node,name,kind,value):
    key=str(uuid.uuid5(uuid.NAMESPACE_OID,f"Fieldworks:{node}:{name}"))
    c=ET.SubElement(root,"m_Conditions",x_name=key)
    put(c,"m_Name",name); put(c,"m_Type",kind); put(c,"m_Value",value)


def save(root,path):
    path.parent.mkdir(parents=True,exist_ok=True)
    ET.indent(root,space="    ")
    ET.ElementTree(root).write(path,encoding="utf-8",xml_declaration=True)


def pose_node(suffix,clip,extra):
    name="fw_tiller_"+suffix
    root=ET.Element("animNode")
    put(root,"m_Name",name)
    put(root,"m_AnimName",f"Bob_FW_{clip}{KIND}")
    put(root,"m_deferredBoneAxis","Y")
    put(root,"m_Priority",10)
    put(root,"m_ConditionPriority",10)
    put(root,"m_BlendTime","0.20")
    put(root,"m_SpeedScale","1.00")
    condition(root,name,"RightHandMask","STRING",MASK)
    for variable,value in extra:
        condition(root,name,variable,"BOOL",str(value).lower())
    for other in NODES:
        if other!=suffix:
            t=ET.SubElement(root,"m_Transitions")
            put(t,"m_Target","fw_tiller_"+other)
            put(t,"m_blendInTime","0.2"); put(t,"m_blendOutTime","0.2")
    for bone,children in BONES:
        w=ET.SubElement(root,"m_SubStateBoneWeights")
        put(w,"boneName",bone)
        put(w,"weight","1.00")
        if not children: put(w,"includeDescendants","false")
    save(root,MEDIA/"AnimSets/player/maskingright"/(name+".xml"))


def till_node():
    """A slower native walk while the tines are in the ground. Slowing the
    clip itself keeps each foot planted; scaling the path would slide them."""
    name="FW_TillWalk"
    root=ET.Element("animNode")
    put(root,"m_Name",name)
    put(root,"m_AnimName","Bob_Walk")
    put(root,"m_ConditionPriority",20)
    put(root,"m_BlendTime","0.20")
    put(root,"m_SpeedScale","0.50")
    condition(root,name,"FWTilling","BOOL","true")
    condition(root,name,"isTurningAround","BOOL","false")
    for at in (.2,.65):
        e=ET.SubElement(root,"m_Events",x_name=str(uuid.uuid5(uuid.NAMESPACE_OID,f"Fieldworks:{name}:{at}")))
        put(e,"m_EventName","Footstep"); put(e,"m_TimePc",at); put(e,"m_ParameterValue","walk")
    save(root,MEDIA/"AnimSets/player/movement"/(name+".xml"))


WHEEL_POSES=6  # over half a turn, after which tread and hub repeat


def model():
    """Frame, wheels and tines in one mesh: B42 shows a two-handed item once.
    The game cannot turn a part of it, so each wheel position is a mesh, both
    for carrying and, without the tines, for tilling. Position 0 of the
    tilling frame is the existing FW_Held model."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=str(held.IN/f"FW_{KIND}.fbx"),use_image_search=False)
    obj,=bpy.context.scene.objects
    mesh,grips=obj.data,held.HANDLES[KIND]
    tags=[]
    for tag,stop in json.loads((held.ART/"counts.json").read_text())[KIND]["parts"]:
        tags.extend([tag]*(stop-len(tags)))
    assert len(tags)==len(mesh.vertices)
    everything=range(len(mesh.polygons))
    frame=[p.index for p in mesh.polygons if tags[p.vertices[0]]!="Drive"]
    distance,radius=SUPPORTS[KIND]["Transport"]
    centre=Vector((0,grips[1]-distance,radius))*held.FBX_UNITS_PER_METRE
    wheel=[(i,mesh.vertices[i].co.copy()) for i,tag in enumerate(tags) if tag=="Transport"]
    for pose in range(WHEEL_POSES):
        turn=Matrix.Rotation(pi*pose/WHEEL_POSES,3,"X")
        for i,co in wheel: mesh.vertices[i].co=centre+turn@(co-centre)
        mesh.update()
        suffix=f"_{pose}" if pose else ""
        held.write_part(KIND,grips,mesh,everything,False,"FW_Carry_"+KIND+suffix)
        if pose: held.write_part(KIND,grips,mesh,frame,False,"FW_Frame_"+KIND+suffix)


if __name__=="__main__":
    for clip,carry in CLIPS.items():
        push.export(KIND,[push.generate(KIND,n/carry.steps,carry) for n in range(carry.steps+1)],
                    f"Bob_FW_{clip}{KIND}")
    for suffix,(clip,extra) in NODES.items(): pose_node(suffix,clip,extra)
    till_node()
    model()
    print("Built the Power Tiller walking hold.",flush=True)
