"""Writes the take-off of the second film as a script for the game: game/test/takeoff.txt. <venv python> game/test/make_takeoff.py, then python game/game.py test game/test/takeoff.txt 3840x1608 -> game/Saved/Test/takeoff/takeoff.mp4 (docs/film2.md, "The look")
Places on the airfield are given as in game/world/airfield.py: metres north along the runway from its middle, metres to the right (east), metres above it. The jet waits at 1,340 and takes off to the south; the wheels leave the ground near 860, 12.5 s after the command."""
import os, sys
G = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(G, 'world')); import land as W
def at(a, b, z): x, y = W.place(a, b); return f'{float(x):.2f} {float(y):.2f} {W.RW_Z+z:.2f}'
T0 = 4.0          # the pilot begins
L = [(0, 'hud 0'), (0, 'start 0'), (0, 'sun 214 7.5'), (0, 'grade 1'), (0, 'shafts 1'), (0, 'haze .010'), (0, 'expose .95'),
 # 1 straight from the front, very long lens
 (.3, f'stand {at(880, 2.2, 1.0)}  {at(1340, 0, 2.1)} 2.9'), (.3, f'glide {at(880, -1.6, 1.0)}  {at(1340, 0, 2.1)} 2.5 5'), (1, 'film takeoff hdr'), (3.8, 'pause -'),
 # 2 the pilot; the sun stands in the visor
 (3.85, 'mount 1.9 8.6 1.35  0 2.45 .80  16'), (3.85, 'glide 1.3 8.7 1.32  0 2.45 .80  14 3'), (T0, 'takeoff -'), (4.3, 'resume -'),
 # 3 behind it, against the sun: the afterburner lights and it is gone
 (6.2, f'stand {at(1363, 6.2, .75)}  {at(1343, 0, 2.0)} 40'), (6.2, f'glide {at(1361.5, 5.2, .8)}  {at(1318, -4, 2.2)} 30 4.2'),
 # 4 low beside the main wheel
 (10.2, 'mount 2.5 -5.4 -1.42  .45 2.4 -1.25  46'), (10.2, 'glide 2.2 -5.0 -1.36  .45 2.4 -1.2  42 2.2'),
 # 5 what the pilot sees
 (12.1, 'eye -'), (12.1, 'view 1'), (12.1, 'look 0 0'), (12.1, 'fov 62'),
 # 6 from the sunny side: it comes and roars past
 (14.05, f'track {at(905, -26, 1.2)} 30'),
 # 7 against the sun, slowly: off the ground
 (15.55, f'track {at(792, 25, .7)} 40'), (16.3, 'slow .5'), (17.8, 'slow 1'), (17.8, 'pause -'),
 # 8 the wheels fold
 (18.6, 'mount 2.9 -7.3 -2.9  .2 -3.1 -1.1  50'), (18.6, 'glide 2.4 -7.6 -2.6  .2 -2.8 -1.0  46 5'), (19.0, 'resume -'),
 # 9 away, into the light
 (22.6, 'eye -'), (22.6, 'cam 16 3 1900'), (22.6, 'fov 50'), (26.4, 'pause -'),
 # 10 up between the clouds
 (26.5, 'place 0 -2000 3300 60 235 0'), (26.5, 'sun 255 7'), (26.5, 'haze .012'), (26.5, 'cam 152 -7 2100'), (26.5, 'fov 38'), (28.5, 'resume -'), (31.7, 'pause -'),
 # 11 the tanker, far ahead
 (31.8, 'behind 330 52'), (31.8, 'join -'), (31.8, 'cam 10 -7 2700'), (31.8, 'fov 27'), (33.8, 'resume -'),
 # 12 through the HUD
 (36.8, 'view 1'), (36.8, 'look 0 4'), (36.8, 'fov 30'), (40.2, 'film -'), (40.4, 'quit')]
if __name__ == '__main__': open(os.path.join(G, 'test', 'takeoff.txt'), 'w', encoding='utf-8', newline='').write('# written by game/test/make_takeoff.py\n'+'\n'.join(f'{t:g} {c}' for t, c in L)+'\n')
