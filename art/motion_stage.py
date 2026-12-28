"""Make an editable Blender preview from the *exported* .x tracks and held props.
Run blender -b --factory-startup --python-exit-code 1 -P art/motion_stage.py
No game, original game art or external rig is needed.
"""
from pathlib import Path
import re, sys, json
import bpy, bmesh
from math import sin, cos, pi, tau
from mathutils import Matrix as M, Vector as V, Quaternion

ART=Path(__file__).resolve().parent
sys.path.insert(0,str(ART))
from mechanics import AXLES, SUPPORTS
parts=json.loads((ART/'parts.json').read_text())
grips=json.loads((ART/'handles.json').read_text())
MEDIA=ART.parent/'Fieldworks/42/media'
CACHE=ART/'cache'/'motion'
CACHE.mkdir(exist_ok=True,parents=True)
TOOLS=['PowerTiller','BagMower','BedRoller','RowDibbler','WheelHoe']
X,Y,Z=V((1,0,0)),V((0,1,0)),V((0,0,1))
mirror=M.Diagonal((1,-1,1,1))
turn=M.Rotation(-pi/2,4,'Z')
metre=1.8


def load_clip(tool):
    """Read our ASCII X writer output, including the quaternion handedness."""
    raw=(MEDIA/'anims_X/Bob'/('Bob_FW_Push'+tool+'.x')).read_text()
    parents, stack, tracks = {},{},{}
    for match in re.finditer(r'^( *)Frame (\w+) \{',raw,re.M):
        n=len(match[1])
        stack[n]=match[2]
        if match[2] not in ('Body','Dummy01','Translation_Data'):
            parents[match[2]]=stack.get(n-1)
    for name,block in re.findall(r' Animation \{\s*\{ (\w+) \}(.*?)\n \}',raw,re.S):
        def data(label):
            content=re.search('AnimationKey '+label+r' \{(.*?)\}',block,re.S)[1]
            return {int(tm)//160:[float(x) for x in s.split(',')]
                for tm,s in re.findall(r'(\d+);[34];([^;]+);;',content)}
        tracks[name]=data('R'),data('T')
    count=max(tracks['Bip01'][0])
    samples=[]
    # Interpolate the decoded 30 Hz data at half ticks so that even the
    # fastest mower blade advances only 32 degrees per displayed frame.
    for step in range(2*count):
        f=step//2
        transforms={}
        for name,parent in parents.items():
            rot,loc=tracks[name]
            w,x,y,z=rot.get(f,rot[0])
            q=Quaternion((w,-x,-y,-z)).normalized()
            pos=V(loc.get(f,loc[0]))
            if step%2:
                w,x,y,z=rot.get(f+1,rot[0])
                q=q.slerp(Quaternion((w,-x,-y,-z)).normalized(),.5)
                pos=pos.lerp(V(loc.get(f+1,loc[0])),.5)
            local=q.to_matrix().to_4x4()
            local.translation=pos*metre
            transforms[name]=local if parent=='Dummy01' else transforms[parent]@local
        samples.append({key.removeprefix("Bip01_"):mirror@mat@mirror@turn for key,mat in transforms.items()})
    return {key.removeprefix("Bip01_"):par.removeprefix("Bip01_") for key,par in parents.items()},samples


bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene
s.render.engine='CYCLES'
s.render.fps=60
s.render.resolution_x=s.render.resolution_y=900
s.render.resolution_percentage=100
s.render.image_settings.file_format='PNG'
s.render.image_settings.color_mode='RGB'
s.render.use_persistent_data=True
s.render.filepath='//cache/motion/'
s.cycles.samples=10
s.cycles.max_bounces=3
s.cycles.use_denoising=True
s.view_settings.view_transform='AgX'
s.view_settings.look='AgX - Medium High Contrast'
s.world=bpy.data.worlds.new('Late afternoon')
s.world.use_nodes=True
sky=s.world.node_tree.nodes['Background']
sky.inputs[0].default_value=(.79,.87,1,1)
sky.inputs[1].default_value=.62
starts,poses=[],[]
for tool in TOOLS:
    parents,frames=load_clip(tool)
    # Held objects expose two rigid channels in the game. In the preview
    # the support axles also get individual bones with their own radii.
    for owner,axles in SUPPORTS.items():
        for label,(reach,radius) in axles.items():
            parents[label]='Prop1'
            for f in frames:
                origin=f['Prop1'].translation
                delta=frames[0]['Prop1'].translation.y-origin.y
                angle=delta/radius if tool==owner else 0
                pivot=origin+V((0,-reach,radius-grips[owner][2]))
                f[label]=M.Translation(pivot)@M.Rotation(angle,4,'X')@turn
    starts.append(len(poses)+1)
    s.timeline_markers.new(tool,frame=starts[-1])
    poses+=frames
starts.append(len(poses)+1)
(ART/'timing.json').write_text(json.dumps({tool:[starts[i],starts[i+1]-1] for i,tool in enumerate(TOOLS)},indent=2)+'\n')
s.frame_start=1
s.frame_end=len(poses)
rest=poses[0]
arm=bpy.data.armatures.new("Fieldworks • Push")
rig=bpy.data.objects.new("Operator | imported motion",arm)
s.collection.objects.link(rig)
bpy.context.view_layer.objects.active=rig
rig.select_set(True)
bpy.ops.object.mode_set(mode="EDIT")
for key,mat in rest.items():
    bone=arm.edit_bones.new(key)
    bone.head=mat.translation
    bone.tail=mat@V((0,.1,0))
    bone.align_roll(mat.to_3x3()@Z)
    if parents[key]!='Dummy01':
        bone.parent=arm.edit_bones[parents[key]]
    bone.use_connect=False
bpy.ops.object.mode_set(mode="OBJECT")
arm.display_type='STICK'
rig.show_in_front=False
for n,pose in enumerate(poses):
    for name,mat in pose.items():
        pb=rig.pose.bones[name]
        local=mat
        basis=rest[name]
        if pb.parent:
            local=pose[pb.parent.name].inverted()@local
            basis=rest[pb.parent.name].inverted()@basis
        q=pb.rotation_quaternion.copy()
        pb.matrix_basis=basis.inverted()@local
        if q.dot(pb.rotation_quaternion)<0:
            pb.rotation_quaternion.negate()
        pb.keyframe_insert('location',frame=n+1,group=name)
        pb.keyframe_insert('rotation_quaternion',frame=n+1,group=name)
rig.animation_data.action.name="Five Fieldworks push cycles · 60 fps"
rig.select_set(False)
s.frame_set(1)
bpy.context.view_layer.update()
for name,mat in rest.items():
    assert (rig.pose.bones[name].head - mat.translation).length<.0001, name


def skin(obj,bone):
    group=obj.vertex_groups.new(name=bone)
    group.add(range(len(obj.data.vertices)),1,'REPLACE')
    mod=obj.modifiers.new('Motion','ARMATURE')
    mod.object=rig


def machine(kind,i,drive):
    name=('FW_Drive_' if drive else 'FW_Held_')+kind
    lines=(MEDIA/'models_X/Static'/(name+'.x')).read_text().splitlines()
    start=lines.index('Mesh '+name+' {')+1
    def section(j,sep):
        rows=lines[j+1:j+1+int(lines[j].rstrip(';'))]
        return [r.rstrip(',;').split(sep) for r in rows]
    raw=section(start,';')
    prop=rest['Prop2' if drive else 'Prop1'].translation
    coords=[prop+metre*V((float(x),-float(y),float(z))) for x,y,z in raw]
    polys=section(start+len(raw)+1,',')
    tris=[(int(c),int(b),int(a[2:])) for a,b,c in polys]
    me=bpy.data.meshes.new(name)
    me.from_pydata(coords,[],tris)
    me.update()
    channels=section(lines.index('MeshTextureCoords {')+1,';')
    uv=me.uv_layers.new(name='Paint')
    for loop in me.loops:
        u,v=channels[loop.vertex_index]
        uv.data[loop.index].uv=(float(u),1-float(v))
    o=bpy.data.objects.new(name,me)
    s.collection.objects.link(o)
    m=bpy.data.materials.new(kind+' · enamel')
    m.use_nodes=True
    nt=m.node_tree
    tex=nt.nodes.new('ShaderNodeTexImage')
    tex.image=bpy.data.images.load(str(MEDIA/'textures/WorldItems'/('FW_'+kind+'.png')))
    tex.image.pack()
    bs=nt.nodes['Principled BSDF']
    bs.inputs['Roughness'].default_value=.57
    nt.links.new(tex.outputs['Color'],bs.inputs['Base Color'])
    me.materials.append(m)
    if drive:
        skin(o,'Prop2')
    else:
        first=0
        used=set()
        for part in ['Frame',*SUPPORTS.get(kind,{})]:
            end=first+parts[kind]['counts'][part]
            verts={v for f in tris[first:end] for v in f}
            assert not used.intersection(verts)
            used.update(verts)
            group=o.vertex_groups.new(name=('Prop1' if part=='Frame' else part))
            group.add(sorted(verts),1,'REPLACE')
            first=end
        assert first==len(tris) and len(used)==len(coords)
        o.modifiers.new('Motion','ARMATURE').object=rig
    for j,first in enumerate(starts[:-1]):
        o.hide_render=o.hide_viewport=(j!=i)
        o.keyframe_insert('hide_render',frame=first)
        o.keyframe_insert('hide_viewport',frame=first)

for i,key in enumerate(TOOLS):
    machine(key,i,False)
    machine(key,i,True)

# Original low-poly fitting mannequin. All geometry is drawn in the first
# decoded pose, then rigidly bound to the relevant joint.
ink='#2a2824'
tan='#b87950'
canvas='#c69645'
denim='#304e5a'
blue='#426474'
red='#b94722'
shade='#273b40'
leather='#5b3829'
rim='#855638'
cream='#efd8a5'
glove='#d59b4e'
teal='#164a41'
materials={}
F=V((0,-1,0))
pt={name:mat.translation.copy() for name,mat in rest.items()}

def mat(color):
    if color in materials:return materials[color]
    rgb=[(int(color[j:j+2],16)/255)**2.2 for j in (1,3,5)]
    m=bpy.data.materials.new('Fabric '+color)
    m.diffuse_color=(*rgb,1)
    m.use_nodes=True
    bs=m.node_tree.nodes['Principled BSDF']
    bs.inputs['Base Color'].default_value=(*rgb,1)
    bs.inputs['Roughness'].default_value=.83
    materials[color]=m
    return m

def solid(joint,label,coords,faces,color):
    me=bpy.data.meshes.new(label)
    me.from_pydata(coords,[],faces)
    bm=bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces[:])
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mat(color))
    obj=bpy.data.objects.new(label,me)
    s.collection.objects.link(obj)
    skin(obj,joint)
    return obj

def barrel(joint,label,a,b,profile,color,n=10):
    axis=(b-a).normalized()
    u=(X-axis*axis.dot(X)).normalized() if abs(axis.dot(X))<.85 else (Y-axis*axis.dot(Y)).normalized()
    v=axis.cross(u).normalized()
    coords=[]
    for t,w,h in profile:
        coords.extend(a.lerp(b,t)+u*w*cos((j+.5)*tau/n)+v*h*sin((j+.5)*tau/n) for j in range(n))
    faces=[list(range(n)),list(range(len(coords)-n,len(coords)))]
    for i in range(len(profile)-1):
        for j in range(n):
            k=i*n+j
            q=i*n+(j+1)%n
            faces.append((k,q,q+n,k+n))
    return solid(joint,label,coords,faces,color)

def tube(joint,label,a,b,r,color,n=9):
    return barrel(joint,label,a,b,[(0,r,r),(1,r,r)],color,n)

def oval(joint,label,pos,w,d,h,color,n=10):
    return barrel(joint,label,pos-Z*h,pos+Z*h,[(.5+.5*sin(a*pi/8),w*cos(a*pi/8),d*cos(a*pi/8)) for a in (-3.7,-3,-2,-1,0,1,2,3,3.7)],color,n)

def block(joint,label,center,w,d,h,color):
    coords=[center+V((a*w,b*d,c*h)) for a in (-1,1) for b in (-1,1) for c in (-1,1)]
    return solid(joint,label,coords,[(0,1,3,2),(4,5,7,6),(0,1,5,4),(2,3,7,6),(0,2,6,4),(1,3,7,5)],color)

hip,belly,upper,neck,head=[pt[n] for n in ('Pelvis','Spine','Spine1','Neck','Head')]
shoulders=(pt['L_UpperArm']+pt['R_UpperArm'])/2
barrel('Pelvis','Work pants',hip-Z*.105,belly,[(0,.137,.09),(.52,.179,.124),(1,.156,.123)],denim,12)
barrel('Spine','Shirt',hip,upper,[(.06,.162,.118),(.38,.171,.135),(1.18,.176,.129)],red,12)
barrel('Spine1','Work shirt',upper,neck, [(-.26,.168,.131),(.39,.206,.142),(.73,.203,.122),(.91,.084,.081)],red,12)
barrel('Spine','Overalls',belly,upper, [(-.16,.177,.139),(.47,.179,.144),(.82,.169,.135)],denim,12)
barrel('Spine','Waistband',belly,upper,[(.23,.181,.146),(.34,.181,.146)],shade,12)
block('Spine1','Bib',upper+F*.125,.123,.022,.123,denim)
block('Spine1','Front pocket',upper+F*.151,.075,.01,.055,blue)
for i in [-1,1]:
    top=shoulders+i*.115*X+Z*.083
    tube('Spine1','Overall strap',top+Y*.025,upper+X*(i*.098)+F*.132+Z*.072,.024,blue,6)
    tube('Spine1','Back strap',top+Y*.025,upper+X*(i*.048)+Y*.125-Z*.064,.024,denim,6)
    oval('Spine1','Brass button',upper+X*i*.096+F*.148+Z*.084,.014,.009,.014,canvas)
tube('Neck','Neck',neck-Z*.097,head+Z*.082,.072,tan,10)
barrel('Neck','Collar',neck-Z*.095,neck,[(0,.115,.104),(.66,.085,.082)],'#832d22')
# A dark green baseball cap and a squared, bearded face.
base=head+Z*.036
barrel('Head','Face',base-Z*.064,base+Z*.19,[(0,.064,.08),(.29,.098,.108),(.78,.104,.112),(1,.081,.095)],tan,12)
oval('Head','Hair',base+Y*.050+Z*.081,.104,.095,.126,ink,12)
oval('Head','Beard',base+F*.047-Z*.014,.092,.081,.079,'#473328',10)
oval('Head','Nose',base+F*.114+Z*.04,.021,.028,.024,tan,8)
for sign in (-1,1):
    oval('Head','Ear',base+X*sign*.102+Z*.05,.021,.018,.032,tan,8)
    oval('Head','Eye',base+X*sign*.044+F*.102+Z*.068,.008,.007,.011,ink,8)
    tube('Head','Brow',base+X*sign*.026+F*.108+Z*.088,base+X*sign*.064+F*.092+Z*.095,.009,ink,6)
cap=base+Z*.139
barrel('Head','Ball cap',cap-Z*.036,cap+Z*.088,[(0,.117,.136),(.5,.114,.128),(.84,.092,.106),(1,.044,.061)],teal,12)
oval('Head','Peak',cap+F*.121-Z*.033,.102,.107,.013,teal,14)
oval('Head','Top stud',cap+Z*.089,.016,.016,.01,cream)
block('Head','Farm patch',cap+F*.128+Z*.008,.032,.006,.021,cream)
block('Head','Field mark',cap+F*.135+Z*.009,.019,.004,.007,red)
for label,sign in [('L',1),('R',-1)]:
    def name(k):return label+'_'+k
    a,b,c,d=[name(n) for n in ['Thigh','Calf','Foot','Toe0']]
    hip_joint,knee,ankle,toe=[pt[n] for n in (a,b,c,d)]
    barrel(a,'Jeans',hip_joint,knee,[(-.095,.09,.095),(.25,.101,.109),(.87,.078,.078),(1.07,.075,.074)],denim)
    oval(b,'Knee',knee,.079,.079,.078,denim)
    barrel(b,'Jeans',knee,ankle,[(-.05,.076,.075),(.26,.082,.086),(.85,.066,.072),(.91,.07,.072)],denim)
    barrel(b,'Cuff',knee,ankle,[(.67,.075,.077),(.77,.076,.079)],blue)
    sole=toe+Y*.094
    barrel(c,'Boot',sole+Z*.017,sole+Z*.191,[(0,.075,.101),(.40,.073,.085),(.62,.069,.071),(1,.068,.073)],leather)
    oval(c,'Boot toe',toe+Y*.042+Z*.063,.078,.127,.052,rim,12)
    barrel(c,'Rough sole',toe+Y*.062,toe+Y*.062+Z*.037,[(0,.077,.148),(1,.081,.15)],ink,12)
    a,b,c=[name(n) for n in ['UpperArm','Forearm','Hand']]
    shoulder,elbow,wrist=[pt[n] for n in (a,b,c)]
    oval(a,'Sleeve cap',shoulder,.087,.092,.094,red)
    barrel(a,'Sleeve',shoulder,elbow,[(-.08,.084,.091),(.5,.081,.082),(.97,.069,.07)],red)
    barrel(a,'Rolled sleeve',shoulder,elbow,[(.60,.086,.086),(.77,.082,.081)],'#8c3222')
    oval(b,'Elbow',elbow,.064,.065,.065,tan)
    barrel(b,'Forearm',elbow,wrist,[(0,.061,.058),(.31,.059,.057),(.94,.037,.035)],tan)
    barrel(b,'Glove cuff',elbow,wrist,[(.75,.05,.047),(.98,.046,.048)],'#a6682e')
    front=pt['Prop1']+X*sign*.288
    # Glove follows the hand bone. Orientations and grip widths change per clip.
    barrel(c,'Work glove',wrist,front,[(-.1,.043,.041),(.48,.05,.042),(.91,.053,.049),(1.23,.043,.041)],glove,9)
    oval(c,'Thumb',front*.7+wrist*.3-X*sign*.033,.027,.044,.029,glove,8)

bpy.ops.mesh.primitive_plane_add(size=60,location=(0,0,-.002))
bpy.context.object.name='Floor'
bpy.context.object.data.materials.append(mat('#cfc6ad'))
for label,pos,watts,size,rgb in [
        ('Sun',(-2,-3,5),475,2.35,(1,.87,.67)),
        ('Bounce',(4,-1,3),195,4.1,(.87,.94,1)),
        ('Backlight',(0,3,4),272,2.2,(1,.95,.76))]:
    bpy.ops.object.light_add(type='AREA',location=pos)
    lamp=bpy.context.object
    lamp.name=label
    lamp.data.energy,lamp.data.size,lamp.data.color=watts,size,rgb
    lamp.rotation_euler=(-lamp.location).to_track_quat('-Z','Y').to_euler()
bpy.ops.object.camera_add()
cam=s.camera=bpy.context.object
cam.name='Operator view'
cam.data.type='ORTHO'
cam.data.ortho_scale=2.92
focus=V((0,-.806,.76))
cam.location=focus+V((5.4,-3.2,2.65))
cam.rotation_euler=(focus-cam.location).to_track_quat('-Z','Y').to_euler()
# The second camera follows the axle. The under-deck shot gets its own
# underlight and a hidden floor at render time (see detail_pass.py).
detail=bpy.data.objects.new('Mechanism view',bpy.data.cameras.new('Close-up'))
s.collection.objects.link(detail)
detail.data.type='ORTHO'
shots=[
    ((1.35,-2.7,.47),1.01,(.025,0,.015)),
    ((.4,.1,-4.8),.832,(0,0,0)),
    ((1.16,-2.25,.55),.94,(0,0,.02)),
    ((3.1,-1.25,.52),.835,(0,0,.009)),
    ((4.1,-.9,.7),.86,(0,.144,.028))
]
for i,(direction,span,offset) in enumerate(shots):
    first,last=starts[i],starts[i+1]-1
    for n in range(first,last+1):
        detail.location=poses[n-1]['Prop2'].translation+V(offset)+V(direction)
        detail.keyframe_insert('location',frame=n)
    detail.rotation_euler=(-V(direction)).to_track_quat('-Z','Y').to_euler()
    detail.data.ortho_scale=span
    for n in (first,last):
        detail.keyframe_insert('rotation_euler',frame=n)
        detail.data.keyframe_insert('ortho_scale',frame=n)
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=='VIEW_3D':
            space=area.spaces.active
            space.shading.color_type='MATERIAL'
            space.shading.show_cavity=True
            space.overlay.show_overlays=False
            space.region_3d.view_perspective='CAMERA'
            space.region_3d.view_camera_zoom=6
for n,pose in enumerate(poses,1):
    s.frame_set(n)
    for key in ('Prop1','Prop2','L_Hand','R_Hand','R_Toe0','L_Toe0','Front','Rear','Transport'):
        assert (rig.pose.bones[key].head-pose[key].translation).length < .0001,(key,n)
        delta=rig.pose.bones[key].matrix.to_3x3()-pose[key].to_3x3()
        assert max(abs(a) for row in delta for a in row)<.0001,(key,n)
s.frame_set(1)
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(ART/'Fieldworks-Pushing.blend'),compress=True)
print('Baked',len(poses),'frames of five decoded push actions.',flush=True)
