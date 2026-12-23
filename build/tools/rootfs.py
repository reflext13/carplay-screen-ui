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
def records(d,o=None,n=None,path=''):
    """like walk, but yields the address of each file's directory record as well"""
    if o is None: o,n=struct.unpack_from('<2I',d,BASE+8)
    p=BASE+o; end=p+n
    while p<end:
        off,size,usize=struct.unpack_from('<3I',d,p); rl,at,nl,el=struct.unpack_from('<4H',d,p+12)
        if rl==0: break
        nm=bytes(d[p+20:p+20+nl]).split(b'\0')[0].decode('latin1')
        if nm not in('.','..',''):
            if at&1: yield from records(d,off,size,path+nm+'/')
            else: yield path+nm,p,BASE+off,size,usize
        p+=rl
END=0xf90000; UP=lambda x:(x+15)&~15
def plan(base,uidir):
    """[(new bytes, old address, old size, new address, [directory records])]; files that outgrow their slot move into free space"""
    want=new_files(uidir); by={}; seen=set(); last=0
    for p,r,o,s,u in records(base): by.setdefault(o,[]).append((p,s,u,r)); last=max(last,o+s)
    assert not any(base[UP(last):END]),'space after the last file is not blank'
    free=[[UP(last)+4096,END]]; stay=[]; move=[]
    for o,l in by.items():
        hit=[x for x in l if x[0] in want]
        if not hit: continue
        assert len(hit)==len(l),('shared with an unchanged file',l); new=want[l[0][0]]; assert all(want[x[0]]==new for x in l),('shared, different',l)
        s=l[0][1]; stock=open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'../../analysis/rootfs',l[0][0]),'rb').read(); assert l[0][2] in(0,s) and base[o:o+s]==stock,l
        seen|={x[0] for x in l}; rec=[x[3] for x in l]
        if len(new)<=s: stay.append((new,o,s,o,rec)); free.append([UP(o+len(new)),(o+s)&~15])
        else: move.append((new,o,s,rec)); free.append([UP(o),(o+s)&~15])
    assert seen==set(want),set(want)-seen
    free=sorted(f for f in free if f[1]>f[0]); out=stay
    for new,o,s,rec in sorted(move,key=lambda m:-len(m[0])):
        f=min((f for f in free if f[1]-f[0]>=len(new)),key=lambda f:f[1]-f[0],default=None); assert f,('no room',len(new)); out.append((new,o,s,f[0],rec)); f[0]=UP(f[0]+len(new))
    return out
def regions(d,uidir,gap=0x10000):
    iv=[]
    for new,o,s,at,rec in plan(d,uidir): iv+=[(o,o+s),(at,at+len(new))]+[(r,r+20) for r in rec]
    iv=sorted((a&~4095,(b+4095)&~4095) for a,b in iv+[(BASE,BASE+32)]); out=[]
    for a,b in iv:
        if out and a-out[-1][1]<=gap: out[-1][1]=max(b,out[-1][1])
        else: out.append([a,b])
    return out
def apply(base,d,uidir):
    P=plan(base,uidir)
    for new,o,s,at,rec in P: d[o:o+s]=bytes(s)      # clear old slots first, then place
    for new,o,s,at,rec in P:
        d[at:at+len(new)]=new
        if True:   # always record the true size, because spare space behind a shorter file may be reused
            for r in rec: u,=struct.unpack_from('<I',d,r+8); struct.pack_into('<3I',d,r,at-BASE,len(new),len(new) if u else 0)
    first=min(o for _,_,o,_,_ in records(base)); l0=max(o+s for _,_,o,s,_ in records(base)); assert struct.unpack_from('<I',base,BASE+24)[0]==l0-first
    struct.pack_into('<I',d,BASE+24,max(o+s for _,_,o,s,_ in records(d))-first)
    ex=sorted({(o,s) for _,_,o,s,_ in records(d)}); assert all(a[0]+a[1]<=b[0] for a,b in zip(ex,ex[1:])) and ex[-1][0]+ex[-1][1]<=END,'overlap'
    return len(P),sum(p[3]!=p[1] for p in P)
if __name__=='__main__':
    import sys
    for i,(a,b) in enumerate(regions(open(sys.argv[1],'rb').read(),sys.argv[2])): print(f'ui{i} {a} {b-a}')
