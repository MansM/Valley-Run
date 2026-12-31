"""Every number the model is built from, in metres and aircraft coordinates.

FS  fuselage station, + aft.   BL  butt line, + left.   WL  water line, + up.

Source tags used below (details in docs/REFERENCES.md):
  [N]  NASA 0.035-scale NKC-135 wind-tunnel report, NTRS 19780004068 (value / 0.035)
  [AF] USAF KC-135 fact sheet
  [P]  measured from public-domain / CC photographs, roughly +-0.2 m
  [B]  boom patent US4072283 and boom-operator training material
  [E]  engineering estimate chosen to look right; no source found
"""
import math

FT = 0.3048
SCALE = 0.035

# ---- overall ---------------------------------------------------------------
LENGTH = 41.53                      # [AF] 136 ft 3 in
SPAN = 39.88                        # [AF] 130 ft 10 in
HEIGHT = 12.70                      # [AF] 41 ft 8 in

# Model origin: quarter-chord of the wing MAC, on the centreline, at WL 208 in.
ORIGIN_FS = 0.7526 / SCALE          # [N] 21.503
ORIGIN_WL = 208 * 0.0254

FIN_TIP_WL = 0.52344 / SCALE        # [N] 14.955
GROUND_WL = FIN_TIP_WL - HEIGHT     # static ground line

# ---- fuselage --------------------------------------------------------------
# The NASA model (A-type airframe) has its nose at FS 3.302 (BS 130) and measures
# about 41.1 m to the stabiliser tips. The R is quoted at 41.53 m. Photographs show
# a longer stabiliser on the R, which moves the tips aft; the rest is taken up by
# moving the radome tip forward until tip-to-tip equals LENGTH.
STAB_SPAN = 13.25                   # [P]; the NASA model has 12.19
_ch = lambda s: 5.2829 + (2.4171 - 5.2829) * s / 6.096                         # [N] taper
STAB_TIP_TE_FS = (1.4077 / SCALE + (STAB_SPAN / 2 - 0.0940 / SCALE) * math.tan(math.radians(35))
                  + 0.75 * _ch(STAB_SPAN / 2))
NOSE_FS = STAB_TIP_TE_FS - LENGTH
TAIL_FS = 42.95                     # [N] body length 39.70 m from FS 3.302
FUS_R = 0.12800 / SCALE / 2         # [N] 144 in wide
FUS_TOP = 0.26848 / SCALE           # [N] WL 302 in
FUS_BOT = FUS_TOP - 0.1475 / SCALE  # [N] 166 in deep
FUS_WL_UP = FUS_TOP - FUS_R         # centre of the upper lobe

#            FS      top WL
TOP_LINE = [(NOSE_FS, 5.41), (NOSE_FS + 0.16, 5.74), (NOSE_FS + 0.36, 5.89), (3.70, 6.03), (4.10, 6.17),
            (4.45, 6.36), (4.98, 6.77), (5.87, 7.24), (6.98, 7.54), (8.09, 7.655),
            (9.20, FUS_TOP), (32.5, FUS_TOP), (35.0, 7.64), (38.0, 7.50),
            (40.0, 7.35), (41.5, 7.20), (TAIL_FS, 7.02)]                       # [P]
BOT_LINE = [(NOSE_FS, 5.41), (NOSE_FS + 0.16, 5.12), (NOSE_FS + 0.50, 4.91), (4.18, 4.58), (5.42, 4.13),
            (6.76, 3.74), (8.09, 3.53), (9.40, FUS_BOT), (27.5, FUS_BOT),
            (30.0, 3.60), (32.0, 3.85), (34.0, 4.20), (36.0, 4.60), (38.0, 5.00),
            (40.0, 5.40), (41.5, 5.72), (TAIL_FS, 6.02)]                       # [P]
HALF_W = [(NOSE_FS, 0.0), (NOSE_FS + 0.20, 0.31), (NOSE_FS + 0.50, 0.50), (3.98, 0.73), (5.15, 1.16),
          (6.37, 1.48), (7.60, 1.70), (8.80, 1.805), (10.0, FUS_R), (31.0, FUS_R),
          (33.0, 1.76), (35.0, 1.49), (37.4, 1.02), (40.0, 0.60), (41.9, 0.36),
          (TAIL_FS, 0.28)]                                                     # [P]
MID_LINE = [(NOSE_FS, 5.41), (4.18, 5.36), (6.0, 5.62), (9.0, FUS_WL_UP), (31.0, FUS_WL_UP),
            (36.0, 6.10), (40.0, 6.42), (TAIL_FS, 6.52)]
# 1 = true double-bubble section, 0 = plain ellipse
BUBBLE = [(NOSE_FS, 0.0), (5.5, 0.0), (9.5, 1.0), (29.0, 1.0), (35.0, 0.0), (TAIL_FS, 0.0)]
TAIL_CAP = 0.55                     # length of the rounded tail end

# ---- wing [N] --------------------------------------------------------------
WING = dict(
    semi=SPAN / 2, root_chord=0.3002 / SCALE, tip_chord=0.0996 / SCALE,
    qc_mac_fs=0.7526 / SCALE, qc_mac_bl=0.2842 / SCALE, qc_mac_wl=0.1798 / SCALE,
    sweep_qc=35.0, dihedral=7.0, incidence=2.0,
    tc_root=0.145, tc_tip=0.090, camber=0.014,                                 # [E]
    fillet_bl=3.9, fillet=1.5)                                                 # [P]

# ---- horizontal tail [N] ---------------------------------------------------
STAB = dict(
    semi=STAB_SPAN / 2, root_chord=_ch(0), tip_chord=_ch(STAB_SPAN / 2),
    qc_mac_fs=1.4077 / SCALE, qc_mac_bl=0.0940 / SCALE, qc_mac_wl=0.2428 / SCALE,
    sweep_qc=35.0, dihedral=7.0, incidence=0.0,
    tc_root=0.11, tc_tip=0.09, camber=-0.005, elevator=0.70)

# ---- fin [N], dorsal fillet [P] --------------------------------------------
FIN = dict(
    root_chord=0.2151 / SCALE, tip_chord=0.0772 / SCALE, span=0.2637 / SCALE,
    qc_mac_fs=1.3612 / SCALE, qc_mac_wl=0.3749 / SCALE, sweep_qc=31.0,
    tc_root=0.11, tc_tip=0.09, rudder=0.66, rudder_top=0.83,
    base_wl=6.95, dorsal_wl=8.60, dorsal=1.0, dorsal_ref_wl=7.62)               # [P]

# ---- movable surfaces: (BL inboard, BL outboard, hinge chord fraction) [P] --
SURFACES = dict(
    flap_ib=(3.95, 7.75, 0.74), aileron_ib=(7.80, 9.35, 0.78),
    flap_ob=(9.40, 13.45, 0.70), aileron_ob=(13.50, 18.40, 0.75))

# ---- CFM56-2 / F108 nacelles ----------------------------------------------
# BL [N]; inlet FS, WL and size [P]
ENGINES = {1: (13.843, 20.42, 4.45), 2: (8.001, 15.80, 3.94),
           3: (-8.001, 15.80, 3.94), 4: (-13.843, 20.42, 4.45)}
NAC_LEN = 3.85
NAC_RMAX = 1.03
FAN_BLADES = 44                     # CFM56-2

# ---- landing gear ----------------------------------------------------------
NOSE_GEAR = dict(fs=8.15, pivot_wl=4.30, tyre_r=0.48, tyre_w=0.28, track=0.62)  # [P]
MAIN_GEAR = dict(fs=22.40, bl=22.083 * FT / 2, pivot_wl=4.42, tyre_r=0.62,
                 tyre_w=0.42, track=0.88, axle=1.42)                            # track [E]

# ---- refuelling boom -------------------------------------------------------
BOOM = dict(
    pivot=(36.70, 0.0, 4.58),       # [P]
    stow_deg=-11.0,                 # [P] elevation when hoisted against the tail
    sheath=28.0 * FT,               # [B] pivot to end of the outer boom
    tube_stub=0.38,                 # nozzle showing beyond the sheath at 0 ft
    travel=18.5 * FT,               # [B] inner tube length
    ruddevator_at=7.45, rud_span=1.62, rud_chord=0.98, rud_dihedral=36.0)       # [P]

# Limits quoted for boom refuelling. Elevation is positive down from level.
ENVELOPE = dict(
    contact_elev=(20.0, 40.0), contact_azim=(-10.0, 10.0),                      # [B]
    contact_ext_ft=(6.1, 18.3),                                                 # [B]
    f16_min_elev=25.0,              # ARSAG 20-08-14R: F-16 upper limit 25 deg
    mech_elev=(-11.0, 50.0), mech_azim=(-30.0, 30.0),                           # ARSAG guidance
    ideal_elev=30.0, ideal_azim=0.0, ideal_ext_ft=12.2)                         # centre of envelope

# Telescoping-tube colours, by the extension (ft) at which each band sits at the
# sheath lip. Order from photographs; band edges inside the envelope are [E].
TUBE_BANDS = [(0.0, 6.1, 'bare'), (6.1, 7.6, 'red'), (7.6, 10.2, 'yellow'),
              (10.2, 14.2, 'green'), (14.2, 16.8, 'yellow'), (16.8, 18.5, 'red')]

# ---- receiver pilot director lights ---------------------------------------
# Two belly rows ahead of the wing. Port row = elevation, starboard = telescope.
PDL = dict(fs=(9.5, 15.3), bl=0.58, half_w=0.135)                               # [P]
# forward -> aft lens names
PDL_ELEV = ['U', 'UP_RED', 'UP_GRN', 'CENTRE', 'DN_GRN', 'DN_RED', 'D']
PDL_TELE = ['F', 'FWD_RED', 'FWD_GRN', 'CENTRE', 'AFT_GRN', 'AFT_RED', 'A']
BELLY_STRIPE = dict(fs=(10.3, 31.0), half_w=0.13)                               # [P]

SERIAL = '00135'                    # fictional tail number
