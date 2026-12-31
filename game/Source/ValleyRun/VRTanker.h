// The KC-135R tanker (vehicles/kc135r): flies an oval above the valley by itself, always the same one. It is no flight model, only a course, a bank and a speed. Gear up. The boom is flown by a boom operator who follows the jet: down, aim, out, locked, back
#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "VRTanker.generated.h"
class UPoseableMeshComponent; class UMaterialInstanceDynamic;

UCLASS()
class AVRTanker : public AActor
{
	GENERATED_BODY()
public:
	AVRTanker(); virtual void BeginPlay() override; virtual void Tick(float Dt) override;
	bool Ready() const { return bReady; }
	void Reset();                                                  // back to the beginning of the leg above the valley
	FVector Pos = FVector::ZeroVector; double Heading = 0, Bank = 0;          // film coordinates, metres; the middle of its wing; degrees left of north and right wing down, as for the jet
	FVector Velocity() const; FVector Behind(double Back, double Below) const;          // a place behind and below its middle
	bool Hits(const FVector& Film, double Margin = 0) const;       // is this point inside the tanker? Fuselage, wings, tail and engines; not the boom
	// ---- the boom. Angles as in vehicles/kc135r/kc135/rig.py: Down degrees below level (-11 stowed), Side degrees to the left, Out metres
	enum class EBoom { Stowed, Trail, Reach, Hooked, Let }; EBoom Boom = EBoom::Stowed; double Down = -11, Side = 0, Out = 0, Held = 0;
	void Window(const FVector* A, const FVector* B, bool Over = false);          // shows the frame of the boom operator's window before a camera at A that looks at B (tanker: right, to the nose, up; metres); Over: from further back, over the shoulder of the operator; without A and B: hides it
	void Operate(class AVRJet* J, double Dt);                      // called by the jet after it has moved, so that the nozzle sits exactly in the receptacle
	FVector Spot(double X, double Y, double Z) const;              // a place given in the tanker (metres to its nose, right wing, up) -> from its middle: along its course, right, up
	FVector Nozzle() const;                                        // film coordinates
	void Solve(const FVector& Film, double& D, double& S, double& O) const;          // where the boom has to be to touch this point
	static constexpr double SPEED = 198;                           // m/s: 310 knots on the dial at 15,000 ft, the usual speed for refuelling an F-16
private:
	void Place(); void Move(); void Signals(double D, double O, bool On); UPROPERTY() TMap<FName, TObjectPtr<UMaterialInstanceDynamic>> Lamps; double Fins = 0; FVector Local(const FVector& Film) const; int Leg = 0; bool Turning = false, bReady = false; double Clock = 0;
	UPROPERTY() TObjectPtr<class UStaticMeshComponent> Frame; UPROPERTY() TObjectPtr<class UPointLightComponent> Dim; UPROPERTY() TObjectPtr<class UStaticMeshComponent> Man; UPROPERTY() TObjectPtr<class UStaticMeshComponent> ManHead; UPROPERTY() TObjectPtr<UPoseableMeshComponent> Body; UPROPERTY() TArray<TObjectPtr<UMaterialInstanceDynamic>> Beacons;
};
