#include "VRRecorder.h"
#include "Async/Async.h"
#include "ColorManagement/ColorSpace.h"
#include "Engine/Engine.h"
#include "Engine/GameViewportClient.h"
#include "HAL/Event.h"
#include "HAL/PlatformProcess.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "RHICommandList.h"
#include "RHIGPUReadback.h"
#include "RenderGraphUtils.h"
#include "RenderingThread.h"
#include "UnrealClient.h"

// The picture is drawn into this target instead of the window. The engine asks the target for its colours, so HDR works without an HDR screen and without touching any setting of the computer
struct FVRTarget : public FRenderTarget
{
	FTextureRHIRef Tex; FIntPoint Size = FIntPoint::ZeroValue; bool Hdr = true;
	virtual const FTextureRHIRef& GetRenderTargetTexture() const override { return Tex; }
	virtual FRDGTextureRef GetRenderTargetTexture(FRDGBuilder& G) const override { return RegisterExternalTexture(G, Tex, TEXT("VRFilm")); }
	virtual FIntPoint GetSizeXY() const override { return Size; }
	virtual float GetDisplayGamma() const override { return 2.2f; }
	virtual EDisplayColorGamut GetDisplayColorGamut() const override { return Hdr ? EDisplayColorGamut::Rec2020_D65 : EDisplayColorGamut::sRGB_D65; }
	virtual EDisplayOutputFormat GetDisplayOutputFormat() const override { return Hdr ? EDisplayOutputFormat::HDR_ACES_1000nit_ST2084 : EDisplayOutputFormat::SDR_sRGB; }
	virtual bool GetSceneHDREnabled() const override { return Hdr; }
	virtual float GetMaximumLuminanceInNits() const override { return Hdr ? FVRRecorder::NITS : 100.f; }
	virtual float GetMaximumFullFrameLuminanceInNits() const override { return Hdr ? FVRRecorder::NITS : 100.f; }
	virtual float GetHDRPaperWhiteInNits() const override { return FVRRecorder::PAPER; }
	virtual const UE::Color::FColorSpace& GetLimitingColorSpace() const override { return Hdr ? UE::Color::FColorSpace::GetP3D65() : UE::Color::FColorSpace::GetSRGB(); }
};

struct FVRFilm
{
	static constexpr int BACKS = 6, STORE = 10;                        // pictures on their way back from the graphics card; pictures waiting for ffmpeg (33 MB each in 4K)
	FVRTarget Target; TUniquePtr<FRHIGPUTextureReadback> Back[BACKS]; int First = 0, Under = 0;          // render thread only
	TArray<TArray<uint8>> Free, Full; FCriticalSection Lock; FEvent* More = nullptr; FEvent* Room = nullptr; bool Done = false; std::atomic<bool> Broken{false}; std::atomic<int> Count{0};
	void* In = nullptr; void* Out = nullptr; FProcHandle Proc; TFuture<void> Writer; bool Ok = false;
	~FVRFilm() { if (More) { FPlatformProcess::ReturnSynchEventToPool(More); FPlatformProcess::ReturnSynchEventToPool(Room); } }

	bool Open(const FString& File, FIntPoint Size, bool bHdr, int Fps)
	{
		FString Exe; if (!FParse::Value(FCommandLine::Get(), TEXT("VRFfmpeg="), Exe)) { UE_LOG(LogTemp, Error, TEXT("VR: no ffmpeg (-VRFfmpeg=)")); return false; }
		// colours: the conversion has to happen in ffmpeg. Handed over as they are, the chip takes the wrong table and colours are up to 10 % off (measured)
		const TCHAR* Marks = bHdr ? TEXT("color_primaries=bt2020:color_trc=smpte2084:colorspace=bt2020nc:range=tv") : TEXT("color_primaries=bt709:color_trc=bt709:colorspace=bt709:range=tv");          // written into the file, or no player knows that it is HDR
		const int Rate = FMath::Max(6000, int((bHdr ? 80000. : 64000.)*Size.X*Size.Y/(3840.*1608)*Fps/60));          /* kbit/s: what YouTube asks for in 4K at 60 pictures (HDR 66 to 85, SDR 53 to 68 Mbit/s), smaller pictures in proportion */
		const FString A = FString::Printf(TEXT("-y -hide_banner -loglevel error -f rawvideo -pix_fmt x2bgr10le -s %dx%d -r %d -i - -vf scale=in_range=pc:out_range=tv:out_color_matrix=%s:flags=accurate_rnd+full_chroma_int,format=p010le,setparams=%s -c:v hevc_nvenc -preset p6 -tune hq -multipass fullres -rc vbr -b:v %dk -maxrate %dk -bufsize %dk -spatial-aq 1 -temporal-aq 1 -rc-lookahead 32 -bf 3 -b_ref_mode middle -profile:v main10 -g %d -tag:v hvc1 \"%s\""), Size.X, Size.Y, Fps, bHdr ? TEXT("bt2020") : TEXT("bt709"), Marks, Rate, Rate*3/2, Rate*2, Fps/2, *File);
		if (!FPlatformProcess::CreatePipe(Out, In, true)) return false; Proc = FPlatformProcess::CreateProc(*Exe, *A, false, true, true, nullptr, 0, nullptr, nullptr, Out); if (!Proc.IsValid()) { UE_LOG(LogTemp, Error, TEXT("VR: ffmpeg does not start")); return false; }
		Target.Size = Size; Target.Hdr = bHdr; More = FPlatformProcess::GetSynchEventFromPool(); Room = FPlatformProcess::GetSynchEventFromPool(); for (int I = 0; I < STORE; I++) Free.AddDefaulted_GetRef().SetNumUninitialized(Size.X*Size.Y*4);
		ENQUEUE_RENDER_COMMAND(VRFilmOpen)([this, Size](FRHICommandListImmediate& R)
		{
			Target.Tex = R.CreateTexture(FRHITextureCreateDesc::Create2D(TEXT("VRFilm"), Size, PF_A2B10G10R10).SetFlags(ETextureCreateFlags::RenderTargetable|ETextureCreateFlags::ShaderResource).SetInitialState(ERHIAccess::SRVMask).SetClearValue(FClearValueBinding::Black));
			for (auto& B : Back) B = MakeUnique<FRHIGPUTextureReadback>(TEXT("VRFilmBack"));
		});
		FlushRenderingCommands();
		Writer = Async(EAsyncExecution::Thread, [this]
		{
			for (;;)
			{
				TArray<uint8> P; { FScopeLock L(&Lock); if (Full.Num()) { P = MoveTemp(Full[0]); Full.RemoveAt(0); } else if (Done) return; } if (!P.Num()) { More->Wait(20); continue; }
				for (int At = 0; At < P.Num() && !Broken;) { int32 N = 0; if (!FPlatformProcess::WritePipe(In, P.GetData()+At, P.Num()-At, &N) || N <= 0) { UE_LOG(LogTemp, Error, TEXT("VR: ffmpeg stopped taking pictures")); Broken = true; } At += N; }
				{ FScopeLock L(&Lock); Free.Add(MoveTemp(P)); } Room->Trigger();
			}
		});
		return Ok = true;
	}
	/** takes the oldest picture back from the graphics card. Render thread */
	void Fetch()
	{
		FRHIGPUTextureReadback& B = *Back[First]; while (!B.IsReady()) FPlatformProcess::SleepNoStats(.0002f); First = (First+1) % BACKS; Under--;
		TArray<uint8> P; while (!P.Num()) { { FScopeLock L(&Lock); if (Free.Num()) P = Free.Pop(EAllowShrinking::No); } if (!P.Num()) Room->Wait(20); }
		int32 Pitch = 0; const uint8* S = static_cast<const uint8*>(B.Lock(Pitch)); const int W = Target.Size.X*4; if (S) { if (Pitch*4 == W) FMemory::Memcpy(P.GetData(), S, int64(W)*Target.Size.Y); else for (int Y = 0; Y < Target.Size.Y; Y++) FMemory::Memcpy(P.GetData()+int64(Y)*W, S+int64(Y)*Pitch*4, W); } B.Unlock();
		{ FScopeLock L(&Lock); Full.Add(MoveTemp(P)); } More->Trigger();
	}
	bool Close()
	{
		if (Ok)
		{
			ENQUEUE_RENDER_COMMAND(VRFilmClose)([this](FRHICommandListImmediate& R) { R.SubmitAndBlockUntilGPUIdle(); while (Under > 0) Fetch(); for (auto& B : Back) B.Reset(); Target.Tex.SafeRelease(); }); FlushRenderingCommands();
			{ FScopeLock L(&Lock); Done = true; } More->Trigger(); Writer.Wait();
		}
		FPlatformProcess::ClosePipe(nullptr, In); In = nullptr; int32 Code = -1; if (Proc.IsValid()) { FPlatformProcess::WaitForProc(Proc); FPlatformProcess::GetProcReturnCode(Proc, &Code); FPlatformProcess::CloseProc(Proc); } FPlatformProcess::ClosePipe(Out, nullptr); return Ok && !Broken && Code == 0;
	}
};

FVRRecorder::FVRRecorder(const FAutoRegister& R) : FSceneViewExtensionBase(R) {}
bool FVRRecorder::Begin(const FString& File, FIntPoint Size, bool bHdr, int Fps)
{
	if (Film) End(); TSharedPtr<FVRFilm, ESPMode::ThreadSafe> F = MakeShared<FVRFilm, ESPMode::ThreadSafe>(); if (!F->Open(File, Size, bHdr, Fps)) { F->Close(); return false; }
	Film = F; UE_LOG(LogTemp, Display, TEXT("VR: filming %s, %d x %d, %s"), *File, Size.X, Size.Y, bHdr ? TEXT("HDR10") : TEXT("SDR")); return true;
}
int FVRRecorder::End()
{
	if (!Film) return 0; FlushRenderingCommands(); const TSharedPtr<FVRFilm, ESPMode::ThreadSafe> F = Film; const bool Ok = F->Close(); const int N = F->Count; Film.Reset(); UE_LOG(LogTemp, Display, TEXT("VR: film finished, %d pictures%s"), N, Ok ? TEXT("") : TEXT(", WITH MISTAKES")); return Ok ? N : -1;
}
void FVRRecorder::SetupViewFamily(FSceneViewFamily& F)
{
	const FViewport* V = GEngine && GEngine->GameViewport ? GEngine->GameViewport->Viewport : nullptr; if (!Film || F.RenderTarget != V) return;
	if (V->GetSizeXY() != Film->Target.Size) { UE_LOG(LogTemp, Error, TEXT("VR: the window is %d x %d, not the size of the film"), V->GetSizeXY().X, V->GetSizeXY().Y); return; }
	F.RenderTarget = &Film->Target; Film->Count++;
}
void FVRRecorder::PostRenderViewFamily_RenderThread(FRDGBuilder& G, FSceneViewFamily& F)
{
	FVRFilm* M = Film.Get(); if (!M || F.RenderTarget != &M->Target) return; if (M->Under == FVRFilm::BACKS) M->Fetch();
	AddEnqueueCopyPass(G, M->Back[(M->First+M->Under) % FVRFilm::BACKS].Get(), RegisterExternalTexture(G, M->Target.Tex, TEXT("VRFilm"))); M->Under++;
}
