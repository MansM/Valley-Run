# KC-135R Stratotanker

A tanker with bones and textures for Blender and Unreal, made entirely by Python. Geometry comes from published dimensions and from measurements in photographs; every texture is painted by numpy and Pillow. It was made in a separate project in December 2026 and moved here as the tanker for the F-16.

## What comes out (`export/`, not in git)
- `fbx/`: one mesh with 33 bones in three levels of detail (65,000, 26,000 and 13,000 triangles), in centimetres, nose along +X
- `textures/`: colour, ORM (shade, roughness, metal) and bumps; 8192 x 2048 for the fuselage
- `KC135R.blend`, `KC135R.glb`: the same model in metres
- `kc135_tanker_data.json`: pivot, limits and contact envelope of the boom, places to attach things, in Unreal's axes

The boom swings, drops, telescopes and has moving fins. Ailerons, flaps, elevators, rudder, tailplane, fans, landing gear and gear doors have bones of their own. Each of the 14 signal lights for the pilot behind it has its own material.

## Commands (from the root of the repository)
```
python build.py tanker                                                          # textures and model, 1 to 2 minutes
<venv python> vehicles/kc135r/tests/test_model.py                               # dimensions, mesh, boom calculation
<venv python> vehicles/kc135r/tests/check_fbx.py                                # units, axes and bones of the Unreal files
<venv python> vehicles/kc135r/blender/render_stills.py -- build/tanker boom     # pictures: side top bottom front hero nose boom receiver engines
python game/game.py build tanker                                                # brings it into the game
```

## Layout
| where | what |
|---|---|
| `kc135/spec.py` | every dimension with its source; start here to change the aircraft |
| `kc135/airframe.py`, `meshlib.py` | geometry at three levels of detail |
| `kc135/texpaint.py` | textures and markings |
| `kc135/rig.py` | bones, limits and the data for Unreal |
| `kc135/refuel.py` | boom angles, contact envelope and signal lights as a calculation, to be moved into the game later |
| `blender/` | the only code that needs Blender: `kc_blender.py`, `export.py`, `render_stills.py`, `render_flight.py` (demo flight, with `kc135/clouds.py` and `composite.py`) |
| `docs/UNREAL.md` | bones, refuelling data and signal lights in Unreal |
| `docs/REFERENCES.md` | sources, measured photographs, and where they run out |

**Axes:** `spec.py` counts like Boeing (stations backwards, butt lines to the left, water lines upwards). The model has X forwards, Y left, Z up. That is not the F-16's (X right, Y forwards, Z up): turned by 90 degrees round Z they fit.

## Known limits
- No cockpit interior; the wheel bays are dark panels. The game hides the landing gear in flight.
- The main gear folds only roughly.
- Wing sections, the edges of the coloured bands on the boom and the points where the signal lights change are estimates; `docs/REFERENCES.md` lists them.
- The paint has about 2 pixels per centimetre, the F-16's in the film about 4.
