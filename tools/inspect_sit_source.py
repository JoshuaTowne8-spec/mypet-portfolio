import bpy,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from blender_render_mapping_previews import ensure_camera,look_at,assign_action
s=bpy.context.scene
src=bpy.data.objects['Animalia_Source_Rig'];target=bpy.data.objects['Animalia_Fitted_Cat_Rig']
tc=bpy.data.collections['01_TARGET_CAT'];sc=bpy.data.collections['02_ANIMALIA_REFERENCE']
tc.hide_render=True;sc.hide_render=False;sc.hide_viewport=False
src.hide_render=False;src.hide_set(False)
for o in sc.objects:
 if o.type=='MESH':o.hide_render=o.name!='Cat_LOD0'
assign_action(src,bpy.data.actions['Animalia_Stand_To_Sitting_Fixed'])
c=ensure_camera();c.location=(0,-3,.35);look_at(c,(0,0,.32));c.data.ortho_scale=1.3
s.render.engine='BLENDER_WORKBENCH';s.render.resolution_x=900;s.render.resolution_y=720
for f in (1,51,101):
 s.frame_set(f);s.render.filepath=str(Path(sys.argv[sys.argv.index('--')+1])/f'source_{f:04}.png');bpy.ops.render.render(write_still=True)
