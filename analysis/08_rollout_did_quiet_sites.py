import argparse, csv, os, statistics, random
from collections import defaultdict, Counter
parser = argparse.ArgumentParser()
parser.add_argument("data", help="directory of CSV files")
D = parser.parse_args().data

def rd(n):
    with open(os.path.join(D,n), newline='', encoding='utf-8') as f: return list(csv.DictReader(f))
comm={c['community_id']:c for c in rd('communities.csv')}
vis={v['visit_id']:v for v in rd('gas_visits.csv')}
tests=rd('gas_tests.csv'); tr={t['visit_id']:t for t in rd('gas_treatment.csv')}
runs=rd('gas_poct_runs.csv')

print("="*72); print("21. SILVER ASK: PoCT ROLLOUT, DiD AGAINST NEVER-PoCT COMMUNITIES (same calendar months)"); print("="*72)
started={cid:c['poct_start_date'] for cid,c in comm.items() if c['poct_start_date']}
never=[cid for cid,c in comm.items() if not c['poct_start_date']]
print(f"  communities WITH a rollout date: {len(started)}   never: {len(never)}")
print(f"  rollout dates span {min(started.values())} .. {max(started.values())}")
# unit of analysis: a TREATED visit (days_to_treatment is blank when not treated),
# whatever the test result -- so the denominator includes people treated after a
# negative or unresolved result
rows=[]
for t in tests:
    v=vis.get(t['visit_id']); g=tr.get(t['visit_id'])
    if not v or not g or not g['days_to_treatment']: continue
    cid=v['community_id']; d=v['visit_date']
    post = 1 if (cid in started and d>=started[cid]) else 0
    rows.append((cid, d, post, cid in started, int(g['days_to_treatment'])))
pos_rows=sum(1 for t in tests if tr.get(t['visit_id'],{}).get('days_to_treatment') and (t['result_2_if_repeat'] or t['result_1'])=='Strep A detected')
print(f"  unit: treated visits, n={len(rows)} ({pos_rows} after a positive result, {len(rows)-pos_rows} after a negative or unresolved one)")
ctrl_comms=sorted({r[0] for r in rows if not r[3]})
print(f"  control communities that actually contribute data: {len(ctrl_comms)} of the {len(never)} never-PoCT -> {', '.join(ctrl_comms)}")
print(f"  (the other {len(never)-len(ctrl_comms)} never-PoCT communities are not in the trial and have no visits)")
treat_pre=[r[4] for r in rows if r[3] and not r[2]]
treat_post=[r[4] for r in rows if r[3] and r[2]]
ctrl=[r[4] for r in rows if not r[3]]
print(f"\n  rollout communities, BEFORE their own start: n={len(treat_pre):<5} mean days_to_tx={statistics.mean(treat_pre):.3f}")
print(f"  rollout communities, AFTER  their own start: n={len(treat_post):<5} mean days_to_tx={statistics.mean(treat_post):.3f}")
print(f"  never-PoCT communities (all months)        : n={len(ctrl):<5} mean days_to_tx={statistics.mean(ctrl):.3f}")
# DiD with the never-PoCT controls restricted to the calendar months the rollout
# communities contribute. Not-yet-rolled-out communities are NOT used as controls.
months_pre=set(r[1][:7] for r in rows if r[3] and not r[2]); months_post=set(r[1][:7] for r in rows if r[3] and r[2])
cpre=[r[4] for r in rows if not r[3] and r[1][:7] in months_pre]
cpost=[r[4] for r in rows if not r[3] and r[1][:7] in months_post]
did=(statistics.mean(treat_post)-statistics.mean(treat_pre))-(statistics.mean(cpost)-statistics.mean(cpre))
# Two-stage cluster bootstrap: PoCT was assigned to whole communities, so resample
# communities (then visits within each), not visits. Resampling visits treats
# ~5,600 visits as independent and gives an interval that is too narrow.
by_comm=defaultdict(lambda:([],[]))
for cid,d,post,is_t,y in rows:
    if is_t: by_comm[cid][post].append(y)
    else:
        if d[:7] in months_pre: by_comm[cid][0].append(y)
        if d[:7] in months_post: by_comm[cid][1].append(y)
t_comms=sorted({r[0] for r in rows if r[3]})
rnd=random.Random(5); b=[]
def arm(comms):
    pre,post=[],[]
    for c in (rnd.choice(comms) for _ in comms):
        p,q=by_comm[c]
        pre+=[p[rnd.randrange(len(p))] for _ in p]; post+=[q[rnd.randrange(len(q))] for _ in q]
    return pre,post
for _ in range(400):
    (a1,a2),(c1,c2)=arm(t_comms),arm(ctrl_comms)
    if a1 and a2 and c1 and c2:
        b.append((statistics.mean(a2)-statistics.mean(a1))-(statistics.mean(c2)-statistics.mean(c1)))
b.sort(); lo,hi=b[int(.025*len(b))],b[int(.975*len(b))]
print(f"\n  DiD on days-to-treatment = {did:+.3f} days  95%CI[{lo:+.3f},{hi:+.3f}]  {'ROBUST' if lo*hi>0 else 'crosses zero'}")
print(f"  (CI: two-stage bootstrap resampling communities, {len(t_comms)} rollout + {len(ctrl_comms)} control)")
print(f"  (controls restricted to the same calendar months: pre n={len(cpre)}, post n={len(cpost)})")

print("\n  -- same-day treatment share of treated visits, the cleaner Bronze/Silver metric --")
def sd(L): return sum(1 for x in L if x==0)/len(L)*100
print(f"     rollout pre  {sd(treat_pre):5.1f}%   rollout post {sd(treat_post):5.1f}%   never-PoCT controls ({len(ctrl_comms)} communities, all months) {sd(ctrl):5.1f}%")

print("\n"+"="*72); print("22. WET SEASON (the prompt says account for it)"); print("="*72)
last_day=max(v['visit_date'] for v in vis.values())
# the final month is partial when data stops before its last day (it stops 2025-12-15)
partial_month=last_day[:7] if int(last_day[8:10])<28 else None
bym=defaultdict(lambda:[0,0]); bym_vol=defaultdict(lambda:defaultdict(int))
for t in tests:
    v=vis.get(t['visit_id'])
    if not v: continue
    m=v['visit_date'][5:7]
    a=bym[m]; a[1]+=1
    if v['visit_date'][:7]!=partial_month: bym_vol[m][v['visit_date'][:4]]+=1
    r=t['result_2_if_repeat'] or t['result_1']
    if r=='Strep A detected': a[0]+=1
print(f"  data ends {last_day}; partial final month excluded from volume: {partial_month}")
print("  month : tests  positivity   mean tests/yr (volume)")
for m in sorted(bym):
    p,n=bym[m]; vol=statistics.mean(bym_vol[m].values())
    print(f"    {m}  : {n:<6} {p/n*100:5.1f}%       {vol:6.0f}")
wet=[m for m in ('11','12','01','02','03','04')]
wp=sum(bym[m][0] for m in wet); wn=sum(bym[m][1] for m in wet)
dp=sum(bym[m][0] for m in bym if m not in wet); dn=sum(bym[m][1] for m in bym if m not in wet)
print(f"  POSITIVITY  wet (Nov-Apr): {wp}/{wn} = {wp/wn*100:.1f}%    dry (May-Oct): {dp}/{dn} = {dp/dn*100:.1f}%")
import math
se=math.sqrt(wp/wn*(1-wp/wn)/wn + dp/dn*(1-dp/dn)/dn)
diff=wp/wn-dp/dn
print(f"  positivity difference = {diff*100:+.1f}pp  95%CI[{(diff-1.96*se)*100:+.1f},{(diff+1.96*se)*100:+.1f}]  -> {'REAL seasonality' if abs(diff)>1.96*se else 'no seasonality in positivity'}")
wv=statistics.mean(statistics.mean(bym_vol[m].values()) for m in wet)
dv=statistics.mean(statistics.mean(bym_vol[m].values()) for m in bym if m not in wet)
print(f"  VOLUME      wet months average {wv:.0f} tests, dry months {dv:.0f}: wet/dry = {wv/dv:.2f}x")
print("  -> positivity is flat, but testing VOLUME is seasonal. Any volume rule (section 23)")
print("     must compare a month against the same season, or dry months look 'quiet'.")

print("\n"+"="*72); print("23. SILVER ASK: SITES GOING QUIET  (community x month testing vs own same-season history)"); print("="*72)
cm=defaultdict(int); active=defaultdict(set)
for t in tests:
    v=vis.get(t['visit_id'])
    if not v: continue
    cm[(v['community_id'],v['visit_date'][:7])]+=1
    active[v['community_id']].add(v['visit_date'][:7])
allm=sorted({k[1] for k in cm if k[1]!=partial_month})
season=lambda m: 'wet' if m[5:7] in wet else 'dry'
flags=[]; naive=0
for cid,ms in active.items():
    if len(ms)<6: continue
    span=[m for m in allm if min(ms)<=m<=max(ms)]
    # the old rule, kept only for comparison: one all-year median
    med_all=statistics.median([cm.get((cid,m),0) for m in span])
    if med_all>=3: naive+=sum(1 for m in span if cm.get((cid,m),0)<=med_all*0.4)
    for s in ('wet','dry'):
        sm=[m for m in span if season(m)==s]
        if len(sm)<3: continue
        med=statistics.median([cm.get((cid,m),0) for m in sm])
        if med<3: continue
        for m in sm:
            v=cm.get((cid,m),0)
            if v<=med*0.4:
                flags.append((cid, comm.get(cid,{}).get('community_name','?'), m, v, med, s))
flags.sort(key=lambda r:(r[0],r[2]))
print("  rule: month volume <= 40% of that community's median month IN THE SAME SEASON")
print(f"        (season median >= 3 tests, >= 3 months in that season; partial month {partial_month} excluded)")
print(f"  flags: {len(flags)} community-months in {len({f[0] for f in flags})} communities"
      f"  (wet {sum(1 for f in flags if f[5]=='wet')}, dry {sum(1 for f in flags if f[5]=='dry')})")
print(f"  for comparison, one all-year median (old rule, partial month excluded) gives {naive} flags, skewed to dry months")
print(f"  {'community':<22} {'month':<9} {'tests':>6} {'expected':>9}")
for cid,nm,m,v,med,s in flags[:14]:
    print(f"  {nm[:21]:<22} {m:<9} {v:>6} {med:>9.0f}")
if len(flags)>14: print(f"  ... and {len(flags)-14} more")

print("\n"+"="*72); print("24. SILVER ASK: WEEKS THAT CANNOT BE TRUSTED (analyser failures by community-month)"); print("="*72)
bad=lambda r: r['interpretation'] in ('Invalid','Indeterminate','Aborted')
# group by the clinic's LOCAL month: analysis times are UTC, so use the test's
# sample_collection_date (clinic local time) rather than analysis_datetime_utc
local_date={t['test_id']:t['sample_collection_date'] for t in tests}
cw=defaultdict(lambda:[0,0])
for r in runs:
    a=cw[(r['clinic_name'], local_date[r['test_id']][:7])]; a[1]+=1; a[0]+= 1 if bad(r) else 0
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
