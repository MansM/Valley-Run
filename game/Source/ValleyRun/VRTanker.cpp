#include "VRTanker.h"
#include "Components/PointLightComponent.h"
#include "Components/PoseableMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Dom/JsonObject.h"
#include "Engine/SkeletalMesh.h"
#include "JetLib.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "VRJet.h"

// The oval: one leg to the north straight above the valley, one back to the south further east. 15,000 ft above the sea (the river lies at 2,000 ft): real tankers mostly fly higher, but this is below the clouds and quickly reached
static constexpr double SOUTH = -11000, NORTH = 9000, WEST = 0, HIGH = 15000/3.28084-2000/3.28084, TURN = 25, ROLL = 3, G0 = 9.80665, PITCH = 2;          // metres; bank and how fast it rolls into it, degrees; nose above the course (ESTIMATE)
static double Radius() { return AVRTanker::SPEED*AVRTanker::SPEED/(G0*FMath::Tan(FMath::DegreesToRadians(TURN))); }

AVRTanker::AVRTanker() { PrimaryActorTick.bCanEverTick = true; Body = CreateDefaultSubobject<UPoseableMeshComponent>(TEXT("Body")); RootComponent = Body; Body->SetMobility(EComponentMobility::Movable); Body->SetCollisionEnabled(ECollisionEnabled::NoCollision); }
void AVRTanker::BeginPlay()
{
	Super::BeginPlay(); USkeletalMesh* M = LoadObject<USkeletalMesh>(nullptr, TEXT("/Game/Vehicles/kc135r/KC135R.KC135R")); if (!M) { UE_LOG(LogTemp, Warning, TEXT("VR: no tanker. python game/game.py build tanker")); return; }
	Body->SetSkinnedAssetAndUpdate(M); Body->SetBoundsScale(1.5f); /* or the boom disappears when nothing else of the tanker is in the picture */ FString T; TSharedPtr<FJsonObject> O; const TArray<TSharedPtr<FJsonValue>>* A = nullptr; int N = 0;
	if (FFileHelper::LoadFileToString(T, *(FPaths::ProjectContentDir()/TEXT("Data/kc135r/tanker.json"))) && FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(T), O) && O->TryGetArrayField(TEXT("hide_bones_in_flight"), A)) for (const auto& V : *A) { Body->HideBoneByName(FName(*V->AsString()), PBO_None); N++; }          // the landing gear: it has no bay to fold into
	const TArray<FName> Slots = Body->GetMaterialSlotNames(); for (int I = 0; I < Slots.Num(); I++) if (Slots[I] == TEXT("M_Light_Beacon")) Beacons.Add(Body->CreateDynamicMaterialInstance(I)); else if (Slots[I].ToString().StartsWith(TEXT("M_PDL"))) Lamps.Add(Slots[I], Body->CreateDynamicMaterialInstance(I));
	bReady = true; Reset(); UE_LOG(LogTemp, Display, TEXT("VR: tanker, %d materials, %d bones hidden, turns with a radius of %.0f m"), Slots.Num(), N, Radius());
}
void AVRTanker::Reset() { Pos = FVector(WEST, SOUTH, HIGH); Heading = Bank = 0; Leg = 0; Turning = false; Boom = EBoom::Stowed; Down = -11; Side = Out = Held = 0; Place(); Move(); }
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
		if (!Turning) { const double Beside = (Pos.X-X)*(Leg == 0 ? 1 : -1); To = FMath::Clamp(1.2*(Left-FMath::Clamp(.012*Beside, -8., 8.)), -12., 12.); if (Leg == 0 ? Pos.Y > NORTH : Pos.Y < SOUTH) { Leg = 1-Leg; Turning = true; } }
		Bank += FMath::Clamp(To-Bank, -ROLL*D, ROLL*D); Heading -= FMath::RadiansToDegrees(G0*FMath::Tan(FMath::DegreesToRadians(Bank))/SPEED)*D; Pos += Velocity()*D;
	}
	Heading = FMath::Fmod(Heading, 360.); Place(); for (int I = 1; I < 5; I++) { const FName B(*FString::Printf(TEXT("fan_%d"), I)); FRotator R = Body->GetBoneRotationByName(B, EBoneSpaces::ComponentSpace); R.Roll = FMath::Fmod(Clock*640+I*77, 360.); Body->SetBoneRotationByName(B, R, EBoneSpaces::ComponentSpace); }
	if (ManHead && ManHead->IsVisible()) { auto Nod = [&](float F, float S) { return FMath::PerlinNoise1D(float(Clock)*F+S); }; ManHead->SetRelativeRotation(FQuat(FVector::XAxisVector, FMath::DegreesToRadians(5*Nod(.35f, 2)+1.2*Nod(1.3f, 8)))*FQuat(FVector::ZAxisVector, FMath::DegreesToRadians(7*Nod(.28f, 21)+1.5*Nod(1.1f, 30)))*FQuat(FVector::YAxisVector, FMath::DegreesToRadians(3*Nod(.3f, 51)))); }          // nobody holds the head quite still
	const float Flash = FMath::Fmod(Clock, 1.15) < .09 ? 60.f : .4f; for (UMaterialInstanceDynamic* M : Beacons) M->SetScalarParameterValue(TEXT("Glow"), Flash);
}
void AVRTanker::Window(const FVector* A, const FVector* B, bool Over)
{
	auto Part = [&](const TCHAR* N, USceneComponent* On) { UStaticMeshComponent* C = NewObject<UStaticMeshComponent>(this); C->SetStaticMesh(LoadObject<UStaticMesh>(nullptr, *FString::Printf(TEXT("/Game/Vehicles/kc135r/window/%s.%s"), N, N))); C->SetupAttachment(On); C->SetCollisionEnabled(ECollisionEnabled::NoCollision); C->RegisterComponent(); return C; };
	if (!Frame)
	{
		if (!A) return; Frame = Part(TEXT("PodWindow"), Body); Man = Part(TEXT("BoomerBody"), Body); ManHead = Part(TEXT("BoomerHead"), Man); ManHead->SetRelativeLocation(FVector(-20.5, 48.5, -4.5));          // the top of the neck: NECK in vehicles/kc135r/blender/boomer.py
		Dim = NewObject<UPointLightComponent>(this); Dim->SetupAttachment(Frame); Dim->SetRelativeLocation(FVector(25, 75, 35)); Dim->SetIntensityUnits(ELightUnits::Candelas); Dim->SetAttenuationRadius(260); Dim->SetSourceRadius(18); Dim->SetLightColor(FLinearColor(1, .93f, .82f)); Dim->SetCastShadows(false); Dim->RegisterComponent();
	}
	const bool On = A != nullptr; Frame->SetVisibility(On); Dim->SetVisibility(On); Man->SetVisibility(On && Over); ManHead->SetVisibility(On && Over); if (!On) return;
	const FVector P(A->Y, A->X, A->Z), D = (FVector(B->Y, B->X, B->Z)-P).GetSafeNormal(); const FMatrix C = FRotationMatrix::MakeFromXZ(D, FVector::UpVector); const FVector Rt = C.GetUnitAxis(EAxis::Y), Up = C.GetUnitAxis(EAxis::Z); const FQuat Q = FRotationMatrix::MakeFromXZ(Rt, Up).ToQuat();
	Frame->SetRelativeScale3D(FVector(Over ? 1.4 : 1)); Frame->SetRelativeLocationAndRotation((Over ? P+D*1.12+Rt*.10+Up*.035 : P+D*.50-Rt*.10+Up*.07)*100, Q); Man->SetRelativeLocationAndRotation((P+D*1.12+Rt*.02-Up*.055)*100, Q); Dim->SetIntensity(Over ? 1.5f : 1.6f); Dim->SetLightColor(Over ? FLinearColor(.62f, .80f, 1) : FLinearColor(1, .93f, .82f)); Dim->SetRelativeLocation(Over ? FVector(-62, 34, 40) : FVector(25, 75, 35));
}
// ---- the boom
static const FVector PIVOT(-15.1971, 0, -.7032); static constexpr double TUBE = 8.914, FT = .3048;          // where it hangs and how long it is with the tube in, metres (kc135_tanker_data.json)
FVector AVRTanker::Spot(double X, double Y, double Z) const { const FVector P = VR::Film(GetActorTransform().TransformPosition(FVector(X, Y, Z)*100))-Pos, F = Velocity()/SPEED; return FVector(P|F, P|FVector(F.Y, -F.X, 0), P.Z); }
static FVector Tip(double D, double S, double O) { return PIVOT+FRotator(D, S, 0).RotateVector(FVector(-(TUBE+O), 0, 0)); }
FVector AVRTanker::Nozzle() const { return VR::Film(GetActorTransform().TransformPosition(Tip(Down, Side, Out)*100)); }
void AVRTanker::Solve(const FVector& Film, double& D, double& S, double& O) const { const FVector V = Local(Film)-PIVOT; const double L = V.Size(); D = FMath::RadiansToDegrees(FMath::Asin(-V.Z/L)); S = FMath::RadiansToDegrees(FMath::Atan2(-V.Y, -V.X)); O = L-TUBE; }
void AVRTanker::Move()
{
	if (!bReady) return; const auto C = EBoneSpaces::ComponentSpace; Body->SetBoneRotationByName(TEXT("boom_yaw"), FRotator(0, Side, 0), C); Body->SetBoneRotationByName(TEXT("boom_pitch"), FRotator(Down, Side, 0), C); Body->SetBoneLocationByName(TEXT("boom_extend"), Tip(Down, Side, Out)*100, C);
}
// the 14 lamps under the belly. Left row: up or down; right row: forwards or back. The middle is lit when he is right (vehicles/kc135r/kc135/refuel.py)
void AVRTanker::Signals(double D, double O, bool On)
{
	auto Row = [](double V, double Ideal, double Lo, double Hi, const TCHAR* More, const TCHAR* MoreEnd, const TCHAR* Less, const TCHAR* LessEnd) { const double T = (V-Ideal)/(V > Ideal ? Hi-Ideal : Ideal-Lo), A = FMath::Abs(T); return A <= .18 ? FString(TEXT("CENTRE")) : A > 1 ? FString(T > 0 ? MoreEnd : LessEnd) : FString(T > 0 ? More : Less)+(A <= .6 ? TEXT("_GRN") : TEXT("_RED")); };
	const FName E(*(TEXT("M_PDL_ELEV_")+Row(D, 30, 20, 40, TEXT("UP"), TEXT("U"), TEXT("DN"), TEXT("D")))), T(*(TEXT("M_PDL_TELE_")+Row(O, 12.2*FT, 6.1*FT, 18.3*FT, TEXT("FWD"), TEXT("F"), TEXT("AFT"), TEXT("A")))); for (auto& L : Lamps) L.Value->SetScalarParameterValue(TEXT("Glow"), !On ? 0.f : L.Key == E || L.Key == T ? 9.f : .12f);
}
void AVRTanker::Operate(AVRJet* J, double Dt)
{
	if (!bReady) return; const FVector R = J->Receptacle(); double D, S, O; Solve(R, D, S, O); const double Far = FVector::Dist(R, Pos); auto To = [&](double& V, double W, double Rate) { V += FMath::Clamp(W-V, -Rate*Dt, Rate*Dt); }; const bool Stays = J->Visit == AVRJet::EVisit::Hold; Held += Dt; const EBoom Was = Boom;
	switch (Boom)
	{
	case EBoom::Stowed: To(Out, 0, 1.2); To(Side, 0, 6); To(Down, -11, 6); if (J->Visit != AVRJet::EVisit::None && J->Visit < AVRJet::EVisit::Back && Far < 420) Boom = EBoom::Trail; break;
	case EBoom::Trail: To(Down, 27, 5); To(Side, 0, 4); To(Out, 2, 1); if (J->Visit == AVRJet::EVisit::None || J->Visit == AVRJet::EVisit::Away) Boom = EBoom::Stowed; else if (Stays && Held > 1) Boom = EBoom::Reach; break;
	case EBoom::Reach:          // the first try passes beside the receptacle, then he corrects
	{
		const double Miss = Held < 2.6 ? 1.9 : 1.9*FMath::Max(0., 1-(Held-2.6)/1.4); To(Down, D-.35*Miss, 3.2); To(Side, S+Miss, 3.5); const bool Aimed = FMath::Abs(Down-D) < .12 && FMath::Abs(Side-S) < .12; To(Out, Aimed ? O : FMath::Min(O-.45, O), Aimed ? .8 : 1.1); if (Aimed && FMath::Abs(Out-O) < .02) Boom = EBoom::Hooked; else if (!Stays) Boom = EBoom::Let; break;
	}
	case EBoom::Hooked: Down = D; Side = S; Out = O; if (!Stays || D < 20 || D > 40 || FMath::Abs(S) > 10 || O < 6.1*FT || O > 18.3*FT) Boom = EBoom::Let; break;
	case EBoom::Let: To(Out, 1.2, 2.4); To(Down, 24, 3); if (Held > 4) Boom = J->Visit == AVRJet::EVisit::Hold ? EBoom::Trail : EBoom::Stowed; break;
	}
	if (Boom != Was) { Held = 0; UE_LOG(LogTemp, Display, TEXT("VR: boom %d, down %.1f, side %.1f, out %.2f m"), int(Boom), Down, Side, Out); }
	Move(); Signals(D, O, J->Visit >= AVRJet::EVisit::Pre && J->Visit <= AVRJet::EVisit::Hold && Far < 60);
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
