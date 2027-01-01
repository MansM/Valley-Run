"""Does the finished film show what was recorded? Compares pictures of every scene with the same pictures in the film (10 s). On 1 January 2027 the valley came out garbled, because the scenes came from two encoders.
  python game/test/test_same.py "<film>" <scene> [<scene> ...]"""
import os, subprocess, sys, numpy as np
from concurrent.futures import ThreadPoolExecutor as Pool
TEST = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'Saved', 'Test')
def shot(f, n):          # one picture, small and grey
    r = subprocess.run(['ffmpeg', '-v', 'error', '-ss', f'{max(0, n-.5)/60:.5f}', '-i', f, '-frames:v', '1', '-vf', 'scale=480:200:flags=area,format=gray', '-f', 'rawvideo', '-'], capture_output=True); return np.frombuffer(r.stdout, np.uint8).astype(float).reshape(200, 480) if len(r.stdout) == 96000 else None
def main(film, names, each=14):
    frames = lambda f: int(subprocess.check_output(['ffprobe', '-v', 'error', '-select_streams', 'v', '-show_entries', 'stream=nb_frames', '-of', 'csv=p=0', f], text=True).split(',')[0]); src = [next(os.path.join(TEST, n, q) for q in os.listdir(os.path.join(TEST, n)) if q.endswith('.mp4')) for n in names]; N = [frames(f) for f in src]; bad = 0; at = 0
    if sum(N) != frames(film): print(f'the film has {frames(film)} pictures, the scenes together {sum(N)}'); bad = 1
    for n, f, k in zip(names, src, N):
        q = np.unique(np.linspace(2, k-3, each).astype(int))
        with Pool(6) as p: A, B = list(p.map(lambda i: shot(f, i), q)), list(p.map(lambda i: shot(film, at+i), q))
        d = [99. if a is None or b is None else abs(a-b).mean() for a, b in zip(A, B)]; worst = int(np.argmax(d)); ok = max(d) < 4; bad += not ok; print(f'{n}: {len(q)} pictures compared, {"the same" if ok else "DIFFERENT"}, largest difference {max(d):.1f} of 255 at picture {q[worst]}'); at += k
    return int(bad > 0)
if __name__ == '__main__': sys.exit(main(sys.argv[1], sys.argv[2:]))
