import bpy, numpy as np
from mathutils import Matrix, Vector, Quaternion
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).parent))
from blender_render_mapping_previews import assign_action

s=bpy.context.scene;r=bpy.data.objects['Animalia_Fitted_Cat_Rig'];m=bpy.data.objects['Target_Cat_Mesh']
a=bpy.data.actions['Fitted_Walk_Reworked'].copy();a.name='Ankle_Probe';assign_action(r,a)
names=('RigLFLegAnkle','RigRFLegAnkle','RigLBLegAnkle','RigRBLegAnkle')
for f in range(1,72):
 s.frame_set(f)
 for name in names:
  pb=r.pose.bones[name];pb.rotation_mode='QUATERNION';pb.rotation_quaternion=Quaternion((1,0,0,0));pb.keyframe_insert(data_path='rotation_quaternion',frame=f,group=name)

xyz=np.empty(len(m.data.vertices)*3,dtype=np.float32);m.data.vertices.foreach_get('co',xyz)
mat=np.array(m.matrix_world);rest=xyz.reshape(-1,3)@mat[:3,:3].T+mat[:3,3]
ids=np.where((rest[:,0]>.19)&(rest[:,1]>.012)&(rest[:,2]<.10))[0]

def height():
 ev=m.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh();ev.vertices.foreach_get('co',xyz)
 p=xyz.reshape(-1,3)@mat[:3,:3].T+mat[:3,3]
 return float(np.percentile(p[ids,2],1))

s.frame_set(16);pb=r.pose.bones['RigLFLeg1'];bpy.context.view_layer.update()
original=pb.rotation_quaternion.copy()
def ankle():
 h=r.matrix_world@r.pose.bones['RigLFLegAnkle'].head
 return tuple(round(x,4) for x in h)
print('leg3_before',height(),'ankle',ankle(),'angle',original.angle,flush=True)
for axis in (Vector((1,0,0)),Vector((0,1,0)),Vector((0,0,1))):
 for angle in (-.25,.25):
  pb.rotation_quaternion=original@Quaternion(axis,angle)
  bpy.context.view_layer.update()
  print('leg3_probe',list(axis),angle,height(),ankle(),flush=True)
pb.rotation_quaternion=original
bpy.context.view_layer.update()
