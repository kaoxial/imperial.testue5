import json
from pathlib import Path
import sys
import unreal

level_path = "/Game/Diagnostics/ToolchainCheck"
material_name = "M_DiagnosticBlue"
material_dir = "/Game/Diagnostics"

assets = unreal.get_editor_subsystem(unreal.EditorAssetSubsystem)
levels = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)

assert not assets.does_asset_exist(level_path), "Diagnostic level already exists"
assert levels.new_level(level_path), "Could not create diagnostic level"

material = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
    material_name, material_dir, unreal.Material, unreal.MaterialFactoryNew()
)
assert material, "Could not create material"
edit = unreal.MaterialEditingLibrary
color = edit.create_material_expression(material, unreal.MaterialExpressionConstant3Vector, -350, 0)
color.set_editor_property("constant", unreal.LinearColor(0.035, 0.31, 0.62, 1.0))
assert edit.connect_material_property(color, "", unreal.MaterialProperty.MP_BASE_COLOR)
roughness = edit.create_material_expression(material, unreal.MaterialExpressionConstant, -350, 150)
roughness.set_editor_property("r", 0.34)
assert edit.connect_material_property(roughness, "", unreal.MaterialProperty.MP_ROUGHNESS)
edit.recompile_material(material)
assert assets.save_loaded_asset(material), "Could not save material"

cube = unreal.load_asset("/Engine/BasicShapes/Cube.Cube")
assert cube, "Engine test mesh not found"

def spawn_cube(label, location, scale, custom_material=None):
    actor = actors.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(*location))
    actor.set_actor_label(label)
    actor.set_actor_scale3d(unreal.Vector(*scale))
    component = actor.get_editor_property("static_mesh_component")
    assert component.set_static_mesh(cube)
    if custom_material:
        component.set_material(0, custom_material)
    return actor

spawn_cube("Diagnostic platform", (0, 0, -13), (4.5, 3.2, 0.24))
probe = spawn_cube("Diagnostic blue cube", (0, 0, 50), (1, 1, 1), material)
probe.set_actor_rotation(unreal.Rotator(yaw=18), False)
fill = actors.spawn_actor_from_class(unreal.SkyLight, unreal.Vector(0, 0, 220))
fill.set_actor_label("Diagnostic fill light")
key = actors.spawn_actor_from_class(
    unreal.DirectionalLight, unreal.Vector(0, 0, 240), unreal.Rotator(pitch=-42, yaw=-42)
)
key.set_actor_label("Diagnostic key light")
camera_position = unreal.Vector(-420, -470, 310)
look = unreal.MathLibrary.find_look_at_rotation(camera_position, unreal.Vector(0, 0, 41))
camera = actors.spawn_actor_from_class(unreal.CameraActor, camera_position, look)
camera.set_actor_label("Diagnostic camera")
editor = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
editor.set_level_viewport_camera_info(camera_position, look)
actors.clear_actor_selection_set()
assert levels.save_current_level(), "Could not save diagnostic level"
assert levels.load_level(level_path), "Could not reload saved level"
assert assets.load_asset(f"{material_dir}/{material_name}"), "Saved material could not be reloaded"
assert any(a.get_actor_label() == "Diagnostic blue cube" for a in actors.get_all_level_actors())

report = {"python": sys.version.split()[0], "engine": unreal.SystemLibrary.get_engine_version(),
          "level": level_path, "material": f"{material_dir}/{material_name}", "saved_and_reloaded": True}
out = Path(unreal.Paths.project_saved_dir()).resolve() / "Diagnostics" / "PythonCheck.json"
out.parent.mkdir(parents=True, exist_ok=True)
out.write_text(json.dumps(report, indent=2), encoding="utf-8")
unreal.log("UE5SANDBOX_PYTHON_OK " + json.dumps(report))
