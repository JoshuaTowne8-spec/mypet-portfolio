import bpy,json
from pathlib import Path
p=Path(r'C:\Users\thejo\Desktop\studio\mypet\assets\animation-libraries\Animalia-Cat')
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
bpy.ops.import_scene.fbx(filepath=str(p/'source-rig/Cat.FBX'))
a=next(o for o in bpy.context.scene.objects if o.type=='ARMATURE')
before=set(bpy.context.scene.objects)
bpy.ops.import_scene.fbx(filepath=str(p/'animations-inplace/Loco_Walk-IP.FBX'))
b=next(o for o in set(bpy.context.scene.objects)-before if o.type=='ARMATURE')
bpy.context.scene.frame_set(1);bpy.context.view_layer.update()
for name in ['RigRoot','RigPelvis','RigChest','RigLFLeg1','RigLFLeg2','RigLFLeg3']:
 print(name,'MODEL_REST',list(a.data.bones[name].head_local),'ANIM_REST',list(b.data.bones[name].head_local),'ANIM_POSE',list(b.pose.bones[name].head),flush=True)
print('FPS',bpy.context.scene.render.fps)
