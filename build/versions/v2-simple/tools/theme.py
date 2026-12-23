"""Design system for the Nissan Note redesign: colours, icons, panels, text."""
import math,cairo,zlib
import numpy as np
from PIL import Image,ImageDraw,ImageFont,ImageFilter
RED=(195,0,47); INK=(244,246,248); MUTE=(158,164,172); PANEL=(30,32,37); LINE=(92,97,106)
FONT='/usr/share/fonts/truetype/ubuntu/UbuntuSans[wdth,wght].ttf'
def font(px,w=500):
    f=ImageFont.truetype(FONT,px); f.set_variation_by_axes([100,w]); return f
def surf(w,h,fn):
    s=cairo.ImageSurface(cairo.FORMAT_ARGB32,w,h); c=cairo.Context(s); c.set_antialias(cairo.ANTIALIAS_BEST); fn(c); s.flush()
    a=np.frombuffer(s.get_data(),'u1').reshape(h,s.get_stride(),)[:,:w*4].reshape(h,w,4).astype(float); al=a[...,3:]
    rgb=np.where(al>0,a[...,:3]*255/np.maximum(al,1),0)[...,::-1]
    return Image.fromarray(np.concatenate([np.clip(rgb,0,255),al],-1).round().astype('u1'),'RGBA')
def rgb(c,col,a=1): c.set_source_rgba(*[v/255 for v in col],a)
def rr(c,x,y,w,h,r):
    c.new_sub_path()
    for cx,cy,a in((x+w-r,y+r,-90),(x+w-r,y+h-r,0),(x+r,y+h-r,90),(x+r,y+r,180)): c.arc(cx,cy,r,math.radians(a),math.radians(a+90))
    c.close_path()
def panel(w,h,pressed=False,hero=False,r=18):
    def f(c):
        rr(c,1,1,w-2,h-2,r); rgb(c,(58,20,30) if pressed else PANEL,.94 if pressed else .86); c.fill_preserve()
        g=cairo.LinearGradient(0,0,0,h); t=RED if pressed else (150,156,166)
        g.add_color_stop_rgba(0,*[v/255 for v in t],.95 if pressed else .60); g.add_color_stop_rgba(1,*[v/255 for v in t],.8 if pressed else .14)
        c.set_source(g); c.set_line_width(2 if pressed else 1.5); c.stroke()
        if hero: rr(c,28,h-6,w-56,3,1.5); rgb(c,RED); c.fill()
    return surf(w,h,f)
# icons are drawn on a 48-unit grid, 2.6-unit rounded strokes
def icon(name,px,col=INK,accent=RED):
    def f(c):
        c.scale(px/48,px/48); c.set_line_width(2.6); c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_line_join(cairo.LINE_JOIN_ROUND); rgb(c,col)
        P=lambda *p:(c.move_to(*p[0]),[c.line_to(*q) for q in p[1:]]); A=lambda x,y,r,a=0,b=360:(c.new_sub_path(),c.arc(x,y,r,math.radians(a),math.radians(b)))
        ac=lambda:rgb(c,accent)
        if name=='carplay':
            A(24,24,19,42,318); c.stroke(); P((19,15),(34,24),(19,33)); c.close_path(); ac(); c.fill_preserve(); c.stroke()
        elif name=='auto': P((24,6),(41,40),(24,32),(7,40)); c.close_path(); c.stroke(); P((24,17),(24,25)); ac(); c.stroke()
        elif name=='phone':
            c.move_to(14,7); c.line_to(19,7); c.line_to(22,16); c.line_to(17.5,19.5); c.curve_to(19.5,24.5,23.5,28.5,28.5,30.5); c.line_to(32,26); c.line_to(41,29); c.line_to(41,34)
            c.curve_to(41,38,38,41,34,41); c.curve_to(19,40,8,29,7,14); c.curve_to(7,10,10,7,14,7); c.close_path(); c.stroke(); A(27,21,6,-80,-10); ac(); c.stroke(); A(27,21,13,-80,-10); c.stroke()
        elif name=='music': P((18,35),(18,11),(38,7),(38,31)); c.stroke(); A(13.5,35,4.5); A(33.5,31,4.5); ac(); c.fill()
        elif name=='usb':
            P((24,41),(24,8)); P((19.5,12.5),(24,7),(28.5,12.5)); P((24,34),(14,28),(14,22)); P((24,29),(34,23),(34,18)); c.stroke(); A(24,41,2.6); A(14,20,3); c.rectangle(31,12,6,6); ac(); c.fill()
        elif name=='sd': P((12,7),(29,7),(37,15),(37,41),(12,41)); c.close_path(); c.stroke(); P((18,13),(18,19)); P((23.5,13),(23.5,19)); P((29,15),(29,19)); ac(); c.stroke()
        elif name=='output': P((7,19),(14,19),(23,11),(23,37),(14,29),(7,29)); c.close_path(); c.stroke(); A(24,24,9,-45,45); ac(); c.stroke(); A(24,24,16,-45,45); c.stroke()
        elif name=='speaker': rr(c,11,5,26,38,5); c.stroke(); A(24,29,7); c.stroke(); A(24,14,2.6); A(24,29,2.4); ac(); c.fill()
        elif name=='rear': rr(c,6,13,27,22,4); c.stroke(); P((33,21),(42,15),(42,33),(33,27)); c.stroke(); A(19.5,24,4.5); ac(); c.fill()
        elif name=='link': rr(c,8,6,18,32,4); c.stroke(); rr(c,22,20,19,22,3.5); c.set_operator(cairo.OPERATOR_CLEAR); c.fill_preserve(); c.set_operator(cairo.OPERATOR_OVER); ac(); c.stroke()
        elif name=='dash': rr(c,6,12,36,24,5); c.stroke(); A(24,24,6.5); c.stroke(); A(24,24,2.4); A(36,18,1.8); ac(); c.fill()
        elif name=='sound':
            for x,y in((12,30),(24,16),(36,26)): rgb(c,col); P((x,8),(x,40)); c.stroke(); A(x,y,4.6); c.set_operator(cairo.OPERATOR_CLEAR); c.fill_preserve(); c.set_operator(cairo.OPERATOR_OVER); ac(); c.fill()
        elif name=='settings':
            n=8
            for k in range(n):
                a=2*math.pi*k/n
                for j,(d,r) in enumerate(((-.24,14),(-.17,19),(.17,19),(.24,14))): (c.move_to if k==0 and j==0 else c.line_to)(24+r*math.cos(a+d),24+r*math.sin(a+d))
            c.close_path(); c.stroke(); A(24,24,5.5); ac(); c.stroke()
        elif name in('mute','muted'):
            P((8,19),(15,19),(24,11),(24,37),(15,29),(8,29)); c.close_path(); c.stroke()
            if name=='muted': ac(); P((31,19),(41,29)); P((41,19),(31,29)); c.stroke()
            else: A(25,24,9,-45,45); c.stroke(); A(25,24,16,-45,45); c.stroke()
        elif name=='night': A(24,24,17,20,250); c.stroke(); c.save(); c.restore(); c.move_to(24+17*math.cos(math.radians(250)),24+17*math.sin(math.radians(250))); c.curve_to(14,22,26,36,24+17*math.cos(math.radians(20)),24+17*math.sin(math.radians(20))); c.stroke()
        elif name=='day':
            A(24,24,7.5); c.stroke()
            for k in range(8): a=math.pi*k/4; P((24+13*math.cos(a),24+13*math.sin(a)),(24+18*math.cos(a),24+18*math.sin(a)))
            ac(); c.stroke()
        elif name=='home': P((7,23),(24,8),(41,23)); P((12,20),(12,40),(36,40),(36,20)); c.stroke(); P((24,40),(24,30)); ac(); c.stroke()
        elif name=='back': P((17,11),(8,20),(17,29)); P((8,20),(30,20)); c.stroke(); A(30,29,9,-90,90); c.line_to(18,38); c.stroke()
        elif name=='bt': P((14,15),(33,33),(24,42),(24,6),(33,15),(14,33)); c.stroke()
    return surf(px,px,f)
def label(im,s,cx,y,px,w=500,col=INK):
    d=ImageDraw.Draw(im); f=font(px,w); t=Image.new('L',im.size,0); ImageDraw.Draw(t).text((cx,y),s,font=f,fill=255,anchor='mm'); o=Image.new('RGBA',im.size,col+(0,)); o.putalpha(t); im.alpha_composite(o)
def tile(w,h,ic,text,pressed=False,hero=False,ipx=None,iy=None,ty=None,px=20,sub=None):
    im=panel(w,h,pressed,hero); ipx=ipx or 64; i=icon(ic,ipx,accent=INK if pressed else RED); im.alpha_composite(i,((w-ipx)//2,iy)); label(im,text,w//2,ty,px,600 if hero else 500); 
    if sub: label(im,sub,w//2,ty+34,17,400,MUTE)
    return im
def pack(im): return (*im.size,zlib.compress(np.asarray(im.convert('RGBA'))[...,[2,1,0,3]].tobytes(),9))
def wallpaper(kind=0,noise=.7):
    y,x=np.mgrid[0:600,0:1024].astype(float); u=x/1023; v=y/599
    base=np.array([(17,18,21),(12,15,24),(20,14,17),(10,10,12),(22,24,28),(13,18,20),(16,17,20),(14,14,20),(9,10,13)][kind],float); hi=np.array([(52,55,62),(34,46,78),(74,26,38),(34,36,42),(70,73,80),(36,58,62),(62,40,46),(50,46,74),(44,48,58)][kind],float)
    g=np.exp(-(((u-.62)/.55)**2+((v-.12)/.5)**2)); im=base+(hi-base)*g[...,None]*.85
    # two brushed-metal light sweeps and a thin red horizon behind the dock
    for k,(off,a) in enumerate(((.10,9),(.34,6))):
        d=(v-(off+.55*(1-u)**2)); im+=(a*np.exp(-np.maximum(d,0)*7)*(d>0)*np.clip(d*400,0,1))[...,None]
    gl=np.exp(-((v-.885)/.028)**2)*np.exp(-((u-.5)/.36)**2); im+=gl[...,None]*np.array(RED)*.30
    im*=(1-.35*np.clip((np.hypot(u-.5,(v-.5)*.8)-.35)/.4,0,1))[...,None]
    im+=np.random.default_rng(5).normal(0,noise,(600,1024,1)); return Image.fromarray(np.clip(im,0,255).astype('u1'),'RGB')
