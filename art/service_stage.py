"""Preview two exported service actions on our own existing operator rig.

    blender -b --factory-startup --python-exit-code 1 -P art/service_stage.py
Set FW_SERVICE_PREVIEW to a directory for the new .blend and frame output.
The Fieldworks-Pushing.blend source scene is opened read-only.
"""
from math import pi
import os
from pathlib import Path
import re

import bpy
from mathutils import Matrix as M, Vector as V, Quaternion

ART = Path(__file__).resolve().parent
MEDIA = ART.parent / 'Fieldworks/42/media'
PREVIEW = Path(os.environ.get('FW_SERVICE_PREVIEW', ART/'cache'/'service')).resolve()
PREVIEW.mkdir(exist_ok=True,parents=True)
mirror = M.Diagonal((1,-1,1,1))
turn = M.Rotation(-pi/2,4,'Z')
metre = 1.8


def load(name):
    """Resolve parent-space transforms from the packaged DirectX file."""
    raw=(MEDIA/'anims_X/Bob'/('Bob_FW_'+name+'.x')).read_text()
    parents,stack,tracks={},{},{}
    for head in re.finditer(r'^( *)Frame (\w+) \{',raw,re.M):
        n=len(head[1])
        stack[n]=head[2]
        if head[2] not in ('Body','Dummy01','Translation_Data'):
            parents[head[2]]=stack.get(n-1)
    for key,block in re.findall(r' Animation \{\s*\{ (\w+) \}(.*?)\n \}',raw,re.S):
        def values(label):
            data=re.search('AnimationKey '+label+r' \{(.*?)\}',block,re.S)[1]
            return {int(t)//160:[float(x) for x in val.split(',')]
                    for t,val in re.findall(r'(\d+);[34];([^;]+);;',data)}
        tracks[key]=values('R'),values('T')
    for f in range(max(tracks['Bip01'][0])+1):
        world={}
        for key,parent in parents.items():
            rot,loc=tracks[key]
            w,x,y,z=rot.get(f,rot[0])
            mat=Quaternion((w,-x,-y,-z)).normalized().to_matrix().to_4x4()
            mat.translation=V(loc.get(f,loc[0]))*metre
            world[key]=mat if parent=='Dummy01' else world[parent]@mat
        yield {k.removeprefix('Bip01_'):mirror@v@mirror@turn for k,v in world.items()}


def mount(part,tex,prop):
    """Use the same model space as the game's two rigid prop channels."""
    key='FW_Service_'+part
    lines=(MEDIA/'models_X/Static'/(key+'.x')).read_text().splitlines()
    def rows(start,sep):
        n=int(lines[start].rstrip(';'))
        return [r.rstrip(',;').split(sep) for r in lines[start+1:start+n+1]]
    start=lines.index('Mesh '+key+' {')+1
    verts=rows(start,';')
    origin=rest[prop]@turn.inverted()
    xyz=[origin@(metre*V((float(x),-float(y),float(z)))) for x,y,z in verts]
    polys=rows(start+len(verts)+1,',')
    tris=[(int(c),int(b),int(a[2:])) for a,b,c in polys]
    me=bpy.data.meshes.new(key)
    me.from_pydata(xyz,[],tris)
    me.update()
    uv=me.uv_layers.new(name='Paint')
    samples=rows(lines.index('MeshTextureCoords {')+1,';')
    for loop in me.loops:
        u,v=samples[loop.vertex_index]
        uv.data[loop.index].uv=(float(u),1-float(v))
    m=bpy.data.materials.new(key+' enamel')
    m.use_nodes=True
    nodes=m.node_tree.nodes
    image=nodes.new('ShaderNodeTexImage')
    image.image=bpy.data.images.load(str(MEDIA/'textures/WorldItems'/('FW_'+tex+'.png')))
    image.image.pack()
    bs=nodes['Principled BSDF']
    bs.inputs['Roughness'].default_value=.58
    m.node_tree.links.new(image.outputs['Color'],bs.inputs['Base Color'])
    me.materials.append(m)
    o=bpy.data.objects.new(key,me)
    s.collection.objects.link(o)
    group=o.vertex_groups.new(name=prop)
    group.add(range(len(xyz)),1,'REPLACE')
    o.modifiers.new('Service','ARMATURE').object=rig
    return o


bpy.ops.wm.open_mainfile(filepath=str(ART/'Fieldworks-Pushing.blend'))
s=bpy.context.scene
for o in list(s.objects):
    if o.name.startswith(('FW_Held_','FW_Drive_','Mechanism view')):
        bpy.data.objects.remove(o,do_unlink=True)
s.timeline_markers.clear()
cam=s.camera=s.objects['Operator view']
rig=next(o for o in s.objects if o.type=='ARMATURE')
rig.animation_data_clear()
for pb in rig.pose.bones:
    pb.matrix_basis=M.Identity(4)
rest={bone.name:bone.matrix_local.copy() for bone in rig.data.bones}
poses=[]
models=[]
for name,tex,pair,focus,angle,span in [
    ('EmptyBag','BagMower',('Mower','Catcher'),(0,-.58,.68),(5.5,-2.7,2.4),2.46),
    ('SetSprinkler','SprayLine',('Reel','Stake'),(-.13,-.20,.62),(1.8,-5.3,3.1),2.14)
]:
    first=len(poses)+1
    frames=list(load(name))
    poses.extend([frames[0]]*5+frames+[frames[-1]]*10)
    s.timeline_markers.new(name,frame=first)
    for new,prop in zip(pair,['Prop1','Prop2']):
        models.append((first,mount(new,tex,prop)))
    cam.location=V(focus)+V(angle)
    cam.rotation_euler=(-V(angle)).to_track_quat('-Z','Y').to_euler()
    cam.data.ortho_scale=span
    for n in (first,len(poses)):
        cam.keyframe_insert('location',frame=n)
        cam.keyframe_insert('rotation_euler',frame=n)
        cam.data.keyframe_insert('ortho_scale',frame=n)

for first,obj in models:
    for n in sorted({start for start,_ in models}):
        obj.hide_render=obj.hide_viewport=(n!=first)
        obj.keyframe_insert('hide_render',frame=n)
        obj.keyframe_insert('hide_viewport',frame=n)
for n,pose in enumerate(poses,1):
    for name,mat in pose.items():
        pb=rig.pose.bones[name]
        local,basis=mat,rest[name]
        if pb.parent:
            parent=pb.parent.name
            local=pose[parent].inverted()@local
            basis=rest[parent].inverted()@basis
        q=pb.rotation_quaternion.copy()
        pb.matrix_basis=basis.inverted()@local
        if q.dot(pb.rotation_quaternion)<0:
            pb.rotation_quaternion.negate()
        pb.keyframe_insert('location',frame=n,group=name)
        pb.keyframe_insert('rotation_quaternion',frame=n,group=name)
rig.animation_data.action.name='Empty catcher and plant irrigation stake'
s.frame_start=1
s.frame_end=len(poses)
s.render.fps=30
s.render.resolution_x=s.render.resolution_y=768
s.render.filepath='//frames/'
for n,pose in enumerate(poses,1):
    s.frame_set(n)
    for key in ('Prop1','Prop2','L_Hand','R_Hand','R_Toe0','L_Toe0'):
        delta=rig.pose.bones[key].matrix-pose[key]
        assert max(abs(v) for row in delta for v in row)<.0001,(key,n)
s.frame_set(1)
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(PREVIEW/'Fieldworks-Service.blend'),compress=True)
print('Verified',len(poses),'operator preview frames including presentation holds.')
