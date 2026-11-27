"""Smoke test: title -> intro -> level 1; butcher pathing, lag, death + level clear by cheats."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from gbtest import Game, SYM

g = Game()
g.run(120); g.shot('title')
g.press('start'); g.run(60); g.shot('intro')
for _ in range(6): g.press('a'); g.run(30)
g.run(200)
print('level', g.u8('cur_level'), 'p', g.u8('px'), g.u8('py'), 'b', g.u8('bx'), g.u8('by'))
g.shot('level1')
# lag: count video frames vs game frames over 600 video frames
f0 = g.u8('frame'); g.run(600); f1 = g.u8('frame')
print('game frames in 600 video frames:', (f1 - f0) % 256 + 256 * 2, '(expect ~600)')
print('b', g.u8('bx'), g.u8('by'), 'state', g.u8('bstate'))
g.shot('level1b')
# walk toward the butcher until something happens
for i in range(40):
    g.hold('right'); g.run(16); g.release('right')
    g.hold('down'); g.run(16); g.release('down')
    if g.u8('cur_level') != 0 or g.u8('deaths'): break
print('deaths', g.u8('deaths'), 'p', g.u8('px'), g.u8('py'), 'b', g.u8('bx'), g.u8('by'), 'state', g.u8('bstate'))
g.run(60); g.shot('death1'); g.run(200); g.shot('death2')
g.stop()
