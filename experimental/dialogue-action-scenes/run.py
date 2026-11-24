"""Submit the frozen batch or collect a previously submitted job."""
import argparse
import json
from pathlib import Path
import sys
import time

HERE = Path(__file__).resolve().parent
RUN = HERE.parents[1]/'.runs'/HERE.name
sys.path.insert(0, str(HERE.parent/'english-powerset'))
import batch
import design


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['submit','collect'])
    args = parser.parse_args()
    lock = design.read(HERE/'design-lock.json')
    assert design.sha((HERE/'plan.md').read_bytes()) == lock['plan_sha256']
    if args.action == 'submit':
        if (RUN/'batch.json').exists():
            raise SystemExit('Batch already recorded. Use collect.')
        if (RUN/'create-attempt.json').exists():
            raise SystemExit('Reconcile the earlier creation attempt before submitting again.')
        batch.submit(HERE, RUN, experiment=HERE.name, expected=2304,
                     measure_file='../english-powerset/features.py')
    previous = None
    while True:
        state = batch.status(RUN)
        summary = {k:state[k] for k in ('status','request_counts')}
        if summary != previous:
            print(json.dumps(summary), flush=True)
            previous = summary
        if state['status'] in batch.TERMINAL:
            batch.collect(state, RUN)
            break
        time.sleep(20)


if __name__ == '__main__':
    main()
