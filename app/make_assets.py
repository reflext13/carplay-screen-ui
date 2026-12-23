"""Draws the artwork, icons and letters once on the PC and packs them for the app: assets.bin + assets.h"""
import sys,os,struct
H=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,H+'/../build/tools')
import kit,numpy as np
from kit import satin,icon
from PIL import Image
out=bytearray(); hdr=['#pragma once']
def add(b):
    while len(out)%8: out.append(0)
    o=len(out); out.extend(b); return o
def rgb(name,a): a=np.clip(a,0,255).round().astype('u1'); hdr.append(f'#define IMG_{name} {add(a.tobytes())}\n#define IMG_{name}_W {a.shape[1]}\n#define IMG_{name}_H {a.shape[0]}')
rgb('BG',satin(512,300,edge=.36,amt=.75,seed=0))
hw,hh=392,436; a=satin(hw,hh,.02,.62,.10,.95,tint=((16,10,14),(74,40,52)),glow=(236,16,62),gx=.34,amt=1.5,seed=3); y,x=np.mgrid[0:hh,0:hw].astype(float)
a+=(np.exp(-(np.hypot(x-196,y-154)/150)**2)*.42)[...,None]*np.array((214,10,54.)); a*=(1-.55*np.clip((y-hh*.6)/(hh*.4),0,1))[...,None]; rgb('HERO',a)
I=[('CARPLAY','carplay',84),('AUTO','auto',36),('MUSIC','music',36),('USB','usb',36),('SD','sd',36),('GEAR','gear',36),('MUTE','vol',34),('SPEAKER','speaker',34),('SOUND','sound',34),('NIGHT','night',34),('DAY','day',34),('HOME','home',34),('BACK','back',36),('PLUG','usb',76)]
rows=[]
for n,k,px in I: rows.append((px,add(np.asarray(icon(k,px).getchannel('A')).tobytes())))
hdr.append('enum{'+','.join('IC_'+n for n,_,_ in I)+'};'); hdr.append(f'#define ICONS {add(b"".join(struct.pack("<II",*r) for r in rows))}')
chars=''.join(map(chr,range(32,127)))+'°·–’é'
fonts=[('S',18),('M',24),('L',36),('XL',84)]; ft=[]
for n,px in fonts:
    f=kit.font(px); g=[]
    for c in (chars if n!='XL' else ' 0123456789:'):
        m=f.getmask(c,mode='L'); w,h=m.size; ox,oy=f.getbbox(c,anchor='ls')[:2]; g.append(struct.pack('<IHHhhI',ord(c),w,h,ox,oy,add(bytes(m)) if w*h else 0)+struct.pack('<i',round(f.getlength(c)*64)))
    ft.append((add(b''.join(g)),len(g)))
hdr.append('enum{'+','.join('F_'+n for n,_ in fonts)+'};'); hdr.append(f'#define FONTS {add(b"".join(struct.pack("<II",*r) for r in ft))}')
open(H+'/assets.bin','wb').write(out); open(H+'/assets.h','w').write('\n'.join(hdr)+'\n'); print('artwork',len(out)//1024,'KB')
