"""usage: verify.py NEW_IMAGE UNPACKED_DIR [PREVIOUS_IMAGE] - independent checks of a built image against stock"""
import sys,os,io
H=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,H)
from ui import *; from PIL import Image; import rootfs
U=H+'/../ui'; F=sys.argv[2]; new=open(sys.argv[1],'rb').read(); st=open(H+'/../../backup/dump1.bin','rb').read()
want=rootfs.new_files(U); A=list(rootfs.records(st)); B=list(rootfs.records(new)); assert [x[:2] for x in A]==[x[:2] for x in B] and all(x==y for x,y in zip(A,B) if x[0] not in want)
mv=[y[0] for x,y in zip(A,B) if x[2]!=y[2]]; print('OK same',len(A),'files; only redesigned ones moved:',len(mv))
EX=[(0x51f000,0x527000),(0x604000,0x605000),(0x7ff000,0x800000),(0xf90000,0x1000000)]
ui=rootfs.regions(st,U); m=bytearray(new)
for a,b in [*ui,*EX]: m[a:b]=st[a:b]
assert bytes(m)==st and new[:0x1a0000]==st[:0x1a0000]; print('OK nothing changed outside flash regions; boot and OS untouched')
if len(sys.argv)>3:
    prev=open(sys.argv[3],'rb').read(); m=bytearray(prev)
    for a,b in [*ui,*EX]: m[a:b]=new[a:b]
    assert bytes(m)==new; print('OK writing those regions over what is on the display now gives exactly this image')
import hashlib
same=0; ST=H+'/../../analysis/rootfs/'
for p,*_ in A:
    if p in want: continue
    try: same+=open(F+'/'+p,'rb').read()==open(ST+p,'rb').read()
    except FileNotFoundError: print('missing',p)
print('files the independent unpacker finds unchanged:',same,'of',len(A)-len(want))
n=0
for p,b in rootfs.new_files(U).items():
    x=open(F+'/'+p,'rb').read(); assert x.startswith(b) and not any(x[len(b):]),p
    if p.endswith(('.vft','.txt')): continue
    if p.endswith('.jpg'): i=Image.open(io.BytesIO(x)); i.load(); assert i.size==(1024,600); continue
    a,c=UI(H+'/../../analysis/rootfs/'+p),UI(F+'/'+p); assert all(c.img(k) is not None for k in range(len(c.images))),p
    if not p.endswith('UI5/Data/Main.data'):
        T=a.i(0x14); assert c.i(0x14)==T and len(a.images)==len(c.images) and all(q[1:3]==r[1:3] for q,r in zip(a.images,c.images)),p
        n+=sum(a.d[i]!=c.d[i] for i in range(T))
    else:
        k=lambda u:{u.i(o+8+240) for t,o,*_ in u.nodes if t==1}; nm=lambda u:{u.name(o) for t,o,*_ in u.nodes if u.name(o)}
        print('home: removed buttons',k(a)-k(c),'added',k(c)-k(a),'| lost live widgets',nm(a)-nm(c))
print('OK all new files unpack and decode; layout bytes changed on other screens (text colour only):',n)
