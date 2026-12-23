"""Design system v3 ("graphite & crimson"): line icons, glass, keys, tabs, sliders, art."""
import math,cairo
import numpy as np
from PIL import Image,ImageDraw,ImageFont,ImageFilter
from theme import surf,rgb,rr
RED=(214,10,54); HOT=(255,58,88); INK=(240,243,246); MUTE=(150,158,168); DIM=(92,99,108); NIGHT=(9,10,13); GREEN=(46,196,112)
F='/usr/share/fonts/truetype/noto/NotoSansDisplay-%s.ttf'
def font(px,b=False): return ImageFont.truetype(F%('Bold' if b else 'Regular'),px)
def blank(w,h): return Image.new('RGBA',(w,h),(0,0,0,0))
def text(im,s,x,y,px,col=INK,anchor='mm',b=False,track=0):
    t=Image.new('L',im.size,0); d=ImageDraw.Draw(t); f=font(px,b)
    if track:
        for ch in s: d.text((x,y),ch,font=f,fill=255,anchor='l'+anchor[1]); x+=f.getlength(ch)+track
    else: d.text((x,y),s,font=f,fill=255,anchor=anchor)
    o=Image.new('RGBA',im.size,col+(0,)); o.putalpha(t); im.alpha_composite(o); return im
HAND=[(14,7),(19,7),(22,16),(17.5,19.5),((19.5,24.5),(23.5,28.5),(28.5,30.5)),(32,26),(41,29),(41,34),((41,38),(38,41),(34,41)),((19,40),(8,29),(7,14)),((7,10),(10,7),(14,7))]
def draw(c,n,col=INK,ac=None,lw=2.3):
    ac=ac or col; c.set_line_width(lw); c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_line_join(cairo.LINE_JOIN_ROUND); rgb(c,col)
    def P(*p,close=False):
        c.move_to(*p[0]); [c.line_to(*q) for q in p[1:]]
        if close: c.close_path()
    def A(x,y,r,a=0,b=360): c.new_sub_path(); c.arc(x,y,r,math.radians(a),math.radians(b))
    S=c.stroke; X=c.fill; on=lambda:rgb(c,ac)
    def hand(fill=False):
        c.move_to(*HAND[0])
        for q in HAND[1:]: c.curve_to(*q[0],*q[1],*q[2]) if isinstance(q[0],tuple) else c.line_to(*q)
        c.close_path(); X() if fill else S()
    def spk(x=0): P((7+x,19),(14+x,19),(23+x,11),(23+x,37),(14+x,29),(7+x,29),close=True); S()
    def loop():
        c.move_to(9,24); c.line_to(9,21); c.curve_to(9,17,12,14,16,14); c.line_to(38,14); P((33,9),(38,14),(33,19)); c.move_to(39,24); c.line_to(39,27); c.curve_to(39,31,36,34,32,34); c.line_to(10,34); P((15,29),(10,34),(15,39)); S()
    def shuf():
        c.move_to(8,34); c.curve_to(22,34,24,14,39,14); c.move_to(8,14); c.curve_to(14,14,17,17,20,20); c.move_to(27,28); c.curve_to(30,32,34,34,39,34); P((34,9),(39,14),(34,19)); P((34,29),(39,34),(34,39)); S()
    if n=='carplay': A(24,24,19,40,320); S(); P((20,16.5),(33,24),(20,31.5),close=True); on(); c.fill_preserve(); S()
    elif n=='auto': P((24,6),(40,40),(24,32.5),(8,40),close=True); S()
    elif n=='music': P((18,35),(18,11),(38,7),(38,31)); S(); A(13.5,35,4.5); S(); A(33.5,31,4.5); S()
    elif n=='usb': P((24,40),(24,8)); P((19.5,12.5),(24,7.5),(28.5,12.5)); P((24,34),(14,28),(14,23)); P((24,29),(34,23),(34,18)); S(); A(24,41,2.6); A(14,20.5,2.8); c.rectangle(31.3,12.5,5.4,5.4); X()
    elif n=='sd': P((12,10),(12,38),(15,41),(34,41),(37,38),(37,16),(28,7),(15,7),close=True); S(); P((19,13),(19,18)); P((24.5,13),(24.5,18)); P((30,16),(30,18)); S()
    elif n=='camera': rr(c,6,13,26,22,5); S(); P((32,21.5),(42,16),(42,32),(32,26.5)); S(); A(19,24,4.6); S()
    elif n=='speaker': rr(c,12,5,24,38,5); S(); A(24,29,6.5); S(); A(24,14.5,2.4); S()
    elif n=='sound':
        for x,y in((12,30),(24,17),(36,26)): P((x,8),(x,y-4.6)); P((x,y+4.6),(x,40)); S(); A(x,y,4.2); S()
    elif n in('settings','gear'):
        for k in range(8):
            a=2*math.pi*k/8
            for j,(d,r) in enumerate(((-.25,14),(-.16,18.5),(.16,18.5),(.25,14))): (c.move_to if k==0 and j==0 else c.line_to)(24+r*math.cos(a+d),24+r*math.sin(a+d))
        c.close_path(); S(); A(24,24,5.5); S()
    elif n in('vol','vol1'): spk(); A(24,24,8,-42,42); S(); A(24,24,15,-42,42); S()
    elif n=='muted': spk(); P((31,19),(41,29)); P((41,19),(31,29)); on(); S()
    elif n=='night': 
        a,b=math.radians(20),math.radians(250); A(24,24,16.5,20,250); c.curve_to(14,22,26,36,24+16.5*math.cos(a),24+16.5*math.sin(a)); S()
    elif n in('day','bright'):
        A(24,24,7.5); S()
        for k in range(8): a=math.pi*k/4; P((24+13.5*math.cos(a),24+13.5*math.sin(a)),(24+18*math.cos(a),24+18*math.sin(a)))
        S()
    elif n=='home': P((7,23),(24,8.5),(41,23)); P((12,19.5),(12,39),(36,39),(36,19.5)); S()
    elif n=='back': P((30,10),(16,24),(30,38)); S()
    elif n=='bt': P((14,15),(33,33),(24,42),(24,6),(33,15),(14,33)); S()
    elif n=='dial':
        for y in(11,24,37):
            for x in(11,24,37): A(x,y,3)
        X()
    elif n=='record': A(24,24,17); S(); P((24,14),(24,25),(32,29)); S()
    elif n=='person': A(24,16,7.5); S(); c.move_to(9,40); c.curve_to(9,30,16,27.5,24,27.5); c.curve_to(32,27.5,39,30,39,40); c.close_path(); S()
    elif n=='out': hand(); P((29,19),(40,8)); P((31.5,8),(40,8),(40,16.5)); S()
    elif n=='in': hand(); P((41,7),(29.5,18.5)); P((38,18.5),(29.5,18.5),(29.5,10)); S()
    elif n=='missed': hand(); P((29,8),(40,19)); P((40,8),(29,19)); on(); S()
    elif n=='call': c.translate(24,24); c.rotate(0); c.translate(-24,-24); hand(True)
    elif n=='phone': hand()
    elif n=='hangup': c.translate(24,28); c.rotate(math.radians(135)); c.scale(.9,.9); c.translate(-24,-24); hand(True)
    elif n=='trash': P((9,14),(39,14)); P((18,14),(19,8),(29,8),(30,14)); P((13,14),(15,41),(33,41),(35,14)); P((20.5,21),(21,34)); P((27.5,21),(27,34)); S()
    elif n=='erase': P((16,10),(42,10),(42,38),(16,38),(5,24),close=True); S(); P((22,18),(33,30)); P((33,18),(22,30)); S()
    elif n=='prev': P((36,11),(18,24),(36,37),close=True); c.fill_preserve(); S(); P((12,11),(12,37)); c.set_line_width(lw*1.4); S()
    elif n=='next': P((12,11),(30,24),(12,37),close=True); c.fill_preserve(); S(); P((36,11),(36,37)); c.set_line_width(lw*1.4); S()
    elif n=='play': P((16,10),(38,24),(16,38),close=True); c.fill_preserve(); S()
    elif n=='pause': rr(c,14,10,6.5,28,2); X(); rr(c,27.5,10,6.5,28,2); X()
    elif n=='repeat': loop()
    elif n=='repeat0': rgb(c,DIM); loop()
    elif n in('repeat1','repeatf'):
        loop()
        if n=='repeat1': P((21.5,21.5),(24.5,20),(24.5,28.5)); S()
        else: P((19,28),(19,20),(23,20),(24.5,22),(29,22),(29,28),close=True); S()
    elif n=='shuffle': shuf()
    elif n=='shuffle0': rgb(c,DIM); shuf()
    elif n=='list':
        for y in(13,24,35): P((17,y),(40,y)); S(); A(9.5,y,2.3); X()
    elif n=='car': P((8,28),(8,36),(40,36),(40,28),(36,24),(33,15),(15,15),(12,24),close=True); S(); P((12,24),(36,24)); P((12,36),(12,39)); P((36,36),(36,39)); S(); A(14.5,30,1.8); A(33.5,30,1.8); X()
    elif n=='screen': rr(c,6,9,36,25,4); S(); P((17,40),(31,40)); P((24,34),(24,40)); S()
    elif n=='image': rr(c,7,9,34,30,4); S(); P((10,35),(19,25),(25,31),(30,26),(38,34)); S(); A(30,17.5,2.6); S()
    elif n=='globe': A(24,24,17); S(); P((7,24),(41,24)); S(); c.save(); c.translate(24,24); c.scale(.45,1); A(0,0,17); c.restore(); S()
    elif n=='info': A(24,24,17); S(); P((24,23),(24,32)); S(); A(24,16.5,1.9); X()
    elif n=='reset': A(24,24,15,-60,220); S(); P((31.5,4),(31.5,11.5),(39.5,11)); S()
    elif n=='eq':
        for x,h in((9,8),(16.5,15),(24,11),(31.5,17),(39,7)): P((x,24-h),(x,24+h))
        S()
    elif n=='down': P((10,18),(24,31),(38,18)); S()
    elif n=='up': P((10,31),(24,18),(38,31)); S()
    elif n=='left': P((31,10),(17,24),(31,38)); S()
    elif n in('right','chev'): P((17,10),(31,24),(17,38)); S()
    elif n=='disc': A(24,24,17); S(); A(24,24,4.5); S(); A(24,24,11,200,260); S()
    elif n=='video': rr(c,6,10,36,28,4); S(); P((20,18),(31,24),(20,30),close=True); S()
    elif n=='folder': P((7,37),(7,11),(19,11),(23,16),(41,16),(41,37),close=True); S()
    elif n=='link': c.translate(24,24); c.rotate(-math.pi/4); rr(c,-20,-6.5,19,13,6.5); S(); rr(c,1,-6.5,19,13,6.5); S(); P((-7,0),(7,0)); S()
    elif n=='aux': P((24,42),(24,31)); rr(c,17,17,14,14,3); P((21,17),(21,7),(27,7),(27,17)); S()
    elif n=='fm': P((24,42),(24,24)); S(); A(24,20,3.4); S(); A(24,20,10,-40,40); S(); A(24,20,10,140,220); S(); A(24,20,17,-40,40); S(); A(24,20,17,140,220); S()
    elif n=='contrast': A(24,24,15); S(); A(24,24,15,-90,90); c.close_path(); X()
    else: raise KeyError(n)
def icon(n,px,col=INK,ac=None,lw=2.3): return surf(px,px,lambda c:(c.scale(px/48,px/48),draw(c,n,col,ac,lw)))
def put(im,n,cx,cy,px,col=INK,ac=None,lw=2.3): g=icon(n,px,col,ac,lw); im.alpha_composite(g,(round(cx-px/2),round(cy-px/2))); return im
def grad(c,x0,y0,x1,y1,*st):
    g=cairo.LinearGradient(x0,y0,x1,y1); [g.add_color_stop_rgba(p,*[v/255 for v in col],a) for p,col,a in st]; c.set_source(g)
W=(255,255,255)
def glass(w,h,r=20,a=.055,inset=0,dark=.22,pressed=False):
    """smoked glass: dark base, light sheen from the top, fine lit rim"""
    def f(c):
        i=inset+.75; k=1.9 if pressed else 1
        rr(c,i,i,w-2*i,h-2*i,r); rgb(c,NIGHT,dark); c.fill_preserve(); grad(c,0,0,0,h,(0,W,a*1.7*k),(.55,W,a*k),(1,W,a*.75*k)); c.fill_preserve()
        grad(c,0,0,0,h,(0,W,.30 if pressed else .20),(.35,W,.07),(1,W,.05)); c.set_line_width(1.2); c.stroke()
    return surf(w,h,f)
def solid(w,h,r=22):
    def f(c): rr(c,1,1,w-2,h-2,r); grad(c,0,0,0,h,(0,(44,47,54),.985),(1,(26,28,33),.985)); c.fill_preserve(); grad(c,0,0,0,h,(0,W,.28),(1,W,.07)); c.set_line_width(1.2); c.stroke()
    return surf(w,h,f)
def button(w,h,pressed=False,r=None,inset=5,primary=False):
    def f(c):
        rr(c,inset,inset,w-2*inset,h-2*inset,r or min(16,(h-2*inset)/2))
        if pressed or primary: grad(c,0,0,0,h,(0,HOT if pressed else RED,1),(1,RED if pressed else (150,6,38),1))
        else: grad(c,0,0,0,h,(0,W,.15),(1,W,.075))
        c.fill_preserve(); grad(c,0,0,0,h,(0,W,.30),(1,W,.06)); c.set_line_width(1.1); c.stroke()
    return surf(w,h,f)
def bar(w,h,top=0):
    def f(c): c.rectangle(0,top,w,h-top); grad(c,0,top,0,h,(0,NIGHT,.62),(1,NIGHT,.86)); c.fill(); c.rectangle(0,top,w,1); grad(c,0,0,w,0,(0,W,0),(.5,W,.22),(1,W,0)); c.fill()
    return surf(w,h,f)
def tab(w,h,ic=None,on=False,iy=34,px=40):
    def f(c):
        c.rectangle(0,1,w,h-1); grad(c,0,h*.15,0,h,(0,RED,0),(1,RED,.50)); c.fill(); rr(c,w/2-34,h-4,68,8,2); rgb(c,HOT); c.fill()
    im=surf(w,h,f) if on else blank(w,h)
    return put(im,ic,w/2,iy,px,INK if on else (196,202,209)) if ic else im
def row(w,h,on=False,x0=14):
    def f(c):
        if on: rr(c,4,2,w-8,h-4,10); grad(c,0,0,w,0,(0,RED,.55),(.5,RED,.16),(1,RED,.05)); c.fill(); rr(c,4,h*.2,4,h*.6,2); rgb(c,HOT); c.fill()
        else: c.rectangle(x0,h-1,w-2*x0,1); grad(c,x0,0,w-x0,0,(0,W,.04),(.15,W,.13),(.85,W,.13),(1,W,.04)); c.fill()
    return surf(w,h,f)
def glyphs(w,h,s,px,col=INK,pressed=False,inset=5,key=True):
    im=button(w,h,pressed,inset=inset) if key else blank(w,h); return text(im,s,w/2,h/2,px,INK if pressed else col)
def knob(px,d):
    def f(c):
        x=px/2
        for k in range(5): c.arc(x,x+1.5,d/2+1+k,0,7); c.set_source_rgba(0,0,0,.10); c.fill()
        c.arc(x,x,d/2,0,7); grad(c,0,x-d/2,0,x+d/2,(0,(255,255,255),1),(1,(198,204,212),1)); c.fill(); c.arc(x,x,d*.15,0,7); rgb(c,RED); c.fill()
    return surf(px,px,f)
def track(w,h,t,x0,x1,fill=False):
    def f(c):
        rr(c,x0,h/2-t/2,x1-x0,t,t/2)
        if fill: grad(c,x0,0,x1,0,(0,(150,6,38),1),(1,HOT,1))
        else: rgb(c,W,.17)
        c.fill()
    return surf(w,h,f)
def vtrack(w,h,t,y0,y1,fill=False):
    def f(c):
        if not fill:
            for k in range(11): y=y0+(y1-y0)*k/10; q=9 if k in(0,5,10) else 5; rgb(c,W,.30 if k in(0,5,10) else .14); c.rectangle(w/2-8-q,y-.5,q,1); c.rectangle(w/2+8,y-.5,q,1); c.fill()
        rr(c,w/2-t/2,y0,t,y1-y0,t/2)
        if fill: grad(c,0,y1,0,y0,(0,(150,6,38),1),(1,HOT,1))
        else: rgb(c,W,.17)
        c.fill()
    return surf(w,h,f)
def scroll(w,h): return surf(w,h,lambda c:(rr(c,1,2,w-2,h-4,(w-2)/2),rgb(c,W,.22),c.fill()))
def spinner(px,ang=0):
    y,x=np.mgrid[0:px*2,0:px*2]-px+.5; r=np.hypot(x,y)/2; a=(np.degrees(np.arctan2(y,x))-ang)%360; m=np.clip(2.6-abs(r-(px/2-9))+.5,0,1)*(a/360)**1.6
    o=np.zeros((px*2,px*2,4)); o[...,:3]=np.array(INK)*(a/360)[...,None]+np.array(HOT)*(1-a/360)[...,None]; o[...,3]=m*255
    return Image.fromarray(o.astype('u1'),'RGBA').resize((px,px),1)
def round_btn(px,ic,on=False,primary=False,s=.5):
    def f(c):
        c.arc(px/2,px/2,px/2-2,0,7)
        if primary: grad(c,0,0,0,px,(0,HOT,1),(1,(160,6,42),1))
        elif on: rgb(c,RED,.9)
        else: grad(c,0,0,0,px,(0,W,.16),(1,W,.06))
        c.fill_preserve(); grad(c,0,0,0,px,(0,W,.34),(1,W,.06)); c.set_line_width(1.2); c.stroke()
    return put(surf(px,px,f),ic,px/2+(px*.02 if ic=='play' else 0),px/2,round(px*s))
def album(px,circle=False):
    """vinyl-style cover for tracks without artwork"""
    n=px*2; y,x=np.mgrid[0:n,0:n]-n/2+.5; r=np.hypot(x,y)/(n/2); a=np.arctan2(y,x); R=.96
    sh=.5+.5*np.cos(2*(a-.9)); v=20+30*sh**6+4*np.sin(r*110)*(r>.36); o=np.stack([v,v*1.02,v*1.08],-1)
    lab=r<.33; g=np.clip((y/(n/2)+.33)/.66,0,1)[...,None]; o=np.where(lab[...,None],np.array(HOT)*(1-g)*.85+np.array((120,4,30))*g,o); o[(r>.33)&(r<.345)]=12
    al=np.clip((R-r)*n/2,0,1)*255; im=Image.fromarray(np.dstack([np.clip(o,0,255),al]).astype('u1'),'RGBA').resize((px,px),1)
    return put(im,'music',px/2-1,px/2,round(px*.17),lw=2.8)
def satin(w,h,u0=0,u1=1,v0=0,v1=1,tint=((15,16,20),(64,69,80)),glow=(214,10,54),gx=.12,amt=1,seed=0,ss=2,edge=.62):
    """layered satin sheets: each edge catches light and drops a soft shadow on the sheet behind"""
    H,Wd=h*ss,w*ss; v,u=np.mgrid[0:H,0:Wd].astype(float); u=u0+(u1-u0)*u/Wd; v=v0+(v1-v0)*v/H
    lo,hi=[np.array(t,float) for t in tint]; im=np.ones((H,Wd,3))*lo+(hi-lo)*(np.exp(-((u-.8)/.5)**2-((v+.05)/.5)**2)*.62)[...,None]
    edges=[(.20,.30,1.10,.2),(.42,.26,1.35,1.0),(.63,.20,1.6,1.9),(.83,.13,1.9,2.9)]
    for k,(y0,a,f,p) in enumerate(edges):
        e=y0+a*np.sin(f*math.pi*(u-.1)+p+seed*.7)*.55-.10*(u-.5); d=v-e; px=(v1-v0)/H; m=np.clip(d/px/1.5+.5,0,1)
        im*=(1-.42*np.exp(-np.maximum(-d,0)/.05)*(1-m))[...,None]
        hl=np.exp(-((u-(.30+.17*k))/.34)**2); sheet=lo*.92+(hi-lo)*(.30*np.exp(-np.maximum(d,0)/.17)*(.35+.65*hl)+.035)[...,None]
        rim=np.exp(-np.maximum(d,0)/.0045)*(.20+.80*hl); red=np.exp(-((u-gx-.06*k)/.30)**2)
        sheet=sheet+rim[...,None]*((1-red)[...,None]*np.array((92,98,110.))+red[...,None]*np.array(glow)*.95)*edge
        sheet+=(red*np.exp(-np.maximum(d,0)/.10)*.20*amt)[...,None]*np.array(glow)
        im=im*(1-m[...,None])+sheet*m[...,None]
    return im.reshape(h,ss,w,ss,3).mean((1,3))
