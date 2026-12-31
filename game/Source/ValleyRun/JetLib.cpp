#include "JetLib.h"
FJet::FJet() { FMemory::Memzero(this, sizeof(*this)); jet_defaults(&P); jet_places(Places); G.Grip = 1; S.Quat[0] = 1; for (int I = 0; I < 3; I++) G.Plane[I][0] = -1e6; }
bool FJet::Check()
{
	int N[4]; jet_sizes(N); double D[13]; const int M = jet_places(D);
	const bool Ok = N[0]*8 == sizeof(FJetControls) && N[1]*8 == sizeof(FJetParams) && N[2]*8 == sizeof(FJetState) && N[3]*8 == sizeof(FJetOut) && M*8 == sizeof(FJetGear);
	UE_CLOG(!Ok, LogTemp, Fatal, TEXT("vehicles/f16c/sim/jet.c and JetLib.h do not agree about their structures: %d %d %d %d %d"), N[0], N[1], N[2], N[3], M); return Ok;
}
static FVector Rot(double W, double X, double Y, double Z, const FVector& V)
{
	const double A = 2*(Y*V.Z-Z*V.Y), B = 2*(Z*V.X-X*V.Z), C = 2*(X*V.Y-Y*V.X); return FVector(V.X+W*A+Y*C-Z*B, V.Y+W*B+Z*A-X*C, V.Z+W*C+X*B-Y*A);
}
FVector FJet::ToWorld(const FVector& V) const { return Rot(S.Quat[0], S.Quat[1], S.Quat[2], S.Quat[3], V); }
FVector FJet::ToJet(const FVector& V) const { return Rot(S.Quat[0], -S.Quat[1], -S.Quat[2], -S.Quat[3], V); }
