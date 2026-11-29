import bpy
import json
import sys
from pathlib import Path


def matrix_values(matrix):
    return [float(value) for row in matrix for value in row]


def max_delta(first, second):
    return max(abs(a - b) for a, b in zip(first, second))


def assign_action(rig, action):
    rig.animation_data_create()
    rig.animation_data.action = action
    if getattr(action, "slots", None):
        rig.animation_data.action_slot = action.slots[0]


def pose_sample(rig, bone_names):
    return {name: matrix_values(rig.pose.bones[name].matrix) for name in bone_names}


def mesh_sample(mesh_object, stride=10000):
    depsgraph = bpy.context.evaluated_depsgraph_get()
    evaluated = mesh_object.evaluated_get(depsgraph)
    evaluated_mesh = evaluated.to_mesh()
    try:
        points = []
        transform = evaluated.matrix_world
        for index in range(0, len(evaluated_mesh.vertices), stride):
            point = transform @ evaluated_mesh.vertices[index].co
            points.extend((float(point.x), float(point.y), float(point.z)))
        return points
    finally:
        evaluated.to_mesh_clear()


def main():
    if "--" not in sys.argv:
        raise RuntimeError("Expected output JSON path after --")
    output_path = Path(sys.argv[sys.argv.index("--") + 1])
    source = bpy.data.objects["Animalia_Source_Rig"]
    target = bpy.data.objects["Target_Cat_Rig"]
    mesh = bpy.data.objects["Target_Cat_Mesh"]
    action = bpy.data.actions["Animalia_Loco_Walk_IP"]
    assign_action(source, action)
    source_bones = ["RigPelvis", "RigChest", "RigLFLeg1", "RigLFLeg2", "RigTail1", "RigTail6"]
    target_bones = ["tripo::Spine_0", "bone_8", "bone_12", "bone_13", "tripo::Tail_0", "tripo::Tail_5"]
    frames = [1, 18, 36, 54, 71]
    samples = {}
    for frame in frames:
        bpy.context.scene.frame_set(frame)
        bpy.context.view_layer.update()
        samples[str(frame)] = {
            "source": pose_sample(source, source_bones),
            "target": pose_sample(target, target_bones),
            "mesh": mesh_sample(mesh),
        }
    baseline = samples[str(frames[0])]
    deltas = {}
    for frame in frames[1:]:
        current = samples[str(frame)]
        deltas[str(frame)] = {
            "source_pose_max_delta": max(
                max_delta(baseline["source"][name], current["source"][name]) for name in source_bones
            ),
            "target_pose_max_delta": max(
                max_delta(baseline["target"][name], current["target"][name]) for name in target_bones
            ),
            "mesh_sample_max_delta": max_delta(baseline["mesh"], current["mesh"]),
        }
    output_path.write_text(json.dumps({"frames": frames, "deltas": deltas}, indent=2), encoding="utf-8")
    print(f"WROTE_MOTION_VALIDATION={output_path}")


if __name__ == "__main__":
    main()
