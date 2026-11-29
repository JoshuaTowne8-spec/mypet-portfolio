import bpy, numpy as np, hashlib, json
from pathlib import Path
p=Path(__file__).resolve().parents[1]/'artifacts/retarget'
def signature(file):
 bpy.ops.wm.open_mainfile(filepath=str(file))
 m=bpy.data.objects['Target_Cat_Mesh'];r=bpy.data.objects['Animalia_Fitted_Cat_Rig']
 coords=np.empty(len(m.data.vertices)*3,dtype=np.float32);m.data.vertices.foreach_get('co',coords)
 return {'mesh_hash':hashlib.sha256(coords.tobytes()).hexdigest(),
 'bones':[(b.name,b.parent.name if b.parent else None,list(sum((list(row) for row in b.matrix_local),[]))) for b in r.data.bones],
 'actions':[(a.name,list(a.frame_range)) for a in bpy.data.actions]}
a=signature(p/'Target_Cat_Animalia_Rig.blend');b=signature(p/'Target_Cat_Animalia_Chest_Fixed.blend')
assert a==b, 'Mesh/rig/action metadata changed'
(p/'chest_fix_review/validation.json').write_text(json.dumps({'unchanged_mesh_rig_action_metadata':a==b,'mesh_hash':a['mesh_hash']},indent=2))
print('VALIDATED',flush=True)
