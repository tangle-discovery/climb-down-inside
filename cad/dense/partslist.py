"""parts.csv of the dense machine: one line for every kind of piece, with its number in the engine, its material, how it is made and its mass from the solid's volume.
  python3 -m cad.dense.partslist DIR          read every NAME.parts.json under DIR (cad/dense/export.py writes them), write parts.csv and cad/dense/mass_check.json; files that are not in DIR keep their old lines
  python3 -m cad.dense.partslist --check DIR  write nothing: compare the files in DIR with parts.csv and stop with an error when a count or a mass has drifted
A material word of the kit says how a piece looks. The grade behind it is ours unless a source is named: no maker's bill of materials is in hand. What the older list knew about a piece (cad/info.py) is kept where the piece lives on."""
import csv, json, re, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT))
from cad import info
E = json.loads((ROOT / 'engine.json').read_text())

# word of the kit: grade, density kg/m3, how a piece of it is made. All assumed: the usual choice for that duty, densities from common tables.
CAST, PLATE, BAR = 'sand casting, machined where it seats, painted', 'plate cut to shape, folded or welded, painted', 'turned from bar'
GRADE = {
 'cast_iron': ('EN-GJL-250 grey cast iron', 7200, 'casting, turning'), 'steel_forged': ('42CrMo4 forged steel', 7850, 'forging, turning, milling'), 'steel_turned': ('C45E steel', 7850, 'forged or cut from bar, turned'), 'steel_ground': ('42CrMo4 steel, hardened', 7850, 'turning, hardening, grinding'),
 'steel_bright': ('42CrMo4 steel, class 8.8 where it is a screw', 7850, 'cut from bright bar'), 'steel_zinc': ('steel, class 8.8 where it is a screw, zinc plated', 7850, 'pressed or cut from bar, zinc plated'), 'steel_galv': ('S235JR steel, hot dip galvanised', 7850, 'cut, welded, dipped in zinc'),
 'steel_black': ('42CrMo4 steel, class 10.9 where it is a screw, blackened', 7850, 'cut from bar, blackened'), 'steel_hot': ('16Mo3 heat resisting steel', 7850, 'rolled or forged, turned, welded'), 'stainless': ('X5CrNi18-10 stainless steel (1.4301)', 7900, 'cut from bar or sheet'), 'chrome': ('steel with a hard chromium face', 7850, 'turning, chromium plating, grinding'),
 'nimonic': ('Nimonic 80A', 8190, 'forging, turning, grinding'), 'steel_plate_raw': ('S275JR steel plate', 7850, 'plate cut, rolled, welded'), 'checker_plate': ('S235JR checker plate', 7850, 'cut from rolled checker plate'),
 'bronze': ('CuSn12 bronze', 8800, 'casting, turning'), 'brass': ('CuZn39Pb3 brass', 8470, 'turned from bar'), 'copper': ('Cu-DHP copper', 8940, 'drawn or rolled, bent'), 'aluminium': ('EN AC-43000 aluminium casting', 2650, 'casting, milling'), 'white_metal': ('SnSb8Cu4 tin white metal', 7390, 'cast onto its steel back, bored'), 'soft_iron': ('soft iron', 7850, 'turned'),
 'lagging': ('hot dip galvanised sheet steel', 7850, 'sheet cut, folded, screwed'), 'lagging_cloth': ('mineral wool mat behind glass cloth', 120, 'cut, sewn, laced on'), 'gasket': ('aramid fibre sheet with nitrile rubber', 1800, 'cut from sheet'), 'rubber': ('FKM or NBR rubber', 1500, 'moulded'), 'braid': ('hose of PTFE and stainless braid, counted as filled', 3000, 'bought by the metre, swaged'), 'cable': ('copper cores in rubber or PVC', 3000, 'bought by the metre, cut'), 'cable_blue': ('copper cores in rubber or PVC', 3000, 'bought by the metre, cut'),
 'glass': ('glass', 2500, 'bought'), 'dial': ('aluminium sheet, printed', 2700, 'stamped, printed'), 'plate_brass': ('CuZn37 brass sheet', 8440, 'stamped, engraved'), 'plate_white': ('laminated plastic', 1400, 'cut, engraved or moulded'), 'plastic_red': ('polyamide', 1140, 'moulded'), 'plastic_black': ('polyamide', 1140, 'moulded'), 'plastic_yellow': ('polyamide', 1140, 'moulded'), 'lamp': ('glass or acrylic tube', 1200, 'bought'),
 'oil': ('lubricating oil', 890, 'filled in'), 'wood': ('pine', 500, 'sawn'), 'soot': ('soot', 1800, 'left by the fire'), 'primer_red': (*('EN-GJL-250 grey cast iron', 7200), CAST), 'cut_face': ('S275JR steel', 7850, PLATE)}
def grade(w):
    if w in GRADE: return GRADE[w]
    if w.startswith('cast_painted'): return 'EN-GJL-250 grey cast iron', 7200, CAST
    if w.startswith(('steel_painted', 'checker_painted')): return 'S275JR steel' if w.startswith('steel') else 'S235JR checker plate', 7850, PLATE
    raise SystemExit(f'partslist.py has no grade for the material word {w}')
# a piece whose word says how it looks and not what it is: (file, what the name must match, grade, density, how made, 'published' or 'assumed', source)
OTHER = [('bedplate', r'^epoxy chock', 'epoxy chocking resin', 1600, 'poured in place under the bedplate', 'assumed', ''), ('jackets', r'^cylinder liner,', 'grey cast iron with vanadium and titanium', 7200, 'casting, boring, plateau honing', 'assumed', 'TR2008 p17 asks for enough hard phase and names no grade'),
         ('valves', r'^valve spindle|^stem|spindle, head', 'Nimonic 80A', 8190, 'forging, turning, chromium plating, grinding', 'published', 'TR2008 p17'),
         ('valves', r'^air spring housing', 'EN-GJS-400 ductile iron', 7100, CAST, 'assumed', '')]
# how a piece is made when its name says it better than its material
MADE = [(r'\b(weld|bead)\b', 'laid by welding'), (r'lettering|painted|stamp|\bmark\b|label|number', 'engraved, stamped or painted'), (r'\bspring\b(?! (plate|carrier|housing|collar|cap))', 'wound from wire, hardened'), (r'^(?!.*(plate|ring|cap)).*\b(bolt|screw|stud)\b( M\d+)?$', 'headed or cut from bar, thread rolled'), (r'\bnut\b( M\d+)?$', 'forged or cut from bar, tapped'), (r'\bwasher\b', 'stamped from strip'), (r'O ring', 'moulded'), (r'\bcable\b', None)]
# pieces that live on from the older list: file, name, its old name. That line lends its material, process, place, hold, room for the tool and source of sizes
OLD = {f'{f}/{n}': o for f, d in {
 'pistons': {'piston crown': 'piston_crown', 'piston skirt': 'piston_skirt', 'piston rod': 'piston_rod', 'spray plate': 'spray_plate', 'elastic stud M48': 'piston_bolt', 'stuffing box housing half': 'gland_box', **{f'piston ring {i}': f'piston_ring_{i}' for i in (1, 2, 3, 4)}},
 'running': {'crosshead pin': 'crosshead_pin', 'crosshead middle part': 'crosshead_middle', 'guide shoe': 'guide_shoe', 'pin retainer plate': 'crosshead_retainer', 'rod foot stud M52': 'piston_rod_stud', 'connecting rod': 'con_rod', 'crosshead bearing cover': 'crosshead_cover', 'crankpin bearing cover': 'crankpin_cover', 'top end stud M80': 'con_rod_stud', 'bottom end stud M110': 'con_rod_stud',
             'crosshead bearing shell': 'crosshead_shell', 'crankpin bearing shell': 'crankpin_shell', 'shell locking segment': 'locking_segment', 'lower knee lever tube': 'oil_lever_lower', 'upper knee lever tube': 'oil_lever_upper'},
 'jackets': {'cylinder liner': 'liner', 'anti-polishing ring': 'anti_polishing_ring', 'liner support ring': 'support_ring', 'oil quill body': 'lube_quill', 'cylinder jacket casting': 'cylinder_jacket', 'tie rod, upper half': 'tie_rod', 'tie rod, lower half': 'tie_rod'},
 'covers': {'cylinder cover': 'cylinder_cover', 'cover stud': 'cover_stud', 'starting air valve housing': 'starting_valve', 'water guide ring': 'water_guide'},
 'valves': {'valve seat ring': 'valve_seat', 'valve spindle, head and vanes': 'exhaust_valve', 'air piston': 'air_spring_piston', 'valve cage casting': 'valve_cage', 'cage stud M64': 'valve_cage_stud', 'actuator housing': 'valve_actuator'},
 'fuel': {'fuel rail': 'fuel_rail', 'servo oil rail': 'servo_rail', 'actuator pipe': 'actuator_pipe', 'injector holder': 'injector_1', 'high-pressure pipe, left': 'injection_pipe', 'high-pressure pipe, rear': 'injection_pipe', 'high-pressure pipe, right': 'injection_pipe', 'rail box rear sheet': 'rail_unit'},
 'bedplate': {'main bearing cap': 'main_bearing_cap', 'main bearing lower shell': 'main_bearing_shell', 'main bearing upper shell': 'main_bearing_shell', 'main bearing cap stud': 'main_bearing_stud', 'cross girder casting': 'bedplate_girder', 'outer wall plate': 'bedplate_side', 'oil pan': 'bedplate_pan', 'thrust pad, driving end': 'thrust_bearing', 'thrust pad, free end': 'thrust_bearing'},
 'frames': {'A-frame wall plate': 'column_frame', 'outer wall plate, fuel side': 'column_door_side', 'outer wall plate, exhaust side': 'column_door_side', 'crankcase door, fuel side': 'column_door', 'crankcase door, exhaust side': 'column_door'},
 'crankshaft': {'crank throw, web': 'crank_throw', 'crank throw, crankpin': 'crank_throw', 'main journal, shrunk in': 'crankshaft_journal', 'thrust shaft with collar and flange': 'thrust_shaft', 'free end shaft with detuner piston': 'free_end_shaft', 'turning wheel disc': 'flywheel', 'axial detuner cylinder half': 'axial_detuner', 'crank gear wheel half': 'gear_drive_1', 'first intermediate wheel': 'gear_drive_2', 'second intermediate wheel': 'gear_drive_3'},
 'exhaust': {'receiver strake': 'exhaust_manifold', 'branch bellows': 'exhaust_pipe'}}.items() for n, o in d.items()}

# One published mass and the pieces the manual counts in it: key in engine.json masses, file, the piece that is counted (as many items as there are of it), every piece that belongs to the item (a pattern; '@piston' takes all that moves with the piston), what the manual says it is.
SHELL = 'steel back with its white metal'
CHECK = [
 ('piston_crown', 'pistons', 'piston crown', r'^piston crown$', 'the crown alone'), ('piston_skirt', 'pistons', 'piston skirt', r'^(piston skirt|bronze rubbing band half)$', 'skirt with its bands'), ('piston_rod', 'pistons', 'piston rod', r'^piston rod( hardened running surface)?$', 'the rod alone'),
 ('spraying_plate', 'pistons', 'spray plate', r'^(spray (plate|nozzle).*|inner oil pipe|oil pipe distance ring)$', 'spraying plate with oil pipe'), ('piston_with_rod', 'pistons', 'piston crown', '@piston', 'piston with piston rod, complete'),
 ('crosshead_pin', 'running', 'crosshead pin', r'^(crosshead pin|pin bore cover.*)$', 'crosshead without shoes'), ('guide_shoe', 'running', 'crosshead middle part', r'^(crosshead middle part|middle part bush|guide shoe.*|shoe .*|key block screw M24|end plate screw M10|pin retainer plate|retainer .*|keep rail bolt M16)$', 'one end of the crosshead: middle part, two shoes and their screws'),
 ('crosshead_with_shoes', 'running', 'crosshead pin', r'^(crosshead pin|pin bore cover.*|crosshead middle part|middle part bush|guide shoe.*|shoe .*|key block screw M24|end plate screw M10|pin retainer plate|retainer .*|keep rail bolt M16)$', 'crosshead with guide shoes, complete'),
 ('con_rod_shank', 'running', 'connecting rod', r'^(connecting rod|rod oil way plug.*)$', 'the rod alone'), ('connecting_rod', 'running', 'connecting rod', r'^(connecting rod|rod oil way plug.*|crosshead (bearing cover|bearing shell|shell white metal)|cover white metal|crankpin .*|top end .*|bottom end .*|shell (locking|keep).*|locking segment bolt.*|cover (jacking screw|lifting hole).*)$', 'connecting rod, complete'),
 ('crosshead_cover', 'running', 'crosshead bearing cover', r'^(crosshead bearing cover|cover white metal)$', 'upper half of the top end bearing'), ('crosshead_shell', 'running', 'crosshead bearing shell', r'^crosshead (bearing shell|shell white metal)$', SHELL), ('crankpin_shell', 'running', 'crankpin bearing shell', r'^crankpin (bearing shell|shell white metal)$', SHELL),
 ('crankpin_cover', 'running', 'crankpin bearing cover', r'^(crankpin bearing cover|crankpin cover white metal|bottom end (stud|nut) M110)$', 'lower half of the bottom end bearing with its two studs'),
 ('cylinder_liner', 'jackets', 'cylinder liner', r'^cylinder liner', 'the liner'), ('supporting_ring', 'jackets', 'liner support ring', r'^liner support ring$', 'the ring'), ('tie_rod', 'jackets', 'tie rod, upper half', r'^tie rod(,| coupling| nut| foot ring| seating ring| lower nut)', 'tie rod, complete'),
 ('cylinder_cover', 'covers', 'cylinder cover', r'^cylinder cover$', 'cover without accessories'), ('starting_valve', 'covers', 'starting air valve housing', r'^(starting air valve .*|flame arrester|pilot valve .*)$', 'the valve, complete'),
 ('exhaust_valve_complete', 'valves', 'valve cage casting', r'^(valve cage casting|valve seat ring|spindle guide bush|gas seal .*|sealing air lantern ring|stem scraper ring|valve spindle.*|air piston.*|conical lock half|lock ring.*|stroke measuring cone|thrust piece|actuator .*|air spring housing|housing .*|air cylinder .*|oil (draining )?plate.*|bush .*|closing damper ring|top cover.*|water space .*|duct inspection .*|cage foot.*O ring)$', 'cage, seat, spindle, air spring and actuator'),
 ('valve_spindle', 'valves', 'valve spindle, head and vanes', r'^valve spindle', 'the spindle'), ('injection_valve', 'fuel', 'injector holder', r'^injector (?!clamp|disc spring)', 'the injector'),
 ('main_bearing_cover', 'bedplate', 'main bearing cap', r'^main bearing cap$', 'the cap'), ('main_bearing_shell', 'bedplate', 'main bearing lower shell', r'^main bearing lower shell', 'one half shell'), ('flywheel', 'crankshaft', 'turning wheel disc', r'^(turning wheel disc|toothed rim segment|(toothed )?rim (bolt|nut|washer|segment|dowel).*)$', 'the heaviest flywheel the manual lists')]
NOT_ENGINE = {'room'}                                                              # stands round the engine, not in its dry mass
NONE = 'not on file'
FIELDS = 'id file name pieces_in_engine pieces_per_unit unit size_mm material_word material material_basis density_kg_m3 how_made mass_kg_per_piece mass_kg_in_engine published_kg published_counts miss_percent located_by held_by room_for_the_tool provenance note'.split()

def clean(t): return re.sub(r'\[(M\d+)\]', r'\1', t).replace('(a)', '(assumed)').replace('(a;', '(assumed;')
def sig(v, n=4): return f'{v:.{n}g}' if abs(v) < 10 ** n and v else f'{v:.0f}'
def made_of(f, n, w):
    """grade, density, how made, basis, source. What the older list knew comes first, then OTHER, then the kit's word."""
    o = OLD.get(f'{f}/{n}')
    if o: t = info.T[o]; m = clean(t['material']); return m, info.density(o), clean(t['process']), 'assumed' if '(assumed' in m else 'published', ''
    for file, pat, g, d, how, basis, src in OTHER:
        if f == file and re.search(pat, n): return g, d, how, basis, src
    g, d, how = grade(w); return g, d, next((h for p, h in MADE if h and re.search(p, n)), how), 'assumed', ''
def gather(doc):
    """name: pieces, kg, what stands where, from one NAME.parts.json."""
    f, sets, out = doc['file'], doc['sets'], {}
    for r in doc['rows']:
        q = out.setdefault(r['name'], dict(n=0, kg=0.0, words={}, per={}, size=[0, 0, 0], move=set(), one=set(), bad=0)); c = r['n'] * sets[r['per']]; kg = abs(r['cm3']) * 1e-6 * made_of(f, r['name'], r['mat'])[1]
        q['n'] += c; q['kg'] += kg * c; q['words'][r['mat']] = q['words'].get(r['mat'], 0) + kg * c; q['per'][r['per']] = q['per'].get(r['per'], 0) + r['n']; q['move'].add(r['move']); q['one'].add(float(sig(kg, 3))); q['bad'] += r['cm3'] <= 0
        if sum(r['box']) > sum(q['size']): q['size'] = r['box']
    return out
def lines(f, G):
    pub = {}
    for key, file, lead, pat, what in CHECK:
        if file != f or key not in E['masses']: continue
        got = [n for n, q in G.items() if ('piston' in q['move'] if pat == '@piston' else re.search(pat, n))]
        if lead not in G: print(f'  {f}: no piece called "{lead}", so the published {key} cannot be checked', file=sys.stderr); continue
        kg = sum(G[n]['kg'] for n in got) / G[lead]['n']; p = E['masses'][key]['v']; pub[key] = dict(file=f, piece=lead, published_kg=p, computed_kg=round(kg, 1), miss_percent=round(100 * (kg / p - 1), 1), counts=what, pieces=got, source=E['masses'][key]['src'])
    first = {}
    for k, v in pub.items(): first.setdefault(v['piece'], v)
    rows = []
    for n, q in G.items():
        words = sorted(q['words'], key=lambda w: -q['words'][w]); g, d, how, basis, src = made_of(f, n, words[0]); t = info.T.get(OLD.get(f'{f}/{n}', '')); note = []; p = first.get(n)
        if len(q['one']) > 1: note.append(f"{len(q['one'])} sizes, {sig(min(q['one']), 3)} to {sig(max(q['one']), 3)} kg; the mass is the mean")
        if len(words) > 1: note.append('also in ' + ', '.join(words[1:]))
        if src: note.append(src)
        if q['bad']: note.append('its solid is inside out; mass from the size of its volume')
        if p and len(p['pieces']) > 1: note.append(f"with all the published item counts: {p['computed_kg']:.0f} kg")
        rows.append(dict(id=f'{f}/{n}', file=f, name=n, pieces_in_engine=q['n'], pieces_per_unit=' + '.join(str(c) for c in q['per'].values()), unit=' + '.join('engine' if u == 'engine' else u for u in q['per']), size_mm=' x '.join(sig(x, 3) for x in q['size']), material_word=words[0], material=g, material_basis=basis, density_kg_m3=d, how_made=how,
                         mass_kg_per_piece=sig(q['kg'] / q['n']), mass_kg_in_engine=sig(q['kg']), published_kg=p['published_kg'] if p else NONE, published_counts=p['counts'] if p else NONE, miss_percent=f"{p['miss_percent']:+.0f}" if p else NONE, located_by=clean(t['locates']) if t else NONE, held_by=clean(t['holds']) if t else NONE, room_for_the_tool=clean(t['room']) if t else NONE, provenance=clean(t['provenance']) if t else NONE, note='; '.join(note) or 'mass is the volume of the solid times the density'))
    return rows, pub
def docs(d): return {q['file']: q for q in (json.loads(p.read_text()) for p in sorted(Path(d).rglob('*.parts.json')))}
def old_rows():
    p = ROOT / 'parts.csv'
    if not p.exists(): return []
    r = list(csv.DictReader(open(p, newline=''))); return r if r and list(r[0]) == FIELDS else []

def main(d):
    D = docs(d); rows, pub = [], {}
    if not D: raise SystemExit(f'no NAME.parts.json under {d}')
    for f, doc in D.items():
        G = gather(doc); r, p = lines(f, G); rows += r; pub.update(p); gone = [k for k in OLD if k.split('/')[0] == f and k.split('/', 1)[1] not in G]
        if gone: print('  not in the file any more, so what the older list knew is lost:', ', '.join(gone), file=sys.stderr)
    was = ROOT / 'cad/dense/mass_check.json'; keep = json.loads(was.read_text())['published'] if was.exists() else {}; pub = {**{k: v for k, v in keep.items() if v['file'] not in D}, **pub}; rows = sorted([r for r in old_rows() if r['file'] not in D] + rows, key=lambda r: r['file'])
    with open(ROOT / 'parts.csv', 'w', newline='') as h: w = csv.DictWriter(h, FIELDS, lineterminator='\n'); w.writeheader(); w.writerows(rows)
    T = {}
    for r in rows: q = T.setdefault(r['file'], dict(kinds=0, pieces=0, mass_t=0.0)); q['kinds'] += 1; q['pieces'] += int(r['pieces_in_engine']); q['mass_t'] += float(r['mass_kg_in_engine']) / 1000
    dry = E['geometry']['mass_dry']['v']; eng = sum(q['mass_t'] for f, q in T.items() if f not in NOT_ENGINE)
    for q in T.values(): q['mass_t'] = round(q['mass_t'], 2)
    total = dict(files=len(T), kinds=sum(q['kinds'] for q in T.values()), pieces=sum(q['pieces'] for q in T.values()), pieces_of_the_engine=sum(q['pieces'] for f, q in T.items() if f not in NOT_ENGINE), engine_t=round(eng, 1), published_dry_t=dry, miss_percent=round(100 * (eng / dry - 1), 1))
    was.write_text(json.dumps(dict(_about='written by cad/dense/partslist.py; masses in kg unless the name ends in _t', engine=total, files=T, published=pub), indent=1) + '\n')
    for f, q in T.items(): print(f"  {f:11s}{q['kinds']:5d} kinds {q['pieces']:7d} pieces {q['mass_t']:8.1f} t")
    print(f"parts.csv: {total['kinds']} kinds, {total['pieces']} pieces in {total['files']} files; the engine without the room weighs {eng:.0f} t, published {dry:.0f} t dry ({total['miss_percent']:+.0f} %)")
    for k, v in sorted(pub.items(), key=lambda x: -abs(x[1]['miss_percent'])): print(f"  {'MISS' if abs(v['miss_percent']) > 10 else '    '} {k:23s}{v['published_kg']:8.0f} published {v['computed_kg']:8.0f} here {v['miss_percent']:+6.1f} %  {v['file']}")
def check(d, slack=.005):
    """Counts must agree to the piece, masses to half a percent."""
    have, bad = {}, []
    for r in old_rows(): have.setdefault(r['file'], {})[r['name']] = r
    for f, doc in docs(d).items():
        new = {r['name']: r for r in lines(f, gather(doc))[0]}; old = have.get(f, {}); bad += [f'{f}/{n} is in parts.csv and not in the file' for n in old if n not in new] + [f'{f}/{n} is not in parts.csv' for n in new if n not in old]
        for n in new.keys() & old.keys():
            a, b = int(old[n]['pieces_in_engine']), int(new[n]['pieces_in_engine']); x, y = float(old[n]['mass_kg_in_engine']), float(new[n]['mass_kg_in_engine'])
            if a != b: bad.append(f'{f}/{n}: {a} pieces in parts.csv, {b} built')
            elif abs(x - y) > slack * max(x, y, .01): bad.append(f'{f}/{n}: {x} kg in parts.csv, {y} built')
    return bad
if __name__ == '__main__':
    if sys.argv[1] == '--check':
        b = check(sys.argv[2]); print('\n'.join(b[:40]) or f'{len(docs(sys.argv[2]))} files built afresh agree with parts.csv'); sys.exit(bool(b))
    main(sys.argv[1])
