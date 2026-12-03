#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "GameFramework/GameModeBase.h"
#include "GameFramework/Pawn.h"
#include "LandscapeTestTools.generated.h"

class UCameraComponent;
class UHierarchicalInstancedStaticMeshComponent;
class ULandscapeCameraSettingsWidget;

UCLASS()
class LANDSCAPESURVEY_API ALandscapeScatterBatch : public AActor
{
    GENERATED_BODY()

public:
    ALandscapeScatterBatch();

    UFUNCTION(BlueprintCallable, Category = "Landscape Test")
    void Populate(UStaticMesh* Mesh, const TArray<FTransform>& Instances,
                  int32 StartCullCm, int32 EndCullCm, bool CastShadows);

private:
    UPROPERTY(VisibleAnywhere, Category = "Landscape Test")
    TObjectPtr<UHierarchicalInstancedStaticMeshComponent> Foliage;
};

UCLASS()
class LANDSCAPESURVEY_API ULandscapeTestTools : public UObject
{
    GENERATED_BODY()

public:
    UFUNCTION(BlueprintCallable, Category = "Landscape Test")
    static AActor* ImportSurveyLandscape(const UObject* WorldContext, const FString& RawPath,
                                         UMaterialInterface* TerrainMaterial);

    UFUNCTION(BlueprintCallable, Category = "Landscape Test")
    static bool StartBenchmarkPIE(int32 Width, int32 Height);
};

UCLASS()
class LANDSCAPESURVEY_API ALandscapeSurveyPawn : public APawn
{
    GENERATED_BODY()

public:
    ALandscapeSurveyPawn();
    virtual void BeginPlay() override;
    virtual void Tick(float DeltaSeconds) override;
    virtual void SetupPlayerInputComponent(UInputComponent* Input) override;
    void SetSettingsMenuOpen(bool bOpen);

private:
    void Faster();
    void Slower();
    void ToggleSettingsMenu();
    void GroundView();
    void AerialView();
    void SetSurveyPose(const FVector& Position, const FRotator& Rotation);
    void TickBenchmark();

    UPROPERTY()
    TObjectPtr<UCameraComponent> Camera;
    UPROPERTY(Transient)
    TObjectPtr<ULandscapeCameraSettingsWidget> SettingsMenu;
    float Speed = 2500.0f;
    FVector SmoothedVelocity = FVector::ZeroVector;
    bool bSettingsMenuOpen = false;
    bool Benchmark = false;
    double StageStart = 0.0;
    double PreviousBenchmarkFrame = 0.0;
    int32 Stage = 0;
    TArray<float> FrameTimes;
};

UCLASS()
class LANDSCAPESURVEY_API ALandscapeSurveyGameMode : public AGameModeBase
{
    GENERATED_BODY()
public:
    ALandscapeSurveyGameMode();
    virtual void BeginPlay() override;
};
