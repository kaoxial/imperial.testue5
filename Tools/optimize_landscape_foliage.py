import unreal as u

LEVEL = "/Game/LandscapeTest"
levels = u.get_editor_subsystem(u.LevelEditorSubsystem)
actor_editor = u.get_editor_subsystem(u.EditorActorSubsystem)
asset_editor = u.get_editor_subsystem(u.EditorAssetSubsystem)
mesh_editor = u.get_editor_subsystem(u.StaticMeshEditorSubsystem)
assert mesh_editor, "Requires the Unreal Editor, not a Python commandlet"
world = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
if not world.get_path_name().startswith(LEVEL + "."):
    assert levels.load_level(LEVEL)

reduction = {
    "ScannedMeadowGrass": ((1.0, 1.0), (.62, .025), (.34, .010)),
    "ScannedTallGrass": ((1.0, 1.0), (.58, .030), (.29, .012)),
    "Wildflowers": ((1.0, 1.0), (.58, .031)),
    "Shrub": ((1.0, 1.0), (.58, .038), (.28, .015)),
}

def set_lods(mesh, preset):
    settings = []
    for fraction, screen_size in preset:
        item = u.StaticMeshReductionSettings()
        item.set_editor_property("percent_triangles", fraction)
        item.set_editor_property("screen_size", screen_size)
        settings.append(item)
    options = u.StaticMeshReductionOptions()
    options.set_editor_property("auto_compute_lod_screen_size", False)
    options.set_editor_property("reduction_settings", settings)
    assert mesh_editor.set_lods_with_notification(mesh, options, True) == len(settings)
    assert mesh_editor.get_lod_count(mesh) == len(settings)
    assert asset_editor.save_loaded_asset(mesh)

seen = set()
updated = 0
for actor in actor_editor.get_all_level_actors():
    if not isinstance(actor, u.LandscapeScatterBatch):
        continue
    batch = actor.get_component_by_class(u.HierarchicalInstancedStaticMeshComponent)
    mesh = batch.get_editor_property("static_mesh")
    mesh_name = mesh.get_name()
    if mesh_name in reduction and mesh_name not in seen:
        if mesh_name == "Shrub":
            nanite = mesh_editor.get_nanite_settings(mesh)
            nanite.set_editor_property("enabled", False)
            mesh_editor.set_nanite_settings(mesh, nanite, True)
        set_lods(mesh, reduction[mesh_name])
        seen.add(mesh_name)
    if mesh_name in reduction:
        actor.modify()
        batch.modify()
        batch.set_editor_property("affect_distance_field_lighting", False)
        start, end = batch.get_cull_distances()
        if mesh_name == "Wildflowers":
            batch.set_cull_distances(4500, 7300)
        elif mesh_name.startswith("Scanned") and end > 6400:
            end = 9200 if mesh_name == "ScannedMeadowGrass" else 10500
            batch.set_cull_distances(int(end * .72), end)
        updated += 1
assert seen == set(reduction)
assert levels.save_current_level()
u.log(f"LANDSCAPE_OPT_OK: {updated} vegetation batches, {len(seen)} LOD chains")
