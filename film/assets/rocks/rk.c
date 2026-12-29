// Noise, stone rasteriser and settling routines used by rocks.py. gcc -O3 -march=native -ffast-math -fopenmp -shared -fPIC
#include <math.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
typedef float F; typedef int64_t L;
static inline uint32_t H3(int x,int y,int z,uint32_t s){uint32_t h=s*374761393u+(uint32_t)x*668265263u+(uint32_t)y*2147483647u+(uint32_t)z*1274126177u;h=(h^(h>>13))*1274126177u;h^=h>>16;h*=2246822519u;return h^(h>>13);}
static inline int md(int a,int p){if(p<=0)return a;a%=p;return a<0?a+p:a;}
static inline F R(uint32_t h){return (h&0xffffff)/16777215.f;}
static inline F gr(uint32_t h,F x,F y,F z){int k=h&15;F u=k<8?x:y,v=k<4?y:(k==12||k==14?x:z);return ((k&1)?-u:u)+((k&2)?-v:v);}
static inline F fade(F t){return t*t*t*(t*(t*6-15)+10);}
static inline F perl(F x,F y,F z,int px,int py,uint32_t s){
  int X=(int)floorf(x),Y=(int)floorf(y),Z=(int)floorf(z);F a=x-X,b=y-Y,c=z-Z,u=fade(a),v=fade(b),w=fade(c);
  int X0=md(X,px),X1=md(X+1,px),Y0=md(Y,py),Y1=md(Y+1,py);
  #define G(i,j,k,I,J) gr(H3(I,J,Z+k,s),a-i,b-j,c-k)
  F x00=G(0,0,0,X0,Y0)+(G(1,0,0,X1,Y0)-G(0,0,0,X0,Y0))*u,x10=G(0,1,0,X0,Y1)+(G(1,1,0,X1,Y1)-G(0,1,0,X0,Y1))*u;
  F x01=G(0,0,1,X0,Y0)+(G(1,0,1,X1,Y0)-G(0,0,1,X0,Y0))*u,x11=G(0,1,1,X0,Y1)+(G(1,1,1,X1,Y1)-G(0,1,1,X0,Y1))*u;
  F y0=x00+(x10-x00)*v,y1=x01+(x11-x01)*v;return y0+(y1-y0)*w;}
// fbm; mode 0 plain, 1 ridged (0..1 high on ridges), 2 billow
EXPORT void fbm(L n,const F*p,F f,int oc,F gain,int mode,int perx,int pery,int seed,F*out){
  #pragma omp parallel for schedule(static)
  for(L i=0;i<n;i++){F x=p[3*i]*f,y=p[3*i+1]*f,z=p[3*i+2]*f,a=1,t=0,s=0;int px=perx,py=pery;
    for(int o=0;o<oc;o++){F v=perl(x,y,z,px,py,seed+o*131);if(mode==1){v=1-fabsf(v)*1.7f;v*=v;}else if(mode==2)v=fabsf(v)*1.6f;s+=a*v;t+=a;a*=gain;x*=2;y*=2;z=z*2+3.7f;px*=2;py*=2;}
    out[i]=s/t;}}
// cellular noise: F1, F2, cell random
EXPORT void worley(L n,const F*p,F f,F jit,int perx,int pery,int seed,F*F1,F*F2,F*id){
  #pragma omp parallel for schedule(static)
  for(L i=0;i<n;i++){F x=p[3*i]*f,y=p[3*i+1]*f,z=p[3*i+2]*f;int X=(int)floorf(x),Y=(int)floorf(y),Z=(int)floorf(z);F a=9,b=9;uint32_t c=0;
    for(int k=-1;k<2;k++)for(int j=-1;j<2;j++)for(int q=-1;q<2;q++){uint32_t h=H3(md(X+q,perx),md(Y+j,pery),Z+k,seed);F dx=X+q+.5f+(R(h)-.5f)*jit-x,dy=Y+j+.5f+(R(h*7919u+13u)-.5f)*jit-y,dz=Z+k+.5f+(R(h*104729u+7u)-.5f)*jit-z,d=dx*dx+dy*dy+dz*dz;if(d<a){b=a;a=d;c=h;}else if(d<b)b=d;}
    F1[i]=sqrtf(a);F2[i]=sqrtf(b);id[i]=R(c*2654435761u+99u);}}
// raster triangles straight down onto a W x W tile that wraps. v = x,y in pixels, z in metres; nr = normals; tid = stone id per triangle
EXPORT void raster(L nt,const F*v,const F*nr,const int*tr,const int*tid,int W,int wrap,F*h,int*id,F*nx,F*ny){
  for(L t=0;t<nt;t++){const int*q=tr+3*t;const F*A=v+3*q[0],*B=v+3*q[1],*C=v+3*q[2];
    F ar=(B[0]-A[0])*(C[1]-A[1])-(B[1]-A[1])*(C[0]-A[0]);if(ar<=1e-9f)continue;F ia=1/ar;
    int x0=(int)ceilf(fminf(A[0],fminf(B[0],C[0]))),x1=(int)floorf(fmaxf(A[0],fmaxf(B[0],C[0]))),y0=(int)ceilf(fminf(A[1],fminf(B[1],C[1]))),y1=(int)floorf(fmaxf(A[1],fmaxf(B[1],C[1])));
    if(!wrap){if(x0<0)x0=0;if(y0<0)y0=0;if(x1>=W)x1=W-1;if(y1>=W)y1=W-1;}
    const F*a=nr+3*q[0],*b=nr+3*q[1],*c=nr+3*q[2];
    for(int y=y0;y<=y1;y++)for(int x=x0;x<=x1;x++){F w0=((B[0]-x)*(C[1]-y)-(B[1]-y)*(C[0]-x))*ia,w1=((C[0]-x)*(A[1]-y)-(C[1]-y)*(A[0]-x))*ia,w2=1-w0-w1;if(w0<-1e-5f||w1<-1e-5f||w2<-1e-5f)continue;
      F z=w0*A[2]+w1*B[2]+w2*C[2];int X=wrap?md(x,W):x,Y=wrap?md(y,W):y;L i=(L)Y*W+X;if(z>h[i]){h[i]=z;id[i]=tid[t];nx[i]=w0*a[0]+w1*b[0]+w2*c[0];ny[i]=w0*a[1]+w1*b[1]+w2*c[1];}}}}
// drop stones onto a height field one after another. Each stone: footprint of S x S cells with bottom and top (NaN-free: empty cells have top < -1e8). Tries K spots, keeps the lowest, then slides downhill.
static F rest(const F*H,int W,const F*bo,const F*to,int S,int px,int py,int wrap,F zlim){F m=-1e9f;for(int j=0;j<S;j++)for(int i=0;i<S;i++){if(to[j*S+i]<-1e8f)continue;int X=px+i,Y=py+j;if(wrap){X=md(X,W);Y=md(Y,W);}else if(X<0||Y<0||X>=W||Y>=W)return 1e9f;F d=H[(L)Y*W+X]-bo[j*S+i];if(d>m){m=d;if(m>zlim)return 1e9f;}}return m;}
EXPORT void drop(F*Hf,int W,int wrap,const F*mask,L ns,const int*S,const L*off,const F*bot,const F*top,int K,int slide,int seed,const F*sink,F*outx,F*outy,F*outz){
  uint32_t r=seed*7919u+17u;
  #define RN (r^=r<<13,r^=r>>17,r^=r<<5,r)
  for(L s=0;s<ns;s++){int n=S[s];const F*bo=bot+off[s],*to=top+off[s];F bz=1e9f;int bx=0,by=0;
    for(int k=0;k<K;k++){int x=RN%W-n/2,y=RN%W-n/2;if(mask){int cx=md(x+n/2,W),cy=md(y+n/2,W);if(R(RN)>mask[(L)cy*W+cx])continue;}F z=rest(Hf,W,bo,to,n,x,y,wrap,bz);if(z<bz){bz=z;bx=x;by=y;}}
    if(bz>1e8f){outz[s]=-1e9f;continue;}
    for(int q=0;q<slide;q++){int gx=0,gy=0;F g=bz-1e-5f;int st=1+(q<slide/2);for(int j=-1;j<2;j++)for(int i=-1;i<2;i++)if(i||j){F z=rest(Hf,W,bo,to,n,bx+i*st,by+j*st,wrap,g);if(z<g){g=z;gx=i*st;gy=j*st;}}if(!gx&&!gy)break;bx+=gx;by+=gy;bz=g;}
    F zz=bz-sink[s];for(int j=0;j<n;j++)for(int i=0;i<n;i++)if(to[j*n+i]>-1e8f){int X=bx+i,Y=by+j;if(wrap){X=md(X,W);Y=md(Y,W);}else if(X<0||Y<0||X>=W||Y>=W)continue;F t=zz+to[j*n+i];L c=(L)Y*W+X;if(t>Hf[c])Hf[c]=t;}
    outx[s]=bx+n*.5f;outy[s]=by+n*.5f;outz[s]=zz;}}
// grains and needles: capsules lying on the surface. p = x,y (px), angle, half length (px), radius (px), z bump scale(m per px), lift
EXPORT void capsules(L n,const F*p,int W,F mpp,F*h,int*id,F*nx,F*ny,int id0,int follow){
  for(L s=0;s<n;s++){const F*q=p+7*s;F c=cosf(q[2]),d=sinf(q[2]),l=q[3],r=q[4],bend=q[5];int e=(int)ceilf(l+r+fabsf(bend)*l+1);int X0=(int)floorf(q[0]),Y0=(int)floorf(q[1]);
    F z0=follow?h[(L)md(Y0,W)*W+md(X0,W)]:0;
    for(int j=-e;j<=e;j++)for(int i=-e;i<=e;i++){F x=X0+i-q[0],y=Y0+j-q[1],u=x*c+y*d,w=-x*d+y*c;F t=u/l;if(fabsf(t)<1)w-=bend*l*(t*t-.33f);F uu=fabsf(u)>l?fabsf(u)-l:0;F rr=r*(1-.35f*fabsf(t<1&&t>-1?t:1));F d2=(uu*uu+w*w)/(rr*rr);if(d2>=1)continue;
      F k=sqrtf(1-d2);L a=(L)md(Y0+j,W)*W+md(X0+i,W);F z=(follow==1?.5f*(z0+h[a]):follow==2?h[a]:0)+(k*rr+q[6])*mpp;if(z>h[a]||follow==2){h[a]=z;id[a]=id0+(int)s;F wx=-w/rr,ux=(u>l?1:u<-l?-1:0)*uu/rr;nx[a]=ux*c+wx*d*1.f;ny[a]=ux*d-wx*c;}}}}
