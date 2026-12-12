import csv, sys, os, statistics, random
from collections import defaultdict, Counter
D=sys.argv[1]
def rd(n):
    with open(os.path.join(D,n), newline='', encoding='utf-8') as f: return list(csv.DictReader(f))
comm={c['community_id']:c for c in rd('communities.csv')}
vis={v['visit_id']:v for v in rd('gas_visits.csv')}
tests=rd('gas_tests.csv'); tr={t['visit_id']:t for t in rd('gas_treatment.csv')}
runs=rd('gas_poct_runs.csv')

print("="*72); print("21. SILVER ASK: STAGGERED PoCT ROLLOUT, DiD (communities get PoCT at different times)"); print("="*72)
started={cid:c['poct_start_date'] for cid,c in comm.items() if c['poct_start_date']}
never=[cid for cid,c in comm.items() if not c['poct_start_date']]
print(f"  communities WITH a rollout date: {len(started)}   never: {len(never)}")
print(f"  rollout dates span {min(started.values())} .. {max(started.values())}")
# unit of analysis: visit with a days_to_treatment
rows=[]
for t in tests:
    v=vis.get(t['visit_id']); g=tr.get(t['visit_id'])
    if not v or not g or not g['days_to_treatment']: continue
    cid=v['community_id']; d=v['visit_date']
    post = 1 if (cid in started and d>=started[cid]) else 0
    rows.append((cid, d, post, cid in started, int(g['days_to_treatment'])))
treat_pre=[r[4] for r in rows if r[3] and not r[2]]
treat_post=[r[4] for r in rows if r[3] and r[2]]
ctrl=[r[4] for r in rows if not r[3]]
print(f"\n  rollout communities, BEFORE their own start: n={len(treat_pre):<5} mean days_to_tx={statistics.mean(treat_pre):.3f}")
print(f"  rollout communities, AFTER  their own start: n={len(treat_post):<5} mean days_to_tx={statistics.mean(treat_post):.3f}")
print(f"  never-PoCT communities (all months)        : n={len(ctrl):<5} mean days_to_tx={statistics.mean(ctrl):.3f}")
# proper DiD using same calendar months for controls
months_pre=set(r[1][:7] for r in rows if r[3] and not r[2]); months_post=set(r[1][:7] for r in rows if r[3] and r[2])
cpre=[r[4] for r in rows if not r[3] and r[1][:7] in months_pre]
cpost=[r[4] for r in rows if not r[3] and r[1][:7] in months_post]
did=(statistics.mean(treat_post)-statistics.mean(treat_pre))-(statistics.mean(cpost)-statistics.mean(cpre))
rnd=random.Random(5); b=[]
def bs(L,k=2000):
    return [L[rnd.randrange(len(L))] for _ in range(min(len(L),k))]
for _ in range(400):
    a1,a2,c1,c2=bs(treat_pre),bs(treat_post),bs(cpre),bs(cpost)
    b.append((statistics.mean(a2)-statistics.mean(a1))-(statistics.mean(c2)-statistics.mean(c1)))
b.sort(); lo,hi=b[int(.025*len(b))],b[int(.975*len(b))]
print(f"\n  DiD on days-to-treatment = {did:+.3f} days  95%CI[{lo:+.3f},{hi:+.3f}]  {'ROBUST' if lo*hi>0 else 'crosses zero'}")
print(f"  (controls restricted to the same calendar months: pre n={len(cpre)}, post n={len(cpost)})")

print("\n  -- same-day treatment share, the cleaner Bronze/Silver metric --")
def sd(L): return sum(1 for x in L if x==0)/len(L)*100
print(f"     rollout pre  {sd(treat_pre):5.1f}%   rollout post {sd(treat_post):5.1f}%   controls {sd(ctrl):5.1f}%")

print("\n"+"="*72); print("22. WET SEASON (the prompt says account for it)"); print("="*72)
bym=defaultdict(lambda:[0,0])
for t in tests:
    v=vis.get(t['visit_id'])
    if not v: continue
    m=v['visit_date'][5:7]
    a=bym[m]; a[1]+=1
    r=t['result_2_if_repeat'] or t['result_1']
    if r=='Strep A detected': a[0]+=1
print("  month : tests  positivity")
for m in sorted(bym):
    p,n=bym[m]; print(f"    {m}  : {n:<6} {p/n*100:5.1f}%")
wet=[m for m in ('11','12','01','02','03','04')]
wp=sum(bym[m][0] for m in wet); wn=sum(bym[m][1] for m in wet)
dp=sum(bym[m][0] for m in bym if m not in wet); dn=sum(bym[m][1] for m in bym if m not in wet)
print(f"  wet (Nov-Apr): {wp}/{wn} = {wp/wn*100:.1f}%    dry (May-Oct): {dp}/{dn} = {dp/dn*100:.1f}%")
import math
se=math.sqrt(wp/wn*(1-wp/wn)/wn + dp/dn*(1-dp/dn)/dn)
diff=wp/wn-dp/dn
print(f"  difference = {diff*100:+.1f}pp  95%CI[{(diff-1.96*se)*100:+.1f},{(diff+1.96*se)*100:+.1f}]  -> {'REAL seasonality' if abs(diff)>1.96*se else 'no seasonality encoded'}")

print("\n"+"="*72); print("23. SILVER ASK: SITES GOING QUIET  (community x month testing vs own history)"); print("="*72)
cm=defaultdict(int); active=defaultdict(set)
for t in tests:
    v=vis.get(t['visit_id'])
    if not v: continue
    cm[(v['community_id'],v['visit_date'][:7])]+=1
    active[v['community_id']].add(v['visit_date'][:7])
allm=sorted({k[1] for k in cm})
flags=[]
for cid,ms in active.items():
    if len(ms)<6: continue
    series=[cm.get((cid,m),0) for m in allm if m>=min(ms) and m<=max(ms)]
    med=statistics.median(series)
    if med<3: continue
    for m in sorted(ms|{x for x in allm if min(ms)<=x<=max(ms)}):
        v=cm.get((cid,m),0)
        if med>=3 and v<=med*0.4:
            flags.append((cid, comm.get(cid,{}).get('community_name','?'), m, v, med))
flags.sort(key=lambda r:(r[0],r[2]))
print(f"  rule: month volume <= 40% of that community's median month (median >= 3 tests). Flags: {len(flags)}")
print(f"  {'community':<22} {'month':<9} {'tests':>6} {'expected':>9}")
for cid,nm,m,v,med in flags[:14]:
    print(f"  {nm[:21]:<22} {m:<9} {v:>6} {med:>9.0f}")
if len(flags)>14: print(f"  ... and {len(flags)-14} more")

print("\n"+"="*72); print("24. SILVER ASK: WEEKS THAT CANNOT BE TRUSTED (analyser failures by community-month)"); print("="*72)
bad=lambda r: r['interpretation'] in ('Invalid','Indeterminate','Aborted')
cw=defaultdict(lambda:[0,0])
for r in runs:
    a=cw[(r['clinic_name'], r['analysis_datetime_utc'][:7])]; a[1]+=1; a[0]+= 1 if bad(r) else 0
base=sum(1 for r in runs if bad(r))/len(runs)
def binp(b,n,p):
    return sum(math.comb(n,k)*p**k*(1-p)**(n-k) for k in range(b,n+1))
alerts=[(binp(b,n,base),k,b,n) for k,(b,n) in cw.items() if n>=8 and b/n>base]
alerts.sort()
m=len(alerts)
print(f"  baseline failure rate {base*100:.1f}%. clinic-months with n>=8 and above-baseline failures: {m}")
print(f"  {'clinic-month':<34} {'fail':>8} {'p':>8} {'p x '+str(m):>9}")
for p,k,b,n in alerts[:8]:
    print(f"  {(k[0][:22]+' '+k[1]):<34} {str(b)+'/'+str(n):>8} {p:>8.3f} {min(1,p*m):>9.2f}")
surv=[a for a in alerts if a[0]*m<0.05]
print(f"  -> clinic-months surviving Bonferroni correction: {len(surv)}")
print("     (so 'this clinic had a bad month' is also, almost always, noise)")
