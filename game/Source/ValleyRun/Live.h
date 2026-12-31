// What is lit up in the cockpit, drawn for every frame from the flight. The same symbols, sizes and places as vehicles/f16c/cockpit/live.py, where they are explained
#pragma once
#include "CoreMinimal.h"
#include "Engine/Font.h"
#include "Live.generated.h"
class UTextureRenderTarget2D; class UTexture2D; class UCanvas;

struct FLiveState
{
	FMatrix44d M;                                                  // rows: where right, nose and up of the jet point, in film coordinates
	FVector V, Target; double Kt = 0, Mach = 0, Msl = 0, Agl = 0, G = 1, GMax = 1, Alpha = 0, Vz = 0, T = 0, Dist = 0, Brg = 0, Hdg = 0, Cas = 0, X = 0, Y = 0, Fuel = 0, Flow = 0, Clock = 0; bool Gear = false; int Fuelling = 0; double Bank = 0, Pitch = 0;
	int Point = 1; FVector2D PointAt = FVector2D::ZeroVector; FString PointName;
};

UCLASS()
class ULive : public UObject
{
	GENERATED_BODY()
public:
	void Setup(UObject* World);
	void Draw(UObject* World, const FLiveState& S, float Dt);
	UPROPERTY() TObjectPtr<UTextureRenderTarget2D> Hud;            // the symbols, angles as seen from the pilot's eye
	UPROPERTY() TObjectPtr<UTextureRenderTarget2D> Panel;          // both displays, data display, tapes, compass and counters on one sheet
	UPROPERTY() TObjectPtr<UTexture2D> Map;
	UPROPERTY() TObjectPtr<UTexture2D> Stores;
	UPROPERTY() TArray<TObjectPtr<UFont>> Fonts;                   // B612 Mono, B612 Mono Bold, Barlow Condensed
	TArray<FVector2D> Route; FVector4d MapBox = FVector4d(-5200, 9500, 5200, -10500);          // west, north, east, south of the map picture, m
	static constexpr double LX = 640, LY = 1440, LW = 200, LH = 175;          // the three refuelling lights on the sheet: left, top, size, one beside the other. Fuelling: 1 ready (blue), 2 hooked up (green), 3 let go (amber)
	static constexpr double HA = .38, HC = -.055;                  // width of the field in radians, height of its middle
private:
	void DrawHud(UCanvas* C, const FLiveState& S); void DrawPanel(UCanvas* C, const FLiveState& S);
	FLiveState Held; double Wait = 0, PanelWait = 0;
};
