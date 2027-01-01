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
	void Grade(double K);                                          // colours of the film: 0 = as in the game, 1 = warm lights, cool shadows, more contrast
	void Shafts(double K);                                         // glow that the low sun throws past edges, 0 = none
	void Shutter(double Part);                                     // how long each picture is exposed, as a part of the time between two pictures: .5 = as usual in films (180 degrees), 1 = as long as possible; more smear, more speed
	double Day() const;                                            // how much daylight there is: 1 with the sun 10 degrees up or more, .06 at dusk
	FVector ToSun() const;                                         // direction, in Unreal's axes
private:
	UPROPERTY() TObjectPtr<class ADirectionalLight> Light; UPROPERTY() TObjectPtr<class APostProcessVolume> Lens; UPROPERTY() TObjectPtr<class UExponentialHeightFogComponent> Fog;
};
