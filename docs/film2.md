# The second film: from take-off to dusk, with refuelling

Working plan. **Whoever continues here: read "Where we are" first, then do the first task that is not done.** Keep that section up to date after every task and commit.

## Where we are
| Task | State |
|---|---|
| A Recording | done |
| B Script | **next** |
| C Shark fin | |
| D Hook-up | |
| *Show the owner pictures and clips of A to D, wait for approval* | |
| E Boom operator, breakaway | |
| F Light: low sun, dusk | |
| G The film as a programme in the game | |
| H Sound and radio | |
| I Recording the whole film | |
| J Docs | |

**Next step:** task B.
**Branch:** `second-film`, from `main`. Commit locally after every task; push only when the owner asks.

## What the owner asked for (31 December 2026)
1. The F-16 takes off.
2. It flies to the tanker, of which only the tail fin shows above the clouds, like the fin of a shark in water.
3. It refuels: hooking up, views from the F-16's cockpit with the fuel counter going up, from the boom operator and from outside. Both aircraft mostly clear of cloud.
4. It disconnects and rolls away.
5. It flies through the valley, also into the sun.
6. It lands at dusk.
- Some realistic radio between pilot and boom operator while the cockpit or boom operator view is on.
- The AI pilot does all the flying: programs that only move stick, pedals and throttle, no canned movements.
- Made with the Unreal game, in real time, 60 pictures a second, HDR, sound in 5.1 and stereo.
- **First the recording, then script, shark fin and hook-up; show pictures of those before building the rest.** Live 5.1 in the game comes later (task H).

Still valid from before: no sounds of the pilot such as breathing or straining, only the radio. Look at real films and photos before building, and say what was used. No real unit badges; the tanker keeps "U.S. Air Force", star and flag. Ask before every download. Never overwrite approved films.

## How to work
- **Before every new task, check the usage** (PowerShell: `claude -p "/usage"`). Above 80 % of the block: start no large task. Above 90 %: bring this file up to date, commit, stop.
- Every task ends with a check that proves it, a line under "Log" and a commit.
- Tests run without a window: `python game/game.py test game/test/<name>.txt 1920x1080`.
- The film's models and flight (first film) must not change. `python build.py check` and `python film/sim/test_flight.py` show it.

## Tasks

### A Recording (done)
**How it works now:** test script command `film <name> hdr` or `film <name> sdr`, `film -` ends it (`VRRecorder`); the video lands in `game/Saved/Test/<script>/<name>.mp4`. `python game/test/read_film.py <script>` checks it. The words of the game's own display are not in it, the HUD of the jet is. Measured in 4K: 94 pictures a second while recording, 300 of 300 pictures, SDR within 1 of 255 of the game, HDR10 with white paper at 203 nit and highlights up to 1,000.
**Found out:** a view extension swaps the target of the picture for one of our own, so HDR needs neither an HDR screen nor a setting. ffmpeg has to convert the colours itself; the video chip alone is up to 10 % off. The marks for HDR must go through the `setparams` filter.

**Before:** every picture became a PNG file, 0.95 s each in 4K, although the game draws one in 7 ms. 8 bit only.
**Goal:** straight into the video encoder of the graphics card, 4K, 60 pictures a second of film, 10 bit, HDR10 (BT.2020, PQ) and also SDR.
**How:** a new C++ class `VRRecorder`:
1. take the finished picture on the graphics card just before it would be shown (`OnBackBufferReadyToPresent`, works without a window too), copy it to memory with a few `FRHIGPUTextureReadback` in turn, so that the game never waits;
2. a thread of its own hands the raw pictures to ffmpeg (`hevc_nvenc`, 10 bit, takes `x2bgr10le` directly; measured: 127 raw 4K pictures a second);
3. HDR: `r.HDR.EnableHDROutput`, output device ST 2084 1000 nit, gamut BT.2020. If the engine refuses without an HDR screen, set the support flag at the start. Tune sun, flame and lamps so that they are clearly brighter than white paper (about 200 nit);
4. script command `film <name>` / `film -`; the game keeps its fixed time step, so no picture is ever lost;
5. without ffmpeg the old way with PNG stays.
**Checks:** number of pictures in the video = number asked for; colours of a test picture come back within 1 %; the same flight recorded twice gives the same pictures; speed in 4K at least 40 pictures a second; brightest places above 500 nit in HDR, none above 1,000; SDR looks like the game.

### B Script
Watch real films of F-16s refuelling behind a KC-135 (from the F-16, from the boom pod, from outside) and read public documents for the procedure and the calls (ATP-56 / ATP-3.3.4.2). Result in this file: shots with length, camera, what the AI pilot does, light, radio lines. About 3½ minutes.

### C Shark fin
A closed layer of cloud with a clearly drawn, slowly rolling top. The tanker flies in it so that only the fin (7.5 m high) cuts through, with a wake in the cloud behind it. The present clouds are loose tufts above 5 km.
**How:** own cloud material (closed layer, height as a parameter) and, close to the fin, fog volumes or a cut-out in the density along the tanker's path. Must run at 60 pictures a second in 4K.
**Checks:** pictures from three distances, beside photos of real cloud tops; pictures a second.

### D Hook-up
**AI pilot:** new task `Join`: from 1 km behind to the position before contact (50 ft behind and below), then forwards at about 1 ft a second into contact, hold for as long as asked. It works in the tanker's axes: position and speed error -> wanted acceleration -> bank, load and throttle, as the pilot of the valley does.
**Tanker:** boom comes down, follows the receptacle (`vehicles/kc135r/kc135/refuel.py` -> C++), telescopes, nozzle locks; 14 signal lights; disconnect when a limit is reached. Limits: 20 to 40 degrees down (F-16 at least 25), 10 degrees sideways, 6 to 18 ft out.
**F-16:** receptacle on the spine at (0, -.99, .73); lights RDY, AR, DISC beside the HUD; fuel rises about 2,500 lb a minute (to be checked with a source), counter in steps of 100 lb.
**Checks:** nozzle to receptacle less than 5 cm while hooked up; jet stays within half of the limits for 60 s; nothing touches except the nozzle; twice the same result; pictures from cockpit, boom and outside.

### E Boom operator, breakaway
The view through the window of the boom pod (frame, a little of the controls; no person). Disconnect, drop back 50 ft, roll away to the right and down.

### F Light
Sun and sky as parameters of a scene: high day for the tanker, low sun in the valley, dusk with runway lights, landing light and position lights for the landing. HDR brightness of all lamps.

### G The film as a programme in the game
`VRFilm`: a table of scenes (start state, task for the AI pilot, light, clouds, tanker, cameras with times). It plays live from the menu ("Watch the film") and is recorded from the same table. Cuts jump in time and place; inside a shot everything is flown.

### H Sound and radio
The better cockpit of the first film (`film/sound.py`) for the game; tanker, wind of the boom, contact, disconnect; every sound with a place. Live in stereo or 5.1. For the video the sound is mixed from the game's own list, as `game/test/film.py` does now, into stereo and 5.1. Radio: a free voice program (ask before downloading, check that its licence allows publishing), band 300 to 3,400 Hz, squelch, a little noise.

### I Recording the whole film
HDR10 in 4K with 60 pictures a second, and an SDR version. Look at every shot, measure brightness and loudness, repair, record again. New file names in `renders/`.

### J Docs
README, CLAUDE.md, `docs/plan.md` section 12; ask whether to push.

## Risks
| Risk | What then |
|---|---|
| Clouds look soft close up or cost too much | fog volumes near the fin, camera further away, longer lens |
| Holding contact shakes | softer gains, the tanker's course without turns |
| HDR output needs an HDR screen | take the linear picture and do the PQ curve in ffmpeg or a shader |
| Computer voices sound cheap | shorter lines, more radio effect, or the owner speaks them |

## Log
- 31 Dec 2026, 09:10: plan written.
- 09:35: A done. `game/test/film.py takeoff` uses the recorder too: 105 s instead of 6 minutes.
