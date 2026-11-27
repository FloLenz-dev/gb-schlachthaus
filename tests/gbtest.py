"""Shared PyBoy test helpers (symbols from build/game.noi). From BEAST RIDER: boot_to_level etc.
expect symbols like level_frame, frame, cur_level, px/py - adapt to the new game."""
import os
from pyboy import PyBoy
HERE = os.path.dirname(__file__)
BUILD = os.path.join(HERE, '..', 'build')
SYM = {}
BANK = {}
for line in open(os.path.join(BUILD, 'game.noi')):
    p = line.split()
    if len(p) == 3 and p[0] == 'DEF':
        v = int(p[2], 16)
        SYM[p[1].lstrip('_')] = v & 0xFFFF if v > 0xFFFF else v
        BANK[p[1].lstrip('_')] = v >> 16 if v > 0xFFFF else (0 if v < 0x4000 else 1)

class Game:
    def __init__(self):
        self.pb = PyBoy(os.path.join(BUILD, 'game.gb'), window='null', sound_emulated=False)
        os.makedirs(os.path.join(BUILD, 'shots'), exist_ok=True)
        self.pending = []
        a = SYM['level_frame']
        self.pb.hook_register(BANK['level_frame'], a, self._apply, None)
    def _apply(self, ctx):
        while self.pending: self.pending.pop(0)()
    def safe(self, fn, max_frames=10):
        """Run fn at the start of the next game-loop iteration (no torn reads)."""
        self.pending.append(fn)
        for _ in range(max_frames):
            if not self.pending: return
            self.run(1)
    def run(self, n=1):
        for _ in range(n): self.pb.tick()
    def run_game(self, n=1):
        """run until n GAME frames have passed (lag-proof, unlike run() which counts video frames)"""
        f0 = self.u8('frame'); done = 0
        for _ in range(n * 3 + 10):
            self.pb.tick()
            f = self.u8('frame'); done += (f - f0) & 255; f0 = f
            if done >= n: break
    def at_frame(self, fn):
        """evaluate fn at a game-frame boundary (no half-updated state)"""
        box = []
        self.safe(lambda: box.append(fn()))
        return box[0] if box else fn()
    def press(self, b, hold=4):
        self.pb.button_press(b); self.run(hold); self.pb.button_release(b); self.run(2)
    def hold(self, b): self.pb.button_press(b)
    def release(self, b): self.pb.button_release(b)
    def u8(self, n): return self.pb.memory[SYM[n]]
    def s16(self, n):
        v = self.pb.memory[SYM[n]] | (self.pb.memory[SYM[n] + 1] << 8)
        return v - 65536 if v & 0x8000 else v
    def u16(self, n): return self.s16(n) & 0xFFFF
    def w8(self, n, v): self.pb.memory[SYM[n]] = v
    def pos(self): return self.u16('px') >> 4, self.s16('py') >> 4
    def shot(self, name): self.pb.screen.image.save(os.path.join(BUILD, 'shots', name + '.png'))
    def boot_to_level(self, level=0):
        self.run(100); self.press('start'); self.run(5)
        self.w8('cur_level', level)  # intro card reads cur_level
        self.run(140)
        for _ in range(120):          # bigger maps take a few frames longer to unpack
            if self.u8('frame'): break
            self.run(1)
        self.run_game(2)
    def jump_height(self, hold=40):
        self.run(5); y0 = self.pos()[1]; ymin = y0
        self.hold('a')
        for i in range(90):
            self.run(1); ymin = min(ymin, self.pos()[1])
            if i == hold: self.release('a')
        self.release('a'); self.run(30)
        return y0 - ymin
    def stop(self): self.pb.stop(save=False)
