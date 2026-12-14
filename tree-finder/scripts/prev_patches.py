import json,math,numpy as np,sys
from PIL import Image,ImageDraw
rgb=np.load('data/merc_rgb.npy',mmap_mode='r');m=json.load(open('data/merc_meta.json'))
Z=13;N=2**Z*256
def px(lon,lat):
    x=(lon+180)/360*N;y=(1-math.log(math.tan(math.radians(lat))+1/math.cos(math.radians(lat)))/math.pi)/2*N
    return x-m['tx0']*256,y-m['ty0']*256
pf=json.load(open('web/data/patches.json'))['features']
def crop(name,lon,lat,half=350,sc=2):
    cx,cy=px(lon,lat);x0,y0=int(cx-half),int(cy-half)
    a=np.asarray(rgb[y0:y0+2*half,x0:x0+2*half]).astype(float)
    a=np.clip((a-0.012)/(0.16-0.012),0,1)**0.75
    im=Image.fromarray((a*255).astype('uint8')).resize((4*half*sc//2,4*half*sc//2),Image.NEAREST)
    d=ImageDraw.Draw(im);k=sc
    col={'high':(0,245,212),'medium':(0,200,255),'low':(255,80,80)}
    for f in pf:
        p=f['properties']
        if abs(p['lon']-lon)>0.15 or abs(p['lat']-lat)>0.1:continue
        g=f['geometry'];polys=[g['coordinates']] if g['type']=='Polygon' else g['coordinates']
        for poly in polys:
            ring=[((px(x,y)[0]-x0)*k,(px(x,y)[1]-y0)*k) for x,y in poly[0]]
            d.line(ring+[ring[0]],fill=col[p['conf']],width=2)
    im.save(f'check/patch_{name}.png')
import sys;[crop(a,float(b),float(c),half=250) for a,b,c in [x.split(",") for x in sys.argv[1:]]]
