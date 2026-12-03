import unreal

position = unreal.Vector(-420, -470, 310)
target = unreal.Vector(0, 0, 41)
rotation = unreal.MathLibrary.find_look_at_rotation(position, target)
editor = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
editor.set_level_viewport_camera_info(position, rotation)
unreal.log("UE5SANDBOX_VIEWPORT_CAMERA_OK")
