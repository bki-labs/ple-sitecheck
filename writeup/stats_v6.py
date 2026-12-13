import csv,statistics as st,collections as C
R=[r for r in csv.DictReader(open('results_real.csv'))]
R1=[r for r in R if r['run'] in('r1-E','r1b-E')]
f=lambda r,k: float(r[k]) if r[k] not in('',None) else None
sc=[f(r,'score') for r in R1]; cost=[f(r,'cost_usd') for r in R1]
print('n',len(R1),'mean',round(sum(sc)/len(sc),4),'sum',round(sum(sc),3),'cost',round(sum(cost),2),'per task',round(sum(cost)/29,3),'per point',round(sum(cost)/sum(sc),2))
print('median score',st.median(sc),'zeros',sum(1 for s in sc if s==0),'>=0.5',sum(1 for s in sc if s>=0.5))
for k in ['agent_min','turns','model_calls','tok_in','tok_cached','tok_out','cost_usd']:
  v=[f(r,k) for r in R1]; print(k,'mean',round(st.mean(v),1),'median',st.median(v),'min',min(v),'max',max(v),'sum',round(sum(v)))
print('cached share',round(sum(f(r,'tok_cached') for r in R1)/sum(f(r,'tok_in') for r in R1),3))
P=(1.4,0.14,4.4)
ci=sum((f(r,'tok_in')-f(r,'tok_cached'))*P[0] for r in R1)/1e6; cc=sum(f(r,'tok_cached')*P[1] for r in R1)/1e6; co=sum(f(r,'tok_out')*P[2] for r in R1)/1e6
print('agent token cost uncached in/cached/out',round(ci,2),round(cc,2),round(co,2),'total',round(ci+cc+co,2))
by=C.defaultdict(list)
for r in R1: by[r['domain']].append(r)
for d,v in by.items(): print('DOM',d,len(v),round(st.mean(f(r,'score') for r in v),3),round(sum(f(r,'cost_usd') for r in v)/len(v),2))
by=C.defaultdict(list)
for r in R1: by[r['grading']].append(r)
for d,v in by.items(): print('GRAD',d,len(v),round(st.mean(f(r,'score') for r in v),3),round(sum(f(r,'cost_usd') for r in v)/len(v),2),'mean turns',round(st.mean(f(r,'turns') for r in v)),'mean min',round(st.mean(f(r,'agent_min') for r in v),1))
lost=C.defaultdict(float); cnt=C.Counter()
for r in R1: lost[r['category']]+=1-f(r,'score'); cnt[r['category']]+=1
tot=sum(lost.values()); print('LOST total',round(tot,2))
for k,v in sorted(lost.items(),key=lambda x:-x[1]): print('CAT',k,cnt[k],round(v,2),round(v/tot,3))
# buckets: cheap (<2$) vs expensive
for lo,hi in ((0,2),(2,100)):
  v=[r for r in R1 if lo<=f(r,'cost_usd')<hi]; print('cost bucket',lo,hi,len(v),round(st.mean(f(r,'score') for r in v),3),round(sum(f(r,'cost_usd') for r in v),2))
for lo,hi in ((0,100),(100,1000)):
  v=[r for r in R1 if lo<=f(r,'turns')<hi]; print('turn bucket',lo,hi,len(v),round(st.mean(f(r,'score') for r in v),3))
# latest harness per re-run task
last={}
for r in R:
  if r['run'] not in('r1-E','r1b-E','ab2-E','r2t-E') and r['score']!='': last[r['task']]=r
base={r['task']:r for r in R1}
d=0
for t,r in last.items():
  print('FIX',t,base[t]['score'],'->',r['score'],r['run'],'cost',base[t]['cost_usd'],'->',r['cost_usd']); d+=f(r,'score')-f(base[t],'score')
print('delta sum',round(d,3),'mixed mean',round((sum(sc)+d)/29,4),'n retried',len(last))
# best per task across all harness runs (upper bound)
best={t:max(f(r,'score') for r in R if r['task']==t and r['score']!='') for t in base}
print('best-of mean',round(sum(best.values())/29,4))
print('total all-run trial cost',round(sum(f(r,'cost_usd') for r in R),2))
print('runs >= 6h', max(f(r,'agent_min') for r in R))
