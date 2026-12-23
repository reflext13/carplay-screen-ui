"""usage: screens.py APPS_DIR OUT_DIR  - parse and paint every interface file with the display's own code"""
import sys,glob,os; from draw import *
A,O=sys.argv[1:3]; os.makedirs(O,exist_ok=True); LANG={'Bt':'Bt','Setup':'Setup','Player':'Player','Link':'Link','MainLink':'Main','Main':'Main','Radio':'Radio','SystemBar':'SystemBar','Calc':'Calculator','Calen':'Calendar','CarRec':'CarRecorder','Volume':'SystemBar','TipBox':'TipBox'}
def run(rel,binds=0,bg=None):
    m=head_unit(A); p=m.alloc(64,0); m.wr(p,b'Font30_4Bit.vft\0'); assert m.call(0xe91a41c0,p)
    b=os.path.basename(rel); l=next((v for k,v in LANG.items() if b.startswith(k)),None); d=load(m,rel,binds)
    if l:
        L=m.call(0xe918ed14); m.wr(p,f'Language/{l}.txt'.encode()+b'\0'); m.wr(m.cfg+148,struct.pack('<i',LI)); m.call(0xe918efc0,L,p); m.wr(d+32,struct.pack('<Q',L))
    s=surface(m)
    if bg: m.wr(m.u64(s+48),bg); m.wr(0xe91cb0be,struct.pack('<I',0x13))   # the display paints the wallpaper document first; keep ours instead of the black clear
    paint(m,d,s); im,_=picture(m,s); assert not m.check(),'memory overrun'
    err=[x for x in m.log if any(k in x.lower() for k in('fail','invalid','error','overflow'))]; return im,err,m
if __name__=='__main__':
    LI=int(os.environ.get('LANGI','0')); W=Image.open(A+'/WallPaper/1.jpg').convert('RGB'); bg=W.tobytes('raw','BGR')
    from multiprocessing import Pool
    fs=sorted(os.path.relpath(f,A) for d in('Data','UI5/Data') for f in glob.glob(f'{A}/{d}/*.data')); fs=[f for f in fs if not sys.argv[3:] or f in sys.argv[3:]]
    def one(f):
        try:
            im,err,m=run(f,0xe92d4138 if f.endswith('/Main.data') else 0,bg); im.save(f"{O}/{f.replace('/','_')}.png"); return f,err
        except (Fault,AssertionError) as e: return f,[str(e)]
    with Pool(max(1,min(4,os.cpu_count()//2))) as p: res=p.map(one,fs,1)
    bad=[x for x in res if x[1]]; print('drawn cleanly',len(res)-len(bad),'of',len(res)); [print('  ',x) for x in bad]
