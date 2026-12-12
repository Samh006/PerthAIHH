import argparse, csv, os, statistics
from collections import Counter, defaultdict
parser = argparse.ArgumentParser()
parser.add_argument("data", help="directory of CSV files")
D = parser.parse_args().data

def rd(n):
    with open(os.path.join(D,n), newline='', encoding='utf-8') as f: return list(csv.DictReader(f))
tests=rd('gas_tests.csv'); tr={t['visit_id']:t for t in rd('gas_treatment.csv')}
vis={v['visit_id']:v for v in rd('gas_visits.csv')}; out={o['visit_id']:o for o in rd('gas_outcomes.csv')}

print("="*70); print("16. DOES FAST TESTING -> FASTER TREATMENT? (the payoff chain)"); print("="*70)
rows=defaultdict(list)
for t in tests:
    g=tr.get(t['visit_id'])
    if not g or not g['days_to_treatment']: continue
    rows[t['test_type']].append(int(g['days_to_treatment']))
for k,v in rows.items():
    v.sort(); print(f"  {k:<20} n={len(v):<5} median days_to_treatment={statistics.median(v):.1f}  mean={statistics.mean(v):.2f}  p90={v[len(v)*9//10]}  same-day={sum(1 for x in v if x==0)/len(v)*100:.1f}%")

print("\n  treated-at-all rate by test type:")
for tt in ('PoCT','Laboratory culture'):
    ids=[t['visit_id'] for t in tests if t['test_type']==tt]
    tre=sum(1 for i in ids if tr.get(i,{}).get('treated_for_gas_skin_infection')=='Yes')
    print(f"     {tt:<20} {tre}/{len(ids)} = {tre/len(ids)*100:.1f}% treated")

print("\n  among lab-POSITIVE / PoCT-POSITIVE only (where treatment is indicated):")
def eff(t): return t['result_2_if_repeat'] or t['result_1']
for tt in ('PoCT','Laboratory culture'):
    ids=[t['visit_id'] for t in tests if t['test_type']==tt and eff(t)=='Strep A detected']
    tre=[int(tr[i]['days_to_treatment']) for i in ids if tr.get(i,{}).get('days_to_treatment')]
    trt=sum(1 for i in ids if tr.get(i,{}).get('treated_for_gas_skin_infection')=='Yes')
    print(f"     {tt:<20} positives={len(ids):<5} treated={trt/len(ids)*100:5.1f}%  median days_to_tx={statistics.median(tre) if tre else float('nan'):.1f}")

print("\n  follow-up completion & loss by test type:")
for tt in ('PoCT','Laboratory culture'):
    ids=[t['visit_id'] for t in tests if t['test_type']==tt]
    fu=sum(1 for i in ids if out.get(i,{}).get('follow_up_completed')=='Yes')
    print(f"     {tt:<20} follow_up_completed={fu/len(ids)*100:5.1f}%")

print("\n"+"="*70); print("17. UNTREATED POSITIVES = the actionable worklist"); print("="*70)
untreated=[]
for t in tests:
    if eff(t)!='Strep A detected': continue
    g=tr.get(t['visit_id'],{})
    if g.get('treated_for_gas_skin_infection')!='Yes':
        untreated.append(t)
print(f"  Strep A POSITIVE but not treated: {len(untreated)}")
print("  by test type:", dict(Counter(t['test_type'] for t in untreated)))
print("  of those, referred_for_follow_up=Yes:", sum(1 for t in untreated if tr.get(t['visit_id'],{}).get('referred_for_follow_up')=='Yes'))
print("  of those, follow_up_completed=Yes:", sum(1 for t in untreated if out.get(t['visit_id'],{}).get('follow_up_completed')=='Yes'))
print("  diagnosis mix:", dict(Counter(vis.get(t['visit_id'],{}).get('diagnosis','?') for t in untreated)))
print("\n  invalid/indeterminate tests with NO resolved repeat (silent dropouts):")
unres=[t for t in tests if eff(t) not in ('Strep A detected','Strep A not detected')]
print(f"  unresolved tests: {len(unres)}  ({len(unres)/len(tests)*100:.1f}%)  by result_1:", dict(Counter(t['result_1'] for t in unres)))
print("  of those, repeat_poct_performed=Yes:", sum(1 for t in unres if out.get(t['visit_id'],{}).get('repeat_poct_performed')=='Yes'))
print("  of those, treated anyway:", sum(1 for t in unres if tr.get(t['visit_id'],{}).get('treated_for_gas_skin_infection')=='Yes'))
