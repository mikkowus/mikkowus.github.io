B=https://sentinel-cogs.s3.us-west-2.amazonaws.com/sentinel-s2-l2a-cogs
get(){ # tile ym scene bands...
  t=$1; ym=$2; sc=$3; shift 3; d=data/raw/$sc; mkdir -p $d
  for b in "$@"; do [ -s $d/$b.tif ] || echo "$B/${t:0:2}/${t:2:1}/${t:3:2}/$ym/$sc/$b.tif $d/$b.tif"; done
}
{
get 18TVN 2026/11 S2B_18TVN_20261120_0_L2A B02 B03 B04 B08 B11 SCL
get 18TUN 2026/11 S2B_18TUN_20261120_0_L2A B02 B03 B04 B08 B11 SCL
get 18TVN 2026/8 S2A_18TVN_20260809_0_L2A B04 B08 SCL
get 18TUN 2026/8 S2A_18TUN_20260809_0_L2A B04 B08 SCL
} | xargs -P 6 -n 2 sh -c 'curl -s -f --retry 3 -o "$1" "$0" || echo FAIL $0'
