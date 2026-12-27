#!/usr/bin/env python3
"""Eight ways this engine breaks: what sets each one off in the model's own numbers, what a person notices first, what goes, what the crew does.

Limits printed by the maker are quoted with the page (OPS11 = operating instructions, printed sheet and PDF page). Limits the
maker does not print are computed here and say so. sound.level is loudness against the running engine, 0 to 1, and like
sound.f_Hz it is a guess for the page unless src says otherwise. `when` is for the page: every line in it must be true.
Hand check: a rod heated by 100 K over 2.2 m grows 12e-6 x 100 x 2.2 = 2.6 mm; it was stretched by 14.6 and squeezed the frame by 2.8."""
import json
import numpy as np
import cycle as C
from common import ROOT, Engine, write, r3

e = Engine(); J = lambda n: json.loads((ROOT / 'analysis' / n).read_text())


def blow_by(load=0.85):
    """Share of the charge past the rings that lifts the exhaust by the 50 K the maker allows between cylinders. Every cylinder leaks in this sum; one alone sees much the same."""
    d = C.Design(e.d); a = C.solve(e.d, load=load, trace=False, d=d); lo, hi = 0.0, 0.05
    for _ in range(9):
        m = (lo + hi) / 2; r = C.solve(e.d, load=load, blowby=m, trace=False, d=d); lo, hi = (m, hi) if r['TexhBeforeTurbine'] - a['TexhBeforeTurbine'] < 50 else (lo, m)
    return m, a['pcomp'] - r['pcomp'], a['pcomp'], r['bsfc'] / a['bsfc'] - 1


def surge():
    """How much smaller the turbine's throat has to get, by dirt, before the match crosses the surge line at full load."""
    a0 = C.solve(e.d, load=1.0, trace=False); lo, hi = 0.0, 0.4; A = C.get(e.d, 'turbo.turbine_area') or a0['turbineArea']
    f = lambda q: C.solve(C.with_values(e.d, **{'turbo.turbine_area': A * (1 - q)}), load=1.0, trace=False)['surgeMargin']
    try:
        for _ in range(8): m = (lo + hi) / 2; lo, hi = (m, hi) if f(m) > 0 else (lo, m)
        return a0['surgeMargin'], m
    except C.BadInput: return a0['surgeMargin'], None


if __name__ == '__main__':
    tie, fc = J('tie_rods.json'), J('forces.json'); b, dp, pc, dfuel = blow_by(); sm, dirt = surge(); s = tie['tension']['16.5']; lost = tie['joint']['preload_that_may_be_lost_pct']
    heat = (s['rod_stretch_mm'] + s['frame_squeeze_mm']) * lost / 100 / (12e-6 * e('heights.jacket_height') * 1e3)
    xh = {(q['load'], q['cylinder']): q for q in fc['crosshead']['by_load']}; f, h = xh[(1.0, 'firing')], xh[(0.4, 'firing')]
    rows = [
     dict(id='broken-ring', part='piston_ring_1', storey=2, title='A piston ring sticks or breaks',
          trigger=f'More than {b * 100:.1f} % of the charge blows past the rings', when=[dict(var='cycle.blowby', op='>', value=r3(b, 2), unit='share of charge', kind='computed', src='analysis/failures.py: lifts that exhaust by the 50 K limit of OPS11 0250-1 note 9, PDF p59')],
          first_sign=f'One exhaust runs 50 C above the others, and its compression pressure is {dp:.0f} bar short of {pc:.0f}', first_sign_src='OPS11 0250-1 PDF p59 (50 C); 0820-1 PDF p145 (compression too low, rings leaking); pressure computed at 85 % load',
          fails='Hot gas strips the oil off the liner below the ring; next come scuffing, then fire under the piston', crew=['Give that cylinder more oil', 'Cut its fuel out for a while and see if it cools', 'Look at the rings through the scavenge ports at the next stop', 'Change the rings'], crew_src='OPS11 0840-1 PDF p150; 0820-1 PDF p145',
          sound=dict(kind='hiss', f_Hz=2000, per_rev=1, at_deg=10, level=.25, src='assumed'), line='That one is breathing. Put your hand by the drain under the piston and you will feel it.', src='OPS11 PDF p59, p145, p150'),
     dict(id='scavenge-fire', part='cylinder_jacket', storey=3, title='Fire under the piston',
          trigger='The space under a piston passes 80 C (alarm) and 120 C (automatic slow-down)', when=[dict(var='underPiston_C', op='>', value=80, unit='C', kind='published', src='OPS11 0250-1 PDF p58'), dict(var='cycle.blowby', op='>', value=r3(b, 2), unit='share of charge', kind='computed', src='sparks past the rings light the sludge: OPS11 0450-1 PDF p79')],
          first_sign='The under-piston alarm at 80 C, and that cylinder\'s exhaust climbing', first_sign_src='OPS11 0450-1 PDF p80',
          fails=f'The flap valves may need replacing and the rod gland may be hurt: the sheet has both checked. A tie rod heated {heat:.0f} K hotter than the frame over the height of the jacket would lose the {lost:.0f} % of pull that keeps the joint shut (computed)', crew=['Bring the power down', 'Cut the fuel to that cylinder', 'If you fear it will spread: stop, and fill the space with CO2', 'It should burn out in 5 to 15 minutes', 'Then stop and find out why'], crew_src='OPS11 0450-1 PDF p80',
          sound=dict(kind='rumble', f_Hz=30, per_rev=None, level=.5, src='assumed; the turbocharger may surge, OPS11 PDF p80'), line='Never open the door to have a look. The fire is waiting for exactly that.', src='OPS11 PDF p58, p79, p80'),
     dict(id='scuffing', part='liner', storey=2, title='Piston and liner tear at each other',
          trigger='The oil film fails: a dry oil quill, or a leaking ring, until the jacket water leaves that cylinder at 85 C (alarm) or 88 C (slow-down)', when=[dict(var='jacketOut_C', op='>', value=85, unit='C', kind='published', src='OPS11 0250-1 PDF p58'), dict(var='oilFeed_g_kWh', op='<', value=.35, unit='g/kWh', kind='assumed', src='half of the 0.7 g/kWh guide feed of TR2008 p17; nobody can say beforehand which cylinder goes')],
          first_sign='Three thermometers on one cylinder rise together: piston oil out, jacket water out, under-piston air', first_sign_src='OPS11 0840-1 PDF p150',
          fails='Ring faces weld and tear, the liner loses its honing, the skirt can seize', crew=['Cut the fuel to that cylinder', 'Turn its oil up', 'If it heats again when it fires, stop and let it cool before you open anything', 'Light damage: stone it smooth. Heavy: new piston and liner, or run with the piston out'], crew_src='OPS11 0840-1 PDF p150; 0540-1 PDF p104',
          sound=dict(kind='squeal', f_Hz=900, per_rev=2, level=.35, src='assumed'), line='Same oil, same fuel, same water as the other thirteen. Nobody can tell you why this one.', src='OPS11 PDF p58, p104, p150; Golothan 1977'),
     dict(id='crosshead-wipe', part='crosshead_shell', storey=4, title='The crosshead bearing wipes',
          trigger='Its own high-pressure oil falls below 9 bar above 70 rpm and 40 % fuel', when=[dict(var='crossheadOil_bar', op='<', value=9, unit='bar', kind='published', src='OPS11 0250-1 PDF p58: alarm 10, slow-down 9'), dict(var='load', op='>', value=.4, unit='of full', kind='published', src='OPS11 0250-1 note 3 PDF p59; 0535-1 PDF p103')],
          first_sign='The oil pressure alarm at 10 bar. After that, heat and mist', first_sign_src='OPS11 0250-1 PDF p58; 0840-1 PDF p150',
          fails=f'White metal smears. The pin only rocks {fc["crosshead"]["swing_deg"]:.0f} degrees and never turns, so it cannot drag oil in: it must be pushed in while the load is off. At full load that is {f["degrees_below_oil_1.1_MPa"]:.0f} degrees of each turn with 11 bar oil and {f["degrees_below_oil_0.54_MPa"]:.0f} with bearing oil at 5.4; at 40 % load {h["degrees_below_oil_1.1_MPa"]:.0f} and {h["degrees_below_oil_0.54_MPa"]:.0f} (computed)', crew=['Come down to 40 % load', 'Raise the main bearing oil as far as it goes: it now feeds the crosshead too', 'Get the pump back; this is not a way to run', 'If a bearing smokes: stop, and leave the doors shut'], crew_src='OPS11 0535-1 PDF p103; 0820-1 PDF p146; 0460-1 PDF p82',
          sound=dict(kind='knock', f_Hz=120, per_rev=1, at_deg=320, level=.45, src=f'angle computed: the load leaves the shell near {f["least_at_deg"]:.0f} deg; pitch assumed'), line='Every other bearing makes its own oil film. This one has to be fed by force.', src='OPS11 PDF p58, p59, p82, p103, p146; analysis/forces.py'),
     dict(id='crankcase-explosion', part='crankpin_shell', storey=4, title='Oil mist finds a hot bearing',
          trigger='A part runs hot enough to boil oil into mist, and the mist detector passes its limit', when=[dict(var='oilMist', op='>', value=1, unit='of the alarm limit', kind='published', src='OPS11 0460-1 PDF p82; the sheet prints no number for the limit')],
          first_sign='The oil mist alarm', first_sign_src='OPS11 0460-1 PDF p82',
          fails='The mist burns in one slap of pressure. Relief doors lift; if air gets in, the second one is worse', crew=['Stop the engine at once', 'Get away from the side with the relief doors', 'Open nothing for at least 20 minutes', 'Then look for the hot part, with an extinguisher in reach'], crew_src='OPS11 0460-1 PDF p82; 0820-1 PDF p149',
          sound=dict(kind='rumble', f_Hz=12, per_rev=None, level=1, src='assumed'), line='Twenty minutes by the clock, and they are long ones. The door stays shut.', src='OPS11 PDF p82, p149; Burgoyne and Newitt 1955'),
     dict(id='overspeed', part='crankshaft', storey=4, title='The propeller comes out of the water',
          trigger='The shaft passes 117 rpm, 115 % of rated', when=[dict(var='rpm', op='>', value=r3(1.15 * e('rating.speed'), 4), unit='rpm', kind='published', src='OPS11 0850-1 PDF p164: control system reports more than 115 % nominal speed; 104 to 108 % is for sea trials only, PDF p23')],
          first_sign='The rev counter runs up in a heavy sea', first_sign_src='OPS11 0850-1 PDF p164',
          fails=f'Everything that is thrown grows with the square of speed: {1.15 ** 2:.2f} times the usual pull on the crosshead and bearing studs at 115 %', crew=['The safety system cuts the fuel by itself', 'Bring the speed setting down in heavy weather', 'Switch on heavy sea mode'], crew_src='OPS11 0850-1 PDF p164; 0820-1 PDF p146',
          sound=dict(kind='rumble', f_Hz=2, per_rev=1, level=.7, src='assumed'), line='She lifts her stern and the load is gone. Listen: she is running away with nothing to push.', src='OPS11 PDF p23, p146, p164'),
     dict(id='surge', part='turbocharger', storey=1, title='The turbocharger coughs',
          trigger='The compressor crosses its surge line', when=[dict(var='cycle.surgeMargin', op='<', value=0, unit='share of flow', kind='computed', src=f'analysis/turbo.py: {sm * 100:.0f} % in hand at full load' + (f'; gone when dirt has shut {dirt * 100:.0f} % of the turbine throat' if dirt else ''))],
          first_sign='A short, loud howl, and the scavenge pressure gauge swinging', first_sign_src='OPS11 0820-1 PDF p148; 0500-1 PDF p83',
          fails='Once in a while: nothing, only less air. Again and again: bearings and blades', crew=['Bring the speed down until it stops', 'Look for a cylinder that has gone out', 'Wash the turbocharger, the air cooler and the filters'], crew_src='OPS11 0820-1 PDF p148; 0500-1 PDF p83',
          sound=dict(kind='rumble', f_Hz=5, per_rev=None, level=.9, src='published as a short loud howling; pitch assumed'), line='She coughs up there when something is dirty. Look at the cooler and the filters before you blame her.', src='OPS11 PDF p83, p148; analysis/turbo.py'),
     dict(id='broken-tie-rod', part='tie_rod', storey=4, title='A tie rod lets go',
          trigger=f'One rod has lost more than {lost:.0f} % of its pull, by a slack nut or a crack', when=[dict(var='tieRodPull', op='<', value=r3(1 - lost / 100, 2), unit='of 5.2 MN', kind='computed', src='analysis/tie_rods.py')],
          first_sign=f'Nothing you can hear at once. The joint between column and bedplate works, and rust-coloured oil weeps from it. With the jack on, the nut comes loose before 1000 bar', first_sign_src='the working joint is computed; the weeping is assumed from other fretting joints; the 1000 bar test is MM2014 1903-1',
          fails=f'The joint opens at every firing and the next rods carry it. With one rod gone the jacket lifts {tie["cases"]["one broken"]["jacket_lifts_mm"]:.1f} mm instead of {tie["cases"]["all tight"]["jacket_lifts_mm"]:.1f}, and the neighbours keep {min(tie["cases"]["one broken"]["least_clamp_at_neighbours_MN"]):.1f} of 5.2 MN (computed)', crew=['Bring the power down', 'Pull the pair to 1000 bar and try the nut with a feeler gauge', 'New rod: lift it the last few millimetres by hand chain, not by crane', 'Check them all: one year after commissioning, then every four years'], crew_src='MM2014 1903-1; RTA58T maintenance manual 1903-1 for the hand chain',
          sound=dict(kind='tick', f_Hz=r3(tie['note_of_the_long_part_Hz']['half slack'], 2), per_rev=1, at_deg=12, level=.2, src='pitch computed: a half slack rod sways at this rate, a tight one at %.0f' % tie['note_of_the_long_part_Hz']['tight']), line='Thirty-two of them hold this ship\'s engine shut, and not one of them ever moves. If one does, you want to know.', src='MM2014 1903-1; analysis/tie_rods.py')]
    write('failures.json', rows)
    print(f'{len(rows)} failures. Blow-by {b * 100:.1f} % lifts the exhaust 50 K, costs {dp:.0f} bar of compression and {dfuel * 100:.0f} % fuel; surge margin {sm * 100:.0f} %, gone at {0 if dirt is None else dirt * 100:.0f} % turbine fouling; {heat:.0f} K in the jacket slackens a tie rod to its limit')
