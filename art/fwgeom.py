"""Small Blender primitive library for Fieldworks. All coordinates are in metres."""
import math
import bpy
import bmesh
from mathutils import Vector, Euler

PALETTE = {}
GROUP = None

def rgb(color):
    c = color.lstrip("#")
    return tuple(int(c[i:i+2],16)/255 for i in (0,2,4))

def material(color):
    color = color.upper()
    if color in PALETTE:
        return PALETTE[color]
    r,g,b = rgb(color)
    m = bpy.data.materials.new("MAT_Enamel_" + color[1:])
    m.use_nodes = True
    m['paint'] = color
    lin = tuple(((c+.055)/1.055)**2.4 if c>.04045 else c/12.92 for c in (r,g,b))
    m.diffuse_color = (*lin,1)
    tree = m.node_tree
    bs = tree.nodes.get('Principled BSDF')
    steel = max(r,g,b)-min(r,g,b)<.13 and max(r,g,b)>.31
    dark = max(r,g,b)<.26
    bs.inputs['Metallic'].default_value = .58 if steel else (.03 if dark else .14)
    bs.inputs['Roughness'].default_value = .44 if steel else (.74 if dark else .42)
    noise = tree.nodes.new("ShaderNodeTexNoise")
    pos = tree.nodes.new("ShaderNodeNewGeometry")
    pos.location=(-830,180)
    noise.location=(-610,180)
    noise.inputs['Scale'].default_value=95
    noise.inputs['Detail'].default_value=2
    tone = tree.nodes.new("ShaderNodeValToRGB")
    tone.location=(-370,180)
    a,z=tone.color_ramp.elements
    a.position=.28
    z.position=.7
    a.color=tuple(c*.67 for c in lin)+(1,)
    z.color=tuple(c*1.15 for c in lin)+(1,)
    tree.links.new(pos.outputs["Position"],noise.inputs["Vector"])
    tree.links.new(noise.outputs["Fac"],tone.inputs["Fac"])
    tree.links.new(tone.outputs["Color"],bs.inputs["Base Color"])
    PALETTE[color]=m
    return m

def put(name,data,color):
    obj=bpy.data.objects.new('SM_'+name,data)
    (GROUP or bpy.context.collection).objects.link(obj)
    data.materials.append(material(color))
    return obj

def mesh(name,verts,faces,color):
    me=bpy.data.meshes.new(name)
    me.from_pydata(verts,[],faces)
    me.validate()
    bm=bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces[:])
    bm.to_mesh(me)
    bm.free()
    me.update()
    return put(name,me,color)

def box(name,center,dimensions,color,bevel=0,rot=(0,0,0)):
    mat=Euler(rot).to_matrix()
    middle=Vector(center)
    x,y,z=[d/2 for d in dimensions]
    vs=[middle+mat@Vector((i*x,j*y,k*z)) for k in (-1,1) for j in (-1,1) for i in (-1,1)]
    obj=mesh(name,vs,[(0,1,3,2),(4,5,7,6),(0,4,6,2),(1,5,7,3),(0,1,5,4),(2,3,7,6)],color)
    if bevel>0:
        mod=obj.modifiers.new('Pressed edge','BEVEL')
        mod.width=min(bevel,min(dimensions)*.46)
        mod.segments=2
        mod.harden_normals=True
    return obj

def rod(name,start,end,radius,color,n=10):
    a,b=Vector(start),Vector(end)
    q=(b-a).to_track_quat('Z','Y')
    pts=[q@Vector((radius*math.cos(i*math.tau/n),radius*math.sin(i*math.tau/n),0)) for i in range(n)]
    faces=[tuple(range(n)),tuple(range(n,2*n))]
    faces.extend((i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n))
    return mesh(name,[p+v for v in (a,b) for p in pts],faces,color)

def pipe(name,points,radius,color,n=8):
    for i in range(1,len(points)):
        rod(name,points[i-1],points[i],radius,color,n)

def ring(name,center,major_radius,tube_radius,normal,color,n=18):
    q=Vector(normal).to_track_quat('Z','Y')
    c=Vector(center)
    verts,faces=[],[]
    sides=8
    for i in range(n):
        u=i*math.tau/n
        for j in range(sides):
            v=j*math.tau/sides
            r=major_radius+tube_radius*math.cos(v)
            verts.append(c+q@Vector((r*math.cos(u),r*math.sin(u),tube_radius*math.sin(v))))
            a=i*sides+j
            b=i*sides+(j+1)%sides
            faces.append((a,b,(b+sides)%(n*sides),(a+sides)%(n*sides)))
    return mesh(name,verts,faces,color)

def ball(name,center,radii,color):
    r=Vector((radii,)*3 if isinstance(radii,(int,float)) else radii)
    bm=bmesh.new()
    bmesh.ops.create_uvsphere(bm,u_segments=10,v_segments=6,radius=1)
    for v in bm.verts:
        v.co=Vector(center)+v.co*r
    me=bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    return put(name,me,color)

def text(name,label,center,size,color,normal=(0,-1,0)):
    data=bpy.data.curves.new(name,'FONT')
    data.body=label
    data.align_x='CENTER'
    data.align_y='CENTER'
    data.size=size
    data.extrude=.00025
    data.resolution_u=3
    obj=put(name,data,color)
    obj.location=center
    obj.rotation_mode='QUATERNION'
    obj.rotation_quaternion=Vector(normal).to_track_quat('Z','Y')
    return obj
