"""Where everything sits. Heights and stations follow from bore, stroke, rod length and pitch
plus the sizes in engine.json. Nothing here is a second copy of a number: derived values live only here
and in cad/layout.json, which build.py writes."""


class Layout:
    def __init__(s, P):
        s.P = P
        s.B, s.S, s.R, s.L = P('bore'), P('stroke'), P('stroke') / 2, P('rod_length')
        s.n, s.p, s.gear = int(P('cylinders')), P('pitch'), P('gear_bay')
        s.u = s.B / 960.0                          # detail sizes in the part files are written for a 960 bore
        d = lambda k: P(k)
        # running gear at top dead centre
        s.z_xh = s.R + s.L                         # crosshead pin
        s.z_foot_rod = s.z_xh + d('crosshead.foot_height')
        s.z_crown = s.z_xh + d('heights.crosshead_to_crown')   # crown rim
        # frame
        # a crank longer for its bore than 1250 to 960 needs a wider and deeper bedplate: everything the crank sweeps moves out by the difference
        s.dR = max(s.R - 1250.0 * s.u, 0.0)
        s.z_bed, s.z_foot, s.z_pan = d('heights.bedplate_top'), -d('heights.bedplate_foot') - s.dR, -d('depth_below_shaft') - s.dR
        s.z_col = s.z_xh + d('heights.column_top_above_tdc_crosshead')
        s.z_jacket1 = s.z_col + d('heights.jacket_height')
        # hot end
        s.z_joint = s.z_crown + d('heights.liner_top_above_crown')
        s.z_collar = s.z_joint - d('liner.collar_depth')
        s.z_liner0 = s.z_joint - s.S - d('liner.tail')
        s.z_port0 = s.z_crown - s.S - d('liner.port_drop')
        s.z_port1 = s.z_port0 + d('liner.port_height')
        s.z_cover1 = s.z_joint + d('cover.height')
        s.z_valve = s.z_joint + d('valve.disc_bottom')
        s.z_cage1 = s.z_cover1 + d('valve.cage_height')
        s.z_top = s.z_cage1 + d('valve.actuator_height')
        s.z_platform = [s.z_jacket1, s.z_col - d('layout.platform_lower_below_column')]
        ga = int(P('gear_after_cyl'))
        s.gear_after = ga if s.n >= 8 and 0 < ga < s.n else 0

    def x(s, i):
        """Station of cylinder i, counted from 1 at the driving end."""
        return s.p * (i - 1) + (s.gear if s.gear_after and i > s.gear_after else 0)

    def bearings(s):
        """Main bearings that carry a crank: one before each cylinder and one after each half."""
        xs = {round(s.x(i) + e * s.p / 2, 3) for i in range(1, s.n + 1) for e in (-1, 1)}
        return sorted(xs)

    def bays(s): return [s.x(i) for i in range(1, s.n + 1)]

    def crank_angles(s):
        """Crank angle of each throw at the moment cylinder 1 is at top dead centre, degrees ahead.
        A cylinder that fires k-th reaches the top k steps later, so its throw trails by k steps."""
        order = s.P('running.firing_order')
        return {c: -360.0 * order.index(c) / s.n for c in range(1, s.n + 1)}

    def table(s):
        m = lambda v: round(v / 1000, 4)
        return {'heights_m': {k: m(v) for k, v in dict(
                    crosshead_pin_tdc=s.z_xh, crown_rim_tdc=s.z_crown, crown_rim_bdc=s.z_crown - s.S, port_bottom=s.z_port0, port_top=s.z_port1,
                    liner_bottom=s.z_liner0, liner_top=s.z_joint, liner_collar=s.z_collar, column_top=s.z_col, jacket_bottom=s.z_col, jacket_top=s.z_jacket1,
                    gland_top=s.z_col + s.P('gland.top'), gland_bottom=s.z_col + s.P('gland.bottom'), cover_top=s.z_cover1, valve_face_closed=s.z_valve, valve_cage_top=s.z_cage1,
                    engine_top=s.z_top, bedplate_top=s.z_bed, bedplate_foot=s.z_foot, oil_pan_bottom=s.z_pan, platform_top=s.z_platform[0], platform_lower=s.z_platform[1]).items()},
                'cylinder_x_m': [m(x) for x in s.bays()], 'main_bearing_x_m': [m(x) for x in s.bearings()], 'gear_after_cyl': s.gear_after,
                'crank_angle_deg': [round(s.crank_angles()[c], 4) for c in range(1, s.n + 1)]}
