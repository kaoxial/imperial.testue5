#pragma once

#include "CoreMinimal.h"
#include "GameFramework/GameUserSettings.h"
#include "ImperialCameraSettings.generated.h"

UCLASS(Config=GameUserSettings)
class LANDSCAPESURVEY_API UImperialCameraSettings : public UGameUserSettings
{
    GENERATED_BODY()

public:
    UPROPERTY(Config, EditAnywhere, BlueprintReadOnly, Category="Camera", meta=(ClampMin="25.0", ClampMax="300.0", UIMin="25.0", UIMax="300.0"))
    float CameraMoveSensitivityPercent = 100.0f;

    UFUNCTION(BlueprintPure, Category="Camera")
    float GetCameraMoveSensitivityPercent() const { return FMath::Clamp(CameraMoveSensitivityPercent, 25.0f, 300.0f); }

    UFUNCTION(BlueprintCallable, Category="Camera")
    void SetCameraMoveSensitivityPercent(float Value);
};
