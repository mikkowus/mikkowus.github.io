import sys, numpy as np, pickle
from PIL import Image
from ept import *; from evg import *
lat,lon,half,name=float(sys.argv[1]),float(sys.argv[2]),float(sys.argv[3]),sys.argv[4]
e=EPT(sys.argv[5] if len(sys.argv)>5 else 'NY_FingerLakes_1_2020')
p=e.points(*box(lat,lon,half))
s=surfaces(p); bf=blocked(s)
chm=ndimage.maximum_filter(s['chm'],3)
pickle.dump(dict(s=s,bf=bf),open(f'/tmp/{name}.pkl','wb'))
# image: gray = canopy height, green = blocked share
h=np.clip(chm/25,0,1)
r=(h*170).astype(np.uint8); gch=(np.clip(h*170+bf*400,0,255)).astype(np.uint8); b=(h*170).astype(np.uint8)
ev=(bf>0.25)&(chm>1.5)
r[ev]=0; b[ev]=0; gch[ev]=np.clip(120+chm[ev]*5,0,255)
img=np.dstack([r,gch,b])[::-1]
Image.fromarray(img).save(f'/tmp/{name}.png')
print(name, s['H'],s['W'], 'evergreen share', ev.mean().round(3), 'bf pct', np.percentile(bf[chm>3],[10,50,90]).round(2))
