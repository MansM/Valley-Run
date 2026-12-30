// Starts the game, shows the few words outside the cockpit, and plays test scripts
#pragma once
#include "CoreMinimal.h"
#include "GameFramework/GameModeBase.h"
#include "GameFramework/HUD.h"
#include "VRMode.generated.h"
class AVRJet;
struct FVRMenu { bool Open = false, Begun = false; int At = 0; TArray<FString> Items; };

UCLASS()
class AVRHud : public AHUD { GENERATED_BODY() public: virtual void DrawHUD() override; };

// Test script: -VRTest=<file>. Every line: seconds, what, value(s). pitch roll yaw throttle brake | gear sbrake view restart next (once) | start <nr> | cam <turn> <tilt> <distance, cm; 0 = the player's own> | look <turn> <tilt> | fov <deg> | eye <x y z  x y z> (free camera from here to there, film coordinates; without numbers: back) | shot <name> | auto <m over the river> <m/s> (0 = off) | takeoff - | land - | menu <0 or 1> | hide <part> | sheet <name> | place <x y z heading speed gear> | quit
// Writes Saved/Test/<name of the script>/: pictures and log.csv
UCLASS()
class AVRMode : public AGameModeBase
{
	GENERATED_BODY()
public:
	FVRMenu Menu; void OpenMenu(AVRJet* J, bool b); void Choose(AVRJet* J, class APlayerController* C);
	AVRMode(); virtual void BeginPlay() override; virtual void Tick(float Dt) override;
private:
	void MenuKeys(AVRJet* J, class APlayerController* C); double Repeat = 0; struct FLine { double T; FString What; TArray<FString> V; }; TArray<FLine> Script; int Next = 0; double Time = 0; FString Out, Log; bool Testing = false; int Hold = 0;
	void Do(const FLine& L, AVRJet* J); UPROPERTY() TObjectPtr<class ACameraActor> Free;
};
