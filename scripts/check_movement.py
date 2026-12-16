"""Reconcile the public request receipts and observation rows, offline."""
from collections import Counter
import csv
import hashlib
import io
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
GROUPS = [
    ('choices', 'reading-size-and-choice-notice bread-choice-reference seven-movements '
     'movement-orders movement-prefix-swap movement-factors movement-reasons '
     'movement-next movement-stop-lines'),
    ('languages', 'movement-english movement-cross movement-menu movement-history'),
    ('fields', 'movement-fields movement-pairs movement-field-order movement-placement movement-names'),
    ('atlas', 'movement-lexicon movement-distance'),
]


def read_panel(path):
    info = json.loads(path.read_text())
    source = path.with_name('observations.csv')
    digest = hashlib.sha256(source.read_bytes()).hexdigest()
    if digest != info['observations_sha256']:
        raise ValueError(f'Observation digest mismatch in {path}')
    with source.open(newline='') as f:
        rows = csv.reader(f)
        header = next(rows)
        idx = header.index('status')
        statuses = Counter()
        request_ids = {}
        id_idx = header.index('id')
        for row in rows:
            if len(row) != len(header):
                raise ValueError(f'Malformed row in {source}')
            req_id, status = row[id_idx], row[idx]
            if not req_id or request_ids.setdefault(req_id, status) != status:
                raise ValueError(f'Empty ID or conflicting request statuses in {source}')
            statuses[status] += 1
    requests = Counter(info['request_status'])
    if (Counter(request_ids.values()) != requests
            or statuses != info.get('row_status', requests)
            or requests.total() != info['attempted']
            or statuses.total() != info.get('projected_rows', info['attempted'])):
        raise ValueError(f'Coverage mismatch in {path}')
    return requests, statuses.total(), digest


def inventory():
    seen = set()
    for group, studies in GROUPS:
        for study in studies.split():
            folder = ROOT / 'experimental' / study
            paths = sorted(folder.rglob('coverage.json'))
            if not paths or {p.with_name('observations.csv') for p in paths} != set(folder.rglob('observations.csv')):
                raise ValueError(f'Unpaired files in {study}')
            requests = Counter()
            rows = 0
            for path in paths:
                counts, n, digest = read_panel(path)
                if digest in seen:
                    raise ValueError(f'Repeated file in {path}')
                seen.add(digest)
                requests.update(counts)
                rows += n
            yield group, study, len(paths), rows, requests


def main():
    records = list(inventory())
    out = io.StringIO()
    table = csv.writer(out, lineterminator='\n')
    all_counts = sum((x[-1] for x in records), Counter())
    failures = sorted(set(all_counts) - {'completed'})
    table.writerow(['group', 'study', 'panels', 'projected_rows', 'attempted', 'completed',
                    'other', *failures])
    for group, study, panels, rows, req in records:
        table.writerow([group, study, panels, rows, req.total(), req['completed'],
                        req.total()-req['completed'], *(req[k] for k in failures)])
    dest = ROOT / 'docs/movement/coverage.csv'
    if sys.argv[1:] == ['--write']:
        dest.write_text(out.getvalue())
    elif sys.argv[1:] != ['--check'] or dest.read_text() != out.getvalue():
        raise SystemExit('Use --write to regenerate or --check to verify coverage.csv')
    print(len(records), 'studies,', sum(r[2] for r in records), 'panels,',
          sum(r[3] for r in records), 'rows,', all_counts.total(), 'requests,', dict(all_counts))


if __name__ == '__main__':
    main()
