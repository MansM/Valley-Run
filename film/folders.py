"""Where the vehicles are. Each one has its own folder in vehicles/. After `import folders` the F-16's own modules can be imported from the film's scripts: wing_bend, live (cockpit), jet (flight model)."""
import os, sys
FILM = os.path.dirname(os.path.abspath(__file__)); VEHICLES = os.path.join(os.path.dirname(FILM), 'vehicles').replace('\\', '/'); F16 = VEHICLES+'/f16c'
sys.path += [p for p in (F16, F16+'/cockpit', F16+'/sim') if p not in sys.path]          # at the end, so that the film's own files win
