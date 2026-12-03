# LandscapeTest

Open `/Game/LandscapeTest` in UE5Sandbox and choose Play or launch the map as a standalone game.

- WASD moves the survey camera. Mouse looks around.
- Q and E descend and ascend. The mouse wheel changes speed and Shift accelerates.
- F1 returns to the ground viewpoint. F2 jumps to the aerial viewpoint.
- F3 or Esc opens camera settings; use the slider or Left/Right arrows to change movement sensitivity from 25% to 300%. The value is applied and saved immediately; Esc closes the panel.

The 2 km × 2 km Landscape uses a deterministic heightfield. Run the initial generation, then prepare the scanned grass and backdrop in Blender and run the refinement with `RunLandscapeGeneration.ps1 -ScriptName upgrade_landscape_grass.py`. Run `optimize_landscape_foliage.py` in the editor after regenerating the level to restore the configured foliage LODs and culling distances. `Tools/create_landscape_test.py` generates the map, materials and spatially grouped foliage in the Unreal Python commandlet. `Tools/prepare_landscape_assets.py` prepares the source models with Blender. The `LandscapeSurvey` plugin provides native landscape import, instanced placement, the survey camera and the optional `-LandscapeBench` benchmark.

## Asset sources

- ambientCG Ground 037 and Ground 078, CC0. [Ground 037](https://ambientcg.com/view?id=Ground037) · [Ground 078](https://ambientcg.com/view?id=Ground078)
- TerrainTale Oak, Birch, Pine and Bush Leafy A, CC0. [Oak](https://terraintale.com/library/realistic-surfaces/oak-tree) · [Birch](https://terraintale.com/library/realistic-surfaces/birch-tree) · [Pine](https://terraintale.com/library/realistic-surfaces/pine-tree) · [Shrub](https://terraintale.com/library/realistic-surfaces/bush-leafy-a)
- Meadow grass uses two models by Rico Cilliers and Rob Tuytel with 1K textures, CC0. [Grass Medium 01](https://polyhaven.com/a/grass_medium_01) · [Grass Medium 02](https://polyhaven.com/a/grass_medium_02)
- Wildflowers are generated with Blender. The distant hills form the backdrop outside the playable Landscape.
- Volumetric clouds use the volumetric cloud material included with Unreal Engine.
- The 300 idle infantry placeholders use Epic's mannequin and `ThirdPersonIdle` assets installed with Unreal Engine 5.8. They remain subject to the Unreal Engine EULA.

## Performance verification

`Tools/MeasureLandscape.ps1 -Label <unique-label>` runs the standalone camera benchmark at native 2560 × 1440. Use `-Mode Editor` for a floating PIE session at the same render-buffer size, `-Flight` to add a moving camera pass, or `-LeaveRunning` to keep the benchmark session open for free camera use afterward.

Each run outputs frame timings, Windows GPU-memory samples, Unreal's renderer resource report and screenshots under `Saved/Diagnostics/<unique-label>`. The system-wide peak includes background applications. Requested or reserved GPU address space in the renderer report can exceed the physical allocation and should be read separately.

The rendering defaults retain Nanite for trees, Virtual Shadow Maps and Lumen diffuse GI. They use a 128 MiB Nanite streaming pool, a 1024-page shadow pool, Lumen Irradiance Volume, screen-space reflections and a 768 MiB texture-streaming pool constrained by VRAM. Ground and foliage texture dimensions are retained. The surveyed grass and bush meshes use conventional LODs.
