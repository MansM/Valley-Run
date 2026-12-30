# Valley Run

A 47-second film of an F-16C Block 52 flying through a river valley and between the pylons of a bridge. Everything in it is made by the scripts in this repository: jet, cockpit, pilot, valley, trees, rocks, simulated water, bridge, textures, flight, cameras and rough sound.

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
The same jet and valley as a game for Unreal Engine 5.9: take off from an airfield, fly the valley, go under the bridge and land, with an Xbox controller or the keyboard. After the film's parts are built:

1. Install Unreal Engine 5.9 with the Epic Games Launcher, and Visual Studio 2022 or its Build Tools with "Desktop development with C++". Blender 5.3 or newer is needed too.
2. `python game/game.py build`   makes the game; the first time takes about an hour or two.
3. `python game/game.py play`

The controls are in the menu. It was made on an RTX 5090; it has not been tried on a smaller graphics card.

## With Claude Code
Start `claude` in this folder. It reads `CLAUDE.md`, which explains the structure, the rules, how to check the work and what is still open. For example:
- "Set up the project and build everything from scratch"
- "Give the truck on the bridge windows and lights, and show me a picture"
- "Rework the helmet visor"

## Good to know
- Finished models, simulations and renders are not in git (`.gitignore`), because the scripts make them. To skip the build, copy the finished files into the same places under `film/`; `build.py list` then shows them as "found".
- The river is a turbulent simulation, so its foam and ripples differ in detail from version 13. The water level, depth and speed match, and so do the other parts.
- Tested on Linux: a fresh clone was built completely, `build.py check` found no differences, and two film pictures in the full valley matched version 13. On Windows 11 every part was built and `build.py check` found no differences, but over several runs, not yet in one go from a fresh clone. The full valley has not been rendered there yet.
- Not included: the storyboard pages, the labelled route map and the reference photos.
- The fonts in `film/fonts` and `film/assets/cockpit/fonts` are free fonts by others; their licences are next to them. The scripts have no licence yet. Add one if you make the repository public.
