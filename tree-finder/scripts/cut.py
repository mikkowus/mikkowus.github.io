import numpy as np,json,os,warnings
from concurrent.futures import ThreadPoolExecutor
EX=ThreadPoolExecutor(4);FUT=[]
from PIL import Image
warnings.filterwarnings('ignore')
m=json.load(open('data/merc_meta.json'));TS=256
rgb=np.load('data/merc_rgb.npy').astype(np.float32);den=np.load('data/merc_dens.npy').astype(np.float32)
ZMIN=9;F=2**(13-ZMIN)
px0=(m['tx0']%F);py0=(m['ty0']%F)
tx1=m['tx0']+m['nx'];ty1=m['ty0']+m['ny']
nx=-(-(tx1-(m['tx0']-px0))//F)*F;ny=-(-(ty1-(m['ty0']-py0))//F)*F
def pad(a):
    out=np.full((ny*TS,nx*TS)+a.shape[2:],np.nan,np.float32)
    out[py0*TS:py0*TS+a.shape[0],px0*TS:px0*TS+a.shape[1]]=a;return out
rgb=pad(rgb);den=pad(den);ox,oy=m['tx0']-px0,m['ty0']-py0
LO,HI=0.012,0.16
# ramp for heat
stops=np.array([[0.0,0x5b,0x2a,0x86,0],[0.13,0x5b,0x2a,0x86,0],[0.2,0x8e,0x2c,0x8c,140],[0.35,0xe8,0x55,0x3b,200],[0.6,0xff,0xa4,0x1b,225],[0.85,0xff,0xe9,0x5c,240],[1.0,0xff,0xf7,0xb0,245]],np.float32)
def heat(d):
    d=np.nan_to_num(d,nan=0)
    return np.dstack([np.interp(d,stops[:,0],stops[:,i]) for i in range(1,5)]).astype(np.uint8)
def sat(a):
    valid=~np.isnan(a[...,0])
    x=np.clip((np.nan_to_num(a)-LO)/(HI-LO),0,1)**0.75
    g=x.mean(2,keepdims=True);x=np.clip(g+(x-g)*1.12,0,1)
    out=np.dstack([(x*255).astype(np.uint8),(valid*255).astype(np.uint8)]);return out
counts={}
os.makedirs('web/tiles',exist_ok=True)
for z in range(13,ZMIN-1,-1):
    k=2**(13-z);zox,zoy=ox//k,oy//k
    S=sat(rgb);Hh=heat(den)
    for ty in range(S.shape[0]//TS):
        for tx in range(S.shape[1]//TS):
            sl=(slice(ty*TS,(ty+1)*TS),slice(tx*TS,(tx+1)*TS))
            s=S[sl]
            if s[...,3].max()>0:
                p=f'web/tiles/sat/{z}/{zox+tx}';os.makedirs(p,exist_ok=True)
                FUT.append(EX.submit(Image.fromarray(s.copy(),'RGBA').save,f'{p}/{zoy+ty}.webp',quality=72,method=4));counts[('sat',z)]=counts.get(('sat',z),0)+1
            h=Hh[sl]
            if h[...,3].max()>0:
                p=f'web/tiles/con/{z}/{zox+tx}';os.makedirs(p,exist_ok=True)
                FUT.append(EX.submit(Image.fromarray(h.copy(),'RGBA').save,f'{p}/{zoy+ty}.webp',quality=80,method=4));counts[('con',z)]=counts.get(('con',z),0)+1
    if z>ZMIN:
        rgb=np.nanmean(rgb.reshape(rgb.shape[0]//2,2,rgb.shape[1]//2,2,3),axis=(1,3))
        den=np.nanmean(den.reshape(den.shape[0]//2,2,den.shape[1]//2,2),axis=(1,3))
[f.result() for f in FUT];print(counts);json.dump({'zmin':ZMIN,'zmax':13},open('web/tiles/meta.json','w'))
