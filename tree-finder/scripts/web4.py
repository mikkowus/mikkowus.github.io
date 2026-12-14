# Repackages web/data for the v4 page: label points for public land, a small patch-point file
# loaded first, patch outlines loaded when zoomed in, roads split by class, and a search index of named trails.
import json,math,collections
from shapely.geometry import shape,Point,mapping
from shapely.ops import transform as stransform,polylabel,unary_union
from pyproj import Transformer
toU=Transformer.from_crs('EPSG:4326','EPSG:32618',always_xy=True).transform
toG=Transformer.from_crs('EPSG:32618','EPSG:4326',always_xy=True).transform
D='web/data/'
def rnd(o,n=5):
    if isinstance(o,float):return round(o,n)
    if isinstance(o,(list,tuple)):return [rnd(x,n) for x in o]
    return o
land=json.load(open(D+'land.json'))
LF=land['features'];LU=[stransform(toU,shape(f['geometry'])) for f in LF]
for i,(f,g) in enumerate(zip(LF,LU)):
    big=max(g.geoms,key=lambda p:p.area) if g.geom_type=='MultiPolygon' else g
    lp=polylabel(big,tolerance=15)
    lon,lat=toG(lp.x,lp.y)
    b=stransform(toG,g).bounds
    f['properties'].update(id=i,lx=round(lon,5),ly=round(lat,5),bb=[round(v,5) for v in b])
# patches: points + outlines, each tied to its land by index
pf=json.load(open(D+'patches.json'))['features']
byname=collections.defaultdict(list)
for i,f in enumerate(LF):byname[f['properties']['name']].append(i)
CONF={'high':2,'medium':1,'low':0}
pts=[];polys=[];cnt=collections.Counter()
for k,f in enumerate(pf):
    p=f['properties'];c=Point(toU(p['lon'],p['lat']))
    cands=byname[p['land']]
    li=min(cands,key=lambda i:LU[i].distance(c)) if cands else min(range(len(LF)),key=lambda i:LU[i].distance(c))
    cnt[li]+=1
    pts.append([p['lat'],p['lon'],p['ac'],CONF[p['conf']],li,p['pk_km'],round(p['pk_lat'],5),round(p['pk_lon'],5)])
    g=f['geometry'];polys.append({'type':'Feature','properties':{'i':k},'geometry':{'type':g['type'],'coordinates':rnd(g['coordinates'],5)}})
for i,f in enumerate(LF):f['properties']['np']=cnt[i]
json.dump(land,open(D+'land.json','w'),separators=(',',':'))
json.dump({'fields':['lat','lon','ac','conf','land','pk_km','pk_lat','pk_lon'],'d':pts},open(D+'patchpts.json','w'),separators=(',',':'))
json.dump({'type':'FeatureCollection','features':polys},open(D+'patchpoly.json','w'),separators=(',',':'))
# roads split
r=json.load(open(D+'roads.json'))['features']
for nm,sel in [('roads_major',lambda x:x<=3),('roads_minor',lambda x:x==4)]:
    json.dump({'type':'FeatureCollection','features':[f for f in r if sel(f['properties']['r'])]},open(D+nm+'.json','w'),separators=(',',':'))
# named trails grouped by name and nearness (2 km), for search
t=json.load(open(D+'trails.json'))['features']
groups=collections.defaultdict(list)
for f in t:
    n=f['properties']['name'].strip()
    if n:groups[n].append(f)
out=[]
for n,fs in groups.items():
    gs=[(stransform(toU,shape(f['geometry'])),f['properties']['k']) for f in fs]
    clusters=[]
    for g,k in gs:
        hit=[c for c in clusters if c['g'].distance(g)<2000]
        nc={'g':unary_union([g]+[c['g'] for c in hit]),'k':collections.Counter([k])}
        for c in hit:nc['k']+=c['k'];clusters.remove(c)
        clusters.append(nc)
    for c in clusters:
        b=stransform(toG,c['g']).bounds
        out.append([n,c['k'].most_common(1)[0][0],*[round(v,5) for v in b],round(c['g'].length/1609.34,1)])
out.sort(key=lambda x:-x[-1])
json.dump({'fields':['name','kind','w','s','e','n','mi'],'d':out},open(D+'trailsearch.json','w'),separators=(',',':'))
print('land',len(LF),'patches',len(pts),'trail entries',len(out),out[:3])
# small roads split into 0.2 degree squares (data/rm/{i}_{j}.json, i from lon -77.2, j from lat 41.9), loaded by view
import os,glob as _g
CW=0.2;os.makedirs(D+'rm',exist_ok=True)
for f_ in _g.glob(D+'rm/*.json'):os.remove(f_)
cells=collections.defaultdict(list)
for f in json.load(open(D+'roads_minor.json'))['features']:
    g=f['geometry'];parts=[g['coordinates']] if g['type']=='LineString' else g['coordinates']
    for c in parts:
        x=sum(p[0] for p in c)/len(c);y=sum(p[1] for p in c)/len(c)
        cells[(int((x+77.2)//CW),int((y-41.9)//CW))].append({'type':'Feature','properties':f['properties'],'geometry':{'type':'LineString','coordinates':c}})
for i in range(int((-75.6+77.2)/CW)+1):
    for j in range(int((43.4-41.9)/CW)+1):
        json.dump({'type':'FeatureCollection','features':cells.get((i,j),[])},open(D+f'rm/{i}_{j}.json','w'),separators=(',',':'))
print('minor road squares',len(cells),'largest',max(len(v) for v in cells.values()))
