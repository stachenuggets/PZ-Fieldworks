"""Audit preview using runtime wheel meshes and actual animation event times.
blender -b art/Fieldworks-Pushing.blend --python-exit-code 1 -P art/rolling_stage.py
"""
from pathlib import Path
from xml.etree import ElementTree as ET
import json, bpy, sys
from mathutils import Vector as V

art=Path(__file__).resolve().parent
media=art.parent/'Fieldworks/42/media'
timing=json.loads((art/'timing.json').read_text())
out=art/'cache/rolling'
out.mkdir(exist_ok=True,parents=True)
s=bpy.context.scene
s.frame_set(1)
rig=next(o for o in s.objects if o.type=='ARMATURE')
origin=rig.data.bones['Prop1'].head_local.copy()
s.render.resolution_x,s.render.resolution_y=1120,700
s.render.resolution_percentage=100
s.cycles.samples=5
s.render.use_persistent_data=True
cam=s.camera
cam.data.ortho_scale=1.72
cam.animation_data_clear()
cam.data.animation_data_clear()
for kind in ('PowerTiller','BagMower'):
    ob=bpy.data.objects['FW_Held_'+kind]
    # Discard the independent authoring bones. Every vertex now follows
    # Prop1 with literal runtime model coordinates. Prop2 stays animated.
    ob.vertex_groups.clear()
    ob.vertex_groups.new(name='Prop1').add(range(len(ob.data.vertices)),1,'REPLACE')
    anim=ET.parse(media/'AnimSets/player/actions'/f'FW_Push{kind}.xml')
    events=[(float(e.findtext('m_TimePc')),int(e.findtext('m_ParameterValue')))
            for e in anim.findall('m_Events') if e.findtext('m_EventName')=='FW_Wheel']
    models=[]
    for i in range(17):
        name=f'FW_Roll_{kind}_{i}' if i else 'FW_Held_'+kind
        lines=(media/'models_X/Static'/(name+'.x')).read_text().splitlines()
        j=lines.index('Mesh '+name+' {')+1
        count=int(lines[j].rstrip(';'))
        assert count==len(ob.data.vertices)
        raw=[r.rstrip(',;').split(';') for r in lines[j+1:j+count+1]]
        coords=[origin+1.8*V((float(x),-float(y),float(z))) for x,y,z in raw]
        models.append([c for point in coords for c in point])
    start,end=timing[kind]
    s.frame_set(start)
    target=rig.pose.bones['Prop1'].head.copy()
    target.y-=.905 if kind=='PowerTiller' else 1.138
    target.z=.341 if kind=='PowerTiller' else .305
    shift=V((4.6,-1.75,1.08 if kind=='PowerTiller' else 1.46))
    cam.location=target+shift
    cam.rotation_euler=(-shift).to_track_quat('-Z','Y').to_euler()
    selected=[start+15] if '--proof' in sys.argv else range(start,end+1)
    for frame in selected:
        s.frame_set(frame)
        phase=(frame-start)/(end-start+1)
        pose=0
        for t,index in events:
            if t<=phase: pose=index
        ob.data.vertices.foreach_set('co',models[pose])
        ob.data.update()
        s.render.filepath=str(out/f'{frame:04}.png')
        bpy.ops.render.render(write_still=True)
