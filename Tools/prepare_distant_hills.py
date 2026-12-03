import ast
import bpy
import math
from pathlib import Path

tools = Path(__file__).parent
tree = ast.parse((tools / "create_landscape_test.py").read_text(encoding="utf-8-sig"))
functions = {"height", "hill", "smooth", "pond_radius", "road_y"}
height_code = ast.Module(body=[node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name in functions], type_ignores=[])
namespace = {"math": math}
exec(compile(height_code, "landscape heights", "exec"), namespace)
height = namespace["height"]
smooth = namespace["smooth"]
bpy.ops.wm.read_factory_settings(use_empty=True)
coords = list(range(-6000,-1000,50)) + list(range(-1000,1001,25)) + list(range(1050,6001,50))
vertices = []
indices = {}
faces = []
for j,y in enumerate(coords):
    for i,x in enumerate(coords):
        d = max(abs(x),abs(y))
        if d < 875:
            continue
        extra = (60 + 35*math.sin(x/388 + y/230) + 52*math.cos(y/550-x/760)
                 + 42*math.sin(x/590-y/375) + 45*math.cos(x/910+y/720))
        z = height(x,y) + extra*smooth(1000,2250,d) - 12*(1-smooth(1000,1210,d)) - 0.045
        indices[i,j] = len(vertices)
        # Interchange converts glTF's handedness while importing into UE.
        vertices.append((x,-y,z))
for j in range(len(coords)-1):
    for i in range(len(coords)-1):
        keys = ((i,j),(i,j+1),(i+1,j+1),(i+1,j))
        if all(key in indices for key in keys):
            faces.append(tuple(indices[key] for key in keys))
mesh = bpy.data.meshes.new("DistantHills")
mesh.from_pydata(vertices,[],faces)
mesh.update()
for polygon in mesh.polygons:
    polygon.use_smooth=True
obj = bpy.data.objects.new("DistantHills",mesh)
bpy.context.collection.objects.link(obj)
obj.select_set(True)
bpy.context.view_layer.objects.active=obj
bpy.ops.export_scene.gltf(filepath=str(tools/"LandscapeSources/Prepared/DistantHills.glb"),
                           export_format="GLB",export_materials="NONE",use_selection=True)

