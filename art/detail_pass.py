"""Switch the saved Blender timeline to the synchronous axle close-ups.
blender -b art/Fieldworks-Pushing.blend -P art/detail_pass.py -a
"""
import bpy
from mathutils import Vector

s=bpy.context.scene
s.camera=bpy.data.objects['Mechanism view']
s.render.resolution_x=912
s.render.resolution_y=640
s.render.filepath='//cache/detail/'
floor=bpy.data.objects['Floor']
# The underside camera looks up at the drive bolt through a temporary
# opening in the studio floor. No changes to the main tool or safety guard.
bpy.ops.object.light_add(type='AREA',location=(.6,-1.3,-2))
fill=bpy.context.object
fill.name='Underside softbox'
fill.rotation_euler=(Vector((0,-1.5,0))-fill.location).to_track_quat('-Z','Y').to_euler()
fill.data.energy=122
fill.data.size=1.3
for marker in s.timeline_markers:
    below=marker.name=='BagMower'
    floor.hide_render=below
    fill.hide_render=not below
    floor.keyframe_insert('hide_render',frame=marker.frame)
    fill.keyframe_insert('hide_render',frame=marker.frame)
s.frame_set(s.frame_start)
