# The second film: from take-off to dusk, with refuelling

Working plan. **Whoever continues here: read "Where we are" first, then do the first task that is not done.** Keep that section up to date after every task and commit.

## Where we are
| Task | State |
|---|---|
| A Recording | done |
| B Script | done; the plan below was the start, the film as it is cut stands in `game/test/make_scenes.py` and `hookup.txt`: 48 shots, 2:12 |
| C Shark fin | dropped: did not look real |
| D Hook-up | done; second version, more like a cinema film |
| *Show the owner pictures and clips of A to D, wait for approval* | approved on 31 December 2026: make the rest in the same style, "don't forget the take-off" |
| D2 Take-off, climb, first sight of the tanker | done, 32 s, all at normal speed; since rough cut 4 the pilot runs the engine up against the wheel brakes, lets go and lights the afterburner at once (owner's wish) |
| E Boom operator, breakaway | done, in the refuelling |
| F Light: low sun, dusk; valley and landing filmed | done. Vapour in hard turns: approved "for now" on 1 January 2027, in cut 14 in all outside shots of the valley |
| G The film as a programme in the game | to be talked over first, see "To do" |
| H Sound and radio | done: every group judged by the owner on 1 January 2027 with earbuds (verdicts under task H), all on except music. Nobody has heard the 5.1 version on real speakers yet |
| I Recording the whole film | **rough cut 16** is the newest (1 January 2027, 2:12, 4K HDR10): all sound choices, no slow motion except at the landing, vapour in the valley (still the slow one), no light of HUD and displays seen from outside ("landing looks fine as well"). Cut 17 = the same with the faster vapour |
| J Docs | kept up to date with every commit |

**Next step:** finish cut 17: pictures of the faster vapour in `build/vapour/river3`, check them, lay them over the film, `make_film.py "rough cut 17, ..." --keep --small`. To lay new vapour into the film: `vehicles/f16c/vapour/README.md`, then `make_film.py "<name>" --keep --small` (the mixer takes the pictures with vapour by itself). If the owner approves the cut: new upload by the owner, with the new times below. The version online on YouTube ("Flight of the Viper", 0SqJBTAcfs8) is rough cut 8 with engine and radio only. **The first film is parked** (owner, 31 December 2026): version 17 is not rendered.
**Branch:** `second-film-sound`, from `main`, on GitHub as pull request 10 since 1 January 2027 (`second-film` was merged as pull request 9). Commit locally after every task; push only when the owner asks.

## To do
Picture
- [x] **Receptacle for the boom on the F-16** (asked for by the owner on 31 December 2026): opening with a door that turns down and becomes the ramp, slanted back wall with the hole, latches, lamps, white guide lines and serial number, after a DVIDS photo of an F-16C from above ("Refueling the F-16"). The nozzle of the boom is finer. New shots: it searches over the skin, slides over the door into the hole, and leaves it again. Still an estimate: all sizes, taken from that photo with the nozzle as the ruler.
- [x] Shadows in creases and corners in the cockpit textures: a pass of its own in `bake.py` (`SHADE`), laid over colour and gloss in `ue_import.py`. Compared from the same places before and after: better.
- [ ] The hood above the panel is still a little light in direct sun.
- [x] Exhaust without afterburner: was a black hole (owner). Compared with photos of F-16s with an F100 engine (a Belgian one straight from behind, f-16.net "Engine details", picture aaj; one on a stand from the side): the flaps inside are evenly sand-coloured to orange-brown with darker seals in between, not black with pale spots. Repainted (`innermat`, `linermat` in `airframe.py`), and lit by a window of light in the opening that looks forward (`Nozzle daylight` in `VRJet`, command `nozzle`), so it gets darker inwards by itself. A dull red deep inside at high power (`Nozzle ember`). The nozzle moves: 35 % open at idle, 10 % at the run-up, 100 % with the afterburner.
- [x] Hot air behind the engine (`M_Heat`, command `heat`): a trembling blur of what lies behind it, after YouTube m06uWM_tABM at 0:17, where lamps dissolve into boiling blobs. How far a point moves depends on how far it is behind the hot air (1 - Z/D): the wing right behind it only trembles, trees and lamps in the distance boil. Without that the wing dissolved into streaks; bending the picture (refraction) looked like broken glass. Only from 15 m away, and hardly any at speed.
- [x] Tyre smoke at touchdown (owner sent the clips, 1 January 2027: YouTube 6ERJs_6f9Ss, F-16 at Nellis, and oCNuZDa6zJY, looked at picture by picture): first a dark little swirl at the tyre, then a bluish cloud of 1.5 to 2 m behind each wheel, gone after half a second. `Puff` in `VRJet`, material `M_Cloud`; a tyre smokes only as long as it turns slower than the jet rolls. The touchdown is filmed from the front with a long lens now, as the real ones are.
- [x] Fuel spray when the boom lets go (was skipped on 31 December 2026; the owner found clips: 12XR2oJ9wD0 at 3:20, F-16 letting go of a KC-135; pbB4doavf70 at 3:55, the same at dusk): torn white mist from the opening over the right side of the back, gone after .7 s. Known: seen from the right side and behind it has faint steps; the film does not show it from there.
- [x] Compartment of the boom operator: mirror above the window, beam and struts as dark shapes. Left out: instruments, one would not see them in the dark.
- [ ] **Vapour in hard turns** (owner, 1 January 2027: "the contrails are missing"; also wanted in the game). **Film: in cut 14. Game: approved and built in on 1 January 2027** (video "vapour live in the game, A without, B with"): the same cloud as a 3D texture drawn live. First version: "The ingame vapors look crap". Faults: evenly white like milk, smooth edges, and it lit up as if painted, because the check for sunshine knew the bare ground and not the trees on the ridges. Second version (video "vapour, A film, B live in the game, second try"): strengths and colours of the light fitted to 6,000 places of the cloud in 13 pictures of the approved film, shadow of wing, fuselage and of the cloud itself up to 3 m, edges torn by fine noise. Costs 2 of 92 pictures a second in 4K; flashing 1.4 to 2.7 % (film 1.9 to 2.9 %). About it: "This dark part of the vapor looks weird", a dark strip along the wing. The shadow of the wing was too hard and the fine noise ate the cloud away there. Third version: wide light reaches round the edge of the wing, and light scattered inside the cloud gets behind it. Lesson: look at the whole shot over time and at full size, not at single small pictures. Then, about film and game: "The vapor movement is in both too slow. Would be better to speed it up and be more detailed, still without flashing". So the cloud got three layers (`cloud.c`, `M_Vapour`): large shapes 3 m/s, lumps 7, fine streaks 18, each slow enough for its size that the eye can follow it. What flashes is the change of LARGE spots (40 cm; `calm.py` shows it now): the versions called flashing had 3.3 to 4.9 %, "somewhat better" 1.9 to 2.3, the slow one .5, the new one .7 to 1.1. Video "vapour faster, A 6 times, B 11 times" (B = `swift 1.8`) : **"Fast is fine"**, so A, for film and game. First try with sprites, **switched off**: "It looks gimmicky instead of realistic. From the rear it looks more like a white spot." Cause: it is made of flat discs that turn to the camera; along the cloud they pile up to a ball. What holds for a next try: it must be a real volume (drawn ray by ray, or a simulated cloud), judged from behind first. **Next try, started 1 January 2027** (owner: "I still want wingtip vortices, overwing vapor and lerx vortices. Is there a mathematical way to calculate them?"): `vehicles/f16c/vapour/calc.py` calculates air speed, temperature and condensed water round the jet, `look.py` renders it. At 7.5 g and 60 % humidity the cloud appears by itself over the strakes, over the wing and behind the tips. Done: clouds for 3 to 9 g (`calc.py`, sum in `air.c`), ageing of the trails, `film.py` draws the cloud in Blender with the camera and flight of a filmed scene, `join.py` lays it over the film. Verdicts: "With the vapors is better but it's too flashing"; the calm version "somewhat better but it still looks a bit artificial". Then a wide warm lamp near the sun gave the cloud a light and a dark side instead of the same grey everywhere, with streaks racing through it: "It's still too flashing in B. Have you considered looking into what other folks have used in simulations for this?" Looked up: simulators, games and film studios publish almost nothing about it; an open project that also calculates the vapour from the pressure (github.com/Romainlg29/aeronautic, pull request 8; read for the idea, no code taken) lets the **shape stand still** and only makes the density patchy, smeared along the flow by the shutter. Ours drifted over the wing at 21 m/s, so every place went bright and dark 8 to 16 times a second, where the eye is most sensitive; my check only compared neighbouring pictures and missed it. `calm.py` now measures the changes of 4 to 25 times a second, and agrees with all three verdicts: first version 9 to 11 %, calm one 5 to 6 %, B 11 to 12 %. New (`cloud.c`): shapes drift at 3 m/s, soft streaks along the air, only a trace of the racing air: 1.2 %, with the light of B (1.1 % in the finished pictures). Owner: "I think B works for now", so it goes into the film. For the film: `film.py` draws it in 4K for every outside shot of the valley, with the blur of the moving camera in the fly-pasts (drawn jet and filmed jet lie within 4 of 1,920 dots) and trails of 45 m; `join.py film` lays it into the HDR picture, with colours measured on pictures filmed in both (they agree within a few percent). Below 3 g it fades away; the camera under the belly sees none. Noise removal on the graphics card (`denoising_use_gpu`), or the pictures take four times as long. Real film: F-16 demo team at dusk (DVIDS 890360, public domain, 0:17 to 0:50; photo 4884465): a thin dense line begins beside the cockpit, bursts open behind the canopy into a spindle a metre thick over the wing root and ends before the fin; nothing in level flight. The timing works: dynamic pressure times angle of attack squared is .6 to 1.1 kPa in the valley and at most .33 in all other scenes. The first film has long trails from the wing tips (`trails` in `film/fx.py`). Code: `Vapour` in `VRJet`, off with `Humid = 0`; `humid 1` in a test script shows it. No trails behind the engines: at the tanker's 15,000 ft it is about -15 degrees, they need about -40.
- [ ] Spray and wind marks on the river, only for the game: in this film the jet stays 24 m above the water, too high for it; the first film did it at 5 m. A first try with the smoke's puffs looked like cotton balls and was taken out. Needs real film first and many fine drops.
- [x] No slow motion at take-off, boom and bridge (owner, 1 January 2027).
- [ ] Remarks of the owner about cut 13 and 14.

Sound: done, see task H.

Finishing
- [x] What YouTube wants (task I): bitrate, brightness data, no edit lists.
- [ ] The final recording in 4K, HDR10 and SDR, every shot looked at.
- [ ] Title and description: below under "Text for YouTube", given to the owner; the times for cut 13 and 14 stand there too.

Game
- [ ] **An accurate F-16 with a realistic flight model** (owner, 1 January 2027): where we stand, what loads would do, steps and six decisions for the owner in `docs/plan.md`, section 13. It would change the flight in this film too, so the film comes first or keeps the present flight model.
- [ ] The film as a programme in the menu (G; bigger than it looks: between the shots the scenes skip up to 44 s of flight, `pause` to `resume`, which a live game cannot. Either the jet's state is saved at every cut and put back, or every picture's positions are recorded and played back), live 5.1 (H11), refuelling for the player, a new packaged version, the smooth green hills.

## What the owner asked for (31 December 2026)
1. The F-16 takes off.
2. It flies to the tanker. (First wish: only the tail fin above the clouds, like a shark; dropped, see C.)
3. It refuels: hooking up, views from the F-16's cockpit with the fuel counter going up, from the boom operator and from outside. Both aircraft mostly clear of cloud.
4. It disconnects and rolls away.
5. It flies through the valley, also into the sun.
6. It lands at dusk.
- Some realistic radio between pilot and boom operator while the cockpit or boom operator view is on.
- The AI pilot does all the flying: programs that only move stick, pedals and throttle, no canned movements.
- Made with the Unreal game, in real time, 60 pictures a second, HDR, sound in 5.1 and stereo.
- **First the recording, then script and hook-up; show pictures before building the rest.** The owner sees working pictures too: only call something good after putting it beside a real photo. What cannot look real is left out. Live 5.1 in the game comes later (task H).

Still valid from before: no sounds of the pilot such as breathing or straining, only the radio. Look at real films and photos before building, and say what was used. No real unit badges; the tanker keeps "U.S. Air Force", star and flag. Ask before every download. Never overwrite approved films.

## The look (owner's wish, 31 December 2026: "more cinematic, how would Jerry Bruckheimer film it")
- Picture 2.39:1 like the first film: test size 1920x804, final 3840x1608.
- Low golden sun, mostly behind the aircraft (`sun 255 7`), haze (`haze .012`), warm lights and cool shadows (`grade 1`), a little glow of the sun (`shafts 1`), `expose .95`.
- Long lenses, the camera always moves, shots of 2 to 6 seconds, slow motion only for the contact and the letting go (`slow .4`).
- The view of the boom operator is over the shoulder, with the focus moving from the headset to the jet (`shoulder`, `pull`).
- **No fuel spray:** a real F-16 letting go was looked at picture by picture (film 12XR2oJ9wD0, 2:40) and is clean; no other real example was found, and the owner said to skip it then.
- The order of the shots with all numbers: take-off `game/test/make_scenes.py` (writes `takeoff.txt`, `river.txt` and `landing.txt`, because places on the airfield have to be worked out; `make_scenes.py sdr` writes them into `build/` in normal colours), refuelling `game/test/hookup.txt`. New commands: `stand` (a camera that stands in the field), `watch`.
- The sun sinks through the film: take-off `sun 214 7.5`, refuelling `255 7`, valley lower, valley `348 13` (along the river; the end straight into the sun with `2 9`), landing `262 3`, just behind the mountains. Below the horizon Unreal's sky is black at once.
- Lamps on the nose gear have a glare (`M_Glare`, `Glare` in `VRJet`) that grows with distance and lens, as on a real F-16 (looked at: film "Powerful F-16 Afterburner Takeoff", YouTube m06uWM_tABM, single-engined F-16C at March Air Reserve Base in the evening). Do not cross the line: neighbouring shots should show the jet flying the same way.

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

### C Shark fin (dropped)
Tried on 31 December 2026 and dropped by the owner the same day: "ugly, unrealistic". The closed layer looked like snow and the furrow of the fin like a ploughed trench. The code is in commit 0073f56. **Do not try again without being asked.** Clouds in this film are the loose ones of the game, at some distance; nothing flies close along a cloud. What stayed: sun, white balance, haze and exposure as numbers (`VRSky`), moving cameras (`glide`).

### D Hook-up (done)
**How it works now:** `AVRJet::Join` flies the visit (join, before contact, in, hold, back, away) with stick and throttle only; the same calculation is in `game/test/test_join.py`, where it was tuned in seconds. `AVRTanker::Operate` is the boom operator: lowers the boom, aims, misses a little, corrects, locks, lets go; also the 14 signal lights. Fuel rises by 2,400 lb a minute (ESTIMATE). Lights RDY, AR, DISC beside the HUD are a piece of the live sheet (`Live.cpp`, `M_Lamp`). Window of the boom operator: `vehicles/kc135r/blender/pod_window.py`.
Script commands: `behind <back> <below>`, `fuel <lb>`, `join -`, `enough -`, `boomer <fov>`, `focus <m> <f-stop>`, `shoulder <fov>`, `pull`, `orbit`, `watch`, `shake`, `slow`, `pause -` and `resume -` (cuts in time), `grade`, `shafts`; all explained in `VRMode.h`. The operator is `vehicles/kc135r/blender/boomer.py` (`--look` makes two quick pictures). Tests: `test_join.py`, `refuel.txt` with `read_refuel.py`, `hookup.txt` (the hook-up as a film, cut live).
**Measured:** nozzle within 2 cm of the receptacle, the jet within 40 cm of its place in rough air.
**Time line** with `behind 41 15.6`: moves in from 16 s, in its place at 67 s, locked at 71.3 s; rolls away 8.4 s after `enough`; the tanker starts its turn at 101 s.
**Good cameras** are in `hookup.txt`; the best is from below against the sun: `tanker -7 -37 -9.5  0 -25 -5.5 52`.
**Not good enough, so not used:** a close-up of the receptacle; it is only a flat dark patch on the spine.
**Traps:** the tanker moves before the jet, so compare positions of the same picture (3.3 m); cameras are set after both have moved (`AfterMove`). The tanker's straight leg lasts 100 s, a scene must fit into it.

**The task was:**
**AI pilot:** new task `Join`: from 1 km behind to the position before contact (50 ft behind and below), then forwards at about 1 ft a second into contact, hold for as long as asked. It works in the tanker's axes: position and speed error -> wanted acceleration -> bank, load and throttle, as the pilot of the valley does.
**Tanker:** boom comes down, follows the receptacle (`vehicles/kc135r/kc135/refuel.py` -> C++), telescopes, nozzle locks; 14 signal lights; disconnect when a limit is reached. Limits: 20 to 40 degrees down (F-16 at least 25), 10 degrees sideways, 6 to 18 ft out.
**F-16:** receptacle on the spine at (0, -.99, .73); lights RDY, AR, DISC beside the HUD; fuel rises about 2,500 lb a minute (to be checked with a source), counter in steps of 100 lb.
**Checks:** nozzle to receptacle less than 5 cm while hooked up; jet stays within half of the limits for 60 s; nothing touches except the nozzle; twice the same result; pictures from cockpit, boom and outside.

### E Boom operator, breakaway (mostly done with D)
Done with the second version: operator, round window (the angular edge came from Nanite, which is off for these three models). The mirror above the window came later. Still different from the real photos: no instruments, a bare wall.

**The task was:**
The view through the window of the boom pod (frame, a little of the controls; no person). Disconnect, drop back 50 ft, roll away to the right and down.

### F Light
Sun and sky as parameters of a scene: high day for the tanker, low sun in the valley, dusk with runway lights, landing light and position lights for the landing. HDR brightness of all lamps.

### G The film as a programme in the game
`VRFilm`: a table of scenes (start state, task for the AI pilot, light, clouds, tanker, cameras with times). It plays live from the menu ("Watch the film") and is recorded from the same table. Cuts jump in time and place; inside a shot everything is flown.

### H Sound and radio
**One step at a time** (owner, 31 December 2026: "start by just the F-16's engine"). Every step ends with a preview that holds only the sounds approved so far plus the new one; the next step starts after the owner has listened. Claude cannot listen, only measure (loudness per second, spectrum, timing), so the owner's ear decides.
| Step | What | Checked with | State |
|---|---|---|---|
| H1 Engine | idle, run-up, full power, afterburner, its lighting up, whistle from the front, roar from behind; inside and outside | cockpit: NATO RTO-EN-HFM-111; outside: recordings of real F-16s, see below | **approved by the owner** on 31 December 2026 ("sounds fine for now"); the afterburner since 1 January 2027 is `burner_thunder` ("Love the more thunder version most") |
| H2 Distance and movement | later and quieter from afar, Doppler effect, tearing sound of a fast pass, lower in slow motion | `test_mixer.py` | **approved** on 1 January 2027: "everything together is better". Slow motion only at the landing, there with the full depth (`"slow motion"` in `desk.json`) |
| H3 Air | wind over the canopy, rush at the cameras under the belly and on the wing, shaking in hard turns, whoosh of the bridge pylons | rises with speed and load as in `log.csv` | second version: the air in the cockpit is the noise measured in an F-16A (`test_cockpit.py`: within 1 dB from 100 Hz to 5 kHz), it grows with the dynamic pressure and in turns; vents; gear and air brakes rumble; rush at the cameras that fly along. **Stays**: as measured in the real jet. No whoosh of the pylons: no shot shows them from the cockpit |
| H4 Mechanics | wheels rolling, gear and doors, touching down, brakes | on the picture where it happens | **tyres, locks and brakes are left out** (owner, 31 December 2026: "the tyres don't sound good either"): they were drum beats. In a real landing (YouTube IWWw1YdoHPc, F-16, filmed from far away) no tyre can be measured, only the engine. What is left: the landing gear on its way, and the click of the throttle in the cockpit |
| H5 Tanker | its four engines, wind round the boom, clunk of contact and of letting go, inside of the operator's compartment | clunk within one picture of the lock | third version: no knocks at contact and letting go (owner: "some thoombs, which I don't get"), no beating hums; **approved** on 1 January 2027 (still no clunks: 19A; the rolling bass is back: 17B) |
| H6 Places | wind over the airfield, echo of the rock walls, river | stays under the engine | second version: wind over the airfield, water at the cameras beside the river, echoes calculated from our terrain (`echo.py`); **approved** on 1 January 2027, echoes at 2.5 (10B) |
| H7 Radio | 14 calls; 300 to 3,400 Hz, squelch, a little noise; while the cockpit or the operator is in the picture, and a little over the cut | `radio.py check`: Whisper understands every call in the finished mix; they stand 6 to 17 dB above the rest | **approved**, with hiss, click and burst as on a real radio (18B). Voices chosen by the owner on 31 December 2026: Pilot 3 (a woman, described in words) and Boom operator 2 (US_Stella), Ming 3.0 TTS (licence MIT; its authors ask to label the speech as synthetic) in the owner's ComfyUI. Not Higgs Audio v3: not for commercial use. `radio.py lines` makes four takes of every call and keeps the best. Start ComfyUI first and stop it afterwards, it holds 20 GB of graphics memory. The finished calls are in `game/export/sound/radio`, not in git: without them the mixer cannot make the group radio |
| H8 Music | none asked for; films of this kind have a score | | **none** (owner, 31 December 2026: would love to, but the licences are not worth the trouble) |
| H9 Mix | loudness from shot to shot, 5.1 with a place for every sound, stereo made from it | about -14 LUFS, peaks under -1 dB, both versions the same length as the film | done and tested |
| H10 File | AAC 48 kHz, stereo first, 5.1 second, no delay | see task I | done |
| H11 Live | the same sounds live in 5.1 in the game | | after the film |

**The engine, measured** (owner's remark: on the ground the engine sounds higher). True. Six recordings of real F-16s were fetched with yt-dlp only to be measured, never to be used: YouTube sQksl4Y04Vk (taxiing), k90makiplpU (start-up), m06uWM_tABM (take-off in the evening), tdczvix3EiE and z2MZi9dJ8vU (afterburner on the ground), VOeXKWRxaMc (cockpit). At idle one clear whistle at 1,830 to 1,880 Hz stands 20 dB above everything else, with weak tones 62 Hz beside it (one turn of the fan: 3,700 rpm) and at 640 and 1,180 Hz; when the throttle opens it climbs to about 5,000 Hz in two seconds. The afterburner is a broad roar from 125 to 4,000 Hz. `whine_out` in `make_sound.py`, `fan()` in `mixer.py` and `Fan` in `VRSound.cpp` follow this. Trap: the same tone shifted between left and right cancels out in mono.
**In flight** (owner, 31 December 2026): the whistle belongs to a jet that stands or taxis; coming fast it sounded like a bell. In flight it thunders: `thunder` in `make_sound.py`, weight at 63 to 125 Hz as in the recording of an F-16 that flies away. Crackle only outside; in the cockpit it sounded like static. **No high tones in the cockpit either** (owner, rough cut 7, 1:44 and the other cockpit shots): the loop `engine_in` had two tones of its own, 1,180 and 2,360 Hz; they are gone, with more body between 200 and 600 Hz instead, or a small loudspeaker plays nothing. `game/test/test_tones.py` searches every shot of a cut for ringing tones in flight: run it before sending a cut. (After rough cut 6 only outside shots had been measured, so the cockpit was missed.)

**A jet that passes** (owner, rough cut 7, 1:24: "sound seems to be missing"): sound needs time, so its loud side is heard only after it has gone, often after the cut, and the leveller pressed what was left flat, five times a second. Now engine and thunder swell with the distance in the picture (`passing` in `mix_shot`), only when the jet moves past the camera; loudness lies between the distance the sound comes from and the one in the picture; a third of the leveller works on whole shots. 1:24 swells from -23 to -15 dB, on a small loudspeaker (above 250 Hz) from -31 to -19.

**The other sounds** (31 December 2026): to hear one group: `mixer.py film "<result>" <scenes> --small --groups=engine,radio,air`, and `--picture=<preview>` takes the picture from one made before (15 seconds instead of 90). Levels against the engine, measured per shot: wind in the cockpit 5 to 8 dB below it (in the hard turn over the river as loud), tanker about as loud as the idling F-16 beside it, wheels 8 dB below, water and wind over the field only heard while the jet is far. Checked before every preview: `test_mixer.py`, `test_tones.py --groups=...` (no ringing tones in flight), `test_cockpit.py` (real spectrum, no breathing, no static). Reports of the US Air Force with the noise inside 126 aircraft exist (Gasaway, DTIC ADA023407), but the server refuses automatic reading; with them the compartment of the boom operator could be checked too.

**Thumps at the cuts** (owner, 1 January 2027: "they happen when shot changes in the new shot"): the leveller averaged over the cut, so the first fifth of a second of a shot was turned up by up to 10 dB; the cut in the sound lay up to 2.5 ms beside the one in the picture; and where a radio call followed soon, the shot began with full bass that then dropped. Now every shot is levelled by itself, cut to the sample, then put together (`join` in `mixer.py`: bass flows over in .24 s, never louder than the new shot). `test_joins.py <film>` measures the finished sound behind every cut; my earlier search looked at every shot by itself and before the leveller, so it found nothing. One was left at 0:33.5 in cut 11: a radio call was just fading out at the cut, so the rest was not turned down for the next call until .4 s later. Repaired, 45 cuts without a thump.

**Tyres stay out:** in four real recordings (also UI8qwPhODlM, touchdown at Gwangju) no tyre can be heard.

**The afterburner after real take-offs** (the owner's clips 5ta62kn0UqU and kbUAPJOhXsg; NpjSPuGOpe4 is filtered too thin to compare): octaves 63 to 8,000 Hz -8, 0, -6, -16, -16, -17, -23, -37 dB. Ours has 10 to 20 dB more above 500 Hz. `burner_real` in `make_sound.py` goes most of the way. The owner chose the next step, `burner_thunder`, with more tearing and rolling (`"burner"` in `desk.json`, or `--burner=`).

**No knocks** (owner, 31 December 2026, about the shots with the boom): four causes, all repaired in `mixer.py`. (1) Contact, letting go, gear locks, brakes and tyres were deep tones that die away, like a drum: left out (`LEFT_OUT`). (2) Slow motion lowered everything by the full factor, so rumble fell apart into single beats: now only by the speed to the power of .35 (`DEEP`). (3) The tanker had two hums that beat 3.5 times a second, and uneven bass: `even()`. (4) A real mistake, also in the film on YouTube: at 1:32, 1:38 and 1:43 the afterburner seemed to light at the start of a shot; the game had kept what happened while it was not filming and wrote it into the next picture (`Forget` in `VRSound`; the mixer now compares every ignition with the flight). `test_mixer.py` checks that.

**Air brakes** (owner, 31 December 2026: closed at the take-off, open during the landing): 43 degrees with the gear down, 60 once the nose wheel carries weight, as on the real F-16 (limit against scraping the runway: DCS and Falcon BMS forums, one quoting the manual, item 1.5.9.3; not checked in the manual itself). The AI pilot opens them on the approach and closes them for taxiing. It then dropped onto the runway at 4.4 m/s, so it now closes the throttle only over the last six metres: 2.5 m/s.
**The run-up:** real F-16 pilots run the engine to 80 or 90 % against the brakes, look at the instruments, let go and select full afterburner without delay (UOAF Codex; "Afterburner Takeoff in an F-16A", Daily Kos). `takeoff <seconds>` does that at 82 % of the thrust; above that the locked wheels slide. Braked wheels now stick to the ground at standstill (`jet.c`). 100 knots come 6.4 s after letting go instead of 9.4 s. The air brakes stay in at standstill (owner).

**The mixer** (`game/sound/mixer.py`, 31 December 2026; replaces `mix_film.py` and `join.py`): while it films, the game writes down where camera, jet and tanker are in every picture and where the camera looks (`scene.csv`, `NoteCamera` and `NoteAircraft` in `VRMode`). Every sound has a place on one of them; delay, Doppler effect, distance, dullness and direction follow from that for every camera alike, slow motion included. Everything is made in 5.1; stereo is folded from it. Cockpit and compartment of the operator are recognised by the place of the camera.
- **The desk** is `game/sound/desk.json`: a fader and a switch for each group (engine, movement, air, mechanics, tanker, places, radio, music), corrections for single shots, places of the radio calls (`cues`), loudness (-14 LUFS, peaks under -1.5 dB), `leveller` (how much quiet shots come up: 0 not at all, 1 all alike), `duck` (how much voices push the rest down).
- `mixer.py mix <scenes>` prints a table of all shots (from where, how far, how loud in every channel) and writes one file per group. `mixer.py film "<result.mp4>" <scenes>` makes the film with stereo as first and 5.1 as second sound track; `--small` for sending.
- `game/test/test_mixer.py` checks it against physics. Trap: Unreal does not promise the order in which jet and mode take their turn, so everything in `scene.csv` carries the number of its picture; the check is that the pilot's eye lies 4.55 m ahead of the centre of gravity in every picture.
- No sounds of the pilot.

### I Recording the whole film
**YouTube** (owner's wish, 31 December 2026; read in YouTube's help pages 1722171 and 7126552): MP4, `moov` at the front, **no edit lists**; AAC-LC, 48 kHz, "Stereo + 5.1", stereo 384 kbit/s and 5.1 512 kbit/s; one file with stereo as the first and 5.1 as the second track, as `film/surround.py` does (YouTube does not say which order it wants). HDR: HEVC 10 bit, BT.2020, PQ, tags for all three, mastering data ST 2086 and MaxCLL/MaxFALL; 4K60 HDR 66 to 85 Mbit/s, SDR 53 to 68. **Done on 31 December 2026:** the recorder aims at 80 Mbit/s for 4K HDR and 64 for SDR, smaller pictures in proportion (`Rate` in `VRRecorder.cpp`); `mixer.py film` measures MaxCLL and MaxFALL from the key pictures (`light`), writes them with the mastering data (P3 colours, 1,000 nits), leaves out edit lists and cuts off the 1,024 samples the AAC encoder puts in front (a click at 48,000 samples comes out at 48,000; before at 49,024). `--small` previews stay as they were. First measurement, refuelling in HDR: MaxCLL 972, MaxFALL 123 nits, typical picture 25 nits. **After uploading** YouTube first shows only normal colours; HDR follows hours, sometimes days later (reports of users; the help page only says that HDR is made). "Flight of the Viper" (ZeoEpdYUE8o) was put online by the owner on 31 December 2026, 15:46; four minutes later there were only SDR versions up to 4K60, as expected.
HDR10 in 4K with 60 pictures a second, and an SDR version. Look at every shot, measure brightness and loudness, repair, record again. New file names in `renders/`.

### J Docs
README, CLAUDE.md, `docs/plan.md` section 12; ask whether to push.


**Listening tests on earbuds** (owner, 1 January 2027: Bose QC Ultra Earbuds, "so just stereo"): `game/sound/listen.py` writes `renders/check game/for earbuds 1..6`: afterburner A and B (equally loud), wind in the cockpit, jet passing by, tanker, surroundings (each alone first, then with everything), and the whole film. Measured in cut 12: no sounds that cancel each other between the ears, at most 10 dB between them. The 5.1 version has not been judged by anybody yet.

Verdicts of the owner (1 January 2027, earbuds):
- 1 afterburner: **B, the deeper one** (`burner_real`, now the standard in `desk.json`). But "a bit more detail in the thunderous sound would help, it sounds a bit too much a long wooomp". Measured: between 160 and 5,000 Hz the loudness of real take-offs moves 20 to 40 % more than ours. So `burner_thunder`: tearing, cracks in bursts, slow rolling. Test 7 compared it with B: "Love the more thunder version most", so **`burner_thunder` is the standard now** (`desk.json`).
- 7, the whistle: "when the afterburner kicks in, I still hear the high pitch sound, should that still be audible?" No: in a clip with a single real F-16 (kbUAPJOhXsg, tail 038, from behind) the 1.85 kHz tone stands 17 dB out at idle and is gone after 4 s, at full power; the afterburner lights after 11 s. Ours went on, up to 23 dB. Now it sinks at 55 to 93 % power (`sunk` in `mixer.py`) and is half as loud before. Test 8 lets one hear it.
- **Sound by calculation**, asked by the owner ("isn't the audio something that could also benefit from a mathematical approach?"). Two parts were made:
  - Test 9, the cracks: **rejected and taken out** ("sound more like static to me, which we took out before"). Loud noise whose peaks run ahead and become shock waves (Burgers) rolled like the real take-offs, but had sharp ticks in the high sounds: 20 by the measure that `test_mixer.py` now checks, real recordings 5 to 6, the chosen thunder 8. The code is in git, commit 976750e.
  - Test 10, the echoes: `echo.py` works out from our terrain how late, how strong and from where every piece of ground throws the sound back (`"echo"` in `desk.json`, 0 = off). As calculated they lie some 20 dB below the jet; test 10 has them 8 dB louder (`--echo 10 2.5`). Verdict: "10 b is better", so they are **in the film** (`"echo": 2.5`).
  - Not done: the sound for every direction by formula.
- 2 wind in the cockpit: "hard to decide"; the two parts were no choice, the first was the wind alone. It stays: within 1 dB of the noise measured in a real F-16A (`test_cockpit.py`).
- 3 jet passing by: good together with everything else, stays.
- 4 tanker and 5 surroundings: good together with everything else, stay. So all groups but music are on in `desk.json` now.
- 8 whistle: "the now is better", stays.
- 6 whole film: "the sound I don't want is still there, noticed in cockpit circling and boom shot". Cause: the **radio calls**. They had hiss (19 dB below the voice), a click when the key is pressed and a burst of noise when it is let go, nearly as loud as the voice. Taken out (`radio()` in `radio.py`; `radio.py again` makes the chosen takes anew). Test 11 compares; test 12 is the whole film with all choices. But: "For 11, these are not the shots I was referring to." Meant were, most likely, shots 15 (round the cockpit, 0:39.6) and 16 (the boom, 0:41.8), where he had heard "thoombs" before: in steady flight the bass of the noise swells and drops by itself. Evening every layer did nothing, as the sum swells again; `hold()` in `mixer.py` takes the bass of all layers together and holds it still (moves by .7 dB instead of 1.7). Test 13 compares, 14 is the whole film. It was still there: "it's directly at the start of the shot". **The real cause of the thumps, heard since 31 December 2026:** behind the last picture of a shot the camera stood still for 17 ms in the calculation while the jet flew on, so it seemed to race past at 250 m/s, and the engine and the rush of air jumped up by 8 to 12 dB for one moment at every cut from a camera that flies along. `at()` in `Shot` (`mixer.py`) now lets the camera fly on. `test_joins.py` only listened to the bass and found nothing; now it hears bursts of all pitches too: in film 14 it found 7, first of all the two shots the owner had named, in film 16 none (at most 1.5 dB). Test 15 compares: "15B fixed it".
- **What the search for the thumps took out by mistake** (owner: "did stuff got removed in previous attempts that should be put back?"). Each put back into the repaired film as B. Verdicts: **17B, 18B, 19A** (so rolling bass and the hiss and click of the radio are back, no clunks). 20: "remove slow mo from the takeoff part, just normal speed. Keep the shot but normal speed. With the boom part keep normal video as the voice isnt slow down either. For landing part the deeper is fine": done in `make_scenes.py` (shot 8, 1.9 s instead of 3.4) and `hookup.txt` (shots 8 to 11 and the letting go retimed, contact 23.5 s into the scene), the deeper sound only at the landing (`"slow motion"` in `desk.json`). Shot 40 behind the bridge: "Shot 40 B", normal speed too, so only the landing is slow. The film gets 5.2 s shorter. Take-off, refuelling and valley have to be filmed again in 4K. 17 rolling bass in steady flight (`"steady bass": false` in `desk.json`), 18 hiss and click of the radio (`radio(x, static=True)`), 19 clunks of the boom at contact and letting go and of the gear locks (`LEFT_OUT` in `mixer.py`), 20 the deeper sound in slow motion (`DEEP` = 1 instead of .35). Not offered again, because they were real faults or rejected by themselves: tyres, whistle at full power, static, afterburner that lights at a cut, two hums of the tanker that beat against each other. `renders/check game/all shots with numbers.jpg`: an overview to point at shots.
- From now on the letter of every option stands on the picture ("A - ..."); where there is nothing to choose, it says so.

### Flash in the wheel shot (owner, 1 January 2027)
At 0:11.88 one picture showed a leg of the landing gear smeared across the frame, only with partial pictures. The collision surface of the runway misses strips about 11 cm wide; the ray that looks for the ground under a wheel fell through to the ground 10.6 cm below, and the leg sprang out for 1/480 s. My first repair looked only 3 to 4 cm beside it and was not tried in a new recording: cut 11 still had the flash. Now `Feel` in `VRJet` looks 20 cm to the side, as far as a real tyre touches the ground, and a recording of the take-off is clean. `test_flash.py <film>` finds single pictures in which something large jumps (30 of 960 fields; lamps and rapids that pass reach 20); `make_film.py` runs it.

### Prettier pictures (owner's question, 31 December 2026)
Compared on one picture of the valley in 4K, enlarged:
- **What we had:** ray tracing is on (Lumen with the hardware of the RTX card), quality "epic", but Unreal's own rule calculates a 4K picture at half the size and enlarges it.
- **`finest -`** in a script (now in all scenes of the film): every setting at "cinematic" and all dots calculated. Clearly sharper: serial number, panel lines, edges, single leaves. Hardly any extra time (valley 65 s), but 14 GB of graphics memory, so film one scene at a time.
- **Many partial pictures per picture**, as the Movie Render Queue does: true motion blur, the calmest edges, and the shock diamonds of the afterburner show. The thumbnail is made like this (33 partial pictures: `slow`, `record`, joined in `tools/thumbnail.py`). For the film the recorder does it since 31 December 2026 (owner: "do the recorder step as suggested, want to see both"): `parts 8` in a script, or `make_film.py --parts 8`. While the shutter is open (`shutter`) 8 steps of 1/480 s are added up in linear light (`Add`, `Join` in `VRRecorder.cpp`); Unreal's own blur only fills the gaps between them. Script, cuts, notes for the sound and the decisions of the AI pilot stay at 60 a second (`Pace`, `Whole` in `VRMode`, `Left`, `Decide` in `VRJet`), so it is the same flight: same number of pictures and times, the jet at most 2.5 m elsewhere. A script must not cut with `view` (it takes effect one step late and mixes two shots), but with `inside` or `outside`; `test_cuts.py` finds that. The Movie Render Queue itself plays sequences made in the editor, and our flight is flown live, so it cannot be used as it is.
- **Path tracer** (all light by rays): not usable here. It leaves out the trees (Nanite foliage), haze, clouds and the glow of the sun, shows coarse rocks, and is full of noise. Try again with a later Unreal.

### Text for YouTube (31 December 2026, for rough cut 8)
**Title:** Flight of the Viper | F-16 Refuels Mid-Air, Then Dives Into the Valley (4K HDR 60 fps) ("Flight of the Viper" is the name the owner gave the film on YouTube)

**Description** (plain text, ready to paste; the times fit rough cut 8, which is online. **For cut 13 and 14:** 0:00 Take-off, 0:32 Meeting the tanker, 0:52 Contact, 1:22 Into the valley, 1:47 Landing at dusk):
```
An F-16 takes off at sunset, meets a KC-135 tanker above the clouds, refuels in mid-air, dives into a river valley and lands at dusk.

0:00 Take-off
0:34 Meeting the tanker
0:54 Contact
1:27 Into the valley
1:53 Landing at dusk

HOW IT WAS MADE
This is a computer-generated short film, rendered in Unreal Engine 5.9. Both aircraft, the cockpit, the valley and the engine sound were built with code: no downloaded aircraft models, no photo textures on them and no sound recordings. The trees and the sky come with Unreal Engine.

A computer pilot flies the F-16 with stick and throttle, from the take-off to the refuelling and the landing. The flight model is based on NASA wind tunnel data.

The radio voices were made by a computer.

WATCH AND LISTEN
4K, 60 fps, HDR, with stereo and 5.1 sound. Headphones or good speakers recommended.

All flights, call signs and people in this film are fictional. It is not connected with or endorsed by the U.S. Air Force or any manufacturer.

#F16 #UnrealEngine5 #AerialRefueling
```
**Thumbnail:** the owner chose the valley (31 December 2026: "a bit more exciting", then "number 9"): hard turn over the river with the afterburner on, from below and behind, with "550 MPH" (547 mph and 84 feet up in that picture). `python game/game.py test game/test/thumbnail_valley.txt 3840x2160` takes it, `thumbnail.txt` two calmer ones during the refuelling, `tools/thumbnail.py` makes the files in `renders/check game/thumbnail, ....jpg` (1920 x 1080, with a word and without). Checked at the size of a list on a phone; the corner with the length of the video is left free.

"AI use" in YouTube Studio: the rule (help page 14328491, read on 31 December 2026) is only about content made or changed by generative AI. The pictures are computer graphics and do not fall under it; the radio voices come from a speech model, and the page does not say whether voices of invented people count. Advice to the owner: yes, because of the voices; it says that this does not limit audience or earnings.

## Script (task B)

The plan from the start, kept as it was. The film as it is cut differs: 12 shots for the take-off, 17 for the refuelling, 13 for the valley, 6 for the landing.

About 3 minutes 30. The light goes with the story: afternoon at take-off and at the tanker, low sun in the valley, dusk at the end. Call signs are made up: the F-16 is **Raven 11**, the tanker **Anvil 31**. Radio only in shots from the F-16's cockpit (C) or through the boom operator's window (B).

| No | s | From | What happens | AI pilot | Radio |
|---|---|---|---|---|---|
| 1 | 4 | beside the runway, low | the jet waits, the burner lights | brakes, full power | |
| 2 | 5 | C | over the step into the afterburner, the runway starts to run, speed in the HUD | take-off | |
| 3 | 5 | stands beside the runway, follows | it comes, the nose lifts, it roars past | | |
| 4 | 5 | fixed to the jet, main wheel | the wheel leaves the ground, folds, doors close | | |
| 5 | 5 | behind | climbs and turns towards the clouds | climb | |
| 6 | 5 | behind | it climbs between the clouds into the sun | climb | |
| 7 | 6 | long lens, from the side | the tanker alone, high over the land, clouds behind it | tanker on its leg | |
| 8 | 5 | in front of the F-16 | it comes closer | join | |
| 9 | 7 | C | the tanker ahead, small, seen through the HUD | join | R: "Anvil three one, Raven one one, visual. Nose cold, switches safe." A: "Raven one one, Anvil, good afternoon. Cleared pre-contact." |
| 10 | 6 | over the wing of the tanker | the F-16 slides in from below | join | |
| 11 | 6 | wide, from the side | the boom comes down, the F-16 slides in behind | to pre-contact | |
| 12 | 8 | B | the F-16 grows in the window | hold, then forwards | R: "Raven one one, pre-contact, ready." A: "Cleared contact." |
| 13 | 8 | C, looking up | belly of the tanker, signal lights, the boom passes the canopy; RDY is blue. Not quite in line at first: a small correction by both | forwards 1 ft a second, half a metre off, corrects | A: "Forward ten. Five. Three. Two. One." |
| 14 | 5 | on the spine of the F-16 | the nozzle slides into the receptacle | hold | |
| 15 | 5 | C, lights beside the HUD | a thump; RDY goes out, AR turns green | hold | A: "Contact." R: "Contact." |
| 16 | 8 | C, fuel gauge | the counter climbs: 3,100, 3,200 ... | hold | A: "You're taking fuel. How much today?" R: "Top-off, please." |
| 17 | 8 | B, close | pilot under the canopy, boom breathing in and out through its colours | hold | A: "Nice and steady." |
| 18 | 8 | wide, from below and the side | both aircraft in the sun over the clouds | hold | |
| 19 | 5 | C, fuel gauge | 6,800, 6,900 | hold | R: "Raven one one is full." A: "Copy, three point eight." |
| 20 | 6 | B | disconnect, the F-16 drops back | back | R: "Disconnect." A: "Disconnect. You're clear to the right. Fly safe." |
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

**Sources, only looked at and listened to:** "F-16 Pilot Communications During Aerial Refueling" (US Air National Guard film of 18 June 2018, F-16s of the 120th Fighter Squadron behind a KC-135; the real radio, and the view through the boom operator's window) and, for the operator and the pod, the DVIDS photos "KC-135 Refuels F-16 Falcons and F-15 Eagles" (117th Air Refueling Wing) and "Fairchild KC-135s support Holloman F-16s" (92nd Air Refueling Wing); also "F-16 Falcon Inflight Refueling, Cockpit Video" (F-16C of the 177th Fighter Wing over Afghanistan), both on YouTube; both show single-engined F-16s. What they show: the talk is short and friendly, the boom operator asks how much, gives "cleared contact", both say "contact" and "disconnect", and at the end the boom operator says how much was given. The window is framed by dark, riveted metal; the fairing of the boom hangs in at the top. On the F-16 the door of the receptacle is open: a small dark slot on the spine, with white guide lines on spine and wings. The order of positions and the lights RDY, AR and DISC: wiki of the Falcon simulator group UOAF. "From The Cockpit: Viper On The Boom" (SOFREP, 2015): the pilot follows the signal lights from the position before contact, and the first try is often not quite in line, so both correct a little.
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
- 09:36: C tried. 09:45: dropped by the owner, it did not look real.
- 10:05: D done. On the way a mistake of my own was found by comparing the valley flight with the packaged game: a comment in the middle of a line had switched off the loss of weight. Always run `valley.txt` and compare after a change in `VRJet.cpp`; the difference must be 0.
- 10:30: refuelling filmed again in the new look, 53 s, 16 shots. Trap: Unreal leaves out the tanker if only the boom is in the picture; `SetBoundsScale` in `VRTanker` prevents it.
- 11:00: take-off filmed in the new look, 12 shots.
- 11:10, two corrections by the owner: (1) the glare of the nose lamp was a white ball that hid the nose gear; now a small sharp point. Always enlarge such a detail and put it beside the real film before sending. (2) The glass of the HUD wobbled while its symbols stood still, because the head was shaken by moving it (7 dots a picture). Now shaking turns the view, so both move together (1.2 and 1.4 dots); measured with the take-off seen by the pilot.
- The AI pilot closed the throttle in the air if `land -` came in the same moment as the start; fixed in `Runway`.
- 11:35, rough cut 2 after the owner's remarks: the shot between the clouds is out; no more wobbling (the AI pilot corrected too late at high speed: now `RollTo` and `Climb` in `VRJet`, numbers searched in `game/test/test_calm.py`; the same fault was in the roll away from the tanker, and the nose dropped too fast after landing). `test_calm.py <scene>` finds wobbling in a filmed scene: run it on every scene before sending.
- Speed in the valley: 24 m over the water instead of 60, wide lenses, cameras low, short shots, and the longest exposure (`shutter 1`; before, the smear was cut off at 3 % of the width). At 265 m/s and more the AI pilot hits the ground in the bends.
- 11:45, rough cut 3: the cockpit looked like a computer game (owner). Compared with the Blender film: two helper lamps without shadows lit it flat, the lens was too wide (80 degrees), the black paint shone in the sun. In films now `cabin 0` (only real light; .3 for the fuel gauge), 56 to 60 degrees, paint with a specular of .2, HUD symbols 6 instead of 9. **Then still open, done in rough cut 7:** the baked textures held no shadows in creases and corners (the red channel of `*_orm.png` is empty), so buttons sit flat on the panel, as soon as light falls on it; bake it in `game/models/bake.py` (panel, sides, cockpit). The hood above the panel is still a little too light in direct sun.
- Neighbouring shots showed the jet driving to different sides; the view from the cockpit now stands between them. `game/test/film.py takeoff` uses the recorder too: 105 s instead of 6 minutes.
- 14:20, rough cut 7: picture and sound of the owner's remarks about rough cut 4 to 6. Lesson about the exhaust: the light was not the fault but the colour; a look at two real photos settled in minutes what three rounds of turning up lamps had not.
- 14:55, rough cut 8: the owner's remarks about rough cut 7 (sound at 1:24, high tones in the cockpit, air brakes in the landing).
- 15:00, rough cut 8 in 4K (3840 x 1608): all four scenes take 4 to 5 minutes, two at a time (66 to 114 s each, 11 GB of graphics memory), 1.3 GB with sound at 79 Mbit/s; MaxCLL 1,000, MaxFALL 148 nits. Every check for YouTube passes. From now on the size stands in the file name.
- 16:20, the same cut with 8 partial pictures in 4K HDR: 21 minutes of filming (take-off 326 s, refuelling 426, valley 249, landing 273), all checks passed. Seen enlarged: the shock diamonds in the flame (before, Unreal's blur took the flame along with the landscape behind it), no more frayed background along wing and tail; shots that stand still look the same.
- 17:20, sounds: engine approved, no music, first film parked. The other five groups rebuilt and measured, six previews.
- 17:00, `rough cut 9, all sounds, 4K HDR10`: the pictures of rough cut 8 with partial pictures, all sounds on, every call of the radio at least 12 dB above the rest. A test game hung from 15:51 on (stopped from outside, Windows could not clear it away) and kept the game's files open until the owner restarted the computer; `game.py` now ties every game to its script (`tied`), so this cannot happen again.
- 17:10, after the restart: all sounds are in the game, and its cockpit has the same levels of wind, vents and shaking as the film (`Hear` in `VRSound.cpp`, compared shot by shot with `mixer.py`). In the game they are heard already; in the film they wait for the owner. Not in the game yet: tanker, water, wind over the field, passing jets.
- 17:30, the owner's remarks about the sounds: knocks around the boom, tyres. Lesson: a tyre and a latch were built without a real recording beside them. The game itself still plays the old knocks for touching down and gear locks.
- 1 January 2027, 10:15: rough cut 11 with smoke and fuel spray being filmed.
- 10:50: cut 11 still had the flash and one thump; both causes found and repaired, take-off recorded again for cut 12. New task: accurate F-16 and flight model, `docs/plan.md`, section 13.
- 11:00: rough cut 12 (take-off recorded again): no flash, no thump at 45 cuts, no tones in flight, no wobbling; the valley flight is the same as before today's changes to 0.0000 m. A second small version with the deeper afterburner for the owner to choose.
- 11:40: vapour in hard turns built, compared with real film, judged by the owner and switched off again; the flight is unchanged (valley 0.0000 m, runway, refuelling passed). `test_flash.py` now ignores pictures that turn as a whole.
- 15:05: take-off, refuelling and bridge at normal speed, being recorded in 4K for cut 13. Vapour: why it flashed is found and measured (`calm.py`), calm version being rendered. Flight sticks, throttles and pedals for the game (owner): code and test with pretend devices, see plan section 11.2.
- 15:17: rough cut 13: take-off, refuelling and valley recorded again, 132.1 s, no flash, 46 cuts without a thump, no tones, no wobbling. Flight sticks, throttles and pedals work with pretend devices (27 checks); the owner will try real ones. Standalone game rebuilt with them.
- 15:40: vapour approved "for now". Trap: a clean-up at the end of one render deleted the temporary files of another; with several at once, clean up only when all are done. Release on GitHub, built on the owner's PC, is on the to-do list (CLAUDE.md, open points of the game).
- 16:25: rough cut 14, the vapour in all outside shots of the valley (916 pictures). The first try was garbled from the valley on and was taken off the download page at once: the scenes came from two encoders and were read as one list. Now `mixer.py` reads every scene by itself, and the new `test_same.py` compares the finished film with the recordings. Lesson: a check that only warns is not enough, the file must not be released.
- 16:50: the owner saw a green light on the jet in the last shot of cut 14: the HUD symbols, which are drawn at infinity. From far behind one stroke filled the whole glass, and at 2:11 it shone through the tail. Now only eyes near the glass see them. It was in no other shot; landing recorded again for cut 15. Vapour live in the game built and sent to the owner.
- 17:08: cut 15 showed the HUD repaired; the owner still saw light from the cockpit at 2:05: the DED, whose writing runs together to a bright bar from a distance. Seen from outside the displays are now much dimmer (`M_Live`). Landing recorded again for cut 16.
- 17:50: owner: "Fast is fine, landing looks fine as well". The valley's vapour is being drawn again in 4K on a finer grid (3.4 cm instead of 5); the standalone game is rebuilt with the vapour and tried.
