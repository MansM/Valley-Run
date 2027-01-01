"""Does the vapour flash? The eye is most sensitive to light that changes 4 to 25 times a second. For every place of the cloud: how strongly does its thickness change in that range, in percent of the mean. What flashes are LARGE SPOTS, 40 cm across: the owner (1 January 2027) called 3.3 to 4.9 % too flashing, 1.9 to 2.3 % somewhat better, .5 % too slow. Fine streaks may change much more, they stream.
  python vehicles/f16c/vapour/calm.py <folder with pictures> <first> <last> ...          pictures of film.py
  python vehicles/f16c/vapour/calm.py cloud <scene> <first> <last>                        straight from the calculation, without Blender's pictures, from behind and from above (half a minute)"""
import sys, os, numpy as np
from concurrent.futures import ThreadPoolExecutor as Pool
HERE=os.path.dirname(os.path.abspath(__file__)); R=os.path.dirname(os.path.dirname(os.path.dirname(HERE)))+'/'
def flashing(A):          # pictures x places, thickness 0..1
    A=A.reshape(len(A),-1).astype(np.float32); A=A[:,A.mean(0)>.08]; n=len(A); q=np.linspace(-1,1,n)[:,None]; B=A-A.mean(0)-q*((A*q).sum(0)/(q*q).sum()); F=np.fft.rfft(B*np.hanning(n)[:,None]*1.633,axis=0); f=np.fft.rfftfreq(n,1/60); P=2*np.abs(F)**2/n**2
    band=lambda a,b:100*np.sqrt(P[(f>=a)&(f<b)].sum(0)).mean()/A.mean(); return band(4,25),band(25,31),band(.5,4)
def pictures(d,a,b):
    from PIL import Image
    with Pool(8) as p: return np.stack(list(p.map(lambda n:np.asarray(Image.open(f'{d}/{n:05d}.png').resize((480,201),Image.BOX))[...,3]/255.,range(a,b+1))))
def cloud(scene,a,b):
    import types; [sys.modules.setdefault(m,types.ModuleType(m)) for m in ('bpy','openvdb','mathutils')]; sys.modules['mathutils'].Vector=sys.modules['mathutils'].Matrix=None          # only the calculation is needed, not Blender
    sys.argv=['film.py','--',scene,str(a),str(b)]; s=open(HERE+'/film.py',encoding='utf-8').read(); ns={'__file__':HERE+'/film.py'}; exec(compile(s[:s.index('bpy.ops.wm.open_mainfile')],'film.py','exec'),ns); see=lambda W,ax,h:1-np.exp(-1.5*W.sum(ax)*h)
    global ns_h; ns_h=ns['Hx'],ns['Hy'],ns['Hz']; j=int(np.searchsorted(ns['y'],-7.4))          # without the trails
    def one(p): W=ns['cloud'](ns['film'][p]); return see(W[:,j:],1,ns['Hy']),see(W[:,j:],2,ns['Hz']),None
    with Pool(5) as p: Q=list(p.map(one,range(a,b+1)))
    return np.stack([q[0] for q in Q]),np.stack([q[1] for q in Q]),Q
if __name__=='__main__':
    from scipy.ndimage import gaussian_filter as soft
    spots=lambda A,s:np.stack([soft(q,s) for q in A])          # seen in spots of about 40 cm: that is what flashes; finer things stream
    say=lambda n,A,s=10:print('%-44s LARGE SPOTS 4-25 times a second %4.1f %% (owner: 3.3 to 4.9 too flashing, 0.5 too slow)'%(n,flashing(spots(A,s))[0]))or print('%-44s changes 4-25 times a second by %4.1f %%, faster by %4.1f %%, slower by %4.1f %%'%((n,)+flashing(A)))
    if sys.argv[1]=='cloud': r,o,Q=cloud(sys.argv[2],int(sys.argv[3]),int(sys.argv[4])); say('from behind',r,(.4/ns_h[0],.4/ns_h[2])); say('from above',o,(.4/ns_h[0],.4/ns_h[1]))
    else:
        for d,a,b in zip(sys.argv[1::3],map(int,sys.argv[2::3]),map(int,sys.argv[3::3])): say(f'{d} {a}-{b}',pictures(d,a,b))
