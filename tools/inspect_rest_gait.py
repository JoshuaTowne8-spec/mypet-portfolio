import bpy,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from blender_render_mapping_previews import ensure_camera,ensure_floor,look_at
o=Path(sys.argv[sys.argv.index('--')+1]);o.mkdir(parents=True,exist_ok=True)
s=bpy.context.scene;r=bpy.data.objects['Animalia_Fitted_Cat_Rig'];m=bpy.data.objects['Target_Cat_Mesh']
c=ensure_camera();ensure_floor();c.data.ortho_scale=1.3;c.location=(0,-3,.35);look_at(c,(0,0,.32));s.render.engine='BLENDER_WORKBENCH';s.render.resolution_x=1000;s.render.resolution_y=800;s.render.image_settings.file_format='PNG';s.display.shading.show_cavity=True
r.data.pose_position='REST';s.frame_set(1);s.render.filepath=str(o/'rest.png');bpy.ops.render.render(write_still=True)
r.data.pose_position='POSE';s.frame_set(16);s.render.filepath=str(o/'walk16.png');bpy.ops.render.render(write_still=True)
