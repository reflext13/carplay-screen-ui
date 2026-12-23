#!/usr/bin/env python3
"""Adds the redesigned menu to a CarPlay display, starting from that display's own contents. See installer/README.md.

  install.py check                    is this display supported? (reads only)
  install.py install [--car-name X]   back up, add the redesign, write it, check it
  install.py restore BACKUP           put the original back

Options: --yes            do not ask before writing
         --dry-run        do everything except writing
         --backups DIR    where backups are kept (default: installer/my-backup)
Nothing is written unless the display holds exactly the software this was made for. The start-up area is never written."""
import sys,os,struct,zlib,hashlib,json,subprocess,shutil,tempfile,time,argparse
HERE=os.path.dirname(os.path.abspath(__file__)); BUILD=os.path.join(HERE,'..','build')
SIZE=1<<24; SYS=0x1a0000; SET=0xf90000; COPIES=(0xf90000,0xfc8000); BLOCK=4096
STOCK='086426f350674194cbc0be91de5bd76b27f9a6053e4e6e8f168c23f1b8330269'      # everything before the settings area, as shipped
DONE='ad9a7a3dc44fa91ddb1a0a7b0722bc9546256273717015021d61d97b257831b1'       # the same area with this redesign added
MUST={'uiType':'2','uiBpp':'24','uiID':'5','screenResolution':'1'}             # 1024x600 panel with the screen set we replace
sha=lambda b:hashlib.sha256(b).hexdigest()
class Stop(Exception): pass
def need(ok,msg):
    if not ok: raise Stop(msg)

# ---------- building: pure functions, no display involved ----------
def records(d,o=None,n=None,path=''):
    """every file in the system partition: name, address of its directory entry, address, size, unpacked size"""
    if o is None: o,n=struct.unpack_from('<2I',d,SYS+8)
    p=SYS+o; end=p+n
    while p<end:
        off,size,usize=struct.unpack_from('<3I',d,p); rl,at,nl,_=struct.unpack_from('<4H',d,p+12)
        if rl==0: break
        nm=bytes(d[p+20:p+20+nl]).split(b'\0')[0].decode('latin1')
        if nm not in('.','..',''):
            if at&1: yield from records(d,off,size,path+nm+'/')
            else: yield path+nm,p,SYS+off,size,usize
        p+=rl
def new_screens():
    ui=os.path.join(BUILD,'ui'); r={}
    for t,_,fs in os.walk(ui):
        for f in fs: q=os.path.join(t,f); r['apps/'+os.path.relpath(q,ui).replace(os.sep,'/')]=open(q,'rb').read()
    need(r,'the build/ui folder is missing; download the whole project, not just this script'); return r
up=lambda x:(x+15)&~15
def add_screens(base,d):
    want=new_screens(); by={}; last=0
    for p,r,o,s,u in records(base): by.setdefault(o,[]).append((p,s,u,r)); last=max(last,o+s)
    need(not any(base[up(last):SET]),'the space after the last system file is not empty')
    free=[[up(last)+4096,SET]]; stay=[]; move=[]; seen=set()
    for o,l in by.items():
        if not any(x[0] in want for x in l): continue
        need(all(x[0] in want for x in l),'a screen shares its storage with an unrelated file'); new=want[l[0][0]]; need(all(want[x[0]]==new for x in l),'shared screens differ')
        s=l[0][1]; need(l[0][2] in(0,s),'unexpected packed screen'); seen|={x[0] for x in l}; rec=[x[3] for x in l]
        if len(new)<=s: stay.append((new,o,s,o,rec)); free.append([up(o+len(new)),(o+s)&~15])
        else: move.append((new,o,s,rec)); free.append([up(o),(o+s)&~15])
    need(seen==set(want),'some screens have no counterpart on this display'); free=sorted(f for f in free if f[1]>f[0]); out=stay
    for new,o,s,rec in sorted(move,key=lambda m:-len(m[0])):
        f=min((f for f in free if f[1]-f[0]>=len(new)),key=lambda f:f[1]-f[0],default=None); need(f,'not enough room for the new screens'); out.append((new,o,s,f[0],rec)); f[0]=up(f[0]+len(new))
    for new,o,s,at,rec in out: d[o:o+s]=bytes(s)
    for new,o,s,at,rec in out:
        d[at:at+len(new)]=new
        for r in rec: u,=struct.unpack_from('<I',d,r+8); struct.pack_into('<3I',d,r,at-SYS,len(new),len(new) if u else 0)
    first=min(o for _,_,o,_,_ in records(base)); struct.pack_into('<I',d,SYS+24,max(o+s for _,_,o,s,_ in records(d))-first)
def add_icons(base,d):
    f={p:(o,s) for p,_,o,s,_ in records(base)}
    for n in (120,180,256):
        o,s=f[f'apps/CarPlay/icon_{n}x{n}.png']; new=open(os.path.join(BUILD,'art',f'icon_{n}x{n}.png'),'rb').read(); gap=s-len(new); need(gap>=22,'icon does not fit')
        t=b'tEXt'+b'Comment\0'+b' '*(gap-20); d[o:o+s]=new[:-12]+struct.pack('>I',len(t)-4)+t+struct.pack('>I',zlib.crc32(t))+new[-12:]     # padded with a PNG comment
def move_circle(base,d,x=18,y=455):
    """the floating button in CarPlay starts at the bottom left"""
    name='ViewShowButtonDot'.encode('utf-16le'); n=0
    for p,_,o,s,_ in records(base):
        if not p.endswith('/CarPlay.data'): continue
        at=base.find(name,o,o+s)
        if at>=0 and struct.unpack_from('<4i',base,at+204)==(923,132,60,60): struct.pack_into('<2i',d,at+204,x,y); n+=1
    need(n,'the CarPlay screen layout was not found')
def folder(d,o):
    """top-level files of one settings copy: name -> (size, places, place size)"""
    bps,spc,rs,nf,cnt=struct.unpack_from('<HBHBH',d,o+11); spf,=struct.unpack_from('<H',d,o+22); need(bps==512 and spc and nf and cnt,'the settings area is not readable')
    root=o+(rs+nf*spf)*bps; data=root+cnt*32; fat=d[o+rs*bps:o+(rs+spf)*bps]; out={}
    for i in range(cnt):
        e=d[root+i*32:root+i*32+32]
        if e[0]==0: break
        if e[0]==0xe5 or e[11]&0x18: continue
        c,sz=struct.unpack_from('<HI',e,26); ch=[]
        while 2<=c<0xff0:
            at=data+(c-2)*spc*bps; need(at+spc*bps<=o+0x38000 and len(ch)<1000,'the settings area is damaged'); ch.append(at); v,=struct.unpack_from('<H',fat,c*3//2); c=v>>4 if c&1 else v&0xfff
        need(len(ch)*spc*bps>=sz,'the settings area is damaged'); out[bytes(e[:11]).decode('latin1')]=(sz,ch,spc*bps)
    return out
def pick(fs,start,end=''):
    m=[v for k,v in fs.items() if k.startswith(start) and k.endswith(end)]; need(len(m)==1,f'settings file {start.strip()} not found'); return m[0]
def get(d,f): return b''.join(d[c:c+f[2]] for c in f[1])[:f[0]]
def put(d,f,b):
    assert len(b)==f[0]
    for k,c in enumerate(f[1]): x=b[k*f[2]:(k+1)*f[2]]; d[c:c+len(x)]=x
def config(d,o): return dict(l.split('=',1) for l in get(d,pick(folder(d,o),'CONFIG  INI')).decode('latin1').replace('\r','').split('\n') if '=' in l)
def change_settings(base,d,name):
    tune={'linkFrameRate':'60','animationType':'1','bPrintLog':'0','startUpDelayTime':'100','carplayIconLabel':name,'carplayCarName':name,'btLocalName':name}; logo=open(os.path.join(BUILD,'art','stalogo.jpg'),'rb').read()
    for o in COPIES:
        fs=folder(base,o); c=pick(fs,'CONFIG  INI'); s=pick(fs,'CONFIG~','BIN'); l=pick(fs,'STALOGO'); old=get(base,c)
        need(struct.unpack('<I',get(base,s))[0]==sum(old)&0xffffffff,'the settings file does not match its checksum'); lines=old.split(b'\r\n'); hit=set()
        for i,x in enumerate(lines):
            k=x.split(b'=')[0].decode('latin1')
            if k in tune: lines[i]=(k+'='+tune[k]).encode(); hit.add(k)
        need(hit==set(tune),'the settings file lacks: '+', '.join(sorted(set(tune)-hit))); new=b'\r\n'.join(lines)
        while len(new)>c[0]: j=new.rfind(b'\r\n\r\n'); need(j>=0,'no room in the settings file; try a shorter --car-name'); new=new[:j]+new[j+2:]
        new+=b'\n'*(c[0]-len(new)); need(len(logo)<=l[0],'the start-up logo does not fit'); put(d,c,new); put(d,s,struct.pack('<I',sum(new)&0xffffffff)); put(d,l,logo+b'\0'*(l[0]-len(logo)))
def supported(d):
    need(len(d)==SIZE,'this is not a full 16 MB copy'); h=sha(d[:SET])
    need(h!=DONE,'this display already has the redesign. To change it, restore your backup first')
    need(h==STOCK,'this display has different software from the one this was made for')
    for o in COPIES:
        c=config(d,o)
        for k,v in MUST.items(): need(c.get(k)==v,f'this display has a different screen setup ({k} is {c.get(k)}, expected {v})')
def build(base,name='Nissan'):
    supported(base); d=bytearray(base); add_icons(base,d); move_circle(base,d); add_screens(base,d); change_settings(base,d,name)
    need(d[:SYS]==base[:SYS],'the start-up area would change'); need(sha(d[:SET])==DONE,'the result is not the tested redesign; download the project again'); return bytes(d)
def changes(a,b,gap=16*BLOCK):
    """[start,end] of every part that differs, in whole blocks"""
    out=[]
    for i in range(0,SIZE,BLOCK):
        if a[i:i+BLOCK]!=b[i:i+BLOCK]:
            if out and i-out[-1][1]<=gap: out[-1][1]=i+BLOCK
            else: out.append([i,i+BLOCK])
    return out

# ---------- the display ----------
class Display:
    def __init__(s):
        s.x=os.environ.get('XFEL') or shutil.which('xfel') or os.path.expanduser('~/xfel/xfel/xfel'); need(os.path.exists(s.x),'the xfel tool is missing; see installer/README.md'); s.t=tempfile.mkdtemp()
        need('D1/F133' in s.run('version'),'no display found in flash mode, or it has a different chip. See "Flash mode" in installer/README.md')
        need('16777216 bytes' in s.run('spinor'),'the storage chip is not readable. Let go of the two pins: they are only held while powering on'); s.id=s.run('sid').strip().split('\n')[-1].strip()
    def run(s,*a,limit=900):
        try: r=subprocess.run([s.x,*map(str,a)],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=limit); return r.stdout.decode('latin1')
        except (subprocess.TimeoutExpired,OSError): return ''
    def read(s,at,n):
        f=os.path.join(s.t,'part'); os.path.exists(f) and os.remove(f); s.run('spinor','read',at,n,f)
        if not os.path.exists(f): return b''
        b=open(f,'rb').read(); os.remove(f); return b if len(b)==n else b''
    def everything(s):
        print('  first read ...',flush=True); a=s.read(0,SIZE); need(a,'could not read the display'); print('  second read ...',flush=True); b=s.read(0,SIZE)
        need(a==b,'two reads gave different results. Check the cable, and that nothing touches the two pins'); return a
    def write(s,at,b):
        need(at>=SYS and at%BLOCK==0 and len(b)%BLOCK==0 and at+len(b)<=SIZE,'refusing to write there'); f=os.path.join(s.t,'new'); open(f,'wb').write(b)
        for _ in range(3):
            s.run('spinor','write',at,f)
            if s.read(at,len(b))==b: return True
            print('  part did not arrive correctly, trying again',flush=True); time.sleep(float(os.environ.get('PAUSE','2')))
        return False
    def update(s,now,new,backup):
        parts=changes(now,new)
        for i,(a,b) in enumerate(parts,1):
            if not s.write(a,new[a:b]): raise Stop(f'part {i} of {len(parts)} could not be written.\nKEEP THE DISPLAY POWERED. Check the cable, and that nothing touches the two pins, then run:\n  python3 installer/install.py restore "{backup}"')
            print(f'  part {i} of {len(parts)} written and checked',flush=True)
        print('  checking everything once more ...',flush=True)
        if s.read(0,SIZE)!=new: raise Stop(f'the final check failed.\nKEEP THE DISPLAY POWERED and run:\n  python3 installer/install.py restore "{backup}"')
    def close(s): shutil.rmtree(s.t,ignore_errors=True)
def ask(word,o):
    if o.yes: return
    print(f'Type {word} to go ahead, anything else to stop: ',end='',flush=True); need(sys.stdin.readline().strip()==word,'you chose to stop')
def save(dirn,b,ident):
    os.makedirs(dirn,exist_ok=True); p=os.path.join(dirn,time.strftime('backup-%Y%m%d-%H%M%S.bin')); need(not os.path.exists(p),'a backup with this name exists; try again in a second')
    for q,c in((p,b),(p+'.json',json.dumps({'sha256':sha(b),'display':ident}).encode())):
        with open(os.open(q,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600),'wb') as f: f.write(c); f.flush(); os.fsync(f.fileno())
    need(open(p,'rb').read()==b,'the backup could not be saved'); return p
def main():
    a=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter); a.add_argument('action',choices=['check','install','restore']); a.add_argument('backup',nargs='?'); a.add_argument('--car-name',default='Nissan'); a.add_argument('--yes',action='store_true'); a.add_argument('--dry-run',action='store_true'); a.add_argument('--backups',default=os.path.join(HERE,'my-backup')); o=a.parse_args(); D=None; wrote=False
    try:
        n=o.car_name; need(1<=len(n)<=20 and n.isascii() and n.isprintable() and '=' not in n and n==n.strip(),'--car-name must be 1 to 20 plain letters, digits or spaces')
        if o.action=='restore':
            need(o.backup and os.path.isfile(o.backup),'give the backup file to restore'); old=open(o.backup,'rb').read(); need(len(old)==SIZE and sha(old[:SET])==STOCK,'that file is not an original backup of a supported display'); info=None
            if os.path.exists(o.backup+'.json'): info=json.load(open(o.backup+'.json')); need(info.get('sha256')==sha(old),'that backup file is damaged')
        D=Display(); print('Reading the display. Nothing is written yet.',flush=True); now=D.everything()
        if o.action=='restore':
            need(now[:SYS]==old[:SYS],'the start-up area differs from the backup, so this is probably another display')
            if info: need(info.get('display')==D.id,'that backup came from another display')
            else: print('Note: this backup has no record of which display it came from. Only continue if it is from this one.')
            new=old; backup=o.backup; word='RESTORE'
        else:
            supported(now)
            if o.action=='check': print('This display is supported. Nothing was written.'); return 0
            new=build(now,n); backup=save(o.backups,now,D.id); print('Backup saved:',backup,'\nCopy it somewhere else too. It holds private pairing data, so do not share it.'); word='INSTALL'
        parts=changes(now,new)
        if not parts: print('The display already matches. Nothing to do.'); return 0
        print(f'{len(parts)} parts will be written, {sum(b-a for a,b in parts)//1024} KB.')
        if o.dry_run: print('Dry run: nothing was written.'); return 0
        print('Do not disconnect power or USB until this finishes.'); ask(word,o); wrote=True; D.update(now,new,backup)
        print('Finished and checked. Switch the display off and on.'); return 0
    except Stop as e: print('\nSTOPPED:',e); wrote or print('Nothing was written to the display.'); return 1
    except KeyboardInterrupt: print('\nInterrupted.'+(' KEEP THE DISPLAY POWERED and restore your backup.' if wrote else ' Nothing was written to the display.')); return 1
    finally: D and D.close()
if __name__=='__main__': sys.exit(main())
