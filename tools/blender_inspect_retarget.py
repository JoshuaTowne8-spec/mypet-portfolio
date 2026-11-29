import bpy
import json
import sys
from pathlib import Path


def clear_scene():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    for datablocks in (
        bpy.data.armatures,
        bpy.data.meshes,
        bpy.data.materials,
        bpy.data.actions,
    ):
        for datablock in list(datablocks):
            datablocks.remove(datablock)


def import_asset(path):
    suffix = path.suffix.lower()
    if suffix in {".glb", ".gltf"}:
        bpy.ops.import_scene.gltf(filepath=str(path))
    elif suffix == ".fbx":
        bpy.ops.import_scene.fbx(filepath=str(path), automatic_bone_orientation=False)
    else:
        raise ValueError(f"Unsupported file: {path}")


def vector(values):
    return [round(float(value), 6) for value in values]


def inspect_asset(label, path):
    clear_scene()
    import_asset(path)

    armatures = []
    for obj in sorted((item for item in bpy.context.scene.objects if item.type == "ARMATURE"), key=lambda item: item.name):
        action = obj.animation_data.action if obj.animation_data else None
        armatures.append(
            {
                "object": obj.name,
                "data": obj.data.name,
                "location": vector(obj.location),
                "rotation_euler": vector(obj.rotation_euler),
                "scale": vector(obj.scale),
                "bones": [bone.name for bone in obj.data.bones],
                "bone_details": [
                    {
                        "name": bone.name,
                        "parent": bone.parent.name if bone.parent else None,
                        "head_local": vector(bone.head_local),
                        "tail_local": vector(bone.tail_local),
                    }
                    for bone in obj.data.bones
                ],
                "bone_count": len(obj.data.bones),
                "action": action.name if action else None,
                "action_frame_range": vector(action.frame_range) if action else None,
            }
        )

    meshes = []
    for obj in sorted((item for item in bpy.context.scene.objects if item.type == "MESH"), key=lambda item: item.name):
        meshes.append(
            {
                "object": obj.name,
                "vertices": len(obj.data.vertices),
                "polygons": len(obj.data.polygons),
                "dimensions": vector(obj.dimensions),
                "parent": obj.parent.name if obj.parent else None,
                "armature_modifiers": [modifier.object.name for modifier in obj.modifiers if modifier.type == "ARMATURE" and modifier.object],
                "vertex_groups": [group.name for group in obj.vertex_groups],
            }
        )

    actions = []
    for action in sorted(bpy.data.actions, key=lambda item: item.name):
        if hasattr(action, "fcurves"):
            curve_count = len(action.fcurves)
        else:
            curve_count = 0
            for layer in getattr(action, "layers", []):
                for strip in getattr(layer, "strips", []):
                    for channelbag in getattr(strip, "channelbags", []):
                        curve_count += len(getattr(channelbag, "fcurves", []))
        actions.append(
            {
                "name": action.name,
                "frame_range": vector(action.frame_range),
                "fcurves": curve_count,
            }
        )

    return {
        "label": label,
        "path": str(path),
        "objects": [{"name": obj.name, "type": obj.type} for obj in bpy.context.scene.objects],
        "armatures": armatures,
        "meshes": meshes,
        "actions": actions,
    }


def main():
    if "--" not in sys.argv:
        raise RuntimeError("Expected output path after --")
    output_path = Path(sys.argv[sys.argv.index("--") + 1])
    workspace = Path(r"C:\Users\thejo\Desktop\studio\mypet")
    assets = {
        "target_cat": Path(r"C:\Users\thejo\Downloads\猫咪3d模型.glb"),
        "animalia_source": workspace / "assets/animation-libraries/Animalia-Cat/source-rig/Cat.FBX",
        "animalia_idle": workspace / "assets/animation-libraries/Animalia-Cat/animations-inplace/Stand_00-IP.FBX",
        "animalia_walk": workspace / "assets/animation-libraries/Animalia-Cat/animations-inplace/Loco_Walk-IP.FBX",
    }
    missing = [str(path) for path in assets.values() if not path.is_file()]
    if missing:
        raise FileNotFoundError("Missing files: " + ", ".join(missing))
    report = [inspect_asset(label, path) for label, path in assets.items()]
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"WROTE_REPORT={output_path}")


if __name__ == "__main__":
    main()
