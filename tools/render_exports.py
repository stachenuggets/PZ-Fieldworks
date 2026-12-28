"""Photograph only FBXs and texture atlases from the installable folder in Blender.
No source geometry, no game runtime. Blender 5.3, Cycles CPU.
"""
from pathlib import Path
import sys
import bpy
from mathutils import Vector

root = Path(__file__).resolve().parents[1]
media = root / "Fieldworks/42/media"
bpy.ops.wm.read_factory_settings(use_empty=True)
s = bpy.context.scene
s.render.engine = 'CYCLES'
s.cycles.samples = 16
s.cycles.max_bounces = 3
s.cycles.use_denoising = True
s.render.resolution_x, s.render.resolution_y = 1800, 1180
s.render.resolution_percentage = 100
s.view_settings.view_transform = 'AgX'
s.view_settings.look = 'AgX - Medium High Contrast'
s.world = bpy.data.worlds.new("Overcast sky")
s.world.use_nodes = True
bg = s.world.node_tree.nodes['Background']
bg.inputs[0].default_value = (.7, .8, .96, 1)
bg.inputs[1].default_value = .67

bpy.ops.object.camera_add()
cam = s.camera = bpy.context.object
cam.data.type = 'ORTHO'
cam.data.ortho_scale = 5.35
offset = Vector((6,-6,5))
q = (-offset).to_track_quat('-Z','Y')
cam.rotation_euler = q.to_euler()
cam.location = offset + Vector((0,0,.51))
right = q @ Vector((1,0,0))
back = Vector((-right.y,right.x,0))

bpy.ops.mesh.primitive_plane_add(size=80,location=(0,0,-.001))
ground = bpy.context.object
floor = bpy.data.materials.new("Warm limestone")
floor.use_nodes = True
tree = floor.node_tree
stone = tree.nodes.new('ShaderNodeTexNoise')
p = tree.nodes.new('ShaderNodeNewGeometry')
tree.links.new(p.outputs['Position'],stone.inputs['Vector'])
stone.inputs['Scale'].default_value = 160
stone.inputs['Detail'].default_value = 3
ramp = tree.nodes.new('ShaderNodeValToRGB')
a,b = ramp.color_ramp.elements
a.color = (.17,.145,.11,1)
b.color = (.49,.455,.37,1)
bs = tree.nodes['Principled BSDF']
bs.inputs['Roughness'].default_value = .83
tree.links.new(stone.outputs['Fac'],ramp.inputs['Fac'])
tree.links.new(ramp.outputs['Color'],bs.inputs['Base Color'])
ground.data.materials.append(floor)
bpy.ops.object.light_add(type='SUN',location=(-3,-4,6))
sun = bpy.context.object
sun.rotation_euler = (Vector((3,4,-6))).to_track_quat('-Z','Y').to_euler()
sun.data.energy,sun.data.angle = 2.9,.14
sun.data.color = 1,.91,.75
bpy.ops.object.light_add(type='AREA',location=(3.6,1,5))
fill = bpy.context.object
fill.rotation_euler = (-fill.location).to_track_quat('-Z','Y').to_euler()
fill.data.energy,fill.data.size = 270,5
wear='--wear' in sys.argv
names=['PowerTiller']*3+['BagMower']*3 if wear else ['PowerTiller','BagMower','ChemicalInjector','BedRoller','RowDibbler','WheelHoe']
for i, name in enumerate(names):
    stem = 'FW_'+name
    bpy.ops.import_scene.fbx(filepath=str(media/'models_X/WorldItems'/(stem+'.fbx')),use_image_search=False)
    o = bpy.context.selected_objects[0]
    suffix=['','_Scuffed','_Rusty'][i%3] if wear else ''
    o.scale=(1/80,)*3
    nodes=o.data.materials[0].node_tree.nodes
    tex=next(n for n in nodes if n.type=='TEX_IMAGE')
    tex.image=bpy.data.images.load(str(media/'textures/WorldItems'/(stem+suffix+'.png')),check_existing=False)
    bs=nodes['Principled BSDF']
    bs.inputs['Roughness'].default_value=.62
    o.location=right*(i%3-1)*1.53 + back*(.5-i//3)*2.94
    if name=='ChemicalInjector':
        o.location+=back*.28
s.render.filepath=str(root/'docs'/('Fieldworks-Wear.png' if wear else 'Fieldworks-Exports.png'))
bpy.ops.render.render(write_still=True)
