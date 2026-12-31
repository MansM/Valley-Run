# The tanker in Unreal

`python game/game.py build tanker` imports it with `game/tools/ue_tanker.py`: `/Game/Vehicles/kc135r/KC135R`, one skeletal mesh with three levels of detail, textures and materials. Tested in Unreal 5.9: length, span and height, all 33 bones and all 25 materials arrive as planned.

In the game `game/Source/ValleyRun/VRTanker.cpp` moves it. It uses a poseable mesh, hides the landing gear, turns the fans and lets the beacons flash. The rest of this page is for what is not built yet: boom, signal lights and refuelling.

## Bones to animate

Use `SetBoneRotationByName` and the like of the poseable mesh (or *Transform (Modify) Bone* in an animation blueprint). Pitch, yaw and roll are Unreal rotator values.

| Bone | Set | Meaning |
|---|---|---|
| `boom_yaw` | yaw, parent space, replace | azimuth, positive moves the nozzle to aircraft left |
| `boom_pitch` | pitch, parent space, replace | boom elevation, positive down; −11 is stowed |
| `boom_extend` | translation X, bone space, add | minus the extension in cm (0 to −564) |
| `ruddevator_l`, `ruddevator_r` | pitch | cosmetic, ±30 |
| `aileron_ib_*`, `aileron_ob_*`, `flap_*`, `elevator_*` | pitch, bone space, add | positive is trailing edge down |
| `rudder` | yaw, bone space, add | positive is trailing edge left |
| `fan_1` … `fan_4` | roll, bone space, add | spin |
| `gear_*`, `door_*` | see `kc135_tanker_data.json` | call `HideBoneByName` on the gear bones in flight |

The mesh rests with the gear down, the gear doors closed and the boom stowed.

## Refuelling data

`export/kc135_tanker_data.json` (in the game `Content/Data/kc135r/tanker.json`) holds everything in centimetres and Unreal axes, relative to the actor root:
boom pivot, limits, contact envelope, the F-16 elevation range, director-light slot names and attach points.

Attach points are bones, so they work as sockets straight away:

- `att_boom_nozzle` moves with the boom. This is the point to match to the F-16 receptacle.
- `att_contact` is the centre of the envelope: 30° down, 12.2 ft extended.
- `att_precontact` is 50 ft further back along the same line.
- `att_boom_operator` is a camera looking aft and 30° down.

`kc135/refuel.py` is a short reference to port to C++ or Blueprint. `solve()` gives the boom angles and extension
for any receptacle position, `in_envelope()` decides contact and disconnect, and `director_lights()` says which two
lenses to light. The tests check it against the rig.

A workable loop for the player F-16:

1. Transform the F-16 receptacle position into tanker space and call `solve()`.
2. Behind `att_precontact`, keep the boom at 30°, about 10 ft out, and light the director lights as guidance.
3. Inside the envelope with low closure, interpolate the boom to the solution, attach, and start fuel transfer.
4. While attached, light the lenses returned by `director_lights()`. Leaving the envelope disconnects.

## Director lights

There are 14 lenses, one material slot each, from `M_PDL_ELEV_U` to `M_PDL_TELE_A`. They start dark. Make a dynamic material instance
per slot and drive the `Glow` scalar. The left row is elevation (U and D), the right row is boom length (F and A).
