"""Short listening tests for the owner, for earbuds: one question per file, stereo only (some players pick the 5.1 track by themselves), 320 kbit/s (Bluetooth squeezes the sound once more, and hiss from that must not be taken for ours), compared versions equally loud. Every option carries its letter on the picture, big enough to read (owner, 1 January 2027); where there is nothing to choose, it says so.
  python game/sound/listen.py ["<small film of the same cut>"]   (2 minutes) -> renders/check game/for earbuds ....mp4      Needs the filmed scenes takeoff, hookup, river, landing
  python game/sound/listen.py --burner <number> <sound A> <sound B> "<text A>" "<text B>"   only the comparison of two afterburners of make_sound.py
  python game/sound/listen.py --echo <number> <strength>   the valley without and with calculated echoes"""
import os, subprocess, sys, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); import mixer as X
R = os.path.dirname(os.path.dirname(HERE)); OUT = os.path.join(R, 'renders', 'check game'); NAMES = ['takeoff', 'hookup', 'river', 'landing']; ALL = ['engine', 'movement', 'air', 'mechanics', 'tanker', 'places', 'radio']; FONT = "C\\:/Windows/Fonts/segoeui.ttf"
def stems(names=None):
    P = [X.mix(n) for n in names or NAMES]; ln = [len(next(iter(T.values()))) for T, _ in P]; first = np.r_[0, np.cumsum(ln)]/X.SR; g = [k for k in X.GROUPS if any(k in T for T, _ in P)]
    T = {k: np.concatenate([T.get(k, np.zeros((n, 6), np.float32)) for (T, _), n in zip(P, ln)]) for k in g}; T.update({k: T.get(k, 0)+v for k, v in X.cues(names or NAMES, first, sum(ln)).items()}); return T, [first[i]+q[1] for i, (_, t) in enumerate(P) for q in t]
stereo = lambda y: (y@X.FOLD.T.astype(np.float32)).astype(np.float32)
def level(x, lufs):
    """to a loudness, without touching the peaks"""
    f = os.path.join(X.TEST, 'listen.wav'); x = x/max(1e-6, np.abs(x).max())*.5; X.save(f, x); return X.limit(x*X.db(lufs-X.loudness(f)[0]), -1.5)
def part(x, S): o = []; [o.append(x[int(a*X.SR):int(b*X.SR)].copy()) for a, b in S]; n = int(.02*X.SR); [(np.multiply(q[:n], np.linspace(0, 1, n)[:, None], out=q[:n]), np.multiply(q[-n:], np.linspace(1, 0, n)[:, None], out=q[-n:])) for q in o]; return np.concatenate(o)
def write(name, film, rows):
    """rows: (text on the picture, sound of the whole film, places in seconds, loudness)"""
    wav = os.path.join(X.TEST, 'listen all.wav'); X.save(wav, np.concatenate([level(part(x, S), l) for _, x, S, l in rows])); F, n = [], 0
    for t, _, S, _ in rows:
        for a, b in S: F.append(f"[0:v]trim={a}:{b},setpts=PTS-STARTPTS,drawtext=fontfile='{FONT}':text='{t}':x=40:y=30:fontsize={64 if t[:1] in 'ABCD' and t[1:2] == ' ' else 46}:fontcolor=white:box=1:boxcolor=black@.65:boxborderw=14[v{n}]"); n += 1
    f = os.path.join(OUT, name+'.mp4'); subprocess.check_call(['ffmpeg', '-v', 'error', '-y', '-i', film, '-i', wav, '-filter_complex', ';'.join(F)+';'+''.join(f'[v{k}]' for k in range(n))+f'concat=n={n}:v=1:a=0[v]', '-map', '[v]', '-map', '1:a', '-c:v', 'libx264', '-crf', '21', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '320k', '-ar', '48000', '-metadata:s:a:0', 'title=Stereo', '-movflags', '+faststart', f]); print(f'{name}: {sum(b-a for _, _, S, _ in rows for a, b in S):.0f} s, {os.path.getsize(f)/1048576:.0f} MiB', flush=True)
# the times below are those of rough cut 12; later cuts are 5.2 s shorter (no slow motion at take-off, boom and bridge)
BURN = [(5.9, 12.5), (16.3, 19.7), (95.9, 98.1)]
if __name__ == '__main__' and '--burner' in sys.argv:
    n, a, b, ta, tb = sys.argv[sys.argv.index('--burner')+1:][:5]; film = os.path.join(OUT, 'whole film, rough cut 12, smoke and spray, small.mp4'); M = []
    for g in X.DESK['groups']: X.DESK['groups'][g]['on'] = g in ALL
    for q in (a, b): X.BURNER[0] = q; T, cuts = stems(); M.append(stereo(X.master(T, cuts=cuts)))
    write(f'for earbuds {n}, afterburner A and B', film, [('A - '+ta, M[0], BURN, -16), ('B - '+tb, M[1], BURN, -16), ('A - '+ta+' (again)', M[0], BURN[:1], -16), ('B - '+tb+' (again)', M[1], BURN[:1], -16)])
elif __name__ == '__main__' and '--echo' in sys.argv:
    n, strong = sys.argv[sys.argv.index('--echo')+1:][:2]; film = os.path.join(OUT, 'whole film, rough cut 12, smoke and spray, small.mp4'); M = []; V = [(94.4, 101.3), (104.9, 107.1), (108.9, 112.0)]
    for g in X.DESK['groups']: X.DESK['groups'][g]['on'] = g in ALL
    for q in (0., float(strong)): X.ECHO[0] = q; T, cuts = stems(); M.append(stereo(X.master(T, cuts=cuts)))
    write(f'for earbuds {n}, echo of the valley A and B', film, [('A - without echo', M[0], V, -16), ('B - with echo', M[1], V, -16), ('A - without echo (again)', M[0], V[:1], -16), ('B - with echo (again)', M[1], V[:1], -16)])
elif __name__ == '__main__':
    film = sys.argv[1] if len(sys.argv) > 1 else os.path.join(OUT, 'whole film, rough cut 12, smoke and spray, small.mp4')
    for g in X.DESK['groups']: X.DESK['groups'][g]['on'] = g in ALL
    X.BURNER[0] = 'burner_out'; T, cuts = stems(); full = stereo(X.master(T, cuts=cuts)); X.BURNER[0] = 'burner_real'; TB, _ = stems(); deep = stereo(X.master(TB, cuts=cuts)); only = lambda g: stereo(T[g])
    B = BURN; write('for earbuds 1, afterburner A and B', film, [('A - as it was', full, B, -16), ('B - deeper', deep, B, -16), ('A - as it was (again)', full, B[:1], -16), ('B - deeper (again)', deep, B[:1], -16)])
    W = [(90.4, 92.4), (103.1, 104.9), (107.1, 108.9)]; J = [(14.3, 16.3), (88.8, 90.4), (94.4, 95.9), (98.1, 99.6), (104.9, 107.1)]; K = [(33.5, 44.0)]; S = [(0., 5.9), (117.0, 123.6), (129.0, 135.5)]
    for n, t, g, at in ((2, 'wind in the cockpit', 'air', W), (3, 'jet passing by', 'movement', J), (4, 'tanker', 'tanker', K), (5, 'surroundings', 'places', S)): write(f'for earbuds {n}, {t}', film, [(f'No choice, only to recognise it\\: {t} alone', only(g), at, -22), ('No choice\\: as in the film', full, at, -16)])
    d = len(full)/X.SR; write('for earbuds 6, whole film', film, [('', full, [(0., d)], -14)])
