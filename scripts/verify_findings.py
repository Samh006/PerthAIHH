"""Re-check every numbered claim in docs/data-findings.md against the CSVs in data/.

Usage, from the repo root:
    pip install pandas tzdata        # tzdata is only needed on Windows
    python scripts/verify_findings.py            # or: python scripts/verify_findings.py path/to/data

Prints one line per claim: PASS or FAIL, the claim ID from the doc, and what was measured.
On FAIL it also prints the value the doc states. Exits with status 1 if any claim fails.
Read-only: it never writes to data/.
"""
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, '..', 'data')
TZ = {'WA': 'Australia/Perth', 'NT': 'Australia/Darwin', 'QLD': 'Australia/Brisbane',
      'SA': 'Australia/Adelaide', 'NSW': 'Australia/Sydney'}


def load(name):
    return pd.read_csv(os.path.join(DATA, name + '.csv'), dtype=str, keep_default_na=False, na_values=[''])


T = {f[:-4]: load(f[:-4]) for f in sorted(os.listdir(DATA)) if f.endswith('.csv')}
dd = T.pop('data_dictionary')
dd['blank_pct'] = dd.blank_pct.astype(float)
failures = []


def plain(x):
    """numpy scalars -> plain Python, so output reads cleanly."""
    if isinstance(x, dict):
        return {plain(k): plain(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return type(x)(plain(v) for v in x)
    return x.item() if isinstance(x, np.generic) else x


def check(cid, desc, got, expected):
    got = plain(got)
    ok = got == expected
    if not ok:
        failures.append(cid)
    print(f"{'PASS' if ok else 'FAIL'}  {cid:<4} {desc}: {got}" + ('' if ok else f"\n            doc says: {expected}"))


def dates(df, *cols):
    for c in cols:
        df[c] = pd.to_datetime(df[c])
    return df


com = dates(T['communities'].merge(T['regions'][['region_id', 'jurisdiction']], on='region_id'), 'poct_start_date')
pat = dates(T['patients'].copy(), 'date_of_birth', 'register_entry_date', 'death_date')
arf = dates(T['arf_episodes'].copy(), 'onset_date')
rhd = dates(T['rhd_diagnoses'].copy(), 'diagnosis_date')
ech = dates(T['echocardiograms'].copy(), 'echo_date')
sur = dates(T['surgery'].copy(), 'surgery_date')
dos = dates(T['prophylaxis_doses'].copy(), 'scheduled_date', 'given_date')
par = dates(T['gas_participants'].copy(), 'date_of_birth', 'consent_date')
vis = dates(T['gas_visits'].copy(), 'visit_date')
tst = dates(T['gas_tests'].copy(), 'sample_collection_date')
trt = dates(T['gas_treatment'].copy(), 'treatment_date')
run = T['gas_poct_runs'].copy()
trt['days_to_treatment'] = trt.days_to_treatment.astype(float)

# One wide row per visit: visit + participant + community + test + treatment + outcome.
V = (vis.merge(par[['participant_id', 'consent_date', 'date_of_birth', 'community_of_residence']], on='participant_id')
        .merge(com[['community_id', 'clinic_name', 'poct_start_date', 'region_id', 'jurisdiction']], on='community_id')
        .merge(tst, on='visit_id', how='left').merge(trt, on='visit_id', how='left')
        .merge(T['gas_outcomes'], on='visit_id', how='left'))

print(f"Checking data in {os.path.abspath(DATA)}\n")
print('--- S: structure and integrity ---')

check('S1', 'rows per table', {k: len(v) for k, v in T.items()},
      {'adherence_summary': 52461, 'age_bands': 6, 'arf_episodes': 7702, 'communities': 59, 'echocardiograms': 58148,
       'gas_outcomes': 11509, 'gas_participants': 8133, 'gas_poct_runs': 6200, 'gas_tests': 11509,
       'gas_treatment': 11509, 'gas_visits': 12567, 'initiatives': 6, 'monthly_counts': 3840, 'patients': 10394,
       'population': 3840, 'prophylaxis_doses': 568433, 'regions': 20, 'rhd_diagnoses': 7441, 'surgery': 1987})

keys = {'adherence_summary': ['patient_id', 'year'], 'monthly_counts': ['region_id', 'year_month'],
        'population': ['region_id', 'year', 'age_band', 'indigenous_status']}
dups = {k: int(v.duplicated(keys.get(k, [v.columns[0]])).sum() + v.duplicated().sum()) for k, v in T.items()}
check('S2', 'tables with duplicate keys or rows', {k: n for k, n in dups.items() if n}, {})

FK = [('communities', 'region_id', 'regions', 'region_id'), ('patients', 'region_id', 'regions', 'region_id'),
      ('patients', 'community_id', 'communities', 'community_id'),
      ('arf_episodes', 'preceding_gas_visit_id', 'gas_visits', 'visit_id'),
      ('gas_participants', 'patient_id', 'patients', 'patient_id'),
      ('gas_participants', 'community_of_residence', 'communities', 'community_id'),
      ('gas_participants', 'community_currently_staying_in', 'communities', 'community_id'),
      ('gas_visits', 'participant_id', 'gas_participants', 'participant_id'),
      ('gas_visits', 'community_id', 'communities', 'community_id'),
      ('gas_poct_runs', 'test_id', 'gas_tests', 'test_id'),
      ('population', 'region_id', 'regions', 'region_id'), ('monthly_counts', 'region_id', 'regions', 'region_id')]
FK += [(t, 'patient_id', 'patients', 'patient_id') for t in
       ('arf_episodes', 'rhd_diagnoses', 'echocardiograms', 'surgery', 'prophylaxis_doses', 'adherence_summary')]
FK += [(t, 'visit_id', 'gas_visits', 'visit_id') for t in ('gas_tests', 'gas_treatment', 'gas_outcomes', 'gas_poct_runs')]
orph = {f'{c}.{col}': int((~T[c][col].dropna().isin(set(T[p][pc]))).sum()) for c, col, p, pc in FK}
check('S3', f'foreign keys with orphans (of {len(FK)} checked)', {k: n for k, n in orph.items() if n}, {})

probs = []
for _, r in dd.iterrows():
    t, c = r['table'][:-4], r['column']
    if c not in T[t].columns:
        probs.append(f'missing {t}.{c}'); continue
    s = T[t][c]
    if abs(100 * s.isna().mean() - r['blank_pct']) > 0.5:
        probs.append(f'blank% {t}.{c}')
    if isinstance(r['allowed_values'], str) and c not in ('other_symptoms', 'region_ids'):
        allowed = {v.strip() for v in r['allowed_values'].split(' | ')}
        if (~s.dropna().isin(allowed)).any():
            probs.append(f'values {t}.{c}')
for t, df in T.items():
    probs += [f'undocumented {t}.{c}' for c in set(df.columns) - set(dd[dd.table == t + '.csv'].column)]
check('S4', 'columns that disagree with data_dictionary.csv (blank %, allowed values, missing)', probs, [])


def life(df, col):
    x = df.merge(pat[['patient_id', 'death_date', 'date_of_birth']], on='patient_id')
    return int(((x[col] > x.death_date) | (x[col] < x.date_of_birth)).sum())


bad = {
    'register entry before birth or death before entry': int(((pat.register_entry_date < pat.date_of_birth) | (pat.death_date < pat.register_entry_date)).sum()),
    'ARF onset outside life': life(arf, 'onset_date'), 'RHD diagnosis outside life': life(rhd, 'diagnosis_date'),
    'echo outside life': life(ech, 'echo_date'), 'surgery outside life': life(sur, 'surgery_date'),
    'dose scheduled or given after death': life(dos, 'scheduled_date') + life(dos[dos.given_date.notna()], 'given_date'),
    'visit before consent or birth': int(((V.visit_date < V.consent_date) | (V.visit_date < V.date_of_birth)).sum()),
    'sample date != visit date': int((V.sample_collection_date.notna() & (V.sample_collection_date != V.visit_date)).sum()),
    'treatment before visit': int((V.treatment_date < V.visit_date).sum()),
    'days_to_treatment != dates': int((V.treatment_date.notna() & ((V.treatment_date - V.visit_date).dt.days != V.days_to_treatment)).sum()),
    'ARF episode_type out of date order': int(((arf.sort_values('onset_date').groupby('patient_id').cumcount() == 0)
                                               != (arf.sort_values('onset_date').episode_type == 'First')).sum()),
}
check('S5', 'date and sequence violations', {k: v for k, v in bad.items() if v}, {})

g = dos.assign(year=dos.scheduled_date.dt.year.astype(str)).groupby(['patient_id', 'year']).agg(s=('dose_id', 'size'), gv=('given_date', 'count')).reset_index()
m = T['adherence_summary'].merge(g, on=['patient_id', 'year'], how='outer')
a2 = arf.merge(pat[['patient_id', 'region_id', 'indigenous_status']], on='patient_id').assign(year_month=lambda d: d.onset_date.dt.strftime('%Y-%m'))
g2 = a2.groupby(['region_id', 'year_month']).agg(n=('episode_id', 'size'), rec=('episode_type', lambda s: (s == 'Recurrent').sum()),
                                                  ind=('indigenous_status', lambda s: (s == 'Indigenous').sum())).reset_index()
mc = T['monthly_counts'].merge(g2, on=['region_id', 'year_month'], how='left').fillna(0)
ipop = T['population'][T['population'].indigenous_status == 'Indigenous'].assign(p=lambda d: d.population.astype(int)).groupby(['region_id', 'year']).p.sum().rename('ipop').reset_index()
mc = mc.assign(year=mc.year_month.str[:4]).merge(ipop, on=['region_id', 'year'])
derived = {
    'adherence doses_scheduled/given': int(((m.s != m.doses_scheduled.astype(float)) | (m.gv != m.doses_given.astype(float))).sum()),
    'adherence_pct': int(((100 * m.gv / m.s - m.adherence_pct.astype(float)).abs() > 0.1).sum()),
    'monthly arf_cases/recurrent/indigenous': int(((mc.arf_cases.astype(int) != mc.n) | (mc.arf_recurrent.astype(int) != mc.rec) | (mc.arf_cases_indigenous.astype(int) != mc.ind)).sum()),
    'monthly rate_per_100k': int(((1e5 * mc.arf_cases_indigenous.astype(int) / mc.ipop - mc.rate_per_100k_indigenous.astype(float)).abs() > 0.05).sum()),
}
check('S6', 'summary tables that do not match a recompute from raw rows', {k: v for k, v in derived.items() if v}, {})

run['adt'] = pd.to_datetime(run.analysis_datetime_utc)
rv = run.merge(V[['visit_id', 'clinic_where_tested', 'sample_collection_date', 'jurisdiction', 'result_1', 'result_2_if_repeat', 'poct_start_date', 'visit_date']], on='visit_id')
words = {'Strep A detected': 'Detected', 'Strep A not detected': 'Not Detected', 'Assay Invalid. Repeat Assay.': 'Invalid',
         'Error Assay Aborted.': 'Aborted', 'Strep A Indeterminate. Repeat Assay.': 'Indeterminate'}
expect = np.where(rv.run_sequence == '1', rv.result_1, rv.result_2_if_repeat)
poct = V[V.test_type == 'PoCT']
pc = {
    'PoCT tests with no run': int((~poct.test_id.isin(run.test_id)).sum()),
    'lab tests with a run': int(V[V.test_type == 'Laboratory culture'].test_id.isin(run.test_id).sum()),
    'run result != gas_tests result': int((pd.Series(expect).map(words).values != rv.interpretation.values).sum()),
    'PoCT before community poct_start_date': int((poct.poct_start_date.isna() | (poct.visit_date < poct.poct_start_date)).sum()),
    'clinics with != 1 analyser': int((run.groupby('clinic_name').device_serial.nunique() != 1).sum() + (run.groupby('device_serial').clinic_name.nunique() != 1).sum()),
    'run clinic != visit clinic': int((rv.clinic_name != rv.clinic_where_tested).sum()),
    'runs on expired tubes': int((run.adt.dt.tz_localize(None).dt.normalize() > pd.to_datetime(run.tube_expiry)).sum()),
    'message sent before analysis': int((pd.to_datetime(run.message_datetime_utc) < run.adt).sum()),
    'Detected without Ct, or Ct on non-Detected': int(((run.interpretation == 'Detected') != run.ct_value.notna()).sum()),
}
check('S7', 'PoCT run inconsistencies', {k: v for k, v in pc.items() if v}, {})
check('S8', 'PoCT tests by number of analyser runs {runs: tests}', run.test_id.value_counts().value_counts().sort_index().to_dict(), {1: 5644, 2: 278})

print('\n--- D: things that can mislead an analysis ---')

with open(os.path.join(DATA, 'gas_poct_hl7_messages.txt'), encoding='utf-8') as fh:
    msgs = [b.strip() for b in fh.read().split('\n\n') if b.strip() and not b.lstrip().startswith('#')]
rows = []
for msg in msgs:
    seg = [line.split('|') for line in msg.splitlines() if not line.startswith('#')]
    by = lambda n: [s for s in seg if s[0] == n]
    nte, obx = by('NTE'), by('OBX')
    kv = dict(p.split('=', 1) for p in nte[0][3].split(';'))
    hdr = next(o for o in obx if o[2] == 'NM' and '99_ROC' not in o[3])
    ctl = next(o for o in obx if o[2] == 'NM' and '99_ROC' in o[3])
    st = next(o for o in obx if o[2] == 'ST')
    rows.append({'raw': msg, 'message_control_id': seg[0][9], 'h_sample_id': by('PID')[0][3], 'h_approver': by('OBR')[0][32],
                 'h_operator': by('OBR')[0][34], 'h_run_number': int(kv['Run']), 'h_device_serial': kv['Device'],
                 'h_software_version': kv['Version'], 'h_tube_id': kv['Tube'], 'h_tube_expiry': kv['TubeExp'], 'h_tube_lot': kv['TubeLot'],
                 'h_device_mac': hdr[18], 'h_analysis': hdr[19], 'h_msg': seg[0][6], 'h_interpretation': st[5], 'h_ct': ctl[5], 'h_note': nte[1][3]})
H = pd.DataFrame(rows)
dup = H[H.message_control_id.duplicated(keep=False)]
exact = int((dup.groupby('message_control_id').raw.nunique() == 1).sum())
check('D1', 'HL7 messages / unique message IDs / IDs sent twice / of which byte-identical',
      (len(H), H.message_control_id.nunique(), int(H.message_control_id.duplicated().sum()), exact), (6239, 6200, 39, 39))

J = run.merge(H.drop_duplicates('message_control_id'), on='message_control_id', how='outer', indicator=True)
mis = {'not in both files': int((J._merge != 'both').sum())}
for c in ('sample_id', 'operator', 'device_serial', 'software_version', 'tube_id', 'tube_expiry', 'tube_lot', 'device_mac', 'interpretation'):
    mis[c] = int((J[c].fillna('') != J['h_' + c].fillna('')).sum())
mis['run_number'] = int((J.run_number.astype(int) != J.h_run_number).sum())
mis['approver'] = int((J.approver.fillna('') != J.h_approver.replace({'N/A': '', 'System': ''})).sum())
mis['ct_value'] = int(((pd.to_numeric(J.h_ct.replace('""', np.nan)).round(2).fillna(-1) - J.ct_value.astype(float).fillna(-1)).abs() > 0.006).sum())
mis['analysis time'] = int((pd.to_datetime(J.h_analysis, format='%Y%m%d%H%M%S%z') != pd.to_datetime(J.analysis_datetime_utc)).sum())
mis['message time'] = int((pd.to_datetime(J.h_msg, format='%Y%m%d%H%M%S%z') != pd.to_datetime(J.message_datetime_utc)).sum())
mis['abort reason'] = int((J.h_note.str.split('; ').str[1].fillna('') != J.abort_reason.fillna('')).sum())
check('D2', 'after dropping duplicates, HL7 vs CSV fields that disagree', {k: v for k, v in mis.items() if v}, {})
ap = J.h_approver.where(J.h_approver.isin(['N/A', 'System']), 'a named login').value_counts().to_dict()
check('D2b', 'HL7 approver (OBR-32) values, de-duplicated', ap, {'N/A': 4185, 'a named login': 1856, 'System': 159})

mon = T['monthly_counts'].assign(y=lambda d: d.year_month.str[:4].astype(int), n=lambda d: d.arf_cases.astype(int))
r610 = mon[mon.region_id.isin(['R06', 'R07', 'R08', 'R09', 'R10']) & mon.y.between(2013, 2016)].groupby('y').n.sum().to_dict()
check('D3', 'ARF cases per year in R06-R10 (I03 reporting change starts 2015)', r610, {2013: 48, 2014: 42, 2015: 91, 2016: 97})

vm = vis.visit_date.dt.to_period('M').astype(str).value_counts()
check('D4', 'last visit date; visits in Dec 2023, Dec 2024, Dec 2025',
      (str(vis.visit_date.max().date()), int(vm['2023-12']), int(vm['2024-12']), int(vm['2025-12'])), ('2025-12-15', 427, 374, 202))

vm_full = vm.drop('2025-12')
mo = pd.Series(vm_full.index.str[5:].astype(int), index=vm_full.index)
arf_mo = arf.onset_date.dt.month.value_counts()
check('D5', 'mean visits/month Jan-Feb vs Jul-Sep; 4 busiest ARF onset months',
      (round(vm_full[mo.isin([1, 2])].mean()), round(vm_full[mo.isin([7, 8, 9])].mean()), sorted(arf_mo.nlargest(4).index.tolist())),
      (443, 270, [1, 2, 3, 12]))
WET = {11, 12, 1, 2, 3, 4}
tv = V[V.test_type.notna()]
wet_mask = tv.visit_date.dt.month.isin(WET)
pos_eff = (tv.result_2_if_repeat.fillna(tv.result_1) == 'Strep A detected')
check('D5b', 'positivity % wet (Nov-Apr) vs dry (May-Oct): flat, unlike volume',
      (round(100 * pos_eff[wet_mask].mean(), 1), round(100 * pos_eff[~wet_mask].mean(), 1)), (42.7, 42.1))

# D16: quiet-site flags, mirroring analysis/08 section 23 (tests per community-month)
tc = tv.assign(ym=tv.visit_date.dt.strftime('%Y-%m')).groupby(['community_id', 'ym']).size()
cmon = {k: int(v) for k, v in tc.items()}
act = tc.reset_index().groupby('community_id').ym.apply(set).to_dict()


def quiet(drop_month=None, by_season=False):
    allm = sorted({m for _, m in cmon if m != drop_month})
    out = []
    for cid, ms in act.items():
        if len(ms) < 6:
            continue
        span = [m for m in allm if min(ms) <= m <= max(ms)]
        pools = ([[m for m in span if (int(m[5:]) in WET) == w] for w in (True, False)] if by_season else [span])
        for pool in pools:
            if by_season and len(pool) < 3:
                continue
            med = float(np.median([cmon.get((cid, m), 0) for m in pool]))
            if med < 3:
                continue
            out += [m for m in pool if cmon.get((cid, m), 0) <= med * 0.4]
    return len(out), sum(int(m[5:]) in WET for m in out), sum(m == '2025-12' for m in out)


check('D16', 'quiet-site flags (n, wet, in partial Dec 2025): all-year baseline vs same-season baseline without Dec 2025',
      (quiet(), quiet('2025-12', by_season=True)), ((123, 41, 8), (88, 41, 0)))

mt = vis.assign(ym=vis.visit_date.dt.to_period('M')).groupby(['community_id', 'ym']).size().unstack(fill_value=0)
zeros = {}
for cid, row in mt.iterrows():
    after_first = row[row[row > 0].index.min():]
    if (after_first == 0).any():
        zeros[cid] = int((after_first == 0).sum())
check('D6', 'communities with months of zero visits after their first visit {community: months}', zeros,
      {'C005': 4, 'C007': 2, 'C010': 2, 'C013': 4, 'C014': 3, 'C015': 1, 'C016': 1, 'C021': 2, 'C024': 2,
       'C027': 3, 'C034': 1, 'C048': 6, 'C049': 3, 'C055': 5})
c5 = [str(p) for p, n in mt.loc['C005'].items() if n == 0]
check('D6b', 'C005 zero-visit months', c5, ['2024-11', '2024-12', '2025-01', '2025-02'])

run['fail'] = run.interpretation.isin(['Invalid', 'Indeterminate', 'Aborted'])
lot = run.groupby('tube_lot').fail.mean() * 100
sb = run[run.clinic_name == 'Sandy Beach Health Centre']
check('D7', 'failed runs (invalid/indeterminate/aborted) n, %; Sandy Beach failed/runs; failure % range across tube lots',
      (int(run.fail.sum()), round(100 * run.fail.mean(), 1), (int(sb.fail.sum()), len(sb)), (round(lot.min(), 1), round(lot.max(), 1))),
      (308, 5.0, (8, 61), (3.5, 6.7)))

check('D8', 'first result positive but not treated; first result negative but treated',
      (int(((V.result_1 == 'Strep A detected') & (V.treated_for_gas_skin_infection == 'No')).sum()),
       int(((V.result_1 == 'Strep A not detected') & (V.treated_for_gas_skin_infection == 'Yes')).sum())), (495, 945))

local = [pd.Timestamp(a).tz_convert(TZ[j]).date() for a, j in zip(rv.analysis_datetime_utc, rv.jurisdiction)]
same = int((pd.to_datetime(pd.Series(local)) == rv.sample_collection_date.reset_index(drop=True)).sum())
utc_same = int((rv.adt.dt.tz_localize(None).dt.normalize() == rv.sample_collection_date).sum())
check('D9', 'runs whose analysis date matches sample date: local time / naive UTC / total', (same, utc_same, len(rv)), (6200, 5484, 6200))

after = V.poct_start_date.notna() & (V.visit_date >= V.poct_start_date)
check('D10', 'visits flagged poct_available=No on/after the community PoCT start; =Yes before it',
      (int(((V.poct_available == 'No') & after).sum()), int(((V.poct_available == 'Yes') & ~after).sum())), (4, 0))

inel = vis[vis.eligible_for_poct_trial == 'No'].visit_id
check('D11', 'ineligible visits; of those with a test/treatment/outcome row',
      (len(inel), int(sum(inel.isin(T[t].visit_id).sum() for t in ('gas_tests', 'gas_treatment', 'gas_outcomes')))), (1058, 0))

last = ech.dropna(subset=['priority']).sort_values('echo_date').groupby('patient_id').priority.last()
check('D12', 'patients whose current_priority differs from their latest echo priority / patients with an echo priority',
      (int((pat.set_index('patient_id').current_priority.reindex(last.index) != last).sum()), len(last)), (9, 7417))

check('D13', 'participants staying away from home community; visits recorded outside residence community',
      (int((par.community_of_residence != par.community_currently_staying_in).sum()), int((V.community_id != V.community_of_residence).sum())), (468, 0))

dev = tst.collected_according_to_protocol == 'No'
check('D14', 'tests not collected to protocol n, %', (int(dev.sum()), round(100 * dev.mean(), 1)), (649, 5.6))

pns = pat[pat.indigenous_status_detail == 'Prefer not to say'].indigenous_status.value_counts().to_dict()
check('D15', 'register patients who answered "Prefer not to say", by the indigenous_status they were given', pns, {'Indigenous': 137, 'Non-Indigenous': 14})

print('\n--- L: links between the trial and the register ---')
lp = par.dropna(subset=['patient_id']).merge(pat[['patient_id', 'sex', 'date_of_birth']], on='patient_id', suffixes=('', '_p'))
check('L1', 'trial participants with a register patient_id; sex or DOB mismatches',
      (len(lp), int(((lp.sex != lp.sex_p) | (lp.date_of_birth != lp.date_of_birth_p)).sum())), (349, 0))
la = arf.dropna(subset=['preceding_gas_visit_id']).merge(vis[['visit_id', 'visit_date']], left_on='preceding_gas_visit_id', right_on='visit_id')
gap = (la.onset_date - la.visit_date).dt.days
check('L2', 'ARF episodes linked to an earlier trial visit; gap days min/median/max; by year',
      (len(la), (int(gap.min()), int(gap.median()), int(gap.max())), la.onset_date.dt.year.value_counts().sort_index().to_dict()),
      (49, (16, 31, 42), {2023: 10, 2024: 17, 2025: 22}))

print('\n--- A: early descriptive results (not causal) ---')
V['group'] = np.where(V.poct_start_date.isna(), 'never PoCT', np.where(after, 'after PoCT start', 'before PoCT start'))
V['pos'] = (V.result_1 == 'Strep A detected') | (V.result_2_if_repeat == 'Strep A detected')
tp = V[V.pos & (V.treated_for_gas_skin_infection == 'Yes')]
a1 = {g: (len(d), round(d.days_to_treatment.mean(), 2), round(100 * (d.days_to_treatment == 0).mean(), 1)) for g, d in tp.groupby('group')}
check('A1', 'treated positives by group: (n, mean days to treatment, % same day)', a1,
      {'after PoCT start': (2339, 0.43, 71.2), 'before PoCT start': (1519, 3.23, 35.4), 'never PoCT': (524, 3.22, 36.6)})
tested = V[V.test_type.notna()]
check('A2', 'positivity % of tested visits by group', {g: round(100 * d.pos.mean(), 1) for g, d in tested.groupby('group')},
      {'after PoCT start': 42.6, 'before PoCT start': 41.8, 'never PoCT': 43.5})
check('A3', 'positives not treated % by group',
      {g: round(100 * (d.treated_for_gas_skin_infection == 'No').mean(), 1) for g, d in V[V.pos].groupby('group')},
      {'after PoCT start': 7.4, 'before PoCT start': 13.4, 'never PoCT': 13.2})
p = V[(V.test_type == 'PoCT') & V.lab_culture_result.notna()]
final = p.result_2_if_repeat.fillna(p.result_1)
tp_, fn_ = int(((final == 'Strep A detected') & (p.lab_culture_result == 'Strep A detected')).sum()), int(((final == 'Strep A not detected') & (p.lab_culture_result == 'Strep A detected')).sum())
fp_, tn_ = int(((final == 'Strep A detected') & (p.lab_culture_result == 'Strep A not detected')).sum()), int(((final == 'Strep A not detected') & (p.lab_culture_result == 'Strep A not detected')).sum())
resolved = tp_ + fn_ + fp_ + tn_
check('A4', 'PoCT vs lab culture: samples with both, still invalid, resolved, concordant, concordance %; TP FN FP TN',
      (len(p), len(p) - resolved, resolved, tp_ + tn_, round(100 * (tp_ + tn_) / resolved, 1), (tp_, fn_, fp_, tn_)),
      (1833, 30, 1803, 1746, 96.8, (751, 17, 40, 995)))
check('A5', 'communities starting PoCT per quarter', com.poct_start_date.dropna().dt.to_period('Q').astype(str).value_counts().sort_index().to_dict(),
      {'2023Q3': 9, '2023Q4': 6, '2024Q1': 5, '2024Q2': 3, '2024Q3': 4, '2024Q4': 8, '2025Q1': 3})
check('A6', 'communities: in trial with PoCT / in trial, never PoCT / not in trial / not in trial but with visits',
      (int(((com.in_gas_trial == 'Yes') & com.poct_start_date.notna()).sum()), int(((com.in_gas_trial == 'Yes') & com.poct_start_date.isna()).sum()),
       int((com.in_gas_trial == 'No').sum()), int(com[com.in_gas_trial == 'No'].community_id.isin(vis.community_id).sum())), (38, 5, 16, 0))

# A7: the README headline, mirroring analysis/08 section 21 (unit = treated visit)
tvv = tested[tested.days_to_treatment.notna()].copy()
tvv['t'] = tvv.poct_start_date.notna()
tvv['post'] = tvv.t & (tvv.visit_date >= tvv.poct_start_date)
tvv['ym'] = tvv.visit_date.dt.strftime('%Y-%m')
tpre, tpost = tvv[tvv.t & ~tvv.post], tvv[tvv.post]
ctl = tvv[~tvv.t]
cpre, cpost = ctl[ctl.ym.isin(set(tpre.ym))], ctl[ctl.ym.isin(set(tpost.ym))]
did = (tpost.days_to_treatment.mean() - tpre.days_to_treatment.mean()) - (cpost.days_to_treatment.mean() - cpre.days_to_treatment.mean())
sdp = lambda d: round(100 * (d.days_to_treatment == 0).mean(), 1)
check('A7', 'rollout DiD: control communities with data; DiD days; same-day % of treated visits (pre, post, controls); treated visits after a non-positive result',
      (sorted(ctl.community_id.unique()), round(did, 2), (sdp(tpre), sdp(tpost), sdp(ctl)), int((~tvv.pos).sum())),
      (['C003', 'C011', 'C012', 'C013', 'C034'], -2.24, (47.1, 76.2, 47.9), 974))

print('\n--- C: the care cascade (analysis/10_care_cascade.py) ---')
import math


def fisher2(a, b, c, d):
    r1, r2, c1, n = a + b, c + d, a + c, a + b + c + d
    p = lambda x: math.comb(r1, x) * math.comb(r2, c1 - x) / math.comb(n, c1)
    obs = p(a)
    return sum(p(x) for x in range(max(0, c1 - r2), min(r1, c1) + 1) if p(x) <= obs * (1 + 1e-9))


PV = V[V.pos].copy()
PV['untreated'] = PV.treated_for_gas_skin_infection == 'No'
frac = lambda d: (int(d.untreated.sum()), len(d))
check('C1', 'positives left untreated: lab vs PoCT pathway; rollout before / after start / never-PoCT',
      (frac(PV[PV.test_type == 'Laboratory culture']), frac(PV[PV.test_type == 'PoCT']),
       tuple(frac(PV[PV.group == g]) for g in ('before PoCT start', 'after PoCT start', 'never PoCT'))),
      ((316, 2361), (187, 2524), ((236, 1755), (187, 2526), (80, 604))))
check('C2', 'follow-up completed: untreated positives vs treated positives',
      ((int((PV[PV.untreated].follow_up_completed == 'Yes').sum()), int(PV.untreated.sum())),
       (int((PV[~PV.untreated].follow_up_completed == 'Yes').sum()), int((~PV.untreated).sum()))),
      ((36, 503), (1828, 4382)))
arf_after = set(arf.preceding_gas_visit_id.dropna())
RP = PV.merge(par[['participant_id', 'patient_id']].rename(columns={'patient_id': 'pid'}), on='participant_id')
RP = RP[RP.pid.notna()].assign(arf_after=lambda d: d.visit_id.isin(arf_after))
ku, nu = int(RP[RP.untreated].arf_after.sum()), int(RP.untreated.sum())
kt, nt = int(RP[~RP.untreated].arf_after.sum()), int((~RP.untreated).sum())
check('C3', 'register patients: ARF within 6 weeks after an untreated vs treated positive; Fisher exact p',
      ((ku, nu), (kt, nt), round(fisher2(ku, nu - ku, kt, nt - kt), 3)), ((10, 25), (38, 203), 0.02))
TX = RP[~RP.untreated]
ks, ns = int(TX[TX.days_to_treatment == 0].arf_after.sum()), int((TX.days_to_treatment == 0).sum())
kd, nd = int(TX[TX.days_to_treatment > 0].arf_after.sum()), int((TX.days_to_treatment > 0).sum())
check('C4', 'register patients, treated: ARF after same-day vs 1-7 day treatment; Fisher exact p',
      ((ks, ns), (kd, nd), round(fisher2(ks, ns - ks, kd, nd - kd), 2)), ((19, 103), (19, 100), 1.0))

# C5: region-month positives vs ARF, region and calendar-month means removed (as analysis/10 s.28)
rm = tested[tested.visit_date < '2025-12-01'].merge(com[['community_id', 'region_id']], on='community_id', suffixes=('', '_c'))
rm = rm.assign(ym=rm.visit_date.dt.strftime('%Y-%m')).groupby(['region_id', 'ym']).agg(posn=('pos', 'sum'), tests=('pos', 'size')).reset_index()
mcx = T['monthly_counts'].rename(columns={'year_month': 'ym'}).assign(arf=lambda d: d.arf_cases.astype(int))
rm = rm.merge(mcx[['region_id', 'ym', 'arf']], on=['region_id', 'ym']).sort_values(['region_id', 'ym'])
rm['arf0'] = rm.arf
tw = lambda s, d: (lambda r: r - r.groupby(d.ym).transform('mean'))(s - s.groupby(d.region_id).transform('mean'))
P0, T0, A0 = tw(rm.posn.astype(float), rm), tw(rm.tests.astype(float), rm), tw(rm.arf0.astype(float), rm)
beyond = P0 - (P0 * T0).sum() / (T0 * T0).sum() * T0
cells = tested[tested.visit_date < '2025-12-01'].assign(ym=lambda d: d.visit_date.dt.strftime('%Y-%m')).groupby(['community_id', 'ym']).pos.agg(['sum', 'size'])
cells = cells[cells['size'] >= 5]
pp = cells['sum'].sum() / cells['size'].sum()
disp = (((cells['sum'] - cells['size'] * pp) ** 2) / (cells['size'] * pp * (1 - pp))).sum() / (len(cells) - 1)
check('C5', 'same-month positives vs ARF r: raw, beyond test volume; positivity dispersion ratio (1 = chance)',
      (round(float(np.corrcoef(P0, A0)[0, 1]), 2), round(float(np.corrcoef(beyond, A0)[0, 1]), 2), round(float(disp), 2)),
      (0.44, -0.01, 0.99))

print('\n--- M: the mentor\'s questions (analysis/11_mentor_questions.py) ---')
TM = tested[tested.visit_date < '2025-12-01'].copy()
TM['ym'] = TM.visit_date.dt.to_period('M')
TM['wet'] = TM.visit_date.dt.month.isin(WET)
mon_n = TM.groupby('ym').size()
fit = mon_n.groupby(mon_n.index.month).transform('mean')
r2 = 1 - ((mon_n - fit) ** 2).sum() / ((mon_n - mon_n.mean()) ** 2).sum()
per_month = TM.groupby([TM.visit_date.dt.year, 'wet']).agg(n=('ym', 'size'), m=('ym', 'nunique'))
wd = {int(y): round(float((per_month.loc[(y, True), 'n'] / per_month.loc[(y, True), 'm'])
                          / (per_month.loc[(y, False), 'n'] / per_month.loc[(y, False), 'm'])), 2)
      for y in sorted({i[0] for i in per_month.index})}
check('M1', 'rain/season: calendar-month R2 of monthly tests; wet/dry tests-per-month ratio by year', (round(float(r2), 2), wd),
      (0.9, {2023: 1.34, 2024: 1.48, 2025: 1.39}))

cg = TM.groupby('community_id').pos.agg(['sum', 'size'])
p_all = cg['sum'].sum() / cg['size'].sum()
cdisp = (((cg['sum'] - cg['size'] * p_all) ** 2) / (cg['size'] * p_all * (1 - p_all))).sum() / (len(cg) - 1)
crate = cg['sum'] / cg['size']
remo = TM.merge(com[['community_id', 'remoteness']], on='community_id').groupby('remoteness').pos.mean()
popc = com.set_index('community_id').population.astype(int).reindex(cg.index)
check('M2', 'hotspots: community positivity dispersion (x chance); range %; remote vs very remote %; r(positives per head, tests per head)',
      (round(float(cdisp), 2), (round(100 * crate.min(), 1), round(100 * crate.max(), 1)),
       (round(100 * remo['Remote'], 1), round(100 * remo['Very Remote'], 1)),
       round(float(np.corrcoef(cg['sum'] / popc, cg['size'] / popc)[0, 1]), 2)),
      (0.88, (33.7, 52.1), (42.6, 42.5), 0.61))

cmn = TM.groupby(['community_id', 'ym']).size().unstack(fill_value=0)
cmp_ = TM.groupby(['community_id', 'ym']).pos.sum().unstack(fill_value=0).reindex_like(cmn).fillna(0)
errs = {'flat': [], 'last_year': [], 'season': [], 'pflat': [], 'pseason': []}
for cid, row in cmn.iterrows():
    first = row[row > 0].index.min()
    prow = cmp_.loc[cid]
    for m in [m for m in cmn.columns if m.year == 2025]:
        prior = [x for x in cmn.columns if first <= x < m]
        if len(prior) < 12:
            continue
        ss = [x for x in prior if (x.month in WET) == (m.month in WET)]
        errs['flat'].append(abs(row[prior].mean() - row[m]))
        errs['last_year'].append(abs(row[m - 12] - row[m]))
        errs['season'].append(abs(row[ss].median() - row[m]))
        errs['pflat'].append(abs(prow[prior].mean() - prow[m]))
        errs['pseason'].append(abs(prow[ss].median() - prow[m]))
mae = {k: round(float(np.mean(v)), 2) for k, v in errs.items()}
check('M3', 'forecasting 2025 clinic-months: tests MAE flat / same month last year / same-season median; positives MAE flat / same-season',
      ((mae['flat'], mae['last_year'], mae['season']), (mae['pflat'], mae['pseason'])), ((2.66, 3.0, 2.26), (1.57, 1.44)))

mcy = T['monthly_counts'].assign(yr=lambda d: d.year_month.str[:4].astype(int), k=lambda d: d.arf_cases_indigenous.astype(int)).groupby(['region_id', 'yr']).k.sum()
ipy = T['population'][T['population'].indigenous_status == 'Indigenous'].assign(yr=lambda d: d.year.astype(int), pp=lambda d: d.population.astype(int)).groupby(['region_id', 'yr']).pp.sum()
CTRL = ['R03', 'R04', 'R13', 'R14', 'R15', 'R17', 'R18', 'R19', 'R20']


def rrate(t, c, pre, post):
    s = lambda regs, yrs: (sum(mcy.get((g, y), 0) for g in regs for y in yrs), sum(ipy.get((g, y), 0) for g in regs for y in yrs))
    (a, A), (b, B), (e, E_), (f, F) = s(t, pre), s(t, post), s(c, pre), s(c, post)
    rr = (b / B) / (a / A) / ((f / F) / (e / E_)); se = math.sqrt(1 / a + 1 / b + 1 / e + 1 / f)
    return round(rr, 2), round(math.exp(math.log(rr) - 1.96 * se), 2), round(math.exp(math.log(rr) + 1.96 * se), 2)


check('M4', 'programme rate ratios vs comparable regions: housing R06 (vs R07-R10); screening running; screening after it stopped; community prevention',
      (rrate(['R06'], ['R07', 'R08', 'R09', 'R10'], range(2015, 2019), range(2020, 2026)),
       rrate(['R01', 'R02'], CTRL, range(2014, 2018), range(2019, 2021)),
       rrate(['R01', 'R02'], CTRL, range(2019, 2021), range(2022, 2026)),
       rrate(['R11', 'R12'], CTRL, range(2017, 2021), range(2022, 2026))),
      ((0.81, 0.62, 1.05), (0.97, 0.79, 1.2), (1.25, 1.02, 1.55), (0.9, 0.69, 1.17)))

RS = V[V.result_2_if_repeat.fillna(V.result_1).isin(['Strep A detected', 'Strep A not detected'])].sort_values(['participant_id', 'visit_date', 'visit_id'])
RS = RS.assign(nxt=RS.groupby('participant_id').pos.shift(-1), gap=(RS.groupby('participant_id').visit_date.shift(-1) - RS.visit_date).dt.days)
PR = RS[RS.nxt.notna() & (RS.recruitment_source != 'Follow up visit') & (RS.gap >= 30)]
pp_, pn_ = PR[PR.pos], PR[~PR.pos]
pg = RS.groupby('participant_id').pos.agg(['sum', 'size']); pg = pg[pg['size'] >= 3]
p3 = RS.pos.mean()
pdisp = (((pg['sum'] - pg['size'] * p3) ** 2) / (pg['size'] * p3 * (1 - p3))).sum() / (len(pg) - 1)
check('M5', 'repeat infection: next visit (30+ days) positive after a positive vs after a negative; person-level dispersion (3+ results)',
      ((int(pp_.nxt.sum()), len(pp_)), (int(pn_.nxt.sum()), len(pn_)), round(float(pdisp), 2)), ((491, 1134), (667, 1550), 1.01))

print(f"\n{'ALL CLAIMS VERIFIED' if not failures else 'FAILED: ' + ', '.join(failures)}")
sys.exit(1 if failures else 0)
