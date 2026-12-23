"""Starts the app the way the display would, in the emulator: the OS opens the maker's program, our hook attaches,
the maker draws its first screen, our thread starts and takes over. Usage: python3 device/test.py [picture folder]"""
import sys,os,struct; H=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,H+'/..')
from sim import *
out=sys.argv[1] if len(sys.argv)>1 else '/tmp'; ok=True
def check(n,c,x=''):
    global ok; ok&=bool(c); print('PASS' if c else 'FAIL',n,x)
class Stop(Exception): pass
s=Sim(); m=s.m; u=m.uc; S=s.sym; w8=lambda a:s.m.rd(a,8)
orig=w8(0xe91a0d4c)+w8(0xe918b08a)
# OS side: program table and the open hook
tab=m.alloc(256,0); u.mem_write(0x40376d90+8*5,struct.pack('<Q',tab)); opened=[]
def table(p): m.wr(tab+96,struct.pack('<Q',p))
OPEN=0xe9180b58; m.fn(OPEN,lambda m:(opened.append((m.g(A0),m.g(A0+1))),77)[1])
OTHER=0xe9180b3e; table(OTHER); m.call(S['_start'],5,0); check('opening another program changes nothing',w8(0xe91a0d4c)+w8(0xe918b08a)==orig)
check('program number 0 is refused',m.call(S['_start'],0,0)==0)
table(OPEN); r=m.call(S['_start'],5,3); check('maker program opened with the same arguments',opened==[(5,3)] and r==77,opened)
check('both hooks in place',w8(0xe91a0d4c)!=orig[:8] and w8(0xe918b08a)!=orig[8:]); u.ctl_remove_cache(0xe918b000,0xe91a2000)
# display side
def screen(bits,double):
    st=1024*bits//8; a,b=m.alloc(st*600,0),m.alloc(st*600,0); m.wr(0xe931e3a8,struct.pack('<2Q',a,b)); m.wr(0xe931e3c8,struct.pack('<Q',a)); m.wr(0xe931e174,struct.pack('<2I',st,st*600)); m.wr(0xe931e3d0,struct.pack('<I',bits)); m.wr(m.cfg+1436,struct.pack('<i',double)); return a,b,st
a,b,st=screen(24,1); m.wr(0xe931e3a0,struct.pack('<Q',0x9999)); shown=[]; layers=[]; video=[]; clock=[2026,12,0,23,10,24,0,0]; t=[1000]; script=[]; naps=[0]
s2=m.syscall
def sysc(uc,pc):                                    # display driver calls carry the handle 0x9999
    if m.g(17)&0xffffffff==0x10000506 and m.g(A0)==0x9999:
        c=m.g(A0+1)&0xffffffff
        if c==13: p=m.u64(m.u64(m.g(A0+3)+8)+40); shown.append(p)
        elif c==76: layers.append(m.u64(m.g(A0+3)+8))
        m.p(A0,0); uc.reg_write(UC_RISCV_REG_PC,pc+4); return
    s2(uc,pc)
m.syscall=sysc
m.fn(0xe91a0d16,lambda m:t[0]); m.fn(0xe91a145c,lambda m:m.wr(m.g(A0),struct.pack('<8H',*clock))); m.fn(0xe918f97e,lambda m:video.append((m.g(A0),m.g(A0+1)&1)))
def nap(m):
    t[0]+=10*(m.g(A0)&0xffffffff); naps[0]+=1
    if script and t[0]>=script[0][0]: script.pop(0)[1]()
    if t[0]>=stop[0]: u.emu_stop()
m.fn(0xe9181010,nap); stop=[0]
def run(ms):                                        # let our thread run for ms, keeping its registers between runs
    stop[0]=t[0]+ms
    if not hasattr(run,'pc'): m.p(2,0x70000000-0x80000); m.p(1,STOP); m.p(A0,0); pc=S['app_thread']
    else:
        pc=run.pc
        for i in range(1,32): m.p(i,run.x[i-1])
        for i in range(32): u.reg_write(UC_RISCV_REG_F0+i,run.f[i])
    m.err=None; u.emu_start(pc,STOP,timeout=60000000); assert not m.err,m.err
    pc=u.reg_read(UC_RISCV_REG_PC); assert t[0]>=stop[0],hex(pc)
    run.pc=pc; run.x=[m.g(i) for i in range(1,32)]; run.f=[u.reg_read(UC_RISCV_REG_F0+i) for i in range(32)]
def pic(p,bits=24): 
    raw=m.rd(p,st*600); return Image.frombytes('RGB',(1024,600),raw,'raw','BGR' if bits==24 else 'BGRX')
def outer(f,*a): return m.call(f,*a)
W3=1024*3; MK=m.alloc(W3*600,0x40)                  # the maker's own finished picture: plain grey
def maker_draws(): shown.clear(); outer(0xe91a0d4c,MK,0,0,1024,600,W3,0); return len(shown)
def touch(kind,x,y): xs=m.alloc(20,0); ys=m.alloc(20,0); swap=m.call(0xe91b4398); m.wr(xs,struct.pack('<i',x if swap else y)); m.wr(ys,struct.pack('<i',y if swap else x)); outer(0xe918b08a,kind,xs,ys)
n0=len(s.threads); check('maker start-up picture is shown untouched',maker_draws()==1 and pic(shown[0]).getpixel((500,300))==(64,64,64)); check('our thread was started once',len(s.threads)==n0+1 and s.threads[-1]==S['app_thread'])
run(1000); check('we wait while the maker starts',maker_draws()==1)
run(1500); home=pic(shown[-1]); home.save(out+'/device-home.png'); check('our Home is on the screen',len({home.getpixel((x,300)) for x in range(0,1024,7)})>40)
s32=Image.frombytes('RGB',(1024,600),m.rd(0x43400000,1024*600*4),'raw','BGRX'); check('screen matches our picture exactly',s32.tobytes()==home.tobytes())
check('maker drawing is now held back',maker_draws()==0); n=len(shown); run(500); check('nothing redrawn while idle',len(shown)==n)
from PIL import ImageChops
clock[5]=25; run(1500); d=ImageChops.difference(home,pic(shown[-1])).getbbox(); check('real clock ticks over',d and d[0]>=430 and d[3]<=210,d)
touch(1,200,300); run(300); check('press lights the CarPlay card',ImageChops.difference(home,pic(shown[-1])).getbbox()[0]<100); touch(0,0,0); run(700); check('release opens CarPlay page',m.call(S['app_page'])==1); pic(shown[-1]).save(out+'/device-wait.png')
s.phone(3); run(1200); check('phone attached: START sent',s.cmds.count(2)==1); s.phone(6); run(1200); check('video: menu layer out of the way',m.call(S['app_page'])==2 and video[-1]==(1,1) and len(layers)==1,(video,layers))
c=len(s.cmds); touch(1,400,200); run(60); touch(0,0,0); run(60); check('touches go to the iPhone',s.cmds[c:].count(8)==2,s.cmds[c:])
m.wr(0xe931d8b8,struct.pack('<Q',0x1234)); check('camera opens: maker draws at once',maker_draws()==1); run(300); check('our app steps aside',m.u32(S['ours'])==0); n=len(shown); run(500); check('and stays out',len(shown)==n)
m.wr(0xe931d8b8,struct.pack('<Q',0)); run(300); check('camera closes: we are back',m.u32(S['ours'])==1 and maker_draws()==0)
s.phone(8); run(1500); check('phone unplugged: Home and menu layer return',m.call(S['app_page'])==0 and video[-1]==(1,0)); full=pic(shown[-1]); check('Home drawn correctly',ImageChops.difference(home.crop((0,72,416,512)),full.crop((0,72,416,512))).getbbox() is None)
check('no memory overruns',not m.check(),m.check()[:3]); print('ALL PASS' if ok else 'FAILED'); sys.exit(not ok)
