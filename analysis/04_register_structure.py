import argparse, csv, os, math, statistics
from collections import Counter, defaultdict
parser = argparse.ArgumentParser()
parser.add_argument("data", help="directory of CSV files")
D = parser.parse_args().data

def rd(n):
    with open(os.path.join(D,n), newline='', encoding='utf-8') as f: return list(csv.DictReader(f))
def chi2_ind(tab):  # dict[row][col]=n
    rows=list(tab); cols=sorted({c for r in tab for c in tab[r]})
    N=sum(tab[r].get(c,0) for r in rows for c in cols)
    if N==0: return 0,0
    rt={r:sum(tab[r].get(c,0) for c in cols) for r in rows}
    ct={c:sum(tab[r].get(c,0) for r in rows) for c in cols}
    chi=0
    for r in rows:
        for c in cols:
            e=rt[r]*ct[c]/N
            if e>0: chi+=(tab[r].get(c,0)-e)**2/e
    return chi,(len(rows)-1)*(len(cols)-1)

print("="*70); print("10. DOES THE REGISTER SIDE HAVE *ANY* REAL STRUCTURE?"); print("="*70)
pts=rd('patients.csv'); arf=rd('arf_episodes.csv'); rhd=rd('rhd_diagnoses.csv')
surg=rd('surgery.csv'); echo=rd('echocardiograms.csv'); comm={c['community_id']:c for c in rd('communities.csv')}
reg={r['region_id']:r for r in rd('regions.csv')}
surgp=set(s['patient_id'] for s in surg)
recp=set(e['patient_id'] for e in arf if e['episode_type']=='Recurrent')

tests=[]
# a) priority -> surgery
tab=defaultdict(dict)
for p in pts: tab[p['current_priority']][ 'surg' if p['patient_id'] in surgp else 'no']=tab[p['current_priority']].get('surg' if p['patient_id'] in surgp else 'no',0)+1
c,df=chi2_ind(tab); tests.append(("current_priority -> surgery",c,df))
print("\n  current_priority -> surgery rate:")
for k in sorted(tab):
    s=tab[k].get('surg',0); n=s+tab[k].get('no',0); print(f"     priority {k}: {s}/{n} = {s/n*100:5.1f}%")
# b) RHD severity at dx -> surgery
sev=defaultdict(dict)
for r in rhd:
    k='surg' if r['patient_id'] in surgp else 'no'; sev[r['severity_at_diagnosis']][k]=sev[r['severity_at_diagnosis']].get(k,0)+1
c2,df2=chi2_ind(sev); tests.append(("RHD severity_at_dx -> surgery",c2,df2))
print("\n  RHD severity at diagnosis -> surgery rate:")
for k in sorted(sev):
    s=sev[k].get('surg',0); n=s+sev[k].get('no',0); print(f"     {k:<9}: {s}/{n} = {s/n*100:5.1f}%")
# c) carditis -> RHD
rhdp=set(r['patient_id'] for r in rhd)
car=defaultdict(dict)
for e in arf:
    k='rhd' if e['patient_id'] in rhdp else 'no'; car[e['carditis']][k]=car[e['carditis']].get(k,0)+1
c3,df3=chi2_ind(car); tests.append(("ARF carditis -> later RHD",c3,df3))
print("\n  ARF carditis -> has RHD dx:")
for k in sorted(car):
    s=car[k].get('rhd',0); n=s+car[k].get('no',0); print(f"     carditis={k:<4}: {s}/{n} = {s/n*100:5.1f}%")
# d) remoteness -> adherence band
adh=rd('adherence_summary.csv')
pa=defaultdict(list)
for a in adh: pa[a['patient_id']].append(float(a['adherence_pct']))
ma={k:statistics.mean(v) for k,v in pa.items()}
rem=defaultdict(dict)
for p in pts:
    if p['patient_id'] not in ma: continue
    r=comm.get(p['community_id'],{}).get('remoteness','?')
    b='80-100%' if ma[p['patient_id']]>=80 else ('40-79%' if ma[p['patient_id']]>=40 else '0-39%')
    rem[r][b]=rem[r].get(b,0)+1
c4,df4=chi2_ind(rem); tests.append(("remoteness -> adherence band",c4,df4))
print("\n  remoteness -> mean adherence band share:")
for r in sorted(rem):
    n=sum(rem[r].values()); print(f"     {r:<14} n={n:<6} " + "  ".join(f"{b}={rem[r].get(b,0)/n*100:4.1f}%" for b in ('0-39%','40-79%','80-100%')))
# e) outreach-nurse initiative region R05 adherence vs rest, pre/post 2020-03
print("\n  I04 'Outreach injection nurses' R05 from 2020 -> adherence (effect_on=adherence):")
for scope,pred in (("R05",lambda p:p['region_id']=='R05'),("other",lambda p:p['region_id']!='R05')):
    pre=[];post=[]
    ids={p['patient_id'] for p in pts if pred(p)}
    for a in adh:
        if a['patient_id'] in ids:
            (post if int(a['year'])>=2020 else pre).append(float(a['adherence_pct']))
    print(f"     {scope:<6} pre2020 mean={statistics.mean(pre):5.1f}%  post mean={statistics.mean(post):5.1f}%  diff={statistics.mean(post)-statistics.mean(pre):+5.1f}pp")
print("\n  I06 'Clinic recall system upgrade' R16 from 2017-07:")
for scope,pred in (("R16",lambda p:p['region_id']=='R16'),("other",lambda p:p['region_id']!='R16')):
    pre=[];post=[]
    ids={p['patient_id'] for p in pts if pred(p)}
    for a in adh:
        if a['patient_id'] in ids:
            (post if int(a['year'])>=2018 else pre).append(float(a['adherence_pct']))
    print(f"     {scope:<6} pre2018 mean={statistics.mean(pre):5.1f}%  post mean={statistics.mean(post):5.1f}%  diff={statistics.mean(post)-statistics.mean(pre):+5.1f}pp")

print("\n  SUMMARY of register-side tests (chi2 vs df; p<.05 crit ~ df+2*sqrt(2df)):")
for name,c,df in tests:
    crit=df+2*math.sqrt(2*df) if df else 0
    print(f"     {name:<34} chi2={c:8.1f} df={df:<3} crit~{crit:6.1f}  {'SIGNAL' if c>crit else 'no signal'}")

print("\n"+"="*70); print("11. OPERATIONAL COVERAGE SIGNAL (PoCT access)"); print("="*70)
vis=rd('gas_visits.csv')
print("  eligible_for_poct_trial x poct_available:", dict(Counter((v['eligible_for_poct_trial'],v['poct_available']) for v in vis)))
el=[v for v in vis if v['eligible_for_poct_trial']=='Yes']
na=[v for v in el if v['poct_available']=='No']
print(f"  eligible visits={len(el)}  of which PoCT NOT available={len(na)} ({len(na)/len(el)*100:.1f}%) -> these fall back to 84h lab")
nop=[c for c in comm.values() if not c['poct_start_date']]
print(f"  communities with NO poct_start_date (lab-only): {len(nop)}/{len(comm)}")
print(f"  of those, in_gas_trial=Yes: {sum(1 for c in nop if c['in_gas_trial']=='Yes')}")
byrem=Counter(c['remoteness'] for c in nop); print("  lab-only communities by remoteness:", dict(byrem))
print("\n  -- test: is PoCT unavailability concentrated by remoteness? --")
tab=defaultdict(dict)
for v in el:
    r=comm.get(v['community_id'],{}).get('remoteness','?')
    tab[r][v['poct_available']]=tab[r].get(v['poct_available'],0)+1
c,df=chi2_ind(tab); crit=df+2*math.sqrt(2*df)
for r in sorted(tab):
    n=sum(tab[r].values()); print(f"     {r:<14} unavailable={tab[r].get('No',0)}/{n} = {tab[r].get('No',0)/n*100:5.1f}%")
print(f"     chi2={c:.1f} df={df} crit~{crit:.1f} -> {'SIGNAL' if c>crit else 'no signal'}")

print("\n"+"="*70); print("12. THE 46-EPISODE CROSS-COHORT LINK"); print("="*70)
linked=[e for e in arf if e['preceding_gas_visit_id']]
print(f"  ARF episodes with a preceding GAS visit: {len(linked)} of {len(arf)} ({len(linked)/len(arf)*100:.1f}%)")
parts=rd('gas_participants.csv')
pl=[p for p in parts if p['patient_id']]
print(f"  gas_participants with a register patient_id: {len(pl)} of {len(parts)} ({len(pl)/len(parts)*100:.1f}%)")
print("  -> any individual-level 'GAS infection caused this ARF' model rests on ~46 episodes. Too few to model; fine as a narrative.")
