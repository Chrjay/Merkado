"""Run merkado_eda.ipynb on a synthetic store and check that it recovers the planted effects.

Usage (from MerkaDo_EDA/):  python tests/check_synthetic_recovery.py <work_dir> [seed]
Nothing in the project is modified: the notebook is copied, one cell is appended to the copy.
"""
import json
import os
import pathlib
import sys

import nbformat
import numpy as np
import pandas as pd
from nbclient import NotebookClient

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
from synthetic_store import generate  # noqa: E402

work = pathlib.Path(sys.argv[1]); work.mkdir(parents=True, exist_ok=True)
seed = int(sys.argv[2]) if len(sys.argv) > 2 else 123
log, truth = generate(seed)
log.to_csv(work / 'synthetic_store.csv', index=False, encoding='utf-8')
(work / 'truth.json').write_text(json.dumps(truth, indent=1), encoding='utf-8')

DUMP = f'''
import json as _json
def _rec(x): return x.reset_index().to_dict('records') if hasattr(x, 'reset_index') else x
_d = dict(
    eff=_rec(eff), outliers=outliers.astype(str).to_dict('records'), qc={{k: str(v) for k, v in qc.items()}},
    n_products=int(df.Product.nunique()), mapping=mapping.to_dict('records'),
    closed=sorted(str(d.date()) for d in CLOSED), unlogged=sorted(str(d.date()) for d in UNLOGGED),
    units_by_product=df.groupby('Product').Base_Qty.sum().to_dict(), total_units=float(df.Base_Qty.sum()),
    so_tab=_rec(so_tab) if 'so_tab' in dir() else [], rules=rules.to_dict('records') if len(rules) else [],
    restock=restock.to_dict('records'), res7=_rec(res7), basket_kind=BASKET_KIND, single_share=float(single_share),
    dup_extra=int(qc['Exact duplicate rows (extra copies)']), n_days=int(N_DAYS),
)
open(r"{work / 'dump.json'}", 'w', encoding='utf-8').write(_json.dumps(_d, default=str))
'''
nb = nbformat.read(ROOT / 'merkado_eda.ipynb', as_version=4)
nb.cells.append(nbformat.v4.new_code_cell(DUMP))
os.environ.update(MERKADO_DATA=str(work / 'synthetic_store.csv'), MERKADO_OUT=str(work / 'outputs'),
                  MERKADO_LABEL='SYNTHETIC store (planted effects)')
NotebookClient(nb, timeout=1800, resources={'metadata': {'path': str(ROOT)}}).execute()
nbformat.write(nb, work / 'executed.ipynb')
d = json.loads((work / 'dump.json').read_text(encoding='utf-8'))

results = []
def check(name, ok, detail, warn=False): results.append((name, 'PASS' if ok else ('WARN' if warn else 'FAIL'), detail))

# 1. product names merged back
check('names: standard products == planted products', d['n_products'] == truth['n_products_true'],
      f"found {d['n_products']}, planted {truth['n_products_true']}")
# 2. double entries
check('duplicates: planted double entries found', d['dup_extra'] == truth['n_duplicates'],
      f"found {d['dup_extra']}, planted {truth['n_duplicates']}")
# 3. closed / unlogged
check('closed days found exactly', d['closed'] == sorted(truth['closed_dates']), f"{d['closed']} vs {truth['closed_dates']}")
check('unlogged day found exactly', d['unlogged'] == [truth['unlogged_date']], f"{d['unlogged']} vs {truth['unlogged_date']}")
# 4. units, incl. pack conversion
check('units: total base units match', abs(d['total_units'] - truth['true_units']) < 0.5,
      f"found {d['total_units']:.0f}, true {truth['true_units']}")
bad = {p: (d['units_by_product'].get(p), v) for p, v in truth['true_units_by_product'].items()
       if abs(d['units_by_product'].get(p, -1) - v) > 0.5}
check('units: per product incl. banig x12 conversion', not bad, f'mismatches: {bad}' if bad else 'all 13 products match')
# 5. bulk-purchase outlier
hit = [o for o in d['outliers'] if o['Product'] == 'Pandesal' and o['Date'] == truth['bulk_date']]
check('outlier: planted bulk purchase flagged', bool(hit), f"Pandesal on {truth['bulk_date']}")

# 6. OLS effects: truth = noise-free OLS of expected demand on OPEN days, same design
tdays = pd.DataFrame(truth['days']); tdays = tdays[tdays.closed == 0].reset_index(drop=True)
design = pd.DataFrame({'dow': pd.to_datetime(tdays.date).dt.day_of_week, 'payday': tdays.payday, 'rainy': tdays.rainy})
X = pd.get_dummies(design.dow, prefix='d', drop_first=True).astype(float)
X['payday'] = design.payday; X['rainy'] = design.rainy; X.insert(0, 'const', 1.0)
beta = np.linalg.lstsq(X.values, tdays.expected.values, rcond=None)[0]
true_eff = dict(zip(X.columns, beta))
eff = {r['index']: r for r in d['eff']}
for label, key in [('payday', 'payday'), ('rainy', 'rainy'), ('Sat vs. Mon', 'd_5'), ('Sun vs. Mon', 'd_6')]:
    r = eff[label]; lo, hi, est = r['95% CI low'], r['95% CI high'], r['Effect (units/day)']
    check(f'OLS {label}: true effect inside 95% CI', lo <= true_eff[key] <= hi,
          f"est {est:+.1f} [{lo:+.1f}, {hi:+.1f}], true {true_eff[key]:+.1f}")

# 7. stockout lost-demand estimate
so = {r['Product']: r for r in d['so_tab']}
for p, tl in truth['lost_units_true'].items():
    est = so[p]['Est_lost_units']; ratio = est / tl if tl else np.nan
    check(f'stockout {p}: lost-unit estimate within 50% of truth', 0.5 <= ratio <= 1.5, f'est {est:.0f} vs true {tl} (ratio {ratio:.2f})')
# 8. baskets / Apriori
a, c = truth['pair']
pair_rules = [r for r in d['rules'] if (r['antecedents'], r['consequents']) in {(a, c), (c, a)}]
check('apriori: planted pair found, lift > 1 and significant',
      any(r['lift'] > 1 and r['significant'] for r in pair_rules), f'{len(pair_rules)} matching rule(s): ' +
      '; '.join(f"lift {r['lift']}, p {r['fisher_p']:.3g}" for r in pair_rules))
# a rule is a spurious discovery if it does not involve BOTH planted pair items (supersets of the pair are echoes of it)
sig_spurious = [r for r in d['rules'] if r['significant'] and not ({a, c} <= set((r['antecedents'] + ', ' + r['consequents']).split(', ')))]
sig_echo = [r for r in d['rules'] if r['significant'] and r not in sig_spurious and (r['antecedents'], r['consequents']) not in {(a, c), (c, a)}]
check('apriori: significant rules unrelated to the planted pair', len(sig_spurious) == 0, f'{len(sig_spurious)} unrelated rules')
check('apriori: significant rules that merely echo the pair (pair + extra item)', len(sig_echo) == 0,
      f'{len(sig_echo)} echo rules out of {len(d["rules"])} kept (redundant, not wrong)', warn=True)
check('baskets built from Trans_ID', d['basket_kind'] == 'transaction baskets', d['basket_kind'])
# 9. forecast sanity
tot = next(r for r in d['restock'] if r['Series'].startswith('TOTAL'))
lo, hi = [float(x) for x in tot['80% range'].split(' to ')]
err = abs(tot['Forecast next 7 days'] - truth['next7_expected_total']) / truth['next7_expected_total']
check('forecast: store total next 7 days within 15% of true expectation', err <= 0.15,
      f"forecast {tot['Forecast next 7 days']} ({tot['Model']}), true {truth['next7_expected_total']:.0f}, error {err:.0%}")
check('forecast: true expectation inside the 80% range', lo <= truth['next7_expected_total'] <= hi,
      f"range {tot['80% range']}, true {truth['next7_expected_total']:.0f}")

check('restock: suggested stock >= point forecast for every series',
      all(r['Suggested stock (units)'] >= r['Forecast next 7 days'] for r in d['restock']),
      '; '.join(f"{r['Series'][:14]} {r['Forecast next 7 days']}->{r['Suggested stock (units)']}" for r in d['restock'] if r['Suggested stock (units)'] < r['Forecast next 7 days']) or 'all series OK')


width = max(len(r[0]) for r in results)
for n, ok, det in results:
    print(f"{ok}  {n:<{width}}  {det}")
print(f"\nseed {seed}: {sum(r[1] == 'PASS' for r in results)} PASS, {sum(r[1] == 'WARN' for r in results)} WARN, {sum(r[1] == 'FAIL' for r in results)} FAIL of {len(results)}")
sys.exit(1 if any(r[1] == 'FAIL' for r in results) else 0)
