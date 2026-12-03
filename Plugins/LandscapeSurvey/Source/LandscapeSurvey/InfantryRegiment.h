#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "InfantryRegiment.generated.h"

class USceneComponent;
class USkeletalMesh;
class USkeletalMeshComponent;
class UAnimSequence;

UCLASS()
class LANDSCAPESURVEY_API AInfantryRegiment : public AActor
{
    GENERATED_BODY()

public:
    AInfantryRegiment();
    virtual void BeginPlay() override;

    void SetRegimentName(const FText& InName) { RegimentName = InName; }

protected:
    UPROPERTY(EditAnywhere, Category="Formation", meta=(ClampMin="1"))
    int32 SoldierCount = 150;

    UPROPERTY(EditAnywhere, Category="Formation", meta=(ClampMin="1"))
    int32 RankCount = 3;

    UPROPERTY(EditAnywhere, Category="Formation", meta=(ClampMin="50.0"))
    float ColumnSpacingCm = 140.0f;

    UPROPERTY(EditAnywhere, Category="Formation", meta=(ClampMin="50.0"))
    float RankSpacingCm = 145.0f;

private:
    void BuildFormation();

    UPROPERTY(VisibleAnywhere)
    TObjectPtr<USceneComponent> SceneRoot;

    UPROPERTY(Transient)
    TArray<TObjectPtr<USkeletalMeshComponent>> Soldiers;

    UPROPERTY()
    TObjectPtr<USkeletalMesh> SoldierMesh;

    UPROPERTY()
    TObjectPtr<UAnimSequence> IdleAnimation;

    FText RegimentName;
};
