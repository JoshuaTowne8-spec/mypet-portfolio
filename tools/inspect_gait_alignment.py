import bpy
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).parent))
from blender_render_mapping_previews import assign_action
src=bpy.data.objects['Animalia_Source_Rig']; dst=bpy.data.objects['Animalia_Fitted_Cat_Rig']
for r in (src,dst):
 print('RIG',r.name,'neckbones',[(b.name,tuple(round(c,3) for c in r.matrix_world@b.head_local)) for b in r.data.bones if b.name.startswith(('RigNeck','RigHead','RigChest','RigSpine3'))],flush=True)
assign_action(src,bpy.data.actions['Animalia_Loco_Walk_IP']);assign_action(dst,bpy.data.actions['Fitted_Walk'])
for f in (1,16,35,60):
 bpy.context.scene.frame_set(f)
 for r in (src,dst):
  print('FRAME',f,r.name,[(name,tuple(round(c,3) for c in (r.matrix_world@r.pose.bones[name].head))) for name in ('RigChest','RigNeck1','RigNeck2','RigNeck3','RigNeck4','RigHead') if name in r.pose.bones],flush=True)
