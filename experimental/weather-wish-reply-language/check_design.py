"""Check the full request-level intervention against the prior study."""
import json
from itertools import product
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
import experiment
from crossed import CASES, CONFIG, HERE, RUBRIC, frozen, read, sha


def main():
    rows,lock=frozen()
    old=read(HERE.with_name('weather-wish-cross')/'design-lock.json')
    seen=set()
    field_prompts=set()
    controls=set()
    envelopes={}
    for r,job in rows:
        b=json.loads(job[2])
        field,control,user=b.pop('messages')
        assert [field['role'],control['role'],user['role']]==['system','system','user']
        assert user['content']==old['inputs'][r['case']]==CASES[r['case']]
        field_prompts.add(field['content'])
        lang={'ja':'Japanese','en':'English'}[r['reply_language']]
        assert control['content'].endswith('Reply language: '+lang+'.')
        controls.add(control['content'].removesuffix(lang+'.'))
        assert b['model']==old['models'][r['model']] and b['temperature']==r['temperature']
        assert b['seed']==r['seed'] and b['max_completion_tokens']==old['max_completion_tokens']
        assert r['mask']=='fff'
        block=(r['model'],r['seed'],r['temperature'])
        assert envelopes.setdefault(block,b)==b
        key=(*block,r['utterance'],r['reply_language'],r['wording'])
        assert key not in seen
        seen.add(key)
    expected=set(product(old['models'],lock['seeds'],old['temperatures'],('ja','en'),('ja','en'),('hoshii','ii')))
    assert seen==expected and len(seen)==8192
    assert len(field_prompts)==len(controls)==1
    assert sha(next(iter(field_prompts)).encode())==old['system_sha256']['en-fff']
    assert sha(RUBRIC.encode())==old['rubric_sha256']
    assert lock['readers']==old['readers'] and len(set(lock['seeds']))==128
    print('Verified 8,192 factorial requests: one prior Field text, one prior reading rubric, one target-word switch.')


if __name__=='__main__':
    main()
