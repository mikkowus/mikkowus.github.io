import numpy as np, math
from scipy.interpolate import griddata
from scipy import ndimage
def surfaces(p, res=1.0, lat=42.4):
    """Return per-cell canopy height and the share of laser pulses blocked above 1.5 m."""
    k=math.cos(math.radians(lat))
    keep=p['cls']!=7
    x=p['x'][keep]; y=p['y'][keep]; z=p['z'][keep]; rn=p['rn'][keep]; nr=p['nr'][keep]; cls=p['cls'][keep]
    x0,y0=x.min(),y.min()
    X=(x-x0)*k; Y=(y-y0)*k
    W=int(X.max()/res)+1; H=int(Y.max()/res)+1
    ix=np.minimum((X/res).astype(int),W-1); iy=np.minimum((Y/res).astype(int),H-1)
    g=cls==2
    gz=np.full((H,W),np.inf); np.minimum.at(gz,(iy[g],ix[g]),z[g])
    ok=np.isfinite(gz)
    yy,xx=np.nonzero(ok); gy,gx=np.mgrid[0:H,0:W]
    dtm=griddata((yy,xx),gz[yy,xx],(gy,gx),method='linear')
    nn=griddata((yy,xx),gz[yy,xx],(gy,gx),method='nearest')
    dtm=np.where(np.isnan(dtm),nn,dtm)
    hag=z-dtm[iy,ix]
    chm=np.zeros((H,W)); np.maximum.at(chm,(iy,ix),hag)
    last=rn==nr
    L=np.zeros((H,W)); np.add.at(L,(iy[last],ix[last]),1)
    B=np.zeros((H,W)); m=last&(hag>1.5); np.add.at(B,(iy[m],ix[m]),1)
    return dict(chm=chm,L=L,B=B,x0=x0,y0=y0,k=k,res=res,H=H,W=W,dtm=dtm)
def blocked(s, r=1):
    f=2*r+1
    L=ndimage.uniform_filter(s['L'],f); B=ndimage.uniform_filter(s['B'],f)
    return np.where(L>0, B/np.maximum(L,1e-9), 0)
