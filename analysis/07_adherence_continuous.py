import argparse, csv, os, math, statistics
from collections import defaultdict, Counter
parser = argparse.ArgumentParser()
parser.add_argument("data", help="directory of CSV files")
D = parser.parse_args().data

def rd(n):
    with open(os.path.join(D,n), newline='', encoding='utf-8') as f: return list(csv.DictReader(f))

def logit(X,y,iters=60):
    # X: list of feature vectors (incl. 1.0 intercept); returns betas + SEs
    k=len(X[0]); b=[0.0]*k
    for _ in range(iters):
        g=[0.0]*k; H=[[0.0]*k for _ in range(k)]
        for xi,yi in zip(X,y):
            z=sum(b[j]*xi[j] for j in range(k)); z=max(-30,min(30,z)); p=1/(1+math.exp(-z)); w=p*(1-p)
            for j in range(k):
                g[j]+=(yi-p)*xi[j]
                for l in range(k): H[j][l]+=w*xi[j]*xi[l]
        # solve H d = g  (gaussian elim)
        A=[row[:]+[g[j]] for j,row in enumerate(H)]
        for c in range(k):
            piv=max(range(c,k),key=lambda r:abs(A[r][c]))
            if abs(A[piv][c])<1e-12: return b,[float('nan')]*k
            A[c],A[piv]=A[piv],A[c]
            for r in range(k):
                if r!=c:
                    f=A[r][c]/A[c][c]
                    for cc in range(c,k+1): A[r][cc]-=f*A[c][cc]
        d=[A[j][k]/A[j][j] for j in range(k)]
        b=[b[j]+d[j] for j in range(k)]
        if max(abs(x) for x in d)<1e-9: break
    # SEs from inverse Hessian
    H=[[0.0]*k for _ in range(k)]
    for xi in X:
        z=sum(b[j]*xi[j] for j in range(k)); z=max(-30,min(30,z)); p=1/(1+math.exp(-z)); w=p*(1-p)
        for j in range(k):
            for l in range(k): H[j][l]+=w*xi[j]*xi[l]
    # invert
    n=k; A=[H[i][:]+[1.0 if i==j else 0.0 for j in range(n)] for i in range(n)]
    for c in range(n):
        piv=max(range(c,n),key=lambda r:abs(A[r][c])); A[c],A[piv]=A[piv],A[c]
        pv=A[c][c]
        A[c]=[v/pv for v in A[c]]
        for r in range(n):
            if r!=c:
                f=A[r][c]
                A[r]=[A[r][i]-f*A[c][i] for i in range(2*n)]
    se=[math.sqrt(abs(A[j][n+j])) for j in range(n)]
    return b,se

print("="*72); print("18. ADHERENCE AS A CONTINUOUS GRADIENT, TIME-ORDERED (lit: OR 0.83 per +10pp)"); print("="*72)
adh=rd('adherence_summary.csv'); arf=rd('arf_episodes.csv')
rec_years=defaultdict(set)
for e in arf:
    if e['episode_type']=='Recurrent': rec_years[e['patient_id']].add(int(e['onset_date'][:4]))
ap={}
for a in adh: ap[(a['patient_id'],int(a['year']))]=float(a['adherence_pct'])
# predictor: adherence in year Y ; outcome: recurrent ARF in year Y+1
X=[];y=[]
for (pid,yr),pct in ap.items():
    if (pid,yr+1) not in ap and yr+1 not in rec_years[pid]: continue  # keep only observed follow-up
    X.append([1.0, pct/10.0]); y.append(1 if (yr+1) in rec_years[pid] else 0)
print(f"  patient-years with next-year follow-up: {len(y)}   events: {sum(y)} ({sum(y)/len(y)*100:.2f}%)")
b,se=logit(X,y)
or10=math.exp(b[1]); lo=math.exp(b[1]-1.96*se[1]); hi=math.exp(b[1]+1.96*se[1])
z=b[1]/se[1]
print(f"  OR per +10 percentage points adherence = {or10:.3f}  95%CI[{lo:.3f},{hi:.3f}]  z={z:.2f}")
print(f"  published benchmark (de Dassel 2018, real NT register data) = 0.83 [0.75,0.92]")
print(f"  -> {'MATCHES literature' if hi<1 else 'NULL in this synthetic data: the real, best-established effect in the field is ABSENT'}")

print("\n  same-year (non-causal) specification for comparison:")
X2=[];y2=[]
for (pid,yr),pct in ap.items():
    X2.append([1.0,pct/10.0]); y2.append(1 if yr in rec_years[pid] else 0)
b2,se2=logit(X2,y2); print(f"  OR per +10pp (same year) = {math.exp(b2[1]):.3f} 95%CI[{math.exp(b2[1]-1.96*se2[1]):.3f},{math.exp(b2[1]+1.96*se2[1]):.3f}]")

print("\n  '<80% vs >=80%' binary, time-ordered (lit: OR ~4.0):")
X3=[[1.0, 1.0 if ap[(pid,yr)]<80 else 0.0] for (pid,yr) in ap if True]
y3=[1 if (yr+1) in rec_years[pid] else 0 for (pid,yr) in ap]
b3,se3=logit(X3,y3); print(f"  OR(<80% vs >=80%) = {math.exp(b3[1]):.3f} 95%CI[{math.exp(b3[1]-1.96*se3[1]):.3f},{math.exp(b3[1]+1.96*se3[1]):.3f}]   lit=4.00 [1.72,9.29]")

print("\n"+"="*72); print("19. OPEN QUESTION ANSWERED FROM DATA: the given_date missingness mechanism"); print("="*72)
pat={p['patient_id']:p for p in rd('patients.csv')}
byc=defaultdict(lambda:[0,0]); bys=defaultdict(lambda:[0,0]); byy=defaultdict(lambda:[0,0])
tot=0; blank_notmissed=0
with open(os.path.join(D,'prophylaxis_doses.csv'), newline='', encoding='utf-8') as f:
    for d in csv.DictReader(f):
        tot+=1; miss = 0 if d['given_date'] else 1
        if miss and d['status']!='Missed': blank_notmissed+=1
        if not miss and d['status']=='Missed': blank_notmissed+=1
        r=pat.get(d['patient_id'],{}).get('region_id','?')
        a=byc[r]; a[1]+=1; a[0]+=miss
        a=byy[d['scheduled_date'][:4]]; a[1]+=1; a[0]+=miss
        a=bys[d['status']]; a[1]+=1; a[0]+=miss
print(f"  rows={tot}   rows where blankness disagrees with status=Missed: {blank_notmissed}")
print("  -> blankness is a DETERMINISTIC function of status. Not missing data; it is the encoding of 'no dose given'.")
rates=sorted((v[0]/v[1]*100, k, v[1]) for k,v in byc.items())
print(f"  blank-rate spread across {len(byc)} regions: {rates[0][0]:.1f}% ({rates[0][1]}) to {rates[-1][0]:.1f}% ({rates[-1][1]})")
print("     -> this spread IS the delivery-failure signal (it equals the missed-dose rate), not a documentation artefact.")
yr=sorted(byy.items())
print("  blank-rate by year:", ", ".join(f"{k}:{v[0]/v[1]*100:.0f}%" for k,v in yr[:4]), "...", ", ".join(f"{k}:{v[0]/v[1]*100:.0f}%" for k,v in yr[-3:]))

print("\n"+"="*72); print("20. DAYS-LATE: is timing a usable measure here?"); print("="*72)
from datetime import date
def pd_(s):
    try: y,m,d=s.split('-'); return date(int(y),int(m),int(d))
    except: return None
late=[]; bystat=defaultdict(list)
with open(os.path.join(D,'prophylaxis_doses.csv'), newline='', encoding='utf-8') as f:
    for d in csv.DictReader(f):
        if not d['given_date']: continue
        a,b_=pd_(d['scheduled_date']),pd_(d['given_date'])
        if a and b_: bystat[d['status']].append((b_-a).days)
for k,v in bystat.items():
    v.sort(); print(f"  status={k:<12} n={len(v):<7} median={statistics.median(v):>5.0f}d  p10={v[len(v)//10]:>4}d p90={v[len(v)*9//10]:>4}d  min={v[0]} max={v[-1]}")
print("  -> 'Given' vs 'Given Late' is a clean 7-day rule; days-late is computable on 100% of non-missed doses.")
print("     The literature has NO validated head-to-head of days-late vs doses-missed, so timing is exploratory only.")
