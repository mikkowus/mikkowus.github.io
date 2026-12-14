# Packs web/tiles/{lay}/{z}/{x}/{y}.webp into web/tp/{lay}-{z}-{bx}-{by}.json bundles of base64 strings keyed "x/y".
import os,json,glob,base64,collections
root='web/tiles';out='web/tp';os.makedirs(out,exist_ok=True)
for f in glob.glob(out+'/*'):os.remove(f)
groups=collections.defaultdict(dict);idx={}
for p in sorted(glob.glob(root+'/*/*/*/*.webp')):
    lay,z,x,y=p[len(root)+1:-5].split('/');z,x,y=int(z),int(x),int(y)
    k=4 if z>=12 else 64
    name=f'{lay}-{z}-{x//k}-{y//k}'
    groups[name][f'{x}/{y}']=base64.b64encode(open(p,'rb').read()).decode()
for name,d in groups.items():
    json.dump(d,open(f'{out}/{name}.json','w'),separators=(',',':'))
json.dump({'bundles':sorted(groups)},open(f'{out}/index.json','w'))
print(len(groups),'bundles',sum(len(d) for d in groups.values()),'tiles')
