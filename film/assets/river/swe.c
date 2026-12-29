/* 2-D shallow-water solver for the valley river.
   Finite volume on a body-fitted grid of quads, WORLD-space momentum (so bend curvature and superelevation come out by themselves).
   MUSCL (van Leer) + HLLC, hydrostatic reconstruction (Audusse, well balanced, positive), SSP-RK2, semi-implicit Manning friction,
   depth-averaged eddy viscosity (Elder + Smagorinsky), transported turbulent kinetic energy k, whitewater f1 and residual foam f2.
   usage: swe grid.bin state_in|- state_out T cfl Q [avgT] [mean_out] [snapdt snapprefix]                                                   */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#ifdef _OPENMP
#include <omp.h>
#else                       /* no OpenMP (the zig compiler on Windows): one thread */
#include <time.h>
static int omp_get_num_threads(void){ return 1; } static int omp_get_thread_num(void){ return 0; }
static double omp_get_wtime(void){ return (double)clock()/CLOCKS_PER_SEC; }
#endif
#ifdef _WIN32
#include <malloc.h>
#define aligned_alloc(a,n) _aligned_malloc((n),(a))
#define aligned_free _aligned_free      /* plain free() on this memory corrupts the heap on Windows */
#else
#define aligned_free free
#endif
#define G 9.81f
#define HD 1e-3f
#ifdef __SSE2__
#include <xmmintrin.h>
#endif
typedef float F;
/* both compilers must be able to run the inner loops on 8 numbers at once, or this takes ten times as long */
#ifdef __clang__
#define IVDEP _Pragma("clang loop vectorize(assume_safety) interleave(enable)")
#else
#define IVDEP _Pragma("GCC ivdep")
#endif
static inline F cube(F x){ int i; memcpy(&i,&x,4); i=i/3+0x2a5137a0; F y; memcpy(&y,&i,4); y=(2.f*y+x/(y*y))*(1.f/3.f); y=(2.f*y+x/(y*y))*(1.f/3.f); return (2.f*y+x/(y*y))*(1.f/3.f); }   /* cube root of x > 0 */
static int NI,NJ; static long N;
#define AL(n) ((F*)aligned_alloc(64,(((size_t)(n))*4+127)/64*64))
static F *zb,*mn,*ar,*ix,*iy,*il,*jx,*jy,*jl,*di,*dj;           /* geometry */
static F *h,*hu,*hv,*k,*f1,*f2, *eta,*u,*v,*nu, *H0,*U0,*V0,*K0,*A0,*B0;
static F *mh,*mu,*mv,*mk,*m1,*m2,*me2; 
static double Qin; static F ZOUT=-1e9f; static F TAU1=3.f,TAU2=40.f;
static inline F mx(F a,F b){return a>b?a:b;} static inline F mi(F a,F b){return a<b?a:b;}
static inline F vl(F a,F b){F p=mx(a*b,0.f); F s=a+b; return 2.f*p*s/(s*s+1e-20f);}
/* flux through one row of faces. L/R cell rows given with their outer neighbours LL,RR. stride-1 in j */
typedef struct {F *m,*xl,*yl,*xr,*yr,*k,*a,*b;} Row;
#define FACEBODY(cL,cR,cLL,cRR,nx,ny,len,dist,o) { \
  F hl=h[cL],hr=h[cR],hll=h[cLL],hrr=h[cRR]; \
  F wl=((hl>HD)&(hll>HD)&(hr>HD))?.5f:0.f, wr=((hr>HD)&(hrr>HD)&(hl>HD))?.5f:0.f; \
  F el=eta[cL],er=eta[cR]; \
  F hL=hl+wl*vl(hl-hll,hr-hl), hR=hr-wr*vl(hr-hl,hrr-hr); \
  F eL=el+wl*vl(el-eta[cLL],er-el), eR=er-wr*vl(er-el,eta[cRR]-er); \
  F uL=u[cL]+wl*vl(u[cL]-u[cLL],u[cR]-u[cL]), uR=u[cR]-wr*vl(u[cR]-u[cL],u[cRR]-u[cR]); \
  F vL=v[cL]+wl*vl(v[cL]-v[cLL],v[cR]-v[cL]), vR=v[cR]-wr*vl(v[cR]-v[cL],v[cRR]-v[cR]); \
  F zL=eL-hL,zR=eR-hR,zs=mx(zL,zR); F a=mx(0.f,eL-zs),b=mx(0.f,eR-zs); \
  F qL=uL*nx+vL*ny,qR=uR*nx+vR*ny,tL=-uL*ny+vL*nx,tR=-uR*ny+vR*nx; \
  F ca=sqrtf(G*a),cb=sqrtf(G*b); F us=.5f*(qL+qR)+ca-cb, cs=.5f*(ca+cb)+.25f*(qL-qR); cs=mx(cs,0.f); \
  F sL=a>HD? mi(qL-ca,us-cs):qR-2.f*cb, sR=b>HD? mx(qR+cb,us+cs):qL+2.f*ca; \
  F sl=mi(sL,0.f), sr=mx(sR,0.f), dn=sr-sl, id=dn>1e-6f?1.f/dn:0.f; \
  F ma=a*qL, mb=b*qR, pa=.5f*G*a*a, pb=.5f*G*b*b; \
  F fm=(sr*ma-sl*mb+sl*sr*(b-a))*id, fn=(sr*(ma*qL+pa)-sl*(mb*qR+pb)+sl*sr*(mb-ma))*id; \
  F up=fm>=0.f?1.f:0.f; F ft=fm*(up*tL+(1.f-up)*tR); \
  F hf=mi(hl,hr), nf=.5f*(nu[cL]+nu[cR])*hf/dist; F du=nf*(u[cR]-u[cL]), dv=nf*(v[cR]-v[cL]); \
  F gx=fn*nx-ft*ny-du, gy=fn*ny+ft*nx-dv; \
  F cl=.5f*G*(hL*hL-a*a+(hL+hl)*(zL-zb[cL])), cr=.5f*G*(hR*hR-b*b+(hR+hr)*(zR-zb[cR])); \
  r->m[o]=fm*len; r->xl[o]=(gx+cl*nx)*len; r->yl[o]=(gy+cl*ny)*len; r->xr[o]=(gx+cr*nx)*len; r->yr[o]=(gy+cr*ny)*len; \
  F kl=k[cL]+wl*vl(k[cL]-k[cLL],k[cR]-k[cL]), kr=k[cR]-wr*vl(k[cR]-k[cL],k[cRR]-k[cR]); \
  F al=f1[cL]+wl*vl(f1[cL]-f1[cLL],f1[cR]-f1[cL]), ar_=f1[cR]-wr*vl(f1[cR]-f1[cL],f1[cRR]-f1[cR]); \
  F bl=f2[cL]+wl*vl(f2[cL]-f2[cLL],f2[cR]-f2[cL]), br=f2[cR]-wr*vl(f2[cR]-f2[cL],f2[cRR]-f2[cR]); \
  r->k[o]=(fm*(up*kl+(1.f-up)*kr)-nf*(k[cR]-k[cL]))*len; r->a[o]=(fm*(up*al+(1.f-up)*ar_)-.5f*nf*(f1[cR]-f1[cL]))*len; r->b[o]=(fm*(up*bl+(1.f-up)*br)-.3f*nf*(f2[cR]-f2[cL]))*len; }
static void faces_i(int i, Row* restrict r){ long c=(long)i*NJ;
  IVDEP
  for(int j=2;j<NJ-2;j++){ long R_=c+j,L_=R_-NJ,LL=L_-NJ,RR=R_+NJ; FACEBODY(L_,R_,LL,RR,ix[R_],iy[R_],il[R_],di[R_],j) } }
static void faces_j(int i, Row* restrict r){ long c=(long)i*NJ;
  IVDEP
  for(int j=2;j<NJ-1;j++){ long R_=c+j,L_=R_-1,LL=L_-1,RR=R_+1; FACEBODY(L_,R_,LL,RR,jx[R_],jy[R_],jl[R_],dj[R_],j) } }
static void inflow(Row* r){ /* prescribed discharge through face row i=2 */
  double s=0; long c=2L*NJ; for(int j=2;j<NJ-2;j++) s+=pow(mx(h[c+j]-.05f,0),5./3)*il[c+j];
  for(int j=2;j<NJ-2;j++){ long R_=c+j; F q=Qin*pow(mx(h[R_]-.05f,0),5./3)/s, H=h[R_], w=H>.05f?q/H:0.f, L=il[R_]; F p=q*w+.5f*G*H*H;
    r->m[j]=q*L; r->xl[j]=r->xr[j]=p*ix[R_]*L; r->yl[j]=r->yr[j]=p*iy[R_]*L; r->k[j]=q*L*k[R_]; r->a[j]=0; r->b[j]=q*L*.05f; } }
static void prim(){
  #pragma omp parallel for schedule(static)
  for(int i=0;i<NI;i++){ long c=(long)i*NJ;
    IVDEP
    for(int j=0;j<NJ;j++){ long q=c+j; F H=h[q]; eta[q]=H+zb[q]; F d=H*H, e=mx(d,4e-4f); F t=H>HD? 2.f*H/(d+e):0.f; u[q]=hu[q]*t; v[q]=hv[q]*t; } }
  for(int g=0;g<2;g++) for(int j=0;j<NJ;j++){ long a=(long)g*NJ+j,b=2L*NJ+j; h[a]=h[b];eta[a]=eta[b];u[a]=u[b];v[a]=v[b];k[a]=k[b];f1[a]=f1[b];f2[a]=f2[b];
    a=(long)(NI-1-g)*NJ+j;b=(long)(NI-3)*NJ+j; h[a]=h[b];eta[a]=h[b]+zb[a];u[a]=u[b];v[a]=v[b];k[a]=k[b];f1[a]=f1[b];f2[a]=f2[b]; if(ZOUT>-1e8f){h[a]=mx(ZOUT-zb[a],0.f);eta[a]=h[a]+zb[a];} } }
static F *src_k,*src_a; static double t=0;
static void visc(){ /* eddy viscosity and turbulence production from the velocity gradient */
  #pragma omp parallel for schedule(static)
  for(int i=1;i<NI-1;i++){ long c=(long)i*NJ;
    IVDEP
    for(int j=1;j<NJ-1;j++){ long q=c+j; F H=h[q]; F w=H>.02f?1.f:0.f; 
      F a=((H>.02f)&(h[q+NJ]>.02f)&(h[q-NJ]>.02f))?.5f/di[q]:0.f, b=((H>.02f)&(h[q+1]>.02f)&(h[q-1]>.02f))?.5f/dj[q]:0.f;
      F ui=(u[q+NJ]-u[q-NJ])*a,vi=(v[q+NJ]-v[q-NJ])*a,uj=(u[q+1]-u[q-1])*b,vj=(v[q+1]-v[q-1])*b;
      F ex=ix[q],ey=iy[q],fx=jx[q],fy=jy[q];
      F ux=ui*ex+uj*fx,uy=ui*ey+uj*fy,vx=vi*ex+vj*fx,vy=vi*ey+vj*fy;
      F S2=2.f*(ux*ux+vy*vy)+(uy+vx)*(uy+vx), dv=ux+vy; F U2=u[q]*u[q]+v[q]*v[q],U=sqrtf(U2);
      F hh=mx(H,.05f), ih3=1.f/cube(hh), cf=G*mn[q]*mn[q]*ih3, us=sqrtf(cf)*U; F D2=ar[q];
      nu[q]=w*mi(.10f*us*hh+.0225f*D2*sqrtf(S2),.6f);
      F comp=mx(-dv-.12f,0.f), c=sqrtf(G*hh); 
      F P=w*(nu[q]*S2+us*us*U/hh+.35f*sqrtf(D2)*c*comp*comp);
      src_k[q]=mi(P,8.f); } } }
static double cdt(F cfl){ F m=1e-9f;
  #pragma omp parallel for reduction(max:m) schedule(static)
  for(int i=2;i<NI-2;i++){ long c=(long)i*NJ; for(int j=2;j<NJ-2;j++){ long q=c+j; F H=h[q]; if(H>HD){ F cc=sqrtf(G*H),a=fabsf(u[q]*ix[q]+v[q]*iy[q]),b=fabsf(u[q]*jx[q]+v[q]*jy[q]); F s=(a+cc)/di[q]+(b+cc)/dj[q]; m=mx(m,s);} } }
  return cfl/m; }
static double outQ; static double *rowQ,*rowM;     /* exact discharge through every cross-section (face mass fluxes) */
static void stage(F dt){ prim();
  #pragma omp parallel
  { F* buf=AL(24L*NJ); memset(buf,0,24L*NJ*4); Row A,B,C; F** p=(F**)&A; for(int q=0;q<8;q++)p[q]=buf+(long)q*NJ; p=(F**)&B; for(int q=0;q<8;q++)p[q]=buf+(long)(8+q)*NJ; p=(F**)&C; for(int q=0;q<8;q++)p[q]=buf+(long)(16+q)*NJ;
    int T=omp_get_num_threads(),id=omp_get_thread_num(); int n=NI-4,a=2+(long)n*id/T,b=2+(long)n*(id+1)/T; Row *lo=&A,*hi=&B;
    /* everything reads h,u,v,...; updates go to the H0-type scratch and are copied after the barrier */
    if(a==2) inflow(lo); else faces_i(a,lo);
    for(int i=a;i<b;i++){ faces_i(i+1,hi); faces_j(i,&C); long c=(long)i*NJ;
      IVDEP
      for(int j=2;j<NJ-2;j++){ long q=c+j; F s=dt/ar[q];
        F H=h[q]+s*(lo->m[j]-hi->m[j]+C.m[j]-C.m[j+1]); H=mx(H,0.f);
        F X=hu[q]+s*(lo->xr[j]-hi->xl[j]+C.xr[j]-C.xl[j+1]), Y=hv[q]+s*(lo->yr[j]-hi->yl[j]+C.yr[j]-C.yl[j+1]);
        F w=H>HD?1.f:0.f, iH=w/mx(H,HD); F U=sqrtf(X*X+Y*Y)*iH; F hh=mx(H,.01f); F fr=1.f/(1.f+dt*G*mn[q]*mn[q]*U/(hh*cube(hh))); F cap=U>9.f?9.f/U:1.f; fr*=cap*w;
        H0[q]=H;U0[q]=X*fr;V0[q]=Y*fr;
        F kk=(h[q]*k[q]+s*(lo->k[j]-hi->k[j]+C.k[j]-C.k[j+1]))*iH, aa=(h[q]*f1[q]+s*(lo->a[j]-hi->a[j]+C.a[j]-C.a[j+1]))*iH, bb=(h[q]*f2[q]+s*(lo->b[j]-hi->b[j]+C.b[j]-C.b[j+1]))*iH;
        kk=mx(kk,0.f)+dt*src_k[q]; kk=kk/(1.f+dt*2.f*sqrtf(kk)/hh);
        /* Hirt-type entrainment: turbulent pressure must beat gravity over the eddy size L */
        F L=.033f*mx(hh,.15f), kc=G*L+7e-5f/L; F ent=mx(kk-kc,0.f)/(kc+.15f); F e=mi(ent,3.f)*w;
        F ina=1.6f*e; aa=(mx(aa,0.f)+dt*ina)/(1.f+dt*(ina+1.f/TAU1));
        F inb=.30f*aa; bb=(mx(bb,0.f)+dt*inb)/(1.f+dt*(inb+1.f/TAU2));
        K0[q]=mi(kk,6.f);A0[q]=aa;B0[q]=bb; }
      { double s=0; for(int j=2;j<NJ-2;j++) s+=hi->m[j]; rowQ[i]=s; if(i==NI-3) outQ=s; }
      Row* x=lo;lo=hi;hi=x; }
    aligned_free(buf); }
}
#define SW(a,b) {F*t_=a;a=b;b=t_;}
static void rd(FILE*f,F*p){ if(fread(p,4,N,f)!=(size_t)N){fprintf(stderr,"short read\n");exit(1);} }
static void dump(const char*fn,F**p,int n){ FILE*f=fopen(fn,"wb"); for(int i=0;i<n;i++) fwrite(p[i],4,N,f); fclose(f); }
int main(int c,char**a){ 
#ifdef __SSE2__
  _mm_setcsr(_mm_getcsr()|0x8040);     /* treat vanishingly small numbers as zero; gcc's -ffast-math does this by itself, other compilers don't, and then dry banks cost twice the time */
#endif
  if(c<7){fprintf(stderr,"args\n");return 1;}
  FILE*f=fopen(a[1],"rb"); int hd[2]; if(fread(hd,4,2,f)!=2)return 1; NI=hd[0];NJ=hd[1];N=(long)NI*NJ; double T=atof(a[4]); F cfl=atof(a[5]); Qin=atof(a[6]);
  double avT=c>7?atof(a[7]):0; const char*mf=c>8?a[8]:0; double sdt=c>9?atof(a[9]):0; const char*sp=c>10?a[10]:0;
  F** g[]={&zb,&mn,&ar,&ix,&iy,&il,&jx,&jy,&jl,&di,&dj}; for(int i=0;i<11;i++){*g[i]=AL(N); rd(f,*g[i]);} fclose(f);
  if(getenv("ZOUT")) ZOUT=atof(getenv("ZOUT")); else for(int j=0;j<NJ;j++) for(int g=0;g<2;g++) zb[(long)(NI-2+g)*NJ+j]=zb[(long)(NI-3)*NJ+j]-.006f*(g+1)*di[(long)(NI-3)*NJ+j];   /* outflow: bed carries on at 0.6 % so the exit runs at normal depth */
  F** s[]={&h,&hu,&hv,&k,&f1,&f2,&eta,&u,&v,&nu,&H0,&U0,&V0,&K0,&A0,&B0,&src_k,&mh,&mu,&mv,&mk,&m1,&m2,&me2}; for(int i=0;i<24;i++){*s[i]=AL(N); memset(*s[i],0,N*4);}
  f=fopen(a[2],"rb"); for(int i=0;i<6;i++) rd(f,*s[i]); fclose(f);
  rowQ=calloc(NI,8); rowM=calloc(NI,8);
  F *P[6]; for(int i=0;i<6;i++){P[i]=AL(N);memset(P[i],0,N*4);} long n=0; double t0=omp_get_wtime(),vin=0,vout=0,av=0,nxt=60,ns=T-avT; int sn=0; double V0t=0; for(long q=0;q<N;q++){ int i=q/NJ,j=q%NJ; if(i>1&&i<NI-2&&j>1&&j<NJ-2) V0t+=(double)h[q]*ar[q]; }
  while(t<T){ prim(); visc(); F dt=mi(cdt(cfl),.2f); if(t+dt>T)dt=T-t+1e-6;
    F*S[6]={h,hu,hv,k,f1,f2}; for(int i=0;i<6;i++) memcpy(P[i],S[i],N*4);
    stage(dt); double o1=outQ; SW(h,H0)SW(hu,U0)SW(hv,V0)SW(k,K0)SW(f1,A0)SW(f2,B0)
    stage(dt); double o2=outQ; SW(h,H0)SW(hu,U0)SW(hv,V0)SW(k,K0)SW(f1,A0)SW(f2,B0)
    F*W[6]={h,hu,hv,k,f1,f2};
    #pragma omp parallel for
    for(long q=2L*NJ;q<N-2L*NJ;q++){ F ha=P[0][q],hb=h[q],hn=.5f*(ha+hb),i=hn>HD?.5f/hn:0.f; hu[q]=.5f*(hu[q]+P[1][q]);hv[q]=.5f*(hv[q]+P[2][q]); k[q]=(ha*P[3][q]+hb*k[q])*i; f1[q]=(ha*P[4][q]+hb*f1[q])*i; f2[q]=(ha*P[5][q]+hb*f2[q])*i; h[q]=hn; } (void)W;
    t+=dt;n++; vin+=Qin*dt; vout+=.5*(o1+o2)*dt;
    if(avT>0&&t>T-avT){ av+=dt; for(int i=0;i<NI;i++) rowM[i]+=dt*rowQ[i];
      #pragma omp parallel for
      for(long q=0;q<N;q++){ mh[q]+=dt*h[q];mu[q]+=dt*hu[q];mv[q]+=dt*hv[q];mk[q]+=dt*k[q];m1[q]+=dt*f1[q];m2[q]+=dt*f2[q];me2[q]+=dt*h[q]*h[q]; } }
    if(sdt>0&&t>=ns){ char fn[400]; sprintf(fn,"%s%03d.bin",sp,sn++); F*S2[6]={h,hu,hv,k,f1,f2}; dump(fn,S2,6); ns+=sdt; }
    if(t>=nxt||t>=T){ double V=0,mxu=0; for(long q=2L*NJ;q<N-2L*NJ;q++){V+=(double)h[q]*ar[q]; F U=h[q]>.1f?hypotf(hu[q],hv[q])/h[q]:0; if(U>mxu)mxu=U;} printf("t %.0f n %ld dt %.4f out %.1f vol %.0f dV %.1f in-out %.1f umax %.2f wall %.0f\n",t,n,dt,outQ,V,V-V0t,vin-vout,mxu,omp_get_wtime()-t0); fflush(stdout); nxt+=60; if(V!=V)return 2; } }
  F*S3[6]={h,hu,hv,k,f1,f2}; dump(a[3],S3,6);
  if(avT>0&&mf){ F i=1./av; double i_=1./av; for(long q=0;q<N;q++){mh[q]*=i;mu[q]*=i;mv[q]*=i;mk[q]*=i;m1[q]*=i;m2[q]*=i;me2[q]=sqrtf(mx(me2[q]*i-mh[q]*mh[q],0));} F*M[7]={mh,mu,mv,mk,m1,m2,me2}; dump(mf,M,7); char fn[400]; sprintf(fn,"%s.Q",mf); FILE*o=fopen(fn,"w"); for(int i=2;i<NI-2;i++) fprintf(o,"%.4f\n",rowM[i]*i_); fclose(o); }
  return 0; }
