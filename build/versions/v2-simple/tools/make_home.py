"""Builds the new home menu (UI5/Data/Main.data)."""
import struct
import sys,os
from ui import *; from uiw import *; from theme import *
H=os.path.dirname(os.path.abspath(__file__)); ROOT=H+'/../../'
SRC=ROOT+'analysis/rootfs/apps/UI5/Data/Main.data'
def build():
    u=UI(SRC); menu,dock,bar=tree(u); old=blobs(u); imgs=[]
    def add(im): imgs.append(pack(im)); return len(imgs)-1
    btn={}
    for n in menu.k+dock.k:
        if n.t==1: btn.setdefault(struct.unpack_from('<i',n.f,240)[0],n)
    strs={u8[0:128].decode('utf-16le').split('\0')[0]:n for n in menu.k if n.t==0 for u8 in [bytes(n.f)]}
    proto=btn[521]
    def button(key,x,y,a,b):   # plain picture button; labels are part of the picture so they stay sharp
        n=Node(1,bytes(proto.f)); n.base=proto.base
        return n.set(_204=(x,y,a.width,a.height),_220=(add(a),add(b)),_240=key,_244=0,_252=0)
    def status(n,x,y,w,h=28): return strs[n].set(_404=(x,y,w,h),_424=0xaca49e)
    X,Y=28,0; HW,HH=280,428; TW,TH,G=160,208,12; tx=X+HW+G
    kids=[button(520,X,Y,*[tile(HW,HH,'carplay','Apple CarPlay',p,True,ipx=150,iy=92,ty=300,px=28) for p in(0,1)])]
    # two wide tiles above three narrower ones; both rows span the same 676 px
    rows=[[(521,'auto','Android Auto'),(39,'music','BT Music')],[(29,'usb','USB'),(28,'sd','SD Card'),(36,'rear','Camera')]]; span=1024-28-tx
    for r,row in enumerate(rows):
        w=(span-G*(len(row)-1))//len(row)
        for c,(key,ic,t) in enumerate(row):
            x,y=tx+c*(w+G),Y+r*(TH+G); kids.append(button(key,x,y,*[tile(w,TH,ic,t,p,ipx=80,iy=34,ty=142,px=22) for p in(0,1)]))
            if key==521: kids.append(status('ViewShowStrAutoConnect',x,162,w,30))
    kids.append(status('ViewShowStrCarPlayConnect',X,340,HW,30))
    menu.k=kids; menu.set(_204=(0,82,1024,428),_224=0,_236=len(kids),_240=(0,)*8)
    # dock: five equal, full-height touch targets
    W,Hd=1024,75
    bg=surf(W,Hd,lambda c:(rgb(c,(14,15,18),.88),c.rectangle(0,0,W,Hd),c.fill(),rgb(c,(150,156,166),.35),c.rectangle(0,0,W,1),c.fill())); ibg=add(bg)
    def cell(ic,p=False,t=None):
        im=Image.new('RGBA',(184,Hd),(0,0,0,0))
        if p: im=surf(184,Hd,lambda c:(rr(c,6,5,172,Hd-10,14),rgb(c,RED,.55),c.fill()))
        im.alpha_composite(icon(ic,38,accent=INK if p else RED),(73,7)); label(im,t,92,58,15,500,INK if p else MUTE); return im
    xs=[20+200*k for k in range(5)]; dk=[]
    img4={}
    def stateful(key,k,a,b,t):
        n=btn[key].copy(); c=n.k[0]; n.set(_204=(xs[k],0,184,Hd),_220=(-1,-1)); st=[add(cell(a,t=t)),add(cell(b,t=t))]
        o=248; 
        for j,s in enumerate(st): struct.pack_into('<i',c.f,o+8*j+4,s)
        c.set(_204=(0,0,184,Hd)); return n
    def plain(key,k,ic,t): return button(key,xs[k],0,cell(ic,t=t),cell(ic,True,t))
    dk=[stateful(109,0,*MUTE_IC,'Mute'),plain(523,1,'speaker','Audio Out'),plain(677,2,'sound','Sound'),plain(672,3,'settings','Settings'),stateful(590,4,*NIGHT_IC,'Day / Night')]
    dock.k=dk; dock.set(_220=ibg,_236=5)
    # status bar
    b=surf(1024,66,lambda c:(rgb(c,(14,15,18),.72),c.rectangle(0,0,1024,66),c.fill(),rgb(c,RED,.9),c.rectangle(462,63,100,3),c.fill()))
    label(b,'NISSAN NOTE',112,33,20,600); bar.set(_220=add(b))
    for n in bar.k:
        if n.t==4:
            nm=bytes(n.f[:128]).decode('utf-16le').split('\0')[0]; ic='bt' if 'Bt' in nm else 'sd'; w,h=struct.unpack_from('<2i',n.f,212)
            cnt=struct.unpack_from('<i',n.f,232)[0]
            for j in range(cnt):
                i=struct.unpack_from('<i',n.f,252+8*j)[0]
                if i<0: continue
                ow,oh,_=old[i]; on=(i==ON[ic]); im=Image.new('RGBA',(ow,oh),(0,0,0,0)); q=min(ow,oh); g=icon(ic,q,col=INK if on else (92,97,106),accent=RED if on else (92,97,106)); im.alpha_composite(g,((ow-q)//2,(oh-q)//2)); struct.pack_into('<i',n.f,252+8*j,add(im))
    return write(u,[menu,dock,bar],imgs)
MUTE_IC=('muted','mute'); NIGHT_IC=('night','day'); ON={'bt':32,'sd':34}
if __name__=='__main__':
    d=build(); open(sys.argv[1],'wb').write(d); print('size',len(d),'stock',os.path.getsize(SRC))
