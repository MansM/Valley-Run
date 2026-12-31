# References and what came from each

| Source | Used for |
|---|---|
| NASA, *Static Aerodynamic Characteristics of a 0.035-Scale Model of a Modified NKC-135 Airplane at a Mach Number of 0.28*, 1977, [NTRS 19780004068](https://ntrs.nasa.gov/api/citations/19780004068/downloads/19780004068.pdf), Table 1 and Figure 2(a) | Wing, tail and fin planforms, sweeps, dihedral, incidence, body width and depth, fuselage top and fin tip water lines, engine butt lines. Model values divided by 0.035. |
| USAF fact sheet, [KC-135 Stratotanker](https://www.af.mil/About-Us/Fact-Sheets/Display/Article/977523/kc-135-stratotanker/) | Length 41.53 m, span 39.88 m, height 12.70 m, engine type. |
| [US 4,072,283](https://patents.google.com/patent/US4072283), *Aerial refueling boom articulation* | Boom about 27 ft retracted and 47 ft extended; azimuth above elevation pivot order. |
| [US 5,904,729](https://patents.google.com/patent/US5904729), *Automated director light system* | Director lights sit on the lower fuselage just ahead of the wing: port row elevation, starboard row telescope. |
| A-12 Utility Flight Manual (CIA reading room), KC-135 section | Elevation row has five coloured panels (green strip, green triangles, red triangles) plus lit D and U; a line on the belly marks the centre. |
| ARSAG 20-08-14R, [DTIC AD1048313](https://apps.dtic.mil/sti/pdfs/AD1048313.pdf) | F-16 upper elevation limit 25°; guidance of 50° down and ±30° azimuth for the free boom. |
| Public boom-operator study cards (StudyStack, Quizlet) | KC-135 contact limits 20–40° elevation, 6.1–18.3 ft, ±10°; boom 28 ft with an 18.5 ft inner tube. Weakest source here: confirm if exact limits matter. |

## Photographs measured (Wikimedia Commons, not redistributed here)

- *100 ARW KC-135R in the circuit at RAF Waddington (3470874011)*: underside plan view. Engine inlet stations, nacelle size,
  stabiliser span, director-light rows, belly stripe, boom position. The finished model outline was laid over this photo.
- *61-0306 KC-135R (11686387423)*: side view. Fuselage profile, cockpit, markings, gear stations, boom stow angle.
- *KC-135R Tennessee ANG head on view*: nose section, windows, nacelle heights.
- *KC-135R refueling ES-3A*: deployed boom, telescoping-tube colours.
- *Boeing KC-135R boom detail*, *CFM-56 engines on a KC-135R at Canberra Airport*, *Boeing KC-135R Stratotanker Rear MacDill
  AirFest*, *KC-135R (36832229626)*: ruddevators, pylons, tail, flaps.

## Where sources disagree or run out

- **Length.** The NASA model is an A-type airframe and measures about 41.1 m to the stabiliser tips. The R is quoted at 41.53 m.
  The underside photo shows a longer stabiliser than the NASA model, 13.25 m against 12.19 m. I used the longer span and moved
  the radome tip 0.23 m forward to reach the published length. The split between the two is an inference.
- **Airfoils.** The Boeing BAC 310/313 sections are named but not published as coordinates. NACA 4-digit shapes stand in,
  with estimated thickness of 14.5 % at the root and 9 % at the tip.
- **Director lights.** The layout is documented; which light comes on at which boom position is not in the sources I could read.
  The thresholds in `kc135/refuel.py` are playable choices.
- **Tube colour bands.** Order from photographs, band edges estimated within the contact limits.
- **Nacelle, pylon, gear and boom details** are measured from photographs, roughly ±0.2 m.
- **Serial 00135** is fictional and there are no unit markings.
