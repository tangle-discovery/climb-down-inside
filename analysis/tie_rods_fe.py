#!/usr/bin/env python3
"""Where the tie rod's pull goes: one bearing girder, column and half of each neighbouring jacket as a solid, linear elastic.

  python3 analysis/tie_rods_fe.py          three meshes, quadratic tetrahedra (gmsh and dolfinx)

A quarter is enough (planes x = 0 through the girder, y = 0 through the shaft). Shapes from engine.json, simplified; joints are
taken as shut, which holds as long as the answer says they stay shut. Two loads: the rod's pull between its two seats, and gas
force up on the cover studs, down in the bearing saddle. The number wanted is the share of the gas force that goes into the rod,
and how squeezed each joint still is, strip by strip. Hand check: analysis/tie_rods.py, plate areas in series."""
import json, sys
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
D = json.loads((ROOT / 'engine.json').read_text())
def g(k):
    a, b = k.split('.'); o = D[a][b]; return o['v'] * (1000 if o.get('u') == 'm' else 1)


def build(h):
    import gmsh
    gmsh.initialize(); gmsh.option.setNumber('General.Terminal', 0); m = gmsh.model; o = m.occ; m.add('stack')
    zb, zf, zc, zj = g('heights.bedplate_top'), -g('heights.bedplate_foot'), g('heights.bedplate_top') + 4400, g('heights.bedplate_top') + 4400 + g('heights.jacket_height')
    P2, yt, rh = g('geometry.pitch') / 2, g('tie_rod.y'), g('tie_rod.bore') / 2
    def box(x0, x1, y0, y1, z0, z1): return (3, o.addBox(x0, y0, z0, x1 - x0, y1 - y0, z1 - z0))
    def yz(pts, x0, x1):
        p = [o.addPoint(x0, y, z) for y, z in pts]; l = [o.addLine(a, b) for a, b in zip(p, p[1:] + p[:1])]
        return [q for q in o.extrude([(2, o.addPlaneSurface([o.addCurveLoop(l)]))], x1 - x0, 0, 0) if q[0] == 3][0]
    # bearing girder: cast block, saddle, one big pocket a side, plate wings to the outer wall
    w, hy, ys, r = g('bearing.cover_length') / 2, g('bedplate.girder_half'), g('bedplate.side_y'), g('bearing.saddle_bore') / 2
    gir = box(0, w, 0, hy, zf, zb); rim = (3, o.addCylinder(0, 0, 0, w, 0, 0, 676))
    pocket = yz([(70, zf + 130), (740, zf + 130), (740, -120), (560, -420), (70, -720)], w - 128, w + 5); pocket = o.cut([pocket], [rim])[0]
    tools = pocket + [(3, o.addCylinder(-1, 0, 0, w + 2, 0, 0, r)), box(-1, w + 1, -1, r, 0, zb + 1)]
    gir = o.cut([gir], tools)[0]; tp = g('bedplate.plate')
    bed = gir + [box(130 - tp / 2, 130 + tp / 2, hy, ys - 20, zf, zb), box(0, w, hy, ys + 20, zb - 53, zb), box(0, w, hy, ys + 20, zf, zf + 42), box(0, P2, ys - 20, ys + 20, zf, zb - 53)]
    # column: one of the two walls, guide plate, foot and head plates, wall between crank spaces
    xw, tw, yg, tg, gx, zg = g('column.wall_x'), g('column.wall_thickness'), g('crosshead.guide_half_width'), g('column.guide_plate_thickness'), g('column.guide_plate_x'), g('column.guide_bottom_z')
    yb, yu, yi = g('column.base_half_width'), g('column.top_half_width'), yg + tg
    col = [yz([(905, zb), (yb, zb), (yu, zc), (yi - 6, zc), (yi - 6, zg + 60), (905, zg - 260)], xw - tw, xw), box(0, gx, yg, yi, zg, zc), box(0, xw + 90, 865, yb + 60, zb, zb + 46), box(0, xw + 60, yi - 10, yu, zc - 46, zc),
           box(0, xw - tw, 905, 931, zb + 45, zb + 330), box(0, g('column.centre_wall') / 2, 0, yg + 5, zg + 220, zc)]
    # cast jacket: scavenge box, cone, liner seat, two rows of cored pockets, opening in the side
    jac = box(0, P2, 0, g('jacket.half_width'), zc, zj); z = lambda d: zj - d
    cave = o.intersect([box(62, P2 + 1, -1, 960, zc + 168, z(1140))], [(3, o.addCylinder(P2, 0, zc + 100, 0, 0, 1200, 1300))])[0]
    cone = o.intersect([(3, o.addCone(P2, 0, z(1141), 0, 0, 1141 - 395, 1000, 614))], [box(62, P2 + 1, -1, 960, z(1150), z(300))])[0]
    cuts = cave + cone + [(3, o.addCylinder(P2, 0, z(400), 0, 0, 405, 578)), box(P2 - 560, P2 + 1, 900, 1200, zc + 238, z(1200)), box(P2 - 600, P2 + 1, 872, 1200, z(570), z(180)), box(P2 - 600, P2 + 1, 1000, 1200, z(980), z(630)), (3, o.addCylinder(P2, 0, zc - 5, 0, 0, 200, 300))]
    jac = o.cut([jac], cuts)[0]
    hole = (3, o.addCylinder(0, yt, zf - 5, 0, 0, zj - zf + 10, rh)); parts, _ = o.cut(bed + col + jac, [hole])
    # seats of the two rings, printed on the end faces as separate surfaces
    seats = [(2, o.addDisk(0, yt, zz, 125, 125)) for zz in (zj, zf)]
    crown = o.cut([(2, o.addDisk(P2, 0, zj, 880, 880))], [(2, o.addDisk(P2, 0, zj, 700, 700))])[0]
    o.fragment(parts, seats + crown); o.synchronize()
    m.addPhysicalGroup(3, [t for _, t in m.getEntities(3)], 1)
    keep = []
    for z0 in (zb, zc):
        s = [t for _, t in m.getEntitiesInBoundingBox(-1, -1, z0 - .1, P2 + 1, 3000, z0 + .1, 2) if len(m.getAdjacencies(2, t)[0]) == 2]; m.addPhysicalGroup(2, s, 10 + len(keep)); keep.append(s)
    for d_, t in m.getEntities(2):                                     # loose bits of the seat and stud discs that touch no solid
        if len(m.getAdjacencies(2, t)[0]) == 0: o.remove([(2, t)], recursive=True)
    o.synchronize(); gmsh.option.setNumber('Mesh.MeshSizeMax', h); gmsh.option.setNumber('Mesh.MeshSizeMin', h / 6); gmsh.option.setNumber('Mesh.MeshSizeFromCurvature', 8); gmsh.option.setNumber('Mesh.Algorithm3D', 10); gmsh.option.setNumber('General.NumThreads', 2)
    gmsh.option.setNumber('Mesh.SaveAll', 0); m.mesh.generate(3)
    return dict(zb=zb, zf=zf, zc=zc, zj=zj, P2=P2, yt=yt, r=r)


def solve(h):
    import gmsh, ufl
    from mpi4py import MPI
    from petsc4py import PETSc
    import dolfinx
    from dolfinx import fem, mesh
    from dolfinx.fem.petsc import assemble_matrix, assemble_vector, apply_lifting
    try: from dolfinx.io import gmsh as gio
    except ImportError: from dolfinx.io import gmshio as gio
    G = build(h); q = gio.model_to_mesh(gmsh.model, MPI.COMM_WORLD, 0, gdim=3)
    msh, facets = (q.mesh, q.facet_tags) if hasattr(q, 'mesh') else (q[0], q[2]); gmsh.finalize()
    V = fem.functionspace(msh, ('Lagrange', 2, (3,))); x = ufl.SpatialCoordinate(msh); n = ufl.FacetNormal(msh); fd = 2
    Q = fem.functionspace(msh, ('DG', 0)); E = fem.Function(Q); mid = mesh.compute_midpoints(msh, 3, np.arange(msh.topology.index_map(3).size_local)); E.x.array[:] = np.where(mid[:, 2] > G['zc'], 110e3, 206e3)
    nu = 0.28; lam, mu = E * nu / ((1 + nu) * (1 - 2 * nu)), E / (2 * (1 + nu)); u, v = ufl.TrialFunction(V), ufl.TestFunction(V)
    eps = lambda a: ufl.sym(ufl.grad(a)); sig = lambda a: lam * ufl.tr(eps(a)) * ufl.Identity(3) + 2 * mu * eps(a)
    bnd = lambda f: mesh.locate_entities_boundary(msh, fd, f); close = lambda a, b: np.abs(a - b) < 1e-3; bcs = []
    for comp, f in ((0, lambda p: close(p[0], 0)), (0, lambda p: close(p[0], G['P2'])), (1, lambda p: close(p[1], 0)), (2, lambda p: close(p[2], G['zf']) & (p[1] > 1950))):
        Vc, _ = V.sub(comp).collapse(); dofs = fem.locate_dofs_topological((V.sub(comp), Vc), fd, bnd(f)); z0 = fem.Function(Vc); bcs.append(fem.dirichletbc(z0, dofs, V.sub(comp)))
    def disc(p, zz, r0, r1, cx, cy): d = np.hypot(p[0] - cx, p[1] - cy); return close(p[2], zz) & (d < r1 + .5) & (d > r0 - .5)
    sets = [bnd(lambda p: disc(p, G['zj'], 0, 125, 0, G['yt'])), bnd(lambda p: disc(p, G['zf'], 0, 125, 0, G['yt'])), bnd(lambda p: disc(p, G['zj'], 700, 880, G['P2'], 0)), bnd(lambda p: close(np.hypot(p[1], p[2]), G['r']) & (p[2] < 1) & (p[0] < 300))]
    idx = np.concatenate(sets); val = np.concatenate([np.full(len(s), i + 1) for i, s in enumerate(sets)]).astype(np.int32); so = np.argsort(idx); tags = mesh.meshtags(msh, fd, idx[so].astype(np.int32), val[so])
    ds = ufl.Measure('ds', msh, subdomain_data=tags); dS = ufl.Measure('dS', msh, subdomain_data=facets); I = lambda f: fem.assemble_scalar(fem.form(f)); one = fem.Constant(msh, 1.0)
    area = [I(one * ds(i + 1)) for i in range(4)]; ez = ufl.as_vector((0, 0, 1.0))
    # loads on the quarter: half a rod's pull at each seat; one quarter of a cylinder's gas force. Unit 1 MN per rod.
    P = 0.5e6; loads = {'pull': [(-P / area[0], 1), (P / area[1], 2)], 'gas': [(P / area[2], 3), (-P / area[3], 4)]}
    a = fem.form(ufl.inner(sig(u), eps(v)) * ufl.dx); A = assemble_matrix(a, bcs=bcs); A.assemble()
    ksp = PETSc.KSP().create(msh.comm); ksp.setOperators(A); ksp.setType('preonly'); ksp.getPC().setType('lu'); ksp.getPC().setFactorSolverType('mumps'); out = {}
    for nm, L in loads.items():
        b = assemble_vector(fem.form(sum(ufl.inner(c * ez, v) * ds(i) for c, i in L))); apply_lifting(b, [a], [bcs]); fem.petsc.set_bc(b, bcs); s = fem.Function(V); ksp.solve(b, s.x.petsc_vec if hasattr(s.x, 'petsc_vec') else s.vector); s.x.scatter_forward()
        seat = [I(s[2] * ds(i + 1)) / area[i] for i in (0, 1)]; joint = {}
        for tag, jn in ((10, 'bedplate to column'), (11, 'column to jacket')):
            zz = ufl.avg(sig(s)[2, 2]); y = x('+')[1]; ed = np.linspace(700 if tag == 11 else 860, 1160 if tag == 11 else 2075, 9); row = []
            for y0, y1 in zip(ed, ed[1:]):
                w = ufl.conditional(ufl.And(ufl.ge(y, y0), ufl.lt(y, y1)), 1.0, 0.0); ar = I(w * dS(tag)); row.append([(y0 + y1) / 2, I(zz * w * dS(tag)) / ar if ar > 1 else None])
            joint[jn] = {'strips': row, 'total_N': I(zz * dS(tag))}
        out[nm] = {'closes_mm': -(seat[0] - seat[1]), 'joint': joint}
    out['dofs'] = V.dofmap.index_map.size_global * 3; return out


if __name__ == '__main__':
    d, L = g('tie_rod.diameter'), g('heights.bedplate_foot') + g('heights.bedplate_top') + 4400 + g('heights.jacket_height') + 90; kr = 206e3 * np.pi / 4 * d * d / L                      # N/mm
    rows = []
    for h in ([300.0] if '--quick' in sys.argv else [360.0, 240.0, 160.0]):
        s = solve(h); cf = s['pull']['closes_mm'] / 1e6; og = -s['gas']['closes_mm'] / 1e6; share = og / (1 / kr + cf)                                    # mm per N of rod force; opening per N of gas force on a rod
        lows = {}
        for jn in s['pull']['joint']:
            m = [(y, -p / ((q + share * p))) for (y, p), (_, q) in zip(s['pull']['joint'][jn]['strips'], s['gas']['joint'][jn]['strips']) if p is not None]; good = [(y, v) for y, v in m if v > 0]; lows[jn] = min(good, key=lambda t: t[1]) if good else None
        rows.append({'mesh_mm': h, 'unknowns': s['dofs'], 'frame_stiffness_per_rod_N_m': 1e3 / cf, 'rod_share_of_gas_load': share, 'first_strip_to_open': {k: {'y_mm': v[0], 'gas_over_pull_at_opening': v[1]} if v else None for k, v in lows.items()}, 'joint_total_check': {k: v['total_N'] / -5e5 for k, v in s['pull']['joint'].items()}, 'strips': {k: {j: v['strips'] for j, v in s[k]['joint'].items()} for k in ('pull', 'gas')}})
        r = rows[-1]; print(f"mesh {h:.0f} mm, {r['unknowns']} unknowns: frame {r['frame_stiffness_per_rod_N_m'] / 1e9:.2f} GN/m per rod ({r['frame_stiffness_per_rod_N_m'] / kr / 1e3:.1f} rods), rod takes {share * 100:.1f} % of the gas load; first strip to part: " + '; '.join(f"{k} y {v['y_mm']:.0f} at gas = {v['gas_over_pull_at_opening']:.2f} x pull" for k, v in r['first_strip_to_open'].items() if v), flush=True)
    b = rows[-1]; out = {'frame_stiffness_per_rod_N_m': b['frame_stiffness_per_rod_N_m'], 'rod_share_of_gas_load': b['rod_share_of_gas_load'], 'first_strip_to_open': b['first_strip_to_open'], 'change_on_last_refinement_pct': None if len(rows) < 2 else {k: (rows[-1][k] / rows[-2][k] - 1) * 100 for k in ('frame_stiffness_per_rod_N_m', 'rod_share_of_gas_load')}, 'meshes': rows}
    if '--quick' not in sys.argv: (ROOT / 'analysis/tie_rods_fe.json').write_text(json.dumps(out, indent=1) + '\n')
    print('last refinement changed:', out['change_on_last_refinement_pct'])
