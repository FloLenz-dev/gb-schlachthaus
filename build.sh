#!/bin/sh
# Build script (Git Bash). Usage: ./build.sh
# Compiles every src/*.c (incremental + parallel), links build/game.gb, checks ROM bank sizes.
# Template from BEAST RIDER: adjust NAME and the cartridge flags below when the game grows.
set -e
cd "$(dirname "$0")"
NAME=SCHLACHTHS
LCC=${LCC:-/c/gbdk/bin/lcc.exe}
mkdir -p build
# generated sources (assets, music) would be created here first, e.g.:
${PY:-python} tools/make_assets.py || exit 1
pids=""
OBJS=""
for c in src/*.c; do
  f=$(basename $c .c)
  OBJS="$OBJS build/$f.o"
  if [ ! -f build/$f.o ] || [ $c -nt build/$f.o ] || [ -n "$(find src -name '*.h' -newer build/$f.o)" ]; then
    echo "  compile $f"
    $LCC -Wa-l -Wf--max-allocs-per-node10000 -Wf--opt-code-size $CFLAGS -c -o build/$f.o $c &
    pids="$pids $!"
  fi
done
for p in $pids; do wait $p || { echo "COMPILE FAILED"; exit 1; }; done
# MBC1 + RAM, 8 ROM banks (128 KB): -Wl-yt0x02 -Wl-yo8 -Wl-ya1 ; plain 32 KB ROM: drop these flags
$LCC -Wl-m -Wl-j -Wm-yn"$NAME" -Wl-yt0x02 -Wl-yo8 -Wl-ya1 -o build/game.gb $OBJS
ls -l build/game.gb
# fail if any ROM bank overflows (the linker does not always complain)
python - <<'PY'
import re, sys
bad = False
txt = open('build/game.map').read()
for m in re.finditer(r'^(_CODE(?:_\d+)?)\s+([0-9A-F]{8})\s+([0-9A-F]{8}) =\s+(\d+)\. bytes', txt, re.M):
    name, size = m.group(1), int(m.group(4))
    print('  %-8s %5d / 16384 bytes' % (name, size))
    if size > 16384: bad = True
# bank 0 also holds _HOME, _INITIALIZER, _GSINIT, _GSFINAL after _CODE: all must end below 0x4000
end0 = 0
for m in re.finditer(r'^(_CODE|_HOME|_INITIALIZER|_GSINIT|_GSFINAL|_BASE)\s+([0-9A-F]{8})\s+([0-9A-F]{8})', txt, re.M):
    a, n = int(m.group(2), 16), int(m.group(3), 16)
    if a < 0x8000: end0 = max(end0, a + n)
print('  bank 0 ends at 0x%04X (limit 0x4000, %d bytes free)' % (end0, 0x4000 - end0))
if end0 > 0x4000: bad = True
sys.exit('BANK OVERFLOW' if bad else 0)
PY
