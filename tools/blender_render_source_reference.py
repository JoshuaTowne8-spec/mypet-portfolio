import bpy
import sys
from pathlib import Path
from mathutils import Vector


def assign_action(rig, action):
    rig.animation_data_create()
    rig.animation_data.action = action
    if getattr(action, "slots", None):
        rig.animation_data.action_slot = action.slots[0]


def look_at(obj, target):
    obj.rotation_euler = (Vector(target) - obj.location).to_track_quat("-Z", "Y").to_euler()


def main():
    output = Path(sys.argv[sys.argv.index("--") + 1])
    output.parent.mkdir(parents=True, exist_ok=True)
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.display.shading.light = "STUDIO"
    scene.display.shading.color_type = "TEXTURE"
    scene.display.shading.show_shadows = True
    scene.display.shading.show_cavity = True
    scene.display.shading.background_type = "WORLD"
    scene.render.resolution_x = 800
    scene.render.resolution_y = 800
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    target_collection = bpy.data.collections["01_TARGET_CAT"]
    target_collection.hide_render = True
    source_collection = bpy.data.collections["02_ANIMALIA_REFERENCE"]
    source_collection.hide_render = False
    source = bpy.data.objects["Animalia_Source_Rig"]
    source.hide_render = False
    for obj in source_collection.objects:
        if obj.type == "MESH":
            obj.hide_render = obj.name != "Cat_LOD0"
    assign_action(source, bpy.data.actions["Animalia_Loco_Walk_IP"])
    scene.frame_set(36)
    camera_data = bpy.data.cameras.new("Source_Validation_Camera")
    camera = bpy.data.objects.new("Source_Validation_Camera", camera_data)
    scene.collection.objects.link(camera)
    camera.data.type = "ORTHO"
    camera.data.ortho_scale = 1.35
    camera.location = (0.0, -2.5, 0.36)
    look_at(camera, (0.0, 0.0, 0.32))
    scene.camera = camera
    scene.render.filepath = str(output)
    bpy.ops.render.render(write_still=True)
    print(f"WROTE_SOURCE_PREVIEW={output}")


if __name__ == "__main__":
    main()
