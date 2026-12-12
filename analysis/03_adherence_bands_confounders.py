import argparse, csv, os, math, statistics, random
from collections import Counter, defaultdict
parser = argparse.ArgumentParser()
parser.add_argument("data", help="directory of CSV files")
D = parser.parse_args().data

def rd(n):
    with open(os.path.join(D,n), newline='', encoding='utf-8') as f: return list(csv.DictReader(f))

print("="*70); print("7. ADHERENCE -> OUTCOMES (is there a real individual-level signal?)"); print("="*70)
adh=rd('adherence_summary.csv'); pts={p['patient_id']:p for p in rd('patients.csv')}
arf=rd('arf_episodes.csv'); surg=rd('surgery.csv'); echo=rd('echocardiograms.csv')
# per-patient mean adherence & band
pa=defaultdict(list)
for a in adh: pa[a['patient_id']].append(float(a['adherence_pct']))
mean_adh={k:statistics.mean(v) for k,v in pa.items()}
# outcome: recurrent ARF episode
rec=set(e['patient_id'] for e in arf if e['episode_type']=='Recurrent')
surgp=set(s['patient_id'] for s in surg)
print(f"patients with adherence rows: {len(mean_adh)}   with recurrent ARF: {len(rec)}   with surgery: {len(surgp)}")
bands=defaultdict(lambda:[0,0,0])
for k,m in mean_adh.items():
    b = '0-39%' if m<40 else ('40-79%' if m<80 else '80-100%')
    a=bands[b]; a[2]+=1; a[0]+= 1 if k in rec else 0; a[1]+= 1 if k in surgp else 0
print("\n  mean-adherence band -> recurrent ARF / surgery:")
for b in ('0-39%','40-79%','80-100%'):
    r,s,n = bands[b]
    print(f"     {b:<9} n={n:<6} recurrentARF={r/n*100:5.1f}%   surgery={s/n*100:5.1f}%")
# chi2 across bands for recurrence
tot_n=sum(bands[b][2] for b in bands); tot_r=sum(bands[b][0] for b in bands); p0=tot_r/tot_n
chi=sum((bands[b][0]-bands[b][2]*p0)**2/(bands[b][2]*p0*(1-p0)) for b in bands)
print(f"  chi2(recurrence vs band) = {chi:.1f} on {len(bands)-1} df   (crit 5.99 at p=.05)  -> {'SIGNAL' if chi>5.99 else 'no signal'}")

print("\n   !! DIRECTION CHECK: does adherence precede or follow the outcome? !!")
# does a recurrent episode happen before or after the adherence years?
rec_ep=[e for e in arf if e['episode_type']=='Recurrent']
print(f"   recurrent episodes: {len(rec_ep)}; onset years {min(e['onset_date'][:4] for e in rec_ep)}-{max(e['onset_date'][:4] for e in rec_ep)}")
yrs=[int(a['year']) for a in adh]; print(f"   adherence years {min(yrs)}-{max(yrs)}")
print("   -> adherence is a per-YEAR series; a cross-sectional mean mixes pre- and post-outcome years (immortal-time / reverse-causation risk)")

print("\n"+"="*70); print("8. MISSINGNESS: structural or informative?"); print("="*70)
import itertools
dose_missing=Counter(); n=0
with open(os.path.join(D,'prophylaxis_doses.csv'), newline='', encoding='utf-8') as f:
    for d in csv.DictReader(f):
        n+=1; dose_missing[(d['status'], 'given_date' if d['given_date'] else 'BLANK')]+=1
print(f"   prophylaxis_doses n={n}")
for k in sorted(dose_missing, key=lambda x:-dose_missing[x]): print(f"      status={k[0]:<12} given_date={k[1]:<10} n={dose_missing[k]}")
print("   -> blank given_date is DETERMINED by status=Missed: 43% 'missingness' is structural, not data loss. Imputing it would be a bug.")
tr=rd('gas_treatment.csv')
print("\n   gas_treatment: treatment_date blank vs treated flag:")
c=Counter((t['treated_for_gas_skin_infection'],'date' if t['treatment_date'] else 'BLANK') for t in tr)
for k in sorted(c,key=lambda x:-c[x]): print(f"      treated={k[0]:<4} {k[1]:<6} n={c[k]}")

print("\n"+"="*70); print("9. THE PLANTED CONFOUNDER: 'Reporting change (notification starts)'"); print("="*70)
init=rd('initiatives.csv')
for i in init: print(f"   {i['initiative_id']} {i['name']:<38} type={i['type']:<22} regions={i['region_ids']:<22} {i['start_date']}->{i['end_date'] or 'ongoing'} effect_on={i['effect_on']}")
mc=rd('monthly_counts.csv')
ri=[i for i in init if i['effect_on']=='reporting'][0]
regs=set(ri['region_ids'].split(';')); start=ri['start_date'][:7]
pre=[int(m['arf_cases']) for m in mc if m['region_id'] in regs and m['year_month']<start]
post=[int(m['arf_cases']) for m in mc if m['region_id'] in regs and m['year_month']>=start]
opre=[int(m['arf_cases']) for m in mc if m['region_id'] not in regs and m['year_month']<start]
opost=[int(m['arf_cases']) for m in mc if m['region_id'] not in regs and m['year_month']>=start]
print(f"\n   reporting-change regions {sorted(regs)} from {start}")
print(f"      affected regions : pre mean={statistics.mean(pre):.2f}/mo  post mean={statistics.mean(post):.2f}/mo   change={(statistics.mean(post)/statistics.mean(pre)-1)*100:+.0f}%")
print(f"      other regions    : pre mean={statistics.mean(opre):.2f}/mo  post mean={statistics.mean(opost):.2f}/mo   change={(statistics.mean(opost)/statistics.mean(opre)-1)*100:+.0f}%")
print("   -> a naive 'ARF is rising in R11/R12!' claim is an ARTEFACT of notification starting. This is the planted trap.")
