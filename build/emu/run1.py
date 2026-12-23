import sys,time; from machine import *
m=head_unit(sys.argv[1]); t=time.time(); pth=m.alloc(256,0); m.wr(pth,sys.argv[2].encode()+b'\0')
try:
    doc=m.call(0xe91cbae2); print('doc',hex(doc)); m.call(0xe91cc1f8,doc,pth,0,1,0); print('parsed; root',hex(m.u64(doc+8)),'images',m.u64(doc+80))
except Fault as e: print('FAULT',e)
print('%.1fs'%(time.time()-t),'syscalls',dict(m.sys),'python-run custom',dict(m.py),'null reads',list(m.low.items())[:12]); print('\n'.join(m.log[-15:])); print('overruns',m.check()[:5])
