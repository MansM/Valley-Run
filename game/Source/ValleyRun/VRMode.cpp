#include "VRMode.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Engine/Canvas.h"
#include "Engine/Engine.h"
#include "Engine/Font.h"
#include "GameFramework/PlayerController.h"
#include "HAL/FileManager.h"
#include "Kismet/GameplayStatics.h"
#include "Engine/TextureRenderTarget2D.h"
#include "Kismet/KismetRenderingLibrary.h"
#include "Kismet/KismetSystemLibrary.h"
#include "Misc/CommandLine.h"
#include "Misc/FileHelper.h"
#include "Misc/Parse.h"
#include "Misc/Paths.h"
#include "UnrealClient.h"
#include "VRJet.h"

AVRMode::AVRMode() { DefaultPawnClass = AVRJet::StaticClass(); HUDClass = AVRHud::StaticClass(); PrimaryActorTick.bCanEverTick = true; PrimaryActorTick.bTickEvenWhenPaused = true; }
void AVRMode::BeginPlay()
{
	Super::BeginPlay(); FString F; if (!FParse::Value(FCommandLine::Get(), TEXT("VRTest="), F)) return; FString T; if (!FFileHelper::LoadFileToString(T, *F)) { UE_LOG(LogTemp, Error, TEXT("VR: no test script %s"), *F); return; }
	TArray<FString> L; T.ParseIntoArrayLines(L); for (const FString& S : L) { FString A = S; int C; if (A.FindChar('#', C)) A.LeftInline(C); TArray<FString> W; A.ParseIntoArrayWS(W); if (W.Num() < 2) continue; FLine Q; Q.T = FCString::Atod(*W[0]); Q.What = W[1]; for (int I = 2; I < W.Num(); I++) Q.V.Add(W[I]); Script.Add(Q); }
	Script.StableSort([](const FLine& A, const FLine& B) { return A.T < B.T; }); Out = FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir()/TEXT("Test")/FPaths::GetBaseFilename(F)); IFileManager::Get().MakeDirectory(*Out, true); Testing = true; Hold = 40; Log = TEXT("t,x,y,z,speed,mach,pitch,bank,alpha,g,q,p,vz,heading,power,burner,nozzle,lever,gear_n,gear_l,gear_r,droop,sbrake,load_n,load_l,load_r,agl,wow,crashed,ms\n");
}
void AVRMode::Do(const FLine& L, AVRJet* J)
{
	auto V = [&](int I) { return L.V.IsValidIndex(I) ? FCString::Atod(*L.V[I]) : 0.; }; const FString& W = L.What; FPlayInput& I = J->In;
	if (W == TEXT("pitch")) I.Pitch = V(0); else if (W == TEXT("roll")) I.Roll = V(0); else if (W == TEXT("yaw")) I.Yaw = V(0); else if (W == TEXT("throttle")) J->ScriptThrottle = V(0); else if (W == TEXT("brake")) I.Brake = V(0) > 0; else if (W == TEXT("gear")) I.Gear = true; else if (W == TEXT("sbrake")) I.SBrake = true; else if (W == TEXT("view")) I.View = true; else if (W == TEXT("restart")) I.Restart = true; else if (W == TEXT("next")) I.Next = true;
	else if (W == TEXT("start")) J->StartAt(int(V(0))); else if (W == TEXT("cam")) { J->CamAz = V(0); J->CamEl = V(1); J->CamDist = V(2); } else if (W == TEXT("look")) { J->CamAz = V(0); J->CamEl = V(1); J->CamDist = 0; } else if (W == TEXT("fov")) { J->Fov = V(0); J->Chase->SetFieldOfView(float(V(0))); } else if (W == TEXT("up")) I.Up = V(0); else if (W == TEXT("down")) I.Down = V(0);
	else if (W == TEXT("place")) { FStart S; S.Name = TEXT("Test"); S.X = V(0); S.Y = V(1); S.Z = V(2); S.Heading = V(3); S.Speed = V(4); S.Gear = V(5) > 0; J->Starts.Add(S); J->StartAt(J->Starts.Num()-1); } else if (W == TEXT("console")) { FString C = FString::Join(L.V, TEXT(" ")); GEngine->Exec(GetWorld(), *C); }
	else if (W == TEXT("auto")) { J->Auto = V(0); J->AutoSpeed = V(1); if (V(0) <= 0) I.Pitch = I.Roll = 0; }
	else if (W == TEXT("eye"))
	{
		APlayerController* C = GetWorld()->GetFirstPlayerController(); if (L.V.Num() < 6) { C->SetViewTarget(J); return; } if (!Free) Free = GetWorld()->SpawnActor<ACameraActor>(); const FVector A = VR::World(FVector(V(0), V(1), V(2))), B = VR::World(FVector(V(3), V(4), V(5))); Free->SetActorLocationAndRotation(A, (B-A).Rotation()); Free->GetCameraComponent()->SetFieldOfView(L.V.Num() > 6 ? float(V(6)) : 60.f); Free->GetCameraComponent()->SetConstraintAspectRatio(false); C->SetViewTarget(Free);
	}
	else if (W == TEXT("hide") && L.V.Num()) { if (FJetPart* P = J->Parts.Find(FString::Join(L.V, TEXT(" ")))) P->Get()->SetVisibility(false); }
	else if (W == TEXT("sheet") && L.V.Num()) { UKismetRenderingLibrary::ExportRenderTarget(this, J->Live->Hud, Out, L.V[0]+TEXT("_hud.png")); UKismetRenderingLibrary::ExportRenderTarget(this, J->Live->Panel, Out, L.V[0]+TEXT("_panel.png")); }
	else if (W == TEXT("shot") && L.V.Num()) FScreenshotRequest::RequestScreenshot(Out/L.V[0]+TEXT(".png"), false, false); else if (W == TEXT("quit")) { FFileHelper::SaveStringToFile(Log, *(Out/TEXT("log.csv"))); UKismetSystemLibrary::QuitGame(GetWorld(), nullptr, EQuitPreference::Quit, false); }
}
void AVRMode::Tick(float Dt)
{
	Super::Tick(Dt); APlayerController* C = GetWorld()->GetFirstPlayerController(); AVRJet* J = C ? Cast<AVRJet>(C->GetPawn()) : nullptr; if (!J) return;
	if (!Testing) { if (C->WasInputKeyJustPressed(EKeys::Gamepad_Special_Right) || C->WasInputKeyJustPressed(EKeys::Escape)) UGameplayStatics::SetGamePaused(this, !UGameplayStatics::IsGamePaused(this)); return; }
	J->Scripted = true; if (Hold > 0) { if (--Hold == 0) J->StartAt(0); return; }                      // the first pictures are only for loading
	while (Next < Script.Num() && Script[Next].T <= Time+1e-6) Do(Script[Next++], J);
	static double Last = 0; const double Now = FPlatformTime::Seconds(), Real = Last > 0 ? Now-Last : 0; Last = Now;          // the real time a picture takes on this computer
	const FJetOut& O = J->Jet.O; const FJetGear& G = J->Jet.G; const FVector P = J->Jet.Pos();
	Log += FString::Printf(TEXT("%.4f,%.4f,%.4f,%.4f,%.4f,%.4f,%.3f,%.3f,%.3f,%.4f,%.3f,%.3f,%.4f,%.3f,%.3f,%.3f,%.3f,%.4f,%.3f,%.3f,%.3f,%.2f,%.2f,%.0f,%.0f,%.0f,%.3f,%.0f,%d,%.2f\n"), Time, P.X, P.Y, P.Z, J->Jet.Speed(), O.Mach, O.Pitch, O.Bank, O.Alpha, O.G, O.Q, O.P, O.Vz, O.Heading, O.Power, O.Burner, O.Nozzle, J->Lever, G.Down[0], G.Down[1], G.Down[2], G.Droop, G.SBrake, G.Load[0], G.Load[1], G.Load[2], J->AglM, G.Wow, J->Crashed ? 1 : 0, Real*1000);
	Time += Dt;
}

void AVRHud::DrawHUD()
{
	Super::DrawHUD(); AVRJet* J = Cast<AVRJet>(GetOwningPawn()); if (!J || !Canvas) return; const float K = Canvas->ClipY/1080.f; UFont* F = J->Live && J->Live->Fonts.Num() > 1 ? J->Live->Fonts[1].Get() : GEngine->GetMediumFont();
	auto Put = [&](const FString& T, float X, float Y, float S, const FLinearColor& C, float An) { float W, H; GetTextSize(T, W, H, F, S*K); DrawText(T, FLinearColor(0, 0, 0, .55f*C.A), X-W*An+2*K, Y+2*K, F, S*K); DrawText(T, C, X-W*An, Y, F, S*K); };
	const FLinearColor Wt(1, 1, 1, .92f), Gn(.45f, 1, .55f, .95f), Rd(1, .35f, .25f, 1);
	if (J->Outer && !J->Crashed)
	{
		const float X = 60*K, Y = Canvas->ClipY-190*K; const FJetGear& G = J->Jet.G; const bool Dn = G.Down[0] >= .99 && G.Down[1] >= .99 && G.Down[2] >= .99, Up = G.Down[0] <= 0 && G.Down[1] <= 0 && G.Down[2] <= 0;
		Put(FString::Printf(TEXT("%4.0f KT   M %.2f"), J->Jet.Speed()*1.943844, J->Jet.O.Mach), X, Y, 2.0f, Wt, 0); Put(FString::Printf(TEXT("%5.0f FT  %4.1f G"), J->AglM*3.28084, J->Jet.O.G), X, Y+36*K, 2.0f, Wt, 0);
		Put(J->InBurner ? FString::Printf(TEXT("AFTERBURNER %3.0f %%"), (J->Lever-.77)/.23*100) : FString::Printf(TEXT("POWER %3.0f %%"), J->Lever/.77*100), X, Y+72*K, 2.0f, J->InBurner ? FLinearColor(1, .7f, .3f) : Wt, 0); Put(FString::Printf(TEXT("FUEL %5.0f LB"), J->FuelLb), X, Y+108*K, 2.0f, J->FuelLb < 1200 ? Rd : Wt, 0);
		if (!Up) Put(Dn ? TEXT("GEAR DOWN") : TEXT("GEAR MOVING"), X+330*K, Y+108*K, 2.0f, Dn ? Gn : Rd, 0); if (G.SBrake > 3) Put(TEXT("SPEED BRAKE"), X+330*K, Y+72*K, 2.0f, Wt, 0);
	}
	if (J->MessageTime > 0) Put(J->Message, Canvas->ClipX/2, Canvas->ClipY*.17f, 2.6f, Wt.CopyWithNewOpacity(float(FMath::Min(1., J->MessageTime*2))), .5f);
	if (UGameplayStatics::IsGamePaused(this)) Put(TEXT("PAUSED"), Canvas->ClipX/2, Canvas->ClipY*.42f, 4, Wt, .5f);
}
