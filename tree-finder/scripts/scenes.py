import requests,re,json,sys
B="https://sentinel-cogs.s3.us-west-2.amazonaws.com/"
def lst(pref):
    r=requests.get(B,params={"list-type":"2","prefix":pref,"delimiter":"/"},timeout=60)
    return re.findall(r"<Prefix>([^<]*)</Prefix>",r.text)[1:]
tile=sys.argv[1]; z,b,sq=tile[:2],tile[2],tile[3:]
for ym in sys.argv[2:]:
    for p in lst(f"sentinel-s2-l2a-cogs/{z}/{b}/{sq}/{ym}/"):
        name=p.rstrip("/").split("/")[-1]
        try:
            j=requests.get(B+p+name+".json",timeout=60).json()
            pr=j["properties"]
            print(name, "cloud=%.1f"%pr.get("eo:cloud_cover",-1), "snow=%.1f"%pr.get("s2:snow_ice_percentage",-1), "nodata=%.1f"%pr.get("s2:nodata_pixel_percentage",-1), "veg=%.1f"%pr.get("s2:vegetation_percentage",-1))
        except Exception as e: print(name,"ERR",e)
