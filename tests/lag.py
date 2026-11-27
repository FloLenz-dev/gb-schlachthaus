"""Lag check: count video frames without a game frame (gaps >20 = blocking sequences, excluded)."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from gbtest import Game
g = Game()
lv = int(sys.argv[1]) if len(sys.argv) > 1 else 0
g.run(120); g.press('start'); g.run(40); g.w8('cur_level', lv)
for _ in range(4): g.press('a'); g.run(60)
f0 = g.u8('frame')
for _ in range(600):
    g.run(1)
    if g.u8('frame') != f0: break
prev = g.u8('frame'); gap = 0; lag = 0; games = 0; hunt = 0
for i in range(1500):
    g.pb.tick(); f = g.u8('frame')
    if f == prev: gap += 1
    else:
        if gap <= 20: lag += gap
        else: break
        gap = 0; games += 1; hunt += g.u8('bstate')
    prev = f
print('level', lv + 1, 'game frames', games, 'lag frames', lag, 'hunting frames', hunt)
g.stop()
