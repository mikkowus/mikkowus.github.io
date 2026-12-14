import numpy as np
from ept import *; from grid import *
e=EPT('NY_FingerLakes_1_2020')
sites={'plantation_danby':(42.31934,-76.48053),'deciduous':(42.399,-76.66),'flnf_patch':(42.45183,-76.80055)}
for n,(lat,lon) in sites.items():
    p=e.points(*box(lat,lon,40))
    r=rasterize(p,2.0)
    hag=r['hag']; first=p['rn']==1; can=first&(hag>2)
    it=p['it'][can]
    print(f"{n:18s} cover(first>2m)={can.sum()/first.sum():.2f} allret>2m={((hag>2)&(p['cls']!=7)).sum()/(p['cls']!=7).sum():.2f} "
          f"chm_p90={np.percentile(hag[can],90):.1f} int_canopy_med={np.median(it):.0f} int_ground_med={np.median(p['it'][p['cls']==2]):.0f} "
          f"single_frac={np.mean(p['nr'][can]==1):.2f} meanNR={p['nr'][first].mean():.2f} lastret_ground_frac={np.mean((hag<0.5)[p['rn']==p['nr']]):.2f}")
