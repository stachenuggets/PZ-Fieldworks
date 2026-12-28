"""Build the CI-4 injector and its portable grip-centred FBX. Work in metres."""
from pathlib import Path
import sys, math
import bpy, bmesh
from mathutils import Vector as V, Matrix as M
from math import pi, cos, sin

ART=Path(__file__).resolve().parent
sys.path.insert(0,str(ART))
from push_kits import export
ROOT=ART.parent
OUT=ROOT/'kit/ChemicalInjector'
CACHE=ART/'cache'
CACHE.mkdir(exist_ok=True)
MEDIA=ROOT/'Fieldworks/42/media'
GRIP=V((-.265,-.162,.335))
PLUG=V((.305,-.294,.205))
KNOB=V((.046,-.16,.292))
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene
s.name='Fieldworks • CI-4'
mat=bpy.data.materials.new('CI-4 | Painted alloy and moulded HDPE')
mat.use_nodes=True
nodes=mat.node_tree.nodes
tex=nodes.new('ShaderNodeTexImage')
tex.image=bpy.data.images.load(str(OUT/'ChemicalInjector.png'))
tex.location=(-490,240)
bs=nodes['Principled BSDF']
bs.inputs['Roughness'].default_value=.52
mat.node_tree.links.new(tex.outputs['Color'],bs.inputs['Base Color'])

class Assembly:
    def __init__(self):
        self.verts=[]
        self.faces=[]
        self.tiles=[]

    def add(self,verts,faces,tile):
        start=len(self.verts)
        self.verts.extend(verts)
        for face in faces:
            self.faces.append(tuple(start+j for j in face))
            self.tiles.append(tile)

    def finish(self,name):
        me=bpy.data.meshes.new(name)
        me.from_pydata(self.verts,[],self.faces)
        me.update()
        assert not me.validate()
        bm=bmesh.new()
        bm.from_mesh(me)
        assert all(e.is_manifold for e in bm.edges),name
        bmesh.ops.recalc_face_normals(bm,faces=bm.faces[:])
        bm.to_mesh(me)
        bm.free()
        me.update()
        layer=me.uv_layers.new(name='CI-4')
        # Face-local planar UVs. The rectangles carrying the decals face -Y.
        for p,idx in zip(me.polygons,self.tiles):
            normal=p.normal
            if idx>=16 and normal.y<-.9:
                points=[(me.vertices[i].co.x,me.vertices[i].co.z) for i in p.vertices]
            else:
                q=normal.to_track_quat('Z','Y').inverted()
                points=[(q@me.vertices[i].co).xy for i in p.vertices]
            xs,ys=zip(*points)
            dx=max(max(xs)-min(xs),1e-10)
            dy=max(max(ys)-min(ys),1e-10)
            for loop,(x,y) in zip(p.loop_indices,points):
                u=.015+.97*(x-min(xs))/dx
                v=.015+.97*(y-min(ys))/dy
                layer.data[loop].uv=((idx%8+u*(5 if idx==24 else 1))/8,1-(idx//8+1-v)/8)
        ob=bpy.data.objects.new(name,me)
        me.materials.append(mat)
        s.collection.objects.link(ob)
        me.calc_loop_triangles()
        print(name,len(me.loop_triangles),'triangles')
        return ob

body=part=Assembly()
green,dark,ivory,cream,brass,copper,iron,black,red,gold,blue,lime,steel,zinc,rust,wood=range(16)
def box(pos,size,tile,bevel=0,spin=0):
    bm=bmesh.new()
    bmesh.ops.create_cube(bm,size=1)
    for v in bm.verts:
        v.co=V([a*b for a,b in zip(v.co,size)])
    if bevel:
        bmesh.ops.bevel(bm,geom=bm.edges[:],offset=bevel,segments=1,affect='EDGES')
    bm.verts.index_update()
    rot=M.Rotation(spin,3,'Z')
    part.add([V(pos)+rot@v.co for v in bm.verts],[tuple(v.index for v in f.verts) for f in bm.faces],tile)
    bm.free()

def tube(points,r,tile,n=10):
    path=list(map(V,points))
    verts=[]
    faces=[]
    axis=(path[1]-path[0]).normalized()
    u=axis.orthogonal().normalized()
    for k,point in enumerate(path):
        tangent=(path[min(k+1,len(path)-1)]-path[max(0,k-1)]).normalized()
        u=axis.rotation_difference(tangent)@u
        v=tangent.cross(u).normalized()
        verts.extend(point+r*(u*cos(i*2*pi/n)+v*sin(i*2*pi/n)) for i in range(n))
        if k:
            for i in range(n):
                a=(k-1)*n+i
                b=(k-1)*n+(i+1)%n
                faces.append((a,b,b+n,a+n))
        axis=tangent
    faces.extend([tuple(range(n)),tuple(range(len(verts)-n,len(verts)))])
    part.add(verts,faces,tile)

def bar(a,b,r,tile,n=10): tube((a,b),r,tile,n)
def vertical(x,y,z1,z2,r,tile,n=10):bar((x,y,z1),(x,y,z2),r,tile,n)
def cross(x1,x2,y,z,r,tile,n=10):bar((x1,y,z),(x2,y,z),r,tile,n)
def feed(x,y1,y2,z,r,tile,n=10):bar((x,y1,z),(x,y2,z),r,tile,n)

# Creosoted runners, bent steel tray, isolation pads and bolt heads.
for x in (-.313,.313):
    box((x,-.013,.023),(.091,.512,.046),wood,.007)
    box((x,-.260,.025),(.088,.019,.043),iron,.004)
    for y in (-.189,.187):
        box((x,y,.051),(.114,.068,.021),black,.003)
box((0,0,.071),(.798,.489,.031),green,.006)
for side in (-1,1):
    x=side*.39
    box((x,0,.094),(.018,.484,.05),dark,.003)
    for y in (-.212,.211):
        vertical(x,y,.118,.124,.009,zinc,6)
    box((side*.178,-.232,.069),(.35,.035,.064),green,.004)
    for xx in (.048,.302,.365):
        feed(xx*side,-.254,-.242,.07,.008,brass,6)
box((-.056,-.252,.070),(.242,.005,.046),24)
box((0,.235,.147),(.779,.018,.141),green,.004)
for x in (-.379,.379):
    box((x,.106,.155),(.014,.236,.141),green,.003)
    for y in (.025,.170):
        cross(x-.012,x+.012,y,.19,.010,steel,6)
    box((x*1.021,.109,.145),(.003,.157,.031),22)

# Four blow-moulded rectangular jugs, each with shoulder, handle,
# castellated screw cap, colour band, calibrated strip and number plate.
for i,x in enumerate((-.27,-.09,.09,.27)):
    col=red+i
    box((x,.1,.257),(.167,.244,.342),ivory,.021)
    box((x,.1,.125),(.17,.247,.039),cream,.009)
    box((x,.1,.253),(.17,.247,.023),col,.004)
    box((x,.1,.382),(.17,.246,.032),cream,.006)
    box((x,-.025,.334),(.114,.005,.12),16+i)
    box((x+.067,-.025,.312),(.013,.004,.088),21)
    box((x,.090,.415),(.147,.216,.047),ivory,.018)
    tube([(x-.054,.155,.419),(x-.054,.155,.466),(x-.042,.155,.478),
          (x+.042,.155,.478),(x+.054,.155,.466),(x+.054,.155,.419)],.015,cream,8)
    vertical(x,.039,.425,.453,.041,cream,12)
    vertical(x,.039,.442,.449,.047,dark,16)
    vertical(x,.039,.45,.477,.049,col,16)
    vertical(x,.039,.475,.481,.041,col,16)
    for j in range(12):
        a=j*pi/6
        box((x+.048*cos(a),.039+.048*sin(a),.463),(.006,.008,.02),col,spin=a)
    # Tank outlets terminate on the common brass manifold.
    feed(x,-.025,-.046,.183,.031,iron,12)
    feed(x,-.042,-.075,.183,.024,brass,6)
    feed(x,-.066,-.121,.183,.013,black,10)
    feed(x,-.078,-.09,.183,.019,zinc,10)
    feed(x,-.109,-.132,.183,.022,copper,6)
    vertical(x,-.092,.183,.219,.008,steel,8)
    box((x,-.092,.221),(.062,.019,.012),col,.003)
    vertical(x,-.092,.226,.231,.005,iron,6)
    cross(x-.022,x+.022,-.141,.183,.025,brass,10)

cross(-.344,.349,-.141,.183,.017,brass,12)
for x in (-.332,.332):
    cross(x-.015,x+.015,-.141,.183,.024,copper,6)
    box((x,-.141,.119),(.031,.033,.067),iron,.004)
    box((x,-.141,.091),(.066,.048,.015),dark,.003)
# Carry handle doubles as a protective guard over the feed valves.
tube([(-.371,-.162,.097),(-.371,-.162,.313),(-.351,-.162,.335),
      (-.179,-.162,.335),(-.159,-.162,.313),(-.159,-.162,.087)],.012,green,10)
cross(-.344,-.186,-.162,.335,.021,black,12)
for x in (-.344,-.19):
    cross(x-.004,x+.004,-.162,.335,.023,brass,10)
# Analogue pressure dial. The square decal fits behind a deep round bezel.
feed(-.096,-.149,-.208,.204,.036,iron,14)
feed(-.096,-.207,-.219,.204,.043,zinc,16)
feed(-.096,-.218,-.224,.204,.039,black,16)
box((-.096,-.225,.204),(.055,.003,.055),20)
# Numbered metering block and lever.
box((.046,-.152,.18),(.139,.119,.173),green,.017)
box((.046,-.213,.174),(.116,.009,.095),dark,.005)
for j in range(4):
    box((.009+j*.025,-.219,.185),(.019,.004,.024),16+j)
box((.046,-.22,.153),(.086,.008,.012),steel,.002)
vertical(.046,-.16,.261,.272,.061,iron,16)
vertical(.046,-.16,.271,.286,.051,brass,12)
for j in range(4):
    a=j*pi/2
    vertical(.046+.050*cos(a),-.16+.05*sin(a),.271,.278,.007,red+j,8)
part=knob=Assembly()
vertical(.046,-.16,.282,.306,.028,black,12)
box((.053,-.16,.307),(.082,.029,.024),red,.005)
vertical(.046,-.16,.318,.326,.01,zinc,6)
part=body
# One flexible outlet. A sweeping loop leads to a brass quick-connect
# collar and a short galvanized pipe stub on the right side of the skid.
feed(.196,-.142,-.192,.183,.023,brass,6)
tube([(.196,-.185,.183),(.196,-.216,.162),(.177,-.249,.122),(.162,-.282,.097),
      (.166,-.323,.084),(.18,-.355,.077),(.211,-.373,.077),(.254,-.367,.084),
      (.272,-.337,.092),(.277,-.293,.101),(.283,-.254,.121),(.293,-.221,.15),
      (.305,-.212,.183),(.305,-.225,.202),(.305,-.258,.205)],.0155,dark,12)
feed(.305,-.224,-.248,.205,.023,zinc,12)
feed(.305,-.244,-.336,.205,.021,copper,12)
feed(.305,-.321,-.350,.205,.031,steel,6)
feed(.305,-.342,-.393,.205,.022,iron,12)
for j in range(4):
    feed(.305,-.353-j*.009,-.357-j*.009,.205,.024,steel,12)
part=plug=Assembly()
feed(.305,-.26,-.323,.205,.032,brass,12)
feed(.305,-.274,-.305,.205,.037,brass,8)
feed(.305,-.308,-.315,.205,.034,black,16)
feed(.305,-.268,-.275,.205,.034,copper,16)
objects=[body.finish('Body'),plug.finish('Connector'),knob.finish('Selector')]
for name,point in [('Grip',GRIP),('Plug',PLUG),('Knob',KNOB)]:
    o=bpy.data.objects.new(name,None)
    s.collection.objects.link(o)
    o.location=point
    o.empty_display_size=.04
    if name=='Plug': o.rotation_euler[0]=pi/2
bpy.context.view_layer.update()
tex.image.pack()
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(CACHE/'injector_source.blend'),compress=True)

# Origin on the rubber grip, independently movable brass collar and tap.
for ob,offset in zip(objects,(GRIP,PLUG,KNOB)):
    ob.data.transform(M.Translation(-offset))
    if ob!=objects[0]:
        ob.parent=objects[0]
        ob.location=offset-GRIP
    ob.data.update()
bpy.context.view_layer.update()
export(OUT,'ChemicalInjector',objects,False)
print('PASS CI-4 static grip and child pivots')

# Check the actual grip-origin interchange file using a fresh import.
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=str(OUT/'ChemicalInjector.fbx'),use_image_search=False,anim_offset=0)
s=bpy.context.scene
assert set(s.objects.keys())=={'Body','Connector','Selector'}
for name,offset in [('Body',GRIP),('Connector',PLUG),('Selector',KNOB)]:
    ob=s.objects[name]
    assert (ob.matrix_world.translation-offset+GRIP).length<1e-5
    image=next(n.image for n in ob.active_material.node_tree.nodes if n.type=='TEX_IMAGE')
    assert image.has_data and ob.data.uv_layers.active
rings=[v.co for v in s.objects['Body'].data.vertices if abs(abs(v.co.x)-.079)<.0001 and
       abs(math.hypot(v.co.y,v.co.z)-.021)<.0001]
assert len(rings)==24 and (sum(rings,V())/len(rings)).length<.00001

# World placement uses a floor-centred single FBX at the standard PZ scale.
bpy.ops.wm.open_mainfile(filepath=str(CACHE/'injector_source.blend'))
s=bpy.context.scene
objects=[s.objects[n] for n in ('Body','Connector','Selector')]
bpy.ops.object.select_all(action='DESELECT')
for ob in objects: ob.select_set(True)
bpy.context.view_layer.objects.active=objects[0]
bpy.ops.object.join()
ob=bpy.context.object
ob.name=ob.data.name='FW_ChemicalInjector'
lo=V([min(v.co[i] for v in ob.data.vertices) for i in range(3)])
hi=V([max(v.co[i] for v in ob.data.vertices) for i in range(3)])
centre=(lo+hi)/2
centre.z=lo.z
assert (hi-lo).x<1 and (hi-lo).y<1
for v in ob.data.vertices: v.co=(v.co-centre)*80
ob.data.update()
ob.scale=(1/12,)*3
tex=next(n for n in ob.active_material.node_tree.nodes if n.type=='TEX_IMAGE')
tex.image=bpy.data.images.load(str(MEDIA/'textures/WorldItems/FW_ChemicalInjector.png'))
from io_scene_fbx.encode_bin import FBXElem
from unittest.mock import patch
old=FBXElem.add_string_unicode
def portable(elem,val):
    old(elem,Path(val).name if isinstance(val,str) and Path(val).is_absolute() else val)
with patch.object(FBXElem,'add_string_unicode',portable):
    bpy.ops.export_scene.fbx(filepath=str(MEDIA/'models_X/WorldItems/FW_ChemicalInjector.fbx'),
        use_selection=True,object_types={'MESH'},global_scale=.01,apply_unit_scale=True,
        axis_forward='-Z',axis_up='Y',use_triangles=True,bake_anim=False,path_mode='STRIP',
        use_mesh_modifiers=False,mesh_smooth_type='FACE',colors_type='NONE')

if '--fast' not in sys.argv:
    ob.scale=(1/80,)*3
    s.render.engine='CYCLES'
    s.cycles.samples=18
    s.cycles.use_denoising=True
    s.render.film_transparent=True
    s.render.resolution_x=s.render.resolution_y=1250
    s.render.resolution_percentage=100
    s.view_settings.view_transform='AgX'
    s.view_settings.look='AgX - Medium High Contrast'
    s.world=bpy.data.worlds.new('Shed daylight')
    s.world.use_nodes=True
    sky=s.world.node_tree.nodes['Background']
    sky.inputs[0].default_value=(.76,.84,1,1)
    sky.inputs[1].default_value=.64
    for vec,watts,sz,color in [((-2,-3,4),380,2,(1,.87,.66)),((3,-2,1.4),135,2,(.81,.93,1)),((-.5,2,3),235,2,(1,.97,.87))]:
        bpy.ops.object.light_add(type='AREA',location=vec)
        lamp=bpy.context.object
        lamp.data.energy,lamp.data.size,lamp.data.color=watts,sz,color
        lamp.rotation_euler=(-lamp.location).to_track_quat('-Z','Y').to_euler()
    bpy.ops.object.camera_add(location=(1.3,-3.25,1.7))
    cam=s.camera=bpy.context.object
    cam.data.type='ORTHO'
    cam.data.ortho_scale=1.1
    cam.rotation_euler=(V((0,0,.24))-cam.location).to_track_quat('-Z','Y').to_euler()
    s.render.filepath=str(CACHE/'ChemicalInjector.png')
    bpy.ops.render.render(write_still=True)
