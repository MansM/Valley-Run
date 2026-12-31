#include "Live.h"
#include "JetLib.h"
#include "CanvasItem.h"
#include "Engine/Canvas.h"
#include "Engine/Texture2D.h"
#include "Engine/TextureRenderTarget2D.h"
#include "Kismet/KismetRenderingLibrary.h"
#include "Misc/Paths.h"
#include "Fonts/CompositeFont.h"

using V2 = FVector2D; static double Rad(double D) { return FMath::DegreesToRadians(D); }
static const FLinearColor White(1, 1, 1), Black(0, 0, 0);

// ---------------------------------------------------------------- lines and shapes, collected into triangles, drawn in order
struct FPen
{
	TArray<FCanvasUVTri> T; double W, K, Lw; V2 Mid; double Hc; FLinearColor Ink = White;
	FPen(double InW, double Field, double InHc, double Width) : W(InW), K(InW/Field), Lw(Width*InW/Field), Mid(InW/2, InW/2), Hc(InHc) {}
	V2 Q(const V2& P) const { return V2(Mid.X+P.X*K, Mid.Y-(P.Y-Hc)*K); }
	void Tri(const V2& A, const V2& B, const V2& C, const FLinearColor& Col) { FCanvasUVTri& X = T.AddDefaulted_GetRef(); X.V0_Pos = A; X.V1_Pos = B; X.V2_Pos = C; X.V0_Color = X.V1_Color = X.V2_Color = Col; }
	void Disc(const V2& C, double R, const FLinearColor& Col, int N = 8) { for (int I = 0; I < N; I++) { const double A = 2*PI*I/N, B = 2*PI*(I+1)/N; Tri(C, C+V2(FMath::Cos(A), FMath::Sin(A))*R, C+V2(FMath::Cos(B), FMath::Sin(B))*R, Col); } }
	void Seg(const V2& A, const V2& B, double Wide, const FLinearColor& Col) { V2 D = B-A; const double L = D.Size(); if (L < 1e-6) return; D /= L; const V2 N(-D.Y*Wide/2, D.X*Wide/2); Tri(A+N, B+N, B-N, Col); Tri(A+N, B-N, A-N, Col); }
	void Line(const TArray<V2>& P, double Thick = 1.) { const double R = Lw*Thick; for (int I = 0; I < P.Num(); I++) { Disc(Q(P[I]), R/2, Ink); if (I) Seg(Q(P[I-1]), Q(P[I]), R, Ink); } }
	void Fill(const TArray<V2>& P, const FLinearColor& Col) { for (int I = 2; I < P.Num(); I++) Tri(Q(P[0]), Q(P[I-1]), Q(P[I]), Col); }
	void Box(double X0, double X1, double Z0, double Z1, const FLinearColor& Col) { Fill({V2(X0, Z0), V2(X1, Z0), V2(X1, Z1), V2(X0, Z1)}, Col); }
	void Ring(const V2& C, double R, int N = 40) { TArray<V2> P; for (int I = 0; I <= N; I++) P.Add(C+V2(FMath::Cos(2*PI*I/N), FMath::Sin(2*PI*I/N))*R); Line(P); }
	void Flush(UCanvas* C) { if (!T.Num()) return; FCanvasTriangleItem Item(T, GWhiteTexture); Item.BlendMode = SE_BLEND_Opaque; C->DrawItem(Item); T.Reset(); }
};
// one-line letters on a grid 4 wide and 6 high, as in live.py
static const TCHAR* Letter(TCHAR C)
{
	switch (C) {
	case '0': return TEXT("10 30 41 45 36 16 05 01 10"); case '1': return TEXT("15 26 20,10 30"); case '2': return TEXT("05 16 36 45 44 00 40"); case '3': return TEXT("05 16 36 45 44 33 13,33 42 41 30 10 01"); case '4': return TEXT("30 36 02 42");
	case '5': return TEXT("46 06 03 33 42 41 30 10 01"); case '6': return TEXT("36 26 03 01 10 30 41 42 33 03"); case '7': return TEXT("06 46 45 10"); case '8': return TEXT("13 04 05 16 36 45 44 33 13 02 01 10 30 41 42 33"); case '9': return TEXT("10 20 43 45 36 16 05 04 13 43");
	case 'A': return TEXT("00 04 26 44 40,02 42"); case 'B': return TEXT("03 33 42 41 30 00 06 36 45 44 33"); case 'C': return TEXT("45 36 16 05 01 10 30 41"); case 'D': return TEXT("00 06 26 44 42 20 00"); case 'E': return TEXT("46 06 00 40,03 33"); case 'F': return TEXT("46 06 00,03 33"); case 'G': return TEXT("45 36 16 05 01 10 30 41 43 23");
	case 'I': return TEXT("16 36,26 20,10 30"); case 'L': return TEXT("06 00 40"); case 'M': return TEXT("00 06 23 46 40"); case 'N': return TEXT("00 06 40 46"); case 'P': return TEXT("00 06 36 45 44 33 03"); case 'R': return TEXT("00 06 36 45 44 33 03,23 40"); case 'S': return TEXT("45 36 16 05 04 13 33 42 41 30 10 01");
	case 'T': return TEXT("06 46,26 20"); case 'U': return TEXT("06 01 10 30 41 46"); case 'V': return TEXT("06 20 46"); case 'W': return TEXT("06 10 23 30 46"); case 'X': return TEXT("00 46,06 40"); case '-': return TEXT("03 43"); case '>': return TEXT("15 33 11"); case '.': return TEXT("00 00"); case ':': return TEXT("01 01,04 04"); }
	return TEXT("");
}
static const double CW = .0044, CH = .0070, CA = .0061, CN = .0023;
static bool Narrow(TCHAR C) { return C == '.' || C == ',' || C == ':'; }
static void Text(FPen& P, const V2& At, const FString& S, double An = 0, V2 U = V2(1, 0))
{
	double Wide = -(CA-CW); for (TCHAR C : S) Wide += Narrow(C) ? CN : CA;
	const V2 N(-U.Y, U.X); V2 O = At-U*Wide*An;
	for (TCHAR C : S)
	{
		if (C == ',') P.Line({O+U*(.5*CW/4)+N*(.6*CH/6-CH/2), O+U*(.4*CW/4)+N*(-.4*CH/6-CH/2), O+U*(-.4*CW/4)+N*(-1.5*CH/6-CH/2)});
		else
		{
			TArray<V2> L; for (const TCHAR* Q = Letter(C); ; Q++)
			{
				if (*Q == ',' || *Q == 0) { if (L.Num()) P.Line(L); L.Reset(); if (*Q == 0) break; }
				else if (*Q != ' ') { L.Add(O+U*((*Q-'0')*CW/4)+N*((Q[1]-'0')*CH/6-CH/2)); Q++; }
			}
		}
		O += U*(Narrow(C) ? CN : CA);
	}
}
static FString Thousands(int64 V) { return V >= 1000 ? FString::Printf(TEXT("%lld,%03lld"), V/1000, V%1000) : FString::Printf(TEXT("%lld"), V); }
static double Wrap(double A) { A = FMath::Fmod(A, 360.); return A < 0 ? A+360 : A; }

// ---------------------------------------------------------------- head-up display. Milliradians; E0 is the pointer line of the scales, SX how far they stand out
static const double E0 = -.105, SX = .110;
void ULive::DrawHud(UCanvas* C, const FLiveState& S)
{
	FPen P(Hud->SizeX, HA, HC, .0011); const FLiveState& H = Held;
	const FVector Rt3(S.M.M[0][0], S.M.M[0][1], S.M.M[0][2]), Ns(S.M.M[1][0], S.M.M[1][1], S.M.M[1][2]), Up3(S.M.M[2][0], S.M.M[2][1], S.M.M[2][2]);
	auto In = [&](const FVector& W) { return FVector(W|Rt3, W|Ns, W|Up3); };
	auto See = [&](const FVector& W, V2& Out) { const FVector Q = In(W); if (Q.Y <= .2) return false; Out = V2(Q.X/Q.Y, Q.Z/Q.Y); return true; };
	const FVector V = S.V.GetSafeNormal(1e-9, Ns); FVector F(V.X, V.Y, 0); if (!F.Normalize(1e-6)) F = FVector(Ns.X, Ns.Y, 0).GetSafeNormal(); const FVector Side(F.Y, -F.X, 0);
	auto At = [&](double El, V2& Out) { return See(F*FMath::Cos(El)+FVector(0, 0, FMath::Sin(El)), Out); };
	V2 Up(Rt3.Z, Up3.Z); if (!Up.Normalize()) Up = V2(0, 1); const V2 Rt(Up.Y, -Up.X);
	const double L = -SX, R = SX; const int Spd = FMath::RoundToInt32(H.Cas); const int64 Alt = FMath::RoundToInt64(H.Msl/10)*10; const V2 Hd(0, E0-.0613);
	const TArray<V2> Sb = {V2(L-.0069, E0), V2(L-.0110, E0-.0050), V2(L-.0350, E0-.0050), V2(L-.0350, E0+.0050), V2(L-.0110, E0+.0050), V2(L-.0069, E0)}, Ab = {V2(R+.0062, E0), V2(R+.0108, E0-.0050), V2(R+.0440, E0-.0050), V2(R+.0440, E0+.0050), V2(R+.0108, E0+.0050), V2(R+.0062, E0)};
	auto Rect = [](double X0, double X1, double Z, double Hh = .0100) { return TArray<V2>{V2(X0, Z-Hh/2), V2(X1, Z-Hh/2), V2(X1, Z+Hh/2), V2(X0, Z+Hh/2), V2(X0, Z-Hh/2)}; }; const TArray<V2> Hb = Rect(-.0108, .0108, Hd.Y);
	const int64 Agl = FMath::Max<int64>(0, FMath::RoundToInt64(H.Agl/10)*10); const double Nm = H.Dist/1852, C1 = R-.0235, Sec = H.Kt > 20 ? FMath::Min(5999., H.Dist/(H.Kt*.514444)) : 5999;
	struct FT { V2 P; FString S; double A; }; TArray<FT> Tx = {{V2(L+.0070, E0+.0490), FString::Printf(TEXT("%.1f"), H.G), 0}, {V2(L+.0225, E0-.0581), FString::Printf(TEXT("%.2f"), H.Mach), 1}, {V2(L-.0124, E0-.0684), FString::Printf(TEXT("%.1f"), H.GMax), 0}, {V2(L-.0124, E0-.0787), TEXT("NAV"), 0},
		{V2(C1, E0-.0570), TEXT("R"), 0}, {V2(R+.0122, E0-.0570), Thousands(Agl), 1}, {V2(C1, E0-.0802), FString::Printf(TEXT("B%05.1f"), FMath::Min(Nm, 999.)), 0}, {V2(C1, E0-.0904), FString::Printf(TEXT("%03d:%02d"), int(Sec)/60, int(Sec)%60), 0}, {V2(C1, E0-.1005), FString::Printf(TEXT("%03d>%02d"), FMath::Min(999, FMath::RoundToInt32(Nm)), S.Point), 0}};
	if (S.Gear || Agl >= 150 || int(S.T*4) % 2 == 0) { Tx.Add({V2(C1, E0-.0702), TEXT("AL"), 0}); Tx.Add({V2(R+.0154, E0-.0702), TEXT("150"), 1}); }
	const double Zone[4][4] = {{L+.0045, L+.0235, E0-.0540, E0-.0635}, {L-.0150, L+.0060, E0-.0635, E0-.0835}, {L+.0045, L+.0225, E0+.0540, E0+.0440}, {R-.0260, R+.0175, E0-.0510, E0-.1050}};
	auto Hid = [&](const V2& Q, double M = 0) { for (const auto& Z : Zone) if (Z[0]-M < Q.X && Q.X < Z[1]+M && Z[3]-M < Q.Y && Q.Y < Z[2]+M) return true; return false; };
	for (int A = -85; A < 90; A += 5)                               // climb bars
	{
		V2 M; if (!A || !At(Rad(A), M) || VR::Hypot(M.X, M.Y-E0) > .30) continue;
		const V2 Hz = Up*(A > 0 ? -1 : 1); const double Dr = A < 0 ? Rad(A)/2 : 0;
		for (int Q = -1; Q <= 1; Q += 2)
		{
			const V2 I = M+Rt*Q*.0148, W = Rt*Q*FMath::Cos(Dr)+Up*FMath::Sin(Dr), E = I+W*.0250, T = E+Rt*Q*.0018+Hz*.0052; int N = 0; for (int J = 0; J < 11; J++) N += Hid(I+W*J*.0025); if (Hid(T, .0045) || N > 4) continue;
			P.Line({I+Hz*.0048, I}); if (A > 0) P.Line({I, E}); else for (int J = 0; J < 4; J++) P.Line({I+W*J*.00692, I+W*(J*.00692+.0042)});
			Text(P, T, FString::FromInt(FMath::Abs(A)), .5, Rt);
		}
	}
	for (const auto& Z : Zone) P.Box(Z[0], Z[1], Z[3], Z[2], Black);
	const FVector N3 = In(FVector(0, 0, 1)); const V2 O0(0, E0-.0200); const double Far = -(N3.X*O0.X+N3.Y+N3.Z*O0.Y)/FMath::Max(1e-6, VR::Hypot(N3.X, N3.Z)); V2 Hz;       // horizon
	if (FMath::Abs(Far) < FMath::Tan(Rad(12.5)) && At(0, Hz)) for (int Q = -1; Q <= 1; Q += 2) P.Line({Hz+Rt*Q*.0148, Hz+Rt*Q*.40});
	else { const V2 M = O0+Up*(Far < 0 ? -.140 : .140); const double X = Far > 0 ? .0100 : .0015; for (int J = -9; J < 10; J++) P.Line({M+Rt*(J*.0290-X), M+Rt*(J*.0290+X)}); }
	auto Keep = [](const V2& Q, bool& Off) { const V2 O(0, -.060); const V2 W = Q-O; const double Ln = W.Size(); Off = Ln > .150; return Off ? O+W/Ln*.150 : Q; };
	auto Cross = [&](const V2& Q, double Z = .0046) { for (int J = -1; J <= 1; J += 2) P.Line({Q-V2(Z, Z*J), Q+V2(Z, Z*J)}); };
	const double Ln = VR::Hypot(S.Target.X, S.Target.Z)+1e-9, Xt = FMath::Tan(FMath::Min(FMath::Atan2(Ln, S.Target.Y), 1.4)); bool Off; const V2 Dm = Keep(V2(S.Target.X, S.Target.Z)/Ln*Xt, Off);
	auto Diamond = [&](double Z = .0050) { P.Line({Dm+V2(-Z, 0), Dm+V2(0, Z), Dm+V2(Z, 0), Dm+V2(0, -Z), Dm+V2(-Z, 0)}); if (Off) Cross(Dm, .0042); }; if (Off) Diamond();
	P.Fill(Sb, Black); P.Fill(Ab, Black); P.Fill(Hb, Black);
	for (const V2& A : {V2(1, 0), V2(-1, 0), V2(0, 1), V2(0, -1)}) P.Line({A*.0021, A*.0067});            // gun cross
	for (int Q = -1; Q <= 1; Q += 2)                                // speed and height scales
	{
		const double X = Q < 0 ? L : R, Val = Q < 0 ? H.Cas : S.Msl; const int Tick = Q < 0 ? 10 : 100;
		for (int U = FMath::Max(0, FMath::CeilToInt((Val-8*Tick)/Tick)*Tick); U <= int(Val+8*Tick); U += Tick)
		{
			const double Z = E0+(U-Val)/Tick*.0050; const bool B = U % (5*Tick) == 0; P.Line({V2(X, Z), V2(X+Q*(B ? .0055 : .0041), Z)});
			if (B && FMath::Abs(Z-E0) > .0110) Text(P, V2(X+Q*.0072, Z), Q < 0 ? FString::Printf(TEXT("%02d"), U/10) : FString::Printf(TEXT("%02d,%d"), U/1000, U%1000/100), (1-Q)/2.);
		}
		P.Line({V2(X-Q*.0020, E0), V2(X-Q*.0120, E0)});
	}
	P.Line(Sb); Text(P, V2(L-.0118, E0), FString::FromInt(Spd), 1); Text(P, V2(L+.0070, E0+.0056), TEXT("C"), .5); P.Line(Ab); Text(P, V2(R+.0402, E0), Thousands(Alt), 1); P.Line(Rect(R-.0176, R+.0147, E0-.0570)); for (const FT& T : Tx) Text(P, T.P, T.S, T.A);
	const double Hg = S.Hdg; P.Line({V2(0, E0-.0378), V2(0, E0-.0464)}); P.Line(Hb); Text(P, Hd, FString::Printf(TEXT("%03d"), FMath::RoundToInt32(H.Hdg) % 360), .5);          // heading
	for (int U = FMath::CeilToInt((Hg-11.5)/5)*5; U <= FMath::FloorToInt(Hg+11.5); U += 5) { const double X = (U-Hg)*.0040; const bool B = U % 10 == 0; P.Line({V2(X, E0-.0483), V2(X, E0-(B ? .0529 : .0511))}); if (B && FMath::Abs(X) > .0168) Text(P, V2(X, E0-.0594), FString::Printf(TEXT("%02d"), int(Wrap(U))/10), .5); }
	const V2 Bo(0, E0-.0475); auto Ray = [](double A) { return V2(FMath::Sin(Rad(A)), -FMath::Cos(Rad(A))); };                      // bank
	for (int A : {-45, -30, -20, -10, 0, 10, 20, 30, 45}) P.Line({Bo+Ray(A)*.0660, Bo+Ray(A)*(FMath::Abs(A) == 10 || FMath::Abs(A) == 20 ? .0700 : .0725)});
	{ const double A = FMath::Clamp(S.Bank, -47.6, 47.6); const V2 Y = Ray(A), X = V2(-Y.Y, Y.X)*(A >= 0 ? 1 : -1), T = Bo+Y*.0733, C0 = T+Y*.0066-X*.0040, C1b = T+Y*.0066+X*.0040; TArray<V2> Pt = {T, C0, C1b}; if (FMath::Abs(S.Bank) <= 45) Pt.Add(T); P.Line(Pt); }
	const FVector A3 = In(V); const V2 Tr = V2(A3.X, A3.Z)/FMath::Max(A3.Y, .05); bool Lost; const V2 M = Keep(Tr, Lost);           // where the jet is really going
	P.Ring(M, .0050); P.Line({M+V2(.0050, 0), M+V2(.0150, 0)}); P.Line({M-V2(.0050, 0), M-V2(.0150, 0)}); P.Line({M+V2(0, .0050), M+V2(0, .0100)}); if (VR::Hypot(Tr.X, Tr.Y-E0) > FMath::Tan(Rad(12.5))) Cross(M);
	{ const double E = Wrap(S.Brg-FMath::RadiansToDegrees(FMath::Atan2(V.X, V.Y))+180)-180; double X = FMath::Abs(Rad(E)); X = X < .024 ? X : .024+.010*(1-FMath::Exp((.024-X)/.03)); const V2 T = M+Rt*(E < 0 ? -X : X), Y = Up*FMath::Cos(Rad(E))+Rt*FMath::Sin(Rad(E)); P.Ring(T, .0030, 24); P.Line({T+Y*.0030, T+Y*.0150}); }
	if (S.Gear)                                                     // landing: a bracket left of the marker, its top at 11 and its bottom at 15 degrees of angle of attack; the marker belongs in the middle (13)
	{ const double Mr = .0055, Y = (S.Alpha-13)*Mr, X = M.X-.0215; P.Line({V2(X+.0040, M.Y+Y+2*Mr), V2(X, M.Y+Y+2*Mr), V2(X, M.Y+Y-2*Mr), V2(X+.0040, M.Y+Y-2*Mr)}); P.Line({V2(X, M.Y+Y), V2(X+.0025, M.Y+Y)}); }
	if (!Off) Diamond();
	P.Flush(C);
}

// ---------------------------------------------------------------- the sheet with the displays (PLAN in live.py)
static const double SIZE = 2048;
void ULive::DrawPanel(UCanvas* C, const FLiveState& S)
{
	const FLinearColor Cy(FColor(70, 214, 240)), Wh(FColor(236, 240, 236)), Am(FColor(255, 186, 50)), Dw(FColor(226, 230, 222)), Tg(FColor(196, 255, 70)), Rg(FColor(190, 235, 235)); const FLiveState& G = Held;
	auto Tri = [&](FPen& P) { P.Flush(C); };
	FPen P(SIZE, SIZE, 0, 1); auto At = [](double X, double Y) { return V2(X, Y); };
	auto Box = [&](double X0, double Y0, double X1, double Y1, const FLinearColor& Col) { P.Tri(V2(X0, Y0), V2(X1, Y0), V2(X1, Y1), Col); P.Tri(V2(X0, Y0), V2(X1, Y1), V2(X0, Y1), Col); };
	auto Write = [&](double X, double Y, const FString& T, const FLinearColor& Col, int Font, double Px, double An = .5, bool Mid = true)
	{
		if (!Fonts.IsValidIndex(Font)) return; FSlateFontInfo Info(Fonts[Font], FMath::Max(4, FMath::RoundToInt32(Px*.75)));          // points at 96 dpi
		FCanvasTextItem I(V2(X, Y), FText::FromString(T), Info, Col); I.BlendMode = SE_BLEND_Translucent; float W = 0, H = 0; C->TextSize(Fonts[Font], T, W, H); I.bCentreX = false; I.bCentreY = false;
		const FVector2D Sz = I.DrawnSize; (void)Sz; const double Wide = Font == 2 ? T.Len()*Px*.42 : T.Len()*Px*.603; I.Position = V2(X-Wide*An, Mid ? Y-Px*.60 : Y-Px*.12); C->DrawItem(I);
	};
	Box(0, 0, SIZE, SIZE, FLinearColor(.0009f, .0009f, .0009f)); Tri(P);
	// left display: the map, the way he flies is up
	const double W = 900, Px = 7200/W, Psi = Rad(S.Hdg), Cs = FMath::Cos(Psi), Sn = FMath::Sin(Psi);
	if (Map)
	{
		auto Uv = [&](double U, double V) { const double A = (U-W/2)*Px, B = (W/2-V)*Px+1500, E = A*Cs+B*Sn+S.X, N = -A*Sn+B*Cs+S.Y; return V2((E-MapBox.X)/(MapBox.Z-MapBox.X), (N-MapBox.Y)/(MapBox.W-MapBox.Y)); };
		const V2 Pt[4] = {V2(0, 0), V2(W, 0), V2(W, W), V2(0, W)}; TArray<FCanvasUVTri> T; for (int I = 0; I < 2; I++) { FCanvasUVTri& X = T.AddDefaulted_GetRef(); const int Q[3] = {0, I+1, I+2}; X.V0_Pos = Pt[Q[0]]; X.V1_Pos = Pt[Q[1]]; X.V2_Pos = Pt[Q[2]]; X.V0_UV = Uv(Pt[Q[0]].X, Pt[Q[0]].Y); X.V1_UV = Uv(Pt[Q[1]].X, Pt[Q[1]].Y); X.V2_UV = Uv(Pt[Q[2]].X, Pt[Q[2]].Y); X.V0_Color = X.V1_Color = X.V2_Color = White; }
		if (Map->GetResource()) { FCanvasTriangleItem I(T, Map->GetResource()); I.BlendMode = SE_BLEND_Opaque; C->DrawItem(I); }
	}
	auto Scr = [&](const V2& Q) { const double A = Q.X-S.X, B = Q.Y-S.Y; return V2(W/2+(A*Cs-B*Sn)/Px, W/2-((A*Sn+B*Cs)-1500)/Px); };
	auto Inside = [&](const V2& Q, double M = 0) { return Q.X > -M && Q.X < W+M && Q.Y > -M && Q.Y < W+M; }; const V2 Me(W/2, W/2+1500/Px);
	auto Ln = [&](V2 A, V2 B, double Wd, const FLinearColor& Col) { if (Inside(A, 0) && Inside(B, 0)) P.Seg(A, B, Wd, Col); };
	for (double R : {1500., 3000.}) for (int I = 0; I < 72; I++) { const double A = 2*PI*I/72, B = 2*PI*(I+1)/72; Ln(Me+V2(FMath::Cos(A), FMath::Sin(A))*R/Px, Me+V2(FMath::Cos(B), FMath::Sin(B))*R/Px, 3, Rg); }
	for (int I = 1; I < Route.Num(); I++) { const V2 A = Scr(Route[I-1]), B = Scr(Route[I]); Ln(A, B, 9, Black); } for (int I = 1; I < Route.Num(); I++) { const V2 A = Scr(Route[I-1]), B = Scr(Route[I]); Ln(A, B, 4, Wh); }
	const V2 Pn = Scr(S.PointAt); if (Inside(Pn, -14)) { Box(Pn.X-11, Pn.Y-11, Pn.X+11, Pn.Y+11, Am); Box(Pn.X-7, Pn.Y-7, Pn.X+7, Pn.Y+7, Black); }
	for (int Q = -1; Q <= 1; Q += 2) Ln(Me, V2(Me.X+Q*W*.33, Me.Y-W*.38), 3, Cy);
	P.Seg(Me+V2(0, -32), Me+V2(0, 28), 6, Cy); P.Seg(Me+V2(-28, -4), Me+V2(28, -4), 6, Cy); P.Seg(Me+V2(-13, 24), Me+V2(13, 24), 5, Cy);
	const FLinearColor Dk(FColor(4, 8, 9)); Box(0, 0, W, 34, Dk); Box(0, W-34, W, W, Dk); Box(0, 122, 56, 186, Dk); Box(W-66, 282, W, 466, Dk); Box(30, 700, 126, 770, Dk); Box(W, 0, W+2, W, Black);
	if (!Stores) Box(900, 0, 1800, 900, Dk);
	Box(0, W, SIZE, SIZE, FLinearColor(.0009f, .0009f, .0009f)); Tri(P);
	const double Sc = W/1024; const TCHAR* Top[5] = {TEXT("DEP"), TEXT("DCPL"), TEXT("NORM"), TEXT("MAP"), TEXT("CNTL")}; const TCHAR* Bot[5] = {TEXT("SWAP"), TEXT("HSD"), TEXT("SMS"), TEXT("TGP"), TEXT("DCLT")}; const double F30 = 30*Sc;
	Box((172+170)*Sc-34, 970*Sc, (172+170)*Sc+34, 1010*Sc, Wh); Tri(P);
	for (int I = 0; I < 5; I++) { Write((172+I*170)*Sc, 34*Sc, Top[I], Wh, 1, F30); Write((172+I*170)*Sc, 990*Sc, Bot[I], I == 1 ? Black : Wh, 1, F30); } Write(14*Sc, 172*Sc, TEXT("5"), Wh, 1, F30, 0); Write(1010*Sc, 342*Sc, TEXT("FZ"), Wh, 1, F30, 1); Write(1010*Sc, 512*Sc, TEXT("STP"), Wh, 1, F30, 1); Write(1010*Sc, 682*Sc, FString::FromInt(S.Point), Wh, 1, F30, 1);
	if (Inside(Pn, -40)) Write(Pn.X+28, Pn.Y, FString::FromInt(S.Point), Wh, 1, 26); Write(78, 748, FString::Printf(TEXT("%03d"), FMath::RoundToInt32(G.Hdg) % 360), Cy, 1, 28); Write(78, 720, FString::Printf(TEXT("%.0f"), G.Kt), Cy, 1, 28);
	// right display: stores page with live Mach and g
	if (Stores && Stores->GetResource()) { FCanvasTileItem I(V2(900, 0), Stores->GetResource(), V2(W, W), FLinearColor::White); I.BlendMode = SE_BLEND_Opaque; C->DrawItem(I); }
	Box(900+385, 425, 900+515, 490, FLinearColor(FColor(3, 7, 9))); Tri(P); Write(1350, 444, TEXT("M ")+FString::Printf(TEXT("%.2f"), G.Mach).RightChop(G.Mach < 1 ? 1 : 0), Cy, 1, 24); Write(1350, 473, FString::Printf(TEXT("%.1f G"), G.G), Cy, 1, 24);
	// data display
	const int Clk = int(S.Clock) % 86400; const double Row = 71; const FString D[4] = {FString::Printf(TEXT(" UHF  292.30  STPT * %d "), S.Point), FString::Printf(TEXT(" VHF    10    %02d:%02d:%02d "), Clk/3600, Clk/60 % 60, Clk % 60), TEXT(" M1 3 C  6400  MAN T 75X"), FString::Printf(TEXT("  B%03d %05.1f  GS %.0f  "), FMath::RoundToInt32(Wrap(S.Brg)) % 360, FMath::Min(999., G.Dist/1852), G.Kt)};
	for (int I = 0; I < 4; I++) Write(24, 904+58+I*90, D[I].Replace(TEXT("*"), TEXT(" ")), Tg, 1, Row, 0); { const double Q = 24+20.5*Row*.603, Y = 904; P.Tri(V2(Q, Y+26), V2(Q-15, Y+54), V2(Q+15, Y+54), Tg); P.Tri(V2(Q, Y+90), V2(Q-15, Y+62), V2(Q+15, Y+62), Tg); Tri(P); }
	// counters
	auto Win = [&](double X, double Y, double A, double B, double Hm, const FString& T, double Sz) { Write(X+A/2, Y+B/2, T, Dw, 1, Sz*B/Hm*1.36); };
	Win(0, 1296, 344, 114, 11.4, FString::Printf(TEXT("%05d"), FMath::RoundToInt32(S.Flow/100)*100), 7.2); Win(562, 1296, 170, 70, 7, FString::Printf(TEXT("%.2f"), G.Mach), 4.); Win(736, 1296, 176, 68, 6.8, FString::Printf(TEXT("%05.1f"), FMath::Min(999., G.Dist/1852)), 3.9); Win(916, 1296, 176, 68, 6.8, FString::Printf(TEXT("%03d"), FMath::RoundToInt32(Wrap(S.Brg)) % 360), 4.4); Win(1096, 1296, 250, 77, 7.7, FString::Printf(TEXT("%05d"), FMath::RoundToInt32(S.Fuel/100)*100), 5.4);
	{ const double X = 348, Y = 1296, B = 90, M = FMath::Max(0., S.Msl); for (int J = 0; J < 2; J++) { const int U = J ? int(M/1000) % 10 : int(M/10000); const double Xx = X+32+J*48; if (!J && !U) { for (int Z = 8; Z < 88; Z += 16) P.Seg(V2(Xx-20, Y+FMath::Min(86., 6.+Z)), V2(Xx+18, Y+FMath::Max(4., 6.+Z-22)), 5, Dw); } else Write(Xx, Y+B/2, FString::FromInt(U), Dw, 1, 72); }
		const double U = FMath::Fmod(M, 1000.)/20; const int B0 = int(U); for (int J = -1; J < 3; J++) { const double Yy = Y+B/2-(J-(U-B0))*42; if (Yy > Y+12 && Yy < Y+B-12) Write(X+154, Yy, FString::Printf(TEXT("%03d"), ((B0+J)%50+50)%50*20), Dw, 1, 44); } Tri(P); }
	// refuelling lights beside the HUD: off they are only a shade lighter than their glass
	for (int I = 0; I < 3; I++) { const double X = LX+I*(LW+20); const bool Lit = S.Fuelling == I+1; const FColor K[3] = {FColor(70, 150, 255), FColor(60, 230, 110), FColor(255, 160, 40)}; FLinearColor Q(K[I]); if (!Lit) Q = Q*.05f; Q.A = 1; Box(X, LY, X+LW, LY+LH, Lit ? FLinearColor(Q.R*.10f, Q.G*.10f, Q.B*.10f) : FLinearColor(.001f, .001f, .001f)); Tri(P); if (I == 1) { Write(X+LW/2, LY+LH*.30, TEXT("AR"), Q, 2, 76); Write(X+LW/2, LY+LH*.72, TEXT("NWS"), Q, 2, 76); } else Write(X+LW/2, LY+LH/2, I ? TEXT("DISC") : TEXT("RDY"), Q, 2, 88); }
	// tapes behind their pointers
	{ const double X = 1350, Y = 904, A = 260, B = 600, Q = 16, Al = S.Alpha; Box(X, Y, X+A, Y+B, FLinearColor(FColor(11, 12, 13))); auto Cl = [&](double V) { return FMath::Clamp(V, Y, Y+B); }; struct Z { double A, B; FColor C; }; for (const Z& R : {Z{9, 13, FColor(210, 160, 30)}, Z{12.8, 14.4, FColor(200, 45, 35)}, Z{7.4, 9, FColor(60, 170, 80)}}) Box(X+190, Cl(Y+B/2-(R.B-Al)*Q), X+260, Cl(Y+B/2-(R.A-Al)*Q), FLinearColor(R.C));
		for (int U = -25; U < 46; U++) { const double Yy = Y+B/2-(U-Al)*Q; if (Yy < Y+4 || Yy > Y+B-4) continue; P.Seg(V2(X, Yy), V2(X+(U % 5 ? 45 : 80), Yy), U % 5 ? 4 : 7, Dw); } Tri(P); for (int U = -25; U < 46; U += 5) { const double Yy = Y+B/2-(U-Al)*Q; if (Yy > Y+34 && Yy < Y+B-34) Write(X+130, Yy, FString::FromInt(U), Dw, 2, 66); } }
	{ const double X = 1614, Y = 904, A = 260, B = 600, Q = 120, Vv = FMath::Clamp(S.Vz*196.85/1000, -11.5, 11.5); Box(X, Y, X+A, Y+B, FLinearColor(FColor(30, 31, 32))); for (int U = -60; U < 61; U++) { const double Yy = Y+B/2-(U/5.-Vv)*Q; if (Yy > Y+4 && Yy < Y+B-4) P.Seg(V2(X+A, Yy), V2(X+A-(U % 5 ? 45 : 80), Yy), U % 5 ? 4 : 7, Dw); } Tri(P); for (int U = -12; U < 13; U++) { const double Yy = Y+B/2-(U-Vv)*Q; if (Yy > Y+34 && Yy < Y+B-34) Write(X+90, Yy, FString::FromInt(FMath::Abs(U)), Dw, 2, 66); } }
	{ const double X = 0, Y = 1414, A = 600, B = 240, Q = 10; Box(X, Y, X+A, Y+B, FLinearColor(FColor(11, 12, 13))); const int H0 = int(S.Hdg); for (int U = H0-30; U <= H0+30; U++) if (U % 5 == 0) { const double Xx = X+A/2+(U-S.Hdg)*Q; if (Xx > X+4 && Xx < X+A-4) P.Seg(V2(Xx, Y+B), V2(Xx, Y+B-(U % 10 ? 50 : 80)), 6, Dw); } Tri(P);
		for (int U = H0-30; U <= H0+30; U++) if (U % 30 == 0) { const double Xx = X+A/2+(U-S.Hdg)*Q; const int V = int(Wrap(U)); if (Xx > X+40 && Xx < X+A-40) Write(Xx, Y+B/2-25, V == 0 ? TEXT("N") : V == 90 ? TEXT("E") : V == 180 ? TEXT("S") : V == 270 ? TEXT("W") : *FString::FromInt(V/10), Dw, 2, 78); } }
}

static UTextureRenderTarget2D* Target(UObject* Outer, int Size, ETextureRenderTargetFormat F)
{
	UTextureRenderTarget2D* T = NewObject<UTextureRenderTarget2D>(Outer); T->RenderTargetFormat = F; T->ClearColor = FLinearColor::Black; T->bAutoGenerateMips = true; T->MipsSamplerFilter = TF_Bilinear; T->Filter = TF_Trilinear; T->AddressX = T->AddressY = TA_Clamp; T->InitAutoFormat(Size, Size); T->UpdateResourceImmediate(true); return T;
}
void ULive::Setup(UObject* World)
{
	Hud = Target(this, 4096, RTF_R8); Panel = Target(this, int(SIZE), RTF_RGBA8_SRGB);
	for (const TCHAR* N : {TEXT("B612Mono-Regular"), TEXT("B612Mono-Bold"), TEXT("BarlowCondensed-SemiBold")})
	{
		UFont* F = NewObject<UFont>(this); F->FontCacheType = EFontCacheType::Runtime; F->LegacyFontSize = 12; F->GetMutableInternalCompositeFont().DefaultTypeface.AppendFont(TEXT("Regular"), FPaths::ConvertRelativePathToFull(FPaths::ProjectContentDir()/TEXT("Data/Fonts")/N)+TEXT(".ttf"), EFontHinting::None, EFontLoadingPolicy::LazyLoad); Fonts.Add(F);
	}
	Map = LoadObject<UTexture2D>(nullptr, TEXT("/Game/Vehicles/f16c/live/valley_map.valley_map")); Stores = LoadObject<UTexture2D>(nullptr, TEXT("/Game/Vehicles/f16c/live/mfd_stores.mfd_stores"));
}
void ULive::Draw(UObject* World, const FLiveState& S, float Dt)
{
	Wait -= Dt; if (Wait <= 0) { Held = S; Wait = FMath::Max(0., Wait+.125); }              // digits change 8 times a second
	UCanvas* C; FVector2D Sz; FDrawToRenderTargetContext X;
	UKismetRenderingLibrary::ClearRenderTarget2D(World, Hud, FLinearColor::Black); UKismetRenderingLibrary::BeginDrawCanvasToRenderTarget(World, Hud, C, Sz, X); DrawHud(C, S); UKismetRenderingLibrary::EndDrawCanvasToRenderTarget(World, X); Hud->UpdateResourceImmediate(false);          // makes the smaller versions of the picture too
	PanelWait -= Dt; if (PanelWait > 0) return; PanelWait = FMath::Max(0., PanelWait+1/30.);
	UKismetRenderingLibrary::BeginDrawCanvasToRenderTarget(World, Panel, C, Sz, X); DrawPanel(C, S); UKismetRenderingLibrary::EndDrawCanvasToRenderTarget(World, X); Panel->UpdateResourceImmediate(false);
}
