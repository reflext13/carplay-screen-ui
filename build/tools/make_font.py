"""usage: make_font.py OUT.vft - swaps the display font's Latin, Greek and Cyrillic letters for Noto Sans Display (OFL); everything else stays stock."""
import sys,os,struct,zlib
import numpy as np
from PIL import Image,ImageDraw,ImageFont
import vft
SRC=os.path.dirname(os.path.abspath(__file__))+'/../../analysis/rootfs/apps/Font30_4Bit.vft'
P='/usr/share/fonts/truetype/noto/NotoSansDisplay-Regular.ttf'; SS=4; f=ImageFont.truetype(P,25*SS); BASE=24
from fontTools.ttLib import TTFont
have=set(TTFont(P).getBestCmap())
def glyph(ch):
    w=max(1,round(f.getlength(ch)/SS)); w+=0; im=Image.new('L',(w*SS,30*SS),0); ImageDraw.Draw(im).text(((w*SS-f.getlength(ch))/2,BASE*SS),ch,font=f,fill=255,anchor='ls')
    a=np.asarray(im).reshape(30,SS,w,SS).mean((1,3)); a=np.round((a/255)**.88*15).astype('u1').reshape(-1)
    if len(a)%2: a=np.append(a,0)
    return w,(a[::2]<<4|a[1::2]).tobytes()+b'\0'
F=vft.Font(SRC); n=0; data=bytearray(); idx=bytearray(F.idx); seen={}
for c in range(65536):
    w,k,o=F.e(c)
    if not k: continue
    if (0x21<=c<=0x7e or 0xa1<=c<=0x17f or 0x370<=c<=0x45f) and c in have and c!=0xad:
        nw,r=glyph(chr(c)); z=zlib.compress(r,9); w=nw; n+=1
    else: z=F.data[o:o+k]
    if z not in seen: seen[z]=len(data); data+=z
    struct.pack_into('<HHI',idx,8*c,w,len(z),seen[z])
zi=zlib.compress(bytes(idx),9); hd=bytearray(F.b[:24]); print('header',struct.unpack('<6I',hd)); 
at=[i for i in range(0,24,4) if struct.unpack_from('<I',hd,i)[0]==len(F.b)-24-len(F.data)-0]; assert len(at)==1,at; struct.pack_into('<I',hd,at[0],len(zi))
out=bytes(hd)+zi+bytes(data); cap=len(F.b); assert len(out)<=cap,(len(out),cap); open(sys.argv[1],'wb').write(out); G=vft.Font(sys.argv[1]); assert G.raw(ord('A'))==glyph('A') and G.raw(0x4e2d)==F.raw(0x4e2d); print('letters replaced',n,'size',len(out),'of',cap)
