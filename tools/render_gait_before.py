import bpy,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from blender_render_mapping_previews import ensure_camera,ensure_floor,look_at,assign_action
out=Path(sys.argv[sys.argv.index('--')+1]);out.mkdir(parents=True,exist_ok=True)
s=bpy.context.scene;r=bpy.data.objects['Animalia_Fitted_Cat_Rig']
assign_action(r,bpy.data.actions['Fitted_Walk']);r.show_in_front=False
c=ensure_camera();ensure_floor();c.data.ortho_scale=1.3
s.render.engine='BLENDER_WORKBENCH';s.display.shading.show_cavity=True
s.render.resolution_x=900;s.render.resolution_y=720;s.render.image_settings.file_format='PNG'
for name,loc in [('side',(0,-3,.35)),('threequarter',(2,-3,.60))]:
 c.location=loc;look_at(c,(0,0,.32))
 for f in (1,16,35,60):
  s.frame_set(f);s.render.filepath=str(out/f'old_{name}_{f:02}.png');bpy.ops.render.render(write_still=True)
