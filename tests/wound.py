"""Screens of the wound sequence, the death after it and the remains on retry."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from gbtest import Game
g = Game()
g.run(120); g.press('start'); g.run(40); g.press('a'); g.run(60); g.press('a'); g.run(30)
def butcher_here():
    for k, v in (('bx', g.u8('px') + 8), ('btx', g.u8('px') + 8), ('by', g.u8('py')), ('bty', g.u8('py'))): g.w8(k, v)
butcher_here(); shots = []
for i, n in enumerate([20, 30, 40, 100, 60]):
    g.run(n); g.shot('w%d' % i); shots.append('w%d' % i)
print('wounded', g.u8('wounded'), 'deaths', g.u8('deaths'))
g.hold('down'); g.run(40); g.release('down'); g.hold('right'); g.run(40); g.release('right')
g.shot('w5'); shots.append('w5')
g.run(200); butcher_here(); g.run(400); print('deaths', g.u8('deaths'))
g.press('a'); g.run(200); g.press('a'); g.run(60); g.press('a'); g.run(60)
g.shot('w6'); shots.append('w6')
g.stop()
os.system(sys.executable + ' tests/montage.py build/m.png ' + ' '.join(shots))
