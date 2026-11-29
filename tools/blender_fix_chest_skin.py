"""Localized foreleg/chest skin correction; preserve rig, mesh and actions."""
import bpy
import sys
import json
import numpy as np
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from blender_render_mapping_previews import ensure_camera, ensure_floor, look_at

out = Path(sys.argv[sys.argv.index('--') + 1])
out.mkdir(parents=True, exist_ok=True)
scene = bpy.context.scene
mesh = bpy.data.objects['Target_Cat_Mesh']
rig = bpy.data.objects['Animalia_Fitted_Cat_Rig']
scene.frame_set(1)
bpy.context.view_layer.update()
print('JOINTS', [(b.name, tuple(rig.matrix_world @ b.head_local)) for b in rig.data.bones if b.name.startswith(('RigLFLeg','RigRFLeg','RigChest'))], flush=True)
cam = ensure_camera()
cam.data.ortho_scale = 1.25
ensure_floor()
scene.render.engine = 'BLENDER_WORKBENCH'
scene.display.shading.light = 'STUDIO'
scene.display.shading.color_type = 'MATERIAL'
scene.display.shading.show_cavity = True
scene.render.resolution_x = 1000
scene.render.resolution_y = 800
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = 'PNG'

def previews(label):
    for name, loc in [('side', (0,-3,.36)), ('threequarter', (2,-3,.65))]:
        cam.location = loc
        look_at(cam, (.08,0,.33))
        for frame in (18,35,60):
            scene.frame_set(frame)
            scene.render.filepath = str(out / f'{label}_{name}_{frame}.png')
            bpy.ops.render.render(write_still=True)

previews('before')
if '--inspect' in sys.argv:
    sys.exit(0)

def smooth(a,b,x):
    t = max(0., min(1., (x-a)/(b-a)))
    return t*t*(3-2*t)

# Work in the undeformed mesh's world space, not the current animated pose.
groups = {g.index:g for g in mesh.vertex_groups}
legs = {i for i,g in groups.items() if g.name.startswith(('RigLFLeg','RigRFLeg'))}
chest = mesh.vertex_groups['RigChest']
changes = []
# Smooth all skin channels together on actual mesh adjacency. This keeps
# anatomical boundaries defined by the existing skin instead of a hard split.
n = len(mesh.data.vertices)
edge = np.empty(len(mesh.data.edges)*2, dtype=np.int32)
mesh.data.edges.foreach_get('vertices', edge)
edge = edge.reshape(-1,2)
coords = np.empty(n*3,dtype=np.float32)
mesh.data.vertices.foreach_get('co', coords)
coords = coords.reshape(-1,3)
matrix = np.array(mesh.matrix_world)
world = coords @ matrix[:3,:3].T + matrix[:3,3]
def ss(a,b,x):
    t=np.clip((x-a)/(b-a),0,1)
    return t*t*(3-2*t)
region = ss(.10,.20,world[:,0])*(1-ss(.43,.52,world[:,0]))*ss(.08,.16,world[:,2])*(1-ss(.38,.48,world[:,2]))
inside = np.where(region>1e-6)[0]
used_edges = edge[(region[edge[:,0]]>0)|(region[edge[:,1]]>0)]
u,v=used_edges.T
degree=np.bincount(np.concatenate((u,v)),minlength=n)
degree=np.maximum(degree,1)
original=np.zeros((n,len(groups)),dtype=np.float32)
for vert in mesh.data.vertices:
    for g in vert.groups:
        original[vert.index,g.group]=g.weight
# Spatial diffusion also joins coincident UV/mesh seam vertices without
# welding the user's geometry or changing its UV layout.
lo=np.array([.06,-.24,.03]); step=.012
shape=np.array([43,41,42])
q=(world-lo)/step
cell=np.floor(q).astype(np.int32)
valid=np.all((cell>=0)&(cell<shape-1),axis=1)
ids=np.where(valid)[0]; c=cell[ids]
flat=np.ravel_multi_index(c.T,shape)
sums=np.zeros((int(np.prod(shape)),len(groups)+1),dtype=np.float64)
np.add.at(sums[:,:-1],flat,original[ids])
np.add.at(sums[:,-1],flat,1)
sums=sums.reshape((*shape,len(groups)+1))
for repeat in range(2):
    for axis in range(3):
        sums=(sums+np.roll(sums,1,axis=axis)+np.roll(sums,-1,axis=axis))/3
field=sums[...,:-1]/np.maximum(sums[...,-1:],1e-12)
filtered=original.copy()
frac=q[ids]-c
sample=np.zeros((len(ids),len(groups)))
for dx in range(2):
 for dy in range(2):
  for dz in range(2):
   offset=np.array([dx,dy,dz]); weight=np.prod(np.where(offset,frac,1-frac),axis=1)
   index=c+offset
   sample+=field[index[:,0],index[:,1],index[:,2]]*weight[:,None]
blend=.85*region[ids,None]
filtered[ids]=original[ids]*(1-blend)+sample*blend
filtered /= np.maximum(filtered.sum(axis=1,keepdims=True),1e-10)
for vi in inside:
    diff=float(np.max(np.abs(filtered[vi]-original[vi])))
    if diff>1e-6:
        weights={i:float(original[vi,i]) for i in groups}
        new={i:float(filtered[vi,i]) for i in groups}
        changes.append((int(vi),weights,new,diff))
print('SMOOTHED',len(changes),flush=True)


for index, weights, new, moved in changes:
    for i,w in new.items():
        if w>1e-8 or weights.get(i,0)>1e-8:
            groups[i].add([index],w,'REPLACE')
mesh.data.update()
max_sum_error = 0.
for index, weights, mask, moved in changes:
    total = sum(a.weight for a in mesh.data.vertices[index].groups)
    max_sum_error = max(max_sum_error, abs(total-sum(weights.values())))
assert max_sum_error < 1e-5
assert changes
report = {'changed_vertices':len(changes), 'total_vertices':len(mesh.data.vertices),
          'maximum_weight_sum_change':max_sum_error,
          'maximum_weight_transferred':max(c[3] for c in changes),
          'mean_weight_transferred':sum(c[3] for c in changes)/len(changes),
          'rig_bones':len(rig.data.bones), 'actions':[a.name for a in bpy.data.actions],
          'method':'Spatial skin-weight smoothing across mesh seams in foreleg/chest junction. All channels normalized. Mesh coordinates, rig and animations unchanged.'}
(out/'report.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print('WEIGHTS',json.dumps(report),flush=True)
previews('after')
scene.frame_set(1)
bpy.ops.object.select_all(action='DESELECT')
rig.hide_set(False)
rig.select_set(True)
bpy.context.view_layer.objects.active = rig
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(out.parent/'Target_Cat_Animalia_Chest_Fixed.blend'),compress=True)



