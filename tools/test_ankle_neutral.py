import bpy,sys,numpy as np
from pathlib import Path
from mathutils import Quaternion
sys.path.insert(0,str(Path(__file__).parent))
from blender_render_mapping_previews import ensure_camera,ensure_floor,look_at,assign_action
out=Path(sys.argv[sys.argv.index('--')+1]);out.mkdir(parents=True,exist_ok=True)
r=bpy.data.objects['Animalia_Fitted_Cat_Rig'];s=bpy.context.scene
a=bpy.data.actions['Fitted_Walk_Reworked'].copy();a.name='Fitted_Walk_Ankle_Neutral_Test';a.use_fake_user=True;assign_action(r,a)
for f in range(1,72):
 s.frame_set(f)
 for n in ('RigLFLegAnkle','RigRFLegAnkle','RigLBLegAnkle','RigRBLegAnkle'):
  b=r.pose.bones[n];b.rotation_mode='QUATERNION';b.rotation_quaternion=Quaternion((1,0,0,0));b.keyframe_insert(data_path='rotation_quaternion',frame=f,group=n)
m=bpy.data.objects['Target_Cat_Mesh'];nverts=len(m.data.vertices);xyz=np.empty(nverts*3,dtype=np.float32);m.data.vertices.foreach_get('co',xyz)
mat=np.array(m.matrix_world);rest=xyz.reshape(-1,3)@mat[:3,:3].T+mat[:3,3]
masks={}
for part,xmask in [('front',rest[:,0]>.19),('back',rest[:,0]<-.14)]:
 for side,ymask in [('L',rest[:,1]>.012),('R',rest[:,1]<-.008)]:
  masks[part+side]=np.where(xmask&ymask&(rest[:,2]<.10))[0]
for f in range(1,72):
 s.frame_set(f);ev=m.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh();ev.vertices.foreach_get('co',xyz)
 p=xyz.reshape(-1,3)@mat[:3,:3].T+mat[:3,3]
 if f in (1,16,35,60): print('PAW',f,{k:round(float(np.percentile(p[v,2],1)),4) for k,v in masks.items()},flush=True)
c=ensure_camera();ensure_floor();c.data.ortho_scale=1.3
s.render.engine='BLENDER_WORKBENCH';s.display.shading.show_cavity=True;s.render.resolution_x=900;s.render.resolution_y=720;s.render.image_settings.file_format='PNG'
for f in (1,16,35,60):
 s.frame_set(f);c.location=(0,-3,.35);look_at(c,(0,0,.32));s.render.filepath=str(out/f'neutral_side_{f:02}.png');bpy.ops.render.render(write_still=True)
