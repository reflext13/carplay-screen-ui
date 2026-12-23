"""Redraws the pictures of every other screen. A picture is recognised by its stock contents, so one drawing covers every file that shares it."""
import sys,os,glob,struct,zlib
import numpy as np
from ui import UI; from kit import *; import restyle_v2 as old
APPS=old.APPS; KEEP={'AndroidAuto.data','CarPlay.data','AndroidWireless.data','SetupLogo.data'}
def dialog(w,h,btns=()):
    im=solid(w,h)
    for x,y,bw,bh in btns: im.alpha_composite(button(bw,bh,inset=4),(x,y))
    return im
def fields(w,h,boxes):
    im=glass(w,h,20,dark=.55)
    for x,y,bw,bh in boxes: im.alpha_composite(surf(w,h,lambda c:(rr(c,x,y,bw,bh,10),rgb(c,(0,0,0),.38),c.fill_preserve(),rgb(c,W,.12),c.set_line_width(1),c.stroke())))
    return im
def keyboard(w,h):
    im=fields(w,h,[(8,10,368,60)]); u=UI(APPS+'UI5/Data/BtBook.data')
    for t,o,*_ in u.nodes:
        if t==1 and 768<=u.i(o+248)<=793:
            x,y,bw,bh=u.w(o+212,4); g=glyphs(bw,bh,chr(65+u.i(o+248)-768),28,inset=3); im.alpha_composite(g,(x,y))
        elif t==1 and u.i(o+248)==361: x,y,bw,bh=u.w(o+212,4); k=button(bw,bh,inset=3); im.alpha_composite(put(k,'down',bw/2,bh/2,28),(x,y))
    return im
P='panel'
def panel(w,h,dark=.55): return glass(w,h,20,dark=dark)
def flat(w,h):      # full-width page: smoked, no frame
    return surf(w,h,lambda c:(c.rectangle(0,0,w,h),rgb(c,NIGHT,.50),c.fill()))
def lines(w,h):
    im=flat(w,h)
    for y in(50,100,150): im.alpha_composite(row(660,50),(0,y-50))
    return im
def slide(x0,x1,t=8): return lambda w,h:track(w,h,t,x0,x1)
def fill(x0,x1,t=8): return lambda w,h:track(w,h,t,x0,x1,True)
def extent(im):      # where the stock bar sits inside its picture
    a=np.asarray(im)[...,3]>40; x=np.where(a.any(0))[0]; y=np.where(a.any(1))[0]; return x[0],x[-1]+1,y[0],y[-1]+1
I=lambda n,s=.62,col=INK,**k:(lambda w,h:put(blank(w,h),n,w/2,h/2,round(min(w,h)*s),col,**k))
T=lambda n,on=False:(lambda w,h:tab(w,h,n,on)); K=lambda s,p=False,px=36:(lambda w,h:glyphs(w,h,s,px,pressed=p))
KI=lambda n,p=False,col=INK,px=36,prim=False:(lambda w,h:put(button(w,h,p,primary=prim),n,w/2,h/2,px,INK if p else col))
R=lambda n,**k:(lambda w,h:round_btn(min(w,h),n,**k))
B=lambda p:(lambda w,h:button(w,h,p)); Ln=lambda on:(lambda w,h:row(w,h,on)); BAR=lambda w,h:bar(w,h)
def strip(w,h): return bar(w,h,top=50)
def callkey(p): return lambda w,h:put(surf(w,h,lambda c:(rr(c,5,5,w-10,h-10,16),grad(c,0,0,0,h,(0,(64,214,130) if not p else (110,240,165),1),(1,(22,140,76) if not p else (46,196,112),1)),c.fill())),'call',w/2,h/2,52)
def tabs(first,cur):      # bottom row of the Bluetooth screens: picture index -> drawing
    r={0:BAR}; k=1
    for n in('dial','record','person','bt','music'):
        if n==cur: r[k]=T(n,True); k+=1
        else: r[k]=T(n); r[k+1]=T(n,True); k+=2
    return r
def pairs(k,names,f=K):
    r={}
    for i,n in enumerate(names): r[k+2*i]=f(n); r[k+2*i+1]=f(n,True)
    return r
MAP={
 'UI5/Data/BtDial':{**tabs(0,'dial'),10:panel,**pairs(11,'123456789'),29:K('*'),30:K('*',True),31:K('0'),32:K('0',True),33:K('#'),34:K('#',True),35:KI('erase'),36:KI('erase',True),37:K('+'),38:K('+',True),39:callkey(0),40:callkey(1)},
 'UI5/Data/BtMusic':{**tabs(0,'music'),10:lambda w,h:album(w),11:lambda w,h:surf(w,h,lambda c:(c.rectangle(70,h-46,w-110,1),grad(c,70,0,w-40,0,(0,W,.25),(1,W,0)),c.fill())),12:R('prev'),13:R('prev',on=True),14:R('pause',primary=True),15:R('play',primary=True),16:R('next'),17:R('next',on=True)},
 'UI5/Data/BtRecord':{**tabs(0,'record'),10:panel,11:Ln(0),12:Ln(1),13:I('out',.7),14:I('in',.7),15:I('missed',.7,ac=HOT),16:I('trash',.55,MUTE),17:I('trash',.55,HOT),18:scroll,19:lambda w,h:spinner(w),20:KI('out'),21:KI('out',True),22:KI('in'),23:KI('in',True),24:KI('missed'),25:KI('missed',True),26:callkey(0),27:callkey(1)},
 'UI5/Data/BtBook':{**tabs(0,'person'),10:panel,11:Ln(0),12:Ln(1),13:I('person',.85,MUTE),14:I('phone',.6),15:I('call',.6),16:scroll,17:lambda w,h:spinner(w),18:keyboard,19:I('erase',.6),20:I('erase',.6,HOT),21:lambda w,h:surf(w,h,lambda c:(rr(c,3,3,w-6,h-6,14),rgb(c,HOT,.55),c.fill()))},
 'UI5/Data/BtSetup':{**tabs(0,'bt'),10:panel,11:lambda w,h:fields(w,h,[(41,69,236,40),(41,199,236,40)]),12:KI('link'),13:KI('link',True),14:Ln(1)},
 'Data/BtTalk':{0:BAR,1:lambda w,h:tab(w,h,None,True),2:lambda w,h:put(blank(w,h),'dial',w/2,34,40),3:lambda w,h:put(blank(w,h),'hangup',w/2,34,48,HOT),4:lambda w,h:put(blank(w,h),'phone',w/2,34,40),5:lambda w,h:put(blank(w,h),'bt',w/2,34,40),6:lambda w,h:put(blank(w,h),'call',w/2,34,42,GREEN),7:lambda w,h:put(glass(w,h,18,dark=.5),'person',42,h/2,42),8:solid,9:lambda w,h:surf(w,h,lambda c:(rr(c,1,1,w-2,h-2,14),rgb(c,(0,0,0),.4),c.fill())),10:I('erase',.6),11:I('erase',.6,HOT),**pairs(12,'0123456789*#',lambda s,p=False:K(s,p,30))},
 'UI5/Data/SetupMenu':{0:flat,1:lambda w,h:blank(w,h),2:Ln(0),3:Ln(1),4:I('gear',.85),5:I('car',.9),6:I('sound',.85),7:I('screen',.85),8:I('image',.85),9:I('globe',.85),10:I('info',.85),11:scroll},
 'UI5/Data/SetupBasic':{0:lines,1:Ln(1),2:I('chev',.5,MUTE),3:lambda w,h:dialog(w,h,[(52,146,125,64),(244,144,125,64)]),4:B(1),5:lambda w,h:dialog(w,h,[(52,146,125,64),(244,144,125,64)])},
 'UI5/Data/SetupAudio':{0:flat,1:lambda w,h:vtrack(w,h,6,20,h-20),2:lambda w,h:vtrack(w,h,6,20,h-20,True),3:lambda w,h:knob(w,30),4:B(0),5:B(1),6:R('reset'),7:R('reset',on=True),8:R('vol',on=True),9:R('muted'),10:B(0),11:B(1),12:R('eq'),13:R('eq',on=True)},
 'UI5/Data/SetupBalance':{0:flat,1:None,2:lambda w,h:knob(w,26),**{k:(lambda n,c:(lambda w,h:put(blank(w,h),n,w/2,h/2,54,c,lw=3)))(n,c) for k,(n,c) in enumerate([('up',INK),('up',HOT),('left',INK),('left',HOT),('right',INK),('right',HOT),('down',INK),('down',HOT)],3)},11:R('reset'),12:R('reset',on=True),13:R('eq'),14:R('eq',on=True)},
 'UI5/Data/SetupVideo':{0:flat,1:Ln(0),2:'track',3:'fill',4:lambda w,h:knob(w,28),5:Ln(1)},
 'UI5/Data/SetupWallPaper':{0:flat,1:lambda w,h:surf(w,h,lambda c:(rr(c,2,2,w-4,h-4,8),rgb(c,W,.35),c.set_line_width(2),c.stroke())),2:lambda w,h:surf(w,h,lambda c:(rr(c,2.5,2.5,w-5,h-5,8),rgb(c,HOT),c.set_line_width(4),c.stroke()))},
 'UI5/Data/SetupVersion':{0:flat,1:Ln(0)},'UI5/Data/SetupFactory':{0:flat,1:Ln(0),2:Ln(1),3:I('chev',.5,MUTE),4:B(0),5:B(1)},
 'Data/PlayerAudio':{0:lambda w,h:album(w),1:I('music',.6,MUTE),2:I('person',.6,MUTE),3:I('disc',.6,MUTE),4:R('eq'),5:R('eq',on=True),6:strip,7:lambda w,h:tab(w,h,None,True),19:'track',20:'fill',21:lambda w,h:knob(w,26)},
 'UI5/Data/PlayerList':{0:panel,1:lambda w,h:blank(w,h),2:lambda w,h:tab(w,h,None,True),3:I('music',.55),4:I('video',.55),5:I('image',.55),6:Ln(0),7:Ln(1),8:I('folder',1.0),9:scroll,**{k:(lambda k:(lambda w,h:spinner(w,(k-10)*30)))(k) for k in range(10,22)},22:I('music',.8,MUTE),23:I('video',.8,MUTE),24:I('image',.8,MUTE),25:scroll},
 'Data/PlayerVideo':{0:strip,1:lambda w,h:tab(w,h,None,True),13:'track',14:'fill',15:lambda w,h:knob(w,26)},
 'UI5/Data/MainLink':{0:'same',1:'same',2:'same',3:'same',4:B(0),5:B(1)},
 'UI5/Data/MainAudioOutput':{0:'photo',10:lambda w,h:put(blank(w,h),'left',w/2,h/2,52,lw=3),11:lambda w,h:put(blank(w,h),'left',w/2,h/2,52,HOT,lw=3),12:lambda w,h:text(blank(w,h),'MHz',w/2,h/2,30,MUTE),13:lambda w,h:put(blank(w,h),'right',w/2,h/2,52,lw=3),14:lambda w,h:put(blank(w,h),'right',w/2,h/2,52,HOT,lw=3),8:lambda w,h:switch(w,h,True),9:lambda w,h:switch(w,h,False),15:lambda w,h:glass(w,h,24,dark=.62),24:solid,25:B(0),26:B(1),**{16+2*i+j:(lambda n,j:(lambda w,h:tab(w,h,n,bool(j),iy=h/2-2,px=44)))(n,j) for i,n in enumerate(('bt','fm','aux','vol')) for j in(0,1)},**{27+i:(lambda s:(lambda w,h:text(blank(w,h),s,w/2,h/2,66)))(s) for i,s in enumerate('0.987654321')}},
 'Data/VolumeBar':{0:lambda w,h:solid(w,h,24),1:'track',2:'fill',3:lambda w,h:knob2(w,h,32),4:I('vol',.95),5:I('muted',.95,ac=HOT)},
 'UI5/Data/SystemBar':{0:lambda w,h:surf(w,h,lambda c:(c.rectangle(0,0,w,h),grad(c,0,0,0,h,(0,NIGHT,.80),(1,NIGHT,.42)),c.fill(),c.rectangle(0,h-1,w,1),grad(c,0,0,w,0,(0,RED,0),(.5,HOT,.75),(1,RED,0)),c.fill())),1:I('home',.82),2:I('home',.82,HOT),3:I('back',.95),4:I('back',.95,HOT),5:I('bt',.95),6:I('bt',.95,(84,90,99)),7:I('sd',.95),8:I('sd',.95,(84,90,99)),9:I('muted',.95,ac=HOT),10:I('vol',.95),11:I('night',.85),12:I('day',.85),13:lambda w,h:solid(w,h,24),14:I('bright',.9),15:'track',16:'fill',17:lambda w,h:knob2(w,h,32)},
 'Data/Ccd':{0:I('contrast',.8,HOT),1:I('contrast',.8),2:solid,3:B(0),4:B(1),5:'track',6:'fill',7:lambda w,h:knob(w,26)},
}
PL=['prev','pause','play','next','repeat','repeat0','repeat1','repeatf','shuffle','shuffle0','list']
for f,k in(('Data/PlayerAudio',8),('Data/PlayerVideo',2)):
    for i,n in enumerate(PL): MAP[f][k+i]=(lambda n:(lambda w,h:put(blank(w,h),n,w/2,h/2-2,38)))(n)
def knob2(w,h,d): k=knob(w,d); im=blank(w,h); im.alpha_composite(k,(0,(h-w)//2)); return im
def switch(w,h,on):
    def f(c): rr(c,3,h/2-16,w-6,32,16); rgb(c,RED if on else (92,99,108),1 if on else .7); c.fill(); c.arc(w-19 if on else 19,h/2,12.5,0,7); rgb(c,W); c.fill()
    return surf(w,h,f)
def key(i): return (i[1:4],bytes(i[5]))
REG={}
for f,m in MAP.items():
    u=UI(APPS+f+'.data')
    for k,fn in m.items():
        if fn is not None: REG[key(u.images[k])]=(fn,u.img(k))
def paint(i,img):
    hit=REG.get(key(i))
    if not hit: return None
    fn,st=hit; w,h=i[1],i[2]
    if fn=='same': return st
    if fn in('track','fill'): x0,x1,y0,y1=extent(st); im=track(w,h,8,x0,x1,fn=='fill'); 
    elif fn=='photo':
        a=np.asarray(st).astype(float); g=a[...,:3].mean(-1,keepdims=True); y,x=np.mgrid[0:h,0:w]; c=(a[...,:3]*.35+g*.65)*np.array((.40,.41,.45)); c*=(1-.55*np.clip(y/h-.45,0,1)*1.4)[...,None]; c+=(np.exp(-(((x/w-.5)/.45)**2+((y/h-1)/.35)**2))*.16)[...,None]*np.array(RED)
        return Image.fromarray(np.dstack([np.clip(c,0,255),a[...,3]]).round().astype('u1'),'RGBA')
    else: im=fn(w,h)
    if fn in('track','fill') and (y0+y1)/2!=h/2: s=blank(w,h); s.paste(im,(0,round((y0+y1)/2-h/2))); im=s
    assert im.size==(w,h),(im.size,w,h); return im
def rewrite(u):
    """new picture table; redrawn pictures become 32-bit so soft edges and gradients stay smooth"""
    d=u.d; T_=u.i(0x14); n=u.i(T_); q=T_+4+8*n; tb=struct.pack('<i',n); body=b''; hits=0; rest=[]
    for k in range(n):
        o,c=u.w(T_+4+8*k,2); hs=u.i(o); rec=bytearray(d[o:o+hs]); p=u.i(o+20); z=bytes(d[p:p+c]); i=u.images[k]; im=paint(i,None) 
        if im is not None:
            hits+=1
            if i[1]*i[2]>500000 and hs and REG[key(i)][0]=='photo': z=old.squeeze(old.encode(u,k,im))
            else: z=old.squeeze(np.asarray(im)[...,[2,1,0,3]].tobytes()); struct.pack_into('<i',rec,12,1)
        else:
            r=old.recolour(u,k); rest.append(k)
            if r!=bytes(i[5]): z=old.squeeze(r) if z[:1]==b'\x78' else r
        struct.pack_into('<i',rec,20,q+hs); tb+=struct.pack('<2i',q,len(z)); body+=bytes(rec)+z; q+=hs+len(z)
    return bytes(d[:T_])+tb+body,hits,rest
def one(f):
    b=os.path.basename(f); rel=os.path.relpath(f,APPS)
    if b in KEEP or rel=='UI5/Data/Main.data': return
    u=UI(f); u.d=bytearray(u.d); assert old.repack(u,lambda k:None)==bytes(u.d),rel
    old.text_colours(u); x,h,rest=rewrite(u); cap=os.path.getsize(f)
    if x==open(f,'rb').read(): return
    big=len(x)>cap
    os.makedirs(os.path.dirname(f'{OUT}/{rel}'),exist_ok=True); open(f'{OUT}/{rel}','wb').write(x)
    return f"{rel} {cap} -> {len(x)} redrawn {h} recoloured {len(rest)} {'moves' if big else ''}"
if __name__=='__main__':
    from multiprocessing import Pool
    OUT=sys.argv[1]
    with Pool(6) as p: [print(r) for r in p.imap(one,old.files(),2) if r]
