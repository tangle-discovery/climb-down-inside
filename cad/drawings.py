#!/usr/bin/env python3
"""Shop drawings from the CAD: python3 cad/drawings.py [name ...] writes drawings/<name>.pdf and .svg.
Every drawn line is a cut or a view of the solid that the STEP file holds; every nominal is read from engine.json; tolerances come from the sources named on the sheet.
On an engine made with tools/variant.py every size, tolerance and thread on the sheet follows the same rules as the solid, and the sheet says so."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import cad.build
from cad.sheet import *
from cad.layout import Layout
from cad import info
from cad.labels import AS_BUILT, mm, tol, thread, stretch
P = Params(); G = Layout(P); u = G.u; OUT = ROOT / 'drawings'
q = lambda n: make(n, P, Layout)
YZ = lambda x=0: Plane(origin=(x, 0, 0), z_dir=(1, 0, 0)); XY = lambda z: Plane(origin=(0, 0, z), z_dir=(0, 0, 1)); XZ = lambda y=0: Plane(origin=(0, y, 0), z_dir=(0, -1, 0))
yz_ = lambda v: (v.Y, v.Z); xy_ = lambda v: (v.X, v.Y); xz_ = lambda v: (v.X, v.Z)
kg = lambda *n: f"{sum(q(k).meta['volume_m3'] * info.density(k) for k in n):,.0f} kg"

# Sizes typed below are sizes on the 960 bore. They go through mm, tol or thread of cad/labels.py, so no label can stay behind when the engine changes
def fit(k, now, was):
    """View scale: as designed for the 960, and the same place on the sheet for any other size."""
    return k if AS_BUILT else math.ceil(k * now / was * 10) / 10
rat = lambda *ks: ', '.join(f'1:{k:g}' for k in ks)
def sheet(no, title, material, ks, size, notes, **kw):
    if not AS_BUILT: notes = list(notes) + [f'This is engine {P.name}, scaled from the 14RT-flex96C (960 x 2500) by tools/variant.py.', 'The sources above are for the 960. Check every fit, thread and fillet again before cutting metal.']
    return Sheet(('96C' if AS_BUILT else P.name.split('-')[0]) + '-' + no, title, material, rat(*ks), size, notes=notes, **kw)


def piston():
    n = ['piston_crown', 'piston_skirt', 'spray_plate', 'piston_rod']; zc, zf = G.z_crown, G.z_foot_rod; rr = P('piston.rod_diameter') / 2; l = (zc - zf) / 4085; k1, k2, k3 = fit(10, max(u, l), 1), fit(4, u, 1), fit(1, u, 1); nb = P('piston.bolts')
    gh, gl, gd, hr, rw = [P('piston.' + k) for k in ('groove_height_upper', 'groove_height_lower', 'groove_depth', 'ring_height', 'ring_width')]; gt = lambda g: f'{hr:.3g} +{g - hr:.2f}/+{g - hr - .05 * u:.2f}'
    s = sheet('0340', 'PISTON: CROWN, SKIRT AND ROD', 'see list', (k1, k2, k3), 'A1', mass=kg(*n), notes=[
        f'Crown, skirt, spraying plate and rod in one stack, held by {nb} bolts {thread(48, 3)}, 1000 bar on the jack.', 'Diameters of crown, skirt, band, rod and grooves: maintenance manual group 0330-1 (MM2014).', 'Lengths: finished plan of an 11RT-flex96C, FD11 PDF 12. Lengths marked * are scaled from it, +/-3.',
        'Ring grooves chromium plated and ground. Rod hardened, ground and superfinished.', 'Finish and geometric tolerances are ours (no maker\'s sheet on file shows them).', 'Clean all oil bores; flush before the plate goes on.'])
    v = View(s, 95, 60, k1, 0, zf); H = ['///', '\\\\\\', 'xx', '///']
    for k, h in zip(n, H): v.section(q(k).shape.solids(), YZ(.01), yz_, h, MID)
    v.centre(0, zf - 150*u, 0, zc + 150*u)
    v.dim((0, zf), (0, zc), 30, f"{zc - zf:.0f} ±{tol(.5)}", 'v'); v.dim((-480*u, zc - P('piston.height')), (-480*u, zc), 40, f"{P('piston.height'):.0f}", 'v')
    v.leader((rr, zf + 1500*l), (128, v.p(0, zf + 1700*l)[1]), f"⌀{2 * rr:.0f} −{tol(.062)}/−{tol(.119)}\nwear limit ⌀{2 * rr - 1.2*u:.2f}", ha='left'); v.finish((rr, zf + 2300*l), '0.2', (0, 0)); v.leader((rr * .53, zf + 700*l), (128, v.p(0, zf + 800*l)[1]), f"oil bore ⌀{P('piston.rod_bore'):.0f}*")
    v.frame((rr, zf + 2000*l), (128, v.p(0, zf + 2080*l)[1]), ['CYL', tol(.02)]); v.frame((rr, zf + 2700*l), (128, v.p(0, zf + 2860*l)[1]), ['RUN', tol(.05), 'A']); v.datum((-120*u, zf), 'A', (0, -1)); v.leader((-60*u, zf), (60, 45), f'seat on the crosshead pin\n4 × {thread(52)} studs,\n2 dowels', ha='right')
    v.title(0, zc + 360*u, 'SECTION A-A', rat(k1) + ', on the cylinder axis')
    c = View(s, 330, 330, k2, 0, zc - 400*u)
    for k, h in zip(n, H): c.section([x for x in q(k).shape.solids()], YZ(.01), yz_, h, MID) if k != 'piston_rod' else None
    b = q('piston_rod').shape & box(-900*u, 900*u, -900*u, 900*u, zc - 760*u, zc); c.section(b.solids(), YZ(.01), yz_, '///', MID); c.centre(0, zc - 800*u, 0, zc + 60*u)
    rc, rt, rs, rb = [P('piston.' + k) / 2 for k in ('crown_diameter', 'top_land_diameter', 'skirt_diameter', 'band_diameter')]; tl, gp = P('piston.top_land'), P('piston.groove_pitch'); yt = c.p(0, zc)[1]; yb = c.p(0, zc - 720*u)[1]; xl, xr = c.p(-rc, 0)[0], c.p(rc, 0)[0]
    c.dim((-rt, zc - 40*u), (rt, zc - 40*u), yt + 20, f"⌀{2 * rt:.1f} −{tol(.1)} (top land)"); c.dim((-rs, zc - 640*u), (rs, zc - 640*u), yb - 14, f"⌀{2 * rs:.1f} 0/−{tol(.2)} (skirt)")
    c.leader((rc, zc - tl - 1.5 * gp + 12*u), (xr + 14, c.p(0, zc - 300*u)[1]), f"⌀{2 * rc:.1f} −{tol(.1)}\n(ring lands)"); c.leader((rb, _band()), (xr + 14, c.p(0, _band() - 40*u)[1]), f"⌀{2 * rb:.1f} 0/−{tol(.1)}\nbronze band, limit ⌀{P('tol.band_wear_limit'):.4g}", ha='left')
    c.dim((-rc, zc), (-rc, zc - tl), xl - 10, f"{tl:.0f} ±{tol(.2)}", 'v'); c.dim((-rc, zc - tl), (-rc, zc - tl - 3 * gp), xl - 10, f"3 × {gp:.1f}*", 'v'); c.dim((-rc, zc), (-rc, zc - P('piston.crown_height')), xl - 20, f"{P('piston.crown_height'):.0f}*", 'v'); c.dim((-rs, zc), (-rs, zc - P('piston.height')), xl - 30, f"{P('piston.height'):.0f} ±{tol(.3)}", 'v')
    c.dim((0, zc), (0, zc - P('piston.dish_depth')), c.p(60*u, 0)[0], f"{P('piston.dish_depth'):.0f}*", 'v'); wb = P('piston.wall_bore_r'); c.dim((-wb, zc - 520*u), (wb, zc - 520*u), yb - 24, f"{nb} × {thread(48, 3)} on ⌀{2 * wb:.0f}*")
    c.finish((-250*u, zc - 9*u), '3.2'); c.title(0, zc + 170*u, 'SECTION A-A, CROWN', rat(k2) + ', shaker bores blind, 85 in five rings')
    # ring pack detail
    d = View(s, 690, 420, k3, rc, zc - tl - gp / 2)
    ring = [q('piston_ring_1').shape, Rot(0, 0, 90) * q('piston_ring_2').shape]; a, bb = zc - tl - gp - 45*u, zc - tl + 26*u; bx = box(-3*u, 3*u, rc - 58*u, rc + 40*u, a, bb); d.section((q('piston_crown').shape & bx).solids(), YZ(.01), yz_, '///', THICK)
    for r in ring: d.section((r & bx).solids(), YZ(.01), yz_, 'xx', MID) if (r & bx) else None
    g0 = zc - tl; B2 = G.B / 2; d.l((B2, a), (B2, bb), lw=THICK); d.leader((B2, a + 12*u), (722, d.p(0, a + 12*u)[1]), f'liner bore ⌀{G.B:.0f}')
    d.dim((rc - gd, g0), (rc - gd, g0 - gh), 629, gt(gh), 'v'); d.dim((rc, g0), (rc, g0 - gp), 716, f'{gp:.1f}', 'v'); d.dim((rc - gd, g0 - 5*u), (rc, g0 - 5*u), d.p(0, bb)[1] + 6, f'{gd:.0f}'); d.leader((rc - 8*u, g0 - gh / 2), (722, d.p(0, g0 + 16*u)[1]), f'ring {hr:.3g} 0/−{tol(.03)} × {rw:.3g} ±{tol(.45)}\nside clearance {gh - hr - .05*u:.2f} to {gh - hr + .03*u:.2f}')
    d.title(rc - 10*u, bb + 26*u, 'DETAIL X', rat(k3) + f', grooves 1 and 2. Grooves 3 and 4: {gt(gl)}')
    x, y = 470, 236
    for i, r in enumerate([('ITEM', 'PART', 'MATERIAL', 'MASS')] + [(str(j + 1), k.replace('_', ' '), info.T[k]['material'].split(';')[0].split('(')[0][:46], kg(k)) for j, k in enumerate(n)]):
        for xx, t in zip((x, x + 12, x + 46, x + 146), r): s.text(xx, y - 6 * i, t, 6, ha='left', weight='bold' if i == 0 else 'normal')
        s.line([(x - 2, y - 6 * i - 3), (x + 166, y - 6 * i - 3)], .3)
    s.save(OUT / 'piston_stack'); return s
def _band():
    f = [f for f, t in zip(q('piston_skirt').shape.faces(), q('piston_skirt').tags) if t == 'band']; return at(max(f, key=lambda f: f.area))[2]

def _port_turn():
    """Angle that brings the middle of a port, at mid wall, onto the +X axis."""
    L = q('liner').shape; zm = (G.z_port0 + G.z_port1) / 2; r = G.B / 2 + 45*u; n = P('liner.ports')
    hit = [a for a in np.arange(0, 360 / n, .5) if not L.is_inside(Vector(r * math.cos(math.radians(a)), r * math.sin(math.radians(a)), zm))]; d = [a if a < 180 / n else a - 360 / n for a in hit] if hit and hit[0] == 0 else hit
    return -float(np.mean(d))
def liner():
    L, zj = q('liner').shape, G.z_joint; Lp = Rot(0, 0, 90 + _port_turn()) * L; z0 = G.z_liner0; R = G.B / 2; ph, pd = P('liner.port_height'), P('liner.port_drop'); rcl, ro, rl = P('liner.collar_radius'), P('liner.outer_radius'), P('liner.lower_radius'); zcol = zj - P('liner.collar_depth'); bdc = G.z_crown - G.S
    l = (zj - z0) / 3231; k1, k2 = fit(8, max(u, l), 1), fit(4, u, 1); k3 = fit(8, u, 1); k4 = fit(4, max(u, ph / 170), 1); plus = tol(P.d['tol']['liner_bore_plus']['v'] / (1 if AS_BUILT else u))
    s = sheet('0212', 'CYLINDER LINER', 'grey cast iron with vanadium and titanium, hard phase', sorted({k1, k2, k3, k4}, reverse=True), 'A1', mass=kg('liner'), notes=[
        'Bore 960 +0.23/0 at 20 °C: record of engine 3928, FD11 PDF 64 (measured +0.03 to +0.23).', 'Sizes marked * are scaled from the maker\'s section (OPS11 p175, FD11 PDF 6), +/-6 unless noted.', 'Number of ports and cooling bores is assumed: no sheet on file shows a count.', f"Port edges rounded R {mm(5)} inside, so rings do not hang. Port angle to the radius {P('liner.port_angle'):.0f}°, assumed.", f'At bottom centre the crown stands {pd:.0f} above the lower port edge: {ph - pd:.0f} of {ph:.0f} is open.', 'Bore plateau honed at 45 to 60°, hard phase standing proud. Finish values are ours.',
        f"Oil groove {P('liner.oil_groove_width'):.2g} wide, {P('liner.oil_groove_depth'):.2g} deep, in a zigzag from quill to quill, edges broken. Size assumed."])
    v = View(s, 150, 75, k1, 0, z0); v.section([L], YZ(.01), yz_, '///', MID); v.centre(0, z0 - 250*u, 0, zj + 250*u); xl, xr = v.p(-rcl, 0)[0], v.p(rcl, 0)[0]
    v.dim((-R, z0), (R, z0), v.p(0, z0)[1] - 14, f'⌀{G.B:.0f} +{plus}/0'); v.dim((-rcl, zj - 60*u), (rcl, zj - 60*u), v.p(0, zj)[1] + 14, f'⌀{2 * rcl:.0f}*'); v.dim((-rl, z0 + 30*u), (rl, z0 + 30*u), v.p(0, z0)[1] - 26, f'⌀{2 * rl:.0f}*')
    v.dim((-rcl, z0), (-rcl, zj), xl - 34, f'{zj - z0:.0f}* ±{tol(1)}', 'v'); v.dim((-rcl, zcol), (-rcl, zj), xl - 12, f'{zj - zcol:.0f}*', 'v'); v.dim((-ro, G.z_port0), (-ro, zj), xl - 23, f'{zj - G.z_port0:.0f}* ±{tol(.5)}', 'v'); zq = zj - P('liner.quill_drop'); v.dim((rcl, zq), (rcl, zj), xr + 12, f"{P('liner.quill_drop'):.0f}*", 'v')
    v.leader((ro, zq), (xr + 20, v.p(0, zq - 160*l)[1]), f"{P('liner.oil_quills')} oil quill bores,\nequally spaced"); v.leader((ro, zj - 1700*l), (xr + 20, v.p(0, zj - 1750*l)[1]), f'⌀{2 * ro:.0f}* outside'); v.finish((R - 2*u, zj - 2050*l), '1.0', (-26, 0)); s.text(v.p(120*u, 0)[0], v.p(0, zj - 2180*l)[1], 'plateau honed,\nall of the bore', 6, bg=True)
    v.frame((-R, zj - 2300*l), (v.p(-R + 120*u, 0)[0], v.p(0, zj - 2400*l)[1]), ['CYL', tol(.05)]); v.datum((-rcl + 40*u, zcol), 'A', (0, -1), 9); v.frame((R, zj - 700*l), (v.p(-250*u, 0)[0], v.p(0, zj - 800*l)[1]), ['PERP', tol(.1), 'A']); v.title(0, zj + 420 * k1 / 8, 'SECTION A-A', rat(k1) + ', through a cooling bore; ports see detail Y')
    # joint and collar
    c = View(s, 330, 372, k2, R, zcol); bx = box(-4*u, 4*u, R - 60*u, rcl + 40*u, zcol - 140*u, zj + 5*u); c.section((L & bx).solids(), YZ(.01), yz_, '///', THICK); ch = P('liner.cooling_bore_diameter')
    ya = c.p(0, zj)[1]; c.dim((R, zj), (rcl, zj), ya + 10, f'{rcl - R:.0f}*'); c.dim((rcl, zj), (rcl, zcol), c.p(rcl, 0)[0] + 12, f'{zj - zcol:.0f}*', 'v'); ap = P('liner.apr_height')
    c.dim((R, zj), (R, zj - ap), c.p(R, 0)[0] - 12, f'{ap:.0f} +{tol(.3)}', 'v'); c.leader((R + 6*u, zj - ap / 2), (c.p(R, 0)[0] - 22, c.p(0, zj + 60*u)[1]), "recess for the anti-polishing ring,\nassumed", ha='right')
    c.leader((R + 100*u, zj - 230*u), (c.p(rcl, 0)[0] + 24, c.p(0, zj - 60*u)[1]), f"{P('liner.cooling_bores')} cooling bores ⌀{ch:.0f}*,\ndrilled aslant"); c.finish((R + 150*u, zj), '1.6'); c.finish((rcl - 50*u, zcol), '1.6', (0, 0), -1); c.title(R + 100*u, zj + 160*u, 'DETAIL X, COLLAR', rat(k2))
    # ports with the crown at bottom centre
    d = View(s, 330, 150, k4, R, G.z_port0); bx = box(-30*u, 30*u, R - 150*u, ro + 120*u, G.z_port0 - 180 * k4 / 4, G.z_port1 + 160 * k4 / 4); d.section((Lp & bx).solids(), YZ(.01), yz_, '///', THICK)
    cr = q('piston_crown').shape & box(-3*u, 3*u, R - 150*u, R + 5*u, G.z_crown - 330*u, G.z_crown + 5*u); d.section((Pos(0, 0, -G.S) * cr).solids(), YZ(.01), yz_, 'xx', MID); x0 = d.p(ro, 0)[0]
    d.dim((ro, G.z_port0), (ro, G.z_port1), x0 + 26, f'{ph:.0f}* cut', 'v'); d.dim((R, bdc), (R, G.z_port1), d.p(R, 0)[0] - 46, f'{ph - pd:.0f} open at BDC', 'v'); d.dim((R, G.z_port0), (R, bdc), x0 + 12, f'{pd:.0f}*', 'v'); d.leader((R - 60*u, bdc), (d.p(R - 150*u, 0)[0] - 8, d.p(0, bdc - 90 * k4 / 4)[1]), 'crown rim at\nbottom centre', ha='right'); d.title(R, G.z_port1 + 260 * k4 / 4, 'DETAIL Y, PORT', rat(k4) + ', piston at bottom centre')
    # ring of ports
    e = View(s, 540, 400, k3, 0, 0); zm = (G.z_port0 + G.z_port1) / 2; e.section([L & box(-1e3*u, 1e3*u, -1e3*u, 1e3*u, zm - 40*u, zm + 40*u)], XY(zm), xy_, '///', MID); e.centre(-750*u, 0, 750*u, 0); e.centre(0, -750*u, 0, 750*u); e.leader((ro * math.cos(.5), ro * math.sin(.5)), (640, 470), f"{P('liner.ports')} ports (assumed), {P('liner.port_angle'):.0f}° to the radius,\nequally spaced"); e.frame((ro * math.cos(.5), ro * math.sin(.5)), (642, 455), ['POS', tol(1.0), 'A']); e.title(0, 900*u, 'SECTION B-B', rat(k3) + ', through the ports, seen from above')
    s.save(OUT / 'liner'); return s

def crosshead_pin():
    r, rs, b, a = P('crosshead_pin_diameter') / 2, P('crosshead.journal_small') / 2, P('crosshead.pin_length') / 2, P('crosshead.pin_center_length') / 2; h = P('crosshead.foot_height'); z0 = G.z_xh; S_ = Pos(0, 0, -z0) * q('crosshead_pin').shape; k = fit(5, u, 1)
    s = sheet('0330', 'CROSSHEAD PIN', '34CrMo4 or C45E forged, assumed', (k,), 'A2', mass=kg('crosshead_pin'), notes=['Journal 900 0/-0.10, play and wear limits: MM2014 0330-1.', 'Sizes marked * are scaled from OPS11 p192, p193, +/-6.', 'Journals hardened, ground and polished after all milling.', 'Finish and geometric tolerances are ours.', f'Break every oil hole edge R {mm(3)} and polish.'])
    v = View(s, 185, 215, k); v.section(S_.solids(), XZ(.01), xz_, '///', MID); v.centre(-b - 90*u, 0, b + 90*u, 0); v.centre(0, -r - 90*u, 0, r + 60*u)
    yb, yt = v.p(0, -r)[1], v.p(0, r)[1]; v.dim((-b, -rs), (b, -rs), yb - 20, f'{2 * b:.0f}* ±{tol(.5)}'); v.dim((-a, -r), (a, -r), yb - 9, f'{2 * a:.0f}* ±{tol(.2)}'); fx = P('crosshead.foot_x') / 2 + 6*u; v.dim((-fx, h), (fx, h), yt + 14, f'{2 * fx:.0f} +{tol(.5)}/0')
    v.dim((-a, -r), (-a, r), v.p(-b, 0)[0] - 24, f"⌀{2 * r:.0f} 0/−{tol('0.10') if AS_BUILT else tol(.1)}", 'v'); v.dim((-b, -rs), (-b, rs), v.p(-b, 0)[0] - 10, f'⌀{2 * rs:.0f}* 0/−{tol(.07)}', 'v'); c = P('crosshead.pin_bore') / 2; v.dim((b, -c), (b, c), v.p(b, 0)[0] + 10, f'⌀{2 * c:.0f}*', 'v'); v.dim((fx, 0), (fx, h), v.p(b, 0)[0] + 24, f'{h:.0f} ±{tol(.1)}', 'v')
    v.finish((-a * .72, r), '0.05', (0, 0)); v.finish((b - 90*u, rs), '0.1'); v.finish((60*u, h), '0.8', (6, 0))
    s.text(v.p(0, 0)[0], yt + 34, 'SECTION A-A', 8.5, weight='bold'); s.text(v.p(0, 0)[0], yt + 28.5, rat(k) + ', along the shaft', 6); ys = 193*u
    e = View(s, 455, 262, k); e.section(S_.solids(), YZ(.01), yz_, '///', MID); e.centre(-r - 70*u, 0, r + 70*u, 0); e.centre(0, -r - 70*u, 0, r + 60*u); e.dim((-ys, h), (ys, h), e.p(0, r)[1] + 12, f'{2 * ys:.0f} ±{tol(.2)}'); [e.centre(y_, h - 210*u, y_, h + 22*u) for y_ in (-ys, ys)]; e.leader((-ys, h - 30*u), (e.p(-r, 0)[0] - 6, e.p(0, r)[1] + 4), f'4 × {thread(52)}, {mm(195)} deep\n{mm(414)} × {mm(386)}', ha='right'); do = P('piston.oil_pipe') + 16*u
    e.leader((do / 2, r * .22), (e.p(r, 0)[0] - 24, e.p(0, -r)[1] - 6), f"oil return ⌀{do:.0f}*", ha='left'); e.datum((-r * .6, -r * .8), 'A', (-.6, -.8), 9); e.frame((r * .77, r * .64), (e.p(r, 0)[0] - 6, e.p(0, r)[1] - 4), ['CYL', tol(.01)]); s.text(455, e.p(0, r)[1] + 34, 'SECTION B-B', 8.5, weight='bold'); s.text(455, e.p(0, r)[1] + 28.5, rat(k) + ', at the piston rod seat', 6)
    v.frame((b - 60*u, -rs), (v.p(a, 0)[0] - 4, yb - 34), ['RUN', tol(.02), 'A'])
    s.save(OUT / 'crosshead_pin'); return s

def tie_rod():
    from cad.parts.frame import tie_ends
    z0, z1 = tie_ends(P, G); y = P('tie_rod.y'); th = P('tie_rod.thread_diameter'); hn = P('tie_rod.nut_height'); S_ = Compound([x for x in q('tie_rod').shape.solids() if x.center().Y > 0]).moved(Location((0, -y, 0))); so = S_.solids(); zn1, zn0 = G.z_jacket1 + 50*u, G.z_foot - 40*u; one = info.density('tie_rod') * sum(x.volume for x in so) / 1e9
    k1, k2 = fit(4, u, 1), fit(40, z1 - z0, 9500); st = stretch(zn1 - zn0)
    s = sheet('1903', 'TIE ROD WITH NUTS AND RINGS', '42CrMo4 or 34CrNiMo6, assumed', (k1, k2), 'A2', mass=f'{one:,.0f} kg', notes=[f"Thread {thread(140, 6)} and tightening: MM2014 0352-1, 1903-1.", 'Tighten in pairs: 100 bar, measure, 1000 bar, measure.', f'Stretch between the two readings {st}.', 'Heights marked * are scaled from FD11 PDF 6, +/-30.', 'Threads rolled after heat treatment.', 'Grease the free thread and fit the cap.'])
    w = View(s, 62, 75, k2, 0, z0); w.section(so, YZ(.01), yz_, None, THIN); w.dim((-70*u, z0), (-70*u, z1), 40, f'{z1 - z0:.0f}* ±{tol(3)}', 'v'); w.dim((125*u, zn0), (125*u, zn1), 82, f'{zn1 - zn0:.0f}* between nut faces', 'v'); s.text(62, 330, 'WHOLE ROD', 8.5, weight='bold'); s.text(62, 324.5, rat(k2), 6)
    v = View(s, 190, 252, k1, 0, zn1); bx = box(-300*u, 300*u, -300*u, 300*u, zn1 - 260*u, z1 + 5*u); cl = [x & bx for x in so]; v.section([y_ for x in cl if x for y_ in x.solids()], YZ(.01), yz_, ['///', '\\\\\\', 'xx', '...'], MID); v.centre(0, zn1 - 300*u, 0, z1 + 60*u); xt = v.p(200*u, 0)[0]
    v.dim((-th / 2, z1 - 60*u), (th / 2, z1 - 60*u), v.p(0, z1)[1] + 9, thread(140, 6)); v.dim((-125*u, zn1), (-125*u, zn1 + hn), v.p(-125*u, 0)[0] - 12, f'{hn:.0f}', 'v')
    v.leader((125*u, zn1 + 40*u), (xt + 8, v.p(0, zn1 + 70*u)[1]), f'round nut ⌀{mm(250)}, 6 holes ⌀{mm(20)}'); v.leader((180*u, zn1 - 25*u), (xt + 8, v.p(0, zn1 - 10*u)[1]), f"ring ⌀{mm(370)} / ⌀{P('tie_rod.bore'):.0f}, {mm(50)} thick"); v.dim((70*u, zn1), (70*u, z1), xt + 62, f'{z1 - zn1:.0f}* for the jack', 'v'); v.leader((68*u, zn1 - 200*u), (xt + 8, v.p(0, zn1 - 200*u)[1]), f'shank ⌀{mm(136)}, run-out R {mm(10)}'); v.finish((-50*u, zn1), '1.6', (-18, 0), -1); v.frame((125*u, zn1 + 8*u), (xt + 8, v.p(0, zn1 + 28*u)[1]), ['PERP', tol(.05), 'A']); v.datum((-60*u, z1 - 110*u), 'A', (-1, 0), 9); s.text(190, v.p(0, z1)[1] + 32, 'TOP END', 8.5, weight='bold'); s.text(190, v.p(0, z1)[1] + 26.5, rat(k1) + ', on the jacket', 6)
    d = View(s, 190, 96, k1, 0, zn0); bx = box(-300*u, 300*u, -300*u, 300*u, z0 - 5*u, zn0 + 240*u); cl = [x & bx for x in so]; d.section([y_ for x in cl if x for y_ in x.solids()], YZ(.01), yz_, ['///', '\\\\\\', 'xx', '...'], MID); d.centre(0, z0 - 60*u, 0, zn0 + 280*u); d.leader((125*u, zn0 - 70*u), (xt + 8, d.p(0, zn0 - 60*u)[1]), f'nut flush with the rod end\nwithin {mm(40)}'); d.leader((180*u, zn0 + 20*u), (xt + 8, d.p(0, zn0 + 30*u)[1]), 'ring under the bearing girder'); s.text(190, d.p(0, zn0 + 240*u)[1] + 19, 'LOWER END', 8.5, weight='bold'); s.text(190, d.p(0, zn0 + 240*u)[1] + 13.5, rat(k1) + ', under the bedplate', 6)
    x, y0 = 404, 380
    for i, r_ in enumerate([('JACK', 'STRETCH', 'DO'), ('100 bar', 'read L', 'both rods of one bearing'), ('1000 bar', st, 'nuts down with the bar'), ('0 bar', '', 'next pair')]):
        for xx, t in zip((x, x + 36, x + 80), r_): s.text(xx, y0 - 7 * i, t, 6, ha='left', weight='bold' if i == 0 else 'normal')
        s.line([(x - 2, y0 - 7 * i - 3.5), (x + 178, y0 - 7 * i - 3.5)], .3)
    s.save(OUT / 'tie_rod'); return s

def exhaust_valve():
    rd, rt, rs, L = P('valve.disc_diameter') / 2, P('valve.seat_throat') / 2, P('valve.stem_diameter') / 2, P('valve.spindle_length'); V = Pos(0, 0, -G.z_valve) * q('exhaust_valve').shape; T = Pos(0, 0, -G.z_valve) * q('valve_seat').shape; zy = lambda v: (v.Z, v.Y); k1, k2 = fit(5, u, 1), fit(2, u, 1)
    s = sheet('0260', 'EXHAUST VALVE SPINDLE AND SEAT', 'spindle Nimonic 80A; seat Cr-Mo-V steel, assumed', (k1, k2), 'A2', mass=f"{kg('exhaust_valve')} + {kg('valve_seat')}", notes=[f"Length {mm(1865)} and stroke {P('valve.stroke'):.3g}: FD11 PDF 15. Greatest stroke {mm(122.5)}.", 'Sizes marked * are scaled from it, +/-5.', f'Metal burnt off the face of the disc: repair at {mm(12)}, scrap at {mm(28)} (MSI-0203E rev. 2).', 'Cold, the seat touches at the outside; the warm disc bows and closes the rest.', 'Stem chromium plated over the guide length.', 'Finish and geometric tolerances are ours.'])
    v = View(s, 70, 320, k1, 0, 0); v.section(V.solids(), YZ(.01), zy, '///', MID); v.centre(-60*u, 0, L + 60*u, 0); v.dim((0, -rd), (L, -rs), 250, f'{L:.0f} ±{tol(.5)}'); v.dim((40*u, -rd), (40*u, rd), 52, f'⌀{2 * rd:.0f}* 0/−{tol(.3)}', 'v'); v.dim((1000*u, -rs), (1000*u, rs), v.p(1000*u, 0)[0], f'⌀{2 * rs:.0f}* −{tol(.05)}/−{tol(.08)}', 'v'); v.finish((1250*u, rs), '0.2'); v.frame((1450*u, rs), (v.p(1450*u, 0)[0] - 6, 350), ['RUN', tol(.03), 'A']); v.datum((1600*u, -rs), 'A', (0, -1), 8); v.leader((430*u, 110*u), (v.p(560*u, 0)[0], 358), 'six vanes 13° to the axis:\nthe leaving gas turns the valve', ha='left'); v.dim((L - 122*u, -rs), (L - 96*u, -rs), 292, mm(26)); v.leader((L - 109*u, rs - 7*u), (v.p(L, 0)[0] - 4, 364), 'groove for the two part collar', ha='right'); s.text(256, 390, 'SPINDLE', 8.5, weight='bold'); s.text(256, 384.5, rat(k1), 6)
    d = View(s, 150, 100, k2, rd, 0); bx = box(-3*u, 3*u, 40*u, 340*u, -30*u, 230*u); d.section((V & bx).solids(), YZ(.01), yz_, '///', THICK); d.section((T & bx).solids(), YZ(.01), yz_, '\\\\\\', THICK); d.l((40*u, 0), (rd - 24*u, 0)); d.leader((rd - 14*u, 48*u), (222, 168), f'seat 35° to the face, ground\nRa 0.4, {tol(.1)} open at the inside', ha='left'); d.leader((300*u, 175*u), (222, 192), f"{int(P('cover.cooling_bores')) // 2} cooling bores ⌀{mm(16)}, assumed", ha='left'); d.leader((rt, 150*u), (112, 215), f'throat ⌀{2 * rt:.0f}*', ha='right'); d.frame((rd - 22*u, 53*u), (224, 152), ['RUN', tol(.03), 'A']); d.leader((160*u, 0), (96, 74), 'face to the fire, 540 to 590 °C at load\n(DU1997 p902)', ha='left'); s.text(150, 236, 'SEAT, CLOSED', 8.5, weight='bold'); s.text(150, 230.5, rat(k2), 6)
    s.save(OUT / 'exhaust_valve'); return s

def crank_throw():
    from cad.parts.shaft import web_x
    S_ = q('crank_throw').shape; J = q('crankshaft_journal').shape; R = G.R; rp, rj = P('crankpin_diameter') / 2, P('main_journal_diameter') / 2; x0, x1 = web_x(P); p2 = G.p / 2; wr, zt = P('crank.web_radius'), R + P('crank.web_top_above_pin'); W = P('crank.web_width') / 2; Js = [Pos(sx * p2, 0, 0) * J for sx in (-1, 1)]
    k1 = fit(8, max(u, (wr + zt) / 2691), 1); k2 = fit(4, u, 1); sh = P('crank.shrink_ratio')
    s = sheet('3103', 'CRANK THROW WITH JOURNALS', 'forged steel S34CrNi class, assumed', (k1, k2), 'A1', mass=f"throw {kg('crank_throw')}, journal {kg('crankshaft_journal')}", notes=['Pin 404, webs 410: WNSD1997 fig 19. Pin and journal ⌀990: MM2014 0330-1, FD11 PDF 9.', 'Sizes marked * are scaled from FD11 PDF 6 and 7 and WNSD1997 fig 19, +/-10.', f'Shrink fit: oversize {sh:g} per 1000 of the bore, assumed; class rules set the limits.', 'Heat the web, not the journal. No key, no dowel. Mark the angle on both parts.', 'Grind the journals after shrinking. Roll or shot peen no fillet without a new calculation.', 'Finish and geometric tolerances are ours.'])
    v = View(s, 200, 190, k1); v.section(S_.solids(), XZ(.01), xz_, '///', MID)
    for j in Js: v.section((j & box(-p2, p2, -9e2*u, 9e2*u, -9e2*u, 9e2*u)).solids(), XZ(.01), xz_, '\\\\\\', MID)
    v.centre(-p2 - 60*u, 0, p2 + 60*u, 0); v.centre(-p2 + 100*u, R, p2 - 100*u, R); yb = v.p(0, -wr)[1]; yt = v.p(0, zt)[1]; xn = v.p(p2, 0)[0] + 8
    v.dim((-x0, R + rp), (x0, R + rp), yt + 10, f'{2 * x0:.0f} +{tol(.2)}/0'); v.dim((x0, zt - 60*u), (x1, P('crank.relief_bottom')), yt + 10, f'{x1 - x0:.0f}'); v.dim((-p2, -rj), (p2, -rj), yb - 22, f'{G.p:.0f} ±{tol(.3)} between bearings'); v.dim((-x1, -rj), (x1, -rj), yb - 10, f'{2 * x1:.0f}'); v.dim((-p2, 0), (-p2, R), v.p(-p2, 0)[0] - 22, f'{R:.0f} ±{tol(.5)}', 'v'); minus = '0.10' if AS_BUILT else tol(.1); v.dim((-p2, -rj), (-p2, rj), v.p(-p2, 0)[0] - 9, f'⌀{2 * rj:.0f} 0/−{minus}', 'v')
    v.leader((0, R + rp), (xn, yt - 6), f'pin ⌀{2 * rp:.0f} 0/−{minus}'); v.leader((0, R + P('crank.pin_bore') / 2 * .98), (xn, yt - 20), f"bore ⌀{P('crank.pin_bore'):.0f}*, weight and oil")
    v.frame((x0 * .5, R + rp), (xn, yt - 34), ['CYL', tol(.015)]); v.leader((x1 - 160*u, -rj), (xn, yb + 8), f'shrink fit ⌀{2 * rj:.0f}\noversize {sh * 2 * rj / 1000:.2f} ({sh:g} per 1000)'); v.finish((-p2 + 60*u, rj), '0.2', (3, 0)); v.finish((x0 * .1 - 60*u, R + rp), '0.1', (0, 0), -1); v.datum((p2 - 110*u, -rj), 'A', (0, -1), 9); s.text(200, yt + 34, 'SECTION A-A', 8.5, weight='bold'); s.text(200, yt + 28, rat(k1) + ', along the shaft', 6)
    rb = P('crank.pin_bore') / 2; e = View(s, 480, 190, k1); e.look(S_, (1, 0, 0), (0, 0, 1), yz_, skip=lambda y, z: math.hypot(y, z - R) < rb * 1.1); e.round(0, R, rb); e.centre(-W - 90*u, 0, W + 90*u, 0); e.centre(0, -wr - 90*u, 0, zt + 90*u); e.centre(-rp - 60*u, R, rp + 60*u, R); e.dim((-W, 60*u), (W, 60*u), yb - 10, f'{2 * W:.0f}*'); wp = P('crank.web_width_at_pin') / 2; e.dim((-wp, R), (wp, R), yt + 10, f'{2 * wp:.0f}* at the pin'); xw = e.p(W, 0)[0]; e.dim((W, 0), (W * .3, -wr), xw + 12, f'{wr:.0f}*', 'v'); e.dim((W, 0), (300*u, zt), xw + 12, f'{zt:.0f}*', 'v'); e.leader((W - 12*u, 215*u), (xw + 24, e.p(0, 520*u)[1]), f'rim R {mm(40)}, as forged'); s.text(480, yt + 34, 'VIEW ON THE WEB', 8.5, weight='bold'); s.text(480, yt + 28, rat(k1), 6)
    f = P('crank.fillet_radius'); d = View(s, 700, 440, k2, x0, R - rp); bx = box(-60*u, x0 + 230*u, -3*u, 3*u, R - rp - 190*u, R - rp + 130*u); d.section((S_ & bx).solids(), XZ(.01), xz_, '///', THICK); d.leader((x0 + f * .9, R - rp - f * .8 + 40*u), (d.p(x0 + 150*u, 0)[0] + 24, d.p(0, R - rp - 60*u)[1]), f'R {f:.0f}*, recessed {mm(14)} into\nthe web, Ra 0.4', ha='left'); yd = d.p(0, R - rp + 130*u)[1]; s.text(700, yd + 16, 'DETAIL X', 8.5, weight='bold'); s.text(700, yd + 10, rat(k2) + ', fillet under the pin', 6)
    s.save(OUT / 'crank_throw'); return s

def con_rod():
    L = P('rod_length'); l = L / 2880; up_ = Pos(0, 0, -G.z_xh); n = ['con_rod', 'crosshead_cover', 'crankpin_cover', 'con_rod_stud']; C = {k: up_ * q(k).shape for k in n}; body = Compound([x for k in n[:3] for x in C[k].solids()]); st = C['con_rod_stud'].solids(); x, y, X, Y = [P('con_rod.' + k) / 2 for k in ('small_end_thickness', 'small_end_width', 'big_end_thickness', 'big_end_width')]; R0, R1, D = P('con_rod.small_end_radius'), P('con_rod.big_end_radius'), P('con_rod.shank_diameter'); pal = -L + P('con_rod.big_end_height'); t = P('crosshead.shell_thickness')
    k = fit(10, max(u, (L + R0 + R1) / 4170), 1); a2 = lambda v: f'{v}0' if AS_BUILT else tol(v)
    s = sheet('0320', 'CONNECTING ROD', '42CrMo4 or C45E forged, assumed', (k,), 'A1', mass=f"{kg('con_rod', 'crosshead_cover', 'crankpin_cover', 'con_rod_stud', 'crosshead_shell', 'crankpin_shell')} complete", notes=['Printed sizes: FD11 PDF 13. Sizes marked * are scaled from it or from OPS11 p192, +/-8.', 'Bore both bearings in one setting with the covers on and the studs tight.', f'Studs: small end {thread(80, 6)}, 600 then 1000 bar; big end {thread(110, 6)}, 300 then 1000 bar (MM2014 0352-1).', f'Play: crosshead {a2(.5)} to {a2(.9)}, crankpin {a2(.5)} to {a2(.8)} (MM2014 0330-1).', f'Balance point {balance():.2f} of the length below the crosshead, from the solid.', 'Finish and geometric tolerances are ours.'])
    v = View(s, 180, 410, k); v.look(body, (1, 0, 0), (0, 0, 1), yz_); big = 9e2 * u
    for x_ in st:
        c_ = x_.center(); z0 = 217*u if abs(c_.X) > 9*u else pal
        if c_.X > -9*u: r_ = x_ & box(-big, big, -big, big, z0, z0 + big); v.section(r_.solids(), YZ(c_.X + .01), yz_, None, THIN) if r_ else None
    v.centre(0, R0 + 90*u, 0, -L - R1 - 90*u); v.centre(-y - 70*u, 0, y + 70*u, 0); v.centre(-Y - 70*u, -L, Y + 70*u, -L); yt, yb = v.p(0, R0)[1], v.p(0, -L - R1)[1]; xl, xr = v.p(-Y, 0)[0], v.p(Y, 0)[0]
    v.dim((-y, 0), (-Y, -L), xl - 24, f'{L:.0f} ±{tol(.3)}', 'v'); v.dim((-y, 150*u), (y, 150*u), yt + 10, f'{2 * y:.0f}'); v.dim((-Y, -L - 100*u), (Y, -L - 100*u), yb - 10, f'{2 * Y:.0f}'); v.dim((0, R0), (y, 0), xr + 10, f'{R0:.0f}', 'v'); v.dim((Y, -L), (0, -L - R1), xr + 10, f'{R1:.0f}', 'v'); v.dim((Y, pal), (Y, -L), xr + 10, f'{pal + L:.0f}*', 'v'); v.dim((-D / 2, -1400*l), (D / 2, -1400*l), v.p(0, -1400*l)[1], f'⌀{D:.0f}'); yb_ = P('con_rod.big_stud_y'); v.dim((-yb_, pal + 214*u), (yb_, pal + 214*u), v.p(0, pal + 214*u)[1] + 9, f'{2 * yb_:.0f}*'); v.finish((D / 2, -1100*l), '1.6', (0, 0)); s.text(180, yt + 32, 'VIEW ALONG THE SHAFT', 8.5, weight='bold'); s.text(180, yt + 26, rat(k), 6)
    w = View(s, 430, 410, k); H = ['///', '\\\\\\', '\\\\\\', 'xx']
    for k_, h in zip(n, H): w.section(C[k_].solids(), XZ(.01), xz_, h, MID) if k_ != 'con_rod_stud' else None
    w.centre(0, R0 + 90*u, 0, -L - R1 - 90*u); w.centre(-x - 70*u, 0, x + 70*u, 0); w.centre(-X - 90*u, -L, X + 90*u, -L); gp = P('con_rod.small_end_fork_gap'); w.dim((-x, 0), (x, 0), yt + 20, f'{2 * x:.0f} ±{tol(.2)}'); w.dim((-gp / 2, R0 - 60*u), (gp / 2, R0 - 60*u), yt + 9, f'{gp:.0f} +{tol(.5)}/0'); w.dim((-X, -L - 200*u), (X, -L - 200*u), yb - 10, f'{2 * X:.0f} −{tol(.1)}/−{tol(.3)}'); r1, r2 = P('crosshead_pin_diameter') / 2 + t, P('crankpin_diameter') / 2 + t; xn = w.p(X, 0)[0] + 24
    w.leader((x - 40*u, -r1), (w.p(x, 0)[0] + 14, w.p(0, -r1 - 60*u)[1]), f'bore for the shell ⌀{2 * r1:.0f}* H7'); w.leader((X - 40*u, -L + r2), (xn, w.p(0, -L + r2 + 60*u)[1]), f'bore for the shell ⌀{2 * r2:.0f}* H7'); w.leader((21*u, -1600*l), (xn, w.p(0, -1500*l)[1]), f'oil bore ⌀{mm(42)}, crosshead to crankpin'); w.frame((X - 60*u, -L + r2), (xn, w.p(0, -L + r2 - 60*u)[1]), ['//', '0.05 / 1000', 'A']); w.datum((x - 120*u, -r1), 'A', (0, -1), 9); w.finish((x - 330*u, -r1), '0.8', (0, 0), -1); s.text(430, yt + 42, 'SECTION A-A', 8.5, weight='bold'); s.text(430, yt + 36, rat(k) + ', along the shaft', 6)
    e = View(s, 690, 455, k); T = C['crosshead_cover']; e.look(T, (0, 0, 1), (0, 1, 0), xy_); e.section([z_ for z_ in st if z_.center().Z > -200*u], XY(217*u + 12*u), xy_, None, MID); e.centre(-x - 60*u, 0, x + 60*u, 0); e.centre(0, -y - 60*u, 0, y + 60*u); e.dim((-218*u, 519*u), (218*u, 519*u), e.p(0, y)[1] + 9, f'{mm(436)}*'); e.dim((x, -519*u), (x, 519*u), e.p(x, 0)[0] + 12, f'{mm(1038)}*', 'v'); ye = e.p(0, y)[1]; s.text(690, ye + 30, 'CROSSHEAD END FROM ABOVE', 8.5, weight='bold'); s.text(690, ye + 24, rat(k) + f', 4 × {thread(80, 6)}', 6)
    s.save(OUT / 'con_rod'); return s
def balance():
    """Share of the rod length from the crosshead down to the centre of gravity of the complete rod."""
    n = ('con_rod', 'crosshead_cover', 'crankpin_cover', 'con_rod_stud', 'crosshead_shell', 'crankpin_shell'); m = [q(k).meta['volume_m3'] * info.density(k) for k in n]
    return (G.z_xh - sum(a * q(k).meta['cg_mm'][2] for a, k in zip(m, n)) / sum(m)) / P('rod_length')

SHEETS = {'piston_stack': piston, 'liner': liner, 'crosshead_pin': crosshead_pin, 'tie_rod': tie_rod, 'exhaust_valve': exhaust_valve, 'crank_throw': crank_throw, 'con_rod': con_rod}
if __name__ == '__main__':
    OUT.mkdir(exist_ok=True)
    for n in sys.argv[1:] or SHEETS: SHEETS[n](); print('drawings/' + n, flush=True)
