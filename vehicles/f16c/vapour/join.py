"""Lays the vapour of film.py over a filmed scene and makes a video to judge it: first A without and B with vapour, then B slowly. The letters stand on the picture.   python vehicles/f16c/vapour/join.py <scene> "<result.mp4>" <film with the sound of the whole scene> first-last [first-last ...] [--slow 3] [--old <folder in build/vapour with an earlier cloud> "<text A>" "<text B>"]
That way only for films in normal colours (SDR). For the film itself, 4K HDR:   join.py film <scene> <folder in build/vapour> <result.mp4> [first last]"""
import glob, os, subprocess, sys, numpy as np
from PIL import Image
R=os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))); FILM=len(sys.argv)>1 and sys.argv[1]=='film'; a=[q for q in sys.argv[1:] if not q.startswith('--')]; slow=int(sys.argv[sys.argv.index('--slow')+1]) if '--slow' in sys.argv else 3
if '--slow' in sys.argv: a.remove(str(slow))
old,ta,tb=(sys.argv[sys.argv.index('--old')+1:][:3] if '--old' in sys.argv else (None,'without vapour','with vapour')); a=[q for q in a if '--old' not in sys.argv or q not in (old,ta,tb)]
scene,out,sound=a[:3] if not FILM else ('','',''); parts=[tuple(map(int,q.split('-'))) for q in (a[3:] if not FILM else [])]; src='' if FILM else glob.glob(R+f'/game/Saved/Test/{scene}/*.mp4')[0]; W,H=(3840,1608) if FILM else map(int,subprocess.check_output(['ffprobe','-v','error','-select_streams','v','-show_entries','stream=width,height','-of','csv=p=0',src],text=True).strip().split(',')[:2])
step=lambda x,lo,hi:(lambda t:t*t*(3-2*t))(np.clip((x-lo)/(hi-lo),0,1))
FONT="C\\:/Windows/Fonts/segoeui.ttf"; label=lambda t:f"drawtext=fontfile='{FONT}':text='{t}':x=40:y=30:fontsize=56:fontcolor=white:box=1:boxcolor=black@.65:boxborderw=14"
def pictures(f,l,cloud):
    p=subprocess.Popen(['ffmpeg','-v','error','-i',src,'-vf',f'select=between(n\\,{f}\\,{l})','-fps_mode','passthrough','-f','rawvideo','-pix_fmt','rgb24','-'],stdout=subprocess.PIPE)
    for n in range(f,l+1):
        b=p.stdout.read(W*H*3)
        if len(b)<W*H*3: return
        bg=np.frombuffer(b,np.uint8).reshape(H,W,3).astype(np.float32)/255; v=R+f'/build/vapour/{cloud}/{n:05d}.png'
        if cloud and os.path.exists(v):
            o=np.asarray(Image.open(v).convert('RGBA'),np.float32)/255; lit=bg.max(-1); fire=step(lit,.50,.66)*step(np.arange(H)/H,.60,.68)[:,None]          # the flame shines through: it is nearer than the cloud
            al=(o[...,3]*(1-fire))[...,None]; bg=bg*(1-al)+o[...,:3]*al
        yield (np.clip(bg,0,1)*255+.5).astype(np.uint8).tobytes()
def video(f,rep,name,cloud,text):
    p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r','60','-i','-','-vf',label(text),'-c:v','libx264','-crf','15','-preset','fast','-pix_fmt','yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709',name],stdin=subprocess.PIPE)
    for q in f:
        for b in pictures(*q,cloud): [p.stdin.write(b) for _ in range(rep)]
    p.stdin.close(); p.wait()
# ---- into the film itself, 4K HDR
M1,M2,C1,C2,C3=2610/16384,2523/32,3424/4096,2413/128,2392/128; pq=lambda n:(lambda q:((C1+C2*q)/(1+C3*q))**M2)((np.maximum(n,0)/1e4)**M1); TO2020=np.array([[.6274,.3293,.0433],[.0691,.9195,.0114],[.0164,.0880,.8956]])
# how bright the film shows in HDR (nits) what has this brightness in normal colours (linear): measured on 11 pictures of the valley filmed in both, they agree within a few percent
LIN=[0,.004,.0061,.0092,.014,.0212,.0321,.0487,.0739,.1121,.17,.2579,.3912,.5933,.9,1]; NITS=[0,.11,.23,.48,.92,1.63,2.78,4.76,7.99,13.6,23.3,42,79.4,167,370,450]
TREES={'river':[(126,141)]}
def hdr(c):          # the cloud's colour as Blender writes it -> that of the film
    l=np.where(c<=.04045,c/12.92,((c+.055)/1.055)**2.4); y=np.maximum(l@np.array([.2126,.7152,.0722]),1e-5); return pq((l@TO2020.T)*(np.interp(y,LIN,NITS)/y)[...,None]).astype(np.float32)
def film(scene,cloud,res,f=0,l=None,small=False):
    """lays the cloud over the recording of a scene and keeps its colours; the result is nearly lossless, the mixer makes the film of it"""
    import csv
    src=glob.glob(R+f'/game/Saved/Test/{scene}/*.mp4')[0]; Q=[q for q in csv.DictReader(open(R+f'/game/Saved/Test/{scene}/scene.csv')) if q['filmed']=='1']; l=len(Q)-1 if l is None else l; z='zscale=min=2020_ncl:tin=smpte2084:pin=2020:rin=tv:m=gbr:t=smpte2084:p=2020:r=pc,format=gbrp10le,format=rgb48le'
    p=subprocess.Popen(['ffmpeg','-v','error','-i',src,'-vf',f'select=between(n\\,{f}\\,{l}),{z}','-fps_mode','passthrough','-f','rawvideo','-'],stdout=subprocess.PIPE,bufsize=1<<26)
    o=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb48le','-s','3840x1608','-r','60','-i','-','-vf','format=gbrp10le,zscale=min=gbr:tin=smpte2084:pin=2020:rin=pc:m=2020_ncl:t=smpte2084:p=2020:r=tv,format=p010le','-c:v','hevc_nvenc','-profile:v','main10','-preset','p5','-rc','constqp','-qp','8','-g','60','-color_primaries','bt2020','-color_trc','smpte2084','-colorspace','bt2020nc','-color_range','tv',res],stdin=subprocess.PIPE,bufsize=1<<26); done=0
    for n in range(f,l+1):
        b=bytearray(p.stdout.read(3840*1608*6)); assert len(b)==3840*1608*6,n; v=R+f'/build/vapour/{cloud}/{n:05d}.png'
        if os.path.exists(v):
            c=np.asarray(Image.open(v).convert('RGBA').resize((3840,1608),Image.BICUBIC) if Image.open(v).width!=3840 else Image.open(v).convert('RGBA')); al=c[...,3]; ys,xs=np.flatnonzero(al.max(1)>1),np.flatnonzero(al.max(0)>1)
            if len(ys):
                s=(slice(ys[0],ys[-1]+1),slice(xs[0],xs[-1]+1)); A=np.frombuffer(b,np.uint16).reshape(1608,3840,3); bg=A[s].astype(np.float32)/65535; a_=al[s].astype(np.float32)/255; q=Q[n]; g=lambda *k:np.array([float(q[w]) for w in k])
                if float(q['burner'])>.15 and (g('cx','cy','cz')-g('jx','jy','jz'))@g('nx','ny','nz')<-8: a_=a_*(1-step(bg.max(-1),.43,.49)*step(np.arange(ys[0],ys[-1]+1)/1608,.60,.68)[:,None])          # seen from behind, the flame is nearer than the cloud
                if any(u<=n<=w for u,w in TREES.get(scene,[])): a_=a_*step(bg.max(-1),.25,.33)          # a tree stands before the jet: dark, the rock behind it is not
                m=a_>.002; x=bg[m]; w=a_[m][:,None]; bg[m]=x*(1-w)+hdr(c[s][m][...,:3].astype(np.float32)/255)*w; A[s]=(np.clip(bg,0,1)*65535+.5).astype(np.uint16); done+=1
        o.stdin.write(b)
    o.stdin.close(); assert o.wait()==0; p.stdout.close(); p.wait(); print(f'{res}: {l-f+1} pictures, {done} with vapour')
if __name__=='__main__' and sys.argv[1]=='film':          # join.py film <scene> <folder in build/vapour> <result> [first last]
    film(sys.argv[2],sys.argv[3],sys.argv[4],*map(int,sys.argv[5:7])); sys.exit()
if __name__=='__main__':
    t=R+'/build/vapour/'; video(parts,1,t+'n.mp4',old,'A - '+ta); video(parts,1,t+'a.mp4',scene,'B - '+tb); video(parts,slow,t+'b.mp4',scene,f'B - {tb}, {slow} times slower'); n=len(parts); cut=';'.join(f'[1:a:0]atrim={f/60}:{(l+1)/60},asetpts=PTS-STARTPTS[s{k}]' for k,(f,l) in enumerate(parts)); ln=sum(l-f+1 for f,l in parts)*slow/60
    subprocess.check_call(['ffmpeg','-v','error','-y','-i',t+'a.mp4','-i',sound,'-i',t+'b.mp4','-i',t+'n.mp4','-filter_complex',f"{cut};{''.join(f'[s{k}]' for k in range(n))}concat=n={n}:v=0:a=1,aformat=sample_rates=48000:channel_layouts=stereo,asplit[sa][sn];anullsrc=r=48000:cl=stereo,atrim=0:{ln}[sb];[3:v][sn][0:v][sa][2:v][sb]concat=n=3:v=1:a=1[v][a]",'-map','[v]','-map','[a]','-c:v','libx264','-crf','16','-preset','medium','-pix_fmt','yuv420p','-c:a','aac','-b:a','256k','-movflags','+faststart',out]); print('ready:',out)
