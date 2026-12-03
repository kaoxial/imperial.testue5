from pathlib import Path
from math import cos, sin, tau
import bpy
root = Path(__file__).parent / "LandscapeSources/PolyHaven"
output = root.parent / "Prepared"
for name, key, selection, target_height in (
        ("ScannedMeadowGrass", "grass_medium_01", "tiny_c_LOD0", .33),
        ("ScannedTallGrass", "grass_medium_02", "_c", .64)):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(root / key / f"{key}_1k.gltf"))
    obj = next(obj for obj in bpy.context.scene.objects if obj.type == "MESH" and obj.name.endswith(selection))
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    low = tuple(min(v.co[i] for v in obj.data.vertices) for i in range(3))
    high = tuple(max(v.co[i] for v in obj.data.vertices) for i in range(3))
    scale = target_height / (high[2]-low[2])
    for vertex in obj.data.vertices:
        for i in range(3):
            offset = low[i] if i == 2 else (low[i]+high[i])*.5
            vertex.co[i] = (vertex.co[i]-offset)*scale
    obj.location = (0,0,0)
    obj.name = name
    obj.data.materials.clear()
    if name == "ScannedMeadowGrass":
        for vertex in obj.data.vertices:
            vertex.co.x *= 1.8
            vertex.co.y *= 1.8
        for index in range(5):
            angle = index * tau / 5
            blade = obj.copy()
            blade.data = obj.data.copy()
            bpy.context.collection.objects.link(blade)
            blade.location = (.31*cos(angle), .29*sin(angle), 0)
            blade.rotation_euler.z = angle + .76
            blade.scale = (.92, .92, .83 + (index % 3)*.10)
            blade.select_set(True)
        bpy.ops.object.join()
    if name == "ScannedTallGrass":
        modifier = obj.modifiers.new("Preserve blade silhouette", "DECIMATE")
        modifier.ratio = .38
        bpy.ops.object.modifier_apply(modifier=modifier.name)
    print(name, len(obj.data.polygons), low, high, obj.dimensions[:])
    bpy.ops.export_scene.gltf(filepath=str(output / (name+".glb")),export_format="GLB",
                              export_materials="NONE",use_selection=True)


