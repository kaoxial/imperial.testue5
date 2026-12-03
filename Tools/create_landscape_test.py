import array
import math
from pathlib import Path
import random
import unreal

LEVEL = "/Game/LandscapeTest"
ASSETS = "/Game/LandscapeDemo"
SIDE = 1009
ROOT = Path(unreal.Paths.project_dir()).resolve()
SOURCE = ROOT / "Tools/LandscapeSources"
DIAGNOSTICS = ROOT / "Saved/Diagnostics"
assets = unreal.get_editor_subsystem(unreal.EditorAssetSubsystem)
levels = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
editor = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
asset_tools = unreal.AssetToolsHelpers.get_asset_tools()
edit = unreal.MaterialEditingLibrary

def smooth(a, b, x):
    t = min(1.0, max(0.0, (x-a)/(b-a)))
    return t*t*(3-2*t)

def road_y(x):
    return -200+115*math.sin((x+570)/210)+42*math.sin((x+550)/95)

def pond_radius(x,y):
    angle = math.atan2((y-190)/95, (x+160)/145)
    return math.hypot((x+160)/145,(y-190)/95)/(1+.095*math.sin(angle*3)+.06*math.cos(angle*5))

def hill(x,y,cx,cy,rx,ry,z):
    return math.exp(-((x-cx)/rx)**2-((y-cy)/ry)**2)*z

def height(x,y):
    h = (9 + 8*math.sin((x+y*.38)/236) + 4.5*math.cos((y-x*.12)/137)
         + 1.15*math.sin(x/54+y/66) + .57*math.cos(y/32-x/48)
         + hill(x,y,-500,395,340,330,49) + hill(x,y,615,635,450,300,67)
         + hill(x,y,570,-450,460,380,57) + hill(x,y,-850,-650,240,310,30)
         + hill(x,y,160,-710,290,290,23))
    r=pond_radius(x,y)
    bowl=-9+9*r*r+0.55*math.sin(x/21)*math.sin(y/19)
    mix=smooth(.98,1.53,r)
    h=bowl*(1-mix)+h*mix
    return h - .26*(1-smooth(2.,4.5,abs(y-road_y(x))))

def raw_heightmap():
    path=DIAGNOSTICS / "LandscapeHeight.r16"
    if not path.exists():
        samples=array.array("H")
        for iy in range(SIDE):
            y=(2000.0*iy)/(SIDE-1)-1000.0
            samples.extend(max(0,min(65535,round(32768+128*height((2000.0*ix)/(SIDE-1)-1000.0,y)))) for ix in range(SIDE))
        with path.open("wb") as file:
            samples.tofile(file)
    return path

def imported(source,destination,kind):
    task=unreal.AssetImportTask()
    for key,value in dict(filename=str(source),destination_path=destination,automated=True,save=True,replace_existing=True).items():
        task.set_editor_property(key,value)
    asset_tools.import_asset_tasks([task])
    for path in task.get_editor_property("imported_object_paths"):
        obj=unreal.load_asset(path)
        if isinstance(obj,kind):
            return obj
    raise RuntimeError(f"No {kind} imported from {source}: {task.imported_object_paths}")

def new_material(name):
    existing = assets.load_asset(f"{ASSETS}/{name}") if assets.does_asset_exist(f"{ASSETS}/{name}") else None
    if existing:
        edit.delete_all_material_expressions(existing)
        return existing
    return asset_tools.create_asset(name,ASSETS,unreal.Material,unreal.MaterialFactoryNew())

def constant(mat, value, prop):
    node=edit.create_material_expression(mat,unreal.MaterialExpressionConstant,-400,200)
    node.set_editor_property("r",value)
    assert edit.connect_material_property(node,"",prop)

def custom(mat, name, inputs, code, target, out_type):
    node=edit.create_material_expression(mat,unreal.MaterialExpressionCustom,-160,0)
    node.set_editor_property("description",name)
    node.set_editor_property("code",code)
    node.set_editor_property("output_type",out_type)
    pins = []
    for key, _ in inputs:
        pin = unreal.CustomInput()
        pin.set_editor_property("input_name", key)
        pins.append(pin)
    node.set_editor_property("inputs", pins)
    for k,v in inputs:
        assert edit.connect_material_expressions(v,"",node,k),k
    assert edit.connect_material_property(node,"",target),target
    return node

def tex_node(mat, texture, is_normal=False):
    node = edit.create_material_expression(mat,unreal.MaterialExpressionTextureObject,-500,0)
    node.set_editor_property("texture",texture)
    if is_normal:
        node.set_editor_property("sampler_type",unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL)
    return node

ROAD = """
float2 p=P.xy*0.01;
float travel=-200+115*sin((p.x+570)/210)+42*sin((p.x+550)/95);
float distanceFromRoad=abs(p.y-travel+0.19*sin(p.x*1.1)+0.17*cos(p.x*2.7));
float shoulder=1-smoothstep(2.4,4.0,distanceFromRoad);
float rut=1-smoothstep(0.20,0.57,abs(distanceFromRoad-1.10));
float2 dirtUv=p/2.1;
"""
def terrain_material():
    def material_texture(group,suffix,normal=False):
        file=next((SOURCE/group).glob(f"*_{suffix}.jpg"))
        path=f"{ASSETS}/Textures/{file.stem}"
        obj=assets.load_asset(path) if assets.does_asset_exist(path) else imported(file,f"{ASSETS}/Textures",unreal.Texture2D)
        if normal and (obj.get_editor_property("compression_settings") != unreal.TextureCompressionSettings.TC_NORMALMAP or obj.get_editor_property("srgb")):
            obj.set_editor_property("compression_settings",unreal.TextureCompressionSettings.TC_NORMALMAP)
            obj.set_editor_property("srgb",False)
            assert assets.save_loaded_asset(obj)
        return obj
    material=new_material("M_Countryside")
    world=edit.create_material_expression(material,unreal.MaterialExpressionWorldPosition,-600,-100)
    grass=tex_node(material,material_texture("Ground037","Color"))
    dirt=tex_node(material,material_texture("Ground078","Color"))
    grass_n=tex_node(material,material_texture("Ground037","NormalDX",True),True)
    dirt_n=tex_node(material,material_texture("Ground078","NormalDX",True),True)
    custom(material,"Grassy meadow and weathered tracks",[("P",world),("Grass",grass),("Dirt",dirt)],
        ROAD+"""
        float patch=0.46+0.23*sin(p.x*.018+p.y*.029)+0.20*cos(p.x*.041-p.y*.021)
                        +0.11*sin(p.y*.117)*cos(p.x*.089);
        float2 slowUv=mul(float2x2(.84,-.54,.54,.84),p)/7.6;
        float3 green=lerp(Texture2DSample(Grass,GrassSampler,p/2.9).rgb,
                          Texture2DSample(Grass,GrassSampler,slowUv).rgb,.36);
        float meadow = saturate(patch + .33*sin(p.x*.008-p.y*.011) - .21*cos(p.y*.014));
        green *= lerp(float3(.22,.38,.26),float3(.64,.74,.51),meadow);
        float3 soil=Texture2DSample(Dirt,DirtSampler,dirtUv).rgb*float3(.76,.80,.82);
        float3 track=soil*(.90+.32*rut);
        float verge=smoothstep(.55,1.16,distanceFromRoad)*(1-smoothstep(1.38,1.93,distanceFromRoad));
        return lerp(green,lerp(track,green,.14*verge),shoulder);
        """,unreal.MaterialProperty.MP_BASE_COLOR,unreal.CustomMaterialOutputType.CMOT_FLOAT3)
    custom(material,"Fine soil and turf relief",[("P",world),("GrassNormal",grass_n),("DirtNormal",dirt_n)],
        ROAD+"""
        float3 g=UnpackNormalMap(Texture2DSample(GrassNormal,GrassNormalSampler,p/2.9)).xyz;
        float3 d=UnpackNormalMap(Texture2DSample(DirtNormal,DirtNormalSampler,dirtUv)).xyz;
        return normalize(lerp(float3(0,0,1),lerp(g,d,shoulder),.61));
        """,unreal.MaterialProperty.MP_NORMAL,unreal.CustomMaterialOutputType.CMOT_FLOAT3)
    constant(material,.84,unreal.MaterialProperty.MP_ROUGHNESS)
    edit.recompile_material(material)
    assert assets.save_loaded_asset(material)
    return material

def water_material():
    material=new_material("M_Pond")
    world=edit.create_material_expression(material,unreal.MaterialExpressionWorldPosition,-600,-100)
    time=edit.create_material_expression(material,unreal.MaterialExpressionTime,-600,80)
    custom(material,"Pond ripples",[("P",world),("T",time)],"""
        float2 p=P.xy*.01;
        float a=sin(dot(p,float2(4.4,2.1))+T*2.1);
        float b=cos(dot(p,float2(-5.4,4.9))-T*1.65);
        float c=sin(dot(p,float2(.91,-1.7))+T*.55);
        return normalize(float3(.046*a+.025*b+.025*c,.041*b+.028*a-.021*c,1.0));
        """,unreal.MaterialProperty.MP_NORMAL,unreal.CustomMaterialOutputType.CMOT_FLOAT3)
    custom(material,"Shallow and deep water",[("P",world)],"""
        float2 q=(P.xy*.01-float2(-160,190))/float2(145,95);
        return lerp(float3(.012,.036,.034),float3(.084,.119,.078),smoothstep(.49,1.04,length(q)));
        """,unreal.MaterialProperty.MP_BASE_COLOR,unreal.CustomMaterialOutputType.CMOT_FLOAT3)
    constant(material,.13,unreal.MaterialProperty.MP_ROUGHNESS)
    constant(material,.80,unreal.MaterialProperty.MP_METALLIC)
    edit.recompile_material(material)
    assert assets.save_loaded_asset(material)
    return material

def spawn(cls,label,loc=(0,0,0),rot=(0,0,0)):
    actor=actors.spawn_actor_from_class(cls,unreal.Vector(*loc),unreal.Rotator(pitch=rot[0],yaw=rot[1],roll=rot[2]))
    assert actor,label
    actor.set_actor_label(label)
    return actor

def setprop(obj,key,value):
    try:
        obj.set_editor_property(key,value)
    except Exception as error:
        unreal.log_warning(f"{key}: {error}")

def atmosphere():
    sun=spawn(unreal.DirectionalLight,"Daylight | directional sun",rot=(-36,-31,0))
    lc=sun.get_editor_property("light_component")
    for key,value in dict(intensity=6.5,atmosphere_sun_light=True,light_source_angle=1.6,use_temperature=True,temperature=5750.).items():
        setprop(lc,key,value)
    sky=spawn(unreal.SkyLight,"Ambient skylight")
    sc=sky.get_component_by_class(unreal.SkyLightComponent)
    setprop(sc,"mobility",unreal.ComponentMobility.MOVABLE)
    setprop(sc,"real_time_capture",True)
    setprop(sc,"intensity",1.14)
    spawn(unreal.SkyAtmosphere,"Sky atmosphere")
    fog=spawn(unreal.ExponentialHeightFog,"Valley haze",loc=(0,0,-200))
    fc=fog.get_component_by_class(unreal.ExponentialHeightFogComponent)
    for key,value in dict(fog_density=.014,fog_height_falloff=.12,enable_volumetric_fog=True).items():
        setprop(fc,key,value)
    clouds=spawn(unreal.VolumetricCloud,"Volumetric cumulus")
    cc=clouds.get_component_by_class(unreal.VolumetricCloudComponent)
    cloudmat=unreal.load_asset("/Engine/EngineSky/VolumetricClouds/m_SimpleVolumetricCloud_Inst")
    assert cloudmat
    for key,value in dict(material=cloudmat,layer_bottom_altitude=1.35,layer_height=2.1,
                          tracing_max_distance=65.,view_sample_count_scale=.68).items():
        setprop(cc,key,value)

def vegetation_mesh(name):
    directory=f"{ASSETS}/Vegetation/{name}"
    objects=assets.list_assets(directory, recursive=True) if assets.does_directory_exist(directory) else []
    mesh=next((m for path in objects if isinstance(m:=unreal.load_asset(path),unreal.StaticMesh)),None)
    if not mesh:
        mesh=imported(SOURCE/"Prepared"/f"{name}.glb",directory,unreal.StaticMesh)
    use_nanite = name in ("Oak", "Birch", "Pine", "Shrub")
    settings = mesh.get_editor_property("nanite_settings")
    settings.set_editor_property("enabled", use_nanite)
    mesh.set_editor_property("nanite_settings", settings)
    assert assets.save_loaded_asset(mesh)
    for slot in mesh.get_editor_property("static_materials"):
        mat = slot.get_editor_property("material_interface")
        if isinstance(mat, unreal.MaterialInstanceConstant):
            edit.set_material_usage_override(mat, unreal.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES)
            if use_nanite:
                edit.set_material_usage_override(mat, unreal.MaterialUsage.MATUSAGE_NANITE)
            assert assets.save_loaded_asset(mat)
    return mesh

def place_vegetation():
    meshes={name:vegetation_mesh(name) for name in ("Oak","Birch","Pine","Shrub","MeadowGrass","TallGrass","Wildflowers")}
    rng=random.Random(582408)
    groups={}
    def place(name,x,y,width,zscale=None):
        tile=(math.floor(x/200),math.floor(y/200))
        angle=rng.uniform(-180,180)
        loc=unreal.Vector(x*100,y*100,height(x,y)*100-8)
        scale=unreal.Vector(width*rng.uniform(.91,1.11),width*rng.uniform(.91,1.11),zscale or width)
        trans=unreal.Transform(loc,unreal.Rotator(yaw=angle),scale)
        groups.setdefault((name,*tile),[]).append(trans)
    groves=[(-705,225,230,210),(240,505,360,245),(730,495,210,270),
            (450,-465,270,240),(-735,-510,185,235),(-190,-785,270,115),(775,-95,165,200)]
    def grove(x,y):
        return max(1-math.hypot((x-a)/rx,(y-b)/ry) for a,b,rx,ry in groves)+.13*math.sin(x/62+y/43)+.075*math.sin(y/19-x/34)
    for iy in range(-970,980,11):
        for ix in range(-970,980,11):
            x=ix+rng.uniform(-4.3,4.3); y=iy+rng.uniform(-4.3,4.3)
            r=pond_radius(x,y)
            d=abs(y-road_y(x))
            if r < 1.07 or d < 11:
                continue
            density=grove(x,y)
            if density>0 and rng.random()<.78*smooth(-.04,.46,density):
                index=rng.random()
                name="Oak" if index<.40 else "Birch" if index<.71 else "Pine"
                scale=rng.uniform(1.25,2.72)
                place(name,x,y,scale,scale*rng.uniform(.87,1.2))
            elif (density>-.22 or 1.05<r<1.38 or 12<d<25) and rng.random()<.18:
                place("Shrub",x,y,rng.uniform(.8,2.1))
    # Finish the roadside at higher instance density so ground and aerial views remain usable.
    for y0 in range(-974,975,5):
        for x0 in range(-974,975,5):
            x=x0+rng.uniform(-2.2,2.2); y=y0+rng.uniform(-2.2,2.2)
            d=abs(y-road_y(x)); r=pond_radius(x,y)
            if d<3.6 or r < .91:
                continue
            close=(-820<x<-260 and d<85) or (1.0<r<1.23)
            chance=.65 if close else .21
            patch = .50+.30*math.sin(x/29+y/38)+.20*math.cos(y/18-x/31)
            if rng.random()<chance*(.50+.70*patch):
                name="TallGrass" if (r<1.15 or patch>.72) else "MeadowGrass"
                if rng.random()<.055 and d<105:
                    name="Wildflowers"
                place(name,x,y,rng.uniform(.85,1.7))
    for ix in range(-835,-245):
        for offset in range(4,28):
            x=ix+rng.uniform(-.45,.45)
            for sign in (-1,1):
                y=road_y(x)+sign*(offset+rng.uniform(-.43,.43))
                if rng.random()>.48:
                    continue
                name="MeadowGrass" if rng.random()<.69 else "TallGrass"
                if rng.random()<.064:
                    name="Wildflowers"
                place(name,x,y,rng.uniform(.65,1.38))
    counts={}
    for (name,tx,ty), transforms in groups.items():
        batch=spawn(unreal.LandscapeScatterBatch,f"{name} [{tx},{ty}]")
        trees=name in ("Oak","Birch","Pine")
        end=180000 if trees else 45000 if name=="Shrub" else 11500 if name=="Wildflowers" else 18500
        batch.populate(meshes[name],transforms,int(end*.72),end,trees)
        counts[name]=counts.get(name,0)+len(transforms)
    unreal.log(f"LANDSCAPE_SCATTER {counts}")

def main():
    ground=terrain_material()
    water=water_material()
    if assets.does_asset_exist(LEVEL):
        assert levels.load_level(LEVEL)
    else:
        assert levels.new_level(LEVEL)
    assert not any(a.get_actor_label()=="Native landscape | 2000 x 2000 m" for a in actors.get_all_level_actors())
    heightfile=raw_heightmap()
    world=editor.get_editor_world()
    land=unreal.LandscapeTestTools.import_survey_landscape(world,str(heightfile),ground)
    assert land,"Native landscape creation failed"
    land.set_actor_label("Native landscape | 2000 x 2000 m")
    pond=spawn(unreal.StaticMeshActor,"Pond surface",(-16000,19000,-57))
    component=pond.get_editor_property("static_mesh_component")
    component.set_static_mesh(unreal.load_asset("/Engine/BasicShapes/Plane"))
    component.set_material(0,water)
    pond.set_actor_scale3d(unreal.Vector(320,218,1))
    atmosphere()
    place_vegetation()
    player=spawn(unreal.PlayerStart,"Landscape survey spawn",(-56000,-20200,(height(-560,-202)+1.9)*100),rot=(0,0,23))
    default=unreal.load_class(None,"/Script/LandscapeSurvey.LandscapeSurveyGameMode")
    assert default
    settings = unreal.find_object(None, world.get_path_name() + ":PersistentLevel.WorldSettings")
    if not settings:
        settings = next((candidate for candidate in unreal.ObjectIterator(unreal.WorldSettings)
                         if candidate.get_path_name().startswith(world.get_path_name() + ":")), None)
    assert settings, "LandscapeTest world settings not found"
    settings.set_editor_property("default_game_mode",default)
    p=unreal.Vector(-82500,-68000,51000)
    editor.set_level_viewport_camera_info(p,unreal.MathLibrary.find_look_at_rotation(p,unreal.Vector(-12000,5000,3500)))
    actors.clear_actor_selection_set()
    assert levels.save_current_level()
    unreal.log(f"LANDSCAPE_TEST_OK {LEVEL}")

if __name__ == "__main__":
    main()
