import bpy
import math
import sys
from pathlib import Path
from mathutils import Vector


def assign_action(rig, action):
    rig.animation_data_create()
    rig.animation_data.action = action
    if getattr(action, "slots", None):
        rig.animation_data.action_slot = action.slots[0]


def look_at(obj, target):
    direction = Vector(target) - obj.location
    obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


def ensure_camera():
    camera_data = bpy.data.cameras.new("Validation_Camera")
    camera = bpy.data.objects.new("Validation_Camera", camera_data)
    bpy.context.scene.collection.objects.link(camera)
    camera.data.type = "ORTHO"
    camera.data.ortho_scale = 1.35
    bpy.context.scene.camera = camera
    return camera


def ensure_lighting():
    world = bpy.context.scene.world or bpy.data.worlds.new("Validation_World")
    bpy.context.scene.world = world
    world.color = (0.055, 0.055, 0.055)
    for name, location, energy, size in (
        ("Validation_Key", (1.8, -2.0, 2.5), 900.0, 3.0),
        ("Validation_Fill", (-1.5, -1.0, 1.5), 500.0, 2.5),
        ("Validation_Rim", (-1.0, 2.0, 2.0), 700.0, 2.0),
    ):
        light_data = bpy.data.lights.new(name, "AREA")
        light_data.energy = energy
        light_data.shape = "DISK"
        light_data.size = size
        light = bpy.data.objects.new(name, light_data)
        light.location = location
        look_at(light, (0.0, 0.0, 0.3))
        bpy.context.scene.collection.objects.link(light)


def ensure_floor():
    bpy.ops.mesh.primitive_plane_add(size=4.0, location=(0.0, 0.0, -0.002))
    floor = bpy.context.object
    floor.name = "Validation_Floor"
    material = bpy.data.materials.new("Validation_Floor_Material")
    material.diffuse_color = (0.12, 0.12, 0.12, 1.0)
    floor.data.materials.append(material)


def render(path, camera, location, target=(0.0, 0.0, 0.32)):
    camera.location = location
    look_at(camera, target)
    bpy.context.scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)


def main():
    if "--" not in sys.argv:
        raise RuntimeError("Expected preview directory after --")
    output_dir = Path(sys.argv[sys.argv.index("--") + 1])
    output_dir.mkdir(parents=True, exist_ok=True)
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
    scene.render.film_transparent = False
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.resolution_percentage = 100

    source = bpy.data.objects["Animalia_Source_Rig"]
    target = bpy.data.objects["Target_Cat_Rig"]
    target.show_in_front = False
    source.hide_viewport = True
    source.hide_render = True
    source_collection = bpy.data.collections.get("02_ANIMALIA_REFERENCE")
    if source_collection:
        source_collection.hide_render = True
    camera = ensure_camera()
    ensure_lighting()
    ensure_floor()

    if "Target_Stand_00_IP" in bpy.data.actions and "Target_Loco_Walk_IP" in bpy.data.actions:
        animation_rig = target
        idle = bpy.data.actions["Target_Stand_00_IP"]
        walk = bpy.data.actions["Target_Loco_Walk_IP"]
    else:
        animation_rig = source
        idle = bpy.data.actions["Animalia_Stand_00_IP"]
        walk = bpy.data.actions["Animalia_Loco_Walk_IP"]
    assign_action(animation_rig, idle)
    scene.frame_set(1)
    render(output_dir / "idle_side.png", camera, (0.0, -2.5, 0.36))
    render(output_dir / "idle_front.png", camera, (2.5, 0.0, 0.36))

    assign_action(animation_rig, walk)
    scene.frame_set(36)
    render(output_dir / "walk_frame36_side.png", camera, (0.0, -2.5, 0.36))
    print(f"WROTE_PREVIEWS={output_dir}")


if __name__ == "__main__":
    main()
