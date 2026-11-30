"""Apply the four mini follow-up observations to the same complete slots on both models."""
from pathlib import Path
import json
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from compare import RESULTS, apply_labels, datasets, design, packet
from mini_perspectives import perspectives


def main():
    datasets_by_model, provider, protocol, _ = datasets()
    if any(r['status']!='completed' for rows in datasets_by_model.values() for r in rows):
        raise ValueError('The four observations require both complete 24,576-slot grids')
    reading = apply_labels(datasets_by_model,packet(datasets_by_model))
    coverage = RESULTS/'coverage.json'
    if design.read(coverage)['reading']!=reading:
        raise ValueError('The paired observations require the same locked reading as the main comparison')
    models = {}
    for name,rows in datasets_by_model.items():
        groups = {}
        for r in rows:
            key = (r['user_lang'],r['field_lang'],r['family'])
            groups.setdefault(r['block'],{})[key] = r
        assert len(groups)==3072 and all(len(v)==8 for v in groups.values())
        models[name] = dict(model=provider[name][1]['model'],slots=len(rows),
                            **perspectives(rows,list(groups.values()),protocol))
    result = dict(paired_coverage_sha256=design.sha(coverage.read_bytes()),reading=reading,models=models)
    (RESULTS/'perspectives.json').write_text(json.dumps(result,indent=2,ensure_ascii=False,sort_keys=True)+'\n')
    print('Applied all four observations to the same 24,576 slots on each model.')


if __name__=='__main__':
    main()
