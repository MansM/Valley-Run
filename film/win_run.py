"""Started by 'Start render.bat'. Runs one job from jobs.txt inside Blender, for this run only: nothing is installed and no preferences are saved."""
import sys, os, runpy, traceback, bpy
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); os.chdir(HERE); sys.path.insert(0, HERE)
try: import scipy
except ImportError: sys.path.insert(1, os.path.join(HERE, 'shim'))
os.environ['VR_GPU'] = os.environ.get('VR_GPU', '1'); os.environ['VR_OUT'] = os.path.join(ROOT, 'renders'); os.makedirs(os.environ['VR_OUT'], exist_ok=True); job = sys.argv[sys.argv.index('--')+1:]
print('BLENDER', bpy.app.version_string, 'PYTHON', sys.version.split()[0], 'JOB', job, flush=True)
if bpy.app.version < (5, 3, 0): print('STOP: this project needs Blender 5.3 or newer', flush=True); sys.exit(3)
sys.argv = [os.path.join(HERE, job[0]), '--job', *job[1:]]
try: runpy.run_path(sys.argv[0], run_name='__main__'); print('JOB DONE', job, flush=True)
except BaseException: traceback.print_exc(); print('JOB FAILED', job, flush=True); sys.exit(1)
