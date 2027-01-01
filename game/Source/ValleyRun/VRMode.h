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

// Test script: -VRTest=<file>. Every line: seconds, what, value(s). pitch roll yaw throttle brake up down (the last two: the triggers for more and less throttle) | gear sbrake view restart next (once) | start <nr> | cam <turn> <tilt> <distance, cm; 0 = the player's own> | look <turn> <tilt> | fov <deg> | eye <x y z  x y z> (free camera from here to there, film coordinates; without numbers: back) | shot <name> | stick ... (pretend flight sticks, see VRMode.cpp and game/test/sticks.txt) | auto <m over the river> <m/s> (0 = off) | track <x y z> <fov> (stands there and follows the jet) | mount <x y z  x y z> <fov> (fixed to the jet, from here to there in its model) | boomer <fov> (through the boom operator's window) | focus <m> <f-stop> (0: everything sharp) | shoulder <fov> (the same, from further back over the shoulder of the operator) | pull <m> <f-stop> <seconds> (the focus moves there) | orbit <turn tilt distance> <turn tilt distance> <x y z> <fov> <seconds> (round a point of the tanker, from the first place to the second; 0 = behind, 90 = right wing) | stand <x y z  x y z> <fov> (stands there and looks there; moves with glide) | watch <x y z> <fov> (fixed to the tanker, follows the jet) | inside <fov>, outside <fov> (the player's own view, from the cockpit or from behind; then look or cam) | finest - (highest quality and full size, for films) | parts <1, 2, 4, 8 or 16> (partial pictures in every picture of the film; filming takes as many times longer) | shake <strength> (1 = usual) | slow <part of the real speed> | pause - / resume - (cut in the running film) | grade <0-1> | shafts <0-1> | heat <metres> (how far the hot air behind the engine blurs, usually .35; 0 = none) | smoke <strength>, spray <strength> (tyres at touchdown, fuel when the boom lets go; usually 1) | console <command of Unreal, for example ProfileGPU> | swift <strength> (how fast the streaks in the vapour run, usually 1) | humid <0..1> (vapour in hard turns; usually 1, 0 = dry air, as in the scenes of the film, which get their own vapour afterwards) | puff <1 or 2> (now: 1 fuel, 2 tyres, as if the wheels touched just now; for pictures) | nozzle <candela> (daylight in the nozzle, usually .25) | cabin <0-1> (helper lamps in the cockpit: 1 as in the game, so that everything can be read; 0 = only real light, for films) | shutter <0-1> (exposure as a part of the time between two pictures) | glide <x y z  x y z> <fov> <seconds> (the camera of mount or tanker moves there, evenly) | tanker <x y z  x y z> <fov> (the same, fixed to the KC-135R; x to its right wing, y to its nose) | record <name> (every picture from now on; without a name: stop) | sun <degrees from north> <height> | expose <stops> | white <kelvin> | haze <density> | film <name> <hdr or sdr> (from now on as a video, see VRRecorder; without a name: stop) | hud <0 or 1> | takeoff <seconds with the engine against the brakes> | land - | join - (flies to the tanker and refuels) | enough - (disconnects and leaves) | behind <m back> <m below> (starts there behind the tanker) | fuel <lb> | menu <0 or 1> | hide <part> | console <command of Unreal> | sheet <name> | place <x y z heading speed gear> | quit
// Writes Saved/Test/<name of the script>/: pictures, log.csv, scene.csv (camera, jet and tanker in every picture, for the sound mixer)
UCLASS()
class AVRMode : public AGameModeBase
{
	GENERATED_BODY()
public:
	FVRMenu Menu; void OpenMenu(AVRJet* J, bool b); void Choose(AVRJet* J, class APlayerController* C);
	AVRMode(); virtual void BeginPlay() override; virtual void Tick(float Dt) override;
	void AfterMove(AVRJet* J, float Dt);                           // called by the jet when everything has moved: cameras that fly along
	double Step() const { return SlowK/60; }                       // seconds of flight in one picture of the film; with partial pictures the game takes smaller steps
	bool NoWords = false; TSharedPtr<class FVRRecorder, ESPMode::ThreadSafe> Recorder;
private:
	// partial pictures: a picture of the film is the sum of several, taken one after the other while the shutter is open: true motion blur and calm edges, as Unreal's Movie Render Queue makes them. Scripts, pilot and notes for the sound only work at whole pictures
	int Parts = 1, Wanted = 1, Part = 0; double SlowK = 1, Open = .6, From = 0, Span = 0, Since = 0; bool Shut = false; bool Whole[4] = {}; void Pace(AVRJet* J); int Used() const { return FMath::Clamp(FMath::RoundToInt(Wanted*Open), 1, Wanted); }
	enum class EFree { Off, Still, Stand, Track, Mount, Tanker } FreeAs = EFree::Off; FVector FreeA = FVector::ZeroVector, FreeB = FVector::ZeroVector; FVector Aim = FVector::ZeroVector; FVector GoA = FVector::ZeroVector, GoB = FVector::ZeroVector, WasA = FVector::ZeroVector, WasB = FVector::ZeroVector; double GoT = 0, GoIn = 0, GoFov = 0, WasFov = 0; bool Round = false, Watch = false; double Lead = 0; double Shake = 1, PullT = 0, PullIn = 0, PullA = 0, PullB = 0; FString Record; int Frame = 0; bool Filming = false; void FreeCamera(AVRJet* J, float Dt); void MenuKeys(AVRJet* J, class APlayerController* C); double Repeat = 0; struct FLine { double T; FString What; TArray<FString> V; }; TArray<FLine> Script; int Next = 0; double Time = 0; FString Out, Log, Scene; FString Held; uint64 HeldFrame = 0; double Times[4] = {}; bool Filmed[4] = {}; void NoteCamera(class APlayerController* C); void NoteAircraft(AVRJet* J); bool Testing = false; int Hold = 0;
	void Do(const FLine& L, AVRJet* J); UPROPERTY() TObjectPtr<class ACameraActor> Free;
};
