"""Draws what the HUD and the lit instruments show, for every frame of the cockpit shots -> live4k/.   python displays.py"""
import sys, os; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, HERE+'/assets/cockpit']; OUT = HERE+'/live4k'
from concurrent.futures import ProcessPoolExecutor
def one(a):
    import instruments as IN, live; nm, i = a; st = IN.state(nm, i/24); f = IN.FIRST[nm]+i; live.hud(st, 8192, 2048).save(f'{OUT}/hud_{f:04d}.png')
    if nm in ('04', '09', '13'): live.panel(st, IN.ROUTE).save(f'{OUT}/live_{f:04d}.jpg', quality=84)
    return f
if __name__ == '__main__':
    P = sys.path[:]; import instruments as IN; sys.path[:] = P      # bpy adds its own folders; Windows hands this list to the workers, and they would then load the wrong bpy
    os.makedirs(OUT, exist_ok=True); J = [(nm, i) for nm in IN.LIVE for i in range(round(IN.SHOTS[nm][1]*24))]
    keep = {f'{k}_{IN.FIRST[nm]+i:04d}' for nm, i in J for k in ('hud', 'live')}; [os.remove(os.path.join(OUT, f)) for f in os.listdir(OUT) if f.startswith(('hud_', 'live_')) and f.rsplit('.', 1)[0] not in keep]          # pictures of an older shot list
    with ProcessPoolExecutor(max(1, min(6, os.cpu_count() or 2))) as ex:
        for k, f in enumerate(ex.map(one, J, chunksize=8)):
            if k % 24 == 23: print('frame', f, f'{k+1}/{len(J)}', flush=True)
