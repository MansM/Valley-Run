# Vapour in hard turns

The cloud over wing and strakes and the trails behind the wing tips, calculated from the air round the jet. State, verdicts of the owner and what went wrong: `docs/film2.md`, "To do".

1. **Where does it form?** `python calc.py [humidity]` (30 s; film and game use .7) works out speed, pressure, temperature and condensed water round the jet for 3 to 9 g (sum in `air.c`) and compiles `cloud.c`. Result: `build/vapour/grid.npz`.
2. **Does it flash?** `python calm.py cloud <scene> <first> <last>` (6 s). What counts are LARGE SPOTS (40 cm) that change 4 to 25 times a second: 3.3 to 4.9 % was "too flashing" for the owner, 1.9 to 2.3 % "somewhat better", .5 % without flashing but "too slow". Fine streaks may and should move more. Always before rendering.
3. **Draw it** with the camera and flight of a filmed scene (`scene.csv`), in Blender 5.3 with a graphics card:
   `VR_WIDE=3840 blender --background --factory-startup --python film.py -- <scene> <first> <last> 1 .7` -> `build/vapour/<scene>/00012.png`. `jet` at the end draws the jet as well, to see whether both lie on each other. Several stretches can run side by side (4 at once: 26 GB of graphics memory in 4K); each removes only its own `.vdb` files. Just ask for whole shots: pictures without a hard pull are skipped. (On 1 January 2027 stretches picked by hand left out 105 pictures.)
4. **Lay it over the film:** `python join.py film <scene> <folder in build/vapour> "game/Saved/Test/<scene>/vapour/<scene>.mp4"` (4K HDR). `game/sound/mixer.py` then takes these pictures by itself. Without `film` it makes a video to compare two versions, with letters on the picture.

5. **For the game:** `python for_game.py` packs the cloud for 4, 5.5, 7 and 9 g and the soft noise as tiles (`game/export/f16c/vapour/`), `game.py py game/tools/ue_import.py vapour` makes 3D textures and materials of them. Both are parts of `game.py build`.

`look.py` (in Blender) shows the calculated cloud alone. `cloud.c` makes one picture of it: three layers, each with its own speed: large shapes (`CALM`), lumps (`QUICK`), fine streaks (`FAST`). A layer must not move more than about a third of its length from picture to picture, or it flickers instead of streaming.

Not calculated, chosen by eye: how thick the cloud looks, the torn edges, the light (a wide warm lamp near the sun). Pictures with a tree before the jet are listed by hand (`TREES` in `join.py`).
