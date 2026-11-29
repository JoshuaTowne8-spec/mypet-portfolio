import bpy,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from blender_render_mapping_previews import assign_action,ensure_camera,ensure_floor,look_at
from blender_bake_axis_corrected_actions import set_linear_interpolation
s=bpy.context.scene;r=bpy.data.objects['Animalia_Fitted_Cat_Rig']
sit=bpy.data.actions['Target_Animalia_Stand_To_Sitting_Review'];stand=bpy.data.actions['Fitted_Stand_Reworked']
assign_action(r,stand);s.frame_set(1)
loc={n:r.pose.bones[n].location.copy() for n in ('RigRoot','RigPelvis')}
test=sit.copy();test.name='Sit_No_Root_Translation';assign_action(r,test)
for f in range(1,102):
 s.frame_set(f)
 for n in loc:
  b=r.pose.bones[n];b.location=loc[n];b.keyframe_insert(data_path='location',frame=f,group=n)
set_linear_interpolation(test)
c=ensure_camera();ensure_floor();c.data.ortho_scale=1.3;c.location=(0,-3,.35);look_at(c,(0,0,.32))
s.render.engine='BLENDER_WORKBENCH';s.render.resolution_x=900;s.render.resolution_y=720
for f in (51,101):
 s.frame_set(f);s.render.filepath=str(Path(sys.argv[sys.argv.index('--')+1])/f'no_root_{f:04}.png');bpy.ops.render.render(write_still=True)
