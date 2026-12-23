"""Writer for DATAV1.0 files made of windows(5), buttons(1), strings(0) and images(4)."""
import struct,zlib
from ui import UI
class Node:
    def __init__(s,t,fixed,kids=()): s.t=t; s.f=bytearray(fixed); s.k=list(kids)
    def size(s): return 8+len(s.f)+(8*len(s.k)+sum(c.size() for c in s.k) if s.t in(1,5) else 0)
    def set(s,**kw):
        for k,v in kw.items():
            for i,x in enumerate(v if isinstance(v,(tuple,list)) else (v,)): struct.pack_into('<i',s.f,int(k[1:])+4*i,x)
        return s
    def name(s,n): s.f[0:128]=n.encode('utf-16le').ljust(128,b'\0'); return s
    def copy(s): n=Node(s.t,bytes(s.f),[c.copy() for c in s.k]); n.base=s.base; return n
    def emit(s,o,out):
        base=s.base; assert s.t not in(1,5) or base==len(s.f),(s.t,base,len(s.f)); out+=struct.pack('<2i',s.size(),base)+s.f
        if s.t in(1,5):
            p=o+8+len(s.f)+8*len(s.k)
            for c in s.k: out+=struct.pack('<2i',c.t,p); p+=c.size()
            p=o+8+len(s.f)+8*len(s.k)
            for c in s.k: c.emit(p,out); p+=c.size()
def parse(u,t,o):
    sz,base=u.w(o,2)
    if t in(1,5):
        n=u.i(o+8+236) if t==5 else u.i(o+8+244)+u.i(o+8+252); L=o+8+base
        x=Node(t,u.d[o+8:L],[parse(u,*u.w(L+8*k,2)) for k in range(n)])
    else: x=Node(t,u.d[o+8:o+sz])
    x.base=base; assert x.size()==sz,(t,o,x.size(),sz); return x
Node.base=0
def tree(u): n=u.i(0x38); return [parse(u,*u.w(0x3c+8*k,2)) for k in range(n)]
def write(u,wins,images,level=9):
    """images: list of already-compressed (w,h,blob) or original 7-tuples"""
    out=bytearray(u.d[:0x38])+struct.pack('<i',len(wins)); p=0x3c+8*(len(wins)+3); tail=[]
    for w in wins: out+=struct.pack('<2i',5,p); p+=w.size()
    for k in range(3): out+=struct.pack('<2i',6,p+12*k)
    # preserve the original gap between header and first window
    o=len(out)
    for w in wins: w.emit(o,out); o=len(out)
    out+=struct.pack('<3i',12,4,0)*3; T=len(out); struct.pack_into('<i',out,0x14,T); struct.pack_into('<i',out,0x20,T-32)
    q=T+4+8*len(images); tb=struct.pack('<i',len(images)); body=b''
    for w,h,z in images:
        tb+=struct.pack('<2i',q,len(z)); body+=struct.pack('<8i',32,w,h,1,3,q+32,1,0)+z; q+=32+len(z)
    return bytes(out)+tb+body
def blobs(u):
    r=[]; t=u.i(0x14)
    for k in range(u.i(t)):
        o,c=u.w(t+4+8*k,2); _,w,h,*_ =u.w(o,8); p=u.i(o+20); r.append((w,h,bytes(u.d[p:p+c])))
    return r
if __name__=='__main__':
    import sys
    for f in sys.argv[1:]:
        u=UI(f); x=write(u,tree(u),blobs(u)); print(f[-30:],'identical' if x==bytes(u.d) else ('DIFFERENT',len(x),len(u.d),next(i for i in range(min(len(x),len(u.d))) if x[i]!=u.d[i])))
