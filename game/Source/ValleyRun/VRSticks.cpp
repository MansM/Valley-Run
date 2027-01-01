#include "VRSticks.h"
#include "Engine/Engine.h"
#include "Engine/GameViewportClient.h"
#include "GenericPlatform/GenericWindow.h"
#include "HAL/FileManager.h"
#include "HAL/PlatformProcess.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Widgets/SWindow.h"
#if PLATFORM_WINDOWS
#include "Windows/AllowWindowsPlatformTypes.h"
#define DIRECTINPUT_VERSION 0x0800
#include <dinput.h>
#include "Windows/HideWindowsPlatformTypes.h"
#endif
static const TCHAR* NAMES[] = {TEXT("Pitch"), TEXT("Roll"), TEXT("Yaw"), TEXT("LeftBrake"), TEXT("RightBrake"), TEXT("Throttle"), TEXT("Step"), TEXT("Gear"), TEXT("SpeedBrakeOut"), TEXT("SpeedBrakeIn"), TEXT("View"), TEXT("Ahead"), TEXT("Restart"), TEXT("LookUp"), TEXT("LookRight"), TEXT("LookDown"), TEXT("LookLeft")};
static const struct { EStick K; const TCHAR* Ask; } ASK[] = {
	{EStick::Count, TEXT("Move every stick, lever and pedal once all the way. Then pull the TRIGGER of the stick")},          // many levers only report where they stand after they have moved
	{EStick::Pitch, TEXT("Pull the stick all the way BACK, then let go")}, {EStick::Roll, TEXT("Push the stick all the way to the RIGHT, then let go")}, {EStick::Yaw, TEXT("Push the RIGHT pedal all the way forward, then let go")}, {EStick::ToeL, TEXT("Press the LEFT toe brake down, then let go")}, {EStick::ToeR, TEXT("Press the RIGHT toe brake down, then let go")},
	{EStick::Throttle, TEXT("Throttle back to IDLE, then pull the trigger")}, {EStick::Step, TEXT("Throttle to where the AFTERBURNER should begin, then pull the trigger")}, {EStick::Gear, TEXT("Press the button for the LANDING GEAR")}, {EStick::BrakeOut, TEXT("Press the switch for SPEED BRAKES OUT")}, {EStick::BrakeIn, TEXT("Press the switch for SPEED BRAKES IN")}, {EStick::View, TEXT("Press the button for COCKPIT or OUTSIDE")}, {EStick::Ahead, TEXT("Press the button to LOOK AHEAD again")}, {EStick::Restart, TEXT("Press the button to START AGAIN")}, {EStick::LookU, TEXT("LOOK AROUND: push the hat for it UP")}, {EStick::LookR, TEXT("The same hat to the RIGHT")}, {EStick::LookD, TEXT("The same hat DOWN")}, {EStick::LookL, TEXT("The same hat to the LEFT")}};
FVRSticks& FVRSticks::Get() { static FVRSticks S; return S; }
FVRSticks::~FVRSticks() {}
FString FVRSticks::File() const { return Fake ? FPaths::ProjectSavedDir()/TEXT("Test/Controls.txt") : FString(FPlatformProcess::UserSettingsDir())/TEXT("ValleyRun/Controls.txt"); }
const FVRStick* FVRSticks::Stick(EStick K) const { const FVRBind& B = Bind[int(K)]; if (B.Kind) for (const FVRStick& S : All) if (S.Id == B.Id) return &S; return nullptr; }
void FVRStick::Keep() { FMemory::Memcpy(Was, Btn, sizeof(Btn)); WasPov = Pov; }          // before a new reading
void FVRStick::Seen()          // after it. What is on at the first reading (switches that stay where they are put) was not pressed just now
{
	if (Fresh) { Fresh = false; Keep(); FMemory::Memcpy(First, Axis, sizeof(Axis)); } for (int32 I = 0; I < 8; I++) Moved[I] |= FMath::Abs(Axis[I]-First[I]) > .01f;
}
double FVRSticks::Axis(EStick K)
{
	FVRBind& B = Bind[int(K)]; const FVRStick* S = Stick(K); if (!S) return 0; if (B.Kind == 2) return S->Btn[B.N] ? 1 : 0;
	const float R = S->Axis[B.N], D = B.End-B.Rest; if (FMath::Abs(D) < .02f) return 0; if (!B.Both && !S->Moved[B.N] && K != EStick::Throttle) return 0; if (!B.Both) return FMath::Clamp((R-B.Rest)/D*1.06-.03, 0., 1.);
	if (D > 0 ? R < B.Far : R > B.Far) B.Far = R; const double V = (R-B.Rest)*D > 0 ? (R-B.Rest)/D : -FMath::Abs(R-B.Rest)/FMath::Max(.02f, FMath::Abs(B.Far-B.Rest)), A = FMath::Clamp((FMath::Abs(V)-.015)/.97, 0., 1.); return V < 0 ? -A : A;          /* a little play in the middle and at the ends */
}
bool FVRSticks::Down(EStick K) const { const FVRStick* S = Stick(K); return S && Bind[int(K)].Kind == 2 && S->Btn[Bind[int(K)].N]; }
bool FVRSticks::Hit(EStick K) const { const FVRStick* S = Stick(K); return S && !S->Fresh && Bind[int(K)].Kind == 2 && S->Btn[Bind[int(K)].N] && !S->Was[Bind[int(K)].N]; }
bool FVRSticks::Trigger() const { const FVRStick* P = Stick(EStick::Pitch); for (const FVRStick& S : All) { if (P && P != &S) continue; for (int32 I = 0; I < (P ? 128 : 1); I++) if (S.Btn[I] && !S.Was[I]) return true; } return false; }          // button 1; once the stick is known, any button of it. Not those of the throttle: some press themselves when the lever passes a stop
FVector2D FVRSticks::Hat() const
{
	if (Bind[int(EStick::LookU)].Kind != 3) return FVector2D(double(Down(EStick::LookR))-double(Down(EStick::LookL)), double(Down(EStick::LookU))-double(Down(EStick::LookD)));
	const FVRStick* S = Stick(EStick::LookU); if (!S || S->Pov < 0) return FVector2D::ZeroVector; const double A = FMath::DegreesToRadians(double(S->Pov)); return FVector2D(FMath::Sin(A), FMath::Cos(A));
}
bool FVRSticks::AnyHit(uint32* Id, int32* N) const { for (const FVRStick& S : All) for (int32 I = 0; I < 128; I++) if (S.Btn[I] && !S.Was[I]) { if (Id) *Id = S.Id; if (N) *N = I; return true; } return false; }
double FVRSticks::Lever()
{
	if (!Has(EStick::Throttle)) return -1; const double T = Axis(EStick::Throttle), W = .018; return T < StepAt-W ? T/(StepAt-W)*.77 : T < StepAt+W ? .77 : FMath::Min(1., .79+(T-StepAt-W)/FMath::Max(.02, 1-StepAt-W)*.21);
}
FString FVRSticks::Found() const { FString T; for (const FVRStick& S : All) T += (T.IsEmpty() ? TEXT("") : TEXT(", "))+S.Name; return T; }
// ---- known devices: what works without asking. Thrustmaster's numbers are those of its manual and of long use; WinWing's stick by the rule that X and Y are roll and pitch; the axes of the Slaw pedals after an owner's report about the version before (ESTIMATE). WinWing's throttle moves RX and RY, but no source says which way, so it has to be set up once: a wrong guess would make idle full power
void FVRSticks::Guess()
{
	auto Set = [&](EStick K, const FVRStick& S, int32 Kind, int32 N, float Rest, float End, bool Both) { FVRBind& B = Bind[int(K)]; if (B.Kind || (Kind == 1 && !S.Has[N])) return; B = {S.Id, Kind, N, Rest, End, Both ? 2*Rest-End : Rest, Both}; };
	for (const FVRStick& S : All)
	{
		const FString N = S.Name.ToUpper(); auto In = [&](const TCHAR* W) { return N.Contains(W); }; const bool Lever = In(TEXT("THROTTLE")) || In(TEXT("TGRIP")) || In(TEXT("T2-BASE")) || S.Id == 0x4098BE68, Feet = In(TEXT("RUDDER")) || In(TEXT("PEDAL")) || In(TEXT("SLAW")) || In(TEXT("RX VIPER"));
		if (S.Id == 0x044F0404) { Set(EStick::Throttle, S, 1, 2, 1, 0, false); Set(EStick::BrakeOut, S, 2, 7, 0, 1, false); Set(EStick::BrakeIn, S, 2, 6, 0, 1, false); Set(EStick::Gear, S, 2, 20, 0, 1, false); }          // Warthog throttle: Z = right lever, forward is small; speed brake switch 7 and 8, button 21 beside the landing gear warning
		else if (Feet) { Set(EStick::Yaw, S, 1, 2, .5f, 1, true); Set(EStick::ToeL, S, 1, 0, 0, 1, false); Set(EStick::ToeR, S, 1, 1, 0, 1, false); }
		else if (!Lever && (S.Id == 0x044F0402 || In(TEXT("STICK")) || In(TEXT("JGRIP")) || In(TEXT("J2-BASE")))) { Set(EStick::Pitch, S, 1, 1, .5f, 1, true); Set(EStick::Roll, S, 1, 0, .5f, 1, true); Set(EStick::LookU, S, 3, 0, 0, 1, false); if (S.Id == 0x044F0402) { Set(EStick::View, S, 2, 4, 0, 1, false); Set(EStick::Ahead, S, 2, 3, 0, 1, false); } }          // Warthog stick: 5 on the side, 4 the paddle
	}
}
void FVRSticks::Load()
{
	TArray<FString> L; if (!FFileHelper::LoadFileToStringArray(L, *File())) return;
	for (const FString& T : L) { TArray<FString> W; T.ParseIntoArrayWS(W); if (W.Num() >= 2 && W[0] == TEXT("Afterburner")) { StepAt = FMath::Clamp(FCString::Atod(*W[1]), .3, .97); continue; } if (W.Num() < 7) continue; for (int32 K = 0; K < int32(EStick::Count); K++) if (W[0] == NAMES[K]) { FVRBind& B = Bind[K]; B.Id = FParse::HexNumber(*W[1]); B.Kind = W[2] == TEXT("axis") ? 1 : W[2] == TEXT("hat") ? 3 : 2; B.N = FMath::Clamp(FCString::Atoi(*W[3]), 1, B.Kind == 1 ? 8 : 128)-1; B.Rest = FCString::Atof(*W[4]); B.End = FCString::Atof(*W[5]); B.Both = W[6] == TEXT("both"); B.Far = B.Both ? 2*B.Rest-B.End : B.Rest; } }
}
void FVRSticks::Save() const
{
	FString T = TEXT("# Valley Run: stick, throttle and pedals. Written by the setup in the menu; can be changed by hand. what, device (USB numbers), axis or button, number from 1, at rest, fully moved, both = goes two ways\n"); for (int32 K = 0; K < int32(EStick::Count); K++) { const FVRBind& B = Bind[K]; if (!B.Kind) continue; const FVRStick* S = Stick(EStick(K)); T += FString::Printf(TEXT("%-14s %08X %-6s %3d %.3f %.3f %-4s # %s\n"), NAMES[K], B.Id, B.Kind == 1 ? TEXT("axis") : B.Kind == 3 ? TEXT("hat") : TEXT("button"), B.N+1, B.Rest, B.End, B.Both ? TEXT("both") : TEXT("one"), S ? *S->Name : TEXT("")); }
	T += FString::Printf(TEXT("Afterburner %.3f  # where on the way of the throttle it begins\n"), StepAt); IFileManager::Get().MakeDirectory(*FPaths::GetPath(File()), true); FFileHelper::SaveStringToFile(T, *File());
}
// ---- the setup: one question after the other
int32 FVRSticks::Steps() const { return UE_ARRAY_COUNT(ASK); }
FString FVRSticks::Ask() const { return At >= Steps() ? TEXT("Done") : ASK[At].K == EStick::Throttle && Phase ? TEXT("Now all the way FORWARD, past the stop, then pull the trigger") : ASK[At].Ask; }
FString FVRSticks::Hint() const { if (!All.Num()) return FString(); for (const FVRStick& S : All) { bool b = false; for (const FVRBind& B : Bind) b |= B.Kind && B.Id == S.Id; if (!b) return S.Name+TEXT(" is not set up yet"); } return FString(); }
void FVRSticks::Stand() { for (int32 D = 0; D < FMath::Min(8, All.Num()); D++) FMemory::Memcpy(Base[D], All[D].Axis, sizeof(Base[D])); }          // where everything stands before a movement
void FVRSticks::Begin() { Find(); At = Phase = 0; Since = Live = 0; Note.Empty(); if (!All.Num()) { Note = TEXT("No stick, throttle or pedals found. Plug them in and choose this again"); return; } Setting = true; for (FVRBind& B : Bind) B = FVRBind(); StepAt = .77; }
void FVRSticks::Setup(double Now, bool Go, bool Skip, bool Stop)
{
	if (!Setting) return; if (Stop) { Setting = false; Find(); Note = TEXT("Stopped, nothing changed"); return; } Go |= Trigger();
	auto Next = [&](const FString& T, int32 By = 1) { Note = T; At += By; Phase = 0; Since = Now; Live = 0; if (At >= Steps()) { Save(); Guess(); Setting = false; Note = TEXT("Saved. Good flight!"); } }; const EStick K = ASK[At].K; if (!Since) Since = Now; if (Now-Since < .3) return; if (Skip) { Next(TEXT("Left out")); return; }
	if (K == EStick::Count) { if (Go) Next(TEXT("")); return; }
	if (K == EStick::Step) { if (!Bind[int(EStick::Throttle)].Kind) { Next(Note); return; } Live = Axis(EStick::Throttle); if (Go) { StepAt = FMath::Clamp(Live, .3, .97); Next(FString::Printf(TEXT("Afterburner from %.0f %% on"), StepAt*100)); } return; }
	if (K > EStick::Step)
	{
		if (K == EStick::LookU) for (const FVRStick& S : All) if (S.Pov >= 0 && S.WasPov < 0) { Bind[int(K)] = {S.Id, 3, 0, 0, 1, 0, false}; Next(TEXT("The whole hat"), 4); return; }
		uint32 Id; int32 N; if (AnyHit(&Id, &N)) { Bind[int(K)] = {Id, 2, N, 0, 1, 0, false}; Next(FString::Printf(TEXT("Button %d"), N+1)); } return;
	}
	static const TCHAR* AX[] = {TEXT("X"), TEXT("Y"), TEXT("Z"), TEXT("RX"), TEXT("RY"), TEXT("RZ"), TEXT("slider 1"), TEXT("slider 2")}; auto Used = [&](const FVRStick& S, int32 A) { for (int32 I = 0; I < int32(K); I++) if (Bind[I].Kind == 1 && Bind[I].Id == S.Id && Bind[I].N == A) return true; return false; };
	// the axis that has moved farthest from where it stood
	auto Far = [&](double Least) { bool b = false; for (int32 D = 0; D < FMath::Min(8, All.Num()); D++) for (int32 A = 0; A < 8; A++) if (All[D].Has[A] && !Used(All[D], A) && FMath::Abs(All[D].Axis[A]-Base[D][A]) > Least) { Least = Top = FMath::Abs(All[D].Axis[A]-Base[D][A]); Dev = D; Ax = A; Peak = All[D].Axis[A]; b = true; } return b; };
	if (K == EStick::Throttle)          // two questions, because it stays where it is left
	{
		if (Phase == 0) { if (Go) { Stand(); Phase = 1; Note.Empty(); } return; } if (!Go) { if (Far(.05)) Live = Top; return; }
		if (!Far(.28)) { Phase = 0; Note = TEXT("No lever has moved. Once more"); return; } Bind[int(K)] = {All[Dev].Id, 1, Ax, Base[Dev][Ax], Peak, Base[Dev][Ax], false}; Next(FString::Printf(TEXT("Axis %s of %s"), AX[Ax], *All[Dev].Name)); return;
	}
	if (Phase == 0) { Stand(); Phase = 1; Top = 0; return; } if (Phase == 1) { if (Far(.22)) Phase = 2; return; } if (Dev >= All.Num()) { Phase = 0; return; }
	Far(Top+.004); const float B0 = Base[Dev][Ax]; Live = FMath::Abs(All[Dev].Axis[Ax]-B0);          // the farthest point counts; it is over when the axis has come back
	if (Live < .35*Top) { const bool Both = K <= EStick::Yaw; Bind[int(K)] = {All[Dev].Id, 1, Ax, B0, Peak, Both ? 2*B0-Peak : B0, Both}; Next(FString::Printf(TEXT("Axis %s of %s"), AX[Ax], *All[Dev].Name)); }
}
// ---- Windows
#if PLATFORM_WINDOWS
static BOOL CALLBACK Each(LPCDIDEVICEINSTANCEW I, LPVOID P) { static_cast<TArray<DIDEVICEINSTANCEW>*>(P)->Add(*I); return DIENUM_CONTINUE; }
static bool Pad(uint32 Id)          // is it an Xbox pad? Windows gives those a name with IG_ in it
{
	UINT N = 0; GetRawInputDeviceList(nullptr, &N, sizeof(RAWINPUTDEVICELIST)); TArray<RAWINPUTDEVICELIST> L; L.SetNumZeroed(N); N = GetRawInputDeviceList(L.GetData(), &N, sizeof(RAWINPUTDEVICELIST)); if (N == UINT(-1)) return false; const FString V = FString::Printf(TEXT("VID_%04X&PID_%04X"), Id >> 16, Id & 0xffff);
	for (UINT I = 0; I < N; I++) { if (L[I].dwType != RIM_TYPEHID) continue; WCHAR T[512] = {}; UINT S = 511; if (GetRawInputDeviceInfoW(L[I].hDevice, RIDI_DEVICENAME, T, &S) == UINT(-1)) continue; const FString Q = FString(T).ToUpper(); if (Q.Contains(V) && Q.Contains(TEXT("IG_"))) return true; } return false;
}
void FVRSticks::Find()
{
	if (Fake) { for (FVRBind& B : Bind) B = FVRBind(); StepAt = .77; Load(); Guess(); return; } IDirectInput8W* D = static_cast<IDirectInput8W*>(Di); if (!D && FAILED(DirectInput8Create(GetModuleHandleW(nullptr), DIRECTINPUT_VERSION, IID_IDirectInput8W, reinterpret_cast<void**>(&D), nullptr))) return; Di = D;
	for (FVRStick& S : All) if (S.Dev) { auto* V = static_cast<IDirectInputDevice8W*>(S.Dev); V->Unacquire(); V->Release(); } All.Reset(); TArray<DIDEVICEINSTANCEW> L; D->EnumDevices(DI8DEVCLASS_GAMECTRL, Each, &L, DIEDFL_ATTACHEDONLY);
	const TSharedPtr<SWindow> W = GEngine && GEngine->GameViewport ? GEngine->GameViewport->GetWindow() : nullptr; HWND Hw = W.IsValid() && W->GetNativeWindow().IsValid() ? HWND(W->GetNativeWindow()->GetOSWindowHandle()) : GetActiveWindow();
	for (const DIDEVICEINSTANCEW& I : L)
	{
		const uint32 V = I.guidProduct.Data1, Id = (V & 0xffff) << 16 | V >> 16; if (Pad(Id)) continue; IDirectInputDevice8W* Q = nullptr; if (FAILED(D->CreateDevice(I.guidInstance, &Q, nullptr))) continue; Q->SetDataFormat(&c_dfDIJoystick2); if (Hw) Q->SetCooperativeLevel(Hw, DISCL_BACKGROUND | DISCL_NONEXCLUSIVE);
		FVRStick S; S.Name = FString(I.tszProductName).TrimStartAndEnd(); S.Id = Id; S.Dev = Q; const DWORD O[] = {DIJOFS_X, DIJOFS_Y, DIJOFS_Z, DIJOFS_RX, DIJOFS_RY, DIJOFS_RZ, DIJOFS_SLIDER(0), DIJOFS_SLIDER(1)};
		for (int32 A = 0; A < 8; A++) { DIPROPRANGE R = {}; R.diph.dwSize = sizeof(R); R.diph.dwHeaderSize = sizeof(DIPROPHEADER); R.diph.dwHow = DIPH_BYOFFSET; R.diph.dwObj = O[A]; R.lMin = 0; R.lMax = 65535; S.Has[A] = SUCCEEDED(Q->SetProperty(DIPROP_RANGE, &R.diph)); DIPROPDWORD Z = {}; Z.diph = R.diph; Z.diph.dwSize = sizeof(Z); Z.dwData = 0; if (S.Has[A]) Q->SetProperty(DIPROP_DEADZONE, &Z.diph); }
		Q->Acquire(); All.Add(S); UE_LOG(LogTemp, Display, TEXT("VR: controller %s, %08X"), *S.Name, S.Id);
	}
	for (FVRBind& B : Bind) B = FVRBind(); StepAt = .77; Load(); Guess();
}
void FVRSticks::Poll()
{
	for (FVRStick& S : All)
	{
		S.Keep(); if (!S.Dev) { S.Seen(); continue; } auto* Q = static_cast<IDirectInputDevice8W*>(S.Dev); DIJOYSTATE2 J; if (FAILED(Q->Poll())) Q->Acquire(); if (FAILED(Q->GetDeviceState(sizeof(J), &J))) continue;          /* pulled out: it keeps its last values until it is back */
		const LONG A[] = {J.lX, J.lY, J.lZ, J.lRx, J.lRy, J.lRz, J.rglSlider[0], J.rglSlider[1]}; for (int32 I = 0; I < 8; I++) S.Axis[I] = S.Has[I] ? float(A[I])/65535.f : 0; for (int32 I = 0; I < 128; I++) S.Btn[I] = J.rgbButtons[I] & 0x80 ? 1 : 0; S.Pov = LOWORD(J.rgdwPOV[0]) == 0xffff ? -1 : int32(J.rgdwPOV[0]/100); S.Seen();
	}
}
#else
void FVRSticks::Find() { for (FVRBind& B : Bind) B = FVRBind(); Guess(); }
void FVRSticks::Poll() { for (FVRStick& S : All) { S.Keep(); S.Seen(); } }
#endif
