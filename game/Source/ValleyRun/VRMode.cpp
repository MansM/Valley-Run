#include "VRMode.h"
#include "VRSticks.h"
#include "Camera/CameraActor.h"
#include "Components/PointLightComponent.h"
#include "Camera/CameraComponent.h"
#include "Engine/Canvas.h"
#include "GameFramework/WorldSettings.h"
#include "Engine/Engine.h"
#include "Engine/Font.h"
#include "Camera/PlayerCameraManager.h"
#include "GameFramework/PlayerController.h"
#include "Engine/GameViewportClient.h"
#include "EngineUtils.h"
#include "HAL/FileManager.h"
#include "Kismet/GameplayStatics.h"
#include "Engine/TextureRenderTarget2D.h"
#include "Kismet/KismetRenderingLibrary.h"
#include "Kismet/KismetSystemLibrary.h"
#include "Misc/CommandLine.h"
#include "Misc/FileHelper.h"
#include "Misc/Parse.h"
#include "Misc/Paths.h"
#include "RenderTimer.h"
#include "DynamicRHI.h"
#include "UnrealClient.h"
#include "VRJet.h"
#include "VRLand.h"
#include "VRRecorder.h"
#include "VRSky.h"
#include "VRSound.h"
#include "VRTanker.h"

/* all graphics settings of Unreal at once: 3 as in the game, 4 for films. Unreal writes them down when it ends and starts with them the next time: on 1 January 2027 every flight after a film ran with those of the film, a third slower. So tests begin and end with 3 */
void AVRMode::Quality(int K) { if (APlayerController* Pc = GetWorld()->GetFirstPlayerController()) for (const TCHAR* Q : {TEXT("AntiAliasing"), TEXT("Shadow"), TEXT("GlobalIllumination"), TEXT("Reflection"), TEXT("PostProcess"), TEXT("Effects"), TEXT("Foliage"), TEXT("Shading"), TEXT("Landscape"), TEXT("ViewDistance"), TEXT("Texture")}) Pc->ConsoleCommand(FString::Printf(TEXT("sg.%sQuality %d"), Q, K)); }
AVRMode::AVRMode() { DefaultPawnClass = AVRJet::StaticClass(); HUDClass = AVRHud::StaticClass(); PrimaryActorTick.bCanEverTick = true; PrimaryActorTick.bTickEvenWhenPaused = true; }
void AVRMode::BeginPlay()
{
	Super::BeginPlay(); FString F; if (!FParse::Value(FCommandLine::Get(), TEXT("VRTest="), F)) return; FString T; if (!FFileHelper::LoadFileToString(T, *F)) { UE_LOG(LogTemp, Error, TEXT("VR: no test script %s"), *F); return; }
	TArray<FString> L; T.ParseIntoArrayLines(L); for (const FString& S : L) { FString A = S; int C; if (A.FindChar('#', C)) A.LeftInline(C); TArray<FString> W; A.ParseIntoArrayWS(W); if (W.Num() < 2) continue; FLine Q; Q.T = FCString::Atod(*W[0]); Q.What = W[1]; for (int I = 2; I < W.Num(); I++) Q.V.Add(W[I]); Script.Add(Q); }
	Script.StableSort([](const FLine& A, const FLine& B) { return A.T < B.T; }); Out = FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir()/TEXT("Test")/FPaths::GetBaseFilename(F)); IFileManager::Get().MakeDirectory(*Out, true); Testing = true; Hold = 40; Log = TEXT("sink,t,x,y,z,speed,mach,pitch,bank,alpha,g,q,p,vz,heading,power,burner,nozzle,lever,gear_n,gear_l,gear_r,droop,sbrake,load_n,load_l,load_r,agl,wow,crashed,ms,tank_x,tank_y,tank_z,tank_heading,tank_bank,visit,boom,down,side,out,gap,fuel,ms_game,ms_draw,ms_rhi,ms_gpu\n");
}
void AVRMode::Do(const FLine& L, AVRJet* J)
{
	auto V = [&](int I) { return L.V.IsValidIndex(I) ? FCString::Atod(*L.V[I]) : 0.; }; const FString& W = L.What; FPlayInput& I = J->In;
	if (W == TEXT("pitch")) I.Pitch = V(0); else if (W == TEXT("roll")) I.Roll = V(0); else if (W == TEXT("yaw")) I.Yaw = V(0); else if (W == TEXT("throttle")) J->ScriptThrottle = V(0); else if (W == TEXT("brake")) I.Brake = V(0) > 0; else if (W == TEXT("gear")) I.Gear = true; else if (W == TEXT("sbrake")) I.SBrake = true; else if (W == TEXT("view")) I.View = true; else if (W == TEXT("restart")) I.Restart = true; else if (W == TEXT("next")) I.Next = true;
	else if (W == TEXT("start")) J->StartAt(int(V(0))); else if (W == TEXT("cam")) { J->CamAz = V(0); J->CamEl = V(1); J->CamDist = V(2); } else if (W == TEXT("look")) { J->CamAz = V(0); J->CamEl = V(1); J->CamDist = 0; } else if (W == TEXT("fov")) { J->Fov = V(0); J->Chase->SetFieldOfView(float(V(0))); } else if (W == TEXT("up")) I.Up = V(0); else if (W == TEXT("down")) I.Down = V(0);
	else if (W == TEXT("place")) { FStart S; S.Name = TEXT("Test"); S.X = V(0); S.Y = V(1); S.Z = V(2); S.Heading = V(3); S.Speed = V(4); S.Gear = V(5) > 0; J->Starts.Add(S); J->StartAt(J->Starts.Num()-1); } else if (W == TEXT("console")) { FString C = FString::Join(L.V, TEXT(" ")); if (APlayerController* Pc = GetWorld()->GetFirstPlayerController()) Pc->ConsoleCommand(C); }
	else if (W == TEXT("auto")) { J->Auto = V(0); J->AutoSpeed = V(1); J->Task = V(0) > 0 ? AVRJet::ETask::Route : AVRJet::ETask::None; if (V(0) <= 0) I.Pitch = I.Roll = 0; }
	else if (W == TEXT("track") || W == TEXT("mount") || W == TEXT("stand") || (W == TEXT("tanker") && J->Tanker))
	{
		if (J->Tanker) J->Tanker->Window(nullptr, nullptr); APlayerController* C = GetWorld()->GetFirstPlayerController(); if (!Free) Free = GetWorld()->SpawnActor<ACameraActor>(); const bool M = W != TEXT("track"); FreeAs = W == TEXT("tanker") ? EFree::Tanker : W == TEXT("stand") ? EFree::Stand : M ? EFree::Mount : EFree::Track; FreeA = FVector(V(0), V(1), V(2)); FreeB = M ? FVector(V(3), V(4), V(5)) : FVector::ZeroVector; Aim = FVector::ZeroVector; GoIn = PullIn = 0; Round = Watch = false; Free->GetCameraComponent()->PostProcessSettings.bOverride_DepthOfFieldFocalDistance = Free->GetCameraComponent()->PostProcessSettings.bOverride_DepthOfFieldFstop = false; const int F = M ? 6 : 3; Free->GetCameraComponent()->SetFieldOfView(L.V.Num() > F ? float(V(F)) : 50.f); Free->GetCameraComponent()->SetConstraintAspectRatio(false); C->SetViewTarget(Free); C->PlayerCameraManager->SetGameCameraCutThisFrame(); if (!J->Outer) J->Outside(true); FreeCamera(J, 0);
	}
	else if (W == TEXT("boomer") && J->Tanker) { FLine Q; Q.T = 0; Q.What = TEXT("tanker"); for (const TCHAR* K : {TEXT("0"), TEXT("-13.55"), TEXT("-1.80"), TEXT("0"), TEXT("-26"), TEXT("-7.6")}) Q.V.Add(K); Q.V.Add(L.V.Num() ? L.V[0] : FString(TEXT("74"))); Do(Q, J); J->Tanker->Window(&FreeA, &FreeB); }
	else if (W == TEXT("shoulder") && J->Tanker) { FLine Q; Q.T = 0; Q.What = TEXT("tanker"); for (const TCHAR* K : {TEXT("0"), TEXT("-12.95"), TEXT("-1.55"), TEXT("1.25"), TEXT("-26"), TEXT("-7.3")}) Q.V.Add(K); Q.V.Add(L.V.Num() ? L.V[0] : FString(TEXT("60"))); Do(Q, J); J->Tanker->Window(&FreeA, &FreeB, true); }
	else if (W == TEXT("pull") && Free) { FPostProcessSettings& S = Free->GetCameraComponent()->PostProcessSettings; PullA = S.DepthOfFieldFocalDistance/100; PullB = V(0); S.DepthOfFieldFstop = float(V(1)); PullT = 0; PullIn = FMath::Max(.01, V(2)); }
	else if (W == TEXT("orbit") && J->Tanker) { FLine Q; Q.T = 0; Q.What = TEXT("tanker"); auto At = [&](int I) { const double A = FMath::DegreesToRadians(V(I)), E = FMath::DegreesToRadians(V(I+1)); return FVector(V(6)+V(I+2)*FMath::Cos(E)*FMath::Sin(A), V(7)-V(I+2)*FMath::Cos(E)*FMath::Cos(A), V(8)+V(I+2)*FMath::Sin(E)); }; const FVector A = At(0); for (double K : {A.X, A.Y, A.Z, V(6), V(7), V(8), V(9)}) Q.V.Add(FString::SanitizeFloat(K)); Do(Q, J); WasA = FVector(V(0), V(1), V(2)); GoA = FVector(V(3), V(4), V(5)); WasB = GoB = FreeB; WasFov = GoFov = V(9); GoIn = FMath::Max(.01, V(10)); GoT = 0; Round = true; }
	else if (W == TEXT("watch") && J->Tanker) { FLine Q; Q.T = 0; Q.What = TEXT("tanker"); const FVector T = J->Tanker->GetActorTransform().InverseTransformPosition(J->GetActorLocation())/100; for (double K : {V(0), V(1), V(2), T.Y, T.X, T.Z, V(3)}) Q.V.Add(FString::SanitizeFloat(K)); Do(Q, J); Watch = true; }
	else if (W == TEXT("heat")) J->HeatMost = V(0); else if (W == TEXT("nozzle")) J->NozzleLight = V(0); else if (W == TEXT("smoke")) J->Smoke = V(0); else if (W == TEXT("spray")) J->Spray = V(0); else if (W == TEXT("humid")) J->Humid = V(0); else if (W == TEXT("swift")) J->Swift = V(0); else if (W == TEXT("puff")) { if (V(0) > 1) J->Jet.G.Spin[1] = J->Jet.G.Spin[2] = 0; else J->SprayLeft = .55; }
	else if (W == TEXT("cabin")) { TInlineComponentArray<UPointLightComponent*> A(J); for (UPointLightComponent* L : A) if (L->GetName().StartsWith(TEXT("Cockpit daylight"))) L->SetIntensity(float(.55*V(0))); }
	else if ((W == TEXT("inside") || W == TEXT("outside"))) { FLine Q; Q.T = 0; Q.What = TEXT("eye"); Do(Q, J); J->Outside(W == TEXT("outside")); J->CamAz = J->CamEl = 0; if (V(0) > 0) { Q.What = TEXT("fov"); Q.V.Add(L.V[0]); Do(Q, J); } }
	else if (W == TEXT("off") && L.V.Num())          /* switches something off, to measure what it costs: tanker | forest | sound | actor <part of its name> */
	{
		for (TActorIterator<AActor> A(GetWorld()); A; ++A) { const FString N = A->GetClass()->GetName(); const bool It = L.V[0] == TEXT("tanker") ? *A == J->Tanker : L.V[0] == TEXT("forest") ? *A == J->Land : L.V[0] == TEXT("actor") && L.V.Num() > 1 && (A->GetName()+N).Contains(L.V[1]); if (It) { A->SetActorHiddenInGame(true); A->SetActorTickEnabled(false); UE_LOG(LogTemp, Display, TEXT("VR: off, %s"), *A->GetName()); } }
		if (L.V[0] == TEXT("sound") && J->Sound) J->Sound->SetComponentTickEnabled(false);
	}
	else if (W == TEXT("console")) { if (APlayerController* Pc = GetWorld()->GetFirstPlayerController()) Pc->ConsoleCommand(FString::Join(L.V, TEXT(" "))); }
	else if (W == TEXT("finest")) { /* for films: every setting one step above the game's, and all dots calculated; by itself Unreal calculates a 4K picture at half the size and enlarges it */ if (APlayerController* Pc = GetWorld()->GetFirstPlayerController()) { Pc->ConsoleCommand(TEXT("r.ScreenPercentage 100")); Quality(4); } } else if (W == TEXT("shake")) Shake = V(0); else if (W == TEXT("slow")) { SlowK = V(0); Pace(J); } else if (W == TEXT("parts")) { Wanted = 1 << FMath::Clamp(FMath::RoundToInt(FMath::Log2(FMath::Max(1., V(0)))), 0, 4); }
	else if ((W == TEXT("pause") || W == TEXT("resume")) && Recorder && Recorder->Running()) { Recorder->Paused = W == TEXT("pause"); Filming = !Recorder->Paused; Pace(J); }
	else if (W == TEXT("grade") && J->Sky) J->Sky->Grade(V(0)); else if (W == TEXT("shafts") && J->Sky) J->Sky->Shafts(V(0)); else if (W == TEXT("shutter") && J->Sky) { Open = FMath::Clamp(V(0), 0., 1.); Shut = true; Pace(J); }
	else if (W == TEXT("focus") && Free) { FPostProcessSettings& S = Free->GetCameraComponent()->PostProcessSettings; const bool On = V(0) > 0; S.bOverride_DepthOfFieldFocalDistance = S.bOverride_DepthOfFieldFstop = On; S.DepthOfFieldFocalDistance = float(V(0)*100); S.DepthOfFieldFstop = float(V(1)); }
	else if (W == TEXT("glide")) { WasA = FreeA; WasB = FreeB; GoA = FVector(V(0), V(1), V(2)); GoB = FVector(V(3), V(4), V(5)); WasFov = Free ? Free->GetCameraComponent()->FieldOfView : V(6); GoFov = V(6); GoIn = FMath::Max(.01, V(7)); GoT = 0; }
	else if (W == TEXT("record")) { Record = L.V.Num() && L.V[0] != TEXT("-") ? L.V[0] : FString(); Frame = 0; } else if (W == TEXT("hud")) NoWords = V(0) <= 0;
	else if (W == TEXT("sun") && J->Sky) J->Sky->Sun(V(0), V(1)); else if (W == TEXT("white") && J->Sky) J->Sky->White(V(0)); else if (W == TEXT("haze") && J->Sky) J->Sky->Haze(V(0)); else if (W == TEXT("expose") && J->Sky) J->Sky->Expose(V(0));
	else if (W == TEXT("film"))
	{
		if (Recorder) { Recorder->Paused = false; Recorder->End(); } Filming = false; Pace(J); if (!L.V.Num() || L.V[0] == TEXT("-")) return; if (!Recorder) Recorder = FSceneViewExtensions::NewExtension<FVRRecorder>(); const FIntPoint Sz = GEngine->GameViewport->Viewport->GetSizeXY(); Filming = Recorder->Begin(Out/L.V[0]+TEXT(".mp4"), Sz, !(L.V.Num() > 1 && L.V[1] == TEXT("sdr")), 60, Used()); Pace(J);
	}
	else if (W == TEXT("stick") && L.V.Num())          /* pretend devices: stick add <number> <name> | axis <number> <1-8> <0..1> | button <number> <1-128> <0/1> | hat <number> <degrees, -1 = let go> | none, find, setup, go, skip, fly - (fly: closes the menu) | note - (writes what the jet gets) */
	{
		FVRSticks& H = FVRSticks::Get(); const FString& Q = L.V[0]; const uint32 Id = L.V.Num() > 1 ? FParse::HexNumber(*L.V[1]) : 0; FVRStick* S = H.Fake ? H.All.FindByPredicate([&](const FVRStick& X) { return X.Id == Id; }) : nullptr; static FString Notes = TEXT("t,pitch,roll,yaw,toe_l,toe_r,lever,burner,sbrake,gear,look,setting,at,note\n");
		if (Q == TEXT("add")) { if (!H.Fake) { H.Fake = true; H.All.Reset(); IFileManager::Get().Delete(*(FPaths::ProjectSavedDir()/TEXT("Test/Controls.txt"))); } FVRStick N; N.Id = Id; TArray<FString> A = L.V; A.RemoveAt(0, 2); N.Name = FString::Join(A, TEXT(" ")); H.All.Add(N); }
		else if (Q == TEXT("none")) H.All.Reset(); else if (Q == TEXT("find")) H.Find(); else if (Q == TEXT("setup")) H.Begin(); else if (Q == TEXT("fly")) OpenMenu(J, false); else if (Q == TEXT("go") || Q == TEXT("skip")) H.Setup(Time, Q == TEXT("go"), Q == TEXT("skip"), false);
		else if (Q == TEXT("note")) { const FJetGear& G = J->Jet.G; Notes += FString::Printf(TEXT("%.2f,%.3f,%.3f,%.3f,%.3f,%.3f,%.3f,%d,%d,%.0f,%.1f,%d,%d,%s\n"), Time, J->In.Pitch, J->In.Roll, J->In.Yaw, G.Toe[0], G.Toe[1], J->Lever, J->InBurner ? 1 : 0, J->SBrakeOut ? 1 : 0, G.Lever, J->ViewAz(), H.Setting ? 1 : 0, H.At, *H.Note.Replace(TEXT(","), TEXT(";"))); FFileHelper::SaveStringToFile(Notes, *(Out/TEXT("sticks.csv"))); }
		else if (S && Q == TEXT("axis")) { const int32 N = FMath::Clamp(int32(V(2)), 1, 8)-1; S->Has[N] = true; S->Axis[N] = float(V(3)); } else if (S && Q == TEXT("button")) S->Btn[FMath::Clamp(int32(V(2)), 1, 128)-1] = V(3) > 0 ? 1 : 0; else if (S && Q == TEXT("hat")) S->Pov = int32(V(2));
	}
	else if (W == TEXT("menu")) { Menu.Begun = V(0) > 0; J->Outside(true); OpenMenu(J, true); }
	else if (W == TEXT("takeoff")) { J->Task = AVRJet::ETask::TakeOff; J->RunUp = V(0); } else if (W == TEXT("land")) J->Task = AVRJet::ETask::Land; else if (W == TEXT("join")) J->Task = AVRJet::ETask::Join; else if (W == TEXT("climb")) { J->Task = AVRJet::ETask::Climb; J->ClimbTo = V(0); J->HandOn = false; } else if (W == TEXT("enough")) J->Enough = true; else if (W == TEXT("fuel")) J->FuelLb = V(0);
	else if (W == TEXT("behind")) { J->StartBack = V(0); J->StartBelow = V(1); for (int K = 0; K < J->Starts.Num(); K++) if (J->Starts[K].Tanker) J->StartAt(K); }
	else if (W == TEXT("eye"))
	{
		if (J->Tanker) J->Tanker->Window(nullptr, nullptr); APlayerController* C = GetWorld()->GetFirstPlayerController(); if (L.V.Num() < 6) { FreeAs = EFree::Off; C->SetViewTarget(J); C->PlayerCameraManager->SetGameCameraCutThisFrame(); return; } FreeAs = EFree::Still; if (!Free) Free = GetWorld()->SpawnActor<ACameraActor>(); const FVector A = VR::World(FVector(V(0), V(1), V(2))), B = VR::World(FVector(V(3), V(4), V(5))); Free->SetActorLocationAndRotation(A, (B-A).Rotation()); Free->GetCameraComponent()->SetFieldOfView(L.V.Num() > 6 ? float(V(6)) : 60.f); Free->GetCameraComponent()->SetConstraintAspectRatio(false); C->SetViewTarget(Free);
	}
	else if (W == TEXT("hide") && L.V.Num()) { if (FJetPart* P = J->Parts.Find(FString::Join(L.V, TEXT(" ")))) P->Get()->SetVisibility(false); }
	else if (W == TEXT("sheet") && L.V.Num()) { UKismetRenderingLibrary::ExportRenderTarget(this, J->Live->Hud, Out, L.V[0]+TEXT("_hud.png")); UKismetRenderingLibrary::ExportRenderTarget(this, J->Live->Panel, Out, L.V[0]+TEXT("_panel.png")); }
	else if (W == TEXT("shot") && L.V.Num()) FScreenshotRequest::RequestScreenshot(Out/L.V[0]+TEXT(".png"), false, false); else if (W == TEXT("quit")) { Quality(3); if (Recorder) Recorder->End(); FFileHelper::SaveStringToFile(Log, *(Out/TEXT("log.csv"))); FFileHelper::SaveStringToFile(Scene, *(Out/TEXT("scene.csv"))); if (J->Sound) FFileHelper::SaveStringToFile(J->Sound->Score, *(Out/TEXT("sound.csv"))); UKismetSystemLibrary::QuitGame(GetWorld(), nullptr, EQuitPreference::Quit, false); }
}
// ---- menu: where to start; also the pause
void AVRMode::OpenMenu(AVRJet* J, bool b)
{
	Menu.Open = b; if (b) { Menu.Items.Reset(); if (Menu.Begun) Menu.Items.Add(TEXT("Fly on")); for (const FStart& S : J->Starts) Menu.Items.Add(S.Name); Menu.Items.Add(TEXT("Set up stick, throttle and pedals")); Menu.Items.Add(TEXT("Quit")); if (!Testing) { FVRSticks::Get().Find(); FVRSticks::Get().Note.Empty(); } Menu.At = 0; if (J->Sound) J->Sound->Hush(); } UGameplayStatics::SetGamePaused(this, b);
}
void AVRMode::Choose(AVRJet* J, APlayerController* C)
{
	const int First = Menu.Begun ? 1 : 0, K = Menu.At-First; if (Menu.At == Menu.Items.Num()-1) { UKismetSystemLibrary::QuitGame(this, C, EQuitPreference::Quit, false); return; } if (Menu.At == Menu.Items.Num()-2) { FVRSticks::Get().Begin(); return; } OpenMenu(J, false); if (K >= 0) { J->StartAt(K); J->Outside(false); Menu.Begun = true; }
}
void AVRMode::MenuKeys(AVRJet* J, APlayerController* C)
{
	auto Hit = [&](std::initializer_list<FKey> L) { for (const FKey& K : L) if (C->WasInputKeyJustPressed(K)) return true; return false; }; if (!Menu.Begun && !Menu.Open) { J->Outside(true); OpenMenu(J, true); return; }
	FVRSticks& Hw = FVRSticks::Get(); if (Hw.Setting) { Hw.Setup(FPlatformTime::Seconds(), Hit({EKeys::Enter, EKeys::Gamepad_FaceButton_Bottom}), Hit({EKeys::SpaceBar, EKeys::Gamepad_FaceButton_Top}), Hit({EKeys::Escape, EKeys::Gamepad_FaceButton_Right})); return; }
	if (Hit({EKeys::Gamepad_Special_Right, EKeys::Escape})) { if (Menu.Open) { if (Menu.Begun) OpenMenu(J, false); } else OpenMenu(J, true); return; } if (!Menu.Open) return;
	const double Now = FPlatformTime::Seconds(), Y = FMath::Clamp(C->GetInputAnalogKeyState(EKeys::Gamepad_LeftY)-Hw.Axis(EStick::Pitch)+Hw.Hat().Y, -1., 1.); int D = Hit({EKeys::Gamepad_DPad_Down, EKeys::Down}) ? 1 : Hit({EKeys::Gamepad_DPad_Up, EKeys::Up}) ? -1 : 0; if (!D && FMath::Abs(Y) > .6 && Now > Repeat) { D = Y < 0 ? 1 : -1; Repeat = Now+.24; } if (FMath::Abs(Y) < .3) Repeat = 0;
	if (D) { Menu.At = (Menu.At+D+Menu.Items.Num()) % Menu.Items.Num(); if (J->Sound) J->Sound->Once(TEXT("click"), .25f); } if (Hit({EKeys::Gamepad_FaceButton_Bottom, EKeys::Enter, EKeys::SpaceBar}) || (Hw.Has(EStick::Pitch) && Hw.Trigger())) Choose(J, C);
}
void AVRMode::AfterMove(AVRJet* J, float Dt) { if (Testing && Hold <= 0) { NoteCamera(GetWorld()->GetFirstPlayerController()); NoteAircraft(J); } FreeCamera(J, Dt); }
void AVRMode::FreeCamera(AVRJet* J, float Dt)
{
	if (!Free || FreeAs == EFree::Off || FreeAs == EFree::Still) return;
	if (GoIn > 0) { GoT = FMath::Min(GoIn, GoT+Dt); const double K = GoT/GoIn; if (!Watch) FreeB = FMath::Lerp(WasB, GoB, K); FreeA = FMath::Lerp(WasA, GoA, K); if (Round) { const double A = FMath::DegreesToRadians(FreeA.X), E = FMath::DegreesToRadians(FreeA.Y), R = FreeA.Z; FreeA = FreeB+FVector(R*FMath::Cos(E)*FMath::Sin(A), -R*FMath::Cos(E)*FMath::Cos(A), R*FMath::Sin(E)); } Free->GetCameraComponent()->SetFieldOfView(float(FMath::Lerp(WasFov, GoFov, K))); }
	if (Watch) { const FVector T = J->Tanker->GetActorTransform().InverseTransformPosition(J->GetActorLocation()+(J->Jet.Velocity()-J->Tanker->Velocity()).Size()*J->GetActorForwardVector()*2)/100; const FVector A = FreeA; FreeB = FMath::Lerp(FreeB, FVector(T.Y, T.X, T.Z), 1-FMath::Exp(-Dt/.10)); FreeA = A; }
	if (PullIn > 0) { PullT = FMath::Min(PullIn, PullT+Dt); const double K = FMath::SmoothStep(0., 1., PullT/PullIn); Free->GetCameraComponent()->PostProcessSettings.DepthOfFieldFocalDistance = float(100/FMath::Lerp(1/FMath::Max(PullA, .05), 1/FMath::Max(PullB, .05), K)); }
	// a camera in an aircraft is never quite still: slow drift and a trace of the engines, less with a long lens
	auto Sway = [&]() { const float T = float(Time), K = float(Shake)*Free->GetCameraComponent()->FieldOfView/60; auto N = [&](float F, float S) { return FMath::PerlinNoise1D(T*F+S); }; return FRotator(K*(.30*N(.45f, 3)+.035*N(9, 40)), K*(.36*N(.38f, 17)+.035*N(8, 71)), K*.22*N(.3f, 29)).Quaternion(); };
	if (FreeAs == EFree::Tanker) { const FTransform M = J->Tanker->GetActorTransform(); const FVector A = M.TransformPosition(FVector(FreeA.Y, FreeA.X, FreeA.Z)*100), B = M.TransformPosition(FVector(FreeB.Y, FreeB.X, FreeB.Z)*100); Free->SetActorLocationAndRotation(A, FRotationMatrix::MakeFromXZ(B-A, FVector::UpVector).ToQuat()*Sway()); return; }
	if (FreeAs == EFree::Stand) { const FVector A = VR::World(FreeA), B = VR::World(FreeB); Free->SetActorLocationAndRotation(A, FRotationMatrix::MakeFromXZ(B-A, FVector::UpVector).ToQuat()*Sway()); return; }
	if (FreeAs == EFree::Mount) { const FTransform M = J->Model->GetComponentTransform(); const FVector A = M.TransformPosition(VR::Model(FreeA.X, FreeA.Y, FreeA.Z)), B = M.TransformPosition(VR::Model(FreeB.X, FreeB.Y, FreeB.Z)), Up = M.TransformVector(FVector::UpVector).GetSafeNormal(); Free->SetActorLocationAndRotation(A, FRotationMatrix::MakeFromXZ(B-A, Up).ToQuat()*Sway()); return; }
	// somebody with a camera: looks a little ahead of the jet, never quite still
	const FVector A = VR::World(FreeA), To = J->GetActorLocation()+VR::World(J->Jet.Velocity()).GetSafeNormal()*FMath::Min(5.*J->Jet.Speed(), .12*(J->GetActorLocation()-A).Size()); Aim = Aim.IsZero() ? To : FMath::Lerp(Aim+VR::World(J->Jet.Velocity())*Dt, To, 1-FMath::Exp(-Dt/.12f)); const double T = Time; const FVector Sh(FMath::PerlinNoise1D(float(T*1.7))*.12, FMath::PerlinNoise1D(float(T*1.3+9))*.12, FMath::PerlinNoise1D(float(T*1.9+20))*.10); Free->SetActorLocationAndRotation(A, ((Aim-A).GetSafeNormal()+Sh*.03).Rotation());
}
// for the sound mixer (game/sound/mixer.py): camera, jet and tanker of every picture. Unreal does not promise in which order jet and mode take their turn, so everything carries the number of its picture: the aircraft are kept in Held when the jet has moved (AfterMove), the camera is only finished after all turns and is read one picture later
void AVRMode::NoteCamera(APlayerController* C)
{
	if (Scene.IsEmpty()) Scene = TEXT("t,filmed,cx,cy,cz,fx,fy,fz,ux,uy,uz,fov,jx,jy,jz,nx,ny,nz,jux,juy,juz,speed,power,burner,alpha,g,q,p,wow,gear_n,gear_l,gear_r,sbrake,agl,kx,ky,kz,kh,kb,boom,outer\n"); if (Held.IsEmpty() || !C || !C->PlayerCameraManager || HeldFrame+1 != GFrameCounter || !Whole[HeldFrame % 4]) return;
	const FVector A = VR::Film(C->PlayerCameraManager->GetCameraLocation()); const FRotationMatrix M(C->PlayerCameraManager->GetCameraRotation()); const FVector F = VR::Film(M.GetUnitAxis(EAxis::X)*100), U = VR::Film(M.GetUnitAxis(EAxis::Z)*100);
	Scene += FString::Printf(TEXT("%.5f,%d,%.3f,%.3f,%.3f,%.5f,%.5f,%.5f,%.5f,%.5f,%.5f,%.2f,"), Times[HeldFrame % 4], Filmed[HeldFrame % 4] ? 1 : 0, A.X, A.Y, A.Z, F.X, F.Y, F.Z, U.X, U.Y, U.Z, C->PlayerCameraManager->GetFOVAngle())+Held;
}
void AVRMode::NoteAircraft(AVRJet* J)
{
	const FVector P = J->Jet.Pos(), N = J->Jet.ToWorld(VR::Y), Up = J->Jet.ToWorld(VR::Z), T = J->Tanker ? J->Tanker->Pos : FVector(0, 0, -1e5); const FJetOut& Q = J->Jet.O; const FJetGear& G = J->Jet.G; HeldFrame = GFrameCounter;
	Held = FString::Printf(TEXT("%.3f,%.3f,%.3f,%.5f,%.5f,%.5f,%.5f,%.5f,%.5f,%.2f,%.3f,%.3f,%.2f,%.2f,%.2f,%.2f,%.0f,%.3f,%.3f,%.3f,%.1f,%.1f,"), P.X, P.Y, P.Z, N.X, N.Y, N.Z, Up.X, Up.Y, Up.Z, J->Jet.Speed(), Q.Power, Q.Burner, Q.Alpha, Q.G, Q.Q, Q.P, G.Wow, G.Down[0], G.Down[1], G.Down[2], G.SBrake, J->AglM);
	Held += FString::Printf(TEXT("%.3f,%.3f,%.3f,%.3f,%.3f,%d,%d\n"), T.X, T.Y, T.Z, J->Tanker ? J->Tanker->Heading : 0., J->Tanker ? J->Tanker->Bank : 0., J->Tanker ? int(J->Tanker->Boom) : 0, J->Outer ? 1 : 0);
}
// how fast the game runs. While it films with partial pictures it takes that many smaller steps for a picture, and only those are used during which the shutter is open. Between them the blur of Unreal fills the gaps
void AVRMode::Pace(AVRJet* J)
{
	Parts = Filming ? Wanted : 1; Part = 0; GetWorldSettings()->SetTimeDilation(float(SlowK/Parts)); if (J && J->Sky && (Shut || Parts > 1)) J->Sky->Shutter(Parts > 1 ? 1 : Open);
}
void AVRMode::Tick(float Dt)
{
	Super::Tick(Dt); APlayerController* C = GetWorld()->GetFirstPlayerController(); AVRJet* J = C ? Cast<AVRJet>(C->GetPawn()) : nullptr; if (!J) return;
	FVRSticks& Hw = FVRSticks::Get(); if (!Testing || Hw.Fake) Hw.Poll(); if (!Testing) { MenuKeys(J, C); return; }
	J->Scripted = true; if (Hold == 40) Quality(3); if (Hold > 0) { if (--Hold == 0) J->StartAt(0); return; }                      // the first pictures are only for loading
	if (Parts > 1) Part = (Part+1) % Parts; const bool All = Part == 0; Whole[GFrameCounter % 4] = All;          /* a whole picture of the film, not a part in between */
	Since += Dt; Time = From+Span*(All ? 1. : double(Part)/Parts);          /* the clock of the script runs one picture behind the aircraft; partial pictures share the time between two whole ones, so everything happens in the same picture as without them */
	while (All && Next < Script.Num() && Script[Next].T <= Time+1e-6) Do(Script[Next++], J); if (Hw.Fake && Hw.Setting) Hw.Setup(Time, false, false, false); if (All) { From = Time; Span = Since; Since = 0; } if (Recorder) Recorder->Closed = Parts > 1 && Part >= Used(); Times[GFrameCounter % 4] = Time; Filmed[GFrameCounter % 4] = Filming; if (HeldFrame == GFrameCounter) NoteAircraft(J); /* the jet had its turn before, and the script may have put it elsewhere */
	static double Last = 0; const double Now = FPlatformTime::Seconds(), Real = Last > 0 ? Now-Last : 0; Last = Now;          // the real time a picture takes on this computer
	if (!Record.IsEmpty()) { FScreenshotRequest::RequestScreenshot(Out/Record/FString::Printf(TEXT("%05d.png"), Frame++), !NoWords, false); if (J->Sound) J->Sound->Write(Time); } if (Filming && All && J->Sound) J->Sound->Write(Time); else if (!Filming && Record.IsEmpty() && J->Sound) J->Sound->Forget(); if (!All) return;
	const FJetOut& O = J->Jet.O; const FJetGear& G = J->Jet.G; const FVector P = J->Jet.Pos(), Tk = J->Tanker ? J->Tanker->Pos : FVector::ZeroVector;
	Log += FString::Printf(TEXT("%.2f,%.4f,%.4f,%.4f,%.4f,%.4f,%.4f,%.3f,%.3f,%.3f,%.4f,%.3f,%.3f,%.4f,%.3f,%.3f,%.3f,%.3f,%.4f,%.3f,%.3f,%.3f,%.2f,%.2f,%.0f,%.0f,%.0f,%.3f,%.0f,%d,%.2f,%.2f,%.2f,%.2f,%.3f,%.3f,%d,%d,%.2f,%.2f,%.3f,%.3f,%.0f,%.2f,%.2f,%.2f,%.2f\n"), FMath::Max(G.Sink[1], G.Sink[2]), Time, P.X, P.Y, P.Z, J->Jet.Speed(), O.Mach, O.Pitch, O.Bank, O.Alpha, O.G, O.Q, O.P, O.Vz, O.Heading, O.Power, O.Burner, O.Nozzle, J->Lever, G.Down[0], G.Down[1], G.Down[2], G.Droop, G.SBrake, G.Load[0], G.Load[1], G.Load[2], J->AglM, G.Wow, J->Crashed ? 1 : 0, Real*1000, Tk.X, Tk.Y, Tk.Z, J->Tanker ? J->Tanker->Heading : 0., J->Tanker ? J->Tanker->Bank : 0., int(J->Visit), J->Tanker ? int(J->Tanker->Boom) : 0, J->Tanker ? J->Tanker->Down : 0., J->Tanker ? J->Tanker->Side : 0., J->Tanker ? J->Tanker->Out : 0., J->Tanker ? FVector::Dist(J->Tanker->Nozzle(), J->Receptacle()) : 0., J->FuelLb, FPlatformTime::ToMilliseconds(GGameThreadTime), FPlatformTime::ToMilliseconds(GRenderThreadTime), FPlatformTime::ToMilliseconds(GRHIThreadTime), FPlatformTime::ToMilliseconds(RHIGetGPUFrameCycles()));          /* the last four: what the picture cost the game, the drawing, the driver and the graphics card */
}

void AVRHud::DrawHUD()
{
	Super::DrawHUD(); AVRJet* J = Cast<AVRJet>(GetOwningPawn()); if (!J || !Canvas) return; if (const AVRMode* Mo = GetWorld()->GetAuthGameMode<AVRMode>()) if (Mo->NoWords) return; const float K = Canvas->ClipY/1080.f; UFont* F = J->Live && J->Live->Fonts.Num() > 1 ? J->Live->Fonts[1].Get() : GEngine->GetMediumFont();
	auto Put = [&](const FString& T, float X, float Y, float S, const FLinearColor& C, float An) { float W, H; GetTextSize(T, W, H, F, S*K); DrawText(T, FLinearColor(0, 0, 0, .55f*C.A), X-W*An+2*K, Y+2*K, F, S*K); DrawText(T, C, X-W*An, Y, F, S*K); };
	const FLinearColor Wt(1, 1, 1, .92f), Gn(.45f, 1, .55f, .95f), Rd(1, .35f, .25f, 1);
	if (J->Outer && !J->Crashed && !UGameplayStatics::IsGamePaused(this))
	{
		const float X = 60*K, Y = Canvas->ClipY-190*K; const FJetGear& G = J->Jet.G; const bool Dn = G.Down[0] >= .99 && G.Down[1] >= .99 && G.Down[2] >= .99, Up = G.Down[0] <= 0 && G.Down[1] <= 0 && G.Down[2] <= 0;
		Put(FString::Printf(TEXT("%4.0f KT   M %.2f"), J->Jet.Speed()*1.943844, J->Jet.O.Mach), X, Y, 2.0f, Wt, 0); Put(FString::Printf(TEXT("%5.0f FT  %4.1f G"), J->AglM*3.28084, J->Jet.O.G), X, Y+36*K, 2.0f, Wt, 0);
		Put(J->InBurner ? FString::Printf(TEXT("AFTERBURNER %3.0f %%"), (J->Lever-.77)/.23*100) : FString::Printf(TEXT("POWER %3.0f %%"), J->Lever/.77*100), X, Y+72*K, 2.0f, J->InBurner ? FLinearColor(1, .7f, .3f) : Wt, 0); Put(FString::Printf(TEXT("FUEL %5.0f LB"), J->FuelLb), X, Y+108*K, 2.0f, J->FuelLb < 1200 ? Rd : Wt, 0);
		if (!Up) Put(Dn ? TEXT("GEAR DOWN") : TEXT("GEAR MOVING"), X+330*K, Y+108*K, 2.0f, Dn ? Gn : Rd, 0); if (G.SBrake > 3) Put(TEXT("SPEED BRAKE"), X+330*K, Y+72*K, 2.0f, Wt, 0);
	}
	if (J->MessageTime > 0 && !UGameplayStatics::IsGamePaused(this)) Put(J->Message, Canvas->ClipX/2, Canvas->ClipY*.17f, 2.6f, Wt.CopyWithNewOpacity(float(FMath::Min(1., J->MessageTime*2))), .5f);
	const AVRMode* M = GetWorld()->GetAuthGameMode<AVRMode>(); if (!M || !M->Menu.Open) return;
	DrawRect(FLinearColor(.01f, .015f, .02f, .62f), 0, 0, Canvas->ClipX*.44f, Canvas->ClipY); const float X = 90*K; Put(TEXT("VALLEY RUN"), X, 110*K, 5.2f, Wt, 0); Put(TEXT("F-16C  Block 52"), X, 200*K, 2.0f, Wt.CopyWithNewOpacity(.6f), 0);
	const FVRSticks& Hw = FVRSticks::Get(); const FLinearColor Ye(1, .8f, .35f, .95f); if (Hw.Setting)          /* the setup of stick, throttle and pedals: one question after the other */
	{
		Put(FString::Printf(TEXT("%d of %d"), Hw.At+1, Hw.Steps()), X, 300*K, 1.8f, Wt.CopyWithNewOpacity(.6f), 0); FString T = Hw.Ask(), Row; TArray<FString> Ws, Rows; T.ParseIntoArrayWS(Ws); for (const FString& Q : Ws) { if (Row.Len()+Q.Len() > 29) { Rows.Add(Row); Row.Empty(); } Row += (Row.IsEmpty() ? TEXT("") : TEXT(" "))+Q; } Rows.Add(Row); for (int I = 0; I < Rows.Num(); I++) Put(Rows[I], X, (350+I*46)*K, 2.5f, Wt, 0);
		DrawRect(FLinearColor(1, 1, 1, .15f), X, 520*K, 560*K, 14*K); DrawRect(Gn, X, 520*K, 560*K*FMath::Clamp(float(Hw.Live), 0.f, 1.f), 14*K); Put(Hw.Note, X, 556*K, 1.6f, Gn, 0); Put(TEXT("Enter: go on      Space: leave out      Esc: stop"), X, 640*K, 1.6f, Wt.CopyWithNewOpacity(.62f), 0); return;
	}
	if (Hw.All.Num()) Put(FString::Printf(TEXT("%d flight controller%s found"), Hw.All.Num(), Hw.All.Num() == 1 ? TEXT("") : TEXT("s")), X, Canvas->ClipY-62*K, 1.45f, Gn, 0); { const FString T = Hw.Note.IsEmpty() ? Hw.Hint() : Hw.Note; if (!T.IsEmpty()) Put(T, X, Canvas->ClipY-34*K, 1.25f, Ye, 0); }
	for (int I = 0; I < M->Menu.Items.Num(); I++) { const bool S = I == M->Menu.At; if (S) DrawRect(FLinearColor(.2f, .75f, .35f, .28f), X-24*K, (296+I*52)*K, Canvas->ClipX*.44f-X-20*K, 46*K); Put(M->Menu.Items[I], X, (303+I*52)*K, 2.3f, S ? FLinearColor(.75f, 1, .8f) : Wt.CopyWithNewOpacity(.75f), 0); }
	const TCHAR* Help[] = {TEXT("left stick      pitch and roll"), TEXT("RT / LT         throttle; RT again at full: afterburner"), TEXT("LB / RB         rudder, nose wheel"), TEXT("A               landing gear"), TEXT("X  /  hold B    speed brakes  /  brakes"), TEXT("Y               cockpit or outside"), TEXT("right stick     look, press: ahead"), TEXT("View  /  Menu   start again  /  this menu")}; for (int I = 0; I < 8; I++) Put(Help[I], X, Canvas->ClipY-(330-I*32)*K, 1.45f, Wt.CopyWithNewOpacity(.62f), 0);
}
