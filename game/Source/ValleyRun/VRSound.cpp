#include "VRSound.h"
#include "Components/AudioComponent.h"
#include "Kismet/GameplayStatics.h"
#include "Sound/SoundWave.h"
#include "VRJet.h"

void UVRSound::Setup(AVRJet* J)
{
	for (const TCHAR* N : {TEXT("engine_in"), TEXT("wind_in"), TEXT("vents"), TEXT("burner_in"), TEXT("buffet"), TEXT("engine_out"), TEXT("burner_out"), TEXT("thunder"), TEXT("whine_out"), TEXT("roll"), TEXT("hydraulics"), TEXT("click"), TEXT("gear_lock"), TEXT("burner_light"), TEXT("touch"), TEXT("crash"), TEXT("warning")})
	{
		USoundWave* W = LoadObject<USoundWave>(nullptr, *FString::Printf(TEXT("/Game/Sound/%s.%s"), N, N)); if (!W) { UE_LOG(LogTemp, Warning, TEXT("VR: no sound %s"), N); continue; } Waves.Add(N, W); if (!W->bLooping) continue;
		UAudioComponent* A = NewObject<UAudioComponent>(J); A->bAutoActivate = false; A->bAllowSpatialization = false; A->SetSound(W); A->SetVolumeMultiplier(0.f); A->RegisterComponent(); A->Play(FMath::FRand()*7); Loops.Add(N, A); Loud.Add(N, 0);
	}
}
void UVRSound::Write(double T) { for (const auto& L : Loud) if (L.Value > .002) Score += FString::Printf(TEXT("%.4f,%s,%.4f,%.4f\n"), T, *L.Key, L.Value, Tone.FindRef(L.Key)); if (!Shots.IsEmpty()) { TArray<FString> A; Shots.ParseIntoArrayLines(A); for (const FString& S : A) Score += FString::Printf(TEXT("%.4f,%s\n"), T, *S); } Shots.Reset(); }
void UVRSound::Once(const TCHAR* Name, float V, float P) { Shots += FString::Printf(TEXT("!%s,%.3f,%.3f\n"), Name, V, P); if (const auto* W = Waves.Find(Name)) UGameplayStatics::PlaySound2D(this, *W, V, P); }
void UVRSound::Hush() { for (auto& L : Loops) L.Value->SetVolumeMultiplier(0.f); for (auto& L : Loud) L.Value = 0; First = true; }
void UVRSound::Set(const TCHAR* Name, double V, double P, double Dt)
{
	const auto* A = Loops.Find(Name); if (!A) return; double& L = Loud.FindOrAdd(Name); L += (V-L)*(1-FMath::Exp(-Dt/.07)); (*A)->SetVolumeMultiplier(float(FMath::Max(0.001, L))); (*A)->SetPitchMultiplier(float(FMath::Clamp(P, .4, 2.))); Tone.Add(Name, FMath::Clamp(P, .4, 2.));
}
void UVRSound::Hear(AVRJet* J, double Dt)
{
	const FJetOut& O = J->Jet.O; const FJetGear& G = J->Jet.G; const double Pw = FMath::Clamp(J->Jet.S.Power/50, 0., 1.), Bn = O.Burner, V = J->Jet.Speed(), In = J->Outer || J->Crashed ? 0 : 1, Out = J->Outer && !J->Crashed ? 1 : 0, Kt = V*1.943844, Al = J->OnGround ? 0 : O.Alpha;
	const double Bf = FMath::Clamp((Al-8.5)/6.5, 0., 1.)*FMath::Min(1., V/120), Drag = FMath::Min(1., G.SBrake/50+(G.Down[0]+G.Down[1])/4), Roll = J->OnGround ? FMath::Min(1., V/65) : 0, Front = FMath::Clamp((-FMath::Cos(FMath::DegreesToRadians(J->ViewAz()))+.35)/1.35, 0., 1.); double Mv = 0; for (int I = 0; I < 3; I++) if (G.Down[I] > .001 && G.Down[I] < .999) Mv = 1;
	const double Fan = (.36+.64*FMath::Pow(Pw, .6))/.6;          // pitch of the whistle: .6 at idle (1,850 Hz), 1.67 at full power (5,100 Hz); the same as fan() in game/sound/mixer.py
	const double Fly = J->OnGround ? 1-FMath::Clamp(1.6-V/28, 0., 1.) : 1;          // the whistle belongs to a jet that stands or taxis; in flight it thunders
	/* the same as in game/sound/mixer.py: the air over the canopy grows with the dynamic pressure (1 = low through the valley) and in turns, the vents stay the same */
	const double Press = FMath::Square(V/250)*FMath::Pow(1-2.2558e-5*FMath::Max(0., J->Jet.Pos().Z+600), 4.2559), Hard = FMath::SmoothStep(0., 1., FMath::Clamp((FMath::Abs(O.G)-2.5)/4.5, 0., 1.));
	Set(TEXT("engine_in"), In*(.30+.55*Pw+.1*Bn), .72+.33*Pw+.03*Bn, Dt); Set(TEXT("wind_in"), In*(.50*FMath::Pow(Press, 1.25)*(1+.65*Hard)+.13*Drag*FMath::Min(1., Kt/280)), .92+.10*FMath::Min(1.2, Press), Dt); Set(TEXT("vents"), In*.055, 1, Dt); Set(TEXT("burner_in"), In*.85*FMath::Sqrt(Bn), .96+.06*Bn, Dt); Set(TEXT("buffet"), (In+.3*Out)*(.60*Bf*FMath::Min(1., Press*1.6)+.30*Drag*FMath::Min(1., Kt/300)), .9+.2*Bf, Dt);
	Set(TEXT("engine_out"), Out*(.07+.77*FMath::Pow(Pw, 1.2))*(1-.45*Front)*(1-.35*Fly), .74+.30*Pw, Dt); Set(TEXT("burner_out"), Out*FMath::Pow(Bn, .6)*(1-.35*Front), .96+.05*Bn, Dt); Set(TEXT("whine_out"), Out*((.30*(1-Pw)+.05)+.75*(1-.55*Pw)*Front)*(.55+.25*Pw)*(1-Fly), Fan, Dt); Set(TEXT("thunder"), Out*(.62+.25*Pw+.35*Bn)*Fly*(1-.35*Front), .92+.10*Pw+.04*Bn, Dt); Set(TEXT("roll"), (In*.50+Out*.35)*Roll*(G.Grip < .9 ? 1.4 : 1), .6+.6*Roll, Dt); Set(TEXT("hydraulics"), (In*.7+Out*.12)*Mv, 1, Dt);
	const bool Over = J->InBurner; if (!First)
	{
		if (Over && !WasOver) Once(TEXT("click"), J->Outer ? .0f : .35f); if (Bn > .02 && WasBurner <= .02) Once(TEXT("burner_light"), J->Outer ? 1.f : .7f);
		for (int I = 0; I < 3; I++) { if ((G.Down[I] >= 1 && WasDown[I] < 1) || (G.Down[I] <= 0 && WasDown[I] > 0)) Once(TEXT("gear_lock"), J->Outer ? .25f : .8f, I ? .95f : 1.1f); if (G.Off[I] == 0 && WasOff[I] > .15) Once(TEXT("touch"), float(FMath::Clamp(.35+G.Sink[I]*.22, .35, 1.3)), I ? .9f : 1.15f); }
		if (J->Crashed && !WasCrashed) Once(TEXT("crash"), 1.2f); Beep -= Dt; if (J->Warned && J->MessageTime > 0 && Beep <= 0) { Once(TEXT("warning"), .8f); Beep = 1.2; }
	}
	for (int I = 0; I < 3; I++) { WasDown[I] = G.Down[I]; WasOff[I] = G.Off[I]; } WasBurner = Bn; WasOver = Over; WasCrashed = J->Crashed; First = false;
}
