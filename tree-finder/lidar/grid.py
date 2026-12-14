import numpy as np
from scipy.interpolate import griddata
from scipy import ndimage
from ept import *
def rasterize(p, res=1.0):
    x0,y0=p['x'].min(),p['y'].min()
    # mercator -> metres scale
    import math
    k=math.cos(math.radians(42.4))
    X=(p['x']-x0)*k; Y=(p['y']-y0)*k
    W=int(X.max()/res)+1; H=int(Y.max()/res)+1
    ix=np.minimum((X/res).astype(int),W-1); iy=np.minimum((Y/res).astype(int),H-1)
    g=p['cls']==2
    # ground DTM
    gz=np.full((H,W),np.nan); 
    order=np.argsort(p['z'][g])[::-1]
    gz[iy[g][order],ix[g][order]]=p['z'][g][order]  # keeps min
    yy,xx=np.nonzero(~np.isnan(gz))
    gy,gx=np.mgrid[0:H,0:W]
    dtm=griddata((yy,xx),gz[yy,xx],(gy,gx),method='linear')
    nn=griddata((yy,xx),gz[yy,xx],(gy,gx),method='nearest')
    dtm=np.where(np.isnan(dtm),nn,dtm)
    hag=p['z']-dtm[iy,ix]
    first=p['rn']==1
    def agg(mask,val=None,fn='count'):
        a=np.zeros((H,W)); 
        if fn=='count': np.add.at(a,(iy[mask],ix[mask]),1)
        elif fn=='sum': np.add.at(a,(iy[mask],ix[mask]),val[mask])
        elif fn=='max':
            a[:]=0; np.maximum.at(a,(iy[mask],ix[mask]),val[mask])
        return a
    nf=agg(first); nfc=agg(first&(hag>2)); 
    chm=agg(np.ones_like(first),hag,'max')
    isum=agg(first&(hag>2),p['it'].astype(float),'sum')
    single=agg(first&(hag>2)&(p['nr']==1))
    # also all-return fractions
    na=agg(p['cls']!=7); nac=agg((p['cls']!=7)&(hag>2))
    return dict(nf=nf,nfc=nfc,chm=chm,isum=isum,single=single,na=na,nac=nac,hag=hag,ix=ix,iy=iy,H=H,W=W)
def smooth(a,s=1.5): return ndimage.uniform_filter(a,int(2*s+1))
