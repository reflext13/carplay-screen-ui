import sys,time; from machine import *; from PIL import Image
def surface(m,w=1024,h=600): return m.call(0xe91c60fe,w,h)
def picture(m,s):
    w,h,f,st=struct.unpack('<4i',m.rd(s,16)); a=m.u64(s+48); b=m.rd(a,st*h); bpp=st//w
    return Image.frombytes('RGB',(w,h),b,'raw',{4:'BGRX',3:'BGR',2:'BGR;16'}[bpp],st),(w,h,f,st)
def load(m,path,binds=0,cb=0):
    p=m.alloc(256,0); m.wr(p,path.encode()+b'\0'); d=m.call(0xe91cbae2); m.call(0xe91cc1f8,d,p,binds,1,cb); return d
def paint(m,doc,s):
    rc=m.alloc(16,0); m.wr(rc,struct.pack('<4i',0,0,1024,600)); return m.call(0xe91cc5e6,doc,s,rc)
if __name__=='__main__':
    m=head_unit(sys.argv[1]); t=time.time()
    try:
        p=m.alloc(64,0); m.wr(p,b'Font30_4Bit.vft\0'); print('font ->',m.call(0xe91a41c0,p))
        d=load(m,sys.argv[2]); s=surface(m); print('surface',struct.unpack('<8i',m.rd(s,32))); print('paint ->',paint(m,d,s))
        im,info=picture(m,s); im.save(sys.argv[3]); print(info,'colours',len(im.getcolors(1<<24)))
    except Fault as e: print('FAULT',e)
    print('%.1fs'%(time.time()-t),dict(m.sys),'python-run',dict(m.py)); print('null',list(m.low.items())[:14]); print('\n'.join(m.log[-15:])); print('overruns',m.check()[:5])
