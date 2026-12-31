#include "VRTanker.h"
#include "Components/PoseableMeshComponent.h"
#include "Dom/JsonObject.h"
#include "Engine/SkeletalMesh.h"
#include "JetLib.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"

// The oval: one leg to the north straight above the valley, one back to the south further east. 15,000 ft above the sea (the river lies at 2,000 ft): real tankers mostly fly higher, but this is below the clouds and quickly reached
static constexpr double SOUTH = -11000, NORTH = 9000, WEST = 0, HIGH = 15000/3.28084-2000/3.28084, TURN = 25, ROLL = 3, G0 = 9.80665, PITCH = 2;          // metres; bank and how fast it rolls into it, degrees; nose above the course (ESTIMATE)
static double Radius() { return AVRTanker::SPEED*AVRTanker::SPEED/(G0*FMath::Tan(FMath::DegreesToRadians(TURN))); }

AVRTanker::AVRTanker() { PrimaryActorTick.bCanEverTick = true; Body = CreateDefaultSubobject<UPoseableMeshComponent>(TEXT("Body")); RootComponent = Body; Body->SetMobility(EComponentMobility::Movable); Body->SetCollisionEnabled(ECollisionEnabled::NoCollision); }
void AVRTanker::BeginPlay()
{
	Super::BeginPlay(); USkeletalMesh* M = LoadObject<USkeletalMesh>(nullptr, TEXT("/Game/Vehicles/kc135r/KC135R.KC135R")); if (!M) { UE_LOG(LogTemp, Warning, TEXT("VR: no tanker. python game/game.py build tanker")); return; }
	Body->SetSkinnedAssetAndUpdate(M); FString T; TSharedPtr<FJsonObject> O; const TArray<TSharedPtr<FJsonValue>>* A = nullptr; int N = 0;
	if (FFileHelper::LoadFileToString(T, *(FPaths::ProjectContentDir()/TEXT("Data/kc135r/tanker.json"))) && FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(T), O) && O->TryGetArrayField(TEXT("hide_bones_in_flight"), A)) for (const auto& V : *A) { Body->HideBoneByName(FName(*V->AsString()), PBO_None); N++; }          // the landing gear: it has no bay to fold into
	const TArray<FName> Slots = Body->GetMaterialSlotNames(); for (int I = 0; I < Slots.Num(); I++) if (Slots[I] == TEXT("M_Light_Beacon")) Beacons.Add(Body->CreateDynamicMaterialInstance(I));
	bReady = true; Reset(); UE_LOG(LogTemp, Display, TEXT("VR: tanker, %d materials, %d bones hidden, turns with a radius of %.0f m"), Slots.Num(), N, Radius());
}
void AVRTanker::Reset() { Pos = FVector(WEST, SOUTH, HIGH); Heading = Bank = 0; Leg = 0; Turning = false; Place(); }
FVector AVRTanker::Velocity() const { const double H = FMath::DegreesToRadians(Heading); return FVector(-FMath::Sin(H), FMath::Cos(H), 0)*SPEED; }
FVector AVRTanker::Behind(double Back, double Below) const { return Pos-Velocity()/SPEED*Back-FVector(0, 0, Below); }
void AVRTanker::Place() { const FVector D = VR::World(Velocity()).GetSafeNormal(); FRotator R = D.Rotation(); R.Pitch = PITCH*FMath::Cos(FMath::DegreesToRadians(Bank)); R.Roll = Bank; SetActorLocationAndRotation(VR::World(Pos), R); }
void AVRTanker::Tick(float Dt)
{
	Super::Tick(Dt); if (!bReady) return; Clock += Dt; const int N = FMath::Max(1, FMath::CeilToInt(Dt*60)); const double D = double(Dt)/N, Rad = Radius();
	for (int I = 0; I < N; I++)
	{
		// both turns go to the right. On a leg it steers back to the line; it starts to roll out early enough to end on the new course
		const double Want = Leg == 0 ? 0 : -180, X = Leg == 0 ? WEST : WEST+2*Rad; double Left = FMath::Fmod(Heading-Want, 360.); if (Left > 180) Left -= 360; else if (Left <= -180) Left += 360; if (Turning && Left < 0) Left += 360;          // degrees still to turn to the right
		double To = 0; if (Turning) { const double Early = .5*TURN/ROLL*FMath::RadiansToDegrees(SPEED/Rad); if (Left < Early) Turning = false; else To = TURN; }
		if (!Turning) { const double Side = (Pos.X-X)*(Leg == 0 ? 1 : -1); To = FMath::Clamp(1.2*(Left-FMath::Clamp(.012*Side, -8., 8.)), -12., 12.); if (Leg == 0 ? Pos.Y > NORTH : Pos.Y < SOUTH) { Leg = 1-Leg; Turning = true; } }
		Bank += FMath::Clamp(To-Bank, -ROLL*D, ROLL*D); Heading -= FMath::RadiansToDegrees(G0*FMath::Tan(FMath::DegreesToRadians(Bank))/SPEED)*D; Pos += Velocity()*D;
	}
	Heading = FMath::Fmod(Heading, 360.); Place(); for (int I = 1; I < 5; I++) { const FName B(*FString::Printf(TEXT("fan_%d"), I)); FRotator R = Body->GetBoneRotationByName(B, EBoneSpaces::ComponentSpace); R.Roll = FMath::Fmod(Clock*640+I*77, 360.); Body->SetBoneRotationByName(B, R, EBoneSpaces::ComponentSpace); }
	const float Flash = FMath::Fmod(Clock, 1.15) < .09 ? 60.f : .4f; for (UMaterialInstanceDynamic* M : Beacons) M->SetScalarParameterValue(TEXT("Glow"), Flash);
}
FVector AVRTanker::Local(const FVector& F) const { return GetActorTransform().InverseTransformPosition(VR::World(F))/100; }          // metres; x to its nose, y to its right wing, z up
bool AVRTanker::Hits(const FVector& F, double Margin) const
{
	if (!bReady || FVector::DistSquared(F, Pos) > 30.*30) return false; const FVector P = Local(F);
	// tubes for fuselage and engines: two ends and the radius there; plates for wing, tailplane and fin: front edge, chord and thickness from root to tip. Numbers from vehicles/kc135r/kc135/spec.py
	struct FTube { FVector A, B; double Ra, Rb; }; static const FTube T[] = {{{15, 0, .3}, {-9, 0, .3}, 2.05, 2.05}, {{15, 0, .3}, {18.2, 0, .1}, 2.05, .35}, {{-9, 0, .3}, {-21, 0, 1.6}, 2.05, .5}, {{5.7, 8, -1.34}, {1.5, 8, -1.34}, 1.1, .8}, {{1.1, 13.84, -.85}, {-3.1, 13.84, -.85}, 1.1, .8}};
	const FVector Q(P.X, FMath::Abs(P.Y), P.Z); for (const FTube& K : T) { const FVector D = K.B-K.A; const double U = FMath::Clamp(((Q-K.A)|D)/D.SizeSquared(), 0., 1.); if (FVector::DistSquared(Q, K.A+D*U) < FMath::Square(FMath::Lerp(K.Ra, K.Rb, U)+Margin)) return true; }
	auto Plate = [&](double Out, double Off, double Span, double Front, double Sweep, double C0, double C1, double H0, double H1) { const double U = FMath::Clamp(Out/Span, 0., 1.), X0 = Front-Out*Sweep; return Out > -Margin && Out < Span+Margin && Q.X < X0+Margin && Q.X > X0-FMath::Lerp(C0, C1, U)-Margin && FMath::Abs(Off) < FMath::Lerp(H0, H1, U)+Margin; };
	return Plate(Q.Y, Q.Z+1.143-.1228*Q.Y, 19.94, 7.80, .7687, 8.58, 2.85, .65, .2) || Plate(Q.Y, Q.Z-1.25-.1228*Q.Y, 6.63, -15.5, .820, 5.29, 2.17, .35, .15) || Plate(Q.Z-2.13, Q.Y, 7.54, -13.9, .7306, 6.15, 2.21, .4, .15);
}
