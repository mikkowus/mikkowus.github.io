import numpy as np
from ept import EPT, box, gps_date
for name,sites in [("NY_FEMAR2_Central_3_2018",[(42.68,-75.83),(42.80,-76.0),(42.45,-76.1)]),("NY_FEMAR2_Central_5_2018",[(42.30,-76.0),(42.40,-75.95),(42.15,-76.3)])]:
    e=EPT(name)
    for la,lo in sites:
        p=e.points(*box(la,lo,100),maxdepth=9)
        if p is None: print(name,la,lo,'none');continue
        t=np.median(p['t']); print(name,la,lo,len(p['x']),gps_date(t).date(), 'cls',np.unique(p['cls'])[:8])
