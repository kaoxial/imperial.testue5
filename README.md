# imperial.testue5

A standalone Unreal Engine 5.8 project for testing a 2 km × 2 km European countryside landscape and rendering performance. This repository is separate from the Godot game Imperial.

## Open the project

1. Install Unreal Engine 5.8 (the project was tested with 5.8.4).
2. Open `UE5Sandbox.uproject` in Unreal Editor and allow the project modules and assets to build/import.
3. Open `/Game/LandscapeTest` and press Play.

The landscape camera uses WASD and mouse look; Q/E change altitude, the mouse wheel changes movement speed, Shift accelerates, and F1/F2 select ground/aerial viewpoints.

## Source and benchmark notes

See [`Tools/LandscapeTest.md`](Tools/LandscapeTest.md) for asset credits and licenses, generation steps, the LandscapeSurvey plugin, and performance measurement instructions. The source models and texture sets are in `Tools/LandscapeSources`. Generated Unreal build output, editor caches, and local benchmark captures are intentionally excluded.
