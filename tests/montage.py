import sys, os
from PIL import Image
names = sys.argv[2:]
ims = [Image.open(os.path.join('build/shots', n + '.png')) for n in names]
W = 160 * min(4, len(ims)); Hh = 144 * ((len(ims) + 3) // 4)
out = Image.new('RGB', (W, Hh))
for i, im in enumerate(ims): out.paste(im.convert('RGB'), ((i % 4) * 160, (i // 4) * 144))
out.save(sys.argv[1])
