"""Fairness bot: per level, searches the key corpses and walks to the door, avoiding the butcher.
usage: bot.py [level] [tries] [seedframes]"""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from gbtest import Game, SYM
from collections import deque
import re
H = open(os.path.join(os.path.dirname(__file__), '..', 'src', 'assets.h')).read()
T = {m.group(1): int(m.group(2)) for m in re.finditer(r'#define T_(\w+) (\d+)', H)}
W = 20
DIRS = {(-1, 0): 'left', (1, 0): 'right', (0, -1): 'up', (0, 1): 'down'}

def arr(g, name, n=320): return [g.pb.memory[SYM[name] + i] for i in range(n)]

def plan(g):
    m, walk, hk = arr(g, 'map'), arr(g, 'walk'), arr(g, 'haskey')
    p = (g.u8('py') >> 3) * W + (g.u8('px') >> 3)
    b = (g.u8('by') >> 3) * W + (g.u8('bx') >> 3)
    goals = {}
    targets = [i for i in range(320) if hk[i]] or [i for i in range(320) if m[i] in (T['DOOR'], T['DOOR_OPEN'])]
    for t in targets:
        if m[t] == T['DOOR_OPEN']: goals[t] = None
        for d in DIRS:
            n = t - d[0] - d[1] * W
            if walk[n]: goals[n] = t
    def danger(i): return abs(i % W - b % W) + abs(i // W - b // W) <= 2
    md = abs(p % W - b % W) + abs(p // W - b // W)
    if g.u8('hidden'):
        return ('unhide', None) if (not g.u8('bstate') and md >= 7) else ('wait', None)
    if g.u8('bstate') and md <= 10:
        for dd in DIRS:
            if m[p + dd[0] + dd[1] * W] == T['LOCKER'] and md > 6: return 'hide', DIRS[dd]          # flee: best cell the player reaches well before him
        def bfs(s, avoid):
            d = {s: 0}; q = deque([s])
            while q:
                i = q.popleft()
                for dd in DIRS:
                    n = i + dd[0] + dd[1] * W
                    if n not in d and walk[n] and not (avoid and danger(n)): d[n] = d[i] + 1; q.append(n)
            return d
        db, dp = bfs(b, False), bfs(p, True)
        best = max((c for c in dp if c != p and dp[c] < db.get(c, 99)), key=lambda c: db.get(c, 99) * 2 - dp[c], default=None)
        if best is not None:
            goals = {best: None}
    for avoid in (True, False):
        prev = {p: None}; q = deque([p]); end = None
        while q:
            i = q.popleft()
            if i in goals: end = i; break
            for d in DIRS:
                n = i + d[0] + d[1] * W
                if n not in prev and walk[n] and not (avoid and danger(n)): prev[n] = i; q.append(n)
        if end is not None: break
    if end is None: return None, None
    if end == p: return ('act', goals[end]) if goals[end] is not None else (None, None)
    while prev[end] != p: end = prev[end]
    dd = end - p
    return DIRS[(dd, 0) if abs(dd) == 1 else (0, dd // W)], None

def play(level, seed=0, maxf=9000, shots=False):
    g = Game()
    g.run(120 + seed); g.press('start'); g.run(40); g.w8('cur_level', level)
    g.press('a'); g.run(60); g.press('a'); g.run(20)
    while g.u8('cur_level') == level and not (g.u8('pmoving') == 0 and g.u8('frame') > 2): g.run(1)
    d0 = g.u8('deaths'); f = 0; held = None
    while f < maxf:
        if g.u8('deaths') != d0: g.stop(); return 'DEAD', f
        if g.u8('cur_level') != level: g.stop(); return 'OK', f
        if g.u8('pmoving') == 0 and not g.u8('searching'):
            act, t = plan(g)
            if held: g.release(held); held = None
            if act == 'hide':
                g.press(t, 2); g.press('a', 2); f += 8
            elif act == 'unhide':
                g.press('a', 2); f += 4
            elif act == 'wait': pass
            elif act == 'act':
                tx, ty = t % W, t // W; px, py = g.u8('px') >> 3, g.u8('py') >> 3
                face = DIRS[(tx - px, ty - py)]
                g.press(face, 2)
                if g.pb.memory[SYM['map'] + t] == T['DOOR_OPEN']: pass
                g.hold('a')
                for _ in range(110):
                    g.run(1); f += 1
                    mdd = abs(g.u8('px') - g.u8('bx')) // 8 + abs(g.u8('py') - g.u8('by')) // 8
                    if g.u8('bstate') and mdd <= 6: break
                g.release('a')
            elif act:
                held = act; g.hold(act)
                if g.u8('bstate') and g.u8('stamina') > 20: g.hold('b')
                else: g.release('b')
        g.run(1); f += 1
        if shots and f % 300 == 0: g.shot('bot%d_%d' % (level, f))
    g.stop(); return 'TIMEOUT', f

if __name__ == '__main__':
    lv = [int(sys.argv[1])] if len(sys.argv) > 1 else range(5)
    tries = int(sys.argv[2]) if len(sys.argv) > 2 else 3
    for l in lv:
        res = [play(l, s * 37) for s in range(tries)]
        print('level', l + 1, res)
