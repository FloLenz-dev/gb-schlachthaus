"""Screenshots of the death sequence and the ending (cheats)."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from gbtest import Game, SYM
import re
H = open(os.path.join(os.path.dirname(__file__), '..', 'src', 'assets.h')).read()
T = {m.group(1): int(m.group(2)) for m in re.finditer(r'#define T_(\w+) (\d+)', H)}
g = Game()
g.run(120); g.press('start'); g.run(40); g.w8('cur_level', 4)
g.press('a'); g.run(60); g.press('a'); g.run(30)
# death: put the butcher next to the player
g.w8('bx', g.u8('px') + 8); g.w8('by', g.u8('py')); g.w8('btx', g.u8('px') + 8); g.w8('bty', g.u8('py'))
shots = []
for i, n in enumerate([8, 8, 16, 30, 40, 30, 30, 120]):
    g.run(n); g.shot('d%d' % i); shots.append('d%d' % i)
g.press('a'); g.run(120)
for _ in range(3): g.press('a'); g.run(30)
g.run(60)
# ending: open the door, stand beside it
d = g.u16('door_i'); g.pb.memory[SYM['map'] + d] = T['DOOR_OPEN']; g.pb.memory[SYM['walk'] + d] = 1
g.w8('px', (d % 20 - 1) * 8); g.w8('py', (d // 20) * 8)
g.hold('right'); g.run(20); g.release('right')
for i in range(8):
    g.run(150); g.shot('e%d' % i); shots.append('e%d' % i)
    g.press('a')
g.stop()
os.system(sys.executable + ' tests/montage.py build/m.png ' + ' '.join(shots))
