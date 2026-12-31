// The KC-135R tanker (vehicles/kc135r): flies an oval above the valley by itself, always the same one. It is no flight model, only a course, a bank and a speed. Boom stowed, gear up; refuelling in the air is not built yet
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
	static constexpr double SPEED = 198;                           // m/s: 310 knots on the dial at 15,000 ft, the usual speed for refuelling an F-16
private:
	void Place(); FVector Local(const FVector& Film) const; int Leg = 0; bool Turning = false, bReady = false; double Clock = 0;
	UPROPERTY() TObjectPtr<UPoseableMeshComponent> Body; UPROPERTY() TArray<TObjectPtr<UMaterialInstanceDynamic>> Beacons;
};
