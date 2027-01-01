"""Writes scenes of the second film as scripts for the game: game/test/takeoff.txt, river.txt, landing.txt (the refuelling is hookup.txt). <venv python> game/test/make_scenes.py [sdr = into build/ and in normal colours], then for example python game/game.py test game/test/takeoff.txt 3840x1608 -> game/Saved/Test/takeoff/takeoff.mp4 (docs/film2.md, "The look")
Places on the airfield are given as in game/world/airfield.py: metres north along the runway from its middle, metres to the right (east), metres above it. The jet waits at 1,340 and takes off to the south; the wheels leave the ground near 890."""
import os, sys
G = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(G, 'world')); import land as W
def at(a, b, z): x, y = W.place(a, b); return f'{float(x):.2f} {float(y):.2f} {W.RW_Z+z:.2f}'
T0, WAIT = 2.4, 4.8; GO = T0+WAIT; LATER = round(GO+10.5-16.5, 2)          # the pilot opens the throttle against the brakes, lets go at GO and is off the ground 10.5 s later; the shots from the fly-past on were made for a take-off at 16.5 s
TAKEOFF = [(0, 'finest -'), (0, 'hud 0'), (0, 'humid 0'), (0, 'shutter .6'), (0, 'cabin 0'), (0, 'start 0'), (0, 'sun 214 7.5'), (0, 'grade 1'), (0, 'shafts 1'), (0, 'haze .010'), (0, 'expose .95'),
 # 1 straight from the front, very long lens: the whistle of the engine climbs
 (.3, f'stand {at(880, 2.2, 1.0)}  {at(1340, 0, 2.1)} 2.9'), (.3, f'glide {at(880, -1.6, 1.0)}  {at(1340, 0, 2.1)} 2.5 5'), (.8, 'film takeoff hdr'), (T0, f'takeoff {WAIT}'),
 # 2 the pilot; the sun stands in the visor
 (3.6, 'mount 1.9 8.6 1.35  0 2.45 .80  16'), (3.6, 'glide 1.3 8.7 1.32  0 2.45 .80  14 3'),
 # 3 the nose wheel: the jet strains against its brakes, the nose goes down
 (5.2, f'stand {at(1328.5, 4.6, .55)}  {at(1335.6, -.3, 1.0)} 34'), (5.2, f'glide {at(1329.1, 4.3, .5)}  {at(1335.6, -.3, .95)} 30 2'),
 # 4 behind it, against the sun: brakes off, the afterburner lights and it is gone
 (GO-.5, f'stand {at(1363, 6.2, .75)}  {at(1343, 0, 2.0)} 40'), (GO-.5, f'glide {at(1361.5, 5.2, .8)}  {at(1318, -4, 2.2)} 30 4.2'),
 # 5 low beside the main wheel
 (GO+3.2, 'mount 2.5 -5.4 -1.42  .45 2.4 -1.25  46'), (GO+3.2, 'glide 2.2 -5.0 -1.36  .45 2.4 -1.2  42 2.2')]+[(round(t+LATER, 2), c) for t, c in [
 # 6 from the sunny side: it comes from the left and roars past
 (12.1, f'track {at(1128, -26, 1.2)} 34'),
 # 7 what the pilot sees; it also stands between two shots in which the jet drives to different sides
 (13.95, 'inside 56'),
 # 8 against the sun: off the ground (in slow motion until 1 January 2027; the owner wants it at normal speed)
 (15.9, f'track {at(792, 25, .7)} 40'), (17.8, 'pause -'),
 # 9 the wheels fold
 (18.6, 'mount 2.9 -7.3 -2.9  .2 -3.1 -1.1  50'), (18.6, 'glide 2.4 -7.6 -2.6  .2 -2.8 -1.0  46 5'), (19.0, 'resume -'),
 # 10 away, into the light
 (22.6, 'outside 50'), (22.6, 'cam 16 3 1900'), (26.4, 'pause -'),
 # 11 the tanker, far ahead (a shot between the clouds before this one was cut by the owner)
 (26.5, 'sun 255 7'), (26.5, 'haze .012'), (31.8, 'behind 330 52'), (31.8, 'join -'), (31.8, 'outside 27'), (31.8, 'cam 10 -7 2700'), (33.8, 'resume -'),
 # 12 through the HUD
 (36.8, 'inside 30'), (36.8, 'look 0 4'), (40.2, 'film -'), (40.4, 'quit')]]
LOOK = [(0, 'finest -'), (0, 'hud 0'), (0, 'humid 0'), (0, 'grade 1'), (0, 'shafts 1'), (0, 'shutter .6'), (0, 'cabin 0')]
# the valley, fast: 24 m over the water at 250 m/s (faster or lower than that the AI pilot cannot follow the bends: test it first), wide lenses, cameras low over the water, short shots, the longest exposure
RIVER = LOOK+[(0, 'start 1'), (0, 'auto 24 250'), (0, 'sun 348 13'), (0, 'haze .012'), (0, 'expose 1.2'), (0, 'shutter 1'),
 (2.8, 'outside 78'), (2.8, 'cam 0 4 1250'), (3.2, 'film river hdr'), (5.3, 'pause -'),
 (5.6, 'track -254 -3434 33.9  58'), (5.9, 'resume -'), (7.5, 'pause -'),                             # just over the water: it comes, roars past, is gone
 (8.4, 'inside 60'), (8.6, 'resume -'), (10.6, 'pause -'),
 (11.2, 'mount 0 -7.4 -2.5  0 9 -1.5  88'), (11.4, 'resume -'), (13.4, 'pause -'),        # under the belly, forwards
 (16.9, 'track -456 -1168 22.9  58'), (17.1, 'resume -'), (18.6, 'pause -'),
 (19.8, 'outside 76'), (19.8, 'cam 12 2 1300'), (20.0, 'resume -'), (22.2, 'pause -'),
 (25.0, 'track 439 489 14.1  62'), (25.3, 'resume -'), (26.8, 'pause -'),
 (27.0, 'outside 66'), (27.0, 'cam 74 1 1450'), (27.2, 'resume -'), (28.9, 'pause -'),    # beside it
 (29.2, 'mount -5.6 -3.4 .9  -1.5 6 .1  80'), (29.4, 'resume -'), (31.2, 'pause -'),      # on the wing
 (33.0, 'inside 58'), (33.2, 'resume -'),
 (35.0, 'track -170 2769 3.1  26'), (35.0, 'glide -170 2769 3.1  0 0 0  62 1.1'),          # behind the bridge: between the pylons, straight at the camera; at normal speed (owner: "Shot 40 B")
 (35.55, 'climb 20'), (36.2, 'sun 2 9'), (36.6, 'inside 56'), (38.4, 'outside 52'), (38.4, 'cam 10 -2 1800'), (42, 'film -'), (42.2, 'quit')]          # up, straight into the sun
# dusk: the sun stands just behind the mountains in the west; seen from the east side the jet always goes to the right. It touches down 72.1 s after the start, near -1,190, and stays down from 73.6 s, near -1,070 (with the air brakes open; when the AI pilot lands differently, move the cameras along)
LANDING = LOOK+[(0, 'start 3'), (0, 'land -'), (0, 'sun 262 3'), (0, 'haze .006'), (0, 'expose 1.3'),
 (43, f'track {at(-1350, 1.5, 1.2)} 4'), (44, 'film landing hdr'), (48.5, 'pause -'),      # a light far away in the dark valley
 (59.5, 'inside 44'), (59.5, 'look 0 -7'), (60, 'resume -'), (63.6, 'pause -'),
 (65.0, f'track {at(-1560, 42, 1.0)} 36'), (65.4, 'resume -'), (68.4, 'pause -'),
 (70.6, f'track {at(-1190+118, 25, 1.1)} 9.5'), (70.6, 'expose 2.1'), (71.2, 'resume -'), (71.9, 'slow .4'), (72.85, 'slow 1'), (73.0, 'pause -'), (74, 'expose 1.3'),          # touchdown from the front with a long lens, as the real ones are filmed: behind the wheels the smoke catches the last light

 (75.0, f'track {at(-787, 46, .8)} 28'), (75.4, 'resume -'), (77.6, 'pause -'),
 (80.8, f'stand {at(-622, 5, 1.1)}  {at(-182, 0, 3.0)}  11'), (80.8, f'glide {at(-607, 2, 1.0)}  {at(-132, 0, 3.0)}  9 9'), (81.2, 'resume -'), (89.5, 'film -'), (89.7, 'quit')]
if __name__ == '__main__':
    sdr = 'sdr' in sys.argv
    for n, L in dict(takeoff=TAKEOFF, river=RIVER, landing=LANDING).items(): open(os.path.join(os.path.dirname(G), 'build', n+'_sdr.txt') if sdr else os.path.join(G, 'test', n+'.txt'), 'w', encoding='utf-8', newline='').write('# written by game/test/make_scenes.py\n'+'\n'.join(f'{t:g} {c}' for t, c in sorted(L, key=lambda q: q[0])).replace(' hdr', ' sdr' if sdr else ' hdr')+'\n')
