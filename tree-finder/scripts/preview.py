import json,math,os,sys
from PIL import Image,ImageDraw
z=int(sys.argv[1]);lat,lon=float(sys.argv[2]),float(sys.argv[3]);n=int(sys.argv[4]);out=sys.argv[5]
def px(lo,la):
    N=256*2**z;return (lo+180)/360*N,(1-math.log(math.tan(math.radians(la))+1/math.cos(math.radians(la)))/math.pi)/2*N
cx,cy=px(lon,lat);tx0,ty0=int(cx//256)-n//2,int(cy//256)-n//3
W,H=n*256,(2*n//3)*256
img=Image.new('RGBA',(W,H),(26,42,34,255))
for lay in ['sat','con']:
    for i in range(n):
        for j in range(2*n//3):
            p=f'web/tiles/{lay}/{z}/{tx0+i}/{ty0+j}.webp'
            if os.path.exists(p):
                t=Image.open(p).convert('RGBA')
                if lay=='con':
                    a=t.getchannel('A').point(lambda v:int(v*.85));t.putalpha(a)
                img.alpha_composite(t,(i*256,j*256))
d=ImageDraw.Draw(img)
col={'national':'#33d17a','state':'#4aa3ff','statepark':'#ff6fb5','local':'#f2f2f2','other':'#9aa6a0'}
for f in json.load(open('web/data/land.json'))['features']:
    g=f['geometry'];polys=g['coordinates'] if g['type']=='MultiPolygon' else [g['coordinates']]
    for poly in polys:
        for ring in poly:
            d.line([(px(x,y)[0]-tx0*256,px(x,y)[1]-ty0*256) for x,y in ring],fill=col[f['properties']['cat']],width=2)
for f in json.load(open('web/data/parking.json'))['features']:
    x,y=px(*f['geometry']['coordinates']);x-=tx0*256;y-=ty0*256;d.rectangle([x-6,y-6,x+6,y+6],fill='#1565c0',outline='white')
img.convert('RGB').save(out);print(img.size)
