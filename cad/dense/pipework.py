"""Pipework: cooling water, lubricating oil, drains, starting air and fuel supply, with valves, strainers, pumps, gauges, brackets.
From the maker's sheets of the 11 cylinder engine of the same type (piping diagrams A7-02595, cross section A1-01430, starting air valve A5-11294): which side a main runs on, its nominal size, its flow, and the places of oil, starting air and cooler water mains, read off the section to about 30 mm.
Assumed: routes at both ends, brackets, wall thickness, bolt sizes, strainer and booster pumps, fuel lines along the engine.
At a neighbour's stub he owns one flange with its face at the port; this file brings gasket, mating flange and bolts."""
import inspect
from cad.dense.kit import *
P, CX, BX, TX = L.PORTS, L.CYL_X, L.BEARING_X, L.TURBO_X
GN, CG, ZN = 'steel_painted_green', 'cast_painted_green', 'steel_zinc'
def paint(name):
    """Colour of a pipe after what flows in it, read from its name."""
    for words, c in ((('drain', 'tundish', 'leak oil'), 'grey'), (('starting air', 'spring air', 'control air'), 'silver'), (('fuel',), 'olive'), (('water',), 'blue'), (('oil',), 'orange')):
        if any(w in name for w in words): return 'steel_painted_' + c
    return GN
BLUE, YEL, RED, WHT = 'steel_painted_blue', 'steel_painted_yellow', 'steel_painted_red', 'steel_painted_white'
DECK, C, T = -1860, 'cylinder', 'turbo'                                           # tank top beside the engine
wall = L.col_y; WT = math.atan2(855, 4400)                                       # lean of the frame's wall
FE, MD = L.FREE, L.MID                                                             # an engine of another length moves the free end and the gear bay
SIDE = [(-1, 1, -1, 1)[i % 4] for i in range(len(TX))] if 'side' not in P['cooler_water'] else [P['cooler_water']['side'][i % len(P['cooler_water']['side'])] for i in range(len(TX))]
SMALL = (62, 12, 47, 12, 4)                                                        # flange agreed for all pipes up to 60: radius, thickness, bolt circle, bolt, number
HX = (FE + 25050, FE + 25620)                                                      # the two pumps
TF, TFI, TFG = 13.5, 8.7, 8.7                                                      # half a flange pair of the turbochargers' builder

# ------------------------------------------------------------------ draw a fitting once, then only place it
STAMP, MARK = {}, 'steel_painted_beige'
def stamped(place, free):
    """For a fitting that is drawn only from the place `place(**its arguments)`: the first call draws it, every later one with the same sizes sets the same solids elsewhere, under its own name and colour. free: the arguments that make up the place."""
    free = set(free.split()) | {'K', 'name', 'per', 'mat'}
    def deco(fn):
        sig = inspect.signature(fn)
        def w(K, *a, **o):
            b = sig.bind(K, *a, **o); b.apply_defaults(); v = b.arguments; f = place(**v); key = fn.__name__ + repr([(q, r) for q, r in v.items() if q not in free])
            if key not in STAMP: k = Kit('@'); k.bolts = functools.partial(light_bolts, k); u = {**v, 'K': k, 'name': '@'}; 'mat' in v and u.update(mat=MARK); STAMP[key] = (f.inverse(), k.rows, fn(**u))
            back, rows, out = STAMP[key]; m = f * back; c = v.get('mat') or paint(v['name'])
            for r in rows.values(): K.add(r['name'].replace('@', v['name']).strip(), r['solid'], c if r['mat'] == MARK else r['mat'], [m * q for q in r['at']], v.get('per', 'engine'), 'fixed', r['fast'], r['fine'])
            return out
        return w
    return deco
@memo
def hexagon(d, h, l=0):
    """Nut, or bolt head with its shank of length l, with flat chamfers: a third of the kit's triangles."""
    r = across(d) / 2; s = extrude(RegularPolygon(r, 6, major_radius=False), h * .82) + Pos(0, 0, h * .82) * extrude(RegularPolygon(r, 6, major_radius=False), h * .18, taper=30); return s + Pos(0, 0, -l) * extrude(RegularPolygon(d / 2, 9), l + 1) if l else s
def hex_nut(d, h=None): return hexagon(round(d, 1), round(h or d * .8, 1))
def hex_bolt(d, l): return hexagon(d, round(d * .65, 1), round(l, 1))
@memo
def washer(d, t=None): t = t or max(1.5, d * .16); return extrude(RegularPolygon(d, 14), t)
def light_bolts(k, at, d, grip, nut=True, per='engine', mat='steel_zinc', name='', move='fixed', under=True):
    n = (name + ' ') if name else ''; w = max(1.5, d * .16); up = [a * Pos(0, 0, w) * Rot(0, 0, 17 * (i % 4)) for i, a in enumerate(at)]; k.add(n + f'bolt M{d:g}', hex_bolt(d, grip + d * (1.5 if nut else 1.2)), mat, up, per, move, True); k.add(n + f'washer {d:g}', washer(d), mat, at, per, move, True)
    if nut: k.add(n + f'nut M{d:g}', hex_nut(d), mat, [a * Pos(0, 0, -grip - w) * Rot(180, 0, 13 * (i % 5)) for i, a in enumerate(at)], per, move, True); under and k.add(n + f'washer {d:g}', washer(d), mat, [a * Pos(0, 0, -grip - w) for a in at], per, move, True)

# ------------------------------------------------------------------ sizes and small solids
def flk(od):
    """The kit's flange rule, for faces made with it."""
    r = od * .5 + max(22, od * .32); d = 12 if od < 60 else 16 if od < 160 else 20 if od < 260 else 24 if od < 450 else 30
    return r, max(12, min(32, od * .1)), r - d * 1.15, d, 4 if od < 100 else 8 if od < 220 else 12 if od < 400 else 16
def fl(od):
    """Flange size: radius, thickness, bolt circle, bolt, number. The bolts always clear the pipe and its weld."""
    r, t, rb, d, n = flk(od); rb = max(rb, od / 2 + 7 + d); return max(r, rb + d * 1.15), t, rb, d, n
def wt(od): return max(2.6, od * .055)
@memo
def hollow(od, l, holes=()):
    """Straight pipe along +X from 0 to l; holes [(x, radius, turn about X from straight up)] where branches leave."""
    s = Rot(0, 90, 0) * tube(od / 2 - wt(od), od / 2, 0, l)
    for x, r, a in holes: s -= Rot(a, 0, 0) * cyl(r, 0, od, x)
    return s
@memo
def seam(od): return rev([(od / 2 + .1, -7), (od / 2 + 5.5, -1), (od / 2 + 5.5, 1), (od / 2 + .1, 7)])
@memo
def flng(od): r, t, rb, d, n = fl(od); return flange_disc(od + 2.4, r, t, n, rb, d)
def leg(od): return od / 2 + (6 if od < 80 else 8 if od < 200 else 10) + .8
@memo
def ubolt(od, l):
    """U bolt over a pipe that lies along X; legs end at z = -l."""
    w = 6 if od < 80 else 8 if od < 200 else 10; R = leg(od); e = Wire([Line((0, -R, -l), (0, -R, 0)), ThreePointArc((0, -R, 0), (0, 0, R), (0, R, 0)), Line((0, R, 0), (0, R, -l))]); return sweep(Plane(origin=(0, -R, -l), z_dir=(0, 0, 1)) * RegularPolygon(w, 10), e)
@memo
def reducer(a, b, l): return rev([(a / 2 - wt(a), 0), (a / 2, 0), (b / 2, l), (b / 2 - wt(b), l)])
@memo
def orifice_tab(r, rb, d): return disc(rb - d * .7, 5, r) + box(-16, 16, rb - d, rb + 110, 0, 5)
@memo
def label(t, h=30): return extrude(Text(t, h, align=(Align.CENTER, Align.CENTER)), .6)

# ------------------------------------------------------------------ joints and lines
@stamped(lambda p, axis, **_: frame(p, axis), 'p axis')
def joint(K, p, axis, od, name, per='engine', mat=None, blind=False, plate_=False):
    """Two flanges slipped over the pipe ends, gasket, bolts, weld at the back. plate_: a measuring orifice between them."""
    mat = mat or paint(name)
    r, t, rb, d, n = fl(od); f = frame(p, axis); b = Rot(180, 0, 0); g = 5.5 if plate_ else 1.5
    K.add(name + ' flange', flng(od), mat, [f * Pos(0, 0, g)] + ([] if blind else [f * b * Pos(0, 0, g)]), per); K.add(name + ' flange weld', seam(od), mat, [f * Pos(0, 0, g + t + 5)] + ([] if blind else [f * b * Pos(0, 0, g + t + 5)]), per, fast=True)
    if blind: K.add(name + ' blind flange', flange_disc(0, r, t, n, rb, d), mat, f * b * Pos(0, 0, g), per)
    K.add(name + ' gasket', tube(od * .5, rb - d * .7, -1.5, 1.5), 'gasket', [f * Pos(0, 0, 4), f * Pos(0, 0, -4)] if plate_ else f, per)
    if plate_: K.add(name + ' orifice plate', orifice_tab(od * .3, rb, d), 'stainless', f * Pos(0, 0, -2.5) * Rot(0, 0, 180 / n), per)
    K.bolts([f * a * Pos(0, 0, t + g) for a in ring(n, rb)], d, 2 * t + 2 * g, True, per, ZN, name)
def main_run(K, name, p, q, od, cuts, holes=(), blind=(False, False), mat=None):
    """A straight main from p to q in flanged lengths. cuts: true x of the joints; holes: [(true x, radius, turn)]; blind: a blind flange at that end."""
    mat = mat or paint(name)
    p, q = Vector(*p), Vector(*q); u = (q - p).normalized(); at = lambda x: p + u * ((x - p.X) / u.X); xs = [p.X] + sorted(cuts, reverse=q.X < p.X) + [q.X]; s = 1 if u.X > 0 else -1
    for i, (a, b) in enumerate(zip(xs, xs[1:])):
        i0 = 3 if i or blind[0] else 0; i1 = 3 if i < len(xs) - 2 or blind[1] else 0; l = round((at(b) - at(a)).length - i0 - i1, 1); o = at(a) + u * i0; hs = tuple((round((at(x) - o).length, 1), r, t * s) for x, r, t in holes if min(a, b) < x < max(a, b))
        K.add(name + ' main', hollow(od, l, hs), mat, Location(Plane(origin=tuple(o), x_dir=tuple(u), z_dir=tuple((Vector(0, 0, 1) - u * u.Z).normalized()))))
    for x in xs[1:-1]: joint(K, at(x), u, od, name + ' main', mat=mat)
    if blind[0]: joint(K, p, u, od, name + ' main end', mat=mat, blind=True)
    if blind[1]: joint(K, q, u * -1, od, name + ' main end', mat=mat, blind=True)
    return at
@stamped(lambda p, axis, **_: frame(p, axis), 'p axis')
def set_on(K, p, axis, od, name, per='engine', mat=None): K.add(name + ' branch weld', seam(od), mat or paint(name), frame(p, axis), per, fast=True)

# ------------------------------------------------------------------ valves and small fittings
@stamped(lambda p, out, stem, **_: frame(p, out, stem), 'p out stem')
def wafer(K, p, out, od, stem, name, per='engine', gear=False, turn=180, own=False, mat=None):
    """Butterfly valve clamped between a flange face at p and my flange behind it: body, seat, disc, shaft, lever on a notched plate or worm gear with handwheel. own: the flange at p is mine too. Gives back where my pipe begins."""
    mat = mat or paint(name)
    r, t, rb, d, n = fl(od); w = max(46, round(od * .3)); ri = od * .47; ro = rb - d * .72; f = frame(p, out, stem); g = 6 + w; hs = r + (46 if gear else 24)     # local x is the stem
    K.add(name + ' valve gasket', tube(od * .5, ro, 0, 3), 'gasket', [f, f * Pos(0, 0, 3 + w)], per)
    body = tube(ri + 4, ro, 0, w) + Pos(ro - 4, 0, w / 2) * Rot(0, 90, 0) * cyl(w * .36, 0, hs - ro) + Pos(hs, 0, w / 2) * Rot(0, 90, 0) * cyl(w * .6, -10, 0) - Pos(0, 0, w / 2) * Rot(0, 90, 0) * cyl(w * .16, 0, hs + 5); K.add(name + ' butterfly valve body', body, mat, f * Pos(0, 0, 3), per); K.add(name + ' valve seat', tube(ri, ri + 3.9, 1, w - 1), 'rubber', f * Pos(0, 0, 3), per)
    K.add(name + ' valve disc', Pos(0, 0, 3 + w / 2) * (Rot(68, 0, 0) * (rev([(0, -w * .13), (ri * .7, -w * .1), (ri - 3, -3), (ri - 3, 3), (ri * .7, w * .1), (0, w * .13)]) + Rot(0, 90, 0) * Cylinder(w * .2, ri * 1.4))), 'bronze', f, per)
    K.add(name + ' valve shaft', Pos(0, 0, 3 + w / 2) * Rot(0, 90, 0) * cyl(w * .149, ri * .71, hs + (80 if gear else 30)), 'stainless', f, per, fast=True); K.add(name + ' flange', flng(od), mat, [f * Pos(0, 0, g)] + ([f * Rot(180, 0, 0)] if own else []), per); K.add(name + ' flange weld', seam(od), mat, [f * Pos(0, 0, g + t + 5)] + ([f * Rot(180, 0, 0) * Pos(0, 0, t + 5)] if own else []), per, fast=True)
    K.bolts([f * a * Pos(0, 0, g + t) for a in ring(n, rb)], d, 2 * t + g, True, per, ZN, name); q = f * Pos(hs, 0, 3 + w / 2) * Rot(0, 90, 0)                        # q: z out along the stem
    if gear:
        K.add(name + ' gear box', soft(box(-62, 62, -75, 95, 0, 74), 12) + cyl(50, 74, 84) - cyl(w * .152, -1, 85), 'cast_painted_grey', q, per); K.add(name + ' gear pointer', cyl(30, 84, 90) + box(-5, 5, 0, 44, 84, 90) - cyl(w * .152, 80, 95), RED, q, per); K.add(name + ' gear cover screw', cap_bolt(8, 20), ZN, [q * Pos(a, b, 74) for a in (-48, 48) for b in (-60, 80)], per, fast=True)
        hw = max(90, od * .5); K.add(name + ' handwheel shaft', Pos(0, 62, 37) * Rot(0, 90, 0) * cyl(11, 62, 196), 'steel_ground', q, per, fast=True); K.add(name + ' handwheel', handwheel(hw), 'cast_painted_red', q * Pos(182, 62, 37) * Rot(0, 90, 0), per, fast=True); K.add(name + ' wheel nut', hex_nut(20), ZN, q * Pos(182 + hw * .15, 62, 37) * Rot(0, 90, 0), per, fast=True)
    else:
        K.add(name + ' notch plate', disc(58, 5, w * .16, [(48 * math.cos(math.radians(a)), 48 * math.sin(math.radians(a)), 7) for a in range(0, 100, 12)]), ZN, q * Rot(0, 0, turn), per); K.add(name + ' lever', Pos(0, 0, 6) * (cyl(18, 0, 18) + box(0, 230, -9, 9, 2, 10) + Pos(230, 0, 6) * Sphere(13)) - cyl(w * .152, 0, 40), RED, q * Rot(0, 0, turn + 24), per); K.add(name + ' lever screw', cap_bolt(8, 20), ZN, q * Pos(0, 0, 30), per, fast=True); K.add(name + ' lever lock pin', cyl(3.3, -8, 30), 'steel_bright', q * Rot(0, 0, turn + 24) * Pos(48, 0, 0), per, fast=True)
    return g + 2
@stamped(lambda p, axis, lever, **_: frame(p, axis, lever), 'p axis lever')
def cock(K, p, axis, od, lever, name, per='engine', turn=20):
    """Ball cock with screwed ends in a pipe that is parted by 2.6 x od at p; a red lever. Gives back half its length."""
    f = frame(p, axis, lever); R = od / 2; h = od * 1.15; K.add(name + ' cock body', Sphere(R * 1.6) + cyl(R * 1.35, -h, h) + Rot(0, 90, 0) * cyl(R * .8, 0, R * 2.1) - cyl(R * .78, -h - 1, h + 1) - Sphere(R * 1.18) - Rot(0, 90, 0) * cyl(R * .34, 0, R * 3), 'brass', f, per); K.add(name + ' cock ball', Sphere(R * 1.15) - cyl(R * .74, -od, od), 'chrome', f, per); K.add(name + ' cock union', hex_nut(od, od * .42), 'brass', [f * Pos(0, 0, h), f * Rot(180, 0, 0) * Pos(0, 0, h)], per, fast=True)
    K.add(name + ' cock spindle', Rot(0, 90, 0) * cyl(R * .33, R * 1.16, R * 2.8 + 6), 'stainless', f, per); K.add(name + ' cock lever', Pos(R * 2.12, 0, 0) * Rot(turn, 0, 0) * (box(0, max(4, R * .3), -R * .5, R * .5, -R * .6, od * 3.2) + Rot(0, 90, 0) * cyl(R * .7, 0, R * .5) - Rot(0, 90, 0) * cyl(R * .35, -1, R)), RED, f, per); K.add(name + ' cock lever nut', hex_nut(8), ZN, f * Pos(R * 2.62 + 1, 0, 0) * Rot(0, 90, 0), per, fast=True); return h
@stamped(lambda p, axis, **_: frame(p, axis), 'p axis')
def band(K, p, axis, od, mat, name, per='engine', w=110): K.add(name + ' colour band', tube(od / 2 + .4, od / 2 + 1.4, -w / 2, w / 2), mat, frame(p, axis), per, fast=True)
def tag(K, p, face, text, od, axis=(1, 0, 0), w=300):
    """Label on two feet, strapped to the pipe; p on the pipe's axis, face: where the reader stands."""
    f = frame(p, face, axis); R = od / 2; K.add('label plate', plate(w, 62, 3, 6), WHT, f * Pos(0, 0, R + 14)); K.add('label foot', box(-9, 9, -16, 16, R + 1.6, R + 14), ZN, [f * Pos(s * w * .36, 0, 0) for s in (1, -1)]); K.add('label strap', Rot(0, 90, 0) * tube(R + .4, R + 1.6, -8, 8), 'stainless', [f * Pos(s * w * .36, 0, 0) for s in (1, -1)], fast=True); K.add('label text ' + text, label(text), 'steel_painted_black', f * Pos(0, 0, R + 17), fast=True)

@stamped(lambda p, axis, **_: frame(p, axis), 'p axis')
def dial(K, p, axis, l=200, per='engine', name=''): K.thermometer(p, axis, l, per, name)
@stamped(lambda p, face, **_: frame(p, face), 'p face')
def meter(K, p, face, d, name, per='engine'): K.gauge(p, face, d, per, name)
@stamped(lambda p, to, axis, **_: frame(p, tuple(-Vector(*to)), axis), 'p to axis')
def grip(K, p, axis, od, to, off, name, per='engine'): K.clamp(p, axis, od, to, off, per, name, mat=GN)

# ------------------------------------------------------------------ holding the pipes
@stamped(lambda p, to, axis, **_: frame(p, tuple(-Vector(*to)), axis), 'p to axis')
def saddle(K, p, od, name, per='engine', to=(0, 0, -1), axis=(1, 0, 0), t=14, roll=0):
    """U bolt over a sliding pad on a plate: the plate's near face lies od/2 + 10 from the pipe's axis, t thick."""
    f = frame(p, tuple(-Vector(*to)), axis); a = od / 2 + 10; w = 6 if od < 80 else 8 if od < 200 else 10; R = leg(od); d = 2 * w; w2 = max(1.5, d * .16)
    K.add(name + ' U bolt', ubolt(od, a + t + d * 2), ZN, f, per, fast=True); K.add(name + ' sliding pad', box(-60, 60, -od * .3, od * .3, -a, -od * .36) - Rot(0, 90, 0) * Cylinder(od / 2 + .6, 200), 'stainless', f, per)
    at = [f * Pos(0, s * R, 0) for s in (1, -1)]; K.add(f'washer {d}', washer(d), ZN, [q * Pos(0, 0, -a - t - w2) for q in at], per, fast=True); K.add(name + f' nut M{d}', hex_nut(d), ZN, [q * Pos(0, 0, -a - t - w2 - d * .8) for q in at] + [q * Pos(0, 0, -a) for q in at], per, fast=True)
@stamped(lambda x, **_: Pos(x, 0, 0), 'x')
def bracket(K, x, wl, tip, top, depth, name, per, seats=(), w=150, t=14):
    """Welded wall bracket: back plate on the wall (a function y of z), shelf out to y = tip with its upper face at z = top, two gussets, four wall bolts. seats: [(y, od)] of the U bolts through the shelf."""
    s = 1 if tip > 0 else -1; z0 = top - depth; q = Pos(x, 0, 0); b = 14 * s; W = lambda z: wl(z) * s; zu = top + 60; zl = z0 - 20
    K.add(name + ' bracket back plate', lift([(W(zl), zl), (W(zl) + b, zl), (W(zu) + b, zu), (W(zu), zu)], -w / 2 - 28, w / 2 + 28), GN, q, per); hol = [(0, y + e * leg(o), 2 * (6 if o < 80 else 8 if o < 200 else 10) + 3) for y, o in seats for e in (1, -1)]
    y0 = W(top - t) + b + .3 * s; sh = box(-w / 2, w / 2, min(y0, tip), max(y0, tip), top - t, top)
    for a, y, d in hol: sh -= cyl(d / 2, top - 40, top + 10, a, y)
    K.add(name + ' bracket shelf', sh, GN, q, per); e = lambda z: W(z) + b + .3 * s; K.add(name + ' bracket gusset', lift([(e(z0), z0), (e(z0) + 34 * s, z0), (tip - 20 * s, top - t - 26), (tip - 20 * s, top - t - .2), (e(top - t), top - t - .2)], -5, 5), GN, [q * Pos(a, 0, 0) for a in (-w * .36, w * .36)], per)
    an = math.atan2(abs(W(top)) - abs(W(z0)), depth); K.bolts([q * frame((a, W(z) + b, z), (0, s * math.cos(an), -math.sin(an))) for a in (-w / 2 - 12, w / 2 + 12) for z in (z0 + 12, top + 36)], 16, 14, False, per, ZN, name + ' bracket')
    K.add(name + ' bracket weld', lift([(y0, top), (y0 + 8 * s, top), (y0, top + 8)], -w / 2, w / 2), GN, q, per)
@stamped(lambda x, y, **_: Pos(x, y, DECK), 'x y')
def sleeve(K, x, y, od, name):
    """Where a pipe leaves through the tank top: bolted ring, coaming, rubber boot, two hose bands."""
    q = Pos(x, y, DECK); r = od / 2; K.add(name + ' deck ring', disc(r + 95, 12, r + 8, [(math.cos(math.radians(a)) * (r + 72), math.sin(math.radians(a)) * (r + 72), 18) for a in range(0, 360, 45)]), GN, q); K.bolts([q * a * Pos(0, 0, 12) for a in ring(8, r + 72)], 16, 12, False, 'engine', ZN, name + ' deck ring')
    K.add(name + ' deck sleeve', tube(r + 10, r + 18, 12, 90), GN, q); K.add(name + ' deck boot', rev([(r + 18.2, 60), (r + 24, 60), (r + 24, 95), (r + 6, 150), (r + 6, 190), (r + .4, 190), (r + .4, 146), (r + 18.2, 92)]), 'rubber', q); K.add(name + ' boot band', tube(r + 24.2, r + 26, 68, 82), 'stainless', q); K.add(name + ' boot band', tube(r + 6.2, r + 8, 162, 176), 'stainless', q)
def rack(K, x0, x1, y, zs, posts, name):
    """Upright pipe rack: channels along the engine whose faces look away from it at y, on posts from the tank top."""
    s = 1 if y > 0 else -1; a, b = y - 14 * s, y - 56 * s
    for z in zs: K.add(name + ' rack channel', box(x0, x1, min(a, y), max(a, y), z - 60, z + 60) + box(x0, x1, min(a, b), max(a, b), z + 50, z + 60) + box(x0, x1, min(a, b), max(a, b), z - 60, z - 50), GN)
    for x in posts: K.add(name + ' rack post', box(x - 40, x + 40, min(b, b - 8 * s) - 0, max(b, b - 8 * s), DECK + 16, max(zs) + 60) + box(x - 40, x - 32, min(a - .2 * s, b), max(a - .2 * s, b), DECK + 16, min(zs) - 62) + box(x + 32, x + 40, min(a - .2 * s, b), max(a - .2 * s, b), DECK + 16, min(zs) - 62), GN); K.add(name + ' rack post foot', Pos(x, y - 36 * s, DECK) * plate(180, 160, 16, 8), GN); K.bolts([Pos(x + c, y - 36 * s + e, DECK + 16) for c in (-70, 70) for e in (-60, 60)], 16, 16, False, 'engine', ZN, name + ' rack post')
def on_rack(K, x, yf, od, zs, name):
    """A pipe standing against the rack face yf: U bolts at every channel. Gives back its y."""
    s = 1 if yf > 0 else -1; y = yf + s * (od / 2 + 10); [saddle(K, (x, y, z), od, name, to=(0, -s, 0), axis=(0, 0, 1)) for z in zs]; return y

RF, RE = -2070, 2066; ZR = (-1250, -250, 800, 1750)                                # faces of the two pipe racks at the free end, clear of the drum cover, and their channels

# ------------------------------------------------------------------ cooling water
@stamped(lambda p, out, **_: frame(p, out), 'p out')
def half(K, p, out, od, name, per='engine', mat=None, nut=True, deep=14, spec=None, start=0):
    """My flange on a neighbour's face at p; `out` looks away from him. spec: his flange (radius, thickness, bolt circle, bolt, number), else the kit's rule. nut=False: screws into his casting. Gives back where my pipe begins."""
    mat = mat or paint(name)
    r, t, rb, d, n = spec or (SMALL if od <= 61 else flk(od)); f = frame(p, out); q = ring(n, rb, start); K.add(name + ' flange', flange_disc(od + 2.4, r, t, n, rb, d), mat, f * Pos(0, 0, 3) * Rot(0, 0, start), per); K.add(name + ' gasket', tube(od * .5, rb - d * .7, 0, 3), 'gasket', f, per); K.add(name + ' flange weld', seam(od), mat, f * Pos(0, 0, 3 + t + 5), per, fast=True)
    if nut: K.bolts([f * a * Pos(0, 0, 3 + t) for a in q], d, 2 * t + 3, True, per, ZN, name)
    else: w = d * .16; K.add(name + f' screw M{d}', hex_bolt(d, t + 3 + w + deep), ZN, [f * a * Pos(0, 0, 3 + t + w) for a in q], per, fast=True); K.add(name + f' washer {d}', washer(d), ZN, [f * a * Pos(0, 0, 3 + t) for a in q], per, fast=True)
    return 5
def route(pts, radius):
    """Line through pts with round corners; an end leg may be used up to its end, a middle leg to its half."""
    v = [Vector(*p) for p in pts]; legs = [(b - a).length for a, b in zip(v, v[1:])]; out = []; last = v[0]; m = len(v) - 1
    for i in range(1, m):
        a, b = (v[i] - v[i - 1]).normalized(), (v[i + 1] - v[i]).normalized(); c = max(-1, min(1, a.dot(b)))
        if c > .9999: continue
        k = math.tan(math.acos(c) / 2); t = min(radius * k, legs[i - 1] * (.97 if i == 1 else .49), legs[i] * (.97 if i == m - 1 else .49)); rr = t / k; p, q = v[i] - a * t, v[i] + b * t; h = v[i] + (b - a).normalized() * (math.hypot(rr, t) - rr)
        if (p - last).length > 1e-3: out.append(Line(last, p))
        out.append(ThreePointArc(p, h, q)); last = q
    if (v[-1] - last).length > 1e-3: out.append(Line(last, v[-1]))
    return Wire(out) if len(out) > 1 else out[0]
def bent(pts, od, r, wall):
    w = route(pts, r); pl = Plane(origin=tuple(pts[0]), z_dir=tuple(Vector(*pts[1]) - Vector(*pts[0]))); return sweep(pl * (Circle(od / 2) - (Circle(od / 2 - wall) if od > 200 else RegularPolygon(od / 2 - wall, 12))), w)
def line(K, name, pts, od, r=None, per='engine', mat=None, trim=(0, 0), at=None):
    """A pipe through pts. A point with a fourth number 1 is a flange joint (2: with an orifice plate): the pipe is really parted there. trim: how far the ends stop short."""
    mat = mat or paint(name)
    segs, cur = [], [Vector(*pts[0][:3])]
    for q in pts[1:]:
        v = Vector(*q[:3]); cur.append(v)
        if len(q) > 3: segs.append((cur, q[3])); cur = [v]
    if len(cur) > 1: segs.append((cur, 0))
    for i, (s, kind) in enumerate(segs):
        a = 3 if i else trim[0]; b = 3 if kind else trim[1] if i == len(segs) - 1 else 0; s = list(s); s[0] = s[0] + (s[1] - s[0]).normalized() * a; s[-1] = s[-1] - (s[-1] - s[-2]).normalized() * b
        K.add(name + ' pipe', bent([tuple(v) for v in s], od, r or od * 1.5, wt(od)), mat, None, per)
        if kind: joint(K, segs[i][0][-1], (segs[i][0][-1] - segs[i][0][-2]).normalized(), od, name, per, mat, plate_=kind == 2)
def cuts(a, b, busy, step=3400):
    """Where a long main is parted: about every `step`, away from the places in busy [(x, half width)]."""
    out, x = [], a + step
    while x < b - 1100:
        c = min((x + d for d in range(-1000, 1001, 25) if all(abs(x + d - q) > w for q, w in busy)), key=lambda v: abs(v - x), default=x); out.append(c); x = c + step
    return out
@stamped(lambda x, **_: Pos(x, 0, 0), 'x')
def stand(K, x, ys, top, name, along='x', w=None):
    """Low stand on the tank top: two posts, a cross channel whose upper face lies at z = top, for pipes at ys = [(y, od)] that run along the engine."""
    a, b = min(y - o / 2 for y, o in ys) - 70, max(y + o / 2 for y, o in ys) + 70; q = Pos(x, 0, 0); s = box(-50, 50, a, b, top - 12, top) + box(-50, -40, a, b, top - 70, top) + box(40, 50, a, b, top - 70, top)
    for y, o in ys:
        for e in (1, -1): s -= cyl((6 if o < 80 else 8 if o < 200 else 10) + 1.5, top - 40, top + 10, 0, y + e * leg(o))
    K.add(name + ' stand beam', s, GN, q); K.add(name + ' stand post', box(-34, 34, -34, 34, DECK + 14, top - 70.2) - box(-28, 28, -28, 28, DECK + 13, top - 60), GN, [q * Pos(0, y, 0) for y in (a + 40, b - 40)]); K.add(name + ' stand foot', plate(150, 150, 14, 8), GN, [q * Pos(0, y, DECK) for y in (a + 40, b - 40)]); K.bolts([q * Pos(c, y + e, DECK + 14) for y in (a + 40, b - 40) for c in (-55, 55) for e in (-55, 55)], 14, 14, False, 'engine', ZN, name + ' stand')
def strap(K, xs, y, z, od, zf, name, up=True, dx=(-45, 45)):
    """U bolts through the flange (12 thick) of a platform girder at zf: up: the main hangs under it, else it lies on top; a stainless pad fills the gap."""
    w = 6 if od < 80 else 8 if od < 200 else 10; d = 2 * w; R = leg(od); s = 1 if up else -1; g = abs(zf - z) - od / 2; l = abs(zf - z) + 12 + d * 1.9
    K.add(name + ' U bolt', ubolt(od, round(l, 1)), ZN, [Pos(x + a, y, z) * Rot(180 if up else 0, 0, 0) for x in xs for a in dx], fast=True)
    if g > 2: b = sorted((z + s * (od / 2 - od * .06), zf - s * .3)); K.add(name + ' sliding pad', box(-70, 70, -od * .24, od * .24, *b) - Pos(0, 0, z) * Rot(0, 90, 0) * Cylinder(od / 2 + .6, 200), 'stainless', [Pos(x, y, 0) for x in xs])
    f = [Pos(x + a, y + e * R, zf + s * 12) * Rot(0 if up else 180, 0, 0) for x in xs for a in dx for e in (1, -1)]; K.add(name + f' washer {d}', washer(d), ZN, f, fast=True); K.add(name + f' nut M{d}', hex_nut(d), ZN, [q * Pos(0, 0, 1.6 + d * .8 * i) for q in f for i in (0, 1)], fast=True)
def guide_post(K, x, yf, zs, top, name):
    """Square post from the tank top beside upright pipes that stand in front of its face yf."""
    s = 1 if yf > 0 else -1; K.add(name + ' post', box(x - 50, x + 50, *sorted((yf, yf - 100)), DECK + 16, top) - box(x - 43, x + 43, yf - 93, yf - 7, DECK + 15, top - 7), GN); K.add(name + ' post foot', Pos(x, yf - 50, DECK) * plate(210, 210, 16, 8), GN); K.bolts([Pos(x + a, yf - 50 + b, DECK + 16) for a in (-82, 82) for b in (-82, 82)], 16, 16, False, 'engine', ZN, name + ' post')
@stamped(lambda x, y, z, **_: Pos(x, y, z), 'x y z')
def collar(K, x, y, z, od, hole, name, per='engine'):
    """Split plate on the kerb of a platform opening, with a rubber ring round the pipe."""
    q = Pos(x, y, z + 60.3); K.add(name + ' deck collar', disc(hole / 2 + 5, 6, od / 2 + 9, [(math.cos(math.radians(a)) * (hole / 2 - 9), math.sin(math.radians(a)) * (hole / 2 - 9), 9) for a in (45, 135, 225, 315)]) - box(-hole, hole, -1, 1, -1, 7), 'steel_galv', q, per); K.add(name + ' collar rubber', tube(od / 2 + .3, od / 2 + 8.8, -4, 14), 'rubber', q, per)
@memo
def sight(od):
    l = od * 1.3; return tube(od * .5, od * .78, -l, -l + 14) + tube(od * .5, od * .78, l - 14, l) + [Rot(0, 0, 90 * i + 45) * Pos(od * .67, 0, 0) * Cylinder(5, 2 * l - 20) for i in range(4)]
@stamped(lambda p, axis, **_: frame(p, axis), 'p axis')
def sight_glass(K, p, axis, od, name):
    """Glass tube between two rings with four tie bolts, in a pipe parted by 2.6 x od at p. Gives back half its length."""
    f = frame(p, axis); l = od * 1.3; K.add(name + ' sight glass frame', sight(od), 'steel_painted_grey', f); K.add(name + ' sight glass', tube(od * .46, od * .5 - .3, -l + 2, l - 2), 'glass', f); K.add(name + ' sight glass union', hex_nut(od, od * .3), 'brass', [f * Pos(0, 0, l), f * Rot(180, 0, 0) * Pos(0, 0, l)], fast=True); return l
@stamped(lambda p, axis, stem, **_: frame(p, axis, stem), 'p axis stem')
def ball_valve(K, p, axis, od, stem, name, per='engine', turn=0, mat=None):
    """Flanged ball valve: 2.2 x od between its faces, round body in two halves, ball, spindle, lever. The caller's pipe ends at the mating flanges. Gives back from its middle to where the pipe begins."""
    r, t, rb, d, n = fl(od); f = frame(p, axis, stem); h = od * 1.1; b = Rot(180, 0, 0); body = Sphere(od * .82) + cyl(od * .56, -h + 2, h - 2) + Rot(0, 90, 0) * cyl(od * .3, 0, od * 1.0) + tube(od * .55, od * .95, -8, 8) - cyl(od * .43, -h - 1, h + 1) - Sphere(od * .68) - Rot(0, 90, 0) * cyl(od * .13, 0, od * 2)
    K.add(name + ' ball valve body', body, mat, f, per); K.add(name + ' ball valve flange', flange_disc(od * .87, r, t, n, rb, d), mat, [f * Pos(0, 0, h - t), f * b * Pos(0, 0, h - t)], per); K.add(name + ' ball', Sphere(od * .66) - cyl(od * .43, -od, od), 'chrome', f, per); K.add(name + ' ball seat', tube(od * .44, od * .5, od * .47, od * .62), 'rubber', [f, f * b], per, fast=True); K.add(name + ' ball valve screw', cap_bolt(10, 24), ZN, [f * a * Pos(0, 0, 8) for a in ring(8, od * .88)], per, fast=True)
    K.add(name + ' ball valve spindle', Rot(0, 90, 0) * cyl(od * .125, od * .6, od * 1.0 + 34), 'stainless', f, per, fast=True); K.add(name + ' ball valve lever', Pos(od + 14, 0, 0) * Rot(turn, 0, 0) * (box(0, 10, -14, 14, -20, od * 2.6) + Rot(0, 90, 0) * cyl(22, 0, 10) - Rot(0, 90, 0) * cyl(od * .127, -1, 11)), RED, f, per); K.add(name + ' ball valve lever nut', hex_nut(16), ZN, f * Pos(od + 24.3, 0, 0) * Rot(0, 90, 0), per, fast=True)
    K.add(name + ' gasket', tube(od * .5, rb - d * .7, h, h + 3), 'gasket', [f, f * b], per); K.add(name + ' flange', flng(od), mat, [f * Pos(0, 0, h + 3), f * b * Pos(0, 0, h + 3)], per); K.add(name + ' flange weld', seam(od), mat, [f * Pos(0, 0, h + 8 + t), f * b * Pos(0, 0, h + 8 + t)], per, fast=True); K.bolts([g * a * Pos(0, 0, h + 3 + t) for g in (f, f * b) for a in ring(n, rb)], d, 2 * t + 3, True, per, ZN, name); return h + 5
def post(K, x, s, ytip, top, od, ypipe, name, per=C, z0=7000):
    """Column of I section on the jacket's top edge with foot plate, four screws, a head plate reaching out to the main and two gussets."""
    y = 1092 * s; q = Pos(x, 0, 0); a, b = sorted((y - 48 * s, ytip)); K.add(name + ' post', box(-4, 4, y - 40, y + 40, z0 + 16, top - 14) + box(-50, 50, y - 48, y - 40, z0 + 16, top - 14) + box(-50, 50, y + 40, y + 48, z0 + 16, top - 14), GN, q, per); K.add(name + ' post foot plate', Pos(0, y, z0) * plate(116, 104, 16, 6), GN, q, per); K.bolts([q * Pos(c, y + e, z0 + 16) for c in (-32, 32) for e in (-24, 24)], 16, 16, False, per, ZN, name + ' post')
    hp = box(-75, 75, a, b, top - 14, top)
    for e in (1, -1): hp -= cyl(11.5, top - 40, top + 10, 0, ypipe + e * leg(od))
    K.add(name + ' post head plate', hp, GN, q, per); K.add(name + ' post head gusset', lift([(y + 48.2 * s, top - 14.2), (ytip - 15 * s, top - 14.2), (ytip - 15 * s, top - 34), (y + 48.2 * s, top - 240)], -5, 5), GN, [q * Pos(c, 0, 0) for c in (-42, 42)], per)

# ------------------------------------------------------------------ made up fittings of the systems
@stamped(lambda p, out, **_: frame(p, out), 'p out')
def rupture(K, p, out, od, name):
    """Rupture disc at the main's end: thin domed disc between two flanges, a cage of slotted plate that catches the pieces."""
    r, t, rb, d, n = fl(od); f = frame(p, out); K.add(name + ' rupture disc flange', flng(od), GN, [f * Rot(180, 0, 0) * Pos(0, 0, 2), f * Pos(0, 0, 2)]); K.add(name + ' rupture disc', rev([(0, 40), (60, 33), (95, 12), (od / 2 - 6, 0), (rb - d * .7, 0), (rb - d * .7, 1.6), (od / 2 - 6, 1.6), (96, 13.6), (61, 34.6), (0, 41.6)]), 'copper', f * Pos(0, 0, -.8)); K.bolts([f * a * Pos(0, 0, t + 2) for a in ring(n, rb)], d, 2 * t + 4, True, 'engine', ZN, name + ' rupture disc')
    cg = tube(od / 2 - 8, od / 2, 2, 190) + cyl(od / 2, 190, 198); cg -= [Rot(0, 0, 30 * i) * box(60, 130, -13, 13, 50, 160) for i in range(12)]; K.add(name + ' rupture disc hood', cg, 'steel_painted_red', f)
@stamped(lambda p, out, **_: frame(p, out), 'p out')
def relief(K, p, out, name):
    """Spring loaded relief valve on a flanged stub: body, spring in an open yoke, adjusting screw, lifting lever, side outlet with an elbow."""
    od = 114; f = frame(p, out); m = name + ' relief valve'; line(K, m + ' stub', [tuple((f * Pos(0, 0, -4)).position), tuple((f * Pos(0, 0, 70)).position)], od); g = f * Pos(0, 0, 70); r, t, rb, d, n = fl(od); joint(K, tuple(g.position), out, od, m, blind=False)
    K.add(m + ' body', tube(38, 57, 6, 150) + cyl(82, 150, 172) + Pos(0, 0, 90) * Rot(0, 90, 0) * tube(36, 50, 40, 130) - cyl(38, 5, 151), CG, g); K.add(m + ' disc', rev([(0, 60), (37, 60), (37, 70), (12, 78), (12, 172), (0, 172)]), 'bronze', g); K.add(m + ' yoke', box(-60, -48, -14, 14, 172, 380) + box(48, 60, -14, 14, 172, 380) + box(-60, 60, -20, 20, 380, 404) - cyl(13, 370, 410), CG, g); K.add(m + ' spring', spring(30, 9, 180, 6), 'steel_bright', g * Pos(0, 0, 182)); K.add(m + ' spring plate', cyl(40, 0, 10), 'steel_turned', [g * Pos(0, 0, 172), g * Pos(0, 0, 362)]); K.add(m + ' adjusting screw', cyl(12, 372, 450) + Pos(0, 0, 446) * hex_nut(16, 16), 'steel_bright', g, fast=True)
    K.add(m + ' lifting lever', box(-8, 130, -7, 7, 455, 467), RED, g); K.add(m + ' outlet', pipe_solid([(125, 0, 90), (230, 0, 90), (230, 0, 260)], 89, 90, 5), GN, g)
def shutoff(K, p, name):
    """Shut-off valve for starting air after the maker's assembly drawing: square body 555 long, outlet flange of 16 bolts on a circle of 450, inlet of 200 on the side 376 from it, cover with solenoid blocks, spindle, position plate, handwheel; 995 long in all. Local z runs from the outlet to the wheel."""
    f = frame(p, (0, 1, 0), (0, 0, 1)); m = name + ' shut-off valve'; h = 175          # local x is up, local y is +x of the engine... the inlet looks to -x
    b = soft(box(-h, h, -h, h, 48.5, 603.5), 14) - cyl(104, 40, 610) - cyl(135, 48, 136) - Pos(0, 0, 376) * Rot(90, 0, 0) * cyl(100, 0, 300) - cyl(122, 390, 610); K.add(m + ' body', b, 'cast_painted_green', f); fr = flange_disc(200, 258, 48.5, 16, 225, 30); K.add(m + ' outlet flange', fr, 'cast_painted_green', f); K.add(m + ' flange screw', cap_bolt(24, 70), 'steel_black', [f * Rot(180, 0, 0) * a * Pos(0, 0, -14) for a in ring(8, 150, 22)], fast=True)
    r, t, rb, d, n = fl(219); K.add(m + ' mating flange', flange_disc(222, 258, 32, 16, 225, 30), GN, f * Rot(180, 0, 0) * Pos(0, 0, 3)); K.add(m + ' gasket', tube(110, 205, -3, 0), 'gasket', f); K.bolts([f * Rot(180, 0, 0) * a * Pos(0, 0, 35) for a in ring(16, 225)], 30, 83.5, True, 'engine', ZN, m)
    i = f * Pos(0, 0, 376) * Rot(90, 0, 0); K.add(m + ' inlet flange', flng(219), GN, i * Pos(0, 0, h + 3)); K.add(m + ' inlet gasket', tube(101, 132, h, h + 3), 'gasket', i); K.add(m + ' inlet stud M20', stud(20, 80), ZN, [i * a * Pos(0, 0, h - 26) for a in ring(12, 160, 15)], fast=True); K.add(m + ' inlet nut M20', hex_nut(20), ZN, [i * a * Pos(0, 0, h + 3 + t) for a in ring(12, 160, 15)], fast=True)
    K.add(m + ' non-return cone', rev([(0, 60), (40, 60), (40, 150), (84, 150), (92, 160), (92, 176), (0, 176)]), 'steel_turned', f); K.add(m + ' seat ring', tube(92.5, 103.8, 176, 300), 'bronze', f); K.add(m + ' piston', rev([(26, 330), (60, 330), (121, 420), (121, 560), (98, 560), (98, 450), (26, 450)]), 'steel_turned', f); K.add(m + ' piston ring', tube(117, 121.8, 0, 6), 'cast_iron', [f * Pos(0, 0, z) for z in (440, 500)]); K.add(m + ' spring', spring(80, 9, 120, 5), 'steel_bright', f * Pos(0, 0, 452))
    cv = soft(box(-h, h, -h, h, 619.5, 668), 10) + cyl(62, 668, 735) + cyl(96, 575, 619.5) - cyl(17, 560, 760); K.add(m + ' cover', cv, 'cast_painted_green', f); K.add(m + ' cover gasket', tube(124, 160, 603.5, 619.5), 'gasket', f); K.add(m + ' cover bolt M24', hex_bolt(24, 100), ZN, [f * a * Pos(0, 0, 668) for a in ring(8, 150, 22.5)], fast=True)
    K.add(m + ' spindle', cyl(16.5, 455, 990), 'steel_ground', f); K.add(m + ' handwheel', handwheel(150), 'cast_painted_red', f * Pos(0, 0, 965), fast=True); K.add(m + ' wheel nut', hex_nut(24), ZN, f * Pos(0, 0, 988), fast=True)
    K.add(m + ' position plate', box(-70, 90, 58, 64, 735, 880) + box(-30, 30, 40, 64, 735, 747), 'stainless', f); K.add(m + ' position pointer', cyl(24, 0, 14) + box(-6, 6, 0, 56, 0, 10) - cyl(16.8, -1, 20), RED, f * Pos(0, 0, 800))
    for i_, w in enumerate(('CLOSED', 'AUTOMAT', 'OPENED')): K.add(m + ' position ' + w, label(w, 13), 'steel_painted_black', f * Pos(-20, 64, 765 + 38 * i_) * Rot(-90, 0, 0) * Rot(0, 0, 0), fast=True)
    for s in (-55, 55):
        g = f * Pos(120, s, 700); K.add(m + ' solenoid block', soft(box(-45, 45, -34, 34, -32, 40), 4), 'steel_turned', g); K.add(m + ' solenoid', soft(box(45, 118, -24, 24, -24, 30), 5) + Pos(118, 0, 3) * Rot(0, 90, 0) * cyl(10, 0, 14), 'steel_painted_black', g); K.add(m + ' solenoid plug', soft(box(60, 100, s / 55 * 24, s / 55 * 58, -16, 20), 4), 'steel_painted_grey', g); K.add(m + ' solenoid screw', cap_bolt(8, 60), 'steel_black', [g * Pos(a, b, 40) for a in (-34, 34) for b in (-24, 24)], fast=True)
    for zc, nm in ((158, 'outlet'), (290, 'inlet')): g = f * Pos(-h, 0, zc) * Rot(0, -90, 0); K.add(m + ' test cock', hex_nut(20, 22) + cyl(9, 0, 74) + Pos(0, 0, 50) * Rot(90, 0, 0) * cyl(8, 0, 40), 'brass', g, fast=True); K.add(m + ' test cock wheel', handwheel(26), 'brass', g * Pos(0, 0, 78), fast=True)
    # it stands on the walkway on two legs of channel
    for zc in (110, 520): K.add(m + ' cradle', box(p[0] - 200, p[0] + 200, p[1] + zc - 40, p[1] + zc + 40, p[2] - h - 14, p[2] - h - .3), GN)
    zf = L.Z['gallery_mid_fuel']; K.add(m + ' leg', box(-30, 30, -5, 5, zf + 14, p[2] - h - 14.2) + box(-30, -24, -5, 45, zf + 14, p[2] - h - 14.2) + box(24, 30, -5, 45, zf + 14, p[2] - h - 14.2), GN, [Pos(p[0] + a, p[1] + zc, 0) for a in (-160, 160) for zc in (110, 520)]); K.add(m + ' leg foot', plate(120, 130, 14, 6), GN, [Pos(p[0] + a, p[1] + zc + 10, zf) for a in (-160, 160) for zc in (110, 520)]); K.bolts([Pos(p[0] + a + c, p[1] + zc + 10 + e, zf + 14) for a in (-160, 160) for zc in (110, 520) for c, e in ((-46, -48), (46, -48), (-46, 50), (46, 50))], 12, 14, False, 'engine', ZN, m + ' leg')

def air_unit(K, p, name):
    """Air supply board on the jacket's end wall: two filters, reducing valve, stop cock, three gauges; fed from the end of the starting air main."""
    n = 'control air unit'; xw = FE + 23589; x = xw + 80; z0 = 6050; K.add(n + ' board', box(x, x + 10, -500, 640, 5500, 6300), GN); K.add(n + ' stand-off', cyl(16, 0, x - xw - .2), GN, [frame((xw, y, z), (1, 0, 0)) for y in (-430, 570) for z in (5570, 6230)]); K.bolts([frame((x + 10, y, z), (1, 0, 0)) for y in (-430, 570) for z in (5570, 6230)], 12, 90, False, 'engine', ZN, n); K.add(n + ' union', hex_nut(48, 30), 'brass', frame((p[0], 334, z0), (0, -1, 0)), fast=True)
    for y in (240, -60): q = Pos(p[0], y, z0); K.add(n + ' filter head', soft(box(-42, 42, -50, 50, -40, 40), 8), 'aluminium', q); K.add(n + ' filter bowl', rev([(0, -190), (20, -186), (36, -160), (38, -40), (0, -40)]), 'cast_painted_grey', q); K.add(n + ' filter drain', hex_nut(12, 14) + cyl(5, -20, 0), 'brass', q * Pos(0, 0, -204), fast=True); K.add(n + ' filter bracket', box(x + 10.2 - p[0], -42.2, -30, 30, -30, 30), GN, q)
    q = Pos(p[0], 90, z0); K.add(n + ' reducing valve', soft(box(-34, 34, -40, 40, -40, 36), 8) + cyl(46, 36, 50) + cyl(34, 50, 130) + cyl(10, 130, 160), 'aluminium', q)
    for a, b in ((330, 290.2), (189.8, 130.2), (49.8, -9.8), (-110.2, -272)): K.add(n + ' nipple', Pos(p[0], (a + b) / 2, z0) * Rot(90, 0, 0) * tube(9, 13.5, -abs(a - b) / 2, abs(a - b) / 2), ZN)
    h = cock(K, (p[0], -300, z0), (0, 1, 0), 27, (1, 0, 0), n); xe = FE + 24300; line(K, n + ' inlet', [(p[0], -300 - h + 6, z0), (p[0], -430, z0), (p[0], -430, SAZ), (xe, -430, SAZ), (xe, -1800, SAZ, 1), (xe, SAY + 107, SAZ)], 27, 60); set_on(K, (xe, SAY + 113, SAZ), (0, 1, 0), 27, n)
    for y in (440, 180, -140): meter(K, (x + 52, y, 5700), (1, 0, 0), 100, name='control air')
    K.plate((x + 10.2, 60, 6250), (1, 0, 0), 240, 50, name=n)
def strainer(K):
    """Two basket strainers in one casting with a changeover plug between them; oil comes in from the back and leaves toward the engine."""
    y0 = 4150; q = Pos(RX, y0, -1350); n = 'duplex oil strainer'; od = 356; h = y0 - 3700
    b = soft(box(-200, 200, -190, 190, -200, 200), 30) + Rot(90, 0, 0) * Cylinder(od / 2, 2 * h - 6) + Rot(0, 90, 0) * Cylinder(130, 540); b -= cyl(120, -160, 210) + Rot(90, 0, 0) * Cylinder(od / 2 - 22, 2 * h) + Rot(0, 90, 0) * Cylinder(108, 560); K.add(n + ' centre body', b, CG, q); K.add(n + ' changeover plug', cyl(119, -158, 188) - Rot(0, 0, 45) * Rot(90, 0, 0) * Cylinder(82, 260) - Rot(0, 0, 45) * box(-40, 40, 0, 130, -82, 82), 'bronze', q)
    for s in (-1, 1): joint(K, (RX, y0 + s * h, -1350), (0, 1, 0), od, n, mat=CG)
    line(K, n + ' inlet', [(RX, y0 + h, -1350), (RX, 5150, -1350), (RX, 5150, DECK)], od, 330, trim=(3, 0)); sleeve(K, RX, 5150, od, n + ' inlet')
    pot = rev([(0, -420), (150, -410), (250, -350), (250, 300), (300, 300), (300, 330), (236, 330), (236, -340), (140, -396), (0, -406)]) - Rot(0, -90, 0) * cyl(108, 200, 300)
    K.add(n + ' pot', pot, CG, [q * Pos(500, 0, 0), q * Pos(-500, 0, 0) * Rot(0, 0, 180)]); K.add(n + ' pot weld', rev([(130, 0), (140, 0), (130, 10)]), CG, [q * Pos(s * 252, 0, 0) * Rot(0, -90 * s, 0) for s in (1, -1)], fast=True)
    K.add(n + ' basket', basket(), 'stainless', [q * Pos(s * 500, 0, 0) for s in (1, -1)]); K.add(n + ' basket ledge', tube(182, 235.8, 296, 308), CG, [q * Pos(s * 500, 0, 0) for s in (1, -1)])
    for s in (1, -1):
        c = q * Pos(s * 500, 0, 0); K.add(n + ' pot cover', rev([(0, 333), (300, 333), (300, 363), (200, 363), (150, 385), (0, 385)]), CG, c); K.add(n + ' cover gasket', tube(238, 258, 330, 333), 'gasket', c); K.bolts([c * a * Pos(0, 0, 363) for a in ring(12, 278, 15)], 20, 63, True, 'engine', ZN, n + ' cover'); K.add(n + ' cover eye', eye_bolt(20), ZN, c * Pos(0, 0, 379), fast=True); K.add(n + ' vent cock', hex_nut(16, 18) + cyl(7, -6, 60) + Pos(0, 0, 40) * Rot(0, 90, 0) * cyl(6, 0, 44), 'brass', c * Pos(120, 0, 385), fast=True)
        K.add(n + ' foot', box(-40, 40, -8, 8, -494, -356) + box(-60, 60, -60, 60, -510, -494), CG, [c * a * Pos(0, 0, 0) for a in ring(3, 200, 90)]); K.bolts([c * a * Pos(e, 38, -494) for a in ring(3, 200, 90) for e in (-42, 42)], 16, 16, False, 'engine', ZN, n + ' foot'); K.add(n + ' drain plug', hex_bolt(36, 40), ZN, c * Pos(0, 0, -421) * Rot(180, 0, 0), fast=True)
    K.add(n + ' changeover shaft', cyl(28, 188.2, 380), 'steel_ground', q); K.add(n + ' changeover gland', rev([(29, 200.2), (150, 200.2), (150, 226), (60, 232), (60, 282), (29, 282)]), CG, q); K.bolts([q * a * Pos(0, 0, 226) for a in ring(8, 128)], 12, 26, False, 'engine', ZN, n + ' gland'); K.add(n + ' changeover lever', cyl(48, 300, 340) + Pos(0, 0, 320) * Rot(0, 90, 0) * cyl(15, 40, 620) + Pos(620, 0, 320) * Sphere(26) - cyl(28.2, 290, 350), RED, q * Rot(0, 0, -115))
    K.add(n + ' lever stop', cyl(11, 226, 330), ZN, [q * Rot(0, 0, a) * Pos(134, 0, 0) for a in (-150, -30)]); K.plate((RX, y0 - 191, -1230), (0, -1, 0), 150, 70, name=n)
@memo
def basket():
    b = tube(168, 171, -330, 300) + cyl(168.5, -330, -326) + tube(168, 200, 308.2, 314) + tube(168, 171, 298, 309)
    return b - [Rot(0, 0, 15 * i) * box(150, 190, -7, 7, z, z + 62) for i in range(24) for z in range(-300, 260, 80)]
def pumps(K):
    """Two booster pumps for the crosshead oil: upright, suction from the main oil behind the strainer, each between a butterfly valve and a non-return valve."""
    n = 'crosshead oil pump'; hx = HX; ys = 3500; so, do = 168, 114; yh = 2450
    main_run(K, n + ' suction', (RX + OD / 2 - 4, ys, -1350), (hx[1] + 140, ys, -1350), so, [FE + 24500], (), (False, True)); set_on(K, (RX + OD / 2 + 3, ys, -1350), (1, 0, 0), so, n)
    for x in hx:
        q = Pos(x, 2850, -1350); vol = soft(cyl(185, -95, 95), 26) + Rot(-90, 0, 0) * cyl(84, 100, 262) + Rot(90, 0, 0) * cyl(57, 100, 242) - cyl(160, -70, 70) - Rot(-90, 0, 0) * cyl(75, 100, 270) - Rot(90, 0, 0) * cyl(50, 100, 250) - cyl(30, 60, 100); K.add(n + ' volute', vol, CG, q); K.add(n + ' impeller', cyl(150, -8, 0) + cyl(40, 0, 60) + [Rot(0, 0, 60 * i) * Pos(95, 0, 26) * Rot(0, 0, 35) * Box(110, 8, 52) for i in range(6)], 'bronze', q); K.add(n + ' shaft', cyl(24, 40.2, 260), 'steel_ground', q, fast=True)
        K.add(n + ' lantern', tube(105, 130, 95.2, 250) + tube(105, 175, 240, 255) + tube(105, 165, 95.2, 110) - box(-70, 70, -200, 200, 125, 225), CG, q); K.bolts([q * a * Pos(0, 0, 110) for a in ring(8, 148)], 16, 15, False, 'engine', ZN, n + ' lantern'); K.add(n + ' coupling', tube(24.2, 50, 130, 172) + tube(24.2, 50, 178, 220), 'steel_turned', q); K.add(n + ' coupling rubber', tube(26, 48, 172, 178), 'rubber', q)
        K.add(n + ' motor', cyl(148, 255.2, 720) + cyl(172, 255.2, 275), 'cast_painted_grey', q); K.add(n + ' motor fin', box(148.5, 176, -2.5, 2.5, 280, 690), 'cast_painted_grey', [q * a for a in ring(30, 0)]); K.add(n + ' fan cowl', tube(178.5, 183, 670, 800) + cyl(182, 800, 806) - [a * Pos(120, 0, 803) * Box(70, 16, 20) for a in ring(8, 0)], 'steel_painted_grey', q); K.add(n + ' motor terminal box', soft(box(176.5, 262, -70, 70, 420, 570), 6), 'cast_painted_grey', q); K.add(n + ' motor gland', hex_nut(24, 18) + cyl(11, 0, 40), 'brass', q * Pos(220, 0, 420) * Rot(180, 0, 0), fast=True)
        K.add(n + ' pedestal', tube(120, 140, -494, -95.2) + disc(210, 16, 100).moved(Pos(0, 0, -510)), CG, q); K.bolts([q * a * Pos(0, 0, -494) for a in ring(6, 178)], 20, 16, False, 'engine', ZN, n + ' foot'); K.plate((x, 2850 - 141, -1640), (0, -1, 0), 110, 60, name=n)
        r, t, rb, d, k = fl(so); K.add(n + ' suction flange', flange_disc(so, r, t, k, rb, d), CG, frame((x, 3112, -1350), (0, -1, 0))); g = wafer(K, (x, 3112, -1350), (0, 1, 0), so, (0, 0, 1), n + ' suction', turn=90); line(K, n + ' suction branch', [(x, 3112 + g, -1350), (x, ys - so / 2 + 4, -1350)], so); set_on(K, (x, ys - so / 2 - 3, -1350), (0, 1, 0), so, n)
        joint(K, (x, 2608, -1350), (0, -1, 0), do, n + ' delivery', mat=CG); line(K, n + ' delivery', [(x, 2605, -1350), (x, 2450, -1350), (x, 2450, -1180)], do, 115, trim=(0, 5)); nonreturn(K, (x, 2450, -1180), do, n); line(K, n + ' delivery', [(x, 2450, -965), (x, 2450, -250 - XO / 2 + 4)], do, 115); set_on(K, (x, 2450, -250 - XO / 2 - 3), (0, 0, 1), do, n)
        meter(K, (x - 190, 2660, -1010), (0, -1, 0), 100, name='pump delivery'); K.add('pump gauge bracket', box(x - 194, x - 186, 2703, 2740, -1100, -960) + box(x - 194, x - 140, 2736, 2744, -1100, -960), CG)
@stamped(lambda p, **_: Pos(*p), 'p')
def nonreturn(K, p, od, name):
    """Swing check valve in a rising pipe, 215 long between its flanges, cover on its side."""
    r, t, rb, d, n = fl(od); f = Pos(*p); m = name + ' non-return valve'; K.add(m + ' body', flange_disc(od, r, t, n, rb, d).moved(Pos(0, 0, 3)) + flange_disc(od, r, t, n, rb, d).moved(Pos(0, 0, 212 - t)) + (cyl(od * .56, 3 + t, 212 - t) + Pos(0, 0, 112) * Sphere(od * .72) + Pos(0, 0, 118) * Rot(90, 0, 0) * cyl(48, 0, 100) + Pos(0, 0, 118) * Rot(90, 0, 0) * cyl(70, 88, 102) - cyl(od * .44, 0, 215) - Pos(0, 0, 112) * Sphere(od * .6)), CG, f)
    K.add(m + ' flap', Pos(0, -6, 100) * Rot(28, 0, 0) * cyl(od * .47, -5, 5), 'bronze', f); K.add(m + ' cover', Pos(0, 0, 118) * Rot(90, 0, 0) * cyl(70, 104, 118), CG, f); K.add(m + ' cover gasket', Pos(0, 0, 118) * Rot(90, 0, 0) * cyl(52, 102, 104), 'gasket', f); K.bolts([f * Pos(0, 0, 118) * Rot(90, 0, 0) * a * Pos(0, 0, 118) for a in ring(6, 58)], 12, 14, False, 'engine', ZN, m)
    K.add(m + ' gasket', tube(od * .5, rb - d * .7, 0, 3), 'gasket', [f, f * Pos(0, 0, 212)]); K.add(m + ' flange', flng(od), GN, [f * Rot(180, 0, 0), f * Pos(0, 0, 215)]); K.add(m + ' flange weld', seam(od), GN, [f * Rot(180, 0, 0) * Pos(0, 0, t + 5), f * Pos(0, 0, 215 + t + 5)], fast=True); K.bolts([f * Rot(180, 0, 0) * a * Pos(0, 0, t) for a in ring(n, rb)] + [f * Pos(0, 0, 215 + t) * a for a in ring(n, rb)], d, 2 * t + 3, True, 'engine', ZN, m)
def gauges(K):
    """Gauge board at the driving end with a copper tube from the end of every oil main."""
    x = -1300; n = 'driving end gauge board'; yb = (-1080, -240); zb = (4900, 5420); K.add(n, soft(box(x, x + 8, yb[0], yb[1], zb[0], zb[1]), 2), 'steel_painted_navy'); K.add(n + ' post', box(x + 8.2, x + 58, -25, 25, 4260, zb[1] - 20) - box(x + 14, x + 52, -19, 19, 4259, zb[1]), GN, [Pos(0, y, 0) for y in (-1000, -320)]); K.add(n + ' post stay', box(x + 58.2, -1189.2, -25, 25, -25, 25), GN, [Pos(0, y, z) for y in (-1000, -320) for z in (4310, 4720)])
    K.add(n + ' stay plate', box(-1200, -1189.2, -70, 70, -50, 50) - box(-1210, -1180, -25.2, 25.2, -25.2, 25.2), GN, [Pos(0, y, z) for y in (-1000, -320) for z in (4310, 4720)]); K.bolts([frame((-1200, y + e, z), (-1, 0, 0)) for y in (-1000, -320) for z in (4310, 4720) for e in (-50, 50)], 12, 11, False, 'engine', ZN, n + ' stay')
    ends = (('crosshead oil', [(XY, None), (XY, XZ)], (-1021, XY, XZ)), ('main oil', [(OY, None)], (-1205, OY, OZ + 86)), ('bearing oil', [(2120, None), (2120, 2600)], (-1205, 2360 - 86, 2600)))
    for i, (nm, way, end) in enumerate(ends):
        y = -860 + 200 * i; z = 4590 - 40 * i; meter(K, (x - 42, y, 5290), (-1, 0, 0), 120, name=nm); K.add('gauge label', plate(110, 26, 1.5, 3), 'plate_white', frame((x, y, 5385), (-1, 0, 0), (0, -1, 0)))
        K.tube_run([(-1321, y, 5154), (-1321, y, 4840), (-1196, y, 4800), (-1196, y, z), (-1196, 1130, z)], 10, 'copper', 'engine', nm + ' gauge', 0, r=26); K.tube_run([(-1196, 1144, z)] + [(-1205, a, b or z) for a, b in way] + [end], 10, 'copper', 'engine', nm + ' gauge', 0, r=26)
        K.add('gauge tube clip', box(-1202.5, -1189.2, -9, 9, -14, -5.2) + box(-1202.5, -1189.2, -9, 9, 5.2, 14) + box(-1204, -1202.4, -9, 9, -14, 14), ZN, [Pos(0, v, z) for v in (-200, 100, 400, 700, 1000)])
# ------------------------------------------------------------------ cooling water: both cylinder mains on the exhaust side; the outlet main itself is the valves builder's
def water_in(K):
    q = P['water_in']; y, z, od = q['y'], q['z'], q['od']; p, o = q['stub']['p'], q['stub']['od']; n = 'cylinder cooling water inlet'; yr = RE + od / 2 + 10; a = math.degrees(math.atan2(.3705, -.9288)); d = Vector(0, -.3705, -.9288); m = Vector(p[0], y, z); xr = FE + 24860
    main_run(K, n, (-1000, y, z), (FE + 23700, y, z), od, cuts(-1000, FE + 23700, [(c + p[0], 200) for c in CX] + [(c + 560, 190) for c in CX]), [(c + p[0], o * .47, a) for c in CX], (True, False)); line(K, n, [(FE + 23700, y, z), (xr, y, z), (xr, y, 7600, 1), (xr, y, 5600, 1), (xr, y, 3000), (xr, yr, 3000 - (yr - y)), (xr, yr, 1300, 1), (xr, yr, DECK)], od); sleeve(K, xr, yr, od, n); on_rack(K, xr, RE, od, ZR, n)
    top = z - od / 2 - 10; post(K, 560, 1, y + 190, top, od, y, n); saddle(K, (560, y, z), od, n, C); u = (z - p[2]) / .9288; c = m + d * u; v = m + d * 352; s = half(K, p, (0, 1, 0), o, n + ' branch', C); h = ball_valve(K, tuple(v), tuple(d * -1), o, (1, 0, 0), n + ' branch', C, 180)
    line(K, n + ' branch', [(p[0], p[1] + s, p[2]), tuple(c), tuple(v + d * h)], o, 130, C); line(K, n + ' branch', [tuple(v - d * h), tuple(m + d * (od / 2 - 4))], o, None, C); set_on(K, tuple(m + d * (od / 2 + 3)), tuple(d), o, n, C); dial(K, tuple(c + d * -330 + Vector(0, .9288, -.3705) * (o / 2)), (0, .9288, -.3705), 180, C, n + ' branch')
    for x in (-700, 1260, L.GEAR_X, FE + 23300): band(K, (x, y, z), (1, 0, 0), od, BLUE, n)
    for x in (1050, FE + 18080): tag(K, (x, y, z), (0, -.4, 1), 'CYL. COOLING WATER IN', od, w=430)
def valve_mains(K):
    """The three mains that lie on the exhaust valves come down the free end."""
    q = P['water_out']; p, od = q['free_end'], q['od']; n = 'cylinder cooling water outlet'; yr = RE + od / 2 + 10; xr = FE + 24540; s = half(K, p, (1, 0, 0), od, n); line(K, n, [(p[0] + s, p[1], p[2]), (xr, p[1], p[2]), (xr, p[1], 9600, 1), (xr, p[1], 7600, 1), (xr, p[1], 5200, 1), (xr, p[1], 3000), (xr, yr, 3000 - (yr - p[1])), (xr, yr, 1100, 1), (xr, yr, DECK)], od); sleeve(K, xr, yr, od, n); on_rack(K, xr, RE, od, ZR, n)
    dial(K, (xr + od / 2, p[1], 8700), (1, 0, .4), 200, 'engine', n); band(K, (xr, p[1], 8300), (0, 0, 1), od, BLUE, n)
    q = P['valve_leak_oil']; p, od = q['free_end'], q['od']; n = 'valve drive leak oil'; s = half(K, p, (1, 0, 0), od, n); down(K, n, [(p[0] + s, p[1], p[2]), (FE + 24130, p[1], p[2]), (FE + 24130, p[1], 7700, 1)], od, 0)
    q = P['air_spring_air']; p, od = q['free_end'], q['od']; n = 'valve spring air'; s = half(K, p, (1, 0, 0), od, n); xa = FE + 23860; line(K, n, [(p[0] + s, p[1], p[2]), (xa, p[1], p[2]), (xa, 1000, 10900), (xa, 1000, 8200, 1), (xa, 1000, 6460), (xa, 510, 6460), (xa, 510, 6050), (xa, 330, 6050)], od, 70); air_unit(K, (xa, 510, 6050), n)
def down(K, name, pts, od, k):
    """Small pipes from the top level go in one bundle under the platform round the stair and down on the pipe rack: lane k."""
    z = 6560 - 75 * k; x = FE + 25190 + 85 * k; yr = RE + od / 2 + 10; a = pts[-1]; line(K, name, pts + [(a[0], a[1], z), (a[0], 1075, z), (FE + 25030, 1075, z), (x, 1330, z), (x, 1330, 4600 - 130 * k, 1), (x, 1330, 2900), (x, yr, 2200), (x, yr, 1300 - 130 * k, 1), (x, yr, DECK)], od, 90); sleeve(K, x, yr, od, name); on_rack(K, x, RE, od, ZR, name)

# ------------------------------------------------------------------ starting air: main under the top platform, shut-off valve at the driving end
SAY, SAZ, SAO = -3213, 6352, 318                                                  # 300A; the beams' lower side lies at z 6512
def start_air(K):
    y, z, od = SAY, SAZ, SAO; q = P['start_air']['stub']; p, o, ax = Vector(*q['p']), q['od'], Vector(*q['axis']); n = 'starting air'; bx = 1047; e = 219; xe = FE + 24000
    main_run(K, n, (-560, y, z), (xe, y, z), od, cuts(-560, xe, [(c + bx, 190) for c in CX] + [(b, 170) for b in BX]), [(c + bx, o * .47, -90) for c in CX], ); x0, x1 = -1700, xe + 420; xv = -1352
    for x, s in ((-560, -1), (xe, 1)): K.add(n + ' reducer', reducer(od, e, 180), paint(n), frame((x, y, z), (s, 0, 0)))
    K.add(n + ' end pipe', hollow(e, 240 - 3), paint(n), Pos(xe + 180, y, z)); K.add(n + ' end pipe', hollow(e, -740 - x0 - 3, ((-x0 + xv - 3, 100, 180),)), paint(n), Pos(x0 + 3, y, z))
    for x, s in ((x0, -1), (x1, 1)): rupture(K, (x, y, z), (s, 0, 0), e, n)
    line(K, n, [(xv, y, z - e / 2 + 4), (xv, y, 5750, 1), (xv, y, 5204), (xv, -2903, 5204)], e, 219); set_on(K, (xv, y, z - e / 2 - 3), (0, 0, 1), e, n); shutoff(K, (xv, -2900, 5204), n)
    xs, ys = -1900, -3120; line(K, n + ' from the tank', [(xv - 178, -2524, 5204), (xs, -2524, 5204), (xs, -2524, 4900), (xs, ys, 4400), (xs, ys, 3000, 1), (xs, ys, 700, 1), (xs, ys, DECK)], e, 200); sleeve(K, xs, ys, e, n); collar(K, xs, ys, L.Z['gallery_mid_fuel'], e, 330, n)
    strap(K, BX, y, z, od, 6512, n); b = n + ' branch'; s = half(K, tuple(p), tuple(ax), o, b, C, nut=False, deep=55); line(K, b, [tuple(p + ax * s), (bx, -bx, p.Z), (bx, -bx, 8755)], o, 150, C); arrester(K, (bx, -bx, 8755), (0, 0, -1), o, b)
    line(K, b, [(bx, -bx, 8437), (bx, -bx, 7480), (bx, -1330, 7130), (bx, -1330, 6800, 1), (bx, -1330, z), (bx, y + od / 2 - 4, z)], o, 160, C); set_on(K, (bx, y + od / 2 + 3, z), (0, 1, 0), o, b, C)
    relief(K, (L.X(L.N) - 500, y, z - od / 2), (0, 0, -1), n)
    for x in (-300, FE + 23300): line(K, n + ' water drain', [(x, y, z - od / 2 + 3), (x, y, z - od / 2 - 65)], 21.3); cock(K, (x, y, z - od / 2 - 92), (0, 0, 1), 24, (0, -1, 0), n + ' water drain')
    for x in (-450, L.GEAR_X, FE + 23450): band(K, (x, y, z), (1, 0, 0), od, WHT, n)
    for x in (1300, FE + 16000): tag(K, (x, y, z), (0, -1, -.3), 'STARTING AIR', od)
@memo
def arrester_plate(): return extrude(Circle(103) - [Pos(21 * a, 21 * b) * RegularPolygon(6.5, 6) for a in range(-4, 5) for b in range(-4, 5) if a * a + b * b < 19], 3)
@stamped(lambda p, axis, **_: frame(p, axis), 'p axis')
def arrester(K, p, axis, od, name):
    """Flame arrester in the branch, 318 long after the section: a wide flange, a barrel full of thin bored plates, a second flange and a cone, held by eight long bolts."""
    f = frame(p, axis); m = name + ' flame arrester'; hl = [(math.cos(math.radians(45 * i)) * 134, math.sin(math.radians(45 * i)) * 134, 18) for i in range(8)]
    K.add(m + ' top flange', disc(158, 24, od / 2 - 6, hl), CG, f, C); K.add(m + ' barrel', tube(108, 118, 24.4, 163.6), 'steel_painted_silver', f, C); K.add(m + ' foot flange', Pos(0, 0, 164) * disc(158, 24, 100, hl) + rev([(100, 187), (112, 187), (od / 2 + 3, 290), (od / 2 + 1, 318), (od / 2 - 6, 318), (od / 2 - 6, 288)]), CG, f, C)
    K.add(m + ' plate', arrester_plate(), 'bronze', [f * Pos(0, 0, 36 + 12 * i) for i in range(10)], C); K.add(m + ' plate spacer', tube(100, 107.6, 0, 8.6), 'steel_zinc', [f * Pos(0, 0, 39.2 + 12 * i) for i in range(10)], C); K.bolts([f * a * Rot(180, 0, 0) for a in ring(8, 134)], 16, 188, True, C, ZN, m); K.add(m + ' pipe weld', seam(od), GN, [f, f * Pos(0, 0, 318)], C, fast=True)

# ------------------------------------------------------------------ lubricating oil
OY, OZ, OD = 1975, 3698, 356; XY, XZ, XO = 1745, 4313, 165; RX, RY = FE + 23900, 2820  # OY 18 inside the drawing's reading, free of the coolers' casing
GX = sorted([b for b in BX if all(abs(b - t) > 1460 for t in TX)] + [t + q for t in TX for q in (-1389, 1389)])   # full girders of the middle platform on the exhaust side, lower side z 3887
def turbo_x(i): x = TX[i] - SIDE[i] * 1620; return next(v for v in (x - SIDE[i] * k * 10 for k in range(60)) if 180 < min(abs(v - c) for c in CX) < 560 or L.GEAR_X - 400 < v < L.GEAR_X + 400)   # oil of the turbochargers goes down on the side of the cooler without water, clear of the crosshead branches
def oil_main(K):
    n = 'main lubricating oil'; y, z, od = OY, OZ, OD; pb = P['oil_piston']['stub']; tb = [turbo_x(i) - SIDE[i] * 180 for i in range(len(TX))]
    busy = [(b, 200) for b in GX] + [(c, 150) for c in CX] + [(t, 1330) for t in TX] + [(t, 150) for t in tb] + [(turbo_x(i), 240) for i in range(len(TX))]; main_run(K, n, (-900, y, z), (FE + 23650, y, z), od, cuts(-900, FE + 23650, busy), [(c, 27, 180) for c in CX] + [(t, 41, -90) for t in tb]); strap(K, GX, y, z, od, 3887, n)
    line(K, n, [(FE + 23650, y, z), (RX, y, z), (RX, RY, z), (RX, RY, 2500, 1)], od, 245); line(K, n, [(RX, RY, 2500), (RX, RY, 100, 1), (RX, RY, -1350), (RX, 3700, -1350)], od, 380, trim=(3, 0)); K.add(n + ' elbow foot', cyl(60, DECK + 16, -1350 - od / 2 - 60) + cyl(110, DECK, DECK + 16) + Pos(0, 0, 0) * box(-90, 90, -90, 90, -1350 - od / 2 - 60, -1350 - od / 2 - .2), GN, Pos(RX, 3300, 0))
    xp = RX - od / 2 - 24; guide_post(K, xp - 50, RY + 50, (), 2300, n + ' riser')
    for c in (-450, 1300): g = box(xp, xp + 14, RY - 225, RY + 225, c - 60, c + 60) - [Pos(xp, RY + e * leg(od), c) * Rot(0, 90, 0) * Cylinder(11.5, 60) for e in (1, -1)]; K.add(n + ' riser guide plate', g, GN); saddle(K, (RX, RY, c), od, n + ' riser', to=(-1, 0, 0), axis=(0, 0, 1))
    # piston cooling oil: a branch to every knee lever's bracket
    b = 'piston cooling oil'; p = pb['p']; s = half(K, p, (0, 1, 0), 60, b, C, spec=(70, 12, 50, 16, 4), start=45); zc = 3270; line(K, b, [(p[0], p[1] + s, p[2]), (p[0], y, p[2]), (p[0], y, zc - 54)], 60.3, 90, C); h = cock(K, (p[0], y, zc), (0, 0, 1), 60, (0, 1, 0), b, C); line(K, b, [(p[0], y, zc + h - 14), (p[0], y, z - od / 2 + 3)], 60.3, None, C); set_on(K, (p[0], y, z - od / 2 - 3), (0, 0, 1), 60.3, b, C)
    # the two ends of the bearing oil main inside the pan
    f = P['oil_main']['flanges']; m = 'bearing oil feed'; a = f[1]['p']; xf = a[0] + 135; half(K, a, f[1]['axis'], 168, m); xb = FE + 24330; line(K, m, [(a[0] + 5, a[1], a[2]), (xf, a[1], a[2]), (xf, 1395, a[2]), (xf, 1395, -1560), (xf, 2250, -1560, 1), (xf, 2380, -1560), (xb, RY, -1560), (xb, RY, -700), (RX + od / 2 - 4, RY, -700)], 168, 125); set_on(K, (RX + od / 2 + 3, RY, -700), (1, 0, 0), 168, m)
    a = f[0]['p']; half(K, a, f[0]['axis'], 168, m); K.add(m + ' reducer', reducer(od, 168, 150), paint(n), frame((-900, y, z), (-1, 0, 0))); xd = -1180 - 20; line(K, m, [(-1050, y, z), (xd, y, z), (xd, y, 3380), (xd, 2360, 2900), (xd, 2360, 1000, 1), (xd, 2360, -1560), (-2090, 2360, -1560), (-2090, 1395, -1560, 1), (-2090, 1395, a[2] + 0), (-2090, a[1], a[2]), (a[0] - 5, a[1], a[2])], 168, 125)
    # spray oil of the thrust bearing, the axial detuner, the damper
    t, ta = Vector(-1300, 1296, 1420), Vector(0, .865, .502); m = 'thrust bearing spray oil'; half(K, tuple(t), tuple(ta), 48, m); e = t + ta * 240; line(K, m, [tuple(t + ta * 5), tuple(e), (-1300, 2080, e.Z), (xd, 2180, e.Z), (xd, 2360 - 80, e.Z)], 48, 70); set_on(K, (xd, 2360 - 87, e.Z), (0, 1, 0), 48, m); grip(K, (-1300, 1700, e.Z), (0, 1, 0), 48, (1, 0, 0), 111, name=m)
    q = (FE + 23968, 2560, 862); line(K, 'detuner oil', [(q[0], q[1], q[2]), (q[0], q[1], 380), (q[0], RY - 160, 380)], 48, 60); set_on(K, (q[0], RY - 168, 380), (0, 1, 0), 48, 'detuner oil')
    x = FE + 25040; m = 'damper oil'; line(K, m, [(FE + 24862, 0, -405), (x, 0, -405), (x, 2450, -405), (x, 2450, -250 - XO / 2 + 3)], 34, 60); K.add(m + ' union', hex_nut(34, 40), 'brass', frame((FE + 24866, 0, -405), (1, 0, 0)), fast=True); set_on(K, (x, 2450, -250 - XO / 2 - 3), (0, 0, 1), 34, m)
    for c in (500, 1500): stand1(K, x, c, -405, 34, m)
    # servo oil and lubricating oil of the supply unit: across the free end over the drum cover, then along the fuel side
    m = 'servo oil supply'; xs = FE + 24230; xg = MD + 14390; xq = max(xs - 4000, xg + 600); line(K, m, [(RX + od / 2 - 4, RY, 2986), (xs, RY, 2986), (xs, 1500, 2986, 1), (xs, -800, 2986, 1), (xs, -1800, 2986), (FE + 23200, -1800, 2986, 1), ((xs + xg) / 2, -1800, 2986, 1), (xg, -1800, 2986), (xg, -1800, 3695)], 140, 200); set_on(K, (RX + od / 2 + 3, RY, 2986), (1, 0, 0), 140, m); half(K, (xg, -1800, 3700), (0, 0, -1), 140, m)
    for c in (611, -478): grip(K, (xs, c, 2986), (0, 1, 0), 140, (0, 0, 1), 3682 - 2986, name=m)
    m = 'supply unit oil'; x = MD + 13640; line(K, m, [(xg - 66, -1800, 2986), (x + 60, -1800, 2986), (x, -2020, 3160), (x, -2020, 4080), (MD + 13500, -2020, 4080)], 60, 80); half(K, (MD + 13495, -2020, 4080), (1, 0, 0), 60, m)
    for x in (-700, L.GEAR_X, FE + 23300): band(K, (x, y, z), (1, 0, 0), od, YEL, n)
    for x in (300, L.GEAR_X - 700): tag(K, (x, y, z), (0, 1, .1), 'MAIN LUB. OIL', od)
@stamped(lambda x, y, **_: Pos(x, y, 0), 'x y')
def stand1(K, x, y, z, od, name):
    """One post under a small pipe that runs across the engine."""
    t = z - od / 2 - 10; K.add(name + ' prop', box(x - 20, x + 20, y - 20, y + 20, DECK + 10, t - 8) - box(x - 16, x + 16, y - 16, y + 16, DECK + 9, t - 14), GN); K.add(name + ' prop head', Pos(x, y, t - 8) * plate(90, 70, 8, 4, [(e * leg(od), 0, 14) for e in (1, -1)]), GN); K.add(name + ' prop foot', Pos(x, y, DECK) * plate(120, 120, 10, 5), GN); K.bolts([Pos(x + a, y + b, DECK + 10) for a in (-44, 44) for b in (-44, 44)], 12, 10, False, 'engine', ZN, name + ' prop'); saddle(K, (x, y, z), od, name, axis=(0, 1, 0), t=8)
@memo
def ell(od, R): return revolve(Circle(od / 2) - Circle(od / 2 - wt(od)), Axis((R, 0, 0), (0, 1, 0)), 90)
def oil_crosshead(K):
    n = 'crosshead oil'; y, z, od = XY, XZ, XO; q = P['oil_crosshead']['stub']; p, o = q['p'], q['od']; xr = FE + 24270; yr = RE + od / 2 + 10; x1 = FE + 23770; yh = 2450; hx = HX[1] + 140
    main_run(K, n, (-1000, y, z), (FE + 23640, y, z), od, cuts(-1000, FE + 23640, [(b, 190) for b in BX] + [(c, 130) for c in CX]), [(c, o * .47, 180) for c in CX], (True, False)); line(K, n, [(FE + 23640, y, z), (x1, 1695, z), (x1, 1695, 3000), (xr, yr, 2300), (xr, yr, 1300, 1), (xr, yr, -250), (xr, yh, -250), (hx - 300, yh, -250, 1), (hx, yh, -250)], od, 140); on_rack(K, xr, RE, od, ZR[2:], n); K.add(n + ' header end', rev([(0, 0), (od / 2, 0), (od / 2, 12), (od * .4, 30), (0, 42)]), paint(n), frame((hx, yh, -250), (1, 0, 0)))
    strap(K, BX, y, z, od, 4222, n, up=False, dx=(-42,)); b = n + ' branch'; s = half(K, p, (0, 1, 0), o, b, C, spec=(88, 12, 68, 16, 4), start=45); R = y - p[1] - s; f = frame((p[0], p[1] + s, p[2]), (0, 1, 0), (0, 0, 1)); K.add(b + ' elbow', ell(o, R), paint(n), f, C); line(K, b, [(p[0], y, p[2] + R), (p[0], y, 3400, 1), (p[0], y, z - od / 2 + 3)], o, None, C); set_on(K, (p[0], y, z - od / 2 - 3), (0, 0, 1), o, b, C); K.add(b + ' elbow weld', seam(o), paint(n), Pos(p[0], y, p[2] + R), C, fast=True)
    for x in (-700, L.GEAR_X, FE + 23300): band(K, (x, y, z), (1, 0, 0), od, YEL, n)
def turbo_oil(K):
    """Per turbocharger: oil in with stop valve and orifice, oil out with a sight glass falling into the crankcase, gas drain to a tundish."""
    A, B, G_ = P['turbo_oil_in'], P['turbo_oil_out'], P['turbo_gas_drain']; yf = 5600; zt, zm = L.Z['gallery_top'], L.Z['gallery_mid']
    for i, t in enumerate(TX):
        s = SIDE[i]; xo = turbo_x(i); xi = xo - s * 180; n = 'turbocharger oil outlet'; od = B['od']; p = (t + B['p'][0], *B['p'][1:]); e = TF + 5; zw = 3230; yw = L.col_y(zw); sl = lambda y: zw + (y - yw) / 11
        zq = 5650; l = sight_glass(K, (xo, 5000, zq), (0, 0, 1), od, n); line(K, n, [(p[0], p[1] + e, p[2]), (p[0], yf, p[2]), (p[0], yf, 6520), (xo, yf, 6520 - abs(xo - p[0]) / 11), (xo, 5000, 6200), (xo, 5000, zq + l)], od, 165); line(K, n, [(xo, 5000, zq - l), (xo, 5000, 4900, 1), (xo, 5000, sl(5000)), (xo, 3600, sl(3600), 1), (xo, yw + 16, sl(yw + 16))], od, 200)
        w = frame((xo, yw, zw), (0, math.cos(WT), math.sin(WT))); K.add(n + ' wall flange', disc(165, 16, od / 2 + 1, [(math.cos(math.radians(45 * k)) * 138, math.sin(math.radians(45 * k)) * 138, 18) for k in range(8)]), GN, w * Pos(0, 0, 0.2)); K.bolts([w * a * Pos(0, 0, 16.2) for a in ring(8, 138)], 16, 16, False, 'engine', ZN, n + ' wall flange')
        for x, y, z, o, h in ((p[0], yf, zt, od, 250), (xo, 5000, zm, od, 250)): collar(K, x, y, z, o, h, n)
        n = 'turbocharger oil inlet'; o = A['od']; p = (t + A['p'][0], *A['p'][1:]); xk = t + 545; h = o * 1.15 + 60 + 1.5; zv = 5450; line(K, n, [(xi, OY + OD / 2 - 4, OZ), (xi, 4750, OZ), (xi, 4750, 4900, 2), (xi, 4750, zv - h)], o); K.valve((xi, 4750, zv), (0, 0, 1), o, (0, 1, 0), 'engine', CG, 'cast_painted_red', n); set_on(K, (xi, OY + OD / 2 + 3, OZ), (0, 1, 0), o, n)
        line(K, n, [(xi, 4750, zv + h), (xi, 4750, 6150), (xi, yf + 20, 6280), (xk, yf + 20, 6280), (xk, yf + 20, p[2]), (p[0], yf - 30, p[2]), (p[0], p[1] + TFI + 5, p[2])], o, 100)
        for x, y, z, h_ in ((xk, yf + 20, zt, 150), (xi, 4750, zm, 150)): collar(K, x, y, z, o, h_, n)
        n = 'turbocharger gas drain'; o = G_['od']; p = (t + G_['p'][0], *G_['p'][1:]); xg = t - 520; line(K, n, [(p[0], p[1] + TFG + 5, p[2]), (p[0], yf, p[2]), (p[0], yf, 6500), (xg, 5995, 6100), (xg, 5995, 4760)], o, 80); collar(K, p[0], yf, zt, o, 120, n); K.add('tundish', rev([(24, 0), (28, 0), (28, 50), (95, 150), (95, 162), (91, 162), (91, 152), (24, 52)]), GN, Pos(xg, 5995, 4560)); K.add('tundish pipe weld', seam(57), GN, Pos(xg, 5995, 4562), fast=True); line(K, 'tundish drain', [(xg, 5995, 4562), (xg, 5995, 2400, 1), (xg, 5995, DECK)], 57); collar(K, xg, 5995, zm, 57, 120, 'tundish drain'); sleeve(K, xg, 5995, 57, 'tundish drain')
        K.add('tundish bracket', box(xg - 5, xg + 5, 6024, 6060, 4290.4, 4600) + box(xg - 40, xg + 40, 6010, 6090, 4290.4, 4298) - Pos(xg, 5995, 4500) * Cylinder(29, 900), GN)

# ------------------------------------------------------------------ drains: two halves, each falling to its own end
DY, GY_ = -1560, -1400
def zs(x): m = L.GEAR_X; return 4560 - 130 * abs(x - m) / 12400                   # upper face of the drain brackets
def drains(K):
    n, m = 'piston underside drain', 'gland box drain'; o, g = 114, 60.3; zF = lambda x: zs(x) + o / 2 + 10; zG = lambda x: zs(x) + g / 2 + 10; ga = L.GEAR_AFTER
    for sg, xa, xb, cy in ((-1, L.GEAR_X - 275, -900, CX[:ga]), (1, L.GEAR_X + 275, FE + 23650, CX[ga:])):
        k = cuts(min(xa, xb), max(xa, xb), [(b, 150) for b in BX] + [(c + 490, 260) for c in cy], 3800)
        main_run(K, n, (xa, DY, zF(xa)), (xb, DY, zF(xb)), o, k, [(c + 560, 28, 0) for c in cy], (True, False)); main_run(K, m, (xa, GY_, zG(xa)), (xb, GY_, zG(xb)), g, [c + 160 for c in k], [(c + 420, 18, 0) for c in cy], (True, False))
    # between the wall and the platform's edge, then under the end crossing to the outside
    for x0, xp, xg, xq, xh, a, b in ((-900, -1110, -970, -2110, -2250, None, None), (FE + 23650, FE + 23870, FE + 23740, FE + 24420, FE + 24560, RF - 67, RF - g / 2 - 10)):
        zp, zq = zF(x0), zG(x0); u = [(x0, DY, zp), (xp, DY, zp), (xp, -1500, 3950), (xp, -1500, 3420), (xq, -1500, 3420)]; v = [(x0, GY_, zq), (xg, GY_, zq), (xg, GY_, 4180), (xg, -1515, 3950), (xg, -1515, 3300), (xh, -1515, 3300)]
        if a: line(K, n, u + [(xq, -1500, 2900), (xq, a, 2200)] + bypass(K, xq, a, -300, o, n), o, 110); line(K, m, v + [(xh, -1515, 2800), (xh, b, 2150), (xh, b, 1150, 1), (xh, b, DECK)], g, 100); on_rack(K, xq, RF, o, ZR, n); on_rack(K, xh, RF, g, ZR, m); sleeve(K, xq, a, o, n); sleeve(K, xh, b, g, m)
        else: line(K, n, u + bypass(K, xq, -1500, -500, o, n), o, 110); line(K, m, v + [(xh, -1515, 1150, 1), (xh, -1515, DECK)], g, 100); sleeve(K, xq, -1500, o, n); sleeve(K, xh, -1515, g, m)
    for x in BX: bracket(K, x, wall, DY - 90, zs(x), 100, 'drain', 'engine', [(DY, o), (GY_, g)]); saddle(K, (x, DY, zF(x)), o, n); saddle(K, (x, GY_, zG(x)), g, m)
    p, so = P['scav_drain']['p'], P['scav_drain']['od']; half(K, p, (0, -1, 0), so, n, C, spec=(73, 12, 54.6, 16, 4)); K.add(n + ' reducer', reducer(so, 60.3, 40), paint(n), frame((p[0], p[1] - 5, p[2]), (0, -1, 0)), C, fast=True); h = cock(K, (p[0], -1290, p[2]), (0, -1, 0), 60, (0, 0, -1), n, C); line(K, n + ' branch', [(p[0], -1195, p[2]), (p[0], -1290 + h - 14, p[2])], 60.3, None, C)
    q, go = P['gland_drain']['p'], P['gland_drain']['od']; half(K, q, (0, -1, 0), go, m, C); hh = cock(K, (q[0], GY_, 4760), (0, 0, 1), 48, (0, -1, 0), m, C, 200); line(K, m + ' branch', [(q[0], q[1] - 5, q[2]), (q[0], GY_, q[2]), (q[0], GY_, 4760 + hh - 12)], 48, 70, C)
    for x in CX: line(K, n + ' branch', [(x + p[0], -1290 - h + 14, p[2]), (x + p[0], DY, p[2]), (x + p[0], DY, zF(x + p[0]) + o / 2 - 3)], 60.3, 80); set_on(K, (x + p[0], DY, zF(x + p[0]) + o / 2 + 3), (0, 0, 1), 60.3, n); line(K, m + ' branch', [(x + q[0], GY_, 4760 - hh + 12), (x + q[0], GY_, zG(x + q[0]) + g / 2 - 3)], 48); set_on(K, (x + q[0], GY_, zG(x + q[0]) + g / 2 + 3), (0, 0, 1), 48, m)
    a, od = P['oil_drain']['p'], P['oil_drain']['od']; at = [Pos(CX[i] + a[0], a[1], a[2]) for i in range(0, L.N, P['oil_drain']['every'])]; [half(K, tuple(c.position), (0, 0, -1), od, 'sump drain') for c in at]; K.add('sump drain pipe', cyl(od / 2, -300, -5) - cyl(od / 2 - 12, -301, 0), GN, at); K.add('sump drain tank collar', tube(od / 2 + .2, od / 2 + 60, -306, -290), GN, at)
def bypass(K, x, y, z, od, name):
    """100A valve in the falling line and round it a 25A line with an orifice, after the drain diagram. Gives back the points of the line's own joints."""
    h = ball_valve(K, (x, y, z), (0, 0, 1), od, (0, 1 if y > 0 else -1, 0), name, turn=0); s = -1; K.add(name + ' bypass', bent([(x + s * (od / 2 - 3), y, z + 420), (x + s * 190, y, z + 420), (x + s * 190, y, z + 60)], 33.7, 45, 3), GN); K.add(name + ' bypass', bent([(x + s * 190, y, z - 60), (x + s * 190, y, z - 420), (x + s * (od / 2 - 3), y, z - 420)], 33.7, 45, 3), GN); k = cock(K, (x + s * 190, y, z), (0, 0, 1), 34, (s, 0, 0), name + ' bypass'); K.add(name + ' bypass orifice union', hex_nut(34, 30), 'brass', Pos(x + s * 190, y, z + 200), fast=True)
    line(K, name, [(x, y, z - h), (x, y, DECK)], od); return [(x, y, z + h)]

# ------------------------------------------------------------------ drains of the charge air coolers, after the maker's drain diagram: three mains on the floor of the exhaust side
AD = dict(D=((-1075, 877), 3730, 76), C=((-830, 623), 3336, 89), B=((-577,), 3164, 76)); AZ = 2060; AM = dict(B=(2950, 89, 'oily water drain'), C=(3130, 140, 'condensate drain'), D=(3320, 89, 'charging module drain'))
def air_drains(K):
    xe = TX[-1] + 420; x0 = -700; z0, fall = -1330, 1 / 160; Z_ = lambda x: z0 + (x - x0) * fall; dr = dict(D=330, C=60, B=-210)
    for k, (y, od, n) in AM.items():
        main_run(K, n, (x0, y, Z_(x0)), (xe, y, Z_(xe)), od, cuts(x0, xe, [(t + dr[k], 220) for t in TX] + [(x0 + 1300 + 2300 * i, 220) for i in range(12)], 4200 + 100 * len(k)), [(t + dr[k], 34, 0) for t in TX], (False, True)); line(K, n, [(x0, y, Z_(x0)), (x0 - 250, y, Z_(x0)), (x0 - 250, y, DECK)], od, 110); sleeve(K, x0 - 250, y, od, n)
    x = x0 + 1300
    while x < xe: stand(K, x, [(y, od) for y, od, n in AM.values()], Z_(x) - 80, 'drain mains'); [K.add('drain mains pad', box(-40, 40, -od * .3, od * .3, -80, -od * .36) - Rot(0, 90, 0) * Cylinder(od / 2 + .6, 200), 'stainless', Pos(x, y, Z_(x))) for y, od, n in AM.values()]; [K.add('drain mains U bolt', ubolt(od, 80 + 12 + 26), ZN, Pos(x, y, Z_(x)), fast=True) for y, od, n in AM.values()]; [K.add(f'drain mains nut M{2 * w}', hex_nut(2 * w), ZN, Pos(x, y + e * leg(od), Z_(x) - 92 - 1.6 * w - 1), fast=True) for y, od, n in AM.values() for w in ((6 if od < 80 else 8),) for e in (1, -1)]; x += 2300
    for t in TX:
        for k, (xs, yp, od) in AD.items():
            ym, om, n = AM[k]; xd = t + dr[k]; yd = 2948; zh = 1840
            for a in xs: half(K, (t + a, yp, AZ), (0, 0, -1), 76, n + ' stub', spec=flk(76))
            if len(xs) > 1:
                a, b = t + xs[0] - 130, t + xs[1] + 130; main_run(K, n + ' collecting', (a, yp, zh), (b, yp, zh), od, (), [(t + v, 33, 0) for v in xs] + [(xd, 33, 90)], (True, True)); [line(K, n + ' stub', [(t + v, yp, AZ - 5), (t + v, yp, zh + od / 2 - 3)], 76) for v in xs]; st = (xd, yp - od / 2 + 3, zh); set_on(K, (xd, yp - od / 2 - 3, zh), (0, 1, 0), 76, n)
                top = [st, (xd, yd, zh - 20)]
            else: top = [(t + xs[0], yp, AZ - 5), (t + xs[0], yp, 1640 + 200), (xd, yd, 1700)]
            c = cock(K, (xd, yd, -120), (0, 0, 1), 76, (0, 1, 0), n); g = sight_glass(K, (xd, yd, -640), (0, 0, 1), 76, n); line(K, n, top + [(xd, yd, 900, 1), (xd, yd, -120 + c - 16)], 76, 90); line(K, n, [(xd, yd, -120 - c + 16), (xd, yd, -360, 2), (xd, yd, -640 + g)], 76)
            line(K, n, [(xd, yd, -640 - g), (xd, yd, -880), (xd, ym, -900 - (ym - yd) * .2), (xd, ym, Z_(xd) + om / 2 - 3)] if ym - yd > 20 else [(xd, yd, -640 - g), (xd, ym, Z_(xd) + om / 2 - 3)], 76, 80); set_on(K, (xd, ym, Z_(xd) + om / 2 + 3), (0, 0, 1), 76, n)
            K.add(n + ' bypass', bent([(xd - 34, yd, 120), (xd - 105, yd, 120), (xd - 105, yd, -480), (xd - 34, yd, -480)], 33.7, 45, 3), GN); K.add(n + ' bypass orifice union', hex_nut(34, 44), 'brass', Pos(xd - 105, yd, -200), fast=True)
        a, b = t - 420, t + 480; yf = 2948 - 48; rack(K, a, b, yf, (300, 1200), (a + 60, b - 60), 'cooler drain'); [saddle(K, (t + v, 2948, z), 76, 'cooler drain', to=(0, -1, 0), axis=(0, 0, 1)) for v in dr.values() for z in (300, 1200)]

# ------------------------------------------------------------------ charge air cooler water: two mains, one over the other, under the middle platform
WY, WZ = 5726, (3190, 3702)
def coolers(K):
    q = P['cooler_water']; od, o = 318, q['od']; xe = (FE + 25150, FE + 24700); xv = 1900; zm = L.Z['gallery_mid']
    for k, (n, key) in enumerate((('cooler water inlet', 'inlet'), ('cooler water outlet', 'outlet'))):
        z = WZ[k]; px, py, pz = q[key]; at = [t + SIDE[i] * xv for i, t in enumerate(TX)]
        main_run(K, n, (100, WY, z), (FE + 23900, WY, z), od, cuts(100, FE + 23900, [(b, 210) for b in GX] + [(a, 230) for a in at], 3500 + 250 * k), [(a, o * .47, 90) for a in at], (True, False)); line(K, n, [(FE + 23900, WY, z), (xe[k], WY, z), (xe[k], WY, 1400, 1), (xe[k], WY, DECK)], od, 400); sleeve(K, xe[k], WY, od, n)
        for i, t in enumerate(TX):
            s = SIDE[i]; x = at[i]; b = n + ' branch'; g = wafer(K, (t + s * px, py, pz), (s, 0, 0), o, (0, -1, 0) if k == 0 else (0, 1, 0), b, gear=True); line(K, b, [(t + s * px + s * g, py, pz), (x, py, pz), (x, py, 4000 if k else 3900, 1) if 0 else (x, py, z), (x, WY - od / 2 + 4, z)], o, 330); set_on(K, (x, WY - od / 2 - 3, z), (0, 1, 0), o, b); collar(K, x, py, zm, o, 330, b); dial(K, (x + s * o / 2, py, 4420 + 60 * k), (s, 0, .5), 200, 'engine', b)
        for x in (600, FE + 23500): band(K, (x, WY, z), (1, 0, 0), od, BLUE, n)
        for x in (TX[0], TX[-1]): tag(K, (x, WY, z), (0, 1, 0), 'COOLER WATER ' + ('IN', 'OUT')[k], od)
    for x in [b for b in GX if b > 300]:
        zb = 3887; zl = WZ[0] - 200
        for y in (WY - 250, WY + 250): K.add('cooler water hanger', box(x - 40, x + 40, y - 5, y + 5, zl, zb - 14.2), GN)
        K.add('cooler water hanger head', box(x - 74, x + 74, WY - 262, WY + 300, zb - 14, zb - .2), GN); K.bolts([Pos(x + a, WY + e, zb - 14) * Rot(180, 0, 0) for a in (-50, 50) for e in (-215, 200)], 16, 26, True, 'engine', ZN, 'cooler water hanger')
        for z in WZ:
            t = z - od / 2 - 10; r = box(x - 70, x + 70, WY - 244.8, WY + 244.8, t - 14, t)
            for e in (1, -1): r -= cyl(11.5, t - 40, t + 9, x, WY + e * leg(od))
            K.add('cooler water hanger shelf', r, GN); saddle(K, (x, WY, z), od, 'cooler water')
    xm = FE + 24925; guide_post(K, xm, WY + 290, (), 2900, 'cooler water')
    for z in (-300, 900, 2300):
        r = box(xm - 460, xm + 460, WY + 169, WY + 183, z - 60, z + 60)
        for c in xe:
            for e in (1, -1): r -= Pos(c + e * leg(od), WY + 176, z) * Rot(90, 0, 0) * Cylinder(11.5, 60)
        K.add('cooler water guide plate', r, GN); K.add('cooler water guide spacer', box(xm - 45, xm + 45, WY + 183.2, WY + 189.8, z - 50, z + 50), GN); [saddle(K, (c, WY, z), od, 'cooler water riser', to=(0, 1, 0), axis=(0, 0, 1)) for c in xe]
FW = ((3642, 5640, 'feed water to the heater'), (5143, 5500, 'feed water from the heater'))
def feed_water(K):
    """Boiler feed water through the heater on every cooler: two mains under the cooler water mains."""
    z = 2740; od = 89; o = 76; xe = (FE + 24260, FE + 24060); zm = L.Z['gallery_mid']
    for k, (y, ym, n) in enumerate(FW):
        at = [t + SIDE[i] * 1690 for i, t in enumerate(TX)]; main_run(K, n, (300, ym, z), (FE + 23700, ym, z), od, cuts(300, FE + 23700, [(b, 150) for b in GX] + [(a, 160) for a in at], 3300 + 300 * k), [(a, 33, 0) for a in at], (True, False)); line(K, n, [(FE + 23700, ym, z), (xe[k], ym, z), (xe[k], ym, 1000 - 200 * k, 1), (xe[k], ym, DECK)], od, 140); sleeve(K, xe[k], ym, od, n)
        for i, t in enumerate(TX):
            s = SIDE[i]; x = at[i]; b = n + ' branch'; zv = 4900; half(K, (t + s * 1370, y, 5232), (s, 0, 0), o, b, spec=flk(o)); c = cock(K, (x, y, zv), (0, 0, 1), o, (0, 1, 0) if k == 0 else (0, -1, 0), b); line(K, b, [(t + s * 1375, y, 5232), (x, y, 5232), (x, y, zv + c - 16)], o, 110); line(K, b, [(x, y, zv - c + 16), (x, y, 4560, 1), (x, y, 2990 if k == 0 else 3000), (x, ym, 2930), (x, ym, z + od / 2 - 3)] if k == 0 else [(x, y, zv - c + 16), (x, y, 4560, 1), (x, y, 3200), (x, ym, 2960), (x, ym, z + od / 2 - 3)], o, 90); set_on(K, (x, ym, z + od / 2 + 3), (0, 0, 1), o, b); collar(K, x, y, zm, o, 130, b)
    for x in [b for b in GX if b > 300]:
        t = z - od / 2 - 10; r = box(x - 60, x + 60, 5420, WY - 255.2, t - 12, t) if 0 else box(x - 60, x + 60, 5410, 5730, t - 12, t)
        for y, ym, n in FW:
            for e in (1, -1): r -= cyl(9.5, t - 40, t + 9, x, ym + e * leg(od))
        K.add('feed water hanger shelf', r, GN); K.add('feed water hanger', box(x - 25, x + 25, 5722, 5730, t + .2, WZ[0] - 183.2) + box(x - 25, x + 25, 5410, 5418, t + .2, WZ[0] - 200 + 60), GN)
        K.add('feed water hanger lug', box(x - 25, x + 25, 5418.2, 5470.8, WZ[0] - 200, WZ[0] - 140), GN); [saddle(K, (x, ym, z), od, 'feed water', t=12) for y, ym, n in FW]

# ------------------------------------------------------------------ fuel to and from the supply unit
@memo
def lag(ro, ri, l): return Rot(0, 90, 0) * rev([(ri, 0), (ro - 6, 0), (ro, 6), (ro, l - 6), (ro - 6, l), (ri, l)])
FZ, FY = 3000, (-2295, -2480)
def fuel(K):
    od, ro = 108, 84; S = MD + 14100; top = FZ - ro - 10; m = MD; bx = [b for b in BX if b > MD + 16000]
    ends = ([(m + 13500, -2476, 4645), (m + 13575, -2476, 4645), (m + 13575, -2476, 4800), (m + 13575, -2130, 4800), (m + 13575, -2130, FZ), (m + 13800, -2130, FZ), (S, FY[0], FZ)], [(m + 13500, -2505, 4902), (m + 13620, -2505, 4902), (m + 13735, -2330, 4902), (m + 13735, -2130, 4902), (m + 13735, -2130, 3400), (m + 13735, -2480, 3200), (m + 13735, -2480, FZ), (S, FY[1], FZ)])
    for k, (n, xe) in enumerate((('fuel supply', FE + 25050), ('fuel return', FE + 25300))):
        y = FY[k]; half(K, [(m + 13495, -2476, 4645), (m + 13495, -2505, 4902)][k], (1, 0, 0), od, n); line(K, n, ends[k], od, 66 if k == 0 else 75); yr = RF - ro - 10; e = FE + 23600
        js = [S] + cuts(S, e, [(b, 330) for b in BX], 3000 + 160 * k); main_run(K, n, (S, y, FZ), (e, y, FZ), od, js[1:]); line(K, n, [(e, y, FZ), (xe, y, FZ), (xe, yr, FZ - 420), (xe, yr, 1300, 1), (xe, yr, DECK)], od, 160); sleeve(K, xe, yr, od, n)
        cs = [S - 100] + js[1:] + [xe - 150]
        for a, b in zip(cs, cs[1:]):
            c = 3; l = (b - a - 240) / c
            for i in range(c): K.add(n + ' lagging sheet', lag(ro, ro - 1.2, round(l - 3, 1)), 'lagging', Pos(a + 120 + i * l, y, FZ)); K.add(n + ' lagging wool', lag(ro - 1.4, od / 2 + .8, round(l - 3, 1)), 'lagging_cloth', Pos(a + 120 + i * l, y, FZ))
            K.add(n + ' lagging band', tube(ro + .2, ro + 1.2, -9, 9), 'stainless', [Pos(a + 120 + (i + .5) * l / 3, y, FZ) * Rot(0, 90, 0) for i in range(9)], fast=True)
        zb = [1200, 250, -700, DECK + 220]; [K.add(n + ' lagging sheet', Rot(0, 90, 0) * lag(ro, ro - 1.2, round(a - b - 60, 1)), 'lagging', Pos(xe, yr, a - 30)) for a, b in zip(zb, zb[1:])]; [K.add(n + ' lagging wool', Rot(0, 90, 0) * lag(ro - 1.4, od / 2 + .8, round(a - b - 60, 1)), 'lagging_cloth', Pos(xe, yr, a - 30)) for a, b in zip(zb, zb[1:])]
        on_rack(K, xe, RF, 2 * ro, ZR[1:3], n); [saddle(K, (x, y, FZ), 2 * ro, n) for x in bx]; tag(K, (MD + 18200, y, FZ), (0, -1, .3) if k else (0, 0, 1), 'FUEL OIL ' + ('SUPPLY', 'RETURN')[k], 2 * ro)
    for x in bx: bracket(K, x, wall, FY[1] - 130, top, 220, 'fuel line', 'engine', [(FY[0], 2 * ro), (FY[1], 2 * ro), (-1800, 140)]); saddle(K, (x, -1800, 2986), 140, 'servo oil supply')
    n = 'fuel leak drain'; x = m + 13620; half(K, (m + 13495, -2300, 3120), (1, 0, 0), 60, n); line(K, n, [(m + 13500, -2300, 3120), (x, -2300, 3120), (x, -2300, 1400, 1), (x, -2300, DECK)], 60, 60); sleeve(K, x, -2300, 60, n)
    n = 'filter tray drain'; x = m + 15800; half(K, (x, -2620, 3760), (0, 0, -1), 60, n); line(K, n, [(x, -2620, 3755), (x, -2620, 2750), (x, -2360, 2350), (x, -2360, 1300, 1), (x, -2360, DECK)], 60, 100); sleeve(K, x, -2360, 60, n)
def racks(K): rack(K, FE + 24280, FE + 25420, RF, ZR, (FE + 24310, FE + 24850, FE + 25390), 'fuel side'); rack(K, FE + 24150, FE + 25560, RE, ZR, (FE + 24372, FE + 25100, FE + 25530), 'exhaust side')
def build(K):
    import time; K.bolts = functools.partial(light_bolts, K)
    for f in (water_in, valve_mains, start_air, oil_main, oil_crosshead, turbo_oil, drains, air_drains, coolers, feed_water, fuel, strainer, pumps, racks, gauges):
        t = time.time(); f(K); print(f.__name__, round(time.time() - t, 1), end=' ', flush=True)

SHOTS = {'close': dict(eye=(-2300, -4300, 5700), at=(900, -1300, 4900), fov=40), 'free_end': dict(eye=(FE + 30500, 9000, 3600), at=(FE + 24300, 2600, 1300), fov=44), 'oil': dict(eye=(-3200, 5200, 4600), at=(1200, 1900, 3700), fov=38),
 'cut': dict(eye=(FE + 27400, 1500, 900), at=(FE + 24000, 4150, -1300), fov=34, cut=(RX, FE + 26500, 0, 4149, -1900, -200)), 'branch': dict(eye=(3600, -4600, 9600), at=(1050, -1500, 7900), fov=34), 'water': dict(eye=(3400, 4300, 9800), at=(300, 1200, 8100), fov=34)}
