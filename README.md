# Valley Run

A 47-second film of an F-16C Block 52 flying through a river valley and between the pylons of a bridge. Everything in it is made by the scripts in this repository: jet, cockpit, pilot, valley, trees, rocks, simulated water, bridge, textures, flight, cameras and rough sound (stereo and 5.1).

## What is where
| folder | what |
|---|---|
| `vehicles/f16c/` | the F-16C: airframe, cockpit, pilot, landing gear and flight model, used by the film and the game |
| `vehicles/kc135r/` | the KC-135R tanker, so far only in the game |
| `film/` | the film: valley, river, trees, bridge, flight, cameras, sound, rendering |
| `game/` | the game for Unreal Engine |
| `docs/plan.md` | how it was made, sources, test results |

## Build it from scratch (Windows)
You need Git, about 12 GB of free disk space, an internet connection for the first step, and **Python 3.13** (from python.org or `winget install Python.Python.3.13`; other versions don't work with the Blender module). You don't need a C compiler.

1. Open a terminal in this folder.
2. `py -3.13 build.py setup`   downloads Blender as a Python module and the other packages into `.venv`.
3. `py -3.13 build.py`   builds everything. If it stops, run the same command again; finished parts are kept.
4. `py -3.13 build.py check`   compares the result with a known good build.
5. Double-click `Render low res film.bat`, or `Render 4K film.bat`. This needs Blender 5.3 or newer, for example from Steam.

On Linux or macOS the steps are the same with `python3.13` instead of `py -3.13`. The render command is in `CLAUDE.md`.

The whole build took about 40 minutes on a small two-core Linux machine with 8 GB of memory and no graphics card, using the same C compiler as on Windows. The river takes longest.

## The game
The same jet and valley as a game for Unreal Engine 5.9: take off from an airfield, fly the valley, go under the bridge and land, or start behind a KC-135R tanker at 15,000 ft, with an Xbox controller, the keyboard, or a flight stick with throttle and pedals (Thrustmaster Warthog, WinWing F-16EX, Slaw RX Viper and others; the menu has a setup for them, so far only tried with simulated devices). After the film's parts are built:

1. Install Unreal Engine 5.9 with the Epic Games Launcher, and Visual Studio 2022 or its Build Tools with "Desktop development with C++". Blender 5.3 or newer is needed too.
2. `python game/game.py build`   makes the game; the first time takes about an hour or two.
3. `python game/game.py play`
4. If you like: `python game/game.py package`   makes `renders/Valley Run game`, a folder that runs without Unreal. Start `ValleyRun.exe` in it.

The controls are in the menu. It was made on an RTX 5090, where it runs at about 140 to 170 pictures a second in 4K. It has not been tried on a smaller graphics card, and it reserves 10 GB of graphics memory for textures (`r.Streaming.PoolSize` in `game/Config/DefaultEngine.ini`). A complete build of the game from an empty folder has not been tried yet either.

## With Claude Code
Start `claude` in this folder. It reads `CLAUDE.md`, which explains the structure, the rules, how to check the work and what is still open. For example:
- "Set up the project and build everything from scratch"
- "Give the truck on the bridge windows and lights, and show me a picture"
- "Rework the helmet visor"

## Good to know
- Finished models, simulations and renders are not in git (`.gitignore`), because the scripts make them. To skip the build, copy the finished files into the same places under `film/` and `vehicles/`; `build.py list` then shows them as "found".
- The river is a turbulent simulation, so its foam and ripples differ in detail from one computer to the next. The water level, depth and speed match, and so do the other parts.
- Tested on Linux: a fresh clone was built completely, `build.py check` found no differences, and two film pictures in the full valley matched version 13. On Windows 11 every part was built and `build.py check` found no differences, but over several runs, not yet in one go from a fresh clone. The whole film was rendered there, in 1280 and in 4K.
- Not included: the storyboard pages, the labelled route map and the reference photos.
- The fonts in `film/fonts` and `vehicles/f16c/cockpit/fonts` are free fonts by others; their licences are next to them. The scripts have no licence yet: anyone may read them here, but formally nobody else may reuse them until a licence is added.
