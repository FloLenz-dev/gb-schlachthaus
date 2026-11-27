import sys; sys.path.insert(0,'tests')
import bot
from gbtest import Game
orig=Game.run; hist=[]; cnt=[0]
def run(self,n=1):
    for _ in range(n):
        orig(self,1); cnt[0]+=1
        if cnt[0]%20==0 and self.u8('frame')>0: hist.append((cnt[0], 'p',self.u8('px')>>3,self.u8('py')>>3,'b',self.u8('bx')>>3,self.u8('by')>>3,'st',self.u8('bstate'),'s',self.u8('searching'),'k',self.u8('keys'),'h',self.u8('hidden'),'sta',self.u8('stamina'),'w',self.u8('wounded')))
Game.run=run
print(bot.play(int(sys.argv[1]),int(sys.argv[2])*37))
for h in hist[-int(sys.argv[3]):]: print(*h)
