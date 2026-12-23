"""T-Head C906 custom-0 instructions: decode + execute for Unicorn."""
R='zero ra sp gp tp t0 t1 t2 s0 s1 a0 a1 a2 a3 a4 a5 a6 a7 s2 s3 s4 s5 s6 s7 s8 s9 s10 s11 t3 t4 t5 t6'.split()
M=(1<<64)-1
sx=lambda v,b:((v&((1<<b)-1))^(1<<(b-1)))-(1<<(b-1))
SZ={0:('b',1),1:('h',2),2:('w',4),3:('d',8)}
def decode(i):
    if i&0x7f!=0x0b: return None
    rd,f3,a,b,f7=i>>7&31,i>>12&7,i>>15&31,i>>20&31,i>>25; f5,i2=f7>>2,f7&3
    if f3==0: return ('nop',)
    if f3==1:
        if f5==0: return ('addsl',rd,a,b,i2)
        k={0x10:'mula',0x11:'muls',0x12:'mulaw',0x13:'mulsw',0x14:'mulah',0x15:'mulsh',0x20:'mveqz',0x21:'mvnez'}.get(f7)
        if k: return (k,rd,a,b)
        if f7>>1==4: return ('srri',rd,a,i>>20&63)
        if f7==10: return ('srriw',rd,a,b)
        if f7>>1==0x22: return ('tst',rd,a,i>>20&63)
        k={0x40:'tstnbz',0x41:'rev',0x42:'ff0',0x43:'ff1',0x48:'revw'}.get(f7)
        return (k,rd,a) if k else None
    if f3 in(2,3): return ('ext' if f3==2 else 'extu',rd,a,i>>26,i>>20&63)
    if f3 in(4,5):
        p='l' if f3==4 else 's'
        if f5 in(28,30,31): return (p+{28:'wd',30:'wud',31:'dd'}[f5],rd,b,a,i2<<(4 if f5==31 else 3))
        u=f5>>4; n,sz=SZ[f5>>2&3]; m=f5&3
        if m in(0,2): return (p+('ur' if m else 'r')+n+('u' if u else ''),rd,a,b,i2,sz,u,m)
        return (p+n+('u' if u else '')+('ib' if m==1 else 'ia'),rd,a,sx(b,5)<<i2,sz,u,m)
    if f3 in(6,7) and f5 in(8,10,12,14): return (('fl' if f3==6 else 'fs')+('ur' if f5&2 else 'r')+('w' if f5<12 else 'd'),rd,a,b,i2)
def text(i):
    d=decode(i)
    if not d: return None
    k=d[0]
    if k=='nop': return 'th.cache/sync'
    if k in('ext','extu'): return f'th.{k} {R[d[1]]},{R[d[2]]},{d[3]},{d[4]}'
    if k[:2] in('fl','fs'): return f'th.{k} f{d[1]},{R[d[2]]},{R[d[3]]}<<{d[4]}'
    if k in('lwd','lwud','ldd','swd','sdd'): return f'th.{k} {R[d[1]]},{R[d[2]]},{d[4]}({R[d[3]]})'
    if len(d)==8: return f'th.{k} {R[d[1]]},{R[d[2]]},{R[d[3]]}<<{d[4]}'
    if len(d)==7: return f'th.{k} {R[d[1]]},({R[d[2]]}),{d[3]}'
    if k=='addsl': return f'th.addsl {R[d[1]]},{R[d[2]]},{R[d[3]]}<<{d[4]}'
    if len(d)==4: return f'th.{k} {R[d[1]]},{R[d[2]]},'+(str(d[3]) if k in('srri','srriw','tst') else R[d[3]])
    return f'th.{k} {R[d[1]]},{R[d[2]]}'
def execute(i,rr,wr,ld,st,rf=None,wf=None):
    """rr/wr: integer regs, ld(addr,n)->int, st(addr,n,val)"""
    d=decode(i); assert d,hex(i); k=d[0]
    if k=='nop': return
    if k[:2] in('fl','fs'):
        n=4 if k[-1]=='w' else 8; o=rr(d[3]); o=o&0xffffffff if 'ur' in k else o; ad=(rr(d[2])+(o<<d[4]))&M
        if k[1]=='l': wf(d[1],ld(ad,n)|(0xffffffff<<32 if n==4 else 0))
        else: st(ad,n,rf(d[1])&((1<<8*n)-1))
        return
    if k in('lwd','lwud','ldd'):
        n=8 if k=='ldd' else 4; ad=(rr(d[3])+d[4])&M; x,y=ld(ad,n),ld(ad+n,n)
        if k=='lwd': x,y=sx(x,32)&M,sx(y,32)&M
        wr(d[1],x); wr(d[2],y); return
    if k in('swd','sdd'):
        n=8 if k=='sdd' else 4; ad=(rr(d[3])+d[4])&M; q=(1<<8*n)-1; st(ad,n,rr(d[1])&q); st(ad+n,n,rr(d[2])&q); return
    if len(d)==8:
        _,rd,a,b,s,n,u,m=d; o=rr(b); o=o&0xffffffff if m==2 else o; ad=(rr(a)+(o<<s))&M
        if k[0]=='l': v=ld(ad,n); wr(rd,v if u else sx(v,8*n)&M)
        else: st(ad,n,rr(rd)&((1<<8*n)-1))
        return
    if len(d)==7:
        _,rd,a,off,n,u,m=d; base=rr(a); ad=(base+off)&M if m==1 else base
        if k[0]=='l': v=ld(ad,n); wr(a,(base+off)&M); wr(rd,v if u else sx(v,8*n)&M)
        else: st(ad,n,rr(rd)&((1<<8*n)-1)); wr(a,(base+off)&M)
        return
    rd=d[1]; x=rr(d[2])
    if k=='ext' or k=='extu':
        h,l=d[3],d[4]; v=(x>>l)&((1<<(h-l+1))-1) if h>=l else 0; v=v if k=='extu' else sx(v,h-l+1)&M
    elif k=='addsl': v=x+(rr(d[3])<<d[4])
    elif k in('mula','muls'): v=rr(rd)+(1 if k=='mula' else -1)*x*rr(d[3])
    elif k in('mulaw','mulsw'): v=sx(rr(rd)+(1 if k=='mulaw' else -1)*x*rr(d[3]),32)
    elif k in('mulah','mulsh'): v=sx(rr(rd)+(1 if k=='mulah' else -1)*sx(x,16)*sx(rr(d[3]),16),32)
    elif k=='mveqz': v=x if rr(d[3])==0 else rr(rd)
    elif k=='mvnez': v=x if rr(d[3])!=0 else rr(rd)
    elif k=='srri': s=d[3]; v=(x>>s|x<<(64-s)) if s else x
    elif k=='srriw': s=d[3]; y=x&0xffffffff; v=sx(y>>s|y<<(32-s),32)
    elif k=='tst': v=x>>d[3]&1
    elif k=='tstnbz': v=int.from_bytes(bytes(255 if not c else 0 for c in x.to_bytes(8,'little')),'little')
    elif k=='rev': v=int.from_bytes(x.to_bytes(8,'little'),'big')
    elif k=='revw': v=sx(int.from_bytes((x&0xffffffff).to_bytes(4,'little'),'big'),32)
    elif k=='ff1': v=64-x.bit_length()
    elif k=='ff0': v=64-((~x)&M).bit_length()
    wr(rd,v&M)
