import random,xthead as X; from machine import *
random.seed(1); enc=lambda f7,b,a,f3,rd:f7<<25|b<<20|a<<15|f3<<12|rd<<7|0x0b; n=0; seen={}
f7s={1:[0,1,2,3,16,17,18,19,20,21,32,33,8,9,10,68,69,64,65,66,67,72],2:range(128),3:range(128),4:[f<<2|i for f in[*range(28),28,30,31] for i in range(4)],5:[f<<2|i for f in[0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,28,31] for i in range(4)]}
m=Machine('.'); D=HEAP+0x100000
for f3,l in f7s.items():
    for f7 in l:
        for _ in range(6):
            rd,a,b=random.sample([5,8,10,11,15,18,28,30,31],3)
            if random.random()<.25: b=random.choice([a,rd]) if f3 in(1,) else b
            if random.random()<.2 and f3!=4: rd=a
            if f3==1 and f7>=64: b=0 if f7 in(64,65,66,67,72) else b
            i=enc(f7,b,a,f3,rd); d=X.decode(i)
            if not d or (f3 in(2,3) and d[3]<d[4]): continue
            k=d[0]; regs=[0]*32
            for x in range(3,32): regs[x]=random.getrandbits(64)
            if f3 in(4,5):
                base=D+4096; regs[a]=base
                if k not in('lwd','lwud','ldd','swd','sdd') and len(d)==8: regs[b]=random.randrange(64)|(random.getrandbits(32)<<32 if d[-1]==2 else 0)
                if len({a,rd,b})<(3 if len(d)==8 or k[-1]=='d' else 2): continue
            regs[2]=STACK-0x100; blob=random.randbytes(8192); q=dict(enumerate(regs)); mem=bytearray(blob)
            def ld(ad,sz): return int.from_bytes(mem[ad-D:ad-D+sz],'little')
            def st(ad,sz,v): mem[ad-D:ad-D+sz]=v.to_bytes(sz,'little')
            X.execute(i,lambda r_:q[r_],lambda r_,v:q.__setitem__(r_,v&M) if r_ else None,ld,st)
            pc=0xe9100000+4*n; n+=1; m.wr(D,blob); m.wr(pc,struct.pack('<2I',i,0x13)); m.uc.ctl_remove_cache(pc,pc+8)
            for rep in(0,1):   # first pass traps, second runs the patched code
                m.wr(D,blob)
                for x in range(1,32): m.p(x,regs[x])
                m.uc.emu_start(pc,pc+4); assert not m.err,m.err
                bad=[(X.R[x],hex(m.g(x)),hex(q[x])) for x in range(1,32) if m.g(x)!=q[x]]; assert not bad and m.rd(D,8192)==bytes(mem),(X.text(i),rep,bad)
            seen[k]=seen.get(k,0)+1
            if n%0x3000==0: break
print('custom instruction kinds checked:',len(seen),'cases:',n)
