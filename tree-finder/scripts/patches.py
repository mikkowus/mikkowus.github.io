# Outlines likely conifer patches on public land as tappable polygons -> web/data/patches.json
import json,numpy as np,rasterio.features as rf
from rasterio.transform import from_origin
from scipy import ndimage as ndi
from shapely.geometry import shape,mapping,Point
import warnings;warnings.filterwarnings('ignore')
from shapely.ops import transform as stransform
from pyproj import Transformer
toU=Transformer.from_crs('EPSG:4326','EPSG:32618',always_xy=True).transform
toG=Transformer.from_crs('EPSG:32618','EPSG:4326',always_xy=True).transform
X0,Y1=325000,4800000;T=from_origin(X0,Y1,10,10)
s=np.load('data/score.npy');tree=np.load('data/tree.npy');con=(s>0.5)&tree
H,W=con.shape
land=json.load(open('web/data/land.json'))['features']
PRI={'national':5,'state':4,'statepark':3,'local':2,'other':1}
order=sorted(range(len(land)),key=lambda i:PRI[land[i]['properties']['cat']])  # low priority first, high overwrites
lid=rf.rasterize([(stransform(toU,shape(land[i]['geometry'])),i+1) for i in order],out_shape=(H,W),transform=T,fill=0,dtype='int32')
pk=[(stransform(toU,shape(f['geometry'])),f) for f in json.load(open('web/data/parking.json'))['features']]
m=con&(lid>0)
m=ndi.binary_opening(m,structure=np.ones((2,2)))
lab,n=ndi.label(m,structure=np.ones((3,3)))
sizes=ndi.sum(np.ones_like(lab),lab,index=np.arange(1,n+1))
MINPX=21
keep=np.zeros(n+1,bool);keep[1:]=sizes>=MINPX
lab[~keep[lab]]=0
idx=np.nonzero(keep)[0]
meanS=ndi.mean(s,lab,index=idx)
print('patches',len(idx),'px',int(sizes[keep[1:]].sum()))
geoms={}
for g,v in rf.shapes(lab.astype('int32'),mask=lab>0,transform=T,connectivity=8):
    geoms.setdefault(int(v),[]).append(shape(g))
feats=[]
sl=ndi.find_objects(lab)
from shapely.ops import unary_union
for k,(l,ms) in enumerate(zip(idx,meanS)):
    gu=unary_union(geoms[int(l)])
    ac=gu.area/4046.86
    sm=gu.buffer(6,join_style=1).buffer(-6,join_style=1).simplify(8)
    if sm.is_empty: sm=gu
    c=gu.representative_point()
    q=sl[l-1];ids,cnt=np.unique(lid[q][lab[q]==l],return_counts=True)
    li=int(ids[np.argmax(cnt)])-1
    lp=land[li]['properties']
    d=min(((p.distance(c),f) for p,f in pk),key=lambda t:t[0])
    lon,lat=toG(c.x,c.y)
    if lat>42.64 and lon<-76.56: continue
    conf='high' if ms>=0.85 else ('medium' if ms>=0.7 else 'low')
    if conf=='low': continue
    feats.append({'type':'Feature','properties':{'ac':round(ac,1),'conf':conf,'land':lp['name'],'cat':lp['cat'],'lat':round(lat,5),'lon':round(lon,5),'pk_km':round(d[0]/1000,1),'pk_lat':d[1]['geometry']['coordinates'][1],'pk_lon':d[1]['geometry']['coordinates'][0]},
                  'geometry':stransform(toG,sm)})
def rnd(o):
    if isinstance(o,float):return round(o,5)
    if isinstance(o,(list,tuple)):return [rnd(x) for x in o]
    return o
for f in feats:
    g=mapping(f['geometry']);g['coordinates']=rnd(g['coordinates']);f['geometry']=g
feats.sort(key=lambda f:-f['properties']['ac'])
json.dump({'type':'FeatureCollection','features':feats},open('web/data/patches.json','w'),separators=(',',':'))
import collections
print(len(feats),collections.Counter(f['properties']['conf'] for f in feats),collections.Counter(f['properties']['cat'] for f in feats))
print('ac by cat',{c:round(sum(f['properties']['ac'] for f in feats if f['properties']['cat']==c)) for c in PRI})
print([ (f['properties']['land'],f['properties']['ac'],f['properties']['conf']) for f in feats[:8]])
