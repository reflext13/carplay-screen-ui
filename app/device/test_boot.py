"""Runs the changed start-up block's last steps, the launcher and the changed OS code in the emulator."""
import sys,os,struct,re; H=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,H+'/../../build/emu'); sys.path.insert(0,H+'/../../build/emu/lib')
from unicorn import *; from unicorn.riscv_const import *; import xthead as X
O=H+'/out/'; rd=lambda f:open(O+f,'rb').read(); ok=True; R=lambda n:UC_RISCV_REG_X0+n
def check(n,c,x=''):
    global ok; ok&=bool(c); print('PASS' if c else 'FAIL',n,x)
def cpu():
    u=Uc(UC_ARCH_RISCV,UC_MODE_RISCV64); u.mem_map(0,0x10000); u.mem_map(0x20000,0x28000); u.mem_map(0x02000000,0x10000); u.mem_map(0x40000000,0x4000000); u.mem_map(0xe9000000,0x400000); u.csr={0x7c0:0xc0638000,0x7c1:0x11fb,0x7c2:0x70013,0x7c5:0x16e30c}; u.ops=[]; u.bad=None
    def trap(u,no,_):
        pc=u.reg_read(UC_RISCV_REG_PC)-4; i=struct.unpack('<I',u.mem_read(pc,4))[0]; op=i&0x7f; rdn,f3,rs=i>>7&31,i>>12&7,i>>15&31; g=lambda n:u.reg_read(R(n)) if n else 0
        if no==2 and op==0x73 and i>>20 in u.csr:
            c=i>>20; o=u.csr[c]; v=g(rs) if f3<4 else rs; u.csr[c]={1:v,2:o|v,3:o&~v}[f3&3] if (f3&3)==1 or rs else o
            if rdn: u.reg_write(R(rdn),o)
        elif no==2 and op==0xb and f3==0: u.ops.append(hex(i))
        elif no==2 and X.decode(i): X.execute(i,g,lambda n,v:u.reg_write(R(n),v&(1<<64)-1) if n else None,lambda a,n:int.from_bytes(u.mem_read(a,n),'little'),lambda a,n,v:u.mem_write(a,v.to_bytes(n,'little')),None,None)
        else: u.bad=(no,hex(pc),hex(i)); u.emu_stop(); return
        u.reg_write(UC_RISCV_REG_PC,pc+4)
    u.hook_add(UC_HOOK_INTR,trap); return u
u32=lambda u,a:struct.unpack('<I',u.mem_read(a,4))[0]; w32=lambda u,a,v:u.mem_write(a,struct.pack('<I',v))
# 0. nothing in the start-up block except its gzip paths uses the code we replaced
hb=len(rd('handback.bin')); gz=set(); bt=rd('start.bin'); orig=open(H+'/../../backup/dump1.bin','rb').read(0xc000)
calls=[]
for i in range(0,0xa000,2):
    w=struct.unpack_from('<I',orig,i)[0]
    if w&0xfff in(0xef,0x6f): x=(w>>31&1)<<20|(w>>12&255)<<12|(w>>20&1)<<11|(w>>21&1023)<<1; calls.append((0x20000+i,0x20000+i+(x^(1<<20))-(1<<20)))
import bisect; starts=sorted({t for _,t in calls}); within=lambda a:starts[bisect.bisect_right(starts,a)-1]
area=range(0x21276,0x21278+hb); seen=set(); todo=[t for t in starts if t in area]; roots=set()      # follow every caller up the chain
while todo:
    t=todo.pop()
    for a,x in calls:
        if x==t and a not in area:
            if a in(0x2865e,0x289d4,0x28b1e): roots.add(hex(a))
            elif within(a) not in seen: seen.add(within(a)); todo.append(within(a))
bad=[hex(a) for f in seen for a,x in calls if x==f and within(a) not in seen and a not in area and a not in(0x2865e,0x289d4,0x28b1e)]
check('replaced code is only reached for gzip images',roots=={'0x2865e','0x289d4','0x28b1e'} and not bad,(sorted(roots),'through',[hex(x) for x in seen],bad)); d=[i for i in range(0xc000) if bt[i]!=orig[i]]; check('start-up block changed only there and at the final jump',all(0x1278<=i<0x1278+hb or 0x8e02<=i<0x8e06 for i in d))
# 1. final steps of the start-up block
u=cpu(); u.mem_write(0x20000,bt); sp=0x47f00; u.reg_write(R(2),sp); u.mem_write(sp,struct.pack('<5Q',0,0,0,0x40000000,0)); regs={0x02001510:0x03000102,0x02001520:0x03000201,0x02001d00:0x05000301,0x02001a8c:0x00010001}
for a,v in regs.items(): w32(u,a,v)
usb=[]; u.hook_add(UC_HOOK_MEM_WRITE,lambda u,t,a,s,v,_:usb.append(v&0x10001),begin=0x02001a8c,end=0x02001a8f)
u.emu_start(0x28de4,0x20,timeout=60000000); check('start-up block ends in flash mode instead of launching',u.reg_read(UC_RISCV_REG_PC)==0x20 and not u.bad,(hex(u.reg_read(UC_RISCV_REG_PC)),u.bad))
note=bytes(u.mem_read(0x43fff000,48)); check('clock settings noted',struct.unpack_from('<4I',note)==(0x4e4f5445,regs[0x02001510],regs[0x02001520],regs[0x02001d00])); check('clocks at power-on speed, cache emptied then off, USB reconnected',u32(u,0x02001d00)==0x301 and u32(u,0x02001510)&0x03000303==0 and u.csr[0x7c1]==0 and u.ops[:2]==['0x30000b','0x180000b'] and usb==[0,0x10000,0x10001],usb)
# 2. launcher
o=bytearray(rd('os-expected.bin'))
for l in open(O+'changes.txt'): a,new,old=[int(x,16) for x in l.split()]; assert struct.unpack_from('<I',o,a-0x40000000)[0]==old; struct.pack_into('<I',o,a-0x40000000,new)
u.mem_write(0x40000000,bytes(o)); u.mem_write(0x43200000,rd('app.bin')); u.mem_write(0x43ffe000,rd('launch.bin')); u.emu_start(0x43ffe000,0x40000000,timeout=20000000)
check('launcher restores clocks and cache, starts the OS',u.reg_read(UC_RISCV_REG_PC)==0x40000000 and not u.bad and all(u32(u,a)==regs[a] for a in list(regs)[:3]) and u.csr[0x7c1]==0x11fb,u.bad); check('OS receives its own address',[u.reg_read(R(i)) for i in(10,11,12)]==[0x40000000,0,0])
v=cpu(); v.mem_write(0x43ffe000,rd('launch.bin')); v.reg_write(R(1),0x100); v.emu_start(0x43ffe000,0x100,timeout=9000000); check('launcher without notes does nothing',v.reg_read(UC_RISCV_REG_PC)==0x100 and u32(v,0x02001d00)==0)
# 3. OS memory limit
u.reg_write(R(2),0x43180000); u.emu_start(0x4003a77c,0x40041814,timeout=5000000); check('OS keeps clear of our memory',(u.reg_read(R(10)),u.reg_read(R(11)))==(0x4038df08,0x43200000),(hex(u.reg_read(R(10))),hex(u.reg_read(R(11)))))
# 4. the OS's real "open program" code reaches our hook, which attaches to the real menu program
seg=open(H+'/../../analysis/rootfs/apps/init.axf','rb').read(); u.mem_write(0xe9100000,seg[0x16c:0x16c+0x20dcd8]); u.mem_write(0x40376d90+8*9,struct.pack('<Q',0x43100000)); u.mem_write(0x43100060,struct.pack('<Q',0xe9180b58))
before=bytes(u.mem_read(0xe91a0d4c,8)); 
for n,v in((10,9),(11,1),(1,0x100),(2,0x43180000)): u.reg_write(R(n),v)
u.emu_start(0x401a2a9e,0xe9180b58,timeout=9000000); check('real OS code opens the menu program through our hook',u.reg_read(UC_RISCV_REG_PC)==0xe9180b58 and (u.reg_read(R(10)),u.reg_read(R(11)),u.reg_read(R(1)),u.reg_read(R(2)))==(9,1,0x100,0x43180000) and not u.bad,u.bad); check('menu program hooked',bytes(u.mem_read(0xe91a0d4c,8))!=before)
print('ALL PASS' if ok else 'FAILED'); sys.exit(not ok)
