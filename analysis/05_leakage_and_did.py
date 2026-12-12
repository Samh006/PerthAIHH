import argparse, csv, os, math, statistics, random
from collections import Counter, defaultdict
parser = argparse.ArgumentParser()
parser.add_argument("data", help="directory of CSV files")
D = parser.parse_args().data

def rd(n):
    with open(os.path.join(D,n), newline='', encoding='utf-8') as f: return list(csv.DictReader(f))
pts=rd('patients.csv'); rhd=rd('rhd_diagnoses.csv'); surg=rd('surgery.csv'); adh=rd('adherence_summary.csv')
surgp={s['patient_id']:s for s in surg}

print("="*70); print("13. LEAKAGE PROOF: current_priority is a POST-OUTCOME field"); print("="*70)
print("  surgeries:", len(surg), " priority-1 patients:", sum(1 for p in pts if p['current_priority']=='1'))
print("  surgeries whose patient is NOT priority 1:", sum(1 for s in surg if next((p['current_priority'] for p in pts if p['patient_id']==s['patient_id']),None)!='1'))
# compare predictive power: priority_at_diagnosis (pre) vs current_priority (post)
pri_at={r['patient_id']:r['priority_at_diagnosis'] for r in rhd}
cur={p['patient_id']:p['current_priority'] for p in pts}
for name,src in (("priority_at_diagnosis (PRE-outcome)",pri_at),("current_priority (POST-outcome)",cur)):
    tab=defaultdict(lambda:[0,0])
    for pid,v in src.items():
        if pid not in pri_at: continue   # restrict to RHD patients for fairness
        a=tab[v]; a[1]+=1; a[0]+= 1 if pid in surgp else 0
    print(f"\n  {name}:")
    for k in sorted(tab):
        b,n=tab[k]; print(f"     {k}: {b}/{n} = {b/n*100:5.1f}% had surgery")
print("\n  -> current_priority separates surgery almost perfectly because it is UPDATED AFTER surgery/severity.")
print("     Train on it and you get a ~99%-accurate model that knows nothing. Use severity_at_diagnosis instead.")

print("\n"+"="*70); print("14. DID THE TWO ADHERENCE INITIATIVES REALLY WORK? (diff-in-diff + placebo)"); print("="*70)
regof={p['patient_id']:p['region_id'] for p in pts}
panel=[(regof.get(a['patient_id']), int(a['year']), float(a['adherence_pct'])) for a in adh if regof.get(a['patient_id'])]
def did(treat_regs, cut, label):
    tp=[v for r,y,v in panel if r in treat_regs and y<cut]; tq=[v for r,y,v in panel if r in treat_regs and y>=cut]
    cp=[v for r,y,v in panel if r not in treat_regs and y<cut]; cq=[v for r,y,v in panel if r not in treat_regs and y>=cut]
    d=(statistics.mean(tq)-statistics.mean(tp))-(statistics.mean(cq)-statistics.mean(cp))
    # bootstrap CI on the DiD
    rnd=random.Random(11); boots=[]
    for _ in range(300):
        s=lambda L:[L[rnd.randrange(len(L))] for _ in range(min(len(L),1500))]
        a,b,c,e=s(tp),s(tq),s(cp),s(cq)
        boots.append((statistics.mean(b)-statistics.mean(a))-(statistics.mean(e)-statistics.mean(c)))
    boots.sort(); lo,hi=boots[int(.025*len(boots))],boots[int(.975*len(boots))]
    print(f"  {label:<46} DiD={d:+6.2f}pp  95%CI[{lo:+.2f},{hi:+.2f}] n_treat={len(tp)+len(tq):<6} {'ROBUST' if lo*hi>0 else 'crosses zero'}")
    return d
did({'R05'},2020,"I04 outreach nurses (R05, 2020)")
did({'R16'},2018,"I06 clinic recall upgrade (R16, 2017-07)")
print("  placebo tests (regions with NO adherence initiative, same cut years):")
for r in ('R01','R03','R07','R11','R14'):
    did({r},2020,f"   placebo {r} @2020")

print("\n"+"="*70); print("15. WHAT A NAIVE 'RATE PER 100K' RANKING DOES (small-numbers trap)"); print("="*70)
mc=rd('monthly_counts.csv')
byreg=defaultdict(list)
for m in mc: byreg[m['region_id']].append((m['year_month'], int(m['arf_cases']), float(m['rate_per_100k_indigenous'])))
worst=[]
for r,v in byreg.items():
    v2=[x for x in v if x[0][:4]=='2025']
    cases=sum(x[1] for x in v2); rate=statistics.mean(x[2] for x in v2)
    worst.append((rate,cases,r))
worst.sort(reverse=True)
print("  2025 'worst regions' by mean monthly rate per 100k:")
for rate,cases,r in worst[:5]: print(f"     {r}: rate={rate:7.2f}  but only {cases} cases all year  <- rate built on ~{cases/12:.1f} cases/month")
print("  smallest-case regions:", ", ".join(f"{r}({c})" for _,c,r in sorted(worst,key=lambda x:x[1])[:5]))
print("  -> ranking regions on monthly rates per 100k with 0-2 cases/month is ranking Poisson noise.")
