"""Recolours every other screen: teal/blue panels -> graphite, orange/cyan highlights -> Nissan red. Layout is untouched."""
import sys,os,glob,struct,zlib
import numpy as np
from ui import UI
H=os.path.dirname(os.path.abspath(__file__)); APPS=os.path.normpath(H+'/../../analysis/rootfs/apps')+'/'
KEEP={'MainLink.data','AndroidAuto.data','CarPlay.data','AndroidWireless.data','SetupLogo.data'}  # brand icons and the CarPlay overlay stay as they are
RED=np.array((195,0,47.))
def shade(a,onred=False):
    """a: float rgb array"""
    mx=a.max(-1); mn=a.min(-1); d=np.maximum(mx-mn,1e-6); sat=d/np.maximum(mx,1); r,g,b=a[...,0],a[...,1],a[...,2]
    hue=np.where(mx==r,((g-b)/d)%6,np.where(mx==g,(b-r)/d+2,(r-g)/d+4))*60
    out=a.copy(); col=sat>.18
    blue=col&(hue>165)&(hue<262); dark=blue&(mx<125); lite=blue&(mx>=125)
    gy=.18*r+.45*g+.37*b
    lv=np.round((gy+4)*31/255)*255/31   # land on true neutral greys in 16-bit colour
    out[dark]=(np.array((244,246,248.)) if onred else np.stack([lv]*3,-1)[dark])
    # highlight: keep brightness relative to the original's peak, mix in white where it was pale
    def red(m):
        v=(mx/255)[m][:,None]; s=np.clip(sat[m]*1.25,0,1)[:,None]; out[m]=np.clip((RED*s+255*(1-s))*np.clip(v*1.05,0,1),0,255)
    red(lite); red(col&(hue>=12)&(hue<56)&(mx>70)); return out
def selected(c):
    r,g,b=c[...,0],c[...,1],c[...,2]; return ((r>120)&(b<60)&(g>40)&(g<r*.8)).mean()>.35   # orange 'active tab' picture
def recolour(u,k):
    _,w,h,f,_,raw=u.images[k]; bpp={1:4,2:2,3:3}[f]; st=(w*bpp+3)//4*4; raw=bytes(raw); a=np.frombuffer(raw,'u1')[:st*h].reshape(h,st).copy(); p=a[:,:w*bpp].reshape(h,w,bpp)
    if f==1: c=p[...,2::-1].astype(float); p[...,:3]=np.clip(shade(c,selected(c)),0,255).round()[...,::-1]
    else:
        v=p[...,0].astype(int)|p[...,1].astype(int)<<8; c=np.stack([(v>>11)*255/31,(v>>5&63)*255/63,(v&31)*255/31],-1); n=shade(c,selected(c))
        q=(n[...,0]*31/255).round().astype(int)<<11|(n[...,1]*63/255).round().astype(int)<<5|(n[...,2]*31/255).round().astype(int); q=np.where((n==c).all(-1),v,q); p[...,0]=q&255; p[...,1]=q>>8
    a[:,:w*bpp]=p.reshape(h,w*bpp); return a.tobytes()+raw[st*h:]
def squeeze(r):
    c=[]
    for m in(8,9):
        for st in(0,1): o=zlib.compressobj(9,8,15,m,st); c.append(o.compress(r)+o.flush())
    return min(c,key=len)
def repack(u,fn):
    """rewrite the image table with fn(k)->raw bytes (None = keep); widget tree bytes stay put"""
    d=u.d; T=u.i(0x14); n=u.i(T); q=T+4+8*n; tb=struct.pack('<i',n); body=b''
    for k in range(n):
        o,c=u.w(T+4+8*k,2); hs=u.i(o); rec=bytearray(d[o:o+hs]); p=u.i(o+20); z=bytes(d[p:p+c]); r=fn(k)
        if r is not None and r!=bytes(u.images[k][5]): z=squeeze(r) if z[:1]==b'\x78' else r
        struct.pack_into('<i',rec,20,q+hs); tb+=struct.pack('<2i',q,len(z)); body+=bytes(rec)+z; q+=hs+len(z)
    return bytes(d[:T])+tb+body
def encode(u,k,im):
    """RGBA picture -> raw bytes in image k's own pixel format"""
    _,w,h,f,_,raw=u.images[k]; assert im.size==(w,h); x=np.asarray(im.convert('RGBA')).astype(int); bpp={1:4,2:2,3:3}[f]; st=(w*bpp+3)//4*4; o=np.zeros((h,st),'u1')
    if f==1: p=x[...,[2,1,0,3]].astype('u1')
    else:
        v=(np.round(x[...,0]*31/255).astype(int)<<11)|(np.round(x[...,1]*63/255).astype(int)<<5)|np.round(x[...,2]*31/255).astype(int); p=np.stack([v&255,v>>8]+([np.round(x[...,3]*31/255).astype(int)] if f==3 else []),-1).astype('u1')
    o[:,:w*bpp]=p.reshape(h,w*bpp); return o.tobytes()+bytes(raw[st*h:])
def system_bar(u):
    """same top bar and icons as the home menu"""
    from theme import surf,rgb,icon,INK,LINE; from PIL import Image
    import theme; dim=(92,97,106); r={}
    def ic(k,n,col=INK,acc=theme.RED):
        _,w,h,*_=u.images[k]; q=min(w,h); im=Image.new('RGBA',(w,h),(0,0,0,0)); im.alpha_composite(icon(n,q,col,acc),((w-q)//2,(h-q)//2)); r[k]=encode(u,k,im)
    R=theme.RED
    for k,n,c,a in((1,'home',INK,R),(2,'home',R,INK),(3,'back',INK,R),(4,'back',R,INK),(5,'bt',INK,R),(6,'bt',dim,dim),(7,'sd',INK,R),(8,'sd',dim,dim),(9,'muted',INK,R),(10,'mute',INK,R),(11,'night',INK,R),(12,'day',INK,R)): ic(k,n,c,a)
    _,w,h,*_=u.images[0]; r[0]=encode(u,0,surf(w,h,lambda c:(rgb(c,(14,15,18),.72),c.rectangle(0,0,w,h),c.fill(),rgb(c,theme.RED,.9),c.rectangle(462,h-3,100,3),c.fill()))); return r
def text_colours(u):
    n=0
    for t,o,*_ in u.nodes:
        if t==0:
            c=u.i(o+8+424); 
            if c&0xffffff in(0xff,0xff0000): struct.pack_into('<i',u.d,o+8+424,(c&~0xffffff)|0xf4f6f8); n+=1
    return n
def files():
    a=sorted(glob.glob(APPS+'UI5/Data/*.data')); o={os.path.basename(f) for f in a}
    return a+[f for f in sorted(glob.glob(APPS+'Data/*.data')) if os.path.basename(f) not in o]
if __name__=='__main__':
    out=sys.argv[1]
    for f in files():
        b=os.path.basename(f); rel=os.path.relpath(f,APPS)
        if b in KEEP or rel=='UI5/Data/Main.data': continue
        u=UI(f); u.d=bytearray(u.d); assert repack(u,lambda k:None)==bytes(u.d),rel
        tc=text_colours(u); sb=system_bar(u) if b=='SystemBar.data' else {}; x=repack(u,lambda k:sb.get(k) or recolour(u,k)); 
        if x==open(f,'rb').read(): continue
        os.makedirs(os.path.dirname(f'{out}/{rel}'),exist_ok=True); open(f'{out}/{rel}','wb').write(x); print(rel,os.path.getsize(f),'->',len(x),'BIGGER' if len(x)>os.path.getsize(f) else '', 'text' if tc else '')
