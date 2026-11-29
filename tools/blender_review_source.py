import bpy
from pathlib import Path
from mathutils import Vector
root=Path(r'C:\Users\thejo\Desktop\studio\mypet\artifacts\retarget')
for obj in list(bpy.data.collections['01_TARGET_CAT'].objects): bpy.data.objects.remove(obj,do_unlink=True)
rig=bpy.data.objects['Animalia_Source_Rig']
for obj in bpy.context.scene.objects:
    if obj.type=='MESH':
        obj.hide_render=obj.name not in ['Cat_LOD0','Cat_Eyes','Cat_Whiskers_LOD0']
        obj.hide_set(obj.hide_render)
rig.animation_data.action=bpy.data.actions['Animalia_Loco_Walk_IP']
rig.animation_data.action_slot=rig.animation_data.action.slots[0]
scene=bpy.context.scene
scene.frame_start=1;scene.frame_end=71
scene.render.fps=60
scene.frame_set(1)
scene.render.engine='BLENDER_WORKBENCH'
scene.display.shading.light='STUDIO'
scene.display.shading.color_type='MATERIAL'
scene.render.resolution_x=640;scene.render.resolution_y=480;scene.render.resolution_percentage=100
cam=bpy.data.objects.new('ReviewCamera',bpy.data.cameras.new('ReviewCamera'))
scene.collection.objects.link(cam);scene.camera=cam
cam.data.type='ORTHO';cam.data.ortho_scale=1.65
cam.location=(0,-3,.35);cam.rotation_euler=(Vector((0,0,.32))-cam.location).to_track_quat('-Z','Y').to_euler()
for obj in bpy.context.selected_objects: obj.select_set(False)
rig.select_set(True);bpy.context.view_layer.objects.active=rig
bpy.ops.wm.save_as_mainfile(filepath=str(root/'Animalia_Original_REPAIRED.blend'),compress=True)
scene.render.image_settings.file_format='PNG'
for view,location in [('side',(0,-3,.35)),('front',(3,0,.35))]:
    cam.location=location;cam.rotation_euler=(Vector((0,0,.32))-cam.location).to_track_quat('-Z','Y').to_euler()
    for frame in range(1,72,2):
        scene.frame_set(frame);scene.render.filepath=str(root/'review_frames'/view/f'{frame:04}.png')
        bpy.ops.render.render(write_still=True)
