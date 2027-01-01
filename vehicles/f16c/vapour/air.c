/* Air speed at n points, caused by m straight pieces of vortex a -> b with circulation g and core radius rc (law of Biot and Savart). All in metres, m2/s, m/s */
#include <math.h>
#ifndef EXPORT
#define EXPORT
#endif
EXPORT void air(int n, const float *p, int m, const float *a, const float *b, const float *g, const float *rc, float *u) {
  for (int i = 0; i < n; i++) { float x = p[3*i], y = p[3*i+1], z = p[3*i+2], sx = 0, sy = 0, sz = 0;
    for (int k = 0; k < m; k++) {
      float ax = x-a[3*k], ay = y-a[3*k+1], az = z-a[3*k+2], bx = x-b[3*k], by = y-b[3*k+1], bz = z-b[3*k+2], lx = ax-bx, ly = ay-by, lz = az-bz;
      float cx = ay*bz-az*by, cy = az*bx-ax*bz, cz = ax*by-ay*bx, c2 = cx*cx+cy*cy+cz*cz, l2 = lx*lx+ly*ly+lz*lz, na = 1/(sqrtf(ax*ax+ay*ay+az*az)+1e-9f), nb = 1/(sqrtf(bx*bx+by*by+bz*bz)+1e-9f);
      float q = g[k]*(lx*(ax*na-bx*nb)+ly*(ay*na-by*nb)+lz*(az*na-bz*nb))/(12.5663706f*(c2+rc[k]*rc[k]*l2)+1e-12f); sx += q*cx; sy += q*cy; sz += q*cz; }
    u[3*i] = sx; u[3*i+1] = sy; u[3*i+2] = sz; } }
