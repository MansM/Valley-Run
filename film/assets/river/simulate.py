"""Runs the water of the whole valley and of the finer demo reach:  python simulate.py [coarse] [fine] [demo]   (nothing = all three)
coarse  2 m grid, from a guessed level to a steady river                                   -> work/c2.*
fine    1 m x 0.5 m grid started from the coarse river, averaged over the last AVG seconds  -> river_full.npz   (the film uses this one)
demo    0.33 m grid for s 4590 to 5040, started from the fine river                         -> river_demo.npz   (River.blend uses this one)
A change of level needs hours to travel down 12 km of river. So after a short run every cross-section is raised or lowered to the level that carries
the right discharge (rescale.py), and the run goes on from there. A few rounds of this give a steady river; steady() checks it."""
import sys, os, subprocess, time, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT_ = os.path.dirname(os.path.dirname(HERE)); sys.path[:0] = [HERE, ROOT_]; W = HERE+'/work/'; os.makedirs(W, exist_ok=True)
import cc, grid as G, rescale
Q, AVG = 80., 80                                             # discharge m3/s; seconds of simulated time in the final average
os.environ.setdefault('OMP_NUM_THREADS', str(min(8, os.cpu_count() or 2))); os.environ['OMP_WAIT_POLICY'] = 'passive'
def swe(name, start, end, T, cfl=.9, avg=0, mean=None):
    exe = cc.program(HERE+'/swe.c', W+'swe', openmp=True); t = time.time(); a = [exe, W+name+'.grid', W+start, W+end, str(T), str(cfl), str(Q)]+([str(avg), W+mean] if avg else []); subprocess.check_call(a); print(name, 'simulated', T, 's in', round(time.time()-t), 's', flush=True)
def steady(name, mean, lim=None):
    """discharge through every cross-section, averaged: it must be Q everywhere"""
    q = np.loadtxt(W+mean+'.Q')[200:-200]; print(f'{name}: discharge {q.mean():.1f}, lowest {np.percentile(q, 1):.1f}, highest {np.percentile(q, 99):.1f} m3/s (wanted {Q:.0f})', flush=True)
    if lim and max(abs(np.percentile(q, 1)-Q), abs(np.percentile(q, 99)-Q)) > lim: raise SystemExit('The river is not steady yet. Add a round in simulate.py.')
def rounds(name, start, times):
    for i, T in enumerate(times):
        swe(name, start, f'{name}.state', T, avg=T/3, mean=f'{name}.round'); steady(name, f'{name}.round'); start = f'{name}.start{i+1}'; rescale.run(name, f'{name}.round', start, Q)
    return start
def coarse(): G.make(-1480, 11210, 2., 58, 'c2'); G.init('c2', Q); s = rounds('c2', 'c2.init', (240, 240, 240, 240)); swe('c2', s, 'c2.state', 240, avg=80, mean='c2.mean'); steady('c2', 'c2.mean')
def fine():
    G.make(-1480, 11210, 1., 116, 'f1'); G.resample('c2', 'c2.state', 'f1', 'f1.start'); s = rounds('f1', 'f1.start', (90, 90)); swe('f1', s, 'f1.state', 240, avg=AVG, mean='f1.mean'); steady('f1', 'f1.mean', lim=12.); post('f1', 'river_full.npz')
def demo(): G.make(4590, 5040, .33, 212, 'd1'); G.resample('f1', 'f1.state', 'd1', 'd1.start'); swe('d1', 'd1.start', 'd1.state', 90, avg=35, mean='d1.mean'); post('d1', 'river_demo.npz')
def post(name, out): subprocess.check_call([sys.executable, HERE+'/post.py', name, name+'.mean', name+'.state', HERE+'/'+out])
if __name__ == '__main__':
    for k in sys.argv[1:] or ('coarse', 'fine', 'demo'): globals()[k]()
