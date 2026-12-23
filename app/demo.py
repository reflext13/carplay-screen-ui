"""Records a short tour to demo.gif (every picture is drawn by app.bin in the emulator)."""
from sim import *; s=Sim(); s.start(); F=[]
def go(n):
    for _ in range(n): s.frame(1/15); F.append(s.shot(None).resize((768,450),Image.LANCZOS))
def tap(x,y,n): s.run('app_touch',x,y,1); go(3); s.run('app_touch',x,y,0); go(n)
go(10); tap(870,550,20); tap(870,550,14); tap(200,300,24); s.phone(3); go(20); s.phone(6); go(16); tap(512,550,18)
base=F[0].quantize(200); pal=Image.new('RGB',(768,1350)); [pal.paste(F[i],(0,450*k)) for k,i in enumerate((4,20,70))]; q=pal.quantize(255)
G=[f.quantize(palette=q,dither=Image.Dither.NONE) for f in F]; G[0].save('demo.gif',save_all=True,append_images=G[1:],duration=67,loop=0,optimize=True); print(len(F),'frames',os.path.getsize('demo.gif')//1024,'KB')
