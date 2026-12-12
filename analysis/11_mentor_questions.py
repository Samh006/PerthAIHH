import argparse, csv, os, math, statistics
from collections import defaultdict
from datetime import date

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

# Questions a mentor raised on the day: rain, hotspots, predicting the future,
# and the conditions at home. Each is answered from the data, with what it
# cannot show said plainly.
vis={v['visit_id']:v for v in rd('gas_visits.csv')}
tests=rd('gas_tests.csv')
comm={c['community_id']:c for c in rd('communities.csv')}
POS='Strep A detected'; NEG='Strep A not detected'
eff=lambda t: t['result_2_if_repeat'] or t['result_1']
WET={11,12,1,2,3,4}
PARTIAL='2025-12'                                   # data stop on 2025-12-15
T=[t for t in tests if vis[t['visit_id']]['visit_date'][:7]!=PARTIAL]
month=lambda t: vis[t['visit_id']]['visit_date'][:7]
def disp(cells):
    """Pearson dispersion of positives across groups, as a multiple of chance (1 = chance)."""
    p=sum(s for s,n in cells)/sum(n for s,n in cells)
    return sum((s-n*p)**2/(n*p*(1-p)) for s,n in cells)/(len(cells)-1)

print("="*72); print("30. 'WHEN THE RAIN COMES, INFECTION SHOOTS UP': rain and season"); print("="*72)
bym=defaultdict(int)
for t in T: bym[month(t)]+=1
ms=sorted(bym); y=[bym[m] for m in ms]; mo=[int(m[5:]) for m in ms]
moy=defaultdict(list); [moy[o].append(v) for o,v in zip(mo,y)]
fit=[statistics.mean(moy[o]) for o in mo]; ybar=statistics.mean(y)
r2=1-sum((a-b)**2 for a,b in zip(y,fit))/sum((a-ybar)**2 for a in y)
print(f"  program-wide tests per month: calendar month alone explains R2 = {r2:.2f} of the variation")
yr=defaultdict(lambda:{'w':[0,set()],'d':[0,set()]})
for t in T:
    m=month(t); k='w' if int(m[5:]) in WET else 'd'; yr[m[:4]][k][0]+=1; yr[m[:4]][k][1].add(m)
for y_ in sorted(yr):
    w,d=yr[y_]['w'],yr[y_]['d']
    print(f"    {y_}: wet-season months average {w[0]/len(w[1]):.0f} tests, dry {d[0]/len(d[1]):.0f}  -> {w[0]/len(w[1])/(d[0]/len(d[1])):.2f}x")
wp=[eff(t)==POS for t in T if int(month(t)[5:]) in WET]; dp=[eff(t)==POS for t in T if int(month(t)[5:]) not in WET]
print(f"  positivity: wet {100*sum(wp)/len(wp):.1f}%  dry {100*sum(dp)/len(dp):.1f}%  (see analysis/08: +0.5pp, CI crosses zero)")
print("  -> the season changes how many people come in, not how many of them have Strep A, and")
print("     it does so almost identically every year. Rain data could explain at most the")
print("     remaining ~10% of volume, and these communities are invented, so joining real")
print("     rainfall would test the data generator, not the world. No rain model.")

print("\n"+"="*72); print("31. 'IDENTIFY THE HOTSPOTS'"); print("="*72)
cc=defaultdict(lambda:[0,0])
for t in T:
    c=cc[vis[t['visit_id']]['community_id']]; c[1]+=1; c[0]+= eff(t)==POS
rates=[s/n for s,n in cc.values()]
print(f"  {len(cc)} communities: positivity ranges {100*min(rates):.1f}% to {100*max(rates):.1f}%")
print(f"  dispersion across communities = {disp(list(cc.values())):.2f} x chance  (1 = chance; below 1 = even tidier than chance)")
rem=defaultdict(lambda:[0,0])
for cid,(s,n) in cc.items(): r=rem[comm[cid]['remoteness']]; r[0]+=s; r[1]+=n
print("  by remoteness:", ", ".join(f"{k} {100*s/n:.1f}% (n={n:,})" for k,(s,n) in sorted(rem.items())))
pp=[cc[c][0]/int(comm[c]['population']) for c in cc]; tp=[cc[c][1]/int(comm[c]['population']) for c in cc]
print(f"  positives per head vs tests per head across communities: r = {pearson(pp,tp):.2f}")
print("  -> the spread between communities is exactly what chance produces, and where there are")
print("     more positives there is simply more testing. A hotspot map would colour noise, and")
print("     ranking communities is barred by the ground rules anyway.")

print("\n"+"="*72); print("32. 'PREDICT THE FUTURE': what can be forecast, and what cannot"); print("="*72)
allm=sorted({month(t) for t in T})
cm=defaultdict(lambda: defaultdict(int)); cp=defaultdict(lambda: defaultdict(int))
for t in T:
    c=vis[t['visit_id']]['community_id']; cm[c][month(t)]+=1; cp[c][month(t)]+= eff(t)==POS
prev_year=lambda m: f"{int(m[:4])-1}{m[4:]}"
same_season=lambda a,b: (int(a[5:]) in WET)==(int(b[5:]) in WET)
E={'flat: mean of all earlier months':[], 'same month last year':[], "same season: median of earlier months":[]}
EP={'flat':[], 'same season':[]}
for c in cm:
    first=min(m for m in allm if cm[c][m]>0)
    for m in [m for m in allm if m.startswith('2025')]:
        prior=[x for x in allm if first<=x<m]
        if len(prior)<12: continue
        a=cm[c][m]; ss=[x for x in prior if same_season(x,m)]
        E['flat: mean of all earlier months'].append(abs(statistics.mean(cm[c][x] for x in prior)-a))
        E['same month last year'].append(abs(cm[c][prev_year(m)]-a))
        E['same season: median of earlier months'].append(abs(statistics.median(cm[c][x] for x in ss)-a))
        EP['flat'].append(abs(statistics.mean(cp[c][x] for x in prior)-cp[c][m]))
        EP['same season'].append(abs(statistics.median(cp[c][x] for x in ss)-cp[c][m]))
print("  backtest: forecast every clinic's 2025 months from its own earlier months")
print(f"  mean tests per clinic-month in 2025: {statistics.mean(cm[c][m] for c in cm for m in allm if m.startswith('2025')):.1f}")
for k,e in E.items(): print(f"    TESTS      {k:<40} error {statistics.mean(e):.2f} tests  (n={len(e)})")
for k,e in EP.items(): print(f"    POSITIVES  {k:<40} error {statistics.mean(e):.2f}")
print("  -> workload is forecastable: a same-season baseline beats a flat average by ~15%, close")
print("     to the floor that chance sets for counts this size. Infection is not: forecasting")
print("     positives barely beats a flat line, positivity varies as chance (analysis/10 s.29),")
print("     and positives do not lead ARF (s.28). So we forecast analyser cartridges and staff")
print("     for the coming season, not outbreaks.")

print("\n"+"="*72); print("33. 'OVERCROWDING, HOUSING, WATER, SHOWERS': the conditions at home"); print("="*72)
mc=rd('monthly_counts.csv'); pop=rd('population.csv')
cases=defaultdict(int); ipop=defaultdict(int)
for r in mc: cases[(r['region_id'],int(r['year_month'][:4]))]+=int(r['arf_cases_indigenous'])
for r in pop:
    if r['indigenous_status']=='Indigenous': ipop[(r['region_id'],int(r['year']))]+=int(r['population'])
def tot(regs,yrs): return sum(cases[(g,y)] for g in regs for y in yrs), sum(ipop[(g,y)] for g in regs for y in yrs)
def rate_ratio(t,c,pre,post):
    (a,A),(b,B),(e,E_),(f,F)=tot(t,pre),tot(t,post),tot(c,pre),tot(c,post)
    rr=(b/B)/(a/A)/((f/F)/(e/E_)); se=math.sqrt(1/a+1/b+1/e+1/f)
    return rr, math.exp(math.log(rr)-1.96*se), math.exp(math.log(rr)+1.96*se)
CTRL=['R03','R04','R13','R14','R15','R17','R18','R19','R20']   # no programme, no reporting change
print("  The data holds no crowding, water or shower measures. What it does hold are modelled")
print("  programmes aimed at incidence. Indigenous ARF rate, change against comparable regions:")
for label,t,c,pre,post in [
    ('Remote housing upgrade (R06, 2019) vs R07-R10*',['R06'],['R07','R08','R09','R10'],range(2015,2019),range(2020,2026)),
    ('Skin sore screening (R01-R02) while running',['R01','R02'],CTRL,range(2014,2018),range(2019,2021)),
    ('Skin sore screening, after it stopped (2021)',['R01','R02'],CTRL,range(2019,2021),range(2022,2026)),
    ('Community prevention (R11-R12, 2021)',['R11','R12'],CTRL,range(2017,2021),range(2022,2026))]:
    rr,lo,hi=rate_ratio(t,c,pre,post)
    v='crosses 1: not distinguishable from chance' if lo<1<hi else 'excludes 1'
    print(f"    {label:<50} rate ratio {rr:.2f}  95%CI[{lo:.2f},{hi:.2f}]  {v}")
print("    * R06 is compared with R07-R10 because all five share the 2015 reporting change")
# does infection recur in the same person? (an environmental signal would show up here)
seq=defaultdict(list)
for t in tests:
    if eff(t) not in (POS,NEG): continue
    v=vis[t['visit_id']]; seq[v['participant_id']].append((v['visit_date'],t['visit_id'],eff(t)==POS,v['recruitment_source']))
after_pos=[0,0]; after_neg=[0,0]; people=[]
for pid,L in seq.items():
    L.sort(); people.append((sum(x[2] for x in L),len(L)))
    for (d0,_,p0,src),(d1,_,p1,_) in zip(L,L[1:]):
        if src=='Follow up visit': continue
        gap=(date.fromisoformat(d1)-date.fromisoformat(d0)).days
        if gap<30: continue
        b=after_pos if p0 else after_neg; b[1]+=1; b[0]+=p1
print(f"  repeat infection: next visit (30+ days on) positive after a POSITIVE {after_pos[0]}/{after_pos[1]} = {100*after_pos[0]/after_pos[1]:.1f}%"
      f"  vs after a NEGATIVE {after_neg[0]}/{after_neg[1]} = {100*after_neg[0]/after_neg[1]:.1f}%")
print(f"  person-level positivity dispersion (people with 3+ results, n={sum(1 for s,n in people if n>=3)}): {disp([(s,n) for s,n in people if n>=3]):.2f} x chance")
print("  -> the housing upgrade points the right way (about a fifth fewer cases) but cannot be")
print("     told apart from chance; screening shows an on/off pattern too weak to claim. And")
print("     infection does not cluster in the same people, so whatever drives it at home is not")
print("     in this data. That is a gap to close with real, community-governed data, not a model")
print("     to fit: in real use a repeat positive in a household is the trigger to bring in")
print("     environmental health (working showers, taps, laundry, less crowding).")
