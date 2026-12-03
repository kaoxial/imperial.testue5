#include "InfantryRegiment.h"
#include "Animation/AnimSequence.h"
#include "Components/SceneComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Character.h"
#include "Components/SkeletalMeshComponent.h"
#include "Landscape.h"

AInfantryRegiment::AInfantryRegiment()
{
    PrimaryActorTick.bCanEverTick = false;
    SceneRoot = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
    SetRootComponent(SceneRoot);

    static ConstructorHelpers::FObjectFinder<USkeletalMesh> MeshFinder(TEXT("/Game/Mannequin/Character/Mesh/SK_Mannequin.SK_Mannequin"));
    static ConstructorHelpers::FObjectFinder<UAnimSequence> IdleFinder(TEXT("/Game/Animations/ThirdPersonIdle.ThirdPersonIdle"));
    if (MeshFinder.Succeeded()) SoldierMesh = MeshFinder.Object;
    if (IdleFinder.Succeeded()) IdleAnimation = IdleFinder.Object;
}

void AInfantryRegiment::BeginPlay()
{
    Super::BeginPlay();
    BuildFormation();
}

void AInfantryRegiment::BuildFormation()
{
    if (!SoldierMesh || !IdleAnimation || SoldierCount <= 0 || RankCount <= 0)
    {
        UE_LOG(LogTemp, Error, TEXT("Regiment '%s' could not load its mannequin mesh or idle animation."), *RegimentName.ToString());
        return;
    }

    const int32 SoldiersPerRank = FMath::DivideAndRoundUp(SoldierCount, RankCount);
    Soldiers.Reserve(SoldierCount);
    FCollisionQueryParams TraceParams(SCENE_QUERY_STAT(InfantryFormationGround), false, this);
    for (TActorIterator<AActor> ActorIt(GetWorld()); ActorIt; ++ActorIt)
    {
        if (!ActorIt->IsA<ALandscape>()) TraceParams.AddIgnoredActor(*ActorIt);
    }

    for (int32 Index = 0; Index < SoldierCount; ++Index)
    {
        const int32 Rank = Index / SoldiersPerRank;
        const int32 Column = Index % SoldiersPerRank;
        const float LateralOffset = (Column - (SoldiersPerRank - 1) * 0.5f) * ColumnSpacingCm;
        const float RearOffset = -Rank * RankSpacingCm;
        const FVector LocalOffset(RearOffset, LateralOffset, 0.0f);
        const FVector DesiredWorld = GetActorTransform().TransformPosition(LocalOffset);

        FHitResult GroundHit;
        const FVector TraceStart(DesiredWorld.X, DesiredWorld.Y, 30000.0f);
        const FVector TraceEnd(DesiredWorld.X, DesiredWorld.Y, -20000.0f);
        const bool bHasGround = GetWorld()->LineTraceSingleByChannel(GroundHit, TraceStart, TraceEnd, ECC_Visibility, TraceParams);

        USkeletalMeshComponent* Soldier = NewObject<USkeletalMeshComponent>(this);
        Soldier->SetSkeletalMesh(SoldierMesh);
        Soldier->SetHiddenInGame(false);
        Soldier->SetVisibility(true, true);
        Soldier->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        Soldier->SetGenerateOverlapEvents(false);
        Soldier->SetCanEverAffectNavigation(false);
        Soldier->bEnableUpdateRateOptimizations = true;
        Soldier->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::OnlyTickPoseWhenRendered;
        Soldier->SetComponentTickInterval(1.0f / 30.0f);
        Soldier->SetCullDistance(60000.0f);
        Soldier->SetAnimationMode(EAnimationMode::AnimationSingleNode);
        Soldier->PlayAnimation(IdleAnimation, true);
        Soldier->SetupAttachment(SceneRoot);
        Soldier->RegisterComponent();
        Soldier->SetWorldLocation(FVector(DesiredWorld.X, DesiredWorld.Y, bHasGround ? GroundHit.Location.Z : DesiredWorld.Z));
        Soldier->SetWorldRotation(GetActorRotation());
        Soldiers.Add(Soldier);
    }

    UE_LOG(LogTemp, Display, TEXT("Spawned %d idle soldiers for %s in %d ranks."), Soldiers.Num(), *RegimentName.ToString(), RankCount);
}
