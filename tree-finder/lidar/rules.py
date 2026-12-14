import pickle, numpy as np
la,lo,h,F=pickle.load(open('/tmp/danby_feat.pkl','rb'))
def inb(a,b,c,d): return (lo>=a)&(lo<=b)&(la>=c)&(la<=d)
hard=inb(-76.48266,-76.48132,42.31729,42.31872)|inb(-76.48260,-76.48180,42.31872,42.3198)
con=inb(-76.48089,-76.48019,42.31897,42.31984)|inb(-76.47794,-76.47698,42.31817,42.31880)
R={'old bf>=.22':F['bf1']>=.22,
 'bf1>=.3':F['bf1']>=.3,
 'it1>=600':F['it1']>=600,
 'it1>=650 & bf1>=.25':(F['it1']>=650)&(F['bf1']>=.25),
 'sg1>=.08':F['sg1']>=.08,
 'sg1>=.08 & it1>=600':(F['sg1']>=.08)&(F['it1']>=600),
 'bf1>=.3 & sg1>=.05 & it1>=550':(F['bf1']>=.3)&(F['sg1']>=.05)&(F['it1']>=550),
 'score':(F['bf1']>=.25)&(F['it1']>=550)&(F['cv1']>=.6),
}
for n,m in R.items(): print(f'{n:34s} hard {m[hard].mean():.2f} ({m[hard].sum()})  con {m[con].mean():.2f} ({m[con].sum()})  total {m.sum()}')
# what do the hardwood keepers look like?
m=R['it1>=650 & bf1>=.25']&hard
print(np.c_[la[m],lo[m],h[m],F['bf1'][m],F['it1'][m]].round(5)[:15])
