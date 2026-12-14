import rasterio,numpy as np
r=lambda n: rasterio.open(f'data/{n}.tif').read(1)
def refl(n):
    a=r(n).astype(np.float32);a[a==0]=np.nan;return a/10000
red,nir,swir=refl('nov_B04'),refl('nov_B08'),refl('nov_B11')
ndvi=(nir-red)/(nir+red);ndmi=(nir-swir)/(nir+swir)
wc=r('worldcover');scl=r('nov_SCL')
for name,m in [('tree',(wc==10)&np.isin(scl,[2,4,5])),('grass',(wc==30)&np.isin(scl,[4,5])),('crop',(wc==40)&np.isin(scl,[4,5])),('built',(wc==50)&np.isin(scl,[4,5]))]:
    v=ndmi[m];v=v[~np.isnan(v)]
    h,e=np.histogram(v,bins=16,range=(-0.4,0.6))
    print(name,' '.join(f'{x:.2f}:{c*100/len(v):.1f}' for x,c in zip(e[:-1],h)))
m=(wc==10)&np.isin(scl,[2,4,5])
H,xe,ye=np.histogram2d(ndvi[m],ndmi[m],bins=[np.arange(0.2,0.95,0.05),np.arange(-0.4,0.65,0.08)])
print('rows=ndvi, cols=ndmi', np.round(ye,2))
for i,row in enumerate(H): print(f'{xe[i]:.2f}',' '.join(f'{int(x/ m.sum()*1000):4d}' for x in row))
np.save('data/ndmi.npy',ndmi.astype(np.float32))
