import rasterio,numpy as np,os,sys
from rasterio.warp import reproject,Resampling
from rasterio.transform import from_origin
X0,X1,Y0,Y1=339260,438780,4683350,4751560
W,H=(X1-X0)//10,(Y1-Y0)//10
T=from_origin(X0,Y1,10,10);CRS='EPSG:32618'
def mosaic(scenes,band,dtype=np.uint16,rs=Resampling.nearest):
    out=np.zeros((H,W),dtype)
    for sc in scenes:
        with rasterio.open(f'data/raw/{sc}/{band}.tif') as s:
            tmp=np.zeros((H,W),dtype)
            reproject(rasterio.band(s,1),tmp,dst_transform=T,dst_crs=CRS,resampling=rs,src_nodata=0,dst_nodata=0,num_threads=4)
        m=(out==0)&(tmp!=0);out[m]=tmp[m]
    return out
def save(a,name,dtype=None,nodata=None):
    with rasterio.open(f'data/{name}.tif','w',driver='GTiff',width=W,height=H,count=1,dtype=a.dtype,crs=CRS,transform=T,compress='deflate',tiled=True,nodata=nodata) as d: d.write(a,1)
if __name__=='__main__':
    nov=['S2B_18TVN_20261120_0_L2A','S2B_18TUN_20261120_0_L2A']
    aug=['S2A_18TVN_20260809_0_L2A','S2A_18TUN_20260809_0_L2A']
    for b in ['B02','B03','B04','B08','B11','SCL']:
        a=mosaic(nov,b);save(a,'nov_'+b,nodata=0);print('nov',b,'valid %.1f%%'%(100*(a>0).mean()),flush=True)
    for b in ['B04','B08','SCL']:
        a=mosaic(aug,b);save(a,'aug_'+b,nodata=0);print('aug',b,'valid %.1f%%'%(100*(a>0).mean()),flush=True)
    # WorldCover
    with rasterio.open('https://esa-worldcover.s3.eu-central-1.amazonaws.com/v200/2021/map/ESA_WorldCover_10m_2021_v200_N42W078_Map.tif') as s:
        tmp=np.zeros((H,W),np.uint8)
        reproject(rasterio.band(s,1),tmp,dst_transform=T,dst_crs=CRS,resampling=Resampling.nearest,num_threads=4)
    save(tmp,'worldcover',nodata=0);import collections;print('wc',collections.Counter(tmp[::10,::10].ravel().tolist()))
