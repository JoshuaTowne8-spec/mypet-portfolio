"""Repair neck skin-weight discontinuities and bound extreme head turns."""
import bpy,sys,json,numpy as np,math,bmesh
from pathlib import Path
from mathutils import Quaternion
from mathutils.kdtree import KDTree
sys.path.insert(0,str(Path(__file__).parent))
from blender_render_mapping_previews import assign_action,ensure_camera,ensure_floor,look_at
from blender_bake_axis_corrected_actions import set_linear_interpolation

root=Path(sys.argv[sys.argv.index('--')+1]).resolve()
kind=sys.argv[sys.argv.index('--')+2]
assert kind in ('idle','observe')
out=root/'artifacts'/'retarget'/f'{kind}_neck_repair_review';out.mkdir(parents=True,exist_ok=True)
scene=bpy.context.scene;rig=bpy.data.objects['Animalia_Fitted_Cat_Rig'];mesh=bpy.data.objects['Target_Cat_Mesh']
source_name={'idle':'Target_Animalia_Stand_Idle_Review','observe':'Target_Animalia_LookAround_Review'}[kind]
source=bpy.data.actions[source_name];action=source.copy();action.name=source_name+'_SkinSafe';action.use_fake_user=True
assign_action(rig,action)
first,last=map(int,action.frame_range)
neck=['RigNeck1','RigNeck2','RigNeck3','RigNeck4','RigHead']
limited_frames=0
minimum_factor=1.0
for f in range(first,last+1):
 scene.frame_set(f)
 total_angle=sum(rig.pose.bones[name].rotation_quaternion.angle for name in neck)
 factor=min(1.0,math.radians(65)/max(total_angle,1e-8))
 if factor<1.0:limited_frames+=1
 minimum_factor=min(minimum_factor,factor)
 for name in neck:
  bone=rig.pose.bones[name]
  bone.rotation_quaternion=Quaternion((1,0,0,0)).slerp(bone.rotation_quaternion,factor)
  bone.keyframe_insert(data_path='rotation_quaternion',frame=f,group=name)
set_linear_interpolation(action)

# Local mesh coordinates are transformed to the same world-space region used
# for the stretch diagnostic. Feather the boundary to avoid a new hard seam.
n=len(mesh.data.vertices);xyz=np.empty(n*3,dtype=np.float32);mesh.data.vertices.foreach_get('co',xyz)
T=np.array(mesh.matrix_world);p=xyz.reshape(-1,3)@T[:3,:3].T+T[:3,3]
x,z=p[:,0],p[:,2]
region=(x>.17)&(x<.43)&(z>.31)&(z<.63)
fade=np.minimum.reduce(((x-.17)/.045,(.43-x)/.045,(z-.31)/.045,(.63-z)/.045))
fade=np.clip(fade,0,1).astype(np.float32)
fade*=region
all_edges=np.empty(len(mesh.data.edges)*2,dtype=np.int32)
mesh.data.edges.foreach_get('vertices',all_edges);all_edges=all_edges.reshape(-1,2)
selected=all_edges[region[all_edges[:,0]]&region[all_edges[:,1]]]
ids=np.flatnonzero(region)
# The generated body has many open edges. Topological neighbor averaging cannot
# communicate across those seams, so join close, similarly facing boundary
# vertices in the smoothing graph without changing any triangles.
bm=bmesh.new();bm.from_mesh(mesh.data);bm.verts.ensure_lookup_table();bm.verts.index_update()
boundary=set()
for edge in bm.edges:
 if not edge.is_manifold:
  for vert in edge.verts:
   if region[vert.index]:boundary.add(vert.index)
bm.free()
normal_raw=np.empty(n*3,dtype=np.float32);mesh.data.vertices.foreach_get('normal',normal_raw)
normals=normal_raw.reshape(-1,3)
tree=KDTree(len(ids))
for vi in ids:tree.insert(tuple(map(float,p[vi])),int(vi))
tree.balance()
spatial=set()
for vi in boundary:
 for co,other,distance in tree.find_n(tuple(map(float,p[vi])),12):
  if other==vi or distance>.0025:continue
  if np.dot(normals[vi],normals[other])<.75:continue
  spatial.add((min(vi,other),max(vi,other)))
spatial_edges=np.array(sorted(spatial),dtype=np.int32).reshape(-1,2)
selected=np.vstack((selected,spatial_edges))
u,v=selected[:,0],selected[:,1]
degree=np.bincount(np.concatenate((u,v)),minlength=n).astype(np.float32)
degree=np.maximum(degree,1)
candidate_groups=['RigSpine1','RigSpine2','RigSpine3','RigChest','RigNeck1','RigNeck2','RigNeck3','RigNeck4','RigHead','RigLFLeg1','RigRFLeg1']
groups=[name for name in candidate_groups if mesh.vertex_groups.get(name) is not None]
group_objects=[mesh.vertex_groups[name] for name in groups]
group_index={g.index:i for i,g in enumerate(group_objects)}
weights=np.zeros((len(groups),n),dtype=np.float32)
for vi in ids:
 for item in mesh.data.vertices[int(vi)].groups:
  j=group_index.get(item.group)
  if j is not None:weights[j,vi]=item.weight
original_sum=weights[:,ids].sum(axis=0)

for iteration in range(15):
 next_weights=weights.copy()
 for j in range(len(groups)):
  w=weights[j]
  neighbor=np.bincount(u,weights=w[v],minlength=n)+np.bincount(v,weights=w[u],minlength=n)
  average=neighbor/degree
  next_weights[j,ids]=w[ids]+.6*fade[ids]*(average[ids]-w[ids])
 weights=next_weights
total=weights[:,ids].sum(axis=0)
weights[:,ids]*=(original_sum/np.maximum(total,1e-8))[None,:]

# Batch quantized assignments: Python per-vertex calls would be prohibitive on
# this million-vertex mesh. 0.005 resolution is below visible skin variation.
changed=0
for j,g in enumerate(group_objects):
 q=np.rint(weights[j,ids]*200).astype(np.int16)
 old=np.empty(len(ids),dtype=np.float32)
 for k,vi in enumerate(ids):
  try:old[k]=g.weight(int(vi))
  except RuntimeError:old[k]=0
 modified=np.abs(q/200-old)>.0025
 changed+=int(np.count_nonzero(modified))
 for value in np.unique(q[modified]):
  batch=ids[modified&(q==value)].astype(np.int32).tolist()
  if batch:g.add(batch,float(value)/200,'REPLACE')

def stretch_report(frame):
 scene.frame_set(frame)
 ev=mesh.evaluated_get(bpy.context.evaluated_depsgraph_get());temp=ev.to_mesh();temp.vertices.foreach_get('co',xyz)
 posed=xyz.reshape(-1,3)@T[:3,:3].T+T[:3,3];ev.to_mesh_clear()
 edge_base=np.linalg.norm(p[u]-p[v],axis=1)
 keep=edge_base>.0003
 ratio=np.linalg.norm(posed[u[keep]]-posed[v[keep]],axis=1)/edge_base[keep]
 return {'p99':float(np.percentile(ratio,99)),'p999':float(np.percentile(ratio,99.9)),'max':float(ratio.max()),'tested_edges':int(len(ratio))}
focus={'idle':391,'observe':301}[kind]
stats=stretch_report(focus)
scene.frame_set(first)
output=root/'artifacts'/'retarget'/f'Target_Cat_Animalia_{kind.capitalize()}_Neck_Repaired.blend'
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(output),compress=True)
camera=ensure_camera();ensure_floor();camera.data.ortho_scale=1.3
scene.render.engine='BLENDER_WORKBENCH';scene.display.shading.show_cavity=True
scene.render.resolution_x=900;scene.render.resolution_y=720
scene.render.image_settings.file_format='PNG'
for view,loc in [('front',(3,0,.35)),('side',(0,-3,.35))]:
 camera.location=loc;look_at(camera,(0,0,.32))
 for frame in sorted(set((first,focus,last))):
  scene.frame_set(frame);scene.render.filepath=str(out/f'{view}_{frame:04}.png');bpy.ops.render.render(write_still=True)
report={'output':str(output),'action':action.name,'focus_frame':focus,
        'neck_combined_angle_limit_degrees':65,'limited_frames':limited_frames,
        'minimum_rotation_factor':round(minimum_factor,4),
        'smoothed_region_vertices':int(len(ids)),
        'open_boundary_vertices':len(boundary),'spatial_bridge_edges':len(spatial_edges),
        'changed_vertex_group_assignments':changed,'stretch_after':stats}
(out/'report.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print('SKIN_REPAIR',json.dumps(report),flush=True)
