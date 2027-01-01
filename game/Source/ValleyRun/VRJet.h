// The F-16 the player flies. Flight: vehicles/f16c/sim/jet.c. Parts and their movements: the models of the film, moved by the same rules as film/rig.py
#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Pawn.h"
#include "JetLib.h"
#include "Live.h"
#include "VRJet.generated.h"
class UCameraComponent; class UStaticMeshComponent; class USkeletalMeshComponent; class UMeshComponent; class UMaterialInstanceDynamic; class UPointLightComponent; class USpotLightComponent; class UAudioComponent;

USTRUCT()
struct FJetPart
{
	GENERATED_BODY()
	UPROPERTY() TObjectPtr<UStaticMeshComponent> Still; UPROPERTY() TObjectPtr<USkeletalMeshComponent> Soft;             // Soft: has shape keys
	FVector Loc = FVector::ZeroVector; FQuat Rest = FQuat::Identity; FVector Axis = FVector(1, 0, 0); TMap<FName, FName> Keys;                 // name in the film -> name of the morph target in Unreal
	USceneComponent* Get() const;
};
struct FStart { FString Name; double X = 0, Y = 0, Z = 0, Heading = 0, Speed = 0; bool Gear = false, Tanker = false; };                // film coordinates, metres; speed 0 = parked; Tanker: behind the KC-135R
struct FPlayInput { double Pitch = 0, Roll = 0, Yaw = 0, Up = 0, Down = 0, LookX = 0, LookY = 0, ToeL = 0, ToeR = 0, Hand = -1; int SBrakeTo = 0; /* toe brakes one by one; Hand: a real throttle lever, -1 = none; SBrakeTo: 1 out, -1 in */ bool Brake = false, Gear = false, SBrake = false, View = false, Restart = false, Pause = false, Ahead = false, Next = false; };

// Rest points and turns of a landing gear leg, from vehicles/f16c/gear/gear.py (names there)
struct FLeg { FVector A = FVector::ZeroVector, B = A, C = A, W = A, P = A, F = A, D = A, L = A; FQuat Turn = FQuat::Identity, Lay = FQuat::Identity; double Brace[2] = {.4, .4}, Swing[2] = {.3, 1}, Tip[2] = {.6, 1}, Door = 90; bool Ok = false; int32 Shown = 0, Swap = 0; };

UCLASS()
class AVRJet : public APawn
{
	GENERATED_BODY()
public:
	AVRJet();
	virtual void BeginPlay() override; virtual void Tick(float Dt) override;
	void StartAt(int Start);
	void Crash(const FString& Why);
	void Outside(bool b);
	FJet Jet; TArray<FStart> Starts; int StartNow = 0;
	int Left = 0; double Fine = 1/60., Decide = 1/60.;              // steps until the pilot decides again; length of a step, and from one decision to the next, seconds
	double Lever = 0, Tipped = 0, FuelLb = 6900, GMax = 1, AglM = 0; bool InBurner = false, Outer = false, Crashed = false, OnGround = false, SBrakeOut = false, Warned = false; FString Message; double MessageTime = 0, CrashTime = 0; FPlayInput In;
	bool Scripted = false; double ScriptThrottle = -1, CamAz = 0, CamEl = 0, CamDist = 0;                                 // set by the test script (VRTest)
	FVector Point = FVector::ZeroVector; FString PointName; double EngineSpool() const { return Jet.S.Power; }
	enum class ETask { None, Route, TakeOff, Land, Join, Climb }; ETask Task = ETask::None; double ClimbTo = 18, RunUp = 0;          // RunUp: seconds with the engine against the brakes before the take-off
	 void Climb(FPlayInput& I, double Dt); double RollTo(double Want, double Fast, double Dt); bool HandOn = false; void Runway(FPlayInput& I);
	// the visit to the tanker, as in game/test/test_join.py: join, wait before contact, move in, hold, back, roll away
	/* little soft clouds: smoke of the tyres at touchdown and the fuel that sprays out when the boom lets go. Every cloud has a place, a speed and an age; P and V in the film's axes (smoke, it stays behind) or in the jet's (fuel, it runs along the back) */
	struct FPuff { FVector P, V; double Age, Life, Small, Big, Thick, Long, Turn; int Seed; bool Fuel; }; TArray<FPuff> Puffs; double Smoke = 1, Spray = 1, SprayLeft = 0, Owed[4] = {}; bool WasHooked = false; FVector EyeWas = FVector::ZeroVector; FVector EyeNow = FVector::ZeroVector; void See(double Dt);
	/* vapour in hard turns. Humid: 1 = damp air, 0 = dry (the film lays its own vapour over the pictures); Mist: the load, smoothed; Stream: how far the shapes have drifted; SunSee: 1 = the sun shines on the jet, 0 = a mountain is before it */
	struct FTrail { FVector P; double Age, Amt, Far; }; TArray<FTrail> Trails[2]; double Humid = 1, Swift = 1 /* how fast the fine streaks run */, Mist = 0, Stream = 0, SunSee = 0, SunIs[3] = {}, VeilAge = 0; int SunTurn = 0; UPROPERTY() TObjectPtr<class UProceduralMeshComponent> Veil; UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> VeilMat; UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> ThreadMat; UPROPERTY() TObjectPtr<class UProceduralMeshComponent> Ribbon; void Vapour(double Dt);
	FRandomStream Dice = FRandomStream(7); UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> Clouds; UPROPERTY() TArray<TObjectPtr<UMaterialInstanceDynamic>> CloudMats; void Puff(double Dt);
	enum class EVisit { None, Join, Pre, In, Hold, Back, Away }; EVisit Visit = EVisit::None; void Join(FPlayInput& I, double Dt); double SlotDoor = 0, HeatMost = .35, NozzleLight = .25; UPROPERTY() TObjectPtr<class URectLightComponent> Daylight; UPROPERTY() TObjectPtr<class UPointLightComponent> Ember; FVector Receptacle() const { return Jet.Pos()+Jet.ToWorld(FVector(0, -1.2965-Jet.Cg(), .592)); } /* where the tip of the nozzle ends up, 7 cm inside the hole: receptacle() in vehicles/f16c/airframe/airframe.py */ double VisitTime = 0, VisitSum = 0, VisitLever = .42, StartBack = 260, StartBelow = 35; FVector2D VisitBias = FVector2D::ZeroVector; bool Enough = false; double LetGo = 0; bool Hooked() const;
	 FVector RwC = FVector::ZeroVector; double RwH = 0, RwL = 2800, LandI = 0, TouchPitch = 0, NoseAt = 0, HandAt = 0, HandRate = 0; bool Down = false;          // the runway: middle, degrees left of north, length
	double Fov = 78, Auto = 0, AutoSpeed = 0; void Pilot(FPlayInput& I);                 // Auto: metres above the river; follows the route by itself (tests, demonstration)
	UPROPERTY() TObjectPtr<USceneComponent> Root; UPROPERTY() TObjectPtr<USceneComponent> Model; UPROPERTY() TObjectPtr<UCameraComponent> Eye; UPROPERTY() TObjectPtr<UCameraComponent> Chase;
	double ViewAz() const { return LookAz; } UPROPERTY() TObjectPtr<class UVRSound> Sound; UPROPERTY() TObjectPtr<class AVRLand> Land; UPROPERTY() TObjectPtr<class AVRTanker> Tanker; UPROPERTY() TObjectPtr<class AVRSky> Sky; UPROPERTY() TMap<FString, FJetPart> Parts; UPROPERTY() TObjectPtr<ULive> Live; UPROPERTY() TArray<TObjectPtr<UMaterialInstanceDynamic>> HudMats; UPROPERTY() TMap<FString, TObjectPtr<UMaterialInstanceDynamic>> GearMats; UPROPERTY() TArray<TObjectPtr<UMaterialInstanceDynamic>> FlameMats; UPROPERTY() TObjectPtr<UPointLightComponent> Glow; UPROPERTY() TArray<TObjectPtr<USpotLightComponent>> Lamps; UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> Glare; UPROPERTY() TArray<TObjectPtr<UMaterialInstanceDynamic>> GlareMats; UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> Heat; UPROPERTY() TArray<TObjectPtr<UMaterialInstanceDynamic>> HeatMats; TArray<FVector> LampAt;
private:
	void ReadParts(); void ReadWorld(); void Input(double Dt); void Feel(); void Touch(const FVector& Was); void Animate(double Dt); void Look(double Dt); void Gauges(double Dt);
	bool Trace(const FVector& FromFilm, const FVector& ToFilm, FHitResult& Hit) const;
	void Turn(const TCHAR* Name, const FQuat& Q); void Key(const TCHAR* Name, FName K, double V); void Say(const FString& T, double Sec = 3);
	double Pull = 0, BendL = 0, BendR = 0, BendVL = 0, BendVR = 0, WasP = 0, HeadG = 1, LookAz = 0, LookEl = 0, Clock = 50778, LeverPos = 0, Shake = 0, ViewTime = 0, Loose = 0; bool WasRight = false, ChaseNew = true; FVector ChaseDir = FVector::ForwardVector; FVector Head = FVector::ZeroVector; TArray<double> Bend;
	FLeg Legs[3]; void Gear(); void Put(const FString& Name, const FVector& Loc, const FQuat& Q);
	double HandRail[6] = {-.3, .3, 0, 2.6, 0, .3}; FVector HeadZero = FVector::ZeroVector;
};
