"""Is every cut of a filmed scene clean?   <venv python> game/test/test_cuts.py <film.mp4 or name of a scene> ...   (10 s a scene)
With partial pictures (parts in VRMode.h) a camera that arrives too late shows two shots in one picture. At every cut the first new picture is compared with a mixture of the one before and the one after it."""
import os, subprocess, sys, numpy as np
T = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'Saved', 'Test'); W, H = 240, 100
def pictures(f): return np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', f, '-vf', f'scale={W}:{H}', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True).stdout, np.uint8).reshape(-1, H, W, 3).astype(np.float32)
def cuts(P):
    """-> [(first new picture, part of the old shot in it)]"""
    d = np.abs(np.diff(P, axis=0)).mean((1, 2, 3)); out = []
    for k in np.flatnonzero(d > 9)+1:          # a jump much greater than those beside it
        if k < 3 or k > len(P)-4 or d[k-1] < 3.5*max(np.median(d[max(0, k-9):k-1]), np.median(d[k+1:k+9]), .3): continue
        a, b, m = P[k-1].ravel(), P[k+1].ravel(), P[k].ravel(); out.append((int(k), float(np.dot(m-b, a-b)/np.dot(a-b, a-b))))
    return out
if __name__ == '__main__':
    bad = 0          # 8 %: one partial picture of 8 is 12, fast motion alone gives up to 6
    for n in sys.argv[1:]:
        f = n if n.endswith('.mp4') else next(os.path.join(T, n, q) for q in os.listdir(os.path.join(T, n)) if q.endswith('.mp4')); C = cuts(pictures(f)); b = [(k, v) for k, v in C if .08 < v < .9]; bad += len(b); print(f'{n}: {len(C)} cuts'+(', all clean' if not b else '; TWO SHOTS IN ONE PICTURE: '+', '.join(f'picture {k} ({k/60:.2f} s), {v*100:.0f} % of the old shot' for k, v in b)))
    sys.exit(int(bad > 0))
