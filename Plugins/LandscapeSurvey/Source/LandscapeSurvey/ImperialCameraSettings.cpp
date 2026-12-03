#include "ImperialCameraSettings.h"

void UImperialCameraSettings::SetCameraMoveSensitivityPercent(float Value)
{
    CameraMoveSensitivityPercent = FMath::Clamp(Value, 25.0f, 300.0f);
    SaveSettings();
}
