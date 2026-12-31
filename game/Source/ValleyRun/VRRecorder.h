// Films what the player sees, picture by picture, straight into the video chip of the graphics card: 10 bits, HDR10 or SDR, never a lost picture (the game waits if the encoder is behind). Needs ffmpeg; game/game.py hands over where it is (-VRFfmpeg=)
#pragma once
#include "CoreMinimal.h"
#include "SceneViewExtension.h"

struct FVRFilm;                                                        // everything that belongs to one running recording
class FVRRecorder : public FSceneViewExtensionBase
{
public:
	FVRRecorder(const FAutoRegister& R);
	bool Begin(const FString& File, FIntPoint Size, bool bHdr, int Fps);
	int End();                                                         // finishes the file -> number of pictures, -1 if ffmpeg reported a mistake
	bool Running() const { return Film.IsValid(); }
	bool Paused = false;                                               // the film waits: a cut in time
	static constexpr float NITS = 1000, PAPER = 203;                   // HDR: brightest place, and how bright white paper is (ITU-R BT.2408)
	virtual void SetupViewFamily(FSceneViewFamily& F) override;
	virtual void PostRenderViewFamily_RenderThread(FRDGBuilder& G, FSceneViewFamily& F) override;
	virtual bool IsActiveThisFrame_Internal(const FSceneViewExtensionContext& C) const override { return Film.IsValid() && !Paused; }
private:
	TSharedPtr<FVRFilm, ESPMode::ThreadSafe> Film;
};
