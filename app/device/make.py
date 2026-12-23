"""Builds the memory-only test into device/out/. Everything comes from this display's own backup plus app.bin."""
import sys,os,struct,lzma,subprocess,hashlib; H=os.path.dirname(os.path.abspath(__file__)); O=os.environ.get('OUT',H+'/out'); os.makedirs(O,exist_ok=True)
flash=open(H+'/../../backup/dump1.bin','rb').read(); assert hashlib.sha256(flash).hexdigest().startswith('ffa1311025e2')
now=open(H+'/../../build/nissan-firmware.bin','rb').read(); assert now[:0x1a0000]==flash[:0x1a0000],'start-up area differs'
def asm(n,base):
    r=['riscv64-unknown-elf-gcc','-march=rv64imac_zicsr','-mabi=lp64','-nostdlib',f'-Wl,-Ttext={base:#x},--build-id=none',f'{H}/{n}.S','-o',f'{O}/{n}.elf']; subprocess.run(r,check=True); subprocess.run(['riscv64-unknown-elf-objcopy','-O','binary',f'{O}/{n}.elf',f'{O}/{n}.bin'],check=True); return open(f'{O}/{n}.bin','rb').read()
jal=lambda a,b:(lambda x:(x>>20&1)<<31|(x>>1&1023)<<21|(x>>11&1)<<20|(x>>12&255)<<12|0x6f)(b-a)
# 1. start-up block: our hand-back replaces its unused gzip code, and the final jump goes there
bt=bytearray(flash[:0xc000]); hb=asm('handback',0x21276+2); assert len(hb)<0x300; bt[0x1278:0x1278+len(hb)]=hb
assert bt[0x8e02:0x8e06]==bytes.fromhex('e26799cb'); bt[0x8e02:0x8e06]=struct.pack('<I',jal(0x28e02,0x21278)); open(O+'/start.bin','wb').write(bt)
# 2. operating system: what must be in memory afterwards, and the two changes
o=lzma.LZMADecompressor(lzma.FORMAT_ALONE).decompress(flash[0x10400:0x10400+0x17261e]); assert len(o)==0x337568; open(O+'/os-expected.bin','wb').write(o)
app=open(H+'/../app.bin','rb').read(); assert len(app)<0x200000
words={}
def word(a,b): words[a]=b
assert o[0x3a784:0x3a788]==bytes.fromhex('b7050044'); word(0x4003a784,struct.pack('<I',0x432005b7))          # OS memory ends at 0x43200000, above that is ours
at=0x1a2a9e; assert o[at:at+2]==bytes.fromhex('11c9'); hook=struct.pack('<2I',0x43200337,0x00030067)         # lui t1,0x43200 ; jr t1
b=o[at-2:at]+hook+o[at+8:at+10]; word(0x401a2a9c,b[:4]); word(0x401a2aa0,b[4:8]); word(0x401a2aa4,b[8:12])
open(O+'/changes.txt','w').write(''.join(f'{a:#x} {struct.unpack("<I",v)[0]:#010x} {struct.unpack_from("<I",o,a-0x40000000)[0]:#010x}\n' for a,v in sorted(words.items())))
open(O+'/app.bin','wb').write(app+b'\0'*(-len(app)%16)); asm('launch',0x43ffe000)
print(open(O+'/changes.txt').read(),{f:os.path.getsize(O+'/'+f) for f in sorted(os.listdir(O))})
