import sys
from pathlib import Path
import unreal as u
u.EditorPythonScripting.set_keep_python_script_alive(True)
levels=u.get_editor_subsystem(u.LevelEditorSubsystem)
world=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
if not world.get_path_name().startswith("/Game/LandscapeTest."):
    assert levels.load_level("/Game/LandscapeTest"), "LandscapeTest did not load"
sys.path.insert(0,str(Path(__file__).parent))
try:
    import inspect_landscape_assets
    inspect_landscape_assets.inspect(u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world())
except Exception as error:
    u.log_warning(f"Landscape asset audit: {error}")
assert u.LandscapeTestTools.start_benchmark_pie(2560,1440), "PIE benchmark could not start"
