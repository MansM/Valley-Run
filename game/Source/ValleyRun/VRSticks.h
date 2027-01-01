// Flight sticks, throttles and pedals: everything Windows shows as a game controller, read through DirectInput (8 axes, 128 buttons, one hat each). Xbox pads come through Unreal and are left out here
// Known devices work at once (Guess in VRSticks.cpp). For the others, and to change something, there is a setup in the menu: it asks for one movement after the other and keeps the answers in Controls.txt in the folder ValleyRun of the local application data (the same for the game with and without editor), readable and changeable by hand
#pragma once
#include "CoreMinimal.h"
enum class EStick : uint8 { Pitch, Roll, Yaw, ToeL, ToeR, Throttle, Step, Gear, BrakeOut, BrakeIn, View, Ahead, Restart, LookU, LookR, LookD, LookL, Count };
struct FVRStick { FString Name; uint32 Id = 0; float Axis[8] = {}; bool Has[8] = {}; uint8 Btn[128] = {}, Was[128] = {}; int32 Pov = -1, WasPov = -1; void* Dev = nullptr; bool Fresh = true, Moved[8] = {}; float First[8] = {}; void Keep(); void Seen(); };          // Id: maker and product of the USB device; axes 0..1: X Y Z RX RY RZ and two sliders; Pov in degrees, -1 = let go; Fresh: not read yet; Moved: has this axis ever moved? Before that many devices report the middle, whatever the truth
struct FVRBind { uint32 Id = 0; int32 Kind = 0, N = 0; float Rest = .5f, End = 1, Far = 0; bool Both = false; };          // Kind 1 axis, 2 button, 3 hat; Rest: where it stands by itself, End: fully moved, Far: the other end; Both: it goes two ways
class FVRSticks
{
public:
	static FVRSticks& Get(); ~FVRSticks(); TArray<FVRStick> All; bool Fake = false;          // Fake: devices of a test script
	void Find(); void Poll(); bool Has(EStick K) const { return Stick(K) != nullptr; } double Axis(EStick K); bool Down(EStick K) const; bool Hit(EStick K) const; FVector2D Hat() const; bool AnyHit(uint32* Id = nullptr, int32* N = nullptr) const; bool Trigger() const;
	double Lever();          // the throttle as the game counts it: 0 idle, .77 full without afterburner, then a step, 1 full; -1 = there is none
	bool Setting = false; int32 At = 0; void Begin(); void Setup(double Now, bool Go, bool Skip, bool Stop); FString Ask() const, Note, Hint() const; int32 Steps() const; FString Found() const; double Live = 0;
private:
	FVRBind Bind[int(EStick::Count)]; double StepAt = .77; void* Di = nullptr; const FVRStick* Stick(EStick K) const; void Guess(); void Load(); void Save() const; FString File() const; float Base[8][8] = {}; void Stand(); double Since = 0, Top = 0; int32 Phase = 0, Dev = 0, Ax = 0; float Peak = 0;
};
