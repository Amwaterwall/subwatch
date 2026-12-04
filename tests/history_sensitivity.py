"""Compare trailing calendar-month windows with a fixed end date."""
from pathlib import Path
import sys
import pandas as pd
# Add the project root to the import path.
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
# Reuse the corrected scoring and table formatting to keep experiments consistent.
from tests.evaluate_corrected import score, table, TESTS_DIR
from data.csv_handler import load_transactions
from domain.detector import detect_recurring
from tests.west_baseline import detect_west_baseline

# Explicit transaction-description prefixes for positive ground-truth identities.
# Used only to count observed subscriptions, not to modify detector inputs.
PREFIXES = dict(zip(['AMAZON PRIME','NETFLIX.COM','SPOTIFY USA','YOUTUBE PREMIUM','PLANET FITNESS','WEEKLY PARKING APP','ADOBE *PHOTOSHOP','MICROSOFT*365 FAMILY','NORTON*ANTIVIRUS','NYTIMES DIGITAL','MICROSOFT*XBOX GAME PASS','DROPBOX*PLUS','ICLOUD STORAGE','GITHUB PRO','NOTION LABS','ADOBE *CREATIVE CLOUD'], ['amazon prime','netflix com','spotify usa new york ny','youtube premium','planet fitness brighton ma','weekly parking app boston ma','adobe photoshop','microsoft 365 family','norton antivirus','nytimes digital','microsoft xbox game pass','dropbox plus','icloud storage','github pro','notion labs','adobe creative cloud']))

def main():
    # Load the full sample once, then select smaller windows from it.
    x = load_transactions(TESTS_DIR / 'sample_data' / 'sample_transactions.csv')
    truth = pd.read_csv(TESTS_DIR / 'ground_truth.csv')
    # Use the latest transaction date as the common endpoint for every window.
    end = x.date.max()
    positives = set(truth.loc[truth.is_subscription == 1, 'merchant_normalized'])
    rows = []
    # Compare trailing calendar-month windows; None represents the full dataset.
    for months in [1,3,6,9,12,None]:
        start = end - pd.DateOffset(months=months) if months else x.date.min()
        # Exclude the lower boundary for limited windows; include it for full history.
        window = x.loc[(x.date > start if months else x.date >= start) & (x.date <= end)]
        # Count payments using sample-specific description prefixes and positive labels.
        counts = {label: int(window.merchant.str.upper().str.startswith(prefix).sum()) for prefix,label in PREFIXES.items() if label in positives}
        # One payment makes a subscription observable; two provide recurrence evidence.
        # These counts do not check whether payment amounts or intervals are similar.
        observed = {k for k,v in counts.items() if v >= 1}
        repeated = sum(v >= 2 for v in counts.values())
        # Run both detectors with their default settings on the same window.
        for name, detector in [('West',detect_west_baseline),('Subwatch',detect_recurring)]:
            r = score(detector(window),truth)
            # A detected observable subscription is an observed label not in the missed set.
            observed_tp = len(observed - set(r['missed']))
            # Report recall against all labels and against only observable labels.
            rows.append((str(months) if months else 'Full',name,len(window),len(observed),repeated,r['tp'],r['fp'],len(r['unknown']),f"{r['precision']:.2%}",f"{r['recall']:.2%}",f'{observed_tp/len(observed):.2%}' if observed else 'N/A',f"{r['f1']:.4f}"))
    print(f'Fixed end date: {end.date()} | Full history starts: {x.date.min().date()}')
    table('TRANSACTION HISTORY SENSITIVITY',('Months','Detector','Rows','Observed','Repeat','TP','FP','Unknown','Precision','Recall all','Recall obs.','F1 all'),rows)
    print('Observed: positive identities with >=1 payment; Repeat: >=2 payments, regardless of amount. Recall all uses all 16 labels. Recall obs. uses observed positive identities only.')

# Avoid running the experiment when this module is imported.
if __name__ == '__main__':
    main()
