import sys
from pathlib import Path
import math
import random
import unreal as u
sys.path.insert(0,str(Path(__file__).parent))
import create_landscape_test as scene

names={
    "MeadowGrass": ("ScannedMeadowGrass", "grass_medium_01"),
    "TallGrass": ("ScannedTallGrass", "grass_medium_02"),
}
our_meshes={}
for previous, (name,key) in names.items():
    directory = scene.ASSETS + "/Vegetation/" + name
    paths = scene.assets.list_assets(directory, recursive=True) if scene.assets.does_directory_exist(directory) else []
    mesh = next((asset for path in paths if isinstance(asset := u.load_asset(path), u.StaticMesh)), None)
    if not mesh:
        mesh = scene.imported(scene.SOURCE/"Prepared"/(name+".glb"), directory, u.StaticMesh)
    mat = scene.new_material("M_"+name)
    mat.set_editor_property("blend_mode", u.BlendMode.BLEND_MASKED)
    mat.set_editor_property("two_sided", True)
    mat.set_editor_property("shading_model", u.MaterialShadingModel.MSM_TWO_SIDED_FOLIAGE)
    scene.edit.set_base_material_usage(mat, u.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES)
    for suffix, destination, s_rgb in (
            ("diff_1k.jpg", u.MaterialProperty.MP_BASE_COLOR, True),
            ("alpha_1k.png", u.MaterialProperty.MP_OPACITY_MASK, False)):
        filename = f"{key}_{suffix}"
        source = scene.SOURCE / "PolyHaven" / key / "textures" / filename
        texture_path = scene.ASSETS + "/Textures/" + source.stem
        tex = scene.assets.load_asset(texture_path) if scene.assets.does_asset_exist(texture_path) else scene.imported(source,scene.ASSETS+"/Textures",u.Texture2D)
        if tex.get_editor_property("srgb") != s_rgb:
            tex.set_editor_property("srgb",s_rgb)
            assert scene.assets.save_loaded_asset(tex)
        node = scene.edit.create_material_expression(mat,u.MaterialExpressionTextureSample,-500,0)
        node.set_editor_property("texture",tex)
        if not s_rgb:
            node.set_editor_property("sampler_type",u.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
        assert scene.edit.connect_material_property(node,"RGB" if s_rgb else "R",destination)
        if s_rgb:
            assert scene.edit.connect_material_property(node,"RGB",u.MaterialProperty.MP_SUBSURFACE_COLOR)
    scene.constant(mat,.78,u.MaterialProperty.MP_ROUGHNESS)
    scene.constant(mat,.16,u.MaterialProperty.MP_SPECULAR)
    scene.edit.recompile_material(mat)
    assert scene.assets.save_loaded_asset(mat)
    settings = mesh.get_editor_property("nanite_settings")
    settings.set_editor_property("enabled",False)
    mesh.set_editor_property("nanite_settings",settings)
    mesh.set_material(0,mat)
    assert scene.assets.save_loaded_asset(mesh)
    our_meshes[previous]=mesh
assert scene.levels.load_level(scene.LEVEL)
swapped=0
for actor in scene.actors.get_all_level_actors():
    if not isinstance(actor,u.LandscapeScatterBatch):
        continue
    label=actor.get_actor_label().split()[0]
    if label in our_meshes:
        component=actor.get_component_by_class(u.HierarchicalInstancedStaticMeshComponent)
        component.modify()
        component.set_static_mesh(our_meshes[label])
        component.set_cull_distances(5700, 11500)
        swapped+=1
assert swapped, "No existing grass batches found"
horizon_path = scene.ASSETS + "/DistantHills"
horizon_mesh = scene.imported(scene.SOURCE/"Prepared/DistantHills.glb", horizon_path, u.StaticMesh)
settings = horizon_mesh.get_editor_property("nanite_settings")
settings.set_editor_property("enabled", False)
horizon_mesh.set_editor_property("nanite_settings", settings)
assert scene.assets.save_loaded_asset(horizon_mesh)
horizon = next((actor for actor in scene.actors.get_all_level_actors()
                if actor.get_actor_label() == "Distant hills | backdrop"), None)
if not horizon:
    horizon=scene.spawn(u.StaticMeshActor,"Distant hills | backdrop")
horizon_component=horizon.get_component_by_class(u.StaticMeshComponent)
horizon_component.set_static_mesh(horizon_mesh)
horizon_component.set_material(0,scene.assets.load_asset(scene.ASSETS+"/M_Countryside"))
horizon_component.set_collision_enabled(u.CollisionEnabled.NO_COLLISION)
horizon_component.set_editor_property("cast_shadow",False)
def decorate(label, mesh, points, cull_cm, shadows=False):
    batch = next((actor for actor in scene.actors.get_all_level_actors()
                  if actor.get_actor_label() == label), None)
    if not batch:
        batch = scene.spawn(u.LandscapeScatterBatch, label)
    batch.populate(mesh, points, int(cull_cm*.75), cull_cm, shadows)

rng = random.Random(631160)
def tufts(x, y, scale):
    return u.Transform(u.Vector(x*100,y*100,scene.height(x,y)*100-4),
                       u.Rotator(yaw=rng.uniform(-180,180)),u.Vector(scale,scale,scale))

near_grass = []
for i in range(-102,103):
    x = -554 + i*.59
    for j in range(24):
        for direction in (-1,1):
            if rng.random() < .18:
                continue
            xj = x + rng.uniform(-.26,.26)
            y = scene.road_y(xj) + direction*(3.74+j*.61+rng.uniform(-.26,.26))
            near_grass.append(tufts(xj,y,rng.uniform(.82,1.36)))
decorate("Roadside meadow | dense grass",our_meshes["MeadowGrass"],near_grass,6400)
shore=[]
for i in range(142):
    angle = i*math.tau/142 + rng.uniform(-.024,.024)
    r = rng.uniform(.98,1.28)*(1+.095*math.sin(3*angle)+.06*math.cos(5*angle))
    if (i%37)<8:
        continue
    shore.append(tufts(-160+145*r*math.cos(angle),190+95*r*math.sin(angle),rng.uniform(.8,2.4)))
decorate("Pond margin | shrubs",scene.vegetation_mesh("Shrub"),shore,82000,True)
assert scene.levels.save_current_level()
u.log(f"LANDSCAPE_TEST_OK {swapped} grass batches updated")
