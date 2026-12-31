# The second film: from take-off to dusk, with refuelling

Working plan. **Whoever continues here: read "Where we are" first, then do the first task that is not done.** Keep that section up to date after every task and commit.

## Where we are
| Task | State |
|---|---|
| A Recording | done |
| B Script | done, the owner has not seen it yet |
| C Shark fin | works, test clip sent to the owner |
| D Hook-up | **next** |
| *Show the owner pictures and clips of A to D, wait for approval* | |
| E Boom operator, breakaway | |
| F Light: low sun, dusk | |
| G The film as a programme in the game | |
| H Sound and radio | |
| I Recording the whole film | |
| J Docs | |

**Next step:** task D.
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

### C Shark fin (works)
**How it works now:** `game/world/clouds.py` calculates a height map of cloud domes, `game/tools/ue_clouds.py` makes the material of the closed layer from it, `VRSky` (C++) switches it on and moves it with the tanker. In a test script: `clouds closed <top above the tanker's middle>`, `clouds loose`, `clouds <parameter> <value>`, `sun <degrees from north> <height>`, `expose`, `white`, `haze`. Moving cameras: `glide`. `game/test/shark.txt` films the shot and takes pictures. Good values: top 3.5 to 4, sun 60 17, white 5600, haze 0, expose 1.4, cameras on the west side looking towards the sun.
**Found out:** the clouds only appear once their shaders are compiled, so `Closed()` waits for that. Relief needs short shadows (400 m instead of 15 km). Grain at the horizon came from steps that were too long: 14 km of view, 1,536 steps. Half resolution looks like full and is a third faster.
**Still open:** in 4K 56 to 71 pictures a second in wide shots; at the very start of the shot a trace of the back shows; the brightest cloud has only 320 nit in HDR, sunlit cloud may have 500; inside the layer it is blue instead of white (needed for shot 6).

**The task was:**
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

## Script (task B)

About 3 minutes 30. The light goes with the story: afternoon at take-off and at the tanker, low sun in the valley, dusk at the end. Call signs are made up: the F-16 is **Raven 11**, the tanker **Anvil 31**. Radio only in shots from the F-16's cockpit (C) or through the boom operator's window (B).

| No | s | From | What happens | AI pilot | Radio |
|---|---|---|---|---|---|
| 1 | 4 | beside the runway, low | the jet waits, the burner lights | brakes, full power | |
| 2 | 5 | C | over the step into the afterburner, the runway starts to run, speed in the HUD | take-off | |
| 3 | 5 | stands beside the runway, follows | it comes, the nose lifts, it roars past | | |
| 4 | 5 | fixed to the jet, main wheel | the wheel leaves the ground, folds, doors close | | |
| 5 | 5 | behind | climbs and turns towards the clouds | climb | |
| 6 | 5 | behind, close | white all round, then it breaks out above the clouds into the sun | climb | |
| 7 | 7 | low over the cloud tops, long lens | an empty sea of cloud; a fin slides into the picture | tanker in the layer | |
| 8 | 5 | in front of the F-16 | it comes closer over the clouds | join | |
| 9 | 7 | C | the fin ahead, seen through the HUD | join | R: "Anvil three one, Raven one one, visual. Nose cold, switches safe." A: "Raven one one, Anvil, good afternoon. Cleared pre-contact." |
| 10 | 7 | beside the tanker | the fin draws a furrow; back, wings and engines rise out of the cloud | tanker climbs out | |
| 11 | 6 | wide, from the side | the boom comes down, the F-16 slides in behind | to pre-contact | |
| 12 | 8 | B | the F-16 grows in the window | hold, then forwards | R: "Raven one one, pre-contact, ready." A: "Cleared contact." |
| 13 | 8 | C, looking up | belly of the tanker, signal lights, the boom passes the canopy; RDY is blue. Not quite in line at first: a small correction by both | forwards 1 ft a second, half a metre off, corrects | A: "Forward ten. Five. Three. Two. One." |
| 14 | 5 | on the spine of the F-16 | the nozzle slides into the receptacle | hold | |
| 15 | 5 | C, lights beside the HUD | a thump; RDY goes out, AR turns green | hold | A: "Contact." R: "Contact." |
| 16 | 8 | C, fuel gauge | the counter climbs: 3,100, 3,200 ... | hold | A: "You're taking fuel. How much today?" R: "Top-off, please." |
| 17 | 8 | B, close | pilot under the canopy, boom breathing in and out through its colours | hold | A: "Nice and steady." |
| 18 | 8 | wide, from below and the side | both aircraft in the sun over the clouds | hold | |
| 19 | 5 | C, fuel gauge | 6,800, 6,900 | hold | R: "Raven one one is full." A: "Copy, three point eight." |
| 20 | 6 | B | disconnect, a puff of fuel mist, the F-16 drops back | back | R: "Disconnect." A: "Disconnect. You're clear to the right. Fly safe." |
| 21 | 7 | outside, right of the tanker | it rolls away, belly to the camera, down to the clouds | roll away | R (still from inside, over the cut): "Thanks for the gas." |
| 22 | 5 | behind | down through a gap, the valley lies in low sun | dive | |
| 23 | 7 | behind, low | along the river | valley | |
| 24 | 7 | C | hard turn, straight into the sun | valley | |
| 25 | 5 | from a rock | it comes head-on and passes | valley | |
| 26 | 6 | fixed to the wing | rocks and trees rush by, vapour | valley | |
| 27 | 7 | from the bridge | between the pylons, under the deck | valley | |
| 28 | 6 | behind | pulls up into the sun | climb | |
| 29 | 7 | airfield, long lens | dusk, runway lights, a landing light far away | final approach | |
| 30 | 7 | C | runway lights in the HUD | final approach | |
| 31 | 6 | beside the runway | the main wheels touch | landing | |
| 32 | 6 | low, against the orange sky | nose held up, rolling past | landing | |
| 33 | 8 | behind | it slows down, the lights go on ahead, black | brakes | |

**Sources, only looked at and listened to:** "F-16 Pilot Communications During Aerial Refueling" (US Air National Guard film of 18 June 2018, F-16s of the 120th Fighter Squadron behind a KC-135; the real radio, and the view through the boom operator's window) and "F-16 Falcon Inflight Refueling, Cockpit Video" (F-16C of the 177th Fighter Wing over Afghanistan), both on YouTube; both show single-engined F-16s. What they show: the talk is short and friendly, the boom operator asks how much, gives "cleared contact", both say "contact" and "disconnect", and at the end the boom operator says how much was given. The window is framed by dark, riveted metal; the fairing of the boom hangs in at the top. On the F-16 the door of the receptacle is open: a small dark slot on the spine, with white guide lines on spine and wings. The order of positions and the lights RDY, AR and DISC: wiki of the Falcon simulator group UOAF. "From The Cockpit: Viper On The Boom" (SOFREP, 2015): the pilot follows the signal lights from the position before contact, and the first try is often not quite in line, so both correct a little.
**ESTIMATE:** fuel 2,000 to 2,500 lb a minute (no public number for the F-16 found; the film cuts anyway), closing speed 1 ft a second, speed 310 to 315 knots.
**To add to the F-16 for this:** open door of the receptacle; the white guide lines are paint and would change the first film's jet, so only if the owner wants them.

## Risks
| Risk | What then |
|---|---|
| Clouds look soft close up or cost too much | fog volumes near the fin, camera further away, longer lens |
| Holding contact shakes | softer gains, the tanker's course without turns |
| HDR output needs an HDR screen | take the linear picture and do the PQ curve in ffmpeg or a shader |
| Computer voices sound cheap | shorter lines, more radio effect, or the owner speaks them |

## Log
- 31 Dec 2026, 09:10: plan written.
- 09:14: A done.
- 09:17: B done.
- 09:39: C works. `game/test/film.py takeoff` uses the recorder too: 105 s instead of 6 minutes.
