import pyarrow.parquet as pq,json,numpy as np,rasterio
from shapely import wkb
from shapely.geometry import mapping,box,shape
from shapely.ops import transform as stransform, unary_union
from shapely.strtree import STRtree
from pyproj import Transformer
import rasterio.features as rf
from rasterio.transform import from_origin
from shapely.geometry import Polygon
BB=Polygon([(-77.1,42.02),(-75.74,42.02),(-75.74,43.30),(-76.56,43.30),(-76.56,42.64),(-77.1,42.64)])
toU=Transformer.from_crs('EPSG:4326','EPSG:32618',always_xy=True).transform
def rnd(g,n=5):
    return json.loads(json.dumps(mapping(g)),parse_float=lambda x:round(float(x),n))
def write(name,feats):
    fc={'type':'FeatureCollection','features':feats}
    s=json.dumps(fc,separators=(',',':'))
    open(f'web/data/{name}.json','w').write(s);print(name,len(feats),'features',len(s)//1024,'KB')
# ---------- public land
lu=pq.read_table('data/land_use.parquet').to_pylist()
def cat(r):
    st=dict(r['source_tags'] or []);pt=st.get('protection_title','');op=(st.get('operator','')+' '+st.get('owner','')).strip();own=st.get('ownership','')
    n=(r['names'] or {}).get('primary') or ''
    if r['class'] in('marina','playground','pitch','camp_site','industrial','commercial','school'):return None
    if 'Landfill' in n or 'Cemetery' in n or 'at the Fair' in n or r['class']=='cemetery':return None
    if 'Army Corps' in op:return 'other'
    if pt=='National Forest':return 'national'
    if pt=='State Park' or 'Parks, Recreation' in op:return 'statepark'
    if own=='state' or 'DEC' in op or 'Department of Environmental' in op or pt in('State Forest','Wildlife Management Area','Unique Area','Multiple Use Area'):
        if 'University' in op or 'SUNY' in op:return 'other'
        if pt in('Waterway Access','Leased Access','Fishing Access'):return None
        return 'state'
    if any(w in op for w in('County','City of','Town of','Village of','Village','Town ')):
        return 'local'
    if r['subtype']=='protected' and r['class'] in('nature_reserve','protected','forest','species_management_area','protected_landscape_seascape'):
        return 'other'
    return None
feats=[];geoms=[]
for r in lu:
    c=cat(r)
    if not c:continue
    g=wkb.loads(r['geometry'])
    if g.geom_type not in('Polygon','MultiPolygon'):continue
    g=g.intersection(BB)
    if g.is_empty:continue
    gu=stransform(toU,g);ha=gu.area/1e4
    if c=='local' and ha<4:continue
    if c=='other' and ha<2:continue
    st=dict(r['source_tags'] or [])
    opn=st.get('operator','')
    n=(r['names'] or {}).get('primary') or (opn+' land' if opn else None) or {'national':'National forest','state':'State land','statepark':'State park','local':'Local public land','other':'Protected land'}[c]
    feats.append({'type':'Feature','properties':{'name':n,'cat':c,'type':st.get('protection_title') or r['class'].replace('_',' '),'op':st.get('operator',''),'ha':round(ha,1)},'geometry':g.simplify(0.00008,preserve_topology=True)})
    geoms.append(gu)
# conifer stats per polygon
s=np.load('data/score.npy',mmap_mode='r');tree=np.load('data/tree.npy',mmap_mode='r')
X0,Y1=325000,4800000;T=from_origin(X0,Y1,10,10);H,W=s.shape
con=(np.asarray(s)>0.5)&np.asarray(tree)
np.save('data/conifer_mask.npy',con)
for f,gu in zip(feats,geoms):
    minx,miny,maxx,maxy=gu.bounds
    c0=max(0,int((minx-X0)//10));c1=min(W,int((maxx-X0)//10)+1);r0=max(0,int((Y1-maxy)//10));r1=min(H,int((Y1-miny)//10)+1)
    if c1<=c0 or r1<=r0: f['properties']['conifer_ac']=0;continue
    sub=from_origin(X0+c0*10,Y1-r0*10,10,10)
    m=rf.rasterize([gu],out_shape=(r1-r0,c1-c0),transform=sub,fill=0,default_value=1,dtype='uint8').astype(bool)
    px=int((con[r0:r1,c0:c1]&m).sum());tot=int(m.sum())
    f['properties']['conifer_ac']=round(px*100/4046.86)
    f['properties']['conifer_pct']=round(100*px/max(tot,1))
for f in feats:f['geometry']=rnd(f['geometry'])
feats.sort(key=lambda f:-f['properties']['ha'])
write('land',feats)
landU=unary_union(geoms);landU_buf=landU.buffer(150)
land4326=unary_union([shape(f['geometry']) for f in feats]).buffer(0.002)
# ---------- trails & roads
sg=pq.read_table('data/segments.parquet').to_pylist()
trails=[];roads=[]
RC={'motorway':1,'trunk':1,'primary':2,'secondary':2,'tertiary':3,'unclassified':4,'residential':4}
for r in sg:
    if r['subtype']!='road':continue
    g=wkb.loads(r['geometry']).intersection(BB)
    if g.is_empty:continue
    n=(r['names'] or {}).get('primary') or ''
    if r['class'] in('path','track','bridleway','footway','cycleway'):
        if not g.intersects(land4326):continue
        trails.append({'type':'Feature','properties':{'name':n,'k':r['class']},'geometry':rnd(g.simplify(0.00003),5)})
    elif r['class'] in RC:
        roads.append({'type':'Feature','properties':{'name':n,'r':RC[r['class']]},'geometry':rnd(g.simplify(0.00005),5)})
write('trails',trails)
from shapely.ops import linemerge
from collections import defaultdict
grp=defaultdict(list)
for f in roads:
    gg=shape(f['geometry']);grp[(f['properties']['name'],f['properties']['r'])].extend(list(gg.geoms) if gg.geom_type=='MultiLineString' else [gg])
write('roads',[{'type':'Feature','properties':{'name':n,'r':r},'geometry':rnd(linemerge(ls))} for (n,r),ls in grp.items()])
# ---------- parking
inf=pq.read_table('data/infra.parquet').to_pylist()
park=[]
for r in inf:
    if r['class']!='parking':continue
    g=wkb.loads(r['geometry']);p=g.representative_point() if g.geom_type!='Point' else g
    if not BB.contains(p) or not p.within(land4326):continue
    st=dict(r['source_tags'] or [])
    if st.get('access') in('private','no','customers'):continue
    n=(r['names'] or {}).get('primary') or ''
    park.append({'type':'Feature','properties':{'name':n},'geometry':rnd(p,5)})
write('parking',park)
# ---------- towns
dv=pq.read_table('data/division.parquet').to_pylist();towns=[]
for r in dv:
    if r['subtype']!='locality':continue
    g=wkb.loads(r['geometry'])
    if g.geom_type!='Point' or not BB.contains(g):continue
    rank={'city':1,'town':2,'village':2,'hamlet':3}.get(r['class'],3)
    towns.append({'type':'Feature','properties':{'name':r['names']['primary'],'rank':rank},'geometry':rnd(g,4)})
write('towns',towns)
