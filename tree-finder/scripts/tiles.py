import numpy as np,rasterio,math,os,sys
from rasterio.warp import reproject,Resampling
from rasterio.transform import from_origin
from scipy import ndimage as ndi
from PIL import Image
R=6378137.0;ORIG=math.pi*R
Z=13;TS=256;res=2*ORIG/(TS*2**Z)
def lonlat2px(lon,lat,z):
    n=TS*2**z;x=(lon+180)/360*n
    y=(1-math.log(math.tan(math.radians(lat))+1/math.cos(math.radians(lat)))/math.pi)/2*n;return x,y
W0,E0,S0,N0=-77.12,-75.74,42.0,43.31
tx0=int(lonlat2px(W0,N0,Z)[0]//TS);tx1=int(lonlat2px(E0,S0,Z)[0]//TS)
ty0=int(lonlat2px(W0,N0,Z)[1]//TS);ty1=int(lonlat2px(E0,S0,Z)[1]//TS)
nx,ny=tx1-tx0+1,ty1-ty0+1;W,H=nx*TS,ny*TS
T=from_origin(-ORIG+tx0*TS*res,ORIG-ty0*TS*res,res,res)
print('z13 tiles',nx,ny,'px',W,H,flush=True)
UT=from_origin(325000,4800000,10,10)
def warp(arr,rs,dtype=np.float32,nod=np.nan):
    out=np.full((H,W),nod,dtype)
    reproject(arr,out,src_transform=UT,src_crs='EPSG:32618',dst_transform=T,dst_crs='EPSG:3857',resampling=rs,src_nodata=nod,dst_nodata=nod,num_threads=4)
    return out
# satellite
def refl(b):
    a=rasterio.open(f'data/nov_{b}.tif').read(1).astype(np.float32);a[a==0]=np.nan;return a/10000
rgb=np.dstack([warp(refl(b),Resampling.average) for b in ['B04','B03','B02']])
# conifer density
con=np.load('data/conifer_mask.npy').astype(np.float32)
valid=np.load('data/valid.npy')
dens=ndi.gaussian_filter(con,2.0);dens[~valid]=np.nan
d13=warp(dens,Resampling.average)
# drop the cloudy north-west corner (north of Seneca Army Depot), where no clear leaf-off scene exists
xs=T.c+res*(np.arange(W)+.5);ys=T.f-res*(np.arange(H)+.5)
lon=np.degrees(xs/R);lat=np.degrees(2*np.arctan(np.exp(ys/R))-np.pi/2)
cut=((lat[:,None]>42.64)&(lon[None,:]<-76.56))|(lon[None,:]<-77.1)|(lat[:,None]<42.02)|(lat[:,None]>43.30)
rgb[cut]=np.nan;d13[cut]=np.nan
np.save('data/merc_rgb.npy',rgb.astype(np.float16));np.save('data/merc_dens.npy',d13.astype(np.float16))
meta=dict(tx0=tx0,ty0=ty0,nx=nx,ny=ny);import json;json.dump(meta,open('data/merc_meta.json','w'))
print('done',np.nanmax(d13),np.nanmean(d13))
