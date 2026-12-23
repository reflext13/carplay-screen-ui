"""usage: build_image.py BASE_DUMP OUT_IMAGE   - applies the Nissan/tuning changes to a 16 MB dump of this display"""
import sys,struct,zlib,hashlib,os
base=open(sys.argv[1],'rb').read(); d=bytearray(base); assert len(d)==1<<24
A=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..'); stock=os.path.join(A,'..','analysis')
rd=lambda *p:open(os.path.join(*p),'rb').read()
def swap(old,new,count):
    assert len(old)==len(new); n=0; i=base.find(old)
    while i>=0: d[i:i+len(old)]=new; n+=1; i=base.find(old,i+1)
    assert n==count,(n,count)
# 1. CarPlay icons (padded with a valid PNG comment chunk to the stock size)
for s in (120,180,256):
    old=rd(stock,'rootfs/apps/CarPlay',f'icon_{s}x{s}.png'); new=rd(A,'art',f'icon_{s}x{s}.png'); gap=len(old)-len(new); assert gap>=22
    t=b'tEXt'+b'Comment\0'+b' '*(gap-20); new=new[:-12]+struct.pack('>I',len(t)-4)+t+struct.pack('>I',zlib.crc32(t))+new[-12:]
    swap(old,new,1)
# 1b. floating circle in CarPlay: start position (top-left corner of the 60x60 circle, screen is 1024x600)
DOT=(int(os.environ.get('DOT_X','18')),int(os.environ.get('DOT_Y','455'))); assert 0<=DOT[0]<=964 and 0<=DOT[1]<=540
lay=rd(stock,'rootfs/apps/UI5/Data/CarPlay.data'); at=lay.find('ViewShowButtonDot'.encode('utf-16le'))+204
assert struct.unpack_from('<4i',lay,at)==(923,132,60,60)
swap(lay,lay[:at]+struct.pack('<2i',*DOT)+lay[at+8:],2)
# 1c. redesigned screens: each new file replaces its stock counterpart in place, zero-padded to the same size
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); import rootfs
print('screens replaced',rootfs.apply(base,d,os.path.join(A,'ui')))
# 2. settings partition: walk the FAT12 volume in both copies
TUNE={'linkFrameRate':os.environ.get('FPS','60'),'animationType':'1','bPrintLog':'0','startUpDelayTime':'100','carplayIconLabel':'Nissan','carplayCarName':'Nissan','btLocalName':'Nissan'}
def files(o):
    bps,spc,rs,nf,re=struct.unpack_from('<HBHBH',base,o+11); spf,=struct.unpack_from('<H',base,o+22)
    root=o+(rs+nf*spf)*bps; data=root+re*32; fat=base[o+rs*bps:o+(rs+spf)*bps]; out={}
    for i in range(re):
        e=base[root+i*32:root+i*32+32]
        if e[0] in(0,0xe5) or e[11]&0x18: continue
        c,sz=struct.unpack_from('<HI',e,26); ch=[]; 
        while 2<=c<0xff0: ch.append(data+(c-2)*spc*bps); v=struct.unpack_from('<H',fat,c*3//2)[0]; c=v>>4 if c&1 else v&0xfff
        out[e[:11].decode('latin1')]=(sz,ch,spc*bps)
    return out
def get(f): return b''.join(base[c:c+f[2]] for c in f[1])[:f[0]]
def put(f,b):
    assert len(b)==f[0]
    for k,c in enumerate(f[1]): x=b[k*f[2]:(k+1)*f[2]]; d[c:c+len(x)]=x
cfgs=[]
for o in (0xf90000,0xfc8000):
    fs=files(o); c=next(v for k,v in fs.items() if k.startswith('CONFIG  INI')); s=next(v for k,v in fs.items() if 'CONFIG~' in k and k.endswith('BIN')); l=next(v for k,v in fs.items() if k.startswith('STALOGO'))
    old=get(c); assert struct.unpack('<I',get(s))[0]==sum(old); lines=old.split(b'\r\n'); hit=set()
    for i,x in enumerate(lines):
        k=x.split(b'=')[0].decode('latin1')
        if k in TUNE: lines[i]=(k+'='+TUNE[k]).encode(); hit.add(k)
    assert hit==set(TUNE),set(TUNE)-hit
    new=b'\r\n'.join(lines); clean=new
    while len(new)>c[0]:   # make room by dropping blank lines
        j=new.rfind(b'\r\n\r\n'); assert j>=0; new=new[:j]+new[j+2:]
    new+=b'\n'*(c[0]-len(new)); put(c,new); put(s,struct.pack('<I',sum(new))); cfgs.append(new)
    j=rd(A,'art/stalogo.jpg'); assert len(j)<=l[0]; put(l,j+b'\0'*(l[0]-len(j)))
assert cfgs[0]==cfgs[1]
open(sys.argv[2],'wb').write(d); open(os.path.join(A,'Config.ini'),'wb').write(cfgs[0])
blk=[i for i in range(0,1<<24,65536) if d[i:i+65536]!=base[i:i+65536]]
print('sha256',hashlib.sha256(d).hexdigest()); print('changed 64K blocks',[hex(b) for b in blk])
