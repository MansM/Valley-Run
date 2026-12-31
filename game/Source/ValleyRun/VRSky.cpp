#include "VRSky.h"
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
