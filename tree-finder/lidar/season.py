import sys, time, numpy as np
from ept import *
sites = {'plantation_danby':(42.31934,-76.48053),'deciduous':(42.399,-76.66),'flnf_patch':(42.45183,-76.80055)}
for proj in ['NY_FEMAR2_Central_5_2018','NY_FingerLakes_1_2020']:
    e = EPT(proj)
    for n,(lat,lon) in sites.items():
        t0=time.time()
        p = e.points(*box(lat,lon,50))
        if p is None: print(proj,n,'no points'); continue
        ts=np.percentile(p['t'],[1,50,99])
        a=(p['x'].max()-p['x'].min())*(p['y'].max()-p['y'].min())*np.cos(np.radians(lat))**2
        print(proj,n,len(p['x']),'pts', f"{len(p['x'])/a:.1f}/m2", 'dates',[gps_date(t).strftime('%Y-%m-%d') for t in ts], 'classes',np.unique(p['cls']).tolist(), f"{time.time()-t0:.0f}s")
