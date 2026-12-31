#include "VRSky.h"
#include "Components/ExponentialHeightFogComponent.h"
#include "Components/VolumetricCloudComponent.h"
#include "Engine/DirectionalLight.h"
#include "Engine/ExponentialHeightFog.h"
#include "Engine/PostProcessVolume.h"
#include "EngineUtils.h"
#include "HAL/IConsoleManager.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "VRTanker.h"

// how the engine calculates clouds: the game as it comes; the closed layer at half instead of a quarter of the resolution and with many short steps (full resolution looks the same and costs a third of the speed), because the fin cuts through it close by
static void Steps(bool Fine) { auto Set = [](const TCHAR* N, float V) { if (IConsoleVariable* C = IConsoleManager::Get().FindConsoleVariable(N)) C->Set(V, ECVF_SetByCode); }; Set(TEXT("r.VolumetricRenderTarget.Mode"), Fine ? 1 : 0); Set(TEXT("r.VolumetricCloud.DistanceToSampleMaxCount"), Fine ? 2 : 15); Set(TEXT("r.VolumetricCloud.SampleMinCount"), Fine ? 64 : 2); Set(TEXT("r.VolumetricCloud.ViewRaySampleMaxCount"), Fine ? 1536 : 768); }
AVRSky::AVRSky() { PrimaryActorTick.bCanEverTick = true; }
void AVRSky::BeginPlay()
{
	Super::BeginPlay(); for (TActorIterator<AVolumetricCloud> I(GetWorld()); I; ++I) Cloud = I->FindComponentByClass<UVolumetricCloudComponent>();
	for (TActorIterator<ADirectionalLight> I(GetWorld()); I; ++I) Light = *I; for (TActorIterator<APostProcessVolume> I(GetWorld()); I; ++I) Lens = *I; for (TActorIterator<AExponentialHeightFog> I(GetWorld()); I; ++I) Fog = I->GetComponent();
	if (Cloud) { Was = Cloud->GetMaterial(); WasBottom = Cloud->LayerBottomAltitude; WasHeight = Cloud->LayerHeight; } if (UMaterialInterface* M = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/World/clouds/M_Deck.M_Deck"))) Deck = UMaterialInstanceDynamic::Create(M, this);
	UE_LOG(LogTemp, Display, TEXT("VR: sky, clouds %s, closed layer %s"), Cloud ? TEXT("found") : TEXT("missing"), Deck ? TEXT("found") : TEXT("missing"));
}
void AVRSky::Closed(double TopZ)
{
#if WITH_EDITOR
	if (Deck) Deck->EnsureIsComplete();                             // otherwise the engine leaves the clouds out until their shaders are compiled in the background
#endif
	if (!Cloud || !Deck) return; const FVector P = Tanker ? Tanker->Pos : FVector::ZeroVector; Top = TopZ+Round(P); On = true; Set(TEXT("Top"), Top); const double Thick = Deck->K2_GetScalarParameterValue(TEXT("Thick"));
	Cloud->SetLayerBottomAltitude(float((Top-Thick-10)/1000)); Cloud->SetLayerHeight(float((Thick+80)/1000)); Cloud->SetMaterial(Deck); Cloud->SetViewSampleCountScale(16); Cloud->SetTracingMaxDistance(14); Cloud->SetShadowTracingDistance(.4f); Cloud->SetShadowViewSampleCountScale(4); Steps(true);          // short shadows, or the domes cast none Tick(0);
}
void AVRSky::Loose() { On = false; if (!Cloud || !Was) return; Cloud->SetLayerBottomAltitude(WasBottom); Cloud->SetLayerHeight(WasHeight); Cloud->SetMaterial(Was); Cloud->SetViewSampleCountScale(1); Cloud->SetTracingMaxDistance(50); Cloud->SetShadowTracingDistance(15); Cloud->SetShadowViewSampleCountScale(1); Steps(false); }
void AVRSky::Use(const FString& Name) { if (UMaterialInterface* M = LoadObject<UMaterialInterface>(nullptr, *FString::Printf(TEXT("/Game/World/clouds/%s.%s"), *Name, *Name))) Deck = UMaterialInstanceDynamic::Create(M, this); }
void AVRSky::Set(FName N, double V) { if (Deck) Deck->SetScalarParameterValue(N, float(V)); }
void AVRSky::Sun(double Az, double El) { if (Light) Light->SetActorRotation(FRotator(-El, Az+180, 0)); }
void AVRSky::White(double K) { if (Lens) { Lens->Settings.bOverride_WhiteTemp = true; Lens->Settings.WhiteTemp = float(K); } }
void AVRSky::Haze(double D) { if (Fog) Fog->SetFogDensity(float(D)); }
void AVRSky::Expose(double Bias) { if (Lens) { Lens->Settings.bOverride_AutoExposureBias = true; Lens->Settings.AutoExposureBias = float(Bias); } }
void AVRSky::Tick(float Dt)
{
	Super::Tick(Dt); if (!On || !Deck || !Tanker) return; const FVector P = Tanker->Pos, D = Tanker->Velocity().GetSafeNormal();          // Unreal's x is the film's y
	Deck->SetVectorParameterValue(TEXT("Tank"), FLinearColor(float(P.Y), float(P.X), float(P.Z))); Deck->SetVectorParameterValue(TEXT("Dir"), FLinearColor(float(D.Y), float(D.X), 0));
}
