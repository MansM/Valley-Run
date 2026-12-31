"""Writes scenes of the second film as scripts for the game: game/test/takeoff.txt, river.txt, landing.txt (the refuelling is hookup.txt). <venv python> game/test/make_scenes.py [sdr = into build/ and in normal colours], then for example python game/game.py test game/test/takeoff.txt 3840x1608 -> game/Saved/Test/takeoff/takeoff.mp4 (docs/film2.md, "The look")
Places on the airfield are given as in game/world/airfield.py: metres north along the runway from its middle, metres to the right (east), metres above it. The jet waits at 1,340 and takes off to the south; the wheels leave the ground near 860, 12.5 s after the command."""
import os, sys
G = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(G, 'world')); import land as W
def at(a, b, z): x, y = W.place(a, b); return f'{float(x):.2f} {float(y):.2f} {W.RW_Z+z:.2f}'
T0 = 4.0          # the pilot begins
TAKEOFF = [(0, 'hud 0'), (0, 'start 0'), (0, 'sun 214 7.5'), (0, 'grade 1'), (0, 'shafts 1'), (0, 'haze .010'), (0, 'expose .95'),
 # 1 straight from the front, very long lens
 (.3, f'stand {at(880, 2.2, 1.0)}  {at(1340, 0, 2.1)} 2.9'), (.3, f'glide {at(880, -1.6, 1.0)}  {at(1340, 0, 2.1)} 2.5 5'), (1, 'film takeoff hdr'), (3.8, 'pause -'),
 # 2 the pilot; the sun stands in the visor
 (3.85, 'mount 1.9 8.6 1.35  0 2.45 .80  16'), (3.85, 'glide 1.3 8.7 1.32  0 2.45 .80  14 3'), (T0, 'takeoff -'), (4.3, 'resume -'),
 # 3 behind it, against the sun: the afterburner lights and it is gone
 (6.2, f'stand {at(1363, 6.2, .75)}  {at(1343, 0, 2.0)} 40'), (6.2, f'glide {at(1361.5, 5.2, .8)}  {at(1318, -4, 2.2)} 30 4.2'),
 # 4 low beside the main wheel
 (10.2, 'mount 2.5 -5.4 -1.42  .45 2.4 -1.25  46'), (10.2, 'glide 2.2 -5.0 -1.36  .45 2.4 -1.2  42 2.2'),
 # 5 from the sunny side: it comes from the left and roars past
 (12.1, f'track {at(1085, -26, 1.2)} 34'),
 # 6 what the pilot sees; it also stands between two shots in which the jet drives to different sides
 (13.95, 'inside 62'),
 # 7 against the sun, slowly: off the ground
 (15.9, f'track {at(792, 25, .7)} 40'), (16.3, 'slow .5'), (17.8, 'slow 1'), (17.8, 'pause -'),
 # 8 the wheels fold
 (18.6, 'mount 2.9 -7.3 -2.9  .2 -3.1 -1.1  50'), (18.6, 'glide 2.4 -7.6 -2.6  .2 -2.8 -1.0  46 5'), (19.0, 'resume -'),
 # 9 away, into the light
 (22.6, 'outside 50'), (22.6, 'cam 16 3 1900'), (26.4, 'pause -'),
 # 10 up between the clouds
 (26.5, 'place 0 -2000 3300 60 235 0'), (26.5, 'sun 255 7'), (26.5, 'haze .012'), (26.5, 'outside 38'), (26.5, 'cam 152 -7 2100'), (28.5, 'resume -'), (31.7, 'pause -'),
 # 11 the tanker, far ahead
 (31.8, 'behind 330 52'), (31.8, 'join -'), (31.8, 'outside 27'), (31.8, 'cam 10 -7 2700'), (33.8, 'resume -'),
 # 12 through the HUD
 (36.8, 'inside 30'), (36.8, 'look 0 4'), (40.2, 'film -'), (40.4, 'quit')]
LOOK = [(0, 'hud 0'), (0, 'grade 1'), (0, 'shafts 1')]
# the valley: the light comes along the river, straight ahead
RIVER = LOOK+[(0, 'start 1'), (0, 'auto 60 250'), (0, 'sun 348 13'), (0, 'haze .012'), (0, 'expose 1.2'),
 (.2, 'outside 48'), (.2, 'cam 0 9 2600'), (1, 'film river hdr'),
 (3.4, 'outside 44'), (3.4, 'cam 170 2 2400'), (5.6, 'pause -'),
 (11.2, 'inside 66'), (11.4, 'resume -'), (14.2, 'pause -'),                             # a hard turn through the light
 (16.0, 'mount -5.4 -3.2 .9  -2 6 .2  60'), (16.2, 'resume -'), (18.4, 'pause -'),
 (18.8, 'outside 50'), (18.8, 'cam 14 2 1700'), (19.4, 'resume -'), (23.0, 'pause -'),
 (31.0, 'inside 66'), (31.2, 'resume -'),
 (33.7, 'track -160 2800 9  17'), (33.7, 'glide -160 2800 9  0 0 0  46 2.1'), (34.7, 'slow .5'), (35.9, 'slow 1'),          # behind the bridge: between the pylons, straight at the camera
 (36.2, 'takeoff -'), (36.2, 'sun 2 9'), (36.2, 'inside 60'), (38.4, 'outside 50'), (38.4, 'cam 10 -2 1900'), (42, 'film -'), (42.2, 'quit')]          # up, straight into the sun
# dusk: the sun stands just behind the mountains in the west; seen from the east side the jet always goes to the right. It touches down 72 s after the start, near -1,130
LANDING = LOOK+[(0, 'start 3'), (0, 'land -'), (0, 'sun 262 3'), (0, 'haze .006'), (0, 'expose 1.3'),
 (43, f'track {at(-1350, 1.5, 1.2)} 4'), (44, 'film landing hdr'), (48.5, 'pause -'),      # a light far away in the dark valley
 (59.5, 'inside 44'), (59.5, 'look 0 -7'), (60, 'resume -'), (63.6, 'pause -'),
 (65.0, f'track {at(-1540, 42, 1.0)} 36'), (65.4, 'resume -'), (68.4, 'pause -'),
 (71.0, f'track {at(-1088, 40, .9)} 32'), (71.3, 'resume -'), (71.9, 'slow .5'), (73.2, 'slow 1'), (73.8, 'pause -'),
 (75.0, f'track {at(-760, 46, .8)} 28'), (75.4, 'resume -'), (77.6, 'pause -'),
 (80.8, f'stand {at(-590, 5, 1.1)}  {at(-150, 0, 3.0)}  11'), (80.8, f'glide {at(-575, 2, 1.0)}  {at(-100, 0, 3.0)}  9 9'), (81.2, 'resume -'), (89.5, 'film -'), (89.7, 'quit')]
if __name__ == '__main__':
    sdr = 'sdr' in sys.argv
    for n, L in dict(takeoff=TAKEOFF, river=RIVER, landing=LANDING).items(): open(os.path.join(os.path.dirname(G), 'build', n+'_sdr.txt') if sdr else os.path.join(G, 'test', n+'.txt'), 'w', encoding='utf-8', newline='').write('# written by game/test/make_scenes.py\n'+'\n'.join(f'{t:g} {c}' for t, c in sorted(L, key=lambda q: q[0])).replace(' hdr', ' sdr' if sdr else ' hdr')+'\n')
