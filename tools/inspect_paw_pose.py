import bpy
r=bpy.data.objects['Animalia_Fitted_Cat_Rig']
for f in (1,16,35,60):
 bpy.context.scene.frame_set(f)
 print('PAWS',f,[(n,round((r.matrix_world@r.pose.bones[n].head).z,3)) for n in ('RigLFLegAnkle','RigRFLegAnkle','RigLBLegAnkle','RigRBLegAnkle','RigLFLegDigit11','RigRFLegDigit11','RigLBLegDigit11','RigRBLegDigit11') if n in r.pose.bones],flush=True)
