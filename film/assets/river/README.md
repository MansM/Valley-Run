# River asset
| file | what |
|---|---|
| `River.blend` | animated demo reach, s 4725 to 4985, frames 1 to 120 at 24 fps. Collections `River_Reach`, `River_Demo_Bed`, `River_Demo_Rocks`, `River_Spray` (+ `River_Demo_Backdrop`, only for reflections). Material `River_Water` |
| `river_full.npz` | simulated water for the whole valley, s -1470 to 11200 |
| `river_demo.npz` | same fields for s 4590 to 5040 from a finer run (0.33 x 0.23-0.32 m) |
| `river.py` | `build_full(collection_name='River_Full')`, `build_reach(s0, s1, collection_name='River_Reach', spacing=.3)`, `build_spray(s0, s1)`, `material()`; add `npz='.../river_demo.npz'` inside s 4600 to 5030 for the finer data |
| `simulate.py` | runs the whole simulation: coarse, fine, demo |
| `swe.c`, `grid.py`, `waves.py`, `post.py`, `rescale.py`, `demo.py` | solver, grid, standing waves, conversion for the film, change of discharge, demo file |
| `check.py`, `validate.py` | checks against hydraulics; `python validate.py` writes `validation.md` and `validation.png` |

Usage in the main scene: `film3.river()` imports `river.py`; then `river.build_full()`. Objects sit in world coordinates, no transform needed. If a detailed reach is used, cut or hide the same s range of the full mesh (`rw_pos.x` = s).
The surface runs under the banks and under boulders until the bed is 0.15 m above it, so banks and rocks must be in the scene to give the shoreline. Do not cast it with caustics on. True displacement works only where the vertex attribute `rw_disp` = 1 (`build_reach`).
Motion: value node `River time` = frame/24 (simple driver). Appending the material keeps it.

## river_full.npz
Render mesh (per vertex): `verts` xyz world m, `tris`, `vel` world XY surface velocity m/s, `flow_sn` same in river coordinates (ds/dt, dn/dt), `pos_sn` (s, n), `depth` m, `froude`, `turb` turbulent kinetic energy m2/s2, `foam` fresh whitewater 0-1, `foam_old` drifting residual foam 0-1, `wave` standing-wave height m (already in verts).
Simulation grid (`gs` = s of rows, columns n = `ge` * `ghalf`): `g_eta` water level above terrain3.floor, `g_zb` bed above floor without boulders, `g_dome` boulders, `g_us`, `g_un`, `g_turb`, `g_foam`, `g_foam_old`.
Standing waves on a 0.35 m grid (s = `w_s0`+i*`w_d`, n = `w_n0`+j*`w_d`): `w_z` * `w_scale` = height m, `w_cap`/255 = whitecap.
`level_s`, `level`: mean water level above floor along s, handy for wet bands on rocks and banks.
Spray: `spray_pos` xyz, `spray_vel` world XY m/s, `spray_strength`, `spray_sn` for the 9000 strongest whitewater spots.
Blender mesh attributes: `rw_pos`, `rw_flow`, `rw_vel`, `rw_disp`, and `depth froude turb foam foam_old wave` as above.
