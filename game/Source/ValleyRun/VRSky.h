// Sun, haze and lens as numbers, so that a scene of the film can choose them
#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "VRSky.generated.h"

UCLASS()
class AVRSky : public AActor
{
	GENERATED_BODY()
public:
	AVRSky(); virtual void BeginPlay() override;
	void Sun(double Az, double El);                                // degrees clockwise from north, degrees above the horizon
	void White(double Kelvin);                                     // the light that comes out white; 6500 as in the game
	void Haze(double Density);                                     // haze near the ground; the game has .0045
	void Expose(double Bias);                                      // brighter or darker than the automatic exposure wants, in stops
private:
	UPROPERTY() TObjectPtr<class ADirectionalLight> Light; UPROPERTY() TObjectPtr<class APostProcessVolume> Lens; UPROPERTY() TObjectPtr<class UExponentialHeightFogComponent> Fog;
};
