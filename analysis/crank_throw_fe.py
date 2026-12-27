#!/usr/bin/env python3
"""One crank throw as a solid: how far it gives when its two journals are moved, and what the gauge between the webs then reads.

  python3 analysis/crank_throw_fe.py       two meshes, quadratic tetrahedra (gmsh and dolfinx); writes crank_throw_fe.json

The throw is the drawn one (cad/parts/shaft.py) without its roundings: web outline, bevels at the pin and at the belly, bored pin. The journals
are cut at the middle of the bearings and grown together with the webs: a shrink fit that holds. Both cut faces stay flat, and each may move six ways. What comes out is small enough to
build a whole shaft from: stiffness of the two faces (12 x 12), what the throw's own weight and a load on the crankpin do to them, and the
opening at the gauge for each. Axes of the throw: x along the shaft toward the free end, z from the shaft to the crankpin, y the third.
Hand check in analysis/deflection.py: the throw as a frame of five straight bars."""
import json, sys
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parent.parent; D = json.loads((ROOT / 'engine.json').read_text())
def g(k): a, b = k.split('.'); o = D[a][b]; return o['v'] * (1000 if o.get('u') == 'm' else 1)              # mm
E, NU, RHO, P2, R, RP = 206e9, 0.28, 7850.0, g('geometry.pitch') / 2e3, g('geometry.stroke') / 2e3, g('geometry.crankpin_diameter') / 2e3
XW, EDGE = g('crank.pin_length') / 2e3, 0.70 * g('crank.web_radius') / 1e3                                  # inner face of the web; it is flat down to EDGE below the shaft centre, then the belly bevel begins
GAUGE = [g('geometry.main_journal_diameter') / 2e3, EDGE - 0.018]                                          # m beyond the shaft centre, away from the pin: under the journal, as class rules have it; and 18 mm from the edge, as MM2014 3103-1 has it


def mesh_it(h):
    import gmsh
    gmsh.initialize(); gmsh.option.setNumber('General.Terminal', 0); o = gmsh.model.occ; gmsh.model.add('throw')
    W, wr, wp, tp, zr, r, x0 = g('crank.web_width') / 2, g('crank.web_radius'), g('crank.web_width_at_pin') / 2, g('crank.web_top_above_pin'), g('crank.relief_bottom'), 1e3 * R, 1e3 * XW; x1 = x0 + g('crank.web_thickness'); zt = r + tp; bb = g('crank.belly_bevel')
    def prism(pts, d):
        q = [o.addPoint(*c) for c in pts]; l = [o.addLine(a, b) for a, b in zip(q, q[1:] + q[:1])]; return [v for v in o.extrude([(2, o.addPlaneSurface([o.addCurveLoop(l)]))], *d) if v[0] == 3]
    half = [(.52 * wp, zt), (.93 * wp, r + .42 * tp), (wp, r - 20), (.99 * W, 190), (W, -80), (.93 * W, -.42 * wr), (.60 * W, -.84 * wr), (.25 * W, -wr)]; body = []
    for s in (-1, 1):
        rim = prism([(s * x0, y, z) for y, z in half] + [(s * x0, -y, z) for y, z in half[::-1]], (s * (x1 - x0), 0, 0))
        side = prism([(s * x, -W - 50, z) for x, z in ((x0, zt + 60), (x0 + 62, zt + 60), (x0 + 62, zt - 30), (x1, zr), (x1, -.74 * wr), (x1 - 104, -wr - 20), (x0 + bb - 4, -wr - 20), (x0, -1e3 * EDGE))], (0, 2 * W + 100, 0))
        web, _ = o.intersect(rim, side); body += web + [(3, o.addCylinder(s * x1, 0, 0, s * (1e3 * P2 - x1), 0, 0, g('geometry.main_journal_diameter') / 2))]
    pin = [(3, o.addCylinder(-x0, 0, r, 2 * x0, 0, 0, 1e3 * RP))]; whole, _ = o.fuse(pin, body); whole, _ = o.cut(whole, [(3, o.addCylinder(-x1 - 5, 0, r, 2 * x1 + 10, 0, 0, g('crank.pin_bore') / 2))])
    o.fragment(whole, [(0, o.addPoint(s * x0, 0, -1e3 * q)) for q in GAUGE for s in (-1, 1)]); o.synchronize()
    gmsh.model.addPhysicalGroup(3, [t for _, t in gmsh.model.getEntities(3)], 1)
    for k, v in {'Mesh.MeshSizeMax': h, 'Mesh.MeshSizeMin': h / 4, 'Mesh.MeshSizeFromCurvature': 10, 'Mesh.Algorithm3D': 1, 'General.NumThreads': 1}.items(): gmsh.option.setNumber(k, v)
    gmsh.model.mesh.generate(3)


def solve(h):
    import gmsh, ufl
    from mpi4py import MPI
    from petsc4py import PETSc
    from dolfinx import fem
    from dolfinx.fem.petsc import assemble_matrix, assemble_vector
    try: from dolfinx.io import gmsh as gio
    except ImportError: from dolfinx.io import gmshio as gio
    mesh_it(h); q = gio.model_to_mesh(gmsh.model, MPI.COMM_WORLD, 0, gdim=3); msh = q.mesh if hasattr(q, 'mesh') else q[0]; gmsh.finalize(); msh.geometry.x[:] *= 1e-3
    V = fem.functionspace(msh, ('Lagrange', 2, (3,))); u, v, x = ufl.TrialFunction(V), ufl.TestFunction(V), ufl.SpatialCoordinate(msh); eps = lambda a: ufl.sym(ufl.grad(a)); lam, mu = E * NU / ((1 + NU) * (1 - 2 * NU)), E / (2 * (1 + NU))
    A = assemble_matrix(fem.form((lam * ufl.tr(eps(u)) * ufl.tr(eps(v)) + 2 * mu * ufl.inner(eps(u), eps(v))) * ufl.dx)); A.assemble(); n = A.getSize()[0]
    I = lambda f: fem.assemble_scalar(fem.form(f)); one = fem.Constant(msh, 1.0); mass = RHO * I(one * ufl.dx); cg = RHO * I(x[2] * ufl.dx) / mass
    onpin = ufl.conditional(ufl.And(ufl.lt(abs(x[0]), XW - .02), ufl.lt(x[1] ** 2 + (x[2] - R) ** 2, RP ** 2 * 1.02)), 1.0, 0.0); vp = I(onpin * ufl.dx)
    vec = lambda c, w: assemble_vector(fem.form(w * ufl.inner(ufl.as_vector(c), v) * ufl.dx)).array.copy(); ex, ey, ez = (1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0)
    F = np.stack([vec(ey, RHO * one), vec(ez, RHO * one), vec(ey, onpin / vp), vec(ez, onpin / vp)], 1)                                       # weight per unit g along y and z; one newton on the pin along y and z
    X = V.tabulate_dof_coordinates(); left, right = np.where(X[:, 0] < -P2 + 1e-6)[0], np.where(X[:, 0] > P2 - 1e-6)[0]
    def rigid(nodes, x0):
        T = np.zeros((3 * len(nodes), 6)); p = X[nodes] - [x0, 0, 0]; i = 3 * np.arange(len(nodes)); T[i, 0] = T[i + 1, 1] = T[i + 2, 2] = 1
        T[i + 1, 3], T[i + 2, 3] = -p[:, 2], p[:, 1]; T[i, 4], T[i + 2, 4] = p[:, 2], -p[:, 0]; T[i, 5], T[i + 1, 5] = -p[:, 1], p[:, 0]; return T
    dof = lambda nodes: (3 * nodes[:, None] + np.arange(3)).ravel(); B = np.concatenate([dof(left), dof(right)]); T = np.zeros((len(B), 12)); m = 3 * len(left); T[:m, :6], T[m:, 6:] = rigid(left, -P2), rigid(right, P2)
    inner = np.setdiff1d(np.arange(n), B); iset = lambda i: PETSc.IS().createGeneral(i.astype(np.int32)); so = np.argsort(B); B, T = B[so], T[so]
    part = lambda i, j: A.createSubMatrix(iset(i), iset(j)); M, Kib, Kbi, Kbb = part(inner, inner), part(inner, B), part(B, inner), part(B, B)
    def times(Q, Y):
        out = np.zeros((Q.getSize()[0], Y.shape[1])); w = Q.createVecLeft()
        for c in range(Y.shape[1]): z = PETSc.Vec().createWithArray(Y[:, c].copy()); Q.mult(z, w); out[:, c] = w.array
        return out
    ksp = PETSc.KSP().create(); ksp.setOperators(M); ksp.setType('preonly'); ksp.getPC().setType('cholesky'); ksp.getPC().setFactorSolverType('mumps'); M.setOption(PETSc.Mat.Option.SPD, True)
    rhs = np.hstack([-times(Kib, T), F[inner]]); sol = np.zeros_like(rhs)
    for k in range(rhs.shape[1]):
        b = PETSc.Vec().createWithArray(rhs[:, k].copy()); s = b.duplicate(); ksp.solve(b, s); sol[:, k] = s.array
    full = np.zeros((n, 16)); full[inner] = sol; full[B, :12] = T
    k = T.T @ (times(Kbi, sol[:, :12]) + times(Kbb, T)); f = T.T @ (F[B] - times(Kbi, sol[:, 12:])); g = []
    for gg in GAUGE:
        a, b = (int(np.linalg.norm(X - [s * XW, 0, -gg], axis=1).argmin()) for s in (-1, 1)); assert max(np.linalg.norm(X[i] - [s * XW, 0, -gg]) for i, s in ((a, -1), (b, 1))) < 1e-6; g.append(full[3 * b] - full[3 * a])
    print(f'mesh {h:.0f} mm: {n} unknowns, throw with one journal {mass:.0f} kg, centre of mass {cg * 1e3:.0f} mm toward the pin, symmetric to {np.abs(k - k.T).max() / np.abs(k).max():.1e}', flush=True)
    return {'mesh_mm': h, 'unknowns': n, 'mass_kg': mass, 'centre_of_mass_m': cg, 'stiffness_12x12': (k + k.T) / 2, 'faces_from_weight_y_z_pin_y_z': f, 'gauge_m_beyond_shaft_centre': GAUGE, 'opening_per_face_motion_then_loads': np.array(g)}


if __name__ == '__main__':
    rows = [solve(h) for h in ([200.0] if '--quick' in sys.argv else [200.0, 130.0])]; b = rows[-1]; bend = lambda r: r['stiffness_12x12'][10, 10]
    out = {'about': __doc__.split('\n')[0], 'axes': 'x along the shaft toward the free end, y, z toward the crankpin; each face ux uy uz rx ry rz about its centre, aft face first', 'E': E, 'change_on_last_refinement_pct': {'bending in the plane of the throw': 100 * (bend(rows[-1]) / bend(rows[0]) - 1), 'opening at the journal': 100 * (rows[-1]['opening_per_face_motion_then_loads'][0, 10] / rows[0]['opening_per_face_motion_then_loads'][0, 10] - 1)}, **b}
    print('last refinement changed:', out['change_on_last_refinement_pct'])
    if '--quick' not in sys.argv: (ROOT / 'analysis/crank_throw_fe.json').write_text(json.dumps(out, indent=1, default=lambda q: q.tolist() if hasattr(q, 'tolist') else float(q)) + '\n')
    else: np.set_printoptions(linewidth=200, precision=3); print(b['stiffness_12x12'][6:, 6:]); print(b['opening_per_face_motion_then_loads'])
