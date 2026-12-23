"""Feed every home-menu button code to the display's real dispatcher and record what it does."""
import sys; from machine import *; sys.path.insert(0,HERE+'/../tools'); from ui import UI
def press(code,arg):
    m=head_unit(sys.argv[1]); out=[]; m.fn(0xe91b50d4,lambda m:code)
    def opn(uc,pc,sz,_): out.append('opens '+m.cstr(m.g(A0)).decode('latin1')); uc.emu_stop()
    def un(uc,pc,sz,_): out.append('not handled here, passed on'); uc.emu_stop()
    m.uc.hook_add(UC_HOOK_CODE,opn,begin=0xe915ae76,end=0xe915ae76); m.uc.hook_add(UC_HOOK_CODE,un,begin=0xe915971c,end=0xe915971c)
    try: m.call(0xe91596a4,0,0,arg,timeout=5); out.append(f'returned {m.g(A0)}')
    except Fault as e: out.append('' if out else f'stopped: {e}')
    return out[0]
u=UI(sys.argv[1]+'/UI5/Data/Main.data'); ks=[u.i(o+8+240) for t,o,*_ in u.nodes if t==1]
for k in ks+[99999]: print(k,'|',press(k,0),'|',press(k,1))
