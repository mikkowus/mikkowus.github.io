import json,glob,math,os
os.chdir('/tmp/lid')
def ll(x,y): return (x/6378137*180/math.pi, math.degrees(2*math.atan(math.exp(y/6378137))-math.pi/2))
for f in sorted(glob.glob('*.ept.json')):
    p=f[:-9]
    try: e=json.load(open(f))
    except Exception as ex: print(p,'bad',open(f).read()[:80]); continue
    b=e['boundsConforming']; a=ll(b[0],b[1]); c=ll(b[3],b[4])
    area=(b[3]-b[0])*(b[4]-b[1])*math.cos(math.radians((a[1]+c[1])/2))**2
    print(f"{p:28s} pts {e['points']/1e9:6.2f}e9  lon {a[0]:.2f}..{c[0]:.2f} lat {a[1]:.2f}..{c[1]:.2f}  ~{e['points']/area:.1f} pts/m2(bbox)")
