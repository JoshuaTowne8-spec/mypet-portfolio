import bpy
from pathlib import Path
from mathutils import Vector
s=bpy.context.scene
s.render.image_settings.file_format='FFMPEG'
s.render.ffmpeg.format='MPEG4'
s.render.ffmpeg.codec='H264'
s.render.ffmpeg.constant_rate_factor='HIGH'
root=Path(r'C:\Users\thejo\Desktop\studio\mypet\artifacts\retarget')
for name,location in [('side',(0,-3,.35)),('front',(3,0,.35))]:
 s.camera.location=location
 s.camera.rotation_euler=(Vector((0,0,.32))-s.camera.location).to_track_quat('-Z','Y').to_euler()
 s.render.filepath=str(root/('Animalia_walk_'+name+'.mp4'))
 bpy.ops.render.render(animation=True)
