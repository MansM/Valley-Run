#include "VRJet.h"
#include "VRSticks.h"
#include "Camera/CameraComponent.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/PointLightComponent.h"
#include "Components/RectLightComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/SpotLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Dom/JsonObject.h"
#include "Animation/MorphTarget.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/StaticMesh.h"
#include "Engine/TextureRenderTarget2D.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "HAL/FileManager.h"
#include "ProceduralMeshComponent.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "VRLand.h"
#include "VRSound.h"
#include "Engine/StaticMesh.h"
#include "Engine/TextureRenderTarget2D.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "VRMode.h"
#include "VRSky.h"
#include "VRTanker.h"

static const double KT = 1.943844, FT = 3.28084; static const FVector EYE(0, 2.50, .865);
static double Smooth(double A, double B, double X) { const double T = FMath::Clamp((X-A)/(B-A), 0., 1.); return T*T*(3-2*T); }
static double Map(double V, std::initializer_list<FVector2D> P) { const FVector2D* L = P.begin(); if (V <= L->X) return L->Y; for (const FVector2D* Q = L+1; Q != P.end(); L = Q++) if (V <= Q->X) return L->Y+(Q->Y-L->Y)*(V-L->X)/(Q->X-L->X); return L->Y; }
static double Lin(double V, double Lo, double Hi, double A, double B) { return A+(V-Lo)/(Hi-Lo)*(B-A); }
USceneComponent* FJetPart::Get() const { return Still ? static_cast<USceneComponent*>(Still) : static_cast<USceneComponent*>(Soft); }

AVRJet::AVRJet()
{
	PrimaryActorTick.bCanEverTick = true; PrimaryActorTick.TickGroup = TG_PrePhysics; AutoPossessPlayer = EAutoReceiveInput::Disabled; bUseControllerRotationYaw = false;
	Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root")); RootComponent = Root; Model = CreateDefaultSubobject<USceneComponent>(TEXT("Model")); Model->SetupAttachment(Root);
	Model->SetRelativeLocationAndRotation(FVector(-Jet.Cg()*100, 0, 0), FRotator(0, 90, 0));            // the jet turns about its centre of gravity, 1.8 m behind the zero point of the model
	Eye = CreateDefaultSubobject<UCameraComponent>(TEXT("Eye")); Eye->SetupAttachment(Root); Eye->SetFieldOfView(Fov); Chase = CreateDefaultSubobject<UCameraComponent>(TEXT("Chase")); Chase->SetupAttachment(Root); Chase->SetUsingAbsoluteLocation(true); Chase->SetUsingAbsoluteRotation(true); Chase->SetFieldOfView(62); Chase->SetAutoActivate(false);
	Glow = CreateDefaultSubobject<UPointLightComponent>(TEXT("Glow")); Glow->SetupAttachment(Model); Glow->SetRelativeLocation(VR::Model(0, -8.8, 0)); Glow->SetLightColor(FLinearColor(1.f, .52f, .22f)); Glow->SetAttenuationRadius(3000); Glow->SetIntensity(0); Glow->SetCastShadows(true);          // without shadows it shines through the whole engine and lights the fan and the cockpit
	// without afterburner one looks at the liner of the nozzle, its rings and the flame holder, and only far inside it is dark (photos of real F-16s); Unreal lets no light in there. Daylight at the exit, and deep inside a dull red that shows at high power
	{ UPointLightComponent* L = Ember = CreateDefaultSubobject<UPointLightComponent>(TEXT("Nozzle ember")); L->SetupAttachment(Model); L->SetRelativeLocation(VR::Model(0, -5.55, .03)); L->SetIntensityUnits(ELightUnits::Candelas); L->SetIntensity(0); L->SetSourceRadius(12); L->SetAttenuationRadius(190); L->SetSpecularScale(.3f); L->SetLightColor(FLinearColor(1, .20f, .035f)); L->SetCastShadows(false); }
	/* the opening shines into the nozzle like a window: a glowing square just behind the edge that looks forward. That lights the flaps well, the throat less and the liner hardly, as daylight does */
	{ URectLightComponent* L = Daylight = CreateDefaultSubobject<URectLightComponent>(TEXT("Nozzle daylight")); L->SetupAttachment(Model); L->SetRelativeLocation(VR::Model(0, -7.80, .03)); L->SetRelativeRotation(FRotationMatrix::MakeFromX(VR::Model(0, 1, 0)).ToQuat()); L->SetIntensityUnits(ELightUnits::Candelas); L->SetIntensity(0); L->SetSourceWidth(60); L->SetSourceHeight(60); L->SetBarnDoorAngle(88); L->SetBarnDoorLength(0); L->SetAttenuationRadius(300); L->SetSpecularScale(.3f); L->SetLightColor(FLinearColor(.92f, .96f, 1)); L->SetCastShadows(true); }
	// daylight that the sky, the canopy and the pilot throw down between seat and wall; Unreal loses it in such narrow gaps, and the consoles sank into black. Only for panel, consoles and walls (second light channel); pilot and seat would glow in it
	for (int I = 0; I < 2; I++) { UPointLightComponent* L = CreateDefaultSubobject<UPointLightComponent>(*FString::Printf(TEXT("Cockpit daylight %d"), I)); L->SetupAttachment(Model); L->SetRelativeLocation(VR::Model(I ? .10 : -.10, 2.50, .80)); L->SetIntensityUnits(ELightUnits::Candelas); L->SetIntensity(.55f); L->SetSourceRadius(14); L->SetAttenuationRadius(130); L->SetSpecularScale(.15f); L->SetLightColor(FLinearColor(.78f, .88f, 1.f)); L->SetCastShadows(false); L->LightingChannels.bChannel0 = false; L->LightingChannels.bChannel1 = true; }
	for (int I = 0; I < 2; I++) { USpotLightComponent* L = CreateDefaultSubobject<USpotLightComponent>(*FString::Printf(TEXT("Landing light %d"), I)); L->SetupAttachment(Model); L->SetRelativeLocationAndRotation(VR::Model(I ? .06 : -.06, 1.98, -1.10), FRotator(-4, -90, 0)); L->SetInnerConeAngle(6); L->SetOuterConeAngle(17); L->SetAttenuationRadius(40000); L->SetIntensityUnits(ELightUnits::Candelas); L->SetIntensity(0); L->SetLightColor(FLinearColor(1.f, .93f, .82f)); L->SetCastShadows(false); Lamps.Add(L); }
}

// ------------------------------------------------------------------ model
static TSharedPtr<FJsonObject> Json(const FString& Name)
{
	FString T; const FString P = FPaths::ProjectContentDir()/TEXT("Data")/Name; TSharedPtr<FJsonObject> O; if (!FFileHelper::LoadFileToString(T, *P)) { UE_LOG(LogTemp, Warning, TEXT("VR: missing %s"), *P); return nullptr; }
	FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(T), O); return O;
}
static TArray<double> Nums(const TSharedPtr<FJsonObject>& O, const TCHAR* K) { TArray<double> R; const TArray<TSharedPtr<FJsonValue>>* A; if (O->TryGetArrayField(K, A)) for (const auto& V : *A) R.Add(V->AsNumber()); return R; }
void AVRJet::ReadParts()
{
	Live = NewObject<ULive>(this); Live->Setup(this); int N = 0, Lost = 0;
	for (const TCHAR* Group : {TEXT("airframe"), TEXT("gear"), TEXT("panel"), TEXT("sides"), TEXT("cockpit"), TEXT("seat"), TEXT("pilot")})
	{
		const TSharedPtr<FJsonObject> O = Json(FString(TEXT("f16c/"))+Group+TEXT(".json")); if (!O) continue;
		if (O->HasField(TEXT("_rail"))) { const TArray<double> R = Nums(O, TEXT("_rail")); for (int I = 0; I < 6 && I < R.Num(); I++) HandRail[I] = R[I]; }
		{ const TArray<double> R = Nums(O, TEXT("_lamps")); for (int I = 0; I+2 < R.Num(); I += 3) LampAt.Add(VR::Model(R[I], R[I+1], R[I+2])); }
		const TSharedPtr<FJsonObject>* Lg; if (O->TryGetObjectField(TEXT("_legs"), Lg)) for (int I = 0; I < 3; I++)
		{
			const TSharedPtr<FJsonObject>* Q; if (!(*Lg)->TryGetObjectField(I == 0 ? TEXT("Nose") : I == 1 ? TEXT("Left") : TEXT("Right"), Q)) continue; FLeg& L = Legs[I]; auto At = [&](const TCHAR* K, FVector& V) { const TArray<double> R = Nums(*Q, K); if (R.Num() == 3) V = VR::Model(R[0], R[1], R[2]); }; auto Rt = [&](const TCHAR* K, FQuat& V) { const TArray<double> R = Nums(*Q, K); if (R.Num() == 4) V = VR::Model(R[0], R[1], R[2], R[3]); };
			At(TEXT("A"), L.A); At(TEXT("B"), L.B); At(TEXT("C"), L.C); At(TEXT("W"), L.W); At(TEXT("P"), L.P); At(TEXT("F"), L.F); At(TEXT("D"), L.D); At(TEXT("L"), L.L); Rt(TEXT("turn"), L.Turn); Rt(TEXT("lay"), L.Lay); const TArray<double> R = Nums(*Q, TEXT("brace")); if (R.Num() == 2) { L.Brace[0] = R[0]; L.Brace[1] = R[1]; } const TArray<double> Sw = Nums(*Q, TEXT("swing")), Ti = Nums(*Q, TEXT("tip")), Do = Nums(*Q, TEXT("door")); if (Sw.Num() == 2 && Ti.Num() == 2 && Do.Num() == 1) { for (int K = 0; K < 2; K++) { L.Swing[K] = Sw[K]; L.Tip[K] = Ti[K]; } L.Door = Do[0]; L.Ok = true; }
		}
		if (O->HasField(TEXT("_head"))) { const TArray<double> R = Nums(O, TEXT("_head")); if (R.Num() == 3) HeadZero = FVector(R[0], R[1], R[2]); }
		for (const auto& It : O->Values)
		{
			const FString Name(It.Key); if (Name.StartsWith(TEXT("_"))) continue; const TSharedPtr<FJsonObject> Q = It.Value->AsObject(); const TArray<double> L = Nums(Q, TEXT("loc")), R = Nums(Q, TEXT("quat")); const FString File = Q->GetStringField(TEXT("file"));
			const FString Path = FString::Printf(TEXT("/Game/Vehicles/f16c/%s/%s.%s"), Group, *File, *File); FJetPart P; P.Loc = FVector(L[0], L[1], L[2]); P.Rest = VR::Model(R[0], R[1], R[2], R[3]); const TArray<TSharedPtr<FJsonValue>>* Ks; if (Q->TryGetArrayField(TEXT("keys"), Ks)) for (const auto& K : *Ks) P.Keys.Add(FName(*K->AsString()), NAME_None);
			UObject* A = StaticLoadObject(UObject::StaticClass(), nullptr, *Path, nullptr, LOAD_Quiet|LOAD_NoWarn); UMeshComponent* C = nullptr; const FName Id = MakeUniqueObjectName(this, UMeshComponent::StaticClass(), FName(*File));
			if (UStaticMesh* S = Cast<UStaticMesh>(A)) { P.Still = NewObject<UStaticMeshComponent>(this, Id); P.Still->SetStaticMesh(S); C = P.Still; }
			else if (USkeletalMesh* K = Cast<USkeletalMesh>(A)) { P.Soft = NewObject<USkeletalMeshComponent>(this, Id); P.Soft->SetSkeletalMeshAsset(K); auto Bare = [](const FString& T) { FString R; for (TCHAR Ch : T) if (FChar::IsAlnum(Ch)) R.AppendChar(FChar::ToLower(Ch)); return R; }; for (auto& Kn : P.Keys) for (UMorphTarget* Mt : K->GetMorphTargets()) if (Mt && Bare(Mt->GetName()) == Bare(Kn.Key.ToString())) Kn.Value = Mt->GetFName(); P.Soft->SetForcedLOD(1); P.Soft->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones; P.Soft->SetBoundsScale(3); C = P.Soft; }
			else { UE_LOG(LogTemp, Warning, TEXT("VR: no model %s"), *Path); Lost++; continue; }
			C->SetupAttachment(Model); C->SetMobility(EComponentMobility::Movable); C->SetCollisionEnabled(ECollisionEnabled::NoCollision); if (!FCString::Strcmp(Group, TEXT("panel")) || !FCString::Strcmp(Group, TEXT("sides")) || !FCString::Strcmp(Group, TEXT("cockpit"))) C->SetLightingChannels(true, true, false); C->SetRelativeLocationAndRotation(VR::Model(P.Loc.X, P.Loc.Y, P.Loc.Z), P.Rest); C->RegisterComponent(); N++;
			for (int M = 0; M < C->GetNumMaterials(); M++)
			{
				UMaterialInterface* Mi = C->GetMaterial(M); if (!Mi) continue; const FString Mn = Mi->GetName();
				if (Mn.Contains(TEXT("HudSymbols"))) { UMaterialInstanceDynamic* D = C->CreateDynamicMaterialInstance(M); D->SetTextureParameterValue(TEXT("Picture"), Live->Hud); HudMats.Add(D); C->SetCastShadow(false); }
				else if (Mn.Contains(TEXT("Live"))) { UMaterialInstanceDynamic* D = C->CreateDynamicMaterialInstance(M); D->SetTextureParameterValue(TEXT("Picture"), Live->Panel); }
				else if (Mn.Contains(TEXT("M_Gear"))) GearMats.Add(Name, C->CreateDynamicMaterialInstance(M));
				else if (Mn.Contains(TEXT("Flame"))) { FlameMats.Add(C->CreateDynamicMaterialInstance(M)); C->SetCastShadow(false); }
				else if (Mn.Contains(TEXT("Glass")) || Mn.Contains(TEXT("Canopy")) || Mn.Contains(TEXT("Visor"))) if (C->GetNumMaterials() == 1) C->SetCastShadow(false);
			}
			if (Q->HasField(TEXT("axis"))) { const TArray<double> Ax = Nums(Q, TEXT("axis")); if (Ax.Num() == 3) P.Axis = FVector(Ax[0], Ax[1], Ax[2]); } Parts.Add(Name, P);
		}
	}
	UE_LOG(LogTemp, Display, TEXT("VR: %d parts of the jet, %d missing"), N, Lost);
	// the three refuelling lights sit on the glass of the box right of the HUD (vehicles/f16c/cockpit/cockpit.py, indexers)
	if (UMaterialInterface* M = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Vehicles/f16c/special/M_Lamp.M_Lamp"))) if (UStaticMesh* Sq = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Plane.Plane")))
	{
		const double A = FMath::DegreesToRadians(12.5); const FVector Ex(FMath::Cos(A), -FMath::Sin(A), 0), Ey = FVector(0, .10, 1).GetSafeNormal(), En = FVector::CrossProduct(Ex, Ey); auto Dir = [](const FVector& V) { return VR::Model(V.X, V.Y, V.Z).GetSafeNormal(); };
		for (int I = 0; I < 3; I++)
		{
			const FVector At = FVector(.171, 3.108, .7265)+Ey*(.0158-.0158*I)+En*.0014; UStaticMeshComponent* C = NewObject<UStaticMeshComponent>(this); C->SetStaticMesh(Sq); C->SetupAttachment(Model); C->SetCollisionEnabled(ECollisionEnabled::NoCollision); C->SetCastShadow(false); C->SetRelativeLocation(VR::Model(At.X, At.Y, At.Z)); C->SetRelativeRotation(FRotationMatrix::MakeFromXZ(Dir(Ex), Dir(En)).ToQuat()); C->SetRelativeScale3D(FVector(.0155, .0135, 1)); C->RegisterComponent();
			UMaterialInstanceDynamic* D = UMaterialInstanceDynamic::Create(M, this); D->SetTextureParameterValue(TEXT("Picture"), Live->Panel); const float K = float(Live->Panel->SizeX); D->SetVectorParameterValue(TEXT("Box"), FLinearColor(float(ULive::LX+I*(ULive::LW+20))/K, float(ULive::LY)/K, float(ULive::LW)/K, float(ULive::LH)/K)); C->SetMaterial(0, D);
		}
	}
}
void AVRJet::ReadWorld()
{
	const TSharedPtr<FJsonObject> O = Json(TEXT("world.json")); if (O)
	{
		const TArray<TSharedPtr<FJsonValue>>* A; if (O->TryGetArrayField(TEXT("starts"), A)) for (const auto& V : *A) { const auto Q = V->AsObject(); FStart S; S.Name = Q->GetStringField(TEXT("name")); S.X = Q->GetNumberField(TEXT("x")); S.Y = Q->GetNumberField(TEXT("y")); S.Z = Q->GetNumberField(TEXT("z")); S.Heading = Q->GetNumberField(TEXT("heading")); S.Speed = Q->GetNumberField(TEXT("speed")); S.Gear = Q->GetBoolField(TEXT("gear")); Starts.Add(S); }
		if (O->TryGetArrayField(TEXT("route"), A)) for (const auto& V : *A) Live->Route.Add(FVector2D(V->AsArray()[0]->AsNumber(), V->AsArray()[1]->AsNumber()));
		const TSharedPtr<FJsonObject>* Rw; if (O->TryGetObjectField(TEXT("runway"), Rw)) { RwC = FVector((*Rw)->GetNumberField(TEXT("x")), (*Rw)->GetNumberField(TEXT("y")), (*Rw)->GetNumberField(TEXT("z"))); RwH = (*Rw)->GetNumberField(TEXT("heading")); RwL = (*Rw)->GetNumberField(TEXT("length")); }
		const TArray<double> P = Nums(O, TEXT("point")); if (P.Num() == 3) Point = FVector(P[0], P[1], P[2]); const TArray<double> B = Nums(O, TEXT("map")); if (B.Num() == 4) Live->MapBox = FVector4d(B[0], B[1], B[2], B[3]);
	}
	if (!Starts.Num()) { FStart S; S.Name = TEXT("Runway"); S.Gear = true; Starts.Add(S); S.Name = TEXT("In the air"); S.Z = 600; S.Speed = 200; S.Gear = false; Starts.Add(S); }
	if (Tanker && Tanker->Ready()) { FStart S; S.Name = TEXT("Behind the KC-135R tanker, 15,000 ft"); S.Tanker = true; Starts.Add(S); }
}
void AVRJet::BeginPlay()
{
	Super::BeginPlay(); FJet::Check(); Land = Cast<AVRLand>(UGameplayStatics::GetActorOfClass(this, AVRLand::StaticClass())); if (!Land && GetWorld()->GetMapName().Contains(TEXT("Valley"))) Land = GetWorld()->SpawnActor<AVRLand>(); if (Land) { Tanker = GetWorld()->SpawnActor<AVRTanker>(); AddTickPrerequisiteActor(Tanker); Sky = GetWorld()->SpawnActor<AVRSky>(); } ReadParts(); ReadWorld(); Sound = NewObject<UVRSound>(this); Sound->RegisterComponent(); Sound->Setup(this); StartAt(0); Outside(false);
	// first what stands on the ground, then the player's eyes
	AddTickPrerequisiteActor(GetWorld()->GetFirstPlayerController());
}
void AVRJet::Say(const FString& T, double Sec) { Message = T; MessageTime = Sec; UE_LOG(LogTemp, Display, TEXT("VR: %s"), *T); }
void AVRJet::StartAt(int Start)
{
	StartNow = (Start+Starts.Num()) % Starts.Num(); FStart S = Starts[StartNow]; if (S.Tanker) { Tanker->Reset(); const FVector P = Tanker->Behind(StartBack, StartBelow); S.X = P.X; S.Y = P.Y; S.Z = P.Z; S.Heading = Tanker->Heading; S.Speed = AVRTanker::SPEED; } const double Toe = 0; Jet = FJet(); Crashed = false; FuelLb = 6900; GMax = 1; InBurner = false; Tipped = 0; SBrakeOut = false; Down = HandOn = false; LandI = 0; Pull = 0; Visit = EVisit::None; Enough = false; ChaseNew = true; LookAz = LookEl = 0; (void)Toe;
	Jet.P.Mass = 12100;
	if (S.Speed <= 0)
	{
		double Z = S.Z; FHitResult H; if (Trace(FVector(S.X, S.Y, S.Z+300), FVector(S.X, S.Y, S.Z-300), H)) Z = VR::Film(H.ImpactPoint).Z; for (int I = 0; I < 3; I++) Jet.G.Plane[I][0] = Z; jet_park(&Jet.P, &Jet.S, &Jet.G, S.X, S.Y, S.Heading); Lever = 0;
	}
	else { Lever = jet_trim(&Jet.P, &Jet.S, S.Speed, S.Z, S.Heading); Jet.S.Pos[0] = S.X; Jet.S.Pos[1] = S.Y; const double D = S.Gear ? 1 : 0; Jet.G.Lever = D; for (double& Q : Jet.G.Down) Q = D; Jet.G.Droop = 20*D; for (double& Q : Jet.G.Off) Q = 9; }
	jet_out(&Jet.P, &Jet.S, &Jet.O); InBurner = Lever > .78; SetActorLocationAndRotation(VR::World(Jet.Pos()), VR::World(Jet.S.Quat), false, nullptr, ETeleportType::TeleportPhysics); Say(S.Name, 2.5); if (Sound) Sound->Hush();
}
void AVRJet::Outside(bool b) { Outer = b; Eye->SetActive(!b); Chase->SetActive(b); ChaseNew = true; if (FJetPart* K = Parts.Find(TEXT("Collar"))) K->Get()->SetVisibility(!b); for (const TCHAR* N : {TEXT("Head"), TEXT("Neck")}) if (FJetPart* H = Parts.Find(N)) if (UPrimitiveComponent* C = Cast<UPrimitiveComponent>(H->Get())) { C->SetVisibility(b); C->SetCastHiddenShadow(true); } }          // in the cockpit the player's eyes are inside the head

// ------------------------------------------------------------------ controls. Asked directly from the player's controller, so that no assets are needed
static double Curve(double X, double Dead, double E) { const double A = FMath::Abs(X); return A < Dead ? 0 : FMath::Sign(X)*FMath::Pow((A-Dead)/(1-Dead), E); }
void AVRJet::Input(double Dt)
{
	APlayerController* C = Cast<APlayerController>(GetController()); FPlayInput I;
	FVRSticks& Hw = FVRSticks::Get(); if (Scripted && !Hw.Fake) { I = In; In.Gear = In.SBrake = In.View = In.Restart = In.Ahead = In.Next = false; }
	else if (C)
	{
		auto Ax = [&](const FKey& K) { return double(C->GetInputAnalogKeyState(K)); }; auto On = [&](const FKey& K) { return C->IsInputKeyDown(K); }; auto Hit = [&](const FKey& A, const FKey& B) { return C->WasInputKeyJustPressed(A) || C->WasInputKeyJustPressed(B); };
		static double Kp = 0, Kr = 0; auto Soft = [&](double& K, double W) { K += (W-K)*(1-FMath::Exp(-Dt/(W == 0 ? .06 : .16))); return FMath::Abs(K) < .003 ? 0. : K; };
		I.Pitch = FMath::Clamp(Curve(-Ax(EKeys::Gamepad_LeftY), .09, 1.6)+Soft(Kp, On(EKeys::Down)-On(EKeys::Up))*.8, -1., 1.); I.Roll = FMath::Clamp(Curve(Ax(EKeys::Gamepad_LeftX), .09, 1.7)+Soft(Kr, On(EKeys::Right)-On(EKeys::Left))*.7, -1., 1.);
		I.Yaw = double(On(EKeys::Gamepad_RightShoulder) || On(EKeys::E))-double(On(EKeys::Gamepad_LeftShoulder) || On(EKeys::Q)); I.Up = FMath::Max(Ax(EKeys::Gamepad_RightTriggerAxis), double(On(EKeys::LeftShift))); I.Down = FMath::Max(Ax(EKeys::Gamepad_LeftTriggerAxis), double(On(EKeys::LeftControl)));
		I.LookX = Curve(Ax(EKeys::Gamepad_RightX), .12, 1.4); I.LookY = Curve(Ax(EKeys::Gamepad_RightY), .12, 1.4); I.Brake = On(EKeys::Gamepad_FaceButton_Right) || On(EKeys::B); I.Gear = Hit(EKeys::Gamepad_FaceButton_Bottom, EKeys::G); I.SBrake = Hit(EKeys::Gamepad_FaceButton_Left, EKeys::X); I.View = Hit(EKeys::Gamepad_FaceButton_Top, EKeys::V);
		I.Restart = Hit(EKeys::Gamepad_Special_Left, EKeys::R); I.Ahead = Hit(EKeys::Gamepad_RightThumbstick, EKeys::C); I.Next = Hit(EKeys::Gamepad_DPad_Right, EKeys::N); float Mx, My; C->GetInputMouseDelta(Mx, My); LookAz = FMath::Clamp(LookAz+Mx*2.2, -165., 165.); LookEl = FMath::Clamp(LookEl+My*1.8, -60., 85.);
		// flight stick, throttle and pedals. They add to pad and keys; a throttle lever leads once it has been moved, until trigger or key are used again
		I.Pitch = FMath::Clamp(I.Pitch+Hw.Axis(EStick::Pitch), -1., 1.); I.Roll = FMath::Clamp(I.Roll+Hw.Axis(EStick::Roll), -1., 1.); I.Yaw = FMath::Clamp(I.Yaw+Hw.Axis(EStick::Yaw), -1., 1.); I.ToeL = Hw.Axis(EStick::ToeL); I.ToeR = Hw.Axis(EStick::ToeR); const FVector2D Hat = Hw.Hat(); I.LookX = FMath::Clamp(I.LookX+Hat.X, -1., 1.); I.LookY = FMath::Clamp(I.LookY+Hat.Y, -1., 1.);
		I.Gear |= Hw.Hit(EStick::Gear); I.View |= Hw.Hit(EStick::View); I.Ahead |= Hw.Hit(EStick::Ahead); I.Restart |= Hw.Hit(EStick::Restart); I.SBrakeTo = int(Hw.Hit(EStick::BrakeOut))-int(Hw.Hit(EStick::BrakeIn));
		static double Was = -1; static bool Leads = false; const double Hand = Hw.Lever(); if (Hand < 0) { Was = -1; Leads = false; } else { if (Was < 0 || I.Up > .15 || I.Down > .15) { Was = Hand; Leads = false; } if (FMath::Abs(Hand-Was) > .02) Leads = true; } if (Leads) I.Hand = Hand;
		In = I;
	}
	if (Task == ETask::Route && !Crashed) Pilot(I); else if (Task == ETask::Join && !Crashed) Join(I, Dt); else if (Task == ETask::Climb && !Crashed) Climb(I, Dt); else if (Task != ETask::None && !Crashed) Runway(I);
	if (I.View) Outside(!Outer);  if (I.Restart) { StartAt(StartNow); return; } if (Crashed) return;
	// throttle: stays where it is left. At full power without afterburner (.77) is a step: let the trigger go and pull it again to tip the grip and slide across
	const bool Right = I.Up > .15; auto Buzz = [&](float Str, float Sec) { if (C) C->PlayDynamicForceFeedback(Str, Sec, true, true, true, true); };
	const bool Real = I.Hand >= 0 && Task == ETask::None; if ((Scripted && ScriptThrottle >= 0) || Real) { const double W = Real ? I.Hand : ScriptThrottle, Q = Real ? 4 : .8, V = FMath::Clamp(W-Lever, -Q*Dt, Q*Dt); if (Lever < .77 && Lever+V > .77 && W > .78) { Tipped = FMath::Min(1., Tipped+Dt/(Real ? .05 : .12)); Lever = Tipped >= 1 ? .786 : .77; } else Lever += V; InBurner = Lever > .78; }
	else
	{
		if (!InBurner)
		{
			if (Lever >= .7699 && Right && !WasRight && Loose == 0) Loose = 1e-6;                                  // the push over the step begins
			if (Loose > 0) { Loose += Dt; Tipped = FMath::Min(1., Loose/.12); if (Loose > .20) { InBurner = true; Loose = 0; Lever = .79; Buzz(.75f, .18f); } }
			else { const double Was = Lever; Lever = FMath::Clamp(Lever+(I.Up-I.Down)*.62*Dt, 0., .77); if (Was < .7699 && Lever >= .77) Buzz(.35f, .08f); }
		}
		else { Lever = FMath::Clamp(Lever+(I.Up-I.Down)*.45*Dt, .77, 1.); if (Lever < .782) { InBurner = false; Lever = .77; Buzz(.3f, .08f); } }
	}
	if (Loose == 0) Tipped = FMath::Max(0., Tipped-Dt/.15); WasRight = Right;
	if (I.Gear) { if (OnGround) Say(TEXT("The jet stands on its wheels: gear stays down")); else { Jet.G.Lever = Jet.G.Lever > .5 ? 0 : 1; Say(Jet.G.Lever > .5 ? (Jet.Speed()*KT > 300 ? TEXT("Gear down - too fast, slow down below 300 knots") : TEXT("Gear down")) : TEXT("Gear up"), 2); } }
	if (I.SBrake) SBrakeOut = !SBrakeOut; if (I.SBrakeTo) SBrakeOut = I.SBrakeTo > 0; Jet.G.BrakeLever = SBrakeOut || (I.Brake && Jet.Speed() > 25) ? 1 : 0; /* rolling out, the air brakes help; standing or taxiing, only the wheels brake */ const double Toe = I.Brake ? FMath::Min(1., Jet.G.Toe[0]+Dt/.35) : 0; Jet.G.Toe[0] = FMath::Max(Toe, I.ToeL); Jet.G.Toe[1] = FMath::Max(Toe, I.ToeR);
	Jet.C.Pitch = I.Pitch; Jet.C.Roll = I.Roll; Jet.C.Yaw = I.Yaw*(OnGround ? 1 : .7); Jet.C.Throttle = FuelLb > 0 ? Lever : 0;
	if (FMath::Abs(I.LookX)+FMath::Abs(I.LookY) > 0) { LookAz = FMath::Clamp(LookAz+I.LookX*150*Dt, -165., 165.); LookEl = FMath::Clamp(LookEl+I.LookY*110*Dt, -60., 85.); } if (I.Ahead) LookAz = LookEl = 0;
}

// a plain pilot for tests: looks 1.7 seconds ahead along the river, rolls so that the lift points where he wants to go, and pulls
void AVRJet::Pilot(FPlayInput& I)
{
	const TArray<FVector2D>& R = Live->Route; if (R.Num() < 9) return; const FVector P = Jet.Pos(), V = Jet.Velocity(); const double T = 1.7, G0 = 9.80665; const FVector2D Me(P.X, P.Y); int N = 0; double D = 1e18; for (int K = 0; K < R.Num(); K++) { const double Q = FVector2D::DistSquared(R[K], Me); if (Q < D) { D = Q; N = K; } }
	const int Dir = ((R[FMath::Min(N+1, R.Num()-1)]-R[FMath::Max(N-1, 0)])|FVector2D(V.X, V.Y)) >= 0 ? 1 : -1; double Go = V.Size()*T; int K = N; while (Go > 0 && R.IsValidIndex(K+Dir)) { Go -= FVector2D::Distance(R[K], R[K+Dir]); K += Dir; }
	const FVector To(R[K].X, R[K].Y, .0052*(2600-R[K].Y)+Auto); FVector A = (To-P-V*T)*2/(T*T); A.Z = FMath::Clamp(A.Z, -8., 25.)+G0; const FVector J = Jet.ToJet(A); const double Err = FMath::RadiansToDegrees(FMath::Atan2(J.X, FMath::Max(J.Z, .5))), Nz = FMath::Clamp(J.Z/G0, .2, 8.);
	I.Roll = FMath::Clamp(Err/38-Jet.O.P*.0065, -1., 1.); const double Load = FMath::Abs(Err) > 50 ? FMath::Min(Nz, 1.5) : Nz; I.Pitch = FMath::Clamp(Load > 1 ? (Load-1)/8 : (Load-1)/4, -1., 1.); if (AutoSpeed > 0) ScriptThrottle = FMath::Clamp(.55+.03*(AutoSpeed-V.Size())+.035*FMath::Max(0., Jet.O.G-1), 0., 1.);
}

// a calm hand: rolls in one movement and stops. The wanted bank itself moves smoothly (never faster than Fast, deg/s) and the stick follows it. The same calculation as Hand in game/test/test_calm.py, where the numbers were searched
double AVRJet::RollTo(double Want, double Fast, double Dt)
{
	const FJetOut& O = Jet.O; if (!HandOn) { HandOn = true; HandAt = O.Bank; HandRate = O.P; } const double E = Want-HandAt, Go = FMath::Sign(E)*FMath::Min3(Fast, FMath::Sqrt(160*FMath::Abs(E)), 2.4*FMath::Abs(E)); HandRate += FMath::Clamp(Go-HandRate, -220*Dt, 220*Dt); HandAt += HandRate*Dt; return FMath::Clamp(HandRate/360+(HandAt-O.Bank)*.012+(HandRate-O.P)*.0012, -1., 1.);
}
// wings level, up at ClimbTo degrees, full afterburner: out of the valley
void AVRJet::Climb(FPlayInput& I, double Dt)
{
	const FJetOut& O = Jet.O; const double N = FMath::Cos(FMath::DegreesToRadians(O.Climb))/FMath::Max(.5, FMath::Cos(FMath::DegreesToRadians(O.Bank)))+FMath::Clamp((ClimbTo-O.Climb)*.22, -.6, 2.6); ScriptThrottle = 1; I.Roll = RollTo(0, 90, Dt); I.Pitch = FMath::Clamp(N > 1 ? (N-1)/8 : (N-1)/4, -1., 1.);
}

// takes off, or lands and stops: the test pilot of game/test/test_gear.py on the runway of the game
void AVRJet::Runway(FPlayInput& I)
{
	auto Lim = [](double X, double A = -1, double B = 1) { return FMath::Clamp(X, A, B); }; const FJetOut& O = Jet.O; const double V = Jet.Speed(), Kt = V*KT; const bool South = Task == ETask::TakeOff; const double H = RwH+(South ? 180 : 0), Hr = FMath::DegreesToRadians(H); const FVector F(-FMath::Sin(Hr), FMath::Cos(Hr), 0), R(FMath::Cos(Hr), FMath::Sin(Hr), 0), D = Jet.Pos()-RwC, N = Jet.ToWorld(VR::Y);
	const double A = D|F, B = D|R, High = D.Z-1.85, Nose = -FMath::RadiansToDegrees(FMath::Atan2(N|R, N|F)), Track = V > 5 ? -FMath::RadiansToDegrees(FMath::Atan2(Jet.Velocity()|R, Jet.Velocity()|F)) : Nose; auto Level = [&](double Bk) { return Lim(.025*(Bk-O.Bank)-.012*O.P); }; auto Steer = [&](double K) { return Lim(.12*(Nose-Lim(K*B, -6, 6))+.05*O.R); };          // Nose, Track: degrees left of the runway
	I.Brake = false; I.Yaw = 0; SBrakeOut = Task != ETask::TakeOff && V > 25 && Jet.G.Lever > .5;          /* air brakes: closed for the take-off, open on the approach and while rolling out, as real F-16 pilots do; closed again for taxiing */
	if (Task == ETask::TakeOff && RunUp > 0) { RunUp -= Decide; I.Brake = true; I.Pitch = I.Roll = 0; ScriptThrottle = .64; return; }          // 82 % of the thrust without afterburner: more and the locked wheels slide (game/test/test_gear.py)
	if (Task == ETask::TakeOff) { ScriptThrottle = 1; if (OnGround) I.Yaw = Steer(.25); I.Pitch = Kt < 140 ? 0 : Lim((11-O.Pitch)*.25-.10*O.Q); I.Roll = Level(0); if (High > 15 && Jet.G.Lever > .5) Jet.G.Lever = 0; return; }
	if (OnGround && !Down && High < 5) { Down = true; /* right after a start in the air OnGround can still be the old one */ TouchPitch = O.Pitch; }
	if (Down) { ScriptThrottle = 0; const bool Slow = Kt < 120; const double Dt = Decide; NoseAt = Slow ? FMath::Max(-2., NoseAt-3.5*Dt) : O.Pitch; I.Brake = Slow && NoseAt < 0 && V > .5; I.Pitch = Slow ? (NoseAt > -2 ? Lim((NoseAt-O.Pitch)*.2-.1*(O.Q+3.5)) : 0) : /* below 120 knots the nose comes down slowly, then it brakes */ Lim((FMath::Min(12., TouchPitch+FMath::Max(0., 145-Kt)*.12)-O.Pitch)*.2-.1*O.Q); I.Roll = Level(0); I.Yaw = Steer(.25); return; }
	const bool Flare = High < 20; const double Go = -RwL/2+300-A, Path = Flare ? -FMath::RadiansToDegrees(FMath::Atan((.5+High*.20)/V)) : -3+Lim(.06*(Go*FMath::Tan(FMath::DegreesToRadians(3.))-High), -1.5, 1.5), Bk = Flare ? 0 : Lim(-.10*B+.6*Track*1., -15, 15); LandI = Lim(LandI+(O.Alpha-11)*.0012, -.25, .35);
	I.Pitch = Lim((Path-O.Climb)*.16-.02*O.Q); I.Roll = Level(Bk); /* the open air brakes slow it down: the throttle closes only over the last six metres, or it drops onto the runway (4.4 m/s instead of 2) */ ScriptThrottle = Flare ? .40*FMath::Clamp(High/6, 0., 1.) : Lim(.22+LandI+.06*(O.Alpha-11), 0, .77);
}

// flies to the tanker and holds the receptacle where the boom can reach it, with stick and throttle only. The same calculation as Join.fly() in game/test/test_join.py, where it was tuned
bool AVRJet::Hooked() const { return Tanker && Tanker->Boom == AVRTanker::EBoom::Hooked; }
void AVRJet::Join(FPlayInput& I, double Dt)
{
	// the tanker has already moved for this picture and the jet has not, hence the way of one picture (3.3 m)
	if (!Tanker) return; auto Lim = [](double X, double A, double B) { return FMath::Clamp(X, A, B); }; const FVector F = Tanker->Velocity()/AVRTanker::SPEED, R(F.Y, -F.X, 0), D = Receptacle()+Jet.Velocity()*Fine-Tanker->Pos, V = Jet.Velocity()-Tanker->Velocity(), Rel(D|F, D|R, D.Z), Vel(V|F, V|R, V.Z); const FJetOut& O = Jet.O;
	const FVector Con = Tanker->Spot(-26.14, 0, -7.02), Pre = Tanker->Spot(-39.34, 0, -14.64); const double Way = (Con-Pre).Size(), Pace = .33; if (Visit == EVisit::None) { Visit = EVisit::Join; VisitTime = VisitSum = 0; VisitLever = Lever; VisitBias = FVector2D::ZeroVector; } VisitTime += Dt; const double T = VisitTime;
	FVector Goal = Pre; double Moves = 0, Fast = 1.5; switch (Visit) { case EVisit::Join: Goal = Pre+FVector(-6, 0, -2); Fast = 28; break; case EVisit::In: Goal = Pre+(Con-Pre)*FMath::Min(1., T*Pace/Way)+FVector(0, .55*Smooth(14, 22, T)*(1-Smooth(34, 44, T)), 0); Moves = T*Pace < Way ? Pace*.87 : 0; Fast = 1; break; case EVisit::Hold: Goal = Con; Fast = .33; break; case EVisit::Back: Goal = Pre+FVector(-12, 0, -6); Fast = 2.5; break; default: break; }
	const FVector E = Goal-Rel; const double Dist = E.Size(); EVisit Next = Visit; if (Visit == EVisit::Join && Dist < 3) Next = EVisit::Pre; else if (Visit == EVisit::Pre && T > 12 && Dist < 1) Next = EVisit::In; else if (Visit == EVisit::In && (Con-Rel).Size() < .35 && Vel.Size() < .25) Next = EVisit::Hold; else if (Visit == EVisit::Hold && Enough) Next = EVisit::Back; else if (Visit == EVisit::Back && Rel.X < Pre.X-4) Next = EVisit::Away;
	if (Visit == EVisit::Away) { I.Pitch = T > 1.1 ? .25 : 0; I.Roll = RollTo(75, 80, Dt); ScriptThrottle = .6; return; }
	const double Near = Lim(1-Dist/40, 0, 1), Most = .4+4*(1-Near), Vf = Moves+FMath::Sign(E.X)*FMath::Min3(Fast, .22*FMath::Abs(E.X), FMath::Sqrt(.7*FMath::Abs(E.X))), Dv = Vf-Vel.X; const double Vs[2] = {Lim(.55*E.Y, -Most, Most), Lim(.55*E.Z, -Most, Most)};
	VisitBias.X = Lim(VisitBias.X+Near*.1*E.Y*Dt, -.5, .5); VisitBias.Y = Lim(VisitBias.Y+Near*.1*E.Z*Dt, -.5, .5); const double G0 = 9.80665, As = Lim(1.3*(Vs[0]-Vel.Y)+VisitBias.X, -5, 5), Au = Lim(1.3*(Vs[1]-Vel.Z)+VisitBias.Y, -4, 6), Load = VR::Hypot(As, G0+Au)/G0, Want = FMath::RadiansToDegrees(FMath::Atan2(As, G0+Au));
	if (FMath::Abs(Dv) < 3) VisitSum = Lim(VisitSum+.006*Dv*Dt, -.3, .3); I.Pitch = Lim(Load > 1 ? (Load-1)/8 : (Load-1)/4, -1, 1); I.Roll = Lim((Want-O.Bank)*.045-O.P*.009, -1, 1); I.Yaw = 0; ScriptThrottle = Lim(VisitLever+VisitSum+.12*Dv, 0, .77);
	if (Next != Visit) { UE_LOG(LogTemp, Display, TEXT("VR: visit %d after %.1f s"), int(Next), T); Visit = Next; VisitTime = 0; }
}

// ------------------------------------------------------------------ smoke of the tyres, fuel spray
// Looked at before: two F-16s at touchdown, picture by picture (YouTube 6ERJs_6f9Ss, Nellis, and oCNuZDa6zJY): first a dark little swirl right at the tyre, after a tenth of a second a bluish cloud of 1.5 to 2 m through which one can see, after half a second it is gone; each wheel has its own, and it stays where the wheel touched.
// Fuel: F-16 letting go of a KC-135 (YouTube 12XR2oJ9wD0, 3:20): white torn mist from the tip of the nozzle backwards over the right side of the back, bluish haze at the tail, gone after .7 s
/* where the camera will be in this picture. It is moved after this, so its place is the one of the step before: at 200 m/s some metres beside. It goes on as it did, except at a cut */
void AVRJet::See(double Dt)
{
	const APlayerController* Pc = GetWorld()->GetFirstPlayerController(); if (!Pc || !Pc->PlayerCameraManager) return;
	const FVector Seen = Pc->PlayerCameraManager->GetCameraLocation(), Way = Seen-EyeWas; EyeNow = Seen+(Way.Size() < 100*(Jet.Speed()*Dt*1.3+.05) ? Way : FVector::ZeroVector); EyeWas = Seen;
}
/* Vapour in hard turns: the same calculated cloud as in the film (vehicles/f16c/vapour/calc.py), as a 3D texture that M_Vapour looks through step by step, and the trails of the wing tips as round threads. How much water condenses hangs on the load: the lift, and with it the drop in pressure over the wing, grows with it at every speed.
   The shape stands over the wing and only changes slowly (3 m/s at 247 m/s), or it flashes: see calm.py there. High up the air is dry and there is none */
static double Thread(const double (&T)[6][8], double G, double M)          // from the tables below: load, metres behind the tip
{
	static const double Gs[] = {3, 4, 5, 6, 7, 9}, Ms[] = {2, 5, 10, 20, 30, 45, 70, 100}; if (M >= 100) return 0; const double Less = FMath::Clamp((G-2.2)/.8, 0., 1.)*FMath::Min(1., M/2)*(1-FMath::SmoothStep(25., 55., M));          /* gone after 55 m: as in the film the owner approved; longer ones looked like painted lines */
	 G = FMath::Clamp(G, 3., 9.); M = FMath::Max(M, 2.);
	int I = 0, J = 0; while (I < 4 && G > Gs[I+1]) I++; while (J < 6 && M > Ms[J+1]) J++; const double A = (G-Gs[I])/(Gs[I+1]-Gs[I]), B = (M-Ms[J])/(Ms[J+1]-Ms[J]); return Less*FMath::Lerp(FMath::Lerp(T[I][J], T[I][J+1], B), FMath::Lerp(T[I+1][J], T[I+1][J+1], B), A);
}
void AVRJet::Vapour(double Dt)
{
	const double V = Jet.Speed(), H = Jet.Pos().Z+609.6, Damp = Crashed ? 0 : Humid*(1-FMath::SmoothStep(1500., 4500., H)), Now = V > 60 ? Jet.O.G : 0; Mist += (Now-Mist)*(1-FMath::Exp(-Dt/(Now > Mist ? .07 : .10))); Stream += Dt*V*.012;
	const FVector Sun = Sky ? Sky->ToSun() : FVector::UpVector; if (Mist > 1.9 && Damp > .01) { const int K = SunTurn = (SunTurn+1) % 3; FHitResult Hit; const FVector D = VR::FilmDir(Sun), P = Jet.Pos()+FVector(0, 0, 1)+D*(K ? 40 : 1)-FVector(0, 0, FMath::Min(8.*K, .5*AglM)); SunIs[K] = Sun.Z > 0 && !Trace(P, P+D*12000, Hit) ? 1 : 0; } SunSee += ((SunIs[0]+SunIs[1]+SunIs[2])/3-SunSee)*(1-FMath::Exp(-Dt/.10));          /* three beams in turn, one a picture and only when there is vapour (each goes through 12 km of land); two of them 8 and 16 m lower: the trees on the ridges throw shadows too, but one cannot hit them */          // does a mountain stand before the sun?
	// the cloud over strakes and wing: a box round the jet, seen from inside; the material does the rest
	const bool On = Mist > 2.3 && Damp > .01, Warm = VeilAge < 4; VeilAge += Dt; if (!Veil && Humid > 0)          /* made at once and shown empty for some seconds: Unreal gets a material ready only when it is first drawn, and the cloud popped up a third of a second late in the first hard turn */
	{
		UMaterialInterface* M = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Vehicles/f16c/special/M_Vapour.M_Vapour")); if (!M) { Humid = 0; return; } Veil = NewObject<UProceduralMeshComponent>(this); Veil->SetupAttachment(Model); Veil->SetCollisionEnabled(ECollisionEnabled::NoCollision); Veil->SetCastShadow(false); Veil->RegisterComponent();
		TArray<FVector> P; for (int I = 0; I < 8; I++) P.Add(VR::Model(I & 1 ? 5.1 : -5.1, I & 2 ? 4.1 : -6.2, I & 4 ? 2.35 : -.35)); static const int Q[6][4] = {{0, 2, 1, 3}, {4, 5, 6, 7}, {0, 1, 4, 5}, {2, 6, 3, 7}, {0, 4, 2, 6}, {1, 3, 5, 7}}; TArray<int32> T; for (auto& F : Q) T.Append({F[0], F[1], F[2], F[2], F[1], F[3]});
		Veil->CreateMeshSection(0, P, T, {}, {}, TArray<FColor>(), {}, false); VeilMat = UMaterialInstanceDynamic::Create(M, this); Veil->SetMaterial(0, VeilMat);
	}
	if (Veil) Veil->SetVisibility(On || Warm); auto Axis = [&](const FVector& D) { const FVector L = Model->GetComponentTransform().InverseTransformVectorNoScale(D); return FLinearColor(float(L.X), float(-L.Y), float(L.Z)); };
	if (On)
	{
		static const double Ld[] = {4, 5.5, 7, 9}; float W[4] = {0, 0, 0, 0}; const double Gn = FMath::Min(Mist, 9.); if (Gn < 4) W[0] = float((Gn-2.3)/1.7); else { int I = 0; while (I < 2 && Gn > Ld[I+1]) I++; const float F = float((Gn-Ld[I])/(Ld[I+1]-Ld[I])); W[I] = 1-F; W[I+1] = F; } const float D = float(Damp);
		FLinearColor S = Axis(Sun); S.A = float(SunSee); VeilMat->SetVectorParameterValue(TEXT("Loads"), FLinearColor(W[0]*D, W[1]*D, W[2]*D, W[3]*D)); VeilMat->SetVectorParameterValue(TEXT("ToSun"), S); VeilMat->SetVectorParameterValue(TEXT("Up"), Axis(FVector::UpVector)); VeilMat->SetScalarParameterValue(TEXT("Load"), float(Mist)); VeilMat->SetScalarParameterValue(TEXT("Drift"), float(Stream)); VeilMat->SetScalarParameterValue(TEXT("Burn"), float(Jet.O.Burner)); VeilMat->SetScalarParameterValue(TEXT("Swift"), float(Swift));
	}
	/* the trails stay where the wing tips were and sink a little. How thick (light that gets through the middle = exp(-thick)) and how wide (metres) 2, 5, 10, 20, 30, 45, 70, 100 m behind the tip at 3, 4, 5, 6, 7, 9 g: printed by for_game.py */
	static const double Thick[6][8] = {{0.00, 0.07, 0.15, 0.14, 0.09, 0.03, 0.00, 0.00}, {0.06, 0.22, 0.35, 0.34, 0.25, 0.14, 0.03, 0.00}, {0.16, 0.40, 0.58, 0.58, 0.46, 0.29, 0.12, 0.02}, {0.29, 0.59, 0.80, 0.83, 0.69, 0.48, 0.25, 0.09}, {0.43, 0.75, 0.97, 1.07, 0.93, 0.69, 0.40, 0.19}, {0.66, 0.96, 1.24, 1.46, 1.42, 1.15, 0.76, 0.45}};
	static const double Wide[6][8] = {{.03, .03, .05, .05, .05, .04, .04, .04}, {.03, .05, .07, .08, .08, .07, .05, .05}, {.04, .07, .09, .10, .10, .10, .08, .05}, {.05, .08, .11, .12, .12, .12, .11, .09}, {.06, .10, .13, .15, .15, .14, .13, .12}, {.09, .14, .18, .20, .19, .19, .18, .17}};
	constexpr int MOSTT = 160; bool Any = false; const FVector Cg(0, Jet.Cg(), 0);
	for (int K = 0; K < 2; K++)
	{
		TArray<FTrail>& A = Trails[K]; const int S = K ? -1 : 1; const FVector Tip = Jet.Pos()+Jet.ToWorld(FVector(S*4.88, -4.30, .012+.316*(K ? BendL : BendR))-Cg); if (A.Num() && FVector::Dist(A.Last().P, Tip) > 40) A.Reset(); for (FTrail& Q : A) Q.P.Z -= .8*Dt;
		const double Far = A.Num() ? A.Last().Far+FVector::Dist(A.Last().P, Tip) : 0, Amt = Mist*(Damp > .01 ? 1 : 0); if (A.Num() > 1 && A.Last().Far-A[A.Num()-2].Far < .9 && Far-A[A.Num()-2].Far < 1.3) A.Last() = {Tip, 0, Amt, A[A.Num()-2].Far+FVector::Dist(A[A.Num()-2].P, Tip)}; else A.Add({Tip, 0, Amt, Far});
		while (A.Num() && (A.Last().Far-A[0].Far > 58 || A.Num() >= MOSTT)) A.RemoveAt(0); for (const FTrail& Q : A) Any |= Q.Amt > 2.9;
	}
	if (!Ribbon && Humid <= 0) return;
	if (!Ribbon) { Ribbon = NewObject<UProceduralMeshComponent>(this); Ribbon->SetupAttachment(Model); Ribbon->SetUsingAbsoluteRotation(true); Ribbon->SetUsingAbsoluteScale(true); Ribbon->SetUsingAbsoluteLocation(true); Ribbon->SetCollisionEnabled(ECollisionEnabled::NoCollision); Ribbon->SetCastShadow(false); Ribbon->RegisterComponent(); }
	Ribbon->SetVisibility(Any || Warm); if (!Any && !Warm) return; const FVector Zero = VR::World(Jet.Pos()); Ribbon->SetWorldLocationAndRotation(Zero, FQuat::Identity);
	TArray<FVector> Vx, Nm; TArray<FVector2D> Uv; TArray<FColor> Cl; TArray<FProcMeshTangent> Tg; const bool New = Ribbon->GetNumSections() == 0; TArray<int32> Tri; Vx.Reserve(MOSTT*4);
	for (int K = 0; K < 2; K++) for (int I = 0; I < MOSTT; I++)
	{
		const TArray<FTrail>& A = Trails[K]; const int J = FMath::Min(I, A.Num()-1); FVector P = FVector::ZeroVector, Side(0, 0, 1); double T = 0;
		if (J >= 0 && A.Num() > 1)
		{
			const FTrail& Q = A[J]; const double M = A.Last().Far-Q.Far; const FVector D = VR::World(A[FMath::Min(J+1, A.Num()-1)].P-A[FMath::Max(J-1, 0)].P).GetSafeNormal(); P = VR::World(Q.P)-Zero; const FVector To = EyeNow-Zero-P; const double Off = To.Size()/100, Real = Thread(Wide, Q.Amt, M)+.02, Rad = FMath::Max(Real, Off*.0005);          /* never thinner than a dot of the screen, but then fainter */
			Side = (D^To).GetSafeNormal()*Rad*220; T = Thread(Thick, Q.Amt, M)*Damp*Real/Rad/FMath::Max((D^To.GetSafeNormal()).Size(), .25);          /* seen along the thread there is more of it in the way */
		}
		const FColor C(255, 255, 255, uint8(FMath::Clamp(T/3, 0., 1.)*255)); for (int E = 0; E < 2; E++) { Vx.Add(P+Side*(E ? 1 : -1)); Nm.Add(FVector::UpVector); Uv.Add(FVector2D(0, E ? 1 : -1)); Cl.Add(C); Tg.Add(FProcMeshTangent(1, 0, 0)); }
		if (New && I < MOSTT-1) { const int B = (K*MOSTT+I)*2; Tri.Append({B, B+1, B+2, B+2, B+1, B+3}); }
	}
	if (New) { Ribbon->CreateMeshSection(0, Vx, Tri, Nm, Uv, Cl, Tg, false); if (UMaterialInterface* M = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Vehicles/f16c/special/M_Trail.M_Trail"))) { ThreadMat = UMaterialInstanceDynamic::Create(M, this); Ribbon->SetMaterial(0, ThreadMat); } } else Ribbon->UpdateMeshSection(0, Vx, Nm, Uv, Cl, Tg);
	if (ThreadMat) ThreadMat->SetVectorParameterValue(TEXT("ToSun"), FLinearColor(float(Sun.X), float(Sun.Y), float(Sun.Z), float(SunSee)));
}
void AVRJet::Puff(double Dt)
{
	const FVector Vj = Jet.Velocity(); const FJetGear& G = Jet.G; auto R = [&](double A, double B) { return Dice.FRandRange(float(A), float(B)); };
	// a tyre smokes as long as it turns slower than the jet rolls, so most at the first touch and hardly when it hops and comes down again
	for (int I = 0; I < 3; I++)
	{
		const double Rad = I ? .353 : .229, V = Jet.Speed(), Slip = G.Load[I] > 2000 && V > 30 ? FMath::Clamp(1-FMath::Abs(G.Spin[I])*Rad/V, 0., 1.) : 0; if (Slip < .06 || Smoke <= 0) { Owed[I] = 0; continue; }
		for (Owed[I] += Dt*(I ? 640 : 240)*FMath::Min(1., Slip*2); Owed[I] >= 1; Owed[I] -= 1)
		{
			const FVector At = Jet.Pos()+Jet.ToWorld(Jet.Wheel(I)-FVector(0, R(.05, .35), 0)), Side = Jet.ToWorld(VR::X)*(I == 2 ? 1 : I ? -1 : 0);          // thrown backwards and up by the tyre, outwards by the air under the wing
			const double Ago = R(0, 1)*Dt;          /* spread over the time since the last step, or they fly in packets */
			Puffs.Add({At-Vj*Ago+FVector(R(-.10, .10), R(-.10, .10), R(.04, .22)), Vj*R(.02, .48)+Side*R(-.6, 3.4)+FVector(R(-1.3, 1.3), R(-1.3, 1.3), R(.2, 4.2)), Ago-Dt, R(.35, 1.05), R(.16, .34), R(.7, 2.3), R(.20, .46)*(I ? 1 : .6)*Smoke, R(1, 1.7), R(0, 360), Dice.RandRange(0, 9999), false});
		}
	}
	const bool Hook = Hooked(); if (WasHooked && !Hook) SprayLeft = .55; WasHooked = Hook;
	if (SprayLeft > 0)
	{
		const double K = FMath::Min(1., SprayLeft/.30); SprayLeft -= Dt;
		for (Owed[3] += Dt*420*K; Owed[3] >= 1; Owed[3] -= 1) Puffs.Add({FVector(R(-.05, .12), -1.16-Jet.Cg()+R(-.06, .06), .66+R(-.02, .05)), FVector(R(.2, 4.2), -R(9, 20), R(.8, 2.8)), -R(0, 1)*Dt, R(.11, .26), R(.06, .12), R(.40, .95), R(.30, .60)*K*Spray, R(1.8, 3.4), R(-10, 10), Dice.RandRange(0, 9999), true});
	}
	for (int I = Puffs.Num()-1; I >= 0; I--)
	{
		FPuff& P = Puffs[I]; const double Dp = P.Age < 0 ? Dt+P.Age : Dt; P.Age = FMath::Max(0., P.Age)+Dp; if (P.Age > P.Life) { Puffs.RemoveAtSwap(I); continue; }          /* a new one has lived only a part of this step */
		if (P.Fuel) { P.V.Y += (-62-P.V.Y)*(1-FMath::Exp(-Dp/.085)); P.V.X *= FMath::Exp(-Dp/.12); }          /* the air takes it along; close to the skin it is slower than the jet */
		else { P.V *= FMath::Exp(-Dp/.16); P.V.Z += .5*Dp; }
		P.P += P.V*Dp;
	}
	if (!Puffs.Num() && !Clouds.Num()) return;
	constexpr int MOST = 260; if (!Clouds.Num()) if (UMaterialInterface* M = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Vehicles/f16c/special/M_Cloud.M_Cloud"))) for (int I = 0; I < MOST; I++)
	{
		UStaticMeshComponent* D = NewObject<UStaticMeshComponent>(this); D->SetStaticMesh(LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Plane.Plane"))); D->SetupAttachment(Model); D->SetUsingAbsoluteRotation(true); D->SetUsingAbsoluteScale(true); D->SetUsingAbsoluteLocation(true); D->SetCollisionEnabled(ECollisionEnabled::NoCollision); D->SetCastShadow(false); D->SetVisibility(false); D->RegisterComponent();
		CloudMats.Add(UMaterialInstanceDynamic::Create(M, this)); D->SetMaterial(0, CloudMats.Last()); Clouds.Add(D);
	}
	const FVector Eye_ = EyeNow;
	for (int I = 0; I < Clouds.Num(); I++)
	{
		const bool On = I < Puffs.Num(); Clouds[I]->SetVisibility(On); if (!On) continue; const FPuff& P = Puffs[I]; const double K = P.Age/P.Life, Grow = 1-FMath::Exp(-P.Age/(P.Fuel ? .07 : .15)), Size = P.Small+(P.Big-P.Small)*Grow;
		const FVector At = VR::World(P.Fuel ? Jet.Pos()+Jet.ToWorld(P.P) : P.P), To = (Eye_-At).GetSafeNormal(); const FVector Along = P.Fuel ? VR::World(Jet.ToWorld(P.V)).GetSafeNormal() : FVector::UpVector; FQuat Q = FRotationMatrix::MakeFromZX(To, Along).ToQuat(); Q = Q*FQuat(FVector::UpVector, FMath::DegreesToRadians(P.Turn));
		Clouds[I]->SetWorldLocationAndRotation(At, Q); Clouds[I]->SetWorldScale3D(FVector(Size*P.Long, Size, 1)); UMaterialInstanceDynamic* M = CloudMats[I]; M->SetScalarParameterValue(TEXT("Cover"), float(P.Thick*FMath::Min(1., P.Age/(P.Fuel ? .008 : .02))*FMath::Pow(1-K, 1.4))); M->SetScalarParameterValue(TEXT("Seed"), float(P.Seed)); M->SetScalarParameterValue(TEXT("Torn"), float(P.Fuel ? .60 : .50+.35*K)); M->SetScalarParameterValue(TEXT("Soft"), P.Fuel ? 3.f : 14.f); M->SetScalarParameterValue(TEXT("White"), float(P.Fuel ? .92 : FMath::Lerp(.12, .46, FMath::Min(1., P.Age/.12))));
	}
}

// ------------------------------------------------------------------ ground
bool AVRJet::Trace(const FVector& A, const FVector& B, FHitResult& H) const { FCollisionQueryParams Q(SCENE_QUERY_STAT(VRGround), true, this); return GetWorld()->LineTraceSingleByChannel(H, VR::World(A), VR::World(B), ECC_WorldStatic, Q); }
void AVRJet::Feel()
{
	FHitResult H; const FVector P = Jet.Pos(); AglM = Trace(P+FVector(0, 0, 2), P-FVector(0, 0, 4000), H) ? P.Z-VR::Film(H.ImpactPoint).Z : 4000.; double Grip = 1; bool Any = false;
	for (int I = 0; I < 3; I++)
	{
		double* L = Jet.G.Plane[I]; L[0] = -1e6; L[1] = L[2] = 0; if (AglM > 40 || Jet.G.Down[I] < .9) continue;
		/* The collision surface of the runway misses strips about 11 cm wide (measured at two places): the ray of a wheel falls through to the ground 10.6 cm below, and the leg springs out for 1/480 s (flash in the film, found by the owner on 1 January 2027). A tyre stands on a patch of some 20 cm and bridges that, so lower ground only counts if there is no concrete 20 cm beside it */
		const FVector W = P+Jet.ToWorld(Jet.Wheel(I)); bool Hits = false; for (int K = 0; K < 4; K++) { const FVector Off(K == 0 ? 0 : K == 2 ? -.2 : .2, K == 0 ? 0 : K == 1 ? .2 : -.2, 0); FHitResult T; if (!Trace(W+Off+FVector(0, 0, 3), W+Off-FVector(0, 0, 40), T) || VR::FilmDir(T.ImpactNormal).Z < .5) continue; const bool Slab = T.GetComponent() && T.GetComponent()->ComponentHasTag(TEXT("Concrete")); if (Slab || !Hits) H = T; Hits = true; if (Slab) break; }
		if (!Hits) continue;
		const FVector N = VR::FilmDir(H.ImpactNormal), C = VR::Film(H.ImpactPoint); if (N.Z < .5) continue; L[1] = -N.X/N.Z; L[2] = -N.Y/N.Z; L[0] = C.Z-L[1]*C.X-L[2]*C.Y;
		const bool Hard = H.GetComponent() && H.GetComponent()->ComponentHasTag(TEXT("Concrete")); if (!Any || !Hard) Grip = Hard ? 1 : .5; Any = true; if (H.GetComponent() && H.GetComponent()->ComponentHasTag(TEXT("Water")) && W.Z < C.Z+.1) Crash(TEXT("In the river"));
	}
	Jet.G.Grip = Grip;
}
void AVRJet::Touch(const FVector& Was)
{
	// points of the outside of the jet, in the model: did one of them go through something since the last picture?
	static const FVector Pt[] = {{0, 6.9, -.2}, {0, 1.9, -.93}, {0, -1, -.95}, {.72, -4.5, -1.2}, {-.72, -4.5, -1.2}, {0, -7.6, -.42}, {0, -7.6, 3.2}, {5, -3, 0}, {-5, -3, 0}, {2.8, -7.4, -.35}, {-2.8, -7.4, -.35}}; const FVector P = Jet.Pos(), V = Jet.Velocity();
	if (AglM < 400) for (int I = 0; I < UE_ARRAY_COUNT(Pt); I++)
	{
		const FVector Q = Jet.ToWorld(Pt[I]-FVector(0, Jet.Cg(), 0)); FHitResult H; if (!Trace(Was+Q, P+Q+V*.004, H)) continue; const double Hit = -(VR::FilmDir(H.ImpactNormal)|V);
		if (OnGround && I >= 3 && I <= 5 && Hit < 4) { Shake = 1; if (MessageTime <= 0) Say(TEXT("Tail strike"), 1.5); continue; }
		Crash(H.GetComponent() && H.GetComponent()->ComponentHasTag(TEXT("Water")) ? TEXT("Into the water") : TEXT("Crashed")); return;
	}
	if (Tanker && FVector::DistSquared(P, Tanker->Pos) < 40.*40) for (const FVector& Q : Pt) for (int K = 0; K < 3; K++) if (Tanker->Hits(FMath::Lerp(Was, P, K/3.)+Jet.ToWorld(Q-FVector(0, Jet.Cg(), 0)))) { Crash(TEXT("Into the tanker")); return; }
	if (AglM < 45 && Land) for (int I : {0, 2, 5, 7, 8}) for (int K = 0; K < 3; K++) if (Land->HitsTree(FMath::Lerp(Was, P, K/3.)+Jet.ToWorld(Pt[I]-FVector(0, Jet.Cg(), 0)))) { Crash(TEXT("Into the trees")); return; }
	for (int I = 0; I < 3; I++) if (Jet.G.Off[I] == 0 && Jet.G.Sink[I] > 6.5) { Crash(TEXT("Landed too hard: the gear broke")); return; }
	if (OnGround && FMath::Abs(Jet.O.Bank) > 50) Crash(TEXT("Rolled over"));
}
void AVRJet::Crash(const FString& Why) { if (Crashed) return; Crashed = true; CrashTime = 0; Shake = 3; Say(Why+TEXT(". View button or R: again"), 1e9); if (!Outer) Outside(true); if (APlayerController* C = Cast<APlayerController>(GetController())) C->PlayDynamicForceFeedback(1, .6f, true, true, true, true); }

// ------------------------------------------------------------------ one picture
void AVRJet::Tick(float Dt)
{
	Super::Tick(Dt); const double D = FMath::Clamp<double>(Dt, 1e-4, .1); MessageTime -= D; Clock += D;
	/* filmed with partial pictures, the game takes smaller steps; the pilot still decides once per picture of the film, or he would fly another way */
	Fine = D; if (Left <= 0) { const AVRMode* Md = Scripted ? GetWorld()->GetAuthGameMode<AVRMode>() : nullptr; Left = Md ? FMath::Max(1, FMath::RoundToInt(Md->Step()/D)) : 1; Decide = D*Left; Input(Decide); } Left--;
	if (!Crashed)
	{
		Feel(); const FVector Was = Jet.Pos(); const int N = FMath::Max(1, FMath::CeilToInt(D*480-1e-6)); for (int I = 0; I < N; I++) Jet.Step(D/N);
		OnGround = Jet.G.Wow > 0; const double Flow = 1500+9500*FMath::Pow(FMath::Clamp(Jet.S.Power/50, 0., 1.), 1.6)+45000*Jet.O.Burner; FuelLb = FMath::Max(0., FuelLb-Flow/3600*D); if (Hooked()) FuelLb = FMath::Min(6900., FuelLb+2400./60*D); /* ESTIMATE: 2,400 lb a minute */ Jet.P.Mass = 12100-(6900-FuelLb)*.4536; GMax = FMath::Max(GMax, Jet.O.G);
		if (OnGround && Jet.Speed() < 1 && FuelLb < 6890) { FuelLb = FMath::Min(6900., FuelLb+400*D); if (MessageTime <= 0) Say(TEXT("Refuelling"), 1); }
		if (!FMath::IsFinite(Jet.S.Pos[0]+Jet.S.Vel[0]+Jet.S.Om[1])) Crash(TEXT("Lost")); else Touch(Was);
		if (!OnGround && !Warned && Jet.G.Lever < .5 && AglM < 60 && Jet.Speed()*KT < 185 && Jet.O.Vz < -1) { Say(TEXT("Landing gear!"), 2); Warned = true; } if (AglM > 200 || Jet.G.Lever > .5) Warned = false;
	}
	else CrashTime += D;
	SetActorLocationAndRotation(VR::World(Jet.Pos()), VR::World(Jet.S.Quat), false, nullptr, ETeleportType::None); if (Tanker) Tanker->Operate(this, D); Animate(D); Look(D); Gauges(D); Sound->Hear(this, D); if (AVRMode* M = GetWorld()->GetAuthGameMode<AVRMode>()) M->AfterMove(this, Dt);
}

// ------------------------------------------------------------------ moving parts, as in film/rig.py
void AVRJet::Turn(const TCHAR* Name, const FQuat& Q) { if (FJetPart* P = Parts.Find(Name)) P->Get()->SetRelativeRotation(P->Rest*Q); }
void AVRJet::Key(const TCHAR* Name, FName K, double V) { FJetPart* P = Parts.Find(Name); if (const FName* M = P && P->Soft ? P->Keys.Find(K) : nullptr) if (!M->IsNone()) P->Soft->SetMorphTarget(*M, float(V), false); }
void AVRJet::Animate(double Dt)
{
	const FJetOut& O = Jet.O; const FJetGear& G = Jet.G; const FVector X = VR::X, Y = VR::Y, Z = VR::Z; auto R = [&](double A, const FVector& Ax) { return VR::Turn(A, Ax); }; using FM = FMath;
	const double Da = O.Flaperon, De = O.Tail, Dd = O.DTail, Lef = O.Lef, Dr = G.Droop;
	Turn(TEXT("Flaperon R"), R(-Da+Dr, X)); Turn(TEXT("Flaperon L"), R(Da+Dr, X)); Turn(TEXT("Stabilator R"), R(De-Dd, X)); Turn(TEXT("Stabilator L"), R(De+Dd, X)); Turn(TEXT("Rudder"), R(O.Rudder, X)); Turn(TEXT("Leading-edge flap R"), R(-Lef, X)); Turn(TEXT("Leading-edge flap L"), R(-Lef, X));
	// the door of the receptacle: open from the way to the tanker until it is left behind; open, it is the ramp to the hole
	SlotDoor = FMath::FInterpConstantTo(SlotDoor, Visit != EVisit::None && Visit != EVisit::Away ? 24. : 0., Dt, 16.); Turn(TEXT("Refuelling door"), R(SlotDoor, X));
	for (const TCHAR* S : {TEXT("R"), TEXT("L")}) { Turn(*FString::Printf(TEXT("Speed brake upper %s"), S), R(-G.SBrake, X)); Turn(*FString::Printf(TEXT("Speed brake lower %s"), S), R(G.SBrake, X)); }
	// wings bend with the load like a spring that calms down (vehicles/f16c/wing_bend.py), and tremble at a high angle of attack
	auto F = [](double Q) { return .0254*(.49381+2.2938*Q+.10467*Q*Q-.023238*Q*Q*Q); }; auto Lift = [&](double N) { const double Hi = (F(5.7)-F(5.2))/.5, Lo = (F(.5)-F(0))/.5; return N > 5.7 ? F(5.7)+Hi*(N-5.7) : N < 0 ? F(0)+Lo*N : F(N); };
	const double Pd = (O.P-WasP)/Dt; WasP = O.P; const double Lag = FM::Clamp(.10*Pd/1000, -.5, .5), C = OnGround ? Lift(-.4)/Lift(5) : Lift(O.G)/Lift(5), Bf = FM::Clamp((O.Alpha-8.5)/6.5, 0., 1.)*(OnGround ? 0 : 1), W0 = 2*PI*6; int N = FM::Max(1, FM::CeilToInt(Dt*240));
	for (int I = 0; I < N; I++) { const double H = Dt/N; BendVR += (W0*W0*(C+Lag-BendR)-2*.07*W0*BendVR)*H; BendR += BendVR*H; BendVL += (W0*W0*(C-Lag-BendL)-2*.07*W0*BendVL)*H; BendL += BendVL*H; } BendR = FM::Clamp(BendR, -1.5, 3.); BendL = FM::Clamp(BendL, -1.5, 3.);
	for (int S = 0; S < 2; S++)
	{
		const TCHAR* Sd = S ? TEXT("L") : TEXT("R"); const double V = (S ? BendL : BendR)+.055*Bf*FM::PerlinNoise1D(float(Clock*17+S*50))*1.6, Af = FM::DegreesToRadians((S ? Da : -Da)+Dr), Al = FM::DegreesToRadians(-Lef);
		Key(*FString::Printf(TEXT("Wing %s"), Sd), TEXT("Wing bend"), V);
		Key(*FString::Printf(TEXT("Flaperon %s"), Sd), TEXT("Wing bend"), V*FM::Cos(Af)); Key(*FString::Printf(TEXT("Flaperon %s"), Sd), TEXT("Wing bend, flap turned"), V*FM::Sin(Af)); Key(*FString::Printf(TEXT("Leading-edge flap %s"), Sd), TEXT("Wing bend"), V*FM::Cos(Al)); Key(*FString::Printf(TEXT("Leading-edge flap %s"), Sd), TEXT("Wing bend, flap turned"), V*FM::Sin(Al));
	}
	const double Bn = O.Burner; Key(TEXT("Nozzle"), TEXT("Nozzle closed"), 1-O.Nozzle);
	for (auto& P : Parts) if (P.Key.StartsWith(TEXT("Flame"))) { Key(*P.Key, TEXT("Nozzle closed"), 1-O.Nozzle); Key(*P.Key, TEXT("Short flame"), FM::Max(0., 1-1.4*Bn)); P.Value.Get()->SetVisibility(Bn > .01); }
	const double Lit = Bn > .01 ? FM::Pow(FM::Min(1., 1.25*Bn), .7)*(1+.05*FM::Sin(Clock*61)+.04*FM::Sin(Clock*97+2)) : 0; for (UMaterialInstanceDynamic* M : FlameMats) M->SetScalarParameterValue(TEXT("Burn"), float(Lit)); Glow->SetIntensity(float(1500*Lit)); { const float Wide = float(2*85*FM::Lerp(.295, .453, O.Nozzle)*.75); Daylight->SetSourceWidth(Wide); Daylight->SetSourceHeight(Wide); } Daylight->SetIntensity(float(NozzleLight*(Sky ? Sky->Day() : 1)*(1-FM::Min(1., Lit)))); Ember->SetIntensity(float(.030*FM::Pow(FM::Clamp(Jet.S.Power/50, 0., 1.), 3)*(1-FM::Min(1., Lit))));
	// stick and right hand; throttle and left hand on their curved rail, tipped at the step
	const FQuat Sq = R(Jet.C.Roll*3.5, Y)*R(Jet.C.Pitch*3.5, X); const FVector Sp = VR::Model(.295, 2.796, .310); Turn(TEXT("Side stick"), Sq); if (FJetPart* P = Parts.Find(TEXT("Right hand"))) P->Get()->SetRelativeLocationAndRotation(Sp-Sq.RotateVector(Sp), Sq*P->Rest);
	const double Sl = (Map(Lever, {{0, -78}, {.77, 38}, {.785, 50}, {1, 112}})-35)/1000, *Q = HandRail; const FQuat Tq = R(-Q[2]*Tipped, Y), Hq = R(-FM::RadiansToDegrees(Sl/Q[5]), X); const FVector Pv = VR::Model(Q[0], 0, Q[1]), Hb = VR::Model(0, Q[3], Q[4]);
	for (const TCHAR* Nm : {TEXT("Throttle grip"), TEXT("Left hand")}) if (FJetPart* P = Parts.Find(Nm)) P->Get()->SetRelativeLocationAndRotation(Hb+Hq.RotateVector(Pv+Tq.RotateVector(VR::Model(P->Loc.X, P->Loc.Y, P->Loc.Z)-Pv)-Hb), Hq*Tq*P->Rest);
	for (const TCHAR* Nm : {TEXT("Body"), TEXT("Left hand"), TEXT("Right hand")}) { Key(Nm, TEXT("Throttle forward"), FM::Max(0., Sl)/.08); Key(Nm, TEXT("Throttle back"), FM::Max(0., -Sl)/.08); Key(Nm, TEXT("Throttle tipped"), Tipped); Key(Nm, TEXT("Stick back"), .45*Jet.C.Pitch); Key(Nm, TEXT("Stick right"), .45*Jet.C.Roll); }
	Gear();
	// landing and taxi light in the edge of the nose door: they burn while the leg is locked down
	if (!Glare.Num()) if (UMaterialInterface* Gm = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Vehicles/f16c/special/M_Glare.M_Glare"))) for (int I = 0; I < Lamps.Num(); I++)
	{
		UStaticMeshComponent* Disc = NewObject<UStaticMeshComponent>(this); Disc->SetStaticMesh(LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Plane.Plane"))); Disc->SetupAttachment(Model); Disc->SetUsingAbsoluteRotation(true); Disc->SetUsingAbsoluteScale(true); Disc->SetUsingAbsoluteLocation(true); Disc->SetCollisionEnabled(ECollisionEnabled::NoCollision); Disc->SetCastShadow(false); Disc->RegisterComponent();
		GlareMats.Add(UMaterialInstanceDynamic::Create(Gm, this)); Disc->SetMaterial(0, GlareMats.Last()); Glare.Add(Disc);
	}
	const bool Shine = G.Down[0] > .98 && !Crashed; if (auto* M = GearMats.Find(TEXT("Nose door lamps"))) (*M)->SetScalarParameterValue(TEXT("Glow"), Shine ? 260.f : 0.f);
	for (int I = 0; I < Lamps.Num(); I++) { Lamps[I]->SetIntensity(Shine ? 60 : 0);          // the sun here has 9.5 lux instead of 100,000, so a lamp of 600,000 candela gets 60
		 if (I < LampAt.Num()) if (FJetPart* P = Parts.Find(TEXT("Nose door"))) Lamps[I]->SetRelativeLocation(P->Get()->GetRelativeLocation()+VR::Turn(-Legs[0].Door, VR::Y).RotateVector(LampAt[I]-P->Get()->GetRelativeLocation())+VR::Model(0, .03, 0)); }
	See(Dt); Puff(Dt); Vapour(Dt);
	// hot air: discs behind the nozzle that face the camera and bend the picture. It hangs behind a jet that stands or rolls slowly; the faster the jet, the thinner
	if (!Heat.Num()) if (UMaterialInterface* Hm = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Vehicles/f16c/special/M_Heat.M_Heat"))) for (int I = 0; I < 9; I++)
	{
		UStaticMeshComponent* Disc = NewObject<UStaticMeshComponent>(this); Disc->SetStaticMesh(LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Plane.Plane"))); Disc->SetupAttachment(Model); Disc->SetUsingAbsoluteRotation(true); Disc->SetUsingAbsoluteScale(true); Disc->SetUsingAbsoluteLocation(true); Disc->SetCollisionEnabled(ECollisionEnabled::NoCollision); Disc->SetCastShadow(false); Disc->RegisterComponent();
		HeatMats.Add(UMaterialInstanceDynamic::Create(Hm, this)); HeatMats.Last()->SetScalarParameterValue(TEXT("Seed"), float(I)); Disc->SetMaterial(0, HeatMats.Last()); Disc->SetTranslucentSortPriority(-20+I); /* before the flame, which it would hide otherwise */ Heat.Add(Disc);
	}
	if (const APlayerController* Pc = GetWorld()->GetFirstPlayerController()) if (Pc->PlayerCameraManager && Heat.Num())
	{
		// how far the picture is bent is measured in centimetres at the place of the hot air, so it shrinks with the distance like everything else; not over the jet itself
		const FTransform M = Model->GetComponentTransform(); const double Warm = (.25+.60*FM::Clamp(Jet.S.Power/50, 0., 1.)+.5*Jet.O.Burner)/(1+FM::Square(Jet.Speed()/28)), Wide = 2*FM::Tan(FM::DegreesToRadians(Pc->PlayerCameraManager->GetFOVAngle()/2));
		for (int I = 0; I < Heat.Num(); I++) { const double D = 4.5+2.4*I+.40*I*I, Rd = .8+.15*D; const FVector L = M.TransformPosition(VR::Model(0, -7.7-D, .05))+FVector(0, 0, 100*.035*D/(1+Jet.Speed()/20)), To = Pc->PlayerCameraManager->GetCameraLocation()-L; const double Far = To.Size()/100; Heat[I]->SetVisibility(Warm > .03 && Far > 15); /* closer by, one looks through it and not at it; it would tear the sun apart */ Heat[I]->SetWorldLocationAndRotation(L, FRotationMatrix::MakeFromZX(To, FVector::UpVector).ToQuat()); Heat[I]->SetWorldScale3D(FVector(2*Rd)); HeatMats[I]->SetScalarParameterValue(TEXT("Strength"), float(HeatMost*FM::Min(1., Warm)*(.22+.10*I)/(Far*Wide))); HeatMats[I]->SetScalarParameterValue(TEXT("Cover"), float(FM::Min(1., Warm*1.6)*(1-.05*I))); }
	}
	// glare: a lamp that points at the camera dazzles: a sharp point, whose width is a part of the picture, as in a lens. beside the beam only a small point is left (looked at: F-16C in the evening, YouTube m06uWM_tABM)
	if (const APlayerController* Pc = GetWorld()->GetFirstPlayerController()) if (Pc->PlayerCameraManager) for (int I = 0; I < Glare.Num(); I++)
	{
		const FVector L = Lamps[I]->GetComponentLocation(), To = Pc->PlayerCameraManager->GetCameraLocation()-L; const double Far = To.Size(), Face = FMath::Max(0., To.GetSafeNormal() | Lamps[I]->GetForwardVector()), Wide = FMath::Max(60., 2*Far*FMath::Tan(FMath::DegreesToRadians(Pc->PlayerCameraManager->GetFOVAngle()/2))*.07);
		Glare[I]->SetVisibility(Shine && Face > .1); Glare[I]->SetWorldLocationAndRotation(L+To.GetSafeNormal()*FMath::Min(500., .25*Far), /* in front of the nose, or the jet would cut a hole into it */ FRotationMatrix::MakeFromZX(To, FVector::UpVector).ToQuat()); Glare[I]->SetWorldScale3D(FVector(Wide/100)); GlareMats[I]->SetScalarParameterValue(TEXT("Glow"), float(5*FMath::Pow(Face, 24)+.5*Face));
	}
}

// ---- landing gear. Every leg: the door opens first, then the leg swings out; the wheel stands up right at the beginning of its way down (numbers: places() in vehicles/f16c/gear/gear.py; game/test/test_fold.py checks that nothing touches). A main leg is a triangle (A, B, C) that turns about A-B; under load the axle C moves up round B and the shock strut follows
void AVRJet::Put(const FString& Name, const FVector& Loc, const FQuat& Q) { if (FJetPart* P = Parts.Find(Name)) P->Get()->SetRelativeLocationAndRotation(Loc, Q); }
void AVRJet::Gear()
{
	const FJetGear& G = Jet.G; const TCHAR* Nm[3] = {TEXT("Nose"), TEXT("Left"), TEXT("Right")}; const FVector X = VR::X, Y = VR::Y, Z = VR::Z;
	for (int I = 0; I < 3; I++)
	{
		const FLeg& L = Legs[I]; const double D = G.Down[I], Dor = Smooth(0, L.Swing[0], D), Up = 1-Smooth(L.Swing[0], L.Swing[1], D), Tip = Smooth(L.Tip[0], L.Tip[1], Up); const FString N(Nm[I]); auto Part = [&](const TCHAR* S) { return N+TEXT(" ")+S; };
		const FQuat Dq = VR::Turn((I == 1 ? L.Door : -L.Door)*Dor, Y); for (const TCHAR* S : {TEXT("door"), TEXT("door frame"), TEXT("door lamps")}) Turn(*Part(S), Dq);
		if (!L.Ok) continue; const bool See = D > .01; const FQuat Rl = FQuat::Slerp(FQuat::Identity, L.Turn, Up), Spin = VR::Turn(-FMath::RadiansToDegrees(G.Angle[I]), X);
		if (I)
		{
			const double Arm = VR::Hypot((L.C-L.B).Y, (L.C-L.B).X)/100, Dl = FMath::RadiansToDegrees(G.Stroke[I]/FMath::Max(.2, Arm)); const FVector C0 = L.B+VR::Turn(I == 1 ? Dl : -Dl, Y).RotateVector(L.C-L.B), C = L.A+Rl.RotateVector(C0-L.A);
			auto Aim = [&](const FVector& From) { return FQuat::FindBetweenVectors(Rl.RotateVector(L.C-From), C-From)*Rl; }; const FQuat Qs = Aim(L.A);
			// L.Lay is a turn in the frame of the folded leg, so it has to act after Rl
			const FQuat Qw = FQuat::Slerp(FQuat::Identity, L.Lay, Tip)*Rl; Put(Part(TEXT("lower strut")), L.B, Aim(L.B)); Put(Part(TEXT("shock strut")), L.A, Qs); Put(Part(TEXT("piston")), C, Qs); Put(Part(TEXT("axle")), C, Qw); Put(Part(TEXT("wheel")), C+Qw.RotateVector(L.W-L.C), Qw*Spin); Put(Part(TEXT("wheel spun")), C+Qw.RotateVector(L.W-L.C), Qw);
		}
		else
		{
			const FVector Dir = (L.F-L.P).GetSafeNormal(); const FQuat Tw = FQuat::Slerp(FQuat::Identity, L.Lay, Tip)*FQuat(Dir, -FMath::DegreesToRadians(G.Steer)*(1-Up)); const FVector F0 = L.F-Dir*G.Stroke[0]*100, F = L.P+Rl.RotateVector(F0-L.P); const FQuat Qf = Rl*Tw;
			Put(Part(TEXT("leg")), L.P, Rl); Put(Part(TEXT("fork")), F, Qf); Put(Part(TEXT("wheel")), F+Qf.RotateVector(L.W-L.F), Qf*Spin); Put(Part(TEXT("wheel spun")), F+Qf.RotateVector(L.W-L.F), Qf);
			// the brace: two links from D to the leg, elbow upwards
			const FVector E = L.P+Rl.RotateVector(L.L-L.P), S = E-L.D; const double A = L.Brace[0]*100, B = L.Brace[1]*100, Ds = FMath::Clamp(S.Size(), FMath::Abs(A-B)+.5, A+B-.05), Q = (A*A-B*B+Ds*Ds)/(2*Ds), H = FMath::Sqrt(FMath::Max(0., A*A-Q*Q)); const FVector U = S.GetSafeNormal(), W = (FVector(0, 0, 1)-U*U.Z).GetSafeNormal(), K = L.D+U*Q+W*H;
			auto Along = [&](const FVector& From, const FVector& To) { const FVector V = (To-From).GetSafeNormal(), Ref = VR::Model(0, 1, 0).GetSafeNormal(); return FQuat::FindBetweenNormals(Ref, FVector(0, V.Y, V.Z).GetSafeNormal()); };
			Put(Part(TEXT("brace upper")), L.D, Along(L.D, K)); Put(Part(TEXT("brace lower")), K, Along(K, E));
		}
		for (const TCHAR* S : {TEXT("lower strut"), TEXT("shock strut"), TEXT("piston"), TEXT("axle"), TEXT("wheel"), TEXT("leg"), TEXT("fork"), TEXT("brace upper"), TEXT("brace lower"), TEXT("door frame"), TEXT("door lamps")}) if (FJetPart* P = Parts.Find(Part(S))) P->Get()->SetVisibility(See);
		// a fast wheel does not turn at all, it is a second model with everything drawn out into rings: Unreal's motion blur draws every point along a straight line, out over the edge of the tyre
		// A model that just became visible is smeared for one picture, because Unreal does not know where it was before. So the new wheel appears inside the old one, a little smaller, grows, and then the old one goes
		FLeg& M = Legs[I]; const int32 Fast = FMath::Abs(G.Spin[I]) > (M.Shown ? 6 : 9) ? 1 : 0; if (!See) { M.Shown = Fast; M.Swap = 0; } else if (M.Swap) { if (++M.Swap > 7) { M.Shown = 1-M.Shown; M.Swap = 0; } } else if (Fast != M.Shown) M.Swap = 1;
		for (int32 K = 0; K < 2; K++) if (FJetPart* P = Parts.Find(Part(K ? TEXT("wheel spun") : TEXT("wheel")))) { P->Get()->SetVisibility(See && (K == M.Shown || M.Swap)); P->Get()->SetRelativeScale3D(FVector(K == M.Shown ? 1. : .94+.015*FMath::Max(0, M.Swap-3))); }
	}
	// lever and lights in the cockpit: green = locked down, red in the lever = something is still moving
	LeverPos = FMath::FInterpConstantTo(LeverPos, G.Lever > .5 ? 1. : 0., GetWorld()->GetDeltaSeconds(), 4.); if (FJetPart* P = Parts.Find(TEXT("Gear lever"))) Turn(TEXT("Gear lever"), VR::Turn(68*LeverPos, P->Axis)); auto Lamp = [&](const TCHAR* N, bool On) { if (auto* M = GearMats.Find(N)) (*M)->SetScalarParameterValue(TEXT("Glow"), On ? 14.f : 0.f); };
	bool Moving = false; for (int I = 0; I < 3; I++) Moving |= G.Down[I] > .001 && G.Down[I] < .999; Lamp(TEXT("Gear light nose"), G.Down[0] > .999); Lamp(TEXT("Gear light left"), G.Down[1] > .999); Lamp(TEXT("Gear light right"), G.Down[2] > .999); Lamp(TEXT("Gear lever"), Moving);
	if (FJetPart* P = Parts.Find(TEXT("Gear wells"))) P->Get()->SetVisibility(G.Down[0]+G.Down[1]+G.Down[2] > .01);
}

// ------------------------------------------------------------------ eyes and cameras
void AVRJet::Look(double Dt)
{
	const FJetOut& O = Jet.O; const double N = OnGround ? 1 : O.G; HeadG += (N-HeadG)*(1-FMath::Exp(-Dt/.09)); if (Scripted && !FVRSticks::Get().Fake) { LookAz = CamAz; LookEl = CamEl; }
	ViewTime += Dt; Shake = FMath::Max(0., Shake-Dt*1.5); const double Bf = OnGround ? 0 : FMath::Clamp((O.Alpha-8.5)/6.5, 0., 1.), Road = OnGround ? FMath::Min(1., Jet.Speed()/70)*(Jet.G.Grip < .9 ? 3 : 1) : 0, Am = .0016*Bf+.0010*Road+.012*FMath::Min(1., Shake)+.0004*O.Burner; auto Ns = [&](double F, double S) { return FMath::PerlinNoise1D(float(ViewTime*F+S))*2; };
	// the head sinks with the load, leans against the roll and tips a little towards the horizon (film/rig.py, fly_shots.py)
	const double Lean = -FMath::Clamp(O.P*.0016, -1.4, 1.4); const FVector H(FMath::FInterpTo(Head.X, .006*Lean, Dt, 8), .004*(HeadG-1)/6, -.0018*(HeadG-1)); Head = H;
	if (!Outer)
	{
		const FVector E = EYE-FVector(0, Jet.Cg(), 0)+H; FRotator Rt(LookEl-.35*(HeadG-1)+70*Am*Ns(15, 80), LookAz+50*Am*Ns(11, 40), 40*Am*Ns(9, 0));          // shaking turns the view and does not move the eye: the HUD symbols lie at infinity, so a moved eye would make the glass wobble round them
		 const double Off = FMath::DegreesToRadians(LookAz), Back = Smooth(95, 150, FMath::Abs(LookAz)); Eye->SetRelativeLocation(FVector(E.Y+.02*FMath::Abs(FMath::Sin(Off))+.13*Back, E.X+.10*FMath::Sin(Off)+.17*Back*FMath::Sign(LookAz), E.Z+.02*Back)*100);          // who looks back leans past the headrest
		 Eye->SetRelativeRotation(Rt); Eye->SetFieldOfView(float(Fov)); return;
	}
	// outside: behind the way he flies, a little lazy, the horizon stays nearly level
	const FVector P = GetActorLocation(), Nose = GetActorQuat().GetForwardVector(), V = VR::World(Jet.Velocity()).GetSafeNormal(1e-3, Nose); const FVector Want = (Jet.Speed() > 15 ? V*.65+Nose*.35 : Nose).GetSafeNormal(); if (ChaseNew) { ChaseDir = Want; ChaseNew = false; } if (!Crashed) ChaseDir = FMath::Lerp(ChaseDir, Want, 1-FMath::Exp(-Dt/.16)).GetSafeNormal();
	const double Az = LookAz, El = LookEl, Dist = (CamDist > 0 ? CamDist : 1750)+9*FMath::Clamp(Jet.S.Vel[0]-120, 0., 200.)*(CamDist > 0 ? 0 : 1); FRotator B = ChaseDir.Rotation(); B.Yaw += Az; B.Pitch = FMath::Clamp(B.Pitch-El, -85., 85.); const FVector D = B.Vector(), Up = FRotationMatrix(B).GetUnitAxis(EAxis::Z); FVector At = P-D*Dist+Up*(CamDist > 0 ? .10 : .17)*Dist;
	FHitResult Hit; FCollisionQueryParams Q(SCENE_QUERY_STAT(VRCam), true, this); if (GetWorld()->LineTraceSingleByChannel(Hit, P+FVector(0, 0, 150), At, ECC_WorldStatic, Q)) At = Hit.ImpactPoint+Hit.ImpactNormal*60; else if (GetWorld()->LineTraceSingleByChannel(Hit, At+FVector(0, 0, 100), At-FVector(0, 0, 160), ECC_WorldStatic, Q)) At.Z = Hit.ImpactPoint.Z+160;
	const FVector Tg = P+Up*.035*Dist+ChaseDir*(Az == 0 ? 600 : 0); FRotator Rt = (Tg-At).Rotation(); if (Az == 0 && CamDist == 0) Rt.Roll = FMath::Clamp(O.Bank, -60., 60.)*.18; Chase->SetWorldLocationAndRotation(At+FVector(Ns(9, 3), Ns(8, 33), Ns(10, 66))*Am*900, Rt);
}

// ------------------------------------------------------------------ HUD, dials and displays (film/instruments.py)
static double Cas(double Mach, double H) { const double Q = FMath::Pow(1-.0065*H/288.15, 5.2559)*(FMath::Pow(1+.2*Mach*Mach, 3.5)-1); return 340.294*FMath::Sqrt(5*(FMath::Pow(Q+1, 2/7.)-1))*KT; }
void AVRJet::Gauges(double Dt)
{
	const FJetOut& O = Jet.O; FLiveState S; const FVector A = Jet.ToWorld(VR::X), B = Jet.ToWorld(VR::Y), C = Jet.ToWorld(VR::Z), P = Jet.Pos()+B*-Jet.Cg(), V = Jet.Velocity(); const double Sp = Jet.Speed(), Ma = O.Mach*(Sp < 30 ? Sp/30 : 1), Pw = FMath::Clamp(Jet.S.Power/50, 0., 1.);
	S.M = FMatrix44d(FPlane4d(A.X, A.Y, A.Z, 0), FPlane4d(B.X, B.Y, B.Z, 0), FPlane4d(C.X, C.Y, C.Z, 0), FPlane4d(0, 0, 0, 1)); S.V = Sp > 5 ? V/Sp : B; S.Kt = Sp*KT; S.Mach = Ma; S.Msl = 2000+P.Z*FT; S.Agl = AglM*FT; S.G = O.G; S.GMax = GMax; S.Alpha = Sp > 25 ? O.Alpha : 0; S.Vz = O.Vz; S.T = Clock; S.Clock = Clock; S.X = P.X; S.Y = P.Y; S.Cas = Cas(Ma, Jet.P.Msl0+P.Z);
	const FVector To = Point-P; S.Dist = VR::Hypot(To.X, To.Y); S.Brg = FMath::Fmod(FMath::RadiansToDegrees(FMath::Atan2(To.X, To.Y))+360, 360.); S.Target = Jet.ToJet(To-Jet.ToWorld(EYE)); S.PointAt = FVector2D(Point.X, Point.Y); S.Point = 6; S.Hdg = FMath::Fmod(FMath::RadiansToDegrees(FMath::Atan2(B.X, B.Y))+360, 360.); S.Bank = FMath::RadiansToDegrees(FMath::Atan2(-A.Z, C.Z)); S.Pitch = FMath::RadiansToDegrees(FMath::Asin(FMath::Clamp(B.Z, -1., 1.)));
	S.Fuel = FuelLb; S.Flow = 1500+9500*FMath::Pow(Pw, 1.6)+45000*O.Burner; S.Gear = Jet.G.Lever > .5; { const bool Near = Visit >= EVisit::Pre && Visit <= EVisit::Hold; LetGo = Hooked() ? 4 : FMath::Max(0., LetGo-Dt); S.Fuelling = Hooked() ? 2 : LetGo > 0 && !Hooked() ? 3 : Near ? 1 : 0; } Live->Draw(this, S, float(Dt));
	const double Rpm = 72+24.5*FMath::Pow(Pw, .8)+.6*O.Burner, Ftit = 5.6+3.9*FMath::Pow(Pw, 1.3)+.25*O.Burner, Nz = 100*O.Nozzle, Oil = 52-.07*(O.G-4); auto R = [&](const TCHAR* N, double D) { Turn(N, VR::Turn(-D, VR::Z)); };
	R(TEXT("Live ias"), Map(S.Cas, {{80, 40}, {100, 56}, {150, 88}, {200, 130}, {300, 178}, {400, 222}, {500, 262}, {600, 298}, {700, 328}, {800, 354}})); R(TEXT("Live alt"), FMath::Fmod(FMath::Max(0., S.Msl), 1000.)*.36); R(TEXT("Live oil"), Lin(Oil, 0, 100, 210, 510)); R(TEXT("Live noz"), Lin(Nz, 0, 100, 200, 460)); R(TEXT("Live rpm"), Lin(Rpm, 0, 110, 180, 500)); R(TEXT("Live ftit"), Lin(Ftit, 2, 12, 190, 510)); R(TEXT("Live fuel a"), Lin(FuelLb*.485/100, 0, 42, 205, 515)); R(TEXT("Live fuel b"), Lin(FuelLb*.515/100, 0, 42, 205, 515));
	const FQuat Ball = VR::Turn(S.Bank, VR::Z)*VR::Turn(FMath::Clamp(S.Pitch, -20., 20.), VR::X); Turn(TEXT("Live main ball"), Ball); Turn(TEXT("Live standby ball"), Ball); Turn(TEXT("Live compass card"), VR::Turn(S.Hdg, VR::Z));
	// the symbols are focused at infinity: the material needs to know where the jet points
	const FVector Rt = GetActorQuat().GetRightVector(), Fw = GetActorQuat().GetForwardVector(), Up = GetActorQuat().GetUpVector(); for (UMaterialInstanceDynamic* M : HudMats) { M->SetVectorParameterValue(TEXT("Right"), FLinearColor(Rt)); M->SetVectorParameterValue(TEXT("Nose"), FLinearColor(Fw)); M->SetVectorParameterValue(TEXT("Up"), FLinearColor(Up)); }
}
