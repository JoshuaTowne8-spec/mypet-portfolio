import bpy
from pathlib import Path
import json

root=Path(r'C:\Users\thejo\Desktop\studio\mypet')
source=bpy.data.objects['Animalia_Source_Rig']
for obj in bpy.context.scene.objects:
    if obj.type=='MESH':
        for mod in obj.modifiers:
            mod.show_viewport=False
report={}
for filename,label in [('Stand_00-IP.FBX','Animalia_Stand_00_IP'),('Loco_Walk-IP.FBX','Animalia_Loco_Walk_IP')]:
    before=set(bpy.context.scene.objects)
    bpy.ops.import_scene.fbx(filepath=str(root/'assets/animation-libraries/Animalia-Cat/animations-inplace'/filename))
    objects=set(bpy.context.scene.objects)-before
    donor=next(o for o in objects if o.type=='ARMATURE')
    original=donor.animation_data.action
    old=bpy.data.actions.get(label)
    if old: old.name=label+'_BROKEN_IMPORT'
    action=bpy.data.actions.new(label)
    action.use_fake_user=True
    source.animation_data_create()
    source.animation_data.action=action
    start,end=map(int,original.frame_range)
    from mathutils import Matrix
    offsets={b.name:Matrix.Identity(4) for b in source.data.bones}
    report[label]={'frames':[start,end],'rest_rotation_difference_max_degrees':max(donor.data.bones[b.name].matrix_local.to_quaternion().rotation_difference(b.matrix_local.to_quaternion()).angle*57.29578 for b in source.data.bones)}
    for frame in range(start,end+1):
        bpy.context.scene.frame_set(frame)
        bpy.context.view_layer.update()
        matrices={b.name:donor.pose.bones[b.name].matrix @ offsets[b.name] for b in source.data.bones}
        for pb in source.pose.bones:
            kwargs={}
            if pb.parent:
                kwargs={'parent_matrix':matrices[pb.parent.name],'parent_matrix_local':pb.parent.bone.matrix_local}
            pb.matrix_basis=pb.bone.convert_local_to_pose(matrices[pb.name],pb.bone.matrix_local,invert=True,**kwargs)
            pb.rotation_mode='QUATERNION'
            for prop in ('location','rotation_quaternion','scale'):
                pb.keyframe_insert(data_path=prop,frame=frame,group=pb.name)
    for obj in objects: bpy.data.objects.remove(obj,do_unlink=True)
    print('FIXED',label,report[label],flush=True)
source.animation_data.action=bpy.data.actions['Animalia_Loco_Walk_IP']
source.animation_data.action_slot=source.animation_data.action.slots[0]
bpy.context.scene.frame_start=1
bpy.context.scene.frame_end=71
bpy.context.scene.frame_set(1)
for obj in bpy.context.scene.objects:
    if obj.type=='MESH':
        for mod in obj.modifiers:
            mod.show_viewport=True
bpy.ops.wm.save_as_mainfile(filepath=str(root/'artifacts/retarget/Animalia_source_fixed.blend'),compress=True)
(root/'artifacts/retarget/source_fix_report.json').write_text(json.dumps(report,indent=2))
