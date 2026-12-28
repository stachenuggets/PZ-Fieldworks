"""Export the five push tools as static, equipment-only and survivor-only FBXs.

Run Blender with -b --factory-startup --python-exit-code 1 -P art/push_kits.py.
Optionally append -- BagMower PowerTiller to build specific tools.
"""
import json
from math import pi
from pathlib import Path
from shutil import copyfile
import sys
from unittest.mock import patch
import bpy
from io_scene_fbx.encode_bin import FBXElem
from mathutils import Matrix as M, Vector as V

ART = Path(__file__).resolve().parent
sys.path.insert(0,str(ART))
from mechanics import AXLES, SUPPORTS

MEDIA = ART.parent/'Fieldworks/42/media'
TIMING = json.loads((ART/'timing.json').read_text())
GRIPS = json.loads((ART/'handles.json').read_text())
COUNTS = json.loads((ART/'parts.json').read_text())
DRIVE = {'WheelHoe':'Wheel','BedRoller':'Drum','RowDibbler':'DibbleWheel',
         'PowerTiller':'Tines','BagMower':'Blade'}
TITLES = {'WheelHoe':'Wheel hoe','BedRoller':'Seedbed roller','RowDibbler':'Single-row dibbler',
          'PowerTiller':'Power tiller','BagMower':'Bagging mower'}

def select(objects):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objects:
        o.select_set(True)
    bpy.context.view_layer.objects.active=objects[0]


# Keep the FBX texture references relative and omit local authoring paths.
write_string=FBXElem.add_string_unicode
def export(out,name,objects,anim):
    def portable_string(element,value):
        if value==bpy.data.filepath:
            value=out.name+'.blend'
        elif Path(value).is_absolute():
            value=Path(value).name
        write_string(element,value)

    with patch.object(FBXElem,'add_string_unicode',portable_string):
        export_selected(out,name,objects,anim)


def export_selected(out,name,objects,anim):
    select(objects)
    result=bpy.ops.export_scene.fbx(
        filepath=str(out/(name+'.fbx')), use_selection=True,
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




def grip_midpoint(kind,mesh):
    """Find the centres of the actual foam/rubber end rings in grip space."""
    width=GRIPS[kind][0]
    if kind=='WheelHoe':
        grips=[(V((side*width,0,0)),V((side*.009,.167,.033)),.027,10) for side in (-1,1)]
    elif kind=='PowerTiller':
        grips=[(V((side*width,0,0)),V((0,.138,.027)),.023,12) for side in (-1,1)]
    elif kind=='BagMower':
        grips=[(V(),V((.370,0,0)),.022,12)]
    else:
        grips=[(V((side*width,0,0)),V((.135,0,0)),.021,10) for side in (-1,1)]
    rings=[]
    for center,d,r,count in grips:
        axis=d.normalized()
        for sign in (-1,1):
            end=center+d*(sign*.5)
            points={tuple(round(x,6) for x in v.co) for v in mesh.vertices
                    if abs((v.co-end).length-r)<.00025 and abs((v.co-end).dot(axis))<.00025}
            assert len(points)==count,(kind,center,sign,len(points),count)
            rings.append(sum((V(p) for p in points),V())/len(points))
    return sum(rings,V())/len(rings)


def split_frame(source,kind):
    """Recover separate, rigid wheel pairs from the authored vertex groups."""
    src=source.data
    groups={g.index:g.name for g in source.vertex_groups}
    owners={v.index:groups[v.groups[0].group] for v in src.vertices}
    assert all(len(v.groups)==1 for v in src.vertices)
    result={}
    for label in ('Prop1',*SUPPORTS.get(kind,{})):
        indices=[i for i,owner in owners.items() if owner==label]
        remap={old:new for new,old in enumerate(indices)}
        polys=[p for p in src.polygons if owners[p.vertices[0]]==label]
        assert len(polys)==COUNTS[kind]['counts']['Frame' if label=='Prop1' else label]
        name=kind if label=='Prop1' else label
        me=bpy.data.meshes.new(name)
        me.from_pydata([src.vertices[i].co.copy() for i in indices],[],
                       [tuple(remap[v] for v in p.vertices) for p in polys])
        me.update()
        uv=me.uv_layers.new(name='Paint')
        old=src.uv_layers.active
        for p,q in zip(polys,me.polygons):
            for i,j in zip(p.loop_indices,q.loop_indices):
                uv.data[j].uv=old.data[i].uv
        assert not me.validate() and len(me.vertices)==len(indices)
        me.materials.append(source.active_material)
        obj=bpy.data.objects.new(name,me)
        bpy.context.scene.collection.objects.link(obj)
        result[label]=obj
    assert sum(len(o.data.polygons) for o in result.values())==len(src.polygons)
    bpy.data.objects.remove(source,do_unlink=True)
    return result


def verify_matrix(actual,expected,tolerance=.00008):
    err=max(abs(i) for row in actual-expected for i in row)
    assert err<tolerance,(err,actual,expected)


def build(kind):
    print('Preparing',kind,flush=True)
    out=ART.parent/'kit'/kind
    out.mkdir(parents=True,exist_ok=True)
    for src,dst in [(f'textures/WorldItems/FW_{kind}.png',kind+'.png'),
                    (f'textures/Item_FW_{kind}.png',kind+'_Icon.png'),
                    (f'anims_X/Bob/Bob_FW_Push{kind}.x',f'Bob_FW_Push{kind}.x')]:
        copyfile(MEDIA/src,out/dst)
    bpy.ops.wm.open_mainfile(filepath=str(ART/'Fieldworks-Pushing.blend'))
    s=bpy.context.scene
    s.name=kind
    rig=next(o for o in s.objects if o.type=='ARMATURE')
    start,end=TIMING[kind]
    turn=M.Rotation(pi/2,4,'Z')
    parts_by_track=split_frame(s.objects['FW_Held_'+kind],kind)
    frame=parts_by_track['Prop1']
    drive=parts_by_track['Prop2']=s.objects['FW_Drive_'+kind]
    drive.name=drive.data.name=DRIVE[kind]
    parts=list(parts_by_track.values())
    for obj in list(s.objects):
        if obj.name.startswith(('FW_Held_','FW_Drive_','Mechanism view')) and obj not in parts:
            bpy.data.objects.remove(obj,do_unlink=True)
    unused={'Front','Rear','Transport'}
    samples=[]
    motion=[]
    for n in range(start,end+1):
        s.frame_set(n)
        samples.append({pb.name:pb.matrix.copy() for pb in rig.pose.bones if pb.name not in unused})
        motion.append({tag:rig.pose.bones[tag].matrix@turn for tag in parts_by_track})
    motion.append(motion[0])
    cycle=samples+[samples[0]]
    s.frame_start,s.frame_end=1,len(cycle)
    s.timeline_markers.clear()
    s.render.fps=60
    s.render.filepath='//renders/'+kind+'_'
    s.render.resolution_x=s.render.resolution_y=900
    s.render.resolution_percentage=100
    s.frame_set(1)
    rig.animation_data_clear()

    # Undo each part's rest transform individually. Supports have independent
    # axes and must never inherit the cutter's spin or the other tire's radius.
    mat=frame.active_material
    mat.name=kind+' enamel'
    image=bpy.data.images.load(str(out/(kind+'.png')))
    tex=next(t for t in mat.node_tree.nodes if t.type=='TEX_IMAGE')
    tex.image=image
    height=GRIPS[kind][2]
    static={'Prop1':M.Identity(4)}
    for label,(forward,h) in {'Prop2':AXLES[kind][:2],**SUPPORTS.get(kind,{})}.items():
        static[label]=M.Translation((0,-forward,h-height))
    for tag,obj in parts_by_track.items():
        obj.animation_data_clear()
        obj.hide_render=obj.hide_viewport=False
        obj.modifiers.clear()
        obj.vertex_groups.clear()
        obj.data.materials[0]=mat
        obj.data.transform((rig.data.bones[tag].matrix_local@turn).inverted())
        obj.data.update()
        if obj!=frame: obj.parent=frame
        obj.matrix_basis=static[tag]
        assert obj.data.uv_layers.active and len(obj.data.materials)==1
        assert len(obj.data.vertices)<65536 and all(p.area>0 for p in obj.data.polygons)
        verify_matrix(motion[0]['Prop1'].inverted()@motion[0][tag],static[tag])
    offset=grip_midpoint(kind,frame.data)
    assert offset.length<.00025,(kind,offset)
    for obj in parts:
        obj.data.transform(M.Translation(-offset))
        obj.data.update()
    bpy.context.view_layer.update()
    export(out,kind,parts,False)
    for n,pose in enumerate(motion,1):
        key(frame,pose['Prop1'],n)
        for tag,obj in parts_by_track.items():
            if obj!=frame:
                key(obj,pose['Prop1'].inverted()@pose[tag],n)
    for obj in parts:
        obj.animation_data.action.name=kind+' | '+obj.name
    s.frame_set(1)
    export(out,kind+'_Equipment',parts,True)

    # Keep the original operator mesh fully skinned, with only the 45 PZ joints.
    body=[o for o in s.objects if o.type=='MESH' and o not in parts and o.name!='Floor']
    assert all(o.find_armature()==rig for o in body)
    select(body)
    bpy.ops.object.join()
    operator=bpy.context.object
    operator.name=operator.data.name='Fieldworks operator'
    rig.name=rig.data.name=kind+' rig'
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
    rig.animation_data.action.name='Bob_FW_Push'+kind
    s.frame_set(1)
    export(out,kind+'_Character',[rig,operator],True)

    # Attach grips and cutter to the live rig. The support axles keep their
    # independently editable rotation keys as children of the handle frame.
    for o,prop in zip((frame,drive),('Bip01_Prop1','Bip01_Prop2')):
        o.animation_data_clear()
        o.parent=rig
        o.parent_type='BONE'
        o.parent_bone=prop
        o.matrix_parent_inverse=M.Identity(4)
        o.matrix_basis=M.Translation((0,-rig.data.bones[prop].length,0))@turn
    s.frame_end=len(samples)
    s.timeline_markers.new('Stroke',frame=1)
    s.timeline_markers.new('Return',frame=min(range(1,len(cycle)),key=lambda i:motion[i-1]['Prop1'].translation.y))
    cam=s.camera=s.objects['Operator view']
    focus=V((0,-.858,.747))
    cam.location=focus+V((5.3,-3.25,2.5))
    cam.rotation_euler=(focus-cam.location).to_track_quat('-Z','Y').to_euler()
    cam.data.ortho_scale=2.78
    for title,items in [('Operator',[rig,operator]),(TITLES[kind],parts),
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


    names={tag:obj.name for tag,obj in parts_by_track.items()}
    for n,pose in enumerate(motion,1):
        s.frame_set(n)
        for tag,ob in parts_by_track.items(): verify_matrix(ob.matrix_world,pose[tag])
    s.frame_set(1)
    image.pack()
    image.filepath='//'+kind+'.png'
    bpy.ops.object.select_all(action='DESELECT')
    bpy.context.preferences.filepaths.save_version=0
    bpy.data.orphans_purge(do_recursive=True)
    assert len(bpy.data.actions)==1+len(SUPPORTS.get(kind,{}))
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(kind+'.blend')),compress=True)

    # Independent FBX roundtrip. Compare articulated socket transforms across
    # every sample, not just the object names or presence of an action.
    for filename in (kind,kind+'_Equipment',kind+'_Character'):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        s=bpy.context.scene
        s.render.fps=60
        bpy.ops.import_scene.fbx(filepath=str(out/(filename+'.fbx')),anim_offset=0,use_image_search=False)
        objs=list(s.objects)
        print('Checking',filename,[(o.name,o.type) for o in objs],
              [tuple(a.frame_range) for a in bpy.data.actions],flush=True)
        if filename==kind+'_Character':
            assert len(objs)==2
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
            assert len(objs)==len(names)
            assert grip_midpoint(kind,s.objects[kind].data).length<.000002
            checks=motion if filename.endswith('Equipment') else [static]
            for i,pose in enumerate(checks,1):
                s.frame_set(i)
                for tag,name in names.items():
                    verify_matrix(s.objects[name].matrix_world,pose[tag],.0003)
    print('PASS',kind,len(cycle),'samples, grip-centred model and separate 45-bone character and mechanical tracks')


if __name__=='__main__':
    selected=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else list(TIMING)
    for name in selected:
        build(name)
