import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
import create_landscape_test as scene

scene.terrain_material()
scene.water_material()
for name in ("Oak","Birch","Pine","Shrub","MeadowGrass","TallGrass","Wildflowers"):
    scene.vegetation_mesh(name)
scene.unreal.log("LANDSCAPE_TEST_OK Material and mesh refinement")
