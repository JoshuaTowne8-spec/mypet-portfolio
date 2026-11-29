"""Preview a changed fore/hind stride without changing the accepted torso gait."""
import bpy, json, numpy as np, sys
from pathlib import Path
from mathutils import Quaternion,Vector
sys.path.insert(0,str(Path(__file__).parent))
from blender_render_mapping_previews import assign_action,ensure_camera,ensure_floor,look_at
from blender_bake_axis_corrected_actions import set_linear_interpolation

root=Path(sys.argv[sys.argv.index('--')+1]).resolve();out=root/'artifacts'/'retarget'/'stride_experiment';out.mkdir(parents=True,exist_ok=True)
s=bpy.context.scene;r=bpy.data.objects['Animalia_Fitted_Cat_Rig'];m=bpy.data.objects['Target_Cat_Mesh']
walk=bpy.data.actions['Fitted_Walk_Reworked'];stand=bpy.data.actions['Fitted_Stand_Reworked']
names=[f'Rig{side}{part}Leg{i}' for part in ('F','B') for side in ('L','R') for i in (1,2,3)]
ankles=[f'Rig{side}{part}LegAnkle' for part in ('F','B') for side in ('L','R')]
assign_action(r,stand);s.frame_set(1);neutral={name:r.pose.bones[name].rotation_quaternion.copy() for name in names}
assign_action(r,walk);original=[]
for f in range(1,72):
 s.frame_set(f);original.append({name:r.pose.bones[name].rotation_quaternion.copy() for name in names})
a=walk.copy();a.name='Fitted_Walk_Stride_Test';assign_action(r,a)
for f in range(1,72):
 s.frame_set(f)
 for name in names:
  factor=.55 if 'FLeg' in name else 1.28
  delta=neutral[name].rotation_difference(original[f-1][name])
  axis,angle=delta.to_axis_angle()
  q=(neutral[name]@Quaternion(axis,angle*factor)).normalized()
  b=r.pose.bones[name];b.rotation_quaternion=q;b.keyframe_insert(data_path='rotation_quaternion',frame=f,group=name)
 for name in ankles:
  b=r.pose.bones[name];b.rotation_mode='QUATERNION';b.rotation_quaternion=Quaternion((1,0,0,0));b.keyframe_insert(data_path='rotation_quaternion',frame=f,group=name)
set_linear_interpolation(a)
# Keep the front paws on their own sides of the chest. A small shoulder-axis
# adjustment moves the whole limb, keeping the ankle attached to the foreleg.
side_base={}
side_adjust={side:[] for side in ('L','R')}
for f in range(1,72):
 s.frame_set(f)
 for side in ('L','R'):
  bone=r.pose.bones[f'Rig{side}FLeg1'];toe=r.pose.bones[f'Rig{side}FLegAnkle']
  q=bone.rotation_quaternion.copy();side_base[(f,side)]=q
  value=(r.matrix_world@toe.head).y
  low,high=(.022,.067) if side=='L' else (-.067,-.022)
  desired=max(low,min(high,value))
  bone.rotation_quaternion=q@Quaternion(Vector((1,0,0)),.05)
  bpy.context.view_layer.update()
  slope=((r.matrix_world@toe.head).y-value)/.05
  bone.rotation_quaternion=q;bpy.context.view_layer.update()
  angle=max(-.28,min(.28,(desired-value)/slope)) if abs(slope)>.03 else 0
  side_adjust[side].append(angle)
for f in range(1,72):
 s.frame_set(f)
 for side in ('L','R'):
  values=side_adjust[side];i=f-1
  angle=sum(values[(i+j)%71]*w for j,w in [(-2,1),(-1,2),(0,3),(1,2),(2,1)])/9
  bone=r.pose.bones[f'Rig{side}FLeg1']
  bone.rotation_quaternion=side_base[(f,side)]@Quaternion(Vector((1,0,0)),angle)
  bone.keyframe_insert(data_path='rotation_quaternion',frame=f,group=bone.name)
set_linear_interpolation(a)
coords=np.empty(len(m.data.vertices)*3,dtype=np.float32);m.data.vertices.foreach_get('co',coords)
mat=np.array(m.matrix_world);rest=coords.reshape(-1,3)@mat[:3,:3].T+mat[:3,3]
masks={}
for part,xmask in [('front',rest[:,0]>.19),('back',rest[:,0]<-.14)]:
 for side,ymask in [('L',rest[:,1]>.012),('R',rest[:,1]<-.008)]:
  masks[part+side]=np.where(xmask&ymask&(rest[:,2]<.10))[0]
report={k:[] for k in masks}
for f in range(1,72):
 s.frame_set(f);ev=m.evaluated_get(bpy.context.evaluated_depsgraph_get());temp=ev.to_mesh();temp.vertices.foreach_get('co',coords)
 p=coords.reshape(-1,3)@mat[:3,:3].T+mat[:3,3];ev.to_mesh_clear()
 for key,ids in masks.items():
  name=('Rig'+key[-1]+('F' if key.startswith('front') else 'B')+'LegAnkle')
  h=(r.matrix_world@r.pose.bones[name].head)
  report[key].append({'p1_z':float(np.percentile(p[ids,2],1)),'ankle_head':[float(h.x),float(h.y),float(h.z)]})
(out/'report.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print('SUMMARY',json.dumps({k:{'x_range':(min(v['ankle_head'][0] for v in rows),max(v['ankle_head'][0] for v in rows)),
 'y_range':(min(v['ankle_head'][1] for v in rows),max(v['ankle_head'][1] for v in rows)),
 'min_paw':min(v['p1_z'] for v in rows)} for k,rows in report.items()}),flush=True)
for key,rows in report.items():
 f=min(range(71),key=lambda i:rows[i]['p1_z'])+1;s.frame_set(f)
 part='F' if key.startswith('front') else 'B';side=key[-1]
 print('WORST',key,f,rows[f-1],flush=True)
 for bn in (f'Rig{side}{part}Leg2',f'Rig{side}{part}Leg3'):
  bone=r.pose.bones[bn];original=bone.rotation_quaternion.copy()
  for axis in (Vector((0,1,0)),Vector((0,0,1))):
   for ang in (-.2,.2):
    bone.rotation_quaternion=original@Quaternion(axis,ang);bpy.context.view_layer.update()
    ev=m.evaluated_get(bpy.context.evaluated_depsgraph_get());temp=ev.to_mesh();temp.vertices.foreach_get('co',coords)
    p=coords.reshape(-1,3)@mat[:3,:3].T+mat[:3,3];ev.to_mesh_clear()
    head=r.matrix_world@r.pose.bones[f'Rig{side}{part}LegAnkle'].head
    print('PROBE',bn,list(axis),ang,round(float(np.percentile(p[masks[key],2],1)),4),[round(x,4) for x in head],flush=True)
  bone.rotation_quaternion=original;bpy.context.view_layer.update()
c=ensure_camera();ensure_floor();c.data.ortho_scale=1.3
s.render.engine='BLENDER_WORKBENCH';s.display.shading.show_cavity=True;s.render.resolution_x=900;s.render.resolution_y=720;s.render.image_settings.file_format='PNG'
for view,loc in [('side',(0,-3,.35)),('front',(3,0,.35))]:
 c.location=loc;look_at(c,(0,0,.32))
 for f in (1,10,16,35,44,60):
  s.frame_set(f);s.render.filepath=str(out/f'{view}_{f:02}.png');bpy.ops.render.render(write_still=True)
