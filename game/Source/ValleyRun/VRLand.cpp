#include "VRLand.h"
#include "Components/InstancedSkinnedMeshComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/StaticMesh.h"
#include "JetLib.h"
#include "Misc/CommandLine.h"
#include "Misc/FileHelper.h"
#include "Misc/Parse.h"
#include "Misc/Paths.h"

AVRLand::AVRLand() { RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root")); RootComponent->SetMobility(EComponentMobility::Static); }
int AVRLand::Fill(const TCHAR* File, const TArray<FPlant>& Plants, bool bTrees)
{
	// records of 8 floats: kind, x, y, z, turn, size, lean x, lean y; sorted by kind
	TArray<uint8> Raw; if (!FFileHelper::LoadFileToArray(Raw, *(FPaths::ProjectContentDir()/TEXT("Data")/File))) { UE_LOG(LogTemp, Warning, TEXT("VR: missing %s"), File); return 0; }
	const float* F = reinterpret_cast<const float*>(Raw.GetData()); const int N = Raw.Num()/32; int Done = 0; TMap<FString, TArray<FTransform>> Skin;
	for (int I = 0; I < N; )
	{
		const int K = int(F[I*8]); int E = I; while (E < N && int(F[E*8]) == K) E++;
		const FPlant* Q = Plants.IsValidIndex(K) ? &Plants[K] : nullptr; UObject* Any = Q ? StaticLoadObject(UObject::StaticClass(), nullptr, *Q->Path) : nullptr; UStaticMesh* M = Cast<UStaticMesh>(Any); USkeletalMesh* Sk = Cast<USkeletalMesh>(Any); if (!M && !Sk) { UE_LOG(LogTemp, Warning, TEXT("VR: no model for kind %d of %s"), K, File); I = E; continue; }
		const FBox B = M ? M->GetBoundingBox() : Sk->GetImportedBounds().GetBox(); const double Sz = Q->Want > 0 ? Q->Want/(B.Max.Z/100) : 1; const FVector Sc(Sz*Q->Slim, Sz*Q->Slim, Sz); TArray<FTransform> T; T.Reserve(E-I);
		for (int J = I; J < E; J++)
		{
			const float* R = F+J*8; const FVector Up = VR::FilmDir(FVector(R[6], R[7], 1)).GetSafeNormal(); T.Emplace(FQuat::FindBetweenNormals(FVector::UpVector, Up)*FQuat(FVector::UpVector, R[4]), VR::World(FVector(R[1], R[2], R[3])), Sc*R[5]);
			if (bTrees) { Grid.FindOrAdd(FIntPoint(FMath::FloorToInt32(R[1]/CELL), FMath::FloorToInt32(R[2]/CELL))).Add(Trees.Num()); Trees.Add({R[1], R[2], R[3], float(B.Max.Z/100*R[5]*Sc.Z), float(FMath::Min(B.GetExtent().X, B.GetExtent().Y)/100*R[5]*.6*Sc.X)}); }
		}
		if (Sk) { Skin.FindOrAdd(Q->Path).Append(T); Done += T.Num(); I = E; continue; }
		UInstancedStaticMeshComponent* C = NewObject<UInstancedStaticMeshComponent>(this); C->SetStaticMesh(M); C->SetMobility(EComponentMobility::Static); C->SetCollisionEnabled(ECollisionEnabled::NoCollision); C->SetupAttachment(RootComponent); C->bAffectDistanceFieldLighting = false; C->SetVisibleInRayTracing(false); C->SetCastContactShadow(false); C->RegisterComponent(); C->AddInstances(T, false, true); Sets.Add(C); Done += T.Num(); I = E;
	}
	for (auto& S : Skin)
	{
		UInstancedSkinnedMeshComponent* C = NewObject<UInstancedSkinnedMeshComponent>(this); C->SetSkinnedAssetAndUpdate(LoadObject<USkeletalMesh>(nullptr, *S.Key)); C->SetMobility(EComponentMobility::Static); C->SetCollisionEnabled(ECollisionEnabled::NoCollision); C->SetupAttachment(RootComponent); C->bAffectDistanceFieldLighting = false; C->SetVisibleInRayTracing(false); C->SetCastContactShadow(false); C->SetAnimationMinScreenSize(10.f); C->RegisterComponent();
		TArray<int32> An; An.Init(0, S.Value.Num()); C->AddInstances(S.Value, An, false, true); Skins.Add(C);
	}
	return Done;
}
void AVRLand::BeginPlay()
{
	Super::BeginPlay(); const double T0 = FPlatformTime::Seconds(); TArray<FPlant> Tr, St; const bool Own = FParse::Param(FCommandLine::Get(), TEXT("VROwnTrees"));
	// conifers and leaf trees that come with Unreal 5.9 (plugin Procedural Vegetation Editor); -VROwnTrees shows the trees of the film instead
	const FString Pv(TEXT("/ProceduralVegetationEditor/SampleAssets/StarterContent/")), Con = Pv+TEXT("ConiferTree_01/PVE_Conifer_01.PVE_Conifer_01"), Leaf = Pv+TEXT("DeciduousTree_01/PVE_Deciduous_Tree_01.PVE_Deciduous_Tree_01"); const double Want[9] = {5, 14, 24, 27, 15, 21, 9, 13, 0}, Slim[9] = {1.05, .95, .85, .66, .80, .74, .85, .85, 1}; int Kd = 0;
	for (const TCHAR* N : {TEXT("spruce_young"), TEXT("spruce_mid"), TEXT("spruce_old"), TEXT("spruce_ragged"), TEXT("pine_a"), TEXT("pine_b"), TEXT("birch_a"), TEXT("birch_b"), TEXT("snag")}) { FPlant P; P.Path = FString::Printf(TEXT("/Game/World/plants/%s.%s"), N, N); if (!Own && Kd < 8) { P.Path = Kd < 6 ? Con : Leaf; P.Want = Want[Kd]; P.Slim = Slim[Kd]; } Tr.Add(P); Kd++; }
 for (int I = 0; I < 8; I++) { FPlant P; P.Path = FString::Printf(TEXT("/Game/World/plants/rock_%d.rock_%d"), I, I); St.Add(P); }
	const int A = Fill(TEXT("trees.bin"), Tr, true), B = Fill(TEXT("stones.bin"), St, false); UE_LOG(LogTemp, Display, TEXT("VR: %d trees and %d stones in %.1f s"), A, B, FPlatformTime::Seconds()-T0);
}
bool AVRLand::HitsTree(const FVector& P) const
{
	const int Cx = FMath::FloorToInt32(P.X/CELL), Cy = FMath::FloorToInt32(P.Y/CELL);
	for (int I = -1; I <= 1; I++) for (int J = -1; J <= 1; J++) if (const TArray<int32>* L = Grid.Find(FIntPoint(Cx+I, Cy+J))) for (int32 K : *L)
	{
		const FTree& T = Trees[K]; const double H = P.Z-T.Z; if (H < 0 || H > T.High*.93) continue; const double W = .35+T.Wide*(1-H/T.High); if (FMath::Square(P.X-T.X)+FMath::Square(P.Y-T.Y) < W*W) return true;
	}
	return false;
}
