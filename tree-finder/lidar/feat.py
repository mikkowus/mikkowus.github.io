"""Per-peak features for evergreen vs bare hardwood, checked on hand-picked areas of the leaf-off photo."""
import numpy as np, math, pickle, sys
from scipy import ndimage
from scipy.interpolate import griddata
from ept import *
def grids(p, lat, res=1.0):
    k=math.cos(math.radians(lat)); keep=p['cls']!=7
    x,y,z,rn,nr,cls,it=[p[n][keep] for n in ('x','y','z','rn','nr','cls','it')]
    x0,y0=x.min(),y.min(); X=(x-x0)*k; Y=(y-y0)*k
    W=int(X.max()/res)+1; H=int(Y.max()/res)+1
    ix=np.minimum((X/res).astype(int),W-1); iy=np.minimum((Y/res).astype(int),H-1)
    g=cls==2; gz=np.full((H,W),np.inf); np.minimum.at(gz,(iy[g],ix[g]),z[g])
    yy,xx=np.nonzero(np.isfinite(gz)); gy,gx=np.mgrid[0:H,0:W]
    dtm=griddata((yy,xx),gz[yy,xx],(gy,gx),method='linear'); nn=griddata((yy,xx),gz[yy,xx],(gy,gx),method='nearest')
    dtm=np.where(np.isnan(dtm),nn,dtm); hag=z-dtm[iy,ix]
    chm=np.zeros((H,W)); np.maximum.at(chm,(iy,ix),hag)
    def cnt(m):
        a=np.zeros((H,W)); np.add.at(a,(iy[m],ix[m]),1); return a
    last=rn==nr; first=rn==1; can=hag>2
    G=dict(chm=chm,L=cnt(last),B=cnt(last&(hag>1.5)),F=cnt(first&can),S=cnt((nr==1)&can),
           A=cnt(can),N=cnt(np.ones_like(can)))
    I=np.zeros((H,W)); np.add.at(I,(iy[first&can],ix[first&can]),it[first&can]); G['I']=I
    G.update(x0=x0,y0=y0,k=k,H=H,W=W)
    return G
def peaks(G, hmin=1.5):
    chm_s=ndimage.gaussian_filter(G['chm'],0.8); pk=np.zeros_like(chm_s,bool)
    for h0,h1,w in [(hmin,6,3),(6,15,5),(15,60,7)]:
        mx=ndimage.maximum_filter(chm_s,w); pk|=(chm_s==mx)&(chm_s>=h0)&(chm_s<h1)
    iy,ix=np.nonzero(pk); h=G['chm'][iy,ix]
    F={}
    for r in (1,2):
        f=2*r+1; U={n:ndimage.uniform_filter(G[n],f)*f*f for n in ('L','B','F','S','A','N','I')}
        F[f'bf{r}']=U['B'][iy,ix]/np.maximum(U['L'][iy,ix],1)
        F[f'sg{r}']=U['S'][iy,ix]/np.maximum(U['F'][iy,ix],1)
        F[f'it{r}']=U['I'][iy,ix]/np.maximum(U['F'][iy,ix],1)
        F[f'cv{r}']=U['A'][iy,ix]/np.maximum(U['N'][iy,ix],1)
        F[f'nF{r}']=U['F'][iy,ix]
    k=G['k']; xm=G['x0']+(ix+.5)/k; ym=G['y0']+(iy+.5)/k
    lon=xm/6378137*180/math.pi; la=np.degrees(2*np.arctan(np.exp(ym/6378137))-math.pi/2)
    return la,lon,h,F
if __name__=='__main__':
    e=EPT('NY_FingerLakes_1_2020'); lat,lon=42.31934,-76.48053
    p=e.points(*box(lat,lon,300)); G=grids(p,lat); la,lo,h,F=peaks(G)
    pickle.dump((la,lo,h,F),open('/tmp/danby_feat.pkl','wb'))
    def inb(a,b,c,d): return (lo>=a)&(lo<=b)&(la>=c)&(la<=d)
    hard=inb(-76.48266,-76.48132,42.31729,42.31872)|inb(-76.48260,-76.48180,42.31872,42.3198)
    con=inb(-76.48089,-76.48019,42.31897,42.31984)|inb(-76.47794,-76.47698,42.31817,42.31880)
    print('n hard',hard.sum(),'con',con.sum())
    for n,v in F.items():
        q=lambda m:np.percentile(v[m],[10,50,90]).round(2)
        print(n,'hard',q(hard),'con',q(con))
