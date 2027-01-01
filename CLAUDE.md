# Valley Run

A 47-second photorealistic Blender film (21 shots, 1,138 frames, 24 fps, 2.39:1): a single-seat US Air Force F-16C Block 52 flies low and fast through a curving river valley and between the pylons of a bridge.
**Every model, texture, simulation, camera move and sound is made by the scripts in this repository.** There are no downloaded models or photo textures. Nothing that can be built is stored in git.
The same F-16 also flies in a game for Unreal Engine (`game/`), together with a KC-135R tanker. Every aircraft or vehicle has its own folder in `vehicles/`.

## Commands
```
python build.py setup            # once: .venv with bpy (Blender as a Python module) and the other packages. Needs Python 3.13
python build.py                  # builds what is missing or whose scripts changed
python build.py pilot            # one part and what it needs        --force = again, even if unchanged
python build.py tanker           # the KC-135R: textures, model, files for Unreal (2 minutes)
python build.py list             # state of every part: missing / changed / ready / found (copied in, not built here)
python build.py check            # compares all parts with the numbers in tools/reference.json
```
Windows: use `py -3.13 build.py setup`. After that any Python can start `build.py`; it uses `.venv` by itself. No C compiler is needed: `ziglang` from requirements.txt is used (on Linux and macOS only if there is no gcc or clang; `VR_CC=zig` forces it).
The complete build was tested on Linux. On Windows 11 every part was built and `build.py check` matched version 13, but over several runs, not yet in one go from a fresh clone. What failed there: `free()` on `_aligned_malloc` memory, deleting a file that is still open, and worker processes that get the `sys.path` bpy has changed. Fix such things for both systems.
The whole build takes about 40 minutes on two slow cores; nothing in it needs a GPU. Run it in the background and follow the output.
Logs are in `build/logs/<part>.log`. If a step fails, read the end of that log, fix the cause, run the same command again. Finished parts are kept.

Quick picture without the valley (always look at one after changing the jet, cockpit or pilot):
```
<venv python> tools/jet_shot.py 05 1.6                                                      # film camera of shot 05, 1.6 s into the shot
<venv python> tools/jet_shot.py 17 .4 --cam -1.55,2.74,.93 --at 0,2.51,.85 --lens 112 --hide canopy    # own camera, helmet from the side
```
`<venv python>` is `.venv\Scripts\python.exe` on Windows and `.venv/bin/python` elsewhere. Pictures land in `build/shots/`.

Render the film (needs Blender 5.3 or newer with a GPU, not only the Python module):
- Windows: `Render low res film.bat` (1280 wide) or `Render 4K film.bat` (3840 wide). They look for Blender in the usual Steam folders and ask for `blender.exe` if it isn't there.
- Anywhere: `blender --background --factory-startup --python film/win_run.py -- render_film.py film 1280 64` (`test` instead of `film` = six pictures and a time estimate).
- Pictures already made are kept, so a stopped render goes on where it was. On an RTX 5090: about 35 minutes for 1280, about 3 hours for 4K. `VR_PAIR` says how many parts of the film are rendered side by side (2 if not set; 4 parts in all). In 4K one part made 3.6 pictures a minute and three made 6 to 7; a part needs about 5 GB of graphics memory and 7 GB of memory.
- Results: `renders/`. One picture folder per size and version. **Raise the number in `film/version.txt` after every change that is visible in the film**, otherwise old and new pictures end up in one video.

## Layout
| where | what |
|---|---|
| `build.py` | the parts, their order, their inputs and results (table `STEPS`); its paths start in `film/`, `J` is the F-16's folder and `K` the tanker's |
| `vehicles/f16c/` | the F-16C, used by film and game: `airframe/`, `cockpit/`, `pilot/` (model scripts), `sim/` (flight model), `gear/` (landing gear, only for the game), `wing_bend.py` |
| `vehicles/kc135r/` | the KC-135R tanker, only in the game so far. Its own README explains it |
| `film/` | everything that makes the film; run scripts with this as the working folder |
| `film/scene.py`, `route.py`, `scene2.py`, `terrain3.py` | helpers, course of the river, shape of the valley, boulders |
| `vehicles/f16c/sim/jet.c`, `jet.py` | the aircraft: flight computer, surfaces with real speed limits, engine, air forces from NASA data. It only gets stick, pedals and throttle and knows nothing about the valley, so a player could fly it. Keep it that way |
| `film/sim/pilot.py` | the film's pilot: flies the valley with that aircraft and writes `flight.npz` (`build.py flight`, 1 s). Four takes: `main`, `low` (shot 02), `exit` (18), `sun` (19) |
| `vehicles/f16c/sim/test.py`, `film/sim/test_flight.py` | checks of the aircraft and of the flight, with graphs in `build/flight/`. Run both after any change in one of the two `sim/` folders. `version13.py` is the old flight, only for comparing. `jet.c` also flies the game (landing gear, ground), see below |
| `film/folders.py` | where the vehicles are. A film script that needs a module of the F-16 (`live`, `jet`, `wing_bend`) imports this first |
| `vehicles/f16c/wing_bend.py` | how far the wings bend, measured by NASA on an F-16C. Used by the model, `flight.py` and `fx.py` |
| `film/flight.py` | reads `flight.npz`. Cameras, HUD, dials, control surfaces, pilot and sound all get their numbers here |
| `film/shots2.py`, `shots3.py`, `fly_shots.py` | cameras and shot list. `fly_shots.py` has the last word: every shot is a window in a take (table `PLACE`) |
| `film/film3.py` | puts the valley, forest, rocks, water, haze and aircraft together; `FILES` lists the model files |
| `film/rig.py`, `fx.py`, `near.py` | moving parts and pilot; spray, trails, water; shift to the zero point |
| `film/instruments.py`, `displays.py` | HUD and instrument values, and their pictures for every frame (`live4k/`) |
| `film/fly.py`, `render_film.py`, `groups.py`, `win_run.py` | renders one stretch of the film; runs the whole film; starts a script inside Blender |
| `film/sound_geo.py`, `sound.py`, `surround.py` | rough sound from the real distances and speeds, in stereo and 5.1 (`renders/Valley run rough sound.wav`, `... 5.1.wav`). `surround.py` puts both into a finished film without touching the pictures (needs ffmpeg); `render_film.py` does it by itself. After a change in `sound.py` only: run it and then `surround.py`, 10 seconds in all |
| `film/shim/` | the few scipy functions the film scripts need, for Blender's own Python, which has no scipy |
| `film/assets/<part>/` | model scripts of the landscape: `river`, `rocks`, `trees`; `bridge` is made by `film/bridge.py` |
| `tools/` | `serve.py` offers everything in `renders/` and `renders/check game/` to devices in the home network, new renders by themselves (`python tools/serve.py [minutes]`; only start it when the owner asks); `thumbnail.py` the YouTube thumbnails, from pictures of `game/test/thumbnail_valley.txt` and `thumbnail.txt`; `jet_shot.py` test pictures, `check.py` and `reference.json` comparison with a known good build |

Order when everything is built: terrain → rocks, river; flight; trees; airframe; cockpit → displays; pilot; tanker; bridge; sound (cockpit, displays and sound need the flight). `build.py` handles it.

Inside the parts:
- **pilot**: `tex.py` → `body.py` → `suit.py` (cloth simulation, `cloth.c`) → `hands.py` → `head.py` (helmet, visor, mask) → `build1.py` (harness, g-suit, boots, neck) → `pilot.py --save` (also adds the moving arms from `arms.py`). After a change to `head.py` only: run `head.py`, `build1.py -g`, `pilot.py --save` in that folder. `-g` keeps the g-suit simulation.
- **cockpit**: `ck_tex.py` → `cockpit.py build` → `fit_front.py`. `cockpit.py` uses `airframe.py` and `pilot/sdf.py`. `grips.py` makes throttle and stick; the throttle's shape is in `pilot/throttle_shape.py`, because the glove closes round it: after a change there, build cockpit and pilot. `seat_aces.py` is the ejection seat, `live.py` draws HUD and displays.
- **river**: `simulate.py coarse`, `fine`, `demo` (shallow-water solver `swe.c`) → `demo.py build`. The film uses `river_full.npz` and the water material in `River.blend`. Details: `film/assets/river/README.md`.
- **rocks**: `rocks.py all`. **trees**: `twigs.py` (renders twigs to a texture sheet) → `trees.py save`.

- **tanker**: `kc135/texpaint.py` paints the textures, `blender/export.py` makes the model with bones for Unreal and Blender. Dimensions with their sources: `kc135/spec.py`.

### Adding a vehicle
1. A folder `vehicles/<name>/` with scripts, a README and the sources of its dimensions; what the scripts make goes into `export/` there and into `.gitignore`.
2. A part in `STEPS` of `build.py`, and its numbers in `tools/check.py` and `tools/reference.json`.
3. For the game: an import script `game/tools/ue_<name>.py` that writes to `/Game/Vehicles/<name>` and `Content/Data/<name>/`, a part in `STEPS` of `game/game.py` (also needed by `level`), and an actor like `VRTanker`. Look at it in the game from all sides: Unreal shows surfaces that are inside out, Blender hides them.

## The second film (being made)
Plan, state and next step: `docs/film2.md`. Read "Where we are" there first.

## The game (Unreal Engine 5.9, folder `game/`)
The same jet, cockpit and valley, flown with an Xbox controller, the keyboard or a flight stick with throttle and pedals, and a KC-135R tanker on a fixed oval above the valley (start "Behind the KC-135R tanker" in the menu). Plan, controls and test results: `docs/plan.md`, section 11. It reads the finished parts of the film and never changes them, so run `python build.py` first.
```
python game/game.py build        # makes what is missing or changed, in the right order; build <part> = one part and what it needs
python game/game.py list         # state of every part
python game/game.py play         # starts the game
python game/game.py test game/test/valley.txt 2560x1440     # plays a test script without a window; pictures and numbers in game/Saved/Test/<name>
python game/game.py package      # renders/Valley Run game: a folder with ValleyRun.exe that runs without the editor
<venv python> game/test/make_film.py "rough cut 9" --parts 8        # the second film in 4K HDR10, about half an hour; without --parts 6 minutes
<venv python> game/test/film.py takeoff                      # records the take-off from several cameras, with sound (2 minutes, needs ffmpeg)
```
| where | what |
|---|---|
| `game/game.py` | the parts, their order and results (table `STEPS`), starting, testing, packaging |
| `game/Source/ValleyRun/` | C++: `JetLib` (door to `vehicles/f16c/sim/jet.c`, compiled from there), `VRJet` (controls, ground contact, crash, moving parts, cameras, test pilots), `Live` (HUD and displays, a port of `live.py`), `VRTanker` (the KC-135R: course, boom, signal lights, boom operator and window, collision), `VRSky` (sun, haze, lens as numbers), `VRLand` (plants the trees), `VRSound`, `VRSticks` (flight sticks, throttles and pedals through DirectInput, with a setup in the menu), `VRRecorder` (films straight into the video chip, HDR10 or SDR, 10 bits), `VRMode` (menu, test scripts; the commands are listed in `VRMode.h`) |
| `game/models/` | run in Blender: `bake.py` bakes the F-16's materials into textures (groups `airframe` with the gear, `panel`, `sides`, `cockpit`, `seat`, `pilot`; results in `game/export/f16c`), `bridge.py`, `plants.py` |
| `vehicles/f16c/gear/` | `gear.py` is the landing gear, `jet_parts.py` cuts out the gear doors; `bake.py airframe` runs both |
| `vehicles/f16c/vapour/` | the vapour in hard turns, in the second film (valley) and live in the game. Its README has the commands: `calc.py` calculates where it forms, `film.py` (run in Blender) draws it for the pictures of a filmed scene, `calm.py` measures whether it flashes (straight from the calculation, 6 seconds; run it after every change in `cloud.c`, before rendering: large spots above 3 % flash for the owner, .5 % was too slow), `join.py` lays it over the film (`join.py film`: 4K HDR) or compares two versions, `for_game.py` packs the cloud as 3D textures for the game |
| `game/world/` | `land.py` the land as a function of place (the film's ground, 10 km more river, a plain), `make_world.py` heights, trees, water, map, `airfield.py`, `tunnels.py` (at both ends of the bridge) |
| `game/sound/` | `make_sound.py` makes all sounds. `mixer.py` mixes filmed scenes in 5.1 and stereo from `scene.csv` (camera, jet and tanker in every picture) and puts sound and pictures together: `mixer.py film "<result>" <scenes>`; its faders are in `desk.json`; it takes the pictures with vapour if there are any, `--dry` leaves it out. `echo.py` calculates the echoes of the land from our terrain (strength: `echo` in `desk.json`; the owner chose 2.5). `listen.py` makes short listening tests for the owner's earbuds (stereo only, one question per file, compared versions equally loud; 2 minutes). `radio.py` lets a speech model in ComfyUI speak the radio calls |
| `game/tools/ue_*.py` | run inside Unreal: `ue_import.py` the F-16 (and helpers for the others), `ue_tanker.py` the tanker, `ue_world.py` ground and level, `ue_plants.py`, `ue_sound.py`. The vehicles end up in `/Game/Vehicles/f16c` and `/Game/Vehicles/kc135r` |
| `game/test/` | `test_gear.py` (aircraft on the ground, 2 s), `loads.py` (what tanks, bombs and missiles would do to the flight, 7 s; only numbers, the game has no loads yet), `drag.py` (our drag beside that of an F-16C measured in flight by NASA, seconds), `test_fold.py` (does the landing gear fold without touching anything, 2 s; run it after every change in `gear.py`), `test_textures.py` (are the baked textures sharp and not stretched), `inspect_*.txt` (56 pictures from all sides to look for mistakes), `tanker.txt` (the tanker from all sides), `test_join.py` (the AI pilot behind the tanker, outside Unreal, 4 s), `test_mixer.py` (does the sound mixer agree with physics, 10 s; run it after every change in `mixer.py`), `test_calm.py` (does the AI pilot fly without wobbling, 1 s; with names of filmed scenes it looks for wobbling there), `test_tones.py` (are there ringing tones in the sound of a flight, 6 s; run it and `test_calm.py` before sending a cut), `test_cockpit.py` (is the noise in the cockpit like the one measured in a real F-16, without breathing or static, 5 s), `refuel.txt` with `read_refuel.py` (the whole refuelling), `hookup.txt` (the same as a film), `make_scenes.py` (writes the scenes `takeoff.txt`, `river.txt`, `landing.txt` of the second film), `make_film.py` (the whole second film in one go: films, checks, mixes, checks the file for YouTube), `test_cuts.py` (are two shots mixed in one picture at a cut), `test_flash.py` (does something jump in a single picture), `test_joins.py` (is there a thump in the sound at a cut); `test_same.py` (does the finished film show what was recorded, 10 s; if not, `make_film.py` does not release it), `make_film.py` runs these four, `tanker_round.txt` (one whole round of it), `film.py` (recordings with sound), `recorder.txt` with `read_film.py` (checks the recorder), `sticks.txt` with `read_sticks.py` (flight sticks, throttles and pedals with pretend devices, 1 minute; run it after every change in `VRSticks` or `Input()`), `test_world.py` (does everything stand where it belongs, 5 s), test scripts `*.txt`, `read_runway.py`, `speed.py` |

- **Vapour in the game** (`Vapour` in `VRJet`, `M_Vapour` and `M_Trail` in `ue_import.py`, group `vapour`): the calculated cloud of the film as a 3D texture, looked through step by step; it hangs on the load (from 2.3 g on) and is gone above 4,500 m. `humid 0` in a test script switches it off; the film's scenes do that, because the film gets its own, finer vapour afterwards. `swift 1.8` lets the streaks run faster (the owner chose 1).
- **HUD symbols** are only drawn for eyes within about 2 m of the glass and never through anything (they once showed as a green block on the tail, seen from far behind). The displays (`M_Live`) are much dimmer for cameras outside.
- **Nothing is made by hand in the Unreal editor.** `game/Content` is not in git and is overwritten by the next build. Change the scripts instead.
- **`vehicles/f16c/sim/jet.c` serves both.** Everything for the game hangs on `JetGear`; the film passes 0. After a change there, check that the film's flight stays the same, and run `game/test/test_gear.py`. Compare in a copy of `film/` with `vehicles/` beside it: `film/sim/pilot.py` writes straight over the `flight.npz` that a running render reads. `build.py list` then calls the flight "changed"; a rebuild gives the same numbers.
- Structures in `jet.c` and `JetLib.h` must match; the game stops at the start if they don't.
- **Baking takes long** (jet and gear 16 minutes on an RTX 5090). To try out a shape, `VR_NOBAKE=1 python game/game.py build "bake airframe" --force` writes only the models (10 seconds), and `test_fold.py` checks them. `VR_NOBAKE=airframe` bakes only the landing gear. Always bake at the end if a shape changed: its place in the texture changes too.
- `game.py list` says "found" for parts that were there before it kept notes; it does not notice changes in those. Build them with `--force`.
- The outlines and lines in `airframe.py` are drawn before `warp()` stretches the jet by 2.7 % and moves it 27.5 cm. Measure on the finished model, not in that script.
- Directions: film x east, y north, metres → Unreal X = y, Y = x, centimetres. A model that comes through glTF is turned by 90 degrees (`VR::` functions in `JetLib.h`).
- The conifers and leaf trees come with Unreal 5.9 (plugin Procedural Vegetation Editor) and need `r.Nanite.Foliage`. `-VROwnTrees` shows the film's trees.
- Unreal's editor build wants the .NET Framework SDK, although it does not use it here; `game.py` offers an empty stand-in if it is missing. Visual Studio 2026's compiler 14.51 is blocked by Unreal 5.9, the one of Visual Studio 2022 works.

## Rules
- Units are metres. Jet axes: +X right wing, +Y nose, +Z up (the tanker: +X nose, +Y left wing, +Z up). Pilot's eye (0, 2.50, .865). Helmet parts are modelled around the helmet centre (0, 2.47, .885).
- `film3.py`, `rig.py` and `near.py` find things by name. Keep collection names (`F16_Airframe`, `F16_Canopy`, `F16_Missiles`, `F16_Burner`, `F16_Cockpit`, `F16_Seat`, `F16_Pilot`, `Tree_*`, `Rock_*`), object names like `Pilot_Head`, `Refuelling door` (it turns down 24 degrees in the game when the jet goes to the tanker) and `Refuelling slipway`, material names like `F-16 HUD symbols` and `F-16 Live`, the shape keys `Nozzle closed`, `Short flame`, `Wing bend`, `Throttle forward`, `Throttle back`, `Throttle tipped`, `Stick back` and `Stick right`, the objects `Throttle grip`, `Left hand` and `Right hand`, and the nodes `Afterburner` in the flame materials. Search for a name before you rename it.
- No absolute paths. Use `HERE` (folder of the script) or `ROOT_` (the `film` folder, also in the scripts of the F-16, which take fonts and the C compiler helper `cc.py` from there).
- Random numbers always come from a fixed seed, so a rebuild gives the same model.
- Two folders have a `parts.py`/`look.py` of the same name. A script puts its own folder first in `sys.path`; keep it that way.
- Scripts that run inside Blender (`film/*.py` used by `fly.py`) may only use numpy, bpy and what is in `shim/`. Pillow and scikit-image are for the build only.
- In the C++ of the game a `//` comment in the middle of a line silences everything behind it (it happened twice, once without an error): use `/* */` there.
- The code is dense on purpose (long lines, short names). Change it in small steps and check with a picture.
- No real logos, unit badges or names on the jet and pilot. The tanker carries the national markings ("U.S. Air Force", star, flag); the owner decided on 31 December 2026 to leave them for now. Real photos are reference only, never textures.
- **Keep the documentation up to date** (owner, 31 December 2026). A change is only finished when the text that describes it is right again, in the same commit: this file (commands, tables, open points), the README of the vehicle or part, and the plan of the work in progress (`docs/film2.md`: "Where we are", "To do", the table of the sound, the log). Take out what is no longer true, tick off what is done, and write down what the owner decided.
- If you add a script or a data file, add it to `STEPS` in `build.py`, or changes to it won't be noticed.

## Checking your work
1. `python build.py check`. Water differs a little on every computer, because the flow is turbulent; the other numbers should match within 1 % unless you changed them on purpose. After an approved change, `tools/check.py --write` makes a new reference.
2. Look at `tools/jet_shot.py` pictures of shots 04, 05 and 17 (pilot and cockpit), 09 and 13 (HUD), 07 and 16 (outside).
3. Then the `test` render: six pictures in the full valley. Some faults show only there. Bright sky alone hides reflections in the canopy.

## Adding or changing a shot
The picture numbers of everything after it shift. Touch these places: `SHOTS` in `shots2.py` (length, lens), `PLACE`, `fn`, `ex` and `ln` in `fly_shots.py`, `groups.py` (`render_film.py` stops if a shot is missing there), the lists with shot names in `sound.py`, `LIVE` in `instruments.py` and the lists in `displays.py` and `rig.py` if HUD or displays are in view, the first and last picture of the part `displays` in `build.py`, and `film/version.txt`. Then run `build.py`. Cut so that the flight does not jump back more than about half a second (compare `FS.clock(name, seconds)` of neighbouring shots).

## Things that went wrong before
- **Scratchy dark lines in fine shadows**: the jet flies kilometres from the zero point and Blender rounds positions there. `near.py` moves the whole world in every shot. Materials that use the world position get the shift added back; new materials do too, automatically.
- **Orange reflection in the canopy**: a bright name tape mirrored in the glass. Keep the inner glass reflection low.
- **HUD**: the symbols are drawn at infinity (`rig.py`), so they only line up from the pilot's eye. That is right.
- **Two versions in one film**: raise `film/version.txt`.
- **River level too low**: a change of level needs hours to travel down 12 km of river, so a short simulation is not steady. `simulate.py` corrects the level in rounds and stops if the discharge is not the same everywhere.
- **A label sheet missing on a first build**: `cockpit.py` makes empty ones first and reloads them after drawing.

## Open points (version 16)
**The first film is parked** (owner, 31 December 2026); the second film and the game go on.

The flight engine is finished and in the film, see `docs/plan.md`; version 16 was rendered in 4K on 30 December 2026. Version 17 is not rendered yet: the jet got a real receptacle for the boom on its spine (closed in this film), with guide lines and the serial number 99016 (`receptacle()` and `spine_marks()` in `airframe.py`), and the inside of the nozzle is sand-coloured to brown as in real photos (`innermat`). `build.py check` therefore shows two more objects and one more material for the airframe, and more triangles for the tanker (finer nozzle of the boom); write a new reference once the owner has approved them. Since version 16 the film shows the push into the afterburner (shot 04a) and the engine lighting up (04b) before the view over the shoulder (04), see plan section 6.5.

1. **Helmet (JHMCS)**: usable, not approved. Seen from the side the visor ends slightly too high above the mask; the steel mask buckle is too simple; the black visor rim should be wavier; the front of the top unit is too plain; behind the visor the face is too orange. Ask the owner which part bothers them most before starting. Code: `build_visor`, `house`, `_low`, `_wid` in `vehicles/f16c/pilot/head.py`, glass: `goldvisor` in `mats.py`.
2. **Truck on the bridge, 37 s**: a red block with a white box. Needs windows, lights and detail; the road needs lines. Code: `build_bridge` in `film/scene.py`.
3. **Brown hillsides in shots 04 and 10** lack detail. The smooth, light stripes that version 15 showed at 10 to 11 s are still in the valley (cause unknown), but shot 04 now starts later and no longer shows them.
4. **HUD at 24 s** is blurred by the shaking head in a hard roll. Real, but could be calmer.
5. **Sound** is a rough version. No sounds of the pilot: the owner had voice, straining and breathing taken out on 31 December 2026, so don't add them again. The cockpit has air over the canopy, vents, engine, shaking and rattling in hard turns, knocks when a roll starts, and the pylons of the bridge; its spectrum follows a measurement in an F-16A (NATO RTO-EN-HFM-111, chapter 5, figure 3), only the engine's bass is stronger on purpose. The hiss of the g-suit is gone too, it sounded like a breath. Nobody has judged the 5.1 version on real speakers yet. Wanted: real F-16 recordings.
6. **Gloved left hand on the throttle**: rebuilt twice, still not correct according to the owner; parked on 30 December 2026. What exactly is wrong is not known yet, so ask the owner first, and compare with a photo of a real gloved hand on this throttle. Code: `chain`, `TH`, `hand` and `build` in `vehicles/f16c/pilot/hands.py`, grip shape in `throttle_shape.py`, material `glove` in `mats.py`.

## Open points of the game
1. Nobody has judged the feel of the controls and the sounds yet. Warthog, WinWing F-16EX and Slaw RX Viper V3 are supported (plan, section 11.2) but were only tried with pretend devices.
2. **Accurate F-16 with a realistic flight model** (owner, 1 January 2027): state, effect of loads, steps and the decisions the owner has to take are in section 13 of the plan. Ask for those before starting. Estimates for the landing gear: section 11.3.
3. The high ground away from the valley looks like smooth green dunes; the film never shows it. It is the most visible fault left.
4. The upper edge of the cockpit, just below the canopy, is very dark in the shade (it belongs to the airframe and gets no light from the lamps in `VRJet`).
5. One shape of conifer and one of leaf tree, turned and scaled. Unreal can grow more (`ProceduralVegetationEditorSubsystem`).
6. No weapons, damage, wind or weather.
7. Not tried: a complete build of the game from an empty folder (point 13), other graphics cards.
8. **Tanker:** the AI pilot can refuel (`join -` in a test script), a player cannot yet: nothing in the menu or controls starts it, and the boom only comes down for the AI pilot. The tanker has no sound, no cockpit interior and no wheel bays.
9. The game's pilot was baked before `bake.py` was improved on 30 December 2026 ("found" in `game.py list`). It looks right; baking it again changes its texture layout, so do model and textures together. Front panel, sides, cockpit and seat were baked again on 31 December 2026, with soft shadows in the corners (`*_ao.png`, `SHADE` in `bake.py`).

10. **Release on GitHub, built on the owner's PC** (owner, 1 January 2027; on the list, not started). The whole game as a download; to remove it, deleting the folder must be enough, except settings and saved games in the normal Windows places. Found out so far:
   - Not on GitHub's own computers: 14 GB disk, 6 hours, no graphics card, and baking needs one. Not with a runner on the owner's PC either: the repository is public, so a pull request could run code there. So: build here (`game.py package`, 2 minutes), zip, upload as a release with one command; every upload only after the owner has said yes.
   - A file in a release must be below 2 GiB; the game is 1.9 GB before zipping.
   - To do: release build ("Shipping"; then Unreal keeps its `Saved` folder in `%LOCALAPPDATA%/ValleyRun`, now it is inside the game's folder), Visual C++ files inside the folder instead of an installer, look for entries Unreal leaves in the registry, try it on a clean Windows, text for Windows' warning about an unknown publisher, Epic's licence terms, the national markings of the tanker.
11. **Working ICP, also for the owner's Stream Deck XL** (owner, 1 January 2027; on the list, not started). Now the ICP is only a model in the cockpit, its buttons do nothing, and the DED shows one page (`live.py`, `Live.cpp`). Order proposed: (1) the functions and pages of ICP and DED, after public descriptions of the Block 52; (2) a key on the keyboard for every button, which Elgato's own software can send; (3) later a plug-in of our own, so that the keys show modes and warnings. It fits on the 32 keys: COM 1, COM 2, IFF, LIST, A-A, A-G, digits 0 to 9, ENTR, RCL, the four-way switch, steerpoint up and down, WARN RESET, DRIFT C/O are 26; the six left for gear, speed brakes, view. The XL has no knobs, so the thumbwheels become plus and minus. Belongs to the accurate F-16 (plan, section 13).
12. **Explosions when the jet crashes** (owner, 1 January 2027; on the list, not started). Now a crash only stops the flight and shows a message. Proposed: different by what is hit (rock or runway: fireball, smoke, pieces; water: a column of water, hardly any fire; trees: branches first, then fire), less with little fuel, a burning place that stays until the restart, a matching sound with the delay of the distance. Look at real footage first and judge at full size over time. What the vapour taught: no flat discs that turn to the camera, a real volume with its own light; and nothing in the sound that hisses like static. Explosions of weapons come with the weapons (plan, section 13).
13. **A full build from scratch** (owner, 1 January 2027, has no second computer; on the list, not started). Never done in one go on Windows, neither film nor game. In this order:
   - **Fresh copy:** clone into another folder on the same PC (480 GB free), then `build.py setup`, `build.py`, `build.py check`, `game.py build`, `game.py package`; two to three hours expected. Finds files missing in git and wrong order; does not find programs and settings that are already on the PC. Never touch the owner's own folder; ask before deleting the copy.
   - **Windows Sandbox** (part of Windows 11 Pro; the owner has to switch it on, needs a restart): does the finished game start on a clean Windows? Belongs to point 10.
   - Perhaps later: GitHub Actions for the parts of the first film (no graphics card needed, about 40 minutes), so that every change is tried from a fresh copy. A second Windows in a VHDX file only if somebody else has to build the game.
14. **Time trial through the valley as a game mode** (owner, 1 January 2027; on the list, not started). Proposed, to be talked over first: an item of its own in the menu; flying start at the upper end of the valley, finish behind the bridge; the clock starts at a line; invisible gates along the river (from the route the AI pilot already follows) with split times against the best run; a ceiling, or the fastest way is straight over the mountains; between the pylons of the bridge is the last gate; a crash ends the run, one button starts again at once; best times and the best flight as a ghost jet, kept in `%LOCALAPPDATA%/ValleyRun`. Recording and playing back positions is also what "the film as a programme in the menu" needs, so build that once for both. A change of the flight model (point 2) makes old times worthless: note the version with each time.
15. **Speed of the game.** In 4K on the RTX 5090 (`speed.txt`): 129 to 186 pictures a second; the same version differs by 15 % from one quarter of an hour to the next, so always measure both versions straight after each other. On 1 January 2027 it seemed a third slower (99 to 127): filming (`finest -`) had raised all graphics settings, Unreal wrote them down in `game/Saved/Config/WindowsEditor/GameUserSettings.ini`, and every later flight used them. Now tests begin and end with the game's settings (`Quality` in `VRMode`); the standalone game was never affected. The graphics card is the limit (7.7 of 8.5 ms), the game itself needs 1.9. What can be gained (4K, low through the valley, 118 a second): everything one level lower 134, calculating 42 instead of 50 % of the dots 125, light and reflections lower 123, shadows lower 120; the forest costs about 15, the vapour 3. Possible next: a choice of quality in the menu, DLSS (a plug-in of NVIDIA, has to be downloaded). Tools: `log.csv` shows what each picture cost (`ms_game`, `ms_draw`, `ms_rhi`, `ms_gpu`); in a script `off tanker`, `console <command>`, `console ProfileGPU`.

## How the owner likes to work
- Say what the plan is before a larger change, and show a picture of a new or changed model before it goes into the film.
- Compare with real photos, films or documents of the F-16C Block 52 **before** building something, not after; for anything that moves, look for a film. Check that the picture really shows an F-16 (single engine) and say which one was used. Say plainly what is still different.
- Always keep a version that can be rendered.
