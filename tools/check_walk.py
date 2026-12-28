"""Check the held Power Tiller: clips, one-piece model, pose rules and item wiring."""
import re
from xml.etree import ElementTree as ET
import assimp_py as ai
import numpy as np
from check_clips import MEDIA, GRIPS, check, keys, matrix, walk

CLIPS={"holding":"Hold","walk":"Walk","sneak":"Crouch"}
FLAGS=ai.Process_Triangulate|ai.Process_ValidateDataStructure


def clip(name):
    scene=ai.import_file(str(MEDIA/"anims_X/Bob"/(name+".x")),FLAGS)
    anim,=scene.animations
    check(anim.name==name,name+" has another AnimationSet name")
    n=round(30*anim.duration/anim.ticks_per_second)+1
    tracks={t.node_name:t for t in anim.channels}
    world={}
    for node in walk(scene.root_node):
        t=tracks.get(node.name)
        if t:
            world[node.name]=world.get(node.parent_name,np.eye(4))@matrix(
                keys(t,"position",anim.duration)[1],keys(t,"rotation",anim.duration)[1],n)
    bar=world["Bip01_Prop1"][:,:3,3]*1.8
    width,_,height=GRIPS["PowerTiller"]
    check(np.allclose(bar,bar[0],atol=.0002),name+" moves the tool against its operator")
    check(np.allclose(bar[:,1],height,atol=.0002),name+" lifts the wheels")
    hub=world["Bip01_Prop2"][:,:3,3]*1.8
    check(np.allclose(hub-bar,[0,.168-height,.942],atol=.0003),name+" tines off their axle")
    turn=world["Bip01_Prop2"][:,:3,:3]
    step=np.einsum("nij,nij->n",turn[1:],turn[:-1])
    check(np.all(step<2.9),name+" tines do not spin")
    for side,sign in (("L",1),("R",-1)):
        hand=world[f"Bip01_{side}_Hand"][:,:3,3]*1.8
        gap=np.linalg.norm(hand-bar-[sign*width,0,0],axis=1)
        check(gap.max()<.12,f"{name} {side} hand leaves its grip")


def verify():
    items=(MEDIA/"scripts/Fieldworks_Items.txt").read_text(encoding="utf-8-sig")
    item=re.search(r"item PowerTiller\s*{([^}]+)}",items).group(1)
    model,mask=re.search(r"ReplaceInPrimaryHand = (\w+) (\w+),",item).groups()
    lua=(MEDIA/"lua/shared/Fieldworks_Push.lua").read_text(encoding="utf8")
    check(f'mask="{mask}", model="{model}"' in lua,"item and Lua disagree on the held model or pose")
    for needed in ("RequiresEquippedBothHands = true","Tags = base:heavyitem",f"StaticModel = {model}"):
        check(needed in item,"item lacks "+needed)
    finishes=(MEDIA/"scripts/Fieldworks_Finishes.txt").read_text(encoding="utf8")
    for suffix in ("","_Scuffed","_Rusty"):
        check(re.search(rf"model {model}{suffix}\s",finishes),"missing held finish "+suffix)
    count=0
    for part in (model,"FW_Held_PowerTiller","FW_Drive_PowerTiller"):
        mesh,=ai.import_file(str(MEDIA/"models_X/Static"/(part+".x")),FLAGS).meshes
        count=mesh.num_faces-count if part==model else count-mesh.num_faces
    check(count==0,"held model is not the frame plus its tines")
    shapes=set()
    for pose in range(1,6):
        for stem in ("FW_Carry_PowerTiller","FW_Frame_PowerTiller"):
            mesh,=ai.import_file(str(MEDIA/"models_X/Static"/f"{stem}_{pose}.x"),FLAGS).meshes
            points=np.asarray(mesh.vertices).reshape(-1,3)*1.8
            check(.955<np.abs(points[:,2]).max()<.9705,"rolling wheel leaves the ground")
            shapes.add(points.tobytes())
            for suffix in ("","_Scuffed","_Rusty"):
                check(re.search(rf"model {stem}_{pose}{suffix}\s",finishes),"missing wheel finish")
    check(len(shapes)==10,"wheel positions repeat")
    folder=MEDIA/"AnimSets/player/maskingright"
    names={"fw_tiller_"+n for n in CLIPS}
    check({p.stem for p in folder.glob("*.xml")}==names,"unexpected pose files")
    for suffix,stem in CLIPS.items():
        root=ET.parse(folder/f"fw_tiller_{suffix}.xml").getroot()
        name=f"Bob_FW_{stem}PowerTiller"
        check(root.findtext("m_AnimName")==name,"pose bound to another clip")
        rules={c.findtext("m_Name"):c.findtext("m_Value") for c in root.findall("m_Conditions")}
        check(rules["RightHandMask"]==mask,"pose answers to another item")
        check({t.findtext("m_Target") for t in root.findall("m_Transitions")}==names-{"fw_tiller_"+suffix},"pose transitions")
        for w in root.findall("m_SubStateBoneWeights"):
            if w.findtext("boneName") in ("Bip01","Bip01_Pelvis","Bip01_Spine"):
                check(w.findtext("includeDescendants")=="false","pose would freeze the legs")
        clip(name)
    root=ET.parse(MEDIA/"AnimSets/player/movement/FW_TillWalk.xml").getroot()
    check(any(c.findtext("m_Name")=="FWTilling" for c in root.findall("m_Conditions")),"slow walk applies to everyone")
    print("PASS held Power Tiller: 3 clips, fixed wheels, both grips, free legs, 3 finishes and item wiring")


if __name__=="__main__": verify()
