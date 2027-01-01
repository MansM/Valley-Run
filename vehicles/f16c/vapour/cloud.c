/* One picture of the cloud on a fine grid: the calculated water (G), torn by swirls that race along with the air, summed over the time the shutter is open, as a camera does it; and the trails of the wing tips. Lengths in metres, axes of the jet */
#include <math.h>
#include <string.h>
#ifndef EXPORT
#define EXPORT
#endif
#define DRIFT .012f          /* the trails: 3 m/s at 247 m/s */
#define CALM .012f           /* large shapes: 3 m/s */
#define QUICK .030f          /* lumps: 7 m/s */
#define FAST .075f           /* streaks: 18 m/s */
static inline float vn(const float *L, float x, float y, float z) {          /* soft random field on a lattice of 64 that repeats */
  float fx = floorf(x), fy = floorf(y), fz = floorf(z); int i = (int)fx & 63, j = (int)fy & 63, k = (int)fz & 63, i1 = (i+1)&63, j1 = (j+1)&63, k1 = (k+1)&63; x -= fx; y -= fy; z -= fz; x = x*x*(3-2*x); y = y*y*(3-2*y); z = z*z*(3-2*z);
#define A(a,b,c) L[((a)*64+(b))*64+(c)]
  float p = A(i,j,k)+(A(i1,j,k)-A(i,j,k))*x, q = A(i,j1,k)+(A(i1,j1,k)-A(i,j1,k))*x, r = A(i,j,k1)+(A(i1,j,k1)-A(i,j,k1))*x, s = A(i,j1,k1)+(A(i1,j1,k1)-A(i,j1,k1))*x; p += (q-p)*y; r += (s-r)*y; return p+(r-p)*z; }
static inline float grid(const float *G, const int *n, const float *o, float h, float x, float y, float z) {
  x = (x-o[0])/h; y = (y-o[1])/h; z = (z-o[2])/h; if (y < 0 || z < -.5f || x > n[0]-1.01f || y > n[1]-1.01f || z > n[2]-1.01f) return 0; if (x < 0) x = 0; if (z < 0) z = 0; int i = (int)x, j = (int)y, k = (int)z; x -= i; y -= j; z -= k;
#define B(a,b,c) G[((a)*n[1]+(b))*n[2]+(c)]
  float p = B(i,j,k)+(B(i+1,j,k)-B(i,j,k))*x, q = B(i,j+1,k)+(B(i+1,j+1,k)-B(i,j+1,k))*x, r = B(i,j,k+1)+(B(i+1,j,k+1)-B(i,j,k+1))*x, s = B(i,j+1,k+1)+(B(i+1,j+1,k+1)-B(i,j+1,k+1))*x; p += (q-p)*y; r += (s-r)*y; return p+(r-p)*z; }
/* m: size, o: first corner, d: steps of the result; near: G widened, to skip empty places; rise: how far the bent wing is up; far: way flown, open: way flown while the shutter is open, subs: parts of it; rough, fine: strength of the big shapes and of the racing streaks; tr: per side and row x, z of the trail, its age in metres, and 61 values of water every cm from its middle */
EXPORT void cloud(const int *m, const float *o, const float *d, const float *G, const float *near, const int *n, const float *go, float h, const float *rise, const float *L, float far, float open, int subs, float rough, float fine, const float *tr, float *W) {
  const int N = 64*64*64; memset(W, 0, sizeof(float)*(size_t)m[0]*m[1]*m[2]);
  for (int i = 0; i < m[0]; i++) for (int j = 0; j < m[1]; j++) { float x = o[0]+i*d[0], y = o[1]+j*d[1], up = rise[i*m[1]+j];
    for (int k = 0; k < m[2]; k++) { float z = o[2]+k*d[2], zz = z-up, sum = 0; 
      if (zz > -.03f && grid(near, n, go, h, fabsf(x), y, zz) > .01f) { float g = (2.6f-y)/4.5f, big; g = (g < .10f ? .10f : g > 1.35f ? 1.35f : g)*rough; float c = y+CALM*far, m = y+QUICK*far;          /* three layers, each with its own speed. Large shapes change slowly: where big spots go bright and dark 4 to 25 times a second, the eye sees flashing (the owner did, at 21 m/s). Lumps of a hand's width run back at 7 m/s, fine streaks at 18 m/s: from picture to picture a third of their length, so the eye can follow them and sees the air stream. The air itself is faster than that (200 m/s and more), no eye can follow it */
        big = .075f*vn(L+5*N, x/.9f, c/2.6f, zz/.7f)+.045f*vn(L+2*N, x/.38f, c/1.3f, zz/.32f); float bx = .060f*vn(L, x/.50f, c/1.7f, zz/.45f)+.030f*vn(L+4*N, x/.24f, m/1.0f, zz/.2f), body = 1+.32f*vn(L+3*N, x/.42f, c/1.5f, zz/.34f)+.18f*vn(L+N, x/.2f, m/.95f, zz/.17f); big *= 7*g; bx *= 7*g;
        for (int s = 0; s < subs; s++) { float a = y+FAST*(far+open*(s+.5f)/subs), dx = fine*(.24f*vn(L, x/.17f, a/.95f, zz/.15f)+.13f*vn(L+N, x/.085f, a/.70f, zz/.075f)), dz = fine*(.22f*vn(L+2*N, x/.17f, a/.95f, zz/.15f)+.12f*vn(L+4*N, x/.085f, a/.70f, zz/.075f));
          float q = grid(G, n, go, h, fabsf(x+bx+dx*g), y+bx*1.5f, zz+big+dz*g), t = body+.30f*vn(L+4*N, x/.13f, a/.90f, zz/.12f)+.18f*vn(L+5*N, x/.075f, a/.65f, zz/.07f); sum += t > 0 ? q*t : 0; }
        float e = (zz+.03f)/.07f; sum *= (e < 1 ? e : 1)/subs; }
      if (tr) for (int s = 0; s < 2; s++) { const float *T = tr+((size_t)s*m[1]+j)*64; if (T[2] < 0) continue; float q = 0, w = T[2]/14; if (w > 1) w = 1; if (fabsf(x-T[0]) > .8f || fabsf(z-T[1]) > .8f) continue;
        for (int u = 0; u < subs; u++) { float c = y+DRIFT*far, ex = x-T[0]+w*(.07f*vn(L+N, s*9.f, c/5, .5f)+.03f*vn(L, x/.2f, c/1.4f, z/.2f)), ez = z-T[1]+w*(.07f*vn(L+2*N, s*9.f, c/5, .5f)+.03f*vn(L+4*N, x/.2f, c/1.4f, z/.2f)), r = sqrtf(ex*ex+ez*ez)*100; if (r < 59) { int b = (int)r; float v = T[3+b]+(T[4+b]-T[3+b])*(r-b), t = .8f+.55f*vn(L+3*N, x/.15f, c/1.8f, z/.15f); q += t > 0 ? v*t : 0; } }
        q /= subs; if (q > sum) sum = q; }
      W[((size_t)i*m[1]+j)*m[2]+k] = sum < .02f ? 0 : sum; } } }
