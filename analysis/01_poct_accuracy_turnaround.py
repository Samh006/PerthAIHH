import argparse, csv, os
from collections import Counter, defaultdict

parser = argparse.ArgumentParser()
parser.add_argument("data", help="directory of CSV files")
D = parser.parse_args().data

def rd(n):
    with open(os.path.join(D,n), newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f))

print("="*70); print("1. PoCT vs LAB CULTURE  (the reference-test 2x2)"); print("="*70)
tests = rd('gas_tests.csv')
print("total tests:", len(tests))
print("by test_type:", Counter(t['test_type'] for t in tests))
print("sample_sent_to_lab:", Counter(t['sample_sent_to_lab'] for t in tests))
# paired: PoCT test with a lab_culture_result
paired = [t for t in tests if t['test_type']=='PoCT' and t['lab_culture_result']]
print("\nPoCT tests WITH lab reference:", len(paired))
# effective PoCT result = result_2 if repeat else result_1
def eff(t):
    return t['result_2_if_repeat'] if t['result_2_if_repeat'] else t['result_1']
cm = Counter()
for t in paired:
    p = eff(t); l = t['lab_culture_result']
    pp = 'pos' if p=='Strep A detected' else ('neg' if p=='Strep A not detected' else 'unresolved:'+p)
    ll = 'pos' if l=='Strep A detected' else 'neg'
    cm[(pp,ll)] += 1
for k in sorted(cm, key=lambda x:-cm[x]): print(f"   PoCT={k[0]:<34} LAB={k[1]:<4} n={cm[k]}")
tp=cm[('pos','pos')]; fp=cm[('pos','neg')]; fn=cm[('neg','pos')]; tn=cm[('neg','neg')]
n=tp+fp+fn+tn
print(f"\n   resolved 2x2: TP={tp} FP={fp} FN={fn} TN={tn}  (n={n})")
if tp+fn: print(f"   sensitivity = {tp/(tp+fn)*100:.1f}%")
if tn+fp: print(f"   specificity = {tn/(tn+fp)*100:.1f}%")
if tp+fp: print(f"   PPV = {tp/(tp+fp)*100:.1f}%")
if tn+fn: print(f"   NPV = {tn/(tn+fn)*100:.1f}%")
print(f"   lab prevalence in paired set = {(tp+fn)/n*100:.1f}%")

print("\n   -- is the lab subset SELECTED? (positivity, PoCT-all vs PoCT-sent-to-lab) --")
allp = [t for t in tests if t['test_type']=='PoCT']
def posrate(rows):
    r=[eff(t) for t in rows]; d=sum(1 for x in r if x=='Strep A detected'); nd=sum(1 for x in r if x=='Strep A not detected')
    return d, nd, (d/(d+nd)*100 if d+nd else 0)
d,nd,pr = posrate(allp); print(f"   all PoCT      : det={d} notdet={nd} positivity={pr:.1f}%")
d,nd,pr = posrate(paired); print(f"   PoCT sent-lab : det={d} notdet={nd} positivity={pr:.1f}%")
sel = [t for t in allp if t['sample_sent_to_lab']=='Yes']
print(f"   PoCT sample_sent_to_lab=Yes: {len(sel)}  of which lab_culture_result present: {sum(1 for t in sel if t['lab_culture_result'])}")

print("\n"+"="*70); print("2. TURNAROUND: the easy honest headline"); print("="*70)
for tt in ('PoCT','Laboratory culture'):
    v = sorted(float(t['result_turnaround_hours']) for t in tests if t['test_type']==tt and t['result_turnaround_hours'])
    if v:
        import statistics
        print(f"   {tt:<20} n={len(v):<6} median={statistics.median(v):.2f}h  mean={statistics.mean(v):.2f}h  p10={v[len(v)//10]:.2f}  p90={v[len(v)*9//10]:.2f}  max={v[-1]:.1f}")

print("\n"+"="*70); print("3. PoCT RUN QUALITY (noise with structure = QC dashboard)"); print("="*70)
runs = rd('gas_poct_runs.csv')
print("runs:", len(runs), " by interpretation:", dict(Counter(r['interpretation'] for r in runs)))
bad = lambda r: r['interpretation'] in ('Invalid','Indeterminate','Aborted')
print(f"overall failure rate: {sum(1 for r in runs if bad(r))/len(runs)*100:.1f}%")
for field in ('software_version','tube_lot','device_serial','operator','run_sequence'):
    agg = defaultdict(lambda:[0,0])
    for r in runs:
        a = agg[r[field]]; a[1]+=1; a[0]+= 1 if bad(r) else 0
    rows = sorted(agg.items(), key=lambda kv: -kv[1][0]/kv[1][1])
    show = rows if len(rows)<=12 else rows[:6]+[('...',[0,0])]+rows[-3:]
    print(f"\n  failure rate by {field}:")
    for k,(b,tot) in show:
        if k=='...': print("      ..."); continue
        print(f"      {k:<22} {b:>5}/{tot:<6} {b/tot*100:>6.1f}%")
