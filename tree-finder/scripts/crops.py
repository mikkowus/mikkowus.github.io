import rasterio,numpy as np,sys
from pyproj import Transformer
from PIL import Image,ImageDraw
tr=Transformer.from_crs('EPSG:4326','EPSG:32618',always_xy=True)
X0,Y1=339260,4751560
R={b:rasterio.open(f'data/nov_{b}.tif') for b in ['B04','B03','B02']}
A={b:rasterio.open(f'data/aug_{b}.tif') for b in ['B04','B08']}
s=np.load('data/score.npy',mmap_mode='r');tree=np.load('data/tree.npy',mmap_mode='r')
def crop(name,lat,lon,km=3):
    x,y=tr.transform(lon,lat);c=int((x-X0)/10);rr=int((Y1-y)/10);h=int(km*50)
    sl=(slice(rr-h,rr+h),slice(c-h,c+h))
    rgb=np.dstack([R[b].read(1)[sl] for b in ['B04','B03','B02']]).astype(np.float32)/10000
    rgb=np.clip(rgb/0.12,0,1)**0.8*255
    sc=s[sl];t=tree[sl]
    heat=np.zeros(sc.shape+(3,));heat[...,0]=np.clip(sc*2,0,1)*255;heat[...,1]=np.clip(sc*2-1,0,1)*255;heat[...,2]=t*60
    over=rgb.copy();m=(sc>0.55)&t;over[m]=[255,40,200]
    im=np.concatenate([rgb,heat,over],1).astype(np.uint8)
    img=Image.fromarray(im).resize((im.shape[1]*2,im.shape[0]*2),Image.NEAREST)
    ImageDraw.Draw(img).text((5,5),name,fill=(255,255,0))
    img.save(f'check/{name}.png');print(name,img.size)
for a in sys.argv[1:]:
    n,la,lo=a.split(',');crop(n,float(la),float(lo))
