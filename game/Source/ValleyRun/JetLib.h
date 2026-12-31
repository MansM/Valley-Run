// The door to the aircraft of the film: vehicles/f16c/sim/jet.c, the same source the film uses (JetLib.c compiles it). The structures must be the same as there; FJet::Check() compares their sizes at the start.
#pragma once
#include "CoreMinimal.h"
struct FJetControls { double Pitch, Roll, Yaw, Throttle, GustRight, GustUp; };
struct FJetParams { double Mass, Ixx, Iyy, Izz, Ixz, Xcg, Mil, Max, CdExtra, GMax, GMin, PMax, Msl0; };
struct FJetState { double Pos[3], Quat[4], Vel[3], Om[3], Tail, DTail, Flap, Rud, Lef, Lefx, Power, Nozzle, Gi, Pi, GCmd, PCmd, Time, Gust[2]; };
struct FJetGear { double Lever, BrakeLever, Toe[2], Plane[3][3], Grip, Down[3], SBrake, Droop, Steer, Spin[3], Angle[3], Stroke[3], Load[3], Sink[3], Skid[3], Off[3], Wow; };
struct FJetOut { double Time, Speed, Mach, Alpha, Beta, G, Gy, Gx, P, Q, R, Bank, Pitch, Heading, Climb, Vz, Tail, DTail, Flaperon, Rudder, Lef, Power, Burner, Nozzle, Thrust, Drag, GCommand, RollCommand; };
extern "C"
{
	void jet_defaults(FJetParams* P);
	void jet_out(const FJetParams* P, const FJetState* S, FJetOut* O);
	void jet_step_gear(const FJetParams* P, FJetState* S, const FJetControls* C, FJetGear* G, double Dt, FJetOut* O);
	double jet_trim(const FJetParams* P, FJetState* S, double V, double Z, double Heading);
	void jet_park(const FJetParams* P, FJetState* S, FJetGear* G, double X, double Y, double Heading);
	int jet_places(double* O);
	int jet_sizes(int* O);
}

// One jet: metres, z up, jet axes +X right wing, +Y nose, +Z up, as in the film
struct FJet
{
	FJetParams P; FJetState S; FJetControls C; FJetGear G; FJetOut O; double Places[13];
	FJet();
	static bool Check();
	void Step(double Dt) { jet_step_gear(&P, &S, &C, &G, Dt, &O); }
	FVector ToWorld(const FVector& V) const;                      // jet axes -> world, film coordinates
	FVector ToJet(const FVector& V) const;
	FVector Pos() const { return FVector(S.Pos[0], S.Pos[1], S.Pos[2]); }
	FVector Velocity() const { return ToWorld(FVector(S.Vel[1], S.Vel[0], -S.Vel[2])); }
	double Speed() const { return FMath::Sqrt(S.Vel[0]*S.Vel[0]+S.Vel[1]*S.Vel[1]+S.Vel[2]*S.Vel[2]); }
	double Cg() const { return Places[0]; }                       // where the centre of gravity sits in the model (y)
	FVector Wheel(int I) const { return FVector(Places[1+4*I], Places[2+4*I]-Places[0], Places[3+4*I]); }        // lowest point of a wheel from the centre of gravity
};

// The film counts in metres with x to the east and y to the north, right-handed; Unreal in centimetres, left-handed. x and y change places, which turns one into the other without mirroring anything
namespace VR
{
	inline FVector World(const FVector& M) { return FVector(M.Y, M.X, M.Z)*100.; }
	inline FVector Film(const FVector& U) { return FVector(U.Y, U.X, U.Z)/100.; }
	inline FVector FilmDir(const FVector& U) { return FVector(U.Y, U.X, U.Z); }
	inline FQuat World(const double* Q) { return FQuat(-Q[2], -Q[1], -Q[3], Q[0]); }
	// a model that came through glTF has y turned round; these are places and turns inside such a model, given in the coordinates of the film
	inline FVector Model(double X, double Y, double Z) { return FVector(X, -Y, Z)*100.; }
	inline FQuat Model(double W, double X, double Y, double Z) { return FQuat(-X, Y, -Z, W); }
	inline FQuat Turn(double Deg, const FVector& Axis) { const double A = FMath::DegreesToRadians(Deg)/2, S = FMath::Sin(A); return Model(FMath::Cos(A), Axis.X*S, Axis.Y*S, Axis.Z*S); }
	inline double Hypot(double A, double B) { return FMath::Sqrt(A*A+B*B); }
	const FVector X(1, 0, 0), Y(0, 1, 0), Z(0, 0, 1);
}
