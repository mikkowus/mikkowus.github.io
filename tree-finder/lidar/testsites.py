import json, numpy as np, pickle
from ept import *; from trees import *
e=EPT('NY_FingerLakes_1_2020')
sites={'danby':(42.31934,-76.48053),'decid':(42.399,-76.66),'flnf':(42.45183,-76.80055)}
feats=[]
for n,(lat,lon) in sites.items():
    p=e.points(*box(lat,lon,300))
    t,info=find_trees(p,lat)
    print(n,'peaks',info['all_peaks'],'evergreen',len(t),'xmas-size(1.5-4.5m)',int(((t[:,2]>=1.5)&(t[:,2]<4.5)).sum()))
    np.save(f'/tmp/trees_{n}.npy',t)
