#pragma once

#include "CoreMinimal.h"
#include "Blueprint/UserWidget.h"
#include "CameraSettingsWidget.generated.h"

class USlider;
class UTextBlock;

UCLASS()
class LANDSCAPESURVEY_API ULandscapeCameraSettingsWidget : public UUserWidget
{
    GENERATED_BODY()

public:
    virtual void NativeOnInitialized() override;
    virtual void NativeConstruct() override;
    void CloseMenu();

protected:
    virtual FReply NativeOnKeyDown(const FGeometry& InGeometry, const FKeyEvent& InKeyEvent) override;

private:
    UFUNCTION()
    void HandleSensitivityChanged(float SliderValue);

    void RefreshSensitivityLabel(float Percent);

    UPROPERTY(Transient)
    TObjectPtr<USlider> SensitivitySlider;

    UPROPERTY(Transient)
    TObjectPtr<UTextBlock> SensitivityLabel;
};
