"""Check the Blender timeline's independent transport wheels and visible tools.
Run with blender -b art/Fieldworks-Pushing.blend --python-exit-code 1 -P tools/check_motion.py
"""
from pathlib import Path
from math import atan2
import json
import bpy

s=bpy.context.scene
rig=next(o for o in s.objects if o.type=='ARMATURE')
timings=json.loads((Path(__file__).resolve().parents[1]/'art/timing.json').read_text())
supports={'PowerTiller':{'Transport':.118},'BagMower':{'Front':.099,'Rear':.120}}
assert s.render.fps==60 and s.frame_end==308
assert s.camera.name=='Operator view' and bpy.data.objects.get('Mechanism view')
assert len(s.timeline_markers)==5
for kind,(first,last) in timings.items():
    s.frame_set(first)
    def position():
        return rig.pose.bones['Prop1'].head.y
    init=position()
    held=bpy.data.objects['FW_Held_'+kind]
    labels=supports.get(kind,{})
    for label in labels:
        group=held.vertex_groups[label].index
        assert sum(any(g.group==group for g in v.groups) for v in held.data.vertices)>100
    maximum=0
    for f in range(first,last+1):
        s.frame_set(f)
        shown={o.name for o in s.objects if o.name.startswith('FW_') and not o.hide_render}
        assert shown=={'FW_Held_'+kind,'FW_Drive_'+kind},(kind,f,shown)
        travelled=init-position()
        maximum=max(maximum,travelled)
        for tag,r in labels.items():
            b=rig.pose.bones[tag]
            rotation=b.matrix@b.bone.matrix_local.inverted()
            angle=atan2(rotation[2][1],rotation[1][1])
            assert abs(angle*r-travelled)<.00001,(kind,f,tag,angle,r,travelled)
            assert abs(b.head.z-r)<.0001,(kind,f,b.head.z)
    assert maximum>.2
    print(f'PASS {kind} {last-first+1} frames, {maximum:.3f} m stroke, {len(labels)} extra rolling axles')
s.frame_set(1)
