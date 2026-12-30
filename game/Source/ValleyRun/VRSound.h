// What the player hears, from the state of the jet. Sounds: game/sound/make_sound.py
#pragma once
#include "Components/ActorComponent.h"
#include "CoreMinimal.h"
#include "VRSound.generated.h"
class AVRJet; class UAudioComponent; class USoundWave;

UCLASS()
class UVRSound : public UActorComponent
{
	GENERATED_BODY()
public:
	void Setup(AVRJet* J); void Hear(AVRJet* J, double Dt); void Once(const TCHAR* Name, float Loud = 1, float Pitch = 1); void Hush();
private:
	UPROPERTY() TMap<FString, TObjectPtr<UAudioComponent>> Loops; UPROPERTY() TMap<FString, TObjectPtr<USoundWave>> Waves; TMap<FString, double> Loud;
	void Set(const TCHAR* Name, double Volume, double Pitch, double Dt); double WasDown[3] = {1, 1, 1}, WasOff[3] = {0, 0, 0}, WasBurner = 0, Beep = 0; bool WasOver = false, WasCrashed = false, First = true;
};
