import bpy, json, sys
from pathlib import Path
root=Path(sys.argv[sys.argv.index('--')+1])
names=['Lying_00','Sleeping_V1_01','Loco_Walk','Loco_Run','Jump_Stand','Stand_03_LookAround','Trans_WalkStart','Trans_WalkEnd','Trans_Stand_To_Sitting','Sitting_00','Trans_Sitting_To_Lying','Trans_Lying_to_Sleeping_V2','Sleeping_V2_01','Action_Scratching']
result={}
for name in names:
 p=root/'My project'/'Assets'/'Animalia'/'Cat'/'Animations'/'InPlace'/f'{name}-IP.FBX'
 before=set(bpy.data.objects)
 bpy.ops.import_scene.fbx(filepath=str(p))
 new=set(bpy.data.objects)-before
 rig=next(o for o in new if o.type=='ARMATURE')
 result[name]=list(map(int,rig.animation_data.action.frame_range))
 for obj in new:bpy.data.objects.remove(obj,do_unlink=True)
print('RANGES',json.dumps(result),flush=True)
