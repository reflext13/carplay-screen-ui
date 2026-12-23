"""Runs the head unit's real menu code (init.axf) in Unicorn. The OS and C library underneath are stand-ins."""
import sys,os,struct,collections
sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'lib'))
from unicorn import *; from unicorn.riscv_const import *
import xthead as X
HERE=os.path.dirname(os.path.abspath(__file__)); BASE=0xe9100000; HEAP=0x40000000; HSZ=0x8000000; STACK=0x70000000; STOP=0x60000000; LIBC=0x60001000
M=(1<<64)-1; r=lambda n:UC_RISCV_REG_X0+n; A0=10
class Fault(Exception): pass
class Machine:
    def __init__(s,root):
        s.root=root; s.uc=u=Uc(UC_ARCH_RISCV,UC_MODE_RISCV64); code=open(HERE+'/app.bin','rb').read()
        u.mem_map(0xe9000000,0x500000); u.mem_write(BASE,code); u.mem_map(HEAP,HSZ); u.mem_map(STACK-0x200000,0x201000); u.mem_map(STOP,0x4000)
        u.mem_map(0,0x20000); u.mem_map(0xe8700000,0x1000)
        s.ptr=HEAP+0x1000; s.sizes={}; s.isl=[[0xe9090000,0xe90e0000],[0xe90e0000,0xe9100000],[0xe9340000,0xe9400000]]; s.log=[]; s.sys=collections.Counter(); s.py=collections.Counter(); s.file=None; s.tick=1000; s.hooks={}; s.low=collections.Counter(); s.free_n=0; s.err=None; s.lib=collections.Counter()
        names={0x18:'f18',0x30:'f30',0x38:'strlen',0x40:'strcpy',0x48:'strncpy',0x50:'strcat',0x58:'strncat',0x60:'strcmp',0x68:'strncmp',0x70:'strnicmp',0x78:'strchr',0x80:'strstr',0x90:'strrchr',0x98:'stricmp',0xa8:'memset',0xb0:'memcpy',0xb8:'memcmp',0xc0:'vsnprintf'}
        for i,(o,n) in enumerate(names.items()): u.mem_write(0xe8700000+o,struct.pack('<Q',LIBC+8*i)); s.hooks[LIBC+8*i]=(n,getattr(s,'c_'+n,None))
        u.mem_write(LIBC,b'\x82\x80'*0x200)   # ret
        u.reg_write(UC_RISCV_REG_MSTATUS,u.reg_read(UC_RISCV_REG_MSTATUS)|(1<<13))
        u.hook_add(UC_HOOK_INTR,s.trap); u.hook_add(UC_HOOK_CODE,s.libc,begin=LIBC,end=LIBC+0x400)
        u.hook_add(UC_HOOK_MEM_UNMAPPED,s.unmapped); u.hook_add(UC_HOOK_MEM_READ|UC_HOOK_MEM_WRITE,s.lowmem,begin=0,end=0x1ffff)
    # helpers
    def g(s,n): return s.uc.reg_read(r(n)) if n else 0
    def p(s,n,v):
        if n: s.uc.reg_write(r(n),v&M)
    def rd(s,a,n): return bytes(s.uc.mem_read(a,n))
    def wr(s,a,b): s.uc.mem_write(a,bytes(b))
    def u32(s,a): return struct.unpack('<I',s.rd(a,4))[0]
    def u64(s,a): return struct.unpack('<Q',s.rd(a,8))[0]
    def cstr(s,a):
        o=b''
        while a:
            c=s.rd(a,64); i=c.find(b'\0')
            if i>=0: return o+c[:i]
            o+=c; a+=64
        return o
    def alloc(s,n,fill=0xA5):
        n=max(n,1); a=s.ptr; s.ptr=(a+n+64+63)&~63
        if s.ptr>HEAP+HSZ: raise Fault('out of heap')
        s.sizes[a]=n; s.wr(a,bytes([fill])*n+b'\xfd'*32) ; return a     # guard bytes catch overruns
    def check(s): return [(hex(a),n) for a,n in s.sizes.items() if s.rd(a+n,32)!=b'\xfd'*32]
    def fn(s,addr,f):
        """replace an app function by python f(m)->a0"""
        def h(uc,pc,sz,_): v=f(s); s.p(A0,v or 0); uc.reg_write(UC_RISCV_REG_PC,s.g(1))
        s.uc.hook_add(UC_HOOK_CODE,h,begin=addr,end=addr)
    # C library
    def libc(s,uc,pc,sz,_):
        n,f=s.hooks.get(pc,('?',None)); s.lib[n]+=1
        if not f: s.err=f'libc {n} at ra={s.g(1):#x}'; uc.emu_stop(); return
        v=f(*[s.g(A0+i) for i in range(4)]); s.p(A0,v)
    def c_strlen(s,a,*_): return len(s.cstr(a))
    def c_strcpy(s,d,a,*_): s.wr(d,s.cstr(a)+b'\0'); return d
    def c_strncpy(s,d,a,n,_): b=s.cstr(a)[:n]; s.wr(d,b+b'\0'*(n-len(b))); return d
    def c_strcat(s,d,a,*_): s.wr(d+len(s.cstr(d)),s.cstr(a)+b'\0'); return d
    def c_strncat(s,d,a,n,_): s.wr(d+len(s.cstr(d)),s.cstr(a)[:n]+b'\0'); return d
    @staticmethod
    def cmp(a,b): return (a>b)-(a<b)
    def c_strcmp(s,a,b,*_): return s.cmp(s.cstr(a),s.cstr(b))
    def c_strncmp(s,a,b,n,_): return s.cmp(s.cstr(a)[:n],s.cstr(b)[:n])
    def c_strnicmp(s,a,b,n,_): return s.cmp(s.cstr(a)[:n].lower(),s.cstr(b)[:n].lower())
    def c_strchr(s,a,c,*_): i=s.cstr(a).find(bytes([c&255])); return a+i if i>=0 else 0
    def c_strrchr(s,a,c,*_): i=s.cstr(a).rfind(bytes([c&255])); return a+i if i>=0 else 0
    def c_stricmp(s,a,b,*_): return s.cmp(s.cstr(a).lower(),s.cstr(b).lower())
    def c_strstr(s,a,b,*_): i=s.cstr(a).find(s.cstr(b)); return a+i if i>=0 else 0
    def c_memset(s,d,c,n,_): n&=0xffffffff; s.wr(d,bytes([c&255])*n) if n else 0; return d
    def c_memcpy(s,d,a,n,_): n&=0xffffffff; s.wr(d,s.rd(a,n)) if n else 0; return d
    def c_memcmp(s,a,b,n,_): return s.cmp(s.rd(a,n),s.rd(b,n))
    def fmt(s,f,va):
        import re; f=s.cstr(f).decode('latin1')
        def one(m):
            nonlocal va
            if m.group(0)=='%%': return '%'
            v=s.u64(va); va+=8; k=m.group(3)
            if k=='s': return ('%'+m.group(1)+'s')%s.cstr(v).decode('latin1')
            if k=='c': return chr(v&255)
            if k in 'fg': return ('%'+m.group(1)+k)%struct.unpack('<d',struct.pack('<Q',v))[0]
            v=v if 'l' in m.group(2) else v&0xffffffff
            if k in 'di' and v>>31&1 and 'l' not in m.group(2): v-=1<<32
            return ('%'+m.group(1)+{'i':'d','u':'d','p':'x'}.get(k,k))%v
        return re.sub(r'%([-+0 #]*\d*(?:\.\d+)?)(l*|h*)([sdiuxXcfgp%])',one,f)
    def c_vsnprintf(s,d,n,f,va):
        b=s.fmt(f,va).encode('latin1'); n&=0xffffffff; s.wr(d,b[:n-1]+b'\0') if n else 0; return len(b)
    # traps: custom instructions and system calls
    def trap(s,uc,no,_):
        pc=uc.reg_read(UC_RISCV_REG_PC)-4   # Unicorn reports the following instruction
        if no in(8,9,11): return s.syscall(uc,pc)
        if no==2:
            i=s.u32(pc)
            if i==0x73: return s.syscall(uc,pc)
            if X.decode(i):
                t=s.translate(pc,i)
                if t is None:
                    s.py[X.text(i).split()[0]]+=1
                    X.execute(i,s.g,s.p,lambda a,n:int.from_bytes(s.rd(a,n),'little'),lambda a,n,v:s.wr(a,v.to_bytes(n,'little')),lambda n:uc.reg_read(UC_RISCV_REG_F0+n),lambda n,v:uc.reg_write(UC_RISCV_REG_F0+n,v)); uc.reg_write(UC_RISCV_REG_PC,pc+4)
                else: uc.reg_write(UC_RISCV_REG_PC,t)
                return
            s.err=f'illegal instruction {i:#x} at {pc:#x}'
        else: s.err=f'cpu exception {no} at {pc:#x} ra={s.g(1):#x}'
        uc.emu_stop()
    def translate(s,pc,i):
        d=X.decode(i); k=d[0]; o=[]; I=lambda op,f3,rd,a,imm:o.append((imm&0xfff)<<20|a<<15|f3<<12|rd<<7|op); Rr=lambda f7,f3,rd,a,b,op=0x33:o.append(f7<<25|b<<20|a<<15|f3<<12|rd<<7|op)
        St=lambda f3,v,a,im,op=0x23:o.append((im>>5&127)<<25|v<<20|a<<15|f3<<12|(im&31)<<7|op); sl=lambda rd,a,n:I(0x13,1,rd,a,n); sr=lambda rd,a,n,ar=0:I(0x13,5,rd,a,n|(0x400 if ar else 0)); ad=lambda rd,a,im:I(0x13,0,rd,a,im)
        F={1:0,2:1,4:2,8:3}; used=[x for x in d[1:4] if isinstance(x,int)]; T=next(x for x in(31,30,29,28) if x not in used); tmp=False
        def save(): nonlocal tmp; tmp=True; St(3,T,2,-128)
        if k=='nop': pass
        elif k in('ext','extu') and d[3]>=d[4]: sl(d[1],d[2],63-d[3]); sr(d[1],d[1],63-d[3]+d[4],k=='ext')
        elif k=='addsl': save(); sl(T,d[3],d[4]); Rr(0,0,d[1],d[2],T)
        elif len(d)==8:
            _,rd,a,b,n,sz,u,m=d; save()
            if m==2: sl(T,b,32); sr(T,T,32-n)
            else: sl(T,b,n)
            Rr(0,0,T,T,a); I(3,F[sz]+(4 if u else 0),rd,T,0) if k[0]=='l' else St(F[sz],rd,T,0)
        elif k[:2] in('fl','fs'):
            _,rd,a,b,n=d; save()
            if 'ur' in k: sl(T,b,32); sr(T,T,32-n)
            else: sl(T,b,n)
            Rr(0,0,T,T,a); w=2 if k[-1]=='w' else 3; I(7,w,rd,T,0) if k[1]=='l' else St(w,rd,T,0,0x27)
        elif len(d)==7:
            _,rd,a,off,sz,u,m=d
            if k[0]=='l' and rd==a: return None
            if k[0]=='s' and rd==a: return None
            if m==1: ad(a,a,off)
            I(3,F[sz]+(4 if u else 0),rd,a,0) if k[0]=='l' else St(F[sz],rd,a,0)
            if m==3: ad(a,a,off)
        elif k in('lwd','lwud','ldd'):
            f=3 if k=='ldd' else (2 if k=='lwd' else 6); n=8 if k=='ldd' else 4; q=[(d[1],d[4]),(d[2],d[4]+n)]; q=q[::-1] if d[1]==d[3] else q
            for x,im in q: I(3,f,x,d[3],im)
        elif k in('swd','sdd'): n=8 if k=='sdd' else 4; f=F[n]; St(f,d[1],d[3],d[4]); St(f,d[2],d[3],d[4]+n)
        elif k in('mveqz','mvnez'): f=1 if k=='mveqz' else 0; o.append(8>>1<<8|0<<20|d[3]<<15|f<<12|0x63); ad(d[1],d[2],0)
        elif k in('mula','muls'): save(); Rr(1,0,T,d[2],d[3]); Rr(0 if k=='mula' else 32,0,d[1],d[1],T)
        elif k in('mulaw','mulsw'): save(); Rr(1,0,T,d[2],d[3]); Rr(0 if k=='mulaw' else 32,0,d[1],d[1],T,0x3b)
        elif k=='tst': sr(d[1],d[2],d[3]); I(0x13,7,d[1],d[1],1)
        else: return None
        if tmp and T!=d[1]: I(3,3,T,2,-128)
        fit=[z for z in s.isl if abs(z[0]-pc)<1048000 and z[0]+64<z[1]]
        if not fit: return None
        t=fit[0][0]; fit[0][0]+=4*(len(o)+1)
        def j(a,b): x=b-a; assert -1048576<=x<1048576; return (x>>20&1)<<31|(x>>1&1023)<<21|(x>>11&1)<<20|(x>>12&255)<<12|0x6f
        o.append(j(t+4*len(o),pc+4)); s.wr(t,struct.pack('<%dI'%len(o),*o)); s.wr(pc,struct.pack('<I',j(pc,t))); s.uc.ctl_remove_cache(pc,pc+4); return t
    def syscall(s,uc,pc):
        n=s.g(17); a=[s.g(A0+i) for i in range(6)]; s.sys[hex(n)]+=1; v=0
        if n==0x10000207: v=s.alloc(a[1]&0xffffffff)
        elif n==0x10000208: s.free_n+=1
        elif n==0x10000209: v=s.alloc(a[2]&0xffffffff); (s.wr(v,s.rd(a[1],min(s.sizes.get(a[1],0),a[2]))) if a[1] else 0)
        elif n in(0x10000200,0x10000201,0x1000020b,0x1000020c): v=s.alloc((a[0]*(a[1] if n!=0x10000200 else 1))&0xffffffff or 64)
        elif n==0x10000003: s.log.append('print: '+s.cstr(a[0]).decode('latin1').strip())
        else: s.log.append(f'syscall {n:#x} from {s.g(1):#x} args {[hex(x) for x in a[:3]]}'); v=1
        s.p(A0,v); uc.reg_write(UC_RISCV_REG_PC,pc+4)
    def unmapped(s,uc,t,addr,sz,v,_): s.err=f'bad memory access to {addr:#x} at pc={uc.reg_read(UC_RISCV_REG_PC):#x} ra={s.g(1):#x}'; return False
    def lowmem(s,uc,t,addr,sz,v,_): s.low[(hex(uc.reg_read(UC_RISCV_REG_PC)),hex(addr),'W' if t==UC_MEM_WRITE else 'R')]+=1
    def call(s,addr,*args,timeout=120):
        s.err=None; s.p(2,STACK-0x100); s.p(1,STOP)
        for i,a in enumerate(args): s.p(A0+i,a)
        try: s.uc.emu_start(addr,STOP,timeout=timeout*1000000)
        except UcError as e: raise Fault(s.err or f'{e} pc={s.uc.reg_read(UC_RISCV_REG_PC):#x} ra={s.g(1):#x}')
        if s.err: raise Fault(s.err)
        if s.uc.reg_read(UC_RISCV_REG_PC)!=STOP: raise Fault(f'timeout at {s.uc.reg_read(UC_RISCV_REG_PC):#x}')
        return s.g(A0)
def head_unit(root):
    m=Machine(root); cfg=m.alloc(0x4000,0); m.wr(0xe931eb40,struct.pack('<Q',cfg)); m.wr(cfg+804,struct.pack('<2i',24,5)); m.wr(cfg+788,struct.pack('<i',1)); st=m.alloc(0x4000,0); m.wr(0xe931e8a0,struct.pack('<Q',st)); m.cfg=cfg
    def rf(m):
        p=m.cstr(m.g(A0)).decode('latin1').replace('\\','/'); f=os.path.join(m.root,p); m.log.append('open '+p)
        if not os.path.exists(f): m.file=None; return 0
        b=open(f,'rb').read(); a=m.alloc(len(b)); m.wr(a,b); m.file=(a,len(b)); return 1
    m.fn(0xe91bf2ee,rf); m.fn(0xe91bf41a,lambda m:m.file[1]); m.fn(0xe91bf42c,lambda m:m.file[0]); m.fn(0xe91bf43c,lambda m:0)
    m.h={}
    def fo(m):
        p=m.cstr(m.g(A0)).decode('latin1').replace('\\','/'); f=os.path.join(m.root,p); m.log.append('fopen '+p)
        if not os.path.exists(f): return 0xffffffff
        h=0x100+len(m.h); m.h[h]=[open(f,'rb').read(),0]; return h
    def fr(m):
        h=m.h[m.g(A0)]; n=m.g(A0+2)&0xffffffff; b=h[0][h[1]:h[1]+n]; h[1]+=len(b); m.wr(m.g(A0+1),b); m.wr(m.g(A0+3),struct.pack('<I',len(b))) if m.g(A0+3) else 0; return 1
    def sk(m): h=m.h[m.g(A0)]; o=m.g(A0+1)&0xffffffff; w=m.g(A0+3); h[1]=o if w==0 else (h[1]+o if w==1 else len(h[0])+o); return h[1]
    m.fn(0xe91a1798,sk); m.fn(0xe91a1644,fo); m.fn(0xe91a16a6,lambda m:len(m.h[m.g(A0)][0])); m.fn(0xe91a16f4,fr); m.fn(0xe91a17ae,lambda m:1)
    def tick(m): m.tick+=1; return m.tick
    m.fn(0xe91a0d16,tick)
    def logf(m): m.log.append('LOG '+m.cstr(m.g(A0)).decode('latin1')+': '+m.cstr(m.g(A0+1)).decode('latin1').strip())
    m.fn(0xe91bfaf6,logf); m.fn(0xe91bfa54,logf); return m
