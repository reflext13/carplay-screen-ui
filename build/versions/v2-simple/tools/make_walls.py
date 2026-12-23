"""Nine matching wallpapers in the stock slots: baseline JPEG 4:2:0, never larger than the file they replace."""
import os,sys
from theme import wallpaper
H=os.path.dirname(os.path.abspath(__file__)); R=H+'/../../analysis/rootfs/apps/WallPaper/'; O=sys.argv[1]+'/WallPaper/'; os.makedirs(O,exist_ok=True)
for n,k in {1:0,0:1,6:2,7:3,10:4,8:5,4:6,12:7,9:8}.items():
    cap=os.path.getsize(R+f'{n}.jpg'); done=False
    for noise in(.7,.35,0):
        for q in range(95,83,-1):
            wallpaper(k,noise).save(O+f'{n}.jpg',quality=q,subsampling=2)
            if os.path.getsize(O+f'{n}.jpg')<=cap: done=True; break
        if done: break
    assert done,n; print(n,cap,'->',os.path.getsize(O+f'{n}.jpg'),'q',q,'noise',noise)
