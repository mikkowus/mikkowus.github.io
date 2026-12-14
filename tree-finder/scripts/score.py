import rasterio,numpy as np
from scipy import ndimage as ndi
r=lambda n: rasterio.open(f'data/{n}.tif').read(1)
def refl(n):
    a=r(n).astype(np.float32);a[a==0]=np.nan;return a/10000
red,nir,swir=refl('nov_B04'),refl('nov_B08'),refl('nov_B11')
ndvi=(nir-red)/(nir+red);ndmi=(nir-swir)/(nir+swir)
s=0.5*(ndvi-0.45)/(0.78-0.45)+0.5*(ndmi+0.18)/(0.28+0.18)
grn=refl('nov_B03')
gate=np.clip((0.20-swir)/0.06,0,1)*np.clip((0.065-grn)/0.025,0,1)
s=np.clip(s,0,1)*np.nan_to_num(gate)
wc=r('worldcover');scl=r('nov_SCL')
valid=np.isin(scl,[2,4,5,7])&~np.isnan(s)
tree=(wc==10)
s[~valid]=0
np.save('data/score.npy',s.astype(np.float32))
np.save('data/valid.npy',valid);np.save('data/tree.npy',tree)
print('conifer px (s>0.55 & tree):',((s>0.55)&tree).sum(), 'of tree', tree.sum())
