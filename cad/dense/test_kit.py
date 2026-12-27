from cad.dense.kit import *
def build(K):
    K.add('block', soft(box(-400, 400, -300, 300, 0, 200), 12), 'cast_painted_green'); K.studs([Pos(-250 + 100 * i, -230, 200) for i in range(6)], 30, 90)
    K.pipe([(-300, 0, 600), (0, 0, 600), (0, 250, 600), (0, 250, 212)], 114, clamps=(.2,), name='water'); K.valve((-700, 0, 600), (1, 0, 0), 114); K.gauge((250, -120, 500), (0, -1, .3), pipe_to=[(250, 100, 330), (250, 100, 210)])
    K.junction((401, 0, 100), (1, 0, 0)); K.plate((0, -301, 120), (0, -1, 0)); K.cable_tray([(-600, 420, 300), (600, 420, 300)], brackets=2); K.hose([(-200, 100, 205), (-200, 100, 420), (200, 100, 420), (200, 100, 205)], 32); K.lamp((0, -500, 900)); K.ladder((600, 300, 0), 1500); K.rail([(-900, -700, 0), (900, -700, 0)]); K.grating(-900, 900, -1200, -650, 0); K.add('eye bolt', eye_bolt(30), 'steel_zinc', Pos(-350, 200, 200)); K.add('spring', spring(40, 10, 160, 6), 'steel_bright', Pos(330, -200, 200))
SHOTS = {'close': dict(eye=(-900, -1500, 1300), at=(0, 50, 350), fov=35)}
SHOTS['cut'] = dict(eye=(-900, -1500, 1300), at=(0, 50, 350), fov=35, cut=(-2000, 2000, -2000, 0, -500, 3000))
