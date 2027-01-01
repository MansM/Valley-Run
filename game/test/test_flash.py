"""Is there a single picture in which something jumps, appears or vanishes?   <venv python> game/test/test_flash.py <film.mp4 or name of a scene> ...   (20 s a film)
Every picture is compared with the one before and the one after it, in small fields. A flash differs from both, while those two look alike. Cuts and fast movement do not count: there, the one after looks different too. Found by the owner on 1 January 2027: a leg of the landing gear sprang out for 1/480 s."""
import os, subprocess, sys, numpy as np
T = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'Saved', 'Test'); W, H, B = 384, 160, 8
BIG = 30          # fields (of 960) that must jump together. The leg that sprang out: 39 to 42. Lamps, rapids and the boom passing the camera: 1 to 20, looked at on 1 January 2027
WHIRL = .04        # how much half of the picture changes at least, in parts of its brightness: more than this and the whole picture is turning, when the jet races past the camera
def find(f, out=.5):
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', f, '-vf', f'scale={W}:{H}:flags=area', '-f', 'rawvideo', '-pix_fmt', 'gray16le', '-'], stdout=subprocess.PIPE); last = []; n = 0; L = []
    field = lambda a: np.abs(a).reshape(H//B, B, W//B, B).mean((1, 3))
    while len(b := p.stdout.read(W*H*2)) == W*H*2:
        last = (last+[np.frombuffer(b, np.uint16).astype(np.float32).reshape(H, W)/65535])[-3:]; n += 1
        if len(last) < 3: continue
        a, m, c = last; jump = np.minimum(field(m-a), field(m-c))-1.5*field(c-a); k = jump.max()
        if k > out*max(.25, m.mean()): y, x = np.unravel_index(jump.argmax(), jump.shape); L.append((n-2, k/max(.05, m.mean()), (x+.5)*B/W, (y+.5)*B/H, int((jump > k/3).sum()), float(np.median(field(m-a)))/max(.05, m.mean())))
    return n, L
if __name__ == '__main__':
    bad = 0
    for n in sys.argv[1:]:
        f = n if n.endswith('.mp4') else next(os.path.join(T, n, q) for q in os.listdir(os.path.join(T, n)) if q.endswith('.mp4')); k, A = find(f); L = [q for q in A if q[4] >= BIG and q[5] < WHIRL]; bad += len(L); print(f'{os.path.basename(n)}: {k} pictures, '+(f'no flash ({len(A)} small things passed by)' if not L else f'{len(L)} FLASHES:')); [print(f'   picture {i} ({i//3600}:{i/60 % 60:05.2f}), strength {s:.2f}, at {x*100:.0f} % from the left and {y*100:.0f} % from the top, {c} fields') for i, s, x, y, c, w in L[:25]]
    sys.exit(int(bad > 0))
