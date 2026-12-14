import rasterio,numpy as np
r=lambda n: rasterio.open(f'data/{n}.tif').read(1)
def refl(n):
    a=r(n).astype(np.float32);v=a>0;a=a/10000;a[~v]=np.nan;return a
red,nir,swir,grn,blu=refl('nov_B04'),refl('nov_B08'),refl('nov_B11'),refl('nov_B03'),refl('nov_B02')
ndvi=(nir-red)/(nir+red)
ared,anir=refl('aug_B04'),refl('aug_B08');andvi=(anir-ared)/(anir+ared)
wc=r('worldcover');scl=r('nov_SCL')
tree=(wc==10)
np.save('data/ndvi_nov.npy',ndvi.astype(np.float16));np.save('data/ndvi_aug.npy',andvi.astype(np.float16))
for name,m in [('tree',tree&np.isin(scl,[4,5])),('grass',(wc==30)&np.isin(scl,[4,5])),('crop',(wc==40)&np.isin(scl,[4,5])),('tree_shadow',tree&(scl==2))]:
    v=ndvi[m];v=v[~np.isnan(v)]
    h,e=np.histogram(v,bins=20,range=(-0.1,0.9))
    print(name,len(v),' '.join(f'{x:.2f}:{c*100/len(v):.1f}' for x,c in zip(e[:-1],h)))
    for nm,arr in [('nir',nir),('swir',swir),('red',red),('andvi',andvi)]:
        q=arr[m];q=q[~np.isnan(q)];print('   ',nm,np.round(np.percentile(q,[5,25,50,75,95]),3))
