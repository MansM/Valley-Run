"""Radio calls between pilot and boom operator, spoken by Ming 3.0 TTS (licence MIT) in a ComfyUI that runs on this computer, checked with Whisper, then made to sound like a radio. No copies of real voices.
  <venv python> game/sound/radio.py test [port]      candidates for both parts -> build/voice/, and a film with their names: renders/check game/radio voices, test.mp4
  <venv python> game/sound/radio.py lines [port]     all calls of the film with the two chosen voices -> game/export/sound/radio/*.wav, and their places on the desk (desk.json)
  <venv python> game/sound/radio.py check [port]     are they still understood in the finished mix?
Start ComfyUI first: --listen 127.0.0.1 --port 8199 --output-directory <repo>/build/voice/raw"""
import difflib, json, os, re, subprocess, sys, time, urllib.request, numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); V = os.path.join(ROOT, 'build', 'voice'); SR = 48000; PORT = sys.argv[2] if len(sys.argv) > 2 else '8199'
LINES = dict(pilot=["Raven one one, pre-contact, ready.", "Top-off, please."], boom=["Cleared contact.", "You're taking fuel. How much today?"])
SAMPLE = dict(pilot="Good afternoon. We are level at one five thousand, two miles behind you, and the weather looks good from here.", boom="Good afternoon, and welcome behind the tanker. Take your time, the air is smooth today, and we have plenty of fuel for you.")
# part, name shown, built-in voice or a description
VOICES = [('pilot', 'Pilot 1', 'US_James'), ('pilot', 'Pilot 2', 'An American man of about thirty-five with a low, calm voice. A fighter pilot on the radio: relaxed, brief, matter-of-fact, slightly clipped, no drama.'), ('pilot', 'Pilot 3', 'An American woman of about thirty with a clear, steady, low voice. A fighter pilot on the radio: confident, brief, matter-of-fact, no drama.'),
    ('boom', 'Boom operator 1, woman', 'US_Emma'), ('boom', 'Boom operator 2, woman', 'US_Stella'), ('boom', 'Boom operator 3, man', 'An American man of about forty-five with a warm, slightly rough voice. A tanker crew member on the radio: friendly, unhurried, experienced, matter-of-fact.'), ('boom', 'Boom operator 4, man', 'A young American man of about twenty-five with a light, clear voice. A tanker crew member on the radio: polite, calm, precise.')]
def ask(path, data=None): r = urllib.request.Request(f'http://127.0.0.1:{PORT}{path}', json.dumps(data).encode() if data is not None else None, {'Content-Type': 'application/json'}); return json.loads(urllib.request.urlopen(r, timeout=60).read())
def ready(sec=120):
    for _ in range(sec):
        try: return ask('/object_info/MingLoadModel')['MingLoadModel']['input']['required']['model']
        except OSError: time.sleep(1)
    sys.exit('ComfyUI does not answer')
def graph(voices, model, seed=7):
    """one job: all voices with all their lines"""
    G = {'m': dict(class_type='MingLoadModel', inputs=dict(model=model, precision='auto', device='auto', download_if_missing=False))}; W = []
    def say(k, text, task, s): G[k] = dict(class_type='MingGenerate', inputs=dict(model=['m', 0], text=text, **task, seed=s, cfg=2., flow_steps=20, sigma=.25, temperature=0., max_steps=250, trim=True, max_fragment_words=50))
    for i, (part, name, v) in enumerate(voices):
        named = re.fullmatch(r'[A-Z]{2}_\w+', v)
        if not named: say(f'r{i}', SAMPLE[part], {'task': 'voice_design', 'task.style': v}, seed+i)
        for j, text in enumerate(LINES[part]):
            say(f'v{i}_{j}', text, {'task': 'ip', 'task.voice': v} if named else {'task': 'clone', 'task.reference_audio': [f'r{i}', 0], 'task.reference_text': SAMPLE[part], 'task.language': 'English'}, seed+i); G[f's{i}_{j}'] = dict(class_type='SaveAudio', inputs=dict(audio=[f'v{i}_{j}', 0], filename_prefix=f'{part}_{i}_{j}'))
            W.append((i, j, text))
    return G, W
def listen(O):
    """a second job: what Whisper understands. Not together with the first, or the big models push each other out of memory at every line"""
    G = {}
    for k, q in O.items():
        if k[0] == 's': a = q['audio'][0]; n = k[1:]; G['l'+n] = dict(class_type='LoadAudio', inputs=dict(audio=(a.get('subfolder')+'/' if a.get('subfolder') else '')+a['filename']+' [output]')); G['t'+n] = dict(class_type='MingWhisperTranscribe', inputs=dict(audio=['l'+n, 0], model='WHISPER', language='en', precision='auto', device='auto', download_if_missing=False)); G['p'+n] = dict(class_type='PreviewAny', inputs=dict(source=['t'+n, 0]))
    return G
def run(G, sec=900):
    info = ask('/object_info/MingWhisperTranscribe')['MingWhisperTranscribe']['input']['required']['model']; c = info[1].get('options') or info[0]; c = c if isinstance(c, list) else info[0]
    for n in G.values():
        if n['class_type'] == 'MingWhisperTranscribe': n['inputs']['model'] = next((q for q in c if '_whisper' in q), c[0])          # a folder that is there, not the name of a download
    try: a = ask('/prompt', dict(prompt=G)); k = a['prompt_id']; a.get('node_errors') and sys.exit('ComfyUI leaves something out: '+json.dumps(a['node_errors'])[:1500])
    except urllib.error.HTTPError as e: sys.exit('ComfyUI refuses the job: '+e.read().decode()[:1500])
    t = time.time()
    while time.time()-t < sec:
        h = ask(f'/history/{k}')
        if k in h and h[k]['status'].get('completed') or k in h and h[k]['status'].get('status_str') == 'error':
            if h[k]['status']['status_str'] == 'error': sys.exit('mistake in ComfyUI: '+json.dumps([m for m in h[k]['status']['messages'] if m[0] == 'execution_error'])[:1500])
            return h[k]['outputs'], time.time()-t
        time.sleep(1)
    sys.exit('takes too long')
def load(f): return np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', f, '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout, np.float32).copy()
def radio(x, seed=1, static=True):
    """an aircraft radio: 300 to 3,400 Hz, everything about equally loud, slightly overdriven. static: with hiss, a click when the key is pressed and a burst of noise when it is let go. The owner wants it (test 18, 1 January 2027: "18b"), although static is unwanted everywhere else"""
    r = np.random.default_rng(seed); band = lambda y, lo, hi: np.fft.irfft(np.fft.rfft(y)*(lambda q: 1/(1+(lo/np.maximum(q, 1))**8)/(1+(q/hi)**10))(np.fft.rfftfreq(len(y), 1/SR)), len(y)); a, b = int(.10*SR), int(.16*SR); x = np.r_[np.zeros(a), x, np.zeros(b)]; y = band(x, 320, 3300); e = np.sqrt(np.convolve(y**2, np.ones(1200)/1200, 'same')); y = y/(e+.12*e.max())**.62; y /= np.percentile(np.abs(y), 99.5)
    if not static: y = band(np.tanh(1.05*y), 300, 3400); f = int(.03*SR); y = .62*y/np.abs(y).max(); y[:f] *= np.linspace(0, 1, f); y[-f:] *= np.linspace(1, 0, f); return y.astype(np.float32)
    y = band(np.tanh(1.7*y), 300, 3500); n = band(r.normal(0, 1, len(y)), 350, 3000); n /= n.std(); g = np.full(len(y), .018); g[-int(.13*SR):] = .11; g[:int(.012*SR)] = .10; y = .62*y/np.abs(y).max()+n*g; f = int(.004*SR); y[:f] *= np.linspace(0, 1, f); y[-f:] *= np.linspace(1, 0, f); return y.astype(np.float32)
words = lambda s: re.sub(r'[^a-z0-9 ]', '', s.lower().replace('-', ' ').replace("'", '').replace('11', 'one one').replace('1 1', 'one one').replace('3 1', 'three one').replace('10', 'ten').replace('3, 2, 1', 'three two one').replace('5', 'five')).split()
def test():
    from scipy.io import wavfile
    M = ready(); c = M[1].get('options') if len(M) > 1 and isinstance(M[1], dict) and M[1].get('options') else M[0]; print('models:', c); model = next(q for q in c if '0.5b' in q and 'int8' not in q) if 'small' in sys.argv else next((q for q in c if '9b' in q and 'int8' not in q), c[0]); G, W = graph(VOICES, model); O, sec = run(G); print(f'{model}: {len(W)} lines in {sec:.0f} s', flush=True); O.update(run(listen(O))[0])
    out, titles, t = [np.zeros(int(.5*SR), np.float32)], [], .5
    for i, j, text in W:
        q = O[f's{i}_{j}']['audio'][0]; x = load(os.path.join(V, 'raw', q.get('subfolder', ''), q['filename'])); s = np.flatnonzero(np.abs(x) > .02*np.abs(x).max()); x = x[max(0, s[0]-1500):s[-1]+3000]; heard = ' '.join(map(str, O[f'p{i}_{j}'].get('text', ['']))); like = difflib.SequenceMatcher(None, words(text), words(heard)).ratio(); y = radio(x, i*9+j)
        print(f'{"ok  " if like > .85 else "LOOK"} {VOICES[i][1]:24} {len(x)/SR:4.1f} s  heard: {heard.strip()}'); wavfile.write(os.path.join(V, f'{VOICES[i][1]}, line {j+1}, clean.wav'), SR, (x/np.abs(x).max()*.8*32767).astype(np.int16)); wavfile.write(os.path.join(V, f'{VOICES[i][1]}, line {j+1}, radio.wav'), SR, (y*32767).astype(np.int16))
        g = np.zeros(int((.35 if j == 0 else 1.3)*SR), np.float32); titles.append((t, t+(len(y)+len(g))/SR, VOICES[i][1], text)); out += [y, g]; t += (len(y)+len(g))/SR
    y = np.concatenate(out); wavfile.write(os.path.join(V, 'test.wav'), SR, (y*32767).astype(np.int16)); ts = lambda v: f'{int(v//3600)}:{int(v//60%60):02}:{v%60:05.2f}'; a = os.path.join(V, 'test.ass')
    open(a, 'w', encoding='utf-8').write('[Script Info]\nPlayResX: 1280\nPlayResY: 536\n\n[V4+ Styles]\nFormat: Name, Fontname, Fontsize, PrimaryColour, Bold, Alignment, MarginL, MarginR, MarginV\nStyle: A,Arial,64,&H00EAF1ED,1,8,40,40,150\nStyle: B,Arial,38,&H00B6BA9F,0,2,40,40,170\n\n[Events]\nFormat: Layer, Start, End, Style, Text\n'+''.join(f'Dialogue: 0,{ts(p)},{ts(q)},A,{n}\nDialogue: 0,{ts(p)},{ts(q)},B,{l}\n' for p, q, n, l in titles))
    res = os.path.join(ROOT, 'renders', 'check game', 'radio voices, test.mp4'); subprocess.check_call(['ffmpeg', '-v', 'error', '-y', '-f', 'lavfi', '-i', f'color=0x0c1f22:s=1280x536:r=30:d={len(y)/SR:.2f}', '-i', 'test.wav', '-vf', 'ass=test.ass', '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', res], cwd=V); print(res, f'{len(y)/SR:.1f} s')
# the calls of the film: name, part, text, scene, seconds into it (docs/film2.md, script)
CALLS = [('visual', 'pilot', "Anvil three one, Raven one one, visual.", 'takeoff', 29.2), ('welcome', 'boom', "Raven one one, Anvil, good afternoon.", 'hookup', .45), ('ready', 'pilot', "Raven one one, pre-contact, ready.", 'hookup', 10.9), ('cleared', 'boom', "Cleared contact.", 'hookup', 13.7), ('ten', 'boom', "Forward ten.", 'hookup', 16.6), ('five', 'boom', "Five.", 'hookup', 18.7), ('three', 'boom', "Three. Two. One.", 'hookup', 20.6),
    ('contact 1', 'boom', "Contact.", 'hookup', 'contact', .27), ('contact 2', 'pilot', "Contact.", 'hookup', 'contact', 1.4), ('how much', 'boom', "You're taking fuel. How much today?", 'hookup', 'contact', 5.4), ('top-off', 'pilot', "Top-off, please.", 'hookup', 'contact', 8.1), ('disconnect', 'pilot', "Raven one one, disconnect.", 'hookup', 'letgo', -.35), ('clear', 'boom', "Disconnect. You're clear to the right. Fly safe.", 'hookup', 'letgo', 2.2), ('thanks', 'pilot', "Thanks for the gas.", 'hookup', 'letgo', 6.2)]          # with a word: seconds after that event
CHOSEN = dict(pilot=2, boom=4); TAKES = 4          # places in VOICES, chosen by the owner on 31 December 2026
def pitch(x):
    P = []
    for i in range(0, len(x)-2400, 480):
        w = x[i:i+2400]*np.hanning(2400)
        if np.sqrt((w**2).mean()) < .10*np.abs(x).max()*.3: continue
        a = np.correlate(w, w, 'full')[2399:]; lo, hi = SR//330, SR//75; k = lo+int(np.argmax(a[lo:hi])); a[k] > .5*a[0] and P.append((i, SR/k))
    return np.array(P) if len(P) > 3 else None
def lines():
    """every call four times; the take that Whisper understands best through the radio, that falls at its end and has the usual length is kept"""
    from scipy.io import wavfile
    M = ready(); c = M[1].get('options') if len(M) > 1 and isinstance(M[1], dict) and M[1].get('options') else M[0]; model = next(q for q in c if '9b' in q and 'int8' not in q); G = {'m': dict(class_type='MingLoadModel', inputs=dict(model=model, precision='auto', device='auto', download_if_missing=False))}; out = os.path.join(ROOT, 'game', 'export', 'sound', 'radio'); os.makedirs(out, exist_ok=True)
    say = lambda k, text, task, s: G.__setitem__(k, dict(class_type='MingGenerate', inputs=dict(model=['m', 0], text=text, **task, seed=s, cfg=2., flow_steps=20, sigma=.25, temperature=0., max_steps=250, trim=True, max_fragment_words=50))); keep = lambda k, f: G.__setitem__('s'+k, dict(class_type='SaveAudio', inputs=dict(audio=[k, 0], filename_prefix=f)))
    p = CHOSEN['pilot']; say('ref', SAMPLE['pilot'], {'task': 'voice_design', 'task.style': VOICES[p][2]}, 7+p); keep('ref', 'chosen pilot')
    for i, (name, part, text, *_) in enumerate(CALLS):
        for t in range(TAKES): k = f'c{i}_{t}'; say(k, text, {'task': 'ip', 'task.voice': VOICES[CHOSEN['boom']][2]} if part == 'boom' else {'task': 'clone', 'task.reference_audio': ['ref', 0], 'task.reference_text': SAMPLE['pilot'], 'task.language': 'English'}, 7+CHOSEN[part]+100*t); keep(k, f'call {name} {t}')
    O, sec = run(G); print(f'{len(CALLS)*TAKES} takes in {sec:.0f} s', flush=True); X = {}; folder = os.path.join(V, 'raw')
    for i, call in enumerate(CALLS):
        for t in range(TAKES):
            q = O[f'sc{i}_{t}']['audio'][0]; x = load(os.path.join(folder, q.get('subfolder', ''), q['filename'])); s = np.flatnonzero(np.abs(x) > .02*np.abs(x).max()); x = x[max(0, s[0]-1200):s[-1]+2400]; y = radio(x, i*9+t); X[i, t] = (x, y); wavfile.write(os.path.join(folder, f'radio_{i}_{t}.wav'), SR, (np.r_[np.zeros(9600), y, np.zeros(9600)]*32767).astype(np.int16))
    H, _ = run(listen({f's{i}_{t}': dict(audio=[dict(filename=f'radio_{i}_{t}.wav')]) for i, t in X})); cues = []
    for i, (name, part, text, scene, *at) in enumerate(CALLS):
        R = []
        for t in range(TAKES): x, y = X[i, t]; heard = ' '.join(map(str, H[f'p{i}_{t}'].get('text', ['']))).strip(); like = difflib.SequenceMatcher(None, words(text), words(heard)).ratio(); q = pitch(x); fall = 0 if q is None else 12*np.log2(np.median(q[-5:, 1])/np.median(q[:, 1])); R.append((like*10-max(0, fall+.5 if not text.endswith('?') else 0)*.5-abs(len(x)/SR-np.median([len(X[i, z][0]) for z in range(TAKES)])/SR), t, like, fall, heard))
        _, t, like, fall, heard = max(R); f = os.path.join(out, f'{i+1:02} {name}.wav'); wavfile.write(f, SR, (X[i, t][1]*32767).astype(np.int16)); print(f'{"ok  " if like > .85 else "LOOK"} {part:5} {name:11} take {t}, {len(X[i, t][1])/SR:4.1f} s, end {fall:+5.1f} half tones, through the radio: {heard}'); cues.append(dict(group='radio', scene=scene, **(dict(at=at[0]) if len(at) == 1 else dict(after=at[0], at=at[1])), file=os.path.relpath(f, ROOT).replace('\\', '/'), gain=0, text=text))
    d = os.path.join(ROOT, 'game', 'sound', 'desk.json'); D = json.load(open(d, encoding='utf-8')); s = open(d, encoding='utf-8').read(); D['cues'] = [q for q in D['cues'] if q['group'] != 'radio']+cues; a = s.index(' "cues": ['); open(d, 'w', encoding='utf-8', newline='').write(s[:a]+' "cues": [\n'+',\n'.join('  '+json.dumps(q, ensure_ascii=False) for q in D['cues'])+'\n ]\n}\n')
def again():
    """the chosen takes once more through radio(), without the speech model: finds the take by comparing with the file that is there"""
    from scipy.io import wavfile
    import glob
    out = os.path.join(ROOT, 'game', 'export', 'sound', 'radio')
    for i, (name, part, text, *_) in enumerate(CALLS):
        f = os.path.join(out, f'{i+1:02} {name}.wav'); old = wavfile.read(f)[1].astype(np.float32)/32767; best = None
        for g in glob.glob(os.path.join(V, 'raw', f'call {name} *')):
            x = load(g); k = np.flatnonzero(np.abs(x) > .02*np.abs(x).max()); x = x[max(0, k[0]-1200):k[-1]+2400]; n = len(x)+int(.10*SR)+int(.16*SR)
            if abs(n-len(old)) > 5: continue
            y = radio(x, static=True); m = min(len(y), len(old)); like = float((y[:m]*old[:m]).sum()/np.sqrt((y[:m]**2).sum()*(old[:m]**2).sum()+1e-9)); best = max(best or (-1,), (like, g, len(x)), key=lambda q: q[0]); X = x if best[1] == g else X
        if not best or best[0] < .8: print('LOOK', name, 'take not found', best); continue
        y = radio(X, static='clean' not in sys.argv); wavfile.write(f, SR, (y*32767).astype(np.int16)); print(f'ok   {name:11} like the old one {best[0]:.2f}, {os.path.basename(best[1])}')
def check():
    """does Whisper still understand the calls in the finished mix (Saved/Test/mix stereo.wav, made by mixer.py film), with everything else under them?"""
    from scipy.io import wavfile
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import mixer as X; ready(); S = [f'{n}_sdr' for n in ('takeoff', 'hookup', 'river', 'landing')]; at = np.r_[0, np.cumsum([len(X.Scene(n).film)/X.FPS for n in S])]; y = wavfile.read(os.path.join(X.TEST, 'mix stereo.wav'))[1]; O = {}
    for i, q in enumerate(X.DESK['cues']): w = X.WAVE.raw(os.path.join(ROOT, q['file'])); ev = 0. if not q.get('after') else (lambda sc: next(np.searchsorted(sc.film, np.searchsorted(sc.t, t))/X.FPS for t, n, *_ in sc.single if n == '!'+q['after']))(X.Scene(q['scene']+'_sdr')); a = int((at[S.index(q['scene']+'_sdr')]+ev+q['at']-.4)*SR); wavfile.write(os.path.join(V, 'raw', f'mixed_{i}.wav'), SR, y[max(0, a):a+len(w)+int(.8*SR)]); O[f's{i}_0'] = dict(audio=[dict(filename=f'mixed_{i}.wav')])
    H, _ = run(listen(O)); bad = 0
    for i, q in enumerate(X.DESK['cues']): h = ' '.join(map(str, H[f'p{i}_0'].get('text', ['']))).strip(); ok = difflib.SequenceMatcher(None, words(q['text']), words(h)).ratio() > .8; bad += not ok; print(f'{"ok  " if ok else "LOOK"} {q["text"]:50} heard: {h}')
    print('all understood' if not bad else f'{bad} not understood')
if __name__ == '__main__': sys.stdout.reconfigure(encoding='utf-8'); check() if 'check' in sys.argv else again() if 'again' in sys.argv else lines() if 'lines' in sys.argv else test()
