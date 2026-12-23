#!/usr/bin/env python3
"""Rehearses install.py against a simulated display. Usage: rehearse.py ORIGINAL_BACKUP   (no real display is touched)"""
import sys,os,subprocess,tempfile,shutil,json,concurrent.futures as cf
H=os.path.dirname(os.path.abspath(__file__)); ME=os.path.abspath(__file__)
def tool(a):      # stands in for xfel; state lives in $SIM
    S=os.environ['SIM']; F=os.environ.get('FAULT',''); mem=S+'/flash'; log=open(S+'/log','a'); print(*a,file=log); n=lambda s:int(s,0)
    def count(k): p=S+'/'+k; c=int(open(p).read())+1 if os.path.exists(p) else 1; open(p,'w').write(str(c)); return c
    if F=='absent': print('ERROR: No FEL device found'); return
    if a[0]=='version': print('AWUSBFEX ID=0x00185900(%s)'%('V853' if F=='chip' else 'D1/F133'))
    elif a==['spinor']: print("Can't detect" if F=='pins' else "Found spi nor flash 'X' with 16777216 bytes")
    elif a[0]=='sid': print(os.environ.get('SID','aaaa1111'))
    elif a[:2]==['spinor','read']:
        c=count('reads')
        if F=='noread' or F=='dies' and os.path.exists(S+'/dead'): print("Can't read"); return
        with open(mem,'rb') as f: f.seek(n(a[2])); b=bytearray(f.read(n(a[3])))
        if F=='unstable' and c==2: b[0x700000]^=1
        open(a[4],'wb').write(b)
    elif a[:2]==['spinor','write']:
        c=count('writes'); b=bytearray(open(a[3],'rb').read())
        if F=='once' and c==2: b[100]^=1
        if F=='always' and c>=3: b[100]^=1
        if F=='dies' and c>=4: open(S+'/dead','w'); b=b[:5000]
        with open(mem,'r+b') as f: f.seek(n(a[2])); f.write(b)
    else: print('unexpected',a,file=log); open(S+'/odd','w')
if os.environ.get('SIMTOOL'): tool(sys.argv[1:]); sys.exit(0)
sys.path.insert(0,H); import install as I
def case(name,orig,start,args,code,want,fault='',words='',typed='',sid='aaaa1111',keep=None):
    W=keep or tempfile.mkdtemp(); keep or (open(W+'/flash','wb').write(start),open(W+'/log','w').close()); x=W+'/xfel-sim'; os.path.exists(x) or (open(x,'w').write(f'#!/bin/sh\nSIMTOOL=1 exec "{sys.executable}" "{ME}" "$@"\n'),os.chmod(x,0o755))
    before=open(W+'/flash','rb').read(); w0=open(W+'/log').read().count('spinor write') if os.path.exists(W+'/log') else 0
    r=subprocess.run([sys.executable,H+'/install.py',*[a.replace('@',W) for a in args],'--backups',W+'/b'],env={**os.environ,'XFEL':x,'SIM':W,'FAULT':fault,'SID':sid,'PAUSE':'0'},input=typed,capture_output=True,text=True,timeout=100)
    end=open(W+'/flash','rb').read(); L=open(W+'/log').read(); wrote=L.count('spinor write')-w0; bad=[]
    if r.returncode!=code: bad.append(f'exit {r.returncode}')
    if want=='same' and (end!=before or wrote): bad.append('display was written')
    if isinstance(want,bytes) and end!=want: bad.append('wrong contents')
    if words not in r.stdout: bad.append('message missing: '+words)
    if end[:I.SYS]!=before[:I.SYS]: bad.append('start-up area changed')
    if os.path.exists(W+'/odd') or r.stderr: bad.append('unexpected: '+r.stderr[-300:])
    return name,bad,r.stdout,W
def main():
    o=open(sys.argv[1],'rb').read(); v=I.build(o); f=I.build(o,'Focus'); T=[]
    other=bytearray(o); other[0x900000]^=1; cfg=bytearray(o); 
    for c in I.COPIES: p=I.pick(I.folder(o,c),'CONFIG  INI'); s=I.pick(I.folder(o,c),'CONFIG~','BIN'); t=I.get(o,p).replace(b'uiID=5',b'uiID=3'); I.put(cfg,p,t); I.put(cfg,s,(sum(t)&0xffffffff).to_bytes(4,'little'))
    sumbad=bytearray(o); s=I.pick(I.folder(o,I.COPIES[1]),'CONFIG~','BIN'); I.put(sumbad,s,b'\1\2\3\4'); alone=[]
    y=['install','--yes']
    simple=[('check on a supported display',o,['check'],0,'same','','is supported'),('install',o,y,0,v,'','Finished and checked'),('install with another car name',o,y+['--car-name','Focus'],0,f),('install after typing INSTALL',o,['install'],0,v,'','Finished','INSTALL\n'),
      ('stops when not confirmed',o,['install'],1,'same','','you chose to stop','no\n'),('dry run writes nothing',o,y+['--dry-run'],0,'same','','Dry run'),('no display',o,y,1,'same','absent','no display found'),('wrong chip',o,y,1,'same','chip','different chip'),('pins not held',o,y,1,'same','pins','pins'),
      ('storage cannot be read',o,y,1,'same','noread','could not read'),('unstable reads',o,y,1,'same','unstable','two reads'),('different software',bytes(other),y,1,'same','','different software'),('different screen setup',bytes(cfg),y,1,'same','','different screen setup'),('settings checksum wrong',bytes(sumbad),y,1,'same','','checksum'),
      ('already installed',v,y,1,'same','','already has the redesign'),('bad car name',o,y+['--car-name','A=B'],1,'same','absent','car-name'),('one bad write is repaired',o,y,0,v,'once','trying again'),('restore without a backup file',v,['restore','--yes'],1,'same','absent','give the backup')]
    def seq(kind):      # several runs on one simulated display
        out=[]; a=case(kind+': install',o,o,y,*{'round trip':(0,v),'failed write':(1,None,'always','KEEP THE DISPLAY POWERED'),'connection lost':(1,None,'dies','KEEP THE DISPLAY POWERED'),'other display':(0,v),'damaged backup':(0,v)}[kind]); W=a[3]; out.append(a); b=[W+'/b/'+x for x in os.listdir(W+'/b') if x.endswith('.bin')]
        if len(b)!=1 or open(b[0],'rb').read()!=o or os.stat(b[0]).st_mode&0o77: a[1].append('backup wrong')
        b=b[0]
        if os.path.exists(W+'/dead'): os.remove(W+'/dead')
        if kind=='other display': out.append(case(kind+': backup refused',o,None,['restore',b,'--yes'],1,'same','','another display',sid='bbbb2222',keep=W))
        elif kind=='damaged backup':
            z=bytearray(o); z[0xfa0000]^=1; open(b,'wb').write(z); out.append(case(kind+': refused',o,None,['restore',b,'--yes'],1,'same','','damaged',keep=W))
        else: out.append(case(kind+': restore brings back the original',o,None,['restore',b,'--yes'],0,o,'','Finished and checked',keep=W))
        return out
    with cf.ThreadPoolExecutor(min(4,os.cpu_count() or 2)) as P:
        J=[P.submit(lambda c:[case(c[0],o,*c[1:])],c) for c in simple]+[P.submit(seq,k) for k in('round trip','failed write','connection lost','other display','damaged backup')]; R=[r for j in J for r in j.result()]
    # nothing but the intended settings files may change in the settings area
    allowed=set()
    for c in I.COPIES:
        for k,(z,ch,n) in I.folder(o,c).items():
            if k.startswith(('CONFIG','STALOGO')):
                for x in ch: allowed.update(range(x,x+n))
    R.append(('only settings and logo change in the private area',[] if all(o[i]==v[i] or i in allowed for i in range(I.SET,I.SIZE)) else ['other data changed'],'',None)); fail=0
    for n,b,out,W in R: print('FAIL' if b else 'PASS',n,b or ''); fail+=bool(b); b and print(out[-600:])
    for W in {r[3] for r in R if r[3]}: shutil.rmtree(W,ignore_errors=True)
    print('ALL PASS' if not fail else f'{fail} FAILED',len(R),'checks'); return bool(fail)
if __name__=='__main__': sys.exit(main())
