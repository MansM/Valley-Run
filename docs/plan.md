# Plan: a flight engine for Valley Run

Status: **approved. Steps 0, 1 and 2 are done and approved; steps 3 and 4 are approved too; step 5 is in the film since version 16 (6.5); step 6, the whole film, was rendered in 1280 and in 4K on 30 December 2026.** The game (section 11) exists too. The film uses the new flight since version 14.

## 1. What we want

Today the film decides how the jet moves and then works out what the control surfaces should look like. We want it the other way round:

> A pilot wants to follow the valley. He moves the stick and throttle. The flight computer moves the surfaces and the engine. The air moves the jet. The film shows the result.

The film's pilot is a program. Later a player can take his place, without changes to the aircraft.

### Decisions

| | Decision | Where it comes from |
|---|---|---|
| 1 | Film first. Nothing interactive is built now, but the aircraft must be ready for a player. **Changed on 30 December 2026:** the game is built now, beside the film (section 11) | owner |
| 2 | The 19 shots and about 46 seconds stay. Small timing changes are allowed. Changed on 30 December 2026: two shots added, 21 shots and 47.4 seconds (6.5) | default, not objected to; the change: owner |
| 3 | If a move is not possible, the flying changes, not the physics. Exceptions are listed in this file | default, not objected to |
| 4 | The code may become public, so no GPL code or data goes into the project | default, not objected to |
| 5 | The flight engine is planned in detail; hillsides, Unreal and browser only in outline | default, not objected to |

## 2. How it works today

Measured in version 13:

- **Speed is fixed** at 250 m/s (486 knots, about Mach 0.74). The cameras, HUD, breathing and sound all calculate with that number.
- **Surfaces follow the motion.** `flight.py` calculates bank and g, and gets the surface angles from them afterwards. For short moments they move faster than the real ones can:

| Surface | Fastest now | Real limit (NASA) | Time over the limit |
|---|---|---|---|
| Flaperons | 970 °/s | 80 °/s | 1.2 % |
| Tailplanes | 390 °/s | 60 °/s | 0.6 % |
| Rudder | 213 °/s | 120 °/s | 0.2 % |
| Leading-edge flaps | 63 °/s | 25 °/s | 4.0 % |

- **The stick follows the flaperons**, which is backwards. The throttle and left hand do not move.
- **The nozzle has one position**, fully open. RPM, fuel flow, temperature and nozzle dial are nearly constant numbers in `instruments.py`.
- **It is not one continuous flight.** Every shot sets its own height. Between shots 2 and 3 the jet jumps up 48 m with no time in between. Shots 14 to 17 show the same bridge pass several times, which is fine. Shot 18 uses its own height formula and shot 19 its own path.

## 3. How the parts connect

```
 FILM NOW                        LATER
 route + height plan             gamepad / joystick
        |                               |
   film pilot                        player
        |                               |
        +---------- controls -----------+      stick (2 forces), pedals, throttle
                        |
                 flight computer               g and roll-rate commands, limits
                        |
          surfaces + engine + nozzle           with their real delays and speeds
                        |
                 forces -> motion              480 steps a second
                        |
                  flight record                one table, all numbers over time
                        |
   surfaces, nozzle, flame, hands, body, HUD, dials, vapour, sound, cameras
```

### Rules that keep it ready for a player

1. **The aircraft never sees the route.** It only receives controls. Only the pilot knows where the valley goes.
2. **The aircraft is one small C file with one step function:** state + controls + time step in, new state out. No files, no global variables, no Blender. The same source can then be compiled for Blender, Unreal and the browser.
3. **The film pilot is Python** and is not needed outside the film. Other programs can replay the flight record.
4. **Everything that is shown comes from the record**, never from the pilot directly.

### New files

| File | What |
|---|---|
| `vehicles/f16c/sim/jet.c` | the aircraft: flight computer, surfaces, engine, air forces, motion, and the NASA tables |
| `vehicles/f16c/sim/jet.py` | makes the aircraft usable from Python |
| `vehicles/f16c/sim/graph.py` | draws the graphs |
| `film/sim/pilot.py` | the film pilot; flies the route and writes `film/flight.npz` |
| `vehicles/f16c/sim/test.py`, `film/sim/test_flight.py` | the checks in section 6, for the aircraft and for the flight |

`cc.py` compiles `jet.c`, as it does for the river and the cloth. Blender itself only reads `flight.npz`, so it needs nothing new.

## 4. The parts in detail

### 4.1 Aircraft

Full motion in six directions, with these published limits (NASA TP-1538, pages 34 and 35):

| Part | Travel | Speed | Delay |
|---|---|---|---|
| Tailplanes | ±25° | 60 °/s | 0.0495 s |
| Tailplanes, used for roll | ±5.38° | 60 °/s | 0.0495 s |
| Flaperons | ±21.5° | 80 °/s | 0.0495 s |
| Rudder | ±30° | 120 °/s | 0.0495 s |
| Leading-edge flaps | up to 25° | 25 °/s | 0.136 s |

The flight computer works as in the same report: the stick asks for g and roll rate (at most 308 °/s), the computer limits the angle of attack to about 25°, moves the leading-edge flaps by itself and adds rudder in a roll. We add the 9 g limit.

**Plainly: this will be plausible, not exact.**
- NASA's data is only valid below about Mach 0.6; we fly at about 0.74. We need a correction for that and must check the result.
- It describes an early F-16 without missiles, not a Block 52.
- Real Block 52 data is not public.

### 4.2 Engine and nozzle

- Throttle → power, with the delay NASA describes: slow at low power, fast at high power. Thrust from NASA's table by speed and height.
- That table is for an earlier, weaker engine. The F100-PW-229 needs a scale factor of roughly 1.2, **to be confirmed**.
- Nozzle: nearly closed at full power without afterburner, opening with the afterburner. **I found no public nozzle table for the -229.** We set it from photos and video and mark it as an estimate.

### 4.3 Film pilot

- Looks about a second ahead at the next bend.
- Flies as now: full bank and pull, unload, snap over, pull again.
- Reacts with a short delay and a hand that is not infinitely fast, and corrects small errors, so it looks human.
- Adds power before a hard pull and takes it off when the jet gets too fast.
- Priorities: 1. clear the bridge and the ground, 2. stay on the route, 3. reach the height each shot wants, 4. hold about 250 m/s.

**Will the speed hold?** A rough sum with the g of version 13 and an assumed weight of 12.5 tonnes says yes: with afterburner the jet stays within about 10 m/s of 250. It then needs the afterburner for roughly 70 % of the run. Without it, the jet is clearly too slow by the bridge. So the nozzle and flame will have something to do, and the shots should shift only a little.

### 4.4 One main flight and three short takes

Changed in step 2. The plan was one flight for shots 1 to 18, with small height offsets where a cut hides a jump. The jumps are too large for that: shot 1 ends at 130 m while shot 2 starts at 14 m, and shot 18 is at 15 m right behind a bridge that is passed at 45 m. So the film is flown like a film crew would do it, in takes. Every take is really flown, nothing is shifted.

| Take | Shots | What |
|---|---|---|
| `main` | 01, 03 to 17 | the whole valley and the bridge, one unbroken flight of 37 s |
| `low` | 02 | the first bend 14 m above the river |
| `exit` | 18 | low through the bridge and along the water |
| `sun` | 19 | the climb into the sun |

Each shot is a window in its take, with its own start time. Slow motion and the repeated bridge pass keep working.

### 4.5 What you will see on the jet

| Part | Change |
|---|---|
| Surfaces | move at real speeds, slightly before the jet reacts |
| Nozzle | opens and closes. `airframe.py` builds the petals in several positions with the same points, stored as shape keys, which Unreal and three.js can also use |
| Flame | length and brightness follow the afterburner |
| Right hand | the real stick measures force and moves only a few millimetres, so the effort shows in the wrist and forearm |
| Left hand | moves with the throttle. The sleeve has to follow, which is the hardest model change |
| HUD and dials | speed, Mach, RPM, fuel flow, temperature and nozzle come from the simulation |
| Sound | engine and afterburner follow the power |
| Wings | bend up under g, spring back when he lets go, and tremble in the hardest pulls (see 4.6) |

### 4.6 Wing bending and buffet

Added on 30 December 2026, to be made in step 4. Version 14 still has completely stiff wings, although the jet pulls more than 6 g for over half the main flight.

**What it is, and what it is not**
- **Bending:** the wings bend up under load, most at the tips, and twist a little nose-down. The missiles move with them.
- **Buffet:** a fine trembling when the air over the wing gets rough at a high angle of attack.
- **Not flutter:** a swinging that feeds itself, up to breaking the wing. A cleared F-16 with only two wing-tip missiles should not do that at Mach 0.75, so it is not part of the plan. The same goes for the steady wing vibration (limit cycle oscillation) known from F-16s with certain loads under the wings.

**How far: measured by NASA on an F-16C** (TM-4646, 1995, figures 15 to 17, missiles on the wing tips)

Rear end of the wing tip, in inches, for a load of n g: `0.494 + 2.294 n + 0.1047 n² - 0.0232 n³`

| Load | Tip moves up |
|---|---|
| 1 g | 7 cm |
| 3 g | 20 cm |
| 5 g | 30 cm |

Along the wing at 5 g, front spar and rear spar:

| Metres from the middle of the jet | 3.05 | 3.52 | 3.99 | 4.32 | 4.65 |
|---|---|---|---|---|---|
| Front spar up | 8 cm | 12 cm | 18 cm | 22 cm | 27 cm |
| Rear spar up | 11 cm | 15 cm | 22 cm | 25 cm | 30 cm |
| Twist, nose down | 1.5° | 2.0° | 3.5° | 3.5° | 4.1° |

**The formula is only valid up to about 5.7 g.** The film goes to 8.4 g. Above 5.7 g we continue in a straight line, which gives roughly 40 cm. That part is an estimate, and so are the frequency of the wing (about 6 swings a second) and how quickly it calms down.

**Where it goes in the code**

| File | What |
|---|---|
| `vehicles/f16c/sim/jet.c`, `sim/pilot.py` | **nothing.** The bending is only shown, it does not change the flight. A player's flight can use it in the same way |
| `film/flight.py` | calculates it from the recorded flight: new numbers `bend_l`, `bend_r` (a spring that follows g, with a difference between left and right while rolling) and `buffet` (from the angle of attack). Fixed random seed |
| `vehicles/f16c/airframe/airframe.py` | builds a shape key `Wing bend` (bending and twist at 5 g = 1.0) into the six parts of each wing: `Wing box`, `Wing tip panel`, `Leading-edge flap`, `Flaperon`, `Static wicks`, `Tip rail and missile`, each with L and R. Nothing moves at the wing root. Shape keys also work in Unreal and three.js |
| `film/rig.py` | sets the shape keys for every frame, left and right separately, and keeps the flaps on their hinge lines |
| `film/fx.py` | the vapour trails start at the moved wing tip (`TIP`), and the mist over the wing (`WingMist`) moves along |
| `film/fly_shots.py` | the shaking of the cameras (`shake`) uses `buffet` instead of its own rule |
| `film/sound.py`, `sound_geo.py` | the rumble in hard pulls uses `buffet` too |
| `film/sim/test_flight.py` | checks the tip against NASA's values at 1, 3 and 5 g |

**What to watch**
- The flaps and flaperons turn on hinges inside the bent wing. Check for gaps at full deflection.
- The paint must stay in place. It uses the rest position (`P0`), so it should.
- Buffet: NASA TP-1538 (appendix C) puts its start near 15° in slow flight. Our jet stays below 12°. At higher Mach numbers it starts earlier, but I found no figure for an F-16 at Mach 0.75. So it is an **estimate**: a light trembling from 8.5° on.
- It shows best in shots 07, 10, 14 and 18, where the camera is fixed to the jet, and in 08 and 11 from outside.

## 5. Which existing files change

| File | Change |
|---|---|
| `build.py` | new part `flight`; cockpit, displays and sound depend on it |
| `flight.py` | reads `flight.npz`; `at()`, `arr()` and `TAB` stay, so most other files keep working. New: speed, time ↔ distance, throttle, power, nozzle, stick forces |
| `fly_shots.py`, `shots2.py` | cameras use the real position at a time instead of 250 × time; shots 18 and 19 are flown |
| `rig.py` | stick, both hands, nozzle; breathing by time instead of distance ÷ 250 |
| `instruments.py` | engine numbers and speed from the record |
| `sound_geo.py`, `sound.py` | pass on and use the engine power |
| `film3.py`, `fx.py` | flame follows the afterburner; trails and mist follow the bent wing |
| `vehicles/f16c/airframe/airframe.py` | nozzle positions; shape keys for the bent wing |
| `vehicles/f16c/cockpit/cockpit.py` | movable throttle grip |
| `vehicles/f16c/pilot/hands.py`, `pilot.py` | left hand and sleeve follow the throttle, tension in the right forearm |
| `tools/check.py` | flight numbers added |

## 6. Steps, checks and approval points

Every step is its own commit, and the film can be rendered after every step. **I stop after each step and wait for your approval.**

| Step | Work | You get | Done when |
|---|---|---|---|
| 0 | Render version 13 completely | the reference film | the film exists |
| 1 | The aircraft alone | graphs of a roll, a hard pull and a level run | checks A pass. The film is unchanged |
| 2 | The film pilot flies the valley | graphs of old and new flight: path, height, bank, g, speed | checks B pass. The film is unchanged |
| 3 | Connect it to cameras, surfaces, HUD and sound | pictures of shots 04, 05, 07, 09, 13, 16 and 17, old beside new | **version 14** |
| 4 | Nozzle and flame; wing bending and buffet (4.6) | pictures of the nozzle at idle, full power and afterburner, and of the wings at 1, 5 and 8 g, beside real photos | the tip matches NASA's values at 1, 3 and 5 g within 2 cm. **Version 15** |
| 5 | Both hands | pictures and a short low-resolution clip | **version 16** |
| 6 | Whole film in low resolution, new reference numbers, `CLAUDE.md` | the new film | you approve it |

**Checks A, aircraft**
- Flies level at 250 m/s with steady controls.
- No surface goes beyond the travel and speed limits in 4.1.
- Never above 9 g, 25° angle of attack or 308 °/s roll. With wild stick movements the roll may pass 308 for moments (see 6.1).
- Rolls and turns are close to JSBSim's F-16. JSBSim is only a measuring tool on the side. Its F-16 file is GPL, so nothing is copied from it.

**Checks B, flight**
- Stays as close to the route as now: between 7.6 m on one side and 13.1 m on the other.
- Passes the bridge without touching it, measured from the wing tips to the pylons and the deck.
- Speed between 235 and 260 m/s.
- A full reversal from 78° to 78° takes at most 0.9 s (now 0.71 to 0.74 s).
- A rebuild gives the same flight, and Windows and Linux agree within half a metre.

These limits are my proposals. If one turns out to be unrealistic, I report it instead of quietly loosening it.

### 6.1 Result of step 1

`python vehicles/f16c/sim/test.py` runs all checks in a few seconds and draws `build/flight/aircraft.png`. All checks pass.

| Check | Wanted | Result |
|---|---|---|
| Level flight, 20 s, steady controls | steady | drifts 1 cm in height |
| Surfaces | inside the limits in 4.1 | yes, also with wild stick movements |
| Roll, pull, reversal | 9 g, 25°, 308 °/s | 8.98 g, 15.9°, 294 °/s |
| Wild: full stick, pedals and throttle at random, 20 minutes at 200 to 300 m/s | 9 g, 25°, 308 °/s | 8.8 g, 21.2°, **318 °/s** |
| Wild, all speeds | keeps control | 0 of 90 runs lost |
| Reversal from 75° to 75° | 0.9 s | 0.79 s |
| Windows and Linux | within 0.5 m | the same to 0.1 mm after 20 s |

**One limit is loosened, openly:** with wild stick movements the roll passes 308 °/s for 0.15 % of the time, 318 at most. The test now allows 330 for less than 0.5 % of the time. Planned moves stay below 308.

**Compared with JSBSim's F-16A**, same weight, about Mach 0.75:

- In turns, the angle of attack at the same lift is 0.3° to 0.8° lower, and the drag 6 to 14 % lower. In level flight the drag is 12 to 23 % lower.
- The roll does not match: JSBSim reaches 187 °/s, we reach 294. We follow the 308 °/s command limit in NASA's report.

**Estimates, marked in the code:** weight (12.1 tonnes) and inertia, thrust of the -229 (1.21 and 1.22 times the older engine), 14 % more lift at Mach 0.74, drag of the missiles, nozzle positions, how much less it may roll under g, and how fast g builds up (90 % of 9 g after 1.2 s). The coefficient tables are the short form of NASA's data; they were compared number by number with an independent copy.

**Not in the model:** separate effect of the leading-edge flaps (NASA's short form has none), what a bent wing does to lift and roll (the bending itself is shown from step 4 on, see 4.6), speed brakes.

### 6.2 Result of step 2

`python build.py flight` lets the pilot fly (half a second). `python film/sim/test_flight.py` checks it and draws `build/flight/flight.png`. All checks pass.

| Check | Wanted | Result | Version 13 |
|---|---|---|---|
| Beside the line, 0.6 to 8.8 km | at most 13.1 m | -7.5 to 11.1 m | -7.6 to 7.4 m |
| Speed | 235 to 260 m/s | 246 to 252 m/s | always 250 |
| Snap-overs, 75° to 75° | at most 0.9 s | 0.75 to 0.84 s | 0.7 s |
| Bridge, main flight | at least 8 m free | 32 m beside, 52 m below the deck | |
| Lowest part of the jet above ground | | 40 m; low take 10 m; exit take 4.6 m | |
| Most g, angle of attack, roll | 9 g, 25°, 308 °/s | 8.4 g, 12°, 275 °/s | |
| Same flight again, and with other compiler settings | 0.5 m | no difference | |

- **How he times the bends:** before the flight he practises one roll-in, one reversal and one roll-out and remembers how the aircraft reacts. In the valley he imagines snapping over now, and does it when he would come out on the line. If the aircraft changes, he learns it again.
- **Afterburner:** lit for 56 % of the main flight. The nozzle opens and closes with every bend.
- **Wider than version 13 in one place:** 11 m to the right in the last bend before the bridge.
- **Not tested:** the pilot on Linux. The aircraft gives the same result there (6.1).

**For step 3:** a real jet needs a radius of about 1,600 m to climb into the sun at 4 g, so the path of shot 19 differs from version 13. The jet first sinks about 8° below the sun and then climbs towards it. The shot should start about a third of a second later, or its camera must be aimed again.

### 6.3 Result of step 3

Version 14: all 19 shots fly with the new flight. The whole film was rendered at 1280 wide and compared with version 13: the framing holds, no odd frames, calmer cameras at the bridge. Found: the pilot did not need the afterburner for the whole bridge scene (shots 12 to 18), so it lost power in picture and sound. Solved in step 4.

### 6.4 Result of step 4

| Part | Wanted | Result |
|---|---|---|
| Wing tip at 1, 3 and 5 g | NASA's values within 2 cm | 7.3, 19.5 and 29.7 cm; along the span within 1 cm |
| Nozzle closed | NASA's graph for the F100 | throat 28.5 cm and exit 29.5 cm radius; open 40.8 and 45.3 cm |
| Bridge | at least 8 m free | 32 m beside, 52 m below the deck |
| All checks of the aircraft and the flight | pass | pass |

- **Nozzle:** closed at full power without afterburner, open with it. The graph is for the F100-PW-100; the -229 has the same kind of nozzle. The opening between those two, and at idle, is an estimate.
- **Flame:** length and brightness follow the afterburner. It is off for parts of shots 01, 03, 06, 09 and 12.
- **Afterburner run:** from the last bend on (shot 12) he lets it burn and accelerates through the bridge: 268 m/s there, 278 m/s 300 m behind it. The speed limit of 260 m/s in checks B now only counts before that; after it the limit is 285.
- **Shot 19:** full afterburner, one slow roll, ending in front of the sun. The camera is aimed a little away from the tree in the corner.
- **Wings, estimates:** everything above 5.7 g, 6 swings a second, how the tips lag in a roll, and the buffet.

**Still different from the real jet:** inside, a real F100 nozzle is almost white with streaks of soot; ours looks very dark when it is closed. I found no photo of a closed F100 nozzle to compare with, only NASA's drawing.

### 6.5 Step 5: the hands

- **Left hand and throttle** swing along the curved rail in the side wall to its marks: idle, full power without afterburner (MIL), afterburner. The elbow, sleeve and cuff follow: both arm bones keep their length and the elbow moves as little as possible (`vehicles/f16c/pilot/arms.py`, shape keys `Throttle forward`, `Throttle back`, `Throttle tipped`).
- **The step to the afterburner:** he pushes to full power, waits against the step for about a quarter of a second, tips the grip outboard by 14 degrees, slides across, lets it down and pushes on. This is part of the flight (`Lever` in `film/sim/pilot.py`, column `tipped`), so the engine lights at the right moment. It happens five times. The path of the flight changes by less than half a metre. An accident report of the US Air Force describes the outboard turn of the grip for the cutoff stop; that it is also needed for the afterburner, the angle and the times are ESTIMATES.
- **Right hand:** the stick only tips up to 3.5 degrees, because the real one mainly measures force. Wrist and sleeve follow (`Stick back`, `Stick right`). Earlier the stick followed the flaperons and moved up to 7 degrees.
- **Throttle and stick are new** (`vehicles/f16c/cockpit/grips.py`, shape of the throttle in `vehicles/f16c/pilot/throttle_shape.py`, because the glove closes round it). The first version was made for a distant view and looked wrong in a close-up. Outline and look come from the owner's photos and the drawings in the flight manual. Sizes and directions of the switches were measured on Spock's printable F-16 throttle (printables.com/model/552322, CC BY-NC); no file or part of it is in this project.
- **Not included:** visible tension in the muscles of the right forearm. The sleeve hides it.
- **Still to fix:** the gloved left hand on the throttle is not correct yet according to the owner. Parked for now, see the open points in `CLAUDE.md`.

**In the film since version 16.** Up to version 15 no shot showed the hands. Shot 04 (2.5 s) became three shots, and shot 05 starts later:

| Shot | Shows | Flight, seconds of the main take | Length |
|---|---|---|---|
| 04a | the push over the step, seen from above the throttle | 9.64 to 11.02 | 1.4 s |
| 04b | the whole jet from inside the turn, the afterburner lights | 10.49 to 12.20 | 1.7 s |
| 04 | over the pilot's shoulder, as before but later in the turn | 12.20 to 13.91 | 1.7 s (was 2.5) |
| 05 | the pilot's face, as before | 13.46 to 14.58 | 1.1 s (was 2.0) |

At three cuts up to about half a second of the flight is seen twice, so that the movement runs on over the cut. New sounds: the grip against and behind the step, and a thump when the afterburner lights.

## 7. What could go wrong

| Risk | What we do |
|---|---|
| NASA's data does not fit Mach 0.74 | correct it, compare with JSBSim, say what remains uncertain |
| The pilot wobbles or drifts off the route | tune him in step 2, before the film depends on him |
| The jet leaves the picture in the long-lens shots 08 and 11 | those cameras already aim at the jet; check both first in step 3 |
| Real surface speeds make the rolls slower | allow a slightly longer roll; start it earlier |
| The left sleeve folds badly | limit the throttle travel to the range the film needs |
| Old and new pictures get mixed | raise `film/version.txt` at steps 3, 4 and 5 |

## 8. Exceptions to the physics

None yet. Every height offset or trick is listed here with its shot and reason.

## 9. Later, in outline only

1. **Hillsides.** The brown slopes in shots 04 and 10 lack detail. This is the biggest visible gain after the flight engine, and Unreal and the browser would need it too.
2. **Unreal test.** Overtaken by the game (section 11): the whole valley is in Unreal now. The film stays in Blender.
3. **Interactive.** Done as the game (section 11), with free flight, an airfield and 10 km more river.
4. **Browser demo.** The same aircraft code, lighter models and baked light. Recognisable, but not the same picture quality.

**Not part of this plan:** stalls and spins, weapons, damage, other aircraft. (Take-off and landing were on this list until the game, section 11.)

## 10. Sources

- Aerodynamics, flight computer, surface limits, thrust: [NASA TP-1538 (1979)](https://ntrs.nasa.gov/citations/19800005879)
- Simplified F-16 model and engine delays: [NASA TM-2003-212145](https://ntrs.nasa.gov/citations/20030013626)
- Nozzle areas of the F100: [J. R. Kozlin, Pratt & Whitney: F100 exhaust nozzle area control (1980), NASA archive N80-23513](https://ntrs.nasa.gov/citations/19800015022), figure 8
- Wing bending, measured in flight on an F-16C: [NASA TM-4646 (1995)](https://ntrs.nasa.gov/citations/19950012629)
- Comparison only: [JSBSim](https://github.com/JSBSim-Team/jsbsim)
- Stick travel of about 6 mm: [MiGFlug](https://migflug.com/afterburner/f-16-sidestick-force-sensing-controller-explained-yf-16-airbus/), a secondary source
- Still to find: thrust and nozzle positions of the F100-PW-229 itself, the start of buffet at Mach 0.75, weight with this load, video of the throttle hand

## 11. The game

Approved by the owner on 30 December 2026: the same F-16 as a game in Unreal Engine 5.9, flown with an Xbox controller (since 1 January 2027 also with flight stick, throttle and pedals, section 11.2). HUD, dials and displays follow the flight. Added by the owner the same day: an airfield, a working landing gear that changes the flight, and Unreal's own trees if they work better and look almost as good.

**The film stays as it is.** The game lives in `game/`. It reads the models and the aircraft of the film and changes neither. `vehicles/f16c/sim/jet.c` got landing gear, flaps, speed brakes, tyres, ground and drag at high speed, but only for whoever hands in a `JetGear`; the film does not, and its flight is the same to within 1e-12 m.

### 11.1 Steps

| Step | Result |
|---|---|
| 1 | the jet flies with the controller, seen from outside and from the cockpit, over a simple ground |
| 2 | landing gear: model, animation, controls, flight |
| 3 | HUD, dials, displays, stick, throttle, surfaces, nozzle and flame follow the flight |
| 4 | the valley with river, forest and bridge, a larger map with an airfield, crash and restart |
| 5 | materials, light and water, compared with the film |
| 6 | sound, menu, a version that starts without the editor |

### 11.2 Controls

| Xbox | Keyboard | Does |
|---|---|---|
| left stick | arrow keys | pitch and roll; back = nose up |
| right / left trigger | Shift / Ctrl | more / less throttle; it stays where it is left |
| right trigger again at full power | Shift again | over the step into the afterburner |
| LB / RB | Q / E | rudder; steers the nose wheel on the ground |
| A | G | landing gear |
| B, held | B | above 25 m/s: speed brakes; on the ground: wheel brakes too |
| X | X | speed brakes stay out / go in |
| Y | V | cockpit or outside view |
| right stick | mouse | look around; press it to look ahead |
| View | R | restart; held: choose airfield or valley |
| Menu | Esc | pause |

**Flight sticks, throttles and pedals** (owner, 1 January 2027: WinWing Orion 2 HOTAS F-16EX, Thrustmaster Warthog, Slaw RX Viper V3). `VRSticks` reads everything Windows shows as a game controller (8 axes, 128 buttons, a hat), through DirectInput; Xbox pads still go through Unreal. Devices plugged in later are found when the menu opens.

| Device | Without setup | With the setup in the menu |
|---|---|---|
| Warthog stick and throttle | stick, right throttle lever with a step at 77 % for the afterburner, speed brake switch, hat = look, button 5 = view, paddle = look ahead, button 21 = landing gear | everything as you like |
| RX Viper V3 pedals | rudder Z, toe brakes X and Y, each wheel by itself. ESTIMATE, after an owner's report about the version before | axes and directions as they really are |
| WinWing stick F-16EX | pitch, roll, hat | buttons too |
| WinWing throttle F-16EX | nothing: it moves RX and RY, but no source says which way, and a wrong guess would make idle full power | lever, place of the afterburner stop, buttons |

"Set up stick, throttle and pedals" in the menu asks for one movement after the other and keeps the answers in `%LOCALAPPDATA%/ValleyRun/Controls.txt` (text, can be changed by hand; on Windows that is the folder Unreal calls UserSettingsDir). Any other stick works this way too. A throttle lever leads once it has been moved, until trigger or key are used again. `game/test/sticks.txt` with `read_sticks.py` tests all of it with pretend devices. **Not tried yet: the real devices.** No force feedback and no lamps on the devices.

### 11.3 Landing gear in the flight model

`python game/test/test_gear.py` lets a simple automatic pilot stand, taxi, take off, land and brake (2 seconds).

| Check | Result | Real F-16 |
|---|---|---|
| Height on its wheels | fin tip at 5.10 m | 5.09 m, published |
| Wheelbase, track, tyres | 4.0 m, 2.37 m, 18 x 5.7 and 27.75 x 8.75 inches | published |
| Take-off run, afterburner / without | 452 m / 725 m, off at 168 / 160 knots | |
| Approach at 11 degrees of angle of attack | 159 knots | |
| Landing run | 1,610 m, nose held up, brakes below 120 knots | |
| Gear up or down | 5.2 s for all three legs, up at 288 knots after a take-off with afterburner | at most 300 knots with the gear out |
| Fastest at sea level | Mach 1.23 | about Mach 1.2, published |

**ESTIMATES, because no public F-16 numbers were found:** drag of gear, flaps and speed brakes (from the size of the parts), lift of the flaps, springs and dampers of the legs, grip of the tyres, centre of gravity, all gains of the flight computer with the gear down.

**Helps for the player, not real:** the nose wheel turns less the faster the jet rolls, so it does not fall over; below about 200 m/s the flight computer asks for no more load and roll than the air can give. Without that the film's version loses control in slow, wild flying (the film never flies that slowly).

**Limits set wider than first planned:** touch-down at most 2.5 m/s (2.0), landing run at most 1,800 m (1,500), angle of attack in wild flying at most 33 degrees (30).

**Not in the model:** ground effect, stores under the wings, wind, a blown tyre.

### 11.4 What exists since 30 December 2026

| Step | State |
|---|---|
| 1 flying, 2 landing gear, 3 cockpit, 4 land, 5 materials, 6 sound and menu | built and tested by scripts; the owner has not judged the feel and the sounds yet |
| Vapour in hard turns (1 January 2027) | a volume drawn live, approved by the owner: `vehicles/f16c/vapour/README.md` |
| Flight sticks, throttles and pedals (1 January 2027) | section 11.2; only tried with pretend devices, the owner will try real ones |
| Version that starts without the editor | `python game/game.py package`; last built on 1 January 2027 with vapour and flight sticks, flies by itself in a test |

**Measured in the game itself**

| | Result |
|---|---|
| Take-off run with afterburner | 444 m, 167 knots (the aircraft on its own, outside Unreal: 452 m, 168 knots) |
| Landing by the test pilot | 0.0 m beside the line, 2.9 m/s, stops after 1,590 m with 941 m left |
| The valley of the film, followed by the test pilot | 60 m above the river at 244 to 257 m/s and up to 7.8 g, no crash |
| Speed in 4K on an RTX 5090, editor version | 137 to 170 pictures a second (143 to 188 before the canopy got reflections and the flame's light shadows). On 1 January 2027 the low flight through the valley, seen from outside, ran at 92, with vapour at 90: another stretch and more land in view, to be measured again on the old stretch |
| The version without the editor | the same take-off and landing, all checks passed |

**Decisions**
- **Trees:** the conifer and leaf tree that come with Unreal 5.9 instead of ours. They look more natural and are faster (143 against 124 pictures a second seen from outside, 188 against 132 close to the forest; measured before the canopy got reflections).
- **Land:** the film's valley is the same ground to the millimetre. Added: 10 km of river upstream, a plain with runway 01/19 downstream. The runway points at the bridge, so the way out of the valley is the final approach.
- **Bridge:** in the film the road ends in bare rock. The game has tunnel entrances there; the ground under them is the only place in the film's valley that differs.
- **Landing gear:** legs, doors and lamps after a US Air Force photo of a taxiing F-16C. The first version folded in a way of my own and its wheels went through the doors; the owner saw it in the recording. Now it follows films of real F-16s on jacks (only watched, nothing taken over): the doors open first and stay wide open like ears, the main wheels go up upright between belly and door and tip over only at the end, hub upwards, struts below; the nose wheel follows and turns flat at the end; the doors close last. About 3.3 s for a leg and 1.6 s for its door. Films: "F16 Landing Gear Demo" (Volkel air base; one main door taken off, so the bay is in view), "F-16 Gear Swing" (from the front), "F 16 Landing gear test" (with doors, from the side), all on YouTube.
- **Room for the wheels:** the exact path was searched by computer so that nothing touches; `game/test/test_fold.py` measures it on the finished models. Different from the film's jet: the nose door is 35 % wider (the film's opening of 41 cm is too narrow for the 46 cm tyre), the main doors reach round the edge of the belly to a hinge 1.41 m above the ground, with a slanted front edge and a square rear corner, and the floor of the air duct rises over the nose wheel. Measured in a photo of F-16CJ 91-366 taxiing: the open door hangs from -.45 to -1.03 m, ours from -.43 to -1.04.
- **Place of the gear:** measured in a photo of the same jet exactly from the side: .64 m from the lower lip of the intake to the nose wheel (ours .67), 5.2 m from the main wheel to the end of the nozzle (ours 5.26). The first version sat 25 cm too far forward, because the outlines of the doors in `airframe.py` are drawn before `warp()` stretches the jet.
- **Landing light:** in the front edge of the nose door, as on every F-16C from Block 40 on; 60 candela, because the sun of the game has 9.5 lux instead of 100,000.
- **Fast wheels:** Unreal draws motion blur along straight lines, so a fast wheel smeared out over its own edge like hot air. Above 9 rad/s the game shows a second wheel that does not turn, with holes and bolts drawn out into rings.
- **Flame:** the film's formulas (`flame()` in `airframe.py`). Only the shock diamonds are weaker (.48 instead of .80), because they looked like a string of dots against the bright sky.
- **Cockpit textures:** the front panel and the two sides have their own, about 6 and 3 pixels a millimetre; the rest of the cockpit has 1, the outside of the jet .4. Two soft lamps on their own light channel bring back the daylight that Unreal loses between seat and wall. The game reserves 10 GB of graphics memory for textures; a smaller card needs less (`r.Streaming.PoolSize`).

**Looking for mistakes:** `game/test/inspect_ground.txt`, `inspect_air.txt`, `inspect_cockpit.txt` and `inspect_field.txt` take 56 pictures from all sides. `test_textures.py` finds stretched textures: until 30 December 2026 the outside of the jet had pixels 5 cm long, because Blender fits a new UV map to the proportions of any picture in the material.

**Still wrong:** the high ground outside the valley looks like smooth green dunes, and the upper edge of the cockpit below the canopy is very dark.

**Not checked:** a complete build from an empty folder, other graphics cards, how the vibration of the controller feels.

## 12. More vehicles

Approved by the owner on 31 December 2026: folders for more than one aircraft, and the KC-135R tanker beside the F-16.

### 12.1 Folders

Everything of the F-16 moved from `film/assets/`, `film/sim/` and `game/models/` to `vehicles/f16c/`; the landscape stayed in `film/`. In Unreal `/Game/Jet` became `/Game/Vehicles/f16c`. Nothing else changed, and that was checked by building again from the new places and comparing with a copy of the old state:

| Checked | Result |
|---|---|
| The film's flight, 180 rows of numbers | the same to the last digit |
| Airframe, cockpit and pilot: 227 objects with materials and pictures | identical |
| 373 pictures of HUD and displays, both sound tracks | identical |
| 7 pictures of the film, rendered before and after | identical |
| 96 models for Unreal | identical when made by the old and the new scripts |
| The valley test in the game, 2,700 pictures long | the same flight to the last digit |

### 12.2 The tanker

It was made in a separate project of the owner, also only from code; `vehicles/kc135r/docs/REFERENCES.md` lists its sources. Checked here: Blender 5.3 builds exactly the same model as the original, Unreal 5.9 imports it, and it fits our F-16. With the boom at 25 to 40 degrees and 6 to 18 ft out, the nozzle reaches the receptacle on the spine while the rest of the F-16 stays at least 5.2 m away from the body of the tanker.

**In the game** it flies an oval, 20 km long legs, the western one straight above the valley, 15,000 ft above the sea and at about 310 knots on the dial. The menu has a start 260 m behind it. The height is lower than usual for refuelling, so that it is quickly reached and stays below the clouds. Flying into it is a crash.

**Repaired:** the bulge of the boom operator, both boom fins and one antenna were inside out. Blender draws surfaces from both sides, so only the game showed it: the bulge was black and the number on the fins read 132 instead of 135. Cause: `orient()` in `airframe.py` measured from a point far away, which fails for shells with an open end. Dirt streaks no longer appear as light specks on the black nose.

**Not built yet:** refuelling in the air. Needed for it: the boom moves to the receptacle, the signal lights guide the pilot, contact and disconnect, fuel, wake of the tanker. The calculation for boom and lights is in `vehicles/kc135r/kc135/refuel.py`. The tanker has no sound.

## 13. An accurate F-16 with a realistic flight model (to do)

Owner, 1 January 2027: "The model needs to be accurate and have a realistic flight model." This section holds what is needed to decide how. Nothing of it is built yet.

### 13.1 Where we stand

**Shape**, measured on the finished model. The published values come from fact sheets and secondary sources.

| | Model | Published |
|---|---|---|
| Length with / without probe | 15.02 m / 14.5 m | 15.03 m / 14.52 m |
| Span over the missiles | 10.04 m | 9.96 m |
| Tailplane span | 5.58 m | 5.58 m |
| Wing area, sweep of the leading edge | about 28.1 m2, 40 degrees | 27.87 m2, 40 degrees |
| Height on its wheels | 5.10 m | 5.09 m |

The main dimensions are within 1 %. Not checked: the cross-sections of the fuselage between the stations of the three-view, thickness and twist of the wing, the duct behind the intake.

**Flight model**

| Part | Comes from | How sure |
|---|---|---|
| Lift, drag, moments up to 45 degrees of angle of attack | NASA TP-1538, short form of the tables, wind tunnel, an early F-16 | good at low speed; the leading-edge flaps have no effect of their own in the short form |
| The same near and above the speed of sound | own estimate, set so that the top speed fits | weak |
| Thrust | NASA's table of the older engine, times 1.21 and 1.22 | fair |
| Weight, inertia, centre of gravity | own estimate for a Block 52 | fair |
| Limits (9 g, 25 degrees, 308 degrees a second) | NASA's report | good; how they fade into each other is an estimate |
| Flaps, landing gear, speed brakes, tyres | own estimate from the size of the parts | weak |
| Tanks, bombs, missiles under the wings, one-sided loads, ground effect, wind, shaking before a stall, spins | missing | |

**Drag compared with the real F-16C** (1 January 2027, `python game/test/drag.py`). NASA TP-3414 (1994) shows lift and drag of an F-16C measured in flight at 30,000 to 36,000 ft. Ours, in percent more (+) or less (-) drag at the same lift:

| | no lift | 1 g | 1.5 g | 2 g | 2.5 g | 3 g |
|---|---|---|---|---|---|---|
| Mach 0.6 | +19 | +12 | +7 | -7 | -22 | -19 |
| Mach 0.9 | +27 | +19 | +10 | +2 | +7 | -0 |
| Mach 1.3 | +14 |  |  |  |  |  |

So ours drags somewhat too much when flying straight and at Mach 1.3, fits well in turns at Mach 0.9, and drags too little where the wing works hard at Mach 0.6 (a hard turn of 7 g at 450 knots near the ground needs as much lift as 2 to 2.5 g up there, so it probably holds its speed too well in those). The points were read from printed figures (to about 3 %), and ours scatter by about 5 %, without lift by 10; the report does not say which engine the jet had or what hung on it, ours carries two tip missiles. The older comparison with JSBSim's F-16A (section 6.1: ours has less drag everywhere) is another program, not a measurement; this one counts.

### 13.2 What loads would do

`python game/test/loads.py` (7 seconds) flies the model with loads. Their weight and drag are estimates; the g values are good to about 0.2. Nothing in the game uses this yet.

| | 2 tip missiles (now) | 4 missiles | 2 tip missiles, 2 full 370-gallon tanks | 4 missiles, 2 full tanks, two 2,000 lb bombs |
|---|---|---|---|---|
| Weight | 12.1 t | 12.5 t | 14.9 t | 17.4 t |
| Take-off run with / without afterburner | 451 / 725 m | 471 / 771 m | 613 / 1,085 m | 832 / 1,628 m |
| g it can hold at 450 knots | 6.9 | 6.6 | 5.6 | 4.5 |
| 300 to 500 knots without afterburner | 28 s | 29 s | 37 s | 49 s |
| 90 degrees of roll at 400 knots | 0.70 s | 0.77 s | 0.78 s | 1.00 s |
| Approach, nothing used up | 159 kt | 161 kt | 174 kt | 190 kt |

Wrong in it: a loaded F-16 has lower limits (switch CAT III; forum posts speak of 5.5 g with bombs and 6.5 g with full tanks, no official source found), while ours still pulls more than 7 g. Loads also cost much more near the speed of sound.

### 13.3 The steps, in the order proposed

| Step | What it brings | Needs | Effort |
|---|---|---|---|
| 1. EM diagram of our jet (how tightly it turns at every speed without losing energy), clean and with loads | shows weight, drag and thrust in one picture; the base for every comparison | nothing | small |
| 2. Compare with published values | says where we are wrong, and by how much | started: drag against NASA TP-3414, table in 13.1. Still missing: turns, climb and thrust. No public EM diagram of a Block 52 found so far | small to medium, depends on what can be found |
| 3. NASA's full tables in place of the short form | leading-edge flaps with an effect of their own; better in hard turns | tables typed from TP-1538 and checked number by number | medium |
| 4. Correct drag and thrust, also near the speed of sound | right speeds, climb and turns | steps 1 and 2 | medium |
| 5. Loads: weight, drag, CAT III limits, one-sided loads | tanks and weapons that can be felt | step 4, or errors add up | medium |
| 6. Models of pylons, tanks, bombs, missiles | they can be seen | real photos first; about 16 minutes of baking | medium |
| 7. Shaking, ground effect, wind, stall | feel | film of the real one, NASA's wing measurements | medium |
| 8. CFD (calculated airflow) | the **difference** with and without a tank or bomb, near the speed of sound, and the pull of one-sided loads | a closed, simplified model; checking against a wind tunnel first | large. Meshes for whole aircraft in the AIAA's drag workshops have 7 to 208 million cells; whether a useful one fits into 64 GB is not known, a trial would show it |

CFD is last on purpose: for the total drag of the whole jet it is less reliable than the measured tables we already have, and it says nothing about shaking wings or flight at a high angle of attack.

### 13.4 What the owner has to decide

1. **How accurate?** Proposal: turns, climb, acceleration and take-off run within 10 % of a published value, each with its source in a table, and some values held back that are not used for tuning. Within 5 % would need official data that we may not get.
2. **Which sources?** Proposal: only officially released ones (NASA, released Air Force reports, fact sheets). Diagrams from flight manuals that go round in forums stay out, also because the repository is public.
3. **Game only, or the films too?** Proposal: game first. The first film keeps its flight (version 16 is approved). The scenes of the second film are flown by the game's jet, so they change with it: finish that film first, or freeze the present flight model for it.
4. **Which loads first?** Proposal: four missiles, then tanks, then bombs.
5. **Helps for the player** (section 11.3: not real, but the jet is easier to control when slow). Proposal: a switch "Helps on / off" in the menu.
6. **CFD?** Proposal: decide after step 4, when it is clear what is still missing.

### 13.5 Sources

NASA's report server (ntrs.nasa.gov) does not answer from here, not even in the browser (1 January 2027). The Internet Archive has copies: `archive.org/details/NASA_NTRS_Archive_<number>`.

Read:
- **19950012150**, NASA TP-3414, lift and drag measured in flight, with the F-16C: figures 23 to 27
- **19750065530**, summary of external-store drag: below the speed of sound one tank or bomb on a pylon costs about as much drag as it has by itself, several on one rack cost clearly more. Above it, the place on the aircraft matters as well. Calculated values came close to measured ones

There, but not read yet:
- **19800005879**, NASA TP-1538, all 232 pages: the full tables for step 3
- 19780003061, F-16 with loads under the wings in the wind tunnel: when do the wings start to swing
- 19860022096 and 19860020342, the same in flight; 19780014085 and 19800015774, loads on a fighter above the speed of sound
- 20010047400, F-16XL: CFD against flight and wind tunnel (for step 8)

Not available: 19820017331 (total drag of an F-16E) is not in the archive; the 1976 wind tunnel reports ADB014360 and ADA028078 are at apps.dtic.mil, which refuses automatic access.
