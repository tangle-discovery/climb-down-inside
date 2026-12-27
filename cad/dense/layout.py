"""The one shared layout. Millimetres. X along the shaft from cylinder 1 (driving end) to 14 (free end), Y toward the exhaust side, Z up, shaft axis at y = z = 0.
Main dimensions come from engine.json (published or measured there, each with its source). PORTS and ENVELOPES are ours: agreed places where one builder's work meets the next, "assumed" unless a comment says otherwise.
Seventeen files are built on these numbers: change one here and look at every neighbour. If two parts want the same place, the envelope decides."""
import json, math
from pathlib import Path
E = json.loads((Path(__file__).resolve().parents[2] / 'engine.json').read_text())
SCALE = E['geometry']['bore']['v'] / .96                                          # an engine of another bore is this one, everything times SCALE; the builders draw at 960 and cad/dense/export.py, run.py scale what they write
def v(k):
    g, n = k.split('.'); q = E[g][n]; return q['v'] * {'m': 1000.0, 'cm': 10.0}.get(q.get('u'), 1.0) / (SCALE if q.get('u') in ('m', 'cm', 'mm') else 1) if isinstance(q['v'], (int, float)) else q['v']
# ---- main dimensions
BORE, STROKE, ROD, PITCH, N = v('geometry.bore'), v('geometry.stroke'), v('geometry.rod_length'), v('geometry.pitch'), int(E['geometry']['cylinders']['v'])   # 960 2500 2880 1680 14
R, GEAR, GEAR_AFTER = STROKE / 2, v('geometry.gear_bay') or 910.0, int(v('geometry.gear_after_cyl')) or max(1, N // 2)   # below 8 cylinders the maker has no gear bay in the middle; ours keeps it, assumed
#                     # throw 1250; the gear bay of 910 sits between cylinders 7 and 8
def X(i): return PITCH * (i - 1) + (GEAR if i > GEAR_AFTER else 0)                # centre of cylinder i = 1..14: 0, 1680 ... 10080, 12670 ... 22750
CYL_X = [X(i) for i in range(1, N + 1)]
BEARING_X = sorted({X(i) + s * PITCH / 2 for i in range(1, N + 1) for s in (-1, 1)})   # 16 main bearings and girders: -840, 840 ... 9240, 10920?, 11830 ... 23590
GEAR_X = (X(GEAR_AFTER) + X(GEAR_AFTER + 1)) / 2                                                       # 11375: middle of the gear bay
X0, X1 = -2790, X(N) + 2174                                                            # driving end (flywheel face) and free end (damper face)
TURBOS = max(1, math.ceil(N * v('turbo.count_per_cylinder') - .05)); TURBO_X = [round((X(N) + PITCH) / TURBOS * (i + .5) - PITCH / 2) for i in range(TURBOS)]                                              # the four turbochargers, middle of each set (as in cad/parts/systems.py)
FREE, MID = X(N) - 22750, GEAR_X - 11375                                         # how far the free end and the gear bay moved from where they are on the 14
ORDER = E['running']['firing_order']['v']; ANGLE = {c: -360.0 * ORDER.index(c) / N for c in range(1, N + 1)}   # crank angle of each throw with cylinder 1 at the top
# ---- heights
Z = dict(pan=-2594, foot=-1800, tanktop=-1860, bed=400, col0=400, col1=4800, jacket0=4800, jacket1=7000, crosshead_tdc=4130, crosshead_bdc=1630, rod_foot_tdc=4510,
         crown_tdc=8595, crown_bdc=6095, port0=6069, port1=6239, liner0=5370, liner1=8601, liner_collar=8171, cover0=8601, cover1=9171, valve_seat=8768, cage1=10016, top=10948,
         gallery_low=250, gallery_mid=4230, gallery_mid_fuel=3840, gallery_top=7000, gallery_exhaust=9350)
def slider(th):
    """Crosshead height (mm, 0 at the top) and rod swing (degrees about X) th degrees after the top."""
    a = math.radians(th); s = R * math.sin(a) / ROD; return R * math.cos(a) + ROD * math.sqrt(1 - s * s) - R - ROD, -math.degrees(math.asin(s))
def lift(a):
    """How far the exhaust valve stands open, mm, `a` degrees after the top: opens at 121.5, shut again at 276 (engine.json gas_exchange, full load)."""
    a %= 360; o, c, to, tc = v('gas_exchange.valve_open'), 360 + v('gas_exchange.valve_close')[1][-1], v('gas_exchange.valve_open_time') * 612, v('gas_exchange.valve_close_time') * 612   # 102 rpm: 612 degrees a second
    u = min(1, max(0, (a - o) / to)) * min(1, max(0, (c - a) / tc)); return v('gas_exchange.valve_lift') * u * u * (3 - 2 * u)
KNEE = dict(P=(1400, 2965), e=(681, 69), low=960, up=590, x=0)                   # read off the maker's manual p194 to p197, +-15 mm: P fixed on the column, e = the joint on the connecting rod's piece, seen from the crosshead pin and turning with the rod
def knee(dz, sw):
    """(knee, joint on the rod) as (y, z) for a crosshead dz below its top and a rod swung sw degrees. The knee buckles upwards."""
    py, pz = KNEE['P']; a, b, (u0, w0) = KNEE['low'], KNEE['up'], KNEE['e']; q = math.radians(sw); ey, ez = u0 * math.cos(q) - w0 * math.sin(q), Z['crosshead_tdc'] + dz + u0 * math.sin(q) + w0 * math.cos(q)
    d = math.hypot(ey - py, ez - pz); k = (a * a - b * b + d * d) / (2 * d); h = math.sqrt(a * a - k * k); u, w = (ey - py) / d, (ez - pz) / d; return (py + k * u + h * w, pz + k * w - h * u), (ey, ez)
def motion(move, c, th):
    """4x4 (numpy) of what moves with cylinder or set c when cylinder 1 stands th degrees after its top. fixed, crank, piston, crosshead, con_rod, valve, rotor, lever_low, lever_up, and shaft (turns about the shaft with cylinder 1, for wheels)."""
    import numpy as np
    def rx(d): q = math.radians(d); m = np.eye(4); m[1:3, 1:3] = [[math.cos(q), -math.sin(q)], [math.sin(q), math.cos(q)]]; return m
    def at(y, z): m = np.eye(4); m[1, 3], m[2, 3] = y, z; return m
    move = {'knee_low': 'lever_low', 'knee_high': 'lever_up'}.get(move, move)
    if move == 'fixed': return np.eye(4)
    th = -th                                                            # ahead: the crank pin leaves the top toward the exhaust side, as on the maker's p005 and p014 (there the fuel side is on the left seen from the driving end; ours is on the right, so our engine is theirs in a mirror, and turns the other way round)
    if move == 'shaft': return rx(th)
    if move == 'rotor': p = PORTS['turbo_axis']; return at(p['y'], p['z']) @ rx(-th * 94) @ at(-p['y'], -p['z'])          # about 9600 a minute at 102: assumed, only for the look
    a = th - ANGLE[c]
    if move == 'crank': return rx(a)
    if move == 'valve': return at(0, -lift(-a))
    dz, sw = slider(a)
    if move in ('piston', 'crosshead'): return at(0, dz)
    if move == 'con_rod': return at(0, dz + Z['crosshead_tdc']) @ rx(sw) @ at(0, -Z['crosshead_tdc'])
    if move in ('lever_low', 'lever_up'):                                          # the two arms that carry oil to the crosshead: P fixed on the frame, E on the crosshead, knee between them
        (py, pz), (k0, e0), (k1, e1) = KNEE['P'], knee(0, slider(0)[1]), knee(dz, sw)
        if move == 'lever_low': return at(py, pz) @ rx(math.degrees(math.atan2(k1[1] - pz, k1[0] - py) - math.atan2(k0[1] - pz, k0[0] - py))) @ at(-py, -pz)
        return at(*e1) @ rx(math.degrees(math.atan2(k1[1] - e1[1], k1[0] - e1[0]) - math.atan2(k0[1] - e0[1], k0[0] - e0[0]))) @ at(-e0[0], -e0[1])
    raise SystemExit('no motion called ' + move)
def col_y(z): return 2010 + (1155 - 2010) * (z - 400) / 4400                     # half width of the A-frame's outer wall at height z
# ---- ENVELOPES: (x0, x1, y0, y1, z0, z1). per cylinder: x about the cylinder's middle; per bearing: about the girder's middle; per turbo: about TURBO_X
ENV = {
 'bedplate':   dict(per_bearing=(-234, 234, -2240, 2240, -1800, 400), pan=(-840, 840, -1420, 1420, -2594, -1800), whole=(-1984, 24100 + FREE, -2240, 2240, -2594, 400), thrust_bearing_x=-1750, side_chocks_to_y=2440),
 'frames':     dict(per_bearing=(-349, 349, -2098, 2098, 400, 4800), door=(-639, 639, 'col_y(z)', 'col_y(z)+130', 455, 2122), relief_valve_reach='exhaust side: drum of 1145 across, out to col_y(z) + 336 round z 1290'),
 'crankshaft': dict(whole=(-3280, 25047 + FREE, -2950, 2010, -2010, 2010), wheel=dict(x=(-2604, -2392), r=2010, pit=(-2800, -2300, -900, 900)), turning_gear=(-3280, -1900, -2950, -1920, -1780, 450), damper=dict(x=(24104 + FREE, 24595 + FREE), r=1842), end_cover=dict(x=(23821 + FREE, 24725 + FREE), r=1985)),   # maker's p005, p007, p010, p194; throws reach z -948..1745 at the top
 'running':    dict(per_cylinder=(-747, 747, -753, 753, 0, 4790), knee_levers=(-110, 110, 380, 1490, 2200, 4050)),                 # con rod, crosshead, shoes, guide rails, oil levers; at the top
 'jackets':    dict(per_cylinder=(-839, 839, -1155, 1155, 4800, 7000), liner=(-822, 822, -822, 822, 5370, 8604)),
 'pistons':    dict(per_cylinder=(-480, 480, -480, 480, 4300, 8595), gland=(-401, 401, -401, 401, 4710, 5205)),
 'covers':     dict(per_cylinder=(-825, 825, -910, 910, 7000, 9400)),
 'valves':     dict(per_cylinder=(-578, 578, -546, 714, 8807, 11100), headers='to y 1480, z 11500'),
 'fuel':       dict(rail_box=(-834, 834, -2820, -1205, 7000, 8510), cabinets=(-834, 834, -2820, -2626, 7000, 7690), whole=(-1240, 24000 + FREE, -2820, 700, 7000, 11100)),
 'supply':     dict(whole=(9900 + MID, 13500 + MID, -3400, -1300, 2900, 6900), shelf=(13500 + MID, 16700 + MID, -3300, -1420, 2700, 5900), gear_axis=(-2400, 3750)),   # one unit in front of the gear bay (GEAR_X = 11375), its drive wheel in the bay x 11030..11720; axis published (engine.json layout.gear_y, gear_z)
 'turbos':     dict(per_turbo=(-1900, 1900, 2900, 5400, 6950, 9700)),
 'air':        dict(receiver=(-1300, 24050 + FREE, 1155, 2600, 4824, 6950), cooler_per_turbo=(-1440, 1440, 2165, 5330, 2119, 6950), blowers=(2300, 20470, 1200, 2950, 6950, 8800)),   # maker's p005, p006, p040, manual p271 to p281: blowers and their suction boxes stand on the receiver
 'exhaust':    dict(whole=(-1300, 24050 + FREE, 700, 3480, 9000, 11700)),
 'galleries':  dict(whole=(-3600, 25900 + FREE, -5200, 6300, 200, 12200)),
 'pipework':   dict(whole=(-3400, 25800 + FREE, -4000, 6200, -1860, 9200)),
 'wiring':     dict(whole=(-3400, 25800 + FREE, -4000, 6200, -1000, 11500)),
 'room':       dict(whole=(-12000, 34000 + FREE, -14000, 14000, -2600, 19000))}
# ---- PORTS: where one builder's flange meets the next. (x, y, z), axis, outside diameter. local x for per-cylinder ports.
PORTS = {
 # structure
 'tie_rod':        dict(x=(0,), per='bearing', y=(-912, 912), z0=-2020, z1=7480, d=140, bore=186, nut_z=7340, owner='jackets'),      # ONE on each side of every girder, 16 pairs, through bedplate, frame and jacket; bedplate leaves the pocket and lower nut seat at z -1880
 'bed_to_frame':   dict(z=400, bolts='M48 every 210 along y = +-2056 and on the girder wings x = +-300, y +-1540 and +-1750', owner='frames'),
 'frame_to_jacket':dict(z=4800, bolts='M42 every 200 along y = +-1100', owner='jackets'),
 'holding_down':   dict(y=(-2150, 2150), z=-1800, d=56, bore=72, owner='bedplate'),                                                          # holes 90 from the edge, printed pitches
 'guide_rail':     dict(x=(-712, 712), y=(-400, 400), z0=1320, z1=4760, owner='running'),                                                  # the maker's p194: one plate about 100 thick welded into the column, no bolts, no shims
 # hot end
 'cover_studs':    dict(r=795, n=8, start=27, d=100, z0=7000, z1=9376, owner='covers'),                                                    # eight of M100 in pairs, waisted, from the jacket's top; hydraulic nuts on z 9171
 'cage_studs':     dict(x=(-454, 454), y=(0,), d=100, z0=8957, z1=10282, nut=(190, 91, 10016), owner='valves'),                                      # maker's p015: ONE stud M100 each side
 'injector':       dict(r=(462, 580), angles=(270, 30, 150), tilt=9, z_top=9425, owner='fuel'),                                           # tips at r 462; the cover leaves a tilted bore of 92
 'starting_valve': dict(angle=-45, r=480, z0=8689, z1=9439, d=190, owner='covers', note='air enters through a bore in the side of the cover (manual p183)'),
 'relief_valve':   dict(angle=225, owner='covers'),
 'indicator_cock': dict(angle=20, r=700, z=9171, owner='covers'),
 'valve_outlet':   dict(p=(0, 490, 9751), axis=(0, .766, .643), od=430, flange_od=696, bolts=(20, 'M20'), bolt_circle=620, owner='valves'),   # maker's p015: 620 is the bolt circle, 20 x M20 tapped; exhaust builder starts here with a bellows
 'exhaust_receiver': dict(y=2400, z=10426, r=1000, r_lagged=1070, owner='exhaust', header_pad='slot in the lagging at local x 475..645, angle 103..124 for the water header beam'),   # axis along X; measured on the maker's p006, +-10 mm
 'turbine_inlet':  dict(p=(-1230, 3777, 9092), axis=(0, .2588, -.9659), od=720, per='turbo', owner='exhaust'),                                # maker's p006: 15 degrees off upright, toward the turbocharger's shaft; flange r 450, 24 x M30 on r 412
 'turbine_outlet': dict(p=(-335, 4778, 9497), axis=(0, .5, .8660), od=1100, per='turbo', owner='turbos', goes_to='room, up to z 19000'),       # leans 30 degrees outward from upright, as the arrow on p006 shows, away from the drum
 'turbo_axis':     dict(y=4020, z=8184, along='x', per='turbo'),                                                                          # turbine toward the driving end (local -x), compressor toward the free end
 'turbo_oil_in':   dict(p=(355, 5405, 7560), axis=(0, 1, 0), od=89, per='turbo', owner='turbos'), 'turbo_oil_out': dict(p=(307, 5405, 7234), axis=(0, 1, 0), od=168, per='turbo', owner='turbos'), 'turbo_gas_drain': dict(p=(-331, 5405, 7165), axis=(0, 1, 0), od=60, per='turbo', owner='turbos'),   # turbos draws the flange pair, pipework goes on from there
 'turbo_signal':   dict(p=(1125, 5400, 7240), od=13, per='turbo', owner='wiring'),
 # air
 'scav_receiver':  dict(y=1700, z=5900, top=6950, wall_y=2595, bottom=4824, owner='air'),                                                                             # flat top, wall down to z 5974, sloping in to y 2055 z 5216; along X; per cylinder an opening 900 x 1100 in the jacket's side at y = 1155, z 5900
 'cooler':         dict(box=(-1230, 1230, 3457, 5330, 4400, 5355), casing=(-1230, 1230, 2165, 5330, 2119, 4400), separator=(-1200, 1200, 3237, 3603, 2245, 4160), per='turbo', owner='air'),
 'suction_box':    dict(x=(5040, 17710), half=830, y=(1520, 2615), z=(6950, 8790), owner='air', carries='the exhaust drum: saddle on top at z 8790 (manual p271 item 11)'),
 'air_down':       dict(p=(900, 4020, 6950), axis=(0, 0, -1), od=900, bolts=(24, 'M24'), per='turbo', owner='turbos'),                       # charge air from the compressor into the cooler
 # fuel side
 'fuel_rail':      dict(y=-1635, z=8090, od=228, along='x', owner='fuel'), 'servo_rail': dict(y=-2460, z=7850, od=273, along='x', owner='fuel'), 'control_oil_rail': dict(y=-1926, z=7950, od=60, along='x', owner='fuel'), 'rail_return': dict(y=-2136, z=7930, od=114, along='x', owner='fuel'),   # measured on the maker's p006, p086, p181, p348, +-20 mm
 'injection_pipes':dict(start=((-100, -1635, 8480), (0, -1635, 8480), (100, -1635, 8480)), od=34, owner='fuel'),                                 # maker's p181: outer two in a V past the valve, the middle one straight to the front injector
 'actuator_pipe':  dict(start=(0, -2460, 8590), end=(0, -268, 10833), od=75, od_shield=120, owner='fuel', block='the hydraulic oil connection from y -268 to -158 is the valves builder s; the pipe ends in it with a collar of 120'),
 # mains that run the length of the engine (pipework builder), and the stub on each cylinder that somebody else ends in a flange at that point
 'water_in':       dict(y=1290, z=8644, od=273, along='x', stub=dict(p=(0, 800, 7686), axis=(0, 1, 0), od=114), stub_owner='jackets'),                    # maker's p006, p027: both cooling water mains on the exhaust side; in at the top of the liner's water jacket
 'water_out':      dict(y=1327, z=11322, od=273, along='x', owner='valves', free_end=(23590 + FREE, 1327, 11322), held='one upright plate a cylinder at local x 560 on a beam from the exhaust drum (exhaust builder: a pad there)'),                                                     # out of the valve cage; water goes jacket, cover, cage, main. The step from cover to cage is settled between covers and valves
 'air_spring_air': dict(y=1068, z=11181, od=48, along='x', owner='valves', free_end=(23590 + FREE, 1068, 11181)), 'valve_leak_oil': dict(y=1296, z=9315, od=60, along='x', owner='valves', free_end=(23590 + FREE, 1296, 9315)),
 'start_air':      dict(y=-3213, z=6352, od=324, along='x', stub=dict(p=(658, -658, 8953), axis=(.7071, -.7071, 0), od=114), stub_owner='covers'),                     # maker's p024 to p034: under the top platform
 'oil_main':       dict(inside_pan=dict(y=885, z=-2250, od=168, along='x', owner='bedplate'), flanges=(dict(p=(-1905, 885, -2250), axis=(-1, 0, 0), od=168), dict(p=(23955 + FREE, 885, -2250), axis=(1, 0, 0), od=168)), stub_owner='bedplate'),   # the maker's drawings: the main bearing oil main runs inside the oil pan, with one branch up into every girder; pipework feeds the two end flanges. There is no outside main with stubs
 'oil_crosshead':  dict(y=1745, z=4313, od=168, along='x', stub=dict(p=(0, 1646, 3030), axis=(0, 1, 0), od=89), stub_owner='frames'),
 'oil_piston':     dict(main=dict(y=1993, z=3698, od=356), along='x', stub=dict(p=(0, 1646, 2832), axis=(0, 1, 0), od=60), stub_owner='frames'),                     # second inlet of the knee lever's bracket: piston cooling oil from the big main (p028, p030)
 'oil_drain':      dict(p=(600, 0, -2594), axis=(0, 0, -1), od=273, owner='bedplate', per='cylinder', every=3),
 'gland_drain':    dict(p=(420, -1155, 4930), axis=(0, -1, 0), od=60, owner='jackets'), 'scav_drain': dict(p=(560, -1155, 4930), axis=(0, -1, 0), od=89, owner='jackets'),   # to the drain main
 'drain_main':     dict(y=-1560, z=4520, od=168, along='x', owner='pipework'),
 'cylinder_oil':   dict(quills_z=7420, quills_r=800, n=10, distributors=dict(y=1200, z=(7120, 7330), n=2), owner='jackets'),                   # the maker's p175, p176, p284, p290: two solenoid distributors a cylinder on the exhaust side, a pressure main and a return main along the engine; no pump box
 'cooler_water':   dict(inlet=(1420, 4200, 4613), outlet=(1420, 4603, 5070), side=(-1, 1, -1, 1), axis=(1, 0, 0), od=273, per='turbo', stub_owner='air', mains=dict(y=5726, z=(3702, 3190), od=324)),   # x and axis times side[set]: both nozzles on one end face
 'mist_detector':  dict(y=-1720, z=3600, od=60, along='x', owner='wiring'),
 'cable_trays':    dict(rows=((-2700, 6750), (-2050, 3420), (2700, 3950)), dip='the row at y -2050 dives to z 2600 between x 9700 and 16900, under the supply unit and its shelf', w=300, along='x', owner='wiring'),                              # (y, z) of each tray
 'gallery_top':    dict(z=7000, fuel=(-4350, -1230), fuel_free_end=(-5050, -1230), exhaust=(2300, 6180)), 'gallery_mid': dict(z=4230, z_fuel=3840, fuel=(-4350, -1560), exhaust=(2150, 6180), cut_out=(9900 + MID, 16800 + MID, -3420, -1300)), 'gallery_low': dict(z=250, fuel=(-3300, -2420), note='ours, not in the drawings'),   # ends x -2450 and 25050, corners cut at 45 degrees (maker's p005 to p007); no gallery at z 9350
 'stairs':         dict(at=((-2700, -4300), (24900 + FREE, -4300)), owner='galleries')}
BOLTS = 'Rule for anything not given: flange bolts sit 1.5 to 2 bolt diameters from the edge, pitch 3.5 to 5 diameters; keep 1.2 x the nut across corners free for a spanner.'
