#include "LandscapeTestTools.h"
#include "CameraSettingsWidget.h"
#include "ImperialCameraSettings.h"
#include "InfantryRegiment.h"
#include "Camera/CameraComponent.h"
#include "Components/HierarchicalInstancedStaticMeshComponent.h"
#include "Components/InputComponent.h"
#include "Engine/GameViewportClient.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "Blueprint/UserWidget.h"
#include "HAL/PlatformTime.h"
#include "InputCoreTypes.h"
#include "Landscape.h"
#include "LandscapeEditTypes.h"
#include "EngineUtils.h"
#include "Misc/CommandLine.h"
#include "Misc/FileHelper.h"
#include "Misc/Parse.h"
#include "Misc/Paths.h"
#include "UnrealClient.h"
#include "Slate/SceneViewport.h"
#include "TimerManager.h"
#include "HAL/IConsoleManager.h"

static FCollisionQueryParams MakeLandscapeTraceParams(const UWorld* World)
{
    FCollisionQueryParams Params(SCENE_QUERY_STAT(SurveyLandscapeGround), true);
    for (TActorIterator<AActor> ActorIt(World); ActorIt; ++ActorIt)
    {
        if (!ActorIt->IsA<ALandscape>()) Params.AddIgnoredActor(*ActorIt);
    }
    return Params;
}

#if WITH_EDITOR
#include "Editor.h"
#include "PlayInEditorDataTypes.h"
#include "Settings/LevelEditorPlaySettings.h"
#endif

ALandscapeScatterBatch::ALandscapeScatterBatch()
{
    Foliage = CreateDefaultSubobject<UHierarchicalInstancedStaticMeshComponent>(TEXT("Foliage"));
    SetRootComponent(Foliage);
    Foliage->SetMobility(EComponentMobility::Static);
    Foliage->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    Foliage->SetCanEverAffectNavigation(false);
}

void ALandscapeScatterBatch::Populate(UStaticMesh* Mesh, const TArray<FTransform>& Instances,
                                      int32 StartCullCm, int32 EndCullCm, bool CastShadows)
{
    Foliage->SetStaticMesh(Mesh);
    Foliage->SetCullDistances(StartCullCm, EndCullCm);
    Foliage->SetCastShadow(CastShadows);
    Foliage->ClearInstances();
    Foliage->AddInstances(Instances, false, false, false);
}

AActor* ULandscapeTestTools::ImportSurveyLandscape(const UObject* WorldContext, const FString& RawPath,
                                                   UMaterialInterface* TerrainMaterial)
{
#if WITH_EDITOR
    constexpr int32 Quads = 1008;
    constexpr int32 Side = Quads + 1;
    UWorld* World = WorldContext ? WorldContext->GetWorld() : nullptr;
    TArray<uint8> Bytes;
    if (!World || !FFileHelper::LoadFileToArray(Bytes, *RawPath) || Bytes.Num() != Side * Side * 2)
    {
        return nullptr;
    }
    const double Grid = 200000.0 / Quads;
    ALandscape* Terrain = World->SpawnActor<ALandscape>(FVector(-100000, -100000, 0), FRotator::ZeroRotator);
    if (!Terrain)
    {
        return nullptr;
    }
    Terrain->SetActorScale3D(FVector(Grid, Grid, 100.0));
    Terrain->LandscapeMaterial = TerrainMaterial;
    TMap<FGuid, TArray<uint16>> Heights;
    TArray<uint16>& Samples = Heights.Add(FGuid());
    Samples.SetNumUninitialized(Side * Side);
    FMemory::Memcpy(Samples.GetData(), Bytes.GetData(), Bytes.Num());
    TMap<FGuid, TArray<FLandscapeImportLayerInfo>> Layers;
    Layers.Add(FGuid());
    Terrain->Import(FGuid::NewGuid(), 0, 0, Quads, Quads, 2, 63, Heights, *RawPath,
                    Layers, ELandscapeImportAlphamapType::Additive, {});
    Terrain->RegisterAllComponents();
    Terrain->PostEditChange();
    Terrain->MarkPackageDirty();
    return Terrain;
#else
    return nullptr;
#endif
}

bool ULandscapeTestTools::StartBenchmarkPIE(int32 Width, int32 Height)
{
#if WITH_EDITOR
    if (!GEditor || GEditor->PlayWorld || !FParse::Param(FCommandLine::Get(), TEXT("LandscapeBench")))
    {
        return false;
    }
    ULevelEditorPlaySettings* PlaySettings = GetMutableDefault<ULevelEditorPlaySettings>();
    PlaySettings->NewWindowWidth = Width;
    PlaySettings->NewWindowHeight = Height;
    FRequestPlaySessionParams Params;
    Params.EditorPlaySettings = PlaySettings;
    Params.bAllowOnlineSubsystem = false;
    GEditor->RequestPlaySession(Params);
    return true;
#else
    return false;
#endif
}

ALandscapeSurveyPawn::ALandscapeSurveyPawn()
{
    PrimaryActorTick.bCanEverTick = true;
    Camera = CreateDefaultSubobject<UCameraComponent>(TEXT("SurveyCamera"));
    SetRootComponent(Camera);
    Camera->SetFieldOfView(75.0f);
}

void ALandscapeSurveyPawn::BeginPlay()
{
    Super::BeginPlay();
    Benchmark = FParse::Param(FCommandLine::Get(), TEXT("LandscapeBench"));
    StageStart = FPlatformTime::Seconds();
    GroundView();
}

void ALandscapeSurveyPawn::SetupPlayerInputComponent(UInputComponent* Input)
{
    Super::SetupPlayerInputComponent(Input);
    Input->BindKey(EKeys::F1, IE_Pressed, this, &ALandscapeSurveyPawn::GroundView);
    Input->BindKey(EKeys::F2, IE_Pressed, this, &ALandscapeSurveyPawn::AerialView);
    Input->BindKey(EKeys::F3, IE_Pressed, this, &ALandscapeSurveyPawn::ToggleSettingsMenu);
    Input->BindKey(EKeys::Escape, IE_Pressed, this, &ALandscapeSurveyPawn::ToggleSettingsMenu);
    Input->BindKey(EKeys::MouseScrollUp, IE_Pressed, this, &ALandscapeSurveyPawn::Faster);
    Input->BindKey(EKeys::MouseScrollDown, IE_Pressed, this, &ALandscapeSurveyPawn::Slower);
}

void ALandscapeSurveyPawn::Faster() { Speed = FMath::Min(Speed * 1.5f, 45000.0f); }
void ALandscapeSurveyPawn::Slower() { Speed = FMath::Max(Speed / 1.5f, 90.0f); }

void ALandscapeSurveyPawn::ToggleSettingsMenu()
{
    APlayerController* PC = Cast<APlayerController>(Controller);
    if (!PC) return;

    if (bSettingsMenuOpen)
    {
        if (SettingsMenu) SettingsMenu->CloseMenu();
        return;
    }

    SettingsMenu = CreateWidget<ULandscapeCameraSettingsWidget>(PC, ULandscapeCameraSettingsWidget::StaticClass());
    if (!SettingsMenu) return;
    SettingsMenu->AddToViewport(100);
    FInputModeGameAndUI InputMode;
    InputMode.SetWidgetToFocus(SettingsMenu->TakeWidget());
    InputMode.SetLockMouseToViewportBehavior(EMouseLockMode::DoNotLock);
    PC->SetInputMode(InputMode);
    PC->bShowMouseCursor = true;
    bSettingsMenuOpen = true;
    SmoothedVelocity = FVector::ZeroVector;
}

void ALandscapeSurveyPawn::SetSettingsMenuOpen(bool bOpen)
{
    bSettingsMenuOpen = bOpen;
    if (!bOpen) SettingsMenu = nullptr;
}

void ALandscapeSurveyPawn::SetSurveyPose(const FVector& Position, const FRotator& Rotation)
{
    SetActorLocationAndRotation(Position, Rotation);
    if (Controller)
    {
        Controller->SetControlRotation(Rotation);
    }
}

void ALandscapeSurveyPawn::GroundView()
{
    FVector Position(0, -22000, 310);
    FHitResult Ground;
    if (GetWorld()->LineTraceSingleByChannel(Ground, FVector(Position.X, Position.Y, 120000),
                                            FVector(Position.X, Position.Y, -15000), ECC_Visibility,
                                            MakeLandscapeTraceParams(GetWorld())))
    {
        Position.Z = Ground.Location.Z + 2000.0;
    }
    SetSurveyPose(Position, FRotator(-4.0, 90.0, 0));
}

void ALandscapeSurveyPawn::AerialView()
{
    FVector Position(0, -30000, 10000);
    FHitResult Ground;
    if (GetWorld()->LineTraceSingleByChannel(Ground, FVector(Position.X, Position.Y, 120000),
                                            FVector(Position.X, Position.Y, -15000), ECC_Visibility,
                                            MakeLandscapeTraceParams(GetWorld())))
    {
        Position.Z = Ground.Location.Z + 10000.0;
    }
    SetSurveyPose(Position, FRotator(-18.0, 90.0, 0));
}

void ALandscapeSurveyPawn::Tick(float DeltaSeconds)
{
    Super::Tick(DeltaSeconds);
    if (Benchmark)
    {
        TickBenchmark();
        return;
    }
    if (bSettingsMenuOpen) return;
    APlayerController* PC = Cast<APlayerController>(Controller);
    if (!PC)
    {
        return;
    }
    float DX = 0.0f;
    float DY = 0.0f;
    PC->GetInputMouseDelta(DX, DY);
    FRotator View = GetActorRotation();
    View.Yaw += DX * .12;
    View.Pitch = FMath::ClampAngle(View.Pitch + DY * .12, -89, 89);
    SetActorRotation(View);
    PC->SetControlRotation(View);
    const auto Axis = [PC](FKey Positive, FKey Negative)
    {
        return static_cast<int32>(PC->IsInputKeyDown(Positive)) - static_cast<int32>(PC->IsInputKeyDown(Negative));
    };
    FVector Direction = GetActorForwardVector() * Axis(EKeys::W, EKeys::S)
                      + GetActorRightVector() * Axis(EKeys::D, EKeys::A)
                      + FVector::UpVector * Axis(EKeys::E, EKeys::Q);
    const UImperialCameraSettings* UserSettings = Cast<UImperialCameraSettings>(UGameUserSettings::GetGameUserSettings());
    const float SensitivityScale = UserSettings ? UserSettings->GetCameraMoveSensitivityPercent() / 100.0f : 1.0f;
    const float SprintScale = PC->IsInputKeyDown(EKeys::LeftShift) ? 3.0f : 1.0f;
    const FVector DesiredVelocity = Direction.GetClampedToMaxSize(1.0f) * Speed * SensitivityScale * SprintScale;
    SmoothedVelocity = FMath::VInterpTo(SmoothedVelocity, DesiredVelocity, DeltaSeconds, 8.0f);
    FVector Next = GetActorLocation() + SmoothedVelocity * DeltaSeconds;
    FHitResult Ground;
    if (GetWorld()->LineTraceSingleByChannel(Ground, FVector(Next.X, Next.Y, 120000),
                                            FVector(Next.X, Next.Y, -15000), ECC_Visibility,
                                            MakeLandscapeTraceParams(GetWorld())))
    {
        Next.Z = FMath::Max(Next.Z, Ground.Location.Z + 120.0);
    }
    SetActorLocation(Next);
}

void ALandscapeSurveyPawn::TickBenchmark()
{
    if (PreviousBenchmarkFrame == 0.0 && GetWorld()->WorldType == EWorldType::PIE)
    {
        if (UGameViewportClient* GameViewport = GetWorld()->GetGameViewport())
        {
            if (FSceneViewport* Viewport = GameViewport->GetGameViewport())
            {
                Viewport->SetFixedViewportSize(2560, 1440);
            }
        }
    }

    const double Now = FPlatformTime::Seconds();
    const double T = Now - StageStart;
    const double ElapsedFrame = Now - PreviousBenchmarkFrame;
    PreviousBenchmarkFrame = Now;
    if (Stage == 2)
    {
        const double Progress = FMath::Clamp((T - 10.0) / 12.0, 0.0, 1.0);
        const FVector Position = FMath::Lerp(FVector(-53500, -19000, 3800),
                                            FVector(-8500, 20500, 17100), Progress);
        SetSurveyPose(Position, FRotator(-13.0 - 10.0 * Progress, 43.0, 0));
    }
    if (T > 12.0 && T < 22.0)
    {
        FrameTimes.Add(static_cast<float>(ElapsedFrame * 1000.0));
    }
    if (T >= 22.0 && !FrameTimes.IsEmpty())
    {
        float Sum = 0;
        for (const float Ms : FrameTimes) { Sum += Ms; }
        FrameTimes.Sort();
        const float P99 = FrameTimes[FMath::FloorToInt((FrameTimes.Num() - 1) * .99f)];
        FIntPoint Res(0, 0);
        if (GetWorld()->GetGameViewport() && GetWorld()->GetGameViewport()->Viewport)
        {
            Res = GetWorld()->GetGameViewport()->Viewport->GetSizeXY();
        }
        const TCHAR* Label = Stage == 0 ? TEXT("ground") : (Stage == 1 ? TEXT("aerial") : TEXT("flight"));
        const FString Line = FString::Printf(TEXT("%s,%dx%d,%.2f,%.2f,%d\n"), Label, Res.X, Res.Y,
                                             1000.0f * FrameTimes.Num() / Sum, P99, FrameTimes.Num());
        const FString Dir = FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir() / TEXT("Diagnostics"));
        FFileHelper::SaveStringToFile(Line, *(Dir / TEXT("LandscapePerformance.csv")),
            FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM, &IFileManager::Get(), FILEWRITE_Append);
        FScreenshotRequest::RequestScreenshot(Dir / (FString(TEXT("Landscape_")) + Label + TEXT(".png")), false, false);
        FrameTimes.Reset();
        if (Stage == 0)
        {
            Stage = 1;
            StageStart = FPlatformTime::Seconds();
            // The screenshot is consumed at end of frame, before changing camera pose.
            FTimerHandle Timer;
            GetWorldTimerManager().SetTimer(Timer, this, &ALandscapeSurveyPawn::AerialView, 0.5f, false);
        }
        else if (Stage == 1 && FParse::Param(FCommandLine::Get(), TEXT("LandscapeFlightBench")))
        {
            Stage = 2;
            StageStart = FPlatformTime::Seconds();
        }
        else
        {
            Benchmark = false;
            if (FParse::Param(FCommandLine::Get(), TEXT("LandscapeMemReport")) && GEngine)
            {
                UE_LOG(LogTemp, Display, TEXT("Landscape audit CVars (current render path)"));
                for (const TCHAR* Name : {
                    TEXT("r.ScreenPercentage"), TEXT("r.TextureStreaming"),
                    TEXT("r.Streaming.PoolSize"), TEXT("r.Streaming.LimitPoolSizeToVRAM"),
                    TEXT("r.Nanite"), TEXT("r.Nanite.Streaming.StreamingPoolSize"),
                    TEXT("r.DynamicGlobalIlluminationMethod"), TEXT("r.Lumen.DiffuseIndirect.Allow"),
                    TEXT("r.ReflectionMethod"), TEXT("r.Lumen.Reflections.Allow"),
                    TEXT("r.Shadow.Virtual.Enable"), TEXT("r.Shadow.Virtual.MaxPhysicalPages") })
                {
                    if (const IConsoleVariable* Variable = IConsoleManager::Get().FindConsoleVariable(Name))
                    {
                        UE_LOG(LogTemp, Display, TEXT("Landscape audit: %s=%s"), Name, *Variable->GetString());
                    }
                }
                GEngine->Exec(GetWorld(), TEXT("MemReport -full"));
            }
        }
    }
}

ALandscapeSurveyGameMode::ALandscapeSurveyGameMode()
{
    DefaultPawnClass = ALandscapeSurveyPawn::StaticClass();
}

void ALandscapeSurveyGameMode::BeginPlay()
{
    Super::BeginPlay();
    if (!GetWorld() || !GetWorld()->GetMapName().Contains(TEXT("LandscapeTest"), ESearchCase::IgnoreCase)) return;

    const FTransform FirstTransform(FRotator(0.0f, 0.0f, 0.0f), FVector(-7000.0f, 0.0f, 0.0f));
    if (AInfantryRegiment* First = GetWorld()->SpawnActorDeferred<AInfantryRegiment>(
        AInfantryRegiment::StaticClass(), FirstTransform, nullptr, nullptr, ESpawnActorCollisionHandlingMethod::AlwaysSpawn))
    {
        First->SetRegimentName(FText::FromString(TEXT("Первый пехотный полк")));
        First->FinishSpawning(FirstTransform);
    }
    const FTransform SecondTransform(FRotator(0.0f, 180.0f, 0.0f), FVector(7000.0f, 0.0f, 0.0f));
    if (AInfantryRegiment* Second = GetWorld()->SpawnActorDeferred<AInfantryRegiment>(
        AInfantryRegiment::StaticClass(), SecondTransform, nullptr, nullptr, ESpawnActorCollisionHandlingMethod::AlwaysSpawn))
    {
        Second->SetRegimentName(FText::FromString(TEXT("Второй пехотный полк")));
        Second->FinishSpawning(SecondTransform);
    }
}
