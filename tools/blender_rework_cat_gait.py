"""Recalibrate fitted neck chain and transfer gait relative to source standing pose."""
import bpy,sys,json
from pathlib import Path
from mathutils import Vector,Matrix
sys.path.insert(0,str(Path(__file__).parent))
from blender_render_mapping_previews import ensure_camera,ensure_floor,look_at,assign_action
from blender_bake_axis_corrected_actions import set_linear_interpolation
root=Path(sys.argv[sys.argv.index('--')+1]);root.mkdir(parents=True,exist_ok=True)
scene=bpy.context.scene
rig=bpy.data.objects['Animalia_Fitted_Cat_Rig'];src=bpy.data.objects['Animalia_Source_Rig']
mesh=bpy.data.objects['Target_Cat_Mesh'];rig.hide_set(False)
src.users_collection[0].hide_viewport=False
scene.frame_set(1)
neutral=bpy.data.actions['Animalia_Stand_00_IP']
assign_action(src,neutral)
scene.frame_set(1);bpy.context.view_layer.update()
neutral_rot={b.name:b.matrix_basis.to_quaternion().normalized() for b in src.pose.bones}
neutral_loc={b.name:b.matrix_basis.translation.copy() for b in src.pose.bones}

# Redistribute the compressed neck joints between the fitted chest and skull.
# Retain both endpoints and the original mesh coordinates.
rest_old={b.name:b.matrix_local.copy() for b in rig.data.bones}
neck=['RigNeck1','RigNeck2','RigNeck3','RigNeck4']
chest=rig.data.bones['RigChest'].head_local.copy()
head=rig.data.bones['RigHead'].head_local.copy()
bpy.ops.object.select_all(action='DESELECT');rig.select_set(True);bpy.context.view_layer.objects.active=rig
bpy.ops.object.mode_set(mode='EDIT')
for name,fraction in zip(neck,(.30,.48,.66,.84)):
    eb=rig.data.edit_bones[name]
    eb.head=chest.lerp(head,fraction)
for index,name in enumerate(neck):
    eb=rig.data.edit_bones[name]
    next_head=rig.data.edit_bones[neck[index+1]].head if index<3 else head
    eb.tail=next_head
bpy.ops.object.mode_set(mode='OBJECT')
rig.data.pose_position='POSE'

def bake(source_action,name):
    old=bpy.data.actions.get(name)
    if old:bpy.data.actions.remove(old)
    action=bpy.data.actions.new(name);action.use_fake_user=True
    assign_action(src,source_action);assign_action(rig,action)
    first,last=map(int,source_action.frame_range)
    prev={}
    corrections={}
    for b in rig.data.bones:
        src_b=src.data.bones[b.name]
        s=(src.matrix_world @ src_b.matrix_local).to_quaternion()
        t=(rig.matrix_world @ b.matrix_local).to_quaternion()
        corrections[b.name]=t.inverted() @ s
    for f in range(first,last+1):
        scene.frame_set(f)
        for pb in rig.pose.bones:
            sp=src.pose.bones[pb.name]
            q=sp.matrix_basis.to_quaternion().normalized()
            # Walking movement around source's actual stand, applied to target's
            # own neutral stance. Rest-axis conversion is needed after neck edits.
            if pb.name.startswith('RigNeck') or pb.name=='RigHead':
                delta=q @ neutral_rot[pb.name].inverted()
                c=corrections[pb.name]
                result=(c @ delta @ c.inverted()).normalized()
            elif pb.name.startswith(('RigLFLeg','RigRFLeg','RigLBLeg','RigRBLeg')):
                # Preserve timing while reducing excessive stride on the
                # shorter target limbs. Avoid scaling toe/claw controls.
                factor=.35 if any(x in pb.name for x in ('Leg1','Leg2','Leg3')) else 1.
                result=Matrix.Identity(3).to_quaternion().slerp(q,factor)
            else:
                result=q
            if pb.name in prev:result.make_compatible(prev[pb.name])
            prev[pb.name]=result.copy()
            pb.rotation_mode='QUATERNION'
            pb.rotation_quaternion=result
            pb.keyframe_insert(data_path='rotation_quaternion',frame=f,group=pb.name)
            if pb.name in ('RigRoot','RigPelvis'):
                pb.location=sp.matrix_basis.translation
                pb.keyframe_insert(data_path='location',frame=f,group=pb.name)
    set_linear_interpolation(action)
    return action

# Disable mesh deformation during baking for speed.
mod=next(x for x in mesh.modifiers if x.type=='ARMATURE')
mod.show_viewport=False
walk=bake(bpy.data.actions['Animalia_Loco_Walk_IP'],'Fitted_Walk_Reworked')
stand=bake(neutral,'Fitted_Stand_Reworked')
mod.show_viewport=True
assign_action(rig,walk)
# Keep the lowest paw near the ground throughout the in-place cycle.
ankles=('RigLFLegAnkle','RigRFLegAnkle','RigLBLegAnkle','RigRBLegAnkle')
heights=[]
for f in range(1,72):
    scene.frame_set(f);bpy.context.view_layer.update()
    heights.append(min((rig.matrix_world@rig.pose.bones[n].head).z for n in ankles))
offsets=[max(-.045,min(.045,.032-h)) for h in heights]
smoothed=[sum(offsets[(i+j)%71] for j in (-2,-1,0,1,2))/5 for i in range(71)]
for f,offset in enumerate(smoothed,1):
    scene.frame_set(f)
    pb=rig.pose.bones['RigPelvis']
    pb.location.z+=offset
    pb.keyframe_insert(data_path='location',frame=f,group=pb.name)
set_linear_interpolation(walk)
# Measure the actual paw surface, since ankle joints sit above the toes.
import numpy as np
coords=np.empty(len(mesh.data.vertices)*3,dtype=np.float32)
mesh.data.vertices.foreach_get('co',coords)
local_to_world=np.array(mesh.matrix_world)
rest_world=coords.reshape(-1,3)@local_to_world[:3,:3].T+local_to_world[:3,3]
paw_indices=np.where((rest_world[:,2]<.085)&((rest_world[:,0]>.20)|(rest_world[:,0]<-.16)))[0]
assert len(paw_indices)>1000
surface_heights=[]
for f in range(1,72):
    scene.frame_set(f)
    obj=mesh.evaluated_get(bpy.context.evaluated_depsgraph_get())
    evaluated=obj.to_mesh()
    evaluated.vertices.foreach_get('co',coords)
    obj.to_mesh_clear()
    points=coords.reshape(-1,3)[paw_indices]
    z=points@local_to_world[2,:3]+local_to_world[2,3]
    surface_heights.append(float(np.percentile(z,.2)))
surface_offsets=[max(-.035,min(.035,.002-h)) for h in surface_heights]
smooth_surface=[sum(surface_offsets[(i+j)%71] for j in (-2,-1,0,1,2))/5 for i in range(71)]
for f,offset in enumerate(smooth_surface,1):
    scene.frame_set(f)
    pb=rig.pose.bones['RigPelvis']
    pb.location.z+=offset
    pb.keyframe_insert(data_path='location',frame=f,group=pb.name)
set_linear_interpolation(walk)
from mathutils import Quaternion
# Nudge each lower foreleg when its toes dip below the ground. This is a
# local contact correction; torso height alone cannot fix a single paw.
forelegs=('RigLFLeg','RigRFLeg')
toe_before={}
toe_after={}
for f in range(1,72):
    scene.frame_set(f)
    for prefix in forelegs:
        bone=rig.pose.bones[prefix+'3']
        toe=rig.pose.bones[prefix+'Digit11']
        original=bone.rotation_quaternion.copy()
        base=(rig.matrix_world@toe.head).z
        toe_before.setdefault(prefix,[]).append(base)
        if base>=.014:
            toe_after.setdefault(prefix,[]).append(base)
            continue
        derivatives=[]
        for axis in (Vector((1,0,0)),Vector((0,1,0)),Vector((0,0,1))):
            bone.rotation_quaternion=original@Quaternion(axis,.025)
            bpy.context.view_layer.update()
            derivatives.append(((rig.matrix_world@toe.head).z-base)/.025)
        bone.rotation_quaternion=original
        axis_index=max(range(3),key=lambda i:abs(derivatives[i]))
        slope=derivatives[axis_index]
        if abs(slope)>.01:
            angle=max(-.30,min(.30,(.014-base)/slope))
            axis=(Vector((1,0,0)),Vector((0,1,0)),Vector((0,0,1)))[axis_index]
            bone.rotation_quaternion=original@Quaternion(axis,angle)
            bone.keyframe_insert(data_path='rotation_quaternion',frame=f,group=bone.name)
            bpy.context.view_layer.update()
        toe_after.setdefault(prefix,[]).append((rig.matrix_world@toe.head).z)
set_linear_interpolation(walk)
src.users_collection[0].hide_viewport=True
scene.frame_start=1;scene.frame_end=71;scene.frame_set(1)
rig['retarget_method']='source stand neutral; per-bone rest-axis correction; calibrated neck chain'
bpy.context.preferences.filepaths.save_version=0
path=root.parent/'Target_Cat_Gait_Reworked.blend'
bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True)

camera=ensure_camera();ensure_floor();camera.data.ortho_scale=1.3
scene.render.engine='BLENDER_WORKBENCH';scene.display.shading.show_cavity=True
scene.render.resolution_x=900;scene.render.resolution_y=720
scene.render.image_settings.file_format='PNG'
for view,loc in [('side',(0,-3,.35)),('threequarter',(2,-3,.60))]:
    camera.location=loc;look_at(camera,(0,0,.32))
    for frame in (1,16,35,60):
        scene.frame_set(frame)
        scene.render.filepath=str(root/f'new_{view}_{frame:02}.png')
        bpy.ops.render.render(write_still=True)
report={'output':str(path),'old_neck_heads':{n:list(rest_old[n].translation) for n in neck},
        'new_neck_heads':{n:list(rig.data.bones[n].head_local) for n in neck},
        'action_frames':{'walk':list(walk.frame_range),'stand':list(stand.frame_range)},
        'mesh_vertices':len(mesh.data.vertices),'bone_count':len(rig.data.bones)}
report['ankle_height_before']={'min':min(heights),'max':max(heights)}
report['pelvis_ground_correction']={'min':min(smoothed),'max':max(smoothed)}
report['paw_surface_before']={'min':min(surface_heights),'max':max(surface_heights)}
report['paw_surface_correction']={'min':min(smooth_surface),'max':max(smooth_surface)}
report['front_toe_bone_before']={n:[min(v),max(v)] for n,v in toe_before.items()}
report['front_toe_bone_after']={n:[min(v),max(v)] for n,v in toe_after.items()}
(root/'report.json').write_text(json.dumps(report,indent=2),encoding='utf-8')




