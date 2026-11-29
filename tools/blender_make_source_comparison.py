import bpy
from pathlib import Path

root = Path(r'C:\Users\thejo\Desktop\studio\mypet')
base = root / 'assets/animation-libraries/Animalia-Cat'
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)
bpy.ops.import_scene.fbx(filepath=str(base / 'source-rig/Cat.FBX'))
rig = next(o for o in bpy.context.scene.objects if o.type == 'ARMATURE')
rig.name = 'Animalia_Original_Cat_Rig'
for o in bpy.context.scene.objects:
    if o.type == 'MESH' and o.name not in ('Cat_LOD0', 'Cat_Eyes', 'Cat_Whiskers_LOD0'):
        o.hide_set(True)
        o.hide_render = True
for filename, name in [('Stand_00-IP.FBX', 'Original_Idle'), ('Loco_Walk-IP.FBX', 'Original_Walk')]:
    before = set(bpy.context.scene.objects)
    bpy.ops.import_scene.fbx(filepath=str(base / 'animations-inplace' / filename))
    imported = set(bpy.context.scene.objects) - before
    donor = next(o for o in imported if o.type == 'ARMATURE')
    action = donor.animation_data.action
    action.name = name
    action.use_fake_user = True
    # Preserve the imported action unchanged for a direct source comparison.
    for o in imported:
        bpy.data.objects.remove(o, do_unlink=True)
rig.animation_data_create()
rig.animation_data.action = bpy.data.actions['Original_Walk']
rig.animation_data.action_slot = rig.animation_data.action.slots[0]
bpy.context.scene.frame_start = 1
bpy.context.scene.frame_end = 71
bpy.context.scene.frame_set(1)
bpy.ops.object.select_all(action='DESELECT')
rig.select_set(True)
bpy.context.view_layer.objects.active = rig
notes = bpy.data.texts.new('READ_ME')
notes.write('Original Animalia mesh with unchanged imported Idle and Walk actions. This is a Blender import comparison, not proof that FBX bind poses match. Compare against Unity original preview first. Select rig; Action Editor: Original_Walk (1-71), Original_Idle (1-481).')
output = root / 'artifacts/retarget/Animalia_Original_Comparison.blend'
bpy.ops.wm.save_as_mainfile(filepath=str(output), compress=True)
print('SAVED', output)
