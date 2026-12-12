import argparse, csv, os, math, random, statistics
from collections import Counter, defaultdict
parser = argparse.ArgumentParser()
parser.add_argument("data", help="directory of CSV files")
D = parser.parse_args().data

def rd(n):
    with open(os.path.join(D,n), newline='', encoding='utf-8') as f: return list(csv.DictReader(f))
runs = rd('gas_poct_runs.csv')
bad = lambda r: r['interpretation'] in ('Invalid','Indeterminate','Aborted')
base = sum(1 for r in runs if bad(r))/len(runs)

print("="*70); print("4. IS THE DEVICE/OPERATOR VARIATION REAL? (the trap)"); print("="*70)
print(f"baseline failure rate p={base:.4f}")
for field in ('device_serial','operator','clinic_name','tube_lot','software_version'):
    agg=defaultdict(lambda:[0,0])
    for r in runs:
        a=agg[r[field]]; a[1]+=1; a[0]+=1 if bad(r) else 0
    # observed chi-square vs constant-rate null
    chi=sum((b-tot*base)**2/(tot*base*(1-base)) for b,tot in agg.values() if tot*base>0)
    df=len(agg)-1
    # permutation null: shuffle failure labels across runs keeping group sizes
    labels=[1 if bad(r) else 0 for r in runs]
    sizes=[tot for _,tot in agg.values()]
    rnd=random.Random(7); nulls=[]
    for _ in range(400):
        rnd.shuffle(labels); i=0; c=0
        for tot in sizes:
            b=sum(labels[i:i+tot]); i+=tot
            if tot*base>0: c+=(b-tot*base)**2/(tot*base*(1-base))
        nulls.append(c)
    p=sum(1 for x in nulls if x>=chi)/len(nulls)
    mn=statistics.mean(nulls)
    print(f"  {field:<17} groups={len(agg):<4} chi2={chi:8.1f}  null_mean={mn:7.1f}  perm_p={p:.3f}  {'<-- REAL' if p<0.05 else 'indistinguishable from chance'}")

print("\n   worst 'offender' by device, with exact binomial p (uncorrected) and n:")
agg=defaultdict(lambda:[0,0])
for r in runs:
    a=agg[r['device_serial']]; a[1]+=1; a[0]+=1 if bad(r) else 0
def binom_p(b,tot,p):
    return sum(math.comb(tot,k)*p**k*(1-p)**(tot-k) for k in range(b,tot+1))
rows=sorted(agg.items(), key=lambda kv:-kv[1][0]/kv[1][1])[:5]
for k,(b,tot) in rows:
    pv=binom_p(b,tot,base)
    print(f"      {k:<14} {b}/{tot} = {b/tot*100:5.1f}%  one-sided p={pv:.3f}  bonferroni(x{len(agg)})={min(1,pv*len(agg)):.2f}")

print("\n"+"="*70); print("5. EXPIRED TUBES / PROTOCOL DEVIATIONS -> do they predict failure?"); print("="*70)
exp_bad=[0,0]; exp_ok=[0,0]
# compare expiry with the clinic's LOCAL date: analysis_datetime_utc is UTC, so a
# morning run in the NT or QLD carries the previous day's date. The test's
# sample_collection_date is local time and always matches the run's local date.
local_date={t['test_id']:t['sample_collection_date'] for t in rd('gas_tests.csv')}
for r in runs:
    ad=local_date.get(r['test_id']) or r['analysis_datetime_utc'][:10]; ex=r['tube_expiry']
    tgt = exp_bad if (ad and ex and ad>ex) else exp_ok
    tgt[1]+=1; tgt[0]+= 1 if bad(r) else 0
print(f"   runs on EXPIRED tubes : {exp_bad[0]}/{exp_bad[1]} failed  ({exp_bad[0]/exp_bad[1]*100 if exp_bad[1] else 0:.1f}%)")
print(f"   runs on in-date tubes : {exp_ok[0]}/{exp_ok[1]} failed  ({exp_ok[0]/exp_ok[1]*100:.1f}%)")

tests=rd('gas_tests.csv')
tid={t['test_id']:t for t in tests}
dev=defaultdict(lambda:[0,0])
for r in runs:
    t=tid.get(r['test_id'])
    if not t: continue
    k = t['protocol_deviation_detail'] or ('(no deviation)' if t['collected_according_to_protocol']=='Yes' else '(deviation, no detail)')
    a=dev[k]; a[1]+=1; a[0]+=1 if bad(r) else 0
print("\n   failure rate by protocol deviation:")
for k,(b,tot) in sorted(dev.items(), key=lambda kv:-kv[1][0]/max(1,kv[1][1])):
    print(f"      {k:<46} {b:>4}/{tot:<5} {b/tot*100:>6.1f}%")

print("\n   PoCT-vs-lab DISCORDANCE by protocol deviation (does bad sampling cause false results?):")
dd=defaultdict(lambda:[0,0])
def eff(t): return t['result_2_if_repeat'] or t['result_1']
for t in tests:
    if t['test_type']!='PoCT' or not t['lab_culture_result']: continue
    p=eff(t); l=t['lab_culture_result']
    if p not in ('Strep A detected','Strep A not detected'): continue
    k = t['protocol_deviation_detail'] or '(no deviation)'
    a=dd[k]; a[1]+=1; a[0]+= 1 if (p=='Strep A detected')!=(l=='Strep A detected') else 0
for k,(b,tot) in sorted(dd.items(), key=lambda kv:-kv[1][0]/max(1,kv[1][1])):
    print(f"      {k:<46} {b:>4}/{tot:<5} {b/tot*100:>6.1f}% discordant")

print("\n"+"="*70); print("6. Ct VALUES"); print("="*70)
ct=[float(r['ct_value']) for r in runs if r['ct_value']]
print(f"   n with Ct={len(ct)}  median={statistics.median(ct):.1f}  min={min(ct):.1f} max={max(ct):.1f}")
print("   Ct present by interpretation:", {k:v for k,v in Counter(r['interpretation'] for r in runs if r['ct_value']).items()})
# Ct in discordant (FP) vs concordant positives
fp_ct=[];tp_ct=[]
rbyt=defaultdict(list)
for r in runs: rbyt[r['test_id']].append(r)
for t in tests:
    if t['test_type']!='PoCT' or not t['lab_culture_result']: continue
    if eff(t)!='Strep A detected': continue
    cs=[float(x['ct_value']) for x in rbyt.get(t['test_id'],[]) if x['ct_value']]
    if not cs: continue
    (tp_ct if t['lab_culture_result']=='Strep A detected' else fp_ct).append(min(cs))
print(f"   Ct for lab-CONFIRMED positives : n={len(tp_ct)} median={statistics.median(tp_ct):.1f}")
print(f"   Ct for lab-NEGATIVE  positives : n={len(fp_ct)} median={statistics.median(fp_ct):.1f}  <-- high Ct = low load = plausible true-low-burden, not error")
