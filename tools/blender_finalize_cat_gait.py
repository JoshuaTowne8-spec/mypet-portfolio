"""Correct the accepted cat gait's leg stride, paw spread and ground contact."""
import bpy, json, numpy as np, sys
from pathlib import Path
from mathutils import Quaternion,Vector,Matrix
sys.path.insert(0,str(Path(__file__).parent))
from blender_render_mapping_previews import assign_action,ensure_camera,ensure_floor,look_at
from blender_bake_axis_corrected_actions import set_linear_interpolation

root=Path(sys.argv[sys.argv.index('--')+1]).resolve();out=root/'artifacts'/'retarget'/'gait_final_review';out.mkdir(parents=True,exist_ok=True)
output_blend=root/'artifacts'/'retarget'/'Target_Cat_Gait_Final_Foot_Fix.blend'
s=bpy.context.scene;r=bpy.data.objects['Animalia_Fitted_Cat_Rig'];m=bpy.data.objects['Target_Cat_Mesh']
walk=bpy.data.actions['Fitted_Walk_Reworked'];stand=bpy.data.actions['Fitted_Stand_Reworked']
names=[f'Rig{side}{part}Leg{i}' for part in ('F','B') for side in ('L','R') for i in (1,2,3)]
ankles=[f'Rig{side}{part}LegAnkle' for part in ('F','B') for side in ('L','R')]
assign_action(r,stand);s.frame_set(1);neutral={name:r.pose.bones[name].rotation_quaternion.copy() for name in names}
assign_action(r,walk);original=[]
for f in range(1,72):
 s.frame_set(f);original.append({name:r.pose.bones[name].rotation_quaternion.copy() for name in names})
a=walk.copy();a.name='Fitted_Walk_Corrected_Feet';a.use_fake_user=True;assign_action(r,a)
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
def surface():
 ev=m.evaluated_get(bpy.context.evaluated_depsgraph_get());temp=ev.to_mesh();temp.vertices.foreach_get('co',coords)
 p=coords.reshape(-1,3)@mat[:3,:3].T+mat[:3,3];ev.to_mesh_clear()
 return {key:float(np.percentile(p[ids,2],1)) for key,ids in masks.items()}

before=[]
for f in range(1,72):
 s.frame_set(f);before.append(surface())

# Bend the lower legs for paw clearance. This also trims excessive forward
# reach at the front and gives the rear paws a fuller backswing.
leg_base={};raw={key:[] for key in masks}
for f in range(1,72):
 s.frame_set(f)
 for key in masks:
  part='F' if key.startswith('front') else 'B';side=key[-1]
  bone=r.pose.bones[f'Rig{side}{part}Leg2'];q=bone.rotation_quaternion.copy();leg_base[(f,key)]=q
  base=before[f-1][key]
  if base>=.002:
   raw[key].append(0.0);continue
  bone.rotation_quaternion=q@Quaternion(Vector((0,0,1)),-.15)
  bpy.context.view_layer.update()
  changed=surface()[key]
  bone.rotation_quaternion=q;bpy.context.view_layer.update()
  gain=changed-base
  raw[key].append(max(-.30,-.15*(.002-base)/gain) if gain>.003 else 0.0)
for f in range(1,72):
 s.frame_set(f)
 for key in masks:
  values=raw[key];i=f-1
  angle=sum(values[(i+j)%71]*w for j,w in [(-2,1),(-1,2),(0,3),(1,2),(2,1)])/9
  part='F' if key.startswith('front') else 'B';side=key[-1]
  bone=r.pose.bones[f'Rig{side}{part}Leg2']
  bone.rotation_quaternion=leg_base[(f,key)]@Quaternion(Vector((0,0,1)),angle)
  bone.keyframe_insert(data_path='rotation_quaternion',frame=f,group=bone.name)
set_linear_interpolation(a)
after_leg=[]
for f in range(1,72):
 s.frame_set(f);after_leg.append(surface())

# Finish front swing clearance at the wrist, avoiding a large detached paw
# translation. The correction rotates the entire distal foreleg with the foot.
front_keys=('frontL','frontR')
wrist_base={};wrist_raw={key:[] for key in front_keys}
for f in range(1,72):
 s.frame_set(f)
 for key in front_keys:
  bone=r.pose.bones[f'Rig{key[-1]}FLeg3'];q=bone.rotation_quaternion.copy();wrist_base[(f,key)]=q
  base=after_leg[f-1][key]
  if base>=.002:
   wrist_raw[key].append(0.0);continue
  bone.rotation_quaternion=q@Quaternion(Vector((0,0,1)),.15)
  bpy.context.view_layer.update()
  gain=surface()[key]-base
  bone.rotation_quaternion=q;bpy.context.view_layer.update()
  wrist_raw[key].append(min(.30,.15*(.002-base)/gain) if gain>.002 else 0.0)
for f in range(1,72):
 s.frame_set(f)
 for key in front_keys:
  values=wrist_raw[key];i=f-1
  angle=sum(values[(i+j)%71]*w for j,w in [(-2,1),(-1,2),(0,3),(1,2),(2,1)])/9
  bone=r.pose.bones[f'Rig{key[-1]}FLeg3']
  bone.rotation_quaternion=wrist_base[(f,key)]@Quaternion(Vector((0,0,1)),angle)
  bone.keyframe_insert(data_path='rotation_quaternion',frame=f,group=bone.name)
set_linear_interpolation(a)
after_wrist=[]
for f in range(1,72):
 s.frame_set(f);after_wrist.append(surface())

# A few millimetres of remaining contact error can be resolved at the ankle.
# Key a zero location on every frame first, so later inserts cannot accumulate
# the previous frame's translation through interpolation.
for f in range(1,72):
 s.frame_set(f)
 for name in ankles:
  bone=r.pose.bones[name];bone.location=(0,0,0)
  bone.keyframe_insert(data_path='location',frame=f,group=name)
set_linear_interpolation(a)
lift={}
for key in masks:
 raw_lift=[max(0,min(.010,(.003-v[key])/.84)) for v in after_wrist]
 lift[key]=[sum(raw_lift[(i+j)%71]*w for j,w in [(-1,1),(0,4),(1,1)])/6 for i in range(71)]
world_z=r.matrix_world.inverted().to_3x3()@Vector((0,0,1))
for f in range(1,72):
 s.frame_set(f)
 for key in masks:
  amount=lift[key][f-1]
  if amount==0:continue
  part='F' if key.startswith('front') else 'B';side=key[-1]
  bone=r.pose.bones[f'Rig{side}{part}LegAnkle']
  bone.matrix=Matrix.Translation(world_z*amount)@bone.matrix
  bone.keyframe_insert(data_path='location',frame=f,group=bone.name)
set_linear_interpolation(a)
after=[]
for f in range(1,72):
 s.frame_set(f);after.append(surface())

report={
 'source_blend':'Target_Cat_Gait_Reworked.blend','output_blend':str(output_blend),
 'walk_action':a.name,'frames':71,'front_stride_factor':.55,'rear_stride_factor':1.28,
 'paw_min_before_m':{k:min(v[k] for v in before) for k in masks},
 'paw_min_after_leg_m':{k:min(v[k] for v in after_leg) for k in masks},
 'paw_min_after_wrist_m':{k:min(v[k] for v in after_wrist) for k in masks},
 'paw_min_after_m':{k:min(v[k] for v in after) for k in masks},
 'max_contact_lift_m':{k:max(v) for k,v in lift.items()},
 'all_paw_heights_after_m':after,
}
(out/'report.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print('SUMMARY',json.dumps({k:report[k] for k in ('paw_min_before_m','paw_min_after_leg_m','paw_min_after_wrist_m','paw_min_after_m','max_contact_lift_m')}),flush=True)
s.frame_start=1;s.frame_end=71;s.frame_set(1)
r['gait_foot_fix']='Reduced front swing and lateral spread; increased rear swing; level ankles and contact clearance'
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(output_blend),compress=True)
c=ensure_camera();ensure_floor();c.data.ortho_scale=1.3
s.render.engine='BLENDER_WORKBENCH';s.display.shading.show_cavity=True;s.render.resolution_x=900;s.render.resolution_y=720;s.render.image_settings.file_format='PNG'
for view,loc in [('side',(0,-3,.35)),('front',(3,0,.35)),('threequarter',(2,-3,.60))]:
 c.location=loc;look_at(c,(0,0,.32))
 for f in (1,10,16,25,35,44,55,60,71):
  s.frame_set(f);s.render.filepath=str(out/f'{view}_{f:02}.png');bpy.ops.render.render(write_still=True)
