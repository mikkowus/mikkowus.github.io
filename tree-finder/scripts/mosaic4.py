import rasterio,numpy as np,collections
from rasterio.warp import reproject,Resampling
from rasterio.transform import from_origin
X0,X1,Y0,Y1=325000,438780,4652000,4800000
W,H=(X1-X0)//10,(Y1-Y0)//10
T=from_origin(X0,Y1,10,10);CRS='EPSG:32618'
def warp(path,dtype=np.uint16):
    tmp=np.zeros((H,W),dtype)
    with rasterio.open(path) as s:
        reproject(rasterio.band(s,1),tmp,dst_transform=T,dst_crs=CRS,resampling=Resampling.nearest,src_nodata=0,dst_nodata=0,num_threads=4)
    return tmp
def save(a,name,nodata=0):
    with rasterio.open(f'data/{name}.tif','w',driver='GTiff',width=W,height=H,count=1,dtype=a.dtype,crs=CRS,transform=T,compress='deflate',tiled=True,nodata=nodata) as d: d.write(a,1)
def build(prefix,scenes,bands):
    src=np.zeros((H,W),np.uint8)  # 0 = none, i+1 = scene i
    scls=[warp(f'data/raw/{s}/SCL.tif',np.uint8) for s in scenes]
    for good in ({4,5,6},{7,2},{11,1,3}):
        for i,scl in enumerate(scls):
            m=(src==0)&np.isin(scl,list(good));src[m]=i+1
    scl_out=np.zeros((H,W),np.uint8)
    for i,scl in enumerate(scls): scl_out[src==i+1]=scl[src==i+1]
    save(scl_out,prefix+'_SCL');save(src,prefix+'_src')
    print(prefix,'source pixels',{scenes[k-1] if k else 'none':round(v/src.size*100,1) for k,v in collections.Counter(src[::5,::5].ravel().tolist()).items()})
    print(prefix,'scl',sorted(collections.Counter(scl_out[::5,::5].ravel().tolist()).items()))
    for b in bands:
        out=np.zeros((H,W),np.uint16)
        for i,s in enumerate(scenes):
            m=src==i+1
            if m.any(): out[m]=warp(f'data/raw/{s}/{b}.tif')[m]
        save(out,f'{prefix}_{b}')
nov=['S2B_18TVN_20261120_0_L2A','S2C_18TVN_20261208_0_L2A','S2C_18TVN_20261108_0_L2A','S2B_18TUN_20261120_0_L2A','S2A_18TUN_20261117_0_L2A','S2A_18TUN_20261110_1_L2A','S2C_18TUN_20261108_0_L2A','S2B_18TUN_20261203_0_L2A','S2C_18TUN_20261208_0_L2A',
     'S2B_18TUM_20261120_0_L2A','S2B_18TVM_20261120_0_L2A','S2A_18TUM_20261110_1_L2A','S2A_18TUM_20261117_0_L2A','S2C_18TUM_20261208_0_L2A','S2C_18TVM_20261208_0_L2A']
aug=['S2A_18TVN_20260809_0_L2A','S2A_18TUN_20260809_0_L2A','S2B_18TUN_20260805_0_L2A','S2A_18TUN_20260822_1_L2A']
build('nov',nov,['B02','B03','B04','B08','B11'])
with rasterio.open('https://esa-worldcover.s3.eu-central-1.amazonaws.com/v200/2021/map/ESA_WorldCover_10m_2021_v200_N42W078_Map.tif') as s:
    tmp=np.zeros((H,W),np.uint8)
    reproject(rasterio.band(s,1),tmp,dst_transform=T,dst_crs=CRS,resampling=Resampling.nearest,num_threads=4)
save(tmp,'worldcover')
