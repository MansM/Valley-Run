#include "VRSky.h"
#include "Components/DirectionalLightComponent.h"
#include "Components/ExponentialHeightFogComponent.h"
#include "Engine/DirectionalLight.h"
#include "Engine/ExponentialHeightFog.h"
#include "Engine/PostProcessVolume.h"
#include "EngineUtils.h"

AVRSky::AVRSky() { PrimaryActorTick.bCanEverTick = false; }
void AVRSky::BeginPlay()
{
	Super::BeginPlay();
	for (TActorIterator<ADirectionalLight> I(GetWorld()); I; ++I) Light = *I; for (TActorIterator<APostProcessVolume> I(GetWorld()); I; ++I) Lens = *I; for (TActorIterator<AExponentialHeightFog> I(GetWorld()); I; ++I) Fog = I->GetComponent();
	UE_LOG(LogTemp, Display, TEXT("VR: sky, sun %s, lens %s, haze %s"), Light ? TEXT("found") : TEXT("missing"), Lens ? TEXT("found") : TEXT("missing"), Fog ? TEXT("found") : TEXT("missing"));
}
void AVRSky::Sun(double Az, double El) { if (Light) Light->SetActorRotation(FRotator(-El, Az+180, 0)); }
void AVRSky::White(double K) { if (Lens) { Lens->Settings.bOverride_WhiteTemp = true; Lens->Settings.WhiteTemp = float(K); } }
void AVRSky::Haze(double D) { if (Fog) Fog->SetFogDensity(float(D)); }
void AVRSky::Expose(double Bias) { if (Lens) { Lens->Settings.bOverride_AutoExposureBias = true; Lens->Settings.AutoExposureBias = float(Bias); } }
void AVRSky::Grade(double K)
{
	if (!Lens) return; FPostProcessSettings& S = Lens->Settings; const bool On = K > 0; auto V = [&](double R, double G, double B, double W) { return FVector4(1+(R-1)*K, 1+(G-1)*K, 1+(B-1)*K, 1+(W-1)*K); };
	S.bOverride_ColorContrast = S.bOverride_ColorSaturation = S.bOverride_ColorGainShadows = S.bOverride_ColorGainMidtones = S.bOverride_ColorGainHighlights = S.bOverride_VignetteIntensity = S.bOverride_FilmGrainIntensity = On;
	S.ColorContrast = V(1, 1, 1, 1.16); S.ColorSaturation = V(1, 1, 1, 1.05); S.ColorGainShadows = V(.90, 1.01, 1.13, 1); S.ColorGainMidtones = V(1.03, 1, .96, 1); S.ColorGainHighlights = V(1.09, 1, .86, 1); S.VignetteIntensity = float(.4+.25*K); S.FilmGrainIntensity = float(.12*K);
}
void AVRSky::Shafts(double K) { if (!Light) return; UDirectionalLightComponent* C = Cast<UDirectionalLightComponent>(Light->GetLightComponent()); C->SetEnableLightShaftBloom(K > 0); C->SetBloomScale(float(.045*K)); C->SetBloomThreshold(1.5f); C->SetBloomTint(FColor(255, 214, 160)); }
void AVRSky::Shutter(double Part) { if (!Lens) return; FPostProcessSettings& S = Lens->Settings; S.bOverride_MotionBlurAmount = S.bOverride_MotionBlurMax = S.bOverride_MotionBlurTargetFPS = true; S.MotionBlurAmount = float(FMath::Clamp(Part, 0., 1.)); S.MotionBlurMax = 12; S.MotionBlurTargetFPS = 0; }          // 12 % of the width at most; 0 = counted in pictures
FVector AVRSky::ToSun() const { return Light ? -Light->GetActorForwardVector() : FVector::UpVector; }
double AVRSky::Day() const { return Light ? FMath::Clamp((-Light->GetActorRotation().Pitch+1)/11, .06, 1.) : 1; }
