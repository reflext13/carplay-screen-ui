"""Builds the Nissan CarPlay icons and boot logo from the display's own files."""
import numpy as np
from PIL import Image, ImageFilter, ImageDraw
SS=4
src=Image.open('analysis/settings/stalogo.jpg').convert('RGB')
box=(362,160,664,424)
crop=src.crop(box); W,H=crop.size
a=np.asarray(crop).astype(float)
# smooth background model: fit a quadratic to the area well outside the emblem
yy,xx=np.mgrid[0:H,0:W]; X=(xx-W/2)/W; Y=(yy-H/2)/H
border=(xx<8)|(xx>W-9)|(yy<8)|(yy>H-9)|(((xx-W/2)**2+(yy-H/2)**2)>139**2)
A=np.stack([np.ones_like(X),X,Y,X*X,Y*Y,X*Y],-1)
bg=np.stack([(A@np.linalg.lstsq(A[border],a[...,c][border],rcond=None)[0]) for c in range(3)],-1)
diff=np.abs(a-bg).max(-1)
up=lambda im:im.resize((W*SS,H*SS),Image.LANCZOS)
D=np.asarray(up(Image.fromarray(np.clip(diff*4,0,255).astype('uint8'))))
like=Image.fromarray(np.where(D<14*4,255,0).astype('uint8'))
# only background connected to the outside or to the two half-moon holes
f=like.copy()
for seed in [(3,3),(W*SS-4,3),(3,H*SS-4),(W*SS-4,H*SS-4),(int(W*SS*.5),int(H*SS*.24)),(int(W*SS*.5),int(H*SS*.73))]:
    if f.getpixel(seed)==255: ImageDraw.floodfill(f,seed,128)
    else: print('seed not background',seed,f.getpixel(seed))
m=Image.fromarray(np.where(np.asarray(f)==128,0,255).astype('uint8'))
m=m.filter(ImageFilter.MedianFilter(9)).filter(ImageFilter.GaussianBlur(5)).point(lambda v:255 if v>150 else 0).filter(ImageFilter.MinFilter(5)).filter(ImageFilter.GaussianBlur(2))
em=up(crop).convert('RGBA'); em.putalpha(m)
bb=m.point(lambda v:255 if v>40 else 0).getbbox(); em=em.crop(bb); print('emblem',em.size[0]/SS,em.size[1]/SS)
def scaled(w):
    # resize premultiplied channels separately (PIL's RGBA resize would premultiply twice)
    h=round(em.size[1]*w/em.size[0]); p=np.asarray(em).astype('float32'); al=p[...,3:]/255
    ch=np.concatenate([p[...,:3]*al,p[...,3:]],-1)
    r=np.stack([np.asarray(Image.fromarray(ch[...,c]).resize((w,h),Image.LANCZOS)) for c in range(4)],-1).astype(float)
    r=np.clip(r,0,255); r[...,:3]=np.minimum(r[...,:3],r[...,3:]); return r
def grad(w,h,top,bot,glow,cx,cy,r):
    y,x=np.mgrid[0:h,0:w].astype(float); t=(y/(h-1))[...,None]
    g=np.array(top)*(1-t)+np.array(bot)*t
    d=np.exp(-(((x-cx)/r)**2+((y-cy)/(r*.8))**2))[...,None]
    return g+d*np.array(glow)
def paste(bgd,e,x,y):
    h,w=e.shape[:2]; al=e[...,3:]/255; bgd[y:y+h,x:x+w]=bgd[y:y+h,x:x+w]*(1-al)+e[...,:3]
def shadow(bgd,e,x,y,blur,dy,op):
    s=np.zeros(bgd.shape[:2]); h,w=e.shape[:2]; s[y+dy:y+dy+h,x:x+w]=e[...,3]
    s=np.asarray(Image.fromarray(s.astype('uint8')).filter(ImageFilter.GaussianBlur(blur))).astype(float)[...,None]/255*op
    bgd*=1-s
import zlib,struct
LIMIT={120:7373,180:9515,256:12318}   # bytes the stock icons occupy in flash
def png(ix,pal,tr):
    h,w=ix.shape; best=None; a=ix.astype(int)
    L=np.pad(a,((0,0),(1,0)))[:,:-1]; U=np.pad(a,((1,0),(0,0)))[:-1]
    C=np.pad(a,((1,0),(1,0)))[:-1,:-1]; p=L+U-C; pa,pb,pc=abs(p-L),abs(p-U),abs(p-C)
    P=np.where((pa<=pb)&(pa<=pc),L,np.where(pb<=pc,U,C))
    F=[(a-q)%256 for q in (0,L,U,(L+U)//2,P)]
    cost=np.stack([np.minimum(f,256-f).sum(1) for f in F])
    for ch in [cost.argmin(0)]+[np.full(h,k) for k in range(5)]:
        raw=b''.join(bytes([int(ch[y])])+F[ch[y]][y].astype('uint8').tobytes() for y in range(h))
        for st in (0,1,2):
            c=zlib.compressobj(9,8,15,9,st); z=c.compress(raw)+c.flush()
            if best is None or len(z)<len(best): best=z
    k=lambda t,d:struct.pack('>I',len(d))+t+d+struct.pack('>I',zlib.crc32(t+d))
    return b'\x89PNG\r\n\x1a\n'+k(b'IHDR',struct.pack('>IIBBBBB',w,h,8,3,0,0,0))+k(b'PLTE',pal.astype('uint8').tobytes())+k(b'tRNS',tr.astype('uint8').tobytes())+k(b'IDAT',best)+k(b'IEND',b'')
def save_icon(im,path,limit):
    a=np.asarray(im).astype(float); lum=a[...,:3].mean(-1); al=a[...,3]
    for step in np.arange(1.25,14,.25):
        lv=np.where(lum<90,np.round(lum),1000+np.round(lum/step)).astype(int); used=np.unique(lv[al>250])
        edge=(al<=250); q=np.round(al/17).astype(int); top=(np.mgrid[0:im.size[1],0:im.size[0]][0]<im.size[1]/2)
        keys=[(int(t),int(v)) for t in (0,1) for v in np.unique(q[edge&(top==bool(t))])]
        if len(used)+len(keys)>256: continue
        pal=np.zeros((len(keys)+len(used),3)); tr=np.full(len(keys),255.); ix=np.zeros(lum.shape,int)
        for n,(t,v) in enumerate(keys):
            s=edge&(top==bool(t))&(q==v); ix[s]=n; tr[n]=v*17
            r=(al>250)&(top==bool(t)); rows=np.where(s.any(1))[0]; pal[n]=np.median(a[rows][al[rows]>250][:,:3],0) if (al[rows]>250).any() else 0
        for n,u in enumerate(used):
            s=(al>250)&(lv==u); ix[s]=len(keys)+n; pal[len(keys)+n]=a[s][:,:3].mean(0)
        d=png(ix,np.clip(np.round(pal),0,255),tr)
        if len(d)<=limit: open(path,'wb').write(d); print(path,len(d),'of',limit,'grey step',step); return
    raise SystemExit('icon too large')
rng=np.random.default_rng(1)
for n in (120,180,256):
    b=grad(n,n,(74,78,86),(14,15,18),(0,0,0),n/2,n*.42,n*.5)
    w=round(n*.80); w+=(n-w)%2; e=scaled(w); x=(n-w)//2; y=(n-e.shape[0])//2
    shadow(b,e,x,y,n*.025,max(1,round(n*.015)),.55); paste(b,e,x,y)
    alpha=Image.open(f'analysis/rootfs/apps/CarPlay/icon_{n}x{n}.png').getchannel('A')   # same corner shape as stock
    im=Image.fromarray(np.clip(b+.5,0,255).astype('uint8')).convert('RGBA'); im.putalpha(alpha)
    save_icon(im,f'build/art/icon_{n}x{n}.png',LIMIT[n])
b=grad(1024,600,(9,10,12),(3,3,4),(40,43,49),512,290,330)
e=scaled(340); x=(1024-340)//2; y=(600-e.shape[0])//2-6
b+=rng.uniform(-.8,.8,b.shape[:2])[...,None]
shadow(b,e,x,y,14,10,.6); paste(b,e,x,y)
Image.fromarray(np.clip(b+.5,0,255).astype('uint8')).save('build/art/stalogo.jpg',quality=95,subsampling=0,progressive=False)
sheet=Image.new('RGB',(1024,900),(28,40,70)); sheet.paste(Image.open('build/art/stalogo.jpg'),(0,0)); px=30
for n in (256,180,120):
    i=Image.open(f'build/art/icon_{n}x{n}.png').convert('RGBA'); sheet.paste(i,(px,625),i); px+=n+40
o=Image.open('analysis/rootfs/apps/CarPlay/icon_180x180.png'); sheet.paste(o,(px+30,625),o); sheet.save('build/art/preview.png')
