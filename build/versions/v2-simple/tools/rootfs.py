"""Locates files inside the display's MINFS system partition."""
import struct,os
BASE=0x1a0000
def walk(d,o=None,n=None,path=''):
    if o is None: o,n=struct.unpack_from('<2I',d,BASE+8)
    p=BASE+o; end=p+n
    while p<end:
        off,size,usize=struct.unpack_from('<3I',d,p); rl,at,nl,el=struct.unpack_from('<4H',d,p+12)
        if rl==0: break
        nm=bytes(d[p+20:p+20+nl]).split(b'\0')[0].decode('latin1')
        if nm not in('.','..',''):
            if at&1: yield from walk(d,off,size,path+nm+'/')
            else: yield path+nm,BASE+off,size,usize
        p+=rl
def new_files(uidir):
    r={}
    for t,_,fs in os.walk(uidir):
        for f in fs: q=os.path.join(t,f); r['apps/'+os.path.relpath(q,uidir)]=open(q,'rb').read()
    return r
def regions(d,uidir,gap=0x10000):
    want=new_files(uidir); iv=sorted((o&~4095,(o+s+4095)&~4095) for p,o,s,_ in walk(d) if p in want); out=[]
    for a,b in iv:
        if out and a-out[-1][1]<=gap: out[-1][1]=max(b,out[-1][1])
        else: out.append([a,b])
    return out
def apply(base,d,uidir):
    want=new_files(uidir); by={}; n=0; seen=set()
    for p,o,s,u in walk(base): by.setdefault(o,[]).append((p,s,u))
    for o,l in by.items():
        hit=[x for x in l if x[0] in want]
        if not hit: continue
        assert len(hit)==len(l),('shared with an unchanged file',l); new=want[l[0][0]]; assert all(want[p]==new for p,_,_ in l),('shared, different',l)
        s=l[0][1]; stock=open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'../../analysis/rootfs',l[0][0]),'rb').read()
        assert l[0][2] in(0,s) and base[o:o+s]==stock and len(new)<=s,(l,len(new)); d[o:o+s]=new+b'\0'*(s-len(new)); seen|={p for p,_,_ in l}; n+=1
    assert seen==set(want),set(want)-seen; return n
if __name__=='__main__':
    import sys
    for i,(a,b) in enumerate(regions(open(sys.argv[1],'rb').read(),sys.argv[2])): print(f'ui{i} {a} {b-a}')
