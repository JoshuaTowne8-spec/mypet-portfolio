"""Retarget one Animalia stand-to-sit action for user review."""
import bpy, json, sys
from pathlib import Path
from mathutils import Matrix, Quaternion
sys.path.insert(0,str(Path(__file__).parent))
from blender_render_mapping_previews import assign_action,ensure_camera,ensure_floor,look_at
from blender_bake_axis_corrected_actions import set_linear_interpolation

root=Path(sys.argv[sys.argv.index('--')+1]).resolve()
out=root/'artifacts'/'retarget'/'sit_sample_review_v2';out.mkdir(parents=True,exist_ok=True)
fbx=root/'assets'/'animation-libraries'/'Animalia-Cat'/'animations-inplace'/'Trans_Stand_To_Sitting-IP.FBX'
if not fbx.exists():raise FileNotFoundError(fbx)
scene=bpy.context.scene
src=bpy.data.objects['Animalia_Source_Rig'];target=bpy.data.objects['Animalia_Fitted_Cat_Rig']
mesh=bpy.data.objects['Target_Cat_Mesh']
source_stand=bpy.data.actions['Animalia_Stand_00_IP']
target_stand=bpy.data.actions['Fitted_Stand_Reworked']
src.hide_set(False)
for coll in src.users_collection:coll.hide_viewport=False

assign_action(src,source_stand);scene.frame_set(1)
source_neutral={b.name:b.matrix_basis.to_quaternion().normalized() for b in src.pose.bones}
source_loc={b.name:b.matrix_basis.translation.copy() for b in src.pose.bones}
assign_action(target,target_stand);scene.frame_set(1)
target_neutral={b.name:b.matrix_basis.to_quaternion().normalized() for b in target.pose.bones}
target_loc={b.name:b.matrix_basis.translation.copy() for b in target.pose.bones}
axis_correction={}
for b in target.data.bones:
 if b.name in src.data.bones:
  source_rest=(src.matrix_world@src.data.bones[b.name].matrix_local).to_quaternion()
  target_rest=(target.matrix_world@b.matrix_local).to_quaternion()
  axis_correction[b.name]=target_rest.inverted()@source_rest

before=set(bpy.data.objects)
bpy.ops.import_scene.fbx(filepath=str(fbx))
new_objects=set(bpy.data.objects)-before
donor=next(o for o in new_objects if o.type=='ARMATURE')
donor_action=donor.animation_data.action
first,last=map(int,donor_action.frame_range)
source_action=bpy.data.actions.new('Animalia_Stand_To_Sitting_Fixed')
source_action.use_fake_user=True
assign_action(src,source_action)

# Imported FBX uses a different bind pose; convert each evaluated donor pose
# through the existing source rig's rest matrices before retargeting.
for frame in range(first,last+1):
 scene.frame_set(frame);bpy.context.view_layer.update()
 matrices={b.name:donor.pose.bones[b.name].matrix.copy() for b in src.data.bones}
 for pb in src.pose.bones:
  kwargs={}
  if pb.parent:kwargs={'parent_matrix':matrices[pb.parent.name],
                       'parent_matrix_local':pb.parent.bone.matrix_local}
  pb.matrix_basis=pb.bone.convert_local_to_pose(matrices[pb.name],pb.bone.matrix_local,invert=True,**kwargs)
  pb.rotation_mode='QUATERNION'
  for prop in ('location','rotation_quaternion','scale'):
   pb.keyframe_insert(data_path=prop,frame=frame,group=pb.name)
for obj in new_objects:bpy.data.objects.remove(obj,do_unlink=True)
set_linear_interpolation(source_action)

sit=bpy.data.actions.new('Target_Animalia_Stand_To_Sitting_Review')
sit.use_fake_user=True
assign_action(target,sit)
previous={}
for frame in range(first,last+1):
 scene.frame_set(frame);bpy.context.view_layer.update()
 for pb in target.pose.bones:
  if pb.name not in src.pose.bones:continue
  sp=src.pose.bones[pb.name]
  q=sp.matrix_basis.to_quaternion().normalized()
  delta=q@source_neutral[pb.name].inverted()
  correction=axis_correction[pb.name]
  result=(correction@delta@correction.inverted()@target_neutral[pb.name]).normalized()
  if pb.name in previous:result.make_compatible(previous[pb.name])
  previous[pb.name]=result.copy()
  pb.rotation_mode='QUATERNION';pb.rotation_quaternion=result
  pb.keyframe_insert(data_path='rotation_quaternion',frame=frame,group=pb.name)
  if pb.name in ('RigRoot','RigPelvis'):
   # Transfer world displacement instead of raw FBX units.
   source_delta=sp.matrix_basis.translation-source_loc[pb.name]
   world_delta=src.matrix_world.to_3x3()@source_delta
   local_delta=target.matrix_world.inverted().to_3x3()@world_delta
   if pb.name=='RigPelvis':
    # In this rig the pelvis local X channel drives vertical lowering.
    # The target's shorter legs need a smaller drop than the source cat.
    local_delta.x*=.82
   pb.location=target_loc[pb.name]+local_delta
   pb.keyframe_insert(data_path='location',frame=frame,group=pb.name)
set_linear_interpolation(sit)

scene.frame_start=first;scene.frame_end=last;scene.frame_set(first)
target['sample_retarget']='Animalia stand-to-sit; converted donor bind pose; stand-relative rest-axis mapping'
src.hide_set(True)
for coll in src.users_collection:coll.hide_viewport=True
output=root/'artifacts'/'retarget'/'Target_Cat_Animalia_Sit_Sample_v2.blend'
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(output),compress=True)

camera=ensure_camera();ensure_floor();camera.data.ortho_scale=1.3
scene.render.engine='BLENDER_WORKBENCH';scene.display.shading.show_cavity=True
scene.render.resolution_x=900;scene.render.resolution_y=720
scene.render.image_settings.file_format='PNG'
frames=sorted(set([first,first+(last-first)//4,first+(last-first)//2,first+3*(last-first)//4,last]))
for view,loc in [('side',(0,-3,.35)),('front',(3,0,.35)),('threequarter',(2,-3,.60))]:
 camera.location=loc;look_at(camera,(0,0,.32))
 for frame in frames:
  scene.frame_set(frame);scene.render.filepath=str(out/f'{view}_{frame:04}.png')
  bpy.ops.render.render(write_still=True)
report={'output':str(output),'source_fbx':str(fbx),'source_action':source_action.name,
        'target_action':sit.name,'frame_range':[first,last],
        'bone_count':len(target.data.bones),'preview_frames':frames}
(out/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print('SIT_SAMPLE',json.dumps(report,ensure_ascii=False),flush=True)
