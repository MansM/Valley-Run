"""Lays the vapour of film.py over a filmed scene and makes a video to judge it: first at normal speed, then slowly.   python vehicles/f16c/vapour/join.py <scene> "<result.mp4>" <film with the sound of the whole scene> first-last [first-last ...] [--slow 3]
Only for films in normal colours (SDR)"""
import glob, os, subprocess, sys, numpy as np
from PIL import Image
R=os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))); a=[q for q in sys.argv[1:] if not q.startswith('--')]; slow=int(sys.argv[sys.argv.index('--slow')+1]) if '--slow' in sys.argv else 3
if '--slow' in sys.argv: a.remove(str(slow))
scene,out,sound=a[:3]; parts=[tuple(map(int,q.split('-'))) for q in a[3:]]; src=glob.glob(R+f'/game/Saved/Test/{scene}/*.mp4')[0]; W,H=map(int,subprocess.check_output(['ffprobe','-v','error','-select_streams','v','-show_entries','stream=width,height','-of','csv=p=0',src],text=True).strip().split(',')[:2])
step=lambda x,lo,hi:(lambda t:t*t*(3-2*t))(np.clip((x-lo)/(hi-lo),0,1))
def pictures(f,l):
    p=subprocess.Popen(['ffmpeg','-v','error','-i',src,'-vf',f'select=between(n\\,{f}\\,{l})','-fps_mode','passthrough','-f','rawvideo','-pix_fmt','rgb24','-'],stdout=subprocess.PIPE)
    for n in range(f,l+1):
        b=p.stdout.read(W*H*3)
        if len(b)<W*H*3: return
        bg=np.frombuffer(b,np.uint8).reshape(H,W,3).astype(np.float32)/255; v=R+f'/build/vapour/{scene}/{n:05d}.png'
        if os.path.exists(v):
            o=np.asarray(Image.open(v).convert('RGBA'),np.float32)/255; lit=bg.max(-1); fire=step(lit,.50,.66)*step(np.arange(H)/H,.60,.68)[:,None]          # the flame shines through: it is nearer than the cloud
            al=(o[...,3]*(1-fire))[...,None]; bg=bg*(1-al)+o[...,:3]*al
        yield (np.clip(bg,0,1)*255+.5).astype(np.uint8).tobytes()
def video(f,rep,name):
    p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r','60','-i','-','-c:v','libx264','-crf','15','-preset','fast','-pix_fmt','yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709',name],stdin=subprocess.PIPE)
    for q in f:
        for b in pictures(*q): [p.stdin.write(b) for _ in range(rep)]
    p.stdin.close(); p.wait()
if __name__=='__main__':
    t=R+'/build/vapour/'; video(parts,1,t+'a.mp4'); video(parts,slow,t+'b.mp4'); n=len(parts); cut=';'.join(f'[1:a:0]atrim={f/60}:{(l+1)/60},asetpts=PTS-STARTPTS[s{k}]' for k,(f,l) in enumerate(parts)); ln=sum(l-f+1 for f,l in parts)*slow/60
    subprocess.check_call(['ffmpeg','-v','error','-y','-i',t+'a.mp4','-i',sound,'-i',t+'b.mp4','-filter_complex',f"{cut};{''.join(f'[s{k}]' for k in range(n))}concat=n={n}:v=0:a=1,aformat=sample_rates=48000:channel_layouts=stereo[sa];anullsrc=r=48000:cl=stereo,atrim=0:{ln}[sb];[0:v][sa][2:v][sb]concat=n=2:v=1:a=1[v][a]",'-map','[v]','-map','[a]','-c:v','libx264','-crf','16','-preset','medium','-pix_fmt','yuv420p','-c:a','aac','-b:a','256k','-movflags','+faststart',out]); print('ready:',out)
