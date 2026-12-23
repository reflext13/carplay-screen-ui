"""Builds the home menu (UI5/Data/Main.data): one hero card, five cards, floating dock."""
import struct,sys,os
from ui import *; from uiw import *; from kit import *; import kit
H=os.path.dirname(os.path.abspath(__file__)); ROOT=H+'/../../'
SRC=ROOT+'analysis/rootfs/apps/UI5/Data/Main.data'
import zlib
def pack(im): return (*im.size,zlib.compress(np.asarray(im.convert('RGBA'))[...,[2,1,0,3]].tobytes(),9))
def clip(im,r):
    w,h=im.size; m=surf(w,h,lambda c:(rr(c,.75,.75,w-1.5,h-1.5,r),rgb(c,(255,255,255)),c.fill())); im.putalpha(m.getchannel('A')); return im
def rim(w,h,r,p):
    def f(c): rr(c,.75,.75,w-1.5,h-1.5,r); grad(c,0,0,0,h,(0,(255,255,255),.55 if p else .30),(.4,(255,255,255),.10),(1,(255,255,255),.07)); c.set_line_width(1.3); c.stroke()
    return surf(w,h,f)
def hero(w,h,p):
    a=satin(w,h,.02,.62,.10,.95,tint=((16,10,14),(74,40,52)),glow=(236,16,62),gx=.34,amt=1.5+.5*p,seed=3)
    y,x=np.mgrid[0:h,0:w].astype(float); cx,cy=w/2,154; r=np.hypot(x-cx,y-cy)
    a+=(np.exp(-(r/150)**2)*(.42 if not p else .62))[...,None]*np.array((214,10,54.))
    a*=(1-.55*np.clip((y-h*.60)/(h*.4),0,1))[...,None]     # calm area behind the words
    im=clip(Image.fromarray(np.clip(a,0,255).round().astype('u1'),'RGB').convert('RGBA'),24)
    def ring(c):
        for R,al in((112,.10),(92,.16)): c.arc(cx,cy,R,0,7); rgb(c,(255,255,255),al); c.set_line_width(1.2); c.stroke()
        c.arc(cx,cy,72,0,7); grad(c,0,cy-72,0,cy+72,(0,(255,255,255),.22),(1,(255,255,255),.05)); c.fill_preserve(); grad(c,0,cy-72,0,cy+72,(0,(255,255,255),.55),(1,(255,255,255),.08)); c.set_line_width(1.4); c.stroke()
    im.alpha_composite(surf(w,h,ring)); put(im,'carplay',cx,cy,84,lw=2.2); text(im,'Apple CarPlay',30,h-86,38,anchor='lm'); im.alpha_composite(rim(w,h,24,p)); return im
def card(w,h,ic,t,p):
    im=glass(w,h,22,a=.06,dark=.64,pressed=p)
    if p: im.alpha_composite(surf(w,h,lambda c:(rr(c,1,1,w-2,h-2,22),grad(c,0,0,0,h,(0,RED,.10),(1,RED,.55)),c.fill())))
    d=72
    def chip(c): c.arc(24+d/2,24+d/2,d/2,0,7); grad(c,0,24,0,24+d,(0,(255,255,255),.17),(1,(255,255,255),.05)); c.fill_preserve(); grad(c,0,24,0,24+d,(0,(255,255,255),.36),(1,(255,255,255),.05)); c.set_line_width(1.2); c.stroke()
    im.alpha_composite(surf(w,h,chip)); put(im,ic,24+d/2,24+d/2,40); text(im,t,26,h-42 if t!='Android Auto' else h-68,27,anchor='lm'); return im
def build():
    u=UI(SRC); menu,dock,bar=tree(u); old=blobs(u); imgs=[]
    def add(im): imgs.append(pack(im)); return len(imgs)-1
    btn={}
    for n in menu.k+dock.k:
        if n.t==1: btn.setdefault(struct.unpack_from('<i',n.f,240)[0],n)
    strs={bytes(n.f)[0:128].decode('utf-16le').split('\0')[0]:n for n in menu.k if n.t==0}; proto=btn[521]
    def button_(key,x,y,a,b):
        n=Node(1,bytes(proto.f)); n.base=proto.base
        return n.set(_204=(x,y,a.width,a.height),_220=(add(a),add(b)),_240=key,_244=0,_252=0)
    def status(n,x,y,w,h): return strs[n].set(_404=(x,y,w,h),_420=22,_424=0xb0a89e,_444=0,_448=36)   # left, middle, 22 px
    X=24; HW,HH=392,436; G=14; tx=X+HW+G; span=1024-24-tx; TH=(HH-G)//2
    kids=[button_(520,X,0,*[hero(HW,HH,p) for p in(0,1)])]
    for r,row_ in enumerate([[(521,'auto','Android Auto'),(39,'music','Music')],[(29,'usb','USB'),(28,'sd','SD card'),(36,'camera','Camera')]]):
        w=(span-G*(len(row_)-1))//len(row_)
        for c,(key,ic,t) in enumerate(row_):
            x,y=tx+c*(w+G),r*(TH+G); w=1000-x if c==len(row_)-1 else w; kids.append(button_(key,x,y,*[card(w,TH,ic,t,p) for p in(0,1)]))
            if key==521: kids.append(status('ViewShowStrAutoConnect',x+27,TH-48,w-40,30))
    kids.append(status('ViewShowStrCarPlayConnect',X+32,HH-58,HW-60,30))
    menu.k=kids; menu.set(_204=(0,72,1024,HH),_224=0,_236=len(kids),_240=(0,)*8)
    Wd,Hd=1024,75; ibg=add(glass_dock(Wd,Hd)); xs=[34+192*k for k in range(5)]; cw=188
    def cell(ic,t,p=False,on=False):
        im=surf(cw,Hd,lambda c:(rr(c,8,5,cw-16,Hd-14,14),grad(c,0,0,0,Hd,(0,RED,.25),(1,RED,.85)),c.fill())) if p else blank(cw,Hd)
        put(im,ic,cw/2,24,33,INK if not on else HOT); return text(im,t,cw/2,51,17,INK if p else (176,183,192))
    def stateful(key,k,a,b,ta,tb):
        n=btn[key].copy(); c=n.k[0]; n.set(_204=(xs[k],0,cw,Hd),_220=(-1,-1)); st=[add(cell(a,ta,on=(a=='muted'))),add(cell(b,tb))]
        for j,s in enumerate(st): struct.pack_into('<i',c.f,248+8*j+4,s)
        c.set(_204=(0,0,cw,Hd)); return n
    plain=lambda key,k,ic,t: button_(key,xs[k],0,cell(ic,t),cell(ic,t,True))
    dock.k=[stateful(109,0,'muted','vol','Mute','Mute'),plain(523,1,'speaker','Audio out'),plain(677,2,'sound','Sound'),plain(672,3,'settings','Settings'),stateful(590,4,'night','day','Day / Night','Day / Night')]
    dock.set(_220=ibg,_236=5)
    b=surf(1024,66,lambda c:(c.rectangle(0,0,1024,66),grad(c,0,0,0,66,(0,NIGHT,.72),(1,NIGHT,0)),c.fill()))
    text(b,'NISSAN',30,34,21,anchor='lm',b=True,track=5); text(b,'NOTE',152,34,21,(176,183,192),'lm',track=5); bar.set(_220=add(b))
    bar.k=[n for n in bar.k if n.t==4]; bar.set(_236=len(bar.k))      # the page name is not needed on the home menu
    for n in bar.k:
        nm=bytes(n.f[:128]).decode('utf-16le').split('\0')[0]; ic='bt' if 'Bt' in nm else 'sd'; cnt=struct.unpack_from('<i',n.f,232)[0]
        for j in range(cnt):
            i=struct.unpack_from('<i',n.f,252+8*j)[0]
            if i<0: continue
            ow,oh,_=old[i]; im=blank(ow,oh); put(im,ic,ow/2,oh/2,min(ow,oh)-3,INK if i==ON[ic] else (84,90,99)); struct.pack_into('<i',n.f,252+8*j,add(im))
    return write(u,[menu,dock,bar],imgs)
def glass_dock(w,h):
    def f(c): rr(c,24.75,.75,w-49.5,h-7,20); rgb(c,NIGHT,.62); c.fill_preserve(); grad(c,0,0,0,h,(0,(255,255,255),.10),(1,(255,255,255),.04)); c.fill_preserve(); grad(c,0,0,0,h,(0,(255,255,255),.26),(1,(255,255,255),.05)); c.set_line_width(1.2); c.stroke()
    return surf(w,h,f)
ON={'bt':32,'sd':34}
if __name__=='__main__':
    d=build(); assert len(d)<=os.path.getsize(SRC),len(d); open(sys.argv[1],'wb').write(d); print('size',len(d),'stock',os.path.getsize(SRC))
