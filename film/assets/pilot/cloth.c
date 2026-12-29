#include <math.h>
#include <stdlib.h>
#include <string.h>
static float samp(const float*D,const int*n,const float*o,float h,const float*p,float*g){
  float q[3];int i[3];for(int k=0;k<3;k++){q[k]=(p[k]-o[k])/h;if(q[k]<0)q[k]=0;if(q[k]>n[k]-1.001f)q[k]=n[k]-1.001f;i[k]=(int)q[k];q[k]-=i[k];}
  long sx=(long)n[1]*n[2],sy=n[2];const float*c=D+i[0]*sx+i[1]*sy+i[2];float x=q[0],y=q[1],z=q[2];
  float a00=c[0]*(1-z)+c[1]*z,a01=c[sy]*(1-z)+c[sy+1]*z,a10=c[sx]*(1-z)+c[sx+1]*z,a11=c[sx+sy]*(1-z)+c[sx+sy+1]*z;
  float b0=a00*(1-y)+a01*y,b1=a10*(1-y)+a11*y;
  g[0]=(b1-b0)/h;g[1]=((a01-a00)*(1-x)+(a11-a10)*x)/h;
  float d0=(c[1]-c[0])*(1-y)+(c[sy+1]-c[sy])*y,d1=(c[sx+1]-c[sx])*(1-y)+(c[sx+sy+1]-c[sx+sy])*y;g[2]=(d0*(1-x)+d1*x)/h;
  return b0*(1-x)+b1*x;}
EXPORT void cloth(float*x,float*w,int nv,int*E,float*r,int ne,int*B,float*rb,int nb,float*D,int*n,float*o,float h,float*dmin,float*dmax,float*g,int steps,int iters,float kb,float comp,float dt,float damp,float fric){
  float*p=malloc(12l*nv),*v=calloc(3l*nv,4);
  for(int s=0;s<steps;s++){
    memcpy(p,x,12l*nv);
    for(int i=0;i<nv;i++)if(w[i]>0)for(int k=0;k<3;k++){v[3*i+k]+=g[k]*dt;x[3*i+k]+=v[3*i+k]*dt;}
    for(int it=0;it<iters;it++){
      for(int pass=0;pass<2;pass++){int m=pass?nb:ne;int*Q=pass?B:E;float*R=pass?rb:r;
        for(int e=0;e<m;e++){int a=Q[2*e]*3,b=Q[2*e+1]*3;float wa=w[Q[2*e]],wb=w[Q[2*e+1]],ws=wa+wb;if(ws<=0)continue;
          float d0=x[a]-x[b],d1=x[a+1]-x[b+1],d2=x[a+2]-x[b+2],l=sqrtf(d0*d0+d1*d1+d2*d2)+1e-9f,c=(l-R[e])/l/ws;
          c*=pass?(l<R[e]?kb:kb*.3f):(l<R[e]?comp:1.f);
          x[a]-=wa*c*d0;x[a+1]-=wa*c*d1;x[a+2]-=wa*c*d2;x[b]+=wb*c*d0;x[b+1]+=wb*c*d1;x[b+2]+=wb*c*d2;}}
      for(int i=0;i<nv;i++){if(w[i]<=0)continue;float G[3],d=samp(D,n,o,h,x+3*i,G),t=0;if(d<dmin[i])t=dmin[i]-d;else if(d>dmax[i])t=(dmax[i]-d)*.5f;if(t==0)continue;
        float gg=G[0]*G[0]+G[1]*G[1]+G[2]*G[2];if(gg<.05f)gg=.05f;t/=gg;for(int k=0;k<3;k++)x[3*i+k]+=t*G[k];
        if(it==iters-1&&d<dmin[i]*1.2f)for(int k=0;k<3;k++)x[3*i+k]+=(p[3*i+k]-x[3*i+k])*fric;}}
    for(int i=0;i<3*nv;i++){v[i]=(x[i]-p[i])/dt*(1-damp);if(v[i]>1.5f)v[i]=1.5f;if(v[i]<-1.5f)v[i]=-1.5f;}
  }
  free(p);free(v);}
