"""Build the standalone WheelHoe kit from the editable Fieldworks rig.

    blender -b --factory-startup --python-exit-code 1 -P art/wheelhoe_kit.py

The prop socket is the midpoint of the two rubber grips. Coordinates in this
scene are metres, with -Y forward and +Z up. FBX export converts to -Z/+Y.
Reopens each export and checks actual transforms against the source cycle.
"""
import json
from math import pi
from pathlib import Path
from shutil import copyfile
from unittest.mock import patch
import bpy
from io_scene_fbx.encode_bin import FBXElem
from mathutils import Matrix as M, Vector as V

ART = Path(__file__).resolve().parent
OUT = ART.parent / 'kit/WheelHoe'
TEXTURES = ART.parent / 'Fieldworks/42/media/textures'
OUT.mkdir(exist_ok=True,parents=True)
copyfile(TEXTURES/'WorldItems/FW_WheelHoe.png', OUT/'WheelHoe.png')
copyfile(TEXTURES/'Item_FW_WheelHoe.png', OUT/'WheelHoe_Icon.png')
copyfile(TEXTURES.parent/'anims_X/Bob/Bob_FW_PushWheelHoe.x',OUT/'Bob_FW_PushWheelHoe.x')

bpy.ops.wm.open_mainfile(filepath=str(ART/'Fieldworks-Pushing.blend'))
s = bpy.context.scene
s.name = 'WheelHoe'
rig = next(o for o in s.objects if o.type == 'ARMATURE')
frame = s.objects['FW_Held_WheelHoe']
wheel = s.objects['FW_Drive_WheelHoe']
parts = [frame,wheel]
turn = M.Rotation(pi/2,4,'Z')
start,end = json.loads((ART/'timing.json').read_text())['WheelHoe']
nframes = end-start+1
samples = []
unused = {'Front','Rear','Transport'}
for n in range(start,end+1):
    s.frame_set(n)
    samples.append({pb.name:pb.matrix.copy() for pb in rig.pose.bones if pb.name not in unused})
# One duplicate endpoint for seamless interpolation. In Blender the playback
# range omits this frame. FBX includes the endpoint to preserve exact duration.
cycle = samples+[samples[0]]
motion = [(pose['Prop1']@turn,pose['Prop2']@turn) for pose in cycle]
axis = V((0,-1.3605,.169-.9665))
assert (motion[0][0].translation-motion[0][1].translation+axis).length < .00005
for o in list(s.objects):
    if o.name.startswith(('FW_Held_','FW_Drive_','Mechanism view')) and o not in parts:
        bpy.data.objects.remove(o,do_unlink=True)
s.timeline_markers.clear()
s.frame_start,s.frame_end = 1,len(cycle)
s.render.fps = 60
s.render.filepath = '//renders/WheelHoe_'
s.render.resolution_x = s.render.resolution_y = 900
s.render.resolution_percentage = 100
s.frame_set(1)
rig.animation_data_clear()
for o in parts:
    o.animation_data_clear()
    o.hide_render=o.hide_viewport=False
bpy.context.view_layer.update()


def select(objects):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objects:
        o.select_set(True)
    bpy.context.view_layer.objects.active=objects[0]


# Keep the FBX texture references relative and omit local authoring paths.
write_string=FBXElem.add_string_unicode
def portable_string(element,value):
    if value==bpy.data.filepath:
        value='WheelHoe.blend'
    elif Path(value).is_absolute():
        value=Path(value).name
    write_string(element,value)


@patch.object(FBXElem,'add_string_unicode',portable_string)
def export(name,objects,anim):
    select(objects)
    result=bpy.ops.export_scene.fbx(
        filepath=str(OUT/(name+'.fbx')), use_selection=True,
        object_types={'MESH','ARMATURE'}, path_mode='RELATIVE',
        axis_forward='-Z', axis_up='Y', global_scale=1, apply_unit_scale=True,
        apply_scale_options='FBX_SCALE_UNITS', use_space_transform=True,
        add_leaf_bones=False, use_armature_deform_only=False,
        bake_anim=anim, bake_anim_use_all_bones=True, bake_anim_use_all_actions=False,
        bake_anim_use_nla_strips=False, bake_anim_step=1, bake_anim_simplify_factor=0,
        bake_anim_force_startend_keying=True, use_mesh_modifiers=False)
    assert result=={'FINISHED'},(name,result)


def key(obj,mat,n):
    q=obj.rotation_quaternion.copy()
    obj.rotation_mode='QUATERNION'
    obj.matrix_basis=mat
    if q.dot(obj.rotation_quaternion)<0:
        obj.rotation_quaternion.negate()
    for data in ['location','rotation_quaternion']:
        obj.keyframe_insert(data,frame=n,group=obj.name)


def grip_midpoint(mesh):
    # Inspect the actual two 54 mm rubber sleeves at both end rings. The
    # average of their four centres must coincide with the frame origin.
    rings=[]
    for side in (1,-1):
        center=V((side*.2505,0,0))
        d=V((side*.009,.167,.033))
        for sign in (1,-1):
            end=center+d*(sign*.5)
            points={tuple(round(x,6) for x in v.co) for v in mesh.vertices
                    if abs((v.co-end).length-.027)<.00012
                    and abs((v.co-end).dot(d.normalized()))<.00012}
            assert len(points)==10,(side,sign,len(points))
            rings.append(sum((V(p) for p in points),V())/len(points))
    return sum(rings,V())/4


# Restore the actual grip and axle origins from the authored rest transforms.
mat=frame.data.materials[0]
mat.name='WheelHoe enamel'
image=bpy.data.images.load(str(OUT/'WheelHoe.png'))
tex=next(node for node in mat.node_tree.nodes if node.type=='TEX_IMAGE')
tex.image=image
for name,o,prop in [('WheelHoe',frame,'Prop1'),('Wheel',wheel,'Prop2')]:
    o.name=o.data.name=name
    o.modifiers.clear()
    o.vertex_groups.clear()
    o.data.materials[0]=mat
    o.data.transform((rig.data.bones[prop].matrix_local@turn).inverted())
    o.data.update()
# Correct the source model's small centering offset for both pieces.
offset=grip_midpoint(frame.data)
assert offset.length<.0001
for o in parts:
    o.data.transform(M.Translation(-offset))
    o.data.update()
wheel.parent=frame
wheel.location=axis
bpy.context.view_layer.update()
export('WheelHoe',parts,False)
for n,(a,b) in enumerate(motion,1):
    key(frame,a,n)
    key(wheel,a.inverted()@b,n)
for o in parts:
    o.animation_data.action.name='WheelHoe | '+('Grip' if o==frame else 'Axle')
s.frame_set(1)
export('WheelHoe_Equipment',parts,True)

# Keep the original operator mesh fully skinned, with only the 45 PZ joints.
body=[o for o in s.objects if o.type=='MESH' and o not in parts and o.name!='Floor']
assert all(o.find_armature()==rig for o in body)
select(body)
bpy.ops.object.join()
operator=bpy.context.object
operator.name=operator.data.name='Fieldworks operator'
rig.name=rig.data.name='WheelHoe rig'
select([rig])
bpy.ops.object.mode_set(mode='EDIT')
bones=rig.data.edit_bones
for name in unused:
    bones.remove(bones[name])
for name in ('Dummy01','Translation_Data'):
    b=bones.new(name)
    b.head=(0,0,0)
    b.tail=(0,.10,0)
bones['Bip01'].parent=bones['Dummy01']
bpy.ops.object.mode_set(mode='OBJECT')
for old in samples[0]:
    if old!='Bip01':
        rig.data.bones[old].name='Bip01_'+old
assert all(group.name in rig.data.bones for group in operator.vertex_groups)
rest={b.name:b.matrix_local.copy() for b in rig.data.bones}
assert len(rest)==45
for n,source in enumerate(cycle,1):
    pose={('Bip01_'+k if k!='Bip01' else k):mat for k,mat in source.items()}
    pose['Dummy01']=pose['Translation_Data']=M.Identity(4)
    for name,pb in rig.pose.bones.items():
        basis=rest[name]
        local=pose[name]
        if pb.parent:
            parent=pb.parent.name
            basis=rest[parent].inverted()@basis
            local=pose[parent].inverted()@local
        key(pb,basis.inverted()@local,n)
rig.animation_data.action.name='Bob_FW_PushWheelHoe'
s.frame_set(1)
export('WheelHoe_Character',[rig,operator],True)

# The .blend uses live prop-bone attachments. Editing the armature moves both
# parts, with no duplicate independent object animation or other tool takes.
for o,prop in zip(parts,('Bip01_Prop1','Bip01_Prop2')):
    o.animation_data_clear()
    o.parent=rig
    o.parent_type='BONE'
    o.parent_bone=prop
    o.matrix_parent_inverse=M.Identity(4)
    o.matrix_basis=M.Translation((0,-rig.data.bones[prop].length,0))@turn
s.frame_end=nframes
s.timeline_markers.new('Stroke',frame=1)
s.timeline_markers.new('Return',frame=min(range(1,len(cycle)),key=lambda i:motion[i-1][0].translation.y))
cam=s.camera=s.objects['Operator view']
focus=V((0,-.858,.747))
cam.location=focus+V((5.3,-3.25,2.5))
cam.rotation_euler=(focus-cam.location).to_track_quat('-Z','Y').to_euler()
cam.data.ortho_scale=2.78
for title,items in [('Operator',[rig,operator]),('Wheel hoe',parts),
                    ('Studio',[cam,s.objects['Floor'],*[o for o in s.objects if o.type=='LIGHT']])]:
    collection=bpy.data.collections.new(title)
    s.collection.children.link(collection)
    for o in items:
        for old in list(o.users_collection):
            old.objects.unlink(o)
        collection.objects.link(o)
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=='VIEW_3D':
            space=area.spaces.active
            space.shading.color_type='TEXTURE'
            space.overlay.show_overlays=False
            space.region_3d.view_perspective='CAMERA'
            space.region_3d.view_camera_zoom=5


def verify_matrix(actual,expected,tolerance=.00008):
    err=max(abs(i) for row in actual-expected for i in row)
    assert err<tolerance,(err,actual,expected)


for n,(a,b) in enumerate(motion,1):
    s.frame_set(n)
    verify_matrix(frame.matrix_world,a)
    verify_matrix(wheel.matrix_world,b)
s.frame_set(1)
image.pack()
image.filepath=bpy.path.relpath(str(OUT/'WheelHoe.png'))
select([rig])
bpy.ops.object.select_all(action='DESELECT')
bpy.context.preferences.filepaths.save_version=0
bpy.data.orphans_purge(do_recursive=True)
assert len(bpy.data.actions)==1
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'WheelHoe.blend'),compress=True)

# Independent FBX roundtrip. Compare articulated socket transforms across
# every sample, not just the object names or presence of an action.
for filename in ('WheelHoe','WheelHoe_Equipment','WheelHoe_Character'):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s=bpy.context.scene
    s.render.fps=60
    bpy.ops.import_scene.fbx(filepath=str(OUT/(filename+'.fbx')),anim_offset=0,use_image_search=False)
    objs=list(s.objects)
    print('Checking',filename,[(o.name,o.type) for o in objs],
          [tuple(a.frame_range) for a in bpy.data.actions],flush=True)
    assert len(objs)==2
    if filename=='WheelHoe_Character':
        r,=[o for o in objs if o.type=='ARMATURE']
        mesh,=[o for o in objs if o.type=='MESH']
        assert mesh.find_armature()==r and len(r.data.bones)==45
        for i,source in enumerate(cycle,1):
            s.frame_set(i)
            for k,expected in source.items():
                joint=k if k=='Bip01' else 'Bip01_'+k
                verify_matrix(r.matrix_world@r.pose.bones[joint].matrix,expected,.0003)
    else:
        assert all(o.type=='MESH' and o.data.uv_layers.active for o in objs)
        for o in objs:
            tex=next(t for t in o.active_material.node_tree.nodes if t.type=='TEX_IMAGE')
            assert tex.image and tex.image.has_data
        grip=s.objects['WheelHoe']
        axle=s.objects['Wheel']
        assert grip_midpoint(grip.data).length<.000002
        checks=motion if filename.endswith('Equipment') else [(M.Identity(4),M.Translation(axis))]
        for i,(a,b) in enumerate(checks,1):
            s.frame_set(i)
            verify_matrix(grip.matrix_world,a)
            verify_matrix(axle.matrix_world,b)
print('WheelHoe FBX exports verified. One grip-origin model and two aligned 60 Hz tracks.')
