"""pictures a second from a test log: python game/test/speed.py speed [from to] ..."""
import sys, csv, os, numpy as np
d = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'Saved', 'Test'); n = sys.argv[1]; r = list(csv.DictReader(open(os.path.join(d, n, 'log.csv')))); t, ms = (np.array([float(q[k]) for q in r]) for k in ('t', 'ms')); L = [float(x) for x in sys.argv[2:]] or [t[0], t[-1]]
for a, b in zip(L[::2], L[1::2]): k = (t >= a+.5) & (t < b); q = ms[k]; print(f'{n} {a:g}-{b:g} s: {1000/np.median(q):.0f} pictures a second, one in a hundred slower than {np.percentile(q, 99):.1f} ms')
