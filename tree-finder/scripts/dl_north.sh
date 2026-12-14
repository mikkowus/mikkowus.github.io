B=https://sentinel-cogs.s3.us-west-2.amazonaws.com/sentinel-s2-l2a-cogs
get(){ t=$1; ym=$2; sc=$3; shift 3; d=data/raw/$sc; mkdir -p $d
  for b in "$@"; do [ -s $d/$b.tif ] || echo "$B/${t:0:2}/${t:2:1}/${t:3:2}/$ym/$sc/$b.tif $d/$b.tif"; done; }
{
for s in S2C_18TVN_20261208_0_L2A S2C_18TVN_20261108_0_L2A; do
  t=${s:4:5}; ym=2026/$(echo ${s:14:2}|sed 's/^0//'); get $t $ym $s B02 B03 B04 B08 B11 SCL; done
} | xargs -P 6 -n 2 sh -c 'curl -s -f --retry 3 -o "$1" "$0" || echo FAIL $0'
