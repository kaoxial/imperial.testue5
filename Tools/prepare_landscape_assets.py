import bpy
import math
from pathlib import Path
import random
from tempfile import TemporaryDirectory

source = Path(__file__).parent / "LandscapeSources"
output = source / "Prepared"
output.mkdir(exist_ok=True)

def export(obj, name):
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    bpy.ops.export_scene.gltf(filepath=str(output / (name + ".glb")),
                              export_format="GLB", use_selection=True)

for name in ("Oak", "Birch", "Pine", "Shrub"):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(source / (name + ".glb")))
    meshes = [obj for obj in bpy.context.scene.objects if obj.type == "MESH"]
    bpy.ops.object.select_all(action="DESELECT")
    for obj in meshes:
        matrix = obj.matrix_world.copy()
        obj.parent = None
        obj.matrix_world = matrix
        obj.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    bpy.ops.object.join()
    obj = bpy.context.object
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    bottom = min(v.co.z for v in obj.data.vertices)
    for vertex in obj.data.vertices:
        vertex.co.z -= bottom
    obj.name = name
    with TemporaryDirectory() as texture_dir:
        for index, image in enumerate(list(bpy.data.images)):
            if not len(image.pixels):
                continue
            path = str(Path(texture_dir) / f"{index}_{image.name.rsplit('.',1)[0]}.png")
            color_space = image.colorspace_settings.name
            image.file_format = "PNG"
            image.filepath_raw = path
            image.save()
            replacement = bpy.data.images.load(path, check_existing=False)
            replacement.colorspace_settings.name = color_space
            image.user_remap(replacement)
        export(obj, name)

def plant(name, stems, seed, height, spread, flowers=False):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    rng = random.Random(seed)
    vertices, faces, slots = [], [], []
    palette = [(0.088,0.135,0.026), (0.13,0.189,0.047), (0.17,0.222,0.057),
               (0.205,0.241,0.073), (0.73,0.69,0.32), (0.85,0.81,0.64)]
    for i in range(stems):
        az = rng.uniform(0, math.tau)
        reach = rng.uniform(0.11, 0.79) * spread
        x, y = math.cos(az)*reach, math.sin(az)*reach
        angle = rng.uniform(0, math.tau)
        dx, dy = math.cos(angle), math.sin(angle)
        apex = rng.uniform(.32,1.)*height
        lean = rng.uniform(.13,.5)*apex
        width = rng.uniform(.008,.028) * (.44 if flowers else 1)
        j = len(vertices)
        for t in (0., .45, .78):
            w = width * (1.-t*.82)
            vertices.extend([(x+dx*lean*t*t-dy*w, y+dy*lean*t*t+dx*w, apex*t),
                             (x+dx*lean*t*t+dy*w, y+dy*lean*t*t-dx*w, apex*t)])
        tip = (x+dx*lean,y+dy*lean,apex)
        vertices.append(tip)
        faces.extend([(j,j+1,j+3,j+2),(j+2,j+3,j+5,j+4),(j+4,j+5,j+6)])
        slots.extend([0, rng.randrange(1,3), rng.randrange(1,4)])
        if flowers:
            for k in range(5):
                theta = k*math.tau/5
                q = len(vertices)
                r = rng.uniform(.025,.037)
                vertices.extend([tip,
                    (tip[0]+math.cos(theta-.32)*r,tip[1]+math.sin(theta-.32)*r,apex+.008),
                    (tip[0]+math.cos(theta+.32)*r,tip[1]+math.sin(theta+.32)*r,apex+.011)])
                faces.append((q,q+1,q+2))
                slots.append(4 + i%2)
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(vertices, [], faces)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    for i, rgb in enumerate(palette[:6 if flowers else 4]):
        mat = bpy.data.materials.new(f"{name}_{i}")
        mat.diffuse_color = (*rgb, 1)
        mat.use_nodes = True
        node = mat.node_tree.nodes.get("Principled BSDF")
        node.inputs["Base Color"].default_value = (*rgb, 1)
        node.inputs["Roughness"].default_value = .79
        mesh.materials.append(mat)
    for polygon, slot in zip(mesh.polygons,slots):
        polygon.material_index = slot
    export(obj,name)

plant("MeadowGrass", 24, 304, .42, .53)
plant("TallGrass", 20, 405, .76, .64)
plant("Wildflowers", 8, 521, .52, .47, True)




