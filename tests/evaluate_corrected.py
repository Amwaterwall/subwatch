"""Retrospective, sample-specific evaluation. Run from the project root."""
from pathlib import Path
import sys
import pandas as pd

# Add the project root so imports work when running this file directly.
ROOT = Path(__file__).resolve().parent.parent
TESTS_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from data.csv_handler import load_transactions
from domain.detector import detect_recurring
from tests.west_baseline import detect_west_baseline

# Map detector names to the existing ground-truth labels.
# These aliases were chosen after reviewing this sample, not learned by the detector.
# They are used only for evaluation and may not generalize to other statements.
ALIASES = {
 'amazon prime 454sr4g63 seattle wa':'amazon prime',
 'netflix com 866 579 7172 ca':'netflix com',
 'netflix com 866 579 7172':'netflix com',
 'youtube premium 4029357733 ca':'youtube premium',
 'youtube premium 4029357733':'youtube premium',
 'spotify usa':'spotify usa new york ny',
 'planet fitness':'planet fitness brighton ma',
 'weekly parking app':'weekly parking app boston ma',
 'microsoft family':'microsoft 365 family',
 'norton 800 441 7234':'norton antivirus',
 'adobe 800 833 6687':'adobe photoshop',
 'amazon com':'amazon com seattle wa',
}

def score(rows, truth):
    # Resolve aliases and count each matched merchant identity only once.
    names = {ALIASES.get(r['merchant_normalized'], r['merchant_normalized']) for r in rows}
    # Separate labeled subscriptions from labeled non-subscriptions.
    p = set(truth.loc[truth.is_subscription == 1, 'merchant_normalized'])
    n = set(truth.loc[truth.is_subscription == 0, 'merchant_normalized'])
    # Compare predicted identities with the positive and negative label sets.
    tp, fp, fn = names & p, names & n, p - names
    # Keep unmatched predictions separate, but include them in the precision denominator.
    unknown = names - (p | n)
    # Use zero when a metric has no denominator; F1 combines precision and recall.
    precision = len(tp) / len(names) if names else 0.0
    recall = len(tp) / len(p) if p else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return dict(tp=len(tp), fp=len(fp), fn=len(fn), tn=len(n-names),
                candidates=len(rows), unknown=sorted(unknown), precision=precision,
                recall=recall, f1=f1, missed=sorted(fn), false_positives=sorted(fp))


def table(title, headers, rows):
    # Convert cells to strings and calculate widths for aligned terminal output.
    rows = [tuple(map(str, row)) for row in rows]
    widths = [max(len(h), *(len(row[i]) for row in rows)) for i, h in enumerate(headers)]
    def line(row):
        return ' | '.join(v.ljust(w) if i == 0 else v.rjust(w)
                          for i, (v, w) in enumerate(zip(row, widths)))
    rule = '-+-'.join('-' * w for w in widths)
    print(f'\n{title}\n{rule}\n{line(headers)}\n{rule}')
    for row in rows:
        print(line(row))
    print(rule)


def main():
    # Both detectors receive the same cleaned transactions and ground-truth labels.
    x = load_transactions(TESTS_DIR / 'sample_data' / 'sample_transactions.csv')
    truth = pd.read_csv(TESTS_DIR / 'ground_truth.csv')
    west = score(detect_west_baseline(x), truth)
    sub = score(detect_recurring(x), truth)
    print(f'SUBWATCH | CORRECTED EVALUATION\nTransactions: {len(x)} | Labeled rows: {len(truth)}')
    # Display the same metrics side by side for both detectors.
    metrics = [('Candidates','candidates'), ('True positives','tp'), ('False positives','fp'),
               ('False negatives','fn'), ('True negatives','tn'), ('Unmatched predictions','unknown'),
               ('Precision','precision'), ('Recall','recall'), ('F1 score','f1')]
    def fmt(result, key):
        value = result[key]
        if key == 'unknown': return str(len(value))
        if key in ('precision','recall'): return f'{value:.2%}'
        if key == 'f1': return f'{value:.4f}'
        return str(value)
    table('1. DETECTOR COMPARISON', ('Metric','West','Subwatch'),
          [(label, fmt(west,key), fmt(sub,key)) for label,key in metrics])
    rows = []
    # Change only the amount tolerance; keep the remaining detector defaults.
    for t in [.01,.03,.05,.10,.15,.20]:
        r = score(detect_recurring(x, amount_tolerance=t), truth)
        rows.append((f'{t:.0%}', r['candidates'], r['tp'], r['fp'], r['fn'], len(r['unknown']),
                     fmt(r,'precision'), fmt(r,'recall'), fmt(r,'f1')))
    table('2. AMOUNT TOLERANCE SENSITIVITY',
          ('Tolerance','Candidates','TP','FP','FN','Unknown','Precision','Recall','F1'), rows)
    # List individual errors so the aggregate scores can be inspected.
    table('3. DETECTION ERROR ANALYSIS', ('Detector','Category','Merchant'),
          [(name,label,merchant) for name,r in [('West',west),('Subwatch',sub)]
           for label,key in [('Missed','missed'),('False positive','false_positives'),('Unmatched','unknown')]
           for merchant in (r[key] or ['None'])])
    print('\nNote: Precision includes unmatched predictions in its denominator.')
    print('Alias mapping is retrospective and specific to this sample.')

# Run the experiment only when executed directly, not when imported.
if __name__ == '__main__':
    main()