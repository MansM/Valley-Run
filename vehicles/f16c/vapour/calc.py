"""Where does the water in the air condense round the F-16 in a hard turn?   python vehicles/f16c/vapour/calc.py [humidity, .6; film and game use .7]   (30 s) -> build/vapour/grid.npz: clouds for 3 to 9 g
The film draws the result with film.py, the game gets it through for_game.py, look.py shows it alone. Commands: README.md.
1. Air speed everywhere: a vortex lattice for wing, strakes and fuselage (one flat plate), sized so that it carries the weight times g; a vortex from each strake (strength: Hemsch and Luckring's formula for slender wings, 1990, written down from memory, the paper itself was not to be had: ESTIMATE). The front flaps hang down in a turn, which spreads the lift backwards. The vortices of the wing tips (made of what the outer fifth of the wing sheds) are so slender that they have a formula of their own, trail().
2. Faster air is colder (energy) and thinner (no losses). 3. What the cold air cannot hold condenses, and warms it a little. 4. Drops of 1 micrometre: a gram in a cubic metre stops 1.5 of the light per metre.
ESTIMATES: size of the vortex cores, path of the strake vortex, size of the drops. Not calculated: bursting of the strake vortex, turbulence (look.py adds it as noise), ageing of the trails."""
import numpy as np, os, sys, time
import ctypes as C; ROOT_ = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))), 'film'); sys.path.append(ROOT_); import cc; HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))), 'build', 'vapour')
T0=time.time(); rad=np.radians
def planform(x): return np.interp(x,(0,.60,1.05,1.42,4.63),(3.6,3.55,.95,-.34,-3.03)), np.full_like(x,-4.126)          # front and back edge, metres; fuselage and strakes as one flat plate
def seg(P,A,B,rc):          # speed per unit circulation of straight vortex pieces A->B at points P, with a core; P (n,3), A,B (m,3)
    r1=P[:,None]-A[None]; r2=P[:,None]-B[None]; c=np.cross(r1,r2); c2=(c**2).sum(-1); l=B-A; L2=(l**2).sum(-1); n1=np.linalg.norm(r1,axis=-1)+1e-9; n2=np.linalg.norm(r2,axis=-1)+1e-9
    k=((l[None]*(r1/n1[...,None]-r2/n2[...,None])).sum(-1))/(4*np.pi*(c2+rc**2*L2[None])); return c*k[...,None]
def air(P,rows):
    """speed at points P from groups of vortex pieces (a, b, circulation, core); the sum is done in air.c"""
    L=C.CDLL(cc.shared(HERE+'/air.c',HERE+'/cache/air')); f=lambda q:np.ascontiguousarray(q,np.float32); a,b,g,r=(f(np.concatenate([np.broadcast_to(np.atleast_1d(q[k]),(len(q[0]),)) if k>1 else q[k] for q in rows])) for k in range(4)); p=f(P); u=np.empty_like(p); ptr=lambda q:q.ctypes.data_as(C.POINTER(C.c_float)); L.air(len(p),ptr(p),len(a),ptr(a),ptr(b),ptr(g),ptr(r),ptr(u)); return u
def wing(al,M,lef=0.,NS=22,NC=10):
    b=np.sqrt(1-min(M,.85)**2); xe=4.63*np.sin(np.linspace(0,np.pi/2,NS+1)); xe=np.concatenate([-xe[:0:-1],xe]); le,te=planform(np.abs(xe)); f=np.linspace(0,1,NC+1); Y=le[:,None]+(te-le)[:,None]*f[None]; n=len(xe)-1
    q=lambda i,j,t: np.stack([xe[i],Y[i,j]+(Y[i,np.minimum(j+1,NC)]-Y[i,j])*t,0*xe[i]],-1); I,J=np.meshgrid(np.arange(n),np.arange(NC),indexing='ij'); I,J=I.ravel(),J.ravel(); A,B=q(I,J,.25),q(I+1,J,.25); C=(q(I,J,.75)+q(I+1,J,.75))/2; st=lambda P:P/np.array((1,b,1)); far=np.array((0,-200.,0))
    w=seg(st(C),st(A),st(B),.01)[...,2]+seg(st(C),st(A+far),st(A),.01)[...,2]+seg(st(C),st(B),st(B+far),.01)[...,2]; g=np.linalg.solve(w,-np.sin(al-lef*((np.abs(C[:,0])>1.42)&(J<2)))*b); return A,B,g,I,J,xe,NS,NC          # circulation per speed
def field(P,V,al,M,g_load,mass=12100.,rho=1.14,tipcore=.10,age=0.):
    A,B,g,I,J,xe,NS,NC=wing(al,M,rad(np.clip(1.38*np.degrees(al)-9.05*.7*M*M+1.45,0,25))); L=(g*(B-A)[:,0]).sum()*rho*V*V; k=g_load*mass*9.81/L; g=g*k*V          # the lattice gives the shape, the flight the size
    far=np.array((0,-200.,0)); U=np.zeros((len(P),3),np.float32); bound=[]; n=2*NS
    G=np.zeros((n+1,NC)); np.add.at(G,(I,J),-g); np.add.at(G,(I+1,J),g); G=np.cumsum(G,1); Y=lambda i,j:(A[i*NC+j] if i<n else B[(i-1)*NC+j])
    TA=[];TB=[];TG=[]; tipG=0
    for i in range(n+1):
        for j in range(NC): a=Y(i,j); b=Y(i,j+1) if j<NC-1 else a+np.array((0,-200.,0)); out=abs(a[0])>.80*4.63 and j==NC-1; (TA.append(a),TB.append(b),TG.append(0 if out else G[i,j])); tipG+=G[i,j] if out and a[0]>0 else 0
    TA,TB,TG=np.array(TA),np.array(TB),np.array(TG); rows=[(A,B,g,.12),(TA,TB,TG,.18)]
    # tip vortex: what the outer fifth of the wing sheds, rolled up behind the missile rail
    # strake vortex: Hemsch and Luckring's formula for slender wings; it grows along the strake, then keeps its strength over the wing
    c,eps=3.9,np.arctan(.85/3.9); Gs=4.63*V*c*np.tan(eps)**.8*np.tan(al)**1.2*np.cos(al); yy=np.linspace(3.5,-4.3,27); grow=np.clip((3.5-yy)/3.6,0,1); xx=np.interp(-yy,(-3.5,-.0,4.3),(.60,1.02,1.45)); zz=.04+(3.5-yy)*np.tan(al)*.55; core=.03+.035*(3.5-yy)
    for s in (1,-1): p=np.stack([s*xx,yy,zz],1); rows+=[(p[m:m+1],p[m+1:m+2],np.array([-s*Gs*-1*(grow[m]+grow[m+1])/2]),core[m]) for m in range(26)]; rows.append((p[-1:],p[-1:]+np.array([[0,-30,2.]]),np.array([s*Gs*.6]),.6))
    U=air(P,rows)
    return U+V*np.array((0,-np.cos(al),np.sin(al)),np.float32), abs(tipG)
def trail(G,s,V,T,p,RH,rho=1.14):
    """water in the vortex of a wing tip, s metres behind it: radii and g/m3. It rolls up within some metres, and its core widens as it ages (Squire's formula)"""
    Gs=G*(.25+.75*(1-np.exp(-s/7.))); rc2=.055**2+5.02*(1.5e-5+1.2e-4*Gs)*s/V; r=np.linspace(0,.6,61); return r,water_p(rho*Gs**2/(8*np.pi**2*(r**2+rc2)),T,p,RH)
def water_p(dp,T,p,RH):
    """the same from the drop in pressure"""
    es=lambda t:611.2*np.exp(17.62*(t-273.15)/(t-30.03)); w0=.622*RH*es(T)/(p-RH*es(T)); pp=np.maximum(p-dp,.25*p); t=T*(pp/p)**(1/3.5); tt=t.copy(); wl=0*t
    for _ in range(12): ws=.622*es(tt)/np.maximum(pp-es(tt),100); wl=np.clip(.5*wl+.5*np.clip(w0-ws,0,None),0,w0); tt=t+2490*wl
    return wl*pp/(287*tt)*1000
def water(U,V,T,p,RH):
    """liquid water, g/m3: temperature from the energy of the air, pressure without loss, heat of condensation given back"""
    es=lambda t:611.2*np.exp(17.62*(t-273.15)/(t-30.03)); w0=.622*RH*es(T)/(p-RH*es(T)); v2=np.minimum((U**2).sum(-1),(1.45*340)**2); t=T+(V*V-v2)/2010; t=np.maximum(t,170); pp=p*(t/T)**3.5; wl=np.zeros_like(t); tt=t.copy()
    for _ in range(12): ws=.622*es(tt)/np.maximum(pp-es(tt),100); wl=np.clip(.5*wl+.5*np.clip(w0-ws,0,None),0,w0); tt=t+2490*wl
    return wl*pp/(287*tt)*1000, t-273.15, pp
LOADS=(3.,4.,5.,6.,7.,8.,9.); ALPHA=lambda g:np.interp(g,(1,3.97,5.7,6.5,7.0,7.7,8.5),(.2,4.1,7.0,8.7,10.0,11.1,11.4)); V,M,T,P0=247.,.73,288.,93500.; h=.10          # angles of attack from the game's own flights at this speed
X,Y,Z=np.arange(0,5.2,h),np.arange(-6.2,4.2,h),np.arange(-.3,2.1,h)
def one(a):
    g,RH=a; P=np.stack(np.meshgrid(X,Y,Z,indexing='ij'),-1).reshape(-1,3).astype(np.float32); U,tip=field(P,V,rad(ALPHA(g)),M,g); W,t,pp=water(U,V,T,P0,RH); return W.reshape(len(X),len(Y),len(Z)).astype(np.float32),tip,t.min()
if __name__=='__main__':
    from concurrent.futures import ProcessPoolExecutor
    RH=float(sys.argv[1]) if len(sys.argv)>1 else .6
    cc.shared(HERE+'/cloud.c',HERE+'/cache/cloud'); cc.shared(HERE+'/air.c',HERE+'/cache/air')          # once, before several processes want it
    with ProcessPoolExecutor(4) as ex: R=list(ex.map(one,[(g,RH) for g in LOADS]))
    os.makedirs(OUT,exist_ok=True); np.savez_compressed(OUT+'/grid.npz',W=np.array([r[0] for r in R]),tip=np.array([r[1] for r in R]),g=LOADS,X=X,Y=Y,Z=Z,RH=RH)
    for g,r in zip(LOADS,R): n=[next((k for k,w in zip(*trail(r[1],float(s),V,T,P0,RH)) if w<.1),.6)*2 for s in (1,5,15,40,80,150)]; print('%.0f g: cloud of %.1f m3, most water %.1f g/m3, coldest %.0f C; tip vortex %.0f m2/s, trail thick (m) after 1, 5, 15, 40, 80, 150 m:'%(g,(r[0]>.2).sum()*h**3*2,r[0].max(),r[2],r[1]),' '.join('%.2f'%v for v in n))
    print('%.0f s'%(time.time()-T0))
