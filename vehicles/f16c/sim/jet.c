/* The aircraft: flight computer, surfaces, engine, air forces, motion. One step function, no files, no global state, no Blender.
   It only gets stick, pedals and throttle. It knows nothing about the valley, so a program (film/sim/pilot.py) or a player can fly it.

   World: metres, z up. Jet axes as everywhere in this project: +X right wing, +Y nose, +Z up. Angles that go out are in degrees.
   Signs that go out: bank + = right wing down, p + = rolling right, q + = nose up, r + = nose right, flaperon + = rolls right, tail + = nose down,
   rudder + = nose right, heading in degrees left of +Y as in route.py.

   Sources
     [TP]  NASA TP-1538 (1979): surfaces p. 34-35, mass table I p. 43, thrust table VI p. 93, engine p. 40
     [TM]  NASA TM-2003-212145: the simplified coefficient build-up p. 30-31 and the engine delays p. 31-32
   The coefficient tables are the well-known short form of [TP] table III that [TM] uses (angle of attack -10 to 45 degrees).
   Not exact, and marked ESTIMATE below: Block 52 weight and inertia, thrust of the -229, the effect of Mach .74, missiles, nozzle positions, gains.
   Landing gear, flaps, speed brakes and the ground (JetGear) are only used by the game. The film gives no JetGear, and then nothing of it counts. */
#include <math.h>
#include <string.h>
#ifndef EXPORT
#define EXPORT
#endif
#define R2D 57.29577951308232
#define G0 9.80665
#define S_ 27.87                 /* wing area, span, mean chord [TP] */
#define B_ 9.144
#define C_ 3.45
#define HENG 216.9               /* spin of the engine, kg m2/s [TP] */
typedef struct { double pitch, roll, yaw, throttle, gust_right, gust_up; } JetControls;      /* stick force aft / right and right pedal, -1..1 of the most that counts; throttle 0..1, afterburner above .77; moving air in m/s, in jet axes */
typedef struct { double mass, ixx, iyy, izz, ixz, xcg, mil, max, cd_extra, g_max, g_min, p_max, msl0; } JetParams;
typedef struct {
  double pos[3], quat[4], vel[3], om[3];                                /* world position; w x y z, jet axes -> world; m/s forward right down; rad/s roll pitch yaw */
  double tail, dtail, flap, rud, lef, lefx;                             /* surfaces, degrees, signs of the tables: flap + = rolls LEFT, rud + = nose LEFT */
  double power, nozzle, gi, pi, gcmd, pcmd, time, gust[2];              /* engine 0..100 (50 = full without afterburner), nozzle 0..1, memory of the flight computer, moving air right and up */
} JetState;
typedef struct {
  double time, speed, mach, alpha, beta, g, gy, gx, p, q, r, bank, pitch, heading, climb, vz;
  double tail, dtail, flaperon, rudder, lef, power, burner, nozzle, thrust, drag, g_command, roll_command;
} JetOut;

/* Landing gear, flaps, speed brakes and the ground under the wheels. Order of the wheels: nose, left, right */
typedef struct {
  double lever, brake_lever, toe[2], plane[3][3], grip;                 /* in: gear lever 0 up, 1 down; speed brakes 0..1; wheel brakes left, right 0..1; ground under every wheel as z = a + b x + c y; grip of the tyres, 1 = dry concrete, .5 = grass */
  double down[3], sbrake, droop, steer, spin[3], angle[3], stroke[3], load[3], sink[3], skid[3], off[3], wow;      /* out: legs 0 up .. 1 locked down; speed brakes, flaps down and nose wheel (+ = right) in degrees; wheels rad/s and rad; struts pressed in, m; load in N; speed of the last touch, m/s; sliding 0..1; seconds since the last touch; weight on the main wheels 0/1 */
} JetGear;

/* ------------------------------------------------------------------ tables. Rows as named, columns angle of attack -10, -5 .. 45 */
static const double CX[5][12] = {      /* tail -24 -12 0 12 24 */
 {-.099,-.081,-.081,-.063,-.025,.044,.097,.113,.145,.167,.174,.166}, {-.048,-.038,-.040,-.021,.016,.083,.127,.137,.162,.177,.179,.167}, {-.022,-.020,-.021,-.004,.032,.094,.128,.130,.154,.161,.155,.138},
 {-.040,-.038,-.039,-.025,.006,.062,.087,.085,.100,.110,.104,.091}, {-.083,-.073,-.076,-.072,-.046,.012,.024,.025,.043,.053,.047,.040}};
static const double CZ[12] = {.770,.241,-.100,-.416,-.731,-1.053,-1.366,-1.646,-1.917,-2.120,-2.248,-2.229};
static const double CM[5][12] = {      /* tail -24 -12 0 12 24 */
 {.205,.168,.186,.196,.213,.251,.245,.238,.252,.231,.198,.192}, {.081,.077,.107,.110,.110,.141,.127,.119,.133,.108,.081,.093}, {-.046,-.020,-.009,-.005,-.006,.010,.006,-.001,.014,.000,-.013,.032},
 {-.174,-.145,-.121,-.127,-.129,-.102,-.097,-.113,-.087,-.084,-.069,-.006}, {-.259,-.202,-.184,-.193,-.199,-.150,-.160,-.167,-.104,-.076,-.041,-.005}};
static const double CL[7][12] = {      /* sideslip 0 5 .. 30 */
 {0,0,0,0,0,0,0,0,0,0,0,0}, {-.001,-.004,-.008,-.012,-.016,-.022,-.022,-.021,-.015,-.008,-.013,-.015}, {-.003,-.009,-.017,-.024,-.030,-.041,-.045,-.040,-.016,-.002,-.010,-.019}, {-.001,-.010,-.020,-.030,-.039,-.054,-.057,-.054,-.023,-.006,-.014,-.027},
 {.000,-.010,-.022,-.034,-.047,-.060,-.069,-.067,-.033,-.036,-.035,-.035}, {.007,-.010,-.023,-.034,-.049,-.063,-.081,-.079,-.060,-.058,-.062,-.059}, {.009,-.011,-.023,-.037,-.050,-.068,-.089,-.088,-.091,-.076,-.077,-.076}};
static const double CN[7][12] = {      /* sideslip 0 5 .. 30 */
 {0,0,0,0,0,0,0,0,0,0,0,0}, {.018,.019,.018,.019,.019,.018,.013,.007,.004,-.014,-.017,-.033}, {.038,.042,.042,.042,.043,.039,.030,.017,.004,-.035,-.047,-.057}, {.056,.057,.059,.058,.058,.053,.032,.012,.002,-.046,-.071,-.073},
 {.064,.077,.076,.074,.073,.057,.029,.007,.012,-.034,-.065,-.041}, {.074,.086,.093,.089,.080,.062,.049,.022,.028,-.012,-.002,-.013}, {.079,.090,.106,.106,.096,.080,.068,.030,.064,.015,.011,-.001}};
static const double LDA[7][12] = {     /* roll from 20 degrees of flaperon, sideslip -30 -20 .. 30 */
 {-.041,-.052,-.053,-.056,-.050,-.056,-.082,-.059,-.042,-.038,-.027,-.017}, {-.041,-.053,-.053,-.053,-.050,-.051,-.066,-.043,-.038,-.027,-.023,-.016}, {-.042,-.053,-.052,-.051,-.049,-.049,-.043,-.035,-.026,-.016,-.018,-.014}, {-.040,-.052,-.051,-.052,-.048,-.048,-.042,-.037,-.031,-.026,-.017,-.012},
 {-.043,-.049,-.048,-.049,-.043,-.042,-.042,-.036,-.025,-.021,-.016,-.011}, {-.044,-.048,-.048,-.047,-.042,-.041,-.020,-.028,-.013,-.014,-.011,-.010}, {-.043,-.049,-.047,-.045,-.042,-.037,-.003,-.013,-.010,-.003,-.007,-.008}};
static const double LDR[7][12] = {     /* roll from 30 degrees of rudder */
 {.005,.017,.014,.010,-.005,.009,.019,.005,-.000,-.005,-.011,.008}, {.007,.016,.014,.014,.013,.009,.012,.005,.000,.004,.009,.007}, {.013,.013,.011,.012,.011,.009,.008,.005,-.002,.005,.003,.005}, {.018,.015,.015,.014,.014,.014,.014,.015,.013,.011,.006,.001},
 {.015,.014,.013,.013,.012,.011,.011,.010,.008,.008,.007,.003}, {.021,.011,.010,.011,.010,.009,.008,.010,.006,.005,.000,.001}, {.023,.010,.011,.011,.011,.010,.008,.010,.006,.014,.020,.000}};
static const double NDA[7][12] = {     /* yaw from 20 degrees of flaperon */
 {.001,-.027,-.017,-.013,-.012,-.016,.001,.017,.011,.017,.008,.016}, {.002,-.014,-.016,-.016,-.014,-.019,-.021,.002,.012,.016,.015,.011}, {-.006,-.008,-.006,-.006,-.005,-.008,-.005,.007,.004,.007,.006,.006}, {-.011,-.011,-.010,-.009,-.008,-.006,.000,.004,.007,.010,.004,.010},
 {-.015,-.015,-.014,-.012,-.011,-.008,-.002,.002,.006,.012,.011,.011}, {-.024,-.010,-.004,-.002,-.001,.003,.014,.006,-.001,.004,.004,.006}, {-.022,.002,-.003,-.005,-.003,-.001,-.009,-.009,-.001,.003,-.002,.001}};
static const double NDR[7][12] = {     /* yaw from 30 degrees of rudder */
 {-.018,-.052,-.052,-.052,-.054,-.049,-.059,-.051,-.030,-.037,-.026,-.013}, {-.028,-.051,-.043,-.046,-.045,-.049,-.057,-.052,-.030,-.033,-.030,-.008}, {-.037,-.041,-.038,-.040,-.040,-.038,-.037,-.030,-.027,-.024,-.019,-.013}, {-.048,-.045,-.045,-.045,-.044,-.045,-.047,-.048,-.049,-.045,-.033,-.016},
 {-.043,-.044,-.041,-.041,-.040,-.038,-.034,-.035,-.035,-.029,-.022,-.009}, {-.052,-.034,-.036,-.036,-.035,-.028,-.024,-.023,-.020,-.016,-.010,-.014}, {-.062,-.034,-.027,-.028,-.027,-.027,-.023,-.023,-.019,-.009,-.025,-.010}};
static const double DAMP[9][12] = {    /* CXq CYr CYp CZq Clr Clp Cmq Cnr Cnp */
 {-.267,-.110,.308,1.34,2.08,2.91,2.76,2.05,1.50,1.49,1.83,1.21}, {.882,.852,.876,.958,.962,.974,.819,.483,.590,1.21,-.493,-1.04}, {-.108,-.108,-.188,.110,.258,.226,.344,.362,.611,.529,.298,-2.27},
 {-8.80,-25.8,-28.9,-31.4,-31.2,-30.7,-27.7,-28.2,-29.0,-29.8,-38.3,-35.3}, {-.126,-.026,.063,.113,.208,.230,.319,.437,.680,.100,.447,-.330}, {-.360,-.359,-.443,-.420,-.383,-.375,-.329,-.294,-.230,-.210,-.120,-.100},
 {-7.21,-.540,-5.23,-5.26,-6.11,-6.64,-5.69,-6.00,-6.20,-6.40,-6.60,-6.00}, {-.380,-.363,-.378,-.386,-.370,-.453,-.550,-.582,-.595,-.637,-1.02,-.840}, {.061,.052,.052,-.012,-.013,-.024,.050,.150,.130,.158,.240,.150}};
/* thrust in lb [TP table VI]: rows Mach 0 .2 .. 1, columns 0, 10,000 .. 50,000 ft */
static const double TI[6][6] = {{1060,670,880,1140,1500,1860},{635,425,690,1010,1330,1700},{60,25,345,755,1130,1525},{-1020,-710,-300,350,910,1360},{-2700,-1900,-1300,-247,600,1100},{-3600,-1400,-595,-342,-200,700}};
static const double TM_[6][6] = {{12680,9150,6200,3950,2450,1400},{12680,9150,6313,4040,2470,1400},{12610,9312,6610,4290,2600,1560},{12640,9839,7090,4660,2840,1660},{12390,10176,7750,5320,3250,1930},{11680,9848,8050,6100,3800,2310}};
static const double TX[6][6] = {{20000,15000,10800,7000,4000,2500},{21420,15700,11225,7323,4435,2600},{22700,16860,12250,8154,5000,2835},{24240,18910,13760,9285,5700,3215},{26070,21075,15975,11115,6860,3950},{28886,23319,18300,13484,8642,5057}};

/* ------------------------------------------------------------------ small helpers */
static double lim(double x, double a, double b) { return x < a ? a : x > b ? b : x; }
static double ramp(double x, double a, double b) { return lim((x-a)/(b-a), 0, 1); }
static double tab(const double *t, int nr, int nc, double r, double c) {          /* straight lines between the values, held at the edges */
  r = lim(r, 0, nr-1); c = lim(c, 0, nc-1); int i = (int)r, j = (int)c; if (i > nr-2) i = nr > 1 ? nr-2 : 0; if (j > nc-2) j = nc-2; double f = r-i, g = c-j; const double *a = t+i*nc, *b = nr > 1 ? a+nc : a;
  return (1-f)*((1-g)*a[j]+g*a[j+1])+f*((1-g)*b[j]+g*b[j+1]); }
#define T2(t, r, c) tab(&(t)[0][0], sizeof(t)/sizeof((t)[0]), 12, r, c)
static void air(double h, double *rho, double *a) { double t = 288.15-.0065*h; *rho = 1.225*pow(t/288.15, 4.2559); *a = sqrt(1.4*287.053*t); }
/* ESTIMATE. The tables were measured slowly; at Mach .74 a wing gives more lift per degree. Polhamus' formula for a wing with aspect ratio 3 and 25 degrees of sweep in the middle; fades out where the flow separates. 1.14 at Mach .74 */
static double mach_lift(double m, double al) { double b2 = 1-pow(lim(m, .2, .85), 2), k = (2+sqrt(9*(.96+.217)+4))/(2+sqrt(9*(b2+.217)+4)); return 1+(k-1)*(1-ramp(al, 12, 25)); }
static double thrust(const JetParams *P, double pw, double h, double m) {
  double c = lim(h, 0, 15000)/3048, r = m*5, i = tab(&TI[0][0], 6, 6, r, c), l = tab(&TM_[0][0], 6, 6, r, c)*P->mil, x = tab(&TX[0][0], 6, 6, r, c)*P->max;
  return 4.4482216*(pw < 50 ? i+(l-i)*pw/50 : l+(x-l)*(pw-50)/50); }
static void turn(const double *q, const double *v, double *o) {                    /* jet axes -> world */
  double w = q[0], x = q[1], y = q[2], z = q[3], a = 2*(y*v[2]-z*v[1]), b = 2*(z*v[0]-x*v[2]), c = 2*(x*v[1]-y*v[0]);
  o[0] = v[0]+w*a+y*c-z*b; o[1] = v[1]+w*b+z*a-x*c; o[2] = v[2]+w*c+x*b-y*a; }

/* ------------------------------------------------------------------ forces and motion for given surfaces */
typedef struct { double V, al, be, qb, m, T, fx, fy, fz, X; } Air;                 /* f = everything but weight, in N, forward right down; X = drag */
static void ground(const JetParams *P, const JetState *s, JetGear *G, Air *A, double *mo);
/* ESTIMATE. Above Mach .87 shock waves add drag and the lift moves back, which makes the jet stiffer in pitch. The size of the drag is chosen so that full afterburner at sea level ends near the published Mach 1.2. Only in the game: the film touches Mach .88 behind the bridge and its flight must stay as it is */
static double wave(double m) { return .031*ramp(m, .87, 1.06)*(1-.25*ramp(m, 1.15, 1.8)); }
static void forces(const JetParams *P, const JetState *s, JetGear *G, Air *A, double *mo) {
  double u = s->vel[0], v = s->vel[1]-s->gust[0], w = s->vel[2]+s->gust[1], p = s->om[0], q = s->om[1], r = s->om[2], rho, a, V = sqrt(u*u+v*v+w*w); if (V < 30) V = 30;
  air(P->msl0+s->pos[2], &rho, &a); double al = atan2(w, u)*R2D, be = asin(lim(v/V, -1, 1))*R2D, m = V/a, slow = u*u+v*v+w*w < 900 ? (u*u+v*v+w*w)/900 : 1, qb = .5*rho*V*V*slow, c = al/5+2, el = s->tail, da = s->flap/20, dr = s->rud/30, ab = fabs(be), sg = be < 0 ? -1 : 1, bs = be/10+3, D[9]; int i;
  for (i = 0; i < 9; i++) D[i] = tab(DAMP[i], 1, 12, 0, c);
  double cq = C_/(2*V), b2 = B_/(2*V), kz = mach_lift(m, al), cx = T2(CX, el/12+2, c)+D[0]*q*cq-P->cd_extra-(G ? wave(m) : 0);
  double cy = -.02*be+.021*da+.086*dr+b2*(D[1]*r+D[2]*p), cz = kz*(tab(CZ, 1, 12, 0, c)*(1-pow(be/R2D, 2))-.19*el/25)+D[3]*q*cq;
  double cl = sg*T2(CL, ab/5, c)+T2(LDA, bs, c)*da+T2(LDR, bs, c)*dr+b2*(D[4]*r+D[5]*p), cm = T2(CM, el/12+2, c)+D[6]*q*cq+cz*(.35-P->xcg+(G ? .12*ramp(m, .9, 1.1) : 0));
  double cn = sg*T2(CN, ab/5, c)+T2(NDA, bs, c)*da+T2(NDR, bs, c)*dr+b2*(D[7]*r+D[8]*p)-cy*(.35-P->xcg)*C_/B_, Q = qb*S_;
  /* ESTIMATES from the size of the parts, no public F-16 numbers found. Gear: .86 m2 of wheels, legs, doors and open wells. Speed brakes: 1.32 m2 of plates with a drag coefficient of 1.2. Flaps 20 degrees down: lift .32, drag .022 and what more lift costs (.13 CL2), a little nose down */
  if (G) { double out = (G->down[0]+G->down[1]+G->down[2])/3, fl = G->droop/20, x = .030*out+1.32*sin(G->sbrake/R2D)*1.2/S_+.022*fl, l = .32*fl*(1-.5*ramp(al, 14, 24)), ca = cos(al/R2D), sa = sin(al/R2D); x += .13*l*(l+2*lim(-cz, 0, 2)); cx += l*sa-x*ca; cz -= l*ca+x*sa; cm -= .013*out+.02*fl; }
  A->V = V; A->al = al; A->be = be; A->qb = qb; A->m = m; A->T = thrust(P, s->power, P->msl0+s->pos[2], m); A->fx = Q*cx+A->T; A->fy = Q*cy; A->fz = Q*cz; A->X = -Q*(cx*u+cy*v+cz*w)/V;
  mo[0] = Q*B_*cl; mo[1] = Q*C_*cm; mo[2] = Q*B_*cn; if (G) ground(P, s, G, A, mo); }
static void rates(const JetParams *P, const JetState *s, JetGear *G, double *d) {              /* d: position 3, quaternion 4, velocity 3, turning 3 */
  Air A; double M[3], up[3], z[3] = {0, 0, 1}, qi[4] = {s->quat[0], -s->quat[1], -s->quat[2], -s->quat[3]}, vj[3] = {s->vel[1], s->vel[0], -s->vel[2]}; forces(P, s, G, &A, M); turn(qi, z, up); turn(s->quat, vj, d);
  double u = s->vel[0], v = s->vel[1], w = s->vel[2], p = s->om[0], q = s->om[1], r = s->om[2], gx = -G0*up[1], gy = -G0*up[0], gz = G0*up[2], m = P->mass, X = P->ixx, Y = P->iyy, Z = P->izz, K = P->ixz, e = X*Z-K*K;
  const double *c = s->quat; double a = .5*q, b = .5*p, g = -.5*r;                 /* turning about jet axes right, nose, up */
  d[3] = -c[1]*a-c[2]*b-c[3]*g; d[4] = c[0]*a+c[2]*g-c[3]*b; d[5] = c[0]*b+c[3]*a-c[1]*g; d[6] = c[0]*g+c[1]*b-c[2]*a;
  d[7] = r*v-q*w+gx+A.fx/m; d[8] = p*w-r*u+gy+A.fy/m; d[9] = q*u-p*v+gz+A.fz/m;
  double L = M[0]+K*p*q-(Z-Y)*q*r, N = M[2]-K*q*r-(Y-X)*p*q+HENG*q; d[10] = (Z*L+K*N)/e; d[12] = (K*L+X*N)/e; d[11] = (M[1]-(X-Z)*p*r-K*(p*p-r*r)-HENG*r)/Y; }
static void add(JetState *s, const JetState *o, const double *d, double h) { int i; for (i = 0; i < 3; i++) { s->pos[i] = o->pos[i]+h*d[i]; s->vel[i] = o->vel[i]+h*d[7+i]; s->om[i] = o->om[i]+h*d[10+i]; } for (i = 0; i < 4; i++) s->quat[i] = o->quat[i]+h*d[3+i]; }

/* ------------------------------------------------------------------ wheels on the ground */
#define CGY -2.05                /* the centre of gravity in the model of the jet: this far behind its zero point, so that a ninth of the weight stands on the nose wheel (ESTIMATE) */
static const double LEG[3][3] = {{0, 1.50, -1.95}, {-1.185, -2.50, -2.0}, {1.185, -2.50, -2.0}};       /* lowest point of the wheels with the legs hanging free, in the model. Wheelbase 4.0 m, track 2.37 m, published; height from the published 5.09 m of the standing jet */
static const double SPRING[3] = {112e3, 300e3, 300e3}, DAMPER[3] = {9e3, 34e3, 34e3}, RAD_[3] = {.2286, .3524, .3524};    /* N a metre, N a metre a second (ESTIMATES); tyres 18 x 5.7 and 27.75 x 8.75 inches, published */
static void ground(const JetParams *P, const JetState *s, JetGear *G, Air *A, double *mo) {
  int i, k; double qi[4] = {s->quat[0], -s->quat[1], -s->quat[2], -s->quat[3]}, up[3], z[3] = {0, 0, 1}; turn(s->quat, z, up); (void)P;
  for (i = 0; i < 3; i++) {
    G->load[i] = G->stroke[i] = 0; if (G->down[i] < .98) continue;                  /* a leg that is not locked carries nothing */
    double r[3] = {LEG[i][0], LEG[i][1]-CGY, LEG[i][2]}, w[3], n[3] = {-G->plane[i][1], -G->plane[i][2], 1}, l = sqrt(n[0]*n[0]+n[1]*n[1]+1); for (k = 0; k < 3; k++) n[k] /= l; turn(s->quat, r, w);
    double deep = (G->plane[i][0]+G->plane[i][1]*(s->pos[0]+w[0])+G->plane[i][2]*(s->pos[1]+w[1])-s->pos[2]-w[2])*n[2]; if (deep <= 0) continue;
    double c = up[0]*n[0]+up[1]*n[1]+up[2]*n[2], x = deep/(c > .5 ? c : .5); r[2] += x;
    double f[3] = {r[1], r[0], -r[2]}, vf[3] = {s->vel[0]+s->om[1]*f[2]-s->om[2]*f[1], s->vel[1]+s->om[2]*f[0]-s->om[0]*f[2], s->vel[2]+s->om[0]*f[1]-s->om[1]*f[0]}, vj[3] = {vf[1], vf[0], -vf[2]}, v[3]; turn(s->quat, vj, v);
    double vn = v[0]*n[0]+v[1]*n[1]+v[2]*n[2], N = SPRING[i]*x*(1+pow(x/.30, 2))-DAMPER[i]*vn; if (N < 0) N = 0;
    double st = i ? 0 : G->steer/R2D, dj[3] = {sin(st), cos(st), 0}, t[3], a[3], tn; turn(s->quat, dj, t); tn = t[0]*n[0]+t[1]*n[1]+t[2]*n[2]; for (k = 0; k < 3; k++) t[k] -= tn*n[k]; l = sqrt(t[0]*t[0]+t[1]*t[1]+t[2]*t[2]); for (k = 0; k < 3; k++) t[k] /= l;
    a[0] = t[1]*n[2]-t[2]*n[1]; a[1] = t[2]*n[0]-t[0]*n[2]; a[2] = t[0]*n[1]-t[1]*n[0];           /* t: where the wheel rolls, a: to its right */
    double vt = v[0]*t[0]+v[1]*t[1]+v[2]*t[2], va = v[0]*a[0]+v[1]*a[1]+v[2]*a[2], mu = .8*G->grip, toe = i ? lim(G->toe[i-1], 0, 1) : 0;
    double side = -mu*tanh(va/(.12*fabs(vt)+.25)), along = -(.015+.13*(1-G->grip))*tanh(vt/.25)-G->grip*toe*(.42+.26*exp(-vt*vt/.36))*tanh(vt/(.02+.23*ramp(fabs(vt), .3, 2))), sum = sqrt(side*side+along*along), F[3], b[3]; if (sum > mu) { side *= mu/sum; along *= mu/sum; }      /* tyres: side force full at about 7 degrees of slip (ESTIMATE). A braked wheel that stands sticks to the ground up to .68 of its load, so the engine can be run up against the brakes; once it slides it holds less */
    if (G->off[i] > .1 && N > 0) G->sink[i] = -vn; G->load[i] = N; G->stroke[i] = x; G->skid[i] = lim(fabs(va)/(.12*fabs(vt)+.25), 0, 1)*ramp(fabs(va), .5, 3);
    for (k = 0; k < 3; k++) F[k] = N*(n[k]+side*a[k]+along*t[k]); turn(qi, F, b); double X = b[1], Y = b[0], Z = -b[2]; A->fx += X; A->fy += Y; A->fz += Z; mo[0] += f[1]*Z-f[2]*Y; mo[1] += f[2]*X-f[0]*Z; mo[2] += f[0]*Y-f[1]*X; } }

/* a surface: first-order delay, then the speed limit, then the stop */
static double surface(double x, double want, double top, double tau, double rate, double dt) { double v = lim((lim(want, -top, top)-x)*(1-exp(-dt/tau))/dt, -rate, rate); return lim(x+v*dt, -top, top); }

#define GON 11.                  /* g a second when pulling, and when letting go (ESTIMATE) */
#define GOFF 20.
/* ------------------------------------------------------------------ flight computer, laid out as in [TP] appendix A; the gains are my own (ESTIMATE) */
static void computer(const JetParams *P, JetState *s, const JetControls *c, JetGear *G, double dt) {
  Air A; double M[3]; forces(P, s, G, &A, M); double land = G ? G->down[1] : 0, wow = G ? G->wow : 0; double g = -A.fz/(P->mass*G0), gy = A.fy/(P->mass*G0), al = A.al, ar = al/R2D, p = s->om[0]*R2D, q = s->om[1]*R2D, r = s->om[2]*R2D, k = 36000/lim(A.qb, 6000, 90000), i;
  double ps = p*cos(ar)+r*sin(ar), rs = r*cos(ar)-p*sin(ar), soon = al+2.0*(al-s->lefx), rolling = lim(fabs(ps)/P->p_max, 0, 1);      /* turning about the flight path; the angle of attack a moment from now */
  /* pitch: the stick asks for g. Less is allowed from 15 degrees of angle of attack on [TP p. 34], and less while the jet rolls, as with the real one (how much: ESTIMATE) */
  double st = lim(c->pitch, -1, 1), top = P->g_max-3.2*rolling-.322*lim(soon-15, 0, 5.4)-1.322*lim(soon-20.4, 0, 30), low = lim(P->g_min+1.5*rolling+1.0*lim(-6-soon, 0, 30), P->g_min, 1), want = st > 0 ? 1+st*(P->g_max-1) : 1+st*(1-P->g_min);
  /* slow flight, only with G (a player goes there, the film does not): ask for no more g than the wing can give at about 20 degrees of angle of attack, and build it up and roll more gently (ESTIMATE) */
  double gon = GON, thin = 1; if (G) { double most = A.qb*S_*1.5/(P->mass*G0), t = lim(A.qb/26000, 0, 1); if (top > most) top = most > 1.05 ? most : 1.05; if (low < -.55*most) low = -.55*most; gon = GON*(.12+.88*t); thin = .30+.70*t; }
  want = lim(want, low, top > low ? top : low); s->gcmd += lim((want-s->gcmd)*(1-exp(-dt/.12)), -GOFF*dt, gon*dt);        /* no faster than the tail can follow */
  double e = s->gcmd-g, u = 38*s->gcmd-97*g-10.8*q+s->gi-(P->izz-P->ixx)/P->iyy*p*r/R2D;          /* with the gear down the stick asks for a turning speed of the nose instead, and holds it where he leaves it; from 11 degrees of angle of attack on it pushes back, so full stick ends near 18 (gains: ESTIMATE) */
  double qe = 0; if (land > 0) { qe = st*(st > 0 ? 9 : 7)-1.3*(1-wow)*lim(al-11, 0, 30)-q; if (wow) qe *= .15+.85*ramp(A.qb, 600, 2600); /* on the wheels at low speed the tail has no effect, so it stays calm when the nose bobs */ u = (1-land)*(u-s->gi)+land*(-59+10.8*qe)+s->gi; } i = -k*u/22.8;         /* u: wanted pitch acceleration, deg/s2; the last part holds the nose against the swing of a fast roll */
  if (!((i < s->tail-4 && e > 0) || (i > s->tail+4 && e < 0))) s->gi += (land > 0 ? wow ? 3*(59-s->gi) : (1-land)*241*e+land*25*qe : 241*e)*dt;                               /* the memory waits while the tail cannot follow */
  s->tail = surface(s->tail, i, 25, .0495, 60, dt);
  /* roll: the stick asks for a roll rate about the flight path; less at a high angle of attack and high g (how much: ESTIMATE). 4 % is kept back so that it settles below the limit */
  double pm = .96*P->p_max*(1-.8*ramp(soon, 7, 20))*(1-.40*ramp(fabs(g), 4, 9))*(1-.45*land)*thin; s->pcmd += (lim(c->roll, -1, 1)*pm-s->pcmd)*(1-exp(-dt/.15)); double ep = s->pcmd-ps, f = -k*(3.1*A.qb/A.V/144*s->pcmd+8*ep+s->pi-8*(ps-lim(ps, -.95*P->p_max, .95*P->p_max)))/71;
  if (wow) s->pi -= 3*s->pi*dt; else if (fabs(f-s->flap) < 5) s->pi += 1*ep*dt;
  s->flap = surface(s->flap, f, 21.5, .0495, 80, dt); s->dtail = surface(s->dtail, f/4, 5.375, .0495, 60, dt);
  /* yaw: pedals (they fade out in a roll and at a high angle of attack), rudder with the flaperons (.075 per degree of angle of attack [TP p. 35]), damping of the turn about the flight path, sideways force, and a part that holds the nose against the swing of a roll while pulling */
  double foot = 30*lim(c->yaw, -1, 1)*lim(k, .1, 1)*(1-ramp(al, 14, 26))*(1-ramp(fabs(ps), 20, 90)); s->rud = surface(s->rud, -foot+k*(.075*lim(al, 0, 25)*s->flap+1.2*rs+8*gy*(1-wow)-(P->iyy-P->ixx)/P->izz*p*q/R2D/8.3), 30, .0495, 120, dt);
  /* leading-edge flaps move by themselves [TP p. 34] */
  s->lefx += (al-s->lefx)*(1-exp(-7.25*dt)); double lf = 1.38*(2*al-s->lefx)-9.05*.7*A.m*A.m+1.45, v = lim((lim(lf, 0, 25)-s->lef)*(1-exp(-dt/.136))/dt, -25, 25); s->lef = lim(s->lef+v*dt, 0, 25); }

/* engine [TM p. 31-32]. Nozzle: ESTIMATE, open at idle, nearly closed at full power without afterburner, opening with the afterburner */
static void engine(JetState *s, double th, double dt) {
  th = lim(th, 0, 1); double want = th <= .77 ? 64.94*th : 217.38*th-117.38, to = want, pa = s->power, t, d; int step = 0;
  if (want >= 50 && pa < 50) to = 60; else if (want < 50 && pa >= 50) to = 40; else if (want >= 50) step = 1;
  if (want >= 50 && pa >= 50) t = 5; else if (want < 50 && pa >= 50) t = 5; else { d = to-pa; t = d <= 25 ? 1 : d >= 50 ? .1 : 1.9-.036*d; } (void)step;
  s->power = lim(pa+t*(to-pa)*dt, 0, 100); double n = s->power < 50 ? .35-.30*s->power/50 : .05+.95*pow((s->power-50)/50, .8); s->nozzle += lim((n-s->nozzle)/.15, -1.2, 1.2)*dt; }

/* ------------------------------------------------------------------ gear, flaps, brakes: how they move */
static void mechanics(const JetParams *P, const JetState *s, JetGear *G, const JetControls *c, double dt) {
  int i; double rho, a, V = sqrt(s->vel[0]*s->vel[0]+s->vel[1]*s->vel[1]+s->vel[2]*s->vel[2]); air(P->msl0+s->pos[2], &rho, &a); double kt = V*sqrt(rho/1.225)*1.943844, want = G->wow ? 1 : G->lever > .5;     /* the lever is blocked while the jet stands on its wheels */
  for (int k = 0; k < 3; k++) { static const int O[3] = {1, 2, 0}; i = O[k]; if (!k || fabs(G->down[O[k-1]]-want) < (i ? .975 : .85) || G->down[i] != (want ? 0 : 1)) G->down[i] = lim(G->down[i]+(want ? dt : -dt)/5., 0, 1); }  /* main legs, then the nose: about 3.3 s for a leg and 1.6 s for its door, read off films of F-16s on jacks */
  double top = G->down[2] > .5 && !(G->wow && G->load[0] > 1000) ? 43 : 60; G->sbrake += lim(lim(G->brake_lever, 0, 1)*top-G->sbrake, -45*dt, 45*dt);                                       /* 43 degrees with the gear down, so that they do not scrape the runway while the nose is up; all 60 once the nose wheel carries weight */
  G->droop += lim(20*(want > .5)*(1-ramp(kt, 240, 370))-G->droop, -8*dt, 8*dt);                                    /* flaps come down with the gear and go up again between 240 and 370 knots */
  G->steer += lim(lim(c->yaw, -1, 1)*lim(atan(4*2.8/(V*V+1))*R2D, 0, 32)-G->steer, -50*dt, 50*dt);          /* 32 degrees at walking speed; faster only as much as turns with .28 g, or it would fall over its outer wheel (a help for the player) */
  for (i = 0; i < 3; i++) { if (G->load[i] > 0) { G->off[i] = 0; G->spin[i] += (s->vel[0]/RAD_[i]-G->spin[i])*(1-exp(-dt/.05)); } else { G->off[i] += dt; G->spin[i] *= exp(-dt/(G->down[i] > .98 ? 6 : .4)); } G->angle[i] = fmod(G->angle[i]+G->spin[i]*dt, 6.283185307179586); }
  G->wow = G->load[1]+G->load[2] > 8000; }

/* ------------------------------------------------------------------ what others may call */
EXPORT void jet_defaults(JetParams *P) {
  memset(P, 0, sizeof *P); P->mass = 12100;                                        /* ESTIMATE: 18,900 lb empty, 6,900 lb fuel as in the cockpit, pilot, gun, two wing-tip missiles */
  P->ixx = 19000; P->iyy = 87000; P->izz = 103000; P->ixz = 1331;                  /* ESTIMATE: [TP] 12,875 / 75,674 / 85,552 for 9,300 kg, more for the weight and the missiles far out */
  P->xcg = .35; P->mil = 17800/14670.; P->max = 29160/23830.;                      /* ESTIMATE: thrust of the -229 over that of the engine in [TP] */
  P->cd_extra = .0015; P->g_max = 9; P->g_min = -3; P->p_max = 308; P->msl0 = 609.6; }                                                        /* z = 0 lies 2,000 ft above the sea, as in flight.py */
static void out(const JetParams *P, const JetState *s, JetGear *G, JetOut *o) {
  Air A; double M[3], f[3], n[3] = {0, 1, 0}, x[3] = {1, 0, 0}, z[3] = {0, 0, 1}, r[3], t[3], w[3], vj[3] = {s->vel[1], s->vel[0], -s->vel[2]}; forces(P, s, G, &A, M); turn(s->quat, n, f); turn(s->quat, x, r); turn(s->quat, z, t); turn(s->quat, vj, w);
  double W = P->mass*G0; o->time = s->time; o->speed = A.V; o->mach = A.m; o->alpha = A.al; o->beta = A.be; o->g = -A.fz/W; o->gy = A.fy/W; o->gx = A.fx/W; o->p = s->om[0]*R2D; o->q = s->om[1]*R2D; o->r = s->om[2]*R2D;
  o->bank = atan2(-r[2], t[2])*R2D; o->pitch = asin(lim(f[2], -1, 1))*R2D; o->heading = atan2(-w[0], w[1])*R2D; o->climb = asin(lim(w[2]/A.V, -1, 1))*R2D; o->vz = w[2];
  o->tail = s->tail; o->dtail = -s->dtail; o->flaperon = -s->flap; o->rudder = -s->rud; o->lef = s->lef; o->power = s->power; o->burner = ramp(s->power, 50, 100); o->nozzle = s->nozzle; o->thrust = A.T; o->drag = A.X; o->g_command = s->gcmd; o->roll_command = s->pcmd; }
EXPORT void jet_out(const JetParams *P, const JetState *s, JetOut *o) { out(P, s, 0, o); }
/* one step. G may be 0: then there is no gear and no ground, as in the film */
EXPORT void jet_step_gear(const JetParams *P, JetState *s, const JetControls *c, JetGear *G, double dt, JetOut *o) {
  s->gust[0] = c->gust_right; s->gust[1] = c->gust_up; if (G) mechanics(P, s, G, c, dt); computer(P, s, c, G, dt); engine(s, c->throttle, dt); JetState t = *s, b = *s; double k1[13], k2[13], k3[13], k4[13], d[13], n; int i;
  rates(P, &b, G, k1); add(&t, &b, k1, dt/2); rates(P, &t, G, k2); add(&t, &b, k2, dt/2); rates(P, &t, G, k3); add(&t, &b, k3, dt); rates(P, &t, G, k4); for (i = 0; i < 13; i++) d[i] = (k1[i]+2*k2[i]+2*k3[i]+k4[i])/6; add(s, &b, d, dt);
  n = sqrt(s->quat[0]*s->quat[0]+s->quat[1]*s->quat[1]+s->quat[2]*s->quat[2]+s->quat[3]*s->quat[3]); for (i = 0; i < 4; i++) s->quat[i] /= n; s->time += dt; if (o) out(P, s, G, o); }
EXPORT void jet_step(const JetParams *P, JetState *s, const JetControls *c, double dt, JetOut *o) { jet_step_gear(P, s, c, 0, dt, o); }
/* straight and level at this speed (m/s), height (m) and heading (degrees left of +Y). Gives back the throttle that holds the speed */
EXPORT double jet_trim(const JetParams *P, JetState *s, double V, double z, double heading) {
  memset(s, 0, sizeof *s); s->pos[2] = z; double al = 2, h = heading/R2D/2, th = .5, W = P->mass*G0; int i; Air A; double M[3];
  for (i = 0; i < 400; i++) { double a = al/R2D; s->vel[0] = V*cos(a); s->vel[2] = V*sin(a); forces(P, s, 0, &A, M); s->tail += .5*M[1]/(A.qb*S_*C_*.0099); s->tail = lim(s->tail, -25, 25); al += .5*(W*cos(a)+A.fz)/(A.qb*S_*.070); al = lim(al, -5, 20); s->power = lim(s->power+(W*sin(a)-A.fx)/3000, 0, 100); }
  double a = al/R2D/2; s->quat[0] = cos(h)*cos(a); s->quat[1] = cos(h)*sin(a); s->quat[2] = sin(h)*sin(a); s->quat[3] = sin(h)*cos(a); s->gcmd = -A.fz/W; s->gi = -22.8*s->tail*lim(A.qb, 6000, 90000)/36000+(97-38)*s->gcmd; s->lefx = al; s->lef = lim(1.38*al-9.05*.7*A.m*A.m+1.45, 0, 25);
  th = s->power <= 50 ? s->power/64.94 : (s->power+117.38)/217.38; s->nozzle = s->power < 50 ? .35-.30*s->power/50 : .05+.95*pow((s->power-50)/50, .8); return th; }
EXPORT int jet_sizes(int *o) { o[0] = sizeof(JetControls)/8; o[1] = sizeof(JetParams)/8; o[2] = sizeof(JetState)/8; o[3] = sizeof(JetOut)/8; return 1; }
/* the jet standing on its wheels at x, y with this heading, engine at idle. The ground must already be in G->plane */
EXPORT void jet_park(const JetParams *P, JetState *s, JetGear *G, double x, double y, double heading) {
  int i; (void)P; memset(s, 0, sizeof *s); double h = heading/R2D/2; s->quat[0] = cos(h); s->quat[3] = sin(h); s->pos[0] = x; s->pos[1] = y; s->pos[2] = G->plane[1][0]+G->plane[1][1]*x+G->plane[1][2]*y-LEG[1][2]-.14; s->gi = 59; s->gcmd = 1; s->nozzle = .35;
  for (i = 0; i < 3; i++) { G->down[i] = 1; G->spin[i] = G->angle[i] = 0; } G->lever = 1; G->wow = 1; G->droop = 20; G->sbrake = G->steer = 0; }
/* where the parts sit in the model: out[0] centre of gravity (y); then for every wheel x, y, z of its lowest point with the leg hanging free, and its radius */
EXPORT int jet_places(double *o) { int i, k; o[0] = CGY; for (i = 0; i < 3; i++) { for (k = 0; k < 3; k++) o[1+4*i+k] = LEG[i][k]; o[4+4*i] = RAD_[i]; } return sizeof(JetGear)/8; }
