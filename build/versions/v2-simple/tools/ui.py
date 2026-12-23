"""Reader for the head unit's DATAV1.0 interface files."""
import struct,zlib
import numpy as np
from PIL import Image
class UI:
    def __init__(s,path):
        s.path=path; s.d=bytearray(open(path,'rb').read()); s.images=[]
        t=s.i(0x14)
        for k in range(s.i(t)):
            o,c=s.i(t+4+8*k),s.i(t+8+8*k); bpp,w,h,a,b,p,z,_=s.w(o,8); raw=bytes(s.d[p:p+c]); raw=zlib.decompress(raw) if raw[:1]==b'\x78' else raw
            s.images.append((bpp,w,h,a,b,raw))
        s.nodes=[]; 
        for k in range(s.i(0x38)): s.walk(*s.w(0x3c+8*k,2),0,None)
    def i(s,o): return struct.unpack_from('<i',s.d,o)[0]
    def w(s,o,n): return struct.unpack_from('<%di'%n,s.d,o)
    def name(s,o): return s.d[o+8:o+136].decode('utf-16le','replace').split('\0')[0]
    def walk(s,t,o,dep,par):
        s.nodes.append((t,o,dep,par))
        if t==5:
            n=s.i(o+8+236); L=o+8+s.i(o+4)   # child list follows the fixed part (460 or 464 bytes)
            for k in range(n): s.walk(*s.w(L+8*k,2),dep+1,o)
    def img(s,k):
        # pixel format: 1 = 32-bit BGRA, 2 = RGB565, 3 = 24-bit BGR; rows padded to 4 bytes
        _,w,h,fmt,_,raw=s.images[k]; bpp={1:4,2:2,3:3}[fmt]; st=(w*bpp+3)//4*4
        if len(raw)<st*h: return None
        if fmt==3:   # RGB565 + alpha 0..31
            a=np.frombuffer(bytes(raw),'u1')[:st*h].reshape(h,st)[:,:w*3].reshape(h,w,3).astype(int); p=a[...,0]|a[...,1]<<8
            return Image.fromarray(np.stack([(p>>11)*255//31,(p>>5&63)*255//63,(p&31)*255//31,np.minimum(a[...,2],31)*255//31],-1).astype('u1'),'RGBA')
        return Image.frombytes('RGBA' if fmt==1 else 'RGB',(w,h),bytes(raw),'raw',{1:'BGRA',2:'BGR;16',3:'BGR'}[fmt],st).convert('RGBA')
def sheet(ui,path,cols=6,cell=210,bg=(60,60,70)):
    import math
    n=len(ui.images); s=Image.new('RGB',(cols*cell,math.ceil(n/cols)*cell),bg)
    for k in range(n):
        im=ui.img(k)
        if im is None: continue
        im.thumbnail((cell-8,cell-8)); s.paste(im,(k%cols*cell+4,k//cols*cell+4),im)
    s.save(path)

import vft,os
_F=None
def text(im,s_,rect,h,col,flags,fit,font=None):
    """draw with the device font: flags are Win32 DT_ bits (1 centre, 2 right, 4 v-centre)"""
    global _F
    _F=font or _F or vft.Font(os.path.join(os.path.dirname(os.path.abspath(__file__)),'../../analysis/rootfs/apps/Font30_4Bit.vft'))
    x,y,w,hh=rect; size=(hh if fit else (h or min(30,hh))) or 30; cells=[_F.glyph(ord(c)) for c in s_]; cells=[c for c in cells if c]
    if not cells: return
    W=sum(c[0] for c in cells); line=np.zeros((30,W+4)); p=0
    for adv,lb,g in cells:
        n=min(g.shape[1],W+4-p); line[:,p:p+n]=np.maximum(line[:,p:p+n],g[:,:n]); p+=adv
    m=Image.fromarray((line*17).astype('u1')).resize((max(1,round((W+4)*size/30)),size),Image.BILINEAR)
    X=x+((w-m.width)//2 if flags&1 else (w-m.width if flags&2 else 0)); Y=y+((hh-size)//2 if flags&4 else 0)
    im.paste(Image.new('RGBA',m.size,col+(255,)),(X,Y),m)
def render(ui,bg,samples={},states={},skip=(),font=None):
    im=bg.convert('RGBA').copy()
    def put(k,x,y):
        if 0<=k<len(ui.images) and ui.img(k): i=ui.img(k); im.alpha_composite(i.crop((max(0,-x),max(0,-y),i.width,i.height)),(max(0,x),max(0,y))) if x<1024 and y<600 and x+i.width>0 and y+i.height>0 else None
    def go(t,o,ox,oy):
        n=ui.name(o)
        if n in skip: return
        b=o+8; x,y,w,h=ui.w(b+204,4)
        if t==5:
            put(ui.i(b+220),ox+x,oy+y); L=b+ui.i(o+4)
            for k in range(ui.i(b+236)): go(*ui.w(L+8*k,2),ox+x,oy+y)
        elif t==1:
            put(ui.i(b+220),ox+x,oy+y); L=b+ui.i(o+4)
            for k in range(ui.i(b+244)+ui.i(b+252)): go(*ui.w(L+8*k,2),ox+x,oy+y)
        elif t==4: 
            ns=ui.i(b+232); st=[ui.w(b+248+8*k,2) for k in range(ns)]; st and put(st[states.get(n,0)][1],ox+x,oy+y)
        elif t==0:
            x,y,w,h=ui.w(b+404,4); s_=samples.get(n) or ui.d[b+204:b+404].decode('utf-16le').split('\0')[0]; c=ui.i(b+424)&0xffffff
            text(im,s_,(ox+x,oy+y,w,h),ui.i(b+420),(c>>16,c>>8&255,c&255),ui.i(b+448),ui.i(b+444),font)
    for k in range(ui.i(0x38)): go(*ui.w(0x3c+8*k,2),0,0)
    return im.convert('RGB')
