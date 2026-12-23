"""Runs our app in the emulator together with the maker's real link library and the real carplay.mod.
The operating system, USB and iPhone are stand-ins: phone events are fed in through the maker's own event function."""
import sys,os,struct,subprocess
H=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,H+'/../build/emu')
from machine import *; from PIL import Image
CM=0xe8800000; NAMES={1:'initialise',2:'START',3:'stop',9:'video size',10:'frame rate',14:'icon label',15:'device name',16:'shared data',17:'chip bus',18:'car name',19:'sound only',20:'option',21:'night mode',24:'screen size',25:'audio state'}
class Sim:
    def __init__(s):
        s.m=m=head_unit('/nonexistent'); u=m.uc; s.cmds=[]; s.opened=[]; s.threads=[]; s.said=[]
        b=open(H+'/../analysis/rootfs/mod/carplay.mod','rb').read(); off,_,_,size=struct.unpack_from('<4I',b,56); mg=struct.unpack_from('<I',b,84+200+16)[0]
        s.init,_,s.open,_,_,_,s.ioctl=struct.unpack_from('<7Q',b,mg+24)
        u.mem_map(CM,0x100000); u.mem_write(CM,b[off:off+size]); m.isl.append([0xe88e8000,0xe88ff000]); u.mem_write(0x43200000,open(H+'/app.bin','rb').read())
        out=subprocess.run(['riscv64-unknown-elf-nm',H+'/app.elf'],capture_output=True,text=True,check=True).stdout; s.sym={l.split()[2]:int(l.split()[0],16) for l in out.splitlines()}
        m.fn(0xe8800430,lambda m:(s.opened.append(m.cstr(m.g(A0)).decode()),7)[1])
        def say(m): va=m.alloc(64,0); m.wr(va,b''.join(struct.pack('<Q',m.g(A0+1+i)) for i in range(7))); s.said.append(m.fmt(m.g(A0),va).strip())
        m.fn(0xe887c75e,say); m.fn(0xe918157e,say); real=m.syscall
        def sysc(uc,pc):
            n=m.g(17)&0xffffffff
            if n==0x10000500: s.path=m.cstr(m.g(A0)).decode(); assert s.path.endswith('carplay.mod'),s.path; m.p(A0,1); uc.reg_write(UC_RISCV_REG_PC,pc+4); return
            if n in(0x10000502,0x10000506):
                if n==0x10000506:
                    if m.g(A0)!=s.handle(): m.log.append('ioctl to other device'); m.p(A0,0); uc.reg_write(UC_RISCV_REG_PC,pc+4); return
                    s.cmds.append(m.g(A0+1)&0xffffffff)
                m.p(1,pc+4); uc.reg_write(UC_RISCV_REG_PC,s.ioctl if n==0x10000506 else s.open); return      # jump into the real module, return after the call
            if n==0x10000100: s.threads.append(m.g(A0)&0xffffffff)
            real(uc,pc)
            if n in(0x10000122,0x10000123,0x10000125,0x1000014b): m.p(A0,0)
        m.syscall=sysc; s.fb=m.alloc(1024*600*4,0); s.mem=m.alloc(4*1024*600*4,0); m.call(s.init,timeout=20)
    def handle(s): return s.m.u64(0xe932a6d0) or None
    def run(s,f,*a): return s.m.call(s.sym[f],*a,timeout=30)
    def flt(s,f,v): s.m.uc.reg_write(UC_RISCV_REG_F0+10,0xffffffff00000000|struct.unpack('<I',struct.pack('<f',v))[0]); return s.run(f)
    def frame(s,dt=1/30): return s.flt('app_frame',dt)&0xffffffff
    def start(s): s.run('app_init',s.fb,s.mem); s.run('app_clock',10,24,s.text('Wednesday 23 December'))
    def frames(s,n,dt=1/30): return [s.frame(dt) for _ in range(n)]
    def text(s,t): a=s.m.alloc(64,0); s.m.wr(a,t.encode()+b'\0'); return a
    def tap(s,x,y): s.run('app_touch',x,y,1); s.frames(3); s.run('app_touch',x,y,0); s.frames(12)
    def phone(s,code): a=s.m.alloc(64,0); s.m.wr(a,struct.pack('<2i',11,code)); s.m.call(0xe921f2b6,a,timeout=20)     # what carplay.mod sends to the app
    def shot(s,p): im=Image.frombytes('RGB',(1024,600),s.m.rd(s.fb,1024*600*4),'raw','BGRX'); im.save(p) if p else 0; return im
    def page(s): return ['Home','Connect','CarPlay'][s.run('app_page')]
