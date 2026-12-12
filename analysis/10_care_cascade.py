import argparse, csv, os, math, statistics
from collections import defaultdict

def pearson(a, b):
    """Pearson r. statistics.correlation is 3.10+; these scripts target 3.9."""
    n = len(a)
    ma, mb = statistics.mean(a), statistics.mean(b)
    da = [x - ma for x in a]
    db = [x - mb for x in b]
    num = sum(x * y for x, y in zip(da, db))
    den = (sum(x * x for x in da) * sum(y * y for y in db)) ** 0.5
    return num / den if den else float("nan")

parser = argparse.ArgumentParser()
parser.add_argument("data", help="directory of CSV files")
D = parser.parse_args().data

def rd(n):
    with open(os.path.join(D,n), newline='', encoding='utf-8') as f: return list(csv.DictReader(f))

vis={v['visit_id']:v for v in rd('gas_visits.csv')}
tests=rd('gas_tests.csv')
tr={t['visit_id']:t for t in rd('gas_treatment.csv')}
out={o['visit_id']:o for o in rd('gas_outcomes.csv')}
par={p['participant_id']:p for p in rd('gas_participants.csv')}
comm={c['community_id']:c for c in rd('communities.csv')}
arf=rd('arf_episodes.csv')
arf_after=set(a['preceding_gas_visit_id'] for a in arf if a['preceding_gas_visit_id'])

effective=lambda t: t['result_2_if_repeat'] or t['result_1']
POS='Strep A detected'; NEG='Strep A not detected'
pct=lambda a,b: f"{a}/{b} = {100*a/b:.1f}%" if b else "-"

def fisher_two_sided(a,b,c,d):
    """Exact two-sided Fisher test on [[a,b],[c,d]]: sum the probability of every
    table with the same margins that is no more likely than the observed one."""
    r1,r2,c1,n=a+b,c+d,a+c,a+b+c+d
    p=lambda x: math.comb(r1,x)*math.comb(r2,c1-x)/math.comb(n,c1)
    obs=p(a)
    return sum(p(x) for x in range(max(0,c1-r2),min(r1,c1)+1) if p(x)<=obs*(1+1e-9))

print("="*72); print("26. THE STREP A CARE CASCADE: where do people fall out, by pathway?"); print("="*72)
print("  tested -> result resolved -> positive -> treated -> follow-up completed")
for path in ('PoCT','Laboratory culture'):
    T=[t for t in tests if t['test_type']==path]
    res=[t for t in T if effective(t) in (POS,NEG)]
    pos=[t for t in res if effective(t)==POS]
    trt=[t for t in pos if tr[t['visit_id']]['treated_for_gas_skin_infection']=='Yes']
    fu=[t for t in trt if out[t['visit_id']]['follow_up_completed']=='Yes']
    print(f"  {path:<19} tested {len(T):5} -> resolved {len(res):5} -> positive {len(pos):5}"
          f" -> treated {len(trt):5} ({100*len(trt)/len(pos):.1f}%) -> followed up {len(fu):4}")
    print(f"  {'':<19} positives LEFT UNTREATED: {pct(len(pos)-len(trt), len(pos))}")
pos_all=[t for t in tests if effective(t)==POS]
U=[t for t in pos_all if tr[t['visit_id']]['treated_for_gas_skin_infection']=='No']
Tt=[t for t in pos_all if tr[t['visit_id']]['treated_for_gas_skin_infection']=='Yes']
fu=lambda L: sum(1 for t in L if out[t['visit_id']]['follow_up_completed']=='Yes')
print(f"\n  follow-up completed: untreated positives {pct(fu(U),len(U))}   treated positives {pct(fu(Tt),len(Tt))}")
# is the pathway gap just calendar time? compare against communities that never got an analyser
grp=defaultdict(lambda:[0,0])
for t in pos_all:
    v=vis[t['visit_id']]; s=comm[v['community_id']]['poct_start_date']
    g='never-PoCT communities' if not s else ('rollout, after start' if v['visit_date']>=s else 'rollout, before start')
    grp[g][1]+=1; grp[g][0]+= tr[t['visit_id']]['treated_for_gas_skin_infection']=='No'
print("  positives left untreated, by community and period:")
for g in ('rollout, before start','rollout, after start','never-PoCT communities'):
    print(f"    {g:<24} {pct(*grp[g])}")
print("  -> communities that never got an analyser stay at ~13% across the same years, so the")
print("     drop to ~7% goes with the analyser arriving, not with time")
print("  -> untreated positives are, overwhelmingly, people the service lost touch with")

print("\n"+"="*72); print("27. DOES BEING TREATED -- OR BEING TREATED FAST -- CHANGE WHAT HAPPENS NEXT?"); print("="*72)
print("  ARF is only visible for people already on the register (participant has a patient_id),")
print("  so this is about people who have had ARF or RHD before. 'ARF after' = an ARF episode")
print("  2-6 weeks after this visit (arf_episodes.preceding_gas_visit_id).")
link=[t for t in pos_all if par[vis[t['visit_id']]['participant_id']]['patient_id']]
print(f"  positives in register patients: {len(link)}   with ARF after: {sum(1 for t in link if t['visit_id'] in arf_after)}"
      f"   (ARF-linked visits outside the register: {sum(1 for t in tests if t['visit_id'] in arf_after and not par[vis[t['visit_id']]['participant_id']]['patient_id'])})")
def split(L, cond):
    a=[t for t in L if cond(t)]; b=[t for t in L if not cond(t)]
    ka=sum(1 for t in a if t['visit_id'] in arf_after); kb=sum(1 for t in b if t['visit_id'] in arf_after)
    return a,b,ka,kb
a,b,ka,kb=split(link, lambda t: tr[t['visit_id']]['treated_for_gas_skin_infection']=='No')
p_treat=fisher_two_sided(ka,len(a)-ka,kb,len(b)-kb)
orr=(ka*(len(b)-kb))/((len(a)-ka)*kb) if kb and len(a)-ka else float('nan')
print(f"\n  UNTREATED positives : ARF after in {pct(ka,len(a))}")
print(f"  TREATED positives   : ARF after in {pct(kb,len(b))}")
print(f"  odds ratio {orr:.2f}, Fisher exact two-sided p={p_treat:.3f}  -> {'SIGNAL, small numbers' if p_treat<0.05 else 'not distinguishable from chance'}")
treated=[t for t in link if tr[t['visit_id']]['treated_for_gas_skin_infection']=='Yes']
a,b,ka,kb=split(treated, lambda t: tr[t['visit_id']]['days_to_treatment']=='0')
p_speed=fisher_two_sided(ka,len(a)-ka,kb,len(b)-kb)
print(f"\n  treated SAME DAY    : ARF after in {pct(ka,len(a))}")
print(f"  treated 1-7 DAYS on: ARF after in {pct(kb,len(b))}")
print(f"  Fisher exact two-sided p={p_speed:.3f}  -> {'SIGNAL' if p_speed<0.05 else 'no difference: speed does not move ARF in this data'}")
def poct_then(t):
    s=comm[vis[t['visit_id']]['community_id']]['poct_start_date']
    return bool(s) and vis[t['visit_id']]['visit_date']>=s
a,b,ka,kb=split(link, poct_then)
print(f"\n  analyser on site at the visit: ARF after in {pct(ka,len(a))}   lab pathway: {pct(kb,len(b))}"
      f"   p={fisher_two_sided(ka,len(a)-ka,kb,len(b)-kb):.3f}")
print("  -> the analyser does not cut ARF directly here. What it does is halve untreated")
print("     positives (section 26), and not being treated is what goes with ARF.")
print("  CAVEATS: 25 untreated positives and 10 events; about five comparisons were explored,")
print("  so treat p=0.02 as a lead to confirm, not a proof. Only register patients' ARF is visible.")

print("\n"+"="*72); print("28. TEMPTING BUT FALSE: 'Strep A positives predict rheumatic fever'"); print("="*72)
mc=rd('monthly_counts.csv')
arf_rm={(m['region_id'],m['year_month']):int(m['arf_cases']) for m in mc}
rp=defaultdict(lambda:[0,0])
for t in tests:
    v=vis[t['visit_id']]; ym=v['visit_date'][:7]
    if ym>='2025-12': continue                      # partial final month
    k=(comm[v['community_id']]['region_id'], ym); rp[k][1]+=1; rp[k][0]+= effective(t)==POS
keys=sorted(k for k in rp if k in arf_rm)
by_region=defaultdict(list)
for k in keys: by_region[k[0]].append(k[1])
def shift(k,lag):
    ms=by_region[k[0]]; i=ms.index(k[1])+lag
    return (k[0],ms[i]) if 0<=i<len(ms) else None
def twoway(rows, val):
    """Remove each region's mean, then each calendar month's mean."""
    x={k:val[k] for k in rows}
    rm=defaultdict(list); [rm[k[0]].append(x[k]) for k in rows]
    rmean={r:statistics.mean(v) for r,v in rm.items()}
    y={k:x[k]-rmean[k[0]] for k in rows}
    mm=defaultdict(list); [mm[k[1]].append(y[k]) for k in rows]
    mmean={m:statistics.mean(v) for m,v in mm.items()}
    return {k:y[k]-mmean[k[1]] for k in rows}
def corr(a,b,rows):
    xa=[a[k] for k in rows]; xb=[b[k] for k in rows]
    return pearson(xa,xb)
print("  region-month counts, with each region's mean and each calendar month's mean removed")
print(f"  {'ARF at':<10}{'positives r':>13}{'tests r':>10}{'positives beyond test volume r':>33}")
for lag in (-2,-1,0,1,2,3):
    rows=[k for k in keys if shift(k,lag)]
    arfv={k:arf_rm[shift(k,lag)] for k in rows}
    posv={k:rp[k][0] for k in rows}; tstv={k:rp[k][1] for k in rows}
    A,P,T=twoway(rows,arfv),twoway(rows,posv),twoway(rows,tstv)
    b=sum(P[k]*T[k] for k in rows)/sum(T[k]*T[k] for k in rows)
    R={k:P[k]-b*T[k] for k in rows}
    print(f"  {'t'+('%+d'%lag):<10}{corr(P,A,rows):>+13.3f}{corr(T,A,rows):>+10.3f}{corr(R,A,rows):>+33.3f}")
print("  -> positives track ARF because both track how much testing happens. Once test volume")
print("     is accounted for the link is zero from two months before to two months after, and")
print("     the raw link runs backwards in time as strongly as forwards. Not an early warning.")
print("     The one blip (+0.11 at three months) is one look in six, outside the 2-6 week window")
print("     in which Strep A triggers ARF, and is what chance produces across six looks.")

print("\n"+"="*72); print("29. TEMPTING BUT FALSE: 'build an outbreak alarm on positivity'"); print("="*72)
cm=defaultdict(lambda:[0,0])
for t in tests:
    v=vis[t['visit_id']]; ym=v['visit_date'][:7]
    if ym>='2025-12': continue
    c=cm[(v['community_id'],ym)]; c[1]+=1; c[0]+= effective(t)==POS
cells=[(k,s,n) for k,(s,n) in cm.items() if n>=5]
p=sum(s for _,s,_ in cells)/sum(n for _,_,n in cells)
chi=sum((s-n*p)**2/(n*p*(1-p)) for _,s,n in cells); df=len(cells)-1
print(f"  {len(cells)} community-months with >=5 tests. Positivity dispersion chi2={chi:.0f} on {df} df -> ratio {chi/df:.2f}")
print("  -> a ratio of 1 is exactly what chance produces. There are no outbreaks in this data for")
print("     an alarm to find: every alert it raised would be a false one.")
