"""Nine matching satin wallpapers in the stock slots: baseline JPEG, never larger than the file they replace."""
import os,sys
import numpy as np
from PIL import Image
from kit import satin
H=os.path.dirname(os.path.abspath(__file__)); R=H+'/../../analysis/rootfs/apps/WallPaper/'; O=sys.argv[1]+'/WallPaper/'; os.makedirs(O,exist_ok=True)
C=(214,10,54); V={1:(((13,14,18),(62,67,79)),C,.10,0),0:(((9,13,24),(40,60,98)),(40,120,230),.10,1),6:(((20,9,13),(92,30,44)),(240,30,70),.3,2),7:(((8,8,10),(34,36,42)),(120,126,138),.2,3),10:(((20,21,25),(92,97,108)),(200,206,216),.4,4),8:(((8,17,19),(36,72,78)),(30,190,190),.1,5),4:(((18,15,13),(84,70,58)),(224,150,80),.2,1),12:(((13,11,22),(58,50,94)),(130,80,230),.2,2),9:(((7,7,9),(30,32,38)),C,.5,5)}
def one(x):
    n,(t,g,gx,s)=x; cap=os.path.getsize(R+f'{n}.jpg'); a=satin(1024,600,tint=t,glow=g,gx=gx,seed=s,edge=.36,amt=.75); y,xx=np.mgrid[0:600,0:1024]; a*=(1-.30*np.clip((np.hypot(xx/1023-.5,(y/599-.5)*.8)-.35)/.4,0,1))[...,None]
    # best quality that fits: a little grain hides banding, but only while quality stays high
    import io
    def enc(noise,q):
        im=Image.fromarray(np.clip(a+np.random.default_rng(5).normal(0,noise,(600,1024,1)),0,255).round().astype('u1'),'RGB'); f=io.BytesIO(); im.save(f,'JPEG',quality=q,subsampling=2); return f.getvalue()
    for noise,lo in((.9,88),(.5,88),(.25,86),(0,40)):
        if len(enc(noise,lo))>cap: continue
        q=lo
        while q<95 and len(enc(noise,q+1))<=cap: q+=1
        open(O+f'{n}.jpg','wb').write(enc(noise,q)); return n,cap,len(enc(noise,q)),q,noise
    raise RuntimeError(f'{n} too big')
if __name__=='__main__':
    from multiprocessing import Pool
    with Pool(4) as p: [print(r) for r in p.map(one,V.items())]
