import argparse, os
from collections import Counter, defaultdict
import csv
parser = argparse.ArgumentParser()
parser.add_argument("data", help="directory of CSV files")
D = parser.parse_args().data

def rd(n):
    with open(os.path.join(D,n), newline='', encoding='utf-8') as f: return list(csv.DictReader(f))

# Parse the raw analyser feed the way a clinic system would receive it.
# Format: data/README_POCT_HL7.md. Messages are separated by a blank line.
with open(os.path.join(D,'gas_poct_hl7_messages.txt'), encoding='utf-8') as f:
    blocks=[b.strip() for b in f.read().split('\n\n')]
msgs=[]
for b in blocks:
    lines=[l for l in b.splitlines() if l and not l.startswith('#')]
    if not lines: continue
    seg=[l.split('|') for l in lines]
    get=lambda name:[s for s in seg if s[0]==name]
    obx=get('OBX'); nte=get('NTE')
    kv=dict(p.split('=',1) for p in nte[0][3].split(';'))
    st=next(o for o in obx if o[2]=='ST')
    ct=next(o for o in obx if o[2]=='NM' and '99_ROC' in o[3])
    hdr=next(o for o in obx if o[2]=='NM' and '99_ROC' not in o[3])
    msgs.append({'raw':'\n'.join(lines), 'msh10':seg[0][9], 'msh7':seg[0][6], 'sample_id':get('PID')[0][3],
                 'approver':get('OBR')[0][32], 'operator':get('OBR')[0][34], 'run':int(kv['Run']),
                 'device':kv['Device'], 'version':kv['Version'], 'tube':kv['Tube'], 'tube_exp':kv['TubeExp'],
                 'lot':kv['TubeLot'], 'mac':hdr[18], 'analysed':hdr[19], 'result':st[5], 'ct':ct[5],
                 'note':nte[1][3], 'layout':'-'.join(s[0] for s in seg)})
runs={r['message_control_id']:r for r in rd('gas_poct_runs.csv')}

print("="*72); print("25. HL7 FEED INTEGRITY: does the raw analyser feed match the parsed table?"); print("="*72)
ids=Counter(m['msh10'] for m in msgs)
dups={k:n for k,n in ids.items() if n>1}
print(f"  messages in the feed: {len(msgs)}   unique message IDs (MSH-10): {len(ids)}   runs in gas_poct_runs.csv: {len(runs)}")
print(f"  segment layouts: {dict(Counter(m['layout'] for m in msgs))}")
print(f"  message IDs received more than once: {len(dups)}  (extra copies: {sum(n-1 for n in dups.values())})")
groups=defaultdict(list)
for m in msgs: groups[m['msh10']].append(m['raw'])
identical=sum(1 for k in dups if len(set(groups[k]))==1)
print(f"  of those, byte-identical resends: {identical}   copies that differ: {len(dups)-identical}")
first={}
for m in msgs: first.setdefault(m['msh10'],m)
dm=[first[k] for k in dups]
print(f"  duplicated runs by result: {dict(Counter(m['result'] for m in dm))}")
print(f"  duplicated runs by clinic (top 5): {dict(Counter(runs[m['msh10']]['clinic_name'] for m in dm).most_common(5))}")
pos_dup=sum(1 for m in dm if m['result'].lower()=='detected')
print(f"  -> counted naively, the feed shows {len(msgs)} runs, not {len(runs)}: {pos_dup} positives would be double-counted.")
print("     De-duplicate on MSH-10 before counting. The parsed CSV already has.")

print("\n  -- after de-duplication, field by field against gas_poct_runs.csv --")
iso=lambda s: f"{s[:4]}-{s[4:6]}-{s[6:8]}T{s[8:10]}:{s[10:12]}:{s[12:14]}Z"
checks={
 'sample_id':  lambda m,r: m['sample_id']==r['sample_id'],
 'operator':   lambda m,r: m['operator']==r['operator'],
 'device':     lambda m,r: m['device']==r['device_serial'],
 'software':   lambda m,r: m['version']==r['software_version'],
 'tube/lot/expiry': lambda m,r: (m['tube'],m['lot'],m['tube_exp'])==(r['tube_id'],r['tube_lot'],r['tube_expiry']),
 'run number': lambda m,r: m['run']==int(r['run_number']),
 'MAC':        lambda m,r: m['mac']==r['device_mac'],
 'result':     lambda m,r: m['result']==r['interpretation'],
 'Ct (2 dp)':  lambda m,r: (m['ct'] in ('""','') and not r['ct_value']) or (r['ct_value']!='' and m['ct'] not in ('""','') and abs(round(float(m['ct']),2)-float(r['ct_value']))<0.006),
 'approver':   lambda m,r: (m['approver'] if m['approver'] not in ('N/A','System') else '')==r['approver'],
 'abort reason': lambda m,r: (m['note'].split('; ')[1] if '; ' in m['note'] else '')==r['abort_reason'],
 'analysis time': lambda m,r: iso(m['analysed'])==r['analysis_datetime_utc'],
 'message time':  lambda m,r: iso(m['msh7'])==r['message_datetime_utc'],
}
missing=[k for k in first if k not in runs]; extra=[k for k in runs if k not in first]
print(f"  IDs in feed but not CSV: {len(missing)}   in CSV but not feed: {len(extra)}")
for name,fn in checks.items():
    bad=sum(1 for k,m in first.items() if k in runs and not fn(m,runs[k]))
    print(f"    {name:<16} mismatches: {bad}")
appr=Counter(m['approver'] if m['approver'] in ('N/A','System') else 'named person' for m in first.values())
print(f"  approver (OBR-32), de-duplicated: {dict(appr)}  -> {appr['named person']/len(first)*100:.1f}% released by a named person")
