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
	FString Score; void Write(double Time); void Forget() { Shots.Reset(); }          // Forget: what happens while nothing is filmed does not belong into the next shot. Write: what is heard, for the sound of recordings (game/test/film.py)
private:
	UPROPERTY() TMap<FString, TObjectPtr<UAudioComponent>> Loops; UPROPERTY() TMap<FString, TObjectPtr<USoundWave>> Waves; TMap<FString, double> Loud, Tone; FString Shots;
	void Set(const TCHAR* Name, double Volume, double Pitch, double Dt); double WasDown[3] = {1, 1, 1}, WasOff[3] = {0, 0, 0}, WasBurner = 0, Beep = 0; bool WasOver = false, WasCrashed = false, First = true;
};
