from pathlib import Path
import unreal

asset_path = "/Game/Diagnostics/Imports/BlenderImportProbe/StaticMeshes/BlenderImportProbe"
assets = unreal.get_editor_subsystem(unreal.EditorAssetSubsystem)
if not assets.does_asset_exist(asset_path):
    source = Path(unreal.Paths.project_saved_dir()).resolve() / "Diagnostics" / "BlenderImportProbe.glb"
    assert source.is_file(), f"Input missing: {source}"
    task = unreal.AssetImportTask()
    task.set_editor_property("filename", str(source))
    task.set_editor_property("destination_path", "/Game/Diagnostics/Imports")
    task.set_editor_property("automated", True)
    task.set_editor_property("save", True)
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])

mesh = assets.load_asset(asset_path)
assert isinstance(mesh, unreal.StaticMesh), f"Could not reload imported mesh: {asset_path}"
box = mesh.get_bounding_box()
bounds = box.get_editor_property("max") - box.get_editor_property("min")
assert all(abs(axis - 100.0) < 0.1 for axis in (bounds.x, bounds.y, bounds.z)), bounds
unreal.log(f"UE5SANDBOX_GLB_OK {mesh.get_path_name()} size={bounds}")
