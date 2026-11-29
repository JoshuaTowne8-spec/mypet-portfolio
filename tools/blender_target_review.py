"""Ground the target's baked test clips and render an inspection loop."""
import bpy
import sys
from pathlib import Path
from mathutils import Vector
sys.path.insert(0, str(Path(__file__).parent))
from blender_render_mapping_previews import assign_action, ensure_camera, ensure_floor, look_at

output = Path(sys.argv[sys.argv.index("--") + 1])
scene = bpy.context.scene
target = bpy.data.objects["Target_Cat_Rig"]
mesh = bpy.data.objects["Target_Cat_Mesh"]
root = target.pose.bones["tripo::Root"]
scene.render.fps = 60
scene.render.fps_base = 1
bpy.data.collections["02_ANIMALIA_REFERENCE"].hide_viewport = True
bpy.data.collections["02_ANIMALIA_REFERENCE"].hide_render = True
root_vertical = (target.matrix_world @ root.bone.matrix_local).to_3x3().inverted() @ Vector((0, 0, 1))

def ground_height():
    evaluated = mesh.evaluated_get(bpy.context.evaluated_depsgraph_get())
    transform = evaluated.matrix_world
    return min((transform @ corner).z for corner in map(Vector, evaluated.bound_box))

for name in ("Target_Stand_00_IP", "Target_Loco_Walk_IP"):
    action = bpy.data.actions[name]
    assign_action(target, action)
    first, last = map(int, action.frame_range)
    offsets = []
    # Sample before inserting keys so earlier corrections cannot affect later samples.
    for frame in range(first, last + 1):
        scene.frame_set(frame)
        offsets.append((frame, -ground_height()))
    for frame, offset in offsets:
        root.location = root_vertical * offset
        root.keyframe_insert(data_path="location", frame=frame, group=root.name)
    print(name, "vertical adjustment range", min(v for _, v in offsets), max(v for _, v in offsets), flush=True)

assign_action(target, bpy.data.actions["Target_Loco_Walk_IP"])
scene.frame_start, scene.frame_end = 1, 71
scene.frame_set(1)
for obj in bpy.context.selected_objects:
    obj.select_set(False)
target.select_set(True)
bpy.context.view_layer.objects.active = target
bpy.ops.wm.save_as_mainfile(filepath=str(output / "Target_Cat_Walk_Idle_Review.blend"), compress=True)

camera = ensure_camera()
camera.data.ortho_scale = 1.48
ensure_floor()
scene.render.engine = "BLENDER_WORKBENCH"
scene.display.shading.color_type = "TEXTURE"
scene.display.shading.light = "STUDIO"
scene.render.resolution_x, scene.render.resolution_y = 640, 480
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
for view, location in (("side", (0, -3, .34)), ("front", (3, 0, .34))):
    camera.location = location
    look_at(camera, (0, 0, .32))
    for frame in range(1, 72, 2):
        scene.frame_set(frame)
        scene.render.filepath = str(output / "target_review_frames" / view / f"{frame:04}.png")
        bpy.ops.render.render(write_still=True)
