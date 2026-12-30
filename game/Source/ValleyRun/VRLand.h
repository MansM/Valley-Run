// Plants the forest and lays the stones when the game starts, from game/world/make_world.py (trees.bin, stones.bin), and knows where the trees stand
#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "VRLand.generated.h"
class UInstancedStaticMeshComponent; class UInstancedSkinnedMeshComponent;
// which model stands for a kind of tree: its height in the model and the height wanted, metres; Slim makes the crown narrower
struct FPlant { FString Path; double High = 0, Want = 0, Slim = 1; };

UCLASS()
class AVRLand : public AActor
{
	GENERATED_BODY()
public:
	AVRLand(); virtual void BeginPlay() override;
	bool HitsTree(const FVector& Film) const;                      // film coordinates, metres
private:
	struct FTree { float X, Y, Z, High, Wide; }; TArray<FTree> Trees; TMap<FIntPoint, TArray<int32>> Grid; static constexpr double CELL = 32;
	UPROPERTY() TArray<TObjectPtr<UInstancedStaticMeshComponent>> Sets;
	UPROPERTY() TArray<TObjectPtr<UInstancedSkinnedMeshComponent>> Skins;
	int Fill(const TCHAR* File, const TArray<FPlant>& Plants, bool bTrees);
};
