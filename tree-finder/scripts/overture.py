import requests,re,io,sys,json,pyarrow.parquet as pq,pyarrow as pa
from concurrent.futures import ThreadPoolExecutor
B="https://overturemaps-us-west-2.s3.us-west-2.amazonaws.com"
REL="release/2026-11-18.0"
S=requests.Session()
class RF(io.RawIOBase):
    def __init__(s,url):
        s.url=url;s.pos=0;s.size=int(S.head(url).headers["Content-Length"])
    def seekable(s):return True
    def readable(s):return True
    def tell(s):return s.pos
    def seek(s,o,w=0):
        s.pos={0:o,1:s.pos+o,2:s.size+o}[w];return s.pos
    def readinto(s,b):
        n=len(b)
        if s.pos>=s.size or n==0:return 0
        end=min(s.pos+n,s.size)-1
        for t in range(4):
            try:
                r=S.get(s.url,headers={"Range":f"bytes={s.pos}-{end}"},timeout=120);d=r.content;break
            except Exception as e:
                if t==3:raise
        b[:len(d)]=d;s.pos+=len(d);return len(d)
def keys(typ,theme):
    out=[];tok=None
    while True:
        p={"list-type":"2","prefix":f"{REL}/theme={theme}/type={typ}/"}
        if tok:p["continuation-token"]=tok
        t=S.get(B+"/",params=p).text
        out+=re.findall(r"<Key>([^<]*\.parquet)</Key>",t)
        m=re.search(r"<NextContinuationToken>([^<]*)<",t)
        if not m:break
        tok=m.group(1)
    return out
def scan(key,bb,cols):
    f=pq.ParquetFile(io.BufferedReader(RF(f"{B}/{key}"),buffer_size=1<<20))
    md=f.metadata;names=[md.schema.column(i).path for i in range(md.num_columns)]
    ix={n:names.index(n) for n in["bbox.xmin","bbox.xmax","bbox.ymin","bbox.ymax"]}
    rgs=[]
    for i in range(md.num_row_groups):
        rg=md.row_group(i);st={k:rg.column(v).statistics for k,v in ix.items()}
        if st["bbox.xmin"].min>bb[2] or st["bbox.xmax"].max<bb[0] or st["bbox.ymin"].min>bb[3] or st["bbox.ymax"].max<bb[1]:continue
        rgs.append(i)
    if not rgs:return None
    t=f.read_row_groups(rgs,columns=cols)
    bx=t.column("bbox").combine_chunks()
    import pyarrow.compute as pc
    m=pc.and_(pc.and_(pc.less_equal(bx.field("xmin"),bb[2]),pc.greater_equal(bx.field("xmax"),bb[0])),pc.and_(pc.less_equal(bx.field("ymin"),bb[3]),pc.greater_equal(bx.field("ymax"),bb[1])))
    return t.filter(m)
if __name__=="__main__":
    theme,typ,out=sys.argv[1:4];bb=[-77.13,41.99,-75.73,43.32]
    cols=sys.argv[4].split(",")
    ks=keys(typ,theme);print(len(ks),"files",file=sys.stderr)
    with ThreadPoolExecutor(8) as ex: res=[r for r in ex.map(lambda k:scan(k,bb,cols),ks) if r is not None]
    t=pa.concat_tables(res) if res else None
    print("rows",0 if t is None else t.num_rows,file=sys.stderr)
    pq.write_table(t,out)
