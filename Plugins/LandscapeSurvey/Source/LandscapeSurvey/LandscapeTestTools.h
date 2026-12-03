#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "GameFramework/GameModeBase.h"
#include "GameFramework/Pawn.h"
#include "LandscapeTestTools.generated.h"

class UCameraComponent;
class UHierarchicalInstancedStaticMeshComponent;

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

private:
    void Faster();
    void Slower();
    void GroundView();
    void AerialView();
    void SetSurveyPose(const FVector& Position, const FRotator& Rotation);
    void TickBenchmark();

    UPROPERTY()
    TObjectPtr<UCameraComponent> Camera;
    float Speed = 1250.0f;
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
};
