import bpy
import json
import math
import sys
from pathlib import Path
from mathutils import Vector


WORKSPACE = Path(r"C:\Users\thejo\Desktop\studio\mypet")
TARGET_PATH = Path(r"C:\Users\thejo\Downloads\猫咪3d模型.glb")
SOURCE_PATH = WORKSPACE / "assets/animation-libraries/Animalia-Cat/source-rig/Cat.FBX"
IDLE_PATH = WORKSPACE / "assets/animation-libraries/Animalia-Cat/animations-inplace/Stand_00-IP.FBX"
WALK_PATH = WORKSPACE / "assets/animation-libraries/Animalia-Cat/animations-inplace/Loco_Walk-IP.FBX"


def clear_scene():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    for collection in list(bpy.data.collections):
        if collection.name != "Collection":
            bpy.data.collections.remove(collection)


def import_asset(path):
    before = set(bpy.context.scene.objects)
    if path.suffix.lower() in {".glb", ".gltf"}:
        bpy.ops.import_scene.gltf(filepath=str(path))
    elif path.suffix.lower() == ".fbx":
        bpy.ops.import_scene.fbx(filepath=str(path), automatic_bone_orientation=False)
    else:
        raise ValueError(f"Unsupported file: {path}")
    return [obj for obj in bpy.context.scene.objects if obj not in before]


def ensure_collection(name):
    collection = bpy.data.collections.get(name) or bpy.data.collections.new(name)
    if collection.name not in bpy.context.scene.collection.children:
        bpy.context.scene.collection.children.link(collection)
    return collection


def move_to_collection(objects, collection):
    for obj in objects:
        if collection not in obj.users_collection:
            collection.objects.link(obj)
        for old_collection in list(obj.users_collection):
            if old_collection != collection:
                old_collection.objects.unlink(obj)


def world_bounds(obj):
    corners = [obj.matrix_world @ Vector(corner) for corner in obj.bound_box]
    minimum = Vector((min(point.x for point in corners), min(point.y for point in corners), min(point.z for point in corners)))
    maximum = Vector((max(point.x for point in corners), max(point.y for point in corners), max(point.z for point in corners)))
    return minimum, maximum


def bounds_for(objects):
    bounds = [world_bounds(obj) for obj in objects if obj.type == "MESH" and not obj.hide_viewport]
    minimum = Vector((min(item[0].x for item in bounds), min(item[0].y for item in bounds), min(item[0].z for item in bounds)))
    maximum = Vector((max(item[1].x for item in bounds), max(item[1].y for item in bounds), max(item[1].z for item in bounds)))
    return minimum, maximum


def parent_under(objects, parent):
    for obj in objects:
        if obj.parent is not None:
            continue
        current_world = obj.matrix_world.copy()
        obj.parent = parent
        obj.matrix_world = current_world


def load_action(path, action_name):
    imported = import_asset(path)
    armatures = [obj for obj in imported if obj.type == "ARMATURE"]
    if len(armatures) != 1:
        raise RuntimeError(f"Expected one animation armature in {path}, found {len(armatures)}")
    animation_rig = armatures[0]
    action = animation_rig.animation_data.action if animation_rig.animation_data else None
    if action is None:
        raise RuntimeError(f"No action found in {path}")
    action.name = action_name
    action.use_fake_user = True
    for obj in imported:
        bpy.data.objects.remove(obj, do_unlink=True)
    return action


def vector_list(value):
    return [round(float(component), 6) for component in value]


def assign_action(rig, action):
    rig.animation_data_create()
    rig.animation_data.action = action
    if getattr(action, "slots", None):
        rig.animation_data.action_slot = action.slots[0]


def main():
    if "--" not in sys.argv:
        raise RuntimeError("Expected output .blend path after --")
    output_path = Path(sys.argv[sys.argv.index("--") + 1])
    report_path = output_path.with_suffix(".setup.json")
    missing = [str(path) for path in (TARGET_PATH, SOURCE_PATH, IDLE_PATH, WALK_PATH) if not path.is_file()]
    if missing:
        raise FileNotFoundError("Missing files: " + ", ".join(missing))

    clear_scene()
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0

    target_collection = ensure_collection("01_TARGET_CAT")
    source_collection = ensure_collection("02_ANIMALIA_REFERENCE")

    target_objects = import_asset(TARGET_PATH)
    move_to_collection(target_objects, target_collection)
    target_armatures = [obj for obj in target_objects if obj.type == "ARMATURE"]
    target_meshes = [obj for obj in target_objects if obj.type == "MESH" and any(mod.type == "ARMATURE" for mod in obj.modifiers)]
    if len(target_armatures) != 1 or len(target_meshes) != 1:
        raise RuntimeError(f"Unexpected target contents: armatures={len(target_armatures)}, skinned_meshes={len(target_meshes)}")
    target_rig = target_armatures[0]
    target_mesh = target_meshes[0]
    target_rig.name = "Target_Cat_Rig"
    target_rig.data.name = "Target_Cat_Armature"
    target_mesh.name = "Target_Cat_Mesh"
    for obj in target_objects:
        if obj.type == "MESH" and obj != target_mesh:
            obj.hide_viewport = True
            obj.hide_render = True
            obj.name = "HIDDEN_" + obj.name

    source_objects = import_asset(SOURCE_PATH)
    move_to_collection(source_objects, source_collection)
    source_armatures = [obj for obj in source_objects if obj.type == "ARMATURE"]
    if len(source_armatures) != 1:
        raise RuntimeError(f"Expected one source armature, found {len(source_armatures)}")
    source_rig = source_armatures[0]
    source_rig.name = "Animalia_Source_Rig"
    source_rig.data.name = "Animalia_Source_Armature"
    source_lod0 = next(obj for obj in source_objects if obj.type == "MESH" and obj.name == "Cat_LOD0")
    for obj in source_objects:
        if obj.type != "MESH":
            continue
        if obj == source_lod0:
            obj.display_type = "WIRE"
            obj.show_in_front = True
            obj.hide_render = True
        else:
            obj.hide_viewport = True
            obj.hide_render = True

    alignment = bpy.data.objects.new("Animalia_Alignment", None)
    source_collection.objects.link(alignment)
    parent_under(source_objects, alignment)
    alignment.rotation_euler[2] = math.radians(90.0)
    bpy.context.view_layer.update()

    target_min, target_max = world_bounds(target_mesh)
    source_min, source_max = world_bounds(source_lod0)
    target_height = target_max.z - target_min.z
    source_height = source_max.z - source_min.z
    scale_factor = target_height / source_height
    alignment.scale = (scale_factor, scale_factor, scale_factor)
    bpy.context.view_layer.update()

    source_min, source_max = world_bounds(source_lod0)
    target_center = (target_min + target_max) * 0.5
    source_center = (source_min + source_max) * 0.5
    alignment.location += Vector((target_center.x - source_center.x, target_center.y - source_center.y, target_min.z - source_min.z))
    bpy.context.view_layer.update()

    idle_action = load_action(IDLE_PATH, "Animalia_Stand_00_IP")
    walk_action = load_action(WALK_PATH, "Animalia_Loco_Walk_IP")
    assign_action(source_rig, idle_action)
    scene.frame_start = int(idle_action.frame_range[0])
    scene.frame_end = int(idle_action.frame_range[1])
    scene.frame_set(scene.frame_start)

    target_rig.show_in_front = True
    source_rig.show_in_front = True
    target_rig.data.display_type = "OCTAHEDRAL"
    source_rig.data.display_type = "STICK"

    notes = bpy.data.texts.new("RETARGET_SETUP_NOTES")
    notes.write(
        "Animalia to target cat retarget preparation\n"
        "Target: C:/Users/thejo/Downloads/猫咪3d模型.glb\n"
        "Source rig: Animalia Cat.FBX\n"
        "Loaded actions: Animalia_Stand_00_IP, Animalia_Loco_Walk_IP\n"
        "Source is rotated +90 degrees around Z, uniformly scaled to target height, centered in X/Y, and aligned to the target floor.\n"
        "No target bones or source animations have been modified.\n"
        "Important: target has 29 bones and 2 tail bones; Animalia has 105 bones and 6 tail bones.\n"
    )

    output_path.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(output_path), compress=True)

    source_min, source_max = world_bounds(source_lod0)
    report = {
        "output": str(output_path),
        "target": str(TARGET_PATH),
        "target_rig": target_rig.name,
        "target_bones": len(target_rig.data.bones),
        "target_mesh_polygons": len(target_mesh.data.polygons),
        "source": str(SOURCE_PATH),
        "source_rig": source_rig.name,
        "source_bones": len(source_rig.data.bones),
        "loaded_actions": {
            idle_action.name: vector_list(idle_action.frame_range),
            walk_action.name: vector_list(walk_action.frame_range),
        },
        "alignment": {
            "rotation_z_degrees": 90.0,
            "uniform_scale": round(scale_factor, 6),
            "location": vector_list(alignment.location),
            "target_bounds_min": vector_list(target_min),
            "target_bounds_max": vector_list(target_max),
            "source_bounds_min": vector_list(source_min),
            "source_bounds_max": vector_list(source_max),
        },
    }
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"WROTE_BLEND={output_path}")
    print(f"WROTE_REPORT={report_path}")


if __name__ == "__main__":
    main()
