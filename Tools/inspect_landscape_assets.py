import csv
from collections import defaultdict
from pathlib import Path
import unreal as u

def inspect(world):
    out = Path(u.Paths.project_saved_dir()) / "Diagnostics"
    assets = u.get_editor_subsystem(u.EditorAssetSubsystem)
    mesh_editor = u.get_editor_subsystem(u.StaticMeshEditorSubsystem)
    actor_editor = u.get_editor_subsystem(u.EditorActorSubsystem)
    with (out / "LandscapeTextures.csv").open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(("texture", "width", "height", "never_stream", "mip_generation", "lod_bias"))
        for path in assets.list_assets("/Game/LandscapeDemo", recursive=True):
            obj = u.load_asset(path)
            if isinstance(obj, u.Texture2D):
                writer.writerow((path, obj.blueprint_get_size_x(), obj.blueprint_get_size_y(),
                                 obj.get_editor_property("never_stream"), obj.get_editor_property("mip_gen_settings"),
                                 obj.get_editor_property("lod_bias")))
    groups = defaultdict(lambda: [0, 0])
    meshes = {}
    for actor in actor_editor.get_all_level_actors():
        if not isinstance(actor, u.LandscapeScatterBatch):
            continue
        foliage = actor.get_component_by_class(u.HierarchicalInstancedStaticMeshComponent)
        mesh = foliage.get_editor_property("static_mesh")
        path = mesh.get_path_name()
        meshes[path] = mesh
        key = (path,) + tuple(foliage.get_cull_distances()) + (foliage.get_editor_property("cast_shadow"),)
        groups[key][0] += 1
        groups[key][1] += foliage.get_instance_count()
    with (out / "LandscapeFoliage.csv").open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(("mesh", "start_cull_cm", "end_cull_cm", "shadow", "groups", "instances",
                         "nanite", "conventional_lods", "lod0_vertices"))
        for key, counts in sorted(groups.items()):
            mesh = meshes[key[0]]
            nanite = mesh.get_editor_property("nanite_settings").get_editor_property("enabled")
            lods = mesh_editor.get_lod_count(mesh)
            vertices = mesh_editor.get_number_verts(mesh, 0)
            writer.writerow((*key, *counts, nanite, lods, vertices))
