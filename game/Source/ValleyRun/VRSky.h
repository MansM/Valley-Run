// Light and clouds as numbers, so that a scene of the film can choose them: the closed layer of game/tools/ue_clouds.py or the loose clouds of the game
#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "VRSky.generated.h"
class UVolumetricCloudComponent; class ADirectionalLight; class APostProcessVolume; class UMaterialInstanceDynamic; class UMaterialInterface;

UCLASS()
class AVRSky : public AActor
{
	GENERATED_BODY()
public:
	AVRSky(); virtual void BeginPlay() override; virtual void Tick(float Dt) override;
	void Closed(double TopZ);                                      // closed layer; TopZ: height of its top at the tanker, film coordinates
	void Use(const FString& Name);                                 // another material of the folder /Game/World/clouds, to try things out; then Closed()
	void Loose();                                                  // the clouds of the game
	void Set(FName Name, double V);                                // a parameter of the layer: Amp, Calm, Puff, Fine_, Soft, Dens, Furrow, Trail, Thick
	void Sun(double Az, double El);                                // degrees clockwise from north, degrees above the horizon
	void White(double Kelvin);                                     // the light that comes out white; 6500 as in the game
	void Haze(double Density);                                     // haze near the ground; the game has .0045
	void Expose(double Bias);                                      // brighter or darker than the automatic exposure wants, in stops
	static double Round(const FVector& Film) { return (Film.X*Film.X+Film.Y*Film.Y)/(2*6360000.); }          // how much the round earth falls away under a place
	UPROPERTY() TObjectPtr<class AVRTanker> Tanker;
private:
	UPROPERTY() TObjectPtr<ADirectionalLight> Light; UPROPERTY() TObjectPtr<class UExponentialHeightFogComponent> Fog; UPROPERTY() TObjectPtr<APostProcessVolume> Lens; UPROPERTY() TObjectPtr<UVolumetricCloudComponent> Cloud; UPROPERTY() TObjectPtr<UMaterialInterface> Was; UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> Deck; float WasBottom = 5, WasHeight = 10; bool On = false; double Top = 0;
};
