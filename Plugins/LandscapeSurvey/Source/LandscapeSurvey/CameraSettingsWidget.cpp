#include "CameraSettingsWidget.h"
#include "ImperialCameraSettings.h"
#include "LandscapeTestTools.h"
#include "Components/Border.h"
#include "Components/CanvasPanel.h"
#include "Components/CanvasPanelSlot.h"
#include "Components/Slider.h"
#include "Components/TextBlock.h"
#include "Components/VerticalBox.h"
#include "Components/VerticalBoxSlot.h"
#include "Blueprint/WidgetTree.h"
#include "GameFramework/PlayerController.h"
#include "InputCoreTypes.h"

void ULandscapeCameraSettingsWidget::NativeOnInitialized()
{
    Super::NativeOnInitialized();
    SetIsFocusable(true);

    UCanvasPanel* Canvas = WidgetTree->ConstructWidget<UCanvasPanel>(UCanvasPanel::StaticClass(), TEXT("SettingsCanvas"));
    WidgetTree->RootWidget = Canvas;

    UBorder* Panel = WidgetTree->ConstructWidget<UBorder>(UBorder::StaticClass(), TEXT("SettingsPanel"));
    Panel->SetBrushColor(FLinearColor(0.035f, 0.045f, 0.055f, 0.94f));
    Panel->SetPadding(FMargin(28.0f, 22.0f));
    UCanvasPanelSlot* PanelSlot = Canvas->AddChildToCanvas(Panel);
    PanelSlot->SetAnchors(FAnchors(0.5f, 0.5f));
    PanelSlot->SetAlignment(FVector2D(0.5f, 0.5f));
    PanelSlot->SetSize(FVector2D(560.0f, 220.0f));

    UVerticalBox* Box = WidgetTree->ConstructWidget<UVerticalBox>(UVerticalBox::StaticClass(), TEXT("SettingsItems"));
    Panel->SetContent(Box);

    UTextBlock* Title = WidgetTree->ConstructWidget<UTextBlock>(UTextBlock::StaticClass(), TEXT("SettingsTitle"));
    Title->SetText(FText::FromString(TEXT("Настройки камеры")));
    FSlateFontInfo TitleFont = Title->GetFont();
    TitleFont.Size = 20;
    Title->SetFont(TitleFont);
    Title->SetColorAndOpacity(FSlateColor(FLinearColor::White));
    Box->AddChildToVerticalBox(Title)->SetPadding(FMargin(0.0f, 0.0f, 0.0f, 18.0f));

    SensitivityLabel = WidgetTree->ConstructWidget<UTextBlock>(UTextBlock::StaticClass(), TEXT("SensitivityLabel"));
    FSlateFontInfo LabelFont = SensitivityLabel->GetFont();
    LabelFont.Size = 16;
    SensitivityLabel->SetFont(LabelFont);
    Box->AddChildToVerticalBox(SensitivityLabel)->SetPadding(FMargin(0.0f, 0.0f, 0.0f, 8.0f));

    SensitivitySlider = WidgetTree->ConstructWidget<USlider>(USlider::StaticClass(), TEXT("SensitivitySlider"));
    SensitivitySlider->SetMinValue(0.0f);
    SensitivitySlider->SetMaxValue(1.0f);
    SensitivitySlider->SetStepSize(0.01f);
    SensitivitySlider->OnValueChanged.AddDynamic(this, &ULandscapeCameraSettingsWidget::HandleSensitivityChanged);
    Box->AddChildToVerticalBox(SensitivitySlider)->SetPadding(FMargin(0.0f, 0.0f, 0.0f, 16.0f));

    UTextBlock* Hint = WidgetTree->ConstructWidget<UTextBlock>(UTextBlock::StaticClass(), TEXT("SettingsHint"));
    Hint->SetText(FText::FromString(TEXT("Изменение применяется сразу и сохраняется. Стрелки или ползунок — настройка; Esc — закрыть")));
    FSlateFontInfo HintFont = Hint->GetFont();
    HintFont.Size = 12;
    Hint->SetFont(HintFont);
    Hint->SetAutoWrapText(true);
    Hint->SetColorAndOpacity(FSlateColor(FLinearColor(0.75f, 0.78f, 0.82f, 1.0f)));
    Box->AddChildToVerticalBox(Hint);

    const UImperialCameraSettings* Settings = Cast<UImperialCameraSettings>(UGameUserSettings::GetGameUserSettings());
    const float Percent = Settings ? Settings->GetCameraMoveSensitivityPercent() : 100.0f;
    SensitivitySlider->SetValue((Percent - 25.0f) / 275.0f);
    RefreshSensitivityLabel(Percent);
}

void ULandscapeCameraSettingsWidget::NativeConstruct()
{
    Super::NativeConstruct();
    SetKeyboardFocus();
}

void ULandscapeCameraSettingsWidget::HandleSensitivityChanged(float SliderValue)
{
    const float Percent = 25.0f + FMath::Clamp(SliderValue, 0.0f, 1.0f) * 275.0f;
    if (UImperialCameraSettings* Settings = Cast<UImperialCameraSettings>(UGameUserSettings::GetGameUserSettings()))
    {
        Settings->SetCameraMoveSensitivityPercent(Percent);
    }
    RefreshSensitivityLabel(Percent);
}

void ULandscapeCameraSettingsWidget::RefreshSensitivityLabel(float Percent)
{
    if (SensitivityLabel)
    {
        SensitivityLabel->SetText(FText::Format(FText::FromString(TEXT("Чувствительность перемещения: {0}%")), FMath::RoundToInt(Percent)));
    }
}

FReply ULandscapeCameraSettingsWidget::NativeOnKeyDown(const FGeometry& InGeometry, const FKeyEvent& InKeyEvent)
{
    if (InKeyEvent.GetKey() == EKeys::Escape)
    {
        CloseMenu();
        return FReply::Handled();
    }
    if (SensitivitySlider && (InKeyEvent.GetKey() == EKeys::Left || InKeyEvent.GetKey() == EKeys::Right))
    {
        const float Direction = InKeyEvent.GetKey() == EKeys::Right ? 1.0f : -1.0f;
        const float Value = FMath::Clamp(SensitivitySlider->GetValue() + Direction * 0.05f, 0.0f, 1.0f);
        SensitivitySlider->SetValue(Value);
        HandleSensitivityChanged(Value);
        return FReply::Handled();
    }
    return Super::NativeOnKeyDown(InGeometry, InKeyEvent);
}

void ULandscapeCameraSettingsWidget::CloseMenu()
{
    if (APlayerController* PC = GetOwningPlayer())
    {
        if (ALandscapeSurveyPawn* SurveyPawn = Cast<ALandscapeSurveyPawn>(PC->GetPawn()))
        {
            SurveyPawn->SetSettingsMenuOpen(false);
        }
        PC->SetInputMode(FInputModeGameOnly());
        PC->bShowMouseCursor = false;
    }
    RemoveFromParent();
}
