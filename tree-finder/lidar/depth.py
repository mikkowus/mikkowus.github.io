import sys, time, numpy as np
from ept import EPT, box
e = EPT("NY_FingerLakes_1_2020")
x0,y0,x1,y1 = box(42.31934,-76.48053,300)
area=(x1-x0)*(y1-y0)*0.74**2
for d in range(8,15):
    t=time.time(); p=e.points(x0,y0,x1,y1,maxdepth=d)
    n=0 if p is None else len(p['x'])
    print(d, n, round(n/area,2), 'pts/m2', round(time.time()-t,1),'s', flush=True)
print(e.info['span'] if 'span' in e.info else '', e.bounds)
