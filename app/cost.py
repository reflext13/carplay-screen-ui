from sim import *; s=Sim(); n=[0]
s.m.uc.hook_add(UC_HOOK_BLOCK,lambda uc,pc,sz,_:n.__setitem__(0,n[0]+sz/3.1))
def m(t,f): n[0]=0; f(); print(f'{t}: {n[0]/1e6:.1f} million instructions')
m('start-up, first screen',lambda:(s.start(),s.frames(2)))
def m(t,f): n[0]=0; f(); print(f'{t}: {n[0]/1e6:.1f} million instructions')
m('full home redraw',lambda:(s.run('app_redraw'),s.frame())); m('idle frame',s.frame); s.run('app_touch',500,280,1); m('tile press frame',s.frame); s.run('app_touch',5,5,1); s.run('app_touch',5,5,0); s.frames(20)
s.run('app_touch',200,300,1); m('CarPlay card press frame',s.frame); m('release: prepare next page',lambda:s.run('app_touch',200,300,0)); s.frame(); m('tap that opens Connect',lambda:None) if 0 else None; m('page change frame',s.frame); s.frames(12); m('spinner frame',s.frame); s.phone(3); m('phone attached',s.frame); s.phone(6); m('open CarPlay page',s.frame); s.frames(12); s.phone(8); m('return Home, first frame',s.frame)
