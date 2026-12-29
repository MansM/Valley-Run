"""Compiles the three small C files, on Windows, Linux or macOS.
Uses gcc or clang if there is one, otherwise the compiler inside the Python package `ziglang` (requirements.txt installs it, so no separate compiler is needed).
VR_CC=zig in the environment always takes that one."""
import os, shutil, subprocess, sys
WIN = os.name == 'nt'
def compilers():
    zig = os.environ.get('VR_CC') == 'zig'; c = [] if WIN or zig else [[p] for p in ('gcc', 'clang') if shutil.which(p)]
    try: import ziglang; c.append([sys.executable, '-m', 'ziglang', 'cc'])
    except ImportError: pass
    if WIN and not zig: c += [[p] for p in ('gcc', 'clang') if shutil.which(p)]
    return c
def _run(src, out, extra, openmp):
    if os.path.exists(out) and os.path.getmtime(out) >= os.path.getmtime(src): return out
    os.makedirs(os.path.dirname(out), exist_ok=True); err = []; exp = '-DEXPORT='+('__declspec(dllexport)' if WIN else '')
    for c in compilers():
        for omp in ([['-fopenmp'], []] if openmp and 'ziglang' not in c else [[]]):       # zig has no OpenMP; everything still works without it, on one core
            cmd = [*c, '-O3', '-ffast-math', '-march=native', exp, *omp, *extra, '-o', out, src]+([] if WIN else ['-lm'])
            r = subprocess.run(cmd, capture_output=True, text=True)
            if r.returncode == 0: print('compiled', os.path.basename(src), 'with', ' '.join(c[-2:]), 'OpenMP' if omp else 'one core', flush=True); return out
            err.append(' '.join(cmd)+'\n'+r.stderr[-800:])
    raise SystemExit('No working C compiler. Run: pip install ziglang\n'+'\n'.join(err))
def shared(src, stem, openmp=False): return _run(src, stem+('.dll' if WIN else '.so'), ['-shared']+([] if WIN else ['-fPIC']), openmp)
def program(src, stem, openmp=False): return _run(src, stem+('.exe' if WIN else ''), [], openmp)
